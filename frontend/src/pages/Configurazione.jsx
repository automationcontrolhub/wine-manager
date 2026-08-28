import React, { useEffect, useState } from 'react';
import toast from 'react-hot-toast';
import {
  Plus, Trash2, Settings, Package, Hexagon, Circle, Tag, ShieldCheck,
  Grape, Edit3, Gift, Users, UserCog, Wine, Search,
} from 'lucide-react';
import Modal from '../components/Modal';
import { useConfirm } from '../components/ConfirmDialog';
import {
  tipoCartone, tipoTappo, tipoBottiglia,
  tipoEtichetta, tipoCapsula, tipoCestello, tipoGadget,
  clienti, agenti, geografia,
} from '../api/client';
import { TipologieVinoContent } from './TipologieVino';

const SEZIONI = [
  {
    key: 'cartone', label: 'Cartoni', icon: Package, api: tipoCartone,
    campi: [
      { name: 'nome', label: 'Nome', type: 'text', required: true },
      { name: 'capacita_bottiglie', label: 'Capacità (n° bottiglie)', type: 'number', required: true },
    ],
    colonne: ['nome', 'capacita_bottiglie', 'quantita'],
    colonneLabel: ['Nome', 'Capacità', 'Scorta'],
  },
  {
    key: 'tappo', label: 'Tappi', icon: Hexagon, api: tipoTappo,
    campi: [{ name: 'nome', label: 'Nome', type: 'text', required: true }],
    colonne: ['nome', 'quantita'],
    colonneLabel: ['Nome', 'Scorta'],
  },
  {
    key: 'bottiglia', label: 'Bottiglie', icon: Circle, api: tipoBottiglia,
    campi: [
      { name: 'nome', label: 'Nome', type: 'text', required: true },
      { name: 'capacita_litri', label: 'Capacità (litri)', type: 'number', step: '0.01', required: true },
    ],
    colonne: ['nome', 'capacita_litri', 'quantita'],
    colonneLabel: ['Nome', 'Capacità (L)', 'Scorta'],
  },
  {
    key: 'etichetta', label: 'Etichette', icon: Tag, api: tipoEtichetta,
    campi: [{ name: 'nome', label: 'Nome', type: 'text', required: true }],
    colonne: ['nome', 'quantita'],
    colonneLabel: ['Nome', 'Scorta'],
  },
  {
    key: 'capsula', label: 'Capsule', icon: ShieldCheck, api: tipoCapsula,
    campi: [{ name: 'nome', label: 'Nome', type: 'text', required: true }],
    colonne: ['nome', 'quantita'],
    colonneLabel: ['Nome', 'Scorta'],
  },
  {
    key: 'cestello', label: 'Cestelli', icon: Grape, api: tipoCestello,
    campi: [{ name: 'nome', label: 'Nome', type: 'text', required: true }],
    colonne: ['nome', 'quantita'],
    colonneLabel: ['Nome', 'Scorta'],
  },
  {
    key: 'gadget', label: 'Gadget', icon: Gift, api: tipoGadget,
    campi: [{ name: 'nome', label: 'Nome', type: 'text', required: true }],
    colonne: ['nome', 'quantita'],
    colonneLabel: ['Nome', 'Scorta'],
  },
  // ── Vini (tab speciale: renderizza TipologieVinoContent) ─────────────
  {
    key: 'vino', label: 'Vini', icon: Wine, isVino: true,
  },
  // ── Anagrafiche ──────────────────────────────────────────────────────
  {
    key: 'cliente', label: 'Clienti', icon: Users, api: clienti, isAnagrafica: true,
    isClienteCustom: true,
    campi: [],
    colonne: ['numero', 'ragione_sociale', 'agente_venditore', 'fatt_citta_nome', 'fatt_provincia_sigla', 'piva', 'fatt_telefono'],
    colonneLabel: ['N°', 'Ragione sociale', 'Agente', 'Città', 'Prov.', 'P.IVA', 'Telefono'],
    singolare: 'cliente',
  },
  {
    key: 'agente', label: 'Agenti', icon: UserCog, api: agenti, isAnagrafica: true,
    isAgenteCustom: true,
    campi: [],
    colonne: ['venditore', 'codice', 'cognome', 'regione_nome', 'province_dati'],
    colonneLabel: ['Venditore', 'Codice', 'Cognome', 'Regione', 'Province'],
    singolare: 'agente',
  },
];

export default function Configurazione() {
  const confirm = useConfirm();
  const [data, setData] = useState({});
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('cartone');
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({});
  const [editingId, setEditingId] = useState(null);
  const [clienteSearch, setClienteSearch] = useState('');

  // Carica solo le sezioni che hanno un'api (cioè non 'vino')
  const sezioniDati = SEZIONI.filter(s => s.api);

  const loadAll = async () => {
    setLoading(true);
    const responses = await Promise.all(sezioniDati.map(sez => sez.api.list().catch(() => [])));
    const results = {};
    sezioniDati.forEach((sez, i) => {
      const res = responses[i];
      results[sez.key] = Array.isArray(res) ? res : (res.results || []);
    });
    setData(results);
    setLoading(false);
  };

  useEffect(() => { loadAll(); }, []);

  const currentSection = SEZIONI.find(s => s.key === activeTab);

  const openCreate = () => {
    setEditingId(null);
    setForm({});
    setShowModal(true);
  };

  const openEdit = (item) => {
    setEditingId(item.id);
    if (currentSection?.isClienteCustom) {
      setForm({
        numero: item.numero,
        agente: item.agente ?? '',
        ragione_sociale: item.ragione_sociale ?? '',
        rating: item.rating ?? '',
        fatt_paese: item.fatt_paese ?? '',
        fatt_provincia: item.fatt_provincia ?? '',
        fatt_citta: item.fatt_citta ?? '',
        fatt_provincia_testo: item.fatt_provincia_testo ?? '',
        fatt_citta_testo: item.fatt_citta_testo ?? '',
        fatt_cap: item.fatt_cap ?? '',
        fatt_via: item.fatt_via ?? '',
        fatt_civico: item.fatt_civico ?? '',
        piva: item.piva ?? '',
        codice_univoco: item.codice_univoco ?? '',
        pec: item.pec ?? '',
        fatt_telefono: item.fatt_telefono ?? '',
        fatt_email: item.fatt_email ?? '',
        sped_paese: item.sped_paese ?? '',
        sped_provincia: item.sped_provincia ?? '',
        sped_citta: item.sped_citta ?? '',
        sped_provincia_testo: item.sped_provincia_testo ?? '',
        sped_citta_testo: item.sped_citta_testo ?? '',
        sped_cap: item.sped_cap ?? '',
        sped_via: item.sped_via ?? '',
        sped_civico: item.sped_civico ?? '',
        referente_ordine: item.referente_ordine ?? '',
        sped_telefono: item.sped_telefono ?? '',
        chiusura_settimanale: item.chiusura_settimanale ?? [],
      });
    } else if (currentSection?.isAgenteCustom) {
      setForm({
        codice: item.codice ?? '',
        cognome: item.cognome ?? '',
        regione: item.regione ?? '',
        province: item.province ?? [],
      });
    } else {
      const initialForm = {};
      currentSection.campi.forEach(c => {
        initialForm[c.name] = item[c.name] ?? '';
      });
      setForm(initialForm);
    }
    setShowModal(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      // Normalizza i campi FK vuoti a null
      const payload = { ...form };
      if (currentSection?.isClienteCustom) {
        ['agente', 'fatt_paese', 'fatt_provincia', 'fatt_citta',
         'sped_paese', 'sped_provincia', 'sped_citta'].forEach(k => {
          if (payload[k] === '' || payload[k] === undefined) payload[k] = null;
          else if (payload[k] != null) payload[k] = Number(payload[k]);
        });
        delete payload.numero;
      }
      if (currentSection?.isAgenteCustom) {
        payload.regione = (payload.regione === '' || payload.regione == null) ? null : Number(payload.regione);
        payload.province = (payload.province || []).map(Number);
      }
      if (editingId) {
        await currentSection.api.update(editingId, payload);
        toast.success(`${labelSingolare(currentSection)} aggiornato!`);
      } else {
        await currentSection.api.create(payload);
        toast.success(`${labelSingolare(currentSection)} creato!`);
      }
      setShowModal(false);
      setForm({});
      setEditingId(null);
      loadAll();
    } catch (e) {
      const msg = e.response?.data;
      toast.error(typeof msg === 'string' ? msg : JSON.stringify(msg) || 'Errore');
    }
  };

  const handleDelete = async (item) => {
    const sing = labelSingolare(currentSection);
    const nomeItem = item.ragione_sociale || item.venditore || `#${item.id}`;
    const ok = await confirm({
      title: `Elimina ${sing}`,
      message: `Stai per eliminare "${nomeItem}". Questa azione non può essere annullata.\n\nNota: l'eliminazione fallirà se è in uso (es: cliente con ordini, agente associato a ordini).`,
      confirmLabel: 'Elimina',
      variant: 'danger',
    });
    if (!ok) return;
    try {
      await currentSection.api.delete(item.id);
      toast.success('Eliminato!');
      loadAll();
    } catch {
      toast.error("Impossibile eliminare: potrebbe essere in uso (ad esempio in un ordine o in una tipologia di vino).");
    }
  };

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <div className="w-8 h-8 border-3 border-wine-300 border-t-wine-700 rounded-full animate-spin" />
    </div>
  );

  const itemsGrezzi = data[activeTab] || [];

  // Ricerca clienti: un'unica barra che cerca su ragione sociale, agente,
  // P.IVA, referente ordine, provincia e città di fatturazione.
  const items = (activeTab === 'cliente' && clienteSearch.trim())
    ? itemsGrezzi.filter(c => {
        const q = clienteSearch.trim().toLowerCase();
        const campi = [
          c.ragione_sociale, c.agente_venditore, c.piva, c.referente_ordine,
          c.fatt_provincia_nome, c.fatt_provincia_sigla, c.fatt_citta_nome, c.fatt_citta_testo,
        ];
        return campi.some(v => (v || '').toLowerCase().includes(q));
      })
    : itemsGrezzi;

  // Raggruppamento tab in 3 categorie
  const tabsMateriali = SEZIONI.filter(s => !s.isAnagrafica && !s.isVino);
  const tabsVino = SEZIONI.filter(s => s.isVino);
  const tabsAnagrafica = SEZIONI.filter(s => s.isAnagrafica);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="page-title flex items-center gap-3">
          <Settings className="w-8 h-8 text-bark-400" />
          Configurazione
        </h1>
        <p className="text-bark-500">Gestisci tipologie di materiali, vini, clienti e agenti</p>
      </div>

      {/* Tabs materiali */}
      <div>
        <p className="text-xs font-bold uppercase tracking-wider text-bark-500 mb-2">Materiali</p>
        <div className="flex gap-1 bg-bark-100 rounded-xl p-1 flex-wrap">
          {tabsMateriali.map(sez => (
            <TabButton key={sez.key} sez={sez} active={activeTab === sez.key}
              count={(data[sez.key] || []).length}
              onClick={() => setActiveTab(sez.key)} />
          ))}
        </div>
      </div>

      {/* Tabs vino */}
      <div>
        <p className="text-xs font-bold uppercase tracking-wider text-bark-500 mb-2">Vino</p>
        <div className="flex gap-1 bg-bark-100 rounded-xl p-1 flex-wrap">
          {tabsVino.map(sez => (
            <TabButton key={sez.key} sez={sez} active={activeTab === sez.key}
              onClick={() => setActiveTab(sez.key)} />
          ))}
        </div>
      </div>

      {/* Tabs anagrafica */}
      <div>
        <p className="text-xs font-bold uppercase tracking-wider text-bark-500 mb-2">Anagrafica</p>
        <div className="flex gap-1 bg-bark-100 rounded-xl p-1 flex-wrap">
          {tabsAnagrafica.map(sez => (
            <TabButton key={sez.key} sez={sez} active={activeTab === sez.key}
              count={(data[sez.key] || []).length}
              onClick={() => setActiveTab(sez.key)} />
          ))}
        </div>
      </div>

      {/* Contenuto sezione attiva */}
      {currentSection?.isVino ? (
        <div className="animate-fade-in">
          <TipologieVinoContent embedded={true} />
        </div>
      ) : (
        <div className="card animate-fade-in">
          <div className="flex items-center justify-between mb-4">
            <h2 className="section-title mb-0 flex items-center gap-2">
              {React.createElement(currentSection.icon, { className: 'w-5 h-5 text-wine-600' })}
              {currentSection.label}
            </h2>
            <button onClick={openCreate} className="btn-primary flex items-center gap-2">
              <Plus className="w-4 h-4" />
              {currentSection.isAnagrafica ? `Nuovo ${labelSingolare(currentSection)}` : 'Aggiungi'}
            </button>
          </div>

          {activeTab === 'cliente' && (
            <div className="relative w-full max-w-md mb-4">
              <Search className="w-4 h-4 text-bark-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input type="text"
                placeholder="Cerca per ragione sociale, agente, P.IVA, referente, provincia o città..."
                className="input-field pl-9"
                value={clienteSearch} onChange={e => setClienteSearch(e.target.value)} />
            </div>
          )}

          {items.length === 0 ? (
            <div className="text-center py-8">
              {activeTab === 'cliente' && clienteSearch.trim() ? (
                <>
                  <Search className="w-12 h-12 text-bark-300 mx-auto mb-3" />
                  <p className="text-bark-500">Nessun cliente trovato per "{clienteSearch}".</p>
                </>
              ) : (
                <>
                  {React.createElement(currentSection.icon, { className: 'w-12 h-12 text-bark-300 mx-auto mb-3' })}
                  <p className="text-bark-500">
                    {currentSection.isAnagrafica
                      ? `Nessun ${labelSingolare(currentSection)} configurato.`
                      : `Nessun tipo di ${currentSection.label.toLowerCase()} configurato.`}
                  </p>
                  <p className="text-bark-400 text-sm mt-1">
                    Clicca "{currentSection.isAnagrafica ? `Nuovo ${labelSingolare(currentSection)}` : 'Aggiungi'}" per crearne uno.
                  </p>
                </>
              )}
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-bark-100">
                    {currentSection.colonneLabel.map((col, i) => (
                      <th key={i} className="table-header">{col}</th>
                    ))}
                    <th className="table-header w-24">Azioni</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map(item => (
                    <tr key={item.id} className="border-b border-bark-50 hover:bg-bark-50/50 transition-colors">
                      {currentSection.colonne.map((col, i) => (
                        <td key={i} className={`table-cell ${
                          col === 'quantita' ? 'font-semibold' :
                          (col === 'cognome' || col === 'venditore' || col === 'ragione_sociale') ? 'font-semibold text-bark-900' : ''
                        }`}>
                          {col === 'quantita' ? (
                            <span className={item[col] > 0 ? 'text-olive-700' : 'text-red-500'}>
                              {item[col]?.toLocaleString('it-IT')}
                            </span>
                          ) : Array.isArray(item[col]) ? (
                            item[col].length > 0
                              ? item[col].map(p => p.sigla || p.nome).join(', ')
                              : <span className="text-bark-300">—</span>
                          ) : (
                            item[col] || <span className="text-bark-300">—</span>
                          )}
                        </td>
                      ))}
                      <td className="table-cell">
                        <div className="flex gap-1">
                          <button onClick={() => openEdit(item)}
                            className="p-1.5 rounded-lg hover:bg-wine-50 text-bark-400 hover:text-wine-600 transition-colors"
                            title="Modifica">
                            <Edit3 className="w-4 h-4" />
                          </button>
                          <button onClick={() => handleDelete(item)}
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
      )}

      {!currentSection?.isVino && (
        <Modal open={showModal} onClose={() => setShowModal(false)}
          wide={currentSection?.isAnagrafica}
          title={editingId
            ? `Modifica ${labelSingolare(currentSection)}`
            : currentSection?.isAnagrafica
              ? `Nuovo ${labelSingolare(currentSection)}`
              : `Nuovo tipo di ${labelSingolare(currentSection)}`}>
          {currentSection?.isClienteCustom ? (
            <ClienteForm
              form={form}
              setForm={setForm}
              editingId={editingId}
              onSubmit={handleSubmit}
              onCancel={() => setShowModal(false)}
              agentiList={data.agente || []}
            />
          ) : currentSection?.isAgenteCustom ? (
            <AgenteForm
              form={form}
              setForm={setForm}
              editingId={editingId}
              onSubmit={handleSubmit}
              onCancel={() => setShowModal(false)}
            />
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className={currentSection?.isAnagrafica ? 'grid grid-cols-1 sm:grid-cols-2 gap-4' : 'space-y-4'}>
                {currentSection?.campi.map(campo => (
                  <div key={campo.name} className={campo.type === 'textarea' ? 'sm:col-span-2' : ''}>
                    <label className="label">{campo.label}{campo.required && ' *'}</label>
                    {campo.type === 'textarea' ? (
                      <textarea
                        className="input-field min-h-[80px]"
                        placeholder={campo.label}
                        value={form[campo.name] ?? ''}
                        onChange={e => setForm({ ...form, [campo.name]: e.target.value })}
                      />
                    ) : (
                      <input
                        type={campo.type}
                        step={campo.step}
                        required={campo.required}
                        className="input-field"
                        placeholder={campo.label}
                        value={form[campo.name] ?? ''}
                        onChange={e => setForm({ ...form, [campo.name]: e.target.value })}
                      />
                    )}
                  </div>
                ))}
              </div>
              <div className="flex justify-end gap-3 pt-4 border-t border-bark-100">
                <button type="button" onClick={() => setShowModal(false)} className="btn-secondary">Annulla</button>
                <button type="submit" className="btn-primary">
                  {editingId ? 'Salva Modifiche' : 'Crea'}
                </button>
              </div>
            </form>
          )}
        </Modal>
      )}
    </div>
  );
}

// ─── Sotto-componente indirizzo riusabile (fatturazione / spedizione) ─────
//
// Per l'Italia: elenco paese → regione → provincia → città (come già usato
// per i clienti). La regione serve solo a filtrare la provincia: non viene
// salvata (è derivabile da provincia → regione), per questo è tenuta come
// stato locale del componente e ricostruita in modifica risalendo dalla
// provincia già salvata.
// Per l'estero: solo il paese è a elenco, il resto è testo libero.

function IndirizzoFields({ prefix, titolo, form, setForm, paesi, loadingGeo }) {
  const [regioneSel, setRegioneSel] = React.useState('');
  const [regioni, setRegioni] = React.useState([]);
  const [province, setProvince] = React.useState([]);
  const [citta, setCitta] = React.useState([]);

  const kPaese = `${prefix}_paese`;
  const kProvincia = `${prefix}_provincia`;
  const kCitta = `${prefix}_citta`;
  const kProvinciaTesto = `${prefix}_provincia_testo`;
  const kCittaTesto = `${prefix}_citta_testo`;
  const kCap = `${prefix}_cap`;
  const kVia = `${prefix}_via`;
  const kCivico = `${prefix}_civico`;

  const paeseSel = paesi.find(p => p.id === Number(form[kPaese]));
  const isItalia = paeseSel?.nome === 'Italia';

  // In modifica: risali alla regione a partire dalla provincia già salvata.
  React.useEffect(() => {
    if (form[kProvincia]) {
      geografia.province().then(all => {
        const match = all.find(p => p.id === Number(form[kProvincia]));
        if (match) setRegioneSel(String(match.regione));
      }).catch(() => {});
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  React.useEffect(() => {
    if (!isItalia) { setRegioni([]); return; }
    geografia.regioni().then(setRegioni).catch(() => setRegioni([]));
  }, [isItalia]);

  React.useEffect(() => {
    if (!regioneSel) { setProvince([]); return; }
    geografia.province(regioneSel).then(setProvince).catch(() => setProvince([]));
  }, [regioneSel]);

  React.useEffect(() => {
    if (!form[kProvincia]) { setCitta([]); return; }
    geografia.citta(form[kProvincia]).then(setCitta).catch(() => setCitta([]));
  }, [form[kProvincia]]);

  const cittaSelezionata = citta.find(c => c.id === Number(form[kCitta]));
  const capDisponibili = cittaSelezionata?.cap_list || [];

  const onChangePaese = (v) => {
    setRegioneSel('');
    setForm({
      ...form, [kPaese]: v, [kProvincia]: '', [kCitta]: '',
      [kProvinciaTesto]: '', [kCittaTesto]: '', [kCap]: '',
    });
  };
  const onChangeRegione = (v) => {
    setRegioneSel(v);
    setForm({ ...form, [kProvincia]: '', [kCitta]: '', [kCap]: '', [kCittaTesto]: '' });
  };
  const onChangeProvincia = (v) => {
    setForm({ ...form, [kProvincia]: v, [kCitta]: '', [kCap]: '', [kCittaTesto]: '' });
  };
  const onChangeCitta = (v) => {
    const c = citta.find(x => x.id === Number(v));
    const caps = c?.cap_list || [];
    setForm({ ...form, [kCitta]: v, [kCap]: caps.length === 1 ? caps[0] : '', [kCittaTesto]: '' });
  };

  return (
    <div className="bg-bark-50/50 p-4 rounded-lg space-y-3 border border-bark-100">
      <p className="text-xs font-bold uppercase tracking-wider text-bark-500">{titolo}</p>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div>
          <label className="label">Paese</label>
          <select className="select-field" value={form[kPaese] ?? ''}
            onChange={e => onChangePaese(e.target.value)}
            disabled={loadingGeo}>
            <option value="">— Seleziona paese —</option>
            {paesi.map(p => (
              <option key={p.id} value={p.id}>{p.nome}</option>
            ))}
          </select>
        </div>

        {!form[kPaese] ? null : isItalia ? (
          <>
            <div>
              <label className="label">Regione</label>
              <select className="select-field" value={regioneSel}
                onChange={e => onChangeRegione(e.target.value)}
                disabled={regioni.length === 0}>
                <option value="">— Seleziona regione —</option>
                {regioni.map(r => (
                  <option key={r.id} value={r.id}>{r.nome}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Provincia</label>
              <select className="select-field" value={form[kProvincia] ?? ''}
                onChange={e => onChangeProvincia(e.target.value)}
                disabled={!regioneSel || province.length === 0}>
                <option value="">— Seleziona provincia —</option>
                {province.map(p => (
                  <option key={p.id} value={p.id}>
                    {p.nome}{p.sigla ? ` (${p.sigla})` : ''}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Città</label>
              <select className="select-field" value={form[kCitta] ?? ''}
                onChange={e => onChangeCitta(e.target.value)}
                disabled={!form[kProvincia] || citta.length === 0}>
                <option value="">— Seleziona città —</option>
                {citta.map(c => (
                  <option key={c.id} value={c.id}>{c.nome}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Frazione / località (opzionale)</label>
              <input type="text" className="input-field"
                placeholder="es. Marina di Ragusa"
                value={form[kCittaTesto] ?? ''}
                onChange={e => setForm({ ...form, [kCittaTesto]: e.target.value })} />
            </div>
            <div>
              <label className="label">CAP</label>
              {capDisponibili.length > 1 ? (
                <select className="select-field" value={form[kCap] ?? ''}
                  onChange={e => setForm({ ...form, [kCap]: e.target.value })}>
                  <option value="">— Seleziona CAP —</option>
                  {capDisponibili.map(cap => (
                    <option key={cap} value={cap}>{cap}</option>
                  ))}
                </select>
              ) : (
                <input type="text" className="input-field"
                  placeholder={capDisponibili[0] || 'CAP'}
                  value={form[kCap] ?? ''}
                  onChange={e => setForm({ ...form, [kCap]: e.target.value })} />
              )}
            </div>
          </>
        ) : (
          <>
            <div>
              <label className="label">Provincia / Stato</label>
              <input type="text" className="input-field" placeholder="Provincia o stato"
                value={form[kProvinciaTesto] ?? ''}
                onChange={e => setForm({ ...form, [kProvinciaTesto]: e.target.value })} />
            </div>
            <div>
              <label className="label">Città</label>
              <input type="text" className="input-field" placeholder="Città"
                value={form[kCittaTesto] ?? ''}
                onChange={e => setForm({ ...form, [kCittaTesto]: e.target.value })} />
            </div>
            <div>
              <label className="label">CAP</label>
              <input type="text" className="input-field" placeholder="CAP"
                value={form[kCap] ?? ''}
                onChange={e => setForm({ ...form, [kCap]: e.target.value })} />
            </div>
          </>
        )}

        <div>
          <label className="label">Via</label>
          <input type="text" className="input-field" placeholder="Via Roma"
            value={form[kVia] ?? ''}
            onChange={e => setForm({ ...form, [kVia]: e.target.value })} />
        </div>
        <div>
          <label className="label">Numero civico</label>
          <input type="text" className="input-field" placeholder="12"
            value={form[kCivico] ?? ''}
            onChange={e => setForm({ ...form, [kCivico]: e.target.value })} />
        </div>
      </div>
    </div>
  );
}

const GIORNI_SETTIMANA = [
  ['LUN', 'Lunedì'], ['MAR', 'Martedì'], ['MER', 'Mercoledì'], ['GIO', 'Giovedì'],
  ['VEN', 'Venerdì'], ['SAB', 'Sabato'], ['DOM', 'Domenica'],
];

// ─── Componente ClienteForm: Info / Dati fatturazione / Dati spedizione ───

function ClienteForm({ form, setForm, editingId, onSubmit, onCancel, agentiList }) {
  const [paesi, setPaesi] = React.useState([]);
  const [loadingGeo, setLoadingGeo] = React.useState(true);

  React.useEffect(() => {
    geografia.paesi().then(setPaesi).catch(() => {
      toast.error('Errore caricamento paesi');
    }).finally(() => setLoadingGeo(false));
  }, []);

  return (
    <form onSubmit={onSubmit} className="space-y-6">
      {/* ── INFO ── */}
      <div>
        <p className="text-xs font-bold uppercase tracking-wider text-bark-500 mb-2">Info</p>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="label">Numero</label>
            <input type="text" disabled className="input-field bg-bark-50 text-bark-400"
              value={editingId ? (form.numero ?? '') : 'Assegnato automaticamente'} />
          </div>
          <div>
            <label className="label">Agente</label>
            <select className="select-field" value={form.agente ?? ''}
              onChange={e => setForm({ ...form, agente: e.target.value })}>
              <option value="">Nessun agente</option>
              {agentiList.map(a => (
                <option key={a.id} value={a.id}>{a.venditore}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* ── DATI FATTURAZIONE ── */}
      <div>
        <p className="text-xs font-bold uppercase tracking-wider text-bark-500 mb-2">Dati fatturazione</p>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-3">
          <div>
            <label className="label">Ragione sociale</label>
            <input type="text" className="input-field" placeholder="Ragione sociale"
              value={form.ragione_sociale ?? ''}
              onChange={e => setForm({ ...form, ragione_sociale: e.target.value })} />
          </div>
          <div>
            <label className="label">Rating</label>
            <input type="text" className="input-field" placeholder="Numero o testo"
              value={form.rating ?? ''}
              onChange={e => setForm({ ...form, rating: e.target.value })} />
          </div>
        </div>

        <IndirizzoFields prefix="fatt" titolo="Indirizzo fatturazione"
          form={form} setForm={setForm} paesi={paesi} loadingGeo={loadingGeo} />

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-3">
          <div>
            <label className="label">P.IVA</label>
            <input type="text" className="input-field" placeholder="P.IVA"
              value={form.piva ?? ''}
              onChange={e => setForm({ ...form, piva: e.target.value })} />
          </div>
          <div>
            <label className="label">Codice univoco</label>
            <input type="text" className="input-field" placeholder="Codice univoco"
              value={form.codice_univoco ?? ''}
              onChange={e => setForm({ ...form, codice_univoco: e.target.value })} />
          </div>
          <div>
            <label className="label">PEC</label>
            <input type="email" className="input-field" placeholder="PEC"
              value={form.pec ?? ''}
              onChange={e => setForm({ ...form, pec: e.target.value })} />
          </div>
          <div>
            <label className="label">Telefono fatturazione</label>
            <input type="tel" className="input-field" placeholder="Telefono"
              value={form.fatt_telefono ?? ''}
              onChange={e => setForm({ ...form, fatt_telefono: e.target.value })} />
          </div>
          <div className="sm:col-span-2">
            <label className="label">Email</label>
            <input type="email" className="input-field" placeholder="Email"
              value={form.fatt_email ?? ''}
              onChange={e => setForm({ ...form, fatt_email: e.target.value })} />
          </div>
        </div>
      </div>

      {/* ── DATI SPEDIZIONE ── */}
      <div>
        <p className="text-xs font-bold uppercase tracking-wider text-bark-500 mb-2">Dati spedizione</p>

        <IndirizzoFields prefix="sped" titolo="Indirizzo spedizione"
          form={form} setForm={setForm} paesi={paesi} loadingGeo={loadingGeo} />

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-3">
          <div>
            <label className="label">Nome referente ordine</label>
            <input type="text" className="input-field" placeholder="Referente"
              value={form.referente_ordine ?? ''}
              onChange={e => setForm({ ...form, referente_ordine: e.target.value })} />
          </div>
          <div>
            <label className="label">Numero di telefono</label>
            <input type="tel" className="input-field" placeholder="Telefono"
              value={form.sped_telefono ?? ''}
              onChange={e => setForm({ ...form, sped_telefono: e.target.value })} />
          </div>
          <div className="sm:col-span-2">
            <label className="label">Chiusura settimanale</label>
            <div className="flex flex-wrap gap-2">
              {GIORNI_SETTIMANA.map(([v, l]) => {
                const giorni = form.chiusura_settimanale || [];
                const checked = giorni.includes(v);
                const toggle = () => setForm({
                  ...form,
                  chiusura_settimanale: checked ? giorni.filter(g => g !== v) : [...giorni, v],
                });
                return (
                  <label key={v}
                    className={`px-3 py-1.5 rounded-lg border text-sm cursor-pointer transition-colors ${
                      checked
                        ? 'bg-wine-600 text-white border-wine-600'
                        : 'bg-white border-bark-200 text-bark-600 hover:border-wine-300'
                    }`}>
                    <input type="checkbox" className="hidden" checked={checked} onChange={toggle} />
                    {l}
                  </label>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      <div className="flex justify-end gap-3 pt-4 border-t border-bark-100">
        <button type="button" onClick={onCancel} className="btn-secondary">Annulla</button>
        <button type="submit" className="btn-primary">
          {editingId ? 'Salva Modifiche' : 'Crea'}
        </button>
      </div>
    </form>
  );
}

// ─── Componente AgenteForm: regione singola, province multiple ────────────

function AgenteForm({ form, setForm, editingId, onSubmit, onCancel }) {
  const [regioni, setRegioni] = React.useState([]);
  const [province, setProvince] = React.useState([]);
  const [loadingGeo, setLoadingGeo] = React.useState(true);

  React.useEffect(() => {
    geografia.regioni().then(setRegioni).catch(() => {
      toast.error('Errore caricamento regioni');
    }).finally(() => setLoadingGeo(false));
  }, []);

  React.useEffect(() => {
    if (!form.regione) {
      setProvince([]);
      return;
    }
    geografia.province(form.regione).then(setProvince).catch(() => setProvince([]));
  }, [form.regione]);

  const onChangeRegione = (v) => {
    setForm({ ...form, regione: v, province: [] });
  };

  const toggleProvincia = (id) => {
    const current = form.province || [];
    const next = current.includes(id) ? current.filter(x => x !== id) : [...current, id];
    setForm({ ...form, province: next });
  };

  return (
    <form onSubmit={onSubmit} className="space-y-4">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="label">Codice *</label>
          <input type="text" required className="input-field" placeholder="es. 001"
            value={form.codice ?? ''}
            onChange={e => setForm({ ...form, codice: e.target.value })} />
        </div>
        <div>
          <label className="label">Cognome *</label>
          <input type="text" required className="input-field" placeholder="Cognome"
            value={form.cognome ?? ''}
            onChange={e => setForm({ ...form, cognome: e.target.value })} />
        </div>
      </div>

      <div className="bg-bark-50/50 p-4 rounded-lg space-y-3 border border-bark-100">
        <p className="text-xs font-bold uppercase tracking-wider text-bark-500">Territorio</p>

        <div>
          <label className="label">Regione</label>
          <select className="select-field" value={form.regione ?? ''}
            onChange={e => onChangeRegione(e.target.value)}
            disabled={loadingGeo}>
            <option value="">— Seleziona regione —</option>
            {regioni.map(r => (
              <option key={r.id} value={r.id}>{r.nome}</option>
            ))}
          </select>
        </div>

        {form.regione && (
          <div>
            <label className="label">Province</label>
            {province.length === 0 ? (
              <p className="text-sm text-bark-400">Nessuna provincia disponibile per questa regione.</p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {province.map(p => {
                  const checked = (form.province || []).includes(p.id);
                  return (
                    <label key={p.id}
                      className={`px-3 py-1.5 rounded-lg border text-sm cursor-pointer transition-colors ${
                        checked
                          ? 'bg-wine-600 text-white border-wine-600'
                          : 'bg-white border-bark-200 text-bark-600 hover:border-wine-300'
                      }`}>
                      <input type="checkbox" className="hidden" checked={checked}
                        onChange={() => toggleProvincia(p.id)} />
                      {p.sigla || p.nome}
                    </label>
                  );
                })}
              </div>
            )}
          </div>
        )}
      </div>

      <div className="flex justify-end gap-3 pt-4 border-t border-bark-100">
        <button type="button" onClick={onCancel} className="btn-secondary">Annulla</button>
        <button type="submit" className="btn-primary">
          {editingId ? 'Salva Modifiche' : 'Crea'}
        </button>
      </div>
    </form>
  );
}

// ─── Helpers ───────────────────────────────────────────────────────────────

function labelSingolare(sez) {
  if (!sez) return '';
  if (sez.singolare) return sez.singolare;

  const eccezioni = {
    cartoni: 'cartone'
  };

  const label = sez.label.toLowerCase();

  if (eccezioni[label]) return eccezioni[label];

  return label
    .replace(/i$/, 'o')
    .replace(/e$/, 'a');
}

function TabButton({ sez, active, count, onClick }) {
  const Icon = sez.icon;
  return (
    <button
      onClick={onClick}
      className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold transition-all duration-200
        ${active
          ? 'bg-white text-bark-900 shadow-sm'
          : 'text-bark-500 hover:text-bark-700'
        }`}
    >
      <Icon className="w-4 h-4" />
      {sez.label}
      {count !== undefined && (
        <span className={`text-xs px-1.5 py-0.5 rounded-full ${
          active ? 'bg-bark-100 text-bark-600' : 'bg-bark-200/50 text-bark-400'
        }`}>
          {count}
        </span>
      )}
    </button>
  );
}
