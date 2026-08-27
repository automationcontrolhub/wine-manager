"""
Generazione del PDF "Documento di Trasporto" (DDT), ricalcolato al volo dai
dati correnti dell'ordine ogni volta che viene richiesto. Compilabile come
il PDF ordine: i valori sono campi modulo AcroForm modificabili dopo il
download (Acrobat Reader o altro lettore con supporto moduli).

I dati del cedente (Neri Società Agricola) sono fissi. Numero/data
documento, mezzo di trasporto, cessionario e tutta la parte firme/vettore
restano vuoti: si compilano a mano dopo la stampa. Quantità e vini sono
presi dalle righe dell'ordine; colli e peso sono calcolati automaticamente
ma restano modificabili.
"""
import math
from decimal import Decimal, ROUND_CEILING
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Spacer, Paragraph
from reportlab.lib.styles import getSampleStyleSheet

from .pdf_ordine import V, _field_seq
from .models import nome_citta_con_frazione

NERO = colors.HexColor('#000000')
GRIGIO = colors.HexColor('#D9D9D9')
BORDO = colors.black

CEDENTE = {
    'nome': "NERI SOCIETA' AGRICOLA A RL",
    'indirizzo': "C.DA ARRIGO S.N.",
    'cap_citta': "95015 - LINGUAGLOSSA (CT)",
    'piva': "CODICE FISCALE E PARTITA IVA: 05405790873",
    'codice_univoco': "CODICE UNIVOCO BA6ET11",
}

BOTTIGLIE_PER_COLLO = 6
KG_PER_BOTTIGLIA = Decimal('50') / Decimal('33')  # 1,51 kg periodico


def _colli(totale_bottiglie):
    if not totale_bottiglie:
        return 0
    return math.ceil(totale_bottiglie / BOTTIGLIE_PER_COLLO)


def _peso_kg(totale_bottiglie):
    if not totale_bottiglie:
        return 0
    peso = Decimal(totale_bottiglie) * KG_PER_BOTTIGLIA
    return int(peso.to_integral_value(rounding=ROUND_CEILING))


def _righe_trasporto(ordine):
    """Una riga per ogni riga ordine (non aggregate): la merce omaggio resta
    su una riga separata con 'SCONTO MERCE' in descrizione, come da modello."""
    righe = []
    for r in ordine.righe_bottiglie.select_related('tipologia_vino__silos').all():
        nome = f"NERI {r.tipologia_vino.silos.nome.upper()}"
        if r.omaggio:
            nome += " SCONTO MERCE"
        righe.append({'quantita': r.quantita, 'descrizione': nome})
    return righe


def _indirizzo_destinazione(ordine):
    righe = [str(ordine.cliente)]
    via = ' '.join(p for p in [ordine.sped_via, ordine.sped_civico] if p)
    if via:
        righe.append(via)
    citta = nome_citta_con_frazione(ordine.sped_citta, ordine.sped_citta_testo)
    cap_citta = ' '.join(p for p in [ordine.sped_cap, citta] if p)
    if cap_citta:
        righe.append(cap_citta)
    provincia = (ordine.sped_provincia.sigla or ordine.sped_provincia.nome) if ordine.sped_provincia else ordine.sped_provincia_testo
    if provincia:
        righe.append(provincia)
    if ordine.sped_telefono:
        righe.append(f"TEL: {ordine.sped_telefono}")
    return '\n'.join(righe)


def _header_nero(testo, col_widths):
    t = Table([[testo]], colWidths=[sum(col_widths)])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), NERO),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.white),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
    ]))
    return t


def genera_pdf_ddt(ordine):
    _field_seq[0] = 0
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=15 * mm, rightMargin=15 * mm, topMargin=12 * mm, bottomMargin=12 * mm,
        title=f"DDT Ordine #{ordine.numero}",
    )
    styles = getSampleStyleSheet()
    story = []
    full_w = 180 * mm

    # ── Intestazione fissa (cedente) ────────────────────────────────
    intest_html = (
        f"<b><font size=13>{CEDENTE['nome']}</font></b><br/>"
        f"{CEDENTE['indirizzo']}<br/>{CEDENTE['cap_citta']}<br/>"
        f"{CEDENTE['piva']}<br/>{CEDENTE['codice_univoco']}"
    )
    story.append(Paragraph(intest_html, styles['Normal']))
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph("<b><font size=13>DOCUMENTO DI TRASPORTO</font></b>", styles['Normal']))
    story.append(Spacer(1, 3 * mm))

    # ── N. / Data / a mezzo (vuoti, si compilano a mano) ────────────
    ndoc_tab = Table([
        ['N.', V(''), 'DATA', V('')],
    ], colWidths=[15 * mm, 60 * mm, 20 * mm, 85 * mm])
    ndoc_tab.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(ndoc_tab)

    mezzo_tab = Table([
        ['a mezzo:', 'vettore', V(''), 'cedente', V(''), 'cessionario', V('')],
    ], colWidths=[20 * mm, 22 * mm, 12 * mm, 22 * mm, 12 * mm, 30 * mm, 12 * mm])
    mezzo_tab.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (2, 0), (2, 0), 'CENTER'),
        ('ALIGN', (4, 0), (4, 0), 'CENTER'),
        ('ALIGN', (6, 0), (6, 0), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 3),
    ]))
    story.append(mezzo_tab)
    story.append(Spacer(1, 6 * mm))

    # ── Luogo di destinazione / Cessionario ──────────────────────────
    dest_w = 90 * mm
    dest_tab = Table([
        ['LUOGO DI DESTINAZIONE:', 'CESSIONARIO:'],
        [V(_indirizzo_destinazione(ordine), height=30 * mm, multiline=True),
         V('', height=30 * mm, multiline=True)],
    ], colWidths=[dest_w, dest_w], rowHeights=[7 * mm, 30 * mm])
    dest_tab.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(dest_tab)
    story.append(Spacer(1, 6 * mm))

    # ── Causale del trasporto ────────────────────────────────────────
    causale_tab = Table([
        ['CAUSALE DEL TRASPORTO:'],
        [V('VENDITA')],
    ], colWidths=[full_w])
    causale_tab.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(causale_tab)
    story.append(Spacer(1, 6 * mm))

    # ── Tabella prodotti (una riga per riga ordine) ──────────────────
    righe = _righe_trasporto(ordine)
    prod_col_widths = [22 * mm, 143 * mm, 15 * mm]
    prod_data = [["QUANTITA'", 'DESCRIZIONE DEI BENI (natura e qualità)', 'CODICE']]
    for i, r in enumerate(righe):
        bg = GRIGIO if i % 2 == 1 else colors.white
        prod_data.append([
            V(f"{r['quantita']} BT", bg=bg, bold=True),
            V(r['descrizione'], bg=bg),
            V('', bg=bg),
        ])
    # righe vuote extra per eventuali aggiunte a mano
    for _ in range(3):
        prod_data.append([V(''), V(''), V('')])

    prod_table = Table(prod_data, colWidths=prod_col_widths, repeatRows=1)
    prod_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NERO),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('ALIGN', (2, 0), (2, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    story.append(prod_table)
    story.append(Spacer(1, 6 * mm))

    # ── Aspetto esteriore dei beni: N. colli / Peso kg ───────────────
    totale_bottiglie = sum(r['quantita'] for r in righe)
    aspetto_tab = Table([
        ['ASPETTO ESTERIORE DEI BENI', 'N. COLLI', 'PESO KG.'],
        ['', V(_colli(totale_bottiglie), align='center', bold=True),
         V(_peso_kg(totale_bottiglie), align='center', bold=True)],
    ], colWidths=[100 * mm, 40 * mm, 40 * mm])
    aspetto_tab.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NERO),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(aspetto_tab)
    story.append(Spacer(1, 6 * mm))

    # ── Vettore / ritiro / firme (vuoti, si compilano a mano) ────────
    vett_tab = Table([
        ['VETTORE: ditta, domicilio o residenza', 'Ora e data del ritiro', 'Firme'],
        [V('', height=14 * mm, multiline=True), V('', height=14 * mm, multiline=True),
         V('', height=14 * mm, multiline=True)],
        ['cedente', '', 'firma del conducente'],
        ['cessionario', '', 'firma del cessionario'],
        ['ANNOTAZIONI - VARIAZIONI', V('', height=14 * mm, multiline=True), ''],
    ], colWidths=[80 * mm, 50 * mm, 50 * mm])
    vett_tab.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NERO),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTNAME', (0, 2), (0, 4), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 7.5),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDO),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 3),
    ]))
    story.append(vett_tab)

    doc.build(story)
    buffer.seek(0)
    return buffer
