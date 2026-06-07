"""Page: Demand & OTIF Forecasting"""
import sys, os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path: sys.path.insert(0, _ROOT)

from data_loader import PALETTE, CITY_COLORS, load_raw
from ml.forecasting import forecast_series, prepare_daily

def render():
    st.markdown("""
    <div class='page-banner'>
      <h1>📈 Demand Forecasting</h1>
      <p>Exponential Smoothing · 30-day ahead forecasts · 95% confidence intervals · trend decomposition</p>
    </div>""", unsafe_allow_html=True)

    df = st.session_state.get("df", load_raw())
    if df.empty: st.warning("No data."); return

    # ── Controls ──────────────────────────────────────────────────────────────
    col1, col2, col3 = st.columns(3)
    metric  = col1.selectbox("Forecast Metric",
                              ["orders","otif_pct","revenue"], index=0,
                              format_func=lambda x: {
                                  "orders":   "Order Volume",
                                  "otif_pct": "OTIF %",
                                  "revenue":  "Revenue (PKR)"
                              }[x])
    city    = col2.selectbox("City", ["All"] + sorted(df["city"].unique().tolist()))
    horizon = col3.slider("Forecast Horizon (days)", 7, 60, 30)

    mlbl = {"orders":"Order Volume","otif_pct":"OTIF %","revenue":"Revenue (PKR)"}[metric]

    # ── Fit & forecast ────────────────────────────────────────────────────────
    with st.spinner("⚙️ Fitting model…"):
        series   = prepare_daily(df, metric, city)
        forecast = forecast_series(series, periods=horizon)

    # ── Convert forecast start to plain string for vline ─────────────────────
    # add_vline with Timestamp causes errors on newer pandas/plotly — use string
    vline_x = str(series.index[-1].date())

    st.markdown(f"<div class='sec-title'>{horizon}-Day {mlbl} Forecast — {city}</div>",
                unsafe_allow_html=True)

    fig = go.Figure()

    # Historical
    fig.add_trace(go.Scatter(
        x=series.index.astype(str), y=series.values,
        mode="lines", name="Historical",
        line=dict(color=PALETTE["primary"], width=1.8),
        hovertemplate="Date: %{x}<br>Actual: %{y:,.1f}<extra></extra>",
    ))

    # 7-day rolling mean
    rolling = series.rolling(7, min_periods=1).mean()
    fig.add_trace(go.Scatter(
        x=rolling.index.astype(str), y=rolling.values,
        mode="lines", name="7-Day Rolling Mean",
        line=dict(color=PALETTE["accent"], width=2.5, dash="dot"),
        hovertemplate="Date: %{x}<br>Rolling Avg: %{y:,.1f}<extra></extra>",
    ))

    # Confidence band
    fc_x_str     = forecast["ds"].dt.strftime("%Y-%m-%d").tolist()
    fc_x_rev_str = fc_x_str[::-1]
    fig.add_trace(go.Scatter(
        x=fc_x_str + fc_x_rev_str,
        y=pd.concat([forecast["yhat_upper"], forecast["yhat_lower"][::-1]]).tolist(),
        fill="toself",
        fillcolor="rgba(46,134,193,0.12)",
        line=dict(color="rgba(0,0,0,0)"),
        name="95% CI",
        hoverinfo="skip",
    ))

    # Forecast line
    fig.add_trace(go.Scatter(
        x=fc_x_str, y=forecast["yhat"].tolist(),
        mode="lines+markers", name="Forecast",
        line=dict(color=PALETTE["green"], width=2.5),
        marker=dict(size=5, color=PALETTE["green"]),
        hovertemplate="Date: %{x}<br>Forecast: %{y:,.1f}<extra></extra>",
    ))

    # Vertical divider line via shape (avoids Timestamp bug)
    fig.add_shape(
        type="line",
        x0=vline_x, x1=vline_x, y0=0, y1=1,
        xref="x", yref="paper",
        line=dict(color=PALETTE["red"], width=1.8, dash="dash"),
    )
    fig.add_annotation(
        x=vline_x, y=0.98, xref="x", yref="paper",
        text="Forecast Start", showarrow=False,
        font=dict(color=PALETTE["red"], size=11),
        xanchor="left", bgcolor="rgba(255,255,255,0.7)",
    )

    fig.update_layout(
        height=380, paper_bgcolor="white", plot_bgcolor="white",
        xaxis=dict(showgrid=False, title="Date", tickangle=-30),
        yaxis=dict(showgrid=True, gridcolor="#F0F4F8", title=mlbl),
        legend=dict(orientation="h", y=1.08, x=0),
        hovermode="x unified",
        margin=dict(t=20, b=50, l=20, r=20),
    )
    st.plotly_chart(fig, use_container_width=True)

    # ── Summary stats ─────────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Forecast Summary</div>", unsafe_allow_html=True)
    s1, s2, s3, s4 = st.columns(4)
    avg_hist = float(series[-30:].mean()) if len(series) >= 30 else float(series.mean())
    avg_fore = float(forecast["yhat"].mean())
    change   = ((avg_fore - avg_hist) / avg_hist * 100) if avg_hist else 0
    trend    = "📈 Upward" if change > 2 else ("📉 Downward" if change < -2 else "➡️ Stable")
    peak_day = forecast.loc[forecast["yhat"].idxmax(), "ds"]

    def _sc(col, lbl, val, sub, color):
        col.markdown(f"""<div class='kpi-card' style='border-top-color:{color};'>
          <div class='kpi-label'>{lbl}</div>
          <div class='kpi-val' style='font-size:1.5rem;color:{color};'>{val}</div>
          <div class='kpi-sub'>{sub}</div></div>""", unsafe_allow_html=True)

    _sc(s1, "Avg Forecast/Day",  f"{avg_fore:,.1f}",          mlbl,             PALETTE["accent"])
    _sc(s2, "vs Last 30 Days",   f"{change:+.1f}%",           "Change",         PALETTE["green"] if change >= 0 else PALETTE["red"])
    _sc(s3, "Trend Direction",   trend,                        f"{horizon}-day", PALETTE["purple"])
    _sc(s4, "Peak Forecast Day", peak_day.strftime("%d %b"),   f"Max: {forecast['yhat'].max():,.1f}", PALETTE["amber"])

    # ── Per-city comparison ────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Per-City Forecast Comparison</div>", unsafe_allow_html=True)
    fig2 = go.Figure()
    for c in sorted(df["city"].unique()):
        s2c  = prepare_daily(df, metric, c)
        fc2  = forecast_series(s2c, periods=horizon)
        clr  = CITY_COLORS.get(c, PALETTE["accent"])

        hist30 = s2c[-30:]
        fig2.add_trace(go.Scatter(
            x=hist30.index.astype(str), y=hist30.values,
            name=f"{c} (hist)",
            line=dict(color=clr, width=1.5, dash="dot"),
        ))
        fig2.add_trace(go.Scatter(
            x=fc2["ds"].dt.strftime("%Y-%m-%d").tolist(),
            y=fc2["yhat"].tolist(),
            name=f"{c} (forecast)",
            line=dict(color=clr, width=2.5),
        ))

    fig2.add_shape(
        type="line",
        x0=vline_x, x1=vline_x, y0=0, y1=1,
        xref="x", yref="paper",
        line=dict(color=PALETTE["red"], width=1.5, dash="dash"),
    )
    fig2.update_layout(
        height=320, paper_bgcolor="white", plot_bgcolor="white",
        xaxis=dict(showgrid=False, tickangle=-30),
        yaxis=dict(showgrid=True, gridcolor="#F0F4F8", title=mlbl),
        legend=dict(orientation="h", y=1.1),
        margin=dict(t=15, b=50, l=15, r=15),
        hovermode="x unified",
    )
    st.plotly_chart(fig2, use_container_width=True)

    # ── Forecast table ─────────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Forecast Table (Next 30 Days)</div>", unsafe_allow_html=True)
    tbl = forecast.copy()
    tbl["ds"]         = tbl["ds"].dt.strftime("%d %b %Y")
    tbl["yhat"]       = tbl["yhat"].round(2)
    tbl["yhat_lower"] = tbl["yhat_lower"].round(2)
    tbl["yhat_upper"] = tbl["yhat_upper"].round(2)
    tbl.columns       = ["Date","Forecast","Lower Bound","Upper Bound"]
    st.dataframe(tbl, use_container_width=True, height=320, hide_index=True)
