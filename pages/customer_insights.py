import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from data_loader import PALETTE, CITY_COLORS

def render():
    df: pd.DataFrame = st.session_state.get("df", pd.DataFrame())
    st.markdown("""
    <div class='page-banner'>
      <h1>👥 Customer Insights</h1>
      <p>Per-customer OTIF performance · risk assessment · contract renewal signals</p>
    </div>""", unsafe_allow_html=True)
    if df.empty: st.warning("No data."); return

    cust = df.groupby(["city","customer"]).agg(
        Orders=("order_id","count"),
        OT=("on_time",  lambda x: x.mean()*100),
        IF=("in_full",  lambda x: x.mean()*100),
        OTIF=("otif",   lambda x: x.mean()*100),
        OT_tgt=("ot_target","mean"), IF_tgt=("if_target","mean"), OTIF_tgt=("otif_target","mean"),
        Fill=("fill_rate","mean"),
        Revenue=("revenue_PKR","sum"),
        Delay=("delay_days","mean"),
    ).reset_index()
    cust["OTIF_gap"] = cust["OTIF"]-cust["OTIF_tgt"]
    cust["Risk"] = cust["OTIF_gap"].apply(lambda x:"🔴 High Risk" if x<-10 else("🟡 Watch" if x<0 else "🟢 On Track"))

    hr = (cust["Risk"]=="🔴 High Risk").sum()
    wa = (cust["Risk"]=="🟡 Watch").sum()
    ot = (cust["Risk"]=="🟢 On Track").sum()

    c1,c2,c3 = st.columns(3)
    c1.markdown(f"""<div class='kpi-card' style='border-top-color:{PALETTE["red"]};text-align:center;'>
        <div class='kpi-label'>High Risk</div><div class='kpi-val' style='color:{PALETTE["red"]};'>{hr}</div>
        <div class='kpi-sub'>OTIF gap &gt;10%</div></div>""", unsafe_allow_html=True)
    c2.markdown(f"""<div class='kpi-card' style='border-top-color:{PALETTE["amber"]};text-align:center;'>
        <div class='kpi-label'>Watch List</div><div class='kpi-val' style='color:{PALETTE["amber"]};'>{wa}</div>
        <div class='kpi-sub'>Below target</div></div>""", unsafe_allow_html=True)
    c3.markdown(f"""<div class='kpi-card' style='border-top-color:{PALETTE["green"]};text-align:center;'>
        <div class='kpi-label'>On Track</div><div class='kpi-val' style='color:{PALETTE["green"]};'>{ot}</div>
        <div class='kpi-sub'>Meeting target</div></div>""", unsafe_allow_html=True)

    st.markdown("<div class='sec-title'>OTIF% vs Target by Customer</div>", unsafe_allow_html=True)
    city_f = st.selectbox("Filter City", ["All"]+sorted(df["city"].unique()))
    plot = cust if city_f=="All" else cust[cust["city"]==city_f]
    plot = plot.sort_values("OTIF")
    bar_col = [PALETTE["red"] if g<-10 else(PALETTE["amber"] if g<0 else PALETTE["green"]) for g in plot["OTIF_gap"]]

    fig = go.Figure()
    fig.add_trace(go.Bar(y=plot["customer"],x=plot["OTIF"],orientation="h",
                         name="Actual OTIF%",marker_color=bar_col,marker_line_width=0,
                         text=[f"{v:.1f}%" for v in plot["OTIF"]],textposition="outside"))
    fig.add_trace(go.Scatter(y=plot["customer"],x=plot["OTIF_tgt"],name="Target",mode="markers",
                             marker=dict(color="#1C2833",symbol="diamond",size=10)))
    fig.update_layout(height=max(320,len(plot)*34),paper_bgcolor="white",plot_bgcolor="white",
                      xaxis=dict(showgrid=True,gridcolor="#F0F4F8",range=[0,105]),
                      yaxis=dict(showgrid=False),legend=dict(orientation="h",y=1.05),
                      margin=dict(t=15,b=15,l=10,r=15))
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("<div class='sec-title'>Customer Performance Table</div>", unsafe_allow_html=True)
    disp = cust[["city","customer","Orders","OT","IF","OTIF","OT_tgt","IF_tgt","OTIF_tgt","OTIF_gap","Fill","Revenue","Delay","Risk"]].copy()
    for c in ["OT","IF","OTIF","OT_tgt","IF_tgt","OTIF_tgt","OTIF_gap","Fill","Delay"]:
        disp[c] = disp[c].round(1)
    disp["Revenue"] = disp["Revenue"].apply(lambda x: f"₨{x/1e6:.2f}M")
    disp.columns=["City","Customer","Orders","OT%","IF%","OTIF%","OT Tgt","IF Tgt","OTIF Tgt","Gap","Fill%","Revenue","Avg Delay","Risk"]

    def _hl(v):
        if not isinstance(v,float): return ""
        if v>=0:  return "background:#D5F5E3;color:#1E8449;font-weight:700"
        if v>=-10:return "background:#FEF9E7;color:#D4AC0D;font-weight:700"
        return "background:#FDEDEC;color:#C0392B;font-weight:700"

    st.dataframe(disp.style.map(_hl,subset=["Gap"]),use_container_width=True,height=420,hide_index=True)
