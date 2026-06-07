"""Page: Anomaly Detection — Auto-flagging OTIF drops"""
import sys, os
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path: sys.path.insert(0, _ROOT)

from data_loader import PALETTE, CITY_COLORS, load_raw
from ml.anomaly_detection import detect_anomalies_by_city, get_alert_summary

def render():
    st.markdown("""
    <div class='page-banner'>
      <h1>🚨 Anomaly Detection</h1>
      <p>Z-score statistical detection · auto-flagged OTIF drops · severity classification · active alerts</p>
    </div>""", unsafe_allow_html=True)

    df = st.session_state.get("df", load_raw())
    if df.empty:
        st.warning("No data."); return

    # ── Controls ──────────────────────────────────────────────────────────────
    c1, c2, c3 = st.columns(3)
    metric    = c1.selectbox("Metric", ["otif","on_time","in_full"],
                              format_func=lambda x: {"otif":"OTIF%","on_time":"OT%","in_full":"IF%"}[x])
    threshold = c2.slider("Z-score Threshold", 1.0, 4.0, 2.0, 0.1)
    window    = c3.slider("Rolling Window (weeks)", 2, 8, 4)
    mlbl = {"otif":"OTIF%","on_time":"OT%","in_full":"IF%"}[metric]

    # ── Alert summary cards ────────────────────────────────────────────────────
    alerts = get_alert_summary(df)
    active = alerts[alerts["Severity"] != "🟢 Normal"] if not alerts.empty else pd.DataFrame()

    a1, a2, a3 = st.columns(3)
    crit = (active["Severity"] == "🔴 Critical").sum() if not active.empty else 0
    high = (active["Severity"] == "🟠 High").sum()    if not active.empty else 0
    med  = (active["Severity"] == "🟡 Medium").sum()  if not active.empty else 0

    for col, lbl, val, color in [
        (a1,"🔴 Critical Alerts", crit, PALETTE["red"]),
        (a2,"🟠 High Alerts",     high, "#E67E22"),
        (a3,"🟡 Medium Alerts",   med,  PALETTE["amber"]),
    ]:
        col.markdown(f"""
        <div class='kpi-card' style='border-top-color:{color};text-align:center;'>
          <div class='kpi-label'>{lbl}</div>
          <div class='kpi-val' style='color:{color};'>{val}</div>
        </div>""", unsafe_allow_html=True)

    # ── Per-city anomaly charts ────────────────────────────────────────────────
    st.markdown(f"<div class='sec-title'>Weekly {mlbl} — Anomaly Detection by City</div>",
                unsafe_allow_html=True)

    city_results = detect_anomalies_by_city(df, metric, window, threshold)

    for city, wdf in sorted(city_results.items()):
        line_color = CITY_COLORS.get(city, PALETTE["accent"])
        n_anom     = int(wdf["anomaly"].sum())

        with st.expander(f"🏙️ {city}  —  {n_anom} anomal{'y' if n_anom==1 else 'ies'} detected",
                         expanded=(n_anom > 0)):

            fig = go.Figure()

            # ── 1. Confidence band ─────────────────────────────────────────
            upper = (wdf["rolling_mean"] + threshold * wdf["rolling_std"]).clip(upper=100)
            lower = (wdf["rolling_mean"] - threshold * wdf["rolling_std"]).clip(lower=0)
            x_band = pd.concat([wdf["week"], wdf["week"][::-1]], ignore_index=True)
            y_band = pd.concat([upper,        lower[::-1]],        ignore_index=True)
            fig.add_trace(go.Scatter(
                x=x_band, y=y_band,
                fill="toself",
                fillcolor="rgba(46,134,193,0.10)",
                line=dict(color="rgba(0,0,0,0)"),
                name=f"±{threshold:.1f}σ Band",
                hoverinfo="skip",
            ))

            # ── 2. Rolling baseline ────────────────────────────────────────
            fig.add_trace(go.Scatter(
                x=wdf["week"], y=wdf["rolling_mean"],
                mode="lines",
                name="Baseline",
                line=dict(color="#95A5A6", dash="dash", width=1.5),
                hovertemplate="Baseline: %{y:.1f}%<extra></extra>",
            ))

            # ── 3. Normal weeks ────────────────────────────────────────────
            normal = wdf[~wdf["anomaly"]]
            fig.add_trace(go.Scatter(
                x=normal["week"], y=normal["value"],
                mode="lines+markers",
                name=f"Normal {mlbl}",
                line=dict(color=line_color, width=2.5),
                marker=dict(size=6, color=line_color),
                hovertemplate=f"Week: %{{x|%d %b}}<br>{mlbl}: %{{y:.1f}}%<extra></extra>",
            ))

            # ── 4. Anomaly weeks (separate trace, no text on chart) ────────
            anom = wdf[wdf["anomaly"]].copy()
            if not anom.empty:
                fig.add_trace(go.Scatter(
                    x=anom["week"],
                    y=anom["value"],
                    mode="markers",
                    name="⚠️ Anomaly",
                    marker=dict(
                        symbol="star",
                        size=18,
                        color=PALETTE["red"],
                        line=dict(color="white", width=1.5),
                    ),
                    customdata=list(zip(
                        anom["rolling_mean"].round(1),
                        anom["delta_pct"].round(1),
                        anom["z_score"].round(2),
                        anom["severity"],
                    )),
                    hovertemplate=(
                        "<b>⚠️ ANOMALY</b><br>"
                        "Week: %{x|%d %b %Y}<br>"
                        f"Actual {mlbl}: %{{y:.1f}}%<br>"
                        "Baseline: %{customdata[0]}%<br>"
                        "Drop: %{customdata[1]}%<br>"
                        "Z-Score: %{customdata[2]}<br>"
                        "Severity: %{customdata[3]}"
                        "<extra></extra>"
                    ),
                ))

            fig.update_layout(
                height=300,
                paper_bgcolor="white",
                plot_bgcolor="white",
                xaxis=dict(
                    showgrid=False,
                    tickformat="%b %Y",
                    tickangle=-30,
                    title="",
                ),
                yaxis=dict(
                    showgrid=True,
                    gridcolor="#F0F4F8",
                    title=mlbl,
                    range=[0, 105],
                    ticksuffix="%",
                ),
                legend=dict(
                    orientation="h",
                    y=1.18,
                    x=0,
                    bgcolor="rgba(0,0,0,0)",
                    font=dict(size=11),
                ),
                margin=dict(t=5, b=50, l=50, r=20),
                hovermode="closest",
            )
            st.plotly_chart(fig, use_container_width=True)

            # ── Anomaly detail table (below chart, NO on-chart text) ───────
            if not anom.empty:
                st.markdown(
                    "<div style='font-size:.8rem;font-weight:700;color:#C0392B;"
                    "margin-bottom:.3rem;'>⚠️ Anomaly Details</div>",
                    unsafe_allow_html=True
                )
                tbl = anom[["week","value","rolling_mean","delta_pct","z_score","severity"]].copy()
                tbl.columns = ["Week","Actual %","Baseline %","Drop %","Z-Score","Severity"]
                tbl["Week"]       = tbl["Week"].dt.strftime("%d %b %Y")
                tbl["Actual %"]   = tbl["Actual %"].round(1)
                tbl["Baseline %"] = tbl["Baseline %"].round(1)
                tbl["Drop %"]     = tbl["Drop %"].round(1)
                tbl["Z-Score"]    = tbl["Z-Score"].round(2)

                def _sev(v):
                    if "Critical" in str(v): return "background:#FDEDEC;color:#C0392B;font-weight:700"
                    if "High"     in str(v): return "background:#FEF3E2;color:#E67E22;font-weight:700"
                    if "Medium"   in str(v): return "background:#FEF9E7;color:#D4AC0D;font-weight:700"
                    return ""
                def _drop(v):
                    if isinstance(v, float) and v < -5:
                        return "background:#FDEDEC;color:#C0392B;font-weight:700"
                    return ""

                st.dataframe(
                    tbl.style.map(_sev, subset=["Severity"]).map(_drop, subset=["Drop %"]),
                    use_container_width=True, hide_index=True
                )

    # ── All active alerts ──────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>📋 All Active Alerts (All Metrics × All Cities)</div>",
                unsafe_allow_html=True)

    if active.empty:
        st.success("✅ No anomalies detected. Try lowering the Z-score threshold.")
    else:
        def _hl(v):
            if "Critical" in str(v): return "background:#FDEDEC;color:#C0392B;font-weight:700"
            if "High"     in str(v): return "background:#FEF3E2;color:#E67E22;font-weight:700"
            if "Medium"   in str(v): return "background:#FEF9E7;color:#D4AC0D;font-weight:700"
            return ""
        st.dataframe(
            active.style.map(_hl, subset=["Severity"]),
            use_container_width=True, height=360, hide_index=True
        )
