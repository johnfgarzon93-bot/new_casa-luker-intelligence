"""Calidad / Inspecciones: 📦 Inspección cajas (biblioteca semanal) y 🏭 Inspección BPA bodega (informe automatico F-052)."""
import base64
import html
import io
import re
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import bpa
from core import fuentes as fu
from core.acceso import exigir_codigo
from core.i18n import idioma, tr
from core import traduccion as _trad
from core.traduccion import traducir, traducir_df
from core.theme import AQUA, GOLD, SKY
from core.fuentes import Carpeta as Carpeta_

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
    elif origen == 'github':
        st.caption(tr('🟢 Inspecciones guardadas en el portal · usa "➕ Cargar inspección de la semana" para agregar o reemplazar.',
                      '🟢 Inspections stored in the portal · use "➕ Upload this week\'s inspection" to add or replace.'))
    if error:
        st.warning(tr('Aviso de conexión: ', 'Connection notice: ') + error[:300])


# ---------------------------------------------------------------- semanas laborales (lunes a viernes)
def inicio_semanas():
    try:
        return bpa.lunes(date.fromisoformat(str(st.secrets.get('inspecciones', {}).get('inicio', '2026-11-23'))))
    except Exception:
        return date(2026, 11, 23)


def lista_semanas(extra=()):
    """Todas las semanas desde el inicio hasta la actual (mas cualquier semana con datos), de la mas reciente a la mas antigua."""
    ini, act = inicio_semanas(), bpa.lunes(hoy)
    sem = {ini + timedelta(weeks=i) for i in range(max(0, (act - ini).days // 7) + 1)}
    sem |= {s for s in extra if s}
    return sorted(sem, reverse=True)


def etq(lun, corta=False):
    return bpa.etiqueta_semana(lun, idioma(), corta)


def semana_de_carpeta(c):
    return bpa.lunes(bpa.semana_desde_texto(c.nombre) or c.fecha)


def elegir_semana(clave_widget, semanas_con_datos, etiqueta_extra=None):
    """Selector de semana. Marca las semanas sin datos. Por defecto la semana mas reciente con datos."""
    todas = lista_semanas(semanas_con_datos)
    con = set(semanas_con_datos)
    defecto = next((s for s in todas if s in con), todas[0])
    if st.session_state.get(clave_widget) not in todas:
        st.session_state[clave_widget] = defecto

    def fmt(s):
        base = etq(s)
        if s in con:
            return base + (f' · {etiqueta_extra(s)}' if etiqueta_extra else '')
        return base + tr('  ⚠ sin inspección', '  ⚠ no inspection')
    return st.selectbox(tr('Semana', 'Week'), todas, key=clave_widget, format_func=fmt)


# ---------------------------------------------------------------- carga desde el portal
def cargar(clave):
    """Formulario para guardar la inspeccion de una semana en el portal (GitHub)."""
    es_bpa = clave == 'bpa'
    if not fu.github_configurado():
        # Sin guardado en el portal: las inspecciones se agregan subiendo los archivos a Drive
        if fu.drive_configurado(clave):
            enlace = f'https://drive.google.com/drive/folders/{fu.carpeta_drive(clave)}'
            if es_bpa:
                st.caption(tr(f'➕ Para agregar una semana, sube el Excel F-052 a la [carpeta BPA en Drive]({enlace}) con el nombre '
                              'F-052_Inspeccion_BPA_AAAA-MM-DD.xlsx (fecha del lunes de la semana).',
                              f'➕ To add a week, upload the F-052 Excel to the [BPA folder in Drive]({enlace}) named '
                              'F-052_Inspeccion_BPA_YYYY-MM-DD.xlsx (Monday of the week).'))
            else:
                st.caption(tr(f'➕ Para agregar una semana, sube las fotos y documentos a la [carpeta en Drive]({enlace}).',
                              f'➕ To add a week, upload photos and documents to the [Drive folder]({enlace}).'))
        return
    titulo = tr('➕ Cargar inspección de la semana', '➕ Upload this week\'s inspection')
    with st.expander(titulo, expanded=False):
        semanas = lista_semanas([bpa.lunes(hoy) + timedelta(weeks=1)])
        actual = bpa.lunes(hoy)
        sem = st.selectbox(tr('¿A qué semana pertenece?', 'Which week does it belong to?'), semanas,
                           index=semanas.index(actual) if actual in semanas else 0,
                           format_func=lambda s: etq(s) + (tr('  (esta semana)', '  (this week)') if s == actual else ''),
                           key=f'up_sem_{clave}')
        if es_bpa:
            arch = st.file_uploader(tr('Excel F-052 diligenciado', 'Completed F-052 Excel'), type=['xlsx', 'xlsm'], key=f'up_f_{clave}')
            archivos = [arch] if arch else []
            enlaces = ''
        else:
            archivos = st.file_uploader(tr('Fotos, informes (PDF/Word/Excel) y videos cortos (máx. 25 MB c/u)',
                                           'Photos, reports (PDF/Word/Excel) and short videos (max 25 MB each)'),
                                        accept_multiple_files=True, key=f'up_f_{clave}',
                                        type=['jpg', 'jpeg', 'png', 'heic', 'webp', 'pdf', 'docx', 'doc', 'xlsx', 'pptx', 'mp4', 'mov', 'm4v']) or []
            enlaces = st.text_area(tr('Links de videos o carpetas en SharePoint/OneDrive (uno por línea, opcional: "Título | link")',
                                      'Links to videos or SharePoint/OneDrive folders (one per line, optional: "Title | link")'),
                                   key=f'up_links_{clave}', height=80)
        grandes = [a.name for a in archivos if a.size > 25e6]
        if grandes:
            st.error(tr('Estos archivos pasan de 25 MB; súbelos a SharePoint y pega el link: ', 'These files exceed 25 MB; upload them to SharePoint and paste the link: ')
                     + ', '.join(grandes))
        if es_bpa and archivos:
            try:
                prev = bpa.leer_f052(archivos[0].getvalue(), archivos[0].name)
                rr = bpa.resumen(prev['items'])
                st.success(tr(f'✔ Formato leído: {rr["criterios"]} criterios, {rr["conforme"]} conformes, '
                              f'{rr["mayor"]} mayores, {rr["menor"]} menores, {rr["critico"]} críticas.',
                              f'✔ Form read: {rr["criterios"]} criteria, {rr["conforme"]} compliant, '
                              f'{rr["mayor"]} major, {rr["menor"]} minor, {rr["critico"]} critical.'))
                if prev.get('fecha_excel') and bpa.lunes(prev['fecha_excel']) != sem:
                    st.warning(tr(f'Ojo: la fecha de evaluación del Excel ({fmt_fecha(prev["fecha_excel"])}) cae en otra semana. '
                                  'Se guardará en la semana que elegiste arriba.',
                                  f'Note: the Excel evaluation date ({fmt_fecha(prev["fecha_excel"])}) is in another week. '
                                  'It will be saved under the week selected above.'))
            except Exception as e:
                st.error(tr('El Excel no tiene el formato F-052 esperado: ', 'The Excel is not in the expected F-052 format: ') + str(e))
                archivos = []
        existentes = next((c for c in fu.semanas(clave)[0] if semana_de_carpeta(c) == sem), None)
        if existentes and existentes.archivos:
            st.caption(tr(f'Esa semana ya tiene {len(existentes.archivos)} archivo(s). '
                          + ('El Excel nuevo reemplazará al anterior.' if es_bpa else 'Los nuevos se agregan a los existentes.'),
                          f'That week already has {len(existentes.archivos)} file(s). '
                          + ('The new Excel will replace the previous one.' if es_bpa else 'New files are added to the existing ones.')))
        validos = [a for a in archivos if a.size <= 25e6]
        if st.button(tr('💾 Guardar en el portal', '💾 Save to portal'), type='primary', key=f'up_btn_{clave}',
                     disabled=not (validos or enlaces.strip())):
            with st.spinner(tr('Guardando…', 'Saving…')):
                try:
                    if es_bpa and existentes:
                        for a in existentes.archivos:
                            if a.tipo == 'excel' and a.origen == 'github' and a.sha:
                                fu.borrar(a.ref, a.sha, f'Reemplaza inspeccion BPA semana {sem}')
                    for a in validos:
                        nombre = f'F-052_BPA_{sem.isoformat()}.xlsx' if es_bpa else a.name
                        fu.subir(clave, sem, nombre, a.getvalue())
                    if enlaces.strip():
                        previo = ''
                        if existentes:
                            txt = next((a for a in existentes.archivos if a.nombre == 'enlaces.txt'), None)
                            if txt:
                                previo = fu.contenido(txt.origen, txt.ref).decode('utf-8', 'ignore').rstrip() + '\n'
                        fu.subir(clave, sem, 'enlaces.txt', (previo + enlaces.strip() + '\n').encode('utf-8'))
                    fu.limpiar_cache()
                    leer.clear()
                    st.session_state[f'sel_{clave}'] = sem
                    st.session_state[f'ok_{clave}'] = etq(sem)
                    st.rerun()
                except Exception as e:
                    st.error(tr('No se pudo guardar: ', 'Could not save: ') + str(e))
    if st.session_state.get(f'ok_{clave}'):
        st.success(tr('✅ Guardado: ', '✅ Saved: ') + st.session_state.pop(f'ok_{clave}'))


def vista_previa_bpa():
    """Sin guardado configurado: permite ver el informe de un Excel sin guardarlo."""
    with st.expander(tr('📄 Ver un Excel F-052 (sin guardar)', '📄 View an F-052 Excel (not saved)'), expanded=False):
        semanas = lista_semanas([bpa.lunes(hoy) + timedelta(weeks=1)])
        actual = bpa.lunes(hoy)
        sem = st.selectbox(tr('¿A qué semana pertenece?', 'Which week does it belong to?'), semanas,
                           index=semanas.index(actual) if actual in semanas else 0,
                           format_func=lambda s_: etq(s_) + (tr('  (esta semana)', '  (this week)') if s_ == actual else ''),
                           key='prev_sem_bpa')
        arch = st.file_uploader(tr('Excel F-052 diligenciado', 'Completed F-052 Excel'), type=['xlsx', 'xlsm'], key='prev_f_bpa')
        if arch is None:
            st.session_state.pop('bpa_preview', None)
            st.caption(tr('El informe se muestra abajo en la semana elegida. No queda guardado: al cerrar o recargar la página desaparece.',
                          'The report shows below under the chosen week. It is not saved: it disappears when the page is closed or reloaded.'))
            return
        try:
            m = bpa.leer_f052(arch.getvalue(), arch.name)
            m.update(raw=arch.getvalue(), carpeta=tr('vista previa', 'preview'), origen='subida', archivo=arch.name, semana=sem)
            st.session_state['bpa_preview'] = m
            if st.session_state.get('_prev_ultimo') != (arch.name, sem):
                st.session_state['_prev_ultimo'] = (arch.name, sem)
                st.session_state['sel_bpa'] = sem
            rr = bpa.resumen(m['items'])
            st.success(tr(f'✔ Formato leído: {rr["criterios"]} criterios, {rr["conforme"]} conformes, {rr["mayor"]} mayores, '
                          f'{rr["menor"]} menores. El informe de abajo muestra este archivo (sin guardar).',
                          f'✔ Form read: {rr["criterios"]} criteria, {rr["conforme"]} compliant, {rr["mayor"]} major, '
                          f'{rr["menor"]} minor. The report below shows this file (not saved).'))
        except Exception as e:
            st.session_state.pop('bpa_preview', None)
            st.error(tr('El Excel no tiene el formato F-052 esperado: ', 'The Excel is not in the expected F-052 format: ') + str(e))


def leer_enlaces(carpeta):
    txt = next((a for a in carpeta.archivos if a.nombre == 'enlaces.txt'), None)
    if not txt:
        return []
    try:
        lineas = fu.contenido(txt.origen, txt.ref, txt.mime, str(txt.modificado)).decode('utf-8', 'ignore').splitlines()
    except Exception:
        return []
    salida = []
    for l in lineas:
        l = l.strip()
        if not l:
            continue
        t, _, u = l.rpartition('|') if '|' in l else ('', '', l)
        u = u.strip()
        if u.startswith('http'):
            salida.append(((t.strip() or u.split('/')[-1][:60] or 'Link'), u))
    return salida



# ============================================================================ encabezado y sub-botones
st.title(tr('Inspecciones de calidad', 'Quality inspections'))

OPCIONES = {'cajas': ('📦 Inspección cajas', '📦 Box inspection'), 'bpa': ('🏭 Inspección BPA bodega', '🏭 Warehouse GMP inspection')}
if 'insp_tipo' not in st.session_state or st.session_state.insp_tipo is None:
    st.session_state.insp_tipo = st.query_params.get('tipo') if st.query_params.get('tipo') in OPCIONES else 'bpa'
with st.container(key='insp_tipo_box'):
    tipo = st.segmented_control(tr('Tipo de inspección', 'Inspection type'), list(OPCIONES), key='insp_tipo',
                                format_func=lambda k: tr(OPCIONES[k]), label_visibility='collapsed') or 'bpa'
c_btn, c_cap = st.columns([1, 3], vertical_alignment='center')
if c_btn.button(tr('↻ Actualizar', '↻ Refresh'), use_container_width=True):
    fu.limpiar_cache()
    st.rerun()


# ============================================================================ 📦 INSPECCIÓN CAJAS
def vista_cajas():
    carpetas, origen, error = fu.semanas('cajas')
    aviso_origen('cajas', origen, error)
    cargar('cajas')
    por_semana = {}
    for c in carpetas:
        lun = semana_de_carpeta(c)
        if lun and c.archivos:   # las carpetas semanales vacías no cuentan como inspección
            por_semana.setdefault(lun, Carpeta_(c.nombre, lun, c.origen, c.link, []))
            por_semana[lun].archivos += c.archivos
            por_semana[lun].link = por_semana[lun].link or c.link
    total = sum(len([a for a in c.archivos if a.nombre != 'enlaces.txt']) for c in por_semana.values())
    fotos = sum(a.tipo == 'imagen' for c in por_semana.values() for a in c.archivos)
    with st.container(key='insp_kpis'):
        k = st.columns(4, gap='small')
        kpi(k[0], tr('Semanas con inspección', 'Weeks inspected'), len(por_semana))
        kpi(k[1], tr('Archivos', 'Files'), total)
        kpi(k[2], tr('Fotos', 'Photos'), fotos)
        ult = max(por_semana) if por_semana else None
        kpi(k[3], tr('Última inspección', 'Latest inspection'), etq(ult, True) if ult else '—', str(ult.year) if ult else '', GOLD)
    sem = elegir_semana('sel_cajas', list(por_semana),
                        lambda s_: tr(f'{len(por_semana[s_].archivos)} archivos', f'{len(por_semana[s_].archivos)} files'))
    c = por_semana.get(sem)
    if c is None:
        st.info(tr('No hay inspección de cajas cargada para esta semana. Usa "➕ Cargar inspección de la semana".',
                   'No box inspection uploaded for this week. Use "➕ Upload this week\'s inspection".'))
        return
    cab1, cab2 = st.columns([3, 1], vertical_alignment='center')
    cab1.markdown(f'### 📦 {etq(sem)}')
    if c.link:
        cab2.link_button(tr('Abrir carpeta', 'Open folder'), c.link, use_container_width=True)
    enlaces = leer_enlaces(c)
    if enlaces:
        st.markdown(tr(f'#### 🔗 Links ({len(enlaces)})', f'#### 🔗 Links ({len(enlaces)})'))
        for t, u in enlaces:
            st.markdown(f'<div class="lk-file">🔗 <a href="{html.escape(u)}" target="_blank">{html.escape(t)}</a></div>', unsafe_allow_html=True)
    c.archivos = [a for a in c.archivos if a.nombre != 'enlaces.txt']

    por_tipo = {}
    for a in c.archivos:
        por_tipo.setdefault(a.tipo, []).append(a)

    imgs = por_tipo.get('imagen', [])
    if imgs:
        st.markdown('''<style>
.lk-gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(175px,1fr));gap:12px;margin:6px 0 16px}
.lk-ph{position:relative;display:block;border-radius:14px;overflow:hidden;aspect-ratio:4/3;background:#13273d;
border:1px solid #2d4a62;box-shadow:0 6px 18px rgba(0,0,0,.28);transition:border-color .25s,transform .25s}
.lk-ph img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .4s ease,filter .4s}
.lk-ph:hover{border-color:#59dfd0;transform:translateY(-2px)}
.lk-ph:hover img{transform:scale(1.08);filter:brightness(1.1)}
.lk-cap{position:absolute;left:0;right:0;bottom:0;padding:26px 10px 8px;display:flex;flex-direction:column;gap:1px;
background:linear-gradient(transparent,rgba(6,16,28,.94))}
.lk-cap b{color:#fff!important;font-size:.76rem;font-weight:700}
.lk-cap span{color:#9fb6c9!important;font-size:.66rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lk-noimg{display:flex;align-items:center;justify-content:center;height:100%;font-size:2rem;opacity:.5}
</style>''', unsafe_allow_html=True)
        # fotos agrupadas por su carpeta (dia / lote) para no cargar todo de una vez
        grupos = {}
        for a in imgs:
            g = a.nombre.rsplit(' / ', 1)[0] if ' / ' in a.nombre else tr('General', 'General')
            grupos.setdefault(g, []).append(a)
        st.markdown(tr(f'#### 🖼️ Fotos ({len(imgs)})', f'#### 🖼️ Photos ({len(imgs)})'))
        opciones = ['__todas__'] + list(grupos)
        sel_g = st.selectbox(tr('Carpeta', 'Folder'), opciones, key=f'cajas_grupo_{sem}',
                             format_func=lambda k: tr(f'📂 Todas las carpetas ({len(imgs)} fotos)', f'📂 All folders ({len(imgs)} photos)')
                             if k == '__todas__' else f'📁 {k}  ·  {len(grupos[k])}')
        lista = imgs if sel_g == '__todas__' else grupos[sel_g]
        clave_n = f'cajas_n_{sem}_{sel_g}'
        n_ver = st.session_state.get(clave_n, 24)
        mostrar = lista[:n_ver]
        minis = fu.miniaturas(tuple((a.ref, a.miniatura) for a in mostrar if a.origen == 'drive' and a.miniatura))
        tarjetas = []
        for a in mostrar:
            datos = minis.get(a.ref, b'')
            if not datos and a.origen != 'drive':
                try:
                    datos = fu.contenido(a.origen, a.ref, a.mime, a.sha or str(a.modificado))
                except Exception:
                    datos = b''
            partes = a.nombre.split(' / ')
            titulo, ruta = partes[-1], ' / '.join(partes[:-1])
            img = (f'<img src="data:image/jpeg;base64,{base64.b64encode(datos).decode()}" loading="lazy">' if datos
                   else '<div class="lk-noimg">🖼️</div>')
            tarjetas.append(f'<a class="lk-ph" href="{html.escape(a.link or "#")}" target="_blank" title="{html.escape(a.nombre)}">{img}'
                            f'<div class="lk-cap"><b>{html.escape(titulo)}</b><span>{html.escape(ruta)}</span></div></a>')
        st.markdown(f'<div class="lk-gal">{"".join(tarjetas)}</div>', unsafe_allow_html=True)
        st.caption(tr(f'Mostrando {len(mostrar)} de {len(lista)} · haz clic en una foto para abrirla en tamaño original.',
                      f'Showing {len(mostrar)} of {len(lista)} · click a photo to open it at full size.'))
        if len(lista) > n_ver:
            if st.button(tr(f'Ver más fotos ({len(lista) - n_ver} restantes)', f'Show more photos ({len(lista) - n_ver} left)'),
                         key=f'cajas_mas_{sem}_{sel_g}'):
                st.session_state[clave_n] = n_ver + 24
                st.rerun()
    vids = por_tipo.get('video', [])
    if vids:
        st.markdown(tr(f'#### 🎬 Videos ({len(vids)})', f'#### 🎬 Videos ({len(vids)})'))
        for a in vids:
            if a.origen != 'drive' and a.tamano < 25e6:   # los videos de Drive se abren con su link (no se descargan al cargar la página)
                try:
                    st.video(fu.contenido(a.origen, a.ref, a.mime, a.sha or str(a.modificado)))
                except Exception:
                    pass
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
            if a.tipo != 'carpeta' and a.origen != 'drive' and (a.origen == 'repo' or a.tamano < 25e6):   # Drive: se abre con su link
                try:
                    f2.download_button('⬇', fu.contenido(a.origen, a.ref, a.mime, a.sha or str(a.modificado)), file_name=a.nombre,
                                       key=f'dl_{a.ref}', use_container_width=True)
                except Exception:
                    pass

    with st.expander(tr('Historial de todas las semanas', 'All weeks history')):
        tabla = pd.DataFrame([{tr('Semana', 'Week'): etq(l), tr('Fotos', 'Photos'): sum(a.tipo == 'imagen' for a in cc.archivos),
                               tr('Videos', 'Videos'): sum(a.tipo == 'video' for a in cc.archivos),
                               tr('Documentos', 'Documents'): sum(a.tipo not in ('imagen', 'video') and a.nombre != 'enlaces.txt' for a in cc.archivos)}
                              for l, cc in sorted(por_semana.items(), reverse=True)])
        st.dataframe(tabla, hide_index=True, use_container_width=True)


# ============================================================================ 🏭 INSPECCIÓN BPA BODEGA
C_VERDE, C_NARANJA, C_AMARILLO, C_ROJO, C_AZUL, C_GRIS = '#2fbf71', '#f39237', '#f2cc4b', '#ef4f5a', '#5aa2f0', '#9aa6b2'
C_CLS = {'Critico': C_ROJO, 'Mayor': C_NARANJA, 'Menor': C_AMARILLO}
CLS_EN = {'Critico': 'Critical', 'Mayor': 'Major', 'Menor': 'Minor'}
EST_EN = {'Vencido': 'Overdue', 'Abierto': 'Open', 'Cerrado': 'Closed'}
C_EST = {'Vencido': C_ROJO, 'Abierto': C_AZUL, 'Cerrado': C_VERDE}
DESC_FRENTE = {
    'puerta': ('Infraestructura, mantenimiento y prevención de plagas.', 'Infrastructure, maintenance and pest prevention.'),
    'agua': ('Reparación definitiva y protección del producto.', 'Permanent repair and product protection.'),
    'segregacion': ('Separación de producto de terceros y trazabilidad.', 'Separation of third-party product and traceability.'),
    'almacen': ('Ubicaciones autorizadas, estibas y pasillos.', 'Authorised locations, pallets and aisles.'),
    'limpieza': ('Pisos, cartones, bolsas y limpieza general.', 'Floors, cardboard, bags and general cleaning.'),
    'mantenimiento': ('Órdenes de trabajo y mantenimiento correctivo.', 'Work orders and corrective maintenance.'),
    'otros': ('Hallazgos sin frente asignado.', 'Findings without an assigned front.'),
}

st.markdown('''<style>
.bp-card{background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.09);border-radius:16px;padding:18px 20px;margin:6px 0 14px}
.bp-eyebrow{font-size:.74rem;letter-spacing:.06em;color:#9fb0c0!important;text-transform:uppercase}
.bp-h1{font-size:1.45rem;font-weight:800;color:#fff!important;margin:2px 0 2px}
.bp-sub{font-size:.85rem;color:#9fb0c0!important}
.bp-grid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px;margin-top:14px}
.bp-grid3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:6px 0 4px}
.bp-mini{font-size:.95rem;font-weight:800;color:#fff!important;margin:2px 0 8px}
.st-key-bp_dona_box,.st-key-bp_prog_box{background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.09);border-radius:16px;
 padding:16px 18px!important;height:100%}
.bp-scroll{max-height:385px;overflow-y:auto;padding-right:6px}
.bp-nc-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;align-items:start}
.bp-nc-grid details.bp-nc{margin:0}
.bp-fr-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;align-items:stretch}
.bp-frc{background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.09);border-radius:14px;padding:14px 16px}
.bp-frc .t{font-weight:700;color:#fff!important}.bp-frc .s{font-size:.8rem;color:#b9c6d2!important}
.bp-frc ul{margin:10px 0 6px 18px;padding:0;font-size:.84rem;color:#d4dde6!important}.bp-frc li{margin:3px 0;color:#d4dde6!important}
.bp-frc .c{font-size:.75rem;font-weight:700}
.st-key-insp_tipo_box + div [data-baseweb="tab-list"]{gap:6px}
.bp-tile{background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.07);border-radius:12px;padding:12px 14px}
.bp-tile .l{font-size:.82rem;color:#b9c6d2!important}.bp-tile .v{font-size:1.75rem;font-weight:800;line-height:1.25}
.bp-tile .s{font-size:.75rem;color:#9fb0c0!important}
.bp-sec{font-size:1.15rem;font-weight:800;color:#fff!important;margin:26px 0 4px}
.bp-txt{font-size:.92rem;color:#d4dde6!important;line-height:1.6}.bp-txt b{color:#fff!important}
.bp-leg{display:flex;justify-content:space-between;align-items:center;padding:7px 0;font-size:.92rem;color:#e6edf3!important}
.bp-leg b{color:#fff!important}.bp-dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:9px}
.bp-prog{padding:9px 0}.bp-prog .t{display:flex;justify-content:space-between;font-weight:700;color:#fff!important;font-size:.93rem}
.bp-track{background:rgba(255,255,255,.08);border-radius:999px;height:9px;margin:7px 0 5px;overflow:hidden}
.bp-fill{height:9px;border-radius:999px}.bp-prog .m{font-size:.8rem;color:#9fb0c0!important}
details.bp-nc{background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.08);border-radius:12px;margin:0 0 10px;padding:0}
details.bp-nc summary{list-style:none;cursor:pointer;padding:12px 16px 12px 14px;display:flex;gap:12px;align-items:stretch}
details.bp-nc summary::-webkit-details-marker{display:none}
.bp-bar{width:4px;border-radius:4px;flex:none}.bp-nc .k{font-size:.78rem;color:#9fb0c0!important}
.bp-nc .tt{font-size:1rem;font-weight:700;color:#fff!important;margin:2px 0}.bp-nc .mm{font-size:.8rem;color:#9fb0c0!important}
.bp-chev{margin-left:auto;color:#9fb0c0!important;transition:transform .2s}details[open].bp-nc .bp-chev{transform:rotate(180deg)}
.bp-body{padding:2px 18px 14px 30px;font-size:.86rem;color:#d4dde6!important;line-height:1.65}.bp-body b{color:#fff!important}
.bp-pill{display:inline-block;border-radius:999px;padding:1px 9px;font-size:.7rem;font-weight:800;margin-left:6px}
.bp-row{display:flex;align-items:center;gap:12px;margin:9px 0}.bp-row .d{width:62px;font-weight:700;color:#fff!important;font-size:.88rem}
.bp-row .bars{flex:1;display:flex;gap:6px}.bp-seg{height:24px;border-radius:6px;display:flex;align-items:center;justify-content:center;
 font-size:.75rem;font-weight:800;color:#1a1a1a!important}.bp-row .n{width:24px;text-align:right;color:#fff!important;font-weight:700}
.bp-fr{display:flex;gap:14px;padding:14px 0;border-bottom:1px solid rgba(255,255,255,.07)}.bp-fr:last-child{border-bottom:none}
.bp-num{flex:none;width:36px;height:36px;border-radius:9px;background:rgba(255,255,255,.06);display:flex;align-items:center;
 justify-content:center;font-weight:800;font-size:1.05rem}
.bp-fr .t{font-weight:700;color:#fff!important}.bp-fr .s{font-size:.84rem;color:#b9c6d2!important}.bp-fr .c{font-size:.75rem;margin-top:2px}
@media(max-width:900px){.bp-grid{grid-template-columns:repeat(3,minmax(0,1fr))}.bp-nc-grid,.bp-fr-grid{grid-template-columns:1fr}}
@media(max-width:560px){.bp-grid3{grid-template-columns:1fr}}
</style>''', unsafe_allow_html=True)


def esc(t):
    return html.escape(str(t or ''))


def fecha_corta(d):
    if not d:
        return '—'
    meses = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
    return f'{d.day} {meses[d.month - 1]}.' if idioma() == 'es' else d.strftime('%d %b')


_ARRANQUES = re.compile(r'^(se\s+(observa|observan|evidencia|evidencian|encontr\w*|identific\w*|detect\w*|aprecia\w*|verific\w*)|'
                       r'hay|existe[n]?|persiste[n]?|presencia de|el área presenta|la bodega presenta)\s+', re.I)
_CORTES = re.compile(r'(,\s*(dejando|lo que|lo cual|incluyendo|debido|generando|sin que|ya que)\b|\s+(debido a|lo cual|ya que|porque|'
                     r'donde no|lo que)\b|[.;:](\s|$))', re.I)


def titulo_corto(obs, criterio, titulo=''):
    """Titulo breve de un hallazgo: columna 'Hallazgo' del Excel si existe; si no, la idea principal de la observacion."""
    if titulo:
        return titulo[:1].upper() + titulo[1:]
    t = re.sub(r'\s+', ' ', (obs or criterio or '')).strip()
    t = _ARRANQUES.sub('', t)
    t = _CORTES.split(t, maxsplit=1)[0].strip(' ,')
    if len(t) > 68:
        t = t[:68].rsplit(' ', 1)[0].rstrip(',') + '…'
    return t[:1].upper() + t[1:]


def color_prog(v):
    if v is None or pd.isna(v):
        return C_GRIS
    return C_VERDE if v >= 99.5 else (C_AMARILLO if v >= 90 else (C_NARANJA if v >= 70 else C_ROJO))


def tile(etiqueta, valor, color, sub=''):
    return (f'<div class="bp-tile"><div class="l">{etiqueta}</div><div class="v" style="color:{color}!important">{valor}</div>'
            + (f'<div class="s">{sub}</div>' if sub else '') + '</div>')


def seccion(n, es, en):
    st.markdown(f'<div class="bp-sec">{n}. {tr(es, en)}</div>', unsafe_allow_html=True)


@st.cache_data(ttl=3600, show_spinner=False, max_entries=60)
def leer(origen, ref, mime, modificado, nombre, carpeta, fecha_carpeta):
    raw = fu.contenido(origen, ref, mime, modificado)
    m = bpa.leer_f052(raw, nombre + ' ' + carpeta, fecha_carpeta)
    m.update(raw=raw, carpeta=carpeta, origen=origen, archivo=nombre)
    return m


def _excel_de(carpeta):
    xls = [a for a in carpeta.archivos if a.tipo == 'excel' and not a.nombre.lower().endswith('.csv')]
    prefer = [a for a in xls if any(k in a.nombre.lower() for k in ('052', 'bpa', 'inspecc', 'autoinspecc'))]
    return (prefer or xls or [None])[0]


# Nombres de los programas del F-052 en ingles (el texto libre de hallazgos queda como se escribio en el Excel)
_PROG_EN = (('construccion', 'Building infrastructure'), ('diseno de areas', 'Work area design'),
            ('servicios', 'Utilities (air, water, power, transport, security)'), ('residuos', 'Waste (solid, liquid and hazardous)'),
            ('equipos', 'Equipment and utensils'), ('manejo de materiales', 'Materials handling'),
            ('gestion de servicios', 'Service management'),
            ('medidas para la prevencion', 'Cross-contamination prevention (microbiological, physical, chemical)'),
            ('limpieza', 'Cleaning and sanitation'), ('control de plagas', 'Pest control'),
            ('higiene', 'Personal hygiene and staff facilities'), ('trazabilidad', 'Traceability and product recall'),
            ('almacenamiento', 'Storage'), ('food defense', 'Food defense'), ('organico', 'Organic'))


def prog_en(nombre):
    import unicodedata
    n = unicodedata.normalize('NFKD', str(nombre)).encode('ascii', 'ignore').decode().lower().strip()
    return next((en for k, en in _PROG_EN if n.startswith(k)), nombre)


def traducir_programas(df):
    if idioma() == 'en' and df is not None and not df.empty and 'programa' in df.columns:
        df = df.copy()
        df['programa'] = df['programa'].map(prog_en)
    return df


def vista_bpa():
    carpetas, origen, error = fu.semanas('bpa')
    aviso_origen('bpa', origen, error)
    cargar('bpa')
    por_semana, fallidos = {}, []
    for c in carpetas:
        a = _excel_de(c)
        if a is None:
            continue
        try:
            m_ = leer(a.origen, a.ref, a.mime, a.sha or str(a.modificado), a.nombre, c.nombre, c.fecha)
        except Exception as e:
            fallidos.append(f'{c.nombre}/{a.nombre}: {e}')
            continue
        lun = bpa.lunes(bpa.semana_desde_texto(c.nombre)) or m_.get('semana') or bpa.lunes(m_['fecha'])
        m_ = dict(m_, semana=lun)
        if lun not in por_semana:
            por_semana[lun] = m_
    prev = st.session_state.get('bpa_preview')
    if prev is not None and not fu.github_configurado():
        por_semana[prev['semana']] = prev
    for f in fallidos:
        st.warning(tr('No se pudo leer ', 'Could not read ') + f)
    inspecciones = sorted(por_semana.values(), key=lambda x: x['semana'], reverse=True)

    def resumen_corto(s_):
        rr = bpa.resumen(por_semana[s_]['items'])
        extra = tr(' · vista previa sin guardar', ' · unsaved preview') if por_semana[s_].get('origen') == 'subida' else ''
        return f'{fmt_pct(rr["conformidad_simple"])} · {rr["mayor"] + rr["menor"] + rr["critico"]} NC{extra}'
    c_sel, c_dl = st.columns([3, 1], vertical_alignment='bottom')
    with c_sel:
        sem = elegir_semana('sel_bpa', list(por_semana), resumen_corto)
    m = por_semana.get(sem)
    if m is None:
        st.info(tr('No hay inspección BPA cargada para esta semana. Usa "➕ Cargar inspección de la semana" para subir el Excel F-052.',
                   'No GMP inspection uploaded for this week. Use "➕ Upload this week\'s inspection" to add the F-052 Excel.'))
        return
    c_dl.download_button(tr('⬇ Descargar Excel', '⬇ Download Excel'), m['raw'], file_name=m.get('archivo') or 'F052.xlsx',
                         mime=fu.XLSX, use_container_width=True, key='bpa_dl')
    items = traducir_programas(m['items'].copy())
    anteriores = [x for x in inspecciones if x['semana'] <= m['semana']]
    tendencia, ultimo, cerrados = bpa.historial(anteriores)
    ultimo = traducir_programas(ultimo)
    rec = dict(zip(ultimo.fila, ultimo.semanas_con_nc)) if not ultimo.empty else {}
    r = bpa.resumen(items)
    aplicables = r['criterios'] - r['no_aplica']
    pct = lambda n: n / aplicables * 100 if aplicables else 0

    nc = items[items.es_nc].copy()
    nc['estado_calc'] = [bpa.estado_hallazgo(f, hoy) for _, f in nc.iterrows()]
    nc = nc.sort_values(['fecha_compromiso', 'fila'], na_position='last').reset_index(drop=True)
    nc['codigo'] = [f'NC-{i + 1:02d}' for i in range(len(nc))]
    nc['titulo'] = [titulo_corto(o, c, t) for o, c, t in zip(nc.observacion, nc.criterio, nc.get('titulo', [''] * len(nc)))]
    _TXT = ['titulo', 'criterio', 'observacion', 'causa', 'accion', 'responsable', 'entregable']
    if idioma() == 'en':   # el texto del Excel viene en español: se traduce para la vista en inglés
        with st.spinner('Translating the inspection into English…'):
            nc = traducir_df(nc, _TXT)
            ultimo = traducir_df(ultimo[ultimo.semanas_con_nc > 1], ['titulo', 'criterio', 'observacion']) \
                if not ultimo.empty and 'semanas_con_nc' in ultimo.columns else ultimo
            if cerrados:
                _tc = traducir(list(cerrados))
                cerrados = [_tc.get(c, c) for c in cerrados]
        if not nc.empty and not _trad.disponible():
            st.caption('⚠️ Automatic translation is not available right now; findings are shown as written in the Excel. '
                       + ' · '.join(f'{k}: {v}' for k, v in _trad.ULTIMO_ERROR.items()))

    # ======================================================= TABLERO (siempre visible)
    tiles = ''.join([
        tile(tr('Criterios totales', 'Total criteria'), r['criterios'], C_AZUL),
        tile(tr('Programas', 'Programmes'), r['programas'], C_AZUL),
        tile(tr('Conformes', 'Compliant'), r['conforme'], C_VERDE),
        tile(tr('NC mayores', 'Major NC'), r['mayor'], C_NARANJA),
        tile(tr('NC menores', 'Minor NC'), r['menor'], C_AMARILLO),
        tile(tr('NC críticas', 'Critical NC'), r['critico'], C_ROJO)])
    st.markdown(f'''<div class="bp-card"><div class="bp-eyebrow">CASA LUKER UK · DİNÇER LOGISTICS · LUK-AC-FOR-052</div>
<div class="bp-h1">{tr("Resumen de cumplimiento de calidad", "Quality Compliance Overview")}</div>
<div class="bp-sub"><b style="color:#fff">{etq(m["semana"])}</b>{(" · " + tr("evaluada el ", "assessed on ") + fmt_fecha(m["fecha_excel"])) if m.get("fecha_excel") else ""} · {tr("Evaluador", "Assessor")}: {esc(m.get("evaluador") or "—")}
 · {esc(m.get("archivo") or "")}</div><div class="bp-grid">{tiles}</div></div>''', unsafe_allow_html=True)

    prog = bpa.cumplimiento_programas(items)
    col_a, col_b = st.columns([1, 1.5], gap='medium')
    with col_a:
        with st.container(key='bp_dona_box'):
            st.markdown(f'<div class="bp-mini">{tr("Conformidad de la inspección", "Inspection conformity")}</div>', unsafe_allow_html=True)
            valores = [r['conforme'], r['mayor'], r['menor'], r['critico']]
            fig = go.Figure(go.Pie(values=valores, labels=[tr('Conformes', 'Compliant'), tr('Mayores', 'Major'), tr('Menores', 'Minor'), tr('Críticas', 'Critical')],
                                   hole=.74, sort=False, direction='clockwise', rotation=0, textinfo='none',
                                   marker=dict(colors=[C_VERDE, C_NARANJA, C_AMARILLO, C_ROJO], line=dict(width=0)),
                                   hovertemplate='%{label}: %{value}<extra></extra>'))
            fig.update_layout(height=220, showlegend=False, margin=dict(l=0, r=0, t=4, b=4), paper_bgcolor='rgba(0,0,0,0)',
                              annotations=[dict(text=f'<b>{fmt_pct(r["conformidad_simple"])}</b>', x=.5, y=.56, showarrow=False,
                                                font=dict(size=30, color='#e8edf2')),
                                           dict(text=tr('Conformidad', 'Conformity'), x=.5, y=.38, showarrow=False,
                                                font=dict(size=13, color='#b9c6d2'))])
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False}, key='bpa_dona')
            filas = [(tr('Conformes', 'Compliant'), C_VERDE, r['conforme']), (tr('Mayores', 'Major'), C_NARANJA, r['mayor']),
                     (tr('Menores', 'Minor'), C_AMARILLO, r['menor']), (tr('Críticas', 'Critical'), C_ROJO, r['critico'])]
            leg = ''.join(f'<div class="bp-leg"><span><span class="bp-dot" style="background:{c}"></span>{n}</span>'
                          f'<b>{v} · {fmt_pct(pct(v))}</b></div>' for n, c, v in filas)
            leg += (f'<div class="bp-leg"><span><span class="bp-dot" style="background:{C_GRIS}"></span>{tr("No aplica", "Not applicable")}</span>'
                    f'<b>{r["no_aplica"]}</b></div>')
            leg += (f'<div class="bp-leg" style="border-top:1px solid rgba(255,255,255,.09);margin-top:6px;padding-top:11px">'
                    f'<span><span class="bp-dot" style="background:{AQUA}"></span>{tr("Cumplimiento ponderado", "Weighted compliance")}</span>'
                    f'<b style="color:{AQUA}!important">{fmt_pct(r["cumplimiento_promedio"])}</b></div>')
            st.markdown(leg, unsafe_allow_html=True)
    with col_b:
        with st.container(key='bp_prog_box'):
            n_h, n_c = int((prog.nc > 0).sum()), int((prog.nc == 0).sum())
            h1, h2 = st.columns([1, 1.4], vertical_alignment='center')
            h1.markdown(f'<div class="bp-mini">{tr("Cumplimiento por programa", "Compliance by programme")}</div>', unsafe_allow_html=True)
            with h2:
                filtro = st.segmented_control(tr('Ver', 'Show'), ['hallazgos', 'todos', 'conformes'], key='bpa_filtro_prog', label_visibility='collapsed',
                                              format_func=lambda k: {'todos': tr(f'Todos ({len(prog)})', f'All ({len(prog)})'),
                                                                     'hallazgos': tr(f'Con hallazgos ({n_h})', f'With findings ({n_h})'),
                                                                     'conformes': tr(f'Conformes ({n_c})', f'Compliant ({n_c})')}[k]) or 'hallazgos'
            p = prog if filtro == 'todos' else (prog[prog.nc > 0] if filtro == 'hallazgos' else prog[prog.nc == 0])
            p = p.sort_values(['cumplimiento', 'programa'])
            barras = ''
            for _, f in p.iterrows():
                v = f.cumplimiento if pd.notna(f.cumplimiento) else 0
                col = color_prog(f.cumplimiento)
                nc_txt = tr(f'{int(f.nc)} NC', f'{int(f.nc)} NC') if f.nc else tr('sin hallazgos', 'no findings')
                barras += (f'<div class="bp-prog"><div class="t"><span>{esc(f.programa)}</span><span style="color:{col}!important">{fmt_pct(v, 0)}</span></div>'
                           f'<div class="bp-track"><div class="bp-fill" style="width:{max(v, 2):.1f}%;background:{col}"></div></div>'
                           f'<div class="m">{int(f.criterios)} {tr("criterios", "criteria")} · {nc_txt}</div></div>')
            st.markdown(f'<div class="bp-scroll">{barras or tr("Sin programas en este filtro.", "No programmes in this filter.")}</div>', unsafe_allow_html=True)
    st.caption(tr(f'Conformidad simple sobre {aplicables} criterios aplicables, sin "No aplica". El cumplimiento ponderado sigue la regla del formato: '
                  '−20% por crítica, −10% por mayor y −5% por menor en cada programa.',
                  f'Simple conformity over {aplicables} applicable criteria, excluding "Not applicable". Weighted compliance follows the form\'s rule: '
                  '−20% per critical, −10% per major and −5% per minor in each programme.'))

    # ======================================================= MODULOS (pestañas)
    t_nc, t_cr, t_fr, t_ev, t_ex = st.tabs([tr(f'🚩 No conformidades ({len(nc)})', f'🚩 Non-conformities ({len(nc)})'),
                                            tr('📅 Cronograma', '📅 Timeline'), tr('🧩 Frentes', '🧩 Fronts'),
                                            tr('📈 Evolución', '📈 Trend'), tr('📝 Evaluación ejecutiva', '📝 Executive assessment')])

    # ---------------- no conformidades
    with t_nc:
        if nc.empty:
            st.success(tr('Sin no conformidades en esta inspección. 🎉', 'No non-conformities in this inspection. 🎉'))
        else:
            clases = ['todos'] + [c for c in ('Critico', 'Mayor', 'Menor') if (nc.resultado == c).any()]
            g0, g1, g2, g3 = st.columns([1.6, 1.4, 1.2, 0.9], vertical_alignment='center')
            with g0:
                cls = st.segmented_control(tr('Clasificación', 'Classification'), clases, key='bpa_cls', label_visibility='collapsed',
                                           format_func=lambda k: tr(f'Todos ({len(nc)})', f'All ({len(nc)})') if k == 'todos' else
                                           f'{tr({"Critico": "Críticas", "Mayor": "Mayores", "Menor": "Menores"}[k], {"Critico": "Critical", "Mayor": "Major", "Menor": "Minor"}[k])} ({int((nc.resultado == k).sum())})') or 'todos'
            fechas = ['todas'] + [str(d) for d in sorted(nc.fecha_compromiso.dropna().unique())]
            fsel = g1.selectbox(tr('Fecha', 'Date'), fechas, key='bpa_fecha', label_visibility='collapsed',
                                format_func=lambda k: tr('Todas las fechas', 'All dates') if k == 'todas' else
                                tr('Vence ', 'Due ') + fecha_corta(date.fromisoformat(k)))
            esel = g2.selectbox(tr('Estado', 'Status'), ['todos', 'Vencido', 'Abierto', 'Cerrado'], key='bpa_estado', label_visibility='collapsed',
                                format_func=lambda k: tr('Todos los estados', 'All statuses') if k == 'todos' else tr(k, EST_EN[k]))
            abrir = g3.toggle(tr('Desplegar', 'Expand'), key='bpa_abrir')
            vista = nc
            if cls != 'todos':
                vista = vista[vista.resultado == cls]
            if fsel != 'todas':
                vista = vista[vista.fecha_compromiso == date.fromisoformat(fsel)]
            if esel != 'todos':
                vista = vista[vista.estado_calc == esel]
            tarjetas = []
            for _, f in vista.iterrows():
                col = C_CLS[f.resultado]
                n_sem = int(rec.get(f.fila, 1))
                pills = f'<span class="bp-pill" style="background:{C_EST[f.estado_calc]}22;color:{C_EST[f.estado_calc]}!important">{tr(f.estado_calc, EST_EN[f.estado_calc]).upper()}</span>'
                if n_sem > 1:
                    pills += f'<span class="bp-pill" style="background:#b18cff22;color:#c9adff!important">🔁 {n_sem} {tr("SEM.", "WKS")}</span>'
                cuerpo = (f'<b>{tr("Criterio", "Criterion")}:</b> {esc(f.criterio)}<br><b>{tr("Observación", "Observation")}:</b> {esc(f.observacion) or "—"}<br>'
                          f'<b>{tr("Análisis de causa", "Root cause")}:</b> {esc(f.causa) or "—"}<br><b>{tr("Acción correctiva", "Corrective action")}:</b> {esc(f.accion) or "—"}<br>'
                          f'<b>{tr("Responsable", "Owner")}:</b> {esc(f.responsable) or "—"}<br><b>{tr("Entregable", "Deliverable")}:</b> {esc(f.entregable) or "—"}'
                          + (f'<br><b>{tr("Cerrado el", "Closed on")}:</b> {fmt_fecha(f.fecha_cierre)}' if f.fecha_cierre else ''))
                tarjetas.append(f'<details class="bp-nc"{" open" if abrir else ""}><summary><div class="bp-bar" style="background:{col}"></div><div>'
                                f'<div class="k">{f.codigo} · {esc(f.programa)}</div><div class="tt">{esc(f.titulo)}</div>'
                                f'<div class="mm"><b style="color:{col}!important">{tr(f.resultado, CLS_EN[f.resultado])}</b> · {tr("Vence", "Due")} {fecha_corta(f.fecha_compromiso)}'
                                f' · {tr("Fila", "Row")} {f.fila}{pills}</div></div><div class="bp-chev">⌄</div></summary>'
                                f'<div class="bp-body">{cuerpo}</div></details>')
            st.markdown(f'<div class="bp-sub" style="margin:4px 0 10px">{len(vista)} {tr("hallazgos encontrados", "findings found")} · '
                        f'{tr("haz clic en una tarjeta para ver la acción correctiva", "click a card to see the corrective action")}</div>'
                        f'<div class="bp-nc-grid">{"".join(tarjetas)}</div>', unsafe_allow_html=True)
            plan = nc[['codigo', 'programa', 'titulo', 'criterio', 'resultado', 'observacion', 'causa', 'accion', 'responsable', 'entregable',
                       'fecha_compromiso', 'estado_calc', 'fila']].rename(columns={'estado_calc': 'estado'})
            buf = io.BytesIO()
            plan.to_excel(buf, index=False, sheet_name='Plan de accion')
            st.download_button(tr('⬇ Descargar plan de acción (Excel)', '⬇ Download action plan (Excel)'), buf.getvalue(),
                               file_name=f'Plan_accion_{m["fecha"]}.xlsx', mime=fu.XLSX, key='bpa_plan')

    # ---------------- cronograma
    with t_cr:
        if nc.empty:
            st.info(tr('Sin compromisos pendientes.', 'No pending commitments.'))
        else:
            pend = nc[nc.estado_calc != 'Cerrado']
            futuras = pend[pend.fecha_compromiso.notna() & (pend.fecha_compromiso >= hoy)]
            prox = futuras.fecha_compromiso.min() if not futuras.empty else None
            vencidos = int((pend.estado_calc == 'Vencido').sum())
            dias = (prox - hoy).days if prox else None
            en_dias = '' if prox is None else (tr('Hoy', 'Today') if dias == 0 else tr(f'En {dias} día' + ('s' if dias != 1 else ''), f'In {dias} day' + ('s' if dias != 1 else '')))
            fechas_c = sorted(nc.fecha_compromiso.dropna().unique())
            mx = max([int((nc.fecha_compromiso == d).sum()) for d in fechas_c] or [1])
            filas_c = ''
            for d in fechas_c:
                segs, tot = '', 0
                for c in ('Critico', 'Mayor', 'Menor'):
                    n = int(((nc.fecha_compromiso == d) & (nc.resultado == c)).sum())
                    if n:
                        tot += n
                        segs += f'<div class="bp-seg" style="width:{n / mx * 100:.1f}%;background:{C_CLS[c]}">{n}</div>'
                vencida = d < hoy and ((nc.fecha_compromiso == d) & (nc.estado_calc == 'Vencido')).any()
                filas_c += (f'<div class="bp-row"><div class="d" style="{"color:" + C_ROJO + "!important" if vencida else ""}">{fecha_corta(d)}</div>'
                            f'<div class="bars">{segs}</div><div class="n">{tot}</div></div>')
            leyenda = ' '.join(f'<span style="margin:0 8px;font-size:.8rem;color:#b9c6d2!important"><span class="bp-dot" style="background:{C_CLS[c]};width:8px;height:8px"></span>'
                               f'{tr(c, CLS_EN[c])}</span>' for c in ('Critico', 'Mayor', 'Menor') if (nc.resultado == c).any())
            k1, k2, k3 = tile(tr('Próximo vencimiento', 'Next due date'), fecha_corta(prox), '#ffffff', en_dias), \
                tile(tr('Vencidos al', 'Overdue as of') + ' ' + fecha_corta(hoy), vencidos, C_ROJO if vencidos else C_VERDE), \
                tile(tr('Abiertos', 'Open'), len(pend), C_AZUL, tr(f'de {len(nc)} hallazgos', f'of {len(nc)} findings'))
            st.markdown(f'<div class="bp-grid3">{k1}{k2}{k3}</div><div class="bp-card">{filas_c}'
                        f'<div style="text-align:center;margin-top:8px">{leyenda}</div></div>', unsafe_allow_html=True)

    # ---------------- frentes operativos
    with t_fr:
        if nc.empty:
            st.info(tr('Sin hallazgos para agrupar.', 'No findings to group.'))
        else:
            grupos = nc.groupby('frente', sort=False)
            orden = sorted(grupos.groups, key=lambda k: -len(grupos.groups[k]))
            st.markdown('<div class="bp-txt" style="margin-bottom:10px">' + tr(
                f'Las <b>{len(nc)} no conformidades</b> se agrupan en <b>{len(orden)} frentes operativos</b>, para no duplicar esfuerzos ni solicitudes a Dincer.',
                f'The <b>{len(nc)} non-conformities</b> group into <b>{len(orden)} operational fronts</b>, to avoid duplicating efforts and requests to Dincer.')
                + '</div>', unsafe_allow_html=True)
            nombres_f = {k: n for k, n, _ in bpa.FRENTES}
            bloques = ''
            for clave in orden:
                g = grupos.get_group(clave)
                peor = 'Critico' if (g.resultado == 'Critico').any() else ('Mayor' if (g.resultado == 'Mayor').any() else 'Menor')
                col = C_CLS[peor]
                n = len(g)
                lista = ''.join(f'<li>{esc(t)}</li>' for t in g.titulo)
                bloques += (f'<div class="bp-frc" style="border-top:3px solid {col}"><div style="display:flex;gap:12px;align-items:center">'
                            f'<div class="bp-num" style="color:{col}!important">{n}</div><div><div class="t">{tr(nombres_f.get(clave, ("Otros", "Other")))}</div>'
                            f'<div class="s">{tr(DESC_FRENTE.get(clave, DESC_FRENTE["otros"]))}</div></div></div>'
                            f'<ul>{lista}</ul><div class="c" style="color:{col}!important">{", ".join(g.codigo)}</div></div>')
            st.markdown(f'<div class="bp-fr-grid">{bloques}</div>', unsafe_allow_html=True)

    # ---------------- evolucion
    with t_ev:
        if len(tendencia) < 2:
            st.info(tr('La evolución, los hallazgos recurrentes y los cerrados aparecen desde la segunda semana con Excel cargado.',
                       'The trend, recurring and closed findings appear from the second week with an Excel file.'))
        else:
            fig = go.Figure()
            fig.add_trace(go.Bar(x=[etq(x_, True) for x_ in tendencia.semana], y=tendencia.mayor + tendencia.critico, name=tr('NC mayores/críticas', 'Major/critical NC'),
                                 marker_color=C_NARANJA, yaxis='y2', opacity=.85))
            fig.add_trace(go.Bar(x=[etq(x_, True) for x_ in tendencia.semana], y=tendencia.menor, name=tr('NC menores', 'Minor NC'), marker_color=C_AMARILLO, yaxis='y2', opacity=.85))
            fig.add_trace(go.Scatter(x=[etq(x_, True) for x_ in tendencia.semana], y=tendencia.conformidad, name=tr('Conformidad %', 'Conformity %'),
                                     mode='lines+markers', line=dict(color=C_VERDE, width=3), marker=dict(size=8)))
            fig.add_trace(go.Scatter(x=[etq(x_, True) for x_ in tendencia.semana], y=tendencia.cumplimiento, name=tr('Cumplimiento ponderado %', 'Weighted compliance %'),
                                     mode='lines+markers', line=dict(color=AQUA, width=2, dash='dot')))
            fig.update_layout(barmode='stack', height=320, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                              font=dict(color='#e6edf3', size=12), margin=dict(l=8, r=8, t=10, b=10), legend=dict(orientation='h', y=-0.2),
                              yaxis=dict(title='%', gridcolor='rgba(255,255,255,.08)'), yaxis2=dict(overlaying='y', side='right', showgrid=False, title='NC'))
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False}, key='bpa_trend')
            recurrentes = ultimo[ultimo.semanas_con_nc > 1].sort_values('semanas_con_nc', ascending=False)
            rec_html = ''.join(f'<div class="bp-fr"><div class="bp-num" style="color:#c9adff!important">{int(f.semanas_con_nc)}</div><div>'
                               f'<div class="t">{esc(titulo_corto(f.observacion, f.criterio, f.get("titulo", "")))}</div><div class="s">{esc(f.programa)} · '
                               f'{tr("semanas seguidas", "weeks running")}</div></div></div>' for _, f in recurrentes.iterrows())
            cer_html = ''.join(f'<div class="bp-fr"><div class="bp-num" style="color:{C_VERDE}!important">✓</div><div>'
                               f'<div class="t">{esc(titulo_corto("", c))}</div></div></div>' for c in cerrados)
            e1, e2 = st.columns(2, gap='medium')
            e1.markdown(f'<div class="bp-card"><div class="bp-mini">🔁 {tr("Hallazgos recurrentes", "Recurring findings")} ({len(recurrentes)})</div>'
                        f'{rec_html or "<div class=bp-sub>" + tr("Ninguno: todos son nuevos.", "None: all are new.") + "</div>"}</div>', unsafe_allow_html=True)
            e2.markdown(f'<div class="bp-card"><div class="bp-mini">✅ {tr("Cerrados desde la inspección anterior", "Closed since previous inspection")} ({len(cerrados)})</div>'
                        f'{cer_html or "<div class=bp-sub>" + tr("Ninguno todavía.", "None yet.") + "</div>"}</div>', unsafe_allow_html=True)

    # ---------------- evaluacion ejecutiva
    with t_ex:
        vencidos = int((nc.estado_calc == 'Vencido').sum()) if not nc.empty else 0
        recur = int((ultimo.semanas_con_nc > 1).sum()) if not ultimo.empty else 0
        peores = [esc(x).lower() for x in prog[prog.nc > 0].sort_values('cumplimiento').programa.head(3)]
        peores_txt = (', '.join(peores[:-1]) + tr(' y ', ' and ') + peores[-1]) if len(peores) > 1 else (peores[0] if peores else '—')
        delta = ''
        if len(tendencia) > 1:
            d = tendencia.conformidad.iloc[-1] - tendencia.conformidad.iloc[-2]
            delta = (tr(' Frente a la inspección anterior la conformidad se mantuvo igual.', ' Conformity was unchanged from the previous inspection.')
                     if abs(d) < 0.05 else
                     tr(f' Frente a la inspección anterior la conformidad {"mejoró" if d > 0 else "bajó"} {fmt_pct(abs(d))}.',
                        f' Compared with the previous inspection, conformity {"improved" if d > 0 else "fell"} {fmt_pct(abs(d))}.'))
        favorable = r['conformidad_simple'] >= 85
        p1 = tr(f'El resultado general es {"favorable" if favorable else "preocupante"} en cantidad de criterios conformes '
                f'({fmt_pct(r["conformidad_simple"])}; ponderado {fmt_pct(r["cumplimiento_promedio"])}). '
                f'{"Sin embargo, l" if favorable else "L"}os problemas de {peores_txt} siguen siendo relevantes.{delta}',
                f'The overall result is {"favourable" if favorable else "concerning"} in terms of compliant criteria '
                f'({fmt_pct(r["conformidad_simple"])}; weighted {fmt_pct(r["cumplimiento_promedio"])}). '
                f'{"However, i" if favorable else "I"}ssues in {peores_txt} remain relevant.{delta}')
        p2 = tr('<b>El objetivo no debería ser únicamente mejorar el porcentaje de cumplimiento, sino conseguir el cierre efectivo '
                'de las no conformidades recurrentes.</b>',
                '<b>The goal should not only be to raise the compliance percentage, but to effectively close recurring non-conformities.</b>')
        cerr = int((nc.estado_calc == 'Cerrado').sum()) if not nc.empty else 0
        p3 = tr(f'Hay <b>{len(nc)}</b> no conformidades: <b>{cerr}</b> con cierre documentado, <b>{vencidos}</b> vencidas y '
                f'<b>{recur}</b> que se repiten de semanas anteriores.'
                + ('' if cerr else ' Como el Excel no tiene columna de estado o fecha de cierre, todas aparecen pendientes de verificar.'),
                f'There are <b>{len(nc)}</b> non-conformities: <b>{cerr}</b> with documented closure, <b>{vencidos}</b> overdue and '
                f'<b>{recur}</b> recurring from previous weeks.'
                + ('' if cerr else ' As the Excel has no status or closing-date column, all appear as pending verification.'))
        st.markdown(f'<div class="bp-card bp-txt"><p>{p1}</p><p>{p2}</p><p style="margin:0">{p3}</p></div>', unsafe_allow_html=True)


if tipo == 'cajas':
    vista_cajas()
else:
    vista_bpa()
