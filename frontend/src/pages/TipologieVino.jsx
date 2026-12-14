import React, { useEffect, useState } from 'react';
import toast from 'react-hot-toast';
import { Plus, Wine, Trash2, Droplets, Edit3 } from 'lucide-react';
import Modal from '../components/Modal';
import { useConfirm } from '../components/ConfirmDialog';
import {
  famiglie as famiglieApi,
  silos as silosApi,
  tipologieVino,
  tipoCartone, tipoTappo, tipoBottiglia,
  tipoEtichetta, tipoCapsula, tipoCestello,
} from '../api/client';

/**
 * Componente riutilizzabile per gestire Famiglie e Tipologie Vino.
 *
 * Prop:
 *   - embedded (bool): se true, NON mostra il titolo della pagina (utile quando
 *     è renderizzato dentro una tab di Configurazione).
 */
export function TipologieVinoContent({ embedded = false }) {
  const confirm = useConfirm();
  const [tipologie, setTipologie] = useState([]);
  const [famiglieList, setFamiglieList] = useState([]);
  const [silosList, setSilosList] = useState([]);
  const [materiali, setMateriali] = useState({});
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [showFamigliaModal, setShowFamigliaModal] = useState(false);
  const [showSilosModal, setShowSilosModal] = useState(false);

  const [editingId, setEditingId] = useState(null);
  const [editingFamigliaId, setEditingFamigliaId] = useState(null);
  const [editingSilosId, setEditingSilosId] = useState(null);

  const emptyForm = {
    silos: '',
    tipo_cartone: '', tipo_tappo: '', tipo_bottiglia: '',
    tipo_etichetta: '', tipo_capsula: '', tipo_cestello: '',
    is_vde: false,
  };
  const [form, setForm] = useState(emptyForm);
  const [famigliaForm, setFamigliaForm] = useState({ nome: '', is_spumante: false });
  const [silosForm, setSilosForm] = useState({ famiglia: '', nome: '', quantita_litri: 0 });

  const loadAll = async () => {
    setLoading(true);
    try {
      const [tip, fam, sil, cart, tap, bot, eti, cap, ces] = await Promise.all([
        tipologieVino.list(),
        famiglieApi.list(),
        silosApi.list(),
        tipoCartone.list(),
        tipoTappo.list(),
        tipoBottiglia.list(),
        tipoEtichetta.list(),
        tipoCapsula.list(),
        tipoCestello.list(),
      ]);
      setTipologie(Array.isArray(tip) ? tip : tip.results || []);
      setFamiglieList(Array.isArray(fam) ? fam : fam.results || []);
      setSilosList(Array.isArray(sil) ? sil : sil.results || []);
      setMateriali({
        cartoni: Array.isArray(cart) ? cart : [],
        tappi: Array.isArray(tap) ? tap : [],
        bottiglie: Array.isArray(bot) ? bot : [],
        etichette: Array.isArray(eti) ? eti : [],
        capsule: Array.isArray(cap) ? cap : [],
        cestelli: Array.isArray(ces) ? ces : [],
      });
    } catch (e) {
      toast.error('Errore nel caricamento');
    }
    setLoading(false);
  };

  useEffect(() => { loadAll(); }, []);

  const selectedSilos = silosList.find(s => s.id === Number(form.silos));
  const isSpumante = selectedSilos?.famiglia_is_spumante || false;

  const openCreate = () => {
    setEditingId(null);
    setForm(emptyForm);
    setShowModal(true);
  };

  const openEdit = (t) => {
    setEditingId(t.id);
    setForm({
      silos: t.silos,
      tipo_cartone: t.tipo_cartone,
      tipo_tappo: t.tipo_tappo,
      tipo_bottiglia: t.tipo_bottiglia,
      tipo_etichetta: t.tipo_etichetta,
      tipo_capsula: t.tipo_capsula,
      tipo_cestello: t.tipo_cestello || '',
      is_vde: t.is_vde || false,
    });
    setShowModal(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        silos: Number(form.silos),
        tipo_cartone: Number(form.tipo_cartone),
        tipo_tappo: Number(form.tipo_tappo),
        tipo_bottiglia: Number(form.tipo_bottiglia),
        tipo_etichetta: Number(form.tipo_etichetta),
        tipo_capsula: Number(form.tipo_capsula),
        tipo_cestello: isSpumante ? Number(form.tipo_cestello) || null : null,
        is_vde: form.is_vde,
      };
      if (editingId) {
        await tipologieVino.update(editingId, payload);
        toast.success('Tipologia aggiornata!');
      } else {
        await tipologieVino.create(payload);
        toast.success('Tipologia creata!');
      }
      setShowModal(false);
      setForm(emptyForm);
      setEditingId(null);
      loadAll();
    } catch (e) {
      const msg = e.response?.data;
      toast.error(typeof msg === 'string' ? msg : JSON.stringify(msg) || 'Errore');
    }
  };

  const openCreateSilos = () => {
    setEditingSilosId(null);
    setSilosForm({ famiglia: '', nome: '', quantita_litri: 0 });
    setShowSilosModal(true);
  };

  const openEditSilos = (s) => {
    setEditingSilosId(s.id);
    setSilosForm({ famiglia: s.famiglia, nome: s.nome, quantita_litri: s.quantita_litri });
    setShowSilosModal(true);
  };

  const handleSilosSubmit = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        famiglia: Number(silosForm.famiglia),
        nome: silosForm.nome,
        quantita_litri: parseFloat(silosForm.quantita_litri) || 0,
      };
      if (editingSilosId) {
        await silosApi.update(editingSilosId, payload);
        toast.success('Silos aggiornato!');
      } else {
        await silosApi.create(payload);
        toast.success('Silos creato!');
      }
      setShowSilosModal(false);
      setSilosForm({ famiglia: '', nome: '', quantita_litri: 0 });
      setEditingSilosId(null);
      loadAll();
    } catch (e) {
      const msg = e.response?.data;
      toast.error(typeof msg === 'string' ? msg : JSON.stringify(msg) || 'Errore');
    }
  };

  const handleDeleteSilos = async (s) => {
    const ok = await confirm({
      title: 'Eliminare il silos?',
      message: `Stai per eliminare "${s.famiglia_nome} — ${s.nome}". Questa azione non può essere annullata.`,
      confirmLabel: 'Elimina',
      variant: 'danger',
    });
    if (!ok) return;
    try {
      await silosApi.delete(s.id);
      toast.success('Silos eliminato');
      loadAll();
    } catch (e) {
      toast.error('Impossibile eliminare: potrebbe essere in uso da una tipologia');
    }
  };

  const openCreateFamiglia = () => {
    setEditingFamigliaId(null);
    setFamigliaForm({ nome: '', is_spumante: false });
    setShowFamigliaModal(true);
  };

  const openEditFamiglia = (f) => {
    setEditingFamigliaId(f.id);
    setFamigliaForm({ nome: f.nome, is_spumante: f.is_spumante });
    setShowFamigliaModal(true);
  };

  const handleFamigliaSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingFamigliaId) {
        await famiglieApi.update(editingFamigliaId, famigliaForm);
        toast.success('Famiglia aggiornata!');
      } else {
        await famiglieApi.create(famigliaForm);
        toast.success('Famiglia creata!');
      }
      setShowFamigliaModal(false);
      setFamigliaForm({ nome: '', is_spumante: false });
      setEditingFamigliaId(null);
      loadAll();
    } catch (e) {
      const msg = e.response?.data;
      toast.error(typeof msg === 'string' ? msg : JSON.stringify(msg) || 'Errore');
    }
  };

  const handleDelete = async (t) => {
    const ok = await confirm({
      title: 'Eliminare la tipologia?',
      message: `Stai per eliminare "${t.famiglia_nome} — ${t.silos_nome} (${t.tipo_bottiglia_nome})". Questa azione non può essere annullata.`,
      confirmLabel: 'Elimina',
      variant: 'danger',
    });
    if (!ok) return;
    try {
      await tipologieVino.delete(t.id);
      toast.success('Tipologia eliminata');
      loadAll();
    } catch (e) {
      toast.error('Impossibile eliminare: potrebbe essere in uso');
    }
  };

  const handleDeleteFamiglia = async (f) => {
    const ok = await confirm({
      title: 'Eliminare la famiglia?',
      message: `Stai per eliminare la famiglia "${f.nome}". Verranno eliminate anche tutte le tipologie associate. Questa azione non può essere annullata.`,
      confirmLabel: 'Elimina',
      variant: 'danger',
    });
    if (!ok) return;
    try {
      await famiglieApi.delete(f.id);
      toast.success('Famiglia eliminata');
      loadAll();
    } catch (e) {
      toast.error('Impossibile eliminare: ci sono tipologie associate');
    }
  };

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <div className="w-8 h-8 border-3 border-wine-300 border-t-wine-700 rounded-full animate-spin" />
    </div>
  );

  const tipologiePerSilos = {};
  tipologie.forEach(t => {
    if (!tipologiePerSilos[t.silos]) tipologiePerSilos[t.silos] = [];
    tipologiePerSilos[t.silos].push(t);
  });

  return (
    <div className="space-y-6">
      {/* Header — visibile solo se NON è embedded */}
      {!embedded && (
        <div className="flex items-center justify-between">
          <div>
            <h1 className="page-title">Tipologie Vino</h1>
            <p className="text-bark-500">Gestisci silos, tipologie di vino e i materiali associati</p>
          </div>
          <div className="flex gap-3">
            <button onClick={openCreateFamiglia} className="btn-secondary flex items-center gap-2">
              <Plus className="w-4 h-4" /> Nuova Famiglia
            </button>
            <button onClick={openCreateSilos} className="btn-secondary flex items-center gap-2">
              <Plus className="w-4 h-4" /> Nuovo Silos
            </button>
            <button onClick={openCreate} className="btn-primary flex items-center gap-2">
              <Plus className="w-4 h-4" /> Nuova Tipologia
            </button>
          </div>
        </div>
      )}

      {/* In modalità embedded, mettiamo i pulsanti in alto alla card */}
      {embedded && (
        <div className="flex justify-end gap-3">
          <button onClick={openCreateFamiglia} className="btn-secondary flex items-center gap-2">
            <Plus className="w-4 h-4" /> Nuova Famiglia
          </button>
          <button onClick={openCreateSilos} className="btn-secondary flex items-center gap-2">
            <Plus className="w-4 h-4" /> Nuovo Silos
          </button>
          <button onClick={openCreate} className="btn-primary flex items-center gap-2">
            <Plus className="w-4 h-4" /> Nuova Tipologia
          </button>
        </div>
      )}

      <div className="card">
        <h2 className="section-title">Famiglie</h2>
        {famiglieList.length === 0 ? (
          <p className="text-bark-400 text-sm">Nessuna famiglia creata.</p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {famiglieList.map(f => (
              <div key={f.id} className="group flex items-center gap-2 px-3 py-2 rounded-lg bg-bark-50 border border-bark-100">
                <span className="font-medium text-bark-800">{f.nome}</span>
                {f.is_spumante && <span className="badge-wine text-xs">Spumante</span>}
                <button onClick={() => openEditFamiglia(f)}
                  className="p-1 rounded hover:bg-white text-bark-400 hover:text-wine-600 transition-colors"
                  title="Modifica">
                  <Edit3 className="w-3.5 h-3.5" />
                </button>
                <button onClick={() => handleDeleteFamiglia(f)}
                  className="p-1 rounded hover:bg-white text-bark-400 hover:text-red-500 transition-colors"
                  title="Elimina">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="card">
        <h2 className="section-title">Silos</h2>
        {silosList.length === 0 ? (
          <p className="text-bark-400 text-sm">Nessun silos creato. Crea prima le famiglie, poi i silos.</p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {silosList.map(s => (
              <div key={s.id} className="group flex items-center gap-2 px-3 py-2 rounded-lg bg-bark-50 border border-bark-100">
                <span className="font-medium text-bark-800">{s.famiglia_nome} — {s.nome}</span>
                <span className="flex items-center gap-1 text-sm text-wine-700">
                  <Droplets className="w-3.5 h-3.5" />
                  {parseFloat(s.quantita_litri).toLocaleString('it-IT')} L
                </span>
                <button onClick={() => openEditSilos(s)}
                  className="p-1 rounded hover:bg-white text-bark-400 hover:text-wine-600 transition-colors"
                  title="Modifica">
                  <Edit3 className="w-3.5 h-3.5" />
                </button>
                <button onClick={() => handleDeleteSilos(s)}
                  className="p-1 rounded hover:bg-white text-bark-400 hover:text-red-500 transition-colors"
                  title="Elimina">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {silosList.length === 0 ? (
        <div className="card text-center py-12">
          <Wine className="w-12 h-12 text-bark-300 mx-auto mb-3" />
          <p className="text-bark-500">Nessuna tipologia di vino configurata.</p>
          <p className="text-bark-400 text-sm mt-1">Crea prima le famiglie, poi i silos e infine le tipologie.</p>
        </div>
      ) : (
        silosList.map(s => {
          const items = tipologiePerSilos[s.id] || [];
          return (
            <div key={s.id} className="card animate-fade-in">
              <h2 className="section-title flex items-center gap-2">
                <Wine className="w-5 h-5 text-wine-600" />
                {s.famiglia_nome} — {s.nome}
                {s.famiglia_is_spumante && (
                  <span className="badge-wine ml-2">Spumante</span>
                )}
                <span className="flex items-center gap-1 text-sm font-normal text-wine-700 ml-2">
                  <Droplets className="w-3.5 h-3.5" />
                  {parseFloat(s.quantita_litri).toLocaleString('it-IT')} L
                </span>
              </h2>
              {items.length === 0 ? (
                <p className="text-bark-400 text-sm">Nessun formato di imbottigliamento per questo silos.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b border-bark-100">
                        <th className="table-header">Bottiglia</th>
                        <th className="table-header">Tappo</th>
                        <th className="table-header">Etichetta</th>
                        <th className="table-header">Capsula</th>
                        <th className="table-header">Cartone</th>
                        {s.famiglia_is_spumante && <th className="table-header">Cestello</th>}
                        <th className="table-header w-24">Azioni</th>
                      </tr>
                    </thead>
                    <tbody>
                      {items.map(t => (
                        <tr key={t.id} className="border-b border-bark-50 hover:bg-bark-50/50 transition-colors">
                          <td className="table-cell font-semibold text-bark-900">
                            {t.tipo_bottiglia_nome}
                            {t.is_vde && <span className="badge-wine ml-2">VDE</span>}
                          </td>
                          <td className="table-cell text-bark-600">{t.tipo_tappo_nome}</td>
                          <td className="table-cell text-bark-600">{t.tipo_etichetta_nome}</td>
                          <td className="table-cell text-bark-600">{t.tipo_capsula_nome}</td>
                          <td className="table-cell text-bark-600">{t.tipo_cartone_nome}</td>
                          {s.famiglia_is_spumante && (
                            <td className="table-cell text-bark-600">{t.tipo_cestello_nome || '—'}</td>
                          )}
                          <td className="table-cell">
                            <div className="flex gap-1">
                              <button onClick={() => openEdit(t)}
                                className="p-1.5 rounded-lg hover:bg-wine-50 text-bark-400 hover:text-wine-600 transition-colors"
                                title="Modifica">
                                <Edit3 className="w-4 h-4" />
                              </button>
                              <button onClick={() => handleDelete(t)}
                                className="p-1.5 rounded-lg hover:bg-red-50 text-bark-400 hover:text-red-500 transition-colors"
                                title="Elimina">
                                <Trash2 className="w-4 h-4" />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          );
        })
      )}

      <Modal open={showModal} onClose={() => setShowModal(false)}
        title={editingId ? 'Modifica Tipologia' : 'Nuova Tipologia di Vino'} wide>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="label">Silos</label>
            <select className="select-field" required value={form.silos}
              onChange={e => setForm({...form, silos: e.target.value})}>
              <option value="">Seleziona...</option>
              {silosList.map(s => (
                <option key={s.id} value={s.id}>
                  {s.famiglia_nome} — {s.nome} ({parseFloat(s.quantita_litri).toLocaleString('it-IT')} L)
                </option>
              ))}
            </select>
            {silosList.length === 0 && (
              <p className="text-xs text-bark-400 mt-1">Nessun silos disponibile: creane uno prima con "Nuovo Silos".</p>
            )}
          </div>

          <hr className="border-bark-100" />
          <p className="text-sm font-semibold text-bark-600 uppercase tracking-wider">Materiali associati</p>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Tipo bottiglia</label>
              <select className="select-field" required value={form.tipo_bottiglia}
                onChange={e => setForm({...form, tipo_bottiglia: e.target.value})}>
                <option value="">Seleziona...</option>
                {(materiali.bottiglie || []).map(b => (
                  <option key={b.id} value={b.id}>{b.nome} ({b.capacita_litri}L)</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Tipo tappo</label>
              <select className="select-field" required value={form.tipo_tappo}
                onChange={e => setForm({...form, tipo_tappo: e.target.value})}>
                <option value="">Seleziona...</option>
                {(materiali.tappi || []).map(t => (
                  <option key={t.id} value={t.id}>{t.nome}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Tipo etichetta</label>
              <select className="select-field" required value={form.tipo_etichetta}
                onChange={e => setForm({...form, tipo_etichetta: e.target.value})}>
                <option value="">Seleziona...</option>
                {(materiali.etichette || []).map(e2 => (
                  <option key={e2.id} value={e2.id}>{e2.nome}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Tipo capsula</label>
              <select className="select-field" required value={form.tipo_capsula}
                onChange={e => setForm({...form, tipo_capsula: e.target.value})}>
                <option value="">Seleziona...</option>
                {(materiali.capsule || []).map(c => (
                  <option key={c.id} value={c.id}>{c.nome}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Tipo cartone</label>
              <select className="select-field" required value={form.tipo_cartone}
                onChange={e => setForm({...form, tipo_cartone: e.target.value})}>
                <option value="">Seleziona...</option>
                {(materiali.cartoni || []).map(c => (
                  <option key={c.id} value={c.id}>{c.nome} ({c.capacita_bottiglie} bott.)</option>
                ))}
              </select>
            </div>
            {isSpumante && (
              <div>
                <label className="label">Tipo cestello</label>
                <select className="select-field" value={form.tipo_cestello}
                  onChange={e => setForm({...form, tipo_cestello: e.target.value})}>
                  <option value="">Seleziona...</option>
                  {(materiali.cestelli || []).map(c => (
                    <option key={c.id} value={c.id}>{c.nome}</option>
                  ))}
                </select>
              </div>
            )}
          </div>

          <hr className="border-bark-100" />
          <label className="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" checked={form.is_vde}
              onChange={e => setForm({...form, is_vde: e.target.checked})} />
            <span className="text-sm text-bark-700">
              Variante VDE (tappo anonimo, capsula/etichetta/cartone generici — per bottiglie destinate ad altre cantine)
            </span>
          </label>

          <div className="flex justify-end gap-3 pt-4 border-t border-bark-100">
            <button type="button" onClick={() => setShowModal(false)} className="btn-secondary">Annulla</button>
            <button type="submit" className="btn-primary">
              {editingId ? 'Salva Modifiche' : 'Crea Tipologia'}
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={showFamigliaModal} onClose={() => setShowFamigliaModal(false)}
        title={editingFamigliaId ? 'Modifica Famiglia' : 'Nuova Famiglia'}>
        <form onSubmit={handleFamigliaSubmit} className="space-y-4">
          <div>
            <label className="label">Nome famiglia</label>
            <input className="input-field" required placeholder="es: Etna DOC, Contrade..."
              value={famigliaForm.nome} onChange={e => setFamigliaForm({...famigliaForm, nome: e.target.value})} />
          </div>
          <label className="flex items-center gap-3 cursor-pointer">
            <input type="checkbox" className="w-5 h-5 rounded border-bark-300 text-wine-600 focus:ring-wine-500"
              checked={famigliaForm.is_spumante}
              onChange={e => setFamigliaForm({...famigliaForm, is_spumante: e.target.checked})} />
            <span className="text-sm text-bark-800 font-medium">È uno spumante (richiede cestello)</span>
          </label>
          <div className="flex justify-end gap-3 pt-4 border-t border-bark-100">
            <button type="button" onClick={() => setShowFamigliaModal(false)} className="btn-secondary">Annulla</button>
            <button type="submit" className="btn-primary">
              {editingFamigliaId ? 'Salva Modifiche' : 'Crea Famiglia'}
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={showSilosModal} onClose={() => setShowSilosModal(false)}
        title={editingSilosId ? 'Modifica Silos' : 'Nuovo Silos'}>
        <form onSubmit={handleSilosSubmit} className="space-y-4">
          <div>
            <label className="label">Famiglia</label>
            <select className="select-field" required value={silosForm.famiglia}
              onChange={e => setSilosForm({...silosForm, famiglia: e.target.value})}>
              <option value="">Seleziona...</option>
              {famiglieList.map(f => (
                <option key={f.id} value={f.id}>
                  {f.nome} {f.is_spumante ? '(Spumante)' : ''}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Nome silos</label>
            <input className="input-field" required placeholder="es: Rosso, Brut Nature..."
              value={silosForm.nome} onChange={e => setSilosForm({...silosForm, nome: e.target.value})} />
          </div>
          <div>
            <label className="label">Quantità nel silos (litri)</label>
            <input type="number" step="0.01" min="0" className="input-field"
              value={silosForm.quantita_litri}
              onChange={e => setSilosForm({...silosForm, quantita_litri: e.target.value})} />
          </div>
          <div className="flex justify-end gap-3 pt-4 border-t border-bark-100">
            <button type="button" onClick={() => setShowSilosModal(false)} className="btn-secondary">Annulla</button>
            <button type="submit" className="btn-primary">
              {editingSilosId ? 'Salva Modifiche' : 'Crea Silos'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

// Export di default: usato come pagina stand-alone (compatibilità retro)
export default function TipologieVino() {
  return <TipologieVinoContent embedded={false} />;
}
