"""Training script for the patient no-show prediction model.

This uses the Kaggle "Medical Appointment No Shows" dataset.
Place the CSV file at:

    ml/data/raw/medical_appointment_no_shows.csv

and then run (from project root, with venv activated):

    python -m ml.models.train

This will:
- load and clean the dataset
- engineer features via ml.features.feature_pipeline
- train an XGBoost classifier inside a sklearn Pipeline
- evaluate on a hold-out test set
- save the trained pipeline to ml/models/artifacts/xgb_no_show_model.joblib
- save a small background sample for SHAP explainability to
  ml/models/artifacts/xgb_no_show_background.joblib
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    f1_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

from ml.features.feature_pipeline import engineer_features


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_PATH = PROJECT_ROOT / "ml" / "data" / "raw" / "medical_appointment_no_shows.csv"
ARTIFACT_DIR = PROJECT_ROOT / "ml" / "models" / "artifacts"
ARTIFACT_PATH = ARTIFACT_DIR / "xgb_no_show_model.joblib"
METRICS_PATH = ARTIFACT_DIR / "xgb_no_show_metrics.json"
BACKGROUND_PATH = ARTIFACT_DIR / "xgb_no_show_background.joblib"
INSIGHTS_PATH = ARTIFACT_DIR / "xgb_no_show_insights.json"


def load_raw_data(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found at {path}. Please download the Kaggle 'Medical Appointment No Shows' "
            "CSV and place it there."
        )
    df = pd.read_csv(path)
    return df


def prepare_canonical_dataframe(df: pd.DataFrame):
    """Map Kaggle columns to the canonical schema used by feature_pipeline.

    Kaggle columns include:
    - PatientId, AppointmentID, Gender, ScheduledDay, AppointmentDay, Age,
      Neighbourhood, Scholarship, Hipertension, Diabetes, Alcoholism, Handcap,
      SMS_received, No-show
    """

    df = df.copy()

    canonical = pd.DataFrame()
    canonical["age"] = df["Age"]
    canonical["gender"] = df["Gender"]
    canonical["neighbourhood"] = df["Neighbourhood"]
    canonical["scholarship"] = df["Scholarship"]
    canonical["hypertension"] = df["Hipertension"]
    canonical["diabetes"] = df["Diabetes"]
    canonical["alcoholism"] = df["Alcoholism"]
    canonical["handicap"] = df["Handcap"]
    canonical["sms_received"] = df["SMS_received"]
    canonical["scheduled_day"] = df["ScheduledDay"]
    canonical["appointment_day"] = df["AppointmentDay"]

    # Target label: No-show = 'Yes' or 'No'
    y = (df["No-show"].astype(str).str.upper() == "YES").astype(int)

    return canonical, y


def build_pipeline(pos_weight: float) -> Pipeline:
    numeric_features = [
        "age",
        "scholarship",
        "hypertension",
        "diabetes",
        "alcoholism",
        "handicap",
        "sms_received",
        "days_between",
        "day_of_week",
        "hour_of_day",
        "is_weekend",
    ]

    categorical_features = [
        "gender",
        "neighbourhood",
        "wait_time_bucket",
    ]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), numeric_features),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore"),
                categorical_features,
            ),
        ]
    )

    clf = XGBClassifier(
        n_estimators=300,
        max_depth=4,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="logloss",
        scale_pos_weight=pos_weight,
        n_jobs=-1,
        random_state=42,
        reg_lambda=1.0,
        tree_method="hist",
    )

    pipe = Pipeline(steps=[("preprocess", preprocessor), ("clf", clf)])
    return pipe


def main() -> None:
    print("Loading data from", RAW_DATA_PATH)
    df_raw = load_raw_data(RAW_DATA_PATH)

    print("Preparing canonical dataframe and target label...")
    X_canon, y = prepare_canonical_dataframe(df_raw)

    print("Engineering features...")
    X_feat = engineer_features(X_canon)

    print("Train/test split...")
    X_train, X_test, y_train, y_test = train_test_split(
        X_feat,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    # Compute positive class weight for imbalance handling
    n_pos = y_train.sum()
    n_neg = len(y_train) - n_pos
    pos_weight = float(n_neg / max(n_pos, 1))
    print(f"Positive class weight (neg/pos): {pos_weight:.2f}")

    print("Building model pipeline...")
    pipe = build_pipeline(pos_weight=pos_weight)

    print("Training model (this may take a bit)...")
    pipe.fit(X_train, y_train)

    print("Evaluating on test set...")
    y_proba = pipe.predict_proba(X_test)[:, 1]
    y_pred = (y_proba >= 0.5).astype(int)

    auc = roc_auc_score(y_test, y_proba)
    f1 = f1_score(y_test, y_pred)
    cm = confusion_matrix(y_test, y_pred).tolist()
    report = classification_report(y_test, y_pred, output_dict=True)

    print(f"Test AUC: {auc:.3f}")
    print(f"Test F1: {f1:.3f}")
    print("Confusion matrix [ [tn, fp], [fn, tp] ]:")
    print(cm)

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    print("Saving trained pipeline to", ARTIFACT_PATH)
    joblib.dump(pipe, ARTIFACT_PATH)

    # Save a small background sample of training features for SHAP
    print("Saving SHAP background sample to", BACKGROUND_PATH)
    background = X_train.sample(
        n=min(500, len(X_train)), random_state=42
    )  # DataFrame with engineered features
    joblib.dump(background, BACKGROUND_PATH)

    # Compute and save aggregate insights for the dashboard
    print("Computing and saving insights to", INSIGHTS_PATH)
    insights_df = X_feat.copy()
    insights_df["label"] = y.values

    overall_no_show_rate = float(insights_df["label"].mean())

    by_day_of_week = (
        insights_df.groupby("day_of_week")["label"].mean().to_dict()
    )
    by_day_of_week = {str(k): float(v) for k, v in by_day_of_week.items()}

    by_hour_of_day = (
        insights_df.groupby("hour_of_day")["label"].mean().to_dict()
    )
    by_hour_of_day = {str(k): float(v) for k, v in by_hour_of_day.items()}

    by_wait_time_bucket = (
        insights_df.groupby("wait_time_bucket")["label"].mean().to_dict()
    )
    by_wait_time_bucket = {str(k): float(v) for k, v in by_wait_time_bucket.items()}

    neigh_stats = (
        insights_df.groupby("neighbourhood")["label"]
        .agg(["mean", "count"])
        .reset_index()
    )
    neigh_stats = neigh_stats.sort_values("mean", ascending=False).head(10)
    top_neighbourhoods = [
        {
            "neighbourhood": str(row["neighbourhood"]),
            "no_show_rate": float(row["mean"]),
            "count": int(row["count"]),
        }
        for _, row in neigh_stats.iterrows()
    ]

    insights_payload = {
        "overall_no_show_rate": overall_no_show_rate,
        "by_day_of_week": by_day_of_week,
        "by_hour_of_day": by_hour_of_day,
        "by_wait_time_bucket": by_wait_time_bucket,
        "top_neighbourhoods": top_neighbourhoods,
    }

    with INSIGHTS_PATH.open("w", encoding="utf-8") as f:
        json.dump(insights_payload, f, indent=2)

    print("Saving metrics to", METRICS_PATH)
    with METRICS_PATH.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "auc": auc,
                "f1": f1,
                "confusion_matrix": cm,
                "classification_report": report,
            },
            f,
            indent=2,
        )

    print("Training complete.")


if __name__ == "__main__":
    main()
