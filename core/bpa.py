"""
Lector y analisis del formato LUK-AC-FOR-052 (autoinspeccion bodega de cacao - BPA).

- No depende de Streamlit: se puede probar solo.
- Lee el formato oficial aunque cambien un poco las columnas (busca los encabezados por nombre).
- Si el formato tiene columnas "ESTADO" y "FECHA DE CIERRE" (recomendado), las usa.
- Recalcula el cumplimiento con la logica del formato, corrigiendo los errores de las formulas
  originales ("No Aplica" se excluye y cada programa usa solo sus propias filas).
"""
import io
import re
import unicodedata
from datetime import date, datetime, timedelta

import openpyxl
import pandas as pd

PENALIDAD = {'Critico': 0.20, 'Mayor': 0.10, 'Menor': 0.05}
RESULTADOS = ('Critico', 'Mayor', 'Menor', 'Conforme', 'No Aplica')
FILAS_RESUMEN = ('maximo puntaje', 'puntos evaluados', 'puntos obtenidos', 'porcentaje de cumplimiento')

# Agrupacion automatica de hallazgos en frentes operativos (palabras clave en criterio + observacion)
FRENTES = [
    ('puerta', ('Puertas, cortinas y cerramientos', 'Doors, curtains and enclosures'),
     ('puerta', 'cortina', 'cobertor', 'luces o espacios', 'ventana')),
    ('agua', ('Fugas de agua y aire acondicionado', 'Water leaks and air conditioning'),
     ('fuga', 'goteo', 'gotera', 'aire acondicionado', 'condensa', 'filtraci')),
    ('segregacion', ('Segregación y materiales de terceros', 'Segregation and third-party materials'),
     ('segregaci', 'godiva', 'otra marca', 'mezcla')),
    ('almacen', ('Almacenamiento y estibas', 'Storage and pallets'), ('estiba', 'pallet', 'ubicad', 'rack')),
    ('limpieza', ('Limpieza, residuos y orden', 'Cleaning, waste and housekeeping'),
     ('limpi', 'polvo', 'residuo', 'basura', 'carton', 'bolsa', 'desorden', 'organizad')),
    ('mantenimiento', ('Mantenimiento', 'Maintenance'), ('mantenimiento', 'repar', 'orden de trabajo')),
]


def _norm(t) -> str:
    t = '' if t is None else str(t)
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
    return re.sub(r'\s+', ' ', t).strip().lower()


def _resultado(v):
    n = _norm(v)
    if not n:
        return None
    if n.startswith('crit'):
        return 'Critico'
    if n.startswith('mayor'):
        return 'Mayor'
    if n.startswith('menor'):
        return 'Menor'
    if n.startswith('conform'):
        return 'Conforme'
    if n in ('no aplica', 'n.a.', 'na', 'n/a', 'no aplica.'):
        return 'No Aplica'
    return None


def _fecha(v):
    if v is None or v == '':
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    m = re.search(r'DATE\((\d{4}),\s*(\d{1,2}),\s*(\d{1,2})\)', str(v), re.I)
    if m:
        return date(*map(int, m.groups()))
    try:
        return pd.to_datetime(v, dayfirst=True).date()
    except Exception:
        return None


MESES_ES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
MESES_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def lunes(d):
    """Lunes de la semana laboral de una fecha (None si no hay fecha)."""
    if d is None:
        return None
    if isinstance(d, datetime):
        d = d.date()
    return d - timedelta(days=d.weekday())


def etiqueta_semana(lun, idioma='es', corta=False):
    """'Semana del 23 al 27 nov 2026' / 'del 30 nov al 4 dic 2026' (lunes a viernes). corta -> '23–27 nov'."""
    vie = lun + timedelta(days=4)
    m = MESES_ES if idioma == 'es' else MESES_EN
    if corta:
        return f'{lun.day}–{vie.day} {m[vie.month - 1]}' if lun.month == vie.month else f'{lun.day} {m[lun.month - 1]}–{vie.day} {m[vie.month - 1]}'
    rango = (f'{lun.day} al {vie.day} {m[vie.month - 1]}' if lun.month == vie.month
             else f'{lun.day} {m[lun.month - 1]} al {vie.day} {m[vie.month - 1]}')
    if idioma == 'es':
        return f'Semana del {rango} {vie.year}'
    rango = rango.replace(' al ', '–' if lun.month == vie.month else ' – ')
    return f'Week {rango} {vie.year}'


def semana_desde_texto(texto: str):
    """Intenta sacar la fecha de la inspeccion de un nombre de carpeta/archivo.
    Acepta 2026-12-02, 02-12-2026, 021226 (DDMMAA), 2026-S49 / Semana 49 2026."""
    t = texto or ''
    for patron, orden in ((r'(20\d{2})[-_.](\d{1,2})[-_.](\d{1,2})', 'ymd'), (r'(\d{1,2})[-_.](\d{1,2})[-_.](20\d{2})', 'dmy')):
        m = re.search(patron, t)
        if m:
            a, b, c = map(int, m.groups())
            try:
                return date(a, b, c) if orden == 'ymd' else date(c, b, a)
            except ValueError:
                pass
    m = re.search(r'(20\d{2})\D{0,3}(?:S|W|SEM|SEMANA|WEEK)\D{0,2}(\d{1,2})', t, re.I) or \
        re.search(r'(?:S|W|SEM|SEMANA|WEEK)\D{0,2}(\d{1,2})\D{0,3}(20\d{2})', t, re.I)
    if m:
        g = m.groups()
        anio, sem = (int(g[0]), int(g[1])) if len(g[0]) == 4 else (int(g[1]), int(g[0]))
        try:
            return date.fromisocalendar(anio, sem, 1)
        except ValueError:
            pass
    m = re.search(r'(?<!\d)(\d{2})(\d{2})(\d{2})(?!\d)', t)
    if m:
        d, mth, y = map(int, m.groups())
        try:
            return date(2000 + y, mth, d)
        except ValueError:
            pass
    # Nombres tipo "Semana 1. Sep 7 al 11" u "Oct 26 al 28" (sin año): se toma el año más reciente que no quede en el futuro
    meses = {'ene': 1, 'jan': 1, 'feb': 2, 'mar': 3, 'abr': 4, 'apr': 4, 'may': 5, 'jun': 6, 'jul': 7,
             'ago': 8, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dic': 12, 'dec': 12}
    m = re.search(r'\b(ene|jan|feb|mar|abr|apr|may|jun|jul|ago|aug|sep|oct|nov|dic|dec)[a-z]*\.?\s*(\d{1,2})(?!\d)', t, re.I)
    if m:
        mes, dia = meses[m.group(1).lower()], int(m.group(2))
        hoy_ = date.today()
        for anio in (hoy_.year, hoy_.year - 1):
            try:
                f = date(anio, mes, dia)
            except ValueError:
                continue
            if f <= hoy_ + timedelta(days=7):
                return f
    return None


_TILDES = {'construccion': 'construcción', 'organico': 'orgánico', 'solidos': 'sólidos', 'liq ': 'líquidos ', 'liq.': 'líquidos',
           'energia': 'energía', 'electrica': 'eléctrica', 'sanemiento': 'saneamiento', 'quimicos': 'químicos',
           'hidraulica': 'hidráulica', 'areas': 'áreas', 'gestion': 'gestión', 'prevencion': 'prevención',
           'microbiologica': 'microbiológica', 'fisica': 'física', 'quimica': 'química', 'capacitacion': 'capacitación', 'documentacion': 'documentación', 'trazabilidad': 'trazabilidad'}


def nombre_programa(texto: str) -> str:
    """Limpia el nombre del programa: espacios, parentesis, comas y tildes."""
    t = re.sub(r'\s+', ' ', str(texto)).strip().lower()
    t = re.sub(r'\(\s+', '(', re.sub(r'\s+\)', ')', t))
    t = re.sub(r',(?=\S)', ', ', t)
    for a, b in _TILDES.items():
        t = re.sub(r'\b' + re.escape(a), b, t)
    return t[:1].upper() + t[1:]


def leer_f052(contenido: bytes, nombre: str = '', fecha_respaldo=None) -> dict:
    """Lee un Excel F-052. Devuelve dict con metadatos y DataFrame 'items' (un criterio por fila)."""
    wb = openpyxl.load_workbook(io.BytesIO(contenido), data_only=True)
    ws, fila_enc, cols = None, None, {}
    for hoja in wb.worksheets:
        for fila in hoja.iter_rows(min_row=1, max_row=40):
            textos = {_norm(c.value): c.column for c in fila if c.value is not None}
            if any(t.startswith('programa') for t in textos) and any(t.startswith('resultado') for t in textos):
                ws, fila_enc = hoja, fila[0].row
                for t, col in textos.items():
                    clave = next((k for k, pref in (
                        ('programa', 'programa'), ('criterio', 'que debe evaluar'), ('resultado', 'resultado'),
                        ('observacion', 'observacion'), ('causa', 'analisis de causa'), ('accion', 'accion'),
                        ('responsable', 'responsable'), ('entregable', 'entregable'),
                        ('fecha_compromiso', 'fecha de cumplimiento'), ('estado', 'estado'),
                        ('fecha_cierre', 'fecha de cierre'), ('evidencia', 'evidencia'),
                        ('titulo', 'hallazgo'), ('titulo', 'titulo')) if t.startswith(pref)), None)
                    if clave and clave not in cols:
                        cols[clave] = col
                break
        if ws is not None:
            break
    if ws is None:
        raise ValueError('No se encontró la tabla del formato F-052 (encabezados PROGRAMA / RESULTADO).')
    cols.setdefault('programa', 1)
    cols.setdefault('criterio', 2)

    meta = {'evaluador': None, 'areas': None, 'fecha': None, 'semana_excel': None}
    for fila in ws.iter_rows(min_row=1, max_row=fila_enc):
        for c in fila:
            n = _norm(c.value)
            valor = ws.cell(c.row, c.column + 1).value
            if n.startswith('nombre del evaluador'):
                meta['evaluador'] = valor
            elif n.startswith('areas evaluadas'):
                meta['areas'] = valor
            elif n.startswith('fecha de evaluacion'):
                meta['fecha'] = _fecha(valor)
            elif n.startswith('semana del') or n.startswith('semana:') or n == 'semana':
                meta['semana_excel'] = _fecha(valor)
    meta['fecha_excel'] = meta['fecha']
    meta['fecha'] = meta['fecha'] or meta['semana_excel'] or semana_desde_texto(nombre) or fecha_respaldo or date.today()
    meta['semana'] = lunes(meta['semana_excel'] or meta['fecha'])

    filas, programa = [], None
    for r in range(fila_enc + 1, ws.max_row + 1):
        g = lambda k: ws.cell(r, cols[k]).value if k in cols else None
        if g('programa'):
            programa = re.sub(r'\s+', ' ', str(g('programa'))).strip()
        criterio = g('criterio')
        if not criterio or _norm(criterio).startswith(FILAS_RESUMEN) or programa is None:
            continue
        filas.append({
            'fila': r, 'programa': nombre_programa(programa),
            'criterio': re.sub(r'\s+', ' ', str(criterio)).strip(),
            'resultado': _resultado(g('resultado')),
            'observacion': (str(g('observacion')).strip() if g('observacion') not in (None, ' ') else ''),
            'causa': str(g('causa') or '').strip(), 'accion': str(g('accion') or '').strip(),
            'responsable': str(g('responsable') or '').strip(), 'entregable': str(g('entregable') or '').strip(),
            'fecha_compromiso': _fecha(g('fecha_compromiso')),
            'estado': str(g('estado') or '').strip(), 'fecha_cierre': _fecha(g('fecha_cierre')),
            'titulo': str(g('titulo') or '').strip(),
        })
    items = pd.DataFrame(filas)
    if items.empty:
        raise ValueError('El formato no tiene criterios para evaluar.')
    items['es_nc'] = items.resultado.isin(['Critico', 'Mayor', 'Menor'])
    items['frente'] = items.apply(_frente, axis=1)
    meta.update(nombre=nombre, items=items)
    return meta


def _frente(f):
    if not f.get('es_nc'):
        return None
    # primero se mira el criterio evaluado; si no basta, la observacion
    for texto in (_norm(f.criterio), _norm(f.observacion)):
        for clave, _, palabras in FRENTES:
            if any(p in texto for p in palabras):
                return clave
    return 'otros'


def cumplimiento_programas(items: pd.DataFrame) -> pd.DataFrame:
    """% de cumplimiento por programa, con la logica del formato y 'No Aplica' excluido."""
    filas = []
    for prog, d in items.groupby('programa', sort=False):
        aplicables = d[d.resultado != 'No Aplica']
        maximo = len(aplicables)
        evaluados = aplicables.resultado.notna().sum()
        pen = sum(PENALIDAD.get(r, 0) for r in aplicables.resultado)
        pct = None if maximo == 0 else max(0.0, evaluados / maximo - pen) * 100
        filas.append({'programa': prog, 'criterios': len(d), 'aplicables': maximo, 'sin_evaluar': maximo - evaluados,
                      'nc': int(d.es_nc.sum()), 'critico': int((d.resultado == 'Critico').sum()),
                      'mayor': int((d.resultado == 'Mayor').sum()), 'menor': int((d.resultado == 'Menor').sum()),
                      'cumplimiento': pct})
    return pd.DataFrame(filas)


def resumen(items: pd.DataFrame) -> dict:
    cont = items.resultado.value_counts()
    aplicables = int((items.resultado != 'No Aplica').sum())
    prog = cumplimiento_programas(items)
    return {'criterios': len(items), 'programas': items.programa.nunique(),
            'conforme': int(cont.get('Conforme', 0)), 'mayor': int(cont.get('Mayor', 0)),
            'menor': int(cont.get('Menor', 0)), 'critico': int(cont.get('Critico', 0)),
            'no_aplica': int(cont.get('No Aplica', 0)), 'sin_evaluar': int(items.resultado.isna().sum()),
            'conformidad_simple': (cont.get('Conforme', 0) / aplicables * 100) if aplicables else None,
            'cumplimiento_promedio': prog.cumplimiento.dropna().mean() if not prog.empty else None}


def estado_hallazgo(fila, hoy: date) -> str:
    """Abierto / Vencido / Cerrado segun columna ESTADO o FECHA DE CIERRE (si existen) y la fecha compromiso."""
    est = _norm(fila.get('estado'))
    if fila.get('fecha_cierre') or est.startswith(('cerrad', 'closed', 'cumplid', 'verificad')):
        return 'Cerrado'
    if fila.get('fecha_compromiso') and fila['fecha_compromiso'] < hoy:
        return 'Vencido'
    return 'Abierto'


def historial(inspecciones: list) -> tuple:
    """inspecciones: lista de dicts de leer_f052 (cualquier orden).
    Devuelve (tendencia por semana, items de la ultima inspeccion con recurrencia, criterios cerrados desde la anterior)."""
    if not inspecciones:
        return pd.DataFrame(), pd.DataFrame(), []
    insp = sorted(inspecciones, key=lambda x: x.get('semana') or x['fecha'])
    tendencia = []
    for i in insp:
        r = resumen(i['items'])
        tendencia.append({'fecha': i['fecha'], 'semana': i.get('semana') or lunes(i['fecha']),
                          'cumplimiento': r['cumplimiento_promedio'], 'conformidad': r['conformidad_simple'],
                          'nc': r['mayor'] + r['menor'] + r['critico'], 'mayor': r['mayor'], 'menor': r['menor'],
                          'critico': r['critico']})
    ultimo = insp[-1]['items'].copy()
    claves_prev = [set(i['items'].loc[i['items'].es_nc, 'criterio']) for i in insp[:-1]]
    ultimo['semanas_con_nc'] = ultimo.apply(
        lambda f: (1 + sum(f.criterio in s for s in claves_prev)) if f.es_nc else 0, axis=1)
    # hallazgos de la semana anterior que ya no aparecen como NC = cerrados verificados en la siguiente inspeccion
    cerrados = []
    if len(insp) > 1:
        prev = insp[-2]['items']
        for _, f in prev[prev.es_nc].iterrows():
            actual = ultimo[ultimo.criterio == f.criterio]
            if not actual.empty and not actual.iloc[0].es_nc:
                cerrados.append(f.criterio)
    return pd.DataFrame(tendencia), ultimo, cerrados
