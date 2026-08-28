import React, { useEffect, useMemo, useRef, useState } from 'react';
import toast from 'react-hot-toast';
import {
  ShoppingCart, Plus, Edit3, XCircle, Trash2, Eye, Truck, CheckCircle2,
  Receipt, Tag as TagIcon, Wine, Gift, User, UserCog, RefreshCcw, PackageCheck,
  Send, Calendar, MapPin, CreditCard, FileText, Info, Percent, Download, Search,
} from 'lucide-react';
import { useConfirm } from '../components/ConfirmDialog';
import {
  ordini, clienti, agenti, tipoGadget, geografia,
  getBottiglieDisponibili,
} from '../api/client';

const TRAMITE_OPZIONI = [['AGENTE', 'Agente'], ['DIRETTO', 'Diretto'], ['DISTRIBUTORE', 'Distributore']];
const MERCATO_OPZIONI = [['ITALIA', 'Italia'], ['ESTERO', 'Estero']];
const METODO_PAGAMENTO_OPZIONI = [
  ['30GG', '30 gg'], ['60GG', '60 gg'], ['ANTICIPATO', 'Anticipato'], ['CONTRASSEGNO', 'Contrassegno'],
];
const GIORNI_SETTIMANA = [
  ['LUN', 'Lunedì'], ['MAR', 'Martedì'], ['MER', 'Mercoledì'], ['GIO', 'Giovedì'],
  ['VEN', 'Venerdì'], ['SAB', 'Sabato'], ['DOM', 'Domenica'],
];

const STATO_BADGE = {
  CONFERMATO: 'bg-olive-100 text-olive-800 border border-olive-200',
  ANNULLATO: 'bg-red-50 text-red-700 border border-red-200',
};

const fmtCurrency = (v) =>
  Number(v ?? 0).toLocaleString('it-IT', { style: 'currency', currency: 'EUR' });

const fmtDate = (d) => {
  if (!d) return '—';
  try {
    return new Date(d).toLocaleString('it-IT', {
      day: '2-digit', month: '2-digit', year: 'numeric',
      hour: '2-digit', minute: '2-digit',
    });
  } catch { return d; }
};

const fmtDateShort = (d) => {
  if (!d) return '—';
  try {
    return new Date(d).toLocaleDateString('it-IT', {
      day: '2-digit', month: '2-digit', year: 'numeric',
    });
  } catch { return d; }
};

export default function Ordini() {
  const confirm = useConfirm();
  const [loading, setLoading] = useState(true);
  const [ordiniList, setOrdiniList] = useState([]);
  const [filterStato, setFilterStato] = useState('');
  const [searchText, setSearchText] = useState('');
  const [filterFlag, setFilterFlag] = useState('');

  // Dataset condivisi per i form
  const [clientiList, setClientiList] = useState([]);
  const [agentiList, setAgentiList] = useState([]);
  const [gadgetList, setGadgetList] = useState([]);
  const [bottiglieDisponibili, setBottiglieDisponibili] = useState([]);

  // Modali
  const [showForm, setShowForm] = useState(false);
  const [editingOrdine, setEditingOrdine] = useState(null); // null = creazione, oggetto = modifica
  const [showDettaglio, setShowDettaglio] = useState(false);
  const [ordineDettaglio, setOrdineDettaglio] = useState(null);

  const loadOrdini = async () => {
    setLoading(true);
    try {
      const params = filterStato ? { stato: filterStato } : {};
      const res = await ordini.list(params);
      setOrdiniList(Array.isArray(res) ? res : res.results || []);
    } catch (e) {
      toast.error('Errore nel caricamento ordini');
    }
    setLoading(false);
  };

  const loadDatasets = async () => {
    try {
      const [c, a, g, b] = await Promise.all([
        clienti.list(),
        agenti.list(),
        tipoGadget.list(),
        getBottiglieDisponibili(),
      ]);
      setClientiList(Array.isArray(c) ? c : c.results || []);
      setAgentiList(Array.isArray(a) ? a : a.results || []);
      setGadgetList(Array.isArray(g) ? g : g.results || []);
      setBottiglieDisponibili(Array.isArray(b) ? b : b.results || []);
    } catch {
      toast.error('Errore nel caricamento dati');
    }
  };

  useEffect(() => { loadOrdini(); }, [filterStato]);
  useEffect(() => { loadDatasets(); }, []);

  const FLAG_CAMPO = {
    spediti: 'pacco_spedito', consegnati: 'pacco_arrivato',
    saldati: 'fattura_pagata', provvigioni: 'provvigione_pagata',
  };

  const ordiniFiltrati = useMemo(() => {
    let list = ordiniList;
    const q = searchText.trim().toLowerCase();
    if (q) {
      list = list.filter(o =>
        (o.cliente_label || '').toLowerCase().includes(q) ||
        (o.agente_label || '').toLowerCase().includes(q)
      );
    }
    if (filterFlag) {
      list = list.filter(o => !o[FLAG_CAMPO[filterFlag]]);
    }
    return list;
  }, [ordiniList, searchText, filterFlag]);

  const openCreate = async () => {
    await loadDatasets();
    setEditingOrdine(null);
    setShowForm(true);
  };

  const openEdit = async (ord) => {
    await loadDatasets();
    setEditingOrdine(ord);
    setShowForm(true);
  };

  const openDettaglio = async (id) => {
    try {
      const o = await ordini.retrieve(id);
      setOrdineDettaglio(o);
      setShowDettaglio(true);
    } catch {
      toast.error('Errore nel caricamento ordine');
    }
  };

  const handleAnnulla = async (ord) => {
    const ok = await confirm({
      title: `Annullare ordine #${ord.numero}?`,
      message: `Le bottiglie e i gadget verranno automaticamente ripristinati in magazzino. L'ordine resterà visibile nello storico con stato "Annullato".`,
      confirmLabel: 'Annulla ordine',
      variant: 'warning',
    });
    if (!ok) return;
    try {
      await ordini.annulla(ord.id);
      toast.success(`Ordine #${ord.numero} annullato. Magazzino ripristinato.`);
      loadOrdini();
    } catch (e) {
      const msg = e.response?.data?.error || JSON.stringify(e.response?.data);
      toast.error(msg || "Errore nell'annullamento");
    }
  };

  const handleRipristina = async (ord) => {
    const ok = await confirm({
      title: `Ripristinare ordine #${ord.numero}?`,
      message: `L'ordine tornerà CONFERMATO e le bottiglie/gadget verranno nuovamente scalate dal magazzino. L'operazione fallirà se non c'è disponibilità sufficiente.`,
      confirmLabel: 'Ripristina',
      variant: 'info',
    });
    if (!ok) return;
    try {
      await ordini.ripristina(ord.id);
      toast.success(`Ordine #${ord.numero} ripristinato`);
      loadOrdini();
    } catch (e) {
      const errs = e.response?.data?.errors;
      if (Array.isArray(errs)) {
        toast.error(errs.join('\n'), { duration: 6000 });
      } else {
        toast.error(e.response?.data?.error || 'Errore nel ripristino');
      }
    }
  };

  const handleDelete = async (ord) => {
    const ok = await confirm({
      title: `Eliminare ordine #${ord.numero}?`,
      message: `${ord.stato === 'CONFERMATO'
        ? 'Le bottiglie e i gadget verranno ripristinati in magazzino, poi l\'ordine sarà eliminato in modo definitivo.'
        : 'L\'ordine verrà eliminato in modo definitivo dallo storico.'}\n\nQuesta operazione non può essere annullata.`,
      confirmLabel: 'Elimina definitivamente',
      variant: 'danger',
    });
    if (!ok) return;
    try {
      await ordini.delete(ord.id);
      toast.success(`Ordine #${ord.numero} eliminato`);
      loadOrdini();
    } catch (e) {
      toast.error("Errore nell'eliminazione");
    }
  };

  // Quick toggle dei flag (tracking, pacco arrivato, fattura pagata) dalla lista
  const handleQuickToggle = async (ord, campo) => {
    try {
      await ordini.update(ord.id, { [campo]: !ord[campo] });
      loadOrdini();
    } catch {
      toast.error('Errore aggiornamento');
    }
  };

  const handleGeneraPdf = (ord) => {
    window.open(ordini.pdfUrl(ord.id), '_blank');
  };

  const handleGeneraPdfDdt = (ord) => {
    window.open(ordini.pdfDdtUrl(ord.id), '_blank');
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="page-title flex items-center gap-3">
            <ShoppingCart className="w-8 h-8 text-wine-600" />
            Ordini
          </h1>
          <p className="text-bark-500">Crea, modifica e gestisci gli ordini clienti</p>
        </div>
        <div className="flex gap-3">
          <button onClick={loadOrdini} className="btn-secondary flex items-center gap-2" title="Ricarica">
            <RefreshCcw className="w-4 h-4" />
          </button>
          <button onClick={openCreate} className="btn-primary flex items-center gap-2">
            <Plus className="w-4 h-4" /> Nuovo Ordine
          </button>
        </div>
      </div>

      {/* Filtri */}
      <div className="flex gap-1 bg-bark-100 rounded-xl p-1 w-fit">
        {[
          { v: '', l: 'Tutti' },
          { v: 'CONFERMATO', l: 'Confermati' },
          { v: 'ANNULLATO', l: 'Annullati' },
        ].map(o => (
          <button key={o.v} onClick={() => setFilterStato(o.v)}
            className={`px-4 py-2 rounded-lg text-sm font-semibold transition-all ${
              filterStato === o.v ? 'bg-white text-bark-900 shadow-sm' : 'text-bark-500 hover:text-bark-700'
            }`}>
            {o.l}
          </button>
        ))}
      </div>

      {/* Ricerca cliente / agente */}
      <div className="relative w-full max-w-sm">
        <Search className="w-4 h-4 text-bark-400 absolute left-3 top-1/2 -translate-y-1/2" />
        <input type="text" placeholder="Cerca per cliente o agente..."
          className="input-field pl-9"
          value={searchText} onChange={e => setSearchText(e.target.value)} />
      </div>

      {/* Filtro spedizione / pagamento */}
      <div className="flex gap-1 bg-bark-100 rounded-xl p-1 w-fit flex-wrap">
        {[
          { v: '', l: 'Tutti' },
          { v: 'spediti', l: 'Non spediti' },
          { v: 'consegnati', l: 'Non consegnati' },
          { v: 'saldati', l: 'Non saldati' },
          { v: 'provvigioni', l: 'Provvigioni non pagate' },
        ].map(o => (
          <button key={o.v} onClick={() => setFilterFlag(o.v)}
            className={`px-4 py-2 rounded-lg text-sm font-semibold transition-all ${
              filterFlag === o.v ? 'bg-white text-bark-900 shadow-sm' : 'text-bark-500 hover:text-bark-700'
            }`}>
            {o.l}
          </button>
        ))}
      </div>

      <div className="card">
        {loading ? (
          <div className="flex items-center justify-center h-32">
            <div className="w-8 h-8 border-3 border-wine-300 border-t-wine-700 rounded-full animate-spin" />
          </div>
        ) : ordiniList.length === 0 ? (
          <div className="text-center py-12">
            <ShoppingCart className="w-12 h-12 text-bark-300 mx-auto mb-3" />
            <p className="text-bark-500">Nessun ordine presente.</p>
            <p className="text-bark-400 text-sm mt-1">Clicca "Nuovo Ordine" per crearne uno.</p>
          </div>
        ) : ordiniFiltrati.length === 0 ? (
          <div className="text-center py-12">
            <Search className="w-12 h-12 text-bark-300 mx-auto mb-3" />
            <p className="text-bark-500">Nessun ordine corrisponde alla ricerca/filtro.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-bark-100">
                  <th className="table-header">#</th>
                  <th className="table-header">Data</th>
                  <th className="table-header">Cliente</th>
                  <th className="table-header">Agente</th>
                  <th className="table-header text-right">Tot. bottiglie</th>
                  <th className="table-header text-right">Totale con IVA</th>
                  <th className="table-header">Stato</th>
                  <th className="table-header text-center">Spedizione</th>
                  <th className="table-header text-center">Pagamento</th>
                  <th className="table-header w-32">Azioni</th>
                </tr>
              </thead>
              <tbody>
                {ordiniFiltrati.map(ord => (
                  <React.Fragment key={ord.id}>
                    <tr className="border-b border-bark-50 hover:bg-bark-50/50 transition-colors">
                      <td className="table-cell font-bold text-bark-900">#{ord.numero}</td>
                      <td className="table-cell text-bark-600">{fmtDateShort(ord.data)}</td>
                      <td className="table-cell font-semibold text-bark-900">{ord.cliente_label || '—'}</td>
                      <td className="table-cell text-bark-600">{ord.agente_label || <span className="text-bark-300">—</span>}</td>
                      <td className="table-cell text-right text-bark-600">{ord.qta_totale}</td>
                      <td className="table-cell text-right font-display font-bold text-wine-700">
                        {fmtCurrency(ord.totale)}
                      </td>
                      <td className="table-cell">
                        <span className={`badge ${STATO_BADGE[ord.stato] || 'badge-amber'}`}>
                          {ord.stato_display || ord.stato}
                        </span>
                      </td>
                      <td className="table-cell text-center">
                        {ord.tracking_number && (
                          <span title={`Tracking: ${ord.tracking_number}`}
                            className="inline-flex items-center gap-1 text-xs text-bark-600 mb-1">
                            <Truck className="w-3.5 h-3.5" /> {ord.tracking_number.slice(0, 10)}
                          </span>
                        )}
                        <div className="flex items-center justify-center gap-1.5">
                          <ToggleIcon active={ord.pacco_spedito} icon={Send}
                            onClick={() => handleQuickToggle(ord, 'pacco_spedito')}
                            title={ord.pacco_spedito ? 'Merce inviata (clicca per annullare)' : 'Merce non inviata (clicca per segnare come inviata)'} />
                          <ToggleIcon active={ord.pacco_arrivato} icon={PackageCheck}
                            onClick={() => handleQuickToggle(ord, 'pacco_arrivato')}
                            title={ord.pacco_arrivato ? 'Consegnata (clicca per annullare)' : 'Non consegnata (clicca per segnare come consegnata)'} />
                        </div>
                      </td>
                      <td className="table-cell text-center">
                        <div className="flex items-center justify-center gap-1.5">
                          <ToggleIcon active={ord.fattura_pagata} icon={Receipt}
                            onClick={() => handleQuickToggle(ord, 'fattura_pagata')}
                            title={ord.fattura_pagata ? 'Saldata (clicca per annullare)' : 'Non saldata (clicca per segnare come saldata)'} />
                          <ToggleIcon active={ord.provvigione_pagata} icon={Percent}
                            onClick={() => handleQuickToggle(ord, 'provvigione_pagata')}
                            title={ord.provvigione_pagata ? 'Provvigione pagata (clicca per annullare)' : 'Provvigione non pagata (clicca per segnare come pagata)'} />
                        </div>
                      </td>
                      <td className="table-cell">
                        <div className="flex gap-1">
                          <button onClick={() => openDettaglio(ord.id)}
                            className="p-1.5 rounded-lg hover:bg-bark-100 text-bark-500 hover:text-bark-700 transition-colors"
                            title="Visualizza dettaglio">
                            <Eye className="w-4 h-4" />
                          </button>
                          <button onClick={() => openEdit(ord)}
                            className="p-1.5 rounded-lg hover:bg-wine-50 text-bark-400 hover:text-wine-600 transition-colors"
                            title="Modifica">
                            <Edit3 className="w-4 h-4" />
                          </button>
                          <button onClick={() => handleGeneraPdf(ord)}
                            className="p-1.5 rounded-lg hover:bg-bark-100 text-bark-400 hover:text-bark-700 transition-colors"
                            title="Genera PDF ordine">
                            <Download className="w-4 h-4" />
                          </button>
                          <button onClick={() => handleGeneraPdfDdt(ord)}
                            className="p-1.5 rounded-lg hover:bg-bark-100 text-bark-400 hover:text-bark-700 transition-colors"
                            title="Genera PDF di trasporto (DDT)">
                            <Truck className="w-4 h-4" />
                          </button>
                          {ord.stato === 'CONFERMATO' ? (
                            <button onClick={() => handleAnnulla(ord)}
                              className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg hover:bg-amber-50 text-bark-500 hover:text-amber-700 transition-colors text-xs font-semibold"
                              title="Annulla ordine (resta nello storico, ripristina magazzino)">
                              <XCircle className="w-4 h-4" />
                              <span>Annulla</span>
                            </button>
                          ) : (
                            <button onClick={() => handleRipristina(ord)}
                              className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg hover:bg-olive-50 text-bark-500 hover:text-olive-700 transition-colors text-xs font-semibold"
                              title="Ripristina ordine">
                              <CheckCircle2 className="w-4 h-4" />
                              <span>Ripristina</span>
                            </button>
                          )}
                          <button onClick={() => handleDelete(ord)}
                            className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg hover:bg-red-50 text-bark-500 hover:text-red-600 transition-colors text-xs font-semibold"
                            title="Elimina definitivamente">
                            <Trash2 className="w-4 h-4" />
                            <span>Elimina</span>
                          </button>
                        </div>
                      </td>
                    </tr>
                    {ord.note && (
                      <tr className="border-b border-bark-50 bg-bark-50/40">
                        <td colSpan={10} className="px-4 py-2 text-xs text-bark-600">
                          <span className="font-semibold text-bark-500">Note:</span> {ord.note}
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Modal Form Creazione/Modifica */}
      {showForm && (
        <OrdineForm
          editingOrdine={editingOrdine}
          clientiList={clientiList}
          agentiList={agentiList}
          gadgetList={gadgetList}
          bottiglieDisponibili={bottiglieDisponibili}
          onClose={() => setShowForm(false)}
          onSaved={() => {
            setShowForm(false);
            loadOrdini();
            loadDatasets();
          }}
        />
      )}

      {/* Modal Dettaglio */}
      {showDettaglio && ordineDettaglio && (
        <OrdineDettaglioModal
          ordine={ordineDettaglio}
          onClose={() => setShowDettaglio(false)}
        />
      )}
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────
//                          FORM CREAZIONE / MODIFICA
// ─────────────────────────────────────────────────────────────────────────

function OrdineForm({ editingOrdine, clientiList, agentiList, gadgetList, bottiglieDisponibili, onClose, onSaved }) {
  const isEdit = !!editingOrdine;

  const [submitting, setSubmitting] = useState(false);
  const [clienteId, setClienteId] = useState(editingOrdine?.cliente ?? '');
  const [agenteId, setAgenteId] = useState(editingOrdine?.agente ?? '');

  const [form, setForm] = useState(() => ({
    data: editingOrdine?.data || new Date().toISOString().slice(0, 10),
    tramite: editingOrdine?.tramite || '',
    rating: editingOrdine?.rating || '',
    mercato: editingOrdine?.mercato || '',
    provincia: editingOrdine?.provincia || '',
    citta: editingOrdine?.citta || '',
    provincia_testo: editingOrdine?.provincia_testo || '',
    citta_testo: editingOrdine?.citta_testo || '',
    cap: editingOrdine?.cap || '',
    via: editingOrdine?.via || '',
    civico: editingOrdine?.civico || '',
    piva: editingOrdine?.piva || '',
    codice_univoco: editingOrdine?.codice_univoco || '',
    pec: editingOrdine?.pec || '',
    telefono_fatturazione: editingOrdine?.telefono_fatturazione || '',
    email: editingOrdine?.email || '',
    sped_provincia: editingOrdine?.sped_provincia || '',
    sped_citta: editingOrdine?.sped_citta || '',
    sped_provincia_testo: editingOrdine?.sped_provincia_testo || '',
    sped_citta_testo: editingOrdine?.sped_citta_testo || '',
    sped_cap: editingOrdine?.sped_cap || '',
    sped_via: editingOrdine?.sped_via || '',
    sped_civico: editingOrdine?.sped_civico || '',
    sped_referente: editingOrdine?.sped_referente || '',
    sped_telefono: editingOrdine?.sped_telefono || '',
    chiusura_settimanale: editingOrdine?.chiusura_settimanale || [],
    sconto_percentuale: editingOrdine?.sconto_percentuale ?? '0',
    aliquota_iva: editingOrdine?.aliquota_iva ?? '22',
    metodo_pagamento: editingOrdine?.metodo_pagamento || '',
    numero_fattura: editingOrdine?.numero_fattura || '',
    data_fattura: editingOrdine?.data_fattura || '',
    tracking_number: editingOrdine?.tracking_number || '',
    pacco_spedito: editingOrdine?.pacco_spedito ?? false,
    pacco_arrivato: editingOrdine?.pacco_arrivato ?? false,
    fattura_pagata: editingOrdine?.fattura_pagata ?? false,
    data_pagamento: editingOrdine?.data_pagamento || '',
    provvigione_pagata: editingOrdine?.provvigione_pagata ?? false,
    data_pagamento_provvigione: editingOrdine?.data_pagamento_provvigione || '',
    saldo_con_assegno: editingOrdine?.saldo_con_assegno ?? false,
    assegno_in_possesso: editingOrdine?.assegno_in_possesso ?? false,
    assegno_data: editingOrdine?.assegno_data || '',
    assegno_importo: editingOrdine?.assegno_importo ?? '',
    assegno_versato: editingOrdine?.assegno_versato ?? false,
    assegno_data_versamento: editingOrdine?.assegno_data_versamento || '',
    assegno_accreditato: editingOrdine?.assegno_accreditato ?? false,
    assegno_data_accredito: editingOrdine?.assegno_data_accredito || '',
    cassa_legno_1_5l: editingOrdine?.cassa_legno_1_5l ?? false,
    note: editingOrdine?.note || '',
  }));
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));

  // Se il saldo è con assegno, "Saldata" può diventare vera solo a incasso
  // avvenuto (l'assegno potrebbe essere rifiutato in banca) — stesso enforcement del backend.
  const saldabile = !form.saldo_con_assegno || form.assegno_accreditato;
  useEffect(() => {
    if (!saldabile && form.fattura_pagata) set('fattura_pagata', false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [saldabile]);

  // Righe bottiglie e gadget
  const [righeBott, setRigheBott] = useState(() => {
    if (editingOrdine?.righe_bottiglie?.length) {
      return editingOrdine.righe_bottiglie.map(r => ({
        tipologia_vino_id: r.tipologia_vino,
        ha_etichetta: r.ha_etichetta,
        ha_capsula: r.ha_capsula,
        omaggio: r.omaggio,
        quantita: r.quantita,
        prezzo_unitario: r.prezzo_unitario,
      }));
    }
    return [emptyRigaBott()];
  });

  // Il menu "Prodotto/Vino" mostra solo le tipologie con scorta disponibile
  // (bottiglieDisponibili). In modifica, se il magazzino per quella tipologia
  // è a zero (es. non ancora rifornito, o ordini importati da storico), la
  // riga già presente nell'ordine non troverebbe corrispondenza nel menu e
  // apparirebbe vuota: la aggiungiamo qui a parte, con disponibilità 0.
  const opzioniBottiglie = useMemo(() => {
    if (!editingOrdine?.righe_bottiglie?.length) return bottiglieDisponibili;
    const presenti = new Set(bottiglieDisponibili.map(b => `${b.tipologia_vino_id}|${b.ha_etichetta}|${b.ha_capsula}`));
    const extra = [];
    const viste = new Set();
    for (const r of editingOrdine.righe_bottiglie) {
      const key = `${r.tipologia_vino}|${r.ha_etichetta}|${r.ha_capsula}`;
      if (presenti.has(key) || viste.has(key)) continue;
      viste.add(key);
      // tipologia_vino_nome della riga include già "Famiglia — " in testa
      // (stesso formato di Silos.__str__): lo togliamo per restare coerenti
      // con la forma usata da bottiglie-disponibili (solo "Silos (Formato)").
      const prefisso = `${r.famiglia_nome} — `;
      const nomeSenzaFamiglia = r.tipologia_vino_nome?.startsWith(prefisso)
        ? r.tipologia_vino_nome.slice(prefisso.length)
        : r.tipologia_vino_nome;
      extra.push({
        tipologia_vino_id: r.tipologia_vino,
        tipologia_vino_nome: nomeSenzaFamiglia,
        famiglia_nome: r.famiglia_nome,
        tipo_cartone_nome: r.tipo_cartone_nome,
        ha_etichetta: r.ha_etichetta,
        ha_capsula: r.ha_capsula,
        quantita_totale: 0,
      });
    }
    return extra.length ? [...bottiglieDisponibili, ...extra] : bottiglieDisponibili;
  }, [bottiglieDisponibili, editingOrdine]);

  const [righeGad, setRigheGad] = useState(() => {
    if (editingOrdine?.righe_gadget?.length) {
      return editingOrdine.righe_gadget.map(r => ({
        tipo_gadget_id: r.tipo_gadget,
        quantita: r.quantita,
      }));
    }
    return [];
  });

  function emptyRigaBott() {
    return { tipologia_vino_id: '', ha_etichetta: true, ha_capsula: true, omaggio: false, quantita: 1, prezzo_unitario: '' };
  }
  function emptyRigaGadget() {
    return { tipo_gadget_id: '', quantita: 1 };
  }

  // Cliente e agente selezionati (per i dati auto-popolati)
  const clienteSel = useMemo(
    () => clientiList.find(c => String(c.id) === String(clienteId)),
    [clientiList, clienteId]
  );
  const agenteSel = useMemo(
    () => agentiList.find(a => String(a.id) === String(agenteId)),
    [agentiList, agenteId]
  );

  // Quando l'utente sceglie (o cambia) il cliente, recupera in automatico tutti i dati
  // dalla sua anagrafica (fatturazione + spedizione + agente). Restano poi modificabili
  // per il singolo ordine senza toccare l'anagrafica originale. Non scatta al primo
  // render, altrimenti sovrascriverebbe uno snapshot già salvato in modifica.
  const clienteFirstRun = useRef(true);
  useEffect(() => {
    if (clienteFirstRun.current) { clienteFirstRun.current = false; return; }
    if (!clienteSel) return;
    setAgenteId(clienteSel.agente ?? '');
    setForm(f => ({
      ...f,
      rating: clienteSel.rating || '',
      mercato: clienteSel.fatt_paese_nome === 'Italia' ? 'ITALIA' : (clienteSel.fatt_paese_nome ? 'ESTERO' : ''),
      provincia: clienteSel.fatt_provincia || '',
      citta: clienteSel.fatt_citta || '',
      provincia_testo: clienteSel.fatt_provincia_testo || '',
      citta_testo: clienteSel.fatt_citta_testo || '',
      cap: clienteSel.fatt_cap || '',
      via: clienteSel.fatt_via || '',
      civico: clienteSel.fatt_civico || '',
      piva: clienteSel.piva || '',
      codice_univoco: clienteSel.codice_univoco || '',
      pec: clienteSel.pec || '',
      telefono_fatturazione: clienteSel.fatt_telefono || '',
      email: clienteSel.fatt_email || '',
      sped_provincia: clienteSel.sped_provincia || '',
      sped_citta: clienteSel.sped_citta || '',
      sped_provincia_testo: clienteSel.sped_provincia_testo || '',
      sped_citta_testo: clienteSel.sped_citta_testo || '',
      sped_cap: clienteSel.sped_cap || '',
      sped_via: clienteSel.sped_via || '',
      sped_civico: clienteSel.sped_civico || '',
      sped_referente: clienteSel.referente_ordine || '',
      sped_telefono: clienteSel.sped_telefono || '',
      chiusura_settimanale: clienteSel.chiusura_settimanale || [],
    }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clienteId]);

  // Storico prezzi per tipologia vino: ultimi 3 prezzi praticati a questo cliente,
  // usato per suggerire il prezzo mentre si compilano le righe prodotto.
  const [storicoPrezzi, setStoricoPrezzi] = useState({});
  useEffect(() => {
    if (!clienteId) { setStoricoPrezzi({}); return; }
    let attivo = true;
    clienti.storicoPrezzi(clienteId, editingOrdine?.id)
      .then(data => { if (attivo) setStoricoPrezzi(data); })
      .catch(() => { if (attivo) setStoricoPrezzi({}); });
    return () => { attivo = false; };
  }, [clienteId, editingOrdine?.id]);

  // Calcolo totali real-time
  const imponibileLordo = useMemo(() => {
    return righeBott.reduce((acc, r) => {
      const q = Number(r.quantita) || 0;
      const p = Number(r.prezzo_unitario) || 0;
      return acc + q * p;
    }, 0);
  }, [righeBott]);

  const scontoNum = Number(form.sconto_percentuale) || 0;
  const ivaNum = Number(form.aliquota_iva) || 0;
  const importoSconto = imponibileLordo * scontoNum / 100;
  const imponibileNetto = imponibileLordo - importoSconto;
  const importoIva = imponibileNetto * ivaNum / 100;
  const totale = imponibileNetto + importoIva;

  const qtaNonOmaggio = useMemo(
    () => righeBott.reduce((acc, r) => acc + (r.omaggio ? 0 : (Number(r.quantita) || 0)), 0),
    [righeBott]
  );
  const qtaOmaggio = useMemo(
    () => righeBott.reduce((acc, r) => acc + (r.omaggio ? (Number(r.quantita) || 0) : 0), 0),
    [righeBott]
  );
  const qtaTotale = qtaNonOmaggio + qtaOmaggio;
  const prezzoMedio = qtaTotale ? imponibileNetto / qtaTotale : 0;

  // Alcune righe usano di norma il cartone da 3 (1.5L): per queste l'utente può
  // scegliere di sostituirlo con la Cassa Legno 1.5L in fase di spedizione.
  const haBottiglieCartone3_1_5L = useMemo(() => righeBott.some(r => {
    if (!r.tipologia_vino_id) return false;
    const b = opzioniBottiglie.find(x => x.tipologia_vino_id === Number(r.tipologia_vino_id));
    return b?.tipo_cartone_nome === '3 Bottiglie 1.5l';
  }), [righeBott, opzioniBottiglie]);

  // Funzioni manipolazione righe bottiglie
  const updateRigaBott = (idx, patch) => {
    setRigheBott(prev => prev.map((r, i) => i === idx ? { ...r, ...patch } : r));
  };
  const addRigaBott = () => setRigheBott(prev => [...prev, emptyRigaBott()]);
  const removeRigaBott = (idx) => setRigheBott(prev => prev.filter((_, i) => i !== idx));

  const updateRigaGad = (idx, patch) => {
    setRigheGad(prev => prev.map((r, i) => i === idx ? { ...r, ...patch } : r));
  };
  const addRigaGad = () => setRigheGad(prev => [...prev, emptyRigaGadget()]);
  const removeRigaGad = (idx) => setRigheGad(prev => prev.filter((_, i) => i !== idx));

  // Quando l'utente seleziona una bottiglia dal dropdown, valorizza i 3 campi (tipologia, eti, cap)
  const handleSelectBottiglia = (idx, key) => {
    if (!key) {
      updateRigaBott(idx, { tipologia_vino_id: '', ha_etichetta: true, ha_capsula: true });
      return;
    }
    const [tipId, eti, cap] = key.split('|');
    const rigaCorrente = righeBott[idx];
    // Avvisa se la stessa tipologia (con lo stesso flag omaggio) è già presente in un'altra riga
    const duplicato = righeBott.some((r, i) =>
      i !== idx &&
      String(r.tipologia_vino_id) === tipId &&
      !!r.ha_etichetta === (eti === 'true') &&
      !!r.ha_capsula === (cap === 'true') &&
      !!r.omaggio === !!rigaCorrente?.omaggio
    );
    if (duplicato) {
      toast('⚠️ Tipologia già presente in un\'altra riga con lo stesso flag omaggio. All\'invio le quantità verranno sommate automaticamente.', { duration: 5000 });
    }
    updateRigaBott(idx, {
      tipologia_vino_id: Number(tipId),
      ha_etichetta: eti === 'true',
      ha_capsula: cap === 'true',
    });
  };

  const toggleOmaggio = (idx, omaggio) => {
    updateRigaBott(idx, { omaggio, prezzo_unitario: omaggio ? '0' : '' });
  };

  // Calcola giacenza NETTA per una riga: stock totale − quantità già richieste nelle ALTRE righe dello stesso tipo
  // (l'omaggio consuma la stessa giacenza fisica: non va distinto qui)
  const getDisponibile = (riga, idx) => {
    if (!riga.tipologia_vino_id) return null;
    const found = opzioniBottiglie.find(b =>
      b.tipologia_vino_id === Number(riga.tipologia_vino_id) &&
      b.ha_etichetta === !!riga.ha_etichetta &&
      b.ha_capsula === !!riga.ha_capsula
    );
    const stockTotale = found?.quantita_totale ?? 0;
    const altreRighe = righeBott.reduce((acc, r, i) => {
      if (
        i !== idx &&
        Number(r.tipologia_vino_id) === Number(riga.tipologia_vino_id) &&
        !!r.ha_etichetta === !!riga.ha_etichetta &&
        !!r.ha_capsula === !!riga.ha_capsula
      ) {
        return acc + (Number(r.quantita) || 0);
      }
      return acc;
    }, 0);
    return Math.max(0, stockTotale - altreRighe);
  };

  const getGadgetDisp = (gid) => {
    const g = gadgetList.find(x => x.id === Number(gid));
    return g?.quantita ?? null;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!clienteId) return toast.error('Seleziona un cliente');
    if (!righeBott.length) return toast.error('Aggiungi almeno una riga bottiglie');

    // Validazioni client-side
    for (const [i, r] of righeBott.entries()) {
      if (!r.tipologia_vino_id) return toast.error(`Riga ${i + 1}: seleziona la bottiglia`);
      if (!r.quantita || Number(r.quantita) < 1) return toast.error(`Riga ${i + 1}: quantità non valida`);
      if (r.prezzo_unitario === '' || Number(r.prezzo_unitario) < 0)
        return toast.error(`Riga ${i + 1}: prezzo unitario non valido`);
    }
    for (const [i, r] of righeGad.entries()) {
      if (!r.tipo_gadget_id) return toast.error(`Riga gadget ${i + 1}: seleziona il gadget`);
      if (!r.quantita || Number(r.quantita) < 1) return toast.error(`Riga gadget ${i + 1}: quantità non valida`);
    }

    setSubmitting(true);
    try {
      // Fondi righe con la stessa chiave (tipologia + etichetta + capsula + omaggio):
      // somma le quantità e usa il prezzo dell'ultima riga (più recente)
      const mergedBott = [];
      for (const r of righeBott) {
        const existing = mergedBott.find(x =>
          Number(x.tipologia_vino_id) === Number(r.tipologia_vino_id) &&
          !!x.ha_etichetta === !!r.ha_etichetta &&
          !!x.ha_capsula === !!r.ha_capsula &&
          !!x.omaggio === !!r.omaggio
        );
        if (existing) {
          existing.quantita = Number(existing.quantita) + Number(r.quantita);
          existing.prezzo_unitario = r.prezzo_unitario; // usa l'ultimo prezzo inserito
        } else {
          mergedBott.push({ ...r });
        }
      }
      if (mergedBott.length < righeBott.length) {
        toast('ℹ️ Righe duplicate unite automaticamente.', { duration: 3000 });
      }

      const payload = {
        cliente_id: Number(clienteId),
        agente_id: agenteId ? Number(agenteId) : null,
        data: form.data,
        tramite: form.tramite,
        rating: form.rating,
        mercato: form.mercato,
        provincia_id: form.provincia ? Number(form.provincia) : null,
        citta_id: form.citta ? Number(form.citta) : null,
        provincia_testo: form.provincia_testo,
        citta_testo: form.citta_testo,
        cap: form.cap,
        via: form.via,
        civico: form.civico,
        piva: form.piva,
        codice_univoco: form.codice_univoco,
        pec: form.pec,
        telefono_fatturazione: form.telefono_fatturazione,
        email: form.email,
        sped_provincia_id: form.sped_provincia ? Number(form.sped_provincia) : null,
        sped_citta_id: form.sped_citta ? Number(form.sped_citta) : null,
        sped_provincia_testo: form.sped_provincia_testo,
        sped_citta_testo: form.sped_citta_testo,
        sped_cap: form.sped_cap,
        sped_via: form.sped_via,
        sped_civico: form.sped_civico,
        sped_referente: form.sped_referente,
        sped_telefono: form.sped_telefono,
        chiusura_settimanale: form.chiusura_settimanale,
        sconto_percentuale: scontoNum,
        aliquota_iva: ivaNum,
        metodo_pagamento: form.metodo_pagamento,
        numero_fattura: form.numero_fattura,
        data_fattura: form.data_fattura || null,
        tracking_number: form.tracking_number,
        pacco_spedito: form.pacco_spedito,
        pacco_arrivato: form.pacco_arrivato,
        fattura_pagata: form.fattura_pagata,
        data_pagamento: form.data_pagamento || null,
        provvigione_pagata: form.provvigione_pagata,
        data_pagamento_provvigione: form.data_pagamento_provvigione || null,
        saldo_con_assegno: form.saldo_con_assegno,
        assegno_in_possesso: form.assegno_in_possesso,
        assegno_data: form.assegno_data || null,
        assegno_importo: form.assegno_importo === '' ? null : Number(form.assegno_importo),
        assegno_versato: form.assegno_versato,
        assegno_data_versamento: form.assegno_data_versamento || null,
        assegno_accreditato: form.assegno_accreditato,
        assegno_data_accredito: form.assegno_data_accredito || null,
        cassa_legno_1_5l: form.cassa_legno_1_5l,
        note: form.note,
        righe_bottiglie: mergedBott.map(r => ({
          tipologia_vino_id: Number(r.tipologia_vino_id),
          ha_etichetta: !!r.ha_etichetta,
          ha_capsula: !!r.ha_capsula,
          omaggio: !!r.omaggio,
          quantita: Number(r.quantita),
          prezzo_unitario: Number(r.prezzo_unitario),
        })),
        righe_gadget: righeGad.map(r => ({
          tipo_gadget_id: Number(r.tipo_gadget_id),
          quantita: Number(r.quantita),
        })),
      };

      if (isEdit) {
        await ordini.update(editingOrdine.id, payload);
        toast.success(`Ordine #${editingOrdine.numero} aggiornato`);
      } else {
        const created = await ordini.create(payload);
        toast.success(`Ordine #${created.numero} creato. Magazzino scalato.`);
      }
      onSaved();
    } catch (err) {
      const data = err.response?.data;
      if (data?.errors && Array.isArray(data.errors)) {
        toast.error(data.errors.join('\n'), { duration: 7000 });
      } else if (data?.error) {
        toast.error(data.error);
      } else {
        toast.error(JSON.stringify(data) || 'Errore');
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <ModalFullscreen
      onClose={onClose}
      title={isEdit
        ? `Modifica Ordine #${editingOrdine.numero}`
        : 'Nuovo Ordine'}
      subtitle={isEdit && editingOrdine.stato === 'ANNULLATO'
        ? 'Ordine annullato — le modifiche non toccheranno il magazzino'
        : isEdit && editingOrdine.stato === 'CONFERMATO'
          ? 'Le modifiche alle righe ripristineranno e riscaleranno il magazzino'
          : 'Compila i dati dell\'ordine. Le bottiglie e i gadget verranno scalate dal magazzino.'}
    >
      <form onSubmit={handleSubmit} className="space-y-6">

        {/* ═══════════ DATI GENERALI ═══════════ */}
        <SezioneCard icon={Info} title="Dati generali">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-4">
            <div>
              <label className="label text-xs">Nr. Ordine</label>
              <input type="text" disabled className="input-field bg-bark-50 text-bark-400"
                value={isEdit ? editingOrdine.numero : 'Assegnato automaticamente'} />
            </div>
            <div>
              <label className="label text-xs flex items-center gap-1"><Calendar className="w-3.5 h-3.5" /> Data</label>
              <input type="date" className="input-field" required
                value={form.data} onChange={e => set('data', e.target.value)} />
            </div>
            <div>
              <label className="label text-xs">Tramite</label>
              <select className="select-field" value={form.tramite}
                onChange={e => set('tramite', e.target.value)}>
                <option value="">—</option>
                {TRAMITE_OPZIONI.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-4">
            <div>
              <label className="label text-xs">Cliente (Ragione sociale) *</label>
              <select className="select-field" required
                value={clienteId} onChange={e => setClienteId(e.target.value)}>
                <option value="">Seleziona cliente...</option>
                {clientiList.map(c => (
                  <option key={c.id} value={c.id}>{c.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label text-xs">Agente</label>
              <select className="select-field"
                value={agenteId} onChange={e => setAgenteId(e.target.value)}>
                <option value="">Nessun agente</option>
                {agentiList.map(a => (
                  <option key={a.id} value={a.id}>{a.venditore}</option>
                ))}
              </select>
              {agenteSel && (
                <p className="text-xs text-bark-500 mt-1">
                  {[agenteSel.regione_nome, agenteSel.province_dati?.map(p => p.sigla || p.nome).join(', ')]
                    .filter(Boolean).join(' — ')}
                </p>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-4">
            <div>
              <label className="label text-xs">Rating</label>
              <input type="text" className="input-field" placeholder="Numero o testo"
                value={form.rating} onChange={e => set('rating', e.target.value)} />
            </div>
            <div>
              <label className="label text-xs">Paese (Mercato)</label>
              <select className="select-field" value={form.mercato}
                onChange={e => set('mercato', e.target.value)}>
                <option value="">—</option>
                {MERCATO_OPZIONI.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            </div>
          </div>

          <div className="bg-bark-50/50 p-4 rounded-lg border border-bark-100 mb-4">
            <p className="text-xs font-bold uppercase tracking-wider text-bark-500 mb-3 flex items-center gap-1">
              <MapPin className="w-3.5 h-3.5" /> Indirizzo fatturazione
            </p>
            <IndirizzoOrdineFields prefix="" mercato={form.mercato} form={form} setForm={setForm} />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="label text-xs">P.IVA</label>
              <input type="text" className="input-field"
                value={form.piva} onChange={e => set('piva', e.target.value)} />
            </div>
            <div>
              <label className="label text-xs">Codice univoco</label>
              <input type="text" className="input-field"
                value={form.codice_univoco} onChange={e => set('codice_univoco', e.target.value)} />
            </div>
            <div>
              <label className="label text-xs">PEC</label>
              <input type="email" className="input-field"
                value={form.pec} onChange={e => set('pec', e.target.value)} />
            </div>
            <div>
              <label className="label text-xs">Telefono fatturazione</label>
              <input type="tel" className="input-field"
                value={form.telefono_fatturazione} onChange={e => set('telefono_fatturazione', e.target.value)} />
            </div>
            <div className="sm:col-span-2">
              <label className="label text-xs">Email</label>
              <input type="email" className="input-field"
                value={form.email} onChange={e => set('email', e.target.value)} />
            </div>
          </div>
        </SezioneCard>

        {/* ═══════════ SPEDIZIONE ═══════════ */}
        <SezioneCard icon={Truck} title="Spedizione">
          <div className="bg-bark-50/50 p-4 rounded-lg border border-bark-100 mb-4">
            <p className="text-xs font-bold uppercase tracking-wider text-bark-500 mb-3 flex items-center gap-1">
              <MapPin className="w-3.5 h-3.5" /> Indirizzo spedizione
            </p>
            <IndirizzoOrdineFields prefix="sped" mercato={form.mercato} form={form} setForm={setForm} />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-4">
            <div>
              <label className="label text-xs">Nome referente ordine</label>
              <input type="text" className="input-field"
                value={form.sped_referente} onChange={e => set('sped_referente', e.target.value)} />
            </div>
            <div>
              <label className="label text-xs">Numero di telefono</label>
              <input type="tel" className="input-field"
                value={form.sped_telefono} onChange={e => set('sped_telefono', e.target.value)} />
            </div>
          </div>
          <div>
            <label className="label text-xs">Chiusura settimanale</label>
            <div className="flex flex-wrap gap-2">
              {GIORNI_SETTIMANA.map(([v, l]) => {
                const giorni = form.chiusura_settimanale || [];
                const checked = giorni.includes(v);
                const toggle = () => set('chiusura_settimanale',
                  checked ? giorni.filter(g => g !== v) : [...giorni, v]);
                return (
                  <button key={v} type="button" onClick={toggle}
                    className={`px-3 py-1.5 rounded-lg border text-sm font-semibold transition-colors ${
                      checked
                        ? 'bg-wine-600 text-white border-wine-600'
                        : 'bg-white border-bark-200 text-bark-600 hover:border-wine-300'
                    }`}>
                    {l}
                  </button>
                );
              })}
            </div>
          </div>
        </SezioneCard>

        {/* ═══════════ PRODOTTI: righe bottiglie ═══════════ */}
        <SezioneCard icon={Wine} title="Prodotti (Vino)" required>
          <div className="space-y-3">
            {righeBott.map((r, idx) => {
              const disp = getDisponibile(r, idx);
              const subtotale = (Number(r.quantita) || 0) * (Number(r.prezzo_unitario) || 0);
              const selKey = r.tipologia_vino_id ? `${r.tipologia_vino_id}|${r.ha_etichetta}|${r.ha_capsula}` : '';
              return (
                <div key={idx} className="grid grid-cols-12 gap-2 items-end border border-bark-100 rounded-lg p-3 bg-bark-50/40">
                  <div className="col-span-12 sm:col-span-4">
                    <label className="label text-xs">Prodotto / Vino</label>
                    <select className="select-field" required
                      value={selKey}
                      onChange={e => handleSelectBottiglia(idx, e.target.value)}>
                      <option value="">Seleziona...</option>
                      {opzioniBottiglie.map(b => {
                        const key = `${b.tipologia_vino_id}|${b.ha_etichetta}|${b.ha_capsula}`;
                        const tag = [
                          b.ha_etichetta ? 'etichettata' : 'NON etichettata',
                          b.ha_capsula ? 'con capsula' : 'senza capsula',
                        ].join(', ');
                        return (
                          <option key={key} value={key}>
                            {b.famiglia_nome} — {b.tipologia_vino_nome} ({tag}) — disp. {b.quantita_totale}
                          </option>
                        );
                      })}
                    </select>
                    {disp !== null && (
                      <p className={`text-xs mt-1 ${
                        Number(r.quantita) > disp ? 'text-red-600 font-semibold' : 'text-bark-500'
                      }`}>
                        Giacenza disponibile: <span className="font-semibold">{disp}</span>
                        {Number(r.quantita) > disp && <span> — quantità eccessiva!</span>}
                      </p>
                    )}
                  </div>
                  <div className="col-span-4 sm:col-span-2">
                    <label className="label text-xs">Quantità</label>
                    <input type="number" min="1" className="input-field" required
                      value={r.quantita}
                      onChange={e => updateRigaBott(idx, { quantita: e.target.value })} />
                  </div>
                  <div className="col-span-4 sm:col-span-2">
                    <label className="label text-xs">€ / bott.</label>
                    <input type="number" step="0.01" min="0" className="input-field" required
                      placeholder="0.00" disabled={r.omaggio}
                      value={r.prezzo_unitario}
                      onChange={e => updateRigaBott(idx, { prezzo_unitario: e.target.value })} />
                    {r.tipologia_vino_id && storicoPrezzi[r.tipologia_vino_id]?.length > 0 && (
                      <p className="text-xs mt-1 text-bark-500">
                        Storico: {storicoPrezzi[r.tipologia_vino_id].map((v, i) => (
                          <span key={i}>
                            {i > 0 && ', '}
                            <button type="button"
                              className="underline decoration-dotted hover:text-wine-600"
                              title={`Ordine #${v.numero_ordine} del ${fmtDateShort(v.data)}`}
                              onClick={() => updateRigaBott(idx, { prezzo_unitario: v.prezzo_unitario })}>
                              {fmtCurrency(v.prezzo_unitario)}
                            </button>
                            {' '}({fmtDateShort(v.data)})
                          </span>
                        ))}
                      </p>
                    )}
                  </div>
                  <div className="col-span-4 sm:col-span-2">
                    <label className="label text-xs">Omaggio</label>
                    <div className="flex gap-1 bg-white rounded-lg p-1 border border-bark-200 w-fit">
                      {[['Sì', true], ['No', false]].map(([l, v]) => (
                        <button key={l} type="button" onClick={() => toggleOmaggio(idx, v)}
                          className={`px-2.5 py-1 rounded-md text-xs font-semibold transition-all ${
                            !!r.omaggio === v ? 'bg-wine-600 text-white' : 'text-bark-500 hover:text-bark-700'
                          }`}>
                          {l}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="col-span-3 sm:col-span-1 text-right">
                    <label className="label text-xs">Subtot.</label>
                    <p className="font-display font-bold text-wine-700 text-sm">{fmtCurrency(subtotale)}</p>
                  </div>
                  <div className="col-span-1 flex justify-end">
                    <button type="button"
                      onClick={() => removeRigaBott(idx)}
                      className="p-2 rounded-lg hover:bg-red-50 text-bark-400 hover:text-red-500 transition-colors"
                      title="Rimuovi riga"
                      disabled={righeBott.length === 1}>
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              );
            })}
            <button type="button" onClick={addRigaBott}
              className="w-full py-2 rounded-lg border-2 border-dashed border-bark-200 text-bark-500 hover:border-wine-300 hover:text-wine-600 transition-colors text-sm font-semibold flex items-center justify-center gap-2">
              <Plus className="w-4 h-4" /> Aggiungi riga prodotto
            </button>
            <p className="text-xs text-bark-400">
              Puoi aggiungere due righe per lo stesso vino: una a pagamento e una in omaggio.
            </p>

            {haBottiglieCartone3_1_5L && (
              <div className="border border-bark-200 rounded-lg p-3 bg-bark-50/60">
                <SiNoField label="Sostituire cartone da 3 (1.5L) con Cassa Legno 1.5L"
                  value={form.cassa_legno_1_5l} onChange={v => set('cassa_legno_1_5l', v)} />
                <p className="text-xs text-bark-500 mt-2">
                  Di norma le bottiglie da 1.5L vengono spedite nel cartone da 3. Se questo ordine
                  va spedito nella Cassa Legno 1.5L, i cartoni da 3 non utilizzati torneranno in
                  magazzino e verranno scalate le casse legno necessarie.
                </p>
              </div>
            )}
          </div>
        </SezioneCard>

        {/* ═══════════ Gadget (invariato) ═══════════ */}
        <SezioneCard icon={Gift} title="Gadget omaggio (opzionale)">
          {righeGad.length === 0 ? (
            <p className="text-bark-400 text-sm mb-3">Nessun gadget aggiunto.</p>
          ) : (
            <div className="space-y-3 mb-3">
              {righeGad.map((r, idx) => {
                const dispG = getGadgetDisp(r.tipo_gadget_id);
                return (
                  <div key={idx} className="grid grid-cols-12 gap-2 items-end border border-bark-100 rounded-lg p-3 bg-bark-50/40">
                    <div className="col-span-12 sm:col-span-8">
                      <label className="label text-xs">Gadget</label>
                      <select className="select-field" required
                        value={r.tipo_gadget_id}
                        onChange={e => updateRigaGad(idx, { tipo_gadget_id: e.target.value })}>
                        <option value="">Seleziona...</option>
                        {gadgetList.map(g => (
                          <option key={g.id} value={g.id}>{g.nome} — disp. {g.quantita}</option>
                        ))}
                      </select>
                      {dispG !== null && (
                        <p className={`text-xs mt-1 ${
                          Number(r.quantita) > dispG ? 'text-red-600 font-semibold' : 'text-bark-500'
                        }`}>
                          Disponibili: <span className="font-semibold">{dispG}</span>
                        </p>
                      )}
                    </div>
                    <div className="col-span-8 sm:col-span-3">
                      <label className="label text-xs">Quantità</label>
                      <input type="number" min="1" className="input-field" required
                        value={r.quantita}
                        onChange={e => updateRigaGad(idx, { quantita: e.target.value })} />
                    </div>
                    <div className="col-span-4 sm:col-span-1 flex justify-end">
                      <button type="button"
                        onClick={() => removeRigaGad(idx)}
                        className="p-2 rounded-lg hover:bg-red-50 text-bark-400 hover:text-red-500 transition-colors"
                        title="Rimuovi">
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
          <button type="button" onClick={addRigaGad}
            className="w-full py-2 rounded-lg border-2 border-dashed border-bark-200 text-bark-500 hover:border-wine-300 hover:text-wine-600 transition-colors text-sm font-semibold flex items-center justify-center gap-2">
            <Plus className="w-4 h-4" /> Aggiungi gadget omaggio
          </button>
        </SezioneCard>

        {/* ═══════════ FATTURAZIONE E PAGAMENTO ═══════════ */}
        <SezioneCard icon={CreditCard} title="Fatturazione e pagamento">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-4">
            <div>
              <label className="label text-xs">Numero fattura</label>
              <input type="text" className="input-field"
                value={form.numero_fattura} onChange={e => set('numero_fattura', e.target.value)} />
            </div>
            <div>
              <label className="label text-xs flex items-center gap-1"><Calendar className="w-3.5 h-3.5" /> Data fattura</label>
              <input type="date" className="input-field"
                value={form.data_fattura} onChange={e => set('data_fattura', e.target.value)} />
            </div>
            <div>
              <label className="label text-xs">Tracking number (opzionale)</label>
              <input type="text" className="input-field" placeholder="Numero tracking"
                value={form.tracking_number} onChange={e => set('tracking_number', e.target.value)} />
            </div>
            <div>
              <label className="label text-xs flex items-center gap-1"><Calendar className="w-3.5 h-3.5" /> Data pagamento</label>
              <input type="date" className="input-field"
                value={form.data_pagamento} onChange={e => set('data_pagamento', e.target.value)} />
            </div>
            <div>
              <label className="label text-xs flex items-center gap-1"><Calendar className="w-3.5 h-3.5" /> Data pagamento provvigione</label>
              <input type="date" className="input-field"
                value={form.data_pagamento_provvigione} onChange={e => set('data_pagamento_provvigione', e.target.value)} />
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
            <SiNoField label="Merce inviata" value={form.pacco_spedito} onChange={v => set('pacco_spedito', v)} />
            <SiNoField label="Consegnata" value={form.pacco_arrivato} onChange={v => set('pacco_arrivato', v)} />
            <div>
              <SiNoField label="Saldata" value={form.fattura_pagata}
                onChange={v => saldabile && set('fattura_pagata', v)} disabled={!saldabile} />
              {!saldabile && (
                <p className="text-xs text-amber-600 mt-1">Attendi l'accredito dell'assegno</p>
              )}
            </div>
            <SiNoField label="Provvigione pagata" value={form.provvigione_pagata} onChange={v => set('provvigione_pagata', v)} />
          </div>

          <div className="mb-4">
            <SiNoField label="Saldo con assegno" value={form.saldo_con_assegno} onChange={v => set('saldo_con_assegno', v)} />
          </div>

          {form.saldo_con_assegno && (
            <div className="border border-bark-200 rounded-lg p-3 bg-bark-50/60 mb-4 space-y-3">
              <p className="text-xs font-semibold text-bark-600 uppercase tracking-wide">Assegno</p>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <SiNoField label="In possesso" value={form.assegno_in_possesso}
                  onChange={v => set('assegno_in_possesso', v)} />
                <div>
                  <label className="label text-xs">Data scritta sull'assegno</label>
                  <input type="date" className="input-field"
                    value={form.assegno_data} onChange={e => set('assegno_data', e.target.value)} />
                </div>
                <div>
                  <label className="label text-xs">Importo assegno</label>
                  <input type="number" step="0.01" min="0" className="input-field" placeholder="0.00"
                    value={form.assegno_importo} onChange={e => set('assegno_importo', e.target.value)} />
                </div>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-3 border-t border-bark-200">
                <SiNoField label="Versato" value={form.assegno_versato}
                  onChange={v => set('assegno_versato', v)} />
                <div>
                  <label className="label text-xs">Data versamento</label>
                  <input type="date" className="input-field"
                    value={form.assegno_data_versamento} onChange={e => set('assegno_data_versamento', e.target.value)} />
                </div>
                <SiNoField label="Accreditato" value={form.assegno_accreditato}
                  onChange={v => set('assegno_accreditato', v)} />
                <div>
                  <label className="label text-xs">Data accredito</label>
                  <input type="date" className="input-field"
                    value={form.assegno_data_accredito} onChange={e => set('assegno_data_accredito', e.target.value)} />
                </div>
              </div>
              <p className="text-xs text-bark-500">
                L'ordine può essere segnato "Saldata" solo quando l'assegno risulta accreditato
                (potrebbe essere rifiutato dalla banca).
              </p>
            </div>
          )}

          <div>
            <label className="label text-xs">Giorni passati dalla consegna</label>
            <input type="text" disabled className="input-field bg-bark-50 text-bark-400 max-w-xs"
              value={
                !isEdit || !editingOrdine.data_consegna
                  ? 'In attesa di consegna'
                  : editingOrdine.giorni_da_consegna === 0
                    ? `Oggi (consegnato il ${fmtDateShort(editingOrdine.data_consegna)})`
                    : `${editingOrdine.giorni_da_consegna} giorni (consegnato il ${fmtDateShort(editingOrdine.data_consegna)})`
              } />
          </div>
        </SezioneCard>

        {/* ═══════════ NOTE ═══════════ */}
        <SezioneCard icon={FileText} title="Note (opzionali)">
          <textarea className="input-field min-h-[60px]"
            placeholder="Eventuali note interne sull'ordine..."
            value={form.note} onChange={e => set('note', e.target.value)} />
        </SezioneCard>

        {/* ═══════════ DATI ECONOMICI E TOTALI ═══════════ */}
        <SezioneCard icon={TagIcon} title="Dati economici e totali">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
            <div>
              <label className="label text-xs">Sconto %</label>
              <input type="number" min="0" max="100" step="0.01" className="input-field"
                value={form.sconto_percentuale} onChange={e => set('sconto_percentuale', e.target.value)} />
            </div>
            <div>
              <label className="label text-xs">Aliquota IVA %</label>
              <input type="number" min="0" step="0.01" className="input-field"
                value={form.aliquota_iva} onChange={e => set('aliquota_iva', e.target.value)} />
            </div>
            <div className="col-span-2">
              <label className="label text-xs">Metodo di pagamento</label>
              <select className="select-field" value={form.metodo_pagamento}
                onChange={e => set('metodo_pagamento', e.target.value)}>
                <option value="">—</option>
                {METODO_PAGAMENTO_OPZIONI.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
            <div>
              <p className="text-xs text-bark-500">Q.tà non omaggio</p>
              <p className="font-display font-bold text-bark-800">{qtaNonOmaggio}</p>
            </div>
            <div>
              <p className="text-xs text-bark-500">Omaggi totale</p>
              <p className="font-display font-bold text-bark-800">{qtaOmaggio}</p>
            </div>
            <div>
              <p className="text-xs text-bark-500">Q.tà totali</p>
              <p className="font-display font-bold text-bark-800">{qtaTotale}</p>
            </div>
            <div>
              <p className="text-xs text-bark-500">P. medio</p>
              <p className="font-display font-bold text-bark-800">{fmtCurrency(prezzoMedio)}</p>
            </div>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center mt-4 pt-4 border-t border-bark-200">
            <div>
              <p className="text-xs text-bark-500">Imponibile</p>
              <p className="font-display font-bold text-bark-800">{fmtCurrency(imponibileLordo)}</p>
            </div>
            <div>
              <p className="text-xs text-bark-500">Sconto ({scontoNum}%)</p>
              <p className="font-display font-bold text-amber-700">– {fmtCurrency(importoSconto)}</p>
            </div>
            <div>
              <p className="text-xs text-bark-500">IVA ({ivaNum}%)</p>
              <p className="font-display font-bold text-bark-800">{fmtCurrency(importoIva)}</p>
            </div>
            <div>
              <p className="text-xs text-bark-500">Netto Ordine</p>
              <p className="font-display font-bold text-bark-800">{fmtCurrency(imponibileNetto)}</p>
            </div>
          </div>
          <div className="mt-4 bg-wine-700 text-white rounded-lg py-3 text-center">
            <p className="text-xs opacity-80">Valore Ordine (IVA inclusa)</p>
            <p className="font-display font-bold text-xl">{fmtCurrency(totale)}</p>
          </div>
        </SezioneCard>

        {/* ───── Pulsanti ───── */}
        <div className="flex justify-end gap-3 pt-4 border-t border-bark-100 sticky bottom-0 bg-white pb-1">
          <button type="button" onClick={onClose} className="btn-secondary" disabled={submitting}>Annulla</button>
          <button type="submit" className="btn-primary flex items-center gap-2" disabled={submitting}>
            {submitting && <span className="w-4 h-4 border-2 border-white/40 border-t-white rounded-full animate-spin" />}
            {isEdit ? 'Salva modifiche' : 'Crea & invia ordine'}
          </button>
        </div>
      </form>
    </ModalFullscreen>
  );
}

// ─── Campo Sì/No (toggle a due bottoni) ────────────────────────────────────

function SiNoField({ label, value, onChange, disabled }) {
  return (
    <div>
      <label className="label text-xs">{label}</label>
      <div className={`flex gap-1 bg-bark-100 rounded-lg p-1 w-fit ${disabled ? 'opacity-50' : ''}`}>
        {[['Sì', true], ['No', false]].map(([l, v]) => (
          <button key={l} type="button" disabled={disabled} onClick={() => onChange(v)}
            className={`px-3 py-1 rounded-md text-xs font-semibold transition-all ${
              disabled ? 'cursor-not-allowed' : ''
            } ${
              value === v ? 'bg-white text-bark-900 shadow-sm' : 'text-bark-500 hover:text-bark-700'
            }`}>
            {l}
          </button>
        ))}
      </div>
    </div>
  );
}

// ─── Indirizzo ordine (fatturazione o spedizione), guidato dal Mercato ─────
//
// Mercato = ITALIA → elenco regione → provincia → città (come per i clienti).
// Mercato = ESTERO (o non impostato) → provincia/città testo libero.
// La regione è solo un aiuto per filtrare la provincia: non viene salvata.

function IndirizzoOrdineFields({ prefix, mercato, form, setForm }) {
  const [italiaId, setItaliaId] = useState(null);
  const [regioneSel, setRegioneSel] = useState('');
  const [regioni, setRegioni] = useState([]);
  const [province, setProvince] = useState([]);
  const [citta, setCitta] = useState([]);

  const k = (name) => prefix ? `${prefix}_${name}` : name;
  const kProvincia = k('provincia');
  const kCitta = k('citta');
  const kProvinciaTesto = k('provincia_testo');
  const kCittaTesto = k('citta_testo');
  const kCap = k('cap');
  const kVia = k('via');
  const kCivico = k('civico');

  const isItalia = mercato === 'ITALIA';

  useEffect(() => {
    geografia.paesi().then(list => {
      const it = list.find(p => p.nome === 'Italia');
      if (it) setItaliaId(it.id);
    }).catch(() => {});
  }, []);

  // Risali alla regione a partire dalla provincia impostata (in modifica, o
  // appena precompilata in automatico dall'anagrafica cliente).
  useEffect(() => {
    if (!form[kProvincia]) return;
    geografia.province().then(all => {
      const match = all.find(p => p.id === Number(form[kProvincia]));
      if (match) setRegioneSel(String(match.regione));
    }).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [form[kProvincia]]);

  useEffect(() => {
    if (!isItalia || !italiaId) { setRegioni([]); return; }
    geografia.regioni(italiaId).then(setRegioni).catch(() => setRegioni([]));
  }, [isItalia, italiaId]);

  useEffect(() => {
    if (!regioneSel) { setProvince([]); return; }
    geografia.province(regioneSel).then(setProvince).catch(() => setProvince([]));
  }, [regioneSel]);

  useEffect(() => {
    if (!form[kProvincia]) { setCitta([]); return; }
    geografia.citta(form[kProvincia]).then(setCitta).catch(() => setCitta([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [form[kProvincia]]);

  const cittaSelezionata = citta.find(c => c.id === Number(form[kCitta]));
  const capDisponibili = cittaSelezionata?.cap_list || [];

  const onChangeRegione = (v) => {
    setRegioneSel(v);
    setForm(f => ({ ...f, [kProvincia]: '', [kCitta]: '', [kCap]: '', [kCittaTesto]: '' }));
  };
  const onChangeProvincia = (v) => {
    setForm(f => ({ ...f, [kProvincia]: v, [kCitta]: '', [kCap]: '', [kCittaTesto]: '' }));
  };
  const onChangeCitta = (v) => {
    const c = citta.find(x => x.id === Number(v));
    const caps = c?.cap_list || [];
    setForm(f => ({ ...f, [kCitta]: v, [kCap]: caps.length === 1 ? caps[0] : '', [kCittaTesto]: '' }));
  };

  return (
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
      {isItalia ? (
        <>
          <div>
            <label className="label text-xs">Regione</label>
            <select className="select-field" value={regioneSel}
              onChange={e => onChangeRegione(e.target.value)}>
              <option value="">— Regione —</option>
              {regioni.map(r => <option key={r.id} value={r.id}>{r.nome}</option>)}
            </select>
          </div>
          <div>
            <label className="label text-xs">Provincia</label>
            <select className="select-field" value={form[kProvincia] ?? ''}
              onChange={e => onChangeProvincia(e.target.value)}
              disabled={!regioneSel || province.length === 0}>
              <option value="">— Provincia —</option>
              {province.map(p => (
                <option key={p.id} value={p.id}>{p.nome}{p.sigla ? ` (${p.sigla})` : ''}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label text-xs">Città</label>
            <select className="select-field" value={form[kCitta] ?? ''}
              onChange={e => onChangeCitta(e.target.value)}
              disabled={!form[kProvincia] || citta.length === 0}>
              <option value="">— Città —</option>
              {citta.map(c => <option key={c.id} value={c.id}>{c.nome}</option>)}
            </select>
          </div>
          <div>
            <label className="label text-xs">Frazione / località (opzionale)</label>
            <input type="text" className="input-field" placeholder="es. Marina di Ragusa"
              value={form[kCittaTesto] ?? ''}
              onChange={e => setForm(f => ({ ...f, [kCittaTesto]: e.target.value }))} />
          </div>
          <div>
            <label className="label text-xs">CAP</label>
            {capDisponibili.length > 1 ? (
              <select className="select-field" value={form[kCap] ?? ''}
                onChange={e => setForm(f => ({ ...f, [kCap]: e.target.value }))}>
                <option value="">— CAP —</option>
                {capDisponibili.map(cap => <option key={cap} value={cap}>{cap}</option>)}
              </select>
            ) : (
              <input type="text" className="input-field"
                placeholder={capDisponibili[0] || 'CAP'}
                value={form[kCap] ?? ''}
                onChange={e => setForm(f => ({ ...f, [kCap]: e.target.value }))} />
            )}
          </div>
        </>
      ) : (
        <>
          <div>
            <label className="label text-xs">Provincia / Stato</label>
            <input type="text" className="input-field"
              value={form[kProvinciaTesto] ?? ''}
              onChange={e => setForm(f => ({ ...f, [kProvinciaTesto]: e.target.value }))} />
          </div>
          <div>
            <label className="label text-xs">Città</label>
            <input type="text" className="input-field"
              value={form[kCittaTesto] ?? ''}
              onChange={e => setForm(f => ({ ...f, [kCittaTesto]: e.target.value }))} />
          </div>
          <div>
            <label className="label text-xs">CAP</label>
            <input type="text" className="input-field"
              value={form[kCap] ?? ''}
              onChange={e => setForm(f => ({ ...f, [kCap]: e.target.value }))} />
          </div>
        </>
      )}
      <div>
        <label className="label text-xs">Via</label>
        <input type="text" className="input-field"
          value={form[kVia] ?? ''}
          onChange={e => setForm(f => ({ ...f, [kVia]: e.target.value }))} />
      </div>
      <div>
        <label className="label text-xs">Numero civico</label>
        <input type="text" className="input-field"
          value={form[kCivico] ?? ''}
          onChange={e => setForm(f => ({ ...f, [kCivico]: e.target.value }))} />
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────
//                         MODAL DETTAGLIO ORDINE
// ─────────────────────────────────────────────────────────────────────────

function formatIndirizzoOrdine(o, prefix) {
  const k = (name) => prefix ? `${prefix}_${name}` : name;
  const via = o[k('via')];
  const civico = o[k('civico')];
  const cap = o[k('cap')];
  // citta_testo, se presente insieme alla città strutturata, è la frazione/
  // località: le mostriamo entrambe, es. "Ragusa frazione Marina di Ragusa".
  const cittaBase = o[k('citta_nome')];
  const frazione = o[k('citta_testo')];
  const cittaNome = cittaBase && frazione ? `${cittaBase} frazione ${frazione}` : (cittaBase || frazione);
  const provSigla = o[k('provincia_sigla')] || o[k('provincia_nome')] || o[k('provincia_testo')];
  const parti = [];
  const viaCompleta = [via, civico].filter(Boolean).join(' ');
  if (viaCompleta) parti.push(viaCompleta);
  if (cap && cittaNome) parti.push(`${cap} ${cittaNome}`);
  else if (cittaNome) parti.push(cittaNome);
  else if (cap) parti.push(cap);
  if (provSigla) parti.push(`(${provSigla})`);
  return parti.join(', ');
}

function CampoRO({ label, value }) {
  return (
    <div>
      <p className="text-xs text-bark-500">{label}</p>
      <p className="text-sm font-semibold text-bark-800">{value || value === 0 ? value : <span className="text-bark-300 font-normal">—</span>}</p>
    </div>
  );
}

function OrdineDettaglioModal({ ordine, onClose }) {
  const c = ordine.cliente_dati;
  const a = ordine.agente_dati;
  const indirizzoFatturazione = formatIndirizzoOrdine(ordine, '');
  const indirizzoSpedizione = formatIndirizzoOrdine(ordine, 'sped');
  const giorniChiusura = (ordine.chiusura_settimanale || [])
    .map(cod => GIORNI_SETTIMANA.find(([v]) => v === cod)?.[1] || cod)
    .join(', ');

  return (
    <ModalFullscreen
      onClose={onClose}
      title={`Ordine #${ordine.numero}`}
      subtitle={[
        `Creato il ${fmtDateShort(ordine.data)}`,
        ordine.tramite_display, ordine.mercato_display,
      ].filter(Boolean).join(' — ')}
    >
      <div className="space-y-5">
        <div className="flex items-center gap-3 flex-wrap">
          <span className={`badge ${STATO_BADGE[ordine.stato] || 'badge-amber'}`}>
            {ordine.stato_display || ordine.stato}
          </span>
          {ordine.pacco_spedito && (
            <span className="badge bg-olive-100 text-olive-800 border border-olive-200 inline-flex items-center gap-1">
              <Send className="w-3 h-3" /> Merce inviata
            </span>
          )}
          {ordine.pacco_arrivato && (
            <span className="badge bg-olive-100 text-olive-800 border border-olive-200 inline-flex items-center gap-1">
              <PackageCheck className="w-3 h-3" /> Consegnata
              {ordine.giorni_da_consegna != null && ` (${ordine.giorni_da_consegna}g fa)`}
            </span>
          )}
          {ordine.fattura_pagata && (
            <span className="badge bg-olive-100 text-olive-800 border border-olive-200 inline-flex items-center gap-1">
              <Receipt className="w-3 h-3" /> Saldata
            </span>
          )}
          {ordine.provvigione_pagata && (
            <span className="badge bg-olive-100 text-olive-800 border border-olive-200 inline-flex items-center gap-1">
              <Percent className="w-3 h-3" /> Provvigione pagata
            </span>
          )}
          {ordine.numero_fattura && (
            <span className="badge bg-blue-50 text-blue-700 border border-blue-200 inline-flex items-center gap-1">
              <FileText className="w-3 h-3" /> Fatt. {ordine.numero_fattura}
            </span>
          )}
          {ordine.tracking_number && (
            <span className="badge bg-blue-50 text-blue-700 border border-blue-200 inline-flex items-center gap-1">
              <Truck className="w-3 h-3" /> {ordine.tracking_number}
            </span>
          )}
        </div>

        {/* ── Dati generali ── */}
        <SezioneCard icon={Info} title="Dati generali">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-4">
            <CampoRO label="Cliente" value={ordine.cliente_label || (c && `Cliente #${c.numero}`)} />
            <CampoRO label="Agente" value={a?.venditore} />
            <CampoRO label="Tramite" value={ordine.tramite_display} />
            <CampoRO label="Rating" value={ordine.rating} />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-4">
            <CampoRO label="Paese (Mercato)" value={ordine.mercato_display} />
            <CampoRO label="P.IVA" value={ordine.piva} />
            <CampoRO label="Codice univoco" value={ordine.codice_univoco} />
            <CampoRO label="PEC" value={ordine.pec} />
            <CampoRO label="Telefono fatturazione" value={ordine.telefono_fatturazione} />
            <CampoRO label="Email" value={ordine.email} />
          </div>
          <div>
            <p className="text-xs text-bark-500 flex items-center gap-1"><MapPin className="w-3 h-3" /> Indirizzo fatturazione</p>
            <p className="text-sm font-semibold text-bark-800">{indirizzoFatturazione || <span className="text-bark-300 font-normal">—</span>}</p>
          </div>
        </SezioneCard>

        {/* ── Spedizione ── */}
        <SezioneCard icon={Truck} title="Spedizione">
          <div className="mb-4">
            <p className="text-xs text-bark-500 flex items-center gap-1"><MapPin className="w-3 h-3" /> Indirizzo spedizione</p>
            <p className="text-sm font-semibold text-bark-800">{indirizzoSpedizione || <span className="text-bark-300 font-normal">—</span>}</p>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
            <CampoRO label="Nome referente ordine" value={ordine.sped_referente} />
            <CampoRO label="Numero di telefono" value={ordine.sped_telefono} />
            <CampoRO label="Chiusura settimanale" value={giorniChiusura} />
          </div>
        </SezioneCard>

        <SezioneCard icon={Wine} title={`Bottiglie (${ordine.righe_bottiglie?.length || 0})`}>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-bark-100">
                  <th className="table-header">Tipologia</th>
                  <th className="table-header">Etich.</th>
                  <th className="table-header">Caps.</th>
                  <th className="table-header">Omaggio</th>
                  <th className="table-header text-right">Qtà</th>
                  <th className="table-header text-right">€/bott.</th>
                  <th className="table-header text-right">Subtotale</th>
                </tr>
              </thead>
              <tbody>
                {(ordine.righe_bottiglie || []).map(r => (
                  <tr key={r.id} className="border-b border-bark-50">
                    <td className="table-cell font-semibold">{r.tipologia_vino_nome}</td>
                    <td className="table-cell">{r.ha_etichetta ? '✓' : '—'}</td>
                    <td className="table-cell">{r.ha_capsula ? '✓' : '—'}</td>
                    <td className="table-cell">{r.omaggio ? 'Sì' : '—'}</td>
                    <td className="table-cell text-right">{r.quantita}</td>
                    <td className="table-cell text-right">{fmtCurrency(r.prezzo_unitario)}</td>
                    <td className="table-cell text-right font-semibold text-wine-700">{fmtCurrency(r.subtotale)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {ordine.cassa_legno_1_5l && (
            <p className="text-xs text-bark-500 mt-3 flex items-center gap-1">
              <PackageCheck className="w-3.5 h-3.5" />
              Bottiglie da 1.5L spedite in Cassa Legno 1.5L (invece del cartone da 3)
            </p>
          )}
        </SezioneCard>

        {!!(ordine.righe_gadget?.length) && (
          <SezioneCard icon={Gift} title={`Gadget omaggio (${ordine.righe_gadget.length})`}>
            <ul className="text-sm space-y-1">
              {ordine.righe_gadget.map(r => (
                <li key={r.id} className="flex justify-between border-b border-bark-50 py-1">
                  <span>{r.tipo_gadget_nome}</span>
                  <span className="font-semibold">× {r.quantita}</span>
                </li>
              ))}
            </ul>
          </SezioneCard>
        )}

        {/* ── Fatturazione e pagamento ── */}
        <SezioneCard icon={CreditCard} title="Fatturazione e pagamento">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-4">
            <CampoRO label="Numero fattura" value={ordine.numero_fattura} />
            <CampoRO label="Data fattura" value={ordine.data_fattura ? fmtDateShort(ordine.data_fattura) : null} />
            <CampoRO label="Tracking number" value={ordine.tracking_number} />
            <CampoRO label="Data pagamento" value={ordine.data_pagamento ? fmtDateShort(ordine.data_pagamento) : null} />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-4">
            <CampoRO label="Merce inviata" value={ordine.pacco_spedito ? 'Sì' : 'No'} />
            <CampoRO label="Consegnata" value={ordine.pacco_arrivato ? 'Sì' : 'No'} />
            <CampoRO label="Saldata" value={ordine.fattura_pagata ? 'Sì' : 'No'} />
            <CampoRO label="Provvigione pagata" value={ordine.provvigione_pagata ? 'Sì' : 'No'} />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-4">
            <CampoRO label="Data pagamento provvigione"
              value={ordine.data_pagamento_provvigione ? fmtDateShort(ordine.data_pagamento_provvigione) : null} />
            <CampoRO label="Saldo con assegno" value={ordine.saldo_con_assegno ? 'Sì' : 'No'} />
          </div>

          {ordine.saldo_con_assegno && (
            <div className="border border-bark-200 rounded-lg p-3 bg-bark-50/60 mb-4">
              <p className="text-xs font-semibold text-bark-600 uppercase tracking-wide mb-3">Assegno</p>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <CampoRO label="In possesso" value={ordine.assegno_in_possesso ? 'Sì' : 'No'} />
                <CampoRO label="Data assegno" value={ordine.assegno_data ? fmtDateShort(ordine.assegno_data) : null} />
                <CampoRO label="Importo assegno" value={ordine.assegno_importo != null ? fmtCurrency(ordine.assegno_importo) : null} />
                <span />
                <CampoRO label="Versato" value={ordine.assegno_versato ? 'Sì' : 'No'} />
                <CampoRO label="Data versamento" value={ordine.assegno_data_versamento ? fmtDateShort(ordine.assegno_data_versamento) : null} />
                <CampoRO label="Accreditato" value={ordine.assegno_accreditato ? 'Sì' : 'No'} />
                <CampoRO label="Data accredito" value={ordine.assegno_data_accredito ? fmtDateShort(ordine.assegno_data_accredito) : null} />
              </div>
            </div>
          )}

          <CampoRO label="Giorni passati dalla consegna"
            value={
              !ordine.data_consegna
                ? 'In attesa di consegna'
                : ordine.giorni_da_consegna === 0
                  ? `Oggi (consegnato il ${fmtDateShort(ordine.data_consegna)})`
                  : `${ordine.giorni_da_consegna} giorni (consegnato il ${fmtDateShort(ordine.data_consegna)})`
            } />
        </SezioneCard>

        {ordine.note && (
          <SezioneCard icon={FileText} title="Note">
            <p className="text-sm whitespace-pre-line">{ordine.note}</p>
          </SezioneCard>
        )}

        {/* ── Dati economici e totali ── */}
        <SezioneCard icon={TagIcon} title="Dati economici e totali">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-4">
            <CampoRO label="Sconto" value={`${ordine.sconto_percentuale}%`} />
            <CampoRO label="Aliquota IVA" value={`${ordine.aliquota_iva}%`} />
            <CampoRO label="Metodo di pagamento" value={ordine.metodo_pagamento_display} />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
            <div>
              <p className="text-xs text-bark-500">Q.tà non omaggio</p>
              <p className="font-display font-bold text-bark-800">{ordine.qta_non_omaggio}</p>
            </div>
            <div>
              <p className="text-xs text-bark-500">Omaggi totale</p>
              <p className="font-display font-bold text-bark-800">{ordine.qta_omaggio}</p>
            </div>
            <div>
              <p className="text-xs text-bark-500">Q.tà totali</p>
              <p className="font-display font-bold text-bark-800">{ordine.qta_totale}</p>
            </div>
            <div>
              <p className="text-xs text-bark-500">P. medio</p>
              <p className="font-display font-bold text-bark-800">{fmtCurrency(ordine.prezzo_medio)}</p>
            </div>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center mt-4 pt-4 border-t border-bark-200">
            <div>
              <p className="text-xs text-bark-500">Imponibile</p>
              <p className="font-display font-bold text-bark-800">{fmtCurrency(ordine.imponibile_lordo)}</p>
            </div>
            <div>
              <p className="text-xs text-bark-500">Sconto ({ordine.sconto_percentuale}%)</p>
              <p className="font-display font-bold text-amber-700">– {fmtCurrency(ordine.importo_sconto)}</p>
            </div>
            <div>
              <p className="text-xs text-bark-500">IVA ({ordine.aliquota_iva}%)</p>
              <p className="font-display font-bold text-bark-800">{fmtCurrency(ordine.importo_iva)}</p>
            </div>
            <div>
              <p className="text-xs text-bark-500">Netto Ordine</p>
              <p className="font-display font-bold text-bark-800">{fmtCurrency(ordine.imponibile_netto)}</p>
            </div>
          </div>
          <div className="mt-4 bg-wine-700 text-white rounded-lg py-3 text-center">
            <p className="text-xs opacity-80">Totale con IVA (Valore Ordine)</p>
            <p className="font-display font-bold text-xl">{fmtCurrency(ordine.totale)}</p>
          </div>
        </SezioneCard>

        <div className="flex justify-end gap-3 pt-2">
          <button onClick={onClose} className="btn-secondary">Chiudi</button>
          <button onClick={() => window.open(ordini.pdfDdtUrl(ordine.id), '_blank')}
            className="btn-secondary flex items-center gap-2">
            <Truck className="w-4 h-4" /> Genera PDF trasporto
          </button>
          <button onClick={() => window.open(ordini.pdfUrl(ordine.id), '_blank')}
            className="btn-primary flex items-center gap-2">
            <Download className="w-4 h-4" /> Genera PDF
          </button>
        </div>
      </div>
    </ModalFullscreen>
  );
}

// ─────────────────────────────────────────────────────────────────────────
//                          Componenti di supporto
// ─────────────────────────────────────────────────────────────────────────

// Icona a pulsante per i toggle rapidi nella lista ordini (spedito/consegnato/
// saldato/provvigione): bordo + sfondo pieno quando attiva, per far capire
// chiaramente che è cliccabile e qual è lo stato attuale.
function ToggleIcon({ active, icon: Icon, onClick, title }) {
  return (
    <button onClick={onClick} title={title} type="button"
      className={`p-1.5 rounded-lg border transition-all ${
        active
          ? 'bg-olive-500 border-olive-500 text-white shadow-sm hover:bg-olive-600'
          : 'bg-white border-bark-200 text-bark-400 hover:border-wine-400 hover:text-wine-600 hover:bg-wine-50'
      }`}>
      <Icon className="w-3.5 h-3.5" />
    </button>
  );
}

function SezioneCard({ icon: Icon, title, required, children }) {
  return (
    <div className="bg-white rounded-xl border border-bark-100 p-4">
      <h3 className="text-sm font-bold text-bark-700 mb-3 flex items-center gap-2">
        {Icon && <Icon className="w-4 h-4 text-wine-600" />}
        {title}
        {required && <span className="text-red-500">*</span>}
      </h3>
      {children}
    </div>
  );
}

/**
 * Modal a tutta larghezza (più grande di quello base in components/Modal).
 * Replica lo stile ma offre più spazio per form complessi.
 */
function ModalFullscreen({ title, subtitle, children, onClose }) {
  return (
    <div className="fixed inset-0 z-50 flex items-start sm:items-center justify-center p-2 sm:p-4">
      <div className="absolute inset-0 bg-bark-950/40 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-[#faf8f5] rounded-2xl shadow-2xl animate-fade-in
        w-full max-w-5xl max-h-[95vh] flex flex-col">
        <div className="flex items-start justify-between px-6 py-4 border-b border-bark-100 bg-white rounded-t-2xl">
          <div>
            <h3 className="font-display text-xl font-semibold text-bark-900">{title}</h3>
            {subtitle && <p className="text-xs text-bark-500 mt-0.5">{subtitle}</p>}
          </div>
          <button onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-bark-100 transition-colors">
            <XCircle className="w-5 h-5 text-bark-500" />
          </button>
        </div>
        <div className="px-6 py-5 overflow-y-auto flex-1">
          {children}
        </div>
      </div>
    </div>
  );
}
