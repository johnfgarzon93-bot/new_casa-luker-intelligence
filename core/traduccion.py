"""Traducción automática (español → inglés) del texto libre que viene de los Excel, para la vista en inglés.

Usa el servicio público de Google Translate y, si falla, MyMemory. Solo se guardan las traducciones logradas;
si no hay servicio, se deja el texto original (nunca se rompe la página).
"""
from concurrent.futures import ThreadPoolExecutor

import requests
import streamlit as st


def _uno(t: str, destino: str):
    try:
        r = requests.get('https://translate.googleapis.com/translate_a/single',
                         params={'client': 'gtx', 'sl': 'es', 'tl': destino, 'dt': 't', 'q': t}, timeout=10)
        out = ''.join(p[0] for p in r.json()[0] if p and p[0])
        if out.strip():
            return out
    except Exception:
        pass
    try:
        r = requests.get('https://api.mymemory.translated.net/get', params={'q': t[:480], 'langpair': f'es|{destino}'}, timeout=10)
        out = r.json()['responseData']['translatedText']
        return out if out and 'MYMEMORY WARNING' not in out.upper() else None
    except Exception:
        return None


@st.cache_resource(show_spinner=False)
def _memoria() -> dict:
    return {}


def traducir(textos, destino: str = 'en') -> dict:
    """{texto original: traducción} para una lista de textos."""
    mem = _memoria()
    textos = [t for t in textos if isinstance(t, str)]
    pend = sorted({t for t in textos if t.strip() and (destino, t) not in mem})
    if pend:
        with ThreadPoolExecutor(8) as ex:
            for t, res in zip(pend, ex.map(lambda x: _uno(x, destino), pend)):
                if res:
                    mem[(destino, t)] = res
    return {t: mem.get((destino, t), t) for t in textos}


def traducir_df(df, columnas, destino: str = 'en'):
    """Copia del DataFrame con las columnas de texto traducidas."""
    if df is None or df.empty:
        return df
    cols = [c for c in columnas if c in df.columns]
    tr = traducir([x for c in cols for x in df[c]], destino)
    df = df.copy()
    for c in cols:
        df[c] = [tr.get(x, x) if isinstance(x, str) else x for x in df[c]]
    return df
