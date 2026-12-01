"""Estrategia / Inteligencia estrategica: cinta de mercado, cacao, divisas, noticias, competidores y elasticidad."""
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import estrategia_datos as ed
from core import mercados as mk
from core.i18n import idioma, tr
from core.theme import AQUA, GOLD, SKY

ROJO, VERDE = '#f17b85', '#59dfd0'
ahora_londres = datetime.now(ZoneInfo('Europe/London'))

# ============================================================================ estilos propios de la pagina
st.markdown('''<style>
.lk-ticker{position:relative;overflow:hidden;white-space:nowrap;border:1px solid #2b4a63;border-radius:12px;
 background:linear-gradient(90deg,#050d18,#0b1a2c 50%,#050d18);margin:14px 0 18px;padding:11px 0}
.lk-ticker:before,.lk-ticker:after{content:"";position:absolute;top:0;width:60px;height:100%;z-index:2}
.lk-ticker:before{left:0;background:linear-gradient(90deg,#050d18,transparent)}
.lk-ticker:after{right:0;background:linear-gradient(270deg,#050d18,transparent)}
.lk-track{display:inline-flex;gap:0;animation:lk-scroll 75s linear infinite}
.lk-ticker:hover .lk-track{animation-play-state:paused}
@keyframes lk-scroll{from{transform:translateX(0)}to{transform:translateX(-50%)}}
.lk-tk{display:inline-flex;align-items:baseline;gap:8px;padding:0 22px;border-right:1px solid #22384d;font-size:.88rem}
.lk-tk .n{color:#a7f1e8!important;font-weight:700;letter-spacing:.04em;font-size:.76rem}
.lk-tk .v{font-weight:800;font-variant-numeric:tabular-nums}
.lk-tk .u{color:#59dfd0!important;font-weight:700}.lk-tk .d{color:#f17b85!important;font-weight:700}
.lk-tk .f{color:#9fb6c9!important}
.lk-news a{color:#fff!important;text-decoration:none;font-weight:600;line-height:1.35}
.lk-news a:hover{color:#59dfd0!important}
.lk-news li{margin:0 0 12px;list-style:none}.lk-news ul{padding:0;margin:0}
.lk-news small{color:#9fb6c9!important;font-size:.74rem}
.lk-card{background:linear-gradient(160deg,#173049,#10223a);border:1px solid #2d4a62;border-radius:14px;
 padding:16px 18px;margin-bottom:12px;height:100%}
.lk-card h4{margin:0 0 4px!important;font-size:1.02rem!important}
.lk-tag{display:inline-block;font-size:.68rem;font-weight:800;letter-spacing:.08em;border-radius:999px;
 padding:2px 9px;margin-bottom:8px;border:1px solid #3d607a;color:#a7f1e8!important}
.lk-note{font-size:.8rem;color:#c9d8e4!important;line-height:1.5}
@media(max-width:760px){.lk-tk{padding:0 14px;font-size:.8rem}.lk-track{animation-duration:55s}}
</style>''', unsafe_allow_html=True)


def fmt(v, dec=2):
    if v is None or pd.isna(v):
        return '—'
    s = f'{v:,.{dec}f}'
    return s.replace(',', 'X').replace('.', ',').replace('X', '.') if idioma() == 'es' else s


def pct(v):
    return '—' if v is None or pd.isna(v) else ('+' if v >= 0 else '') + fmt(v, 2) + '%'


def ultimo_y_cambio(df, col='close'):
    if df is None or len(df) < 2:
        return (None if df is None or df.empty else df[col].iloc[-1]), None
    a, b = df[col].iloc[-1], df[col].iloc[-2]
    return a, (a / b - 1) * 100 if b else None


def layout(fig, alto=360, ytitulo=''):
    fig.update_layout(height=alto, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                      font=dict(color='#ffffff', size=12), margin=dict(l=8, r=8, t=10, b=10),
                      hovermode='x unified', legend=dict(orientation='h', y=-0.18, x=0, bgcolor='rgba(0,0,0,0)'),
                      xaxis=dict(showgrid=True, gridcolor='#22384d'),
                      yaxis=dict(showgrid=True, gridcolor='#22384d', title=ytitulo))
    return fig


def cfg():
    return {'responsive': True, 'displaylogo': False, 'displayModeBar': False}


# ============================================================================ datos
with st.spinner(tr('Consultando mercados…', 'Fetching market data…')):
    fut = {s: mk.futuro(s) for s in mk.FUTUROS}
    fx = mk.tabla_divisas()
    clima = mk.clima_londres()

cacao = fut.get('CC=F')
if cacao is not None and fx is not None:
    cacao_fx = pd.merge_asof(cacao.sort_values('date'), fx.sort_values('date'), on='date', direction='backward')
else:
    cacao_fx = None

# ============================================================================ encabezado
st.markdown(f'<div style="margin:18px 0 5px;color:#59dfd0;font-size:.73rem;font-weight:700;letter-spacing:.14em">'
            f'{tr("ESTRATEGIA / INTELIGENCIA DE MERCADO", "STRATEGY / MARKET INTELLIGENCE")}</div>',
            unsafe_allow_html=True)
st.title(tr('Inteligencia estratégica', 'Strategic intelligence'))
c1, c2 = st.columns([5, 1], vertical_alignment='center')
c1.caption(tr(f'Cacao, divisas, noticias y competencia · Consultado {ahora_londres:%d %b %Y %H:%M} (hora de Londres) · '
              'Se actualiza solo cada hora (noticias cada 30 min).',
              f'Cocoa, FX, news and competitors · Retrieved {ahora_londres:%d %b %Y %H:%M} (London time) · '
              'Refreshes hourly (news every 30 min).'))
if c2.button(tr('↻ Actualizar', '↻ Refresh'), use_container_width=True):
    for f in (mk.futuro, mk.divisas_bce, mk.trm, mk.cacao_mensual_fmi, mk.noticias, mk.clima_londres):
        f.clear()
    st.rerun()

# ============================================================================ cinta tipo Bloomberg
items = []


def add(nombre, valor, cambio, dec=2, sufijo=''):
    if valor is None or pd.isna(valor):
        return
    if cambio is None or pd.isna(cambio):
        flecha = '<span class="f">·</span>'
    else:
        clase = 'u' if cambio >= 0 else 'd'
        flecha = f'<span class="{clase}">{"▲" if cambio >= 0 else "▼"} {pct(cambio)}</span>'
    items.append(f'<span class="lk-tk"><span class="n">{nombre}</span><span class="v">{fmt(valor, dec)}{sufijo}</span>{flecha}</span>')


for sim, (es, en, unidad) in mk.FUTUROS.items():
    v, c = ultimo_y_cambio(fut.get(sim))
    add(f'{tr(es, en).upper()} <span class="f">{unidad}</span>', v, c, 0 if sim in ('CC=F', '^FTSE') else 2)
if cacao_fx is not None and 'GBPUSD' in cacao_fx:
    gbp = cacao_fx.assign(x=cacao_fx.close / cacao_fx.GBPUSD)
    v, c = ultimo_y_cambio(gbp, 'x')
    add(tr('CACAO EN LIBRAS <span class="f">GBP/t eq.</span>', 'COCOA IN STERLING <span class="f">GBP/t eq.</span>'), v, c, 0)
if fx is not None:
    for col, nombre, dec in (('EURUSD', 'EUR/USD', 4), ('GBPUSD', 'GBP/USD', 4), ('EURGBP', 'EUR/GBP', 4),
                             ('TRM', tr('TRM USD/COP', 'USD/COP (TRM)'), 2), ('EURCOP', 'EUR/COP', 2),
                             ('GBPCOP', 'GBP/COP', 2)):
        if col in fx:
            v, c = ultimo_y_cambio(fx, col)
            add(nombre, v, c, dec)
if clima:
    items.append(f'<span class="lk-tk"><span class="n">{tr("LONDRES", "LONDON")} <span class="f">Met Office</span></span>'
                 f'<span class="v">{fmt(clima["temp"], 1)}°C</span>'
                 f'<span class="f">{tr("máx", "high")} {fmt(clima["max"], 0)}° · {tr("mín", "low")} {fmt(clima["min"], 0)}°</span></span>')

if items:
    fila = ''.join(items)
    st.markdown(f'<div class="lk-ticker"><div class="lk-track">{fila}{fila}</div></div>', unsafe_allow_html=True)
else:
    st.warning(tr('No fue posible conectar con las fuentes de mercado en este momento. Intenta con ↻ Actualizar.',
                  'Market sources are unreachable right now. Try ↻ Refresh.'))

# ============================================================================ KPIs
v_cc, c_cc = ultimo_y_cambio(cacao)
kpis = [(tr('Cacao ICE NY (USD/t)', 'Cocoa ICE NY (USD/t)'), fmt(v_cc, 0), pct(c_cc) if c_cc is not None else None)]
if cacao_fx is not None:
    if 'GBPUSD' in cacao_fx:
        g = cacao_fx.assign(x=cacao_fx.close / cacao_fx.GBPUSD)
        vg, cg = ultimo_y_cambio(g, 'x')
        kpis.append((tr('Cacao equiv. (GBP/t)', 'Cocoa equiv. (GBP/t)'), fmt(vg, 0), pct(cg) if cg is not None else None))
    if 'TRM' in cacao_fx:
        k = cacao_fx.assign(x=cacao_fx.close * cacao_fx.TRM / 1000)
        vk, ck = ultimo_y_cambio(k, 'x')
        kpis.append((tr('Cacao equiv. (COP/kg)', 'Cocoa equiv. (COP/kg)'), fmt(vk, 0), pct(ck) if ck is not None else None))
if fx is not None and 'TRM' in fx:
    vt, ct = ultimo_y_cambio(fx, 'TRM')
    kpis.append(('TRM (COP/USD)', fmt(vt, 2), pct(ct) if ct is not None else None))
with st.container(key='kpi_mobile'):
    cols = st.columns(len(kpis), gap='medium')
    for col, (lbl, val, d) in zip(cols, kpis):
        col.metric(lbl, val, d)

# ============================================================================ pestañas
t_cacao, t_fx, t_mapa, t_comp, t_proc, t_news, t_elas = st.tabs([
    tr('🍫 Cacao', '🍫 Cocoa'), tr('💱 Divisas', '💱 FX'), tr('🌍 Presencia y mercados', '🌍 Footprint & markets'),
    tr('🇬🇧 Competencia UK', '🇬🇧 UK competitors'), tr('🏭 Precios de proceso', '🏭 Processing prices'),
    tr('📰 Noticias', '📰 News'), tr('📐 Elasticidad', '📐 Elasticity')])

# ---------------------------------------------------------------------------- CACAO
with t_cacao:
    if cacao_fx is None and cacao is None:
        st.info(tr('El precio diario del cacao no está disponible ahora.', 'Daily cocoa price is unavailable right now.'))
    else:
        base = cacao_fx if cacao_fx is not None else cacao
        conversiones = {'USD': base.close}
        if 'GBPUSD' in base:
            conversiones['GBP'] = base.close / base.GBPUSD
            conversiones['EUR'] = base.close / base.EURUSD
        if 'TRM' in base:
            conversiones['COP'] = base.close * base.TRM / 1000
        a, b = st.columns([3, 2])
        moneda = a.radio(tr('Moneda', 'Currency'), list(conversiones), horizontal=True, key='est_moneda')
        periodo = b.radio(tr('Periodo', 'Period'), ['3M', '6M', '1A' if idioma() == 'es' else '1Y'],
                          index=2, horizontal=True, key='est_periodo')
        dias = {'3M': 92, '6M': 183}.get(periodo, 366)
        conv = conversiones[moneda]
        serie = pd.DataFrame({'date': base.date, 'close': pd.to_numeric(conv, errors='coerce')}).dropna()
        serie = serie[serie.date >= serie.date.max() - pd.Timedelta(days=dias)]
        unidad = 'COP/kg' if moneda == 'COP' else f'{moneda}/t'
        if serie.empty:
            st.info(tr('No hay tipo de cambio para convertir a esa moneda.', 'No FX rate available for that currency.'))
        else:
            fig = go.Figure(go.Scatter(x=serie.date, y=serie.close, mode='lines', line=dict(color=GOLD, width=2.6),
                                       fill='tozeroy', fillcolor='rgba(241,185,78,.08)',
                                       hovertemplate='%{x|%d %b %Y}<br>%{y:,.0f} ' + unidad + '<extra></extra>'))
            fig.update_yaxes(range=[serie.close.min() * 0.95, serie.close.max() * 1.03])
            st.plotly_chart(layout(fig, 380, unidad), use_container_width=True, config=cfg())
            s1, s2, s3, s4, s5 = st.columns(5)
            s1.metric(tr('1 mes', '1 month'), pct(mk.variacion(serie, 30)))
            s2.metric(tr('3 meses', '3 months'), pct(mk.variacion(serie, 91)))
            s3.metric(tr('Volatilidad 30d', '30d volatility'), pct(mk.volatilidad_anual(serie)))
            s4.metric(tr('Máximo periodo', 'Period high'), fmt(serie.close.max(), 0))
            s5.metric(tr('Mínimo periodo', 'Period low'), fmt(serie.close.min(), 0))

        # ¿Que movio el costo en pesos? precio internacional vs. tasa de cambio (ultimos 3 meses)
        if cacao_fx is not None and 'TRM' in cacao_fx:
            d = cacao_fx.dropna(subset=['TRM'])
            ref = d[d.date <= d.date.max() - pd.Timedelta(days=91)]
            if not ref.empty:
                p0, p1 = ref.close.iloc[-1], d.close.iloc[-1]
                t0, t1 = ref.TRM.iloc[-1], d.TRM.iloc[-1]
                ef_precio, ef_tasa = (p1 / p0 - 1) * 100, (t1 / t0 - 1) * 100
                total = ((p1 * t1) / (p0 * t0) - 1) * 100
                st.markdown(tr('#### ¿Qué movió el costo del cacao en pesos? (3 meses)',
                               '#### What moved cocoa cost in pesos? (3 months)'))
                m1, m2, m3 = st.columns(3)
                m1.metric(tr('Precio internacional (USD)', 'International price (USD)'), pct(ef_precio))
                m2.metric(tr('Tasa de cambio (TRM)', 'Exchange rate (TRM)'), pct(ef_tasa))
                m3.metric(tr('Costo total en COP', 'Total cost in COP'), pct(total))
                st.caption(tr('El costo en pesos combina el precio en dólares y la TRM: (1 + precio) × (1 + tasa) − 1.',
                              'Peso cost combines the dollar price and the TRM: (1 + price) × (1 + rate) − 1.'))

    st.markdown(tr('#### Tendencia de largo plazo · precio mensual (FMI)', '#### Long-term trend · monthly price (IMF)'))
    m = mk.cacao_mensual_fmi()
    if m is None:
        st.info(tr('La serie mensual del FMI no está disponible ahora.', 'The IMF monthly series is unavailable right now.'))
    else:
        m = m[m.date >= '2015-01-01']
        fig = go.Figure(go.Scatter(x=m.date, y=m.close, mode='lines', line=dict(color=SKY, width=2.4),
                                   hovertemplate='%{x|%b %Y}<br>%{y:,.0f} USD/t<extra></extra>'))
        st.plotly_chart(layout(fig, 300, 'USD/t'), use_container_width=True, config=cfg())

    st.markdown(tr('#### Otras materias primas · índice base 100 (6 meses)', '#### Other commodities · index base 100 (6 months)'))
    fig = go.Figure()
    for sim, color in (('CC=F', GOLD), ('KC=F', '#c0a7ff'), ('SB=F', AQUA)):
        d = fut.get(sim)
        if d is None:
            continue
        d = d[d.date >= d.date.max() - pd.Timedelta(days=183)]
        es, en, _ = mk.FUTUROS[sim]
        fig.add_trace(go.Scatter(x=d.date, y=d.close / d.close.iloc[0] * 100, name=tr(es, en), mode='lines',
                                 line=dict(color=color, width=2.2), hovertemplate='%{y:.1f}<extra>' + tr(es, en) + '</extra>'))
    if fig.data:
        fig.add_hline(y=100, line=dict(color='#4b6c84', dash='dot', width=1))
        st.plotly_chart(layout(fig, 300), use_container_width=True, config=cfg())

    _nota1 = tr(
        "<b>Sobre Londres y las regiones:</b> el contrato de cacao de ICE Londres (en GBP/t) no tiene una fuente pública gratuita. "
        "Por eso se muestra el contrato de ICE Nueva York convertido a libras con la tasa del Banco Central Europeo (<i>equivalente</i>). "
        "La serie mensual del FMI corresponde al precio indicativo de la ICCO, que promedia Londres y Nueva York.",
        "<b>About London and regions:</b> the ICE London cocoa contract (GBP/t) has no free public source. "
        "The ICE New York contract is therefore shown converted to sterling at European Central Bank rates (<i>equivalent</i>). "
        "The IMF monthly series follows the ICCO indicator price, which averages London and New York.")
    st.markdown('<div class="lk-note">' + _nota1 + '</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------------------- DIVISAS
with t_fx:
    if fx is None:
        st.info(tr('Las tasas de cambio no están disponibles ahora.', 'Exchange rates are unavailable right now.'))
    else:
        pares = [('EURUSD', 'EUR/USD', tr('dólares por euro', 'dollars per euro'), 4),
                 ('GBPUSD', 'GBP/USD', tr('dólares por libra', 'dollars per pound'), 4),
                 ('EURGBP', 'EUR/GBP', tr('libras por euro', 'pounds per euro'), 4),
                 ('TRM', 'USD/COP', tr('pesos por dólar (TRM)', 'pesos per dollar (TRM)'), 2),
                 ('EURCOP', 'EUR/COP', tr('pesos por euro', 'pesos per euro'), 2),
                 ('GBPCOP', 'GBP/COP', tr('pesos por libra', 'pesos per pound'), 2)]
        pares = [p for p in pares if p[0] in fx]
        reciente = fx[fx.date >= fx.date.max() - pd.Timedelta(days=183)]
        for i in range(0, len(pares), 2):
            cols = st.columns(2, gap='large')
            for col, (c, nombre, desc, dec) in zip(cols, pares[i:i + 2]):
                with col:
                    v = reciente[c].iloc[-1]
                    s = reciente[['date', c]].rename(columns={c: 'close'})
                    cambio_m = mk.variacion(s, 30)
                    st.metric(f'{nombre} · {desc}', fmt(v, dec), pct(cambio_m) + tr(' (1 mes)', ' (1 month)')
                              if cambio_m is not None else None)
                    color = VERDE if (cambio_m or 0) >= 0 else ROJO
                    fig = go.Figure(go.Scatter(x=s.date, y=s.close, mode='lines', line=dict(color=color, width=2.2),
                                               hovertemplate='%{x|%d %b %Y}<br>%{y:,.' + str(dec) + 'f}<extra></extra>'))
                    st.plotly_chart(layout(fig, 200), use_container_width=True, config=cfg(), key=f'fx_{c}')
        st.caption(tr('Fuentes: Banco Central Europeo (vía Frankfurter) y TRM oficial de la Superintendencia Financiera '
                      '(datos.gov.co). Los cruces con el peso se calculan con la TRM.',
                      'Sources: European Central Bank (via Frankfurter) and the official TRM from Colombia\'s '
                      'Superintendencia Financiera (datos.gov.co). Peso crosses are calculated with the TRM.'))

# ---------------------------------------------------------------------------- NOTICIAS
def lista_noticias(clave, titulo):
    st.markdown(f'#### {titulo}')
    notas = mk.noticias(clave)
    if not notas:
        st.caption(tr('Sin titulares disponibles ahora.', 'No headlines available right now.'))
        return
    filas = []
    for n in notas:
        cuando = ''
        if n['fecha'] is not None:
            horas = (datetime.now(n['fecha'].tzinfo) - n['fecha']).total_seconds() / 3600
            cuando = (tr(f'hace {int(horas)} h', f'{int(horas)}h ago') if horas < 48
                      else n['fecha'].strftime('%d %b'))
        titulo_n = n['titulo'].replace('<', '&lt;')
        filas.append(f'<li><a href="{n["link"]}" target="_blank" rel="noopener">{titulo_n}</a><br>'
                     f'<small>{n["fuente"]} · {cuando}</small></li>')
    st.markdown(f'<div class="lk-news"><ul>{"".join(filas)}</ul></div>', unsafe_allow_html=True)


with t_news:
    n1, n2 = st.columns(2, gap='large')
    with n1:
        lista_noticias('cacao_es' if idioma() == 'es' else 'cacao_en', tr('Cacao y chocolate', 'Cocoa & chocolate'))
        lista_noticias('competencia', tr('Competencia', 'Competition'))
    with n2:
        lista_noticias('bbc', 'BBC Business')
        lista_noticias('lbc', 'LBC')
    st.caption(tr('Titulares de BBC News (RSS oficial) y Google News (LBC, cacao y competidores). '
                  'Los enlaces abren la fuente original.',
                  'Headlines from BBC News (official RSS) and Google News (LBC, cocoa and competitors). '
                  'Links open the original source.'))

# ---------------------------------------------------------------------------- PRESENCIA Y MERCADOS
def mapa_base(fig, alto=460, alcance='world', centro=None, escala=None):
    geo = dict(scope=alcance, projection_type='natural earth', showframe=False, showcoastlines=False,
               showcountries=True, countrycolor='#2b4a63', showland=True, landcolor='#13273d',
               showocean=True, oceancolor='#091525', bgcolor='rgba(0,0,0,0)')
    if centro:
        geo.update(center=dict(lat=centro[0], lon=centro[1]), projection_scale=escala or 1)
    fig.update_layout(geo=geo, height=alto, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor='rgba(0,0,0,0)',
                      font=dict(color='#ffffff', size=12),
                      legend=dict(orientation='h', y=-0.02, x=0, bgcolor='rgba(0,0,0,0)', font=dict(size=11)))
    return fig


with t_mapa:
    st.markdown(tr('#### La huella de Luker en el mundo', "#### Luker's global footprint"))
    st.caption(tr('Luker Chocolate exporta a más de 40 países, con oficinas en Colombia, Reino Unido, Estados Unidos y Europa. '
                  'Las categorías de mercado son una propuesta de análisis estratégico.',
                  'Luker Chocolate exports to 40+ countries, with offices in Colombia, the UK, the US and Europe. '
                  'Market categories are a strategic-analysis proposal.'))
    fig = go.Figure()
    for clave, (es, en, color) in ed.CATEGORIAS.items():
        filas = [p for p in ed.PRESENCIA if p[5] == clave]
        paises = [p for p in filas if p[2]]
        if paises:
            fig.add_trace(go.Choropleth(locations=[p[2] for p in paises], z=[1] * len(paises),
                                        colorscale=[[0, color], [1, color]], showscale=False, marker_line_color='#091525',
                                        marker_opacity=0.55, hoverinfo='skip', showlegend=False))
        fig.add_trace(go.Scattergeo(lat=[p[3] for p in filas], lon=[p[4] for p in filas], mode='markers+text',
                                    name=tr(es, en), text=[tr(p[0], p[1]) for p in filas], textposition='top center',
                                    textfont=dict(color='#ffffff', size=11),
                                    marker=dict(size=[22 if not p[2] else 13 for p in filas], color=color,
                                                line=dict(color='#ffffff', width=1.2), opacity=0.92),
                                    customdata=[tr(p[6], p[7]) for p in filas],
                                    hovertemplate='<b>%{text}</b><br>%{customdata}<extra></extra>'))
    # rutas desde Colombia
    for p in ed.PRESENCIA:
        if p[5] in ('operacion', 'nucleo', 'potencial'):
            fig.add_trace(go.Scattergeo(lat=[4.6, p[3]], lon=[-74.1, p[4]], mode='lines', showlegend=False,
                                        line=dict(width=1.2, color='rgba(241,185,78,.45)'), hoverinfo='skip'))
    st.plotly_chart(mapa_base(fig), use_container_width=True, config=cfg(), key='mapa_mundo')

    st.markdown(tr('#### ¿Dónde crecer?', '#### Where to grow?'))
    for i in range(0, len(ed.MATRIZ), 3):
        cols = st.columns(3, gap='medium')
        for col, (clave, region, texto) in zip(cols, ed.MATRIZ[i:i + 3]):
            es, en, color = ed.CATEGORIAS[clave]
            col.markdown(f'<div class="lk-card" style="border-top:3px solid {color}"><span class="lk-tag" '
                         f'style="border-color:{color};color:{color}!important">{tr(es, en).upper()}</span>'
                         f'<h4>{tr(region)}</h4><div class="lk-note">{tr(texto)}</div></div>', unsafe_allow_html=True)

# ---------------------------------------------------------------------------- COMPETENCIA EN REINO UNIDO
with t_comp:
    st.markdown(tr('#### ¿Quién le vende chocolate a los profesionales británicos?',
                   '#### Who sells chocolate to UK professionals?'))
    st.caption(tr('Origen de cada competidor y su ruta hacia el Reino Unido. Tamaño del punto = nivel de amenaza para Luker.',
                  "Each competitor's origin and route into the UK. Dot size = threat level for Luker."))
    fig = go.Figure()
    for c in ed.COMPETIDORES_UK:
        fig.add_trace(go.Scattergeo(lat=[c[4], ed.LONDRES[0]], lon=[c[5], ed.LONDRES[1]], mode='lines',
                                    line=dict(width=1 + c[9] * 0.6, color='rgba(241,123,133,.55)'),
                                    showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scattergeo(lat=[4.71, ed.LONDRES[0]], lon=[-74.07, ed.LONDRES[1]], mode='lines',
                                line=dict(width=3, color=GOLD), showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scattergeo(lat=[c[4] for c in ed.COMPETIDORES_UK], lon=[c[5] for c in ed.COMPETIDORES_UK],
                                mode='markers+text', name=tr('Competidores', 'Competitors'),
                                text=[c[0] for c in ed.COMPETIDORES_UK], textposition='top center',
                                textfont=dict(color='#ffffff', size=11),
                                marker=dict(size=[8 + c[9] * 6 for c in ed.COMPETIDORES_UK], color=ROJO,
                                            line=dict(color='#fff', width=1)),
                                customdata=[f'{tr(c[2], c[3])} · {c[6]}' for c in ed.COMPETIDORES_UK],
                                hovertemplate='<b>%{text}</b><br>%{customdata}<extra></extra>'))
    fig.add_trace(go.Scattergeo(lat=[4.71], lon=[-74.07], mode='markers+text', name='Luker Chocolate',
                                text=['Luker'], textposition='bottom center', textfont=dict(color=GOLD, size=12),
                                marker=dict(size=18, color=GOLD, line=dict(color='#fff', width=1.5)),
                                hovertemplate='<b>Luker Chocolate</b><br>Bogotá → ' + tr('Reino Unido', 'United Kingdom') + '<extra></extra>'))
    fig.add_trace(go.Scattergeo(lat=[ed.LONDRES[0]], lon=[ed.LONDRES[1]], mode='markers', name=tr('Londres', 'London'),
                                marker=dict(size=12, color=AQUA, symbol='star', line=dict(color='#fff', width=1)),
                                hovertemplate=tr('Londres', 'London') + '<extra></extra>'))
    st.plotly_chart(mapa_base(fig, 440, 'world', centro=(30, -25), escala=1.9), use_container_width=True,
                    config=cfg(), key='mapa_uk')

    for i in range(0, len(ed.COMPETIDORES_UK), 4):
        cols = st.columns(4, gap='small')
        for col, c in zip(cols, ed.COMPETIDORES_UK[i:i + 4]):
            nivel = {3: tr('ALTA', 'HIGH'), 2: tr('MEDIA', 'MEDIUM'), 1: tr('BAJA', 'LOW')}[c[9]]
            color = {3: ROJO, 2: GOLD, 1: AQUA}[c[9]]
            col.markdown(f'<div class="lk-card"><span class="lk-tag" style="border-color:{color};color:{color}!important">'
                         f'{tr("AMENAZA", "THREAT")} {nivel}</span><h4>{c[0]}</h4>'
                         f'<div class="lk-note"><b>{tr(c[2], c[3])}</b> · {c[1]}<br>{tr(c[7], c[8])}<br>'
                         f'<span style="color:#9fb6c9">{tr("Canal UK", "UK channel")}: {c[6]}</span></div></div>',
                         unsafe_allow_html=True)

    st.markdown(tr('#### Precio por kilo en el mismo distribuidor (chocolate oscuro 54–70%)',
                   '#### Price per kilo at the same distributor (dark chocolate 54–70%)'))
    df_p = pd.DataFrame(ed.PRECIOS_UK, columns=['marca', 'producto', 'cacao', 'kg', 'gbp'])
    df_p['gbp_kg'] = df_p.gbp / df_p.kg
    df_p = df_p.sort_values('gbp_kg')
    colores = {'Luker': GOLD, 'Callebaut': SKY, 'Cacao Barry': '#c0a7ff', 'Valrhona': ROJO, 'Chocovic': '#9fb6c9'}
    fig = go.Figure(go.Bar(x=df_p.gbp_kg, y=[f'{m} {p} {c:g}%' for m, p, c in zip(df_p.marca, df_p.producto, df_p.cacao)],
                           orientation='h', marker_color=[colores.get(m, SKY) for m in df_p.marca],
                           text=[f'£{v:.2f}' for v in df_p.gbp_kg], textposition='outside',
                           hovertemplate='%{y}<br>£%{x:.2f}/kg<extra></extra>'))
    fig.update_layout(height=430, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                      font=dict(color='#ffffff', size=12), margin=dict(l=8, r=40, t=10, b=10),
                      xaxis=dict(title='GBP/kg', showgrid=True, gridcolor='#22384d'), yaxis=dict(showgrid=False))
    st.plotly_chart(fig, use_container_width=True, config=cfg(), key='precios_uk')
    _nota_p = tr('<b>Lectura:</b> Luker vende sus mezclas al mismo precio por kilo que Callebaut 811, y sus chocolates de origen '
                 '(Santander, Huila) por debajo de los orígenes de Cacao Barry y a cerca de la mitad de Valrhona. '
                 'Oportunidad: comunicar mejor el valor del cacao fino de aroma hecho en origen. '
                 f'Precios de lista de Keylink consultados el {ed.REVISION[0]}; pueden excluir IVA y cambiar sin aviso.',
                 '<b>Reading:</b> Luker sells its blends at the same price per kilo as Callebaut 811, and its single-origin '
                 'chocolates (Santander, Huila) below Cacao Barry origins and at about half the price of Valrhona. '
                 'Opportunity: better communicate the value of fine-flavour chocolate made at origin. '
                 f'Keylink list prices checked on {ed.REVISION[1]}; may exclude VAT and change without notice.')
    st.markdown('<div class="lk-note">' + _nota_p + '</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------------------- PRECIOS DE PROCESO
with t_proc:
    st.markdown(tr('#### ¿A cuánto se negocia el cacao para procesar?', '#### What does cocoa for processing trade at?'))
    if v_cc is not None:
        q1, q2, q3 = st.columns(3)
        q1.metric(tr('Grano · ICE NY (hoy)', 'Beans · ICE NY (today)'), fmt(v_cc, 0) + ' USD/t', pct(c_cc) if c_cc is not None else None)
        if cacao_fx is not None and 'GBPUSD' in cacao_fx:
            q2.metric(tr('Grano · equivalente en libras', 'Beans · sterling equivalent'),
                      fmt(cacao_fx.close.iloc[-1] / cacao_fx.GBPUSD.iloc[-1], 0) + ' GBP/t')
        q3.metric(tr('Grano · por kilo', 'Beans · per kilo'), fmt(v_cc / 1000, 2) + ' USD/kg')
    tabla = pd.DataFrame([{tr('Producto', 'Product'): tr(p[0], p[1]), tr('Precio', 'Price'): p[2],
                           tr('Unidad', 'Unit'): p[3], tr('Fecha', 'Date'): p[4], tr('Fuente', 'Source'): p[5]}
                          for p in ed.PRECIOS_PROCESO])
    st.dataframe(tabla, hide_index=True, use_container_width=True)
    st.markdown(tr('#### Cadena de valor: de 1 tonelada de grano a ingredientes',
                   '#### Value chain: from 1 tonne of beans to ingredients'))
    fig = go.Figure(go.Sankey(
        node=dict(label=[tr('Grano 1.000 kg', 'Beans 1,000 kg'), tr('Licor/masa', 'Liquor/mass'),
                         tr('Manteca 400–450 kg', 'Butter 400–450 kg'), tr('Polvo 350–400 kg', 'Powder 350–400 kg'),
                         tr('Cascarilla y mermas', 'Shell & losses')],
                  color=[GOLD, '#c08a3e', '#f3d9a4', '#8a5a2b', '#4b6c84'], pad=18, thickness=18,
                  line=dict(color='#091525', width=1)),
        link=dict(source=[0, 0, 1, 1], target=[1, 4, 2, 3], value=[800, 200, 425, 375],
                  color=['rgba(241,185,78,.35)', 'rgba(75,108,132,.35)', 'rgba(243,217,164,.35)', 'rgba(138,90,43,.45)'])))
    fig.update_layout(height=300, paper_bgcolor='rgba(0,0,0,0)', font=dict(color='#ffffff', size=12),
                      margin=dict(l=8, r=8, t=10, b=10))
    st.plotly_chart(fig, use_container_width=True, config=cfg(), key='sankey')
    st.caption(tr('Valores aproximados por tonelada de grano procesado; dependen del grado de extracción de grasa.',
                  'Approximate values per tonne of processed beans; they depend on fat extraction.'))

    st.markdown(tr('#### 💡 Datos curiosos', '#### 💡 Did you know?'))
    for i in range(0, len(ed.CURIOSOS), 2):
        cols = st.columns(2, gap='medium')
        for col, (icono, texto) in zip(cols, ed.CURIOSOS[i:i + 2]):
            col.markdown(f'<div class="lk-card"><div style="font-size:1.5rem">{icono}</div>'
                         f'<div class="lk-note" style="font-size:.88rem">{tr(texto)}</div></div>', unsafe_allow_html=True)
    with st.expander(tr('Fuentes de los datos de referencia', 'Reference data sources')):
        st.markdown('\n'.join(f'- {f}' for f in ed.FUENTES))
        st.caption(tr(f'Datos curados el {ed.REVISION[0]}. A diferencia de precios y divisas, no se actualizan solos: revisar cada trimestre.',
                      f'Curated on {ed.REVISION[1]}. Unlike prices and FX, these do not update automatically: review quarterly.'))

# ---------------------------------------------------------------------------- ELASTICIDAD
with t_elas:
    st.markdown(tr(
        '**Elasticidad precio** = cambio % en la cantidad ÷ cambio % en el precio. Cuanto más cerca de 0, menos reacciona '
        'la cantidad al precio.',
        '**Price elasticity** = % change in quantity ÷ % change in price. The closer to 0, the less quantity reacts to price.'))
    e1, e2, e3, e4 = st.columns(4)
    e1.metric(tr('Demanda de cacao · corto plazo', 'Cocoa demand · short run'), fmt(-0.06, 2))
    e2.metric(tr('Demanda de cacao · largo plazo', 'Cocoa demand · long run'), fmt(-0.34, 2))
    e3.metric(tr('Oferta de cacao · corto plazo', 'Cocoa supply · short run'), fmt(0.07, 2))
    e4.metric(tr('Oferta de cacao · largo plazo', 'Cocoa supply · long run'), fmt(0.57, 2))
    _nota2 = tr(
        "Estimaciones del mercado mundial de cacao 1963–2013 (Tothmihaly, 2018, <i>African Journal of Agricultural and Resource Economics</i>). "
        "<b>Lectura estratégica:</b> oferta y demanda son muy inelásticas, así que un choque pequeño de cosecha mueve mucho el precio. "
        "Esto justifica cobertura (hedging), inventarios de seguridad y contratos a plazo con proveedores.",
        "Estimates for the world cocoa market 1963–2013 (Tothmihaly, 2018, <i>African Journal of Agricultural and Resource Economics</i>). "
        "<b>Strategic reading:</b> supply and demand are highly inelastic, so a small crop shock moves prices sharply. "
        "This supports hedging, safety stocks and forward contracts with suppliers.")
    st.markdown('<div class="lk-note">' + _nota2 + '</div>', unsafe_allow_html=True)

    st.markdown(tr('#### Simulador de escenario', '#### Scenario simulator'))
    defecto = mk.variacion(cacao, 91) if cacao is not None else 10.0
    defecto = float(max(-80, min(150, round(defecto or 10.0))))
    a, b = st.columns(2, gap='large')
    with a:
        dp = st.slider(tr('Cambio en el precio del cacao (%)', 'Change in cocoa price (%)'), -80.0, 150.0, defecto, 1.0,
                       help=tr('Por defecto: cambio real de los últimos 3 meses.', 'Default: actual change over the last 3 months.'))
        share = st.slider(tr('Peso del cacao en el costo del producto (%)', 'Cocoa share of product cost (%)'), 0, 100, 40)
    with b:
        traslado = st.slider(tr('Traslado del mayor costo al precio de venta (%)', 'Pass-through of cost to selling price (%)'),
                             0, 100, 70)
        elas = st.slider(tr('Elasticidad precio de la demanda de tu producto', 'Price elasticity of demand for your product'),
                         -3.0, 0.0, -0.8, 0.05,
                         help=tr('Supuesto editable: ajústalo con datos propios de ventas.', 'Editable assumption: calibrate with your own sales data.'))
    d_costo = dp * share / 100
    d_precio = d_costo * traslado / 100
    d_volumen = elas * d_precio
    d_ingreso = ((1 + d_precio / 100) * (1 + d_volumen / 100) - 1) * 100
    r1, r2, r3, r4 = st.columns(4)
    r1.metric(tr('Costo unitario', 'Unit cost'), pct(d_costo))
    r2.metric(tr('Precio de venta', 'Selling price'), pct(d_precio))
    r3.metric(tr('Volumen vendido', 'Volume sold'), pct(d_volumen))
    r4.metric(tr('Ingresos', 'Revenue'), pct(d_ingreso))
    margen_absorbido = d_costo - d_precio
    st.caption(tr(f'El {fmt(100 - traslado, 0)}% no trasladado ({pct(margen_absorbido)} del costo) lo absorbe el margen. '
                  'Valores aproximados: suponen que el resto de costos no cambia.',
                  f'The {fmt(100 - traslado, 0)}% not passed through ({pct(margen_absorbido)} of cost) is absorbed by margin. '
                  'Approximate values: assumes all other costs stay constant.'))

_nota3 = tr(
    "Fuentes: Yahoo Finance (futuros ICE/NYMEX, pueden tener demora), Banco Central Europeo, Superintendencia Financiera de Colombia, "
    "FMI/FRED, BBC News, Google News y Met Office (UKMO vía Open-Meteo). Información de referencia, no es asesoría de inversión.",
    "Sources: Yahoo Finance (ICE/NYMEX futures, may be delayed), European Central Bank, Colombia\'s Superintendencia Financiera, "
    "IMF/FRED, BBC News, Google News and Met Office (UKMO via Open-Meteo). Reference information, not investment advice.")
st.markdown('<div class="lk-note" style="margin-top:22px">' + _nota3 + '</div>', unsafe_allow_html=True)
