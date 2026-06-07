"""
ml/anomaly_detection.py  —  NO circular imports, standalone module only
"""
import pandas as pd
import numpy as np

def detect_anomalies(df: pd.DataFrame, metric: str = "otif",
                     window: int = 4, threshold: float = 2.0) -> pd.DataFrame:
    col_map = {"otif": "otif", "on_time": "on_time", "in_full": "in_full"}
    col = col_map.get(metric, "otif")

    weekly = (
        df.groupby("week")[col]
        .mean().mul(100).reset_index()
        .sort_values("week")
        .rename(columns={col: "value"})
    )

    if len(weekly) < window + 1:
        weekly["rolling_mean"] = weekly["value"].mean()
        weekly["rolling_std"]  = weekly["value"].std() if len(weekly) > 1 else 1.0
        weekly["z_score"]      = 0.0
        weekly["anomaly"]      = False
        weekly["severity"]     = "🟢 Normal"
        weekly["delta_pct"]    = 0.0
        return weekly

    weekly["rolling_mean"] = weekly["value"].shift(1).rolling(window, min_periods=2).mean()
    weekly["rolling_std"]  = weekly["value"].shift(1).rolling(window, min_periods=2).std()
    weekly["rolling_std"]  = weekly["rolling_std"].replace(0, 1e-6).fillna(1e-6)
    weekly["rolling_mean"] = weekly["rolling_mean"].fillna(weekly["value"].mean())

    weekly["z_score"]   = (weekly["value"] - weekly["rolling_mean"]) / weekly["rolling_std"]
    weekly["delta_pct"] = weekly["value"] - weekly["rolling_mean"]
    weekly["anomaly"]   = weekly["z_score"] < -threshold

    def _sev(z):
        if z < -3.5: return "🔴 Critical"
        if z < -2.5: return "🟠 High"
        if z < -2.0: return "🟡 Medium"
        return "🟢 Normal"

    weekly["severity"] = weekly["z_score"].apply(_sev)
    weekly["z_score"]   = weekly["z_score"].fillna(0.0)
    weekly["delta_pct"] = weekly["delta_pct"].fillna(0.0)
    weekly["anomaly"]   = weekly["anomaly"].fillna(False)
    weekly["severity"]  = weekly["severity"].fillna("🟢 Normal")
    return weekly


def detect_anomalies_by_city(df: pd.DataFrame, metric: str = "otif",
                              window: int = 4, threshold: float = 2.0) -> dict:
    results = {}
    for city in df["city"].unique():
        cdf = df[df["city"] == city]
        results[city] = detect_anomalies(cdf, metric, window, threshold)
    return results


def get_alert_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for metric, label in [("otif","OTIF%"), ("on_time","OT%"), ("in_full","IF%")]:
        by_city = detect_anomalies_by_city(df, metric)
        for city, wdf in by_city.items():
            for _, r in wdf[wdf["anomaly"] == True].iterrows():
                rows.append({
                    "City":    city,
                    "Metric":  label,
                    "Week":    str(r["week"])[:10],
                    "Value":   round(r["value"], 1),
                    "Baseline":round(r["rolling_mean"], 1),
                    "Drop":    round(r["delta_pct"], 1),
                    "Z-Score": round(r["z_score"], 2),
                    "Severity":r["severity"],
                })
    if not rows:
        return pd.DataFrame(columns=["City","Metric","Week","Value","Baseline","Drop","Z-Score","Severity"])
    out = pd.DataFrame(rows)
    sev_order = {"🔴 Critical":0,"🟠 High":1,"🟡 Medium":2,"🟢 Normal":3}
    out["_s"] = out["Severity"].map(sev_order).fillna(4)
    return out.sort_values("_s").drop("_s", axis=1).reset_index(drop=True)
