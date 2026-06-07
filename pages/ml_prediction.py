"""Page: OTIF Prediction Model (Random Forest)"""
import sys, os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path: sys.path.insert(0, _ROOT)

from data_loader import PALETTE, load_raw
from ml.otif_predictor import train_model, predict_single

def render():
    st.markdown("""
    <div class='page-banner'>
      <h1>🤖 OTIF Prediction Model</h1>
      <p>Random Forest classifier · Feature importance · Live order scoring · ROC/AUC analysis</p>
    </div>""", unsafe_allow_html=True)

    df = st.session_state.get("df", load_raw())
    if df.empty: st.warning("No data."); return

    # ── Train model ───────────────────────────────────────────────────────────
    with st.spinner("🔄 Training Random Forest model on your data…"):
        bundle = train_model(df)

    # ── Model metrics ─────────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Model Performance Metrics</div>", unsafe_allow_html=True)
    c1,c2,c3,c4 = st.columns(4)
    metrics = [
        (c1,"AUC-ROC Score",   f"{bundle['auc']:.3f}",      PALETTE["green"],  "🎯"),
        (c2,"Accuracy",        f"{bundle['accuracy']:.1%}",  PALETTE["accent"], "✅"),
        (c3,"Precision",       f"{bundle['precision']:.1%}", PALETTE["purple"], "🎯"),
        (c4,"F1 Score",        f"{bundle['f1']:.1%}",        PALETTE["amber"],  "📊"),
    ]
    for col, lbl, val, color, icon in metrics:
        col.markdown(f"""
        <div class='kpi-card' data-icon='{icon}' style='border-top-color:{color};text-align:center;'>
          <div class='kpi-label'>{lbl}</div>
          <div class='kpi-val' style='color:{color};font-size:1.8rem;'>{val}</div>
          <div class='kpi-sub'>5-fold CV AUC: {bundle['cv_scores'].mean():.3f} ± {bundle['cv_scores'].std():.3f}</div>
        </div>""", unsafe_allow_html=True)

    # ── Feature importance + ROC ───────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Feature Importance & ROC Curve</div>", unsafe_allow_html=True)
    left, right = st.columns(2)

    with left:
        fi = bundle["fi"]
        fig_fi = go.Figure(go.Bar(
            y=fi["feature"], x=fi["importance"],
            orientation="h",
            marker=dict(
                color=fi["importance"],
                colorscale=[[0,"#D6EAF8"],[0.5,"#2E86C1"],[1,"#1B4F72"]],
                showscale=False,
                line=dict(width=0),
            ),
            text=[f"{v:.3f}" for v in fi["importance"]],
            textposition="outside",
        ))
        fig_fi.update_layout(
            title="Feature Importance (Gini)",
            height=340, paper_bgcolor="white", plot_bgcolor="white",
            xaxis=dict(showgrid=True, gridcolor="#F0F4F8", title="Importance"),
            yaxis=dict(showgrid=False),
            margin=dict(t=35,b=10,l=10,r=15),
        )
        st.plotly_chart(fig_fi, use_container_width=True)

    with right:
        fig_roc = go.Figure()
        fig_roc.add_trace(go.Scatter(
            x=bundle["fpr"], y=bundle["tpr"],
            mode="lines", name=f"ROC (AUC = {bundle['auc']:.3f})",
            line=dict(color=PALETTE["accent"], width=2.5),
            fill="tozeroy", fillcolor="rgba(46,134,193,0.08)"
        ))
        fig_roc.add_trace(go.Scatter(
            x=[0,1], y=[0,1], mode="lines", name="Random",
            line=dict(color=PALETTE["red"], dash="dash", width=1.5)
        ))
        fig_roc.update_layout(
            title="ROC Curve",
            height=340, paper_bgcolor="white", plot_bgcolor="white",
            xaxis=dict(title="False Positive Rate", showgrid=True, gridcolor="#F0F4F8"),
            yaxis=dict(title="True Positive Rate",  showgrid=True, gridcolor="#F0F4F8"),
            legend=dict(x=0.55, y=0.1),
            margin=dict(t=35,b=10,l=15,r=10),
        )
        st.plotly_chart(fig_roc, use_container_width=True)

    # ── Confusion matrix ───────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Confusion Matrix</div>", unsafe_allow_html=True)
    cm = bundle["cm"]
    labels = ["Not OTIF","OTIF"]
    fig_cm = go.Figure(go.Heatmap(
        z=cm, x=labels, y=labels,
        colorscale=[[0,"#D6EAF8"],[1,"#1B4F72"]],
        text=cm, texttemplate="%{text}",
        textfont=dict(size=18, family="JetBrains Mono"),
        showscale=False,
    ))
    fig_cm.update_layout(
        height=280, paper_bgcolor="white",
        xaxis=dict(title="Predicted"), yaxis=dict(title="Actual"),
        margin=dict(t=10,b=10,l=10,r=10)
    )
    col_cm, col_rep = st.columns(2)
    col_cm.plotly_chart(fig_cm, use_container_width=True)

    rep = bundle["report"]
    rep_df = pd.DataFrame({
        "Class":     ["Not OTIF (0)", "OTIF (1)", "Macro Avg"],
        "Precision": [f"{rep['0']['precision']:.3f}", f"{rep['1']['precision']:.3f}", f"{rep['macro avg']['precision']:.3f}"],
        "Recall":    [f"{rep['0']['recall']:.3f}",    f"{rep['1']['recall']:.3f}",    f"{rep['macro avg']['recall']:.3f}"],
        "F1-Score":  [f"{rep['0']['f1-score']:.3f}",  f"{rep['1']['f1-score']:.3f}",  f"{rep['macro avg']['f1-score']:.3f}"],
        "Support":   [f"{int(rep['0']['support'])}",  f"{int(rep['1']['support'])}",  f"{int(rep['macro avg']['support'])}"],
    })
    col_rep.markdown("<div class='sec-title' style='margin-top:.5rem;'>Classification Report</div>", unsafe_allow_html=True)
    col_rep.dataframe(rep_df, use_container_width=True, hide_index=True)

    # ── Live predictor ────────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>🔮 Live Order OTIF Predictor</div>", unsafe_allow_html=True)
    st.markdown("<p style='color:#626567;font-size:.85rem;'>Configure a new order below and the model will predict its OTIF probability in real-time.</p>", unsafe_allow_html=True)

    with st.form("predict_form"):
        p1,p2,p3 = st.columns(3)
        city        = p1.selectbox("City",              df["city"].unique().tolist())
        carrier     = p2.selectbox("Shipping Carrier",  df["shipping_carrier"].unique().tolist())
        transport   = p3.selectbox("Transport Mode",    df["transportation_mode"].unique().tolist())

        p4,p5,p6 = st.columns(3)
        prod_type   = p4.selectbox("Product Type",      df["product_type"].unique().tolist())
        supplier    = p5.selectbox("Supplier",          df["supplier_name"].unique().tolist())
        lead_time   = p6.slider("Lead Time (days)",     1, 14, 5)

        p7,p8,p9 = st.columns(3)
        order_qty   = p7.number_input("Order Qty",      10, 1000, 200)
        month_num   = p8.slider("Month",                1, 12, 3)
        ot_tgt      = p9.slider("OT Target %",          70, 95, 85)

        submitted = st.form_submit_button("🎯 Predict OTIF", use_container_width=True)

    if submitted:
        inp = {
            "city": city, "shipping_carrier": carrier,
            "transportation_mode": transport, "product_type": prod_type,
            "supplier_name": supplier, "lead_time_days": lead_time,
            "order_qty": order_qty, "day_of_week": 1,
            "month_num": month_num, "quarter": (month_num-1)//3+1,
            "ot_target": ot_tgt, "if_target": ot_tgt-5,
        }
        result = predict_single(bundle, inp)
        prob   = result["probability"]
        pred   = result["prediction"]

        col_g, col_t = st.columns(2)
        color = PALETTE["green"] if prob >= 70 else (PALETTE["amber"] if prob >= 50 else PALETTE["red"])
        label = "✅ OTIF Likely" if pred == 1 else "❌ OTIF Unlikely"

        fig_g = go.Figure(go.Indicator(
            mode="gauge+number",
            value=prob,
            number={"suffix":"%","font":{"size":42,"family":"JetBrains Mono","color":color}},
            title={"text":f"<b>{label}</b>","font":{"size":14,"color":"#1C2833"}},
            gauge={
                "axis":{"range":[0,100],"tickcolor":"#BDC3C7"},
                "bar":{"color":color,"thickness":0.3},
                "bgcolor":"#F4F6F9",
                "steps":[{"range":[0,50],"color":"#FDEDEC"},
                         {"range":[50,70],"color":"#FEF9E7"},
                         {"range":[70,100],"color":"#D5F5E3"}],
                "threshold":{"line":{"color":"#1C2833","width":3},"value":70,"thickness":0.8},
            }
        ))
        fig_g.update_layout(height=260,paper_bgcolor="white",margin=dict(t=40,b=10,l=20,r=20))
        col_g.plotly_chart(fig_g, use_container_width=True)

        col_t.markdown(f"""
        <div class='kpi-card' style='border-top-color:{color};margin-top:1rem;'>
          <div class='kpi-label'>Prediction Summary</div>
          <div style='margin-top:.8rem;'>
            <b>City:</b> {city}<br>
            <b>Carrier:</b> {carrier}<br>
            <b>Product:</b> {prod_type}<br>
            <b>Lead Time:</b> {lead_time} days<br>
            <b>Order Qty:</b> {order_qty:,}<br><br>
            <div style='font-size:1.1rem;font-weight:800;color:{color};'>{label}</div>
            <div style='font-size:.85rem;color:#626567;'>OTIF Probability: {prob:.1f}%</div>
          </div>
        </div>""", unsafe_allow_html=True)
