"""Acceso a datos compartido por las paginas."""
from pathlib import Path

import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent   # carpeta del repositorio


def ruta_csv_temperatura() -> Path | None:
    """chart_reconstruction.csv en la raiz del repo o en data/."""
    for p in (RAIZ / 'chart_reconstruction.csv', RAIZ / 'data' / 'chart_reconstruction.csv'):
        if p.is_file():
            return p
    return None


@st.cache_data(ttl=600, show_spinner=False)
def resumen_temperatura():
    """Ultimo dia medido y cumplimiento de los ultimos 7 dias medidos, para la tarjeta del inicio."""
    p = ruta_csv_temperatura()
    if p is None:
        return None
    try:
        d = pd.read_csv(p, parse_dates=['date'])
        medidos = d[d.series.ne('Estimated missing day')].sort_values('date')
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
