"""
Informe semanal de Calidad · Casa Luker UK · Bodega Dinçer (un solo PDF para todos).

Orden: Temperatura → Trial Pallet (Macondo y Misterio) → Commercial Inspection → Regular Inspection → BPA → Soportes.
Las secciones sin datos no aparecen. Todo enlaza a la carpeta de Drive de la semana.

- informe_completo(datos, lang): construye el PDF (no depende de Streamlit).
- recopilar(lunes): reúne los datos de la semana desde Drive (usa core.fuentes; solo dentro de Streamlit).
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




# ---------------------------------------------------------------- utilidades del informe
VIOLETA = colors.HexColor('#7d5bbe')
AZUL = colors.HexColor('#2f6fb3')
VERDE_SUAVE = colors.HexColor('#dff3e8')
_DIAS = {'es': ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'], 'en': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']}


def _hex(c):
    return c.hexval().replace('0x', '#')


def _corto(t, n):
    t = re.sub(r'\s+', ' ', str(t or '')).strip()
    if len(t) <= n:
        return t
    return t[:n].rsplit(' ', 1)[0].rstrip(' ,;:') + '…'


def _num(v, lang, dec=1):
    s = f'{v:.{dec}f}'
    return s.replace('.', ',') if lang == 'es' else s


def _link(url, texto):
    if not url:
        return ''
    return f'<a href="{_e(url)}" color="{_hex(AQUA)}"><u>{_e(texto)}</u></a>'


def _ver_drive(url, lang, que=''):
    """Línea corta 'Ver ... en Drive →' (vacía si no hay link)."""
    if not url:
        return []
    txt = T(lang, f'Ver {que} en Drive →' if que else 'Ver en Drive →', f'View {que} in Drive →' if que else 'View in Drive →')
    return [Spacer(1, 1.5 * mm), Paragraph(_link(url, txt), S['small'])]


def _caja_drive(url, lang, final=False):
    """Recuadro con el link a la carpeta de Drive de la semana."""
    if not url:
        return []
    txt = (T(lang, '<b>Todo el material de la semana</b> (fotos, videos, soportes y el Excel BPA) está en la carpeta de Drive: ',
             '<b>All the week\'s material</b> (photos, videos, supporting documents and the GMP Excel) is in the Drive folder: ')
           if final else
           T(lang, '<b>Carpeta de la semana en Drive:</b> todas las fotos, videos y soportes se pueden ver aquí → ',
             '<b>This week\'s Drive folder:</b> every photo, video and supporting document can be viewed here → '))
    t = Table([[Paragraph(txt + _link(url, T(lang, 'abrir carpeta', 'open folder')), _st('drv', fontSize=8.6, leading=12))]],
              colWidths=[UTIL])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#e7f6f4')),
                           ('LINEBEFORE', (0, 0), (0, -1), 3, AQUA), ('LEFTPADDING', (0, 0), (-1, -1), 8),
                           ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))
    return [t]


def _mensaje(color, texto):
    """Mensaje clave con marcador de color (semáforo)."""
    t = Table([['', Paragraph(texto, S['pj'])]], colWidths=[3 * mm, UTIL - 3 * mm])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (0, 0), color), ('LEFTPADDING', (1, 0), (1, 0), 7),
                           ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                           ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
    return [t, Spacer(1, 1.8 * mm)]


def _chip_lote(x, lang):
    if x.get('nc'):
        return _pill(T(lang, 'No conforme', 'Non-conforming'), ROJO)
    if x.get('blooming'):
        return _pill(_txt_bloom(x, lang), NARANJA)
    return _pill(T(lang, '0 % blooming', '0% blooming'), VERDE)


def _txt_bloom(x, lang):
    p = x.get('blooming_pct')
    if p:
        return f'Blooming {_num(p, lang, 0 if float(p).is_integer() else 1)} %' if lang == 'es' else f'Blooming {_num(p, lang, 0 if float(p).is_integer() else 1)}%'
    return T(lang, 'Blooming detectado', 'Blooming detected')


def _celda_foto(datos, ancho, alto):
    im = _img(datos, ancho, alto) if datos else None
    return im or ''


# ---------------------------------------------------------------- 1. temperatura
def _grafica_temp(tp, lang):
    """Gráfica de la semana con la franja objetivo 18–20 °C."""
    from reportlab.graphics.shapes import Circle, Drawing, Line, PolyLine, Rect, String
    W, H = UTIL, 64 * mm
    izq, der, abajo, arriba = 11 * mm, 3 * mm, 8 * mm, 4 * mm
    pw, ph = W - izq - der, H - abajo - arriba
    serie = tp['serie']                      # [(datetime, valor)]
    vals = [v for _, v in serie]
    lo = min(17.0, float(int(min(vals) - 0.5)))
    hi = max(21.0, float(int(max(vals) + 1.5)))
    t0 = datetime.combine(tp['lunes'], datetime.min.time())
    dias = 7 if any(t.weekday() >= 5 for t, _ in serie) else 5
    seg = dias * 86400

    def X(t):
        return izq + pw * max(0, min(1, (t - t0).total_seconds() / seg))

    def Y(v):
        return abajo + ph * (v - lo) / (hi - lo)

    d = Drawing(W, H)
    d.add(Rect(izq, abajo, pw, ph, fillColor=colors.HexColor('#f7f9fb'), strokeColor=None))
    d.add(Rect(izq, Y(18), pw, Y(20) - Y(18), fillColor=VERDE_SUAVE, strokeColor=None))
    paso = 1 if hi - lo <= 8 else 2
    v = lo
    while v <= hi + 1e-9:
        d.add(Line(izq, Y(v), izq + pw, Y(v), strokeColor=LINEA, strokeWidth=0.3))
        d.add(String(izq - 1.5 * mm, Y(v) - 2.2, f'{v:.0f}°', fontName='Helvetica', fontSize=6.5, fillColor=GRIS, textAnchor='end'))
        v += paso
    for k in range(dias + 1):
        x = izq + pw * k / dias
        d.add(Line(x, abajo, x, abajo + ph, strokeColor=LINEA, strokeWidth=0.3))
        if k < dias:
            dia = tp['lunes'] + timedelta(days=k)
            d.add(String(x + pw / dias / 2, abajo - 4.5 * mm, f'{_DIAS[lang][k]} {dia.day}', fontName='Helvetica',
                         fontSize=6.8, fillColor=GRIS, textAnchor='middle'))
    d.add(String(izq + pw - 1.5 * mm, Y(20) - 3.2 * mm, T(lang, 'objetivo 18–20 °C', 'target 18–20 °C'), fontName='Helvetica-Bold',
                 fontSize=6.5, fillColor=VERDE, textAnchor='end'))
    # linea (cortada en huecos de mas de 3 horas)
    tramos, actual, prev = [], [], None
    for t, v in serie:
        if prev is not None and (t - prev).total_seconds() > (3 * 3600 if tp['fuente'] != 'diario' else 2 * 86400):
            tramos.append(actual)
            actual = []
        actual.append((X(t), Y(v)))
        prev = t
    tramos.append(actual)
    for tr in tramos:
        if len(tr) > 1:
            d.add(PolyLine([c for p in tr for c in p], strokeColor=NAVY2, strokeWidth=1.1))
    if tp['fuente'] == 'diario' or len(serie) <= 14:
        for t, v in serie:
            d.add(Circle(X(t), Y(v), 1.6, fillColor=VERDE if 18 <= v <= 20 else NARANJA, strokeColor=colors.white,
                         strokeWidth=0.5))
    return d


def _bloque_temp(tp, lang, n, link):
    out = _seccion(n, T(lang, 'Temperatura del chiller', 'Chiller temperature'))
    pct = tp['pct_rango']
    out += _kpis([(f'{_num(tp["promedio"], lang)} °C', T(lang, 'Promedio de la semana', 'Weekly mean'), NAVY2),
                  (f'{_num(tp["min"], lang)} °C', T(lang, 'Mínimo', 'Minimum'), AZUL if tp['min'] >= 18 else NARANJA),
                  (f'{_num(tp["max"], lang)} °C', T(lang, 'Máximo', 'Maximum'), NARANJA if tp['max'] > 20 else AZUL),
                  (_pct(pct, lang, 0), T(lang, 'Tiempo en 18–20 °C', 'Time within 18–20 °C') if tp['fuente'] != 'diario'
                   else T(lang, 'Días en 18–20 °C', 'Days within 18–20 °C'), VERDE if pct >= 95 else _color_pct(pct))])
    out.append(_grafica_temp(tp, lang))
    txt = _excursion(tp, lang)
    if txt:
        out.append(Paragraph(txt, S['pj']))
    out += _ver_drive(link, lang, T(lang, 'los datos minuto a minuto', 'the minute-by-minute data')
                      if tp['fuente'] != 'diario' else T(lang, 'los datos', 'the data'))
    return out


def _excursion(tp, lang):
    """Frase con la salida de rango más larga de la semana (o confirmación de que no hubo)."""
    serie = tp['serie']
    if tp['fuente'] == 'diario':
        fuera = [(t, v) for t, v in serie if not 18 <= v <= 20]
        if not fuera:
            return T(lang, 'Todos los días de la semana estuvieron dentro de 18–20 °C.', 'Every day of the week was within 18–20 °C.')
        dias = ', '.join(f'{_DIAS[lang][t.weekday()]} {t.day} ({_num(v, lang)} °C)' for t, v in fuera[:4])
        return T(lang, f'Días fuera del objetivo: {dias}.', f'Days outside target: {dias}.')
    eps, act = [], []
    for t, v in serie:
        if not 18 <= v <= 20:
            if act and (t - act[-1][0]).total_seconds() > 3600 * 1.5:
                eps.append(act)
                act = []
            act.append((t, v))
        elif act:
            eps.append(act)
            act = []
    if act:
        eps.append(act)
    if not eps:
        return T(lang, 'Sin salidas del rango en los promedios horarios: el chiller trabajó estable toda la semana.',
                 'No excursions in the hourly averages: the chiller ran steadily all week.')
    ep = max(eps, key=len)
    ini, fin = ep[0][0], ep[-1][0] + timedelta(hours=1)
    ext = min(ep, key=lambda x: x[1]) if ep[0][1] < 18 else max(ep, key=lambda x: x[1])
    horas = len(ep)
    dia = f'{_DIAS[lang][ini.weekday()]} {ini.day}'
    tipo = T(lang, 'por debajo de 18 °C', 'below 18 °C') if ext[1] < 18 else T(lang, 'por encima de 20 °C', 'above 20 °C')
    otros = len(eps) - 1
    txt = T(lang, f'La principal salida de rango fue el <b>{dia} entre {ini:%H:%M} y {fin:%H:%M}</b> ({horas} h {tipo}, '
                  f'promedio horario más extremo {_num(ext[1], lang)} °C).',
            f'The main excursion was on <b>{dia} between {ini:%H:%M} and {fin:%H:%M}</b> ({horas} h {tipo}, '
            f'most extreme hourly mean {_num(ext[1], lang)} °C).')
    if otros:
        txt += T(lang, f' Hubo {otros} salida{"s" if otros > 1 else ""} más, de menor duración.',
                 f' There {"were" if otros > 1 else "was"} {otros} other, shorter excursion{"s" if otros > 1 else ""}.')
    return txt


def _lectura_temp(tp, lang):
    pct, bajo, sobre = tp['pct_rango'], tp['pct_bajo'], tp['pct_sobre']
    base = T(lang, 'del tiempo' if tp['fuente'] != 'diario' else 'de los días',
             'of the time' if tp['fuente'] != 'diario' else 'of the days')
    if pct >= 95:
        return T(lang, f'Cadena de frío estable: el chiller se mantuvo {_pct(pct, lang, 0)} {base} dentro del objetivo, '
                       f'con promedio de {_num(tp["promedio"], lang)} °C.',
                 f'Stable cold chain: the chiller stayed within target {_pct(pct, lang, 0)} {base}, '
                 f'averaging {_num(tp["promedio"], lang)} °C.')
    partes = []
    if bajo >= 1:
        partes.append(T(lang, f'{_pct(bajo, lang, 0)} {base} por debajo de 18 °C (mínimo {_num(tp["min"], lang)} °C)',
                        f'{_pct(bajo, lang, 0)} {base} below 18 °C (minimum {_num(tp["min"], lang)} °C)'))
    if sobre >= 1:
        partes.append(T(lang, f'{_pct(sobre, lang, 0)} {base} por encima de 20 °C (máximo {_num(tp["max"], lang)} °C)',
                        f'{_pct(sobre, lang, 0)} {base} above 20 °C (maximum {_num(tp["max"], lang)} °C)'))
    return T(lang, f'<b>Atención:</b> {" y ".join(partes)}. Conviene revisar con Dinçer el ajuste del chiller.',
             f'<b>Attention:</b> {" and ".join(partes)}. The chiller setting should be reviewed with Dinçer.')


# ---------------------------------------------------------------- 2. trial pallet
def _bloque_trial(trial, lang, n, link):
    out = _seccion(n, T(lang, 'Trial pallet · Macondo y Misterio', 'Trial pallet · Macondo and Misterio'))
    w = UTIL / 2
    celdas = []
    for p in trial:
        col = ROJO if p.get('nc') else (NARANJA if p.get('blooming') else VERDE)
        res = (T(lang, 'No conforme', 'Non-conforming') if p.get('nc') else
               _txt_bloom(p, lang) if p.get('blooming') else T(lang, '0 % blooming', '0% blooming'))
        fotos = [m for m, _ in (p.get('miniaturas') or []) if m][:6]
        fw = (w - 8 * mm) / 3
        tf = ''
        if fotos:
            filas = [fotos[i:i + 3] for i in range(0, len(fotos), 3)]
            tf = Table([[_celda_foto(f, fw - 2 * mm, 30 * mm) for f in fila] + [''] * (3 - len(fila)) for fila in filas],
                       colWidths=[fw] * 3)
            tf.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                                    ('LEFTPADDING', (0, 0), (-1, -1), 1), ('RIGHTPADDING', (0, 0), (-1, -1), 1),
                                    ('TOPPADDING', (0, 0), (-1, -1), 1.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5)]))
        f, v = p.get('fotos') or 0, p.get('videos') or 0
        reg = T(lang, f'{f} foto{"s" if f != 1 else ""} de seguimiento esta semana' if f else 'Seguimiento semanal en Drive',
                f'{f} follow-up photo{"s" if f != 1 else ""} this week' if f else 'Weekly follow-up in Drive')
        if v:
            reg += T(lang, f' y {v} video{"s" if v != 1 else ""} en Drive', f' and {v} video{"s" if v != 1 else ""} in Drive')
        if p.get('nc'):
            com = T(lang, '. Quedó marcado como no conforme: revisar el detalle y decidir sobre el pallet.',
                    '. It was flagged as non-conforming: review the detail and decide on the pallet.')
        elif p.get('blooming'):
            com = T(lang, '. Se registró blooming: conviene comparar con las semanas anteriores y revisar la temperatura del chiller.',
                    '. Blooming was recorded: compare with previous weeks and check the chiller temperature.')
        else:
            com = T(lang, '. Sin blooming registrado: el chocolate se mantiene estable en las condiciones actuales de la bodega.',
                    '. No blooming recorded: the chocolate remains stable under current warehouse conditions.')
        bloque = [Paragraph(f'<b>{_e(p["nombre"])}</b>', _st('tn', fontName='Helvetica-Bold', fontSize=12.5, leading=15, textColor=NAVY)),
                  Paragraph(f'<font color="{_hex(col)}"><b>{_e(res)}</b></font>', _st('tr', fontSize=15, leading=19)),
                  Paragraph(reg + com, S['cell'])]
        if tf:
            bloque += [Spacer(1, 2 * mm), tf]
        celdas.append(bloque)
    t = Table([celdas], colWidths=[w] * len(celdas))
    t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('BACKGROUND', (0, 0), (-1, -1), GRIS_CLARO),
                           ('INNERGRID', (0, 0), (-1, -1), 4, colors.white), ('LEFTPADDING', (0, 0), (-1, -1), 7),
                           ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 7)]))
    out += [t, Spacer(1, 2 * mm)]
    malos = [p['nombre'] for p in trial if p.get('blooming') or p.get('nc')]
    if malos:
        txt = T(lang, f'<b>{" y ".join(malos)}</b> requiere seguimiento: se observó un cambio en el producto. '
                      'Recomendamos revisar la evolución día a día en Drive antes de decidir sobre el pallet.',
                f'<b>{" and ".join(malos)}</b> needs follow-up: a change in the product was observed. '
                'We recommend reviewing the day-by-day evolution in Drive before deciding on the pallet.')
    else:
        txt = T(lang, 'Ambos productos del pallet de prueba se mantienen <b>sin blooming</b> esta semana; las condiciones de '
                      'almacenamiento están protegiendo el chocolate.',
                'Both trial-pallet products remain <b>free of blooming</b> this week; storage conditions are protecting the chocolate.')
    out.append(Paragraph(txt, S['pj']))
    out += _ver_drive(link, lang, T(lang, 'todas las fotos', 'all photos'))
    return out


# ---------------------------------------------------------------- 3. commercial / 4. regular (por referencia)
def _resumen_refs(refs, lang, tipo):
    nc = [x['lote'] for x in refs if x.get('nc')]
    bl = [x['lote'] for x in refs if x.get('blooming') and not x.get('nc')]
    n = len(refs)
    que = {'com': T(lang, 'en la inspección comercial', 'in the commercial inspection'),
           'reg': T(lang, 'en la inspección regular (caja y chocolate)', 'in the regular inspection (box and chocolate)')}[tipo]
    r_txt = T(lang, 'referencia revisada' if n == 1 else 'referencias revisadas', 'reference reviewed' if n == 1 else 'references reviewed')
    if not nc and not bl:
        todas = T(lang, 'todas conformes' if n != 1 else 'conforme', 'all conforming' if n != 1 else 'conforming')
        return T(lang, f'<b>{n} {r_txt}</b> {que}: {todas} y con <b>0 % blooming</b>. La bodega está conservando bien el producto y el empaque.',
                 f'<b>{n} {r_txt}</b> {que}: {todas} with <b>0% blooming</b>. The warehouse is keeping product and packaging in good condition.')
    partes = []
    if nc:
        partes.append(T(lang, f'no conforme: {", ".join(nc)}', f'non-conforming: {", ".join(nc)}'))
    if bl:
        partes.append(T(lang, f'con blooming: {", ".join(bl)}', f'with blooming: {", ".join(bl)}'))
    return T(lang, f'<b>{n} {r_txt}</b> {que}; {"; ".join(partes)}. Estas referencias requieren decisión sobre el producto.',
             f'<b>{n} {r_txt}</b> {que}; {"; ".join(partes)}. These references need a decision on the product.')


def _comentario_ref(x, lang, tipo):
    """Párrafo corto por referencia, a partir de lo registrado en Drive."""
    f = x.get('fotos') or 0
    que = T(lang, 'de caja y chocolate' if tipo == 'reg' else 'de la inspección', 'of box and chocolate' if tipo == 'reg' else 'from the inspection')
    base = T(lang, f'Se registraron {f} foto{"s" if f != 1 else ""} {que}. ', f'{f} photo{"s" if f != 1 else ""} {que} recorded. ') if f else ''
    if x.get('nc'):
        txt = T(lang, 'La referencia quedó marcada como <b>no conforme</b>: conviene revisar el detalle en Drive y definir con Dinçer '
                      'la disposición del producto.',
                'The reference was flagged as <b>non-conforming</b>: review the detail in Drive and agree the product disposition with Dinçer.')
    elif x.get('blooming'):
        txt = T(lang, f'Se registró <b>{_txt_bloom(x, lang).lower()}</b>: recomendamos separar el producto afectado, verificar la '
                      'temperatura de almacenamiento y seguir su evolución.',
                f'<b>{_txt_bloom(x, lang)}</b> was recorded: we recommend segregating the affected product, checking storage '
                'temperature and monitoring its evolution.')
    elif tipo == 'reg':
        txt = T(lang, 'Caja íntegra y chocolate sin blooming según el registro; la referencia se mantiene en condición adecuada.',
                'Box intact and chocolate free of blooming according to the record; the reference remains in good condition.')
    else:
        txt = T(lang, 'Sin blooming ni hallazgos registrados; la referencia está lista para despacho comercial.',
                'No blooming or findings recorded; the reference is ready for commercial dispatch.')
    if x.get('videos'):
        txt += T(lang, f' Incluye {x["videos"]} video{"s" if x["videos"] != 1 else ""}, disponible{"s" if x["videos"] != 1 else ""} en Drive.',
                 f' Includes {x["videos"]} video{"s" if x["videos"] != 1 else ""}, available in Drive.')
    return base + txt


def _mas_en_drive(total, mostrados, lang):
    if total <= mostrados:
        return []
    return [Paragraph(T(lang, f'Se muestran {mostrados} de {total} referencias; el resto está en Drive.',
                          f'Showing {mostrados} of {total} references; the rest are in Drive.'), S['small'])]


def _destacar(refs, k):
    """Primero las referencias con hallazgo, luego el resto (orden original)."""
    return sorted(refs, key=lambda x: (not x.get('nc'), not x.get('blooming')))[:k]


def _bloque_refs(refs, lang, n, link, tipo):
    titulo = T(lang, 'Inspección comercial (Commercial Inspection)', 'Commercial Inspection') if tipo == 'com' else \
        T(lang, 'Inspección regular (Regular Inspection)', 'Regular Inspection')
    out = _seccion(n, titulo)
    out += [Paragraph(_resumen_refs(refs, lang, tipo), S['pj']), Spacer(1, 3 * mm)]
    sel = _destacar(refs, 4)
    w = UTIL / 4
    for x in sel:
        fotos = [f for f in (x.get('fotos_sel') or []) if f[0]][:4]
        nombre = (T(lang, 'Referencias de la semana', 'References of the week') if x['lote'] == 'General'
                  else f'{T(lang, "Referencia", "Reference")} {_e(x["lote"])}')
        cab = Paragraph(f'<b>{nombre}</b> &nbsp;{_chip_lote(x, lang)}', S['p'])
        bloque = [cab, Spacer(1, 1 * mm), Paragraph(_comentario_ref(x, lang, tipo), S['cell'])]
        if fotos:
            fila_i = [_celda_foto(f, w - 3 * mm, 38 * mm) for f, _ in fotos] + [''] * (4 - len(fotos))
            rol = {'caja': T(lang, 'Caja', 'Box'), 'chocolate': 'Chocolate'}
            fila_c = [Paragraph(_e(rol.get(c, '')), S['cap']) for _, c in fotos] + [''] * (4 - len(fotos))
            t = Table([fila_i, fila_c], colWidths=[w] * 4)
            t.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                                   ('TOPPADDING', (0, 0), (-1, -1), 1.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5)]))
            bloque += [Spacer(1, 1.5 * mm), t]
        caja = Table([[bloque]], colWidths=[UTIL])
        caja.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), GRIS_CLARO), ('LEFTPADDING', (0, 0), (-1, -1), 7),
                                  ('RIGHTPADDING', (0, 0), (-1, -1), 7), ('TOPPADDING', (0, 0), (-1, -1), 6),
                                  ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                                  ('LINEBEFORE', (0, 0), (0, -1), 3, ROJO if x.get('nc') else NARANJA if x.get('blooming') else VERDE)]))
        out += [KeepTogether([caja]), Spacer(1, 3 * mm)]
    out += _mas_en_drive(len(refs), len(sel), lang)
    out += _ver_drive(link, lang, T(lang, 'todas las fotos', 'all photos'))
    return out


# ---------------------------------------------------------------- traducción (informe en inglés)
_TRAD = {}


def _traducir_uno(t):
    import requests
    try:
        r = requests.get('https://translate.googleapis.com/translate_a/single',
                         params={'client': 'gtx', 'sl': 'es', 'tl': 'en', 'dt': 't', 'q': t}, timeout=10)
        j = r.json()
        out = ''.join(p[0] for p in j[0] if p and p[0])
        if out.strip():
            return out
    except Exception:
        pass
    try:
        r = requests.get('https://api.mymemory.translated.net/get', params={'q': t[:480], 'langpair': 'es|en'}, timeout=10)
        out = r.json()['responseData']['translatedText']
        return out if out and 'MYMEMORY WARNING' not in out.upper() else None
    except Exception:
        return None


def traducir(textos):
    """Traduce textos del Excel (español) al inglés; si no hay servicio, deja el original."""
    try:   # dentro de Streamlit: misma memoria de traducciones que la vista del portal
        from core.traduccion import traducir as _tr_portal
        return _tr_portal(textos)
    except Exception:
        pass
    from concurrent.futures import ThreadPoolExecutor
    pend = sorted({t for t in textos if t and t.strip() and t not in _TRAD})
    if pend:
        with ThreadPoolExecutor(8) as ex:
            for t, res in zip(pend, ex.map(_traducir_uno, pend)):
                if res:
                    _TRAD[t] = res
    return {t: _TRAD.get(t, t) for t in textos}


# ---------------------------------------------------------------- 5. BPA
def _bpa_partes(b, lang, hoy):
    items = b['items'].copy()
    r = bpa.resumen(items)
    prog = bpa.cumplimiento_programas(items)
    nc = items[items.es_nc].copy()
    nc['estado_calc'] = [bpa.estado_hallazgo(f, hoy) for _, f in nc.iterrows()]
    orden = {'Critico': 0, 'Mayor': 1, 'Menor': 2}
    nc['_o'] = nc.resultado.map(orden).fillna(3)
    nc = nc.sort_values(['_o', 'fecha_compromiso', 'fila'], na_position='last').reset_index(drop=True)
    nc['titulo'] = [(t if isinstance(t, str) and t.strip() else _titulo_hallazgo(o, c))
                    for t, o, c in zip(nc.get('titulo', [''] * len(nc)), nc.observacion, nc.criterio)]
    tendencia, ultimo, _ = bpa.historial(b.get('anteriores') or [b])
    rec = dict(zip(ultimo.fila, ultimo.semanas_con_nc)) if not ultimo.empty else {}
    nc['semanas'] = [int(rec.get(f, 1)) for f in nc.fila]
    if lang == 'en' and not nc.empty:
        campos = [c for c in ('titulo', 'causa', 'accion', 'responsable', 'observacion', 'criterio', 'entregable') if c in nc.columns]
        tr = traducir([x for c in campos for x in nc[c] if isinstance(x, str)])
        for c in campos:
            nc[c] = [tr.get(x, x) if isinstance(x, str) else x for x in nc[c]]
    return r, prog, nc, tendencia


def _bloque_bpa(b, lang, hoy, n):
    r, prog, nc, tendencia = _bpa_partes(b, lang, hoy)
    aplicables = r['criterios'] - r['no_aplica']
    vencidos = int((nc.estado_calc == 'Vencido').sum()) if not nc.empty else 0
    out = _seccion(n, T(lang, 'BPA (Buenas Prácticas) · Autoinspección de bodega (F-052)', 'GMP (Good Manufacturing Practices) · Warehouse self-inspection (F-052)'))
    out += _kpis([
        (_pct(r['conformidad_simple'], lang), T(lang, 'Conformidad', 'Conformity'), _color_pct(r['conformidad_simple'])),
        (f'{r["conforme"]}/{aplicables}', T(lang, 'Criterios conformes', 'Compliant criteria'), VERDE),
        (str(len(nc)), T(lang, 'No conformidades', 'Non-conformities'), NARANJA if len(nc) else VERDE),
        (str(vencidos), T(lang, 'Acciones vencidas', 'Overdue actions'), ROJO if vencidos else VERDE),
    ])
    # barra de severidad en una línea
    sev = ' &nbsp; '.join(f'{_pill(f"{r[k]} " + _SEV_TXT[lang][s], C_SEV[s] if r[k] else GRIS)}'
                          for k, s in (('critico', 'Critico'), ('mayor', 'Mayor'), ('menor', 'Menor')))
    ctx = []
    if len(tendencia) > 1:
        dlt = tendencia.conformidad.iloc[-1] - tendencia.conformidad.iloc[-2]
        if abs(dlt) >= 0.05:
            ctx.append(T(lang, f'{"▲" if dlt > 0 else "▼"} {_pct(abs(dlt), lang)} frente a la inspección anterior',
                         f'{"▲" if dlt > 0 else "▼"} {_pct(abs(dlt), lang)} vs previous inspection'))
    peores = [_prog(x, lang) for x in prog[prog.nc > 0].sort_values('cumplimiento').programa.head(2)]
    if peores:
        ctx.append(T(lang, 'mayores brechas: ', 'largest gaps: ') + ' · '.join(_e(p) for p in peores))
    out.append(Paragraph(sev + ('&nbsp;&nbsp; <font color="#6b7c8c">' + ' — '.join(ctx) + '</font>' if ctx else ''), S['cell']))
    if nc.empty:
        out += [Spacer(1, 2 * mm), Paragraph(T(lang, 'La bodega cumple todos los criterios aplicables esta semana.',
                                                 'The warehouse meets every applicable criterion this week.'), S['pj'])]
    else:
        out.append(Spacer(1, 3 * mm))
        filas, estilos = [], []
        for i, (_, f) in enumerate(nc.iterrows(), start=1):
            sevc = C_SEV.get(f.resultado, GRIS)
            titulo = (f'<b>{_e(_corto(f.titulo, 95))}</b><br/><font size="6.8" color="#6b7c8c">{_e(_corto(_prog(f.programa, lang), 55))}'
                      f'</font><br/>{_pill(_SEV_TXT[lang].get(f.resultado, f.resultado), sevc)}'
                      + (f' {_pill(T(lang, f"{f.semanas} sem.", f"{f.semanas} wks"), VIOLETA)}' if f.semanas > 1 else ''))
            exp = []
            if f.causa:
                exp.append(_e(_corto(f.causa, 150)))
            if f.accion:
                exp.append(f'<b>{T(lang, "Acción", "Action")}:</b> {_e(_corto(f.accion, 170))}')
            if f.responsable:
                exp.append(f'<font color="#6b7c8c">{T(lang, "Responsable", "Owner")}: {_e(_corto(f.responsable, 60))}</font>')
            if not exp:
                exp.append(_e(_corto(f.observacion or f.criterio, 220)))
            est = f.estado_calc
            fecha = (f'<b>{_fecha(f.fecha_compromiso, lang)}</b><br/>{_pill(_EST_TXT[lang][est], C_EST[est])}'
                     if f.fecha_compromiso is not None and not pd.isna(f.fecha_compromiso)
                     else _pill(_EST_TXT[lang][est], C_EST[est]))
            filas.append([Paragraph(f'<b>{i}</b>', S['cellb']), Paragraph(titulo, S['cell']), Paragraph('<br/>'.join(exp), S['cell']),
                          Paragraph(fecha, S['cell'])])
            estilos.append(('LINEBEFORE', (0, i), (0, i), 3, sevc))
        out.append(_tabla(['#', T(lang, 'Punto a solucionar', 'Point to resolve'), T(lang, 'Explicación y acción', 'Explanation and action'),
                           T(lang, 'Fecha propuesta', 'Proposed date')], filas,
                          [8 * mm, 60 * mm, UTIL - 96 * mm, 28 * mm], estilos=estilos))
    out += _ver_drive(b.get('link'), lang, T(lang, 'el Excel F-052 completo', 'the full F-052 Excel'))
    return out


# ---------------------------------------------------------------- 6. soportes
def _bloque_soportes(sp, b, lang, hoy, n, link):
    out = _seccion(n, T(lang, 'Soportes', 'Supporting evidence'))
    sp = sp or {}
    partes = []
    if sp.get('docs'):
        k = sp['docs']
        partes.append(T(lang, f'Esta semana hay <b>{k} soporte{"s" if k != 1 else ""}</b> cargado{"s" if k != 1 else ""} en Drive',
                        f'This week there {"are" if k != 1 else "is"} <b>{k} supporting file{"s" if k != 1 else ""}</b> in Drive')
                      + (f' ({_e(", ".join(_corto(x, 45) for x in sp["nombres"][:4]))}{"…" if len(sp["nombres"]) > 4 else ""})'
                         if sp.get('nombres') else '') + '.')
    if sp.get('videos'):
        v = sp['videos']
        partes.append(T(lang, f'<b>{v} video{"s" if v != 1 else ""}</b>: ' + ('el video se ve en Drive.' if v == 1 else 'los videos se ven en Drive.'),
                        f'<b>{v} video{"s" if v != 1 else ""}</b>: ' + ('the video can be viewed in Drive.' if v == 1 else 'the videos can be viewed in Drive.')))
    if partes:
        out.append(Paragraph(' '.join(partes), S['pj']))
    fotos = [(m, c) for m, c in (sp.get('miniaturas') or []) if m][:8]
    if fotos:
        out.append(Paragraph(T(lang, f'Fotos de soporte cargadas en Drive ({len(fotos)}):', f'Supporting photos uploaded to Drive ({len(fotos)}):'), S['small']))
        out += [Spacer(1, 1 * mm)] + _galeria([(m, _corto(c, 30)) for m, c in fotos], por_fila=4, alto=34 * mm)
    if b:
        r, prog, nc, _ = _bpa_partes(b, lang, hoy)
        abiertos = nc[nc.estado_calc != 'Cerrado'] if not nc.empty else nc
        out.append(Paragraph(T(lang, 'Resumen BPA (Buenas Prácticas) para seguimiento', 'GMP (Good Manufacturing Practices) follow-up summary'), S['h3']))
        if abiertos.empty:
            out.append(Paragraph(T(lang, 'No hay puntos abiertos: la bodega cumple los criterios evaluados.',
                                     'There are no open points: the warehouse meets the assessed criteria.'), S['pj']))
        else:
            venc = int((abiertos.estado_calc == 'Vencido').sum())
            fechas = abiertos.fecha_compromiso.dropna()
            ini, fin = (min(fechas), max(fechas)) if len(fechas) else (None, None)
            txt = T(lang, f'Quedan <b>{len(abiertos)} puntos abiertos</b> con compromisos entre el {_fecha(ini, lang)} y el {_fecha(fin, lang)}'
                          f'{f"; <b>{venc} ya vencidos</b>" if venc else ""}. Cada soporte enviado por Dinçer (registro, orden de trabajo '
                          'o foto antes/después) permite cerrar el punto en la próxima autoinspección.',
                    f'There are <b>{len(abiertos)} open points</b> with commitments between {_fecha(ini, lang)} and {_fecha(fin, lang)}'
                    f'{f"; <b>{venc} already overdue</b>" if venc else ""}. Each piece of evidence sent by Dinçer (record, work order '
                    'or before/after photo) allows the point to be closed at the next self-inspection.')
            out.append(Paragraph(txt, S['pj']))
            out.append(Spacer(1, 2 * mm))
            filas = []
            col = abiertos.frente.fillna('otros') if 'frente' in abiertos.columns else pd.Series(['otros'] * len(abiertos), index=abiertos.index)
            for clave, g in sorted(abiertos.groupby(col), key=lambda z: -len(z[1])):
                nombre = _FRENTE_TXT.get(clave, _FRENTE_TXT['otros'])
                fch = g.fecha_compromiso.dropna()
                resp = sorted({_corto(x, 40) for x in g.responsable if x})
                filas.append([f'<b>{_e(nombre[0] if lang == "es" else nombre[1])}</b>', str(len(g)),
                              _fecha(min(fch), lang) if len(fch) else '—', _e(', '.join(resp[:2])) or '—'])
            out.append(_tabla([T(lang, 'Frente de trabajo', 'Work front'), T(lang, 'Puntos', 'Points'),
                               T(lang, 'Próxima fecha', 'Next date'), T(lang, 'Responsables', 'Owners')], filas,
                              [62 * mm, 16 * mm, 28 * mm, UTIL - 106 * mm]))
            # comentario por frente: qué se encontró y qué soporte se espera para cerrarlo
            out.append(Paragraph(T(lang, 'Comentario por frente de trabajo', 'Commentary by work front'), S['h3']))
            for clave, g in sorted(abiertos.groupby(col), key=lambda z: -len(z[1])):
                nombre = _FRENTE_TXT.get(clave, _FRENTE_TXT['otros'])
                nombre = nombre[0] if lang == 'es' else nombre[1]
                fch = g.fecha_compromiso.dropna()
                puntos = '; '.join(_e(_corto(x, 85).rstrip('.…')) for x in g.titulo[:3]) + (' and more' if len(g) > 3 and lang == 'en' else ' y otros' if len(g) > 3 else '')
                ent = sorted({_corto(x, 90).rstrip('.…') for x in g.get('entregable', []) if isinstance(x, str) and x.strip()})
                n_ = len(g)
                txt = T(lang, f'<b>{_e(nombre)}</b> — {n_} punto{"s" if n_ != 1 else ""}'
                              + (f', primer compromiso el {_fecha(min(fch), lang)}' if len(fch) else '') + f'. {puntos}.'
                              + (f' <i>Soporte esperado:</i> {_e("; ".join(ent[:2]))}.' if ent else
                                 ' <i>Soporte esperado:</i> registro o foto antes/después del arreglo.'),
                        f'<b>{_e(nombre)}</b> — {n_} point{"s" if n_ != 1 else ""}'
                        + (f', first commitment on {_fecha(min(fch), lang)}' if len(fch) else '') + f'. {puntos}.'
                        + (f' <i>Expected evidence:</i> {_e("; ".join(ent[:2]))}.' if ent else
                           ' <i>Expected evidence:</i> record or before/after photo of the fix.'))
                out += [Paragraph(txt, S['pj']), Spacer(1, 1.8 * mm)]
    out += _ver_drive(link, lang, T(lang, 'los soportes', 'the supporting evidence'))
    return out


# ---------------------------------------------------------------- resumen ejecutivo
def _resumen_ejecutivo(d, lang, hoy):
    tiles, msgs = [], []
    tp, trial, com, reg, b = d.get('temperatura'), d.get('trial'), d.get('comercial'), d.get('regular'), d.get('bpa')
    if tp:
        pct = tp['pct_rango']
        tiles.append((_pct(pct, lang, 0), T(lang, 'Chiller en 18–20 °C', 'Chiller within 18–20 °C'), VERDE if pct >= 95 else _color_pct(pct)))
        msgs.append((VERDE if pct >= 95 else NARANJA, _lectura_temp(tp, lang)))
    if trial:
        malos = [p for p in trial if p.get('blooming') or p.get('nc')]
        tiles.append(((T(lang, '0 %', '0%') if not malos else str(len(malos))),
                      T(lang, 'Blooming trial pallet', 'Trial pallet blooming') if not malos else T(lang, 'Trial con cambios', 'Trial with changes'),
                      VERDE if not malos else NARANJA))
        msgs.append((VERDE, T(lang, 'Trial pallet: <b>Macondo y Misterio con 0 % blooming</b>; el producto se mantiene estable.',
                              'Trial pallet: <b>Macondo and Misterio at 0% blooming</b>; the product remains stable.'))
                    if not malos else
                    (NARANJA, T(lang, f'Trial pallet: <b>{" y ".join(p["nombre"] for p in malos)}</b> muestra cambios; requiere seguimiento.',
                                f'Trial pallet: <b>{" and ".join(p["nombre"] for p in malos)}</b> shows changes; follow-up required.')))
    lotes = (com or []) + (reg or [])
    if lotes:
        malos = [x for x in lotes if x.get('nc') or x.get('blooming')]
        tiles.append((str(len(lotes)), T(lang, 'Referencias revisadas' if len(lotes) != 1 else 'Referencia revisada', 'References reviewed' if len(lotes) != 1 else 'Reference reviewed'), NAVY2))
        det = ' · '.join(p for p in [T(lang, f'{len(com)} comerciales', f'{len(com)} commercial') if com else '',
                                     T(lang, f'{len(reg)} regulares', f'{len(reg)} regular') if reg else ''] if p)
        msgs.append((VERDE, T(lang, f'Inspecciones: <b>{len(lotes)} referencia{"s" if len(lotes) != 1 else ""}</b> ({det}) sin hallazgos y con 0 % blooming.',
                              f'Inspections: <b>{len(lotes)} reference{"s" if len(lotes) != 1 else ""}</b> ({det}) with no findings and 0% blooming.'))
                    if not malos else
                    (ROJO, T(lang, f'Inspecciones: {len(lotes)} referencia{"s" if len(lotes) != 1 else ""} ({det}); <b>{len(malos)} con hallazgo</b> '
                                   f'({", ".join(x["lote"] for x in malos[:3])}).',
                             f'Inspections: {len(lotes)} reference{"s" if len(lotes) != 1 else ""} ({det}); <b>{len(malos)} with findings</b> '
                             f'({", ".join(x["lote"] for x in malos[:3])}).')))
    if b:
        r, prog, nc, _ = _bpa_partes(b, lang, hoy)
        venc = int((nc.estado_calc == 'Vencido').sum()) if not nc.empty else 0
        tiles.append((_pct(r['conformidad_simple'], lang), T(lang, 'Conformidad BPA (Buenas Prácticas)', 'GMP conformity'), _color_pct(r['conformidad_simple'])))
        if nc.empty:
            msgs.append((VERDE, T(lang, f'BPA (Buenas Prácticas) en <b>{_pct(r["conformidad_simple"], lang)}</b>: la bodega cumple todos los criterios.',
                                  f'GMP (Good Manufacturing Practices) at <b>{_pct(r["conformidad_simple"], lang)}</b>: the warehouse meets every criterion.')))
        else:
            prox = nc[nc.estado_calc != 'Cerrado'].fecha_compromiso.dropna()
            prox = min(prox) if len(prox) else None
            crit = r['critico']
            foco = [_prog(x, lang).lower() for x in prog[prog.nc > 0].sort_values('cumplimiento').programa.head(2)]
            txt = T(lang, f'BPA (Buenas Prácticas) en <b>{_pct(r["conformidad_simple"], lang)}</b> con <b>{len(nc)} puntos por solucionar</b>'
                          f'{f" ({crit} críticos)" if r["critico"] else ""}'
                          f'; foco en {" y ".join(foco)}'
                          f'{f"; primer compromiso el {_fecha(prox, lang)}" if prox else ""}.',
                    f'GMP (Good Manufacturing Practices) at <b>{_pct(r["conformidad_simple"], lang)}</b> with <b>{len(nc)} points to resolve</b>'
                    f'{f" ({crit} critical)" if r["critico"] else ""}'
                    f'; focus on {" and ".join(foco)}'
                    f'{f"; first commitment on {_fecha(prox, lang)}" if prox else ""}.')
            if venc:
                txt += T(lang, f' <b>{venc} acciones vencidas.</b>', f' <b>{venc} overdue actions.</b>')
            msgs.append((ROJO if r['critico'] or venc else AMARILLO, txt))
    return tiles, msgs


# ---------------------------------------------------------------- informe
def informe_completo(d: dict, lang: str = 'es') -> bytes:
    """Informe semanal de Calidad (un solo PDF para todos). Las secciones sin datos no aparecen."""
    buf = io.BytesIO()
    titulo = T(lang, 'Informe semanal de Calidad', 'Weekly Quality Report')
    doc = _Doc(buf, titulo, bpa.etiqueta_semana(d['lunes'], lang), lang, d.get('logo'))
    hoy = d.get('hoy') or date.today()
    links = d.get('links') or {}
    h = [Paragraph(_e(titulo), S['h1']), Spacer(1, 1.5 * mm),
         Paragraph(f'{_e(bpa.etiqueta_semana(d["lunes"], lang))} · {T(lang, "Bodega", "Warehouse")} Dinçer Logistics (UK)', S['sub']),
         Spacer(1, 4 * mm)]
    h += _caja_drive(d.get('link'), lang)
    tiles, msgs = _resumen_ejecutivo(d, lang, hoy)
    if len(tiles) >= 2:
        h += [Spacer(1, 4 * mm)] + _kpis(tiles, por_fila=min(4, len(tiles)))
    if msgs:
        h += [Paragraph(T(lang, 'Lo clave de la semana', 'Key points this week'), S['h3'])]
        for c, m in msgs:
            h += _mensaje(c, m)

    n = 0
    if d.get('temperatura'):
        n += 1
        h += _bloque_temp(d['temperatura'], lang, n, links.get('temperatura'))
    if d.get('trial'):
        n += 1
        h += _bloque_trial(d['trial'], lang, n, links.get('trial'))
    if d.get('comercial'):
        n += 1
        h += _bloque_refs(d['comercial'], lang, n, links.get('comercial'), 'com')
    if d.get('regular'):
        n += 1
        h += _bloque_refs(d['regular'], lang, n, links.get('regular'), 'reg')
    if d.get('bpa'):
        n += 1
        h += _bloque_bpa(d['bpa'], lang, hoy, n)
    sp = d.get('soportes')
    if (sp and (sp.get('docs') or sp.get('videos'))) or d.get('bpa'):
        n += 1
        h += _bloque_soportes(sp, d.get('bpa'), lang, hoy, n, links.get('soportes') or d.get('link'))
    if d.get('link'):
        h += [Spacer(1, 7 * mm)] + _caja_drive(d['link'], lang, final=True)
    doc.build(h)
    return buf.getvalue()


# ---------------------------------------------------------------- clasificación de la carpeta de la semana
_RE_NC = re.compile(r'no\s*conform|non[\s-]*conform|rechaz|reject|\bnc\b|defect|da[ñn]ad|damag', re.I)
_RE_LOTE = re.compile(r'\d{4,}\s*-\s*\d{4,}')
_RE_BLOOM = re.compile(r'bloom', re.I)
_RE_SIN_BLOOM = re.compile(r'(\bno|\bsin|\bwithout|\bzero|\bcero|\b0\s*%?)[\s_-]*bloom', re.I)
_RE_BLOOM_PCT = re.compile(r'(\d+(?:[.,]\d+)?)\s*%\s*(?:de\s*)?bloom|bloom\w*[\s_:-]*(\d+(?:[.,]\d+)?)\s*%', re.I)
_SECCIONES = (('trial', ('trial',)), ('comercial', ('commercial', 'comercial')), ('regular', ('regular',)),
              ('soportes', ('soporte', 'support')), ('temperatura', ('temperat',)))


def _seccion_de(seg):
    s = _norm(seg)
    return next((k for k, claves in _SECCIONES if any(c in s for c in claves)), None)


def _bloom(textos):
    """(blooming?, porcentaje) según nombres de fotos y carpetas. Por defecto 0 %."""
    t = ' '.join(textos)
    pct = None
    for m in _RE_BLOOM_PCT.finditer(t):
        v = float((m.group(1) or m.group(2)).replace(',', '.'))
        pct = max(pct or 0, v)
    if pct is not None:
        return pct > 0, (pct if pct > 0 else None)
    quitado = _RE_SIN_BLOOM.sub(' ', t)
    return bool(_RE_BLOOM.search(quitado)), None


def _producto(nombre):
    n = _norm(nombre)
    for p in ('Macondo', 'Misterio'):
        if p.lower() in n:
            return p
    return nombre


def _es(a, *palabras):
    n = _norm(a.nombre.split(' / ')[-1] + ' ' + ' '.join(a.nombre.split(' / ')[:-1][-1:]))
    return any(p in n for p in palabras)


def _par_caja_chocolate(imgs):
    cajas = [a for a in imgs if _es(a, 'caja', 'box', 'carton')]
    chocs = [a for a in imgs if _es(a, 'choc', 'producto', 'product') and a not in cajas]
    if cajas and chocs:
        return cajas[0], chocs[0]
    if len(imgs) >= 2:
        return imgs[0], imgs[1]
    return (imgs[0], None) if imgs else (None, None)


def clasificar_semana(archivos):
    """Clasifica los archivos de la carpeta de la semana por sección según la ruta
    ('Trial Pallet / Macondo / IMG.JPG', 'Regular Inspection / <lote> / caja.jpg', ...).
    Las carpetas antiguas sin esa estructura se leen como Regular (por el número de lote)."""
    trial, com, reg = {}, {}, {}
    sop = {'docs': 0, 'videos': 0, 'nombres': [], 'imgs': []}
    temp, carpetas = [], {}
    for a in archivos:
        partes = [p.strip() for p in a.nombre.split(' / ')]
        if a.tipo == 'carpeta':
            sec = _seccion_de(partes[-1])
            if sec and a.link:
                carpetas.setdefault(sec, a.link)
            continue
        if partes[-1].lower() in ('enlaces.txt', 'desktop.ini') or 'logo' in partes[-1].lower():
            continue
        dirs = partes[:-1]
        i, sec = next(((k, _seccion_de(p)) for k, p in enumerate(dirs) if _seccion_de(p)), (None, None))
        if sec is None:
            k = next((j for j, p in enumerate(dirs) if _RE_LOTE.search(p)), None)
            if k is None:
                continue
            i, sec, dirs = k - 1, 'regular', dirs
        resto = dirs[i + 1:]
        if sec == 'soportes':
            if a.tipo == 'video':
                sop['videos'] += 1
            else:
                sop['docs'] += 1
                sop['nombres'].append(partes[-1])
                if getattr(a, 'miniatura', '') and a.tipo in ('imagen', 'pdf', 'excel', 'word', 'presentacion'):
                    sop['imgs'].append(a)
            continue
        if sec == 'temperatura':
            temp.append(a)
            continue
        if sec == 'trial':
            nombre = _producto(resto[0]) if resto else _producto(partes[-1])
            g = trial.setdefault(nombre, {'nombre': nombre, 'textos': [], 'fotos': 0, 'videos': 0, 'imgs': []})
        else:
            dest = com if sec == 'comercial' else reg
            lote = (re.sub(r'\s+', '', resto[0]) if resto else
                    (_RE_LOTE.search(partes[-1]).group(0).replace(' ', '') if _RE_LOTE.search(partes[-1]) else 'General'))
            g = dest.setdefault(lote, {'lote': lote, 'textos': [], 'fotos': 0, 'videos': 0, 'imgs': []})
        g['textos'] += resto + [partes[-1]]
        if a.tipo == 'imagen':
            g['fotos'] += 1
            g['imgs'].append(a)
        elif a.tipo == 'video':
            g['videos'] += 1
    for g in list(trial.values()) + list(com.values()) + list(reg.values()):
        g['blooming'], g['blooming_pct'] = _bloom(g['textos'])
        g['nc'] = bool(_RE_NC.search(' '.join(g['textos'])))
    if trial:   # siempre Macondo y Misterio
        for p in ('Macondo', 'Misterio'):
            trial.setdefault(p, {'nombre': p, 'textos': [], 'fotos': 0, 'videos': 0, 'imgs': [], 'blooming': False,
                                 'blooming_pct': None, 'nc': False})
    orden = {'Macondo': 0, 'Misterio': 1}
    trial_l = sorted(trial.values(), key=lambda p: (orden.get(p['nombre'], 9), p['nombre']))
    return {'trial': trial_l, 'comercial': list(com.values()), 'regular': list(reg.values()),
            'soportes': sop, 'temperatura': temp, 'carpetas': carpetas}


# ---------------------------------------------------------------- temperatura de la semana
def _col_temp(df, col_fecha):
    num = [c for c in df.columns if c != col_fecha and pd.api.types.is_numeric_dtype(df[c])]
    return next((c for c in num if 'temp' in str(c).lower()), num[0] if num else None)


def temperatura_semana(df, col_fecha, lunes, fuente='minuto'):
    """Resumen y serie (horaria si es minuto a minuto) de la semana lunes–domingo, o None si no hay datos."""
    col = 'temperature_c' if fuente == 'diario' else _col_temp(df, col_fecha)
    if col is None:
        return None
    t = df[[col_fecha, col]].copy()
    t[col_fecha] = pd.to_datetime(t[col_fecha], errors='coerce')
    t[col] = pd.to_numeric(t[col], errors='coerce')
    ini = pd.Timestamp(lunes)
    t = t[(t[col_fecha] >= ini) & (t[col_fecha] < ini + pd.Timedelta(days=7))].dropna()
    t = t[t[col].between(-30, 60)]
    if t.empty:
        return None
    v = t[col]
    if fuente == 'diario':
        serie = [(pd.Timestamp(f).to_pydatetime() + timedelta(hours=12), float(x)) for f, x in zip(t[col_fecha], v)]
        serie.sort()
    else:
        h = t.set_index(col_fecha)[col].resample('1h').mean().dropna()
        serie = [(i.to_pydatetime(), float(x)) for i, x in h.items()]
    return {'lunes': lunes, 'fuente': fuente, 'serie': serie, 'promedio': float(v.mean()), 'min': float(v.min()),
            'max': float(v.max()), 'lecturas': int(len(v)), 'pct_rango': float(v.between(18, 20).mean() * 100),
            'pct_bajo': float((v < 18).mean() * 100), 'pct_sobre': float((v > 20).mean() * 100)}


# ---------------------------------------------------------------- datos desde Drive (Streamlit)
def recopilar(lunes: date) -> dict:
    """Datos de la semana (lunes) desde Drive para el informe."""
    from core import fuentes as fu
    d = {'lunes': lunes, 'hoy': date.today(), 'logo': None, 'link': '', 'links': {}}

    # carpeta de la semana en Quality Inspections
    archivos = []
    for c in fu.semanas('cajas')[0]:
        if bpa.lunes(bpa.semana_desde_texto(c.nombre) or c.fecha) == lunes:
            archivos += c.archivos
            d['link'] = d['link'] or c.link
    k = clasificar_semana(archivos)
    d['links'] = {s: k['carpetas'].get(s) or d['link'] for s in ('trial', 'comercial', 'regular', 'soportes', 'temperatura')}

    pedir = []
    for p in k['trial']:
        p['sel'] = [a for a in p['imgs'] if a.miniatura][:6]
        pedir += p['sel']
    for x in k['comercial'] + k['regular']:
        x['sel'] = []
    for tipo, refs in (('com', k['comercial']), ('reg', k['regular'])):
        for x in _destacar(refs, 4):
            imgs = [a for a in x['imgs'] if a.miniatura]
            caja, choc = _par_caja_chocolate(imgs) if tipo == 'reg' else (None, None)
            sel = []
            if caja is not None and choc is not None:
                sel = [(caja, 'caja'), (choc, 'chocolate')]
            sel += [(a, '') for a in imgs if a not in (caja, choc)]
            x['sel'] = sel[:4]
            pedir += [a for a, _ in x['sel']]
    sop_sel = k['soportes'].pop('imgs', [])[:8]
    pedir += sop_sel
    minis = fu.miniaturas(tuple((a.ref, a.miniatura) for a in pedir)) if pedir else {}
    for p in k['trial']:
        p['miniaturas'] = [(minis.get(a.ref), a.nombre.split(' / ')[-1]) for a in p.pop('sel') if minis.get(a.ref)]
    for x in k['comercial'] + k['regular']:
        x['fotos_sel'] = [(minis.get(a.ref), rol) for a, rol in x.pop('sel') if minis.get(a.ref)]
    k['soportes']['miniaturas'] = [(minis.get(a.ref), a.nombre.split(' / ')[-1]) for a in sop_sel if minis.get(a.ref)]
    for g in k['trial'] + k['comercial'] + k['regular']:
        g.pop('imgs', None)
    d['trial'], d['comercial'], d['regular'], d['soportes'] = k['trial'], k['comercial'], k['regular'], k['soportes']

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
        if lun not in inspecciones:
            fotos = [x for x in c.archivos if x.tipo == 'imagen' and getattr(x, 'miniatura', '') and 'logo' not in x.nombre.lower()]
            inspecciones[lun] = dict(m, semana=lun, archivo=a.nombre, link=a.link or c.link, fotos=fotos)
    if lunes in inspecciones:
        b = inspecciones[lunes]
        b['anteriores'] = [x for s, x in inspecciones.items() if s <= lunes]
        d['bpa'] = b
        fotos_bpa = b.pop('fotos', [])[:8]
        if fotos_bpa:   # fotos guardadas junto al F-052: se muestran como soporte del BPA
            mb = fu.miniaturas(tuple((x.ref, x.miniatura) for x in fotos_bpa))
            d['soportes'].setdefault('miniaturas', [])
            d['soportes']['miniaturas'] += [(mb.get(x.ref), x.nombre.split(' / ')[-1]) for x in fotos_bpa if mb.get(x.ref)]
    for x in inspecciones.values():
        x.pop('fotos', None)

    # temperatura: la serie diaria oficial del portal (chart_reconstruction, mediana ponderada por tiempo de las
    # lecturas minuto a minuto), para que el informe diga lo mismo que la vista Temperatura.
    # Solo si no hay dato diario para la semana se usa el archivo minuto a minuto.
    d['temperatura'] = None
    try:
        from core.datos import leer_temperatura
        tdat, _, _ = leer_temperatura()
        if tdat is not None:
            d['temperatura'] = temperatura_semana(tdat, 'date', lunes, 'diario')
    except Exception:
        pass
    if not d['temperatura']:
        try:
            from core.datos import info_minuto_a_minuto, leer_minuto_a_minuto
            cands = [a for a in k['temperatura'] if a.nombre.lower().endswith(('.xlsx', '.xls', '.csv'))]
            infos = [{'ref': a.ref, 'mime': a.mime, 'modificado': str(a.modificado), 'nombre': a.nombre} for a in cands]
            g = info_minuto_a_minuto()
            if g:
                infos.append(g)
            for inf in infos:
                try:
                    mm, col = leer_minuto_a_minuto(inf['ref'], inf['mime'], inf['modificado'], inf['nombre'])
                    d['temperatura'] = temperatura_semana(mm, col, lunes, 'minuto')
                except Exception:
                    d['temperatura'] = None
                if d['temperatura']:
                    break
        except Exception:
            pass
    if not d['links'].get('temperatura') or d['links']['temperatura'] == d['link']:
        carpeta_t = fu.carpeta_drive('temperatura') if hasattr(fu, 'carpeta_drive') else ''
        if carpeta_t:
            d['links']['temperatura'] = f'https://drive.google.com/drive/folders/{carpeta_t}'

    # logo: imagen con "logo" en el nombre en las carpetas BPA o de inspecciones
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
    """Lunes de las semanas con datos de inspecciones o BPA, de la más reciente a la más antigua."""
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


def tiene_datos(d: dict) -> bool:
    """True si la semana tiene al menos una sección con información."""
    sp = d.get('soportes') or {}
    return bool(any(d.get(k) for k in ('temperatura', 'trial', 'comercial', 'regular', 'bpa')) or sp.get('docs') or sp.get('videos'))
