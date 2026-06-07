"""Page: Executive PDF Report Generator"""
import sys, os
import streamlit as st
import pandas as pd
from datetime import datetime

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path: sys.path.insert(0, _ROOT)

from data_loader import PALETTE, kpis, load_raw
from ml.report_generator import generate_pdf
from ml.anomaly_detection import get_alert_summary

def render():
    st.markdown("""
    <div class='page-banner'>
      <h1>📄 Executive PDF Report</h1>
      <p>Auto-generate a branded professional PDF with KPIs · city analysis · customer risk · anomaly alerts</p>
    </div>""", unsafe_allow_html=True)

    df = st.session_state.get("df", load_raw())
    if df.empty: st.warning("No data."); return

    k       = kpis(df)
    alerts  = get_alert_summary(df)
    active  = alerts[alerts["Severity"] != "🟢 Normal"] if not alerts.empty else pd.DataFrame()

    # ── Preview ───────────────────────────────────────────────────────────────
    st.markdown("<div class='sec-title'>Report Preview</div>", unsafe_allow_html=True)

    col1,col2 = st.columns(2)
    with col1:
        st.markdown(f"""
        <div class='kpi-card' style='border-top-color:{PALETTE["primary"]};'>
          <div class='kpi-label'>Report Will Include</div>
          <div style='margin-top:.8rem;font-size:.88rem;color:#2C3E50;line-height:1.9;'>
            ✅ Executive KPI Summary (OT%, IF%, OTIF%, Fill Rate)<br>
            ✅ Revenue & Order Volume<br>
            ✅ City-wise Performance Table<br>
            ✅ Customer Risk Assessment (🔴🟡🟢)<br>
            ✅ Active Anomaly Alerts ({len(active)} found)<br>
            ✅ Professional PakMart Foods branding<br>
            ✅ Timestamp & confidentiality notice
          </div>
        </div>""", unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class='kpi-card' style='border-top-color:{PALETTE["accent"]};'>
          <div class='kpi-label'>Current Data Summary</div>
          <div style='margin-top:.8rem;font-size:.88rem;color:#2C3E50;line-height:1.9;'>
            📋 <b>{k['total_orders']:,}</b> Orders included<br>
            🏙️ <b>{df['city'].nunique()}</b> Cities<br>
            👥 <b>{df['customer'].nunique()}</b> Customers<br>
            📅 <b>{df['order_date'].min().strftime('%d %b')} – {df['order_date'].max().strftime('%d %b %Y')}</b><br>
            📊 OTIF%: <b>{k['otif_pct']:.1f}%</b><br>
            💰 Revenue: <b>₨{k['total_revenue']/1e6:.1f}M</b><br>
            🚨 Active Alerts: <b>{len(active)}</b>
          </div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<div class='sec-title'>Generate Report</div>", unsafe_allow_html=True)

    with st.form("pdf_form"):
        r1,r2 = st.columns(2)
        report_title = r1.text_input("Report Title", "Supply Chain OTIF Executive Report")
        period_label = r2.text_input("Period Label", "Jan – Jun 2024")
        include_alerts = st.checkbox("Include Anomaly Alerts Section", value=True)
        generate_btn = st.form_submit_button("📄 Generate PDF Report", use_container_width=True)

    if generate_btn:
        with st.spinner("📝 Generating professional PDF report…"):
            try:
                alert_df = active if include_alerts and not active.empty else pd.DataFrame()
                pdf_bytes = generate_pdf(df, k, alert_df)

                fname = f"PakMart_OTIF_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"

                st.success("✅ PDF report generated successfully!")

                st.download_button(
                    label="⬇️ Download Executive PDF Report",
                    data=pdf_bytes,
                    file_name=fname,
                    mime="application/pdf",
                    use_container_width=True,
                )

                st.markdown(f"""
                <div class='kpi-card' style='border-top-color:{PALETTE["green"]};margin-top:1rem;text-align:center;'>
                  <div class='kpi-label'>Report Ready</div>
                  <div style='font-size:1.1rem;font-weight:700;color:{PALETTE["green"]};margin-top:.5rem;'>
                    📄 {fname}
                  </div>
                  <div class='kpi-sub'>Click the button above to download</div>
                </div>""", unsafe_allow_html=True)

            except Exception as e:
                st.error(f"❌ PDF generation failed: {e}")
                st.info("Make sure `reportlab` is installed: `pip install reportlab`")

    # ── Active alerts preview ─────────────────────────────────────────────────
    if not active.empty:
        st.markdown("<div class='sec-title'>⚠️ Anomaly Alerts in Report</div>", unsafe_allow_html=True)
        def _hl(v):
            if "Critical" in str(v): return "background:#FDEDEC;color:#C0392B;font-weight:700"
            if "High"     in str(v): return "background:#FEF3E2;color:#E67E22;font-weight:700"
            if "Medium"   in str(v): return "background:#FEF9E7;color:#D4AC0D;font-weight:700"
            return ""
        st.dataframe(active.style.map(_hl,subset=["Severity"]),
                     use_container_width=True, height=280, hide_index=True)
