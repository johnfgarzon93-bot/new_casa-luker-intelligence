"""Panel inicial: tarjetas por area con acceso a cada modulo."""
import streamlit as st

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
