"""
Datos de mercado para el modulo de Estrategia. Todas las fuentes son publicas y gratuitas.
Cada funcion guarda el resultado en cache (se refresca sola) y devuelve None si la fuente falla,
para que la pagina nunca se caiga por una fuente externa.

Fuentes:
  - Futuros (cacao, cafe, azucar, Brent, FTSE): Yahoo Finance (chart API, sin clave)
  - Divisas EUR / GBP / USD: Banco Central Europeo via Frankfurter (api.frankfurter.dev)
  - TRM (USD/COP): Superintendencia Financiera via datos.gov.co
  - Cacao mensual largo plazo: FMI via FRED (serie PCOCOUSDM, USD/tonelada)
  - Noticias: BBC Business (RSS) y Google News (LBC, cacao, competidores)
  - Clima Londres: modelo del Met Office (UKMO) via Open-Meteo
"""
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import io
import xml.etree.ElementTree as ET

import pandas as pd
import requests
import streamlit as st

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                    '(KHTML, like Gecko) Chrome/124.0 Safari/537.36'}
TIMEOUT = 12

# simbolo Yahoo -> (nombre ES, nombre EN, unidad)
FUTUROS = {
    'CC=F': ('Cacao ICE NY', 'Cocoa ICE NY', 'USD/t'),
    'KC=F': ('Café arábica', 'Arabica coffee', 'USc/lb'),
    'SB=F': ('Azúcar n.º 11', 'Sugar No. 11', 'USc/lb'),
    'BZ=F': ('Petróleo Brent', 'Brent crude', 'USD/bbl'),
    '^FTSE': ('FTSE 100', 'FTSE 100', 'pts'),
}


def _get(url, **kw):
    r = requests.get(url, headers=UA, timeout=TIMEOUT, **kw)
    r.raise_for_status()
    return r


# ----------------------------------------------------------------------------- futuros
@st.cache_data(ttl=3600, show_spinner=False)
def futuro(simbolo: str, rango: str = '1y'):
    """Serie diaria de cierre de un futuro/indice en Yahoo. DataFrame [date, close] o None."""
    for host in ('query1', 'query2'):
        try:
            j = _get(f'https://{host}.finance.yahoo.com/v8/finance/chart/{simbolo}',
                     params={'range': rango, 'interval': '1d'}).json()
            res = j['chart']['result'][0]
            d = pd.DataFrame({'date': pd.to_datetime(res['timestamp'], unit='s').normalize().astype('datetime64[ns]'),
                              'close': res['indicators']['quote'][0]['close']}).dropna()
            if d.empty:
                continue
            return d.drop_duplicates('date', keep='last').reset_index(drop=True)
        except Exception:
            continue
    return None


# ----------------------------------------------------------------------------- divisas
@st.cache_data(ttl=3600, show_spinner=False)
def divisas_bce(dias: int = 400):
    """Tasas diarias del BCE: EURUSD, GBPUSD, EURGBP y unidades por dolar de JPY, CNY y CHF. DataFrame o None."""
    inicio = (date.today() - timedelta(days=dias)).isoformat()
    for base in ('https://api.frankfurter.dev/v1', 'https://api.frankfurter.app'):
        try:
            j = _get(f'{base}/{inicio}..', params={'from': 'USD', 'to': 'EUR,GBP,JPY,CNY,CHF'}).json()
            filas = [{'date': pd.Timestamp(k), 'usd_eur': v['EUR'], 'usd_gbp': v['GBP'],
                      'USDJPY': v.get('JPY'), 'USDCNY': v.get('CNY'), 'USDCHF': v.get('CHF')}
                     for k, v in j['rates'].items()]
            d = pd.DataFrame(filas).sort_values('date')
            d['EURUSD'] = 1 / d.usd_eur          # dolares por euro
            d['GBPUSD'] = 1 / d.usd_gbp          # dolares por libra
            d['EURGBP'] = d.usd_gbp / d.usd_eur  # libras por euro
            return d[['date', 'EURUSD', 'GBPUSD', 'EURGBP', 'USDJPY', 'USDCNY', 'USDCHF']].reset_index(drop=True)
        except Exception:
            continue
    return None


@st.cache_data(ttl=3600, show_spinner=False)
def trm(dias: int = 400):
    """TRM oficial (pesos por dolar). DataFrame [date, TRM] o None."""
    try:
        j = _get('https://www.datos.gov.co/resource/32sa-8pi3.json',
                 params={'$limit': dias, '$order': 'vigenciadesde DESC'}).json()
        d = pd.DataFrame(j)
        d = pd.DataFrame({'date': pd.to_datetime(d.vigenciadesde).dt.normalize(),
                          'TRM': pd.to_numeric(d.valor, errors='coerce')}).dropna()
        d = d.sort_values('date').reset_index(drop=True)
        if not d.empty:
            return d
    except Exception:
        pass
    # Respaldo si datos.gov.co no responde: USD/COP de mercado en Yahoo Finance
    y = futuro('COP=X', '1y' if dias > 120 else '3mo')
    if y is not None and not y.empty:
        return y.rename(columns={'close': 'TRM'})[['date', 'TRM']].tail(dias).reset_index(drop=True)
    return None


def tabla_divisas():
    """Une BCE + TRM y calcula cruces con el peso: EURCOP, GBPCOP. Rellena dias sin dato hacia adelante."""
    bce, t = divisas_bce(), trm()
    if bce is None and t is None:
        return None
    if bce is None:
        return t.assign(date=t.date.astype('datetime64[ns]'))
    if t is None:
        return bce.assign(date=bce.date.astype('datetime64[ns]'))
    bce['date'] = bce.date.astype('datetime64[ns]')
    t['date'] = t.date.astype('datetime64[ns]')
    d = pd.merge(bce, t, on='date', how='outer').sort_values('date').ffill().dropna(subset=['EURUSD', 'GBPUSD', 'TRM'])
    d['EURCOP'] = d.EURUSD * d.TRM
    d['GBPCOP'] = d.GBPUSD * d.TRM
    return d.reset_index(drop=True)


# ----------------------------------------------------------------------------- cacao largo plazo
@st.cache_data(ttl=6 * 3600, show_spinner=False)
def cacao_mensual_fmi():
    """Precio mensual del cacao (FMI, USD/t). Promedio ICCO de Londres y Nueva York. DataFrame o None."""
    try:
        txt = _get('https://fred.stlouisfed.org/graph/fredgraph.csv', params={'id': 'PCOCOUSDM'}).text
        d = pd.read_csv(io.StringIO(txt))
        d.columns = ['date', 'close']
        d['date'] = pd.to_datetime(d.date)
        d['close'] = pd.to_numeric(d.close, errors='coerce')
        return d.dropna().reset_index(drop=True)
    except Exception:
        return None


# ----------------------------------------------------------------------------- noticias
def _google_news(q: str, idioma: str = 'en') -> str:
    if idioma == 'es':
        return f'https://news.google.com/rss/search?q={requests.utils.quote(q)}&hl=es-419&gl=CO&ceid=CO:es-419'
    return f'https://news.google.com/rss/search?q={requests.utils.quote(q)}&hl=en-GB&gl=GB&ceid=GB:en'


FEEDS = {
    'bbc': 'https://feeds.bbci.co.uk/news/business/rss.xml',
    'lbc': _google_news('site:lbc.co.uk (economy OR business OR London OR cost of living)'),
    'cacao_en': _google_news('cocoa prices OR cocoa market OR chocolate industry when:7d'),
    'cacao_es': _google_news('precio del cacao OR mercado del cacao when:7d', 'es'),
    'competencia': _google_news('"Luker Chocolate" OR "Barry Callebaut" OR Callebaut OR Valrhona OR "Cacao Barry" '
                                'OR "Republica del Cacao" OR Domori OR Keylink when:30d'),
}


@st.cache_data(ttl=1800, show_spinner=False)
def noticias(clave: str, maximo: int = 8):
    """Titulares de un feed RSS: lista de dicts {titulo, link, fuente, fecha} o None."""
    try:
        raiz = ET.fromstring(_get(FEEDS[clave]).content)
        salida = []
        for it in raiz.iter('item'):
            titulo = (it.findtext('title') or '').strip()
            fuente = (it.findtext('source') or '').strip()
            if fuente and titulo.endswith(' - ' + fuente):      # Google News agrega " - Fuente" al titulo
                titulo = titulo[: -len(' - ' + fuente)]
            try:
                fecha = parsedate_to_datetime(it.findtext('pubDate'))
            except Exception:
                fecha = None
            salida.append({'titulo': titulo, 'link': (it.findtext('link') or '').strip(),
                           'fuente': fuente or ('BBC News' if clave == 'bbc' else ''), 'fecha': fecha})
        salida.sort(key=lambda x: x['fecha'] or datetime(1970, 1, 1, tzinfo=timezone.utc), reverse=True)
        return salida[:maximo] or None
    except Exception:
        return None


# ----------------------------------------------------------------------------- especulacion (CFTC)
@st.cache_data(ttl=6 * 3600, show_spinner=False)
def especulacion_cacao(semanas: int = 156):
    """Posiciones semanales en futuros de cacao ICE US (CFTC, informe desagregado).
    mm = fondos de inversion (Managed Money, especuladores); com = productores/procesadores (coberturas).
    DataFrame [date, oi, mm_long, mm_short, mm_net, com_net, mm_pct_oi] o None."""
    try:
        j = _get('https://publicreporting.cftc.gov/resource/72hh-3qpy.json',
                 params={'cftc_contract_market_code': '073732', '$order': 'report_date_as_yyyy_mm_dd DESC',
                         '$limit': semanas}).json()
        d = pd.DataFrame(j)
        num = lambda c: pd.to_numeric(d[c], errors='coerce')
        out = pd.DataFrame({'date': pd.to_datetime(d.report_date_as_yyyy_mm_dd).astype('datetime64[ns]'),
                            'oi': num('open_interest_all'),
                            'mm_long': num('m_money_positions_long_all'), 'mm_short': num('m_money_positions_short_all'),
                            'com_long': num('prod_merc_positions_long'), 'com_short': num('prod_merc_positions_short')})
        out['mm_net'] = out.mm_long - out.mm_short
        out['com_net'] = out.com_long - out.com_short
        out['mm_pct_oi'] = out.mm_net / out.oi * 100
        return out.dropna(subset=['mm_net']).sort_values('date').reset_index(drop=True)
    except Exception:
        return None


# ----------------------------------------------------------------------------- macro Reino Unido / EE. UU.
ONS_SERIES = {'cpi_uk': 'd7g7',          # IPC Reino Unido, tasa anual
              'cpi_choc_uk': 'd7ho'}     # IPC Reino Unido 01.1.8 azucar, chocolate y confiteria, tasa anual


@st.cache_data(ttl=12 * 3600, show_spinner=False)
def ons_mensual(clave: str):
    """Serie mensual de la ONS (CSV oficial). DataFrame [date, value] o None."""
    import csv
    import re
    try:
        txt = _get('https://www.ons.gov.uk/generator',
                   params={'format': 'csv', 'uri': f'/economy/inflationandpriceindices/timeseries/{ONS_SERIES[clave]}/mm23'}).text
        filas = []
        for fila in csv.reader(io.StringIO(txt)):
            if len(fila) >= 2 and re.fullmatch(r'\d{4} [A-Z]{3}', fila[0].strip()):
                filas.append((pd.to_datetime(fila[0].strip().title(), format='%Y %b'), pd.to_numeric(fila[1], errors='coerce')))
        d = pd.DataFrame(filas, columns=['date', 'value']).dropna()
        return d.sort_values('date').reset_index(drop=True) if not d.empty else None
    except Exception:
        return None


@st.cache_data(ttl=12 * 3600, show_spinner=False)
def ipc_eeuu():
    """Inflacion anual de EE. UU. (CPI-U, BLS via FRED). DataFrame [date, value] o None."""
    try:
        d = pd.read_csv(io.StringIO(_get('https://fred.stlouisfed.org/graph/fredgraph.csv', params={'id': 'CPIAUCSL'}).text))
        d.columns = ['date', 'idx']
        d['date'] = pd.to_datetime(d.date)
        d['idx'] = pd.to_numeric(d.idx, errors='coerce')
        d['value'] = (d.idx / d.idx.shift(12) - 1) * 100
        return d[['date', 'value']].dropna().reset_index(drop=True)
    except Exception:
        return None


# ----------------------------------------------------------------------------- clima Londres
@st.cache_data(ttl=1800, show_spinner=False)
def clima_londres():
    """Temperatura actual en Londres con el modelo del Met Office (UKMO). dict o None."""
    base = {'latitude': 51.5074, 'longitude': -0.1278, 'timezone': 'Europe/London',
            'current': 'temperature_2m,apparent_temperature',
            'daily': 'temperature_2m_max,temperature_2m_min', 'forecast_days': 1}
    for modelo in ('ukmo_seamless', None):
        try:
            p = dict(base, **({'models': modelo} if modelo else {}))
            j = _get('https://api.open-meteo.com/v1/forecast', params=p).json()
            return {'temp': j['current']['temperature_2m'], 'sensacion': j['current']['apparent_temperature'],
                    'max': j['daily']['temperature_2m_max'][0], 'min': j['daily']['temperature_2m_min'][0],
                    'modelo': 'Met Office UKMO' if modelo else 'Open-Meteo'}
        except Exception:
            continue
    return None


# ----------------------------------------------------------------------------- calculos
def variacion(serie: pd.DataFrame, dias: int, col: str = 'close'):
    """% de cambio entre el ultimo dato y el dato de hace `dias` dias calendario (o el mas cercano antes)."""
    if serie is None or serie.empty:
        return None
    ultimo = serie.iloc[-1]
    previos = serie[serie.date <= ultimo.date - pd.Timedelta(days=dias)]
    if previos.empty:
        return None
    ref = previos.iloc[-1][col]
    return (ultimo[col] / ref - 1) * 100 if ref else None


def volatilidad_anual(serie: pd.DataFrame, ventana: int = 30, col: str = 'close'):
    """Volatilidad anualizada (%) de los rendimientos diarios de las ultimas `ventana` sesiones."""
    if serie is None or len(serie) < ventana + 1:
        return None
    r = serie[col].pct_change().dropna().tail(ventana)
    return float(r.std() * (252 ** 0.5) * 100)
