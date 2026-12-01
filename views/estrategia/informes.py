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
@media(max-width:760px){.lk-tk{padding:0 14px;font-size:.8rem}.lk-track{animation-duration:55s}
 .st-key-kpi_mobile_fx [data-testid="stHorizontalBlock"]{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px!important}
 .st-key-kpi_mobile_fx [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{width:auto!important;min-width:0!important;flex:none!important}}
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

# ============================================================================ triángulo cambiario (siempre visible)
TASA_COP = {}            # pesos por unidad de cada moneda (ultimo dato)
if fx is not None:
    ult = fx.iloc[-1]
    TASA_COP = {'COP': 1.0}
    if 'TRM' in fx:
        TASA_COP['USD'] = ult.TRM
    if 'GBPCOP' in fx:
        TASA_COP['GBP'] = ult.GBPCOP
        TASA_COP['EUR'] = ult.EURCOP

if fx is not None and {'TRM', 'GBPCOP', 'GBPUSD'} <= set(fx.columns):
    st.markdown(tr('### 🔺 Triángulo cambiario · Peso, Libra y Dólar', '### 🔺 FX triangle · Peso, Pound and Dollar'))
    st.caption(tr('La relación clave para una operación Colombia × Reino Unido. Cambio diario y del último mes.',
                  'The key relationship for a Colombia × UK operation. Daily and last-month change.'))
    pares_t = [('GBPCOP', 'GBP/COP', tr('pesos por libra', 'pesos per pound'), 2),
               ('TRM', 'USD/COP', tr('pesos por dólar (TRM)', 'pesos per dollar (TRM)'), 2),
               ('GBPUSD', 'GBP/USD', tr('dólares por libra', 'dollars per pound'), 4),
               ('EURCOP', 'EUR/COP', tr('pesos por euro', 'pesos per euro'), 2)]
    with st.container(key='kpi_mobile_fx'):
        cols = st.columns(4, gap='medium')
        for col, (c, nombre, desc, dec) in zip(cols, pares_t):
            v, cd = ultimo_y_cambio(fx, c)
            cm = mk.variacion(fx[['date', c]].rename(columns={c: 'close'}), 30)
            col.metric(f'{nombre} · {desc}', fmt(v, dec),
                       (pct(cd) + tr(' hoy', ' today')) if cd is not None else None)
            col.caption(tr('1 mes: ', '1 month: ') + pct(cm))

    g1, g2 = st.columns([3, 2], gap='large')
    with g1:
        per_fx = st.radio(tr('Periodo', 'Period'), ['1M', '3M', '6M', '1A' if idioma() == 'es' else '1Y'],
                          index=2, horizontal=True, key='fx_periodo')
        dias_fx = {'1M': 31, '3M': 92, '6M': 183}.get(per_fx, 366)
        r = fx[fx.date >= fx.date.max() - pd.Timedelta(days=dias_fx)]
        fig = go.Figure()
        for c, nombre, color in (('GBPCOP', 'GBP/COP', GOLD), ('TRM', 'USD/COP', AQUA),
                                 ('EURCOP', 'EUR/COP', '#c0a7ff'), ('GBPUSD', 'GBP/USD', SKY)):
            if c in r and not r[c].dropna().empty:
                base100 = r[c] / r[c].iloc[0] * 100
                fig.add_trace(go.Scatter(x=r.date, y=base100, name=nombre, mode='lines', line=dict(color=color, width=2.6),
                                         customdata=r[c], hovertemplate=nombre + ': %{customdata:,.2f} (%{y:.1f})<extra></extra>'))
        fig.add_hline(y=100, line=dict(color='#4b6c84', dash='dot', width=1))
        st.plotly_chart(layout(fig, 330, tr('Índice (inicio = 100)', 'Index (start = 100)')), use_container_width=True,
                        config=cfg(), key='fx_triangulo')
        st.caption(tr('Por encima de 100 = la moneda extranjera se encareció frente al peso (o la libra frente al dólar).',
                      'Above 100 = the foreign currency got more expensive vs the peso (or the pound vs the dollar).'))
    with g2:
        st.markdown(tr('**Convertidor**', '**Converter**'))
        monto = st.number_input(tr('Monto', 'Amount'), min_value=0.0, value=1000.0, step=100.0, key='conv_monto')
        desde = st.selectbox(tr('Moneda', 'Currency'), list(TASA_COP), index=list(TASA_COP).index('GBP'), key='conv_desde')
        en_cop = monto * TASA_COP[desde]
        for destino in TASA_COP:
            if destino != desde:
                st.metric(f'{fmt(monto, 2)} {desde} →', f'{fmt(en_cop / TASA_COP[destino], 2)} {destino}')

# ============================================================================ pestañas
t_cacao, t_fx, t_mapa, t_comp, t_proc, t_news, t_elas = st.tabs([
    tr('🍫 Cacao y demanda', '🍫 Cocoa & demand'), tr('💱 Divisas', '💱 FX'), tr('🌍 Presencia y mercados', '🌍 Footprint & markets'),
    tr('🇬🇧 Competencia UK', '🇬🇧 UK competitors'), tr('🏭 Precios de proceso', '🏭 Processing prices'),
    tr('📰 Noticias', '📰 News'), tr('📐 Elasticidad', '📐 Elasticity')])

# ---------------------------------------------------------------------------- CACAO Y DEMANDA
with t_cacao:
    periodo = st.radio(tr('Periodo', 'Period'), ['3M', '6M', '1A' if idioma() == 'es' else '1Y'],
                       index=2, horizontal=True, key='est_periodo')
    dias = {'3M': 92, '6M': 183}.get(periodo, 366)
    hace = {'3M': tr('tres meses', 'three months'), '6M': tr('seis meses', 'six months')}.get(periodo, tr('un año', 'a year'))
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
        ventana = base.date >= base.date.max() - pd.Timedelta(days=dias)

        st.markdown(tr('#### El mismo cacao, cuatro monedas', '#### Same cocoa, four currencies'))
        st.caption(tr('Índice base 100 al inicio del periodo. Si las líneas se separan, la tasa de cambio está moviendo el costo.',
                      'Index base 100 at the start of the period. When lines diverge, the exchange rate is moving the cost.'))
        fig = go.Figure()
        colores_m = {'USD': AQUA, 'GBP': GOLD, 'EUR': '#c0a7ff', 'COP': ROJO}
        unidades = {'USD': 'USD/t', 'GBP': 'GBP/t', 'EUR': 'EUR/t', 'COP': 'COP/kg'}
        resumen = []
        for mon, serie_m in conversiones.items():
            s_m = pd.DataFrame({'date': base.date[ventana], 'close': pd.to_numeric(serie_m[ventana], errors='coerce')}).dropna()
            if s_m.empty:
                continue
            fig.add_trace(go.Scatter(x=s_m.date, y=s_m.close / s_m.close.iloc[0] * 100, name=mon, mode='lines',
                                     line=dict(color=colores_m[mon], width=3 if mon in ('GBP', 'COP') else 2),
                                     customdata=s_m.close,
                                     hovertemplate=mon + ': %{customdata:,.0f} ' + unidades[mon] + ' (%{y:.1f})<extra></extra>'))
            resumen.append((mon, s_m.close.iloc[-1], (s_m.close.iloc[-1] / s_m.close.iloc[0] - 1) * 100,
                            mk.volatilidad_anual(s_m)))
        fig.add_hline(y=100, line=dict(color='#4b6c84', dash='dot', width=1))
        st.plotly_chart(layout(fig, 380, tr('Índice (inicio = 100)', 'Index (start = 100)')), use_container_width=True,
                        config=cfg(), key='cacao_monedas')
        cols = st.columns(len(resumen))
        for col, (mon, v, cambio, vol) in zip(cols, resumen):
            col.metric(f'{tr("Cacao en", "Cocoa in")} {unidades[mon]}', fmt(v, 0), pct(cambio) + tr(' en el periodo', ' in period'))
            col.caption(tr('Volatilidad 30d: ', '30d volatility: ') + pct(vol))

    # ================= ANALISIS CENTRADO EN EL REINO UNIDO =================
    st.markdown('---')
    st.markdown(tr('### 🇬🇧 ¿Qué movió el costo del cacao? Reino Unido frente a Colombia, EE. UU. y las grandes economías',
                   '### 🇬🇧 What moved cocoa cost? The UK vs Colombia, the US and major economies'))
    filas_ec = []
    if cacao_fx is not None:
        d = cacao_fx.copy()
        d = d[d.date >= d.date.max() - pd.Timedelta(days=dias)]
        for mon, nombre, bandera, col in ed.ECONOMIAS:
            if col is None:
                tasa = pd.Series(1.0, index=d.index)
            elif col.startswith('inv:'):
                if col[4:] not in d:
                    continue
                tasa = 1 / d[col[4:]]
            else:
                if col not in d:
                    continue
                tasa = d[col]
            ok = d.close.notna() & tasa.notna()
            if ok.sum() < 2:
                continue
            p0, p1 = d.close[ok].iloc[0], d.close[ok].iloc[-1]
            t0, t1 = tasa[ok].iloc[0], tasa[ok].iloc[-1]
            ef_p, ef_fx = (p1 / p0 - 1) * 100, (t1 / t0 - 1) * 100
            total = ((p1 * t1) / (p0 * t0) - 1) * 100
            filas_ec.append({'mon': mon, 'pais': tr(nombre), 'bandera': bandera, 'precio': ef_p, 'fx': ef_fx, 'total': total})
    if not filas_ec:
        st.info(tr('Faltan tasas de cambio para comparar economías en este momento.', 'FX rates are missing to compare economies right now.'))
    else:
        ec = pd.DataFrame(filas_ec).sort_values('total')
        fig = go.Figure()
        fig.add_trace(go.Bar(y=[f"{b} {p}" for b, p in zip(ec.bandera, ec.pais)], x=ec.total, orientation='h',
                             marker_color=[GOLD if m == 'GBP' else (ROJO if m == 'COP' else '#4b6c84') for m in ec.mon],
                             text=[pct(v) for v in ec.total], textposition='outside',
                             customdata=list(zip([pct(v) for v in ec.precio], [pct(v) for v in ec.fx])),
                             hovertemplate='%{y}<br>' + tr('Total', 'Total') + ': %{text}<br>' + tr('Precio en USD', 'USD price') +
                                           ': %{customdata[0]}<br>' + tr('Moneda local', 'Local currency') + ': %{customdata[1]}<extra></extra>'))
        fig.add_vline(x=0, line=dict(color='#9fb6c9', width=1))
        fig.update_layout(height=330, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                          font=dict(color='#ffffff', size=12), margin=dict(l=8, r=50, t=10, b=10),
                          xaxis=dict(title=tr(f'Cambio del costo del cacao en moneda local ({periodo}, %)',
                                              f'Change in cocoa cost in local currency ({periodo}, %)'), showgrid=True, gridcolor='#22384d'),
                          yaxis=dict(showgrid=False))
        st.plotly_chart(fig, use_container_width=True, config=cfg(), key='economias')

        uk = ec[ec.mon == 'GBP'].iloc[0] if (ec.mon == 'GBP').any() else None
        co = ec[ec.mon == 'COP'].iloc[0] if (ec.mon == 'COP').any() else None
        us = ec[ec.mon == 'USD'].iloc[0] if (ec.mon == 'USD').any() else None
        if uk is not None:
            rank = int((ec.sort_values('total', ascending=False).mon.tolist()).index('GBP')) + 1
            libra = tr('se fortaleció' if uk.fx < 0 else 'se debilitó', 'strengthened' if uk.fx < 0 else 'weakened')
            ayuda = tr('abarató' if uk.fx < 0 else 'encareció', 'made it cheaper' if uk.fx < 0 else 'made it dearer')
            texto_uk = tr(
                f'<b>Reino Unido:</b> en libras, el cacao {"subió" if uk.total >= 0 else "bajó"} <b>{pct(uk.total)}</b> en el periodo. '
                f'El precio internacional aportó {pct(uk.precio)} y la libra {libra} frente al dólar, lo que {ayuda} el cacao en {fmt(abs(uk.fx), 2)}%. '
                f'Es la economía #{rank} de {len(ec)} donde más se encareció el cacao.',
                f'<b>United Kingdom:</b> in sterling, cocoa {"rose" if uk.total >= 0 else "fell"} <b>{pct(uk.total)}</b> over the period. '
                f'The international price contributed {pct(uk.precio)} and the pound {libra} against the dollar, which {ayuda} by {fmt(abs(uk.fx), 2)}%. '
                f'It ranks #{rank} of {len(ec)} economies by how much cocoa got more expensive.')
            comp = ''
            if co is not None and us is not None:
                comp = tr(f' Frente a <b>Colombia</b> ({pct(co.total)} en pesos) y <b>EE. UU.</b> ({pct(us.total)} en dólares).',
                          f' Compared with <b>Colombia</b> ({pct(co.total)} in pesos) and the <b>US</b> ({pct(us.total)} in dollars).')
            st.markdown('<div class="lk-note" style="font-size:.9rem">' + texto_uk + comp + '</div>', unsafe_allow_html=True)

        # Margen cambiario de Luker: produce en pesos, vende en libras
        if fx is not None and 'GBPCOP' in fx:
            g = fx[fx.date >= fx.date.max() - pd.Timedelta(days=dias)][['date', 'GBPCOP']].dropna()
            if len(g) > 1:
                g0, g1 = g.GBPCOP.iloc[0], g.GBPCOP.iloc[-1]
                cambio_g = (g1 / g0 - 1) * 100
                st.markdown(tr('#### 💷→💵 El margen cambiario de Luker: produce en pesos, vende en libras',
                               "#### 💷→💵 Luker's FX margin: produces in pesos, sells in pounds"))
                k1, k2, k3 = st.columns(3)
                k1.metric(tr('Pesos por cada £1 vendida (hoy)', 'Pesos per £1 sold (today)'), fmt(g1, 0))
                k2.metric(tr(f'Hace {hace}', f'{hace} ago'), fmt(g0, 0))
                k3.metric(tr('Efecto en el margen', 'Effect on margin'), pct(cambio_g),
                          tr('a favor', 'favourable') if cambio_g >= 0 else tr('en contra', 'unfavourable'))
                st.markdown('<div class="lk-note">' + tr(
                    f'Con costos de producción en Colombia y ventas en el Reino Unido, cada libra cobrada hoy se convierte en '
                    f'{fmt(g1, 0)} pesos, {pct(cambio_g)} frente a hace {hace}. Si la libra se aprecia frente al peso, el margen de exportación mejora '
                    'sin tocar el precio de venta; si se deprecia, conviene cubrir (forwards) o revisar precios en libras.',
                    f'With production costs in Colombia and sales in the UK, every pound collected today converts into '
                    f'{fmt(g1, 0)} pesos, {pct(cambio_g)} vs {hace} ago. If sterling strengthens against the peso, the export margin improves '
                    'without touching the selling price; if it weakens, consider hedging (forwards) or reviewing GBP prices.') + '</div>',
                    unsafe_allow_html=True)

    # ---------------- Contexto macro
    st.markdown('---')
    st.markdown(tr('### 🏛️ Contexto económico: Reino Unido, Colombia, EE. UU. y Eurozona',
                   '### 🏛️ Economic context: UK, Colombia, US and Eurozone'))
    cpi_uk, cpi_ch, cpi_us = mk.ons_mensual('cpi_uk'), mk.ons_mensual('cpi_choc_uk'), mk.ipc_eeuu()
    cols = st.columns(4, gap='small')
    for col, (pes, pen, band, infl, f_inf, tasa, nes, nen) in zip(cols, ed.MACRO):
        en_vivo = ''
        if pen == 'United Kingdom' and cpi_uk is not None:
            infl, f_inf, en_vivo = cpi_uk.value.iloc[-1], f'{cpi_uk.date.iloc[-1]:%b %Y}', ' · ONS'
        if pen == 'United States' and cpi_us is not None:
            infl, f_inf, en_vivo = cpi_us.value.iloc[-1], f'{cpi_us.date.iloc[-1]:%b %Y}', ' · BLS'
        borde = GOLD if pen == 'United Kingdom' else '#2d4a62'
        infl_txt = (fmt(infl, 1) + '%') if infl is not None else '—'
        col.markdown(f'<div class="lk-card" style="border-top:3px solid {borde}"><span class="lk-tag">{band} {tr(pes, pen).upper()}</span>'
                     f'<div class="lk-note">{tr("Inflación", "Inflation")} ({f_inf}{en_vivo})</div>'
                     f'<div style="font-size:1.5rem;font-weight:800">{infl_txt}</div>'
                     f'<div class="lk-note">{tr("Tasa de política", "Policy rate")}: <b>{tasa}</b></div>'
                     f'<div class="lk-note" style="margin-top:6px">{tr(nes, nen)}</div></div>', unsafe_allow_html=True)
    if cpi_ch is not None:
        ch_v, ch_f = cpi_ch.value.iloc[-1], cpi_ch.date.iloc[-1]
        st.metric(tr(f'🇬🇧 Inflación de chocolate, azúcar y confitería en el Reino Unido ({ch_f:%b %Y}, ONS)',
                     f'🇬🇧 UK chocolate, sugar & confectionery inflation ({ch_f:%b %Y}, ONS)'), fmt(ch_v, 1) + '%')
        reciente_ch = cpi_ch[cpi_ch.date >= cpi_ch.date.max() - pd.DateOffset(months=36)]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=reciente_ch.date, y=reciente_ch.value, name=tr('Chocolate y confitería', 'Chocolate & confectionery'),
                                 mode='lines', line=dict(color=GOLD, width=2.6)))
        if cpi_uk is not None:
            r_uk = cpi_uk[cpi_uk.date >= cpi_uk.date.max() - pd.DateOffset(months=36)]
            fig.add_trace(go.Scatter(x=r_uk.date, y=r_uk.value, name=tr('IPC general', 'Headline CPI'), mode='lines',
                                     line=dict(color=SKY, width=2, dash='dot')))
        st.plotly_chart(layout(fig, 280, '%'), use_container_width=True, config=cfg(), key='ipc_uk')
    st.markdown('<div class="lk-note">' + tr(
        '<b>Lectura para el Reino Unido:</b> con inflación al alza y el Banco de Inglaterra subiendo tasas, el consumidor británico '
        'tiene menos poder de compra: favorece formatos de valor (marca blanca, donde Luker ya está con Aldi) y premium accesible. '
        'La brecha de tasas (12,25% en Colombia frente a 4% en el Reino Unido) suele sostener al peso, lo que presiona el margen '
        'de exportación en libras.',
        '<b>Reading for the UK:</b> with inflation rising and the Bank of England hiking, UK consumers have less purchasing power: '
        "this favours value formats (own label, where Luker is already present with Aldi) and accessible premium. "
        'The rate gap (12.25% in Colombia vs 4% in the UK) tends to support the peso, which squeezes the export margin in sterling.') + '</div>',
        unsafe_allow_html=True)

    # ---------------- ¿Esta creciendo el consumo?
    st.markdown('---')
    st.markdown(tr('### 📈 ¿Está creciendo el consumo de cacao?', '### 📈 Is cocoa consumption growing?'))
    st.caption(tr('La molienda (cacao que procesan las plantas) es el mejor indicador de consumo. Variación frente al mismo trimestre del año anterior.',
                  'Grindings (cocoa processed by plants) are the best proxy for consumption. Change vs the same quarter a year earlier.'))
    fig = go.Figure()
    colores_r = {'Europa': SKY, 'Asia': GOLD, 'Norteamérica': AQUA}
    trims = ed.MOLIENDA_YOY['trimestres']
    for region in ('Europa', 'Asia', 'Norteamérica'):
        vals = ed.MOLIENDA_YOY[region]
        fig.add_trace(go.Bar(x=trims, y=[v if v is not None else 0 for v in vals], name=tr(region, ed.MOLIENDA_EN[region]),
                             marker_color=colores_r[region],
                             text=[(('+' if v >= 0 else '') + fmt(v, 1) + '%') if v is not None else 'n/d' for v in vals],
                             textposition='outside', hovertemplate='%{x}: %{text}<extra>' + tr(region, ed.MOLIENDA_EN[region]) + '</extra>'))
    fig.update_layout(barmode='group')
    fig.add_hline(y=0, line=dict(color='#9fb6c9', width=1))
    st.plotly_chart(layout(fig, 340, tr('Variación anual (%)', 'Year-on-year change (%)')), use_container_width=True,
                    config=cfg(), key='molienda')
    st.markdown('<div class="lk-note">' + tr(ed.LECTURA_MOLIENDA) + '</div>', unsafe_allow_html=True)
    st.markdown('<div class="lk-card" style="border-left:3px solid ' + GOLD + ';margin-top:10px"><div class="lk-note">' +
                tr(ed.UK_CONSUMO) + '</div></div>', unsafe_allow_html=True)

    # ---------------- Especulacion
    st.markdown('---')
    st.markdown(tr('### 🎲 ¿Qué están apostando los especuladores?', '### 🎲 What are speculators betting on?'))
    cot = mk.especulacion_cacao()
    if cot is None or cot.empty:
        st.info(tr('El informe de la CFTC no está disponible ahora.', 'The CFTC report is unavailable right now.'))
    else:
        ult, prev = cot.iloc[-1], cot.iloc[-2] if len(cot) > 1 else cot.iloc[-1]
        rango = cot.mm_net.tail(156)
        percentil = (rango < ult.mm_net).mean() * 100
        e1, e2, e3, e4 = st.columns(4)
        e1.metric(tr('Posición neta de fondos', 'Funds net position'), fmt(ult.mm_net, 0) + tr(' contratos', ' contracts'),
                  fmt(ult.mm_net - prev.mm_net, 0) + tr(' vs semana previa', ' vs prior week'))
        e2.metric(tr('% del interés abierto', '% of open interest'), pct(ult.mm_pct_oi))
        e3.metric(tr('Posición de la industria', 'Industry position'), fmt(ult.com_net, 0))
        e4.metric(tr('Percentil 3 años', '3-year percentile'), fmt(percentil, 0))
        fig = go.Figure()
        fig.add_trace(go.Bar(x=cot.date, y=cot.mm_net, name=tr('Fondos (neto)', 'Funds (net)'),
                             marker_color=[AQUA if v >= 0 else ROJO for v in cot.mm_net],
                             hovertemplate='%{x|%d %b %Y}<br>%{y:,.0f}<extra>' + tr('Fondos', 'Funds') + '</extra>'))
        if cacao_fx is not None and 'GBPUSD' in cacao_fx:
            cc = cacao_fx[cacao_fx.date >= cot.date.min()]
            fig.add_trace(go.Scatter(x=cc.date, y=cc.close / cc.GBPUSD, name=tr('Cacao en GBP/t', 'Cocoa in GBP/t'),
                                     yaxis='y2', mode='lines', line=dict(color=GOLD, width=2.2),
                                     hovertemplate='%{y:,.0f} GBP/t<extra></extra>'))
        layout(fig, 360, tr('Contratos netos', 'Net contracts'))
        fig.update_layout(yaxis2=dict(overlaying='y', side='right', showgrid=False, title='GBP/t'))
        st.plotly_chart(fig, use_container_width=True, config=cfg(), key='cot')
        if ult.mm_net < 0:
            lectura = tr(f'Los fondos están <b>en corto</b> (apuestan a que el cacao baje), en el percentil {fmt(percentil, 0)} de los últimos 3 años. '
                         'Cuando están muy en corto y llega una mala noticia de cosecha, suelen cerrar posiciones de golpe y el precio rebota.',
                         f'Funds are <b>net short</b> (betting on lower cocoa prices), at the {fmt(percentil, 0)}th percentile of the last 3 years. '
                         'When very short and bad crop news arrives, they tend to cover fast and price rebounds.')
        else:
            lectura = tr(f'Los fondos están <b>en largo</b> (apuestan a que el cacao suba), en el percentil {fmt(percentil, 0)} de los últimos 3 años. '
                         'Un posicionamiento largo extremo aumenta el riesgo de caídas bruscas si mejoran las cosechas.',
                         f'Funds are <b>net long</b> (betting on higher cocoa prices), at the {fmt(percentil, 0)}th percentile of the last 3 years. '
                         'Extreme long positioning raises the risk of sharp falls if crops improve.')
        st.markdown('<div class="lk-note">' + lectura + ' ' + tr(f'Informe CFTC del {ult.date:%d %b %Y}, publicado cada viernes.',
                                                                    f'CFTC report of {ult.date:%d %b %Y}, published every Friday.') + '</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="lk-card" style="border-left:3px solid ' + GOLD + ';margin-top:10px"><div class="lk-note">' +
                    tr(ed.UK_ESPECULACION) + '</div></div>', unsafe_allow_html=True)

    # ---------------- Quien domina
    st.markdown('---')
    st.markdown(tr('### 🏭 ¿Quién domina el procesamiento mundial?', '### 🏭 Who dominates global processing?'))
    cols = st.columns(3, gap='medium')
    for col, (nombre, pais_es, pais_en, texto) in zip(cols, ed.PROCESADORES):
        col.markdown(f'<div class="lk-card"><span class="lk-tag">{tr(pais_es, pais_en).upper()}</span><h4>{nombre}</h4>'
                     f'<div class="lk-note">{tr(texto)}</div></div>', unsafe_allow_html=True)
    st.markdown('<div class="lk-card" style="border-left:3px solid ' + GOLD + '"><div class="lk-note">' +
                tr(ed.UK_PROCESADORES) + '</div></div>', unsafe_allow_html=True)

    # ---------------- Clientes
    st.markdown('---')
    st.markdown(tr('### 🤝 Clientes actuales y potenciales', '### 🤝 Current and potential customers'))
    c_a, c_p = st.columns(2, gap='large')
    with c_a:
        st.markdown(tr('**Clientes actuales (públicos)**', '**Current customers (public)**'))
        for nombre, pais, seg_es, seg_en, det_es, det_en in ed.CLIENTES_ACTUALES:
            st.markdown(f'<div class="lk-card" style="border-left:3px solid {AQUA}"><span class="lk-tag">{pais} · '
                        f'{tr(seg_es, seg_en).upper()}</span><h4>{nombre}</h4><div class="lk-note">{tr(det_es, det_en)}</div></div>',
                        unsafe_allow_html=True)
    with c_p:
        st.markdown(tr('**Clientes potenciales (propuesta)**', '**Potential customers (proposal)**'))
        for titulo, texto in ed.CLIENTES_POTENCIALES:
            st.markdown(f'<div class="lk-card" style="border-left:3px solid {GOLD}"><h4>{tr(titulo)}</h4>'
                        f'<div class="lk-note">{tr(texto)}</div></div>', unsafe_allow_html=True)
    st.caption(tr('Clientes actuales tomados de anuncios públicos; los potenciales son una propuesta de análisis para validar con el equipo comercial.',
                  'Current customers taken from public announcements; potential ones are an analysis proposal to validate with the sales team.'))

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
