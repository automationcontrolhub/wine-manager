"""
Generazione del PDF ordine (modello cliente/fornitore), ricalcolato al volo
dai dati correnti dell'ordine ogni volta che viene richiesto.

Il PDF è COMPILABILE: ogni valore (non le etichette/intestazioni) è un campo
modulo AcroForm, modificabile dopo il download in Acrobat Reader o in
un'anteprima PDF che supporta i moduli (non tutti i visualizzatori li
mostrano come editabili: Acrobat Reader è la scelta più affidabile).

Nota sul calcolo: questo documento ha una catena di calcolo propria (con
"contributo spedizione" incluso nell'imponibile prima di sconto e IVA), che
NON coincide con le proprietà `imponibile_lordo/netto/totale` usate altrove
nell'app (quelle non prevedono il contributo spedizione).
"""
from collections import OrderedDict
from decimal import Decimal
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Spacer, Paragraph, Flowable
from reportlab.lib.styles import getSampleStyleSheet

from .models import nome_citta_con_frazione

VERDE = colors.HexColor('#92D050')
VERDE_SCURO = colors.HexColor('#548235')
GRIGIO = colors.HexColor('#D9D9D9')
GRIGIO_SCURO = colors.HexColor('#404040')
BORDO = colors.black

CONTRIBUTO_SPEDIZIONE_SOGLIA = Decimal('230')
CONTRIBUTO_SPEDIZIONE_IMPORTO = Decimal('15.00')

GIORNI_LABEL = {
    'LUN': 'Lunedì', 'MAR': 'Martedì', 'MER': 'Mercoledì', 'GIO': 'Giovedì',
    'VEN': 'Venerdì', 'SAB': 'Sabato', 'DOM': 'Domenica',
}


def _pct(v):
    v = v if isinstance(v, Decimal) else Decimal(str(v or 0))
    s = format(v.normalize(), 'f')
    if '.' in s:
        s = s.rstrip('0').rstrip('.')
    return f"{s.replace('.', ',')}%"


def _num(v):
    """Formato italiano (1.234,56) senza simbolo di valuta: il simbolo '€'
    non è supportato dal motore di rendering dei campi modulo (AcroForm) di
    reportlab, quindi i valori nei campi compilabili restano senza simbolo
    — le intestazioni di colonna/riga indicano già che si tratta di euro."""
    v = v if isinstance(v, Decimal) else Decimal(str(v or 0))
    return f"{v:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')


def _eur(v):
    return f"{_num(v)} €"


def _indirizzo_campi(ordine, prefix):
    def g(name):
        return getattr(ordine, f'{prefix}_{name}' if prefix else name)

    provincia = g('provincia')
    citta = g('citta')
    return {
        'PROVINCIA': (provincia.sigla or provincia.nome) if provincia else g('provincia_testo'),
        "CITTA'": nome_citta_con_frazione(citta, g('citta_testo')),
        'CAP': g('cap'),
        'VIA': g('via'),
        'NUMERO CIVICO': g('civico'),
    }


def _righe_vino(ordine):
    """Aggrega le righe bottiglie per vino: una riga PDF per vino, con
    quantità pagate e omaggio sommate separatamente (stessa tipologia può
    avere una riga pagata + una omaggio nell'ordine)."""
    gruppi = OrderedDict()
    for r in ordine.righe_bottiglie.select_related('tipologia_vino__silos').all():
        key = r.tipologia_vino_id
        g = gruppi.setdefault(key, {
            'nome': r.tipologia_vino.silos.nome.upper(),
            'prezzo': Decimal('0'),
            'bott': 0,
            'omaggio': 0,
        })
        if r.omaggio:
            g['omaggio'] += r.quantita
        else:
            g['bott'] += r.quantita
            g['prezzo'] = r.prezzo_unitario

    righe = []
    for g in gruppi.values():
        totale_bott = g['bott'] + g['omaggio']
        importo = (Decimal(g['bott']) * g['prezzo']).quantize(Decimal('0.01'))
        righe.append({**g, 'totale_bott': totale_bott, 'importo': importo})
    return righe


def _calcolo_totali(ordine, righe_vino):
    imponibile_vino = sum((r['importo'] for r in righe_vino), Decimal('0.00'))
    # Contributo spedizione dovuto sotto soglia; oltre i 230€ la spedizione è inclusa.
    contributo_si = imponibile_vino <= CONTRIBUTO_SPEDIZIONE_SOGLIA
    contributo_importo = CONTRIBUTO_SPEDIZIONE_IMPORTO if contributo_si else Decimal('0.00')

    totale_valore_ordine = imponibile_vino + contributo_importo
    sconto_importo = (totale_valore_ordine * ordine.sconto_percentuale / Decimal('100')).quantize(Decimal('0.01'))
    valore_finale_ordine = totale_valore_ordine - sconto_importo

    iva_importo = (valore_finale_ordine * ordine.aliquota_iva / Decimal('100')).quantize(Decimal('0.01'))
    totale_pagamento = valore_finale_ordine + iva_importo

    return {
        'imponibile_vino': imponibile_vino,
        'contributo_si': contributo_si,
        'contributo_importo': contributo_importo,
        'totale_valore_ordine': totale_valore_ordine,
        'sconto_importo': sconto_importo,
        'valore_finale_ordine': valore_finale_ordine,
        'iva_importo': iva_importo,
        'totale_pagamento': totale_pagamento,
    }


# ─── Campo modulo (AcroForm) compilabile, usato al posto del testo statico ──

_field_seq = [0]


class CampoModificabile(Flowable):
    """Sostituisce una cella di testo statico con un campo modulo AcroForm:
    il valore resta visibile e preselezionato, ma è modificabile dopo il
    download del PDF (in Acrobat Reader o altro lettore con supporto moduli)."""

    def __init__(self, value, height=5.2 * mm, bold=False, font_size=8.5,
                 bg=colors.white, text_color=colors.black, align='left',
                 multiline=False):
        super().__init__()
        self.value = '' if value in (None, '') else str(value)
        self.height = height
        self.bold = bold
        self.font_size = font_size
        self.bg = bg
        self.text_color = text_color
        self.align = align
        self.multiline = multiline
        self.width = 0

    def wrap(self, availWidth, availHeight):
        self.width = availWidth
        return (availWidth, self.height)

    def draw(self):
        _field_seq[0] += 1
        self.canv.acroForm.textfield(
            name=f'campo_{_field_seq[0]}',
            value=self.value,
            x=0.5, y=0.3,
            width=max(self.width - 1, 1),
            height=max(self.height - 0.6, 1),
            fontName='Helvetica-Bold' if self.bold else 'Helvetica',
            fontSize=self.font_size,
            fillColor=self.bg,
            borderColor=None,
            borderWidth=0,
            textColor=self.text_color,
            forceBorder=False,
            maxlen=500 if self.multiline else 250,
            relative=True,
            fieldFlags='multiline' if self.multiline else '',
        )


def V(value, **kwargs):
    return CampoModificabile(value, **kwargs)


def _tabella_label_valore(righe, col_widths):
    """Tabella a 2 colonne (etichetta verde statica | valore compilabile)."""
    data = [[k, V(v)] for k, v in righe]
    t = Table(data, colWidths=col_widths)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), VERDE),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    return t


def _header_sezione(testo, col_widths):
    t = Table([[testo]], colWidths=[sum(col_widths)])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), VERDE),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9.5),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    return t


def genera_pdf_ordine(ordine):
    _field_seq[0] = 0
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=15 * mm, rightMargin=15 * mm, topMargin=12 * mm, bottomMargin=12 * mm,
        title=f"Ordine #{ordine.numero}",
    )
    styles = getSampleStyleSheet()

    story = []
    col_widths = [65 * mm, 115 * mm]

    # ── Intestazione: Numero ordine, Data, Agente ──────────────────────
    intest = Table([
        ['NUMERO ORDINE', V(ordine.numero, bg=colors.white)],
        ['DATA', V(ordine.data.strftime('%d/%m/%Y') if ordine.data else '', bg=colors.white)],
        ['AGENTE', V(ordine.agente.venditore if ordine.agente else '', bg=colors.white)],
    ], colWidths=col_widths)
    intest.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), GRIGIO_SCURO),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.white),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(intest)
    story.append(Spacer(1, 6 * mm))

    # ── DATI CLIENTE ─────────────────────────────────────────────────
    story.append(_header_sezione('DATI CLIENTE', col_widths))
    story.append(_header_sezione('FATTURAZIONE', col_widths))

    fatt = _indirizzo_campi(ordine, '')
    righe_fatt = [
        ('RAGIONE SOCIALE', str(ordine.cliente)),
        ('PROVINCIA', fatt['PROVINCIA']),
        ("CITTA'", fatt["CITTA'"]),
        ('CAP', fatt['CAP']),
        ('VIA', fatt['VIA']),
        ('NUMERO CIVICO', fatt['NUMERO CIVICO']),
        ('P.IVA', ordine.piva),
        ('CODICE UNIVOCO', ordine.codice_univoco),
        ('PEC', ordine.pec),
        ('NUMERO TELEFONO FATTURAZIONE', ordine.telefono_fatturazione),
        ('EMAIL', ordine.email),
    ]
    story.append(_tabella_label_valore(righe_fatt, col_widths))

    story.append(_header_sezione('CONSEGNA MERCE', col_widths))
    sped = _indirizzo_campi(ordine, 'sped')
    giorni = ', '.join(GIORNI_LABEL.get(g, g) for g in (ordine.chiusura_settimanale or []))
    righe_sped = [
        ('PROVINCIA', sped['PROVINCIA']),
        ("CITTA'", sped["CITTA'"]),
        ('CAP', sped['CAP']),
        ('VIA', sped['VIA']),
        ('NUMERO CIVICO', sped['NUMERO CIVICO']),
        ('NOME REFERENTE ORDINE', ordine.sped_referente),
        ('NUMERO DI TELEFONO', ordine.sped_telefono),
        ('GIORNO DI CHIUSURA SETTIMANALE', giorni),
    ]
    story.append(_tabella_label_valore(righe_sped, col_widths))
    story.append(Spacer(1, 8 * mm))

    # ── Tabella prodotti ─────────────────────────────────────────────
    righe_vino = _righe_vino(ordine)
    tot = _calcolo_totali(ordine, righe_vino)

    prod_col_widths = [48 * mm, 28 * mm, 18 * mm, 26 * mm, 26 * mm, 34 * mm]
    prod_data = [['ETICHETTA', 'PREZZO U. IVA E.', 'BOTT.', 'BOTT. OMAGGIO', 'BOTT. TOTALE', 'IMPORTO IVA E.']]
    for i, r in enumerate(righe_vino):
        bg = GRIGIO if i % 2 == 1 else colors.white
        prod_data.append([
            V(r['nome'], bg=bg, bold=True),
            V(_num(r['prezzo']), bg=bg),
            V(r['bott'] if r['bott'] else '', bg=bg),
            V(r['omaggio'] if r['omaggio'] else '', bg=bg),
            V(r['totale_bott'], bg=bg),
            V(_num(r['importo']) if r['importo'] else '---', bg=bg),
        ])
    tot_bott = sum(r['bott'] for r in righe_vino)
    tot_omaggio = sum(r['omaggio'] for r in righe_vino)
    tot_bott_totale = sum(r['totale_bott'] for r in righe_vino)
    prod_data.append([
        'TOTALE', '',
        V(tot_bott, bg=VERDE, bold=True), V(tot_omaggio, bg=VERDE, bold=True),
        V(tot_bott_totale, bg=VERDE, bold=True), V(_num(tot['imponibile_vino']), bg=VERDE, bold=True),
    ])

    prod_table = Table(prod_data, colWidths=prod_col_widths, repeatRows=1)
    prod_style = [
        ('BACKGROUND', (0, 0), (-1, 0), VERDE),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BACKGROUND', (0, -1), (-1, -1), VERDE),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]
    prod_table.setStyle(TableStyle(prod_style))
    story.append(prod_table)

    # ── Riepilogo economico ordine (righe in bianco, non verdi) ──────
    riepilogo_data = [
        ['CONTRIBUTO SPEDIZIONE',
         V('SI' if tot['contributo_si'] else 'NO', bold=True, align='center'), '',
         V(_num(tot['contributo_importo']) if tot['contributo_si'] else '---')],
        ['TOTALE VALORE ORDINE', '', '', V(_num(tot['totale_valore_ordine']), bold=True)],
        ['METODI DI PAGAMENTO', V(ordine.get_metodo_pagamento_display() or '---', align='center'), '', ''],
        ['SCONTO', V(_pct(ordine.sconto_percentuale), align='center'), 'SU TOTALE VALORE ORDINE',
         V(f"-{_num(tot['sconto_importo'])}")],
        ['VALORE FINALE ORDINE', '', '',
         V(_num(tot['valore_finale_ordine']), bold=True, bg=VERDE_SCURO, text_color=colors.white)],
    ]
    riepilogo_widths = [55 * mm, 30 * mm, 45 * mm, 50 * mm]
    riepilogo = Table(riepilogo_data, colWidths=riepilogo_widths)
    riepilogo.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -2), colors.white),
        ('BACKGROUND', (0, -1), (-1, -1), VERDE_SCURO),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.white),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (3, 0), (3, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('SPAN', (1, 1), (2, 1)),
        ('SPAN', (1, 2), (2, 2)),
        ('SPAN', (1, 4), (2, 4)),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(riepilogo)
    story.append(Spacer(1, 3 * mm))

    condizioni = Paragraph(
        "<b>RIEPILOGO CONDIZIONI:</b> I prezzi si intendono IVA esclusa "
        "e sono comprensivi del trasporto",
        styles['Normal'],
    )
    story.append(condizioni)
    story.append(Spacer(1, 8 * mm))

    # ── Riepilogo ordine finale (imponibile / iva / totale / pagamento) ─
    fin_data = [
        ['RIEPILOGO ORDINE', 'IMPONIBILE', f"IVA: {_pct(ordine.aliquota_iva)}", 'TOTALE', 'PAGAMENTO'],
        ['', V(_num(tot['valore_finale_ordine']), bold=True, align='center'),
         V(_num(tot['iva_importo']), bold=True, align='center'),
         V(_num(tot['totale_pagamento']), bold=True, align='center'),
         V(ordine.get_metodo_pagamento_display() or '---',bold=True, align='center')],
    ]
    fin_widths = [45 * mm, 35 * mm, 35 * mm, 35 * mm, 30 * mm]
    fin_table = Table(fin_data, colWidths=fin_widths)
    fin_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('SPAN', (0, 0), (0, 1)),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(fin_table)

    doc.build(story)
    buffer.seek(0)
    return buffer
