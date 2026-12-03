"""Calidad / Temperatura - seguimiento del chiller frente al objetivo 18-20 C y clima de Londres."""
import io

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

from core.datos import info_minuto_a_minuto, leer_minuto_a_minuto, leer_temperatura
from core.i18n import tr
from core.theme import NAVY, PANEL, AQUA, GOLD, SKY, MUTED  # noqa: F401

VISTAS = {'Overview': ('Resumen', 'Overview'),
          'Temperature trends': ('Tendencias', 'Temperature trends'),
          'London weather': ('Clima Londres', 'London weather'),
          'Data & methodology': ('Datos y metodología', 'Data & methodology')}
page=st.radio(tr('Vista', 'View'),list(VISTAS),format_func=lambda k: tr(VISTAS[k]),horizontal=True,label_visibility='collapsed',index=1,key='temperatura_vista')

# Nombres de las series del grafico (se usan tambien para filtrar en la vista movil)
N_CHILLER = tr('Temperatura diaria del chiller', 'Chiller daily temperature')
N_EST = tr('Días faltantes estimados (*)', 'Estimated missing days (*)')
N_UPL = tr('Datos de sensor cargados', 'Uploaded sensor data')
N_OUT = tr('Temperatura exterior Londres', 'London outdoor temperature')
N_FEEL = tr('Sensación térmica Londres', 'London feels-like temperature')
N_LONDON = (N_OUT, N_FEEL)

@st.cache_data(ttl=600, show_spinner=False)
def read_reconstruction():
    data, _origen, _aviso = leer_temperatura()   # Drive (carpeta Temperatura) o, como respaldo, el CSV del repositorio
    if data is None:
        st.error(tr('No se encontró el CSV de temperatura en la carpeta de Drive ni en el repositorio.', 'Temperature CSV not found in the Drive folder or the repository.'))
        st.stop()
    data = data.copy()
    required = {'date', 'temperature_c', 'series', 'source_quality'}
    if not required.issubset(data.columns):
        raise ValueError(f'Missing CSV columns: {required - set(data.columns)}')
    data['temperature_c'] = pd.to_numeric(data['temperature_c'], errors='coerce')
    return data.dropna(subset=['date', 'temperature_c']).sort_values('date')

@st.cache_data(ttl=21600,show_spinner=False)
def weather_data(lat,lon,first,last):
 url='https://archive-api.open-meteo.com/v1/archive'
 params={'latitude':lat,'longitude':lon,'start_date':str(first),'end_date':str(last),'hourly':'temperature_2m,apparent_temperature','timezone':'Europe/London'}
 r=requests.get(url,params=params,timeout=25);r.raise_for_status();j=r.json()
 h=j.get('hourly',{})
 if not h.get('time'):raise ValueError('No hourly weather records returned')
 d=pd.DataFrame({'timestamp':pd.to_datetime(h['time']),'outside_c':h['temperature_2m'],'feels_like_c':h['apparent_temperature']})
 d['date']=d['timestamp'].dt.normalize()
 return d.groupby('date',as_index=False)[['outside_c','feels_like_c']].mean()

base=read_reconstruction()
_, _origen, _aviso = leer_temperatura()
if _aviso:
 st.warning(_aviso)
first_day = base.date.min().date()
last_day = base.date.max().date()
with st.expander(tr('⚙ Filtros', '⚙ Filters'),expanded=False):
 a,b,c=st.columns([2,1,1])
 uploaded=None   # los datos llegan desde la carpeta Temperatura de Drive
 try:
  _id_temp=str(st.secrets.get('drive', {}).get('temperatura_folder_id', '')).strip()
 except Exception:
  _id_temp=''
 if _id_temp:
  a.markdown(tr(f'➕ Para actualizar, sube el CSV a la [carpeta Temperatura en Drive](https://drive.google.com/drive/folders/{_id_temp}).',
                f'➕ To update, upload the CSV to the [Temperature folder in Drive](https://drive.google.com/drive/folders/{_id_temp}).'))
 start=b.date_input(tr('Desde', 'From'),value=first_day,min_value=first_day,max_value=last_day,key='temp_desde')
 end=c.date_input(tr('Hasta', 'To'),value=last_day,min_value=first_day,max_value=last_day,key='temp_hasta')
 st.caption(tr('Clima: centro de Londres · Las condiciones exteriores se muestran solo como referencia.', 'Weather: Central London · Outdoor conditions are shown for comparison only.'))
 st.caption(tr(f'🟢 Datos desde Google Drive · {_origen[6:]} · se actualiza cada 10 minutos.', f'🟢 Data from Google Drive · {_origen[6:]} · refreshes every 10 minutes.') if _origen.startswith('drive:') else tr('Datos guardados en el portal (respaldo).', 'Data stored in the portal (backup).'))

source='chart'
if uploaded:
 try:
  d=pd.read_csv(io.BytesIO(uploaded.getvalue())) if uploaded.name.lower().endswith('.csv') else pd.read_excel(io.BytesIO(uploaded.getvalue()))
  cols=list(d.columns);dc=next((x for x in cols if 'date' in str(x).lower() or 'time' in str(x).lower()),cols[0]);tc=next((x for x in cols if 'temp' in str(x).lower() or 'sensor' in str(x).lower() or '°c' in str(x).lower()),cols[1])
  d=d[[dc,tc]].rename(columns={dc:'date',tc:'temperature_c'});d['date']=pd.to_datetime(d['date'],errors='coerce',dayfirst=True).dt.normalize();d['temperature_c']=pd.to_numeric(d['temperature_c'],errors='coerce');d=d.dropna()
  if d.empty:raise ValueError('No valid sensor rows')
  d=d.groupby('date',as_index=False)['temperature_c'].mean();d['series']='Uploaded sensor data';d['source_quality']='Uploaded file; source authenticity not independently verified';base=d;source='uploaded'
 except Exception as exc:st.error(tr(f'No se pudo leer el archivo: {exc}', f'File could not be parsed: {exc}'));st.stop()
if start>end:st.warning(tr('La fecha inicial debe ser anterior a la final.', 'Start date must be before end date.'));st.stop()
df=base[(base.date.dt.date>=start)&(base.date.dt.date<=end)].copy()
if df.empty:st.warning(tr('No hay lecturas del chiller para el periodo seleccionado.', 'No indoor readings for the selected period.'));st.stop()
try:
 weather=weather_data(51.5074,-0.1278,start,end);weather_error=None
except Exception as exc:
 weather=pd.DataFrame(columns=['date','outside_c','feels_like_c']);weather_error=str(exc)
merged=df.merge(weather,on='date',how='left')

st.markdown('<div style="margin:18px 0 5px;color:#59dfd0;font-size:.73rem;font-weight:700;letter-spacing:.14em">'+tr('OPERACIONES / DESEMPEÑO', 'OPERATIONS / PERFORMANCE')+'</div>',unsafe_allow_html=True)
st.title(tr({'Overview':('Casa Luker | Resumen ejecutivo','Casa Luker | Executive Intelligence'),'Temperature trends':('Tendencias de temperatura del chiller','Chiller temperature trends'),'London weather':('Clima de Londres','London weather intelligence'),'Data & methodology':('Gestión de datos y metodología','Data management & methodology')}[page]))
st.caption(f'{start:%d %b} – {end:%d %b %Y}  ·  {tr("Objetivo", "Target")} 18.0–20.0 °C  ·  ' + (tr('Archivo de sensor cargado', 'Uploaded sensor file') if source=='uploaded' else tr('Serie diaria con días medidos y estimados', 'Daily dataset with measured and estimated days')))
if source=='chart' and page!='Overview':
 estimated_days=int(df.series.eq('Estimated missing day').sum())
 st.caption(tr(f'Datos: {len(df)} registros diarios · {estimated_days} días estimados (*) · el resto son días medidos según el archivo fuente.', f'Dataset: {len(df)} daily records · {estimated_days} estimated days (*) · remaining days labelled measured in source file.'))
if weather_error:st.warning(tr('El clima de Londres no está disponible por ahora (Open-Meteo). Los datos del chiller siguen visibles; no se inventaron valores de clima.', 'London weather is temporarily unavailable from Open-Meteo. Indoor data remains visible; no weather values have been substituted.'))

if page in ('Overview','Temperature trends'):
 cards=[(tr('Promedio diario*','Daily mean*'),f'{df.temperature_c.mean():.2f}°C'),(tr('Mínimo diario*','Daily minimum*'),f'{df.temperature_c.min():.1f}°C'),(tr('Días bajo 18°C*','Days below 18°C*'),f'{(df.temperature_c.lt(18).mean()*100):.1f}%'),(tr('Días en el periodo','Days in period'),f'{df.date.nunique()}')]
 st.markdown('<div style="height:24px"></div>',unsafe_allow_html=True)
 with st.container(key='kpi_mobile'):
  cs=st.columns(4,gap='medium')
  for col,(label,val) in zip(cs,cards):col.metric(label,val)
 if source=='chart':st.caption(tr('* Calculado sobre los valores diarios, incluidos los días estimados; no son KPIs de lecturas minuto a minuto.', '* Statistics use daily values, including estimated missing days; they are not raw sensor-reading KPIs.'))
 elif source=='uploaded':st.caption(tr('* Calculado con el archivo cargado; su autenticidad no se verificó.', '* Calculated from the uploaded file; authenticity not independently verified.'))

fig=go.Figure()
fig.add_hrect(y0=18,y1=20,fillcolor='rgba(89,223,208,.12)',line_width=0)
fig.add_hline(y=18,line=dict(color='rgba(89,223,208,.65)',dash='dot',width=1))
fig.add_hline(y=20,line=dict(color='rgba(89,223,208,.65)',dash='dot',width=1))
if source=='chart':
 # One continuous daily curve; estimates are highlighted individually.
 est=df.series.eq('Estimated missing day')
 labels=[tr('Estimado*','Estimated*') if flag else tr('Medido','Measured') for flag in est]
 fig.add_trace(go.Scatter(
  x=df.date,y=df.temperature_c,mode='lines+markers',name=N_CHILLER,
  line=dict(color=SKY,width=3.3,shape='spline',smoothing=.65),
  marker=dict(size=6,color=[GOLD if flag else SKY for flag in est]),
  customdata=labels,
  hovertemplate='%{x|%d %b %Y}<br>%{y:.2f}°C<br>%{customdata}<extra></extra>'))
 if est.any():
  d=df.loc[est]
  fig.add_trace(go.Scatter(x=d.date,y=d.temperature_c,mode='text',text=['*']*len(d),
   textposition='top center',textfont=dict(color=GOLD,size=17),
   name=N_EST,hoverinfo='skip',showlegend=True))
else:
 fig.add_trace(go.Scatter(x=df.date,y=df.temperature_c,mode='lines+markers',
  name=N_UPL,line=dict(color=SKY,width=3.3,shape='spline',smoothing=.65),
  marker=dict(size=6,color=SKY),hovertemplate='%{x|%d %b %Y}<br>%{y:.2f}°C<extra></extra>'))
# Weather series are real API values; absent on error.
for col,label,color in [('outside_c',N_OUT,AQUA),('feels_like_c',N_FEEL,'#c0a7ff')]:
 if col in merged and merged[col].notna().any():
  fig.add_trace(go.Scatter(x=merged.date,y=merged[col],name=label,mode='lines',line=dict(color=color,width=2.2,shape='spline',smoothing=.55,dash='dot'),hovertemplate='%{x|%d %b %Y}<br>%{y:.1f}°C<extra>'+label+'</extra>',visible=True if page=='London weather' else 'legendonly'))
fig.update_layout(autosize=True,height=430,paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color='#ffffff',size=13),margin=dict(l=12,r=10,t=15,b=20),hovermode='x unified',legend=dict(orientation='h',y=-.23,x=0,font=dict(color='#ffffff',size=12),bgcolor='rgba(0,0,0,0)',itemclick='toggle',itemdoubleclick='toggleothers'),xaxis=dict(showgrid=True,gridcolor='#243b51',title=''),yaxis=dict(showgrid=True,gridcolor='#243b51',title=tr('Temperatura (°C)','Temperature (°C)')),uirevision='temperature')


def show_responsive_trend():
 with st.container(key='desktop_trend'):
  st.plotly_chart(fig, use_container_width=True, key='desktop_temperature_chart', config={'responsive':True,'displaylogo':False})
 with st.container(key='mobile_trend'):
  with st.container(key='explorer_heading'):
   st.markdown(tr('### EXPLORADOR DE TEMPERATURA', '### MOBILE TEMPERATURE EXPLORER'))
  with st.container(key='explorer_filters'):
   OPCIONES_MOVIL = {'Chiller + London air': ('Chiller + aire Londres', 'Chiller + London air'),
                     'Chiller only': ('Solo chiller', 'Chiller only'),
                     'London air + feels-like': ('Aire + sensación Londres', 'London air + feels-like'),
                     'All four series': ('Todas las series', 'All four series')}
   choice=st.radio(tr('Comparar temperaturas', 'Compare temperatures'), list(OPCIONES_MOVIL), format_func=lambda k: tr(OPCIONES_MOVIL[k]),key='mobile_chart_choice_v11',index=1,horizontal=False)
  mobile_fig=go.Figure(fig)
  for serie in mobile_fig.data:
   name=serie.name
   if choice=='Chiller + London air': show=name in (N_CHILLER,N_EST,N_UPL,N_OUT)
   elif choice=='Chiller only': show=name in (N_CHILLER,N_EST,N_UPL)
   elif choice=='London air + feels-like': show=name in N_LONDON
   else: show=True
   serie.visible=True if show else False
   if name != N_EST: serie.mode='lines' if name in N_LONDON else 'lines+markers'
   if serie.line: serie.line.width=3.1 if name not in N_LONDON else 2.7
   if 'marker' in serie and serie.marker:serie.marker.size=3
  mobile_fig.update_layout(height=430,showlegend=True,margin=dict(l=5,r=6,t=20,b=72),
   font=dict(color='#ffffff',size=12),hovermode='closest',dragmode='pan',
   legend=dict(orientation='h',y=-0.26,x=0,font=dict(color='#ffffff',size=10),bgcolor='rgba(0,0,0,0)'),
   xaxis=dict(title='',showgrid=True,gridcolor='#263e56',tickformat='%d %b',nticks=5,tickfont=dict(size=11,color='#fff')),
   yaxis=dict(title='°C',showgrid=True,gridcolor='#263e56',tickfont=dict(size=11,color='#fff')))
  st.plotly_chart(mobile_fig,use_container_width=True,config={'responsive':True,'displaylogo':False,'displayModeBar':False,'scrollZoom':False})
  st.caption((tr('* Los puntos dorados y asteriscos marcan días estimados. ', '* Gold markers and asterisks identify estimated missing days. ') if source=='chart' else tr('Valores del archivo cargado (no verificados). ', 'Uploaded sensor values (not independently verified). ')) + tr('Toca un punto para ver fecha y temperatura.', 'Tap a point for its date and temperature.'))

if page=='Overview':
 st.markdown('<div style="height:28px"></div>',unsafe_allow_html=True)
 st.subheader(tr('Chiller y Londres · Tendencia diaria de temperatura', 'Chiller & London · Daily temperature trends'))
 for trace in fig.data:
  if trace.name in N_LONDON:
   trace.visible=True
 show_responsive_trend()
 st.caption(tr('Chiller: serie diaria del sensor o archivo cargado · Londres: promedios diarios históricos de Open-Meteo. Pasa el cursor para comparar fechas.', 'Chiller: daily sensor series or uploaded file · London: Open-Meteo historical daily averages. Hover to compare dates.'))
elif page=='Temperature trends':
 st.subheader(tr('Evolución diaria · curva suavizada', 'Daily evolution · smooth curve'))
 show_responsive_trend()
 st.caption((tr('* Los días estimados se marcan en dorado; los demás son días medidos. ', '* Estimated missing days are marked in gold; other days are measured. ') if source=='chart' else tr('Los valores cargados no están verificados. ', 'Uploaded values are not independently verified. ')) + tr('El suavizado solo afecta el dibujo de la curva.', 'Spline smoothing affects appearance only.'))
elif page=='London weather':
 st.subheader(tr('Chiller vs. condiciones exteriores en Londres', 'Chiller vs London outdoor conditions'))
 show_responsive_trend()
 if not weather.empty:
  cs=st.columns(3);cs[0].metric(tr('Promedio exterior Londres','London average outdoor'),f'{weather.outside_c.mean():.1f}°C');cs[1].metric(tr('Sensación térmica promedio','London average feels-like'),f'{weather.feels_like_c.mean():.1f}°C');cs[2].metric(tr('Días con clima','Weather days'),len(weather))
 st.caption(tr('Archivo histórico de Open-Meteo: temperature_2m y apparent_temperature horarias, promediadas por día en hora de Londres. Son estimaciones meteorológicas, no lecturas del sensor de la bodega.', 'Open-Meteo historical archive: hourly temperature_2m and apparent_temperature, aggregated to daily means in Europe/London time. These are gridded meteorological estimates, not direct warehouse sensor readings.'))
else:
 st.subheader(tr('Fuente y trazabilidad', 'Source and audit trail'))
 st.markdown(tr('**Serie diaria:** días medidos por el sensor (mediana ponderada por tiempo de las lecturas minuto a minuto) y días faltantes estimados, marcados con asterisco. Las estadísticas usan valores diarios. **Clima:** API de archivo de Open-Meteo, coordenadas del centro de Londres, datos horarios promediados por día. No se inventan valores de clima faltantes.', '**Daily dataset:** sensor-measured days (time-weighted median of minute-level readings) and estimated missing days, marked with an asterisk. Summary statistics use daily values. **Weather:** Open-Meteo archive API, central London coordinates, hourly data aggregated to daily averages. No missing weather values are fabricated.'))
 st.markdown(tr('**Origen de los datos:** la serie diaria se genera con el script de consolidación a partir de las exportaciones del sensor, con trazabilidad por archivo y fila. Puedes cargar otro archivo CSV/XLSX en Filtros y carga de datos; lo cargado en la sesión no se guarda en el repositorio.', '**Data provenance:** the daily series is produced by the consolidation script from the sensor exports, with file- and row-level traceability. You can upload another CSV/XLSX under Filters & data upload; session uploads are not saved to the repository.'))
 st.dataframe(merged,use_container_width=True,hide_index=True)
 st.download_button(tr('Descargar datos combinados (CSV)','Download combined dataset (CSV)'),merged.to_csv(index=False).encode('utf-8'),'dincer_temperature_london_combined.csv',mime='text/csv')

st.markdown('<div style="height:20px"></div>',unsafe_allow_html=True)
st.subheader(tr('Cumplimiento del chiller · Promedios de Londres', 'Chiller compliance · London averages'))
with st.container(key="mobile_comparison"):
 left,right=st.columns(2,gap='large')
 def make_donut(labels,values,center,colors):
  donut=go.Figure(go.Pie(
   labels=labels,values=values,hole=.70,sort=False,
   marker=dict(colors=colors,line=dict(color=NAVY,width=4)),
   textinfo='percent',textfont=dict(color='#ffffff',size=14),
   hovertemplate='%{label}<br>%{value} '+tr('días','days')+' · %{percent}<extra></extra>'
  ))
  donut.update_layout(
   height=355,paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
   font=dict(color='#ffffff',size=13),margin=dict(l=5,r=5,t=8,b=48),
   legend=dict(orientation='h',x=.5,xanchor='center',y=-.15,
               font=dict(color='#ffffff',size=12),bgcolor='rgba(0,0,0,0)'),
   annotations=[dict(text=center,x=.5,y=.5,showarrow=False,
                     font=dict(color='#ffffff',size=22))]
  )
  return donut
 with left:
  st.markdown(tr('#### Chiller · cumplimiento del objetivo', '#### Chiller · target compliance'))
  below_n=int(df.temperature_c.lt(18).sum())
  within_n=int(df.temperature_c.between(18,20,inclusive='both').sum())
  above_n=int(df.temperature_c.gt(20).sum())
  st.plotly_chart(make_donut([tr('Bajo 18°C','Below 18°C'),tr('Entre 18–20°C','Within 18–20°C'),tr('Sobre 20°C','Above 20°C')],
      [below_n,within_n,above_n],f"{len(df)}<br><span style='font-size:12px'>{tr('días','days')}</span>",
      [GOLD,AQUA,'#f17b85']),use_container_width=True,config={'responsive':True,'displaylogo':False})
  st.caption(tr('Distribución de los valores diarios del chiller en el periodo seleccionado.', 'Distribution of daily chiller values in the selected period.'))
 with right:
  st.markdown(tr('#### Londres · promedios del clima', '#### London · weather averages'))
  outdoor=weather['outside_c'].dropna() if 'outside_c' in weather.columns else pd.Series(dtype=float)
  apparent=weather['feels_like_c'].dropna() if 'feels_like_c' in weather.columns else pd.Series(dtype=float)
  if outdoor.empty or apparent.empty:
   st.info(tr('No hay datos de clima de Londres para estas fechas. No se inventaron valores.', 'London weather data is unavailable for the selected dates. No values have been substituted.'))
  else:
   air_mean=outdoor.mean()
   feel_mean=apparent.mean()
   difference=feel_mean-air_mean
   st.markdown(f"""
   <div class="luker-weather-card">
     <div class="luker-weather-heading">{tr('LONDRES · CLIMA PROMEDIO', 'LONDON · AVERAGE WEATHER')}</div>
     <div class="luker-weather-pair">
       <div class="luker-weather-stat"><div class="luker-weather-label">{tr('Temperatura del aire', 'Air temperature')}</div><div class="luker-weather-number">{air_mean:.1f}°C</div><div class="luker-weather-small">{tr('Promedio exterior', 'Outdoor average')}</div></div>
       <div class="luker-weather-stat"><div class="luker-weather-label">{tr('Sensación térmica', 'Feels-like')}</div><div class="luker-weather-number">{feel_mean:.1f}°C</div><div class="luker-weather-small">{tr('Promedio aparente', 'Apparent average')}</div></div>
     </div>
     <div class="luker-weather-bottom">{tr('Sensación vs. aire', 'Feels-like vs air')}: <b>{difference:+.1f}°C</b> · {len(outdoor)} {tr('días', 'days')}</div>
   </div>""",unsafe_allow_html=True)
   st.caption(tr('Centro de Londres · Observaciones horarias de Open-Meteo promediadas por día en el periodo seleccionado.', 'Central London · Open-Meteo hourly observations aggregated into daily averages for the selected period.'))

if page!='Data & methodology':
 with st.expander(tr('📅 Ver y exportar tabla de datos diaria', '📅 View and export daily table')):
  st.dataframe(merged,use_container_width=True,hide_index=True)
  st.download_button(tr('Exportar periodo seleccionado (CSV)','Export selected period (CSV)'),merged.to_csv(index=False).encode('utf-8'),'dincer_temperature_london.csv',mime='text/csv')
 with st.expander(tr('⏱️ Ver y exportar tabla de datos minuto a minuto', '⏱️ View and export minute-by-minute table')):
  _info=info_minuto_a_minuto()   # archivo de la carpeta Temperatura en Drive cuyo nombre incluye 'minuto'
  if _info is None:
   st.info(tr('No hay archivo minuto a minuto en la carpeta Temperatura de Drive (el nombre debe incluir "minuto").',
              'No minute-by-minute file in the Temperature Drive folder (its name must include "minuto").'))
  elif st.toggle(tr(f'Cargar lecturas minuto a minuto · {_info["nombre"]}', f'Load minute-by-minute readings · {_info["nombre"]}'),key='temp_minuto'):
   with st.spinner(tr('Leyendo el archivo minuto a minuto…', 'Reading the minute-by-minute file…')):
    _mm,_col=leer_minuto_a_minuto(_info['ref'],_info['mime'],_info['modificado'],_info['nombre'])
   _sel=_mm[(_mm[_col].dt.date>=start)&(_mm[_col].dt.date<=end)]
   st.caption(tr(f'{len(_sel):,} lecturas entre {start} y {end} (filtro de fechas de arriba) · {len(_mm):,} en el archivo.',
                 f'{len(_sel):,} readings between {start} and {end} (date filter above) · {len(_mm):,} in the file.'))
   st.dataframe(_sel,use_container_width=True,hide_index=True)
   st.download_button(tr('Exportar periodo seleccionado (CSV)','Export selected period (CSV)'),_sel.to_csv(index=False).encode('utf-8'),
                      f'dincer_minuto_a_minuto_{start}_{end}.csv','text/csv',key='temp_minuto_csv')
