"""Piezas de interfaz comunes: encabezado, migas de pan, pagina 'proximamente' y pie."""
import streamlit as st

from core.i18n import tr
from core.registry import PAGINA_INICIO, buscar


def encabezado():
    """Barra superior con las banderas (igual en todas las paginas)."""
    st.markdown('<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;border-bottom:1px solid #28435a;padding:4px 0 18px"><div style="font-weight:800;letter-spacing:.11em;color:#f0f8ff;font-size:1rem"><img alt="Bandera de Colombia" title="Colombia" src="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI2MCIgaGVpZ2h0PSI0MCIgdmlld0JveD0iMCAwIDYwIDQwIj48cmVjdCB3aWR0aD0iNjAiIGhlaWdodD0iMjAiIGZpbGw9IiNGQ0QxMTYiLz48cmVjdCB5PSIyMCIgd2lkdGg9IjYwIiBoZWlnaHQ9IjEwIiBmaWxsPSIjMDAzODkzIi8+PHJlY3QgeT0iMzAiIHdpZHRoPSI2MCIgaGVpZ2h0PSIxMCIgZmlsbD0iI0NFMTEyNiIvPjwvc3ZnPg==" style="width:33px;height:22px;object-fit:cover;border-radius:3px;vertical-align:middle;margin-right:10px;box-shadow:0 0 0 1px #ffffff44"/> CASA LUKER <span style="color:#ffffff">INTELLIGENCE</span> <img alt="Bandera del Reino Unido" title="United Kingdom" src="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI2MCIgaGVpZ2h0PSI0MCIgdmlld0JveD0iMCAwIDYwIDQwIj48cmVjdCB3aWR0aD0iNjAiIGhlaWdodD0iNDAiIGZpbGw9IiMwMTIxNjkiLz48cGF0aCBkPSJNMCAwTDYwIDQwTTYwIDBMMCA0MCIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSI5Ii8+PHBhdGggZD0iTTAgMEw2MCA0ME02MCAwTDAgNDAiIHN0cm9rZT0iI0M4MTAyRSIgc3Ryb2tlLXdpZHRoPSI0Ii8+PHBhdGggZD0iTTMwIDBWNDBNMCAyMEg2MCIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIxMyIvPjxwYXRoIGQ9Ik0zMCAwVjQwTTAgMjBINjAiIHN0cm9rZT0iI0M4MTAyRSIgc3Ryb2tlLXdpZHRoPSI3Ii8+PC9zdmc+" style="width:33px;height:22px;object-fit:cover;border-radius:3px;vertical-align:middle;margin-left:10px;box-shadow:0 0 0 1px #ffffff44"/></div><div style="font-size:.76rem;color:#ffffff">COLOMBIA × UNITED KINGDOM · ' + tr('OPERACIONES DE CALIDAD', 'QUALITY OPERATIONS') + '</div></div>',unsafe_allow_html=True)


def migas(url_path: str):
    """Boton de regreso al inicio + ruta 'AREA / MODULO'. No muestra nada en el inicio."""
    encontrado = buscar(url_path)
    if not encontrado:
        return
    area, modulo = encontrado
    with st.container(key='migas'):
        c1, c2 = st.columns([1, 4], vertical_alignment='center')
        c1.page_link(PAGINA_INICIO, label=tr('Inicio', 'Home'), icon=':material/arrow_back:')
        c2.markdown(f'<div class="lk-crumb">{tr(area.titulo).upper()} &nbsp;/&nbsp; <em>{tr(modulo.titulo).upper()}</em></div>',
                    unsafe_allow_html=True)


def proximamente(titulo, descripcion, incluira):
    """Pagina provisional para modulos en construccion. Cada texto puede ser ('Español', 'English')."""
    items = ''.join(f'<li>{tr(x) if isinstance(x, tuple) else x}</li>' for x in incluira)
    st.markdown(f'''<div class="lk-soon">
      <span class="lk-badge">{tr('PRÓXIMAMENTE', 'COMING SOON')}</span>
      <h2>{tr(titulo) if isinstance(titulo, tuple) else titulo}</h2>
      <p>{tr(descripcion) if isinstance(descripcion, tuple) else descripcion}</p>
      <p style="margin-top:18px;font-weight:700">{tr('Qué incluirá:', 'What it will include:')}</p>
      <ul>{items}</ul>
    </div>''', unsafe_allow_html=True)


def pie():
    st.markdown('<div style="border-top:1px solid #27435c;margin-top:30px;padding-top:14px;color:#ffffff;'
                'font-size:.72rem">CASA LUKER INTELLIGENCE · DİNÇER Logistics · Source-aware analytics</div>',
                unsafe_allow_html=True)
