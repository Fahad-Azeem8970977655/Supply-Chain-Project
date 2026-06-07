import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from data_loader import PALETTE, CITY_COLORS

def render():
    df: pd.DataFrame = st.session_state.get("df", pd.DataFrame())
    st.markdown("""
    <div class='page-banner'>
      <h1>🏙️ City-wise Analysis</h1>
      <p>Comparing supply chain performance across Karachi · Lahore · Faisalabad</p>
    </div>""", unsafe_allow_html=True)
    if df.empty: st.warning("No data."); return

    cities = sorted(df["city"].unique())

    # ── City scorecards ───────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>City Scorecards</div>", unsafe_allow_html=True)
    cols = st.columns(len(cities))
    for i,city in enumerate(cities):
        cdf = df[df["city"]==city]
        ot   = cdf["on_time"].mean()*100
        inf  = cdf["in_full"].mean()*100
        otif = cdf["otif"].mean()*100
        fr   = cdf["fill_rate"].mean()
        rev  = cdf["revenue_PKR"].sum()
        col  = CITY_COLORS.get(city, PALETTE["accent"])
        cols[i].markdown(f"""
        <div class='kpi-card' style='border-top-color:{col};text-align:center;'>
          <div style='font-size:1.1rem;font-weight:800;color:{col};margin-bottom:.8rem;'>🏙️ {city}</div>
          <div style='display:grid;grid-template-columns:repeat(2,1fr);gap:.5rem;'>
            <div><div class='kpi-label'>OT%</div>
              <div style='font-size:1.6rem;font-weight:800;font-family:JetBrains Mono,monospace;color:#1C2833;'>{ot:.1f}%</div></div>
            <div><div class='kpi-label'>IF%</div>
              <div style='font-size:1.6rem;font-weight:800;font-family:JetBrains Mono,monospace;color:#1C2833;'>{inf:.1f}%</div></div>
            <div><div class='kpi-label'>OTIF%</div>
              <div style='font-size:1.6rem;font-weight:800;font-family:JetBrains Mono,monospace;color:#1C2833;'>{otif:.1f}%</div></div>
            <div><div class='kpi-label'>Fill Rate</div>
              <div style='font-size:1.6rem;font-weight:800;font-family:JetBrains Mono,monospace;color:#1C2833;'>{fr:.1f}%</div></div>
          </div>
          <div style='margin-top:.8rem;font-size:.72rem;color:#7F8C8D;'>
            {len(cdf):,} orders &nbsp;·&nbsp; ₨{rev/1e6:.1f}M revenue
          </div>
        </div>""", unsafe_allow_html=True)

    # ── Radar ─────────────────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Multi-Metric Radar Comparison</div>", unsafe_allow_html=True)
    METRICS = ["OT%","IF%","OTIF%","Fill Rate%","Inspection Pass%"]
    fig_r = go.Figure()
    for city in cities:
        cdf = df[df["city"]==city]
        vals = [
            cdf["on_time"].mean()*100,
            cdf["in_full"].mean()*100,
            cdf["otif"].mean()*100,
            cdf["fill_rate"].mean(),
            (cdf["inspection_result"]=="Pass").mean()*100,
        ]
        vals_c = vals+[vals[0]]
        fig_r.add_trace(go.Scatterpolar(
            r=vals_c, theta=METRICS+[METRICS[0]], name=city,
            fill="toself", opacity=0.55,
            line=dict(color=CITY_COLORS.get(city,PALETTE["accent"]),width=2.5),
            marker=dict(size=6)
        ))
    fig_r.update_layout(
        polar=dict(radialaxis=dict(visible=True,range=[30,100],gridcolor="#E0E8F0"),
                   angularaxis=dict(gridcolor="#E0E8F0")),
        height=380, paper_bgcolor="white",
        legend=dict(orientation="h",y=-0.1,x=0.3),
        margin=dict(t=30,b=60,l=40,r=40)
    )
    st.plotly_chart(fig_r, use_container_width=True)

    # ── Monthly OTIF line ──────────────────────────────────────────────────────
    l,r = st.columns(2)
    with l:
        st.markdown("<div class='sec-title'>Monthly OTIF Trend by City</div>", unsafe_allow_html=True)
        mon = df.groupby(["month_label","city"])["otif"].mean().mul(100).reset_index()
        months = sorted(df["month_label"].unique(), key=lambda m: pd.to_datetime(m,format="%b %Y"))
        fig_l = go.Figure()
        for city in cities:
            cdf = mon[mon["city"]==city]
            cdf = cdf.set_index("month_label").reindex(months).reset_index()
            fig_l.add_trace(go.Scatter(
                x=cdf["month_label"], y=cdf["otif"], name=city,
                line=dict(color=CITY_COLORS.get(city,PALETTE["accent"]),width=2.5),
                mode="lines+markers", marker=dict(size=7)
            ))
        fig_l.update_layout(height=300,paper_bgcolor="white",plot_bgcolor="white",
                            xaxis=dict(showgrid=False),
                            yaxis=dict(showgrid=True,gridcolor="#F0F4F8",range=[20,100],title="OTIF%"),
                            legend=dict(orientation="h",y=1.1),
                            margin=dict(t=15,b=15,l=15,r=15))
        st.plotly_chart(fig_l, use_container_width=True)

    with r:
        st.markdown("<div class='sec-title'>Revenue & Volume Share</div>", unsafe_allow_html=True)
        vol = df.groupby("city").agg(Orders=("order_id","count"),Revenue=("revenue_PKR","sum")).reset_index()
        fig_p = go.Figure(go.Pie(
            labels=vol["city"], values=vol["Revenue"],
            hole=0.55,
            marker=dict(colors=[CITY_COLORS.get(c,PALETTE["accent"]) for c in vol["city"]],
                        line=dict(color="#fff",width=2)),
            textinfo="label+percent", textfont=dict(size=13),
        ))
        fig_p.update_layout(height=300,paper_bgcolor="white",margin=dict(t=10,b=10,l=10,r=10),showlegend=False)
        st.plotly_chart(fig_p, use_container_width=True)

    # ── Carrier & transport breakdown ──────────────────────────────────────────
    st.markdown("<div class='sec-title'>Shipping Carrier Performance by City</div>", unsafe_allow_html=True)
    car = df.groupby(["city","shipping_carrier"])["otif"].mean().mul(100).reset_index()
    fig_c = go.Figure()
    for city in cities:
        cdf = car[car["city"]==city]
        fig_c.add_trace(go.Bar(
            x=cdf["shipping_carrier"], y=cdf["otif"],
            name=city, marker_color=CITY_COLORS.get(city,PALETTE["accent"]),
            marker_line_width=0, opacity=0.85,
            text=[f"{v:.1f}%" for v in cdf["otif"]], textposition="outside",
        ))
    fig_c.update_layout(height=310,barmode="group",paper_bgcolor="white",plot_bgcolor="white",
                        xaxis=dict(showgrid=False),
                        yaxis=dict(showgrid=True,gridcolor="#F0F4F8",range=[0,110],title="OTIF%"),
                        legend=dict(orientation="h",y=1.1),
                        margin=dict(t=15,b=15,l=15,r=15))
    st.plotly_chart(fig_c, use_container_width=True)
