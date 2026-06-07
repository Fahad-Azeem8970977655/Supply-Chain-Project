"""
ml/forecasting.py
30-day order volume & OTIF forecasting using Exponential Smoothing (statsmodels).
"""
import os, sys
import pandas as pd
import numpy as np
from statsmodels.tsa.holtwinters import ExponentialSmoothing

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

def forecast_series(series: pd.Series, periods: int = 30, freq: str = "D") -> pd.DataFrame:
    series = series.dropna()
    if len(series) < 14:
        x = np.arange(len(series))
        m, b = np.polyfit(x, series.values, 1)
        fut  = np.arange(len(series), len(series) + periods)
        yhat = m * fut + b
        last_date = series.index[-1]
        dates = pd.date_range(last_date + pd.Timedelta(days=1), periods=periods, freq=freq)
        noise = series.std() if len(series) > 2 else 1.0
        return pd.DataFrame({
            "ds":          dates,
            "yhat":        np.maximum(yhat, 0),
            "yhat_lower":  np.maximum(yhat - 1.5 * noise, 0),
            "yhat_upper":  yhat + 1.5 * noise,
        })
    try:
        model = ExponentialSmoothing(
            series,
            trend="add",
            seasonal="add" if len(series) >= 14 else None,
            seasonal_periods=7 if len(series) >= 14 else None,
            damped_trend=True,
        ).fit(optimized=True, use_brute=False)
        forecast  = model.forecast(periods)
        last_date = series.index[-1]
        dates     = pd.date_range(last_date + pd.Timedelta(days=1), periods=periods, freq=freq)
        residuals = series - model.fittedvalues
        sigma     = residuals.std()
        return pd.DataFrame({
            "ds":         dates,
            "yhat":       np.maximum(forecast.values, 0),
            "yhat_lower": np.maximum(forecast.values - 1.96 * sigma, 0),
            "yhat_upper": forecast.values + 1.96 * sigma,
        })
    except Exception:
        x    = np.arange(len(series))
        m, b = np.polyfit(x, series.values, 1)
        fut  = np.arange(len(series), len(series) + periods)
        yhat = m * fut + b
        last_date = series.index[-1]
        dates = pd.date_range(last_date + pd.Timedelta(days=1), periods=periods, freq=freq)
        noise = series.std() if len(series) > 2 else 1.0
        return pd.DataFrame({
            "ds":         dates,
            "yhat":       np.maximum(yhat, 0),
            "yhat_lower": np.maximum(yhat - 1.5 * noise, 0),
            "yhat_upper": yhat + 1.5 * noise,
        })

def prepare_daily(df, metric: str = "orders", city: str = "All") -> pd.Series:
    if city != "All":
        df = df[df["city"] == city]
    if metric == "orders":
        s = df.groupby("order_date")["order_id"].count()
    elif metric == "otif_pct":
        s = df.groupby("order_date")["otif"].mean() * 100
    elif metric == "revenue":
        s = df.groupby("order_date")["revenue_PKR"].sum()
    else:
        s = df.groupby("order_date")["order_id"].count()

    s.index   = pd.to_datetime(s.index)
    full_idx  = pd.date_range(s.index.min(), s.index.max(), freq="D")
    # ── FIX: ffill() instead of fillna(method="ffill") ────────────────────────
    s = s.reindex(full_idx).ffill().fillna(0)
    return s
