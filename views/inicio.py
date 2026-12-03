"""Panel inicial: tarjetas por area con acceso a cada modulo."""
import streamlit as st

from core import mercados as mk
from core.datos import resumen_temperatura
from core.i18n import tr
from core.registry import AREAS, archivo

total_modulos = sum(len(a.modulos) for a in AREAS)
activos = sum(m.activo for a in AREAS for m in a.modulos)

st.markdown(f'''
<div class="lk-hero">
  <div class="lk-kicker">{tr('PORTAL DE OPERACIONES', 'OPERATIONS PORTAL')}</div>
  <h1>Casa Luker <span>Intelligence</span></h1>
  <p>{tr('Calidad, logística y estrategia en un solo lugar. Elige un área para entrar a sus reportes.',
         'Quality, logistics and strategy in one place. Choose an area to open its reports.')}</p>
  <div class="lk-chips">
    <div class="lk-chip"><b>{len(AREAS)}</b> {tr('áreas', 'areas')}</div>
    <div class="lk-chip"><b>{total_modulos}</b> {tr('módulos', 'modules')}</div>
    <div class="lk-chip"><b>{activos}</b> {tr('en operación', 'live')}</div>
    <div class="lk-chip">Colombia × United Kingdom</div>
  </div>
</div>''', unsafe_allow_html=True)


def mini_temperatura():
    r = resumen_temperatura()
    if not r:
        return ''
    v = r['valor']
    clase = 'lk-ok' if 18 <= v <= 20 else ('lk-low' if v < 18 else 'lk-high')
    estado = {'lk-ok': tr('en objetivo', 'on target'),
              'lk-low': tr('bajo objetivo', 'below target'),
              'lk-high': tr('sobre objetivo', 'above target')}[clase]
    return (f'<div class="lk-mini">{tr("Último día medido", "Last measured day")} · {r["fecha"]:%d %b %Y}<br>'
            f'<b class="{clase}">{v:.1f} °C</b> &nbsp;{estado}<br>'
            f'{tr("Últimos", "Last")} {r["dias_7d"]} {tr("días", "days")}: '
            f'{r["en_objetivo_7d"]} {tr("en", "within")} 18–20 °C</div>')


def _num(v, dec):
    s = f'{v:,.{dec}f}'
    return s.replace(',', 'X').replace('.', ',').replace('X', '.') if tr('es', 'en') == 'es' else s


_CSS_FX = '''<style>
.lk-fx-t{margin:12px 0 4px;font-size:.68rem;letter-spacing:.08em;text-transform:uppercase;color:#9fb6c9!important}
.lk-fx{display:flex;align-items:baseline;gap:8px;padding:6px 0;border-top:1px solid rgba(255,255,255,.07);font-size:.8rem}
.lk-fx span{color:#9fb6c9!important;min-width:60px;font-weight:700}
.lk-fx b{color:#fff!important;font-size:.95rem}.lk-fx b small{color:#9fb6c9!important;font-weight:400;font-size:.7rem}
.lk-fx em{margin-left:auto;font-style:normal;font-size:.76rem;white-space:nowrap}
.lk-fx-s{font-size:.64rem;color:#7f98ad!important;margin-top:4px}
</style>'''


def _var(serie):
    """(ultimo valor, variacion % frente al dato anterior) o (None, None)."""
    s = serie.dropna()
    if len(s) < 2:
        return None, None
    v, ant = float(s.iloc[-1]), float(s.iloc[-2])
    return v, (v / ant - 1) * 100


def _fila_fx(par, v, c, dec, unidad):
    clase = 'lk-ok' if c >= 0 else 'lk-high'
    return (f'<div class="lk-fx"><span>{par}</span><b>{_num(v, dec)} <small>{unidad}</small></b>'
            f'<em class="{clase}">{"▲" if c >= 0 else "▼"} {"+" if c >= 0 else ""}{_num(c, 2)}%</em></div>')


def mini_estrategia():
    partes = []
    try:
        cc = mk.futuro('CC=F')
    except Exception:
        cc = None
    if cc is not None and len(cc) > 1:
        v, ant = cc.close.iloc[-1], cc.close.iloc[-2]
        c = (v / ant - 1) * 100
        clase = 'lk-ok' if c >= 0 else 'lk-high'
        partes.append(f'{tr("Cacao ICE NY", "Cocoa ICE NY")}<br><b class="{clase}">{_num(v, 0)} USD/t</b> '
                      f'&nbsp;{"▲" if c >= 0 else "▼"} {"+" if c >= 0 else ""}{_num(c, 2)}%')
    # Divisas del dia: libra, dolar y peso colombiano (BCE + TRM)
    try:
        fx = mk.divisas_bce()
        gbp = _var(fx.GBPUSD) if fx is not None and not fx.empty else (None, None)
    except Exception:
        gbp = (None, None)
    try:
        t = mk.trm()
        cop = _var(t.TRM) if t is not None and not t.empty else (None, None)
    except Exception:
        cop = (None, None)
    filas = []
    if gbp[0] is not None:
        filas.append(_fila_fx('GBP/USD', gbp[0], gbp[1], 4, 'USD'))
    if cop[0] is not None:
        filas.append(_fila_fx('USD/COP', cop[0], cop[1], 0, 'COP'))
    if gbp[0] is not None and cop[0] is not None:
        gc_c = ((1 + gbp[1] / 100) * (1 + cop[1] / 100) - 1) * 100
        filas.append(_fila_fx('GBP/COP', gbp[0] * cop[0], gc_c, 0, 'COP'))
    html_fx = ''
    if filas:
        html_fx = (f'<div class="lk-fx-t">{tr("Divisas del día", "FX today")}</div>' + ''.join(filas)
                   + f'<div class="lk-fx-s">{tr("Fuente: BCE (Frankfurter) y TRM Colombia · variación frente al dato anterior", "Source: ECB (Frankfurter) and Colombian TRM · change vs previous value")}</div>')
    if not partes and not html_fx:
        return ''
    return _CSS_FX + f'<div class="lk-mini">{"<br>".join(partes)}{html_fx}</div>'


with st.container(key='home_areas'):
    columnas = st.columns(len(AREAS), gap='medium')
    for col, area in zip(columnas, AREAS):
        with col, st.container(border=True, key=f'area_{area.id}'):
            n = len(area.modulos)
            etiqueta_n = tr('módulo', 'module') + ('s' if n != 1 else '')
            st.markdown(f'''
            <div class="lk-area-head" style="--accent:{area.color}">
              <span class="lk-area-dot"></span>
              <span class="lk-area-title">{tr(area.titulo)}</span>
              <span class="lk-area-count">{n} {etiqueta_n}</span>
            </div>
            <div class="lk-area-desc">{tr(area.descripcion)}</div>''', unsafe_allow_html=True)
            for modulo in area.modulos:
                etiqueta = tr(modulo.titulo) if modulo.activo else f'{tr(modulo.titulo)} · {tr("pronto", "soon")}'
                st.page_link(archivo(area, modulo), label=etiqueta, icon=modulo.icono, help=tr(modulo.descripcion))
            if area.id == 'calidad':
                st.markdown(mini_temperatura(), unsafe_allow_html=True)
            if area.id == 'estrategia':
                st.markdown(mini_estrategia(), unsafe_allow_html=True)

# ----------------------------------------------------------------------------- generar informe (PDF)
with st.container(border=True, key='home_informe'):
    from core import informe as inf
    from core.bpa import etiqueta_semana
    from core.i18n import idioma

    st.markdown(f'#### 📄 {tr("Generar informe", "Generate report")}')
    st.caption(tr('Informe semanal en PDF con la marca Casa Luker: pallets de prueba, revisión de pallets, autoinspección BPA '
                  'y temperatura del chiller. Incluye además el informe BPA listo para enviar a Dinçer.',
                  'Weekly PDF report with Casa Luker branding: trial pallets, pallet review, GMP self-inspection and chiller '
                  'temperature. Also includes the GMP report ready to send to Dinçer.'))
    try:
        _semanas = inf.semanas_disponibles()
    except Exception:
        _semanas = []
    if not _semanas:
        st.info(tr('Todavía no hay semanas con datos en Drive.', 'There are no weeks with data in Drive yet.'))
    else:
        c1, c2, c3 = st.columns([2, 2, 1])
        _sem = c1.selectbox(tr('Semana', 'Week'), _semanas, format_func=lambda s: etiqueta_semana(s, idioma()), key='inf_sem')
        _areas = c2.multiselect(tr('Áreas', 'Areas'), ['calidad', 'logistica', 'estrategia'], default=['calidad'], key='inf_areas',
                                format_func=lambda k: {'calidad': tr('Calidad', 'Quality'),
                                                       'logistica': tr('Logística (próximamente)', 'Logistics (coming soon)'),
                                                       'estrategia': tr('Estrategia (próximamente)', 'Strategy (coming soon)')}[k])
        _lang = c3.radio(tr('Idioma del informe', 'Report language'), ['es', 'en'], index=0 if idioma() == 'es' else 1,
                         format_func=lambda k: 'Español' if k == 'es' else 'English', key='inf_lang')
        if [a for a in _areas if a != 'calidad']:
            st.caption(tr('Logística y Estrategia se agregarán al informe más adelante; por ahora se genera Calidad.',
                          'Logistics and Strategy will be added to the report later; Quality is generated for now.'))
        if st.button(tr('📄 Generar informe', '📄 Generate report'), type='primary', use_container_width=True,
                     disabled='calidad' not in _areas, key='inf_btn'):
            with st.spinner(tr('Reuniendo los datos de Drive y armando el PDF…', 'Collecting Drive data and building the PDF…')):
                try:
                    _d = inf.recopilar(_sem)
                    st.session_state['inf_pdf'] = {
                        'sem': _sem, 'lang': _lang, 'logo': bool(_d.get('logo')),
                        'completo': inf.informe_completo(_d, _lang),
                        'bpa': inf.informe_bpa(_d, _lang) if _d.get('bpa') else None}
                except Exception as e:
                    st.session_state.pop('inf_pdf', None)
                    st.error(tr('No se pudo generar el informe: ', 'Could not generate the report: ') + f'{type(e).__name__}: {e}')
        _r = st.session_state.get('inf_pdf')
        if _r and _r['sem'] == _sem:
            _etq = f"{_r['sem'].isoformat()}_{_r['lang'].upper()}"
            d1, d2 = st.columns(2)
            d1.download_button(tr('⬇ Informe completo de Calidad (PDF)', '⬇ Full Quality report (PDF)'), _r['completo'],
                               file_name=f'CasaLuker_Informe_Calidad_{_etq}.pdf', mime='application/pdf',
                               use_container_width=True, key='inf_dl_completo')
            if _r['bpa']:
                d2.download_button(tr('⬇ Informe BPA para Dinçer (PDF)', '⬇ GMP report for Dinçer (PDF)'), _r['bpa'],
                                   file_name=f'CasaLuker_BPA_Dincer_{_etq}.pdf', mime='application/pdf',
                                   use_container_width=True, key='inf_dl_bpa')
            else:
                d2.info(tr('Esta semana no tiene Excel F-052, así que no hay informe BPA.',
                           'This week has no F-052 Excel, so there is no GMP report.'))
            if not _r['logo']:
                st.caption(tr('ℹ️ Para usar el logo: sube un PNG o JPG con "logo" en el nombre a la carpeta BPA de Drive.',
                              'ℹ️ To use the logo: upload a PNG or JPG with "logo" in its name to the BPA Drive folder.'))
