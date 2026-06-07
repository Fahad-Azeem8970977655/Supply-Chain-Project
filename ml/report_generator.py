"""
ml/report_generator.py
Generates a professional executive PDF report using ReportLab.
"""
import io
from datetime import datetime
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                 TableStyle, HRFlowable, KeepTogether)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT

# ── Brand colours ─────────────────────────────────────────────────────────────
DARK   = colors.HexColor("#0B1E33")
BLUE   = colors.HexColor("#2E86C1")
GREEN  = colors.HexColor("#1E8449")
RED    = colors.HexColor("#C0392B")
AMBER  = colors.HexColor("#D4AC0D")
LGRAY  = colors.HexColor("#F4F6F9")
MGRAY  = colors.HexColor("#BDC3C7")
WHITE  = colors.white

def _styles():
    s = getSampleStyleSheet()
    custom = {
        "Title":    ParagraphStyle("Title",    fontName="Helvetica-Bold",  fontSize=22, textColor=WHITE,    alignment=TA_LEFT,   spaceAfter=4),
        "Subtitle": ParagraphStyle("Subtitle", fontName="Helvetica",       fontSize=10, textColor=colors.HexColor("#90B8D8"), alignment=TA_LEFT),
        "H2":       ParagraphStyle("H2",       fontName="Helvetica-Bold",  fontSize=13, textColor=DARK,     spaceBefore=14, spaceAfter=6),
        "Body":     ParagraphStyle("Body",     fontName="Helvetica",       fontSize=9,  textColor=colors.HexColor("#2C3E50"), leading=14),
        "KPIVal":   ParagraphStyle("KPIVal",   fontName="Helvetica-Bold",  fontSize=20, textColor=BLUE,     alignment=TA_CENTER),
        "KPILbl":   ParagraphStyle("KPILbl",   fontName="Helvetica",       fontSize=8,  textColor=colors.HexColor("#626567"), alignment=TA_CENTER),
        "Footer":   ParagraphStyle("Footer",   fontName="Helvetica",       fontSize=7,  textColor=MGRAY,    alignment=TA_CENTER),
        "Alert":    ParagraphStyle("Alert",    fontName="Helvetica-Bold",  fontSize=9,  textColor=RED),
    }
    return custom

def generate_pdf(df: pd.DataFrame, kpi_dict: dict, anomaly_df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=2*cm, rightMargin=2*cm,
                            topMargin=1.5*cm, bottomMargin=2*cm)
    st  = _styles()
    W   = A4[0] - 4*cm
    story = []

    # ── Cover banner ──────────────────────────────────────────────────────────
    banner_data = [[
        Paragraph("🏭  PakMart Foods", st["Title"]),
        Paragraph(f"Generated: {datetime.now().strftime('%d %b %Y, %H:%M')}", st["Subtitle"]),
    ]]
    banner = Table(banner_data, colWidths=[W*0.7, W*0.3])
    banner.setStyle(TableStyle([
        ("BACKGROUND",  (0,0),(-1,-1), DARK),
        ("ROWPADDING",  (0,0),(-1,-1), 14),
        ("VALIGN",      (0,0),(-1,-1), "MIDDLE"),
        ("ALIGN",       (1,0),(1,0),   "RIGHT"),
        ("ROUNDEDCORNERS", [8]),
    ]))
    story.append(banner)

    sub = Table([[Paragraph("Supply Chain OTIF Executive Report  ·  Pakistan Operations  ·  Jan–Jun 2024", st["Subtitle"])]],
                colWidths=[W])
    sub.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#0D2645")),
                              ("ROWPADDING",(0,0),(-1,-1),8)]))
    story.append(sub)
    story.append(Spacer(1, 0.5*cm))

    # ── KPI summary boxes ─────────────────────────────────────────────────────
    story.append(Paragraph("Executive KPI Summary", st["H2"]))
    story.append(HRFlowable(width=W, thickness=2, color=BLUE, spaceAfter=8))

    kpi_cells = [
        [Paragraph(f"{kpi_dict.get('ot_pct',0):.1f}%",   st["KPIVal"]),
         Paragraph(f"{kpi_dict.get('if_pct',0):.1f}%",   st["KPIVal"]),
         Paragraph(f"{kpi_dict.get('otif_pct',0):.1f}%", st["KPIVal"]),
         Paragraph(f"{kpi_dict.get('fill_rate',0):.1f}%",st["KPIVal"])],
        [Paragraph("On-Time %",   st["KPILbl"]),
         Paragraph("In-Full %",   st["KPILbl"]),
         Paragraph("OTIF %",      st["KPILbl"]),
         Paragraph("Fill Rate %", st["KPILbl"])],
    ]
    kpi_tbl = Table(kpi_cells, colWidths=[W/4]*4)
    kpi_tbl.setStyle(TableStyle([
        ("BACKGROUND",  (0,0),(-1,-1), LGRAY),
        ("BOX",         (0,0),(-1,-1), 0.5, MGRAY),
        ("INNERGRID",   (0,0),(-1,-1), 0.5, WHITE),
        ("ROWPADDING",  (0,0),(-1,-1), 10),
        ("VALIGN",      (0,0),(-1,-1), "MIDDLE"),
    ]))
    story.append(kpi_tbl)
    story.append(Spacer(1, 0.4*cm))

    # Additional KPIs
    add_cells = [
        [Paragraph(f"{int(kpi_dict.get('total_orders',0)):,}", st["KPIVal"]),
         Paragraph(f"₨{kpi_dict.get('total_revenue',0)/1e6:.1f}M",    st["KPIVal"]),
         Paragraph(f"{kpi_dict.get('avg_delay',0):.1f}d",             st["KPIVal"]),
         Paragraph(f"{df['city'].nunique()}",                           st["KPIVal"])],
        [Paragraph("Total Orders",  st["KPILbl"]),
         Paragraph("Revenue (PKR)", st["KPILbl"]),
         Paragraph("Avg Delay",     st["KPILbl"]),
         Paragraph("Cities",        st["KPILbl"])],
    ]
    add_tbl = Table(add_cells, colWidths=[W/4]*4)
    add_tbl.setStyle(TableStyle([
        ("BACKGROUND",  (0,0),(-1,-1), colors.HexColor("#EBF5FB")),
        ("BOX",         (0,0),(-1,-1), 0.5, MGRAY),
        ("INNERGRID",   (0,0),(-1,-1), 0.5, WHITE),
        ("ROWPADDING",  (0,0),(-1,-1), 10),
        ("VALIGN",      (0,0),(-1,-1), "MIDDLE"),
    ]))
    story.append(add_tbl)
    story.append(Spacer(1, 0.5*cm))

    # ── City performance table ─────────────────────────────────────────────────
    story.append(Paragraph("City-wise Performance", st["H2"]))
    story.append(HRFlowable(width=W, thickness=2, color=BLUE, spaceAfter=8))

    city_df = df.groupby("city").agg(
        Orders=("order_id","count"),
        OT=("on_time",  lambda x: round(x.mean()*100,1)),
        IF=("in_full",  lambda x: round(x.mean()*100,1)),
        OTIF=("otif",   lambda x: round(x.mean()*100,1)),
        Revenue=("revenue_PKR","sum"),
        Delay=("delay_days","mean"),
    ).reset_index()

    city_headers = ["City","Orders","OT%","IF%","OTIF%","Revenue (PKR)","Avg Delay"]
    city_rows = [city_headers]
    for _, r in city_df.iterrows():
        city_rows.append([
            r["city"], f"{int(r['Orders']):,}",
            f"{r['OT']:.1f}%", f"{r['IF']:.1f}%", f"{r['OTIF']:.1f}%",
            f"₨{r['Revenue']/1e6:.2f}M", f"{r['Delay']:.1f}d"
        ])

    city_tbl = Table(city_rows, colWidths=[W/7]*7)
    city_style = [
        ("BACKGROUND",  (0,0),(-1,0),  DARK),
        ("TEXTCOLOR",   (0,0),(-1,0),  WHITE),
        ("FONTNAME",    (0,0),(-1,0),  "Helvetica-Bold"),
        ("FONTSIZE",    (0,0),(-1,-1), 8),
        ("ROWPADDING",  (0,0),(-1,-1), 7),
        ("ALIGN",       (0,0),(-1,-1), "CENTER"),
        ("GRID",        (0,0),(-1,-1), 0.4, MGRAY),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[WHITE, LGRAY]),
    ]
    for i, row in enumerate(city_rows[1:], 1):
        try:
            val = float(str(row[4]).replace("%",""))
            if val < 50:
                city_style.append(("TEXTCOLOR",(4,i),(4,i), RED))
                city_style.append(("FONTNAME",(4,i),(4,i),"Helvetica-Bold"))
            elif val >= 70:
                city_style.append(("TEXTCOLOR",(4,i),(4,i), GREEN))
                city_style.append(("FONTNAME",(4,i),(4,i),"Helvetica-Bold"))
        except: pass

    city_tbl.setStyle(TableStyle(city_style))
    story.append(city_tbl)
    story.append(Spacer(1, 0.5*cm))

    # ── Customer risk table ────────────────────────────────────────────────────
    story.append(Paragraph("Customer Risk Assessment", st["H2"]))
    story.append(HRFlowable(width=W, thickness=2, color=RED, spaceAfter=8))

    cust_df = df.groupby(["city","customer"]).agg(
        Orders=("order_id","count"),
        OTIF=("otif", lambda x: round(x.mean()*100,1)),
        OTIF_tgt=("otif_target","mean"),
    ).reset_index()
    cust_df["Gap"]  = (cust_df["OTIF"] - cust_df["OTIF_tgt"]).round(1)
    cust_df["Risk"] = cust_df["Gap"].apply(
        lambda x: "HIGH RISK" if x<-10 else ("WATCH" if x<0 else "ON TRACK")
    )
    cust_df = cust_df.sort_values("Gap")

    cust_headers = ["City","Customer","Orders","OTIF%","Target","Gap","Status"]
    cust_rows = [cust_headers]
    for _, r in cust_df.iterrows():
        cust_rows.append([
            r["city"], r["customer"], f"{int(r['Orders']):,}",
            f"{r['OTIF']:.1f}%", f"{r['OTIF_tgt']:.0f}%",
            f"{r['Gap']:+.1f}%", r["Risk"]
        ])

    cust_tbl = Table(cust_rows, colWidths=[W*0.13,W*0.22,W*0.1,W*0.1,W*0.1,W*0.1,W*0.15])
    cust_style = [
        ("BACKGROUND",  (0,0),(-1,0),  DARK),
        ("TEXTCOLOR",   (0,0),(-1,0),  WHITE),
        ("FONTNAME",    (0,0),(-1,0),  "Helvetica-Bold"),
        ("FONTSIZE",    (0,0),(-1,-1), 7.5),
        ("ROWPADDING",  (0,0),(-1,-1), 6),
        ("ALIGN",       (2,0),(-1,-1), "CENTER"),
        ("GRID",        (0,0),(-1,-1), 0.4, MGRAY),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[WHITE, LGRAY]),
    ]
    for i, row in enumerate(cust_rows[1:], 1):
        risk = row[6]
        if risk == "HIGH RISK":
            cust_style += [("TEXTCOLOR",(6,i),(6,i),RED),("FONTNAME",(6,i),(6,i),"Helvetica-Bold"),
                           ("BACKGROUND",(6,i),(6,i),colors.HexColor("#FDEDEC"))]
        elif risk == "WATCH":
            cust_style += [("TEXTCOLOR",(6,i),(6,i),AMBER),("FONTNAME",(6,i),(6,i),"Helvetica-Bold")]
        else:
            cust_style += [("TEXTCOLOR",(6,i),(6,i),GREEN),("FONTNAME",(6,i),(6,i),"Helvetica-Bold")]
    cust_tbl.setStyle(TableStyle(cust_style))
    story.append(cust_tbl)
    story.append(Spacer(1, 0.5*cm))

    # ── Anomaly alerts ────────────────────────────────────────────────────────
    if not anomaly_df.empty:
        story.append(Paragraph("⚠️  Active Anomaly Alerts", st["H2"]))
        story.append(HRFlowable(width=W, thickness=2, color=RED, spaceAfter=8))
        an_headers = list(anomaly_df.columns)
        an_rows    = [an_headers] + anomaly_df.values.tolist()
        an_tbl = Table(an_rows, colWidths=[W/len(an_headers)]*len(an_headers))
        an_tbl.setStyle(TableStyle([
            ("BACKGROUND",  (0,0),(-1,0), colors.HexColor("#C0392B")),
            ("TEXTCOLOR",   (0,0),(-1,0), WHITE),
            ("FONTNAME",    (0,0),(-1,0), "Helvetica-Bold"),
            ("FONTSIZE",    (0,0),(-1,-1), 7.5),
            ("ROWPADDING",  (0,0),(-1,-1), 6),
            ("GRID",        (0,0),(-1,-1), 0.4, MGRAY),
            ("ROWBACKGROUNDS",(0,1),(-1,-1),[WHITE, colors.HexColor("#FEF9E7")]),
        ]))
        story.append(an_tbl)
        story.append(Spacer(1, 0.4*cm))

    # ── Footer ────────────────────────────────────────────────────────────────
    story.append(HRFlowable(width=W, thickness=1, color=MGRAY, spaceBefore=12))
    story.append(Paragraph(
        f"PakMart Foods · Supply Chain Analytics · Confidential · "
        f"Generated {datetime.now().strftime('%d %b %Y %H:%M')}",
        st["Footer"]
    ))

    doc.build(story)
    buf.seek(0)
    return buf.read()
