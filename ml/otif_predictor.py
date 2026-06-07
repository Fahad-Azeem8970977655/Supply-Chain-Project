"""
ml/otif_predictor.py
Random Forest classifier to predict whether an order will be OTIF.
Features: city, carrier, transport mode, product type, lead time,
          order qty, day of week, month, supplier.
"""
import os, sys
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (classification_report, confusion_matrix,
                             roc_auc_score, roc_curve)
from sklearn.inspection import permutation_importance

# ── ensure parent on path ─────────────────────────────────────────────────────
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from data_loader import load_raw

FEATURE_COLS = [
    "city", "shipping_carrier", "transportation_mode",
    "product_type", "supplier_name",
    "lead_time_days", "order_qty", "day_of_week", "month_num", "quarter",
    "ot_target", "if_target",
]
TARGET = "otif"

def _encode(df: pd.DataFrame):
    df2 = df[FEATURE_COLS + [TARGET]].dropna().copy()
    encoders = {}
    cat_cols = ["city","shipping_carrier","transportation_mode",
                "product_type","supplier_name"]
    for col in cat_cols:
        le = LabelEncoder()
        df2[col] = le.fit_transform(df2[col].astype(str))
        encoders[col] = le
    return df2, encoders

def train_model(df: pd.DataFrame = None):
    if df is None:
        df = load_raw()
    df2, encoders = _encode(df)
    X = df2[FEATURE_COLS]
    y = df2[TARGET]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=200, max_depth=8,
        min_samples_leaf=10, class_weight="balanced",
        random_state=42, n_jobs=-1
    )
    model.fit(X_train, y_train)

    # ── Metrics ───────────────────────────────────────────────────────────────
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]

    report  = classification_report(y_test, y_pred, output_dict=True)
    cm      = confusion_matrix(y_test, y_pred)
    auc     = roc_auc_score(y_test, y_prob)
    fpr, tpr, _ = roc_curve(y_test, y_prob)
    cv_scores = cross_val_score(model, X, y, cv=5, scoring="roc_auc", n_jobs=-1)

    # Feature importance
    fi = pd.DataFrame({
        "feature":   FEATURE_COLS,
        "importance": model.feature_importances_,
    }).sort_values("importance", ascending=False)

    return {
        "model":     model,
        "encoders":  encoders,
        "report":    report,
        "cm":        cm,
        "auc":       auc,
        "fpr":       fpr,
        "tpr":       tpr,
        "cv_scores": cv_scores,
        "fi":        fi,
        "X_test":    X_test,
        "y_test":    y_test,
        "y_prob":    y_prob,
        "accuracy":  report["accuracy"],
        "precision": report["1"]["precision"],
        "recall":    report["1"]["recall"],
        "f1":        report["1"]["f1-score"],
    }

def predict_single(model_bundle: dict, input_dict: dict) -> dict:
    """Predict OTIF probability for a single order."""
    model    = model_bundle["model"]
    encoders = model_bundle["encoders"]

    cat_cols = ["city","shipping_carrier","transportation_mode",
                "product_type","supplier_name"]
    row = {}
    for col in FEATURE_COLS:
        val = input_dict.get(col, 0)
        if col in cat_cols:
            le = encoders[col]
            if val in le.classes_:
                val = le.transform([val])[0]
            else:
                val = 0
        row[col] = [val]

    X_new = pd.DataFrame(row)
    prob  = model.predict_proba(X_new)[0][1]
    pred  = int(model.predict(X_new)[0])
    return {"probability": round(prob * 100, 1), "prediction": pred}
