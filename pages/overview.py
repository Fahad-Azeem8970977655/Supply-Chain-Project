import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from data_loader import kpis, PALETTE, CITY_COLORS

# ── helpers ──────────────────────────────────────────────────────────────────
def _gauge(val, target, title, color):
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=round(val, 1),
        delta={"reference": target, "suffix": "%",
               "increasing": {"color": PALETTE["green"]},
               "decreasing": {"color": PALETTE["red"]}},
        number={"suffix": "%", "font": {"size": 38, "family": "JetBrains Mono", "color": "#1C2833"}},
        title={"text": f"<b>{title}</b>", "font": {"size": 13, "color": "#7F8C8D"}},
        gauge={
            "axis":      {"range": [0, 100], "tickcolor": "#BDC3C7", "tickwidth": 1},
            "bar":       {"color": color, "thickness": 0.28},
            "bgcolor":   "#F8FAFC",
            "bordercolor": "#E5E8EA",
            "steps": [
                {"range": [0,   target * 0.75], "color": "#FDEDEC"},
                {"range": [target*0.75, target], "color": "#FEF9E7"},
                {"range": [target, 100],         "color": "#D5F5E3"},
            ],
            "threshold": {"line": {"color": "#1C2833", "width": 3},
                          "thickness": 0.85, "value": target},
        }
    ))
    fig.update_layout(height=230, margin=dict(t=40, b=10, l=20, r=20),
                      paper_bgcolor="white", plot_bgcolor="white")
    return fig

def _kpi_card(col, label, value, target, unit="%", color=PALETTE["accent"], icon="📊"):
    diff = value - target
    sign = "▲" if diff >= 0 else "▼"
    cls  = "kpi-up" if diff >= 0 else "kpi-dn"
    col.markdown(f"""
    <div class='kpi-card' data-icon='{icon}' style='border-top-color:{color}'>
      <div class='kpi-label'>{label}</div>
      <div class='kpi-val'>{value:.1f}{unit}</div>
      <div class='kpi-sub'>Target <span class='kpi-tgt'>{target:.0f}{unit}</span>
        &nbsp;<span class='{cls}'>{sign}{abs(diff):.1f}{unit}</span></div>
    </div>""", unsafe_allow_html=True)

# ── render ────────────────────────────────────────────────────────────────────
def render():
    df: pd.DataFrame = st.session_state.get("df", pd.DataFrame())

    st.markdown("""
    <div class='page-banner'>
      <h1>📊 Executive Overview</h1>
      <p>PakMart Foods · FMCG Supply Chain · Pakistan Operations · Jan–Jun 2024</p>
    </div>""", unsafe_allow_html=True)

    if df.empty:
        st.warning("No data matches current filters."); return

    k = kpis(df)

    # ── KPI row ──────────────────────────────────────────────────────────────
    c1,c2,c3,c4 = st.columns(4)
    _kpi_card(c1,"On-Time Delivery",   k["ot_pct"],   k["avg_ot_target"],   icon="⏰", color=PALETTE["accent"])
    _kpi_card(c2,"In-Full Delivery",   k["if_pct"],   k["avg_if_target"],   icon="📦", color=PALETTE["purple"])
    _kpi_card(c3,"OTIF %",             k["otif_pct"], k["avg_otif_target"], icon="✅", color=PALETTE["amber"])
    _kpi_card(c4,"Volume Fill Rate",   k["fill_rate"],95,                   icon="📈", color=PALETTE["green"])

    # second KPI row
    r1,r2,r3,r4 = st.columns(4)
    r1.metric("Total Orders",   f"{k['total_orders']:,}")
    r2.metric("Avg Delay (days)", f"{k['avg_delay']:.1f}")
    r3.metric("Revenue (PKR)",  f"₨ {k['total_revenue']/1e6:.1f}M")
    r4.metric("Cities Active",  df["city"].nunique())

    # ── Gauges ───────────────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Service Level Gauges vs Targets</div>", unsafe_allow_html=True)
    g1,g2,g3 = st.columns(3)
    g1.plotly_chart(_gauge(k["ot_pct"],   k["avg_ot_target"],   "On-Time %",  PALETTE["accent"]),  use_container_width=True)
    g2.plotly_chart(_gauge(k["if_pct"],   k["avg_if_target"],   "In-Full %",  PALETTE["purple"]), use_container_width=True)
    g3.plotly_chart(_gauge(k["otif_pct"], k["avg_otif_target"], "OTIF %",     PALETTE["amber"]),  use_container_width=True)

    # ── Daily trend ───────────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>7-Day Rolling OTIF Trend</div>", unsafe_allow_html=True)
    daily = df.groupby("order_date").agg(
        OT=("on_time",  lambda x: x.mean()*100),
        IF=("in_full",  lambda x: x.mean()*100),
        OTIF=("otif",   lambda x: x.mean()*100),
    ).reset_index().sort_values("order_date")

    fig = go.Figure()
    specs = [("OT %",PALETTE["accent"],"solid"),("IF %",PALETTE["purple"],"dot"),("OTIF %",PALETTE["amber"],"dash")]
    for (name,color,dash),(col) in zip(specs,["OT","IF","OTIF"]):
        fig.add_trace(go.Scatter(
            x=daily["order_date"], y=daily[col].rolling(7, min_periods=1).mean(),
            name=name, line=dict(color=color,width=2.5,dash=dash), mode="lines",
            fill="tozeroy" if col=="OTIF" else "none",
            fillcolor=f"rgba({int(color[1:3],16)},{int(color[3:5],16)},{int(color[5:7],16)},0.06)"
        ))
    fig.update_layout(height=300, paper_bgcolor="white", plot_bgcolor="white",
                      xaxis=dict(showgrid=False, title=""),
                      yaxis=dict(showgrid=True, gridcolor="#F0F4F8", range=[20,100], title="% Achievement"),
                      legend=dict(orientation="h",y=1.1,x=0),
                      margin=dict(t=20,b=20,l=20,r=20),
                      hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)

    # ── City vs product breakdown ─────────────────────────────────────────────
    left,right = st.columns(2)
    with left:
        st.markdown("<div class='sec-title'>OTIF% by City</div>", unsafe_allow_html=True)
        city_df = df.groupby("city")["otif"].mean().mul(100).reset_index()
        city_df.columns=["City","OTIF%"]
        fig2 = go.Figure(go.Bar(
            x=city_df["City"], y=city_df["OTIF%"],
            marker_color=[CITY_COLORS.get(c,PALETTE["accent"]) for c in city_df["City"]],
            text=[f"{v:.1f}%" for v in city_df["OTIF%"]], textposition="outside",
            marker_line_width=0,
        ))
        fig2.update_layout(height=260,paper_bgcolor="white",plot_bgcolor="white",
                           xaxis=dict(showgrid=False),
                           yaxis=dict(showgrid=True,gridcolor="#F0F4F8",range=[0,100]),
                           margin=dict(t=10,b=10,l=10,r=10), showlegend=False)
        st.plotly_chart(fig2, use_container_width=True)

    with right:
        st.markdown("<div class='sec-title'>OTIF% by Product Category</div>", unsafe_allow_html=True)
        cat_df = df.groupby("product_type")["otif"].mean().mul(100).reset_index().sort_values("otif")
        fig3 = go.Figure(go.Bar(
            y=cat_df["product_type"], x=cat_df["otif"],
            orientation="h",
            marker_color=PALETTE["teal"], marker_line_width=0,
            text=[f"{v:.1f}%" for v in cat_df["otif"]], textposition="outside",
        ))
        fig3.update_layout(height=260,paper_bgcolor="white",plot_bgcolor="white",
                           xaxis=dict(showgrid=True,gridcolor="#F0F4F8",range=[0,100]),
                           yaxis=dict(showgrid=False),
                           margin=dict(t=10,b=10,l=10,r=10), showlegend=False)
        st.plotly_chart(fig3, use_container_width=True)

    # ── Monthly summary table ─────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Monthly Performance Summary</div>", unsafe_allow_html=True)
    mon = df.groupby("month_label").agg(
        Orders=("order_id","count"),
        OT_pct=("on_time",  lambda x: round(x.mean()*100,1)),
        IF_pct=("in_full",  lambda x: round(x.mean()*100,1)),
        OTIF_pct=("otif",   lambda x: round(x.mean()*100,1)),
        Fill_Rate=("fill_rate",lambda x: round(x.mean(),1)),
        Revenue=("revenue_PKR","sum"),
    ).reset_index()
    mon["Revenue"] = mon["Revenue"].apply(lambda x: f"₨ {x/1e6:.2f}M")
    mon.columns=["Month","Orders","OT%","IF%","OTIF%","Fill Rate%","Revenue (PKR)"]

    def _hl(v):
        if not isinstance(v,float): return ""
        if v>=80: return "background:#D5F5E3;color:#1E8449;font-weight:700"
        if v>=65: return "background:#FEF9E7;color:#D4AC0D;font-weight:700"
        return "background:#FDEDEC;color:#C0392B;font-weight:700"

    st.dataframe(mon.style.map(_hl,subset=["OT%","IF%","OTIF%","Fill Rate%"]),
                 use_container_width=True, hide_index=True)
