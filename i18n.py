"""Idioma del portal (Español / English).

Uso en cualquier pagina:
    from core.i18n import tr
    st.title(tr('Tendencias de temperatura', 'Temperature trends'))
"""
import streamlit as st

IDIOMAS = {'es': 'Español', 'en': 'English'}
IDIOMA_POR_DEFECTO = 'es'


def idioma() -> str:
    return st.session_state.get('lang', IDIOMA_POR_DEFECTO)


def tr(es, en=None):
    """Devuelve el texto en el idioma activo. Acepta tr('es', 'en') o tr(('es', 'en'))."""
    if en is None and isinstance(es, (tuple, list)):
        es, en = es
    return en if idioma() == 'en' else es


def selector():
    """Selector Español / English. Recuerda la eleccion en la sesion y en el link (?lang=en)."""
    if 'lang' not in st.session_state:
        desde_link = st.query_params.get('lang')
        st.session_state.lang = desde_link if desde_link in IDIOMAS else IDIOMA_POR_DEFECTO
    with st.container(key='lang_selector'):
        st.radio('Idioma / Language', list(IDIOMAS), format_func=IDIOMAS.get,
                 key='lang', horizontal=True, label_visibility='collapsed')
    st.query_params['lang'] = st.session_state.lang
