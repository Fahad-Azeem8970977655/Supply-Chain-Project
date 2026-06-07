import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from data_loader import PALETTE

def render():
    df: pd.DataFrame = st.session_state.get("df", pd.DataFrame())
    st.markdown("""
    <div class='page-banner'>
      <h1>📊 Product Trends</h1>
      <p>Category & product-level supply performance · volume analysis · defect tracking</p>
    </div>""", unsafe_allow_html=True)
    if df.empty: st.warning("No data."); return

    cat = df.groupby("product_type").agg(
        OT=("on_time",  lambda x:x.mean()*100),
        IF=("in_full",  lambda x:x.mean()*100),
        OTIF=("otif",   lambda x:x.mean()*100),
        Orders=("order_id","count"),
        Volume=("order_qty","sum"),
        Defect=("defect_rate","mean"),
    ).reset_index().sort_values("OTIF",ascending=True)

    st.markdown("<div class='sec-title'>OT / IF / OTIF% by Category</div>", unsafe_allow_html=True)
    fig = go.Figure()
    for lbl,col,color in [("OT%","OT",PALETTE["accent"]),("IF%","IF",PALETTE["purple"]),("OTIF%","OTIF",PALETTE["amber"])]:
        fig.add_trace(go.Bar(y=cat["product_type"],x=cat[col],name=lbl,orientation="h",
                             marker_color=color,marker_line_width=0,opacity=0.85))
    fig.update_layout(height=320,barmode="group",paper_bgcolor="white",plot_bgcolor="white",
                      xaxis=dict(showgrid=True,gridcolor="#F0F4F8",range=[0,110]),
                      yaxis=dict(showgrid=False),legend=dict(orientation="h",y=1.1),
                      margin=dict(t=15,b=15,l=10,r=15))
    st.plotly_chart(fig, use_container_width=True)

    prod = df.groupby(["product_name","product_type"]).agg(
        OTIF=("otif",   lambda x:x.mean()*100),
        OT=("on_time",  lambda x:x.mean()*100),
        IF=("in_full",  lambda x:x.mean()*100),
        Orders=("order_id","count"),
        Volume=("order_qty","sum"),
        Defect=("defect_rate","mean"),
    ).reset_index()

    l,r = st.columns(2)
    with l:
        st.markdown("<div class='sec-title'>✅ Top 5 Products (OTIF%)</div>", unsafe_allow_html=True)
        top5 = prod.nlargest(5,"OTIF")
        fig2 = go.Figure(go.Bar(
            y=top5["product_name"],x=top5["OTIF"],orientation="h",
            marker_color=PALETTE["green"],marker_line_width=0,
            text=[f"{v:.1f}%" for v in top5["OTIF"]],textposition="inside",
            textfont=dict(color="white",size=12)))
        fig2.update_layout(height=260,paper_bgcolor="white",plot_bgcolor="white",
                           xaxis=dict(showgrid=False,range=[0,105]),yaxis=dict(showgrid=False),
                           margin=dict(t=5,b=5,l=5,r=5))
        st.plotly_chart(fig2,use_container_width=True)

    with r:
        st.markdown("<div class='sec-title'>⚠️ Bottom 5 Products (OTIF%)</div>", unsafe_allow_html=True)
        bot5 = prod.nsmallest(5,"OTIF")
        fig3 = go.Figure(go.Bar(
            y=bot5["product_name"],x=bot5["OTIF"],orientation="h",
            marker_color=PALETTE["red"],marker_line_width=0,
            text=[f"{v:.1f}%" for v in bot5["OTIF"]],textposition="inside",
            textfont=dict(color="white",size=12)))
        fig3.update_layout(height=260,paper_bgcolor="white",plot_bgcolor="white",
                           xaxis=dict(showgrid=False,range=[0,105]),yaxis=dict(showgrid=False),
                           margin=dict(t=5,b=5,l=5,r=5))
        st.plotly_chart(fig3,use_container_width=True)

    st.markdown("<div class='sec-title'>Volume vs OTIF% Bubble Chart</div>", unsafe_allow_html=True)
    CAT_COLORS={"Staples":PALETTE["accent"],"Edible Oil":PALETTE["purple"],"Spices":PALETTE["amber"],
                "Dairy":PALETTE["green"],"Condiments":PALETTE["teal"],"Beverages":PALETTE["red"],
                "Pasta & Noodles":"#558b2f"}
    fig4 = go.Figure()
    for cat_name in prod["product_type"].unique():
        cdf = prod[prod["product_type"]==cat_name]
        fig4.add_trace(go.Scatter(
            x=cdf["Volume"],y=cdf["OTIF"],mode="markers+text",name=cat_name,
            text=cdf["product_name"].str.split(" ").str[:2].str.join(" "),
            textposition="top center",textfont=dict(size=10),
            marker=dict(size=cdf["Orders"]/cdf["Orders"].max()*50+15,
                        color=CAT_COLORS.get(cat_name,PALETTE["accent"]),
                        opacity=0.78,line=dict(color="white",width=1.5))
        ))
    fig4.update_layout(height=400,paper_bgcolor="white",plot_bgcolor="white",
                       xaxis=dict(showgrid=True,gridcolor="#F0F4F8",title="Total Qty Ordered"),
                       yaxis=dict(showgrid=True,gridcolor="#F0F4F8",title="OTIF%",range=[20,100]),
                       legend=dict(orientation="h",y=-0.2),
                       margin=dict(t=20,b=60,l=20,r=20))
    st.plotly_chart(fig4,use_container_width=True)

    st.markdown("<div class='sec-title'>Full Product Table</div>", unsafe_allow_html=True)
    disp = prod[["product_name","product_type","Orders","Volume","OT","IF","OTIF","Defect"]].copy()
    for c in ["OT","IF","OTIF"]: disp[c]=disp[c].round(1)
    disp["Defect"]=disp["Defect"].apply(lambda x:f"{x*100:.2f}%")
    disp.columns=["Product","Category","Orders","Qty Ordered","OT%","IF%","OTIF%","Defect Rate"]
    disp=disp.sort_values("OTIF%",ascending=False)
    def _hl(v):
        if not isinstance(v,float): return ""
        if v>=80: return "background:#D5F5E3;color:#1E8449;font-weight:700"
        if v>=65: return "background:#FEF9E7;color:#D4AC0D;font-weight:700"
        return "background:#FDEDEC;color:#C0392B;font-weight:700"
    st.dataframe(disp.style.map(_hl,subset=["OT%","IF%","OTIF%"]),use_container_width=True,height=360,hide_index=True)
