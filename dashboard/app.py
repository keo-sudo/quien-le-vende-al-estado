import os
import re
import html
from pathlib import Path
import pandas as pd
import psycopg
import streamlit as st
import altair as alt
import duckdb

DSN = os.getenv("DATABASE_URL", "postgresql://compras:compras@localhost:5433/compras")
M = "analytics_marts"

AUTOR = "Renzo Zavala Trejo"
GITHUB = "https://github.com/keo-sudo"
LINKEDIN = ""  # pega aquí la URL de tu perfil de LinkedIn

# Paleta: azul marino profundo, celeste como color principal, ámbar como acento
FONDO, TARJETA, BORDE, REJILLA = "#0A0C10", "#13161D", "#222733", "#1C212B"
TEXTO, SUAVE, TENUE = "#E6EEF5", "#C9D6E2", "#8AA0B4"
CIELO, AMBAR, ROSA, VERDE = "#38BDF8", "#F5A524", "#F43F5E", "#34D399"
NIVELES = {"alto": ROSA, "medio": AMBAR, "bajo": CIELO}

st.set_page_config(page_title="Observatorio de compras públicas", page_icon="🔎", layout="wide", initial_sidebar_state="auto")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&display=swap');
.stApp {
  font-family: 'Geist', sans-serif;
  background: radial-gradient(1100px 520px at 72% -8%, rgba(56,189,248,.05), transparent 60%), #0A0C10;
}
header[data-testid="stHeader"] { background: transparent; }
.stAppDeployButton { display: none; }
.block-container, [data-testid="stMainBlockContainer"] { padding-top: 3.25rem !important; padding-bottom: 1.2rem !important; max-width: 1320px; }
[data-testid="stSidebarContent"] { padding-top: 1.75rem; }
[data-testid="stSidebarUserContent"] { padding: 0 1rem 1rem !important; }
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: .3rem; }
[class*="st-key-nav_"] button { border: none; background: transparent; color: #C9D6E2; border-radius: 10px;
  padding: .55rem .8rem; min-height: 0; box-shadow: none; }
[class*="st-key-nav_"] button > div { justify-content: flex-start; width: 100%; gap: .6rem; }
[class*="st-key-nav_"] button p { font-size: .95rem; font-weight: 500; }
[class*="st-key-nav_"] button:hover { background: #1A1E27; color: #FFFFFF; border: none; }
[class*="st-key-nav_"] button:focus-visible { outline: 2px solid #38BDF8; outline-offset: 1px; }
[class*="st-key-nav_"] button[data-testid="stBaseButton-primary"] { background: #1A2230; color: #FFFFFF;
  box-shadow: inset 3px 0 0 #38BDF8; }
[class*="st-key-nav_"] button[data-testid="stBaseButton-primary"] span { color: #38BDF8; }
.separador { height: 1px; background: #1B1F28; margin: 1.2rem 0 .9rem; }

/* Panel lateral */
section[data-testid="stSidebar"] { background: #0D1016; border-right: 1px solid #1B1F28; }
/* Escritorio: fijo de 240 px, sin botones. Celular: desplegable con los botones de Streamlit */
@media (min-width: 769px) {
  section[data-testid="stSidebar"] { width: 240px !important; min-width: 240px !important; max-width: 240px !important;
    transform: none !important; margin-left: 0 !important; visibility: visible !important; }
  [data-testid="stSidebarHeader"], [data-testid="stSidebarCollapseButton"], [data-testid="stExpandSidebarButton"] {
    display: none !important; }
  [data-testid="stSidebarContent"] { padding-left: 0 !important; padding-right: 0 !important; }
  section[data-testid="stSidebar"] .marca { gap: .65rem; }
  section[data-testid="stSidebar"] .marca-logo { width: 40px; height: 40px; }
  section[data-testid="stSidebar"] .marca-nombre { font-size: 1.08rem; }
}
@media (max-width: 768px) {
  [data-testid="stSidebarCollapseButton"] { display: flex !important; visibility: visible !important; }
}
section[data-testid="stSidebar"] [style*="col-resize"], [data-testid="stSidebarResizeHandle"] {
  display: none !important; pointer-events: none !important; }
.marca { display: flex; align-items: center; gap: .85rem; margin: 0 0 1.8rem; }
.marca-logo { width: 46px; height: 46px; border-radius: 12px; flex-shrink: 0; display: grid; place-items: center;
  background: linear-gradient(135deg, #38BDF8, #2563EB); color: #0D1016; font-weight: 700; font-size: 1.1rem; }
.marca-nombre { font-weight: 700; color: #FFFFFF; font-size: 1.22rem; line-height: 1.15; letter-spacing: -.01em; }
.marca-sub { color: #8AA0B4; font-size: .8rem; margin-top: .2rem; }
section[data-testid="stSidebar"] [role="radiogroup"] { gap: 4px; }
section[data-testid="stSidebar"] [role="radiogroup"] label {
  width: 100%; padding: .55rem .8rem; border-radius: 10px; margin: 0; transition: background .15s; }
section[data-testid="stSidebar"] [role="radiogroup"] label > div:first-of-type { display: none; }
[data-testid="stSidebarHeader"] { padding: .6rem 1rem 0; height: auto; min-height: 0; }
[data-testid="stSidebarUserContent"] { padding-top: 0 !important; }
section[data-testid="stSidebar"] [role="radiogroup"] label p { color: #C9D6E2; font-weight: 500; }
section[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: #1A1E27; }
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background: #1A2230; box-shadow: inset 2px 0 0 #38BDF8; }
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color: #FFFFFF; }
.lateral-pie { position: fixed; bottom: 1.5rem; left: 1rem; width: 208px; color: #8AA0B4;
  font-size: .78rem; line-height: 1.5; padding-top: .9rem; border-top: 1px solid #1B1F28; }

/* Encabezado */
.encabezado { display: flex; justify-content: space-between; align-items: flex-end; gap: 1rem;
  margin-bottom: 1.4rem; flex-wrap: wrap; }
.encabezado h1 { font-size: 1.9rem; font-weight: 700; color: #E6EEF5; margin: 0; padding: 0; letter-spacing: -.02em; }
.encabezado p { color: #8AA0B4; margin: .3rem 0 0; font-size: .98rem; max-width: 70ch; }
.chip { display: inline-flex; align-items: center; gap: .5rem; padding: .4rem .8rem; border-radius: 999px;
  border: 1px solid #222733; background: #13161D; color: #C9D6E2; font-size: .82rem; white-space: nowrap; }
.chip i { width: 8px; height: 8px; border-radius: 50%; background: #34D399; box-shadow: 0 0 8px #34D399; }

/* Indicadores */
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 14px; }
.kpi { background: #13161D; border: 1px solid #222733; border-radius: 16px; padding: 1.1rem 1.2rem;
  min-width: 0; container-type: inline-size; }
.kpi-top { display: flex; align-items: center; gap: .65rem; color: #8AA0B4; font-size: .88rem; }
.ico { width: 34px; height: 34px; border-radius: 10px; display: grid; place-items: center;
  background: rgba(56,189,248,.10); border: 1px solid rgba(56,189,248,.22); color: #38BDF8; }
.ico svg { width: 17px; height: 17px; }
.kpi.alerta .ico { background: rgba(244,63,94,.10); border-color: rgba(244,63,94,.25); color: #F43F5E; }
.kpi-valor { font-size: clamp(1.1rem, 13cqi, 1.85rem); white-space: nowrap; font-weight: 700; color: #E6EEF5; margin-top: .75rem;
  letter-spacing: -.02em; font-variant-numeric: tabular-nums; }
.kpi-pie { color: #8AA0B4; font-size: .82rem; margin-top: .2rem; }
.kpi-pie b { color: #38BDF8; font-weight: 600; }
.kpi.alerta .kpi-pie b { color: #F43F5E; }

/* Tarjetas */
[class*="st-key-card"] { background: #13161D; border: 1px solid #222733; border-radius: 16px;
  padding: 1.1rem 1.25rem 1rem; }
.card-titulo { font-weight: 600; color: #E6EEF5; font-size: 1rem; }
.card-sub { color: #8AA0B4; font-size: .82rem; margin: .1rem 0 .6rem; }

/* Lista de alertas recientes */
.fila { display: grid; grid-template-columns: 1fr auto; gap: .75rem; padding: .7rem 0;
  border-top: 1px solid #1C212B; align-items: center; }
.fila:first-of-type { border-top: none; }
.fila-prov { color: #E6EEF5; font-weight: 500; font-size: .9rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.fila-ent { color: #8AA0B4; font-size: .8rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.fila-der { text-align: right; }
.fila-monto { color: #C9D6E2; font-size: .85rem; font-variant-numeric: tabular-nums; }
.badge { display: inline-block; margin-top: .2rem; padding: .1rem .5rem; border-radius: 6px; font-size: .75rem;
  font-weight: 600; background: rgba(244,63,94,.12); color: #F43F5E; border: 1px solid rgba(244,63,94,.25); }


/* Pie de página */
.pie { margin-top: 2.2rem; padding: 1.4rem 0 .5rem; border-top: 1px solid #1C212B;
  display: grid; grid-template-columns: 1fr 1.7fr 1fr; gap: 2rem; }
.pie h4 { color: #8AA0B4; font-size: .8rem; font-weight: 500; margin: 0 0 .6rem; padding: 0; }
.autor { color: #FFFFFF; font-size: 1.05rem; font-weight: 600; }
.autor-rol { color: #8AA0B4; font-size: .85rem; margin: .15rem 0 .8rem; }
.enlaces a { display: inline-flex; align-items: center; gap: .4rem; margin-right: .5rem; padding: .35rem .75rem;
  border-radius: 8px; border: 1px solid #222733; background: #13161D; color: #E6EEF5 !important;
  text-decoration: none; font-size: .82rem; }
.enlaces a:hover { border-color: #38BDF8; }
.enlaces svg { width: 15px; height: 15px; }
.flujo { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
.paso { padding: .45rem .65rem; border-radius: 8px; background: #13161D; border: 1px solid #222733;
  color: #C9D6E2; font-size: .8rem; }
.paso small { display: block; color: #8AA0B4; font-size: .7rem; }
.paso b { color: #38BDF8; font-weight: 600; margin-right: .35rem; }
.pie p { color: #8AA0B4; font-size: .8rem; line-height: 1.55; margin: 0 0 .5rem; }
@media (max-width: 1100px) { .kpis { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 900px) { .pie { grid-template-columns: 1fr; } }
@media (max-width: 768px) { .kpis { grid-template-columns: 1fr; } }
</style>
""", unsafe_allow_html=True)

ICONOS = {
    "monto": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="8" r="6"/><path d="M18.09 10.37A6 6 0 1 1 10.34 18"/><path d="M7 6h1v4"/></svg>',
    "doc": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M8 13h8M8 17h5"/></svg>',
    "empresa": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="2"/><path d="M9 22v-4h6v4M8 6h.01M16 6h.01M12 6h.01M12 10h.01M12 14h.01M16 10h.01M16 14h.01M8 10h.01M8 14h.01"/></svg>',
    "alerta": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4M12 17h.01"/></svg>',
}

PUBLICADO = Path(__file__).resolve().parent.parent / "publicado"
TABLAS = ["dim_proveedor", "dim_entidad", "fct_adjudicaciones", "riesgo_adjudicaciones"]


@st.cache_resource
def fuente():
    """PostgreSQL si está disponible (local / Docker); si no, los Parquet publicados (web)."""
    if os.getenv("FUENTE"):
        return os.getenv("FUENTE")
    try:
        psycopg.connect(DSN, connect_timeout=3).close()
        return "postgres"
    except Exception:
        return "parquet"


@st.cache_resource
def duck():
    con = duckdb.connect()
    con.execute(f"create schema {M}")
    for t in TABLAS:
        con.execute(f"create view {M}.{t} as select * from read_parquet('{(PUBLICADO / f'{t}.parquet').as_posix()}')")
    return con


@st.cache_data(ttl=3600)
def q(sql, params=None):
    if fuente() == "postgres":
        with psycopg.connect(DSN) as conn:
            cur = conn.execute(sql, params or {})
            return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
    cur = duck().cursor()
    sql = re.sub(r"%\((\w+)\)s", r"$\1", sql)
    return (cur.execute(sql, params) if params else cur.execute(sql)).df()


def fecha_datos():
    if fuente() == "postgres":
        return q("select to_char(max(cargado_en), 'DD/MM/YYYY') as d from raw.releases").iloc[0].d
    return pd.read_parquet(PUBLICADO / "meta.parquet").iloc[0].d

def millones(x):
    return f"S/ {float(x or 0) / 1e6:,.1f} M"

def oscuro(chart):
    return (chart.configure(background="transparent", font="Geist")
                 .configure_axis(labelColor=TENUE, titleColor=TENUE, gridColor=REJILLA, domainColor=BORDE,
                                 tickColor=BORDE, labelFontSize=11, titleFontSize=11, titleFontWeight=500)
                 .configure_legend(labelColor=SUAVE, titleColor=TENUE, labelFontSize=12)
                 .configure_view(strokeWidth=0))

def tarjeta_titulo(titulo, sub=""):
    st.markdown(f'<div class="card-titulo">{titulo}</div><div class="card-sub">{sub}</div>', unsafe_allow_html=True)

def encabezado(titulo, texto, fecha):
    st.markdown(f"""<div class="encabezado"><div><h1>{titulo}</h1><p>{texto}</p></div>
        <span class="chip"><i></i>Datos actualizados al {fecha}</span></div>""", unsafe_allow_html=True)

def barras(df, etiqueta, extra, color=CIELO):
    df = df.assign(monto=df.monto.astype(float) / 1e6)
    chart = (alt.Chart(df).mark_bar(color=color, cornerRadiusEnd=4, height=16)
             .encode(x=alt.X("monto:Q", title="Millones de soles"),
                     y=alt.Y(f"{etiqueta}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=260)),
                     tooltip=extra + [alt.Tooltip("monto:Q", title="Millones de S/", format=",.1f")])
             .properties(height=max(260, 30 * len(df))))
    return oscuro(chart)

# ---------------- Panel lateral ----------------
st.sidebar.markdown("""<div class="marca"><div class="marca-logo">Q</div>
  <div><div class="marca-nombre">¿Quién le vende<br>al Estado?</div>
  <div class="marca-sub">Observatorio de compras públicas</div></div></div>""", unsafe_allow_html=True)
SECCIONES = {"Resumen": ":material/space_dashboard:", "Proveedores": ":material/apartment:",
             "Alertas": ":material/warning:", "Buscar proveedor": ":material/search:"}
if "vista" not in st.session_state:
    st.session_state.vista = "Resumen"
for nombre, icono in SECCIONES.items():
    activo = st.session_state.vista == nombre
    if st.sidebar.button(nombre, icon=icono, key=f"nav_{nombre.split()[0]}", use_container_width=True,
                         type="primary" if activo else "secondary"):
        st.session_state.vista = nombre
        st.rerun()
vista = st.session_state.vista
anios = q(f"select distinct extract(year from fecha_adjudicacion)::int as anio "
          f"from {M}.fct_adjudicaciones where fecha_adjudicacion is not null order by 1")
st.sidebar.markdown('<div class="separador"></div>', unsafe_allow_html=True)
anio = st.sidebar.selectbox("Año de adjudicación", ["Todos los años"] + anios.anio.tolist())
st.sidebar.markdown("""<div class="lateral-pie">Las alertas son señales para revisar, no acusaciones.
</div>""", unsafe_allow_html=True)

filtro = "" if anio == "Todos los años" else f"and extract(year from f.fecha_adjudicacion) = {int(anio)}"
fecha = fecha_datos()

# ---------------- Resumen ----------------
if vista == "Resumen":
    encabezado("Resumen general",
               "Quién le vende al Estado peruano, cuánto recibe y qué adjudicaciones conviene revisar.", fecha)

    k = q(f"""select sum(monto_adjudicado) as monto, count(*) as n,
                     count(distinct proveedor_id) as prov, count(distinct entidad_id) as ent,
                     avg((num_postores = 1)::int) as unico
              from {M}.fct_adjudicaciones f where true {filtro}""").iloc[0]
    niv = q(f"""select nivel_riesgo as nivel, count(*) as n from {M}.riesgo_adjudicaciones f
                where true {filtro} group by 1""")
    alto = int(niv.loc[niv.nivel == "alto", "n"].sum())
    total = int(niv.n.sum()) or 1

    st.markdown(f"""<div class="kpis">
      <div class="kpi"><div class="kpi-top"><span class="ico">{ICONOS['monto']}</span>Monto adjudicado</div>
        <div class="kpi-valor">S/ {float(k.monto or 0) / 1e6:,.0f} M</div>
        <div class="kpi-pie">en <b>{int(k.ent):,}</b> entidades públicas</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico">{ICONOS['doc']}</span>Adjudicaciones</div>
        <div class="kpi-valor">{int(k.n):,}</div>
        <div class="kpi-pie"><b>{float(k.unico or 0) * 100:.0f}%</b> con un solo postor</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico">{ICONOS['empresa']}</span>Proveedores</div>
        <div class="kpi-valor">{int(k.prov):,}</div>
        <div class="kpi-pie">empresas, consorcios y extranjeros</div></div>
      <div class="kpi alerta"><div class="kpi-top"><span class="ico">{ICONOS['alerta']}</span>Riesgo alto</div>
        <div class="kpi-valor">{alto:,}</div>
        <div class="kpi-pie"><b>{alto / total * 100:.1f}%</b> de las adjudicaciones</div></div>
    </div>""", unsafe_allow_html=True)

    c1, c2 = st.columns([2, 1], gap="small")
    with c1:
        with st.container(key="card_mes"):
            tarjeta_titulo("Monto adjudicado por mes", "Millones de soles")
            mes = q(f"""select date_trunc('month', fecha_adjudicacion)::date as mes,
                               sum(monto_adjudicado) as monto
                        from {M}.fct_adjudicaciones f where fecha_adjudicacion is not null {filtro}
                        group by 1 order by 1""")
            mes = mes.assign(monto=mes.monto.astype(float) / 1e6)
            degradado = alt.Gradient(gradient="linear", x1=1, x2=1, y1=1, y2=0,
                                     stops=[alt.GradientStop(color="rgba(56,189,248,0)", offset=0),
                                            alt.GradientStop(color="rgba(56,189,248,.40)", offset=1)])
            area = (alt.Chart(mes).mark_area(color=degradado, interpolate="monotone",
                                             line={"color": CIELO, "strokeWidth": 2})
                    .encode(x=alt.X("mes:T", title=None, axis=alt.Axis(format="%b %y", grid=False)),
                            y=alt.Y("monto:Q", title=None),
                            tooltip=[alt.Tooltip("mes:T", title="Mes", format="%B %Y"),
                                     alt.Tooltip("monto:Q", title="Millones de S/", format=",.1f")])
                    .properties(height=300))
            st.altair_chart(oscuro(area), theme=None, use_container_width=True)
    with c2:
        with st.container(key="card_niveles"):
            tarjeta_titulo("Adjudicaciones por nivel de riesgo", "Reglas + machine learning")
            niv["orden"] = niv.nivel.map({"alto": 0, "medio": 1, "bajo": 2})
            arco = (alt.Chart(niv).mark_arc(innerRadius=alt.expr("min(104, width / 2 - 4) * .69"),
                                                outerRadius=alt.expr("min(104, width / 2 - 4)"),
                                                cornerRadius=4, padAngle=.02)
                    .encode(theta=alt.Theta("n:Q", stack=True),
                            order=alt.Order("orden:Q"),
                            color=alt.Color("nivel:N", title=None,
                                            scale=alt.Scale(domain=list(NIVELES), range=list(NIVELES.values())),
                                            legend=alt.Legend(orient="bottom", direction="horizontal")),
                            tooltip=[alt.Tooltip("nivel:N", title="Nivel"), alt.Tooltip("n:Q", title="Casos", format=",")]))
            centro = (alt.Chart(pd.DataFrame({"t": [f"{total:,}"]}))
                      .mark_text(fontSize=alt.expr("min(24, width / 8)"), fontWeight=700, color=TEXTO).encode(text="t:N"))
            st.altair_chart(oscuro(alt.layer(arco, centro).properties(height=300)),
                            theme=None, use_container_width=True)

    c3, c4 = st.columns([1, 1], gap="small")
    with c3:
        with st.container(key="card_top"):
            tarjeta_titulo("Proveedores que más recibieron", "Top 10 por monto adjudicado")
            top = q(f"""select d.proveedor_nombre as proveedor, d.ruc, count(*) as adjudicaciones,
                               sum(f.monto_adjudicado) as monto
                        from {M}.fct_adjudicaciones f join {M}.dim_proveedor d using (proveedor_id)
                        where true {filtro} group by f.proveedor_id, 1, 2 order by monto desc nulls last limit 10""")
            # Hay consorcios distintos con el mismo nombre: se numeran para no sumarlos en una sola barra
            rep = top.groupby("proveedor").cumcount()
            top["proveedor"] = top.proveedor.where(rep == 0, top.proveedor + " (" + (rep + 1).astype(str) + ")")
            st.altair_chart(barras(top, "proveedor", ["proveedor", "ruc", "adjudicaciones"]),
                            theme=None, use_container_width=True)
    with c4:
        with st.container(key="card_recientes"):
            tarjeta_titulo("Alertas recientes de riesgo alto", "Las 8 adjudicaciones más recientes")
            rec = q(f"""select d.proveedor_nombre, e.entidad_nombre, f.monto_adjudicado, f.riesgo,
                               f.fecha_adjudicacion
                        from {M}.riesgo_adjudicaciones f
                        join {M}.dim_proveedor d using (proveedor_id)
                        join {M}.dim_entidad e using (entidad_id)
                        where f.nivel_riesgo = 'alto' and f.fecha_adjudicacion is not null {filtro}
                        order by f.fecha_adjudicacion desc, f.riesgo desc limit 8""")
            filas = "".join(
                f"""<div class="fila"><div style="min-width:0">
                      <div class="fila-prov">{html.escape(str(r.proveedor_nombre))}</div>
                      <div class="fila-ent">{html.escape(str(r.entidad_nombre))} · {r.fecha_adjudicacion:%d/%m/%Y}</div></div>
                    <div class="fila-der"><div class="fila-monto">{millones(r.monto_adjudicado)}</div>
                      <span class="badge">{float(r.riesgo):.0f} pts</span></div></div>"""
                for r in rec.itertuples())
            st.markdown(filas or '<p class="card-sub">No hay alertas de riesgo alto en este periodo.</p>',
                        unsafe_allow_html=True)

    with st.container(key="card_regiones"):
        tarjeta_titulo("Monto adjudicado por departamento", "Según la ubicación de la entidad compradora")
        reg = q(f"""select coalesce(e.departamento, 'Sin dato') as departamento, sum(f.monto_adjudicado) as monto
                    from {M}.fct_adjudicaciones f join {M}.dim_entidad e using (entidad_id)
                    where true {filtro} group by 1 order by monto desc nulls last""")
        st.altair_chart(barras(reg, "departamento", ["departamento"], color="#2DD4BF"),
                        theme=None, use_container_width=True)

# ---------------- Proveedores ----------------
elif vista == "Proveedores":
    encabezado("Proveedores", "Las 50 empresas, consorcios y proveedores extranjeros que más recibieron.", fecha)
    with st.container(key="card_ranking"):
        rank = q(f"""select d.proveedor_nombre as proveedor, d.ruc, d.tipo_proveedor as tipo,
                            count(*) as adjudicaciones, count(distinct f.entidad_id) as entidades,
                            sum(f.monto_adjudicado) as monto
                     from {M}.fct_adjudicaciones f join {M}.dim_proveedor d using (proveedor_id)
                     where true {filtro} group by f.proveedor_id, 1, 2, 3 order by monto desc nulls last limit 50""")
        st.dataframe(rank, use_container_width=True, hide_index=True, height=620, column_config={
            "proveedor": st.column_config.TextColumn("Proveedor", width="large"),
            "ruc": "RUC", "tipo": "Tipo", "adjudicaciones": "Adjudicaciones", "entidades": "Entidades",
            "monto": st.column_config.NumberColumn("Monto (S/)", format="%,.0f")})

# ---------------- Alertas ----------------
elif vista == "Alertas":
    encabezado("Alertas", "Adjudicaciones con señales de riesgo, ordenadas de mayor a menor puntaje.", fecha)
    REGLAS = {"Único postor": "r_unico_postor", "Proveedor nuevo con monto alto": "r_proveedor_nuevo",
              "Posible fraccionamiento": "r_fraccionamiento", "Monto casi igual al estimado": "r_monto_igual_estimado"}
    with st.container(key="card_alertas"):
        a1, a2 = st.columns([1, 2])
        nivel = a1.radio("Nivel de riesgo", ["alto", "medio"], horizontal=True)
        elegidas = a2.multiselect("Solo las que cumplen estas reglas", list(REGLAS))
        extra = "".join(f" and f.{REGLAS[r]}" for r in elegidas)
        al = q(f"""select f.riesgo, d.proveedor_nombre as proveedor, e.entidad_nombre as entidad,
                          f.monto_adjudicado, f.fecha_adjudicacion,
                          f.r_unico_postor, f.r_proveedor_nuevo, f.r_fraccionamiento,
                          f.r_monto_igual_estimado, f.puntaje_ml, f.ocid
                   from {M}.riesgo_adjudicaciones f
                   join {M}.dim_proveedor d using (proveedor_id)
                   join {M}.dim_entidad e using (entidad_id)
                   where f.nivel_riesgo = %(n)s {filtro} {extra}
                   order by f.riesgo desc limit 300""", {"n": nivel})
        st.caption(f"{len(al):,} resultados (máximo 300)")
        st.dataframe(al, use_container_width=True, hide_index=True, height=560, column_config={
            "riesgo": st.column_config.ProgressColumn("Riesgo", min_value=0, max_value=100, format="%.0f"),
            "proveedor": "Proveedor", "entidad": "Entidad",
            "monto_adjudicado": st.column_config.NumberColumn("Monto (S/)", format="%,.0f"),
            "fecha_adjudicacion": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
            "r_unico_postor": "Único postor", "r_proveedor_nuevo": "Proveedor nuevo",
            "r_fraccionamiento": "Fraccionamiento", "r_monto_igual_estimado": "Monto ≈ estimado",
            "puntaje_ml": st.column_config.NumberColumn("Rareza ML", format="%.0f"), "ocid": "OCID"})
    with st.expander("Cómo se calcula el riesgo"):
        st.markdown("""
- **Reglas (60%)**: único postor (30), proveedor nuevo con monto alto (30),
  posible fraccionamiento (25) y monto casi igual al estimado (15).
- **Machine learning (40%)**: un Isolation Forest mide qué tan inusual es cada adjudicación
  frente al resto (monto, postores, concentración del gasto y tiempos).
- **Alto** desde 60 puntos, **medio** desde 35. Son señales para revisar, no acusaciones.
""")

# ---------------- Buscar ----------------
else:
    encabezado("Buscar proveedor", "Revisa a qué entidades le vende una empresa y cuánto recibió.", fecha)
    with st.container(key="card_buscar"):
        texto = st.text_input("Nombre o RUC", placeholder="Escribe al menos 3 caracteres")
        if len(texto) >= 3:
            res = q(f"""select proveedor_id, proveedor_nombre, num_procesos_ganados
                        from {M}.dim_proveedor where proveedor_nombre ilike %(p)s or ruc = %(t)s
                        order by num_procesos_ganados desc limit 20""", {"p": f"%{texto}%", "t": texto})
            if res.empty:
                st.info("No hay proveedores con ese nombre o RUC. Prueba con otra parte del nombre.")
            else:
                nombres = res.set_index("proveedor_id").proveedor_nombre
                elegido = st.selectbox("Proveedor", res.proveedor_id, format_func=lambda i: nombres[i])
                ent = q(f"""select e.entidad_nombre as entidad, e.departamento, count(*) as adjudicaciones,
                                   sum(f.monto_adjudicado) as monto
                            from {M}.fct_adjudicaciones f join {M}.dim_entidad e using (entidad_id)
                            where f.proveedor_id = %(id)s {filtro}
                            group by 1, 2 order by monto desc nulls last""", {"id": elegido})
                riesgo = q(f"""select count(*) filter (where nivel_riesgo = 'alto') as alto
                               from {M}.riesgo_adjudicaciones f where proveedor_id = %(id)s {filtro}""",
                           {"id": elegido}).iloc[0].alto
                st.markdown(f"""<div class="kpis" style="margin-top:1rem">
                  <div class="kpi"><div class="kpi-top"><span class="ico">{ICONOS['monto']}</span>Total recibido</div>
                    <div class="kpi-valor">{millones(ent.monto.astype(float).sum())}</div></div>
                  <div class="kpi"><div class="kpi-top"><span class="ico">{ICONOS['empresa']}</span>Entidades</div>
                    <div class="kpi-valor">{len(ent):,}</div></div>
                  <div class="kpi"><div class="kpi-top"><span class="ico">{ICONOS['doc']}</span>Adjudicaciones</div>
                    <div class="kpi-valor">{int(ent.adjudicaciones.sum()):,}</div></div>
                  <div class="kpi alerta"><div class="kpi-top"><span class="ico">{ICONOS['alerta']}</span>Riesgo alto</div>
                    <div class="kpi-valor">{int(riesgo):,}</div></div>
                </div>""", unsafe_allow_html=True)
                st.dataframe(ent, use_container_width=True, hide_index=True, column_config={
                    "entidad": st.column_config.TextColumn("Entidad", width="large"),
                    "departamento": "Departamento", "adjudicaciones": "Adjudicaciones",
                    "monto": st.column_config.NumberColumn("Monto (S/)", format="%,.0f")})

# ---------------- Pie de página ----------------
GH_ICO = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 .5a12 12 0 0 0-3.8 23.4c.6.1.8-.3.8-.6v-2c-3.3.7-4-1.6-4-1.6-.6-1.4-1.4-1.8-1.4-1.8-1.1-.7.1-.7.1-.7 1.2.1 1.8 1.2 1.8 1.2 1.1 1.8 2.8 1.3 3.5 1 .1-.8.4-1.3.8-1.6-2.7-.3-5.5-1.3-5.5-6 0-1.3.5-2.4 1.2-3.2-.1-.3-.5-1.5.1-3.2 0 0 1-.3 3.3 1.2a11.5 11.5 0 0 1 6 0C17.3 4.7 18.3 5 18.3 5c.6 1.7.2 2.9.1 3.2.8.8 1.2 1.9 1.2 3.2 0 4.6-2.8 5.6-5.5 5.9.4.4.8 1.1.8 2.2v3.3c0 .3.2.7.8.6A12 12 0 0 0 12 .5z"/></svg>'
LI_ICO = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56v11.45zM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"/></svg>'
enlaces = f'<a href="{GITHUB}" target="_blank">{GH_ICO}GitHub</a>'
if LINKEDIN:
    enlaces += f'<a href="{LINKEDIN}" target="_blank">{LI_ICO}LinkedIn</a>'
PASOS = [("Datos OCDS", "OECE / SEACE"), ("ETL Python", "descarga incremental"), ("PostgreSQL", "Docker"),
         ("dbt", "modelos y 12 tests"), ("Reglas + ML", "Isolation Forest"), ("FastAPI + Streamlit", "API y dashboard")]
flujo = "".join(f'<span class="paso"><b>{i}</b>{a}<small>{b}</small></span>' for i, (a, b) in enumerate(PASOS, 1))
st.markdown(f"""<div class="pie">
  <div><h4>Autor</h4><div class="autor">{AUTOR}</div>
    <div class="autor-rol">Proyecto de portafolio en ingeniería y análisis de datos</div>
    <div class="enlaces">{enlaces}</div></div>
  <div><h4>Cómo está construido</h4><div class="flujo">{flujo}</div></div>
  <div><h4>Fuente y licencia</h4>
    <p>Portal de Contrataciones Abiertas del OECE (SEACE, estándar OCDS), licencia CC BY 4.0.
       Datos actualizados al {fecha}.</p>
    <p>Las alertas son señales para revisar, no acusaciones.</p></div>
</div>""", unsafe_allow_html=True)
