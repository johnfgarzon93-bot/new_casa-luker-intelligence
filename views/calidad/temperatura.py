"""Calidad / Temperatura - seguimiento del chiller frente al objetivo 18-20 C y clima de Londres."""
import io

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

from core.datos import ruta_csv_temperatura
from core.theme import NAVY, PANEL, AQUA, GOLD, SKY, MUTED  # noqa: F401

page=st.radio('Vista',['Overview','Temperature trends','London weather','Data & methodology'],horizontal=True,label_visibility='collapsed',index=1,key='temperatura_vista')

@st.cache_data
def read_reconstruction():
    file_path = ruta_csv_temperatura()
    if file_path is None:
        st.error('chart_reconstruction.csv not found. Add it to the repository root or the data/ folder.')
        st.stop()
    data = pd.read_csv(file_path, parse_dates=['date'])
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
first_day = base.date.min().date()
last_day = base.date.max().date()
with st.expander('⚙ Filters & data upload',expanded=False):
 a,b,c=st.columns([2,1,1])
 uploaded=a.file_uploader('Upload sensor data (CSV / Excel)',type=['csv','xlsx'])
 start=b.date_input('From',value=first_day,min_value=first_day,max_value=last_day)
 end=c.date_input('To',value=last_day,min_value=first_day,max_value=last_day)
 st.caption('Weather: Central London · Outdoor conditions are shown for comparison only.')

source='chart'
if uploaded:
 try:
  d=pd.read_csv(io.BytesIO(uploaded.getvalue())) if uploaded.name.lower().endswith('.csv') else pd.read_excel(io.BytesIO(uploaded.getvalue()))
  cols=list(d.columns);dc=next((x for x in cols if 'date' in str(x).lower() or 'time' in str(x).lower()),cols[0]);tc=next((x for x in cols if 'temp' in str(x).lower() or 'sensor' in str(x).lower() or '°c' in str(x).lower()),cols[1])
  d=d[[dc,tc]].rename(columns={dc:'date',tc:'temperature_c'});d['date']=pd.to_datetime(d['date'],errors='coerce',dayfirst=True).dt.normalize();d['temperature_c']=pd.to_numeric(d['temperature_c'],errors='coerce');d=d.dropna()
  if d.empty:raise ValueError('No valid sensor rows')
  d=d.groupby('date',as_index=False)['temperature_c'].mean();d['series']='Uploaded sensor data';d['source_quality']='Uploaded file; source authenticity not independently verified';base=d;source='uploaded'
 except Exception as exc:st.error(f'File could not be parsed: {exc}');st.stop()
if start>end:st.warning('Start date must be before end date.');st.stop()
df=base[(base.date.dt.date>=start)&(base.date.dt.date<=end)].copy()
if df.empty:st.warning('No indoor readings for the selected period.');st.stop()
try:
 weather=weather_data(51.5074,-0.1278,start,end);weather_error=None
except Exception as exc:
 weather=pd.DataFrame(columns=['date','outside_c','feels_like_c']);weather_error=str(exc)
merged=df.merge(weather,on='date',how='left')

st.markdown('<div style="margin:18px 0 5px;color:#59dfd0;font-size:.73rem;font-weight:700;letter-spacing:.14em">OPERATIONS / PERFORMANCE</div>',unsafe_allow_html=True)
st.title({'Overview':'Casa Luker | Executive Intelligence','Temperature trends':'Chiller temperature trends','London weather':'London weather intelligence','Data & methodology':'Data management & methodology'}[page])
st.caption(f'{start:%d %B} – {end:%d %B %Y}  ·  Target 18.0–20.0 °C  ·  {"Uploaded sensor file" if source=="uploaded" else "Daily dataset with measured and estimated days"}')
if source=='chart' and page!='Overview':
 estimated_days=int(df.series.eq('Estimated missing day').sum())
 st.caption(f'Dataset: {len(df)} daily records · {estimated_days} estimated days (*) · remaining days labelled measured in source file. Source labels have not been independently verified.')
if weather_error:st.warning('London weather is temporarily unavailable from Open-Meteo. Indoor data remains visible; no weather values have been substituted.')

if page in ('Overview','Temperature trends'):
 cards=[('Daily mean*',f'{df.temperature_c.mean():.2f}°C'),('Daily minimum*',f'{df.temperature_c.min():.1f}°C'),('Days below 18°C*',f'{(df.temperature_c.lt(18).mean()*100):.1f}%'),('Days in period',f'{df.date.nunique()}')]
 st.markdown('<div style="height:24px"></div>',unsafe_allow_html=True)
 with st.container(key='kpi_mobile'):
  cs=st.columns(4,gap='medium')
  for col,(label,val) in zip(cs,cards):col.metric(label,val)
 if source=='chart':st.caption('* Statistics use daily averages, including estimated missing days; they are not raw sensor-reading KPIs.')
 elif source=='uploaded':st.caption('* Calculated from the uploaded file; authenticity not independently verified.')

fig=go.Figure()
fig.add_hrect(y0=18,y1=20,fillcolor='rgba(89,223,208,.12)',line_width=0)
fig.add_hline(y=18,line=dict(color='rgba(89,223,208,.65)',dash='dot',width=1))
fig.add_hline(y=20,line=dict(color='rgba(89,223,208,.65)',dash='dot',width=1))
if source=='chart':
 # One continuous daily curve; estimates are highlighted individually.
 est=df.series.eq('Estimated missing day')
 labels=['Estimated*' if flag else 'Measured (source-labelled)' for flag in est]
 fig.add_trace(go.Scatter(
  x=df.date,y=df.temperature_c,mode='lines+markers',name='Chiller daily temperature',
  line=dict(color=SKY,width=3.3,shape='spline',smoothing=.65),
  marker=dict(size=6,color=[GOLD if flag else SKY for flag in est]),
  customdata=labels,
  hovertemplate='%{x|%d %b %Y}<br>%{y:.2f}°C<br>%{customdata}<extra></extra>'))
 if est.any():
  d=df.loc[est]
  fig.add_trace(go.Scatter(x=d.date,y=d.temperature_c,mode='text',text=['*']*len(d),
   textposition='top center',textfont=dict(color=GOLD,size=17),
   name='Estimated missing days (*)',hoverinfo='skip',showlegend=True))
else:
 fig.add_trace(go.Scatter(x=df.date,y=df.temperature_c,mode='lines+markers',
  name='Uploaded sensor data',line=dict(color=SKY,width=3.3,shape='spline',smoothing=.65),
  marker=dict(size=6,color=SKY),hovertemplate='%{x|%d %b %Y}<br>%{y:.2f}°C<extra></extra>'))
# Weather series are real API values; absent on error.
for col,label,color in [('outside_c','London outdoor temperature',AQUA),('feels_like_c','London feels-like temperature','#c0a7ff')]:
 if col in merged and merged[col].notna().any():
  fig.add_trace(go.Scatter(x=merged.date,y=merged[col],name=label,mode='lines',line=dict(color=color,width=2.2,shape='spline',smoothing=.55,dash='dot'),hovertemplate='%{x|%d %b %Y}<br>%{y:.1f}°C<extra>'+label+'</extra>',visible=True if page=='London weather' else 'legendonly'))
fig.update_layout(autosize=True,height=430,paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color='#ffffff',size=13),margin=dict(l=12,r=10,t=15,b=20),hovermode='x unified',legend=dict(orientation='h',y=-.23,x=0,font=dict(color='#ffffff',size=12),bgcolor='rgba(0,0,0,0)',itemclick='toggle',itemdoubleclick='toggleothers'),xaxis=dict(showgrid=True,gridcolor='#243b51',title=''),yaxis=dict(showgrid=True,gridcolor='#243b51',title='Temperature (°C)'),uirevision='temperature')


def show_responsive_trend():
 with st.container(key='desktop_trend'):
  st.plotly_chart(fig, use_container_width=True, key='desktop_temperature_chart', config={'responsive':True,'displaylogo':False})
 with st.container(key='mobile_trend'):
  with st.container(key='explorer_heading'):
   st.markdown('### MOBILE TEMPERATURE EXPLORER')
  with st.container(key='explorer_filters'):
   choice=st.radio('Compare temperatures', ['Chiller + London air','Chiller only','London air + feels-like','All four series'],key='mobile_chart_choice_v11',index=1,horizontal=False)
  mobile_fig=go.Figure(fig)
  for tr in mobile_fig.data:
   name=tr.name
   if choice=='Chiller + London air': show=name in ('Chiller daily temperature','Estimated missing days (*)','Uploaded sensor data','London outdoor temperature')
   elif choice=='Chiller only': show=name in ('Chiller daily temperature','Estimated missing days (*)','Uploaded sensor data')
   elif choice=='London air + feels-like': show=name in ('London outdoor temperature','London feels-like temperature')
   else: show=True
   tr.visible=True if show else False
   if name != 'Estimated missing days (*)': tr.mode='lines' if name.startswith('London') else 'lines+markers'
   if tr.line: tr.line.width=3.1 if not name.startswith('London') else 2.7
   if 'marker' in tr and tr.marker:tr.marker.size=3
  mobile_fig.update_layout(height=430,showlegend=True,margin=dict(l=5,r=6,t=20,b=72),
   font=dict(color='#ffffff',size=12),hovermode='closest',dragmode='pan',
   legend=dict(orientation='h',y=-0.26,x=0,font=dict(color='#ffffff',size=10),bgcolor='rgba(0,0,0,0)'),
   xaxis=dict(title='',showgrid=True,gridcolor='#263e56',tickformat='%d %b',nticks=5,tickfont=dict(size=11,color='#fff')),
   yaxis=dict(title='°C',showgrid=True,gridcolor='#263e56',tickfont=dict(size=11,color='#fff')))
  st.plotly_chart(mobile_fig,use_container_width=True,config={'responsive':True,'displaylogo':False,'displayModeBar':False,'scrollZoom':False})
  st.caption(('* Gold markers and asterisks identify estimated missing days. ' if source=='chart' else 'Uploaded sensor values (not independently verified). ') + 'Tap a point for its date and temperature.')

if page=='Overview':
 st.markdown('<div style="height:28px"></div>',unsafe_allow_html=True)
 st.subheader('Chiller & London · Daily temperature trends')
 for trace in fig.data:
  if trace.name in ('London outdoor temperature','London feels-like temperature'):
   trace.visible=True
 show_responsive_trend()
 st.caption('Chiller: chart-based daily series or uploaded sensor file · London: Open-Meteo historical daily averages. Hover to compare dates.')
elif page=='Temperature trends':
 st.subheader('Daily evolution · smooth curve')
 show_responsive_trend()
 st.caption(('* Estimated missing days are marked in gold; other days are labelled measured in the CSV. ' if source=='chart' else 'Uploaded values are not independently verified. ') + 'Spline smoothing affects appearance only.')
elif page=='London weather':
 st.subheader('Chiller vs London outdoor conditions')
 show_responsive_trend()
 if not weather.empty:
  cs=st.columns(3);cs[0].metric('London average outdoor',f'{weather.outside_c.mean():.1f}°C');cs[1].metric('London average feels-like',f'{weather.feels_like_c.mean():.1f}°C');cs[2].metric('Weather days',len(weather))
 st.caption('Open-Meteo historical archive: hourly temperature_2m and apparent_temperature, aggregated to daily means in Europe/London time. These are gridded meteorological estimates, not direct warehouse sensor readings.')
else:
 st.subheader('Source and audit trail')
 st.markdown('**Daily dataset:** source-labelled measured days and explicitly estimated missing days. Asterisks indicate estimated days. Summary statistics use daily values and must not be confused with raw sensor-reading statistics. **Weather:** Open-Meteo archive API, central London coordinates, hourly data aggregated to daily averages. No missing weather values are fabricated.')
 st.markdown('**Source validation:** the file labels some days as measured, but its provenance has not been independently checked. Upload a verified sensor CSV/XLSX using Data controls if available. Session uploads are not saved to the repository.')
 st.dataframe(merged,use_container_width=True,hide_index=True)
 st.download_button('Download combined dataset (CSV)',merged.to_csv(index=False).encode('utf-8'),'dincer_temperature_london_combined.csv',mime='text/csv')

st.markdown('<div style="height:20px"></div>',unsafe_allow_html=True)
st.subheader('Chiller compliance · London averages')
with st.container(key="mobile_comparison"):
 left,right=st.columns(2,gap='large')
 def make_donut(labels,values,center,colors):
  donut=go.Figure(go.Pie(
   labels=labels,values=values,hole=.70,sort=False,
   marker=dict(colors=colors,line=dict(color=NAVY,width=4)),
   textinfo='percent',textfont=dict(color='#ffffff',size=14),
   hovertemplate='%{label}<br>%{value} days · %{percent}<extra></extra>'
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
  st.markdown('#### Chiller · target compliance')
  below_n=int(df.temperature_c.lt(18).sum())
  within_n=int(df.temperature_c.between(18,20,inclusive='both').sum())
  above_n=int(df.temperature_c.gt(20).sum())
  st.plotly_chart(make_donut(['Below 18°C','Within 18–20°C','Above 20°C'],
      [below_n,within_n,above_n],f"{len(df)}<br><span style='font-size:12px'>days</span>",
      [GOLD,AQUA,'#f17b85']),use_container_width=True,config={'responsive':True,'displaylogo':False})
  st.caption('Distribution of daily points in the selected chiller series; not the 80.5% reported sensor-reading KPI.')
 with right:
  st.markdown('#### London · weather averages')
  outdoor=weather['outside_c'].dropna() if 'outside_c' in weather.columns else pd.Series(dtype=float)
  apparent=weather['feels_like_c'].dropna() if 'feels_like_c' in weather.columns else pd.Series(dtype=float)
  if outdoor.empty or apparent.empty:
   st.info('London weather data is unavailable for the selected dates. No values have been substituted.')
  else:
   air_mean=outdoor.mean()
   feel_mean=apparent.mean()
   difference=feel_mean-air_mean
   st.markdown(f"""
   <div class="luker-weather-card">
     <div class="luker-weather-heading">LONDON · AVERAGE WEATHER</div>
     <div class="luker-weather-pair">
       <div class="luker-weather-stat"><div class="luker-weather-label">Air temperature</div><div class="luker-weather-number">{air_mean:.1f}°C</div><div class="luker-weather-small">Outdoor average</div></div>
       <div class="luker-weather-stat"><div class="luker-weather-label">Feels-like</div><div class="luker-weather-number">{feel_mean:.1f}°C</div><div class="luker-weather-small">Apparent average</div></div>
     </div>
     <div class="luker-weather-bottom">Feels-like vs air: <b>{difference:+.1f}°C</b> · {len(outdoor)} days</div>
   </div>""",unsafe_allow_html=True)
   st.caption('Central London · Open-Meteo hourly observations aggregated into daily averages for the selected period.')

if page!='Data & methodology':
 with st.expander('View and export source table'):
  st.dataframe(merged,use_container_width=True,hide_index=True)
  st.download_button('Export selected period (CSV)',merged.to_csv(index=False).encode('utf-8'),'dincer_temperature_london.csv',mime='text/csv')
