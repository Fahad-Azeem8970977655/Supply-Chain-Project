import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from data_loader import PALETTE, CITY_COLORS

def render():
    df: pd.DataFrame = st.session_state.get("df", pd.DataFrame())
    st.markdown("""
    <div class='page-banner'>
      <h1>⏱️ Delay Tracker</h1>
      <p>Root cause analysis · late deliveries · carrier & route performance</p>
    </div>""", unsafe_allow_html=True)
    if df.empty: st.warning("No data."); return

    late = df[df["delay_days"]>0]
    total = len(df)
    late_pct = len(late)/total*100
    avg_delay = late["delay_days"].mean() if len(late) else 0
    max_delay = late["delay_days"].max() if len(late) else 0
    on_time_pct = df["on_time"].mean()*100

    c1,c2,c3,c4 = st.columns(4)
    c1.markdown(f"""<div class='kpi-card' style='border-top-color:{PALETTE["red"]};'>
        <div class='kpi-label'>Late Orders</div>
        <div class='kpi-val' style='color:{PALETTE["red"]};'>{len(late):,}</div>
        <div class='kpi-sub'>{late_pct:.1f}% of total</div></div>""",unsafe_allow_html=True)
    c2.markdown(f"""<div class='kpi-card' style='border-top-color:{PALETTE["amber"]};'>
        <div class='kpi-label'>Avg Delay (days)</div>
        <div class='kpi-val' style='color:{PALETTE["amber"]};'>{avg_delay:.1f}</div>
        <div class='kpi-sub'>Among late orders</div></div>""",unsafe_allow_html=True)
    c3.markdown(f"""<div class='kpi-card' style='border-top-color:{PALETTE["purple"]};'>
        <div class='kpi-label'>Max Delay</div>
        <div class='kpi-val' style='color:{PALETTE["purple"]};'>{int(max_delay)}d</div>
        <div class='kpi-sub'>Worst single order</div></div>""",unsafe_allow_html=True)
    c4.markdown(f"""<div class='kpi-card' style='border-top-color:{PALETTE["green"]};'>
        <div class='kpi-label'>On-Time Rate</div>
        <div class='kpi-val' style='color:{PALETTE["green"]};'>{on_time_pct:.1f}%</div>
        <div class='kpi-sub'>All orders</div></div>""",unsafe_allow_html=True)

    # ── Delay distribution histogram ──────────────────────────────────────────
    st.markdown("<div class='sec-title'>Delay Days Distribution</div>", unsafe_allow_html=True)
    l,r = st.columns(2)
    with l:
        fig = go.Figure(go.Histogram(
            x=df["delay_days"], nbinsx=6,
            marker_color=PALETTE["accent"],marker_line_color="white",marker_line_width=1.5,
            opacity=0.85,
        ))
        fig.update_layout(height=280,paper_bgcolor="white",plot_bgcolor="white",
                          xaxis=dict(showgrid=False,title="Delay Days"),
                          yaxis=dict(showgrid=True,gridcolor="#F0F4F8",title="Orders"),
                          margin=dict(t=10,b=10,l=10,r=10))
        st.plotly_chart(fig, use_container_width=True)

    with r:
        # Delay by city
        city_delay = df.groupby("city").agg(
            Late_Orders=("delay_days",lambda x:(x>0).sum()),
            Avg_Delay=("delay_days",lambda x:x[x>0].mean() if (x>0).any() else 0),
            Late_pct=("on_time",lambda x:(1-x.mean())*100),
        ).reset_index()
        fig2 = go.Figure()
        fig2.add_trace(go.Bar(x=city_delay["city"],y=city_delay["Late_pct"],name="Late %",
                              marker_color=[CITY_COLORS.get(c,PALETTE["accent"]) for c in city_delay["city"]],
                              marker_line_width=0,text=[f"{v:.1f}%" for v in city_delay["Late_pct"]],
                              textposition="outside"))
        fig2.update_layout(height=280,paper_bgcolor="white",plot_bgcolor="white",
                           xaxis=dict(showgrid=False),
                           yaxis=dict(showgrid=True,gridcolor="#F0F4F8",range=[0,90],title="Late %"),
                           margin=dict(t=10,b=10,l=10,r=10),showlegend=False)
        st.plotly_chart(fig2, use_container_width=True)

    # ── Carrier delay heatmap ─────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Avg Delay by Carrier × City</div>", unsafe_allow_html=True)
    car_city = df.groupby(["shipping_carrier","city"])["delay_days"].mean().reset_index()
    piv = car_city.pivot(index="shipping_carrier",columns="city",values="delay_days").fillna(0)
    fig3 = go.Figure(go.Heatmap(
        z=piv.values,x=piv.columns.tolist(),y=piv.index.tolist(),
        colorscale=[[0,"#D5F5E3"],[0.5,"#FEF9E7"],[1,"#FDEDEC"]],
        text=[[f"{v:.2f}d" for v in row] for row in piv.values],
        texttemplate="%{text}",textfont=dict(size=13,family="JetBrains Mono"),
        showscale=True,zmin=0,zmax=3,
    ))
    fig3.update_layout(height=240,paper_bgcolor="white",margin=dict(t=10,b=10,l=10,r=10))
    st.plotly_chart(fig3, use_container_width=True)

    # ── Weekly late trend ─────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Weekly Late Order Trend by City</div>", unsafe_allow_html=True)
    wk = df.groupby(["week","city"]).agg(late_pct=("on_time",lambda x:(1-x.mean())*100)).reset_index()
    fig4 = go.Figure()
    for city in sorted(df["city"].unique()):
        cdf = wk[wk["city"]==city]
        fig4.add_trace(go.Scatter(x=cdf["week"],y=cdf["late_pct"],name=city,
                                  line=dict(color=CITY_COLORS.get(city,PALETTE["accent"]),width=2.5),
                                  mode="lines+markers",marker=dict(size=5)))
    fig4.update_layout(height=290,paper_bgcolor="white",plot_bgcolor="white",
                       xaxis=dict(showgrid=False),
                       yaxis=dict(showgrid=True,gridcolor="#F0F4F8",title="Late Orders %"),
                       legend=dict(orientation="h",y=1.1),
                       margin=dict(t=15,b=15,l=15,r=15),hovermode="x unified")
    st.plotly_chart(fig4, use_container_width=True)

    # ── Late orders table ─────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Late Order Detail</div>", unsafe_allow_html=True)
    show = late[["order_id","order_date","city","customer","product_name",
                 "order_qty","delivered_qty","promised_delivery_date",
                 "actual_delivery_date","delay_days","shipping_carrier"]].copy()
    show["order_date"]=show["order_date"].dt.strftime("%d %b %Y")
    show["promised_delivery_date"]=show["promised_delivery_date"].dt.strftime("%d %b %Y")
    show["actual_delivery_date"]=show["actual_delivery_date"].dt.strftime("%d %b %Y")
    show.columns=["Order ID","Date","City","Customer","Product","Ordered","Delivered",
                  "Promised","Actual","Delay Days","Carrier"]
    def _hl(v):
        if not isinstance(v,(int,float)): return ""
        if v>=3: return "background:#FDEDEC;color:#C0392B;font-weight:700"
        if v>=1: return "background:#FEF9E7;color:#D4AC0D;font-weight:700"
        return ""
    st.dataframe(show.style.map(_hl,subset=["Delay Days"]),
                 use_container_width=True,height=380,hide_index=True)
