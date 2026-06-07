import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from data_loader import PALETTE

def render():
    df: pd.DataFrame = st.session_state.get("df", pd.DataFrame())
    st.markdown("""
    <div class='page-banner'>
      <h1>📦 Order Performance</h1>
      <p>Weekly & monthly OT%, IF%, OTIF% vs targets · gap analysis · heatmaps</p>
    </div>""", unsafe_allow_html=True)
    if df.empty: st.warning("No data."); return

    metric = st.selectbox("Metric", ["OTIF %","On-Time %","In-Full %"], index=0)
    col_map = {"OTIF %":"otif","On-Time %":"on_time","In-Full %":"in_full"}
    tgt_map = {"OTIF %":"otif_target","On-Time %":"ot_target","In-Full %":"if_target"}
    c = col_map[metric]; t = tgt_map[metric]

    # ── Weekly actual vs target ───────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Weekly Actual vs Target</div>", unsafe_allow_html=True)
    weekly = df.groupby("week").agg(actual=(c, lambda x: x.mean()*100), target=(t,"mean")).reset_index()

    fig = go.Figure()
    fig.add_trace(go.Bar(x=weekly["week"],y=weekly["actual"],name="Actual",
                         marker_color=PALETTE["accent"],marker_line_width=0,opacity=0.85))
    fig.add_trace(go.Scatter(x=weekly["week"],y=weekly["target"],name="Target",
                             line=dict(color=PALETTE["red"],width=2.5,dash="dash"),
                             mode="lines+markers",marker=dict(size=5)))
    fig.update_layout(height=320,paper_bgcolor="white",plot_bgcolor="white",
                      xaxis=dict(showgrid=False),
                      yaxis=dict(showgrid=True,gridcolor="#F0F4F8",range=[0,105],title="% Achievement"),
                      legend=dict(orientation="h",y=1.1),
                      margin=dict(t=15,b=15,l=15,r=15),hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)

    # ── Gap bar ───────────────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Performance Gap (Actual − Target) by City</div>", unsafe_allow_html=True)
    gap_df = df.groupby("city").agg(
        ot_act=("on_time", lambda x:x.mean()*100), ot_tgt=("ot_target","mean"),
        if_act=("in_full", lambda x:x.mean()*100), if_tgt=("if_target","mean"),
        otif_act=("otif",  lambda x:x.mean()*100), otif_tgt=("otif_target","mean"),
    ).reset_index()

    fig2 = go.Figure()
    for lbl,act,tgt,color in [
        ("OT%","ot_act","ot_tgt",PALETTE["accent"]),
        ("IF%","if_act","if_tgt",PALETTE["purple"]),
        ("OTIF%","otif_act","otif_tgt",PALETTE["amber"]),
    ]:
        gap_df[f"{lbl}_gap"] = gap_df[act]-gap_df[tgt]
        fig2.add_trace(go.Bar(x=gap_df["city"],y=gap_df[f"{lbl}_gap"],name=lbl,
                              marker_color=color,opacity=0.85,marker_line_width=0))
    fig2.add_hline(y=0,line_color="#1C2833",line_width=1.5)
    fig2.update_layout(height=300,barmode="group",paper_bgcolor="white",plot_bgcolor="white",
                       xaxis=dict(showgrid=False),
                       yaxis=dict(showgrid=True,gridcolor="#F0F4F8",title="Gap %"),
                       legend=dict(orientation="h",y=1.1),margin=dict(t=15,b=15,l=15,r=15))
    st.plotly_chart(fig2, use_container_width=True)

    # ── Monthly heatmap ───────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Monthly OTIF% Heatmap (City × Month)</div>", unsafe_allow_html=True)
    pivot = df.groupby(["city","month_label"])["otif"].mean().mul(100).reset_index()
    months = sorted(df["month_label"].unique(), key=lambda m: pd.to_datetime(m, format="%b %Y"))
    piv = pivot.pivot(index="city",columns="month_label",values="otif").reindex(columns=months).fillna(0)

    fig3 = go.Figure(go.Heatmap(
        z=piv.values, x=piv.columns.tolist(), y=piv.index.tolist(),
        colorscale=[[0,"#FDEDEC"],[0.4,"#FEF9E7"],[0.7,"#D6EAF8"],[1,"#D5F5E3"]],
        zmin=30,zmax=100,
        text=[[f"{v:.1f}%" for v in row] for row in piv.values],
        texttemplate="%{text}",textfont=dict(size=13,family="JetBrains Mono"),
        showscale=True,
    ))
    fig3.update_layout(height=220,paper_bgcolor="white",margin=dict(t=10,b=10,l=10,r=10))
    st.plotly_chart(fig3, use_container_width=True)

    # ── Detailed order table ──────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Order Detail Table</div>", unsafe_allow_html=True)
    tbl = df.groupby(["order_date","city","customer","product_name"]).agg(
        Orders=("order_id","count"),
        Ordered=("order_qty","sum"),Delivered=("delivered_qty","sum"),
        OT_pct=("on_time", lambda x:round(x.mean()*100,1)),
        IF_pct=("in_full", lambda x:round(x.mean()*100,1)),
        OTIF_pct=("otif",  lambda x:round(x.mean()*100,1)),
    ).reset_index()
    tbl["order_date"]=tbl["order_date"].dt.strftime("%d %b %Y")
    tbl.columns=["Date","City","Customer","Product","Orders","Qty Ordered","Qty Delivered","OT%","IF%","OTIF%"]

    def _hl(v):
        if not isinstance(v,float): return ""
        if v>=80: return "background:#D5F5E3;color:#1E8449;font-weight:700"
        if v>=65: return "background:#FEF9E7;color:#D4AC0D;font-weight:700"
        return "background:#FDEDEC;color:#C0392B;font-weight:700"

    st.dataframe(tbl.style.map(_hl,subset=["OT%","IF%","OTIF%"]),
                 use_container_width=True, height=380, hide_index=True)
