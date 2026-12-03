"""Acceso a datos compartido por las paginas."""
import io
from pathlib import Path

import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent  # carpeta del repositorio
COLUMNAS_TEMPERATURA = {'date', 'temperature_c', 'series', 'source_quality'}


def ruta_csv_temperatura() -> Path | None:
    """chart_reconstruction.csv en la raiz del repo o en data/ (respaldo si Drive no esta disponible)."""
    for p in (RAIZ / 'chart_reconstruction.csv', RAIZ / 'data' / 'chart_reconstruction.csv'):
        if p.is_file():
            return p
    return None


def _csv_temperatura_drive():
    """(bytes, nombre) del CSV mas reciente en la carpeta de Drive de temperatura ([drive] temperatura_folder_id)."""
    try:
        carpeta = str(st.secrets.get('drive', {}).get('temperatura_folder_id', '')).strip()
    except Exception:
        carpeta = ''
    if not carpeta:
        return None, ''
    from core import fuentes as fu   # aqui para evitar import circular
    if not fu._secretos('gcp_service_account'):
        return None, ''
    csvs = [a for a in fu._listar_drive(carpeta) if a.nombre.lower().endswith('.csv')]
    if not csvs:
        return None, ''
    preferidos = [a for a in csvs if 'chart_reconstruction' in a.nombre.lower()] or csvs
    a = max(preferidos, key=lambda x: x.modificado)
    return fu.contenido('drive', a.ref, a.mime, str(a.modificado)), a.nombre


@st.cache_data(ttl=600, show_spinner=False)
def leer_temperatura():
    """(datos, origen, aviso). Usa el CSV de Drive; si falta o no tiene el formato esperado, usa el del repositorio."""
    aviso = ''
    try:
        raw, nombre = _csv_temperatura_drive()
        if raw:
            d = pd.read_csv(io.BytesIO(raw), parse_dates=['date'])
            faltan = COLUMNAS_TEMPERATURA - set(d.columns)
            if not faltan:
                return d, f'drive:{nombre}', ''
            aviso = (f'El archivo {nombre} de Drive no tiene las columnas {", ".join(sorted(faltan))}; '
                     'se muestran los datos guardados en el portal.')
    except Exception as e:
        aviso = f'No se pudo leer la carpeta de temperatura en Drive ({type(e).__name__}); se muestran los datos guardados en el portal.'
    p = ruta_csv_temperatura()
    if p is None:
        return None, '', aviso
    return pd.read_csv(p, parse_dates=['date']), 'repo', aviso


@st.cache_data(ttl=600, show_spinner=False)
def resumen_temperatura():
    """Ultimo dia medido y cumplimiento de los ultimos 7 dias medidos, para la tarjeta del inicio."""
    try:
        d, _, _ = leer_temperatura()
        if d is None:
            return None
        d = d.copy()
        d['temperature_c'] = pd.to_numeric(d['temperature_c'], errors='coerce')
        medidos = d[d.series.ne('Estimated missing day')].dropna(subset=['date', 'temperature_c']).sort_values('date')
        if medidos.empty:
            return None
        ultimo = medidos.iloc[-1]
        ult7 = medidos.tail(7)
        return {
            'fecha': ultimo.date,
            'valor': float(ultimo.temperature_c),
            'en_objetivo_7d': int(ult7.temperature_c.between(18, 20).sum()),
            'dias_7d': len(ult7),
        }
    except Exception:
        return None
