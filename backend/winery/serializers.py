from rest_framework import serializers
from decimal import Decimal
from .models import (
    TipoCartone, TipoTappo, TipoBottiglia, TipoEtichetta,
    TipoCapsula, TipoCestello, TipoGadget, FamigliaVino, Silos, TipologiaVino,
    LottoBottiglie, MovimentoMagazzino, OperazioneImbottigliamento,
    Cliente, Agente, Ordine, RigaOrdineBottiglia, RigaOrdineGadget,
    Paese, Regione, Provincia, Citta, nome_citta_con_frazione,
)


# ─── Geografia ────────────────────────────────────────────────────────────

class PaeseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Paese
        fields = '__all__'


class RegioneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Regione
        fields = '__all__'


class ProvinciaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Provincia
        fields = '__all__'


class CittaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Citta
        fields = '__all__'


# ─── Materiali ────────────────────────────────────────────────────────────

class TipoCartoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoCartone
        fields = '__all__'


class TipoTappoSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoTappo
        fields = '__all__'


class TipoBottigliaSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoBottiglia
        fields = '__all__'


class TipoEtichettaSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoEtichetta
        fields = '__all__'


class TipoCapsulaSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoCapsula
        fields = '__all__'


class TipoCestelloSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoCestello
        fields = '__all__'


class TipoGadgetSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoGadget
        fields = '__all__'


# ─── Vino ─────────────────────────────────────────────────────────────────

class FamigliaVinoSerializer(serializers.ModelSerializer):
    class Meta:
        model = FamigliaVino
        fields = '__all__'


class SilosSerializer(serializers.ModelSerializer):
    famiglia_nome = serializers.CharField(source='famiglia.nome', read_only=True)
    famiglia_is_spumante = serializers.BooleanField(source='famiglia.is_spumante', read_only=True)

    class Meta:
        model = Silos
        fields = '__all__'


class TipologiaVinoSerializer(serializers.ModelSerializer):
    silos_nome = serializers.CharField(source='silos.nome', read_only=True)
    famiglia_nome = serializers.CharField(source='silos.famiglia.nome', read_only=True)
    famiglia_is_spumante = serializers.BooleanField(source='silos.famiglia.is_spumante', read_only=True)
    quantita_litri = serializers.DecimalField(
        source='silos.quantita_litri', read_only=True,
        max_digits=12, decimal_places=2
    )
    tipo_cartone_nome = serializers.CharField(source='tipo_cartone.nome', read_only=True)
    tipo_cartone_capacita = serializers.IntegerField(
        source='tipo_cartone.capacita_bottiglie', read_only=True
    )
    tipo_tappo_nome = serializers.CharField(source='tipo_tappo.nome', read_only=True)
    tipo_bottiglia_nome = serializers.CharField(source='tipo_bottiglia.nome', read_only=True)
    tipo_bottiglia_capacita = serializers.DecimalField(
        source='tipo_bottiglia.capacita_litri', read_only=True,
        max_digits=5, decimal_places=2
    )
    tipo_etichetta_nome = serializers.CharField(source='tipo_etichetta.nome', read_only=True)
    tipo_capsula_nome = serializers.CharField(source='tipo_capsula.nome', read_only=True)
    tipo_cestello_nome = serializers.CharField(source='tipo_cestello.nome', read_only=True, allow_null=True)

    class Meta:
        model = TipologiaVino
        fields = '__all__'


class AggiuntaVinoSerializer(serializers.Serializer):
    """Per aggiungere litri a un silos esistente."""
    silos_id = serializers.IntegerField()
    litri = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0.01'))


# ─── Lotti ────────────────────────────────────────────────────────────────

class LottoBottiglieSerializer(serializers.ModelSerializer):
    tipologia_vino_nome = serializers.CharField(source='tipologia_vino.__str__', read_only=True)
    famiglia_nome = serializers.CharField(source='tipologia_vino.silos.famiglia.nome', read_only=True)

    class Meta:
        model = LottoBottiglie
        fields = '__all__'


class CreaBottiglieSenzaEtichettaSerializer(serializers.Serializer):
    """Step 1: crea bottiglie senza etichetta."""
    tipologia_vino_id = serializers.IntegerField()
    quantita = serializers.IntegerField(min_value=1)
    con_capsula = serializers.BooleanField(default=False)


class CreaBottiglieConEtichettaSerializer(serializers.Serializer):
    """Creazione diretta con etichetta."""
    tipologia_vino_id = serializers.IntegerField()
    quantita = serializers.IntegerField(min_value=1)
    con_capsula = serializers.BooleanField(default=True)


class AssociaEtichettaSerializer(serializers.Serializer):
    """
    Associa etichetta a bottiglie senza etichetta esistenti.

    L'utente sceglie esplicitamente da quale stock partire:
    - 'CON':   parto da bottiglie già con capsula → applico solo l'etichetta
    - 'SENZA': parto da bottiglie senza capsula  → applico etichetta + capsula

    In entrambi i casi il lotto risultante è COMPLETO con capsula.
    """
    tipologia_vino_origine_id = serializers.IntegerField(
        help_text="ID della tipologia di vino delle bottiglie senza etichetta da prendere"
    )
    tipologia_vino_destinazione_id = serializers.IntegerField(
        help_text="ID della tipologia di vino con cui etichettare (può essere diversa dall'origine)"
    )
    quantita = serializers.IntegerField(min_value=1)
    origine_capsula = serializers.ChoiceField(
        choices=['CON', 'SENZA'],
        help_text="CON = bottiglie già con capsula (applico solo etichetta). "
                  "SENZA = bottiglie senza capsula (applico etichetta + capsula)."
    )


# ─── Movimenti ────────────────────────────────────────────────────────────

class MovimentoMagazzinoSerializer(serializers.ModelSerializer):
    class Meta:
        model = MovimentoMagazzino
        fields = '__all__'


# ─── Carico magazzino ─────────────────────────────────────────────────────

class CaricoMagazzinoSerializer(serializers.Serializer):
    """Per fare un carico di materiale in magazzino."""
    categoria = serializers.ChoiceField(choices=[
        'cartone', 'tappo', 'bottiglia', 'etichetta', 'capsula', 'cestello', 'gadget'
    ])
    tipo_id = serializers.IntegerField()
    quantita = serializers.IntegerField(min_value=1)


class OperazioneImbottigliamentoSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    stato_display = serializers.CharField(source='get_stato_display', read_only=True)
    tipologia_vino_nome = serializers.SerializerMethodField()
    tipologia_vino_destinazione_nome = serializers.SerializerMethodField()

    def get_tipologia_vino_nome(self, obj):
        return str(obj.tipologia_vino) if obj.tipologia_vino else None

    def get_tipologia_vino_destinazione_nome(self, obj):
        return str(obj.tipologia_vino_destinazione) if obj.tipologia_vino_destinazione else None

    class Meta:
        model = OperazioneImbottigliamento
        fields = '__all__'


# ─── Rettifica ────────────────────────────────────────────────────────────

class RettificaMagazzinoSerializer(serializers.Serializer):
    """Per impostare la quantità assoluta di un materiale in magazzino con logging."""
    categoria = serializers.ChoiceField(choices=[
        'cartone', 'tappo', 'bottiglia', 'etichetta', 'capsula', 'cestello', 'gadget'
    ])
    tipo_id = serializers.IntegerField()
    nuova_quantita = serializers.IntegerField(min_value=0)


class RettificaSilosSerializer(serializers.Serializer):
    """Per impostare la quantità assoluta di litri in un silos con logging."""
    silos_id = serializers.IntegerField()
    nuova_quantita_litri = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)


# ─── Clienti / Agenti ─────────────────────────────────────────────────────

class ClienteSerializer(serializers.ModelSerializer):
    label = serializers.SerializerMethodField()
    agente_venditore = serializers.CharField(source='agente.venditore', read_only=True, allow_null=True)

    fatt_paese_nome = serializers.CharField(source='fatt_paese.nome', read_only=True, allow_null=True)
    fatt_provincia_nome = serializers.CharField(source='fatt_provincia.nome', read_only=True, allow_null=True)
    fatt_provincia_sigla = serializers.CharField(source='fatt_provincia.sigla', read_only=True, allow_null=True)
    fatt_citta_nome = serializers.CharField(source='fatt_citta.nome', read_only=True, allow_null=True)
    indirizzo_fatturazione = serializers.SerializerMethodField()

    sped_paese_nome = serializers.CharField(source='sped_paese.nome', read_only=True, allow_null=True)
    sped_provincia_nome = serializers.CharField(source='sped_provincia.nome', read_only=True, allow_null=True)
    sped_provincia_sigla = serializers.CharField(source='sped_provincia.sigla', read_only=True, allow_null=True)
    sped_citta_nome = serializers.CharField(source='sped_citta.nome', read_only=True, allow_null=True)
    indirizzo_spedizione = serializers.SerializerMethodField()

    def get_label(self, obj):
        return str(obj)

    def _indirizzo(self, obj, prefix):
        """Componi l'indirizzo (fatturazione o spedizione) in una stringa unica."""
        paese = getattr(obj, f'{prefix}_paese')
        provincia = getattr(obj, f'{prefix}_provincia')
        citta = getattr(obj, f'{prefix}_citta')
        provincia_testo = getattr(obj, f'{prefix}_provincia_testo')
        citta_testo = getattr(obj, f'{prefix}_citta_testo')
        cap = getattr(obj, f'{prefix}_cap')
        via = getattr(obj, f'{prefix}_via')
        civico = getattr(obj, f'{prefix}_civico')

        parti = []
        via_completa = ' '.join(p for p in [via, civico] if p)
        if via_completa:
            parti.append(via_completa)

        nome_citta = nome_citta_con_frazione(citta, citta_testo)
        if cap and nome_citta:
            parti.append(f"{cap} {nome_citta}")
        elif nome_citta:
            parti.append(nome_citta)
        elif cap:
            parti.append(cap)

        sigla_o_nome_provincia = (provincia.sigla or provincia.nome) if provincia else provincia_testo
        if sigla_o_nome_provincia:
            parti.append(f"({sigla_o_nome_provincia})")

        if paese and paese.nome != 'Italia':
            parti.append(paese.nome)

        return ', '.join(parti)

    def get_indirizzo_fatturazione(self, obj):
        return self._indirizzo(obj, 'fatt')

    def get_indirizzo_spedizione(self, obj):
        return self._indirizzo(obj, 'sped')

    class Meta:
        model = Cliente
        fields = '__all__'
        read_only_fields = ['numero']


class AgenteSerializer(serializers.ModelSerializer):
    venditore = serializers.ReadOnlyField()
    regione_nome = serializers.CharField(source='regione.nome', read_only=True, allow_null=True)
    province = serializers.PrimaryKeyRelatedField(queryset=Provincia.objects.all(), many=True, required=False)
    province_dati = serializers.SerializerMethodField()

    def get_province_dati(self, obj):
        return [{'id': p.id, 'nome': p.nome, 'sigla': p.sigla} for p in obj.province.all()]

    class Meta:
        model = Agente
        fields = ['id', 'codice', 'cognome', 'regione', 'regione_nome',
                  'province', 'province_dati', 'venditore', 'created_at']


# ─── Ordini ───────────────────────────────────────────────────────────────

class RigaOrdineBottigliaSerializer(serializers.ModelSerializer):
    tipologia_vino_nome = serializers.SerializerMethodField()
    famiglia_nome = serializers.CharField(source='tipologia_vino.silos.famiglia.nome', read_only=True)
    subtotale = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    def get_tipologia_vino_nome(self, obj):
        return str(obj.tipologia_vino) if obj.tipologia_vino else None

    class Meta:
        model = RigaOrdineBottiglia
        fields = [
            'id', 'tipologia_vino', 'tipologia_vino_nome', 'famiglia_nome',
            'ha_etichetta', 'ha_capsula', 'omaggio', 'quantita', 'prezzo_unitario', 'subtotale',
        ]


class RigaOrdineGadgetSerializer(serializers.ModelSerializer):
    tipo_gadget_nome = serializers.CharField(source='tipo_gadget.nome', read_only=True)

    class Meta:
        model = RigaOrdineGadget
        fields = ['id', 'tipo_gadget', 'tipo_gadget_nome', 'quantita']


class OrdineSerializer(serializers.ModelSerializer):
    """Serializer per la lista degli ordini (lightweight) e per la lettura completa."""
    righe_bottiglie = RigaOrdineBottigliaSerializer(many=True, read_only=True)
    righe_gadget = RigaOrdineGadgetSerializer(many=True, read_only=True)

    cliente_label = serializers.SerializerMethodField()
    cliente_dati = serializers.SerializerMethodField()
    agente_label = serializers.SerializerMethodField()
    agente_dati = serializers.SerializerMethodField()

    stato_display = serializers.CharField(source='get_stato_display', read_only=True)
    tramite_display = serializers.CharField(source='get_tramite_display', read_only=True)
    mercato_display = serializers.CharField(source='get_mercato_display', read_only=True)
    metodo_pagamento_display = serializers.CharField(source='get_metodo_pagamento_display', read_only=True)

    provincia_nome = serializers.CharField(source='provincia.nome', read_only=True, allow_null=True)
    provincia_sigla = serializers.CharField(source='provincia.sigla', read_only=True, allow_null=True)
    citta_nome = serializers.CharField(source='citta.nome', read_only=True, allow_null=True)
    sped_provincia_nome = serializers.CharField(source='sped_provincia.nome', read_only=True, allow_null=True)
    sped_provincia_sigla = serializers.CharField(source='sped_provincia.sigla', read_only=True, allow_null=True)
    sped_citta_nome = serializers.CharField(source='sped_citta.nome', read_only=True, allow_null=True)

    imponibile_lordo = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    importo_sconto = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    imponibile_netto = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    importo_iva = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    totale = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    qta_non_omaggio = serializers.IntegerField(read_only=True)
    qta_omaggio = serializers.IntegerField(read_only=True)
    qta_totale = serializers.IntegerField(read_only=True)
    prezzo_medio = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    giorni_da_consegna = serializers.IntegerField(read_only=True, allow_null=True)

    def get_cliente_label(self, obj):
        return str(obj.cliente) if obj.cliente else None

    def get_cliente_dati(self, obj):
        if not obj.cliente:
            return None
        c = obj.cliente
        return {
            'id': c.id, 'numero': c.numero, 'ragione_sociale': c.ragione_sociale,
            'rating': c.rating,
            'mercato': 'ITALIA' if (c.fatt_paese and c.fatt_paese.nome == 'Italia') else ('ESTERO' if c.fatt_paese else ''),
            'agente_id': c.agente_id,
            'provincia_id': c.fatt_provincia_id, 'citta_id': c.fatt_citta_id,
            'provincia_testo': c.fatt_provincia_testo, 'citta_testo': c.fatt_citta_testo,
            'cap': c.fatt_cap, 'via': c.fatt_via, 'civico': c.fatt_civico,
            'piva': c.piva, 'codice_univoco': c.codice_univoco, 'pec': c.pec,
            'telefono_fatturazione': c.fatt_telefono, 'email': c.fatt_email,
            'sped_provincia_id': c.sped_provincia_id, 'sped_citta_id': c.sped_citta_id,
            'sped_provincia_testo': c.sped_provincia_testo, 'sped_citta_testo': c.sped_citta_testo,
            'sped_cap': c.sped_cap, 'sped_via': c.sped_via, 'sped_civico': c.sped_civico,
            'sped_referente': c.referente_ordine, 'sped_telefono': c.sped_telefono,
            'chiusura_settimanale': c.chiusura_settimanale,
            'indirizzo_fatturazione': ClienteSerializer()._indirizzo(c, 'fatt'),
            'indirizzo_spedizione': ClienteSerializer()._indirizzo(c, 'sped'),
        }

    def get_agente_label(self, obj):
        return obj.agente.venditore if obj.agente else None

    def get_agente_dati(self, obj):
        if not obj.agente:
            return None
        a = obj.agente
        return {
            'id': a.id, 'codice': a.codice, 'cognome': a.cognome,
            'regione': a.regione.nome if a.regione else None,
            'province': ', '.join(p.sigla or p.nome for p in a.province.all()),
            'venditore': a.venditore,
        }

    class Meta:
        model = Ordine
        fields = [
            'id', 'numero', 'data', 'data_aggiornamento', 'tramite', 'tramite_display',
            'cliente', 'cliente_label', 'cliente_dati',
            'agente', 'agente_label', 'agente_dati',
            'rating', 'mercato', 'mercato_display',
            'provincia', 'provincia_nome', 'provincia_sigla', 'citta', 'citta_nome',
            'provincia_testo', 'citta_testo', 'cap', 'via', 'civico',
            'piva', 'codice_univoco', 'pec', 'telefono_fatturazione', 'email',
            'sped_provincia', 'sped_provincia_nome', 'sped_provincia_sigla',
            'sped_citta', 'sped_citta_nome',
            'sped_provincia_testo', 'sped_citta_testo', 'sped_cap', 'sped_via', 'sped_civico',
            'sped_referente', 'sped_telefono', 'chiusura_settimanale',
            'sconto_percentuale', 'aliquota_iva', 'metodo_pagamento', 'metodo_pagamento_display',
            'numero_fattura', 'data_fattura',
            'tracking_number', 'pacco_spedito', 'pacco_arrivato', 'fattura_pagata',
            'data_consegna', 'giorni_da_consegna', 'data_pagamento', 'provvigione_pagata',
            'data_pagamento_provvigione',
            'saldo_con_assegno', 'assegno_in_possesso', 'assegno_data', 'assegno_importo',
            'assegno_versato', 'assegno_data_versamento',
            'assegno_accreditato', 'assegno_data_accredito',
            'cassa_legno_1_5l',
            'stato', 'stato_display', 'data_annullamento', 'note',
            'righe_bottiglie', 'righe_gadget',
            'imponibile_lordo', 'importo_sconto', 'imponibile_netto',
            'importo_iva', 'totale',
            'qta_non_omaggio', 'qta_omaggio', 'qta_totale', 'prezzo_medio',
        ]
        read_only_fields = ['numero', 'data_aggiornamento', 'data_annullamento', 'stato', 'data_consegna']


# ── Serializer dedicato per CREARE un ordine (con righe inline) ───────────

class RigaOrdineBottigliaInputSerializer(serializers.Serializer):
    tipologia_vino_id = serializers.IntegerField()
    ha_etichetta = serializers.BooleanField(default=True)
    ha_capsula = serializers.BooleanField(default=True)
    omaggio = serializers.BooleanField(default=False)
    quantita = serializers.IntegerField(min_value=1)
    prezzo_unitario = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0'))


class RigaOrdineGadgetInputSerializer(serializers.Serializer):
    tipo_gadget_id = serializers.IntegerField()
    quantita = serializers.IntegerField(min_value=1)


class OrdineCreateSerializer(serializers.Serializer):
    cliente_id = serializers.IntegerField()
    agente_id = serializers.IntegerField(required=False, allow_null=True)

    data = serializers.DateField(required=False)
    tramite = serializers.ChoiceField(choices=Ordine.Tramite.choices, required=False, allow_blank=True, default='')

    rating = serializers.CharField(required=False, allow_blank=True, default='')
    mercato = serializers.ChoiceField(choices=Ordine.Mercato.choices, required=False, allow_blank=True, default='')
    provincia_id = serializers.IntegerField(required=False, allow_null=True)
    citta_id = serializers.IntegerField(required=False, allow_null=True)
    provincia_testo = serializers.CharField(required=False, allow_blank=True, default='')
    citta_testo = serializers.CharField(required=False, allow_blank=True, default='')
    cap = serializers.CharField(required=False, allow_blank=True, default='')
    via = serializers.CharField(required=False, allow_blank=True, default='')
    civico = serializers.CharField(required=False, allow_blank=True, default='')
    piva = serializers.CharField(required=False, allow_blank=True, default='')
    codice_univoco = serializers.CharField(required=False, allow_blank=True, default='')
    pec = serializers.CharField(required=False, allow_blank=True, default='')
    telefono_fatturazione = serializers.CharField(required=False, allow_blank=True, default='')
    email = serializers.CharField(required=False, allow_blank=True, default='')

    sped_provincia_id = serializers.IntegerField(required=False, allow_null=True)
    sped_citta_id = serializers.IntegerField(required=False, allow_null=True)
    sped_provincia_testo = serializers.CharField(required=False, allow_blank=True, default='')
    sped_citta_testo = serializers.CharField(required=False, allow_blank=True, default='')
    sped_cap = serializers.CharField(required=False, allow_blank=True, default='')
    sped_via = serializers.CharField(required=False, allow_blank=True, default='')
    sped_civico = serializers.CharField(required=False, allow_blank=True, default='')
    sped_referente = serializers.CharField(required=False, allow_blank=True, default='')
    sped_telefono = serializers.CharField(required=False, allow_blank=True, default='')
    chiusura_settimanale = serializers.ListField(child=serializers.CharField(), required=False, default=list)

    sconto_percentuale = serializers.DecimalField(
        max_digits=5, decimal_places=2,
        min_value=Decimal('0'), max_value=Decimal('100'),
        default=Decimal('0'),
    )
    aliquota_iva = serializers.DecimalField(
        max_digits=5, decimal_places=2,
        min_value=Decimal('0'), default=Decimal('22'),
    )
    metodo_pagamento = serializers.ChoiceField(choices=Ordine.MetodoPagamento.choices,
                                               required=False, allow_blank=True, default='')

    numero_fattura = serializers.CharField(required=False, allow_blank=True, default='')
    data_fattura = serializers.DateField(required=False, allow_null=True)
    tracking_number = serializers.CharField(max_length=100, required=False, allow_blank=True, default='')
    pacco_spedito = serializers.BooleanField(default=False)
    pacco_arrivato = serializers.BooleanField(default=False)
    fattura_pagata = serializers.BooleanField(default=False)
    data_pagamento = serializers.DateField(required=False, allow_null=True)
    provvigione_pagata = serializers.BooleanField(default=False)
    data_pagamento_provvigione = serializers.DateField(required=False, allow_null=True)

    saldo_con_assegno = serializers.BooleanField(default=False)
    assegno_in_possesso = serializers.BooleanField(default=False)
    assegno_data = serializers.DateField(required=False, allow_null=True)
    assegno_importo = serializers.DecimalField(max_digits=10, decimal_places=2,
                                               required=False, allow_null=True)
    assegno_versato = serializers.BooleanField(default=False)
    assegno_data_versamento = serializers.DateField(required=False, allow_null=True)
    assegno_accreditato = serializers.BooleanField(default=False)
    assegno_data_accredito = serializers.DateField(required=False, allow_null=True)

    cassa_legno_1_5l = serializers.BooleanField(default=False)

    note = serializers.CharField(required=False, allow_blank=True, default='')

    righe_bottiglie = RigaOrdineBottigliaInputSerializer(many=True)
    righe_gadget = RigaOrdineGadgetInputSerializer(many=True, required=False, default=list)

    def validate_righe_bottiglie(self, value):
        if not value:
            raise serializers.ValidationError("L'ordine deve contenere almeno una bottiglia.")
        return value


# ── Endpoint helper: bottiglie disponibili in magazzino ───────────────────

class BottiglieDisponibiliSerializer(serializers.Serializer):
    """Output dell'endpoint che lista le bottiglie disponibili per la creazione ordine."""
    tipologia_vino_id = serializers.IntegerField()
    tipologia_vino_nome = serializers.CharField()
    famiglia_nome = serializers.CharField()
    ha_etichetta = serializers.BooleanField()
    ha_capsula = serializers.BooleanField()
    quantita_totale = serializers.IntegerField()

