"""Page: What-If Scenario Simulator"""
import sys, os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path: sys.path.insert(0, _ROOT)

from data_loader import PALETTE, CITY_COLORS, load_raw

def simulate(df: pd.DataFrame, params: dict) -> dict:
    """Apply what-if parameter changes and recompute KPIs."""
    sim = df.copy()

    # Carrier swap: remove orders from old carrier, boost OTIF for all
    if params["carrier_from"] != "None":
        mask = sim["shipping_carrier"] == params["carrier_from"]
        sim.loc[mask, "on_time"] = (
            sim.loc[mask, "on_time"].astype(float) * params["carrier_ot_boost"]
        ).clip(0, 1).round().astype(int)

    # Lead time change: shorter lead → better on_time
    lt_factor = max(0.5, 1 - (params["lead_reduction"] / 100))
    sim["lead_time_adj"] = (sim["lead_time_days"] * lt_factor).round()
    sim["on_time"] = np.where(
        sim["lead_time_adj"] <= 3,
        (sim["on_time"] * 1.15).clip(0, 1).round().astype(int),
        sim["on_time"]
    )

    # IF improvement via stock increase
    stock_boost = 1 + params["stock_increase"] / 100
    sim["in_full"] = (sim["in_full"].astype(float) * stock_boost).clip(0, 1).round().astype(int)

    # Defect reduction → IF improvement
    defect_gain = params["defect_reduction"] / 100
    sim["in_full"] = ((sim["in_full"].astype(float) + defect_gain * 0.5).clip(0, 1)).round().astype(int)

    # City-specific OTIF boost
    if params["boost_city"] != "None":
        cmask = sim["city"] == params["boost_city"]
        sim.loc[cmask, "on_time"] = (sim.loc[cmask, "on_time"].astype(float) * (1 + params["city_boost"]/100)).clip(0,1).round().astype(int)
        sim.loc[cmask, "in_full"] = (sim.loc[cmask, "in_full"].astype(float) * (1 + params["city_boost"]/100*0.5)).clip(0,1).round().astype(int)

    sim["otif"] = (sim["on_time"] & sim["in_full"]).astype(int)

    return {
        "ot_pct":   sim["on_time"].mean() * 100,
        "if_pct":   sim["in_full"].mean() * 100,
        "otif_pct": sim["otif"].mean()    * 100,
        "df":       sim,
    }

def render():
    st.markdown("""
    <div class='page-banner'>
      <h1>🔧 What-If Scenario Simulator</h1>
      <p>Interactively model operational changes · see OTIF impact instantly · compare scenarios</p>
    </div>""", unsafe_allow_html=True)

    df = st.session_state.get("df", load_raw())
    if df.empty: st.warning("No data."); return

    base_ot   = df["on_time"].mean() * 100
    base_if   = df["in_full"].mean() * 100
    base_otif = df["otif"].mean()    * 100

    st.markdown("<div class='sec-title'>⚙️ Configure Scenario Parameters</div>", unsafe_allow_html=True)

    with st.form("whatif_form"):
        st.markdown("**Carrier Intervention**")
        w1,w2 = st.columns(2)
        carrier_from  = w1.selectbox("Underperforming Carrier (target)", ["None"]+sorted(df["shipping_carrier"].unique()))
        carrier_boost = w2.slider("OT Boost for that Carrier (%)", 0, 50, 15,
                                   help="Simulates switching/improving this carrier")

        st.markdown("**Lead Time & Inventory**")
        w3,w4 = st.columns(2)
        lead_red    = w3.slider("Lead Time Reduction (%)", 0, 50, 20)
        stock_inc   = w4.slider("Stock Level Increase (%)", 0, 50, 15)

        st.markdown("**Quality & City Focus**")
        w5,w6 = st.columns(2)
        defect_red  = w5.slider("Defect Rate Reduction (%)", 0, 80, 30)
        boost_city  = w6.selectbox("Priority City Boost", ["None"]+sorted(df["city"].unique()))
        city_boost  = st.slider("City OTIF Boost (%)", 0, 30, 10) if boost_city != "None" else 0

        run = st.form_submit_button("▶️ Run Simulation", use_container_width=True)

    if run:
        params = {
            "carrier_from":   carrier_from,
            "carrier_ot_boost": 1 + carrier_boost/100,
            "lead_reduction": lead_red,
            "stock_increase": stock_inc,
            "defect_reduction": defect_red,
            "boost_city":     boost_city,
            "city_boost":     city_boost,
        }
        with st.spinner("⚙️ Running simulation…"):
            result = simulate(df, params)

        sim_ot   = result["ot_pct"]
        sim_if   = result["if_pct"]
        sim_otif = result["otif_pct"]

        # ── Baseline vs Simulated ─────────────────────────────────────────────
        st.markdown("<div class='sec-title'>Baseline vs Simulated Results</div>", unsafe_allow_html=True)
        cols = st.columns(3)
        for col, lbl, base, sim, color in [
            (cols[0],"On-Time %",  base_ot,   sim_ot,   PALETTE["accent"]),
            (cols[1],"In-Full %",  base_if,   sim_if,   PALETTE["purple"]),
            (cols[2],"OTIF %",     base_otif, sim_otif, PALETTE["green"]),
        ]:
            delta = sim - base
            sign  = "▲" if delta >= 0 else "▼"
            dcol  = PALETTE["green"] if delta >= 0 else PALETTE["red"]
            col.markdown(f"""
            <div class='kpi-card' style='border-top-color:{color};'>
              <div class='kpi-label'>{lbl}</div>
              <div style='display:flex;align-items:flex-end;gap:.8rem;'>
                <div>
                  <div style='font-size:.7rem;color:#7F8C8D;'>Before</div>
                  <div class='kpi-val' style='font-size:1.6rem;color:#BDC3C7;'>{base:.1f}%</div>
                </div>
                <div style='font-size:1.5rem;color:{dcol};font-weight:700;padding-bottom:.3rem;'>→</div>
                <div>
                  <div style='font-size:.7rem;color:#7F8C8D;'>After</div>
                  <div class='kpi-val' style='font-size:1.6rem;color:{color};'>{sim:.1f}%</div>
                </div>
              </div>
              <div class='kpi-sub' style='margin-top:.4rem;'>
                <span style='color:{dcol};font-weight:700;'>{sign}{abs(delta):.1f}%</span> change
              </div>
            </div>""", unsafe_allow_html=True)

        # ── Waterfall of improvements ─────────────────────────────────────────
        st.markdown("<div class='sec-title'>OTIF Improvement Waterfall</div>", unsafe_allow_html=True)
        measures = ["absolute","relative","relative","relative","relative","total"]
        labels   = ["Baseline OTIF%","Carrier Fix","Lead Time","Stock Boost","Defect Fix","Simulated OTIF%"]

        c_gain  = min(carrier_boost * 0.3, 15)  if carrier_from != "None" else 0
        lt_gain = lead_red   * 0.12
        st_gain = stock_inc  * 0.15
        df_gain = defect_red * 0.05
        total_gain = sim_otif - base_otif

        values = [base_otif, c_gain, lt_gain, st_gain, df_gain,
                  sim_otif]

        fig_wf = go.Figure(go.Waterfall(
            measure=measures,
            x=labels,
            y=[base_otif, c_gain, lt_gain, st_gain, df_gain, sim_otif],
            connector=dict(line=dict(color="#BDC3C7", width=1)),
            increasing=dict(marker_color=PALETTE["green"]),
            decreasing=dict(marker_color=PALETTE["red"]),
            totals=dict(marker_color=PALETTE["accent"]),
            text=[f"{v:.1f}%" for v in values],
            textposition="outside",
        ))
        fig_wf.update_layout(height=340, paper_bgcolor="white", plot_bgcolor="white",
                              yaxis=dict(showgrid=True, gridcolor="#F0F4F8", title="OTIF%"),
                              xaxis=dict(showgrid=False),
                              margin=dict(t=15,b=15,l=15,r=15))
        st.plotly_chart(fig_wf, use_container_width=True)

        # ── City impact table ─────────────────────────────────────────────────
        st.markdown("<div class='sec-title'>City-Level Impact</div>", unsafe_allow_html=True)
        sim_df = result["df"]
        base_city = df.groupby("city")["otif"].mean().mul(100).round(1)
        sim_city  = sim_df.groupby("city")["otif"].mean().mul(100).round(1)
        impact = pd.DataFrame({"Baseline OTIF%":base_city,"Simulated OTIF%":sim_city}).reset_index()
        impact.columns=["City","Baseline OTIF%","Simulated OTIF%"]
        impact["Δ Change"] = (impact["Simulated OTIF%"] - impact["Baseline OTIF%"]).round(1)
        impact["Status"]   = impact["Δ Change"].apply(lambda x:"✅ Improved" if x>0 else("⚠️ No Change" if x==0 else "❌ Worse"))

        def _hl(v):
            if not isinstance(v,float): return ""
            if v>0: return "background:#D5F5E3;color:#1E8449;font-weight:700"
            if v<0: return "background:#FDEDEC;color:#C0392B;font-weight:700"
            return ""
        st.dataframe(impact.style.map(_hl,subset=["Δ Change"]),
                     use_container_width=True, hide_index=True)

        # ── Revenue impact ────────────────────────────────────────────────────
        rev_base = df["revenue_PKR"].sum()
        rev_uplift = rev_base * (sim_otif - base_otif) / 100 * 0.05
        st.markdown(f"""
        <div class='kpi-card' style='border-top-color:{PALETTE["green"]};margin-top:1rem;'>
          <div class='kpi-label'>💰 Estimated Revenue Uplift from OTIF Improvement</div>
          <div class='kpi-val' style='color:{PALETTE["green"]};'>₨ {rev_uplift/1e6:.2f}M</div>
          <div class='kpi-sub'>Based on 5% revenue sensitivity per 1% OTIF improvement</div>
        </div>""", unsafe_allow_html=True)

    else:
        st.info("👆 Configure parameters above and click **Run Simulation** to see results.")
