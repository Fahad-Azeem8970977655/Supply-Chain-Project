"""
app.py  –  PakMart Foods | Advanced Supply Chain OTIF Dashboard
Run:  streamlit run app.py
"""
import os, sys, importlib.util
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

st.set_page_config(
    page_title="PakMart Foods | Advanced Supply Chain",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

from data_loader import load_raw, apply_filters, PALETTE

@st.cache_data(show_spinner="Loading data…")
def get_data():
    return load_raw()

df_raw = get_data()

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');
*, html, body { font-family: 'Plus Jakarta Sans', sans-serif !important; }

[data-testid="stSidebar"] {
    background: linear-gradient(160deg,#060F1C 0%,#0B1E33 55%,#0D2645 100%) !important;
    border-right: 1px solid #142035;
}
[data-testid="stSidebar"] > div { padding-top: 0 !important; }
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] div { color: #C8D8E8 !important; }
[data-testid="stSidebar"] .stMultiSelect [data-baseweb="tag"] { background:#1B4F72 !important; }
[data-testid="stSidebarContent"] hr { border-color:#142035; }

.main, [data-testid="stAppViewContainer"] { background:#EEF2F7 !important; }
.block-container { padding:1.2rem 2rem 2rem 2rem !important; max-width:1440px; }

.page-banner {
    background: linear-gradient(120deg,#060F1C 0%,#1B4F72 50%,#2E86C1 100%);
    border-radius:18px; padding:1.6rem 2rem; margin-bottom:1.4rem;
    position:relative; overflow:hidden;
}
.page-banner::before {
    content:''; position:absolute; top:-50px; right:-50px;
    width:220px; height:220px; border-radius:50%;
    background:rgba(255,255,255,0.04);
}
.page-banner h1 { font-size:1.75rem; font-weight:800; color:#fff; margin:0; letter-spacing:-.02em; }
.page-banner p  { font-size:.88rem; color:#90B8D8; margin:.25rem 0 0 0; }

.kpi-card {
    background:#fff; border-radius:16px; padding:1.3rem 1.5rem;
    box-shadow:0 1px 8px rgba(6,15,28,.09);
    border-top:4px solid #2E86C1;
    transition:box-shadow .2s, transform .2s;
    position:relative; overflow:hidden;
}
.kpi-card:hover { box-shadow:0 6px 24px rgba(6,15,28,.15); transform:translateY(-2px); }
.kpi-card::after { content:attr(data-icon); position:absolute; right:1rem; top:.9rem; font-size:2rem; opacity:.1; }
.kpi-label { font-size:.68rem; font-weight:700; letter-spacing:.1em; text-transform:uppercase; color:#7F8C8D; margin-bottom:.3rem; }
.kpi-val   { font-size:2.2rem; font-weight:800; color:#1C2833; line-height:1.1; letter-spacing:-.03em; font-family:'JetBrains Mono',monospace !important; }
.kpi-sub   { font-size:.75rem; color:#7F8C8D; margin-top:.35rem; }
.kpi-up    { color:#1E8449 !important; font-weight:700; }
.kpi-dn    { color:#C0392B !important; font-weight:700; }
.kpi-tgt   { color:#2E86C1 !important; }

.sec-title {
    font-size:1rem; font-weight:700; color:#1B4F72;
    margin:1.4rem 0 .7rem 0; padding-left:.7rem;
    border-left:4px solid #2E86C1; line-height:1.3;
}
.chart-wrap { background:#fff; border-radius:16px; padding:1.2rem 1.4rem; box-shadow:0 1px 8px rgba(6,15,28,.07); margin-bottom:1rem; }

/* nav section headers in sidebar */
.nav-section {
    font-size:.6rem; letter-spacing:.15em; text-transform:uppercase;
    color:#3A6A8A; padding:.6rem .4rem .2rem .4rem; font-weight:700;
}
div[data-testid="stRadio"] > div { gap:.3rem !important; }
div[data-testid="stRadio"] label {
    background:rgba(255,255,255,.06) !important; border-radius:8px !important;
    padding:.4rem .9rem !important; font-size:.82rem !important;
    transition:background .18s !important;
}
div[data-testid="stRadio"] label:hover { background:rgba(255,255,255,.13) !important; }
[data-testid="stDataFrame"] { border-radius:12px; overflow:hidden; }
#MainMenu, footer, header { visibility:hidden; }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='padding:1.4rem .5rem 1rem;'>
      <div style='font-size:1.4rem;font-weight:800;color:#fff;letter-spacing:-.02em;'>🏭 PakMart Foods</div>
      <div style='font-size:.65rem;letter-spacing:.14em;text-transform:uppercase;color:#3A6A8A;margin-top:3px;'>Advanced Supply Chain · OTIF Analytics</div>
    </div>
    <hr style='border-color:#142035;margin:0 0 .8rem 0;'>
    """, unsafe_allow_html=True)

    # ── Navigation groups ─────────────────────────────────────────────────────
    st.markdown("<div class='nav-section'>📊 Core Analytics</div>", unsafe_allow_html=True)
    core_page = st.radio("core", [
        "🏠  Overview",
        "📦  Order Performance",
        "🏙️  City Analysis",
        "👥  Customer Insights",
        "📊  Product Trends",
        "⏱️  Delay Tracker",
    ], label_visibility="collapsed", key="r_core")

    st.markdown("<div class='nav-section'>🤖 Advanced AI / ML</div>", unsafe_allow_html=True)
    adv_page = st.radio("adv", [
        "🤖  ML Prediction",
        "📈  Forecasting",
        "🚨  Anomaly Detection",
        "🔧  What-If Simulator",
        "📄  PDF Report",
    ], label_visibility="collapsed", key="r_adv")

    st.markdown("<hr style='border-color:#142035;margin:.8rem 0;'>", unsafe_allow_html=True)

    # Determine active page
    # track which radio was last changed
    if "last_group" not in st.session_state: st.session_state["last_group"] = "core"
    # simple: if adv changed → use adv, else use core
    if "prev_adv" not in st.session_state: st.session_state["prev_adv"] = adv_page
    if "prev_core" not in st.session_state: st.session_state["prev_core"] = core_page

    if adv_page != st.session_state["prev_adv"]:
        st.session_state["last_group"] = "adv"
        st.session_state["prev_adv"]   = adv_page
    elif core_page != st.session_state["prev_core"]:
        st.session_state["last_group"] = "core"
        st.session_state["prev_core"]  = core_page

    active_page = adv_page if st.session_state["last_group"] == "adv" else core_page
    active_page = active_page.split("  ",1)[1].strip()

    # ── Filters ───────────────────────────────────────────────────────────────
    st.markdown("<div class='nav-section'>🔍 Filters</div>", unsafe_allow_html=True)
    city_opts = sorted(df_raw["city"].unique())
    city_sel  = st.multiselect("City", city_opts, default=city_opts, key="f_city")

    cust_pool = sorted(df_raw[df_raw["city"].isin(city_sel)]["customer"].unique()) if city_sel else sorted(df_raw["customer"].unique())
    cust_sel  = st.multiselect("Customer", cust_pool, default=[], placeholder="All customers")

    prod_pool = sorted(df_raw["product_name"].unique())
    prod_sel  = st.multiselect("Product", prod_pool, default=[], placeholder="All products")

    dmin = df_raw["order_date"].min().date()
    dmax = df_raw["order_date"].max().date()
    date_sel = st.date_input("Date Range", value=(dmin, dmax), min_value=dmin, max_value=dmax)

    df = apply_filters(df_raw, city_sel, cust_sel or None, prod_sel or None, date_sel)
    st.session_state["df"] = df

    st.markdown(f"""
    <div style='margin-top:.8rem;padding:.65rem;background:rgba(255,255,255,.05);border-radius:10px;font-size:.7rem;color:#7AABCC;'>
      📋 <b style='color:#A8C8E0;'>{len(df):,}</b> orders &nbsp;|&nbsp;
      🏙️ <b style='color:#A8C8E0;'>{df['city'].nunique()}</b> cities &nbsp;|&nbsp;
      👥 <b style='color:#A8C8E0;'>{df['customer'].nunique()}</b> customers
    </div>""", unsafe_allow_html=True)

# ── Page router ───────────────────────────────────────────────────────────────
PAGE_MAP = {
    "Overview":          "overview",
    "Order Performance": "order_performance",
    "City Analysis":     "city_analysis",
    "Customer Insights": "customer_insights",
    "Product Trends":    "product_trends",
    "Delay Tracker":     "delay_tracker",
    "ML Prediction":     "ml_prediction",
    "Forecasting":       "forecasting",
    "Anomaly Detection": "anomaly_detection",
    "What-If Simulator": "what_if",
    "PDF Report":        "pdf_report",
}

def load_page(name):
    slug     = PAGE_MAP.get(name, "overview")
    path     = os.path.join(BASE_DIR, "pages", f"{slug}.py")
    mod_name = f"page_{slug}"   # prefix avoids collision with ml/ modules
    spec = importlib.util.spec_from_file_location(mod_name, path)
    mod  = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod

load_page(active_page).render()
