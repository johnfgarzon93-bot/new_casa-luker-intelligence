"""Estilo visual comun a todo el portal (colores, tipografia, tarjetas, version movil)."""
import streamlit as st

NAVY = '#091525'; PANEL = '#13273d'; AQUA = '#59dfd0'; GOLD = '#f1b94e'; SKY = '#71aaf2'; MUTED = '#ffffff'

CSS = r'''<style>
[data-testid="stSidebar"], [data-testid="collapsedControl"]{display:none!important}
#MainMenu,footer,header[data-testid="stHeader"]{visibility:hidden;height:0}
.stApp{background:radial-gradient(ellipse at 85% -15%,#163855 0%,#091525 48%);color:#edf5fc}
.block-container{max-width:1480px;padding:1.15rem 2rem 3rem}
html,body,[class*="css"]{font-family:Inter,system-ui,sans-serif}
h1,h2,h3{letter-spacing:-.035em!important;color:#f0f7ff!important}
h1{font-size:clamp(1.7rem,3vw,2.55rem)!important;margin:0!important}
h3{font-size:1.05rem!important}
[data-testid="stMetric"]{background:linear-gradient(150deg,#1a324c,#11243a);border:1px solid #2b455d;border-radius:17px;padding:18px;min-width:0}
[data-testid="stMetricLabel"]{color:#ffffff!important;font-size:.78rem!important;letter-spacing:.025em}
[data-testid="stMetricValue"]{font-size:clamp(1.35rem,2.4vw,2rem)!important;color:#fff!important;overflow-wrap:anywhere}
[data-testid="stVerticalBlockBorderWrapper"]>div{border-color:#28445e!important;border-radius:16px!important}
.stButton>button,.stDownloadButton>button{border-radius:12px;background:#183750;color:#e8f8ff;border:1px solid #38566c}
.stButton>button:hover,.stDownloadButton>button:hover{border-color:#59dfd0;color:#59dfd0}
[data-testid="stAlert"]{border-radius:14px!important;background:#17334a!important;border:1px solid #315570!important;color:#fff!important}
[data-testid="stAlert"] *,[data-testid="stAlert"] p,[data-testid="stAlert"] span{color:#fff!important;opacity:1!important}
[data-testid="stAlert"] svg{fill:none!important;color:#65dfd1!important}
/* Chart text is configured separately through Plotly layout. */
[data-testid="stDataFrame"]{border-radius:12px;overflow:hidden}

/* Consistent white typography across Streamlit components */
.stApp, .stApp p, .stApp span, .stApp label, .stApp li,
.stApp h1, .stApp h2, .stApp h3, .stApp h4,
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] *,
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] *,
[data-testid="stMetricLabel"] *, [data-testid="stMetricValue"] *,
[data-testid="stWidgetLabel"] *,
[data-testid="stRadio"] label, [data-testid="stRadio"] label *,
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary *,
[data-testid="stFileUploader"] label, [data-testid="stFileUploader"] small,
[data-testid="stDataFrame"] label {color:#ffffff!important;opacity:1!important}
.stApp input, .stApp textarea, .stApp select,
.stApp button, .stApp button *, .stApp [role="button"] {color:#ffffff!important}
.stApp input::placeholder, .stApp textarea::placeholder {color:#ffffff!important;opacity:.85!important}
.stApp [data-testid="stMetric"] {overflow:hidden}
.stApp [data-testid="stMetricValue"] {line-height:1.2!important}


/* Control panel: no white-on-white, including Streamlit BaseWeb inputs */
[data-testid="stExpander"] {background:#12283e!important;border:1px solid #35536c!important;border-radius:14px!important;overflow:hidden}
[data-testid="stExpander"] details, [data-testid="stExpander"] summary {background:#12283e!important;color:#fff!important}
[data-testid="stExpander"] summary:hover {background:#1c3951!important}
[data-testid="stExpander"] summary *, [data-testid="stExpander"] summary svg {color:#fff!important;fill:currentColor!important}
[data-testid="stFileUploaderDropzone"] {background:#1b344b!important;border:1px dashed #68869d!important;border-radius:12px!important}
[data-testid="stFileUploaderDropzone"] *,[data-testid="stFileUploaderDropzone"] small {color:#fff!important;opacity:1!important}
[data-testid="stFileUploaderDropzone"] button {background:#31516c!important;border:1px solid #86a5ba!important;color:#fff!important}
[data-testid="stDateInput"] [data-baseweb="input"], [data-testid="stDateInput"] input,
[data-testid="stDateInput"] [data-baseweb="base-input"],
[data-testid="stDateInput"] [data-baseweb="input"]>div {background:#1b344b!important;color:#fff!important;border-color:#68869d!important}
[data-testid="stDateInput"] input, [data-testid="stDateInput"] svg {color:#fff!important;fill:#fff!important;opacity:1!important}
[data-testid="stDateInput"] input::placeholder {color:#e6eef7!important}
[data-testid="stRadio"] label *, [data-testid="stRadio"] p {color:#fff!important;opacity:1!important}
[data-testid="stRadio"] [role="radiogroup"] {gap:1.1rem!important}
[data-testid="stRadio"] [role="radio"] {border-color:#d7e7f5!important}

/* Responsive mobile presentation: retain the desktop experience above 760px */
@media(max-width:760px){
 html,body,.stApp{font-size:16px!important}
 .block-container{padding:1.2rem .8rem 2.5rem!important;max-width:100%!important}
 h1{font-size:1.65rem!important;line-height:1.16!important;overflow-wrap:anywhere}
 h2{font-size:1.25rem!important;line-height:1.3!important}
 h3{font-size:1.1rem!important}
 [data-testid="stCaptionContainer"]{font-size:.82rem!important;line-height:1.45!important}
 [data-testid="stMetric"]{padding:13px 11px!important;border-radius:13px!important;height:100%}
 [data-testid="stMetricLabel"]{font-size:.79rem!important;line-height:1.25!important}
 [data-testid="stMetricValue"]{font-size:clamp(1.25rem,5vw,1.65rem)!important;white-space:normal!important}
 /* KPI cards become a compact 2x2 grid on phones */
 .st-key-kpi_mobile [data-testid="stHorizontalBlock"]{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px!important}
 .st-key-kpi_mobile [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{width:auto!important;min-width:0!important;flex:none!important}
 /* Charts and weather cards stack vertically and use the full available width */
 [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{min-width:0!important}
 [data-testid="stPlotlyChart"],.js-plotly-plot,.plot-container{max-width:100%!important}
 [data-testid="stPlotlyChart"]{overflow:hidden}
 /* Navigation remains usable without tiny text */
 [data-testid="stRadio"] [role="radiogroup"]{display:flex!important;flex-wrap:nowrap!important;gap:14px!important;overflow-x:auto!important;padding-bottom:9px!important;scrollbar-width:thin}
 [data-testid="stRadio"] label{white-space:nowrap!important;flex-shrink:0!important}
 [data-testid="stRadio"] label p{font-size:.87rem!important}
 [data-testid="stFileUploaderDropzone"]{padding:12px!important}
 [data-testid="stDateInput"] input{font-size:16px!important}
 [data-testid="stExpander"]{margin-top:8px!important}
 .stApp button{min-height:38px}
}
@media(max-width:380px){
 .block-container{padding-left:.6rem!important;padding-right:.6rem!important}
 .st-key-kpi_mobile [data-testid="stHorizontalBlock"]{gap:8px!important}
 [data-testid="stMetricValue"]{font-size:1.2rem!important}
}


.luker-weather-card{background:#193b55;border:1px solid #40647c;border-radius:14px;padding:16px;color:#fff;box-sizing:border-box;width:100%;max-width:100%;overflow:hidden}
.luker-weather-heading{font-size:11px;letter-spacing:1.1px;font-weight:800;color:#a7f1e8;margin-bottom:12px}
.luker-weather-pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.luker-weather-stat{min-width:0;background:#224863;border-radius:10px;padding:12px 10px;box-sizing:border-box}
.luker-weather-label{font-size:12px;color:#fff;line-height:1.3}
.luker-weather-number{font-size:clamp(22px,2.5vw,38px);font-weight:800;letter-spacing:-.8px;white-space:nowrap;margin:10px 0;color:#fff}
.luker-weather-small{font-size:11px;color:#e0eef5}
.luker-weather-bottom{border-top:1px solid #54748b;margin-top:12px;padding-top:10px;font-size:12px;color:#fff}
@media(max-width:760px){
  .st-key-mobile_comparison [data-testid="stHorizontalBlock"]{display:flex!important;flex-direction:column!important;gap:1rem!important;align-items:stretch!important}
  .st-key-mobile_comparison [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{width:100%!important;max-width:100%!important;min-width:0!important;flex:0 0 100%!important}
  .luker-weather-card{padding:12px;border-radius:12px}
  .luker-weather-pair{gap:8px}
  .luker-weather-stat{padding:11px 9px}
  .luker-weather-number{font-size:clamp(22px,6vw,32px)}
}
@media(max-width:340px){.luker-weather-pair{grid-template-columns:1fr}}

/* Dedicated layouts, not two squeezed desktop columns */
@media (min-width:761px){.st-key-mobile_trend{display:none!important}}
@media (max-width:760px){
 .st-key-desktop_trend{display:none!important}
 .st-key-mobile_trend{display:block!important;width:100%!important;min-width:0!important}
 .st-key-mobile_trend [data-testid="stPlotlyChart"]{width:100%!important;min-width:0!important}
 .st-key-mobile_comparison [data-testid="stHorizontalBlock"]{display:flex!important;flex-direction:column!important;gap:20px!important;align-items:stretch!important}
 .st-key-mobile_comparison [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{flex:none!important;width:100%!important;max-width:100%!important;min-width:0!important}
 .st-key-mobile_comparison .luker-weather-pair{grid-template-columns:repeat(2,minmax(0,1fr))!important}
 .st-key-mobile_comparison .luker-weather-card{padding:14px!important}
 .st-key-mobile_comparison .luker-weather-number{font-size:clamp(24px,6.4vw,34px)!important}
 .st-key-mobile_comparison [data-testid="stPlotlyChart"]{max-width:100%!important}
 .st-key-mobile_comparison h4{font-size:1.12rem!important}
}

/* Accessible dark selectbox, including BaseWeb dropdown popover */
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] > div,
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] [role="combobox"] {
 background:#1b344b!important;color:#fff!important;border:1px solid #59dfd0!important;
 border-radius:12px!important;min-height:48px!important;
}
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] *,
.stApp [data-testid="stSelectbox"] [role="combobox"] *,
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] svg {
 color:#fff!important;fill:currentColor!important;opacity:1!important;
}
[data-baseweb="popover"] [role="listbox"],
[data-baseweb="popover"] [role="option"],
[data-baseweb="menu"],
[data-baseweb="menu"] li {
 background:#183149!important;color:#fff!important;
}
[data-baseweb="popover"] [role="option"]:hover,
[data-baseweb="menu"] li:hover {background:#28516a!important;color:#fff!important}
[data-baseweb="popover"] [role="option"] *,
[data-baseweb="menu"] li * {color:#fff!important;opacity:1!important}

/* Mobile temperature explorer: visible dark radio options instead of white select */
.st-key-mobile_trend [data-testid="stRadio"] [role="radiogroup"]{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:9px!important;overflow:visible!important}
.st-key-mobile_trend [data-testid="stRadio"] label{background:#1c3b55!important;border:1px solid #54788e!important;border-radius:11px!important;padding:12px 9px!important;min-width:0!important;white-space:normal!important}
.st-key-mobile_trend [data-testid="stRadio"] label p{color:white!important;font-size:12px!important;line-height:1.3!important;white-space:normal!important}
.st-key-mobile_trend [data-testid="stRadio"] label:has(input:checked){background:#22536c!important;border-color:#59dfd0!important}
.st-key-mobile_trend [data-testid="stWidgetLabel"] p{color:#fff!important}

/* V8: independent heading and radio blocks */
.st-key-explorer_heading {display:block!important;position:relative!important;z-index:2!important;min-height:48px!important;margin:0 0 12px!important;overflow:visible!important}
.st-key-explorer_heading h3 {color:#a7f1e8!important;font-size:1.03rem!important;line-height:1.5!important;letter-spacing:.04em!important;margin:0!important;padding:4px 0 8px!important;white-space:normal!important}
.st-key-explorer_filters {display:block!important;position:relative!important;clear:both!important;padding-top:20px!important;margin-top:12px!important}
.st-key-explorer_filters [data-testid="stRadio"] {margin-top:0!important;position:relative!important}
.st-key-explorer_filters [data-testid="stWidgetLabel"] {margin-bottom:14px!important}
.st-key-explorer_filters [data-testid="stWidgetLabel"] p {color:#fff!important;font-size:.95rem!important;font-weight:650!important}
/* V10: reduce actual Streamlit block spacing, not only the text margins */
@media(max-width:760px){
 .st-key-mobile_trend .st-key-explorer_heading{min-height:0!important;margin:0!important;padding:0!important}
 .st-key-mobile_trend .st-key-explorer_heading h3{margin:0!important;padding:0!important;line-height:1.35!important}
 .st-key-mobile_trend .st-key-explorer_filters{margin:0!important;padding:0!important;min-height:0!important}
 .st-key-mobile_trend [data-testid="stVerticalBlock"]:has(> .st-key-explorer_heading){gap:0.45rem!important}
 .st-key-mobile_trend [data-testid="stVerticalBlock"]:has(> .st-key-explorer_filters){gap:0.45rem!important}
 .st-key-mobile_trend .st-key-explorer_filters [data-testid="stWidgetLabel"]{margin-bottom:7px!important}
}

/* ===================== PORTAL: inicio, tarjetas de area, migas ===================== */
.lk-hero{position:relative;overflow:hidden;border:1px solid #2b4a63;border-radius:22px;
 background:linear-gradient(135deg,rgba(89,223,208,.13) 0%,rgba(19,39,61,.92) 38%,rgba(9,21,37,.95) 100%);
 padding:34px 34px 30px;margin:22px 0 26px}
.lk-hero:after{content:"";position:absolute;right:-90px;top:-90px;width:300px;height:300px;border-radius:50%;
 background:radial-gradient(circle,rgba(241,185,78,.22),transparent 65%)}
.lk-kicker{color:#59dfd0;font-size:.74rem;font-weight:800;letter-spacing:.18em}
.lk-hero h1{font-size:clamp(2rem,4.2vw,3.2rem)!important;line-height:1.05!important;margin:10px 0 10px!important;letter-spacing:-.04em!important}
.lk-hero h1 span{background:linear-gradient(90deg,#59dfd0,#71aaf2 55%,#f1b94e);-webkit-background-clip:text;background-clip:text;color:transparent!important}
.lk-hero p{max-width:640px;font-size:1rem;line-height:1.55;margin:0}
.lk-chips{display:flex;gap:10px;flex-wrap:wrap;margin-top:20px;position:relative;z-index:1}
.lk-chip{border:1px solid #3a5a72;background:rgba(24,49,73,.75);border-radius:999px;padding:6px 13px;font-size:.78rem}
.lk-chip b{color:#59dfd0}

.lk-area-head{display:flex;align-items:center;gap:12px;margin:2px 0 6px}
.lk-area-dot{width:12px;height:12px;border-radius:50%;background:var(--accent);box-shadow:0 0 14px var(--accent)}
.lk-area-title{font-size:1.35rem;font-weight:800;letter-spacing:-.02em}
.lk-area-count{margin-left:auto;font-size:.72rem;border:1px solid #3a5a72;border-radius:999px;padding:3px 9px}
.lk-area-desc{font-size:.86rem;line-height:1.5;margin:0 0 14px;min-height:2.6em}
.lk-mini{margin-top:12px;border-top:1px solid #2d4a62;padding-top:12px;font-size:.8rem;line-height:1.55}
.lk-mini b{font-size:1.05rem}
.lk-ok{color:#59dfd0!important}.lk-low{color:#f1b94e!important}.lk-high{color:#f17b85!important}

/* tarjetas de area */
[class*="st-key-area_"]{background:linear-gradient(160deg,#173049,#10223a)!important;border-radius:18px!important;
 transition:transform .18s ease,box-shadow .18s ease}
[class*="st-key-area_"]:hover{transform:translateY(-3px);box-shadow:0 14px 34px rgba(0,0,0,.35)}
.st-key-area_calidad{border-top:3px solid #59dfd0!important}
.st-key-area_logistica{border-top:3px solid #71aaf2!important}
.st-key-area_estrategia{border-top:3px solid #f1b94e!important}

/* botones de modulo (st.page_link) */
[class*="st-key-area_"] [data-testid="stElementContainer"]:has([data-testid="stPageLink"]),
[class*="st-key-area_"] [data-testid="stPageLink"],
[class*="st-key-area_"] [data-testid="stPageLink"] > div{width:100%!important;max-width:100%!important}
[class*="st-key-area_"] [data-testid="stPageLink"] a{width:100%!important;box-sizing:border-box;justify-content:flex-start}
[class*="st-key-area_"] [data-testid="stPageLink"] a p,
[class*="st-key-area_"] [data-testid="stPageLink"] a span{white-space:normal!important;overflow:visible!important;text-overflow:clip!important}
[class*="st-key-area_"] [data-testid="stPageLink"] a,
.st-key-migas [data-testid="stPageLink"] a{
 background:#1b3a54!important;border:1px solid #3d607a!important;border-radius:12px!important;
 padding:10px 14px!important;margin:0 0 8px!important;transition:all .15s ease}
[class*="st-key-area_"] [data-testid="stPageLink"] a:hover,
.st-key-migas [data-testid="stPageLink"] a:hover{border-color:#59dfd0!important;background:#21486a!important}
[data-testid="stPageLink"] a *{color:#fff!important}
[data-testid="stPageLink"] a span[data-testid="stIconMaterial"]{color:#59dfd0!important}

/* migas de pan en los modulos */
.st-key-migas{margin:14px 0 0}
.st-key-migas [data-testid="stPageLink"] a{margin:0!important;padding:6px 12px!important;display:inline-flex}
.lk-crumb{font-size:.76rem;font-weight:700;letter-spacing:.14em;color:#a7f1e8!important}
.lk-crumb em{font-style:normal;color:#fff!important}

/* selector de idioma: botones Español | English a la derecha */
.stVerticalBlock.st-key-lang_selector{align-items:flex-end!important;margin-top:4px!important}
.st-key-lang_selector [data-testid="stButtonGroup"]{width:auto!important}
.st-key-lang_selector button{min-height:34px!important;padding:4px 16px!important;font-weight:700!important;
 background:#12283e!important;border:1px solid #3d607a!important}
.st-key-lang_selector button[aria-checked="true"],
.st-key-lang_selector button[kind*="Active"]{background:#59dfd0!important;border-color:#59dfd0!important}
.st-key-lang_selector button[aria-checked="true"] *,
.st-key-lang_selector button[kind*="Active"] *{color:#091525!important}

/* tarjetas del inicio: aire interno y altura pareja (sin cortar contenido) */
.st-key-home_areas [data-testid="stColumn"] > div,
.st-key-home_areas [data-testid="stColumn"] [data-testid="stVerticalBlockBorderWrapper"],
.st-key-home_areas [data-testid="stLayoutWrapper"]{height:auto!important}
.st-key-home_areas div[class*="st-key-area_"]{padding:22px 22px 20px!important;min-height:340px!important;
 height:auto!important;overflow:visible!important;box-sizing:border-box}
.st-key-home_areas div[class*="st-key-area_"] [data-testid="stVerticalBlock"]{gap:.55rem!important}
.lk-area-title{white-space:nowrap}
.lk-mini{margin-top:8px;padding:12px 2px 2px}
@media(max-width:760px){.st-key-home_areas div[class*="st-key-area_"]{min-height:0!important}}

/* pagina "proximamente" */
.lk-soon{border:1px dashed #4b6c84;border-radius:20px;padding:34px;margin-top:20px;
 background:linear-gradient(160deg,rgba(27,58,84,.65),rgba(16,34,58,.65))}
.lk-badge{display:inline-block;border-radius:999px;padding:4px 11px;font-size:.7rem;font-weight:800;letter-spacing:.12em;
 background:rgba(241,185,78,.16);border:1px solid #f1b94e;color:#f1b94e!important}
.lk-soon h2{margin:14px 0 8px!important;font-size:1.8rem!important}
.lk-soon ul{margin:12px 0 0 0;padding-left:1.1rem;line-height:1.8}

@media(max-width:760px){
 .lk-hero{padding:24px 18px;border-radius:16px;margin:14px 0 18px}
 .st-key-home_areas [data-testid="stHorizontalBlock"]{flex-direction:column!important;gap:14px!important}
 .st-key-home_areas [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{width:100%!important;flex:1 1 100%!important}
 .lk-area-desc{min-height:0}
 .lk-soon{padding:22px 18px}
}
/* ===== Ajustes generales para celular y tablet (se aplican a todas las paginas) ===== */
/* textos largos: que bajen de linea en vez de salirse o cortarse */
.lk-card,.lk-note,.lk-mini,[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{overflow-wrap:break-word;word-break:normal}
[data-testid="stMetricLabel"] p,[data-testid="stMetricLabel"] div{white-space:normal!important;overflow:visible!important;text-overflow:clip!important}
[data-testid="stMetricDelta"]{flex-wrap:wrap}
[role="radiogroup"]{flex-wrap:wrap!important;row-gap:.45rem}
[data-testid="stTabs"] [role="tablist"]{overflow-x:auto;scrollbar-width:thin}
/* tablet: filas de 3 o mas columnas pasan a 2 por fila */
@media(min-width:641px) and (max-width:1024px){
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)){flex-wrap:wrap!important;row-gap:.8rem}
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3))>[data-testid="stColumn"]{flex:1 1 calc(50% - 1rem)!important;min-width:calc(50% - 1rem)!important;width:calc(50% - 1rem)!important}
}
/* celular: cada columna ocupa el ancho completo (salvo bloques que ya definen su propia grilla, como los KPIs) */
@media(max-width:640px){
 [data-testid="stHorizontalBlock"]{flex-wrap:wrap!important;row-gap:.7rem}
 [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{flex:1 1 100%!important;min-width:100%!important;width:100%!important}
 h1{font-size:1.65rem!important;line-height:1.2!important}
 h2{font-size:1.3rem!important;line-height:1.25!important}
 h3{font-size:1.1rem!important;line-height:1.3!important}
 [data-testid="stMarkdownContainer"] p{font-size:.92rem}
 .stButton button,.stDownloadButton button,.stLinkButton a{white-space:normal!important;min-height:2.6rem}
 [data-testid="stPlotlyChart"]{overflow:hidden}
 html body div[data-testid="stRadio"] div[role="radiogroup"]{flex-wrap:wrap!important;overflow-x:visible!important;row-gap:.5rem!important}
}
</style>'''


def aplicar():
    st.markdown(CSS, unsafe_allow_html=True)
