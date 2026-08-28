import re
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, action
from rest_framework.response import Response

from .models import (
    TipoCartone, TipoTappo, TipoBottiglia, TipoEtichetta,
    TipoCapsula, TipoCestello, TipoGadget, FamigliaVino, Silos, TipologiaVino,
    LottoBottiglie, MovimentoMagazzino, OperazioneImbottigliamento,
    Cliente, Agente, Ordine, RigaOrdineBottiglia, RigaOrdineGadget,
    Paese, Regione, Provincia, Citta,
)
from .serializers import (
    TipoCartoneSerializer, TipoTappoSerializer, TipoBottigliaSerializer,
    TipoEtichettaSerializer, TipoCapsulaSerializer, TipoCestelloSerializer,
    TipoGadgetSerializer,
    FamigliaVinoSerializer, SilosSerializer, TipologiaVinoSerializer,
    LottoBottiglieSerializer, MovimentoMagazzinoSerializer,
    OperazioneImbottigliamentoSerializer,
    CreaBottiglieSenzaEtichettaSerializer, CreaBottiglieConEtichettaSerializer,
    AssociaEtichettaSerializer, AggiuntaVinoSerializer,
    CaricoMagazzinoSerializer,
    ClienteSerializer, AgenteSerializer,
    OrdineSerializer, OrdineCreateSerializer,
    PaeseSerializer, RegioneSerializer, ProvinciaSerializer, CittaSerializer,
)
from .pdf_ordine import genera_pdf_ordine
from .pdf_ddt import genera_pdf_ddt


# ─── Materiali ViewSets ───────────────────────────────────────────────────

class TipoCartoneViewSet(viewsets.ModelViewSet):
    queryset = TipoCartone.objects.all()
    serializer_class = TipoCartoneSerializer
    pagination_class = None


class TipoTappoViewSet(viewsets.ModelViewSet):
    queryset = TipoTappo.objects.all()
    serializer_class = TipoTappoSerializer
    pagination_class = None


class TipoBottigliaViewSet(viewsets.ModelViewSet):
    queryset = TipoBottiglia.objects.all()
    serializer_class = TipoBottigliaSerializer
    pagination_class = None


class TipoEtichettaViewSet(viewsets.ModelViewSet):
    queryset = TipoEtichetta.objects.all()
    serializer_class = TipoEtichettaSerializer
    pagination_class = None


class TipoCapsulaViewSet(viewsets.ModelViewSet):
    queryset = TipoCapsula.objects.all()
    serializer_class = TipoCapsulaSerializer
    pagination_class = None


class TipoCestelloViewSet(viewsets.ModelViewSet):
    queryset = TipoCestello.objects.all()
    serializer_class = TipoCestelloSerializer
    pagination_class = None


class TipoGadgetViewSet(viewsets.ModelViewSet):
    queryset = TipoGadget.objects.all()
    serializer_class = TipoGadgetSerializer
    pagination_class = None


# ─── Vino ─────────────────────────────────────────────────────────────────

class FamigliaVinoViewSet(viewsets.ModelViewSet):
    queryset = FamigliaVino.objects.all()
    serializer_class = FamigliaVinoSerializer
    pagination_class = None


class SilosViewSet(viewsets.ModelViewSet):
    queryset = Silos.objects.select_related('famiglia').all()
    serializer_class = SilosSerializer
    pagination_class = None


class TipologiaVinoViewSet(viewsets.ModelViewSet):
    queryset = TipologiaVino.objects.select_related(
        'silos', 'silos__famiglia', 'tipo_cartone', 'tipo_tappo', 'tipo_bottiglia',
        'tipo_etichetta', 'tipo_capsula', 'tipo_cestello'
    ).all()
    serializer_class = TipologiaVinoSerializer
    pagination_class = None


# ─── Lotti bottiglie ──────────────────────────────────────────────────────

class LottoBottiglieViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LottoBottiglie.objects.select_related(
        'tipologia_vino', 'tipologia_vino__silos', 'tipologia_vino__silos__famiglia'
    ).all()
    serializer_class = LottoBottiglieSerializer
    pagination_class = None
    filterset_fields = ['stato', 'tipologia_vino', 'ha_etichetta']


class MovimentoMagazzinoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MovimentoMagazzino.objects.all()
    serializer_class = MovimentoMagazzinoSerializer
    pagination_class = None


# ─── Aggiunta vino al silos ───────────────────────────────────────────────

@api_view(['POST'])
def aggiunta_vino(request):
    """Aggiunge litri di vino a un silos esistente."""
    ser = AggiuntaVinoSerializer(data=request.data)
    ser.is_valid(raise_exception=True)

    litri = ser.validated_data['litri']

    with transaction.atomic():
        try:
            silos = Silos.objects.select_for_update().get(
                id=ser.validated_data['silos_id']
            )
        except Silos.DoesNotExist:
            return Response({'error': 'Silos non trovato'}, status=404)

        silos.quantita_litri += litri
        silos.save(update_fields=['quantita_litri'])

        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.AGGIUNTA_VINO,
            categoria=MovimentoMagazzino.Categoria.VINO,
            quantita=litri,
            descrizione=f"Aggiunta {litri}L a {silos}",
            riferimento_id=silos.id,
            riferimento_tipo='Silos',
        )

    return Response({'ok': True, 'nuova_quantita_litri': str(silos.quantita_litri)})


# ─── Carico magazzino ─────────────────────────────────────────────────────

@api_view(['POST'])
def carico_magazzino(request):
    """Carica materiale in magazzino (tappi, cartoni, bottiglie, ecc.)."""
    ser = CaricoMagazzinoSerializer(data=request.data)
    ser.is_valid(raise_exception=True)

    d = ser.validated_data
    cat = d['categoria']
    tipo_id = d['tipo_id']
    qty = d['quantita']

    MODEL_MAP = {
        'cartone': (TipoCartone, MovimentoMagazzino.Categoria.CARTONE),
        'tappo': (TipoTappo, MovimentoMagazzino.Categoria.TAPPO),
        'bottiglia': (TipoBottiglia, MovimentoMagazzino.Categoria.BOTTIGLIA),
        'etichetta': (TipoEtichetta, MovimentoMagazzino.Categoria.ETICHETTA),
        'capsula': (TipoCapsula, MovimentoMagazzino.Categoria.CAPSULA),
        'cestello': (TipoCestello, MovimentoMagazzino.Categoria.CESTELLO),
        'gadget': (TipoGadget, MovimentoMagazzino.Categoria.GADGET),
    }

    ModelClass, mov_cat = MODEL_MAP[cat]

    with transaction.atomic():
        try:
            obj = ModelClass.objects.select_for_update().get(id=tipo_id)
        except ModelClass.DoesNotExist:
            return Response({'error': f'Tipo {cat} non trovato'}, status=404)

        obj.quantita += qty
        obj.save(update_fields=['quantita'])

        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.CARICO,
            categoria=mov_cat,
            quantita=qty,
            descrizione=f"Carico {qty}× {obj}",
            riferimento_id=obj.id,
            riferimento_tipo=ModelClass.__name__,
        )

    return Response({'ok': True, 'nuova_quantita': obj.quantita})


# ─── Helper: verifica e scala materiali ───────────────────────────────────

def _verifica_materiali(tipologia, quantita, con_etichetta=True, con_capsula=True):
    """Verifica disponibilità materiali e ritorna errori se non sufficienti."""
    errori = []
    is_spumante = tipologia.silos.famiglia.is_spumante
    capacita_bottiglia = tipologia.tipo_bottiglia.capacita_litri
    litri_necessari = Decimal(str(quantita)) * capacita_bottiglia

    # Vino nel silos
    if tipologia.silos.quantita_litri < litri_necessari:
        errori.append(
            f"Vino insufficiente: servono {litri_necessari}L, "
            f"disponibili {tipologia.silos.quantita_litri}L"
        )

    # Bottiglie
    if tipologia.tipo_bottiglia.quantita < quantita:
        errori.append(
            f"Bottiglie '{tipologia.tipo_bottiglia.nome}' insufficienti: "
            f"servono {quantita}, disponibili {tipologia.tipo_bottiglia.quantita}"
        )

    # Tappi
    if tipologia.tipo_tappo.quantita < quantita:
        errori.append(
            f"Tappi '{tipologia.tipo_tappo.nome}' insufficienti: "
            f"servono {quantita}, disponibili {tipologia.tipo_tappo.quantita}"
        )

    # Etichette (se richieste)
    if con_etichetta and tipologia.tipo_etichetta.quantita < quantita:
        errori.append(
            f"Etichette '{tipologia.tipo_etichetta.nome}' insufficienti: "
            f"servono {quantita}, disponibili {tipologia.tipo_etichetta.quantita}"
        )

    # Capsule (se richieste)
    if con_capsula and tipologia.tipo_capsula.quantita < quantita:
        errori.append(
            f"Capsule '{tipologia.tipo_capsula.nome}' insufficienti: "
            f"servono {quantita}, disponibili {tipologia.tipo_capsula.quantita}"
        )

    # Cestello (solo spumante)
    if is_spumante:
        if not tipologia.tipo_cestello:
            errori.append("Cestello non configurato per questa tipologia spumante")
        elif tipologia.tipo_cestello.quantita < quantita:
            errori.append(
                f"Cestelli '{tipologia.tipo_cestello.nome}' insufficienti: "
                f"servono {quantita}, disponibili {tipologia.tipo_cestello.quantita}"
            )

    # Cartoni — solo per bottiglie finite.
    # Una bottiglia senza etichetta non è ancora incartonabile: dovrà passare
    # da "associa etichetta", ed è lì che si prende il cartone. Chiederli qui
    # bloccherebbe l'imbottigliamento per una scorta che non serve ancora.
    if con_etichetta:
        cap = tipologia.tipo_cartone.capacita_bottiglie
        cartoni_necessari = -(-quantita // cap)  # ceil division
        if tipologia.tipo_cartone.quantita < cartoni_necessari:
            errori.append(
                f"Cartoni '{tipologia.tipo_cartone.nome}' insufficienti: "
                f"servono {cartoni_necessari}, disponibili {tipologia.tipo_cartone.quantita}"
            )

    return errori


def _scala_materiali(tipologia, quantita, con_etichetta=True, con_capsula=True):
    """Scala i materiali dal magazzino e crea movimenti."""
    is_spumante = tipologia.silos.famiglia.is_spumante
    capacita_bottiglia = tipologia.tipo_bottiglia.capacita_litri
    litri_necessari = Decimal(str(quantita)) * capacita_bottiglia
    cap = tipologia.tipo_cartone.capacita_bottiglie
    cartoni_necessari = -(-quantita // cap)

    # Scala vino
    tipologia.silos.quantita_litri -= litri_necessari
    tipologia.silos.save(update_fields=['quantita_litri'])
    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.SCARICO,
        categoria=MovimentoMagazzino.Categoria.VINO,
        quantita=litri_necessari,
        descrizione=f"Imbottigliamento {quantita}× {tipologia}",
    )

    # Scala bottiglie
    tipologia.tipo_bottiglia.quantita -= quantita
    tipologia.tipo_bottiglia.save(update_fields=['quantita'])
    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.SCARICO,
        categoria=MovimentoMagazzino.Categoria.BOTTIGLIA,
        quantita=quantita,
        descrizione=f"Bottiglie per {tipologia}",
    )

    # Scala tappi
    tipologia.tipo_tappo.quantita -= quantita
    tipologia.tipo_tappo.save(update_fields=['quantita'])
    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.SCARICO,
        categoria=MovimentoMagazzino.Categoria.TAPPO,
        quantita=quantita,
        descrizione=f"Tappi per {tipologia}",
    )

    # Scala etichette
    if con_etichetta:
        tipologia.tipo_etichetta.quantita -= quantita
        tipologia.tipo_etichetta.save(update_fields=['quantita'])
        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.SCARICO,
            categoria=MovimentoMagazzino.Categoria.ETICHETTA,
            quantita=quantita,
            descrizione=f"Etichette per {tipologia}",
        )

    # Scala capsule
    if con_capsula:
        tipologia.tipo_capsula.quantita -= quantita
        tipologia.tipo_capsula.save(update_fields=['quantita'])
        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.SCARICO,
            categoria=MovimentoMagazzino.Categoria.CAPSULA,
            quantita=quantita,
            descrizione=f"Capsule per {tipologia}",
        )

    # Scala cestelli (spumante)
    if is_spumante and tipologia.tipo_cestello:
        tipologia.tipo_cestello.quantita -= quantita
        tipologia.tipo_cestello.save(update_fields=['quantita'])
        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.SCARICO,
            categoria=MovimentoMagazzino.Categoria.CESTELLO,
            quantita=quantita,
            descrizione=f"Cestelli per {tipologia}",
        )

    # Scala cartoni — solo per bottiglie finite (vedi _verifica_materiali).
    # Per le bottiglie senza etichetta il cartone viene preso più avanti, in
    # associa_etichetta. Ritorna 0 così lo snapshot dell'operazione registra
    # che nessun cartone è stato consumato, e l'annullamento non ne restituisce.
    if not con_etichetta:
        return 0

    tipologia.tipo_cartone.quantita -= cartoni_necessari
    tipologia.tipo_cartone.save(update_fields=['quantita'])
    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.SCARICO,
        categoria=MovimentoMagazzino.Categoria.CARTONE,
        quantita=cartoni_necessari,
        descrizione=f"Cartoni per {tipologia}",
    )

    return cartoni_necessari


# ─── Creazione bottiglie SENZA etichetta ──────────────────────────────────

@api_view(['POST'])
def crea_bottiglie_senza_etichetta(request):
    ser = CreaBottiglieSenzaEtichettaSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    d = ser.validated_data

    quantita = d['quantita']
    con_capsula = d['con_capsula']

    with transaction.atomic():
        try:
            tipologia = TipologiaVino.objects.select_related(
                'silos', 'silos__famiglia', 'tipo_cartone', 'tipo_tappo', 'tipo_bottiglia',
                'tipo_etichetta', 'tipo_capsula', 'tipo_cestello'
            ).select_for_update(of=('self',)).get(id=d['tipologia_vino_id'])
        except TipologiaVino.DoesNotExist:
            return Response({'error': 'Tipologia non trovata'}, status=404)

        # Lock esplicito sul silos condiviso (più tipologie possono attingervi)
        tipologia.silos = Silos.objects.select_for_update().get(id=tipologia.silos_id)

        # Verifica materiali (senza etichetta) – dentro la transazione con lock
        errori = _verifica_materiali(tipologia, quantita, con_etichetta=False, con_capsula=con_capsula)
        if errori:
            return Response({'errors': errori}, status=400)

        cartoni_usati = _scala_materiali(tipologia, quantita, con_etichetta=False, con_capsula=con_capsula)

        # Cerca lotto esistente con stesse caratteristiche per aggregare
        lotto_esistente = LottoBottiglie.objects.select_for_update().filter(
            tipologia_vino=tipologia,
            stato=LottoBottiglie.Stato.SENZA_ETICHETTA,
            ha_etichetta=False,
            ha_capsula=con_capsula,
        ).first()

        if lotto_esistente:
            lotto_esistente.quantita += quantita
            lotto_esistente.save(update_fields=['quantita', 'data_aggiornamento'])
            lotto = lotto_esistente
        else:
            lotto = LottoBottiglie.objects.create(
                tipologia_vino=tipologia,
                quantita=quantita,
                stato=LottoBottiglie.Stato.SENZA_ETICHETTA,
                ha_etichetta=False,
                ha_capsula=con_capsula,
            )

        # Salva snapshot operazione per annullamento (include cartoni per ripristino preciso)
        OperazioneImbottigliamento.objects.create(
            tipo=OperazioneImbottigliamento.TipoOperazione.CREA_SENZA_ETICHETTA,
            tipologia_vino=tipologia,
            quantita=quantita,
            con_etichetta=False,
            con_capsula=con_capsula,
            dettagli={'lotto_id': lotto.id, 'cartoni_necessari': cartoni_usati},
        )

    return Response(LottoBottiglieSerializer(lotto).data, status=201)


# ─── Creazione bottiglie CON etichetta ────────────────────────────────────

@api_view(['POST'])
def crea_bottiglie_con_etichetta(request):
    ser = CreaBottiglieConEtichettaSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    d = ser.validated_data

    quantita = d['quantita']
    con_capsula = d['con_capsula']

    with transaction.atomic():
        try:
            tipologia = TipologiaVino.objects.select_related(
                'silos', 'silos__famiglia', 'tipo_cartone', 'tipo_tappo', 'tipo_bottiglia',
                'tipo_etichetta', 'tipo_capsula', 'tipo_cestello'
            ).select_for_update(of=('self',)).get(id=d['tipologia_vino_id'])
        except TipologiaVino.DoesNotExist:
            return Response({'error': 'Tipologia non trovata'}, status=404)

        # Lock esplicito sul silos condiviso (più tipologie possono attingervi)
        tipologia.silos = Silos.objects.select_for_update().get(id=tipologia.silos_id)

        # Verifica materiali – dentro la transazione con lock
        errori = _verifica_materiali(tipologia, quantita, con_etichetta=True, con_capsula=con_capsula)
        if errori:
            return Response({'errors': errori}, status=400)

        cartoni_usati = _scala_materiali(tipologia, quantita, con_etichetta=True, con_capsula=con_capsula)

        lotto_esistente = LottoBottiglie.objects.select_for_update().filter(
            tipologia_vino=tipologia,
            stato=LottoBottiglie.Stato.COMPLETA,
            ha_etichetta=True,
            ha_capsula=con_capsula,
        ).first()

        if lotto_esistente:
            lotto_esistente.quantita += quantita
            lotto_esistente.save(update_fields=['quantita', 'data_aggiornamento'])
            lotto = lotto_esistente
        else:
            lotto = LottoBottiglie.objects.create(
                tipologia_vino=tipologia,
                quantita=quantita,
                stato=LottoBottiglie.Stato.COMPLETA,
                ha_etichetta=True,
                ha_capsula=con_capsula,
            )

        # Salva snapshot operazione per annullamento (include cartoni per ripristino preciso)
        OperazioneImbottigliamento.objects.create(
            tipo=OperazioneImbottigliamento.TipoOperazione.CREA_CON_ETICHETTA,
            tipologia_vino=tipologia,
            quantita=quantita,
            con_etichetta=True,
            con_capsula=con_capsula,
            dettagli={'lotto_id': lotto.id, 'cartoni_necessari': cartoni_usati},
        )

    return Response(LottoBottiglieSerializer(lotto).data, status=201)


# ─── Associa etichetta a bottiglie senza etichetta ────────────────────────

@api_view(['POST'])
def associa_etichetta(request):
    """
    Prende N bottiglie SENZA_ETICHETTA di una tipologia ORIGINE, partendo da
    uno stock ESPLICITAMENTE scelto dall'utente (con/senza capsula), applica
    l'etichetta della tipologia DESTINAZIONE (può essere diversa) e crea/aggrega
    un lotto COMPLETA con tipologia destinazione.

    LOGICA NUOVA (esplicita, niente più ambiguità sul flag con_capsula):
      - origine_capsula = 'CON'   → prendi SOLO bottiglie già con capsula
                                     scali SOLO etichette destinazione
                                     lotto risultante: COMPLETA, ha_capsula=True
      - origine_capsula = 'SENZA' → prendi SOLO bottiglie senza capsula
                                     scali etichette + capsule destinazione
                                     lotto risultante: COMPLETA, ha_capsula=True

    In entrambi i casi il lotto finale ha capsula (è obbligatoria sulle bottiglie complete).
    """
    ser = AssociaEtichettaSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    d = ser.validated_data

    orig_id = d['tipologia_vino_origine_id']
    dest_id = d['tipologia_vino_destinazione_id']
    quantita = d['quantita']
    origine_capsula = d['origine_capsula']  # 'CON' o 'SENZA'

    parti_da_con_capsula = (origine_capsula == 'CON')

    with transaction.atomic():
        # Blocca le tipologie in ordine crescente di ID per prevenire deadlock
        ids_sorted = sorted(set([orig_id, dest_id]))
        locked = {
            t.id: t
            for t in TipologiaVino.objects.select_related(
                'silos', 'silos__famiglia', 'tipo_cartone', 'tipo_tappo', 'tipo_bottiglia',
                'tipo_etichetta', 'tipo_capsula', 'tipo_cestello'
            ).select_for_update(of=('self',)).filter(id__in=ids_sorted).order_by('id')
        }

        if orig_id not in locked:
            return Response({'error': 'Tipologia origine non trovata'}, status=404)
        if dest_id not in locked:
            return Response({'error': 'Tipologia destinazione non trovata'}, status=404)

        tipologia_origine = locked[orig_id]
        tipologia_dest = locked[dest_id]

        # Cerco SOLO i lotti che corrispondono allo stock scelto dall'utente
        lotti_senza = list(
            LottoBottiglie.objects.select_for_update().filter(
                tipologia_vino=tipologia_origine,
                stato=LottoBottiglie.Stato.SENZA_ETICHETTA,
                ha_etichetta=False,
                ha_capsula=parti_da_con_capsula,
            ).order_by('data_creazione')
        )

        totale_disponibile = sum(l.quantita for l in lotti_senza)
        if totale_disponibile < quantita:
            stock_label = "con capsula" if parti_da_con_capsula else "senza capsula"
            return Response({
                'errors': [
                    f"Bottiglie {stock_label} insufficienti per {tipologia_origine}: "
                    f"servono {quantita}, disponibili {totale_disponibile}"
                ]
            }, status=400)

        # Le capsule da aggiungere sono pari a quantita se parto da SENZA capsula, altrimenti 0
        capsule_da_aggiungere = 0 if parti_da_con_capsula else quantita

        # È qui che la bottiglia diventa finita, quindi è qui che si prende il
        # cartone: all'imbottigliamento senza etichetta non ne era stato scalato
        # nessuno. Si usa il cartone della tipologia DESTINAZIONE, perché è il
        # prodotto finito a determinare l'imballo.
        cap_cartone = tipologia_dest.tipo_cartone.capacita_bottiglie
        cartoni_necessari = -(-quantita // cap_cartone)  # ceil division

        # Verifica disponibilità etichette, capsule e cartoni della DESTINAZIONE
        errori = []
        if tipologia_dest.tipo_etichetta.quantita < quantita:
            errori.append(
                f"Etichette '{tipologia_dest.tipo_etichetta.nome}' insufficienti: "
                f"servono {quantita}, disponibili {tipologia_dest.tipo_etichetta.quantita}"
            )
        if capsule_da_aggiungere > 0 and tipologia_dest.tipo_capsula.quantita < capsule_da_aggiungere:
            errori.append(
                f"Capsule '{tipologia_dest.tipo_capsula.nome}' insufficienti: "
                f"servono {capsule_da_aggiungere}, disponibili {tipologia_dest.tipo_capsula.quantita}"
            )
        if tipologia_dest.tipo_cartone.quantita < cartoni_necessari:
            errori.append(
                f"Cartoni '{tipologia_dest.tipo_cartone.nome}' insufficienti: "
                f"servono {cartoni_necessari}, disponibili {tipologia_dest.tipo_cartone.quantita}"
            )
        if errori:
            return Response({'errors': errori}, status=400)

        # Scala etichette della DESTINAZIONE
        tipologia_dest.tipo_etichetta.quantita -= quantita
        tipologia_dest.tipo_etichetta.save(update_fields=['quantita'])
        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.SCARICO,
            categoria=MovimentoMagazzino.Categoria.ETICHETTA,
            quantita=quantita,
            descrizione=f"Etichette '{tipologia_dest.tipo_etichetta.nome}' associate a bottiglie (origine: {tipologia_origine}, dest: {tipologia_dest})",
        )

        # Scala capsule della DESTINAZIONE se siamo partiti da bottiglie senza capsula
        if capsule_da_aggiungere > 0:
            tipologia_dest.tipo_capsula.quantita -= capsule_da_aggiungere
            tipologia_dest.tipo_capsula.save(update_fields=['quantita'])
            MovimentoMagazzino.objects.create(
                tipo=MovimentoMagazzino.TipoMovimento.SCARICO,
                categoria=MovimentoMagazzino.Categoria.CAPSULA,
                quantita=capsule_da_aggiungere,
                descrizione=f"Capsule '{tipologia_dest.tipo_capsula.nome}' applicate durante associa etichetta",
            )

        # Scala cartoni della DESTINAZIONE
        tipologia_dest.tipo_cartone.quantita -= cartoni_necessari
        tipologia_dest.tipo_cartone.save(update_fields=['quantita'])
        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.SCARICO,
            categoria=MovimentoMagazzino.Categoria.CARTONE,
            quantita=cartoni_necessari,
            descrizione=f"Cartoni '{tipologia_dest.tipo_cartone.nome}' per bottiglie etichettate (origine: {tipologia_origine}, dest: {tipologia_dest})",
        )

        # Scala dai lotti senza etichetta della ORIGINE (FIFO)
        rimanenti = quantita
        for lotto in lotti_senza:
            if rimanenti <= 0:
                break
            da_prendere = min(rimanenti, lotto.quantita)
            lotto.quantita -= da_prendere
            if lotto.quantita == 0:
                lotto.delete()
            else:
                lotto.save(update_fields=['quantita', 'data_aggiornamento'])
            rimanenti -= da_prendere

        # Il lotto risultante è SEMPRE con capsula (le bottiglie complete ne hanno una)
        lotto_completo = LottoBottiglie.objects.select_for_update().filter(
            tipologia_vino=tipologia_dest,
            stato=LottoBottiglie.Stato.COMPLETA,
            ha_etichetta=True,
            ha_capsula=True,
        ).first()

        if lotto_completo:
            lotto_completo.quantita += quantita
            lotto_completo.save(update_fields=['quantita', 'data_aggiornamento'])
        else:
            lotto_completo = LottoBottiglie.objects.create(
                tipologia_vino=tipologia_dest,
                quantita=quantita,
                stato=LottoBottiglie.Stato.COMPLETA,
                ha_etichetta=True,
                ha_capsula=True,
            )

        # Salva snapshot operazione per annullamento
        OperazioneImbottigliamento.objects.create(
            tipo=OperazioneImbottigliamento.TipoOperazione.ASSOCIA_ETICHETTA,
            tipologia_vino=tipologia_origine,
            tipologia_vino_destinazione=tipologia_dest,
            quantita=quantita,
            con_etichetta=True,
            # Salviamo il valore "logico": il lotto risultante ha sempre capsula.
            # Il dato che serve per l'annullamento sta in `dettagli.origine_capsula`.
            con_capsula=True,
            dettagli={
                'lotto_dest_id': lotto_completo.id,
                'capsule_aggiunte': capsule_da_aggiungere,
                'tipologia_origine_id': tipologia_origine.id,
                'tipologia_dest_id': tipologia_dest.id,
                'origine_capsula': origine_capsula,  # 'CON' o 'SENZA'
                'parti_da_con_capsula': parti_da_con_capsula,
                # Serve all'annullamento per rendere esattamente i cartoni presi.
                'cartoni_necessari': cartoni_necessari,
            },
        )

    return Response(LottoBottiglieSerializer(lotto_completo).data, status=200)


# ─── Dashboard / riepilogo ────────────────────────────────────────────────

@api_view(['GET'])
def dashboard(request):
    """Riepilogo generale per la dashboard."""
    # Magazzino materiali
    magazzino = {
        'cartoni': list(TipoCartone.objects.values('id', 'nome', 'capacita_bottiglie', 'quantita')),
        'tappi': list(TipoTappo.objects.values('id', 'nome', 'quantita')),
        'bottiglie': list(TipoBottiglia.objects.values('id', 'nome', 'capacita_litri', 'quantita')),
        'etichette': list(TipoEtichetta.objects.values('id', 'nome', 'quantita')),
        'capsule': list(TipoCapsula.objects.values('id', 'nome', 'quantita')),
        'cestelli': list(TipoCestello.objects.values('id', 'nome', 'quantita')),
        'gadget': list(TipoGadget.objects.values('id', 'nome', 'quantita')),
    }

    # Silos vino
    silos = list(
        Silos.objects.select_related('famiglia')
        .values('id', 'nome', 'famiglia__nome', 'quantita_litri')
    )

    # Riepilogo bottiglie
    bottiglie_senza_etichetta = (
        LottoBottiglie.objects.filter(stato=LottoBottiglie.Stato.SENZA_ETICHETTA)
        .aggregate(totale=Sum('quantita'))['totale'] or 0
    )
    bottiglie_complete = (
        LottoBottiglie.objects.filter(stato=LottoBottiglie.Stato.COMPLETA)
        .aggregate(totale=Sum('quantita'))['totale'] or 0
    )

    # Dettaglio bottiglie per tipologia
    dettaglio_complete = list(
        LottoBottiglie.objects
        .filter(stato=LottoBottiglie.Stato.COMPLETA)
        .values(
            'tipologia_vino__id',
            'tipologia_vino__silos__nome',
            'tipologia_vino__tipo_bottiglia__nome',
            'tipologia_vino__silos__famiglia__nome',
            'tipologia_vino__silos__famiglia__is_spumante',
            'ha_capsula',
        )
        .annotate(totale=Sum('quantita'))
        .order_by('tipologia_vino__silos__famiglia__nome', 'tipologia_vino__silos__nome')
    )

    dettaglio_senza_etichetta = list(
        LottoBottiglie.objects
        .filter(stato=LottoBottiglie.Stato.SENZA_ETICHETTA)
        .values(
            'tipologia_vino__id',
            'tipologia_vino__silos__nome',
            'tipologia_vino__tipo_bottiglia__nome',
            'tipologia_vino__silos__famiglia__nome',
            'tipologia_vino__silos__famiglia__is_spumante',
            'ha_capsula',
        )
        .annotate(totale=Sum('quantita'))
        .order_by('tipologia_vino__silos__famiglia__nome', 'tipologia_vino__silos__nome')
    )

    # Ultimi movimenti
    ultimi_movimenti = MovimentoMagazzinoSerializer(
        MovimentoMagazzino.objects.all()[:10], many=True
    ).data

    return Response({
        'magazzino': magazzino,
        'silos': silos,
        'bottiglie': {
            'senza_etichetta': bottiglie_senza_etichetta,
            'complete': bottiglie_complete,
            'dettaglio_complete': dettaglio_complete,
            'dettaglio_senza_etichetta': dettaglio_senza_etichetta,
        },
        'ultimi_movimenti': ultimi_movimenti,
    })


# ─── Riepilogo bottiglie senza etichetta per tipologia ────────────────────

@api_view(['GET'])
def bottiglie_senza_etichetta(request):
    """Ritorna le tipologie con bottiglie in attesa di etichetta e le quantità."""
    from django.db.models import F
    lotti = (
        LottoBottiglie.objects
        .filter(stato=LottoBottiglie.Stato.SENZA_ETICHETTA, ha_etichetta=False)
        .values(
            'tipologia_vino__id',
            'tipologia_vino__silos__nome',
            'tipologia_vino__tipo_bottiglia__nome',
            'tipologia_vino__silos__famiglia__nome',
            'ha_capsula',
        )
        .annotate(totale=Sum('quantita'))
        .order_by('tipologia_vino__silos__famiglia__nome', 'tipologia_vino__silos__nome')
    )
    return Response(list(lotti))


# ─── Operazioni: lista e annullamento ─────────────────────────────────────

class OperazioneImbottigliamentoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = OperazioneImbottigliamento.objects.select_related(
        'tipologia_vino', 'tipologia_vino__silos', 'tipologia_vino__silos__famiglia',
        'tipologia_vino_destinazione', 'tipologia_vino_destinazione__silos',
        'tipologia_vino_destinazione__silos__famiglia',
    ).all()
    serializer_class = OperazioneImbottigliamentoSerializer
    pagination_class = None
    filterset_fields = ['stato', 'tipo']


@api_view(['POST'])
def annulla_operazione(request, pk):
    """
    Annulla una operazione di imbottigliamento ripristinando lo stato precedente:
    - Materiali tornano in magazzino
    - Vino torna nel silos (per crea_*)
    - Lotti bottiglie tornano allo stato precedente
    
    NB: per ASSOCIA_ETICHETTA non si può ricostruire l'esatta distribuzione
    dei lotti origine (con/senza capsula), quindi si crea un lotto unificato
    con lo stato corrispondente al flag con_capsula dell'operazione.
    """
    try:
        op = OperazioneImbottigliamento.objects.select_related(
            'tipologia_vino', 'tipologia_vino__silos', 'tipologia_vino__silos__famiglia',
            'tipologia_vino__tipo_cartone', 'tipologia_vino__tipo_tappo',
            'tipologia_vino__tipo_bottiglia', 'tipologia_vino__tipo_etichetta',
            'tipologia_vino__tipo_capsula', 'tipologia_vino__tipo_cestello',
            'tipologia_vino_destinazione', 'tipologia_vino_destinazione__silos',
            'tipologia_vino_destinazione__silos__famiglia',
            'tipologia_vino_destinazione__tipo_etichetta',
            'tipologia_vino_destinazione__tipo_capsula',
        ).get(pk=pk)
    except OperazioneImbottigliamento.DoesNotExist:
        return Response({'error': 'Operazione non trovata'}, status=404)

    if op.stato == OperazioneImbottigliamento.Stato.ANNULLATA:
        return Response({'error': 'Operazione già annullata'}, status=400)

    with transaction.atomic():
        if op.tipo == OperazioneImbottigliamento.TipoOperazione.CREA_SENZA_ETICHETTA:
            _annulla_crea_senza_etichetta(op)
        elif op.tipo == OperazioneImbottigliamento.TipoOperazione.CREA_CON_ETICHETTA:
            _annulla_crea_con_etichetta(op)
        elif op.tipo == OperazioneImbottigliamento.TipoOperazione.ASSOCIA_ETICHETTA:
            errore = _annulla_associa_etichetta(op)
            if errore:
                # Solleva eccezione per fare rollback
                from rest_framework.exceptions import ValidationError
                raise ValidationError({'errors': [errore]})

        op.stato = OperazioneImbottigliamento.Stato.ANNULLATA
        op.data_annullamento = timezone.now()
        op.save(update_fields=['stato', 'data_annullamento'])

        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.ANNULLAMENTO,
            categoria=MovimentoMagazzino.Categoria.BOTTIGLIA,
            quantita=op.quantita,
            descrizione=f"Annullata operazione: {op.get_tipo_display()} × {op.quantita} ({op.tipologia_vino})",
        )

    return Response(OperazioneImbottigliamentoSerializer(op).data)


def _annulla_crea_senza_etichetta(op):
    """Annulla creazione senza etichetta: ripristina materiali e rimuove dal lotto."""
    tipologia = op.tipologia_vino
    quantita = op.quantita
    con_capsula = op.con_capsula

    # Trova il lotto PRIMA di ripristinare i materiali per sapere quante bottiglie ci sono
    lotto = LottoBottiglie.objects.filter(
        tipologia_vino=tipologia,
        stato=LottoBottiglie.Stato.SENZA_ETICHETTA,
        ha_etichetta=False,
        ha_capsula=con_capsula,
    ).first()

    # Ripristina solo i materiali corrispondenti alle bottiglie ancora presenti.
    # Nessun cartone da rendere: la creazione senza etichetta non ne consuma
    # (il cartone si preleva più avanti, in associa_etichetta).
    quantita_da_ripristinare = min(lotto.quantita, quantita) if lotto else 0
    if quantita_da_ripristinare > 0:
        _ripristina_materiali(
            tipologia, quantita_da_ripristinare,
            con_etichetta=False, con_capsula=con_capsula,
            cartoni_override=0,
        )
        if lotto.quantita <= quantita:
            lotto.delete()
        else:
            lotto.quantita -= quantita
            lotto.save(update_fields=['quantita', 'data_aggiornamento'])


def _annulla_crea_con_etichetta(op):
    """Annulla creazione con etichetta: ripristina materiali e rimuove dal lotto completo."""
    tipologia = op.tipologia_vino
    quantita = op.quantita
    con_capsula = op.con_capsula

    # Trova il lotto PRIMA di ripristinare i materiali per sapere quante bottiglie ci sono
    lotto = LottoBottiglie.objects.filter(
        tipologia_vino=tipologia,
        stato=LottoBottiglie.Stato.COMPLETA,
        ha_etichetta=True,
        ha_capsula=con_capsula,
    ).first()

    # Ripristina solo i materiali corrispondenti alle bottiglie ancora presenti
    quantita_da_ripristinare = min(lotto.quantita, quantita) if lotto else 0
    if quantita_da_ripristinare > 0:
        cartoni_override = op.dettagli.get('cartoni_necessari') if quantita_da_ripristinare == quantita else None
        _ripristina_materiali(
            tipologia, quantita_da_ripristinare,
            con_etichetta=True, con_capsula=con_capsula,
            cartoni_override=cartoni_override,
        )
        if lotto.quantita <= quantita:
            lotto.delete()
        else:
            lotto.quantita -= quantita
            lotto.save(update_fields=['quantita', 'data_aggiornamento'])


def _annulla_associa_etichetta(op):
    """
    Annulla associa etichetta:
    - Rimette etichette (e capsule se aggiunte) in magazzino
    - Sottrae dal lotto destinazione
    - Riporta le bottiglie come "senza etichetta" della tipologia origine,
      con lo stato capsula corretto (quello che avevano PRIMA dell'operazione).

    NUOVA LOGICA (operazioni create dopo il fix):
      dettagli.origine_capsula = 'CON'   → ripristina come ha_capsula=True
      dettagli.origine_capsula = 'SENZA' → ripristina come ha_capsula=False

    RETROCOMPATIBILITÀ (operazioni vecchie con flag ambiguo con_capsula):
      Se 'origine_capsula' non è nei dettagli, applica la vecchia euristica.
    """
    tipologia_origine = op.tipologia_vino
    tipologia_dest = op.tipologia_vino_destinazione
    quantita = op.quantita
    capsule_aggiunte = op.dettagli.get('capsule_aggiunte', 0)
    origine_capsula = op.dettagli.get('origine_capsula')  # 'CON', 'SENZA' o None (operazione vecchia)

    # Per le operazioni create con la nuova logica, il lotto destinazione ha SEMPRE capsula.
    # Per le vecchie, usiamo il valore salvato in op.con_capsula.
    if origine_capsula is not None:
        # Nuova logica: il lotto completo creato aveva sempre ha_capsula=True
        ha_capsula_lotto_dest = True
    else:
        # Vecchia logica
        ha_capsula_lotto_dest = op.con_capsula

    # Verifica che ci siano abbastanza bottiglie nel lotto destinazione
    lotto_dest = LottoBottiglie.objects.filter(
        tipologia_vino=tipologia_dest,
        stato=LottoBottiglie.Stato.COMPLETA,
        ha_etichetta=True,
        ha_capsula=ha_capsula_lotto_dest,
    ).first()

    disponibili = lotto_dest.quantita if lotto_dest else 0
    if disponibili < quantita:
        return (
            f"Impossibile annullare: il lotto di destinazione ha solo {disponibili} "
            f"bottiglie ({tipologia_dest}), ne servono {quantita}. "
            "Le bottiglie potrebbero essere state spostate o vendute."
        )

    # Ripristina etichette in magazzino
    tipologia_dest.tipo_etichetta.quantita += quantita
    tipologia_dest.tipo_etichetta.save(update_fields=['quantita'])
    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.ANNULLAMENTO,
        categoria=MovimentoMagazzino.Categoria.ETICHETTA,
        quantita=quantita,
        descrizione=f"Annullamento associa etichetta: ripristino {quantita} etichette '{tipologia_dest.tipo_etichetta.nome}'",
    )

    # Ripristina capsule se erano state aggiunte
    if capsule_aggiunte > 0:
        tipologia_dest.tipo_capsula.quantita += capsule_aggiunte
        tipologia_dest.tipo_capsula.save(update_fields=['quantita'])
        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.ANNULLAMENTO,
            categoria=MovimentoMagazzino.Categoria.CAPSULA,
            quantita=capsule_aggiunte,
            descrizione=f"Annullamento associa etichetta: ripristino {capsule_aggiunte} capsule",
        )

    # Ripristina i cartoni presi al momento dell'etichettatura.
    cartoni_consumati = op.dettagli.get('cartoni_necessari', 0)
    if cartoni_consumati > 0:
        tipologia_dest.tipo_cartone.quantita += cartoni_consumati
        tipologia_dest.tipo_cartone.save(update_fields=['quantita'])
        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.ANNULLAMENTO,
            categoria=MovimentoMagazzino.Categoria.CARTONE,
            quantita=cartoni_consumati,
            descrizione=f"Annullamento associa etichetta: ripristino {cartoni_consumati} cartoni '{tipologia_dest.tipo_cartone.nome}'",
        )

    # Sottrai dal lotto destinazione
    if lotto_dest.quantita > quantita:
        lotto_dest.quantita -= quantita
        lotto_dest.save(update_fields=['quantita', 'data_aggiornamento'])
    else:
        lotto_dest.delete()

    # Determina come ripristinare lo stato capsula delle bottiglie origine
    if origine_capsula is not None:
        # NUOVA LOGICA: lo stato è esplicito e univoco
        if origine_capsula == 'CON':
            senza_cap = 0
            con_cap = quantita
        else:  # 'SENZA'
            senza_cap = quantita
            con_cap = 0
    else:
        # VECCHIA LOGICA (retrocompatibilità con operazioni pre-fix):
        # capsule_aggiunte = quante bottiglie NON avevano capsula prima
        # quindi: senza capsula = capsule_aggiunte, con capsula = il resto
        if op.con_capsula:
            senza_cap = capsule_aggiunte
            con_cap = quantita - capsule_aggiunte
        else:
            # Vecchio caso "senza capsula": il sistema prendeva prima quelle CON
            senza_cap = 0
            con_cap = quantita

    # Crea/aggrega lotto senza etichetta CON capsula (se applicabile)
    if con_cap > 0:
        lotto_con = LottoBottiglie.objects.filter(
            tipologia_vino=tipologia_origine,
            stato=LottoBottiglie.Stato.SENZA_ETICHETTA,
            ha_etichetta=False,
            ha_capsula=True,
        ).first()
        if lotto_con:
            lotto_con.quantita += con_cap
            lotto_con.save(update_fields=['quantita', 'data_aggiornamento'])
        else:
            LottoBottiglie.objects.create(
                tipologia_vino=tipologia_origine,
                quantita=con_cap,
                stato=LottoBottiglie.Stato.SENZA_ETICHETTA,
                ha_etichetta=False,
                ha_capsula=True,
            )

    # Crea/aggrega lotto senza etichetta SENZA capsula (se applicabile)
    if senza_cap > 0:
        lotto_sc = LottoBottiglie.objects.filter(
            tipologia_vino=tipologia_origine,
            stato=LottoBottiglie.Stato.SENZA_ETICHETTA,
            ha_etichetta=False,
            ha_capsula=False,
        ).first()
        if lotto_sc:
            lotto_sc.quantita += senza_cap
            lotto_sc.save(update_fields=['quantita', 'data_aggiornamento'])
        else:
            LottoBottiglie.objects.create(
                tipologia_vino=tipologia_origine,
                quantita=senza_cap,
                stato=LottoBottiglie.Stato.SENZA_ETICHETTA,
                ha_etichetta=False,
                ha_capsula=False,
            )

    return None  # nessun errore


def _ripristina_materiali(tipologia, quantita, con_etichetta=True, con_capsula=True, cartoni_override=None):
    """Rimette materiali in magazzino e vino nel silos (inverso di _scala_materiali)."""
    is_spumante = tipologia.silos.famiglia.is_spumante
    capacita_bottiglia = tipologia.tipo_bottiglia.capacita_litri
    litri = Decimal(str(quantita)) * capacita_bottiglia
    cap = tipologia.tipo_cartone.capacita_bottiglie
    # Usa il valore storico se disponibile, altrimenti ricalcola con la capacità attuale
    cartoni = cartoni_override if cartoni_override is not None else -(-quantita // cap)

    # Ripristina vino
    tipologia.silos.quantita_litri += litri
    tipologia.silos.save(update_fields=['quantita_litri'])
    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.ANNULLAMENTO,
        categoria=MovimentoMagazzino.Categoria.VINO,
        quantita=litri,
        descrizione=f"Ripristino {litri}L per annullamento ({tipologia})",
    )

    # Ripristina bottiglie
    tipologia.tipo_bottiglia.quantita += quantita
    tipologia.tipo_bottiglia.save(update_fields=['quantita'])
    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.ANNULLAMENTO,
        categoria=MovimentoMagazzino.Categoria.BOTTIGLIA,
        quantita=quantita,
        descrizione=f"Ripristino {quantita} bottiglie '{tipologia.tipo_bottiglia.nome}'",
    )

    # Ripristina tappi
    tipologia.tipo_tappo.quantita += quantita
    tipologia.tipo_tappo.save(update_fields=['quantita'])
    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.ANNULLAMENTO,
        categoria=MovimentoMagazzino.Categoria.TAPPO,
        quantita=quantita,
        descrizione=f"Ripristino {quantita} tappi '{tipologia.tipo_tappo.nome}'",
    )

    # Ripristina etichette
    if con_etichetta:
        tipologia.tipo_etichetta.quantita += quantita
        tipologia.tipo_etichetta.save(update_fields=['quantita'])
        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.ANNULLAMENTO,
            categoria=MovimentoMagazzino.Categoria.ETICHETTA,
            quantita=quantita,
            descrizione=f"Ripristino {quantita} etichette '{tipologia.tipo_etichetta.nome}'",
        )

    # Ripristina capsule
    if con_capsula:
        tipologia.tipo_capsula.quantita += quantita
        tipologia.tipo_capsula.save(update_fields=['quantita'])
        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.ANNULLAMENTO,
            categoria=MovimentoMagazzino.Categoria.CAPSULA,
            quantita=quantita,
            descrizione=f"Ripristino {quantita} capsule '{tipologia.tipo_capsula.nome}'",
        )

    # Ripristina cestelli
    if is_spumante and tipologia.tipo_cestello:
        tipologia.tipo_cestello.quantita += quantita
        tipologia.tipo_cestello.save(update_fields=['quantita'])
        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.ANNULLAMENTO,
            categoria=MovimentoMagazzino.Categoria.CESTELLO,
            quantita=quantita,
            descrizione=f"Ripristino {quantita} cestelli",
        )

    # Ripristina cartoni.
    # Può essere 0 quando si annulla una creazione senza etichetta: quelle non
    # consumano cartoni, e un movimento a quantità zero sporcherebbe lo storico.
    if cartoni > 0:
        tipologia.tipo_cartone.quantita += cartoni
        tipologia.tipo_cartone.save(update_fields=['quantita'])
        MovimentoMagazzino.objects.create(
            tipo=MovimentoMagazzino.TipoMovimento.ANNULLAMENTO,
            categoria=MovimentoMagazzino.Categoria.CARTONE,
            quantita=cartoni,
            descrizione=f"Ripristino {cartoni} cartoni '{tipologia.tipo_cartone.nome}'",
        )


# ─── Rettifica magazzino (modifica assoluta con log) ──────────────────────

@api_view(['POST'])
def rettifica_magazzino(request):
    """
    Imposta la quantità assoluta di un materiale e registra il delta come movimento.
    Usato dalla UI al posto del PATCH diretto per garantire la tracciabilità.
    """
    from .serializers import RettificaMagazzinoSerializer
    ser = RettificaMagazzinoSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    d = ser.validated_data

    cat = d['categoria']
    tipo_id = d['tipo_id']
    nuova_quantita = d['nuova_quantita']

    MODEL_MAP = {
        'cartone': (TipoCartone, MovimentoMagazzino.Categoria.CARTONE),
        'tappo': (TipoTappo, MovimentoMagazzino.Categoria.TAPPO),
        'bottiglia': (TipoBottiglia, MovimentoMagazzino.Categoria.BOTTIGLIA),
        'etichetta': (TipoEtichetta, MovimentoMagazzino.Categoria.ETICHETTA),
        'capsula': (TipoCapsula, MovimentoMagazzino.Categoria.CAPSULA),
        'cestello': (TipoCestello, MovimentoMagazzino.Categoria.CESTELLO),
        'gadget': (TipoGadget, MovimentoMagazzino.Categoria.GADGET),
    }
    ModelClass, mov_cat = MODEL_MAP[cat]

    with transaction.atomic():
        try:
            obj = ModelClass.objects.select_for_update().get(id=tipo_id)
        except ModelClass.DoesNotExist:
            return Response({'error': f'Tipo {cat} non trovato'}, status=404)

        vecchia_quantita = obj.quantita
        delta = nuova_quantita - vecchia_quantita

        if delta == 0:
            return Response({'ok': True, 'nuova_quantita': obj.quantita, 'delta': 0})

        obj.quantita = nuova_quantita
        obj.save(update_fields=['quantita'])

        tipo_mov = (
            MovimentoMagazzino.TipoMovimento.CARICO
            if delta > 0
            else MovimentoMagazzino.TipoMovimento.SCARICO
        )
        MovimentoMagazzino.objects.create(
            tipo=tipo_mov,
            categoria=mov_cat,
            quantita=abs(delta),
            descrizione=f"Rettifica manuale {obj}: {vecchia_quantita} → {nuova_quantita}",
            riferimento_id=obj.id,
            riferimento_tipo=ModelClass.__name__,
        )

    return Response({'ok': True, 'nuova_quantita': obj.quantita, 'delta': delta})


@api_view(['POST'])
def rettifica_silos(request):
    """
    Imposta la quantità assoluta di litri in un silos e registra il delta come movimento.
    Usato dalla UI al posto del PATCH diretto per garantire la tracciabilità.
    """
    from .serializers import RettificaSilosSerializer
    ser = RettificaSilosSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    d = ser.validated_data

    nuova_quantita_litri = d['nuova_quantita_litri']

    with transaction.atomic():
        try:
            silos = Silos.objects.select_for_update().get(
                id=d['silos_id']
            )
        except Silos.DoesNotExist:
            return Response({'error': 'Silos non trovato'}, status=404)

        vecchia_quantita = silos.quantita_litri
        delta = nuova_quantita_litri - vecchia_quantita

        if delta == 0:
            return Response({'ok': True, 'nuova_quantita_litri': str(silos.quantita_litri), 'delta': '0'})

        silos.quantita_litri = nuova_quantita_litri
        silos.save(update_fields=['quantita_litri'])

        tipo_mov = (
            MovimentoMagazzino.TipoMovimento.AGGIUNTA_VINO
            if delta > 0
            else MovimentoMagazzino.TipoMovimento.SCARICO
        )
        MovimentoMagazzino.objects.create(
            tipo=tipo_mov,
            categoria=MovimentoMagazzino.Categoria.VINO,
            quantita=abs(delta),
            descrizione=f"Rettifica manuale silos {silos}: {vecchia_quantita}L → {nuova_quantita_litri}L",
            riferimento_id=silos.id,
            riferimento_tipo='Silos',
        )

    return Response({'ok': True, 'nuova_quantita_litri': str(silos.quantita_litri), 'delta': str(delta)})


# ─── Clienti / Agenti ViewSets ────────────────────────────────────────────

class ClienteViewSet(viewsets.ModelViewSet):
    queryset = Cliente.objects.all()
    serializer_class = ClienteSerializer
    pagination_class = None

    @action(detail=True, methods=['get'], url_path='storico-prezzi')
    def storico_prezzi(self, request, pk=None):
        """
        Per il cliente, restituisce per ogni tipologia di vino gli ultimi 3 prezzi
        praticati (righe non omaggio, ordini non annullati), più recente prima.
        Usato in creazione ordine per mostrare lo storico prezzi per prodotto.
        """
        righe = (
            RigaOrdineBottiglia.objects
            .filter(
                ordine__cliente_id=pk,
                ordine__stato=Ordine.Stato.CONFERMATO,
                omaggio=False,
            )
            .exclude(ordine_id=request.query_params.get('escludi_ordine'))
            .select_related('ordine')
            .order_by('tipologia_vino_id', '-ordine__data', '-ordine__numero')
            .values('tipologia_vino_id', 'prezzo_unitario', 'ordine__data', 'ordine__numero')
        )
        storico = {}
        for r in righe:
            tid = r['tipologia_vino_id']
            voci = storico.setdefault(tid, [])
            if len(voci) < 3:
                voci.append({
                    'prezzo_unitario': r['prezzo_unitario'],
                    'data': r['ordine__data'],
                    'numero_ordine': r['ordine__numero'],
                })
        return Response(storico)


class AgenteViewSet(viewsets.ModelViewSet):
    queryset = Agente.objects.all()
    serializer_class = AgenteSerializer
    pagination_class = None


# ─── Bottiglie disponibili per la creazione ordine ────────────────────────

@api_view(['GET'])
def bottiglie_disponibili(request):
    """
    Restituisce le bottiglie disponibili per la creazione di un ordine,
    raggruppate per (tipologia_vino, ha_etichetta, ha_capsula).
    Include solo righe con totale > 0.
    """
    lotti = (
        LottoBottiglie.objects
        .values(
            'tipologia_vino__id',
            'tipologia_vino__silos__nome',
            'tipologia_vino__tipo_bottiglia__nome',
            'tipologia_vino__silos__famiglia__nome',
            'tipologia_vino__tipo_cartone__nome',
            'ha_etichetta',
            'ha_capsula',
        )
        .annotate(quantita_totale=Sum('quantita'))
        .order_by(
            'tipologia_vino__silos__famiglia__nome', 'tipologia_vino__silos__nome',
            '-ha_etichetta', '-ha_capsula',
        )
    )
    risultato = [
        {
            'tipologia_vino_id': l['tipologia_vino__id'],
            'tipologia_vino_nome': f"{l['tipologia_vino__silos__nome']} ({l['tipologia_vino__tipo_bottiglia__nome']})",
            'famiglia_nome': l['tipologia_vino__silos__famiglia__nome'],
            'tipo_cartone_nome': l['tipologia_vino__tipo_cartone__nome'],
            'ha_etichetta': l['ha_etichetta'],
            'ha_capsula': l['ha_capsula'],
            'quantita_totale': l['quantita_totale'] or 0,
        }
        for l in lotti if (l['quantita_totale'] or 0) > 0
    ]
    return Response(risultato)


# ─── Ordini: helper di scarico / ripristino ───────────────────────────────

def _verifica_disponibilita_ordine(righe_bottiglie, righe_gadget):
    """
    Verifica la disponibilità per un set di righe (bottiglie + gadget).
    Aggrega le richieste per chiave (tipologia, etichetta, capsula) e (gadget_id)
    e confronta con la disponibilità totale in magazzino.
    Ritorna lista errori (vuota se OK).
    """
    errori = []

    # ---- Bottiglie: aggrega per (tipologia_id, ha_etichetta, ha_capsula) -
    richiesta_bott = {}
    for r in righe_bottiglie:
        key = (r['tipologia_vino_id'], bool(r['ha_etichetta']), bool(r['ha_capsula']))
        richiesta_bott[key] = richiesta_bott.get(key, 0) + int(r['quantita'])

    for (tip_id, ha_eti, ha_cap), qty_richiesta in richiesta_bott.items():
        disponibile = (
            LottoBottiglie.objects
            .filter(tipologia_vino_id=tip_id, ha_etichetta=ha_eti, ha_capsula=ha_cap)
            .aggregate(t=Sum('quantita'))['t'] or 0
        )
        if disponibile < qty_richiesta:
            try:
                tip = TipologiaVino.objects.get(id=tip_id)
                nome = str(tip)
            except TipologiaVino.DoesNotExist:
                nome = f"id={tip_id}"
            eti = "etichettate" if ha_eti else "NON etichettate"
            cap = "con capsula" if ha_cap else "senza capsula"
            errori.append(
                f"Bottiglie insufficienti per '{nome}' ({eti}, {cap}): "
                f"richieste {qty_richiesta}, disponibili {disponibile}"
            )

    # ---- Gadget: aggrega per gadget_id ----------------------------------
    richiesta_gad = {}
    for r in righe_gadget:
        gid = r['tipo_gadget_id']
        richiesta_gad[gid] = richiesta_gad.get(gid, 0) + int(r['quantita'])

    for gid, qty_richiesta in richiesta_gad.items():
        try:
            g = TipoGadget.objects.get(id=gid)
        except TipoGadget.DoesNotExist:
            errori.append(f"Gadget id={gid} non trovato")
            continue
        if g.quantita < qty_richiesta:
            errori.append(
                f"Gadget '{g.nome}' insufficiente: richiesti {qty_richiesta}, "
                f"disponibili {g.quantita}"
            )

    return errori


def _scala_bottiglie_per_ordine(tipologia_id, ha_etichetta, ha_capsula, quantita, ordine):
    """
    Scala N bottiglie dai lotti che hanno (tipologia, etichetta, capsula),
    prendendo dai più vecchi (FIFO). Elimina i lotti che si svuotano.
    """
    rimanenti = quantita
    lotti = (
        LottoBottiglie.objects
        .filter(
            tipologia_vino_id=tipologia_id,
            ha_etichetta=ha_etichetta, ha_capsula=ha_capsula,
        )
        .order_by('data_creazione')
    )
    for lotto in lotti:
        if rimanenti <= 0:
            break
        da_prendere = min(rimanenti, lotto.quantita)
        lotto.quantita -= da_prendere
        if lotto.quantita == 0:
            lotto.delete()
        else:
            lotto.save(update_fields=['quantita', 'data_aggiornamento'])
        rimanenti -= da_prendere

    if rimanenti > 0:
        # Sicurezza, non dovrebbe accadere se la verifica è stata fatta
        raise ValueError(f"Disponibilità lotti insufficiente per ordine #{ordine.numero}")

    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.ORDINE_SCARICO,
        categoria=MovimentoMagazzino.Categoria.BOTTIGLIA,
        quantita=quantita,
        descrizione=(
            f"Ordine #{ordine.numero}: scarico {quantita} bott. tipologia id={tipologia_id} "
            f"(eti={ha_etichetta}, cap={ha_capsula})"
        ),
        riferimento_id=ordine.id,
        riferimento_tipo='Ordine',
    )


def _ripristina_bottiglie_da_ordine(tipologia, ha_etichetta, ha_capsula, quantita, ordine):
    """
    Rimette nel lotto corrispondente (o ne crea uno nuovo) N bottiglie.
    """
    stato = (
        LottoBottiglie.Stato.COMPLETA if ha_etichetta
        else LottoBottiglie.Stato.SENZA_ETICHETTA
    )
    lotto = LottoBottiglie.objects.filter(
        tipologia_vino=tipologia,
        ha_etichetta=ha_etichetta,
        ha_capsula=ha_capsula,
        stato=stato,
    ).first()
    if lotto:
        lotto.quantita += quantita
        lotto.save(update_fields=['quantita', 'data_aggiornamento'])
    else:
        LottoBottiglie.objects.create(
            tipologia_vino=tipologia,
            quantita=quantita,
            stato=stato,
            ha_etichetta=ha_etichetta,
            ha_capsula=ha_capsula,
        )

    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.ORDINE_RIPRISTINO,
        categoria=MovimentoMagazzino.Categoria.BOTTIGLIA,
        quantita=quantita,
        descrizione=(
            f"Annullamento ordine #{ordine.numero}: ripristino {quantita} bott. {tipologia} "
            f"(eti={ha_etichetta}, cap={ha_capsula})"
        ),
        riferimento_id=ordine.id,
        riferimento_tipo='Ordine',
    )


def _scala_gadget_per_ordine(tipo_gadget, quantita, ordine):
    tipo_gadget.quantita -= quantita
    tipo_gadget.save(update_fields=['quantita'])
    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.ORDINE_SCARICO,
        categoria=MovimentoMagazzino.Categoria.GADGET,
        quantita=quantita,
        descrizione=f"Ordine #{ordine.numero}: scarico {quantita}× gadget '{tipo_gadget.nome}'",
        riferimento_id=ordine.id,
        riferimento_tipo='Ordine',
    )


def _ripristina_gadget_da_ordine(tipo_gadget, quantita, ordine):
    tipo_gadget.quantita += quantita
    tipo_gadget.save(update_fields=['quantita'])
    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.ORDINE_RIPRISTINO,
        categoria=MovimentoMagazzino.Categoria.GADGET,
        quantita=quantita,
        descrizione=f"Annullamento ordine #{ordine.numero}: ripristino {quantita}× gadget '{tipo_gadget.nome}'",
        riferimento_id=ordine.id,
        riferimento_tipo='Ordine',
    )


# ─── Scambio cartone spedizioni Canada/USA ─────────────────────────────────
#
# Le bottiglie vengono normalmente imballate nel cartone da 6, ma per le
# spedizioni in Canada o USA si usa invece il cartone da 12 dedicato. Non
# esiste un campo Paese strutturato per l'indirizzo di spedizione estero
# dell'ordine (solo testo libero), quindi il paese viene riconosciuto dal
# testo digitato in provincia/stato o città di spedizione.

CARTONE_6_BOTT_NOME = '6 Bottiglie 0.75l'
CARTONE_12_CANADA_USA_NOME = '12 Bottiglie 0.75l CANADA - USA'
CARTONE_3_BOTT_1_5L_NOME = '3 Bottiglie 1.5l'
CASSA_LEGNO_1_5L_NOME = 'Cassa Legno 1.5l'

_RE_CANADA = re.compile(r'\bcanada\b', re.IGNORECASE)
_RE_USA = re.compile(r"\b(usa|u\.s\.a\.?|stati\s+uniti|united\s+states)\b", re.IGNORECASE)


def _spedizione_canada_o_usa(sped_provincia_testo, sped_citta_testo):
    testo = f"{sped_provincia_testo} {sped_citta_testo}"
    return bool(_RE_CANADA.search(testo) or _RE_USA.search(testo))


def _bottiglie_con_cartone(ordine, nome_cartone):
    """Somma le quantità delle righe la cui tipologia usa di norma il cartone indicato."""
    tot = 0
    for r in ordine.righe_bottiglie.select_related('tipologia_vino__tipo_cartone').all():
        if r.tipologia_vino.tipo_cartone.nome == nome_cartone:
            tot += r.quantita
    return tot


def _get_cartone_o_errore(nome):
    try:
        return TipoCartone.objects.get(nome=nome)
    except TipoCartone.DoesNotExist:
        raise ValueError(
            f"Cartone '{nome}' non trovato in Magazzino → Cartoni: necessario per "
            "uno scambio automatico cartoni."
        )


def _esegui_scambio_cartoni(ordine, nome_origine, nome_destinazione, tot_bottiglie, motivo):
    """
    Rimette in magazzino i cartoni 'nome_origine' non utilizzati per tot_bottiglie
    e scala i cartoni 'nome_destinazione' necessari, secondo le rispettive capacità
    (arrotondando sempre per eccesso). Usato in apertura/riscarico ordine.
    """
    origine = _get_cartone_o_errore(nome_origine)
    destinazione = _get_cartone_o_errore(nome_destinazione)

    qta_origine_da_restituire = -(-tot_bottiglie // origine.capacita_bottiglie)
    qta_destinazione_necessaria = -(-tot_bottiglie // destinazione.capacita_bottiglie)

    if destinazione.quantita < qta_destinazione_necessaria:
        raise ValueError(
            f"Cartoni '{nome_destinazione}' insufficienti: "
            f"servono {qta_destinazione_necessaria}, disponibili {destinazione.quantita}"
        )

    origine.quantita += qta_origine_da_restituire
    origine.save(update_fields=['quantita'])
    destinazione.quantita -= qta_destinazione_necessaria
    destinazione.save(update_fields=['quantita'])

    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.ORDINE_RIPRISTINO,
        categoria=MovimentoMagazzino.Categoria.CARTONE,
        quantita=qta_origine_da_restituire,
        descrizione=(
            f"Ordine #{ordine.numero} ({motivo}): ripristino "
            f"{qta_origine_da_restituire} cartoni '{nome_origine}' non utilizzati"
        ),
        riferimento_id=ordine.id,
        riferimento_tipo='Ordine',
    )
    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.ORDINE_SCARICO,
        categoria=MovimentoMagazzino.Categoria.CARTONE,
        quantita=qta_destinazione_necessaria,
        descrizione=(
            f"Ordine #{ordine.numero} ({motivo}): scarico "
            f"{qta_destinazione_necessaria} cartoni '{nome_destinazione}'"
        ),
        riferimento_id=ordine.id,
        riferimento_tipo='Ordine',
    )


def _annulla_scambio_cartoni(ordine, nome_origine, nome_destinazione, tot_bottiglie, motivo):
    """Inverso di _esegui_scambio_cartoni (annullamento/ricostruzione ordine)."""
    origine = _get_cartone_o_errore(nome_origine)
    destinazione = _get_cartone_o_errore(nome_destinazione)

    qta_origine_da_ritirare = -(-tot_bottiglie // origine.capacita_bottiglie)
    qta_destinazione_da_restituire = -(-tot_bottiglie // destinazione.capacita_bottiglie)

    origine.quantita -= qta_origine_da_ritirare
    origine.save(update_fields=['quantita'])
    destinazione.quantita += qta_destinazione_da_restituire
    destinazione.save(update_fields=['quantita'])

    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.ORDINE_SCARICO,
        categoria=MovimentoMagazzino.Categoria.CARTONE,
        quantita=qta_origine_da_ritirare,
        descrizione=(
            f"Annullamento ordine #{ordine.numero}: annullato scambio ({motivo}), "
            f"ritiro {qta_origine_da_ritirare} cartoni '{nome_origine}'"
        ),
        riferimento_id=ordine.id,
        riferimento_tipo='Ordine',
    )
    MovimentoMagazzino.objects.create(
        tipo=MovimentoMagazzino.TipoMovimento.ORDINE_RIPRISTINO,
        categoria=MovimentoMagazzino.Categoria.CARTONE,
        quantita=qta_destinazione_da_restituire,
        descrizione=(
            f"Annullamento ordine #{ordine.numero}: ripristino "
            f"{qta_destinazione_da_restituire} cartoni '{nome_destinazione}'"
        ),
        riferimento_id=ordine.id,
        riferimento_tipo='Ordine',
    )


def _applica_scambio_cartone_canada_usa(ordine):
    """
    Per gli ordini spediti in Canada/USA: rimette in magazzino i cartoni da 6
    non utilizzati per questa spedizione e scala i cartoni da 12 dedicati
    necessari, in base al totale di bottiglie spedite.
    """
    if not _spedizione_canada_o_usa(ordine.sped_provincia_testo, ordine.sped_citta_testo):
        return
    tot = _bottiglie_con_cartone(ordine, CARTONE_6_BOTT_NOME)
    if tot <= 0:
        return
    _esegui_scambio_cartoni(ordine, CARTONE_6_BOTT_NOME, CARTONE_12_CANADA_USA_NOME, tot, 'spedizione Canada/USA')


def _ripristina_scambio_cartone_canada_usa(ordine, sped_provincia_testo=None, sped_citta_testo=None):
    """
    Inverso di _applica_scambio_cartone_canada_usa (annullamento/ricostruzione ordine).
    Gli indirizzi opzionali permettono di ripristinare in base allo stato PRECEDENTE
    dell'ordine (usato in partial_update, dove i campi sull'oggetto sono già stati
    aggiornati ai nuovi valori prima di richiamare questa funzione).
    """
    if sped_provincia_testo is None:
        sped_provincia_testo = ordine.sped_provincia_testo
    if sped_citta_testo is None:
        sped_citta_testo = ordine.sped_citta_testo
    if not _spedizione_canada_o_usa(sped_provincia_testo, sped_citta_testo):
        return
    tot = _bottiglie_con_cartone(ordine, CARTONE_6_BOTT_NOME)
    if tot <= 0:
        return
    _annulla_scambio_cartoni(ordine, CARTONE_6_BOTT_NOME, CARTONE_12_CANADA_USA_NOME, tot, 'spedizione Canada/USA')


def _applica_scambio_cassa_legno_1_5l(ordine):
    """
    Se l'utente ha scelto di sostituire il cartone da 3 (1.5L) con la Cassa
    Legno 1.5L: rimette in magazzino i cartoni da 3 non utilizzati e scala le
    casse legno necessarie, in base al totale di bottiglie da 1.5L spedite.
    """
    if not ordine.cassa_legno_1_5l:
        return
    tot = _bottiglie_con_cartone(ordine, CARTONE_3_BOTT_1_5L_NOME)
    if tot <= 0:
        return
    _esegui_scambio_cartoni(ordine, CARTONE_3_BOTT_1_5L_NOME, CASSA_LEGNO_1_5L_NOME, tot, 'sostituzione Cassa Legno 1.5L')


def _ripristina_scambio_cassa_legno_1_5l(ordine, cassa_legno_1_5l=None):
    """
    Inverso di _applica_scambio_cassa_legno_1_5l (annullamento/ricostruzione ordine).
    Il flag opzionale permette di ripristinare in base allo stato PRECEDENTE
    dell'ordine (vedi nota in _ripristina_scambio_cartone_canada_usa).
    """
    if cassa_legno_1_5l is None:
        cassa_legno_1_5l = ordine.cassa_legno_1_5l
    if not cassa_legno_1_5l:
        return
    tot = _bottiglie_con_cartone(ordine, CARTONE_3_BOTT_1_5L_NOME)
    if tot <= 0:
        return
    _annulla_scambio_cartoni(ordine, CARTONE_3_BOTT_1_5L_NOME, CASSA_LEGNO_1_5L_NOME, tot, 'sostituzione Cassa Legno 1.5L')


def _applica_scarico_ordine(ordine):
    """Per ogni riga dell'ordine, scala le quantità dal magazzino."""
    for r in ordine.righe_bottiglie.all():
        _scala_bottiglie_per_ordine(
            r.tipologia_vino_id, r.ha_etichetta, r.ha_capsula, r.quantita, ordine
        )
    for r in ordine.righe_gadget.select_related('tipo_gadget').all():
        _scala_gadget_per_ordine(r.tipo_gadget, r.quantita, ordine)
    _applica_scambio_cartone_canada_usa(ordine)
    _applica_scambio_cassa_legno_1_5l(ordine)


def _applica_ripristino_ordine(ordine, stato_precedente=None):
    """
    Per ogni riga dell'ordine, rimette in magazzino.

    'stato_precedente', se fornito, è un dict con i valori PRECEDENTI dei campi
    che pilotano gli scambi cartone (sped_provincia_testo, sped_citta_testo,
    cassa_legno_1_5l): necessario in partial_update, dove i campi sull'oggetto
    ordine sono già stati aggiornati ai nuovi valori prima di ripristinare.
    Senza questo parametro si usano i valori CORRENTI dell'ordine (corretto per
    destroy/annulla/ripristina, dove nulla è stato modificato prima della chiamata).
    """
    sp = stato_precedente or {}
    _ripristina_scambio_cartone_canada_usa(
        ordine, sp.get('sped_provincia_testo'), sp.get('sped_citta_testo')
    )
    _ripristina_scambio_cassa_legno_1_5l(ordine, sp.get('cassa_legno_1_5l'))
    for r in ordine.righe_bottiglie.select_related('tipologia_vino').all():
        _ripristina_bottiglie_da_ordine(
            r.tipologia_vino, r.ha_etichetta, r.ha_capsula, r.quantita, ordine
        )
    for r in ordine.righe_gadget.select_related('tipo_gadget').all():
        _ripristina_gadget_da_ordine(r.tipo_gadget, r.quantita, ordine)


# ─── Geografia ViewSets ───────────────────────────────────────────────────

class PaeseViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Paese.objects.all()
    serializer_class = PaeseSerializer
    pagination_class = None


class RegioneViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = RegioneSerializer
    pagination_class = None

    def get_queryset(self):
        qs = Regione.objects.all()
        paese_id = self.request.query_params.get('paese')
        if paese_id:
            qs = qs.filter(paese_id=paese_id)
        return qs


class ProvinciaViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ProvinciaSerializer
    pagination_class = None

    def get_queryset(self):
        qs = Provincia.objects.all()
        regione_id = self.request.query_params.get('regione')
        if regione_id:
            qs = qs.filter(regione_id=regione_id)
        return qs


class CittaViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CittaSerializer
    pagination_class = None

    def get_queryset(self):
        qs = Citta.objects.all()
        provincia_id = self.request.query_params.get('provincia')
        if provincia_id:
            qs = qs.filter(provincia_id=provincia_id)
        return qs


# ─── Ordini ViewSet ───────────────────────────────────────────────────────

class OrdineViewSet(viewsets.ModelViewSet):
    """
    CRUD ordini:
    - list / retrieve: serializzazione completa con righe e totali
    - create: richiede righe_bottiglie + righe_gadget, scala magazzino
    - partial_update (PATCH): aggiorna campi (sconto, IVA, tracking, flag, agente, note);
        se sono passate righe_bottiglie / righe_gadget, ricostruisce le righe ripristinando
        il magazzino e riscalando le nuove (solo se l'ordine è CONFERMATO).
    - destroy: elimina l'ordine; se CONFERMATO ripristina il magazzino.
    - POST /api/ordini/{id}/annulla/: ANNULLA l'ordine e ripristina magazzino.
    - POST /api/ordini/{id}/ripristina/: riporta CONFERMATO un ordine ANNULLATO (riscalando).
    """
    queryset = Ordine.objects.select_related('cliente', 'agente').prefetch_related(
        'righe_bottiglie__tipologia_vino__silos__famiglia',
        'righe_gadget__tipo_gadget',
    ).all()
    serializer_class = OrdineSerializer
    filterset_fields = ['stato', 'cliente', 'agente', 'pacco_spedito', 'pacco_arrivato', 'fattura_pagata']
    # Come tutti gli altri ViewSet dell'app: il frontend carica sempre l'elenco
    # completo (ricerca/filtri lato client), la paginazione di default di DRF
    # (50 per pagina) troncherebbe silenziosamente gli ordini più vecchi.
    pagination_class = None

    # ---- Create -----------------------------------------------------------

    def create(self, request, *args, **kwargs):
        ser = OrdineCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data

        # Verifica cliente / agente
        try:
            cliente = Cliente.objects.get(id=d['cliente_id'])
        except Cliente.DoesNotExist:
            return Response({'error': 'Cliente non trovato'}, status=404)

        agente = None
        if d.get('agente_id'):
            try:
                agente = Agente.objects.get(id=d['agente_id'])
            except Agente.DoesNotExist:
                return Response({'error': 'Agente non trovato'}, status=404)

        # Verifica disponibilità magazzino (pre-check per feedback rapido all'utente)
        errori = _verifica_disponibilita_ordine(d['righe_bottiglie'], d.get('righe_gadget') or [])
        if errori:
            return Response({'errors': errori}, status=400)

        with transaction.atomic():
            ordine_kwargs = dict(
                cliente=cliente,
                agente=agente,
                sconto_percentuale=d.get('sconto_percentuale') or Decimal('0'),
                aliquota_iva=d.get('aliquota_iva') or Decimal('22'),
                tracking_number=d.get('tracking_number') or '',
                pacco_spedito=d.get('pacco_spedito') or False,
                pacco_arrivato=d.get('pacco_arrivato') or False,
                fattura_pagata=d.get('fattura_pagata') or False,
                stato=Ordine.Stato.CONFERMATO,
                note=d.get('note') or '',
            )
            if d.get('data'):
                ordine_kwargs['data'] = d['data']
            for campo in [
                'tramite', 'rating', 'mercato',
                'provincia_testo', 'citta_testo', 'cap', 'via', 'civico',
                'piva', 'codice_univoco', 'pec', 'telefono_fatturazione', 'email',
                'sped_provincia_testo', 'sped_citta_testo', 'sped_cap', 'sped_via', 'sped_civico',
                'sped_referente', 'sped_telefono', 'chiusura_settimanale',
                'metodo_pagamento', 'numero_fattura', 'data_fattura',
                'data_pagamento', 'provvigione_pagata', 'data_pagamento_provvigione',
                'saldo_con_assegno', 'assegno_in_possesso', 'assegno_data', 'assegno_importo',
                'assegno_versato', 'assegno_data_versamento',
                'assegno_accreditato', 'assegno_data_accredito',
                'cassa_legno_1_5l',
            ]:
                if campo in d:
                    ordine_kwargs[campo] = d[campo]
            for campo_id in ['provincia_id', 'citta_id', 'sped_provincia_id', 'sped_citta_id']:
                if d.get(campo_id):
                    ordine_kwargs[campo_id] = d[campo_id]

            ordine = Ordine.objects.create(**ordine_kwargs)

            for r in d['righe_bottiglie']:
                RigaOrdineBottiglia.objects.create(
                    ordine=ordine,
                    tipologia_vino_id=r['tipologia_vino_id'],
                    ha_etichetta=r['ha_etichetta'],
                    ha_capsula=r['ha_capsula'],
                    omaggio=r.get('omaggio', False),
                    quantita=r['quantita'],
                    prezzo_unitario=r['prezzo_unitario'],
                )

            for r in (d.get('righe_gadget') or []):
                RigaOrdineGadget.objects.create(
                    ordine=ordine,
                    tipo_gadget_id=r['tipo_gadget_id'],
                    quantita=r['quantita'],
                )

            try:
                _applica_scarico_ordine(ordine)
            except ValueError as e:
                from rest_framework.exceptions import ValidationError
                raise ValidationError({'errors': [str(e), 'Disponibilità magazzino esaurita durante la creazione. Riprova.']})

        ordine.refresh_from_db()
        return Response(OrdineSerializer(ordine).data, status=201)

    # ---- Update -----------------------------------------------------------

    def update(self, request, *args, **kwargs):
        # PUT non supportato: usare PATCH (partial_update)
        return self.partial_update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        """
        Aggiorna l'ordine.

        - Campi semplici (sconto, IVA, tracking, flag, agente, note): sempre modificabili.
        - 'cliente_id': modificabile (ricollega).
        - Se vengono passate 'righe_bottiglie' o 'righe_gadget' e l'ordine è CONFERMATO,
          ricostruisce le righe ripristinando il magazzino e riscalando le nuove.
          Se è ANNULLATO, modifica solo le righe in tabella (senza toccare il magazzino).
        """
        ordine = self.get_object()
        data = request.data
        ricostruisci_righe = 'righe_bottiglie' in data or 'righe_gadget' in data
        # Stato PRIMA delle modifiche: serve per ripristinare correttamente gli
        # scambi cartone (Canada/USA, Cassa Legno) se l'indirizzo di spedizione
        # o la scelta cassa legno cambiano nella stessa richiesta — altrimenti,
        # una volta applicati i "campi semplici" più sotto, l'oggetto ordine
        # rifletterebbe già i nuovi valori anche durante il ripristino.
        stato_precedente_cartoni = {
            'sped_provincia_testo': ordine.sped_provincia_testo,
            'sped_citta_testo': ordine.sped_citta_testo,
            'cassa_legno_1_5l': ordine.cassa_legno_1_5l,
        }

        with transaction.atomic():
            # ---- Campi semplici ---------------------------------------
            if 'cliente_id' in data and data['cliente_id'] is not None:
                try:
                    ordine.cliente = Cliente.objects.get(id=data['cliente_id'])
                except Cliente.DoesNotExist:
                    return Response({'error': 'Cliente non trovato'}, status=404)

            if 'agente_id' in data:
                if data['agente_id'] in (None, ''):
                    ordine.agente = None
                else:
                    try:
                        ordine.agente = Agente.objects.get(id=data['agente_id'])
                    except Agente.DoesNotExist:
                        return Response({'error': 'Agente non trovato'}, status=404)

            for campo in ['sconto_percentuale', 'aliquota_iva', 'tracking_number',
                          'pacco_spedito', 'pacco_arrivato', 'fattura_pagata', 'note',
                          'data', 'tramite', 'rating', 'mercato',
                          'provincia_testo', 'citta_testo', 'cap', 'via', 'civico',
                          'piva', 'codice_univoco', 'pec', 'telefono_fatturazione', 'email',
                          'sped_provincia_testo', 'sped_citta_testo', 'sped_cap', 'sped_via', 'sped_civico',
                          'sped_referente', 'sped_telefono', 'chiusura_settimanale',
                          'metodo_pagamento', 'numero_fattura', 'data_fattura',
                          'data_pagamento', 'provvigione_pagata', 'data_pagamento_provvigione',
                          'saldo_con_assegno', 'assegno_in_possesso', 'assegno_data', 'assegno_importo',
                          'assegno_versato', 'assegno_data_versamento',
                          'assegno_accreditato', 'assegno_data_accredito',
                          'cassa_legno_1_5l']:
                if campo in data:
                    setattr(ordine, campo, data[campo])

            for campo_id, campo_attr in [
                ('provincia_id', 'provincia'), ('citta_id', 'citta'),
                ('sped_provincia_id', 'sped_provincia'), ('sped_citta_id', 'sped_citta'),
            ]:
                if campo_id in data:
                    setattr(ordine, f'{campo_attr}_id', data[campo_id] or None)

            # ---- Ricostruzione righe ----------------------------------
            if ricostruisci_righe:
                nuove_bott = data.get(
                    'righe_bottiglie',
                    list(ordine.righe_bottiglie.values(
                        'tipologia_vino_id', 'ha_etichetta', 'ha_capsula', 'omaggio',
                        'quantita', 'prezzo_unitario',
                    ))
                )
                nuove_gad = data.get(
                    'righe_gadget',
                    list(ordine.righe_gadget.values('tipo_gadget_id', 'quantita'))
                )

                # Normalizza tipi
                nuove_bott_norm = []
                for r in nuove_bott:
                    nuove_bott_norm.append({
                        'tipologia_vino_id': int(r.get('tipologia_vino_id') or r.get('tipologia_vino')),
                        'ha_etichetta': bool(r.get('ha_etichetta', True)),
                        'ha_capsula': bool(r.get('ha_capsula', True)),
                        'omaggio': bool(r.get('omaggio', False)),
                        'quantita': int(r['quantita']),
                        'prezzo_unitario': Decimal(str(r['prezzo_unitario'])),
                    })
                nuove_gad_norm = []
                for r in nuove_gad:
                    nuove_gad_norm.append({
                        'tipo_gadget_id': int(r.get('tipo_gadget_id') or r.get('tipo_gadget')),
                        'quantita': int(r['quantita']),
                    })

                if not nuove_bott_norm:
                    return Response(
                        {'error': "L'ordine deve contenere almeno una bottiglia."},
                        status=400,
                    )

                if ordine.stato == Ordine.Stato.CONFERMATO:
                    # Calcola DELTA per evitare di toccare temporaneamente il magazzino:
                    # disponibilità_effettiva = giacenza_attuale + scarico_originale - nuovo_scarico
                    # Per semplicità: ripristina vecchio, verifica e scala nuovo.
                    # Per evitare race, facciamo tutto in transazione.
                    _applica_ripristino_ordine(ordine, stato_precedente_cartoni)

                    # Elimina righe vecchie
                    ordine.righe_bottiglie.all().delete()
                    ordine.righe_gadget.all().delete()

                    # Verifica disponibilità per le nuove
                    errori = _verifica_disponibilita_ordine(nuove_bott_norm, nuove_gad_norm)
                    if errori:
                        # Rollback automatico via transaction
                        from rest_framework.exceptions import ValidationError
                        raise ValidationError({'errors': errori})

                    # Crea nuove righe e scala
                    for r in nuove_bott_norm:
                        RigaOrdineBottiglia.objects.create(
                            ordine=ordine,
                            tipologia_vino_id=r['tipologia_vino_id'],
                            ha_etichetta=r['ha_etichetta'],
                            ha_capsula=r['ha_capsula'],
                            omaggio=r.get('omaggio', False),
                            quantita=r['quantita'],
                            prezzo_unitario=r['prezzo_unitario'],
                        )
                    for r in nuove_gad_norm:
                        RigaOrdineGadget.objects.create(
                            ordine=ordine,
                            tipo_gadget_id=r['tipo_gadget_id'],
                            quantita=r['quantita'],
                        )
                    try:
                        _applica_scarico_ordine(ordine)
                    except ValueError as e:
                        from rest_framework.exceptions import ValidationError
                        raise ValidationError({'errors': [str(e)]})
                else:
                    # ANNULLATO: aggiorna solo i dati senza toccare il magazzino
                    ordine.righe_bottiglie.all().delete()
                    ordine.righe_gadget.all().delete()
                    for r in nuove_bott_norm:
                        RigaOrdineBottiglia.objects.create(
                            ordine=ordine,
                            tipologia_vino_id=r['tipologia_vino_id'],
                            ha_etichetta=r['ha_etichetta'],
                            ha_capsula=r['ha_capsula'],
                            omaggio=r.get('omaggio', False),
                            quantita=r['quantita'],
                            prezzo_unitario=r['prezzo_unitario'],
                        )
                    for r in nuove_gad_norm:
                        RigaOrdineGadget.objects.create(
                            ordine=ordine,
                            tipo_gadget_id=r['tipo_gadget_id'],
                            quantita=r['quantita'],
                        )

            ordine.save()

        ordine.refresh_from_db()
        return Response(OrdineSerializer(ordine).data)

    # ---- Destroy ---------------------------------------------------------

    def destroy(self, request, *args, **kwargs):
        """
        Eliminazione fisica dell'ordine. Se è CONFERMATO ripristina il magazzino.
        """
        ordine = self.get_object()
        with transaction.atomic():
            if ordine.stato == Ordine.Stato.CONFERMATO:
                _applica_ripristino_ordine(ordine)
            ordine.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    # ---- Annulla / Ripristina --------------------------------------------

    @action(detail=True, methods=['post'])
    def annulla(self, request, pk=None):
        """Annulla l'ordine: stato → ANNULLATO e ripristina il magazzino."""
        ordine = self.get_object()
        if ordine.stato == Ordine.Stato.ANNULLATO:
            return Response({'error': 'Ordine già annullato'}, status=400)

        with transaction.atomic():
            _applica_ripristino_ordine(ordine)
            ordine.stato = Ordine.Stato.ANNULLATO
            ordine.data_annullamento = timezone.now()
            ordine.save(update_fields=['stato', 'data_annullamento'])

        ordine.refresh_from_db()
        return Response(OrdineSerializer(ordine).data)

    @action(detail=True, methods=['get'])
    def pdf(self, request, pk=None):
        """Genera al volo il PDF ordine con i dati correnti."""
        ordine = self.get_object()
        buffer = genera_pdf_ordine(ordine)
        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="ordine_{ordine.numero}.pdf"'
        return response

    @action(detail=True, methods=['get'])
    def pdf_ddt(self, request, pk=None):
        """Genera al volo il PDF Documento di Trasporto con i dati correnti."""
        ordine = self.get_object()
        buffer = genera_pdf_ddt(ordine)
        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="ddt_ordine_{ordine.numero}.pdf"'
        return response

    @action(detail=True, methods=['post'])
    def ripristina(self, request, pk=None):
        """Riporta un ordine ANNULLATO a CONFERMATO, riscalando il magazzino."""
        ordine = self.get_object()
        if ordine.stato == Ordine.Stato.CONFERMATO:
            return Response({'error': 'Ordine già confermato'}, status=400)

        # Verifica disponibilità con le righe attuali
        righe_bott = list(ordine.righe_bottiglie.values(
            'tipologia_vino_id', 'ha_etichetta', 'ha_capsula', 'quantita'
        ))
        righe_bott_for_check = [
            {
                'tipologia_vino_id': r['tipologia_vino_id'],
                'ha_etichetta': r['ha_etichetta'],
                'ha_capsula': r['ha_capsula'],
                'quantita': r['quantita'],
            } for r in righe_bott
        ]
        righe_gad = list(ordine.righe_gadget.values('tipo_gadget_id', 'quantita'))
        errori = _verifica_disponibilita_ordine(righe_bott_for_check, righe_gad)
        if errori:
            return Response({'errors': errori}, status=400)

        with transaction.atomic():
            try:
                _applica_scarico_ordine(ordine)
            except ValueError as e:
                from rest_framework.exceptions import ValidationError
                raise ValidationError({'errors': [str(e), 'Disponibilità magazzino esaurita. Verifica le scorte prima di ripristinare.']})
            ordine.stato = Ordine.Stato.CONFERMATO
            ordine.data_annullamento = None
            ordine.save(update_fields=['stato', 'data_annullamento'])

        ordine.refresh_from_db()
        return Response(OrdineSerializer(ordine).data)

