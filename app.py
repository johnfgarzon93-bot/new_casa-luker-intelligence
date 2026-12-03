"""
Casa Luker Intelligence - portal principal.

Este archivo solo arma el portal: estilo, encabezado, idioma, menu de paginas y migas de pan.
Las areas y modulos se definen en core/registry.py; cada pagina vive en views/<area>/<modulo>.py
"""
import streamlit as st

st.set_page_config(page_title='Casa Luker | Intelligence', page_icon='◈',
                   layout='wide', initial_sidebar_state='collapsed')

from core import theme, ui                                           # noqa: E402
from core.i18n import selector, tr                                   # noqa: E402
from core.acceso import exigir_clave_general                         # noqa: E402
from core.registry import AREAS, PAGINA_INICIO, archivo, ruta        # noqa: E402

theme.aplicar()
ui.encabezado()
selector()          # Español / English: va antes de armar las paginas para que los titulos salgan traducidos

paginas = [st.Page(PAGINA_INICIO, title=tr('Casa Luker | Inicio', 'Casa Luker | Home'),
                   icon=':material/home:', default=True)]
for area in AREAS:
    for modulo in area.modulos:
        paginas.append(st.Page(archivo(area, modulo),
                               title=f'{tr(modulo.titulo)} · {tr(area.titulo)} | Casa Luker',
                               icon=modulo.icono,
                               url_path=ruta(area, modulo)))

# El menu lateral queda oculto: la navegacion se hace desde las tarjetas del inicio.
pagina = st.navigation(paginas, position='hidden')
exigir_clave_general()   # una sola clave para todo el portal ([acceso] clave en Secrets)

ui.migas(pagina.url_path)
pagina.run()
ui.pie()
