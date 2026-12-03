"""Codigo de acceso por modulo. Los codigos viven en Streamlit > Settings > Secrets, nunca en GitHub:

    [codigos]
    inspecciones = "el-codigo-que-elijan"

Si un modulo no tiene codigo configurado, se muestra un aviso y la pagina queda abierta.
"""
import hmac

import streamlit as st

from core.i18n import tr


def _codigo(clave: str) -> str:
    try:
        return str(st.secrets.get('codigos', {}).get(clave, '') or '')
    except Exception:
        return ''


def exigir_codigo(clave: str, titulo: str) -> None:
    """Detiene la pagina hasta que se ingrese el codigo correcto (se pide una vez por sesion)."""
    correcto = _codigo(clave)
    if not correcto:
        st.warning(tr('🔓 Este módulo aún no tiene código de acceso. Configúralo en Secrets ([codigos]) antes de compartir el link.',
                      '🔓 This module has no access code yet. Set it in Secrets ([codigos]) before sharing the link.'))
        return
    if st.session_state.get(f'acceso_{clave}'):
        return
    st.markdown(f'<div class="lk-soon" style="max-width:520px;margin:30px auto"><span class="lk-badge">🔒 '
                f'{tr("ACCESO RESTRINGIDO", "RESTRICTED ACCESS")}</span><h2>{titulo}</h2>'
                f'<p>{tr("Ingresa el código de acceso para ver este módulo.", "Enter the access code to view this module.")}</p></div>',
                unsafe_allow_html=True)
    with st.form(f'form_acceso_{clave}', clear_on_submit=True):
        valor = st.text_input(tr('Código', 'Code'), type='password')
        if st.form_submit_button(tr('Entrar', 'Enter'), use_container_width=True):
            if hmac.compare_digest(valor.strip(), correcto):
                st.session_state[f'acceso_{clave}'] = True
                st.rerun()
            st.error(tr('Código incorrecto.', 'Incorrect code.'))
    st.stop()
