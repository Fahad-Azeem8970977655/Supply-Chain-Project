"""data_loader.py — Central data loading, caching & KPI computation"""
import os
import pandas as pd
import numpy as np

_BASE     = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(_BASE, "pakmart_data.csv")

CITIES = ["Karachi", "Lahore", "Faisalabad"]

PALETTE = {
    "primary": "#1B4F72", "accent": "#2E86C1",
    "green":   "#1E8449", "red":    "#C0392B",
    "amber":   "#D4AC0D", "purple": "#6C3483",
    "teal":    "#148F77", "bg":     "#F4F6F9",
    "card":    "#FFFFFF", "text":   "#1C2833",
    "muted":   "#626567",
}

CITY_COLORS = {
    "Karachi":    "#2E86C1",
    "Lahore":     "#1E8449",
    "Faisalabad": "#D4AC0D",
}

def load_raw() -> pd.DataFrame:
    df = pd.read_csv(
        DATA_PATH,
        parse_dates=["order_date", "promised_delivery_date", "actual_delivery_date"]
    )
    df["month"]       = df["order_date"].dt.to_period("M").astype(str)
    df["week"]        = df["order_date"].dt.to_period("W").apply(lambda r: r.start_time)
    df["month_label"] = df["order_date"].dt.strftime("%b %Y")
    df["fill_rate"]   = (df["delivered_qty"] / df["order_qty"]).clip(0, 1) * 100
    df["day_of_week"] = df["order_date"].dt.dayofweek
    df["month_num"]   = df["order_date"].dt.month
    df["quarter"]     = df["order_date"].dt.quarter
    return df

def apply_filters(df, cities, customers, products, date_range):
    out = df.copy()
    if cities:
        out = out[out["city"].isin(cities)]
    if customers:
        out = out[out["customer"].isin(customers)]
    if products:
        out = out[out["product_name"].isin(products)]
    if date_range and len(date_range) == 2:
        out = out[
            (out["order_date"].dt.date >= date_range[0]) &
            (out["order_date"].dt.date <= date_range[1])
        ]
    return out

def kpis(df: pd.DataFrame) -> dict:
    total = len(df)
    if total == 0:
        return {k: 0 for k in ["total_orders","ot_pct","if_pct","otif_pct",
                                "fill_rate","avg_delay","total_revenue",
                                "avg_ot_target","avg_if_target","avg_otif_target"]}
    return {
        "total_orders":    total,
        "ot_pct":          df["on_time"].mean()  * 100,
        "if_pct":          df["in_full"].mean()  * 100,
        "otif_pct":        df["otif"].mean()      * 100,
        "fill_rate":       df["fill_rate"].mean(),
        "avg_delay":       df["delay_days"].mean(),
        "total_revenue":   df["revenue_PKR"].sum(),
        "avg_ot_target":   df["ot_target"].mean(),
        "avg_if_target":   df["if_target"].mean(),
        "avg_otif_target": df["otif_target"].mean(),
    }
