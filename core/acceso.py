"""Clave general del portal. Vive en Streamlit > Settings > Secrets, nunca en GitHub:

    [acceso]
    clave = "la-clave-que-elijan"

Se pide una vez por sesion, antes de mostrar cualquier pagina. Si no esta configurada, el portal queda abierto
y se muestra un aviso.
"""
import hmac
import time

import streamlit as st

from core.i18n import tr


def _clave_general() -> str:
    try:
        return str(st.secrets.get('acceso', {}).get('clave', '') or '').strip()
    except Exception:
        return ''


def exigir_clave_general() -> None:
    """Detiene el portal hasta que se ingrese la clave general (una vez por sesion)."""
    correcta = _clave_general()
    if not correcta:
        st.warning(tr('🔓 El portal no tiene clave de acceso. Configúrala en Secrets ([acceso] clave) antes de compartir el link.',
                      '🔓 The portal has no access password. Set it in Secrets ([acceso] clave) before sharing the link.'))
        return
    if st.session_state.get('acceso_portal'):
        return
    st.markdown('''<style>
.lk-login{max-width:440px;margin:40px auto 18px;text-align:center;background:linear-gradient(160deg,#173049,#10223a);
border:1px solid #2d4a62;border-radius:18px;padding:30px 28px 22px;box-shadow:0 14px 40px rgba(0,0,0,.35)}
.lk-login .ic{font-size:2.2rem;margin-bottom:6px}
.lk-login h2{margin:4px 0 6px;color:#fff!important;font-size:1.5rem}
.lk-login p{color:#c9d8e4!important;font-size:.92rem;margin:0}
.st-key-form_acceso_portal{max-width:440px;margin:0 auto}
</style>''', unsafe_allow_html=True)
    st.markdown(f'<div class="lk-login"><div class="ic">🔒</div><h2>Casa Luker Intelligence</h2>'
                f'<p>{tr("Ingresa la clave para entrar al portal.", "Enter the password to access the portal.")}</p></div>',
                unsafe_allow_html=True)
    with st.form('form_acceso_portal', clear_on_submit=True, border=False):
        valor = st.text_input(tr('Clave', 'Password'), type='password', label_visibility='collapsed',
                              placeholder=tr('Clave de acceso', 'Access password'))
        if st.form_submit_button(tr('Entrar', 'Enter'), use_container_width=True, type='primary'):
            if hmac.compare_digest(valor.strip().encode(), correcta.encode()):
                st.session_state['acceso_portal'] = True
                st.session_state.pop('acceso_intentos', None)
                st.rerun()
            n = st.session_state.get('acceso_intentos', 0) + 1
            st.session_state['acceso_intentos'] = n
            if n >= 5:
                time.sleep(min(10, n))   # frena intentos repetidos
            st.error(tr('Clave incorrecta.', 'Incorrect password.'))
    st.stop()


def exigir_codigo(clave: str, titulo: str) -> None:
    """Compatibilidad: antes habia un codigo por modulo. Ahora todo el portal usa la clave general."""
    return None
