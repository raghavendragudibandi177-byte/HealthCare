"""Feature engineering utilities for the patient no-show prediction model.

We standardize a canonical schema for raw appointment data so both
training (Kaggle dataset) and the API can share the same transformation logic.

Canonical columns expected before feature engineering:
- age
- gender
- neighbourhood
- scholarship
- hypertension
- diabetes
- alcoholism
- handicap
- sms_received
- scheduled_day (datetime or ISO string)
- appointment_day (datetime or ISO string)
"""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd


# Final feature columns used by the ML model
FEATURE_COLUMNS = [
    "age",
    "gender",
    "neighbourhood",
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
    "wait_time_bucket",
]


def _to_datetime(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="coerce")


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create model-ready feature columns from canonical raw inputs.

    The returned DataFrame will contain at least FEATURE_COLUMNS, leaving
    original columns in place as well (harmless for sklearn pipelines
    that select by column name).
    """

    df = df.copy()

    # Ensure proper dtypes
    df["scheduled_day"] = _to_datetime(df["scheduled_day"])
    df["appointment_day"] = _to_datetime(df["appointment_day"])

    # Basic sanity: negative or extremely high ages are clipped/filtered
    df["age"] = df["age"].clip(lower=0, upper=110)

    # Days between scheduling and appointment
    df["days_between"] = (
        (df["appointment_day"].dt.normalize() - df["scheduled_day"].dt.normalize())
        .dt.days
        .astype("float32")
    )

    # Day-of-week, hour-of-day, weekend flag
    df["day_of_week"] = df["appointment_day"].dt.dayofweek.astype("int8")
    df["hour_of_day"] = df["appointment_day"].dt.hour.astype("int8")
    df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype("int8")

    # Wait time bucket – simple, interpretable categories
    def bucket_wait_days(x: float) -> str:
        if pd.isna(x):
            return "unknown"
        if x <= 3:
            return "short"
        if x <= 14:
            return "medium"
        return "long"

    df["wait_time_bucket"] = df["days_between"].apply(bucket_wait_days)

    # Ensure binary flags are 0/1 ints
    for col in [
        "scholarship",
        "hypertension",
        "diabetes",
        "alcoholism",
        "handicap",
        "sms_received",
    ]:
        if col in df.columns:
            df[col] = df[col].fillna(0).astype("int8")

    # Fill minimal missing values for categorical/string columns
    for col in ["gender", "neighbourhood"]:
        if col in df.columns:
            df[col] = df[col].fillna("UNKNOWN").astype("string")

    return df
