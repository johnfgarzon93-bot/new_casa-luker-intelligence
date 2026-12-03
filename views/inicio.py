"""Panel inicial: tarjetas por area con acceso a cada modulo."""
import streamlit as st

from core import mercados as mk
from core.datos import resumen_temperatura
from core.i18n import tr
from core.registry import AREAS, archivo

total_modulos = sum(len(a.modulos) for a in AREAS)
activos = sum(m.activo for a in AREAS for m in a.modulos)

st.markdown(f'''
<div class="lk-hero">
  <div class="lk-kicker">{tr('PORTAL DE OPERACIONES', 'OPERATIONS PORTAL')}</div>
  <h1>Casa Luker <span>Intelligence</span></h1>
  <p>{tr('Calidad, logística y estrategia en un solo lugar. Elige un área para entrar a sus reportes.',
         'Quality, logistics and strategy in one place. Choose an area to open its reports.')}</p>
  <div class="lk-chips">
    <div class="lk-chip"><b>{len(AREAS)}</b> {tr('áreas', 'areas')}</div>
    <div class="lk-chip"><b>{total_modulos}</b> {tr('módulos', 'modules')}</div>
    <div class="lk-chip"><b>{activos}</b> {tr('en operación', 'live')}</div>
    <div class="lk-chip">Colombia × United Kingdom</div>
  </div>
</div>''', unsafe_allow_html=True)


def mini_temperatura():
    r = resumen_temperatura()
    if not r:
        return ''
    v = r['valor']
    clase = 'lk-ok' if 18 <= v <= 20 else ('lk-low' if v < 18 else 'lk-high')
    estado = {'lk-ok': tr('en objetivo', 'on target'),
              'lk-low': tr('bajo objetivo', 'below target'),
              'lk-high': tr('sobre objetivo', 'above target')}[clase]
    return (f'<div class="lk-mini">{tr("Último día medido", "Last measured day")} · {r["fecha"]:%d %b %Y}<br>'
            f'<b class="{clase}">{v:.1f} °C</b> &nbsp;{estado}<br>'
            f'{tr("Últimos", "Last")} {r["dias_7d"]} {tr("días", "days")}: '
            f'{r["en_objetivo_7d"]} {tr("en", "within")} 18–20 °C</div>')


def _num(v, dec):
    s = f'{v:,.{dec}f}'
    return s.replace(',', 'X').replace('.', ',').replace('X', '.') if tr('es', 'en') == 'es' else s


_CSS_FX = '''<style>
.lk-fx-t{margin:12px 0 4px;font-size:.68rem;letter-spacing:.08em;text-transform:uppercase;color:#9fb6c9!important}
.lk-fx{display:flex;align-items:baseline;gap:8px;padding:6px 0;border-top:1px solid rgba(255,255,255,.07);font-size:.8rem}
.lk-fx span{color:#9fb6c9!important;min-width:60px;font-weight:700}
.lk-fx b{color:#fff!important;font-size:.95rem}.lk-fx b small{color:#9fb6c9!important;font-weight:400;font-size:.7rem}
.lk-fx em{margin-left:auto;font-style:normal;font-size:.76rem;white-space:nowrap}
.lk-fx-s{font-size:.64rem;color:#7f98ad!important;margin-top:4px}
</style>'''


def _var(serie):
    """(ultimo valor, variacion % frente al dato anterior) o (None, None)."""
    s = serie.dropna()
    if len(s) < 2:
        return None, None
    v, ant = float(s.iloc[-1]), float(s.iloc[-2])
    return v, (v / ant - 1) * 100


def _fila_fx(par, v, c, dec, unidad):
    clase = 'lk-ok' if c >= 0 else 'lk-high'
    return (f'<div class="lk-fx"><span>{par}</span><b>{_num(v, dec)} <small>{unidad}</small></b>'
            f'<em class="{clase}">{"▲" if c >= 0 else "▼"} {"+" if c >= 0 else ""}{_num(c, 2)}%</em></div>')


def mini_estrategia():
    partes = []
    try:
        cc = mk.futuro('CC=F')
    except Exception:
        cc = None
    if cc is not None and len(cc) > 1:
        v, ant = cc.close.iloc[-1], cc.close.iloc[-2]
        c = (v / ant - 1) * 100
        clase = 'lk-ok' if c >= 0 else 'lk-high'
        partes.append(f'{tr("Cacao ICE NY", "Cocoa ICE NY")}<br><b class="{clase}">{_num(v, 0)} USD/t</b> '
                      f'&nbsp;{"▲" if c >= 0 else "▼"} {"+" if c >= 0 else ""}{_num(c, 2)}%')
    # Divisas del dia: libra, dolar y peso colombiano (BCE + TRM)
    try:
        fx = mk.divisas_bce()
        gbp = _var(fx.GBPUSD) if fx is not None and not fx.empty else (None, None)
    except Exception:
        gbp = (None, None)
    try:
        t = mk.trm()
        cop = _var(t.TRM) if t is not None and not t.empty else (None, None)
    except Exception:
        cop = (None, None)
    filas = []
    if gbp[0] is not None:
        filas.append(_fila_fx('GBP/USD', gbp[0], gbp[1], 4, 'USD'))
    if cop[0] is not None:
        filas.append(_fila_fx('USD/COP', cop[0], cop[1], 0, 'COP'))
    if gbp[0] is not None and cop[0] is not None:
        gc_c = ((1 + gbp[1] / 100) * (1 + cop[1] / 100) - 1) * 100
        filas.append(_fila_fx('GBP/COP', gbp[0] * cop[0], gc_c, 0, 'COP'))
    html_fx = ''
    if filas:
        html_fx = (f'<div class="lk-fx-t">{tr("Divisas del día", "FX today")}</div>' + ''.join(filas)
                   + f'<div class="lk-fx-s">{tr("Fuente: BCE (Frankfurter) y TRM Colombia · variación frente al dato anterior", "Source: ECB (Frankfurter) and Colombian TRM · change vs previous value")}</div>')
    if not partes and not html_fx:
        return ''
    return _CSS_FX + f'<div class="lk-mini">{"<br>".join(partes)}{html_fx}</div>'


with st.container(key='home_areas'):
    columnas = st.columns(len(AREAS), gap='medium')
    for col, area in zip(columnas, AREAS):
        with col, st.container(border=True, key=f'area_{area.id}'):
            n = len(area.modulos)
            etiqueta_n = tr('módulo', 'module') + ('s' if n != 1 else '')
            st.markdown(f'''
            <div class="lk-area-head" style="--accent:{area.color}">
              <span class="lk-area-dot"></span>
              <span class="lk-area-title">{tr(area.titulo)}</span>
              <span class="lk-area-count">{n} {etiqueta_n}</span>
            </div>
            <div class="lk-area-desc">{tr(area.descripcion)}</div>''', unsafe_allow_html=True)
            for modulo in area.modulos:
                etiqueta = tr(modulo.titulo) if modulo.activo else f'{tr(modulo.titulo)} · {tr("pronto", "soon")}'
                st.page_link(archivo(area, modulo), label=etiqueta, icon=modulo.icono, help=tr(modulo.descripcion))
            if area.id == 'calidad':
                st.markdown(mini_temperatura(), unsafe_allow_html=True)
            if area.id == 'estrategia':
                st.markdown(mini_estrategia(), unsafe_allow_html=True)
