"""
Informes PDF semanales de Calidad · Casa Luker UK · Bodega Dinçer.

- informe_completo(datos, lang): pallets de prueba (principal), revisión de pallets, BPA (F-052),
  temperatura del chiller y conclusiones.
- informe_bpa(datos, lang): solo la autoinspección BPA, pensado para enviar a Dinçer.
- recopilar(lunes): reúne los datos de la semana desde Drive (usa core.fuentes; solo dentro de Streamlit).

Los constructores de PDF no dependen de Streamlit: reciben un diccionario con los datos.
"""
import io
import re
import unicodedata
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle)

from core import bpa

# ---------------------------------------------------------------- estilo
NAVY = colors.HexColor('#0b1f33')
NAVY2 = colors.HexColor('#16314d')
AQUA = colors.HexColor('#1fa89a')
GOLD = colors.HexColor('#c9962e')
VERDE = colors.HexColor('#2f9e5b')
NARANJA = colors.HexColor('#e07b22')
AMARILLO = colors.HexColor('#d9a514')
ROJO = colors.HexColor('#c93b45')
GRIS = colors.HexColor('#6b7c8c')
GRIS_CLARO = colors.HexColor('#eef2f5')
LINEA = colors.HexColor('#d5dde4')
TEXTO = colors.HexColor('#1d2b38')

C_SEV = {'Critico': ROJO, 'Mayor': NARANJA, 'Menor': AMARILLO}
C_EST = {'Vencido': ROJO, 'Abierto': colors.HexColor('#2f6fb3'), 'Cerrado': VERDE}

ANCHO, ALTO = A4
MARGEN = 16 * mm
UTIL = ANCHO - 2 * MARGEN


def _e(s):
    return (str(s if s is not None else '')).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def T(lang, es, en):
    return es if lang == 'es' else en


def _st(nombre, **kw):
    base = dict(fontName='Helvetica', fontSize=9, leading=12.5, textColor=TEXTO)
    base.update(kw)
    return ParagraphStyle(nombre, **base)


S = {
    'h1': _st('h1', fontName='Helvetica-Bold', fontSize=21, leading=25, textColor=NAVY),
    'sub': _st('sub', fontSize=10.5, leading=14, textColor=GRIS),
    'h2': _st('h2', fontName='Helvetica-Bold', fontSize=13.5, leading=17, textColor=NAVY, spaceBefore=4, spaceAfter=2),
    'h3': _st('h3', fontName='Helvetica-Bold', fontSize=10.5, leading=14, textColor=NAVY2, spaceBefore=6, spaceAfter=3),
    'p': _st('p'),
    'pj': _st('pj', fontSize=9.5, leading=13.5),
    'small': _st('small', fontSize=7.8, leading=10, textColor=GRIS),
    'cell': _st('cell', fontSize=8, leading=10.5),
    'cellb': _st('cellb', fontName='Helvetica-Bold', fontSize=8, leading=10.5),
    'cellh': _st('cellh', fontName='Helvetica-Bold', fontSize=7.8, leading=10, textColor=colors.white),
    'kpi_v': _st('kpi_v', fontName='Helvetica-Bold', fontSize=17, leading=20, alignment=TA_CENTER),
    'kpi_l': _st('kpi_l', fontSize=7.4, leading=9.5, textColor=GRIS, alignment=TA_CENTER),
    'bullet': _st('bullet', fontSize=9.5, leading=13.5, leftIndent=10, bulletIndent=0),
    'cap': _st('cap', fontSize=6.8, leading=8.5, textColor=GRIS, alignment=TA_CENTER),
}

_SEV_TXT = {'es': {'Critico': 'Crítica', 'Mayor': 'Mayor', 'Menor': 'Menor'},
            'en': {'Critico': 'Critical', 'Mayor': 'Major', 'Menor': 'Minor'}}
_EST_TXT = {'es': {'Vencido': 'Vencido', 'Abierto': 'Abierto', 'Cerrado': 'Cerrado'},
            'en': {'Vencido': 'Overdue', 'Abierto': 'Open', 'Cerrado': 'Closed'}}
_PROG_EN = (('construccion', 'Building infrastructure'), ('diseno de areas', 'Work area design'),
            ('servicios', 'Utilities (air, water, power, transport, security)'),
            ('residuos', 'Waste (solid, liquid and hazardous)'), ('equipos', 'Equipment and utensils'),
            ('manejo de materiales', 'Materials handling'), ('gestion de servicios', 'Service management'),
            ('medidas para la prevencion', 'Cross-contamination prevention'),
            ('limpieza', 'Cleaning and sanitation'), ('control de plagas', 'Pest control'),
            ('higiene', 'Personal hygiene and staff facilities'), ('trazabilidad', 'Traceability and product recall'),
            ('almacenamiento', 'Storage'), ('food defense', 'Food defense'), ('organico', 'Organic'))
_FRENTE_TXT = {k: v for k, v, _ in bpa.FRENTES}
_FRENTE_TXT['otros'] = ('Otros hallazgos', 'Other findings')
_MESES = {'es': ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'],
          'en': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']}


def _norm(t):
    return unicodedata.normalize('NFKD', str(t or '')).encode('ascii', 'ignore').decode().lower().strip()


def _prog(nombre, lang):
    if lang == 'en':
        n = _norm(nombre)
        return next((en for k, en in _PROG_EN if n.startswith(k)), nombre)
    return nombre


def _fecha(d, lang):
    if d is None or not hasattr(d, 'day') or pd.isna(d):
        return '—'
    return f'{d.day} {_MESES[lang][d.month - 1]} {d.year}'


def _pct(v, lang, dec=1):
    if v is None or pd.isna(v):
        return '—'
    s = f'{v:.{dec}f}%'
    return s.replace('.', ',') if lang == 'es' else s


def _color_pct(v):
    if v is None or pd.isna(v):
        return GRIS
    return VERDE if v >= 99.5 else (AMARILLO if v >= 90 else (NARANJA if v >= 70 else ROJO))


def _titulo_hallazgo(obs, criterio):
    t = re.sub(r'\s+', ' ', (obs or criterio or '')).strip()
    t = re.sub(r'^(se\s+(observa|observan|evidencia|evidencian)|persiste[n]?|continúa|hay|existe[n]?)\s+', '', t, flags=re.I)
    t = re.split(r'[.;:](\s|$)|,\s*(lo que|lo cual|debido|dejando)\b', t, maxsplit=1)[0].strip(' ,')
    if len(t) > 90:
        t = t[:90].rsplit(' ', 1)[0] + '…'
    return t[:1].upper() + t[1:]


# ---------------------------------------------------------------- piezas reutilizables
def _seccion(n, titulo):
    barra = Table([[Paragraph(f'{n}', _st('n', fontName='Helvetica-Bold', fontSize=12, textColor=colors.white,
                                         alignment=TA_CENTER)),
                    Paragraph(_e(titulo), S['h2'])]], colWidths=[9 * mm, UTIL - 9 * mm])
    barra.setStyle(TableStyle([('BACKGROUND', (0, 0), (0, 0), AQUA), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                               ('LEFTPADDING', (1, 0), (1, 0), 8), ('TOPPADDING', (0, 0), (-1, -1), 3),
                               ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                               ('LINEBELOW', (1, 0), (1, 0), 0.8, AQUA)]))
    return [CondPageBreak(60 * mm), Spacer(1, 4 * mm), barra, Spacer(1, 3 * mm)]


def _kpis(tiles, por_fila=4):
    """tiles = [(valor, etiqueta, color)]"""
    celdas = [[Paragraph(f'<font color="{c.hexval().replace("0x", "#")}">{_e(v)}</font>', S['kpi_v']),
               Paragraph(_e(l), S['kpi_l'])] for v, l, c in tiles]
    filas = [celdas[i:i + por_fila] for i in range(0, len(celdas), por_fila)]
    w = UTIL / por_fila
    out = []
    for f in filas:
        f = f + [['', '']] * (por_fila - len(f))
        t = Table([[Table([[a], [b]], colWidths=[w - 4 * mm]) for a, b in f]], colWidths=[w] * por_fila)
        t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), GRIS_CLARO), ('BOX', (0, 0), (-1, -1), 0, colors.white),
                               ('INNERGRID', (0, 0), (-1, -1), 3, colors.white),
                               ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                               ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
        out += [t, Spacer(1, 2 * mm)]
    return out


def _tabla(encabezado, filas, anchos, cebra=True, estilos=()):
    data = [[Paragraph(_e(h), S['cellh']) for h in encabezado]]
    for f in filas:
        data.append([c if not isinstance(c, str) else Paragraph(c, S['cell']) for c in f])
    t = Table(data, colWidths=anchos, repeatRows=1)
    st = [('BACKGROUND', (0, 0), (-1, 0), NAVY2), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
          ('LINEBELOW', (0, 1), (-1, -1), 0.4, LINEA), ('TOPPADDING', (0, 0), (-1, -1), 4),
          ('BOTTOMPADDING', (0, 0), (-1, -1), 4), ('LEFTPADDING', (0, 0), (-1, -1), 5),
          ('RIGHTPADDING', (0, 0), (-1, -1), 5)]
    if cebra:
        for i in range(1, len(data)):
            if i % 2 == 0:
                st.append(('BACKGROUND', (0, i), (-1, i), colors.HexColor('#f6f8fa')))
    t.setStyle(TableStyle(st + list(estilos)))
    return t


def _pill(texto, color):
    return (f'<font backColor="{color.hexval().replace("0x", "#")}" color="#ffffff"><b>&nbsp;{_e(texto)}&nbsp;</b></font>')


def _img(datos, ancho, alto):
    try:
        ir = ImageReader(io.BytesIO(datos))
        iw, ih = ir.getSize()
        esc = min(ancho / iw, alto / ih)
        return Image(io.BytesIO(datos), width=iw * esc, height=ih * esc)
    except Exception:
        return None


def _galeria(fotos, por_fila=4, alto=34 * mm):
    """fotos = [(bytes, pie)]"""
    if not fotos:
        return []
    w = UTIL / por_fila
    celdas = []
    for datos, pie in fotos:
        im = _img(datos, w - 4 * mm, alto) if datos else None
        celdas.append([im or Paragraph('—', S['cap']), Paragraph(_e(pie), S['cap'])])
    filas = []
    for i in range(0, len(celdas), por_fila):
        f = celdas[i:i + por_fila]
        f += [['', '']] * (por_fila - len(f))
        filas.append([c[0] for c in f])
        filas.append([c[1] for c in f])
    t = Table(filas, colWidths=[w] * por_fila)
    t.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                           ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]))
    return [t]


# ---------------------------------------------------------------- plantilla de pagina
class _Doc(BaseDocTemplate):
    def __init__(self, buf, titulo, semana_txt, lang, logo):
        super().__init__(buf, pagesize=A4, leftMargin=MARGEN, rightMargin=MARGEN, topMargin=30 * mm,
                         bottomMargin=18 * mm, title=titulo, author='Casa Luker UK', subject=semana_txt)
        self.titulo, self.semana_txt, self.lang, self.logo = titulo, semana_txt, lang, logo
        self.generado = datetime.now(ZoneInfo('Europe/London'))
        marco = Frame(MARGEN, 18 * mm, UTIL, ALTO - 48 * mm, id='f', leftPadding=0, rightPadding=0,
                      topPadding=0, bottomPadding=0)
        self.addPageTemplates([PageTemplate(id='p', frames=[marco], onPage=self._pagina)])

    def _pagina(self, c, doc):
        c.saveState()
        # banda superior
        c.setFillColor(NAVY)
        c.rect(0, ALTO - 22 * mm, ANCHO, 22 * mm, stroke=0, fill=1)
        c.setFillColor(AQUA)
        c.rect(0, ALTO - 23.2 * mm, ANCHO, 1.2 * mm, stroke=0, fill=1)
        x = MARGEN
        if self.logo:
            try:
                ir = ImageReader(io.BytesIO(self.logo))
                iw, ih = ir.getSize()
                h = 12 * mm
                w = min(45 * mm, iw * h / ih)
                h = w * ih / iw
                c.drawImage(ir, x, ALTO - 11 * mm - h / 2, width=w, height=h, mask='auto')
                x += w + 5 * mm
            except Exception:
                self.logo = None
        if not self.logo:
            c.setFillColor(colors.white)
            c.setFont('Helvetica-Bold', 15)
            c.drawString(x, ALTO - 12.5 * mm, 'CASA LUKER')
            c.setFont('Helvetica', 7.5)
            c.setFillColor(colors.HexColor('#9fd9d2'))
            c.drawString(x, ALTO - 17 * mm, 'UNITED KINGDOM')
        c.setFillColor(colors.white)
        c.setFont('Helvetica-Bold', 9.5)
        c.drawRightString(ANCHO - MARGEN, ALTO - 10.5 * mm, self.titulo)
        c.setFont('Helvetica', 8)
        c.setFillColor(colors.HexColor('#c9d8e4'))
        c.drawRightString(ANCHO - MARGEN, ALTO - 15.5 * mm, f'{self.semana_txt} · {T(self.lang, "Bodega", "Warehouse")} Dinçer Logistics')
        # pie
        c.setStrokeColor(LINEA)
        c.setLineWidth(0.6)
        c.line(MARGEN, 13 * mm, ANCHO - MARGEN, 13 * mm)
        c.setFont('Helvetica', 7)
        c.setFillColor(GRIS)
        c.drawString(MARGEN, 9 * mm, T(self.lang, 'Casa Luker UK · Calidad · Generado el ', 'Casa Luker UK · Quality · Generated on ')
                     + f'{self.generado:%d/%m/%Y %H:%M} ' + T(self.lang, '(hora de Londres)', '(London time)'))
        c.drawRightString(ANCHO - MARGEN, 9 * mm, T(self.lang, 'Página ', 'Page ') + str(doc.page))
        c.restoreState()


# ---------------------------------------------------------------- BPA
def _bpa_partes(b, lang, hoy):
    items = b['items'].copy()
    r = bpa.resumen(items)
    prog = bpa.cumplimiento_programas(items)
    nc = items[items.es_nc].copy()
    nc['estado_calc'] = [bpa.estado_hallazgo(f, hoy) for _, f in nc.iterrows()]
    nc = nc.sort_values(['fecha_compromiso', 'fila'], na_position='last').reset_index(drop=True)
    nc['codigo'] = [f'NC-{i + 1:02d}' for i in range(len(nc))]
    nc['titulo'] = [(t if isinstance(t, str) and t.strip() else _titulo_hallazgo(o, c))
                    for t, o, c in zip(nc.get('titulo', [''] * len(nc)), nc.observacion, nc.criterio)]
    tendencia, ultimo, cerrados = bpa.historial(b.get('anteriores') or [b])
    rec = dict(zip(ultimo.fila, ultimo.semanas_con_nc)) if not ultimo.empty else {}
    nc['semanas'] = [int(rec.get(f, 1)) for f in nc.fila]
    return items, r, prog, nc, tendencia, cerrados


def _bloque_bpa(b, lang, hoy, numero=None, para_dincer=False):
    items, r, prog, nc, tendencia, cerrados = _bpa_partes(b, lang, hoy)
    aplicables = r['criterios'] - r['no_aplica']
    vencidos = int((nc.estado_calc == 'Vencido').sum()) if not nc.empty else 0
    out = []
    if numero is not None:
        out += _seccion(numero, T(lang, 'Autoinspección BPA de bodega (LUK-AC-FOR-052)',
                                  'Warehouse GMP self-inspection (LUK-AC-FOR-052)'))
    meta = [T(lang, 'Evaluador', 'Assessor') + f': <b>{_e(b.get("evaluador") or "—")}</b>',
            T(lang, 'Fecha de evaluación', 'Assessment date') + f': <b>{_fecha(b.get("fecha_excel") or b.get("fecha"), lang)}</b>',
            T(lang, 'Archivo', 'File') + f': {_e(b.get("archivo") or "")}']
    out += [Paragraph(' &nbsp;·&nbsp; '.join(meta), S['small']), Spacer(1, 3 * mm)]

    out += _kpis([
        (_pct(r['conformidad_simple'], lang), T(lang, 'Conformidad', 'Conformity'), _color_pct(r['conformidad_simple'])),
        (_pct(r['cumplimiento_promedio'], lang), T(lang, 'Cumplimiento ponderado', 'Weighted compliance'),
         _color_pct(r['cumplimiento_promedio'])),
        (str(r['conforme']), T(lang, f'Criterios conformes de {aplicables}', f'Compliant criteria of {aplicables}'), VERDE),
        (str(len(nc)), T(lang, 'No conformidades', 'Non-conformities'), NARANJA if len(nc) else VERDE),
        (str(r['critico']), T(lang, 'NC críticas', 'Critical NC'), ROJO if r['critico'] else GRIS),
        (str(r['mayor']), T(lang, 'NC mayores', 'Major NC'), NARANJA if r['mayor'] else GRIS),
        (str(r['menor']), T(lang, 'NC menores', 'Minor NC'), AMARILLO if r['menor'] else GRIS),
        (str(vencidos), T(lang, 'Acciones vencidas', 'Overdue actions'), ROJO if vencidos else VERDE),
    ])
    out.append(Paragraph(T(lang,
        'Conformidad = criterios conformes / criterios aplicables (sin "No aplica"). Cumplimiento ponderado = regla del formato: '
        '−20% por NC crítica, −10% por mayor y −5% por menor en cada programa.',
        'Conformity = compliant criteria / applicable criteria (excluding "Not applicable"). Weighted compliance follows the form rule: '
        '−20% per critical, −10% per major and −5% per minor NC in each programme.'), S['small']))

    # resumen ejecutivo
    peores = [_prog(x, lang).lower() for x in prog[prog.nc > 0].sort_values('cumplimiento').programa.head(3)]
    peores_txt = (', '.join(peores[:-1]) + T(lang, ' y ', ' and ') + peores[-1]) if len(peores) > 1 else (peores[0] if peores else '—')
    favorable = (r['conformidad_simple'] or 0) >= 85
    recur = int((nc.semanas > 1).sum()) if not nc.empty else 0
    txt = [T(lang,
             f'El resultado general es <b>{"favorable" if favorable else "preocupante"}</b>: {r["conforme"]} de {aplicables} criterios '
             f'aplicables están conformes ({_pct(r["conformidad_simple"], lang)}) y el cumplimiento ponderado es '
             f'{_pct(r["cumplimiento_promedio"], lang)}.',
             f'The overall result is <b>{"favourable" if favorable else "concerning"}</b>: {r["conforme"]} of {aplicables} applicable '
             f'criteria are compliant ({_pct(r["conformidad_simple"], lang)}) and weighted compliance is '
             f'{_pct(r["cumplimiento_promedio"], lang)}.')]
    if len(nc):
        txt.append(T(lang,
                     f'Se registran <b>{len(nc)} no conformidades</b> ({r["mayor"]} mayores, {r["menor"]} menores, {r["critico"]} críticas). '
                     f'Los programas con más brechas son {peores_txt}.',
                     f'<b>{len(nc)} non-conformities</b> were recorded ({r["mayor"]} major, {r["menor"]} minor, {r["critico"]} critical). '
                     f'The programmes with the largest gaps are {peores_txt}.'))
    if len(tendencia) > 1:
        d = tendencia.conformidad.iloc[-1] - tendencia.conformidad.iloc[-2]
        txt.append(T(lang, f'Frente a la inspección anterior la conformidad {"mejoró" if d > 0 else "bajó" if d < 0 else "se mantuvo"}'
                           f'{" " + _pct(abs(d), lang) if abs(d) >= 0.05 else ""}.',
                     f'Compared with the previous inspection, conformity {"improved" if d > 0 else "fell" if d < 0 else "was unchanged"}'
                     f'{" by " + _pct(abs(d), lang) if abs(d) >= 0.05 else ""}.'))
    if recur:
        txt.append(T(lang, f'<b>{recur}</b> hallazgos se repiten de semanas anteriores y requieren cierre efectivo.',
                     f'<b>{recur}</b> findings recur from previous weeks and require effective closure.'))
    if vencidos:
        txt.append(T(lang, f'<b>{vencidos}</b> acciones ya pasaron su fecha compromiso.',
                     f'<b>{vencidos}</b> actions are past their due date.'))
    viñetas = [Paragraph(t, S['bullet'], bulletText='•') for t in txt]
    out += [Spacer(1, 3 * mm), KeepTogether([Paragraph(T(lang, 'Lectura de la inspección', 'Inspection reading'), S['h3'])] + viñetas[:2])]
    out += viñetas[2:]

    # cumplimiento por programa
    out += [Paragraph(T(lang, 'Cumplimiento por programa', 'Compliance by programme'), S['h3'])]
    p = prog.sort_values(['cumplimiento', 'programa'])
    filas, estilos = [], []
    for i, (_, f) in enumerate(p.iterrows(), start=1):
        col = _color_pct(f.cumplimiento)
        filas.append([_e(_prog(f.programa, lang)), str(int(f.criterios)), str(int(f.nc)),
                      Paragraph(f'<b><font color="{col.hexval().replace("0x", "#")}">{_pct(f.cumplimiento, lang, 0)}</font></b>', S['cell'])])
    out.append(_tabla([T(lang, 'Programa', 'Programme'), T(lang, 'Criterios', 'Criteria'), 'NC',
                       T(lang, 'Cumplimiento', 'Compliance')], filas, [UTIL - 70 * mm, 22 * mm, 18 * mm, 30 * mm]))

    # no conformidades y plan de accion
    titulo_nc = Paragraph(T(lang, 'No conformidades y plan de acción', 'Non-conformities and action plan'), S['h3'])
    out.append(Spacer(1, 2 * mm))
    if nc.empty:
        out += [titulo_nc, Paragraph(T(lang, 'Sin no conformidades en esta inspección.', 'No non-conformities in this inspection.'), S['p'])]
    for k, (_, f) in enumerate(nc.iterrows()):
        sev, est = f.resultado, f.estado_calc
        cab = (f'<b>{f.codigo}</b> &nbsp;{_pill(_SEV_TXT[lang][sev], C_SEV[sev])} &nbsp;{_pill(_EST_TXT[lang][est], C_EST[est])}'
               + (f' &nbsp;{_pill(T(lang, f"{f.semanas} semanas", f"{f.semanas} weeks"), colors.HexColor("#7d5bbe"))}' if f.semanas > 1 else '')
               + f' &nbsp;<font color="#6b7c8c">{_e(_prog(f.programa, lang))}</font>')
        filas = [[Paragraph(cab, S['cell']), ''],
                 [Paragraph(f'<b>{_e(f.titulo)}</b>', _st('t', fontSize=9.5, leading=12.5)), ''],
                 [Paragraph(T(lang, 'Criterio', 'Criterion'), S['cellb']), Paragraph(_e(f.criterio), S['cell'])],
                 [Paragraph(T(lang, 'Observación', 'Observation'), S['cellb']), Paragraph(_e(f.observacion) or '—', S['cell'])],
                 [Paragraph(T(lang, 'Causa', 'Root cause'), S['cellb']), Paragraph(_e(f.causa) or '—', S['cell'])],
                 [Paragraph(T(lang, 'Acción correctiva', 'Corrective action'), S['cellb']), Paragraph(_e(f.accion) or '—', S['cell'])],
                 [Paragraph(T(lang, 'Responsable', 'Owner'), S['cellb']), Paragraph(_e(f.responsable) or '—', S['cell'])],
                 [Paragraph(T(lang, 'Entregable', 'Evidence'), S['cellb']), Paragraph(_e(f.entregable) or '—', S['cell'])],
                 [Paragraph(T(lang, 'Fecha compromiso', 'Due date'), S['cellb']),
                  Paragraph(f'<b>{_fecha(f.fecha_compromiso, lang)}</b>', S['cell'])]]
        t = Table(filas, colWidths=[32 * mm, UTIL - 32 * mm - 3 * mm])
        t.setStyle(TableStyle([('SPAN', (0, 0), (1, 0)), ('SPAN', (0, 1), (1, 1)),
                               ('LINEBEFORE', (0, 0), (0, -1), 3, C_SEV[sev]),
                               ('BACKGROUND', (0, 0), (-1, 1), GRIS_CLARO),
                               ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 2.5),
                               ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5), ('LEFTPADDING', (0, 0), (-1, -1), 7),
                               ('BOX', (0, 0), (-1, -1), 0.4, LINEA)]))
        out += [KeepTogether(([titulo_nc] if k == 0 else []) + [t]), Spacer(1, 2.5 * mm)]

    # cronograma resumido
    if not nc.empty:
        out += [Paragraph(T(lang, 'Cronograma de compromisos', 'Commitment schedule'), S['h3'])]
        filas = []
        for d, g in nc.groupby(nc.fecha_compromiso.fillna(date.max), sort=True):
            filas.append([_fecha(d if d != date.max else None, lang), ', '.join(g.codigo),
                          f'{len(g)}', ', '.join(sorted({_e(x) for x in g.responsable if x})) or '—'])
        out.append(_tabla([T(lang, 'Fecha', 'Date'), T(lang, 'Hallazgos', 'Findings'), 'N',
                           T(lang, 'Responsables', 'Owners')], filas, [28 * mm, 50 * mm, 10 * mm, UTIL - 88 * mm]))

    # frentes operativos
    if not nc.empty and 'frente' in nc.columns:
        out += [Paragraph(T(lang, 'Frentes de trabajo para Dinçer', 'Work fronts for Dinçer'), S['h3'])]
        filas = []
        for clave, g in sorted(nc.groupby(nc.frente.fillna('otros')), key=lambda x: -len(x[1])):
            nombre = _FRENTE_TXT.get(clave, _FRENTE_TXT['otros'])
            filas.append([f'<b>{_e(nombre[0] if lang == "es" else nombre[1])}</b>', str(len(g)), ', '.join(g.codigo)])
        out.append(_tabla([T(lang, 'Frente', 'Front'), 'N', T(lang, 'Hallazgos', 'Findings')], filas,
                          [UTIL - 70 * mm, 12 * mm, 58 * mm]))
        out.append(Paragraph(T(lang, 'Agrupar los hallazgos por frente evita duplicar solicitudes y facilita el seguimiento con la bodega.',
                                     'Grouping findings by front avoids duplicate requests and makes follow-up with the warehouse easier.'), S['small']))

    if cerrados:
        out += [Paragraph(T(lang, 'Cerrados desde la inspección anterior', 'Closed since previous inspection'), S['h3'])]
        out += [Paragraph(_e(_titulo_hallazgo('', c)), S['bullet'], bulletText='✓') for c in cerrados]

    if para_dincer:
        out += [Spacer(1, 6 * mm), Paragraph(T(lang, 'Solicitud a Dinçer', 'Request to Dinçer'), S['h3']),
                Paragraph(T(lang,
                    'Agradecemos atender las acciones correctivas en las fechas compromiso indicadas y enviar el entregable de cada '
                    'hallazgo (registro, orden de trabajo o fotografía antes/después) para verificar su cierre en la próxima autoinspección.',
                    'Please address the corrective actions by the due dates shown and send the evidence for each finding '
                    '(record, work order or before/after photos) so closure can be verified at the next self-inspection.'), S['pj'])]
    return out


# ---------------------------------------------------------------- pallets
def _bloque_trial(trial, lang, numero):
    out = _seccion(numero, T(lang, 'Pallets de prueba (trial pallets)', 'Trial pallets'))
    if not trial:
        return out + [Paragraph(T(lang, 'No se cargaron pallets de prueba para esta semana en la carpeta de inspecciones.',
                                  'No trial pallets were uploaded for this week in the inspections folder.'), S['p'])]
    conf = sum(p['estado'] == 'Conforme' for p in trial)
    noc = sum(p['estado'] == 'No conforme' for p in trial)
    out += _kpis([(str(len(trial)), T(lang, 'Pallets de prueba', 'Trial pallets'), NAVY2),
                  (str(conf), T(lang, 'Conformes', 'Compliant'), VERDE),
                  (str(noc), T(lang, 'No conformes', 'Non-compliant'), ROJO if noc else GRIS),
                  (str(sum(p['fotos'] for p in trial)), T(lang, 'Fotos de evidencia', 'Evidence photos'), AQUA)])
    filas = []
    est_txt = {'Conforme': T(lang, 'Conforme', 'Compliant'), 'No conforme': T(lang, 'No conforme', 'Non-compliant'),
               'Sin estado': T(lang, 'Sin estado', 'No status')}
    col = {'Conforme': VERDE, 'No conforme': ROJO, 'Sin estado': GRIS}
    for p in trial:
        filas.append([f'<b>{_e(p["nombre"])}</b>', _e(p.get('dia') or '—'),
                      Paragraph(_pill(est_txt[p['estado']], col[p['estado']]), S['cell']),
                      _e(', '.join(p.get('detalle') or []) or '—'), str(p['fotos'])])
    out.append(_tabla([T(lang, 'Pallet / producto', 'Pallet / product'), T(lang, 'Día', 'Day'), T(lang, 'Estado', 'Status'),
                       T(lang, 'Detalle registrado', 'Recorded detail'), T(lang, 'Fotos', 'Photos')], filas,
                      [40 * mm, 26 * mm, 30 * mm, UTIL - 112 * mm, 16 * mm]))
    for p in trial:
        if p.get('miniaturas'):
            out.append(KeepTogether([Paragraph(f'{_e(p["nombre"])} · {T(lang, "evidencia fotográfica", "photo evidence")}', S['h3'])]
                                    + _galeria([(m, n) for m, n in p['miniaturas']], por_fila=4, alto=36 * mm)))
    return out


def _bloque_revision(rev, lang, numero):
    out = _seccion(numero, T(lang, 'Revisión de pallets (inspección comercial)', 'Pallet review (commercial inspection)'))
    if not rev:
        return out + [Paragraph(T(lang, 'No se cargaron revisiones de pallets para esta semana.',
                                  'No pallet reviews were uploaded for this week.'), S['p'])]
    noc = sum(x['estado'] == 'No conforme' for x in rev)
    out += _kpis([(str(len(rev)), T(lang, 'Lotes revisados', 'Lots reviewed'), NAVY2),
                  (str(len({x.get('dia') for x in rev if x.get('dia')})), T(lang, 'Días con revisión', 'Days reviewed'), AQUA),
                  (str(noc), T(lang, 'Con hallazgo', 'With findings'), ROJO if noc else VERDE),
                  (str(sum(x['fotos'] for x in rev)), T(lang, 'Fotos de evidencia', 'Evidence photos'), AQUA)])
    est_txt = {'Conforme': T(lang, 'Conforme', 'Compliant'), 'No conforme': T(lang, 'Con hallazgo', 'Finding'),
               'Sin estado': T(lang, 'Revisado', 'Reviewed')}
    col = {'Conforme': VERDE, 'No conforme': ROJO, 'Sin estado': colors.HexColor('#2f6fb3')}
    filas = [[_e(x.get('dia') or '—'), f'<b>{_e(x["lote"])}</b>', Paragraph(_pill(est_txt[x['estado']], col[x['estado']]), S['cell']),
              str(x['fotos'])] for x in rev]
    out.append(_tabla([T(lang, 'Día / grupo', 'Day / group'), T(lang, 'Lote (material-pedido)', 'Lot (material-order)'),
                       T(lang, 'Resultado', 'Result'), T(lang, 'Fotos', 'Photos')], filas,
                      [45 * mm, UTIL - 105 * mm, 40 * mm, 20 * mm]))
    fotos = [(x['miniatura'], x['lote']) for x in rev if x.get('miniatura')][:12]
    if fotos:
        g = _galeria(fotos, por_fila=4, alto=30 * mm)
        out.append(KeepTogether([Paragraph(T(lang, 'Muestra de evidencia', 'Evidence sample'), S['h3'])] + g[:1]))
        out += g[1:]
    return out


def _bloque_temp(tp, lang, numero):
    out = _seccion(numero, T(lang, 'Temperatura del chiller', 'Chiller temperature'))
    if not tp:
        return out + [Paragraph(T(lang, 'No hay datos de temperatura cargados para esta semana.',
                                  'No temperature data is loaded for this week.'), S['p'])]
    out += _kpis([(f'{tp["promedio"]:.1f} °C', T(lang, 'Promedio diario', 'Daily mean'), NAVY2),
                  (f'{tp["min"]:.1f} °C', T(lang, 'Mínimo', 'Minimum'), colors.HexColor('#2f6fb3')),
                  (f'{tp["max"]:.1f} °C', T(lang, 'Máximo', 'Maximum'), NARANJA),
                  (f'{tp["en_objetivo"]}/{tp["dias"]}', T(lang, 'Días en objetivo 18–20 °C', 'Days on target 18–20 °C'),
                   VERDE if tp['en_objetivo'] == tp['dias'] else AMARILLO)])
    out.append(Paragraph(T(lang, f'{tp["bajo"]} días por debajo de 18 °C y {tp["sobre"]} por encima de 20 °C.',
                                 f'{tp["bajo"]} days below 18 °C and {tp["sobre"]} above 20 °C.'), S['p']))
    return out


# ---------------------------------------------------------------- portada / resumen
def _portada(d, lang, titulo, subtitulo):
    sem = bpa.etiqueta_semana(d['lunes'], lang)
    out = [Paragraph(_e(titulo), S['h1']), Spacer(1, 1.5 * mm),
           Paragraph(f'{_e(sem)} · {T(lang, "Bodega", "Warehouse")} Dinçer Logistics (UK)', S['sub']),
           Spacer(1, 1.5 * mm), Paragraph(_e(subtitulo), S['small']), Spacer(1, 5 * mm)]
    return out


def informe_completo(d: dict, lang: str = 'es') -> bytes:
    """PDF completo de Calidad de la semana."""
    buf = io.BytesIO()
    titulo = T(lang, 'Informe semanal de Calidad', 'Weekly Quality Report')
    doc = _Doc(buf, titulo, bpa.etiqueta_semana(d['lunes'], lang), lang, d.get('logo'))
    hoy = d.get('hoy') or date.today()
    h = _portada(d, lang, titulo, T(lang, 'Pallets de prueba · Revisión de pallets · Autoinspección BPA · Temperatura del chiller',
                                    'Trial pallets · Pallet review · GMP self-inspection · Chiller temperature'))
    # resumen ejecutivo
    trial, rev, b, tp = d.get('trial') or [], d.get('revision') or [], d.get('bpa'), d.get('temperatura')
    tiles = [(str(len(trial)), T(lang, 'Pallets de prueba', 'Trial pallets'), NAVY2),
             (str(len(rev)), T(lang, 'Lotes revisados', 'Lots reviewed'), NAVY2)]
    puntos = []
    if b:
        _, r, _, nc, _, _ = _bpa_partes(b, lang, hoy)
        tiles += [(_pct(r['conformidad_simple'], lang), T(lang, 'Conformidad BPA', 'GMP conformity'), _color_pct(r['conformidad_simple'])),
                  (str(len(nc)), T(lang, 'No conformidades BPA', 'GMP non-conformities'), NARANJA if len(nc) else VERDE)]
        puntos.append(T(lang, f'BPA: conformidad {_pct(r["conformidad_simple"], lang)} con {len(nc)} no conformidades '
                              f'({r["mayor"]} mayores, {r["menor"]} menores, {r["critico"]} críticas).',
                        f'GMP: {_pct(r["conformidad_simple"], lang)} conformity with {len(nc)} non-conformities '
                        f'({r["mayor"]} major, {r["menor"]} minor, {r["critico"]} critical).'))
    else:
        tiles += [('—', T(lang, 'Conformidad BPA', 'GMP conformity'), GRIS), ('—', T(lang, 'No conformidades BPA', 'GMP non-conformities'), GRIS)]
        puntos.append(T(lang, 'BPA: no hay Excel F-052 cargado para esta semana.', 'GMP: no F-052 Excel uploaded for this week.'))
    if trial:
        noc = [p['nombre'] for p in trial if p['estado'] == 'No conforme']
        puntos.insert(0, T(lang, f'Pallets de prueba: {len(trial)} evaluados'
                                 + (f'; con hallazgo: {", ".join(noc)}.' if noc else '; sin hallazgos registrados.'),
                           f'Trial pallets: {len(trial)} assessed' + (f'; with findings: {", ".join(noc)}.' if noc else '; no findings recorded.')))
    else:
        puntos.insert(0, T(lang, 'Pallets de prueba: sin evidencias cargadas esta semana.', 'Trial pallets: no evidence uploaded this week.'))
    puntos.insert(1, T(lang, f'Revisión de pallets: {len(rev)} lotes con evidencia fotográfica.' if rev else
                             'Revisión de pallets: sin evidencias cargadas esta semana.',
                       f'Pallet review: {len(rev)} lots with photo evidence.' if rev else 'Pallet review: no evidence uploaded this week.'))
    if tp:
        puntos.append(T(lang, f'Chiller: promedio {tp["promedio"]:.1f} °C, {tp["en_objetivo"]} de {tp["dias"]} días dentro de 18–20 °C.',
                        f'Chiller: mean {tp["promedio"]:.1f} °C, {tp["en_objetivo"]} of {tp["dias"]} days within 18–20 °C.'))
    h += _kpis(tiles)
    h += [Paragraph(T(lang, 'Resumen ejecutivo', 'Executive summary'), S['h3'])]
    h += [Paragraph(_e(p) if '<' not in p else p, S['bullet'], bulletText='•') for p in puntos]

    h += _bloque_trial(trial, lang, 1)
    h += _bloque_revision(rev, lang, 2)
    if b:
        h += _bloque_bpa(b, lang, hoy, numero=3)
    else:
        h += _seccion(3, T(lang, 'Autoinspección BPA de bodega (LUK-AC-FOR-052)', 'Warehouse GMP self-inspection (LUK-AC-FOR-052)'))
        h.append(Paragraph(T(lang, 'No hay Excel F-052 cargado para esta semana.', 'No F-052 Excel uploaded for this week.'), S['p']))
    h += _bloque_temp(tp, lang, 4)
    doc.build(h)
    return buf.getvalue()


def informe_bpa(d: dict, lang: str = 'es') -> bytes:
    """PDF solo con la autoinspección BPA, para enviar a Dinçer."""
    buf = io.BytesIO()
    titulo = T(lang, 'Autoinspección BPA de bodega', 'Warehouse GMP self-inspection')
    doc = _Doc(buf, titulo, bpa.etiqueta_semana(d['lunes'], lang), lang, d.get('logo'))
    h = _portada(d, lang, titulo, T(lang, 'Formato LUK-AC-FOR-052 · Bodega de almacenamiento de cacao · Programas prerrequisito',
                                    'Form LUK-AC-FOR-052 · Cocoa storage warehouse · Prerequisite programmes'))
    if d.get('bpa'):
        h += _bloque_bpa(d['bpa'], lang, d.get('hoy') or date.today(), para_dincer=True)
    else:
        h.append(Paragraph(T(lang, 'No hay Excel F-052 cargado para esta semana.', 'No F-052 Excel uploaded for this week.'), S['p']))
    doc.build(h)
    return buf.getvalue()


# ---------------------------------------------------------------- datos desde Drive (Streamlit)
_RE_NC = re.compile(r'no\s*conform|non[\s-]*conform|rechaz|reject|\bnc\b|defect|da[ñn]ad', re.I)
_RE_OK = re.compile(r'conform|\bok\b|aprob|approv|pass', re.I)
_RE_LOTE = re.compile(r'\d{4,}\s*-\s*\d{4,}')


def _estado(textos):
    t = ' '.join(textos)
    if _RE_NC.search(t):
        return 'No conforme'
    if _RE_OK.search(t):
        return 'Conforme'
    return 'Sin estado'


def clasificar_cajas(archivos):
    """Separa los archivos de una semana en pallets de prueba y revisión de pallets.
    archivos: objetos con .nombre ('dia / Trial Pallet / Macondo / IMG.JPG'), .tipo, .ref, .miniatura"""
    trial, rev = {}, {}
    for a in archivos:
        if a.tipo == 'carpeta' or a.nombre == 'enlaces.txt':
            continue
        partes = [p.strip() for p in a.nombre.split(' / ')]
        carpetas = partes[:-1]
        i = next((k for k, p in enumerate(carpetas) if 'trial' in p.lower()), None)
        if i is not None:
            nombre = carpetas[i + 1] if len(carpetas) > i + 1 else carpetas[i]
            g = trial.setdefault(nombre, {'nombre': nombre, 'dia': ' / '.join(carpetas[:i]) or None, 'detalle': [],
                                          'fotos': 0, 'archivos': []})
            for extra in carpetas[i + 2:]:
                if extra not in g['detalle']:
                    g['detalle'].append(extra)
        else:
            k = next((j for j, p in enumerate(carpetas) if _RE_LOTE.search(p)), None)
            lote = re.sub(r'\s+', '', carpetas[k]) if k is not None else (carpetas[-1] if carpetas else a.nombre)
            dia = ' / '.join(carpetas[:k]) if k else (' / '.join(carpetas[:-1]) or None)
            g = rev.setdefault(lote, {'lote': lote, 'dia': dia, 'detalle': [], 'fotos': 0, 'archivos': []})
            if k is not None:
                for extra in carpetas[k + 1:]:
                    if extra not in g['detalle']:
                        g['detalle'].append(extra)
        if a.tipo == 'imagen':
            g['fotos'] += 1
        g['archivos'].append(a)
    for g in list(trial.values()) + list(rev.values()):
        g['estado'] = _estado(g['detalle'] + [g.get('nombre', ''), g.get('lote', '')])
    return list(trial.values()), sorted(rev.values(), key=lambda x: (x['dia'] or '', x['lote']))


def recopilar(lunes: date) -> dict:
    """Datos de la semana (lunes) desde Drive, para los dos informes."""
    from core import fuentes as fu
    from core.datos import leer_temperatura
    d = {'lunes': lunes, 'hoy': date.today(), 'trial': [], 'revision': [], 'bpa': None, 'temperatura': None, 'logo': None}

    # cajas: pallets de prueba y revision
    archivos = []
    for c in fu.semanas('cajas')[0]:
        if bpa.lunes(bpa.semana_desde_texto(c.nombre) or c.fecha) == lunes:
            archivos += c.archivos
    trial, rev = clasificar_cajas(archivos)
    pedir = []
    for p in trial:
        p['fotos_sel'] = [a for a in p['archivos'] if a.tipo == 'imagen' and a.miniatura][:4]
        pedir += p['fotos_sel']
    for x in rev:
        x['foto_sel'] = next((a for a in x['archivos'] if a.tipo == 'imagen' and a.miniatura), None)
        if x['foto_sel'] is not None:
            pedir.append(x['foto_sel'])
    minis = fu.miniaturas(tuple((a.ref, a.miniatura) for a in pedir)) if pedir else {}
    for p in trial:
        p['miniaturas'] = [(minis.get(a.ref), a.nombre.split(' / ')[-1]) for a in p.pop('fotos_sel') if minis.get(a.ref)]
        p.pop('archivos')
    for x in rev:
        a = x.pop('foto_sel')
        x['miniatura'] = minis.get(a.ref) if a is not None else None
        x.pop('archivos')
    d['trial'], d['revision'] = trial, rev

    # BPA de la semana y anteriores (para recurrencia)
    inspecciones = {}
    for c in fu.semanas('bpa')[0]:
        xls = [a for a in c.archivos if a.tipo == 'excel' and not a.nombre.lower().endswith('.csv')]
        if not xls:
            continue
        a = xls[0]
        try:
            raw = fu.contenido(a.origen, a.ref, a.mime, a.sha or str(a.modificado))
            m = bpa.leer_f052(raw, a.nombre + ' ' + c.nombre, c.fecha)
        except Exception:
            continue
        lun = bpa.lunes(bpa.semana_desde_texto(c.nombre)) or m.get('semana') or bpa.lunes(m['fecha'])
        m = dict(m, semana=lun, archivo=a.nombre)
        inspecciones.setdefault(lun, m)
    if lunes in inspecciones:
        b = inspecciones[lunes]
        b['anteriores'] = [x for s, x in inspecciones.items() if s <= lunes]
        d['bpa'] = b

    # temperatura de la semana
    try:
        tdat, _, _ = leer_temperatura()
        if tdat is not None:
            t = tdat.copy()
            t['date'] = pd.to_datetime(t['date'])
            t['temperature_c'] = pd.to_numeric(t['temperature_c'], errors='coerce')
            w = t[(t.date.dt.date >= lunes) & (t.date.dt.date <= lunes + timedelta(days=6))].dropna(subset=['temperature_c'])
            if not w.empty:
                v = w.temperature_c
                d['temperatura'] = {'promedio': float(v.mean()), 'min': float(v.min()), 'max': float(v.max()), 'dias': int(len(v)),
                                    'en_objetivo': int(v.between(18, 20).sum()), 'bajo': int((v < 18).sum()), 'sobre': int((v > 20).sum())}
    except Exception:
        pass

    # logo: cualquier imagen con "logo" en el nombre en las carpetas compartidas con la cuenta de servicio
    try:
        for clave in ('bpa', 'cajas'):
            carpeta = fu.carpeta_drive(clave)
            if not carpeta:
                continue
            for a in fu._listar_drive(carpeta):
                if 'logo' in a.nombre.lower() and a.nombre.lower().endswith(('.png', '.jpg', '.jpeg')):
                    d['logo'] = fu.contenido('drive', a.ref, a.mime, str(a.modificado))
                    break
            if d['logo']:
                break
    except Exception:
        pass
    return d


def semanas_disponibles() -> list:
    """Lunes de las semanas con datos de cajas o BPA, de la más reciente a la más antigua."""
    from core import fuentes as fu
    sem = set()
    for clave in ('cajas', 'bpa'):
        try:
            for c in fu.semanas(clave)[0]:
                if c.archivos:
                    s = bpa.lunes(bpa.semana_desde_texto(c.nombre) or c.fecha)
                    if s:
                        sem.add(s)
        except Exception:
            pass
    sem.add(bpa.lunes(date.today()))
    return sorted(sem, reverse=True)
