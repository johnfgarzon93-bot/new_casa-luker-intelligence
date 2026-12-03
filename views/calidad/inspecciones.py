"""Calidad / Inspecciones: 📦 Inspección cajas (biblioteca semanal) y 🏭 Inspección BPA bodega (informe automatico F-052)."""
import io
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import bpa
from core import fuentes as fu
from core.acceso import exigir_codigo
from core.i18n import idioma, tr
from core.theme import AQUA, GOLD, SKY

ROJO, VERDE, GRIS = '#f17b85', '#59dfd0', '#4b6c84'
COLOR_RES = {'Critico': '#ff4d6d', 'Mayor': ROJO, 'Menor': GOLD, 'Conforme': VERDE, 'No Aplica': GRIS}
ICONO = {'imagen': '🖼️', 'video': '🎬', 'pdf': '📄', 'excel': '📊', 'word': '📝', 'presentacion': '📽️', 'carpeta': '📁', 'otro': '📎'}
hoy = date.today()

exigir_codigo('inspecciones', tr('Inspecciones de calidad', 'Quality inspections'))

st.markdown('''<style>
.lk-card{background:linear-gradient(160deg,#173049,#10223a);border:1px solid #2d4a62;border-radius:14px;padding:16px 18px;margin-bottom:12px}
.lk-card h4{margin:2px 0 6px;color:#fff!important}
.lk-note{font-size:.8rem;color:#c9d8e4!important;line-height:1.5}
.lk-kpi{background:linear-gradient(150deg,#1a324c,#11243a);border:1px solid #2b455d;border-radius:14px;padding:14px 16px;height:100%}
.lk-kpi .l{font-size:.75rem;color:#c9d8e4!important;letter-spacing:.03em}.lk-kpi .v{font-size:1.7rem;font-weight:800;line-height:1.2}
.lk-kpi .s{font-size:.75rem;color:#9fb6c9!important}
.lk-chip2{display:inline-block;border-radius:999px;padding:2px 10px;font-size:.72rem;font-weight:800;margin-right:6px}
.lk-nc-meta{font-size:.82rem;color:#c9d8e4!important;line-height:1.6}
.lk-nc-meta b{color:#fff!important}
.lk-file{display:flex;align-items:center;gap:10px;padding:9px 12px;border:1px solid #2d4a62;border-radius:10px;margin-bottom:8px;background:#13273d}
.lk-file a{color:#fff!important;font-weight:600;text-decoration:none}.lk-file a:hover{color:#59dfd0!important}
.lk-file small{color:#9fb6c9!important;margin-left:auto}
.st-key-insp_tipo [data-testid="stButtonGroup"] button{min-height:52px!important;font-size:1rem!important;padding:8px 22px!important}
@media(max-width:760px){.st-key-insp_kpis [data-testid="stHorizontalBlock"]{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px!important}
 .st-key-insp_kpis [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{width:auto!important;min-width:0!important;flex:none!important}}
</style>''', unsafe_allow_html=True)


def chip(texto, color):
    return f'<span class="lk-chip2" style="background:{color}22;border:1px solid {color};color:{color}!important">{texto}</span>'


def kpi(col, etiqueta, valor, sub='', color='#ffffff'):
    col.markdown(f'<div class="lk-kpi"><div class="l">{etiqueta}</div><div class="v" style="color:{color}!important">{valor}</div>'
                 f'<div class="s">{sub}</div></div>', unsafe_allow_html=True)


def fmt_pct(v, dec=1):
    if v is None or pd.isna(v):
        return '—'
    s = f'{v:.{dec}f}%'
    return s.replace('.', ',') if idioma() == 'es' else s


def fmt_fecha(d):
    if not d:
        return '—'
    meses_es = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
    return f'{d.day} {meses_es[d.month - 1]} {d.year}' if idioma() == 'es' else d.strftime('%d %b %Y')


def tamano(b):
    return f'{b / 1e6:.1f} MB' if b > 1e6 else (f'{b / 1e3:.0f} KB' if b else '')


def aviso_origen(clave, origen, error):
    if origen == 'drive':
        st.caption(tr('🟢 Conectado a Google Drive · se actualiza cada 5 minutos.', '🟢 Connected to Google Drive · refreshes every 5 minutes.'))
    else:
        st.caption(tr('🟡 Leyendo la carpeta del repositorio (data/inspecciones). Configura Google Drive para que se actualice solo.',
                      '🟡 Reading the repository folder (data/inspecciones). Set up Google Drive for automatic updates.'))
    if error:
        st.warning(tr('No se pudo leer Google Drive; se muestra la copia del repositorio. Detalle: ',
                      'Could not read Google Drive; showing the repository copy. Detail: ') + error[:300])


# ============================================================================ encabezado y sub-botones
st.markdown(f'<div style="margin:18px 0 5px;color:#59dfd0;font-size:.73rem;font-weight:700;letter-spacing:.14em">'
            f'{tr("CALIDAD / INSPECCIONES", "QUALITY / INSPECTIONS")}</div>', unsafe_allow_html=True)
st.title(tr('Inspecciones de calidad', 'Quality inspections'))

OPCIONES = {'cajas': ('📦 Inspección cajas', '📦 Box inspection'), 'bpa': ('🏭 Inspección BPA bodega', '🏭 Warehouse GMP inspection')}
if 'insp_tipo' not in st.session_state or st.session_state.insp_tipo is None:
    st.session_state.insp_tipo = st.query_params.get('tipo') if st.query_params.get('tipo') in OPCIONES else 'bpa'
with st.container(key='insp_tipo_box'):
    tipo = st.segmented_control(tr('Tipo de inspección', 'Inspection type'), list(OPCIONES), key='insp_tipo',
                                format_func=lambda k: tr(OPCIONES[k]), label_visibility='collapsed') or 'bpa'
c_btn, c_cap = st.columns([1, 3], vertical_alignment='center')
if c_btn.button(tr('↻ Actualizar carpetas', '↻ Refresh folders'), use_container_width=True):
    fu.semanas.clear()
    fu.contenido.clear()
    st.rerun()


# ============================================================================ 📦 INSPECCIÓN CAJAS
def vista_cajas():
    carpetas, origen, error = fu.semanas('cajas')
    aviso_origen('cajas', origen, error)
    if not carpetas:
        st.info(tr('Aún no hay carpetas de inspección de cajas. Crea una carpeta por semana (por ejemplo "2026-S49") '
                   'dentro de la carpeta de Cajas y aparecerá aquí sola.',
                   'No box-inspection folders yet. Create one folder per week (e.g. "2026-S49") inside the Boxes folder '
                   'and it will show up here automatically.'))
        return
    total = sum(len(c.archivos) for c in carpetas)
    fotos = sum(a.tipo == 'imagen' for c in carpetas for a in c.archivos)
    with st.container(key='insp_kpis'):
        k = st.columns(4, gap='small')
        kpi(k[0], tr('Semanas registradas', 'Weeks logged'), len(carpetas))
        kpi(k[1], tr('Archivos', 'Files'), total)
        kpi(k[2], tr('Fotos', 'Photos'), fotos)
        kpi(k[3], tr('Última carpeta', 'Latest folder'), carpetas[0].nombre, fmt_fecha(carpetas[0].fecha), GOLD)

    nombres = [c.nombre for c in carpetas]
    sel = st.selectbox(tr('Semana', 'Week'), nombres, index=0, key='cajas_semana')
    c = carpetas[nombres.index(sel)]
    cab1, cab2 = st.columns([3, 1], vertical_alignment='center')
    cab1.markdown(f'### 📁 {c.nombre}  ·  {fmt_fecha(c.fecha)}')
    if c.link:
        cab2.link_button(tr('Abrir carpeta en Drive', 'Open folder in Drive'), c.link, use_container_width=True)

    por_tipo = {}
    for a in c.archivos:
        por_tipo.setdefault(a.tipo, []).append(a)

    imgs = por_tipo.get('imagen', [])
    if imgs:
        st.markdown(tr(f'#### 🖼️ Fotos ({len(imgs)})', f'#### 🖼️ Photos ({len(imgs)})'))
        mostrar = imgs if st.toggle(tr('Ver todas', 'Show all'), key='cajas_todas') else imgs[:8]
        cols = st.columns(4, gap='small')
        for i, a in enumerate(mostrar):
            with cols[i % 4]:
                try:
                    st.image(fu.contenido(a.origen, a.ref, a.mime, str(a.modificado)), caption=a.nombre, use_container_width=True)
                except Exception:
                    st.caption(f'🖼️ {a.nombre}')
    vids = por_tipo.get('video', [])
    if vids:
        st.markdown(tr(f'#### 🎬 Videos ({len(vids)})', f'#### 🎬 Videos ({len(vids)})'))
        for a in vids:
            if a.origen == 'repo' and a.tamano < 60e6:
                st.video(a.ref)
            st.markdown(f'<div class="lk-file">🎬 <a href="{a.link or "#"}" target="_blank">{a.nombre}</a><small>{tamano(a.tamano)}</small></div>',
                        unsafe_allow_html=True)
    docs = [a for t in ('pdf', 'word', 'excel', 'presentacion', 'carpeta', 'otro') for a in por_tipo.get(t, [])]
    if docs:
        st.markdown(tr(f'#### 📄 Informes y documentos ({len(docs)})', f'#### 📄 Reports and documents ({len(docs)})'))
        for a in docs:
            f1, f2 = st.columns([5, 1], vertical_alignment='center')
            enlace = f'<a href="{a.link}" target="_blank">{a.nombre}</a>' if a.link else f'<b>{a.nombre}</b>'
            f1.markdown(f'<div class="lk-file">{ICONO.get(a.tipo, "📎")} {enlace}<small>{tamano(a.tamano)}</small></div>',
                        unsafe_allow_html=True)
            if a.tipo != 'carpeta' and (a.origen == 'repo' or a.tamano < 25e6):
                try:
                    f2.download_button('⬇', fu.contenido(a.origen, a.ref, a.mime, str(a.modificado)), file_name=a.nombre,
                                       key=f'dl_{a.ref}', use_container_width=True)
                except Exception:
                    pass

    with st.expander(tr('Historial de todas las semanas', 'All weeks history')):
        tabla = pd.DataFrame([{tr('Semana', 'Week'): c.nombre, tr('Fecha', 'Date'): fmt_fecha(c.fecha),
                               tr('Fotos', 'Photos'): sum(a.tipo == 'imagen' for a in c.archivos),
                               tr('Videos', 'Videos'): sum(a.tipo == 'video' for a in c.archivos),
                               tr('Documentos', 'Documents'): sum(a.tipo not in ('imagen', 'video') for a in c.archivos),
                               'Link': c.link} for c in carpetas])
        st.dataframe(tabla, hide_index=True, use_container_width=True,
                     column_config={'Link': st.column_config.LinkColumn('Drive', display_text=tr('Abrir', 'Open'))})


# ============================================================================ 🏭 INSPECCIÓN BPA BODEGA
@st.cache_data(ttl=3600, show_spinner=False, max_entries=60)
def leer(origen, ref, mime, modificado, nombre, carpeta, fecha_carpeta):
    raw = fu.contenido(origen, ref, mime, modificado)
    m = bpa.leer_f052(raw, nombre + ' ' + carpeta, fecha_carpeta)
    m.update(raw=raw, carpeta=carpeta, origen=origen)
    return m


def _excel_de(carpeta):
    xls = [a for a in carpeta.archivos if a.tipo == 'excel' and not a.nombre.lower().endswith('.csv')]
    prefer = [a for a in xls if any(k in a.nombre.lower() for k in ('052', 'bpa', 'inspecc', 'autoinspecc'))]
    return (prefer or xls or [None])[0]


def vista_bpa():
    carpetas, origen, error = fu.semanas('bpa')
    aviso_origen('bpa', origen, error)
    inspecciones, fallidos = [], []
    for c in carpetas:
        a = _excel_de(c)
        if a is None:
            continue
        try:
            inspecciones.append(leer(a.origen, a.ref, a.mime, str(a.modificado), a.nombre, c.nombre, c.fecha))
        except Exception as e:
            fallidos.append(f'{c.nombre}/{a.nombre}: {e}')
    with st.expander(tr('➕ Subir un Excel F-052 para ver el informe ahora (no se guarda)',
                        '➕ Upload an F-052 Excel to see the report now (not saved)')):
        sub = st.file_uploader('Excel', type=['xlsx', 'xlsm'], key='bpa_subida', label_visibility='collapsed')
        if sub is not None:
            try:
                m = bpa.leer_f052(sub.getvalue(), sub.name)
                m.update(raw=sub.getvalue(), carpeta=tr('Subido ahora', 'Uploaded now'), origen='subida')
                inspecciones.append(m)
            except Exception as e:
                st.error(tr('No se pudo leer el archivo: ', 'Could not read the file: ') + str(e))
    for f in fallidos:
        st.warning(tr('No se pudo leer ', 'Could not read ') + f)
    if not inspecciones:
        st.info(tr('Aún no hay inspecciones BPA. Deja el Excel F-052 de la semana en una carpeta (por ejemplo "2026-S49") '
                   'dentro de la carpeta de BPA Bodega y el informe aparecerá aquí solo.',
                   'No GMP inspections yet. Drop the week\'s F-052 Excel in a folder (e.g. "2026-S49") inside the '
                   'Warehouse GMP folder and the report will appear here automatically.'))
        return

    inspecciones.sort(key=lambda m: m['fecha'], reverse=True)
    etiquetas = [f"{m['carpeta']} · {fmt_fecha(m['fecha'])}" for m in inspecciones]
    sel = st.selectbox(tr('Inspección', 'Inspection'), etiquetas, index=0, key='bpa_sel')
    m = inspecciones[etiquetas.index(sel)]
    items = m['items']
    anteriores = [x for x in inspecciones if x['fecha'] <= m['fecha'] and x['origen'] != 'subida' or x is m]
    tendencia, ultimo, cerrados = bpa.historial(anteriores)
    rec = dict(zip(ultimo.fila, ultimo.semanas_con_nc)) if not ultimo.empty else {}

    # ---------------- cabecera
    h1, h2 = st.columns([3, 1], vertical_alignment='center')
    h1.markdown(f'<div class="lk-note">CASA LUKER UK · DİNÇER LOGISTICS · LUK-AC-FOR-052<br>'
                f'{tr("Evaluador", "Assessor")}: <b>{m.get("evaluador") or "—"}</b> · {tr("Fecha", "Date")}: <b>{fmt_fecha(m["fecha"])}</b> · '
                f'{tr("Archivo", "File")}: {m["nombre"].strip()}</div>', unsafe_allow_html=True)
    h2.download_button(tr('⬇ Descargar Excel', '⬇ Download Excel'), m['raw'], file_name=m['nombre'].split(' ')[0] or 'F052.xlsx',
                       mime=fu.XLSX, use_container_width=True, key='bpa_dl')
    r = bpa.resumen(items)
    with st.container(key='insp_kpis'):
        k = st.columns(6, gap='small')
        kpi(k[0], tr('Criterios', 'Criteria'), r['criterios'], f"{r['programas']} {tr('programas', 'programmes')}")
        kpi(k[1], tr('Conformes', 'Compliant'), r['conforme'], fmt_pct(r['conformidad_simple']), VERDE)
        kpi(k[2], tr('NC mayores', 'Major NC'), r['mayor'], '', ROJO)
        kpi(k[3], tr('NC menores', 'Minor NC'), r['menor'], '', GOLD)
        kpi(k[4], tr('NC críticas', 'Critical NC'), r['critico'], '', COLOR_RES['Critico'] if r['critico'] else '#ffffff')
        kpi(k[5], tr('Cumplimiento ponderado', 'Weighted compliance'), fmt_pct(r['cumplimiento_promedio']),
            tr('promedio de programas', 'programme average'), AQUA)
    st.caption(tr(f'Conformidad simple sobre {r["criterios"] - r["no_aplica"]} criterios aplicables ({r["no_aplica"]} "No aplica"). '
                  'El cumplimiento ponderado usa la regla del formato: −20% por crítica, −10% por mayor y −5% por menor en cada programa.',
                  f'Simple conformity over {r["criterios"] - r["no_aplica"]} applicable criteria ({r["no_aplica"]} "Not applicable"). '
                  'Weighted compliance uses the form\'s rule: −20% per critical, −10% per major and −5% per minor in each programme.'))

    nc = items[items.es_nc].copy()
    nc['estado_calc'] = [bpa.estado_hallazgo(f, hoy) for _, f in nc.iterrows()]
    nc = nc.sort_values(['fecha_compromiso', 'fila'], na_position='last').reset_index(drop=True)
    nc['codigo'] = [f'NC-{i + 1:02d}' for i in range(len(nc))]

    t1, t2, t3, t4, t5 = st.tabs([tr('📊 Programas', '📊 Programmes'), tr(f'🚩 No conformidades ({len(nc)})', f'🚩 Non-conformities ({len(nc)})'),
                                  tr('📅 Cronograma', '📅 Timeline'), tr('🧩 Frentes', '🧩 Fronts'), tr('📈 Evolución', '📈 Trend')])

    # ---------------- 1. programas
    with t1:
        prog = bpa.cumplimiento_programas(items)
        filtro = st.radio(tr('Ver', 'Show'), ['todos', 'hallazgos', 'conformes'], horizontal=True, key='bpa_filtro_prog',
                          format_func=lambda k: {'todos': tr(f'Todos ({len(prog)})', f'All ({len(prog)})'),
                                                 'hallazgos': tr(f'Con hallazgos ({(prog.nc > 0).sum()})', f'With findings ({(prog.nc > 0).sum()})'),
                                                 'conformes': tr(f'Conformes ({(prog.nc == 0).sum()})', f'Compliant ({(prog.nc == 0).sum()})')}[k])
        p = prog if filtro == 'todos' else (prog[prog.nc > 0] if filtro == 'hallazgos' else prog[prog.nc == 0])
        p = p.sort_values('cumplimiento', ascending=False)
        colores = [VERDE if v >= 95 else (GOLD if v >= 85 else ROJO) for v in p.cumplimiento.fillna(0)]
        fig = go.Figure(go.Bar(x=p.cumplimiento, y=p.programa, orientation='h', marker_color=colores,
                               text=[f'{fmt_pct(v, 0)}  ·  {int(c)} {tr("crit.", "crit.")} · {int(n)} NC' for v, c, n in zip(p.cumplimiento, p.criterios, p.nc)],
                               textposition='auto', hovertemplate='%{y}<br>%{x:.0f}%<extra></extra>'))
        fig.update_layout(height=max(260, 34 * len(p) + 40), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                          font=dict(color='#ffffff', size=12), margin=dict(l=8, r=8, t=10, b=10),
                          xaxis=dict(range=[0, 105], showgrid=True, gridcolor='#22384d', title='%'), yaxis=dict(autorange='reversed'))
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False}, key='bpa_prog')
        if (prog.nc > 0).any():
            peor = prog.sort_values('cumplimiento').iloc[0]
            st.markdown('<div class="lk-note">' + tr(f'El frente más afectado es <b>{peor.programa}</b> ({fmt_pct(peor.cumplimiento, 0)}, {int(peor.nc)} no conformidades).',
                                                     f'The most affected area is <b>{peor.programa}</b> ({fmt_pct(peor.cumplimiento, 0)}, {int(peor.nc)} non-conformities).') + '</div>',
                        unsafe_allow_html=True)

    # ---------------- 2. no conformidades
    with t2:
        if nc.empty:
            st.success(tr('Sin no conformidades en esta inspección. 🎉', 'No non-conformities in this inspection. 🎉'))
        else:
            f1, f2, f3 = st.columns([2, 2, 1])
            clases = f1.multiselect(tr('Clasificación', 'Classification'), ['Critico', 'Mayor', 'Menor'], default=['Critico', 'Mayor', 'Menor'], key='bpa_cls')
            estados = f2.multiselect(tr('Estado', 'Status'), ['Vencido', 'Abierto', 'Cerrado'], default=['Vencido', 'Abierto', 'Cerrado'], key='bpa_est',
                                     format_func=lambda e: {'Vencido': tr('Vencido', 'Overdue'), 'Abierto': tr('Abierto', 'Open'), 'Cerrado': tr('Cerrado', 'Closed')}[e])
            abrir = f3.toggle(tr('Desplegar todos', 'Expand all'), key='bpa_abrir')
            vista = nc[nc.resultado.isin(clases) & nc.estado_calc.isin(estados)]
            st.caption(tr(f'{len(vista)} hallazgos · ordenados por fecha de cumplimiento', f'{len(vista)} findings · sorted by due date'))
            col_est = {'Vencido': ROJO, 'Abierto': GOLD, 'Cerrado': VERDE}
            for _, f in vista.iterrows():
                n_sem = int(rec.get(f.fila, 1))
                rec_txt = tr(f' · 🔁 {n_sem} semanas seguidas', f' · 🔁 {n_sem} weeks running') if n_sem > 1 else ''
                titulo = (f'{f.codigo} · {f.programa[:40]} · {tr(f.resultado, {"Critico": "Critical", "Mayor": "Major", "Menor": "Minor"}[f.resultado])}'
                          f' · {tr("vence", "due")} {fmt_fecha(f.fecha_compromiso)} · {tr(f.estado_calc, {"Vencido": "Overdue", "Abierto": "Open", "Cerrado": "Closed"}[f.estado_calc])}{rec_txt}')
                with st.expander(titulo, expanded=abrir):
                    st.markdown(chip(f.resultado.upper(), COLOR_RES[f.resultado]) + chip(f.estado_calc.upper(), col_est[f.estado_calc]) +
                                (chip(tr(f'RECURRENTE {n_sem} SEM', f'RECURRING {n_sem} WKS'), '#c0a7ff') if n_sem > 1 else ''),
                                unsafe_allow_html=True)
                    st.markdown(f'<div class="lk-nc-meta"><b>{tr("Criterio", "Criterion")}:</b> {f.criterio}<br>'
                                f'<b>{tr("Observación", "Observation")}:</b> {f.observacion or "—"}<br>'
                                f'<b>{tr("Análisis de causa", "Root cause")}:</b> {f.causa or "—"}<br>'
                                f'<b>{tr("Acción", "Action")}:</b> {f.accion or "—"}<br>'
                                f'<b>{tr("Responsable", "Owner")}:</b> {f.responsable or "—"} · <b>{tr("Entregable", "Deliverable")}:</b> {f.entregable or "—"}<br>'
                                f'<b>{tr("Fecha de cumplimiento", "Due date")}:</b> {fmt_fecha(f.fecha_compromiso)}'
                                + (f' · <b>{tr("Cierre", "Closed on")}:</b> {fmt_fecha(f.fecha_cierre)}' if f.fecha_cierre else '')
                                + f' · {tr("Fila del Excel", "Excel row")} {f.fila}</div>', unsafe_allow_html=True)
            plan = nc[['codigo', 'programa', 'criterio', 'resultado', 'observacion', 'causa', 'accion', 'responsable', 'entregable',
                       'fecha_compromiso', 'estado_calc', 'fila']].rename(columns={'estado_calc': 'estado'})
            buf = io.BytesIO()
            plan.to_excel(buf, index=False, sheet_name='Plan de accion')
            st.download_button(tr('⬇ Descargar plan de acción (Excel)', '⬇ Download action plan (Excel)'), buf.getvalue(),
                               file_name=f'Plan_accion_{m["fecha"]}.xlsx', mime=fu.XLSX, key='bpa_plan')

    # ---------------- 3. cronograma
    with t3:
        if nc.empty:
            st.info(tr('Sin compromisos pendientes.', 'No pending commitments.'))
        else:
            pend = nc[nc.estado_calc != 'Cerrado']
            futuras = pend[pend.fecha_compromiso.notna() & (pend.fecha_compromiso >= hoy)]
            prox = futuras.fecha_compromiso.min() if not futuras.empty else None
            vencidos = int((pend.estado_calc == 'Vencido').sum())
            c1, c2, c3 = st.columns(3)
            kpi(c1, tr('Próximo vencimiento', 'Next due date'), fmt_fecha(prox) if prox else '—',
                tr(f'en {(prox - hoy).days} días', f'in {(prox - hoy).days} days') if prox else '', GOLD)
            kpi(c2, tr(f'Vencidos al {fmt_fecha(hoy)}', f'Overdue as of {fmt_fecha(hoy)}'), vencidos, '', ROJO if vencidos else VERDE)
            kpi(c3, tr('Abiertos', 'Open'), len(pend))
            fechas = sorted(nc.fecha_compromiso.dropna().unique())
            fig = go.Figure()
            for cls in ('Critico', 'Mayor', 'Menor'):
                fig.add_trace(go.Bar(x=[fmt_fecha(d) for d in fechas], y=[int(((nc.fecha_compromiso == d) & (nc.resultado == cls)).sum()) for d in fechas],
                                     name=tr(cls, {'Critico': 'Critical', 'Mayor': 'Major', 'Menor': 'Minor'}[cls]), marker_color=COLOR_RES[cls]))
            fig.update_layout(barmode='stack', height=300, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                              font=dict(color='#ffffff', size=12), margin=dict(l=8, r=8, t=10, b=10),
                              legend=dict(orientation='h', y=-0.2), yaxis=dict(title=tr('Hallazgos', 'Findings'), gridcolor='#22384d', dtick=1))
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False}, key='bpa_crono')

    # ---------------- 4. frentes
    with t4:
        if nc.empty:
            st.info(tr('Sin hallazgos para agrupar.', 'No findings to group.'))
        else:
            st.markdown(tr(f'Las {len(nc)} no conformidades se agrupan en frentes operativos para no duplicar solicitudes a Dincer.',
                           f'The {len(nc)} non-conformities are grouped into operational fronts to avoid duplicate requests to Dincer.'))
            nombres_f = {k: n for k, n, _ in bpa.FRENTES}
            grupos = nc.groupby('frente', sort=False)
            orden = sorted(grupos.groups, key=lambda k: -len(grupos.groups[k]))
            for i in range(0, len(orden), 3):
                cols = st.columns(3, gap='medium')
                for col, clave in zip(cols, orden[i:i + 3]):
                    g = grupos.get_group(clave)
                    titulo = tr(nombres_f.get(clave, ('Otros', 'Other')))
                    col.markdown(f'<div class="lk-card"><div style="font-size:2rem;font-weight:800;color:{GOLD}">{len(g)}</div><h4>{titulo}</h4>'
                                 f'<div class="lk-note">{", ".join(g.codigo)}<br>{"; ".join(o[:70] for o in g.observacion if o)}</div></div>',
                                 unsafe_allow_html=True)
            st.caption(tr('Agrupación automática por palabras clave del criterio y la observación.',
                          'Automatic grouping by keywords in the criterion and observation.'))

    # ---------------- 5. evolucion semanal
    with t5:
        if len(tendencia) < 2:
            st.info(tr('La evolución aparece desde la segunda semana con Excel cargado.', 'The trend appears from the second week with an Excel file.'))
        else:
            fig = go.Figure()
            fig.add_trace(go.Bar(x=tendencia.semana, y=tendencia.nc, name=tr('No conformidades', 'Non-conformities'), marker_color=ROJO, yaxis='y2', opacity=.55))
            fig.add_trace(go.Scatter(x=tendencia.semana, y=tendencia.cumplimiento, name=tr('Cumplimiento ponderado %', 'Weighted compliance %'),
                                     mode='lines+markers', line=dict(color=AQUA, width=3)))
            fig.update_layout(height=330, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='#ffffff', size=12),
                              margin=dict(l=8, r=8, t=10, b=10), legend=dict(orientation='h', y=-0.2),
                              yaxis=dict(title='%', gridcolor='#22384d'), yaxis2=dict(overlaying='y', side='right', showgrid=False, title='NC'))
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False}, key='bpa_trend')
            recurrentes = ultimo[ultimo.semanas_con_nc > 1].sort_values('semanas_con_nc', ascending=False)
            c1, c2 = st.columns(2, gap='large')
            with c1:
                st.markdown(tr(f'#### 🔁 Hallazgos recurrentes ({len(recurrentes)})', f'#### 🔁 Recurring findings ({len(recurrentes)})'))
                for _, f in recurrentes.iterrows():
                    st.markdown(f'<div class="lk-file">🔁 <b>{int(f.semanas_con_nc)} {tr("sem.", "wks")}</b> · {f.criterio[:90]}</div>', unsafe_allow_html=True)
                if recurrentes.empty:
                    st.caption(tr('Ninguno: todos los hallazgos son nuevos esta semana.', 'None: all findings are new this week.'))
            with c2:
                st.markdown(tr(f'#### ✅ Cerrados desde la inspección anterior ({len(cerrados)})', f'#### ✅ Closed since previous inspection ({len(cerrados)})'))
                for c in cerrados:
                    st.markdown(f'<div class="lk-file">✅ {c[:100]}</div>', unsafe_allow_html=True)
                if not cerrados:
                    st.caption(tr('Ninguno todavía.', 'None yet.'))

    # ---------------- evaluacion ejecutiva
    st.markdown('---')
    st.markdown(tr('### 📝 Evaluación ejecutiva', '### 📝 Executive assessment'))
    vencidos = int((nc.estado_calc == 'Vencido').sum()) if not nc.empty else 0
    recur = int((ultimo.semanas_con_nc > 1).sum()) if not ultimo.empty else 0
    prog = bpa.cumplimiento_programas(items)
    peores = ', '.join(prog[prog.nc > 0].sort_values('cumplimiento').programa.head(2)) or '—'
    delta = ''
    if len(tendencia) > 1:
        d = tendencia.cumplimiento.iloc[-1] - tendencia.cumplimiento.iloc[-2]
        delta = tr(f' Frente a la semana anterior el cumplimiento {"mejoró" if d >= 0 else "bajó"} {fmt_pct(abs(d))}.',
                   f' Compared with the previous week, compliance {"improved" if d >= 0 else "fell"} {fmt_pct(abs(d))}.')
    st.markdown('<div class="lk-card"><div class="lk-note" style="font-size:.9rem">' + tr(
        f'Conformidad de <b>{fmt_pct(r["conformidad_simple"])}</b> y cumplimiento ponderado de <b>{fmt_pct(r["cumplimiento_promedio"])}</b>, '
        f'con <b>{len(nc)}</b> no conformidades ({r["mayor"]} mayores, {r["menor"]} menores, {r["critico"]} críticas). '
        f'Las áreas más afectadas son: {peores}. Hay <b>{vencidos}</b> compromisos vencidos y <b>{recur}</b> hallazgos que se repiten de semanas anteriores.'
        f'{delta} El foco no es solo subir el porcentaje sino cerrar de forma efectiva las no conformidades recurrentes.',
        f'Conformity of <b>{fmt_pct(r["conformidad_simple"])}</b> and weighted compliance of <b>{fmt_pct(r["cumplimiento_promedio"])}</b>, '
        f'with <b>{len(nc)}</b> non-conformities ({r["mayor"]} major, {r["menor"]} minor, {r["critico"]} critical). '
        f'Most affected areas: {peores}. There are <b>{vencidos}</b> overdue commitments and <b>{recur}</b> findings recurring from previous weeks.'
        f'{delta} The focus is not only raising the percentage but effectively closing recurring non-conformities.') + '</div></div>',
        unsafe_allow_html=True)


if tipo == 'cajas':
    vista_cajas()
else:
    vista_bpa()
