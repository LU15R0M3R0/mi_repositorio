import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

# ── Configuración de página ──────────────────────────────────────────────────
st.set_page_config(
    page_title="Dashboard Refaccionaria",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Estilos CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Fondo general */
    .stApp { background-color: #0f1117; }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #1a1d27;
        border-right: 1px solid #2e3148;
    }

    /* Tarjetas KPI */
    .kpi-card {
        background: linear-gradient(135deg, #1e2235 0%, #252a40 100%);
        border: 1px solid #2e3148;
        border-radius: 16px;
        padding: 22px 24px;
        text-align: center;
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        transition: transform 0.2s;
    }
    .kpi-card:hover { transform: translateY(-2px); }
    .kpi-icon  { font-size: 2rem; margin-bottom: 6px; }
    .kpi-label { color: #8b93b8; font-size: 0.78rem; font-weight: 600;
                 letter-spacing: 0.12em; text-transform: uppercase; margin-bottom: 6px; }
    .kpi-value { color: #ffffff; font-size: 2rem; font-weight: 800; line-height: 1; }
    .kpi-sub   { color: #4ade80; font-size: 0.8rem; margin-top: 6px; }
    .kpi-sub.warn { color: #fb923c; }

    /* Título */
    h1 { color: #ffffff !important; }
    h2, h3 { color: #c8cde8 !important; }

    /* Divisor */
    hr { border-color: #2e3148; }
</style>
""", unsafe_allow_html=True)

# ── Carga de datos ───────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv("base_datos_realista_refaccionaria_mexicana.csv")
    df["Margen_Unitario"] = df["Precio_Venta"] - df["Precio_Compra"]
    df["Margen_Pct"] = (df["Margen_Unitario"] / df["Precio_Compra"] * 100).round(1)
    df["Valor_Inventario"] = df["Precio_Compra"] * df["Stock"]
    df["Valor_Venta_Total"] = df["Precio_Venta"] * df["Stock"]
    return df

df = load_data()

# ── Sidebar – Filtros ────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://img.icons8.com/fluency/80/car-engine.png", width=60)
    st.markdown("## 🔧 Filtros")
    st.markdown("---")

    sucursales = ["Todas"] + sorted(df["Sucursal"].unique().tolist())
    sel_sucursal = st.selectbox("🏪 Sucursal", sucursales)

    categorias = ["Todas"] + sorted(df["Categoria"].unique().tolist())
    sel_categoria = st.multiselect("📦 Categoría", categorias[1:],
                                   default=categorias[1:])

    precio_min, precio_max = int(df["Precio_Venta"].min()), int(df["Precio_Venta"].max())
    rango_precio = st.slider("💰 Precio Venta (MXN)",
                             precio_min, precio_max,
                             (precio_min, precio_max))

    st.markdown("---")
    st.caption("Dashboard Refaccionaria v1.0")

# ── Aplicar filtros ──────────────────────────────────────────────────────────
dff = df.copy()
if sel_sucursal != "Todas":
    dff = dff[dff["Sucursal"] == sel_sucursal]
if sel_categoria:
    dff = dff[dff["Categoria"].isin(sel_categoria)]
dff = dff[(dff["Precio_Venta"] >= rango_precio[0]) &
          (dff["Precio_Venta"] <= rango_precio[1])]

# ── Encabezado ───────────────────────────────────────────────────────────────
st.markdown("# 🔧 Dashboard Refaccionaria")
st.markdown(f"**{len(dff)} productos** coinciden con los filtros aplicados.")
st.markdown("---")

# ── KPIs ─────────────────────────────────────────────────────────────────────
total_productos  = len(dff)
valor_inventario = dff["Valor_Inventario"].sum()
valor_venta      = dff["Valor_Venta_Total"].sum()
margen_promedio  = dff["Margen_Pct"].mean()
stock_total      = dff["Stock"].sum()
stock_bajo       = (dff["Stock"] < 20).sum()

k1, k2, k3, k4, k5 = st.columns(5)

def kpi(col, icon, label, value, sub, warn=False):
    col.markdown(f"""
    <div class="kpi-card">
      <div class="kpi-icon">{icon}</div>
      <div class="kpi-label">{label}</div>
      <div class="kpi-value">{value}</div>
      <div class="kpi-sub {'warn' if warn else ''}">{sub}</div>
    </div>""", unsafe_allow_html=True)

with k1: kpi(k1, "📦", "Total Productos",  f"{total_productos}",
             f"{len(dff['Categoria'].unique())} categorías")
with k2: kpi(k2, "💵", "Valor Inventario",
             f"${valor_inventario/1_000_000:.2f}M",
             "precio de compra × stock")
with k3: kpi(k3, "🏷️", "Valor Potencial Venta",
             f"${valor_venta/1_000_000:.2f}M",
             f"ganancia ${(valor_venta-valor_inventario)/1000:.0f}K")
with k4: kpi(k4, "📈", "Margen Promedio",
             f"{margen_promedio:.1f}%",
             "sobre precio de compra")
with k5: kpi(k5, "⚠️", "Stock Bajo (<20 uds)",
             f"{stock_bajo}",
             f"de {total_productos} productos", warn=stock_bajo > 0)

st.markdown("<br>", unsafe_allow_html=True)

# ── Fila 1: Gráficas ─────────────────────────────────────────────────────────
col_a, col_b = st.columns([1.2, 1])

COLORS = ["#6366f1","#22d3ee","#4ade80","#fb923c","#f472b6","#facc15"]

with col_a:
    st.markdown("### 💰 Valor de Inventario por Categoría")
    cat_inv = (dff.groupby("Categoria")["Valor_Inventario"]
                  .sum().reset_index()
                  .sort_values("Valor_Inventario", ascending=False))
    fig1 = px.bar(cat_inv, x="Categoria", y="Valor_Inventario",
                  color="Categoria", color_discrete_sequence=COLORS,
                  text_auto=".2s")
    fig1.update_layout(
        plot_bgcolor="#1e2235", paper_bgcolor="#1e2235",
        font_color="#c8cde8", showlegend=False,
        xaxis=dict(gridcolor="#2e3148"),
        yaxis=dict(gridcolor="#2e3148", title="MXN"),
        margin=dict(t=20, b=20)
    )
    fig1.update_traces(textfont_size=11, textposition="outside")
    st.plotly_chart(fig1, use_container_width=True)

with col_b:
    st.markdown("### 🏪 Productos por Sucursal")
    suc_count = dff["Sucursal"].value_counts().reset_index()
    suc_count.columns = ["Sucursal", "Productos"]
    fig2 = px.pie(suc_count, names="Sucursal", values="Productos",
                  color_discrete_sequence=COLORS, hole=0.5)
    fig2.update_layout(
        plot_bgcolor="#1e2235", paper_bgcolor="#1e2235",
        font_color="#c8cde8",
        legend=dict(bgcolor="#1e2235"),
        margin=dict(t=20, b=20)
    )
    st.plotly_chart(fig2, use_container_width=True)

# ── Fila 2 ───────────────────────────────────────────────────────────────────
col_c, col_d = st.columns([1, 1])

with col_c:
    st.markdown("### 📊 Margen % por Categoría")
    cat_margen = (dff.groupby("Categoria")["Margen_Pct"]
                     .mean().reset_index()
                     .sort_values("Margen_Pct"))
    fig3 = px.bar(cat_margen, x="Margen_Pct", y="Categoria",
                  orientation="h", color="Margen_Pct",
                  color_continuous_scale=["#6366f1","#22d3ee","#4ade80"],
                  text_auto=".1f")
    fig3.update_layout(
        plot_bgcolor="#1e2235", paper_bgcolor="#1e2235",
        font_color="#c8cde8", showlegend=False,
        xaxis=dict(gridcolor="#2e3148", title="Margen %"),
        yaxis=dict(gridcolor="#2e3148"),
        coloraxis_showscale=False,
        margin=dict(t=20, b=20)
    )
    st.plotly_chart(fig3, use_container_width=True)

with col_d:
    st.markdown("### 📦 Distribución de Stock por Sucursal")
    fig4 = px.box(dff, x="Sucursal", y="Stock",
                  color="Sucursal", color_discrete_sequence=COLORS)
    fig4.update_layout(
        plot_bgcolor="#1e2235", paper_bgcolor="#1e2235",
        font_color="#c8cde8", showlegend=False,
        xaxis=dict(gridcolor="#2e3148"),
        yaxis=dict(gridcolor="#2e3148"),
        margin=dict(t=20, b=20)
    )
    st.plotly_chart(fig4, use_container_width=True)

# ── Fila 3: Scatter precio vs margen ─────────────────────────────────────────
st.markdown("### 🔍 Precio de Venta vs Margen Unitario (por Categoría)")
fig5 = px.scatter(dff, x="Precio_Venta", y="Margen_Unitario",
                  color="Categoria", size="Stock",
                  hover_data=["Producto", "Marca", "Sucursal"],
                  color_discrete_sequence=COLORS, opacity=0.85)
fig5.update_layout(
    plot_bgcolor="#1e2235", paper_bgcolor="#1e2235",
    font_color="#c8cde8",
    xaxis=dict(gridcolor="#2e3148", title="Precio Venta (MXN)"),
    yaxis=dict(gridcolor="#2e3148", title="Margen Unitario (MXN)"),
    legend=dict(bgcolor="#1e2235"),
    margin=dict(t=20, b=20)
)
st.plotly_chart(fig5, use_container_width=True)

# ── Tabla: Top 10 productos por valor inventario ──────────────────────────────
st.markdown("### 🏆 Top 10 Productos – Mayor Valor en Inventario")
top10 = (dff.sort_values("Valor_Inventario", ascending=False)
            .head(10)
            [["Producto","Categoria","Marca","Sucursal",
              "Precio_Compra","Precio_Venta","Stock",
              "Margen_Pct","Valor_Inventario"]]
            .reset_index(drop=True))
top10.index += 1
top10.columns = ["Producto","Categoría","Marca","Sucursal",
                 "P. Compra","P. Venta","Stock","Margen %","Valor Inv."]

st.dataframe(
    top10.style
         .format({"P. Compra": "${:,.0f}", "P. Venta": "${:,.0f}",
                  "Valor Inv.": "${:,.0f}", "Margen %": "{:.1f}%"})
         .background_gradient(subset=["Valor Inv."], cmap="Blues"),
    use_container_width=True,
    height=380
)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.caption("🔧 Dashboard generado con Streamlit + Plotly · Datos de refaccionaria mexicana")