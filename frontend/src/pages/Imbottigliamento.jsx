import React, { useEffect, useState } from 'react';
import toast from 'react-hot-toast';
import { Package, Tag, CheckCircle, AlertTriangle, Wine, Trash2, History, Undo2 } from 'lucide-react';
import Modal from '../components/Modal';
import { useConfirm } from '../components/ConfirmDialog';
import {
  tipologieVino, creaSenzaEtichetta, creaConEtichetta,
  associaEtichetta, getBottiglieSenzaEtichetta, lotti as lottiApi,
  operazioni as operazioniApi,
} from '../api/client';

// Definito fuori dal componente per evitare ricreazione ad ogni render
function MaterialPreview({ tipologie, tipId, qty, conEtichetta, conCapsula }) {
  const tip = tipologie.find(t => t.id === Number(tipId));
  if (!tip || !qty) return null;
  const q = Number(qty);
  const cap = tip.tipo_bottiglia_capacita ? parseFloat(tip.tipo_bottiglia_capacita) : 0.75;
  const litri = q * cap;
  const cartoneCap = tip.tipo_cartone_capacita || 1;
  const cartoniNecessari = Math.ceil(q / cartoneCap);

  return (
    <div className="bg-bark-50 rounded-xl p-4 mt-4 space-y-2 animate-fade-in">
      <p className="text-sm font-bold text-bark-700 uppercase tracking-wider">Riepilogo materiali</p>
      <div className="grid grid-cols-2 gap-2 text-sm">
        <div className="flex justify-between p-2 rounded-lg bg-white">
          <span className="text-bark-600">Vino dal silos</span>
          <span className="font-semibold text-wine-700">{litri.toFixed(1)} L</span>
        </div>
        <div className="flex justify-between p-2 rounded-lg bg-white">
          <span className="text-bark-600">Bottiglie ({tip.tipo_bottiglia_nome})</span>
          <span className="font-semibold">{q}</span>
        </div>
        <div className="flex justify-between p-2 rounded-lg bg-white">
          <span className="text-bark-600">Tappi ({tip.tipo_tappo_nome})</span>
          <span className="font-semibold">{q}</span>
        </div>
        {conEtichetta && (
          <div className="flex justify-between p-2 rounded-lg bg-white">
            <span className="text-bark-600">Etichette ({tip.tipo_etichetta_nome})</span>
            <span className="font-semibold">{q}</span>
          </div>
        )}
        {conCapsula && (
          <div className="flex justify-between p-2 rounded-lg bg-white">
            <span className="text-bark-600">Capsule ({tip.tipo_capsula_nome})</span>
            <span className="font-semibold">{q}</span>
          </div>
        )}
        {/* I cartoni si prendono solo quando la bottiglia è finita: senza
            etichetta non è ancora incartonabile e il cartone verrà scalato
            più avanti, da "Associa etichetta". */}
        {conEtichetta && (
          <div className="flex justify-between p-2 rounded-lg bg-white">
            <span className="text-bark-600">
              Cartoni ({tip.tipo_cartone_nome}, {cartoneCap}/cad)
            </span>
            <span className="font-semibold">{cartoniNecessari}</span>
          </div>
        )}
        {tip.famiglia_is_spumante && tip.tipo_cestello_nome && (
          <div className="flex justify-between p-2 rounded-lg bg-white">
            <span className="text-bark-600">Cestelli ({tip.tipo_cestello_nome})</span>
            <span className="font-semibold">{q}</span>
          </div>
        )}
      </div>
      {!conEtichetta && (
        <p className="text-xs text-olive-700 bg-olive-50 px-2 py-1 rounded">
          ℹ️ Nessun cartone scalato ora: verrà preso quando applicherai
          l'etichetta con "Associa etichetta"
        </p>
      )}
    </div>
  );
}

export default function Imbottigliamento() {
  const confirm = useConfirm();
  const [tipologie, setTipologie] = useState([]);
  const [senzaEtichetta, setSenzaEtichetta] = useState([]);
  const [allLotti, setAllLotti] = useState([]);
  const [allOperazioni, setAllOperazioni] = useState([]);
  const [loading, setLoading] = useState(true);

  const [showSenza, setShowSenza] = useState(false);
  const [showCon, setShowCon] = useState(false);
  const [showAssocia, setShowAssocia] = useState(false);

  const [formSenza, setFormSenza] = useState({ tipologia_vino_id: '', quantita: '', con_capsula: false });
  const [formCon, setFormCon] = useState({ tipologia_vino_id: '', quantita: '', con_capsula: true });
  const [formAssocia, setFormAssocia] = useState({ 
    tipologia_vino_origine_id: '', 
    tipologia_vino_destinazione_id: '',
    quantita: '', 
    origine_capsula: '',  // 'CON' o 'SENZA' — scelta esplicita dello stock di partenza
  });

  const [submitting, setSubmitting] = useState(false);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [tip, se, lo, op] = await Promise.all([
        tipologieVino.list(),
        getBottiglieSenzaEtichetta(),
        lottiApi.list(),
        operazioniApi.list(),
      ]);
      setTipologie(Array.isArray(tip) ? tip : tip.results || []);
      setSenzaEtichetta(Array.isArray(se) ? se : []);
      setAllLotti(Array.isArray(lo) ? lo : lo.results || []);
      setAllOperazioni(Array.isArray(op) ? op : op.results || []);
    } catch (e) {
      toast.error('Errore nel caricamento');
    }
    setLoading(false);
  };

  useEffect(() => { loadAll(); }, []);

  const handleCreaSenza = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await creaSenzaEtichetta({
        tipologia_vino_id: Number(formSenza.tipologia_vino_id),
        quantita: Number(formSenza.quantita),
        con_capsula: formSenza.con_capsula,
      });
      toast.success(`${formSenza.quantita} bottiglie create (senza etichetta)`);
      setShowSenza(false);
      setFormSenza({ tipologia_vino_id: '', quantita: '', con_capsula: false });
      loadAll();
    } catch (e) {
      const errors = e.response?.data?.errors;
      if (errors) {
        errors.forEach(err => toast.error(err));
      } else {
        toast.error(e.response?.data?.error || 'Errore nella creazione');
      }
    }
    setSubmitting(false);
  };

  const handleCreaCon = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await creaConEtichetta({
        tipologia_vino_id: Number(formCon.tipologia_vino_id),
        quantita: Number(formCon.quantita),
        con_capsula: formCon.con_capsula,
      });
      toast.success(`${formCon.quantita} bottiglie create (complete)`);
      setShowCon(false);
      setFormCon({ tipologia_vino_id: '', quantita: '', con_capsula: true });
      loadAll();
    } catch (e) {
      const errors = e.response?.data?.errors;
      if (errors) {
        errors.forEach(err => toast.error(err));
      } else {
        toast.error(e.response?.data?.error || 'Errore nella creazione');
      }
    }
    setSubmitting(false);
  };

  const handleAssocia = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await associaEtichetta({
        tipologia_vino_origine_id: Number(formAssocia.tipologia_vino_origine_id),
        tipologia_vino_destinazione_id: Number(formAssocia.tipologia_vino_destinazione_id),
        quantita: Number(formAssocia.quantita),
        origine_capsula: formAssocia.origine_capsula,
      });
      toast.success(`Etichetta associata a ${formAssocia.quantita} bottiglie`);
      setShowAssocia(false);
      setFormAssocia({ tipologia_vino_origine_id: '', tipologia_vino_destinazione_id: '', quantita: '', origine_capsula: '' });
      loadAll();
    } catch (e) {
      const errors = e.response?.data?.errors;
      if (errors) {
        errors.forEach(err => toast.error(err));
      } else {
        toast.error(e.response?.data?.error || 'Errore');
      }
    }
    setSubmitting(false);
  };

  // Disponibilità per associa etichetta (basata su origine)
  const selectedAssociaTip = senzaEtichetta.filter(
    s => s.tipologia_vino__id === Number(formAssocia.tipologia_vino_origine_id)
  );
  const maxDisponibile = selectedAssociaTip.reduce((sum, s) => sum + s.totale, 0);

  const handleAnnulla = async (op) => {
    const tipoLabel = {
      'CREA_SENZA_ETICHETTA': 'creazione senza etichetta',
      'CREA_CON_ETICHETTA': 'creazione con etichetta',
      'ASSOCIA_ETICHETTA': 'associazione etichetta',
    }[op.tipo] || 'operazione';

    const ok = await confirm({
      title: 'Annullare l\'operazione?',
      message: `Stai per annullare la ${tipoLabel} di ${op.quantita} bottiglie (${op.tipologia_vino_nome}).\n\nVerranno ripristinati i materiali in magazzino e il vino nei silos. Le bottiglie create verranno rimosse dai lotti.`,
      confirmLabel: 'Annulla operazione',
      cancelLabel: 'Mantieni',
      variant: 'warning',
    });
    if (!ok) return;
    try {
      await operazioniApi.annulla(op.id);
      toast.success('Operazione annullata');
      loadAll();
    } catch (e) {
      const errors = e.response?.data?.errors;
      if (errors) {
        errors.forEach(err => toast.error(err));
      } else {
        toast.error(e.response?.data?.error || 'Errore nell\'annullamento');
      }
    }
  };

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <div className="w-8 h-8 border-3 border-wine-300 border-t-wine-700 rounded-full animate-spin" />
    </div>
  );

  // Lotti raggruppati
  const lottiCompleti = allLotti.filter(l => l.stato === 'COMPLETA');
  const lottiSenza = allLotti.filter(l => l.stato === 'SENZA_ETICHETTA');

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="page-title">Imbottigliamento</h1>
          <p className="text-bark-500">Crea bottiglie e gestisci le etichette</p>
        </div>
        <div className="flex gap-3 flex-wrap">
          <button onClick={() => setShowSenza(true)}
            className="btn-warning flex items-center gap-2">
            <Package className="w-4 h-4" /> Crea senza etichetta
          </button>
          <button onClick={() => setShowCon(true)}
            className="btn-primary flex items-center gap-2">
            <CheckCircle className="w-4 h-4" /> Crea con etichetta
          </button>
          <button onClick={() => setShowAssocia(true)}
            className="btn-success flex items-center gap-2"
            disabled={senzaEtichetta.length === 0}>
            <Tag className="w-4 h-4" /> Associa etichetta
          </button>
        </div>
      </div>

      {/* Riepilogo senza etichetta */}
      {senzaEtichetta.length > 0 && (
        <div className="card border-l-4 border-l-amber-400 animate-fade-in">
          <h2 className="section-title flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-amber-500" />
            Bottiglie in attesa di etichetta
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {senzaEtichetta.map((s, i) => (
              <div key={i} className="flex items-center justify-between p-4 rounded-xl bg-amber-50 border border-amber-200">
                <div>
                  <p className="font-semibold text-bark-900">
                    {s.tipologia_vino__silos__nome} ({s.tipologia_vino__tipo_bottiglia__nome})
                  </p>
                  <p className="text-xs text-bark-500">{s.tipologia_vino__silos__famiglia__nome}</p>
                  <p className="text-xs text-bark-400">
                    {s.ha_capsula ? 'Con capsula' : 'Senza capsula'}
                  </p>
                </div>
                <span className="text-2xl font-display font-bold text-amber-700">
                  {s.totale.toLocaleString('it-IT')}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Lotti completi */}
      <div className="card">
        <h2 className="section-title flex items-center gap-2">
          <CheckCircle className="w-5 h-5 text-olive-600" />
          Bottiglie complete
        </h2>
        {lottiCompleti.length === 0 ? (
          <p className="text-bark-400 text-sm">Nessuna bottiglia completa.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-bark-100">
                  <th className="table-header">Tipologia</th>
                  <th className="table-header">Quantità</th>
                  <th className="table-header">Etichetta</th>
                  <th className="table-header">Capsula</th>
                  <th className="table-header">Data</th>
                </tr>
              </thead>
              <tbody>
                {lottiCompleti.map(l => (
                  <tr key={l.id} className="border-b border-bark-50 hover:bg-bark-50/50">
                    <td className="table-cell font-semibold">{l.tipologia_vino_nome}</td>
                    <td className="table-cell">
                      <span className="text-lg font-display font-bold text-olive-700">
                        {l.quantita.toLocaleString('it-IT')}
                      </span>
                    </td>
                    <td className="table-cell">
                      <span className="badge-olive">✓ Sì</span>
                    </td>
                    <td className="table-cell">
                      {l.ha_capsula
                        ? <span className="badge-olive">✓ Sì</span>
                        : <span className="badge-amber">✗ No</span>
                      }
                    </td>
                    <td className="table-cell text-bark-500 text-xs">
                      {new Date(l.data_creazione).toLocaleString('it-IT')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Lotti senza etichetta */}
      {lottiSenza.length > 0 && (
        <div className="card">
          <h2 className="section-title flex items-center gap-2">
            <Package className="w-5 h-5 text-amber-500" />
            Bottiglie senza etichetta (dettaglio)
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-bark-100">
                  <th className="table-header">Tipologia</th>
                  <th className="table-header">Quantità</th>
                  <th className="table-header">Capsula</th>
                  <th className="table-header">Data</th>
                </tr>
              </thead>
              <tbody>
                {lottiSenza.map(l => (
                  <tr key={l.id} className="border-b border-bark-50 hover:bg-bark-50/50">
                    <td className="table-cell font-semibold">{l.tipologia_vino_nome}</td>
                    <td className="table-cell">
                      <span className="text-lg font-display font-bold text-amber-700">
                        {l.quantita.toLocaleString('it-IT')}
                      </span>
                    </td>
                    <td className="table-cell">
                      {l.ha_capsula
                        ? <span className="badge-olive">✓ Sì</span>
                        : <span className="badge-amber">✗ No</span>
                      }
                    </td>
                    <td className="table-cell text-bark-500 text-xs">
                      {new Date(l.data_creazione).toLocaleString('it-IT')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Storico Operazioni */}
      {allOperazioni.length > 0 && (
        <div className="card">
          <h2 className="section-title flex items-center gap-2">
            <History className="w-5 h-5 text-bark-500" />
            Storico Operazioni
          </h2>
          <p className="text-sm text-bark-500 mb-3">
            Le operazioni attive possono essere annullate. L'annullamento ripristina materiali e vino.
          </p>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-bark-100">
                  <th className="table-header">Tipo</th>
                  <th className="table-header">Tipologia</th>
                  <th className="table-header">Quantità</th>
                  <th className="table-header">Capsula</th>
                  <th className="table-header">Stato</th>
                  <th className="table-header">Data</th>
                  <th className="table-header w-16"></th>
                </tr>
              </thead>
              <tbody>
                {allOperazioni.slice(0, 50).map(op => (
                  <tr key={op.id} className={`border-b border-bark-50 hover:bg-bark-50/50 ${
                    op.stato === 'ANNULLATA' ? 'opacity-50' : ''
                  }`}>
                    <td className="table-cell">
                      {op.tipo === 'CREA_SENZA_ETICHETTA' ? (
                        <span className="badge-amber">Senza etichetta</span>
                      ) : op.tipo === 'CREA_CON_ETICHETTA' ? (
                        <span className="badge-olive">Con etichetta</span>
                      ) : (
                        <span className="badge-wine">Associa etichetta</span>
                      )}
                    </td>
                    <td className="table-cell">
                      <div className="flex flex-col">
                        <span className="font-semibold text-bark-900 text-sm">
                          {op.tipologia_vino_nome}
                        </span>
                        {op.tipologia_vino_destinazione_nome && (
                          <span className="text-xs text-bark-500">
                            → {op.tipologia_vino_destinazione_nome}
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="table-cell font-semibold">{op.quantita.toLocaleString('it-IT')}</td>
                    <td className="table-cell">
                      {op.con_capsula
                        ? <span className="badge-olive">Sì</span>
                        : <span className="badge-amber">No</span>
                      }
                    </td>
                    <td className="table-cell">
                      {op.stato === 'ATTIVA' ? (
                        <span className="badge-olive">Attiva</span>
                      ) : (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold bg-red-100 text-red-700">Annullata</span>
                      )}
                    </td>
                    <td className="table-cell text-bark-500 text-xs">
                      {new Date(op.data).toLocaleString('it-IT')}
                    </td>
                    <td className="table-cell">
                      {op.stato === 'ATTIVA' && (
                        <button
                          onClick={() => handleAnnulla(op)}
                          className="p-1.5 rounded-lg hover:bg-red-50 text-bark-400 hover:text-red-500 transition-colors"
                          title="Annulla operazione"
                        >
                          <Undo2 className="w-4 h-4" />
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ─── MODAL: Crea SENZA etichetta ─── */}
      <Modal open={showSenza} onClose={() => setShowSenza(false)} title="Crea bottiglie senza etichetta" wide>
        <form onSubmit={handleCreaSenza} className="space-y-4">
          <div>
            <label className="label">Tipologia vino</label>
            <select className="select-field" required value={formSenza.tipologia_vino_id}
              onChange={e => setFormSenza({...formSenza, tipologia_vino_id: e.target.value})}>
              <option value="">Seleziona tipologia...</option>
              {tipologie.map(t => (
                <option key={t.id} value={t.id}>{t.famiglia_nome} — {t.silos_nome} ({t.tipo_bottiglia_nome})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Quantità bottiglie</label>
            <input type="number" min="1" className="input-field" required
              placeholder="es: 100"
              value={formSenza.quantita}
              onChange={e => setFormSenza({...formSenza, quantita: e.target.value})} />
          </div>
          <label className="flex items-center gap-3 cursor-pointer">
            <input type="checkbox" className="w-5 h-5 rounded border-bark-300 text-wine-600 focus:ring-wine-500"
              checked={formSenza.con_capsula}
              onChange={e => setFormSenza({...formSenza, con_capsula: e.target.checked})} />
            <span className="text-sm text-bark-800 font-medium">Applica capsula in questo step</span>
          </label>

          <MaterialPreview
            tipologie={tipologie}
            tipId={formSenza.tipologia_vino_id}
            qty={formSenza.quantita}
            conEtichetta={false}
            conCapsula={formSenza.con_capsula}
          />

          <div className="flex justify-end gap-3 pt-4 border-t border-bark-100">
            <button type="button" onClick={() => setShowSenza(false)} className="btn-secondary">Annulla</button>
            <button type="submit" disabled={submitting} className="btn-warning">
              {submitting ? 'Creazione...' : 'Crea senza etichetta'}
            </button>
          </div>
        </form>
      </Modal>

      {/* ─── MODAL: Crea CON etichetta ─── */}
      <Modal open={showCon} onClose={() => setShowCon(false)} title="Crea bottiglie con etichetta" wide>
        <form onSubmit={handleCreaCon} className="space-y-4">
          <div>
            <label className="label">Tipologia vino</label>
            <select className="select-field" required value={formCon.tipologia_vino_id}
              onChange={e => setFormCon({...formCon, tipologia_vino_id: e.target.value})}>
              <option value="">Seleziona tipologia...</option>
              {tipologie.map(t => (
                <option key={t.id} value={t.id}>{t.famiglia_nome} — {t.silos_nome} ({t.tipo_bottiglia_nome})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Quantità bottiglie</label>
            <input type="number" min="1" className="input-field" required
              placeholder="es: 200"
              value={formCon.quantita}
              onChange={e => setFormCon({...formCon, quantita: e.target.value})} />
          </div>
          <label className="flex items-center gap-3 cursor-pointer">
            <input type="checkbox" className="w-5 h-5 rounded border-bark-300 text-wine-600 focus:ring-wine-500"
              checked={formCon.con_capsula}
              onChange={e => setFormCon({...formCon, con_capsula: e.target.checked})} />
            <span className="text-sm text-bark-800 font-medium">Applica capsula</span>
          </label>

          <MaterialPreview
            tipologie={tipologie}
            tipId={formCon.tipologia_vino_id}
            qty={formCon.quantita}
            conEtichetta={true}
            conCapsula={formCon.con_capsula}
          />

          <div className="flex justify-end gap-3 pt-4 border-t border-bark-100">
            <button type="button" onClick={() => setShowCon(false)} className="btn-secondary">Annulla</button>
            <button type="submit" disabled={submitting} className="btn-primary">
              {submitting ? 'Creazione...' : 'Crea con etichetta'}
            </button>
          </div>
        </form>
      </Modal>

      {/* ─── MODAL: Associa etichetta ─── */}
      <Modal open={showAssocia} onClose={() => setShowAssocia(false)} title="Associa etichetta a bottiglie esistenti" wide>
        <form onSubmit={handleAssocia} className="space-y-4">
          <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 text-sm text-amber-800">
            <p className="font-semibold flex items-center gap-2">
              <AlertTriangle className="w-4 h-4" />
              Prendi bottiglie senza etichetta da una tipologia e applica l'etichetta di un'altra tipologia (anche diversa).
            </p>
            <p className="mt-1 text-amber-700">
              Puoi riutilizzare bottiglie per vini diversi cambiando solo l'etichetta.
            </p>
          </div>

          <div>
            <label className="label">Tipologia origine (bottiglie senza etichetta)</label>
            <select className="select-field" required value={formAssocia.tipologia_vino_origine_id}
              onChange={e => setFormAssocia({...formAssocia, tipologia_vino_origine_id: e.target.value, origine_capsula: '', quantita: ''})}>
              <option value="">Seleziona tipologia di partenza...</option>
              {/* Solo tipologie con bottiglie senza etichetta */}
              {[...new Set(senzaEtichetta.map(s => s.tipologia_vino__id))].map(tipId => {
                const info = senzaEtichetta.find(s => s.tipologia_vino__id === tipId);
                const tot = senzaEtichetta
                  .filter(s => s.tipologia_vino__id === tipId)
                  .reduce((sum, s) => sum + s.totale, 0);
                return (
                  <option key={tipId} value={tipId}>
                    {info.tipologia_vino__silos__famiglia__nome} — {info.tipologia_vino__silos__nome} ({info.tipologia_vino__tipo_bottiglia__nome}) ({tot} disponibili)
                  </option>
                );
              })}
            </select>
          </div>

          {/* Scelta esplicita dello stock di partenza */}
          {formAssocia.tipologia_vino_origine_id && (() => {
            const dispSenzaCapsula = selectedAssociaTip
              .filter(s => !s.ha_capsula)
              .reduce((sum, s) => sum + s.totale, 0);
            const dispConCapsula = selectedAssociaTip
              .filter(s => s.ha_capsula)
              .reduce((sum, s) => sum + s.totale, 0);

            return (
              <div>
                <label className="label">Da quali bottiglie partire</label>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {/* Card: bottiglie CON capsula */}
                  <label className={`cursor-pointer rounded-xl border-2 p-4 transition-all
                    ${formAssocia.origine_capsula === 'CON'
                      ? 'border-wine-600 bg-wine-50'
                      : dispConCapsula === 0
                        ? 'border-bark-100 bg-bark-50/50 opacity-50 cursor-not-allowed'
                        : 'border-bark-200 hover:border-wine-300 bg-white'
                    }`}>
                    <input type="radio" name="origine_capsula" value="CON"
                      className="sr-only"
                      disabled={dispConCapsula === 0}
                      checked={formAssocia.origine_capsula === 'CON'}
                      onChange={e => setFormAssocia({...formAssocia, origine_capsula: e.target.value, quantita: ''})} />
                    <div className="flex items-start gap-3">
                      <div className={`mt-1 w-4 h-4 rounded-full border-2 flex items-center justify-center
                        ${formAssocia.origine_capsula === 'CON' ? 'border-wine-600' : 'border-bark-300'}`}>
                        {formAssocia.origine_capsula === 'CON' && (
                          <div className="w-2 h-2 rounded-full bg-wine-600" />
                        )}
                      </div>
                      <div className="flex-1">
                        <p className="font-semibold text-bark-900">Bottiglie già con capsula</p>
                        <p className="text-xs text-bark-500 mt-0.5">Applica solo l'etichetta</p>
                        <p className="mt-2 text-lg font-display font-bold text-wine-700">
                          {dispConCapsula.toLocaleString('it-IT')}
                        </p>
                        <p className="text-xs text-bark-500">disponibili</p>
                      </div>
                    </div>
                  </label>

                  {/* Card: bottiglie SENZA capsula */}
                  <label className={`cursor-pointer rounded-xl border-2 p-4 transition-all
                    ${formAssocia.origine_capsula === 'SENZA'
                      ? 'border-wine-600 bg-wine-50'
                      : dispSenzaCapsula === 0
                        ? 'border-bark-100 bg-bark-50/50 opacity-50 cursor-not-allowed'
                        : 'border-bark-200 hover:border-wine-300 bg-white'
                    }`}>
                    <input type="radio" name="origine_capsula" value="SENZA"
                      className="sr-only"
                      disabled={dispSenzaCapsula === 0}
                      checked={formAssocia.origine_capsula === 'SENZA'}
                      onChange={e => setFormAssocia({...formAssocia, origine_capsula: e.target.value, quantita: ''})} />
                    <div className="flex items-start gap-3">
                      <div className={`mt-1 w-4 h-4 rounded-full border-2 flex items-center justify-center
                        ${formAssocia.origine_capsula === 'SENZA' ? 'border-wine-600' : 'border-bark-300'}`}>
                        {formAssocia.origine_capsula === 'SENZA' && (
                          <div className="w-2 h-2 rounded-full bg-wine-600" />
                        )}
                      </div>
                      <div className="flex-1">
                        <p className="font-semibold text-bark-900">Bottiglie senza capsula</p>
                        <p className="text-xs text-bark-500 mt-0.5">Applica etichetta + capsula</p>
                        <p className="mt-2 text-lg font-display font-bold text-wine-700">
                          {dispSenzaCapsula.toLocaleString('it-IT')}
                        </p>
                        <p className="text-xs text-bark-500">disponibili</p>
                      </div>
                    </div>
                  </label>
                </div>
              </div>
            );
          })()}

          <div>
            <label className="label">Tipologia destinazione (etichetta da applicare)</label>
            <select className="select-field" required value={formAssocia.tipologia_vino_destinazione_id}
              onChange={e => setFormAssocia({...formAssocia, tipologia_vino_destinazione_id: e.target.value})}>
              <option value="">Seleziona etichetta da applicare...</option>
              {tipologie.map(t => (
                <option key={t.id} value={t.id}>
                  {t.famiglia_nome} — {t.silos_nome} ({t.tipo_bottiglia_nome}, etichetta: {t.tipo_etichetta_nome})
                </option>
              ))}
            </select>
          </div>

          {/* Quantità: disabilitata finché non hai scelto lo stock */}
          {(() => {
            const maxStock = formAssocia.origine_capsula === 'CON'
              ? selectedAssociaTip.filter(s => s.ha_capsula).reduce((sum, s) => sum + s.totale, 0)
              : formAssocia.origine_capsula === 'SENZA'
                ? selectedAssociaTip.filter(s => !s.ha_capsula).reduce((sum, s) => sum + s.totale, 0)
                : 0;
            return (
              <div>
                <label className="label">Quantità da etichettare</label>
                <input type="number" min="1" max={maxStock || undefined}
                  className="input-field" required
                  disabled={!formAssocia.origine_capsula}
                  placeholder={formAssocia.origine_capsula ? `max ${maxStock}` : 'Seleziona prima lo stock di partenza'}
                  value={formAssocia.quantita}
                  onChange={e => setFormAssocia({...formAssocia, quantita: e.target.value})} />
              </div>
            );
          })()}

          {/* Riepilogo materiali da scalare */}
          {formAssocia.origine_capsula && formAssocia.tipologia_vino_destinazione_id && formAssocia.quantita && (() => {
            const tipDest = tipologie.find(t => t.id === Number(formAssocia.tipologia_vino_destinazione_id));
            const q = Number(formAssocia.quantita) || 0;
            const capsuleNecessarie = formAssocia.origine_capsula === 'SENZA' ? q : 0;
            // Il cartone si prende qui, non all'imbottigliamento: è ora che la
            // bottiglia diventa finita e quindi incartonabile.
            const capCartone = tipDest?.tipo_cartone_capacita || 1;
            const cartoniNecessari = Math.ceil(q / capCartone);
            return (
              <div className="bg-bark-50 rounded-lg p-3 text-sm space-y-1.5">
                <p className="font-semibold text-bark-700 text-xs uppercase tracking-wider">Riepilogo materiali da scalare</p>
                <div className="flex justify-between">
                  <span className="text-bark-600">Etichette ({tipDest?.tipo_etichetta_nome})</span>
                  <span className="font-bold text-bark-900">{q.toLocaleString('it-IT')}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-bark-600">Cartoni ({tipDest?.tipo_cartone_nome}, {capCartone}/cad)</span>
                  <span className="font-bold text-bark-900">{cartoniNecessari.toLocaleString('it-IT')}</span>
                </div>
                {capsuleNecessarie > 0 && (
                  <div className="flex justify-between">
                    <span className="text-bark-600">Capsule ({tipDest?.tipo_capsula_nome})</span>
                    <span className="font-bold text-bark-900">{capsuleNecessarie.toLocaleString('it-IT')}</span>
                  </div>
                )}
                {capsuleNecessarie === 0 && (
                  <p className="text-xs text-olive-700 bg-olive-50 px-2 py-1 rounded mt-1">
                    ℹ️ Nessuna capsula scalata (le bottiglie ne hanno già una)
                  </p>
                )}
              </div>
            );
          })()}

          <div className="flex justify-end gap-3 pt-4 border-t border-bark-100">
            <button type="button" onClick={() => setShowAssocia(false)} className="btn-secondary">Annulla</button>
            <button type="submit" disabled={submitting || !formAssocia.origine_capsula} className="btn-success">
              {submitting ? 'Associazione...' : 'Associa Etichetta'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
