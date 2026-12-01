"""Panel inicial: tarjetas por area con acceso a cada modulo."""
import streamlit as st

from core.datos import resumen_temperatura
from core.registry import AREAS, archivo

total_modulos = sum(len(a.modulos) for a in AREAS)
activos = sum(m.activo for a in AREAS for m in a.modulos)

st.markdown(f'''
<div class="lk-hero">
  <div class="lk-kicker">PORTAL DE OPERACIONES</div>
  <h1>Casa Luker <span>Intelligence</span></h1>
  <p>Calidad, logística y estrategia en un solo lugar. Elige un área para entrar a sus reportes.</p>
  <div class="lk-chips">
    <div class="lk-chip"><b>{len(AREAS)}</b> áreas</div>
    <div class="lk-chip"><b>{total_modulos}</b> módulos</div>
    <div class="lk-chip"><b>{activos}</b> en operación</div>
    <div class="lk-chip">Colombia × United Kingdom</div>
  </div>
</div>''', unsafe_allow_html=True)


def mini_temperatura():
    r = resumen_temperatura()
    if not r:
        return ''
    v = r['valor']
    clase = 'lk-ok' if 18 <= v <= 20 else ('lk-low' if v < 18 else 'lk-high')
    estado = 'en objetivo' if clase == 'lk-ok' else ('bajo objetivo' if clase == 'lk-low' else 'sobre objetivo')
    return (f'<div class="lk-mini">Último día medido · {r["fecha"]:%d %b %Y}<br>'
            f'<b class="{clase}">{v:.1f} °C</b> &nbsp;{estado}<br>'
            f'Últimos {r["dias_7d"]} días: {r["en_objetivo_7d"]} en 18–20 °C</div>')


with st.container(key='home_areas'):
    columnas = st.columns(len(AREAS), gap='medium')
    for col, area in zip(columnas, AREAS):
        with col, st.container(border=True, key=f'area_{area.id}'):
            n = len(area.modulos)
            st.markdown(f'''
            <div class="lk-area-head" style="--accent:{area.color}">
              <span class="lk-area-dot"></span>
              <span class="lk-area-title">{area.titulo}</span>
              <span class="lk-area-count">{n} módulo{'s' if n != 1 else ''}</span>
            </div>
            <div class="lk-area-desc">{area.descripcion}</div>''', unsafe_allow_html=True)
            for modulo in area.modulos:
                etiqueta = modulo.titulo if modulo.activo else f'{modulo.titulo}  ·  próximamente'
                st.page_link(archivo(area, modulo), label=etiqueta, icon=modulo.icono, help=modulo.descripcion)
            if area.id == 'calidad':
                st.markdown(mini_temperatura(), unsafe_allow_html=True)
