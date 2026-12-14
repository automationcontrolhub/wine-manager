from datetime import date
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone


# ─── MATERIALI (tipologie gestite dall'utente) ─────────────────────────────

class TipoCartone(models.Model):
    """Tipologia di cartone — es: Normale 6 bott. 0.75, Spumante, ecc."""
    nome = models.CharField(max_length=120, unique=True)
    capacita_bottiglie = models.PositiveIntegerField(
        help_text="Quante bottiglie contiene (es: 6 per vino, 1 per spumante)"
    )
    quantita = models.PositiveIntegerField(default=0, help_text="Scorta in magazzino")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Tipi cartone"
        ordering = ['nome']

    def __str__(self):
        return f"{self.nome} ({self.capacita_bottiglie} bott.)"


class TipoTappo(models.Model):
    """Tipologia di tappo — es: Diam5, Diam10, Spumante, ecc."""
    nome = models.CharField(max_length=120, unique=True)
    quantita = models.PositiveIntegerField(default=0, help_text="Scorta in magazzino")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Tipi tappo"
        ordering = ['nome']

    def __str__(self):
        return self.nome


class TipoBottiglia(models.Model):
    """Tipologia di bottiglia — es: Tipo 1 0.75L, Spumante, ecc."""
    nome = models.CharField(max_length=120, unique=True)
    capacita_litri = models.DecimalField(max_digits=5, decimal_places=2, help_text="Capacità in litri")
    quantita = models.PositiveIntegerField(default=0, help_text="Scorta in magazzino")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Tipi bottiglia"
        ordering = ['nome']

    def __str__(self):
        return f"{self.nome} ({self.capacita_litri}L)"


class TipoEtichetta(models.Model):
    """Tipologia di etichetta — es: Tipo 1 0.75L, Tipo spumante, ecc."""
    nome = models.CharField(max_length=120, unique=True)
    quantita = models.PositiveIntegerField(default=0, help_text="Scorta in magazzino")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Tipi etichetta"
        ordering = ['nome']

    def __str__(self):
        return self.nome


class TipoCapsula(models.Model):
    """Tipologia di capsula — es: Tipo 1, Spumante, ecc."""
    nome = models.CharField(max_length=120, unique=True)
    quantita = models.PositiveIntegerField(default=0, help_text="Scorta in magazzino")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Tipi capsula"
        ordering = ['nome']

    def __str__(self):
        return self.nome


class TipoCestello(models.Model):
    """Tipologia di cestello (solo spumante)."""
    nome = models.CharField(max_length=120, unique=True)
    quantita = models.PositiveIntegerField(default=0, help_text="Scorta in magazzino")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Tipi cestello"
        ordering = ['nome']

    def __str__(self):
        return self.nome


class TipoGadget(models.Model):
    """Tipologia di gadget — es: Apribottiglie, Sacchetto regalo, ecc."""
    nome = models.CharField(max_length=120, unique=True)
    quantita = models.PositiveIntegerField(default=0, help_text="Scorta in magazzino")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Tipi gadget"
        ordering = ['nome']

    def __str__(self):
        return self.nome


# ─── FAMIGLIA e TIPOLOGIA VINO ────────────────────────────────────────────

class FamigliaVino(models.Model):
    """
    Famiglia/categoria — es: Spumante, Etna DOC, Contrade, Cru.
    """
    nome = models.CharField(max_length=120, unique=True)
    is_spumante = models.BooleanField(default=False, help_text="Se True, richiede cestello")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Famiglie vino"
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Silos(models.Model):
    """
    Contenitore fisico di vino sfuso — es: Etna DOC Rosso, SN35 Brut Nature.
    Una famiglia può avere più silos (es. Rosso, Riserva); più tipologie di
    imbottigliamento (formati) possono attingere allo stesso silos.
    """
    famiglia = models.ForeignKey(FamigliaVino, on_delete=models.CASCADE, related_name='silos')
    nome = models.CharField(max_length=200, help_text="es: Rosso, Brut Nature...")
    quantita_litri = models.DecimalField(
        max_digits=12, decimal_places=2, default=0,
        validators=[MinValueValidator(0)],
        help_text="Litri disponibili nel silos"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Silos"
        ordering = ['famiglia__nome', 'nome']
        unique_together = ['nome', 'famiglia']

    def __str__(self):
        return f"{self.famiglia.nome} — {self.nome}"


class TipologiaVino(models.Model):
    """
    Un formato di imbottigliamento per un silos — es: silos "Rosso" in bottiglie
    da 0.75L oppure da 1.5L. Ogni tipologia ha associati i materiali specifici
    da usare per l'imbottigliamento; il vino sfuso si attinge dal silos collegato.
    """
    silos = models.ForeignKey(Silos, on_delete=models.PROTECT, related_name='tipologie')

    # Materiali associati
    tipo_cartone = models.ForeignKey(TipoCartone, on_delete=models.PROTECT, related_name='+')
    tipo_tappo = models.ForeignKey(TipoTappo, on_delete=models.PROTECT, related_name='+')
    tipo_bottiglia = models.ForeignKey(TipoBottiglia, on_delete=models.PROTECT, related_name='+')
    tipo_etichetta = models.ForeignKey(TipoEtichetta, on_delete=models.PROTECT, related_name='+')
    tipo_capsula = models.ForeignKey(TipoCapsula, on_delete=models.PROTECT, related_name='+')
    tipo_cestello = models.ForeignKey(
        TipoCestello, on_delete=models.PROTECT, related_name='+',
        null=True, blank=True,
        help_text="Solo per spumante"
    )
    is_vde = models.BooleanField(
        default=False,
        help_text="Variante con materiali anonimi (tappo/capsula/etichetta/cartone VDE), "
                   "per bottiglie destinate ad essere etichettate da altre cantine"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Tipologie vino"
        ordering = ['silos__famiglia__nome', 'silos__nome', 'tipo_bottiglia__nome']
        unique_together = ['silos', 'tipo_bottiglia', 'is_vde']

    def __str__(self):
        suffisso = " - VDE" if self.is_vde else ""
        return f"{self.silos} ({self.tipo_bottiglia.nome}){suffisso}"


# ─── LOTTI BOTTIGLIE ──────────────────────────────────────────────────────

class LottoBottiglie(models.Model):
    """
    Ogni riga rappresenta un lotto di N bottiglie con le stesse caratteristiche.
    
    Flusso:
    1. Creazione SENZA etichetta → ha_etichetta=False, quantita=N
    2. Associazione etichetta → scala da lotto senza etichetta, crea/incrementa lotto con etichetta
    3. Creazione CON etichetta → ha_etichetta=True direttamente
    
    La capsula può essere applicata in step 1 o in step 2 (flag).
    """

    class Stato(models.TextChoices):
        SENZA_ETICHETTA = 'SENZA_ETICHETTA', 'Senza etichetta'
        COMPLETA = 'COMPLETA', 'Completa'

    tipologia_vino = models.ForeignKey(TipologiaVino, on_delete=models.PROTECT, related_name='lotti')
    quantita = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    stato = models.CharField(max_length=20, choices=Stato.choices, default=Stato.SENZA_ETICHETTA)
    ha_etichetta = models.BooleanField(default=False)
    ha_capsula = models.BooleanField(default=False)
    data_creazione = models.DateTimeField(auto_now_add=True)
    data_aggiornamento = models.DateTimeField(auto_now=True)
    note = models.TextField(blank=True, default='')

    class Meta:
        verbose_name_plural = "Lotti bottiglie"
        ordering = ['-data_creazione']

    def __str__(self):
        label = self.tipologia_vino
        stato = "✓" if self.ha_etichetta else "◯"
        return f"{label} × {self.quantita} [{stato}]"


# ─── MOVIMENTI MAGAZZINO ──────────────────────────────────────────────────

class MovimentoMagazzino(models.Model):
    """
    Log di ogni movimento di magazzino per tracciabilità.
    """

    class TipoMovimento(models.TextChoices):
        CARICO = 'CARICO', 'Carico'
        SCARICO = 'SCARICO', 'Scarico (imbottigliamento)'
        AGGIUNTA_VINO = 'AGGIUNTA_VINO', 'Aggiunta vino al silos'
        ANNULLAMENTO = 'ANNULLAMENTO', 'Annullamento operazione'
        ORDINE_SCARICO = 'ORDINE_SCARICO', 'Scarico per ordine'
        ORDINE_RIPRISTINO = 'ORDINE_RIPRISTINO', 'Ripristino per annullamento ordine'

    class Categoria(models.TextChoices):
        TAPPO = 'TAPPO', 'Tappo'
        CARTONE = 'CARTONE', 'Cartone'
        BOTTIGLIA = 'BOTTIGLIA', 'Bottiglia'
        ETICHETTA = 'ETICHETTA', 'Etichetta'
        CAPSULA = 'CAPSULA', 'Capsula'
        CESTELLO = 'CESTELLO', 'Cestello'
        GADGET = 'GADGET', 'Gadget'
        VINO = 'VINO', 'Vino (litri)'

    tipo = models.CharField(max_length=20, choices=TipoMovimento.choices)
    categoria = models.CharField(max_length=20, choices=Categoria.choices)
    quantita = models.DecimalField(max_digits=12, decimal_places=2)
    descrizione = models.TextField(blank=True)
    data = models.DateTimeField(auto_now_add=True)

    # Riferimenti generici (opzionali)
    riferimento_id = models.PositiveIntegerField(null=True, blank=True)
    riferimento_tipo = models.CharField(max_length=50, blank=True)

    class Meta:
        verbose_name_plural = "Movimenti magazzino"
        ordering = ['-data']

    def __str__(self):
        return f"{self.tipo} {self.categoria} × {self.quantita} — {self.data:%d/%m/%Y}"


# ─── OPERAZIONI IMBOTTIGLIAMENTO (per annullamento) ───────────────────────

class OperazioneImbottigliamento(models.Model):
    """
    Snapshot di ogni operazione di imbottigliamento, per permettere l'annullamento.
    Memorizza tutto ciò che è stato consumato/prodotto, in modo da poterlo invertire.
    """

    class TipoOperazione(models.TextChoices):
        CREA_SENZA_ETICHETTA = 'CREA_SENZA_ETICHETTA', 'Crea senza etichetta'
        CREA_CON_ETICHETTA = 'CREA_CON_ETICHETTA', 'Crea con etichetta'
        ASSOCIA_ETICHETTA = 'ASSOCIA_ETICHETTA', 'Associa etichetta'

    class Stato(models.TextChoices):
        ATTIVA = 'ATTIVA', 'Attiva'
        ANNULLATA = 'ANNULLATA', 'Annullata'

    tipo = models.CharField(max_length=30, choices=TipoOperazione.choices)
    stato = models.CharField(max_length=20, choices=Stato.choices, default=Stato.ATTIVA)
    data = models.DateTimeField(auto_now_add=True)
    data_annullamento = models.DateTimeField(null=True, blank=True)

    # Tipologie coinvolte (origine = sempre, destinazione solo per associa etichetta)
    tipologia_vino = models.ForeignKey(
        TipologiaVino, on_delete=models.PROTECT, related_name='operazioni'
    )
    tipologia_vino_destinazione = models.ForeignKey(
        TipologiaVino, on_delete=models.PROTECT, related_name='operazioni_dest',
        null=True, blank=True
    )

    quantita = models.PositiveIntegerField()
    con_etichetta = models.BooleanField(default=False)
    con_capsula = models.BooleanField(default=False)

    # Snapshot completo dei consumi (per l'annullamento)
    # JSON con: vino_litri, bottiglie, tappi, etichette, capsule, cartoni, cestelli
    # e i dettagli per tipo (es: capsule_da_aggiungere per associa etichetta)
    dettagli = models.JSONField(default=dict)

    note = models.TextField(blank=True, default='')

    class Meta:
        verbose_name_plural = "Operazioni imbottigliamento"
        ordering = ['-data']

    def __str__(self):
        return f"{self.get_tipo_display()} × {self.quantita} — {self.tipologia_vino} ({self.get_stato_display()})"


# ─── GEOGRAFIA ────────────────────────────────────────────────────────────

class Paese(models.Model):
    nome = models.CharField(max_length=120, unique=True)
    codice_iso = models.CharField(max_length=3, blank=True, default='',
                                  help_text="Codice ISO 3166-1 alpha-2 o alpha-3")

    class Meta:
        verbose_name_plural = "Paesi"
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Regione(models.Model):
    paese = models.ForeignKey(Paese, on_delete=models.CASCADE, related_name='regioni')
    nome = models.CharField(max_length=120)
    codice_istat = models.CharField(max_length=10, blank=True, default='')

    class Meta:
        verbose_name_plural = "Regioni"
        ordering = ['nome']
        unique_together = ['paese', 'nome']

    def __str__(self):
        return self.nome


class Provincia(models.Model):
    regione = models.ForeignKey(Regione, on_delete=models.CASCADE, related_name='province')
    nome = models.CharField(max_length=120)
    sigla = models.CharField(max_length=5, blank=True, default='')
    codice_istat = models.CharField(max_length=10, blank=True, default='')

    class Meta:
        verbose_name_plural = "Province"
        ordering = ['nome']
        unique_together = ['regione', 'nome']

    def __str__(self):
        if self.sigla:
            return f"{self.nome} ({self.sigla})"
        return self.nome


class Citta(models.Model):
    provincia = models.ForeignKey(Provincia, on_delete=models.CASCADE, related_name='citta')
    nome = models.CharField(max_length=200)
    codice_istat = models.CharField(max_length=10, blank=True, default='')
    codice_catastale = models.CharField(max_length=10, blank=True, default='')
    cap_list = models.JSONField(default=list, help_text="Lista CAP disponibili per la città")

    class Meta:
        verbose_name_plural = "Città"
        ordering = ['nome']
        unique_together = ['provincia', 'nome']

    def __str__(self):
        return self.nome


def nome_citta_con_frazione(citta, citta_testo):
    """
    Componi il nome città per indirizzi (Cliente/Ordine), usato ovunque un
    indirizzo va mostrato o stampato (dettaglio, PDF ordine, PDF DDT): se sono
    presenti sia il comune strutturato che una frazione/località in testo
    libero, li unisce come "Ragusa frazione Marina di Ragusa". Senza comune
    (indirizzo estero) resta il solo testo libero.
    """
    if citta and citta_testo:
        return f"{citta.nome} frazione {citta_testo}"
    if citta:
        return citta.nome
    return citta_testo


# ─── ANAGRAFICHE: Clienti e Agenti ────────────────────────────────────────

class Cliente(models.Model):
    """
    Anagrafica cliente, strutturata in 3 sezioni:
    INFO, DATI FATTURAZIONE, DATI SPEDIZIONE.

    Per gli indirizzi: se il paese è l'Italia si usa la gerarchia geografica
    (regione → provincia → città, con elenco); per l'estero provincia e città
    sono testo libero (nessun dato geografico strutturato disponibile).
    """

    # ── INFO ────────────────────────────────────────────────────────────
    numero = models.PositiveIntegerField(unique=True, editable=False)
    agente = models.ForeignKey('Agente', on_delete=models.SET_NULL,
                               related_name='clienti', null=True, blank=True)

    # ── DATI FATTURAZIONE ───────────────────────────────────────────────
    ragione_sociale = models.CharField(max_length=200, blank=True, default='')
    rating = models.CharField(max_length=50, blank=True, default='',
                              help_text="Numero o testo libero")

    fatt_paese = models.ForeignKey(Paese, on_delete=models.PROTECT,
                                   related_name='clienti_fatturazione', null=True, blank=True)
    fatt_provincia = models.ForeignKey(Provincia, on_delete=models.PROTECT,
                                       related_name='clienti_fatturazione', null=True, blank=True)
    fatt_citta = models.ForeignKey(Citta, on_delete=models.PROTECT,
                                   related_name='clienti_fatturazione', null=True, blank=True)
    fatt_provincia_testo = models.CharField(max_length=120, blank=True, default='',
                                            help_text="Provincia/stato per indirizzi esteri")
    fatt_citta_testo = models.CharField(max_length=120, blank=True, default='',
                                        help_text="Città per indirizzi esteri")
    fatt_cap = models.CharField(max_length=10, blank=True, default='')
    fatt_via = models.CharField(max_length=300, blank=True, default='')
    fatt_civico = models.CharField(max_length=20, blank=True, default='')

    piva = models.CharField(max_length=30, blank=True, default='', verbose_name="P.IVA")
    codice_univoco = models.CharField(max_length=20, blank=True, default='')
    pec = models.EmailField(blank=True, default='', verbose_name="PEC")
    fatt_telefono = models.CharField(max_length=30, blank=True, default='',
                                     verbose_name="Telefono fatturazione")
    fatt_email = models.EmailField(blank=True, default='')

    # ── DATI SPEDIZIONE ─────────────────────────────────────────────────
    sped_paese = models.ForeignKey(Paese, on_delete=models.PROTECT,
                                   related_name='clienti_spedizione', null=True, blank=True)
    sped_provincia = models.ForeignKey(Provincia, on_delete=models.PROTECT,
                                       related_name='clienti_spedizione', null=True, blank=True)
    sped_citta = models.ForeignKey(Citta, on_delete=models.PROTECT,
                                   related_name='clienti_spedizione', null=True, blank=True)
    sped_provincia_testo = models.CharField(max_length=120, blank=True, default='',
                                            help_text="Provincia/stato per indirizzi esteri")
    sped_citta_testo = models.CharField(max_length=120, blank=True, default='',
                                        help_text="Città per indirizzi esteri")
    sped_cap = models.CharField(max_length=10, blank=True, default='')
    sped_via = models.CharField(max_length=300, blank=True, default='')
    sped_civico = models.CharField(max_length=20, blank=True, default='')

    referente_ordine = models.CharField(max_length=150, blank=True, default='',
                                        verbose_name="Nome referente ordine")
    sped_telefono = models.CharField(max_length=30, blank=True, default='',
                                     verbose_name="Numero di telefono spedizione")
    chiusura_settimanale = models.JSONField(default=list, blank=True,
                                            help_text="Giorni di chiusura settimanale (elenco di codici, es. ['LUN', 'MER'])")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Clienti"
        ordering = ['-numero']

    def save(self, *args, **kwargs):
        if not self.pk and not self.numero:
            last = Cliente.objects.order_by('-numero').first()
            self.numero = (last.numero + 1) if last else 1
        super().save(*args, **kwargs)

    def __str__(self):
        return self.ragione_sociale or f"Cliente #{self.numero}"


class Agente(models.Model):
    """Anagrafica agente/rappresentante associabile a un ordine."""
    codice = models.CharField(max_length=10, help_text="Codice numerico, es. 001")
    cognome = models.CharField(max_length=120)
    regione = models.ForeignKey(Regione, on_delete=models.PROTECT,
                                related_name='agenti', null=True, blank=True)
    province = models.ManyToManyField(Provincia, related_name='agenti', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Agenti"
        ordering = ['codice']

    @property
    def venditore(self):
        return f"{self.codice}_{self.cognome}"

    def __str__(self):
        return self.venditore


# ─── ORDINI ───────────────────────────────────────────────────────────────

class Ordine(models.Model):
    """
    Ordine cliente. Quando in stato CONFERMATO scarica dal magazzino bottiglie
    e gadget. Se ANNULLATO ripristina le quantità.

    I dati anagrafici/fiscali e di spedizione sono uno SNAPSHOT copiato dal
    Cliente al momento della creazione (precompilato in automatico), ma
    restano modificabili per il singolo ordine senza toccare l'anagrafica
    cliente originale.
    """

    class Stato(models.TextChoices):
        CONFERMATO = 'CONFERMATO', 'Confermato'
        ANNULLATO = 'ANNULLATO', 'Annullato'

    class Tramite(models.TextChoices):
        AGENTE = 'AGENTE', 'Agente'
        DIRETTO = 'DIRETTO', 'Diretto'
        DISTRIBUTORE = 'DISTRIBUTORE', 'Distributore'

    class Mercato(models.TextChoices):
        ITALIA = 'ITALIA', 'Italia'
        ESTERO = 'ESTERO', 'Estero'

    class MetodoPagamento(models.TextChoices):
        GG30 = '30GG', '30 gg'
        GG60 = '60GG', '60 gg'
        ANTICIPATO = 'ANTICIPATO', 'Anticipato'
        CONTRASSEGNO = 'CONTRASSEGNO', 'Contrassegno'

    # ── DATI GENERALI ───────────────────────────────────────────────────
    numero = models.PositiveIntegerField(unique=True, editable=False,
                                         help_text="Formato YYNNNN: anno a 2 cifre + progressivo annuale")
    data = models.DateField(default=date.today)
    data_aggiornamento = models.DateTimeField(auto_now=True)

    tramite = models.CharField(max_length=20, choices=Tramite.choices, blank=True, default='')

    cliente = models.ForeignKey(
        Cliente, on_delete=models.PROTECT, related_name='ordini'
    )
    agente = models.ForeignKey(
        Agente, on_delete=models.SET_NULL, null=True, blank=True, related_name='ordini'
    )

    # Snapshot dati fatturazione cliente (precompilati, modificabili per ordine)
    rating = models.CharField(max_length=50, blank=True, default='')
    mercato = models.CharField(max_length=10, choices=Mercato.choices, blank=True, default='')
    provincia = models.ForeignKey(Provincia, on_delete=models.PROTECT,
                                  related_name='ordini', null=True, blank=True)
    citta = models.ForeignKey(Citta, on_delete=models.PROTECT,
                              related_name='ordini', null=True, blank=True)
    provincia_testo = models.CharField(max_length=120, blank=True, default='',
                                       help_text="Provincia/stato per indirizzi esteri")
    citta_testo = models.CharField(max_length=120, blank=True, default='',
                                   help_text="Città per indirizzi esteri")
    cap = models.CharField(max_length=10, blank=True, default='')
    via = models.CharField(max_length=300, blank=True, default='')
    civico = models.CharField(max_length=20, blank=True, default='')
    piva = models.CharField(max_length=30, blank=True, default='', verbose_name="P.IVA")
    codice_univoco = models.CharField(max_length=20, blank=True, default='')
    pec = models.EmailField(blank=True, default='', verbose_name="PEC")
    telefono_fatturazione = models.CharField(max_length=30, blank=True, default='')
    email = models.EmailField(blank=True, default='')

    # Snapshot dati spedizione cliente (precompilati, modificabili per ordine)
    sped_provincia = models.ForeignKey(Provincia, on_delete=models.PROTECT,
                                       related_name='ordini_spedizione', null=True, blank=True)
    sped_citta = models.ForeignKey(Citta, on_delete=models.PROTECT,
                                   related_name='ordini_spedizione', null=True, blank=True)
    sped_provincia_testo = models.CharField(max_length=120, blank=True, default='')
    sped_citta_testo = models.CharField(max_length=120, blank=True, default='')
    sped_cap = models.CharField(max_length=10, blank=True, default='')
    sped_via = models.CharField(max_length=300, blank=True, default='')
    sped_civico = models.CharField(max_length=20, blank=True, default='')
    sped_referente = models.CharField(max_length=150, blank=True, default='',
                                      verbose_name="Nome referente ordine")
    sped_telefono = models.CharField(max_length=30, blank=True, default='')
    chiusura_settimanale = models.JSONField(default=list, blank=True,
                                            help_text="Giorni di chiusura settimanale (elenco di codici)")

    # ── DATI ECONOMICI ──────────────────────────────────────────────────
    sconto_percentuale = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal('0'),
        validators=[MinValueValidator(0)],
        help_text="Sconto applicato sul totale (es: 10 = 10%)"
    )
    aliquota_iva = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal('22'),
        validators=[MinValueValidator(0)],
        help_text="Aliquota IVA in percentuale (es: 22 = 22%)"
    )
    metodo_pagamento = models.CharField(max_length=20, choices=MetodoPagamento.choices,
                                        blank=True, default='')

    # ── FATTURAZIONE E PAGAMENTO ────────────────────────────────────────
    numero_fattura = models.CharField(max_length=50, blank=True, default='')
    data_fattura = models.DateField(null=True, blank=True)
    # "Merce inviata / Consegnata / Saldata" del capitolato = i flag già esistenti.
    tracking_number = models.CharField(max_length=100, blank=True, default='')
    pacco_spedito = models.BooleanField(default=False, verbose_name="Merce inviata")
    pacco_arrivato = models.BooleanField(default=False, verbose_name="Consegnata")
    fattura_pagata = models.BooleanField(default=False, verbose_name="Saldata")
    data_consegna = models.DateField(null=True, blank=True, editable=False,
                                     help_text="Impostata automaticamente quando l'ordine viene segnato Consegnato")
    data_pagamento = models.DateField(null=True, blank=True)
    provvigione_pagata = models.BooleanField(default=False)
    data_pagamento_provvigione = models.DateField(null=True, blank=True)

    # ── SALDO CON ASSEGNO ───────────────────────────────────────────────
    # Percorso separato dal semplice flag "Saldata": un assegno passa da
    # "in possesso" → "versato" → "accreditato". Solo quando è accreditato
    # (l'assegno potrebbe anche essere rifiutato dalla banca) l'ordine può
    # essere segnato come Saldato — vedi enforcement in save().
    saldo_con_assegno = models.BooleanField(default=False, verbose_name="Saldo con assegno")
    assegno_in_possesso = models.BooleanField(default=False, verbose_name="Assegno in possesso")
    assegno_data = models.DateField(null=True, blank=True, verbose_name="Data scritta sull'assegno")
    assegno_importo = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True,
                                          verbose_name="Importo assegno")
    assegno_versato = models.BooleanField(default=False, verbose_name="Assegno versato")
    assegno_data_versamento = models.DateField(null=True, blank=True)
    assegno_accreditato = models.BooleanField(default=False, verbose_name="Assegno accreditato")
    assegno_data_accredito = models.DateField(null=True, blank=True)

    # Per le bottiglie da 1.5L normalmente imballate nel cartone da 3: l'utente
    # può scegliere di spedirle invece nella Cassa Legno 1.5L (scambio cartoni
    # in magazzino, vedi _applica_scambio_cassa_legno_1_5l in views.py).
    cassa_legno_1_5l = models.BooleanField(default=False, verbose_name="Sostituire con Cassa Legno 1.5L")

    stato = models.CharField(max_length=20, choices=Stato.choices, default=Stato.CONFERMATO)
    data_annullamento = models.DateTimeField(null=True, blank=True)

    note = models.TextField(blank=True, default='')

    class Meta:
        verbose_name_plural = "Ordini"
        ordering = ['-data', '-numero']

    def __str__(self):
        return f"Ordine #{self.numero} — {self.cliente}"

    def save(self, *args, **kwargs):
        # Se il saldo è tramite assegno, "Saldata" può essere vera solo a
        # incasso avvenuto: l'assegno potrebbe ancora essere rifiutato in banca.
        if self.saldo_con_assegno and not self.assegno_accreditato:
            self.fattura_pagata = False

        if not self.pk and not self.numero:
            anno = timezone.now().year % 100
            base = anno * 10000
            ultimo = Ordine.objects.filter(numero__gte=base, numero__lt=base + 10000) \
                                    .order_by('-numero').first()
            progressivo = (ultimo.numero - base + 1) if ultimo else 1
            self.numero = base + progressivo

        # "Giorni passati dalla consegna": la data di consegna si fissa da sola
        # al primo passaggio a Consegnato, e si libera se il flag viene tolto.
        if self.pk:
            precedente = Ordine.objects.filter(pk=self.pk).values('pacco_arrivato').first()
            if precedente and not precedente['pacco_arrivato'] and self.pacco_arrivato and not self.data_consegna:
                self.data_consegna = timezone.now().date()
            elif not self.pacco_arrivato:
                self.data_consegna = None
        elif self.pacco_arrivato and not self.data_consegna:
            self.data_consegna = timezone.now().date()

        super().save(*args, **kwargs)

    @property
    def giorni_da_consegna(self):
        if not self.data_consegna:
            return None
        return (timezone.now().date() - self.data_consegna).days

    # --- Calcoli totali (proprietà a runtime) -----------------------------

    @property
    def imponibile_lordo(self):
        """Somma dei subtotali delle righe bottiglie (prezzo × quantità), senza sconto e senza IVA."""
        totale = Decimal('0')
        for riga in self.righe_bottiglie.all():
            totale += riga.subtotale
        return totale

    @property
    def importo_sconto(self):
        return (self.imponibile_lordo * self.sconto_percentuale / Decimal('100')).quantize(Decimal('0.01'))

    @property
    def imponibile_netto(self):
        """Imponibile dopo lo sconto, senza IVA. ("Netto Ordine")"""
        return (self.imponibile_lordo - self.importo_sconto).quantize(Decimal('0.01'))

    @property
    def importo_iva(self):
        return (self.imponibile_netto * self.aliquota_iva / Decimal('100')).quantize(Decimal('0.01'))

    @property
    def totale(self):
        """Totale finale IVA inclusa. ("Valore Ordine")"""
        return (self.imponibile_netto + self.importo_iva).quantize(Decimal('0.01'))

    # --- Quantità e prezzo medio (proprietà a runtime) ---------------------

    @property
    def qta_non_omaggio(self):
        return sum((r.quantita for r in self.righe_bottiglie.all() if not r.omaggio), 0)

    @property
    def qta_omaggio(self):
        return sum((r.quantita for r in self.righe_bottiglie.all() if r.omaggio), 0)

    @property
    def qta_totale(self):
        return self.qta_non_omaggio + self.qta_omaggio

    @property
    def prezzo_medio(self):
        """Prezzo medio per bottiglia, calcolato sul Netto Ordine (post sconto, no IVA)."""
        q = self.qta_totale
        return (self.imponibile_netto / q).quantize(Decimal('0.01')) if q else Decimal('0')


class RigaOrdineBottiglia(models.Model):
    """Riga di un ordine relativa a un tipo di bottiglia (vino completo)."""
    ordine = models.ForeignKey(
        Ordine, on_delete=models.CASCADE, related_name='righe_bottiglie'
    )
    tipologia_vino = models.ForeignKey(
        TipologiaVino, on_delete=models.PROTECT, related_name='+'
    )
    ha_etichetta = models.BooleanField(default=True)
    ha_capsula = models.BooleanField(default=True)
    omaggio = models.BooleanField(default=False,
                                  help_text="Riga omaggio: stessa tipologia vino può avere una riga pagata e una omaggio")
    quantita = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    prezzo_unitario = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0'))]
    )

    class Meta:
        verbose_name_plural = "Righe ordine bottiglie"

    def __str__(self):
        eti = "etichettata" if self.ha_etichetta else "non etichettata"
        return f"{self.tipologia_vino} ({eti}) × {self.quantita}"

    @property
    def subtotale(self):
        return (Decimal(self.quantita) * self.prezzo_unitario).quantize(Decimal('0.01'))


class RigaOrdineGadget(models.Model):
    """Riga di un ordine relativa a un gadget omaggio (no prezzo)."""
    ordine = models.ForeignKey(
        Ordine, on_delete=models.CASCADE, related_name='righe_gadget'
    )
    tipo_gadget = models.ForeignKey(
        TipoGadget, on_delete=models.PROTECT, related_name='+'
    )
    quantita = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        verbose_name_plural = "Righe ordine gadget"

    def __str__(self):
        return f"{self.tipo_gadget} × {self.quantita}"
