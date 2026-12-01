"""Idioma del portal (Español / English).

Uso en cualquier pagina:
    from core.i18n import tr
    st.title(tr('Tendencias de temperatura', 'Temperature trends'))
"""
import streamlit as st

IDIOMAS = {'es': 'Español', 'en': 'English'}
IDIOMA_POR_DEFECTO = 'es'


def idioma() -> str:
    # La primera vez toma el idioma del link (?lang=en); asi el encabezado ya sale en el idioma correcto.
    if 'lang' not in st.session_state:
        desde_link = st.query_params.get('lang')
        st.session_state.lang = desde_link if desde_link in IDIOMAS else IDIOMA_POR_DEFECTO
    return st.session_state.lang


def tr(es, en=None):
    """Devuelve el texto en el idioma activo. Acepta tr('es', 'en') o tr(('es', 'en'))."""
    if en is None and isinstance(es, (tuple, list)):
        es, en = es
    return en if idioma() == 'en' else es


def _al_cambiar():
    """Si el usuario vuelve a hacer clic en el idioma activo (lo deselecciona), se mantiene el actual."""
    elegido = st.session_state.get('lang_boton')
    if elegido:
        st.session_state.lang = elegido
    else:
        st.session_state.lang_boton = st.session_state.lang


def selector():
    """Botones Español | English arriba a la derecha. Recuerda la eleccion en la sesion y en el link (?lang=en)."""
    idioma()
    if st.session_state.get('lang_boton') is None:
        st.session_state.lang_boton = st.session_state.lang
    with st.container(key='lang_selector'):
        st.segmented_control('Idioma / Language', list(IDIOMAS), format_func=IDIOMAS.get,
                             key='lang_boton', on_change=_al_cambiar, label_visibility='collapsed')
    st.query_params['lang'] = st.session_state.lang
