"""Explainability utilities for no-show predictions.

This module provides an interface for generating human-readable
reason codes for a single prediction.

It *tries* to use SHAP with the trained model and a background sample.
If SHAP or the background data are unavailable, it falls back to a
simple rules-based explanation that is still clinically interpretable.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd

from backend.app.services.model_loader import get_model, ModelNotAvailableError

try:  # SHAP is optional at runtime; we may fall back if it fails
    import shap  # type: ignore
except Exception:  # pragma: no cover - defensive
    shap = None  # type: ignore


PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKGROUND_PATH = (
    PROJECT_ROOT
    / "ml"
    / "models"
    / "artifacts"
    / "xgb_no_show_background.joblib"
)


class ExplanationNotAvailableError(RuntimeError):
    """Raised when we cannot compute a SHAP-based explanation."""


@lru_cache(maxsize=1)
def _load_background() -> pd.DataFrame:
    if not BACKGROUND_PATH.exists():
        raise ExplanationNotAvailableError(
            f"SHAP background data not found at {BACKGROUND_PATH}. "
            "Run model training first (python -m ml.models.train)."
        )
    bg = joblib.load(BACKGROUND_PATH)
    if not isinstance(bg, pd.DataFrame):
        raise ExplanationNotAvailableError("Background data is not a DataFrame.")
    return bg


@lru_cache(maxsize=1)
def _get_shap_explainer() -> Any:
    if shap is None:
        raise ExplanationNotAvailableError("shap package is not available.")

    model = get_model()
    background = _load_background()

    try:
        explainer = shap.Explainer(model, background)
    except Exception as exc:  # pragma: no cover - defensive
        raise ExplanationNotAvailableError(str(exc)) from exc

    return explainer


def _rules_based_reasons(row: pd.Series) -> List[Dict[str, Any]]:
    """Fallback explanation based on simple, interpretable rules.

    This does not rely on SHAP and works even without a trained model.
    """

    reasons: List[Dict[str, Any]] = []

    days_between = row.get("days_between", np.nan)
    hour = row.get("hour_of_day", np.nan)
    sms = row.get("sms_received", 0)
    weekend = row.get("is_weekend", 0)

    if pd.notna(days_between) and days_between > 14:
        reasons.append(
            {
                "feature": "wait_time_days",
                "description": "Long wait time between scheduling and appointment",
                "impact": 0.25,
                "direction": "increase",
            }
        )
    if int(sms) == 0:
        reasons.append(
            {
                "feature": "no_sms_reminder",
                "description": "No SMS reminder was sent",
                "impact": 0.2,
                "direction": "increase",
            }
        )
    if pd.notna(hour) and (15 <= int(hour) <= 17):
        reasons.append(
            {
                "feature": "afternoon_slot",
                "description": "Afternoon appointments historically have higher no-show",
                "impact": 0.15,
                "direction": "increase",
            }
        )
    if int(weekend) == 1:
        reasons.append(
            {
                "feature": "weekend",
                "description": "Weekend or near-weekend time slot",
                "impact": 0.1,
                "direction": "increase",
            }
        )

    if not reasons:
        reasons.append(
            {
                "feature": "baseline",
                "description": "No specific high-risk pattern detected",
                "impact": 0.0,
                "direction": "neutral",
            }
        )

    return reasons


def explain_single(features_df: pd.DataFrame, top_k: int = 5) -> List[Dict[str, Any]]:
    """Return a list of reason codes for the first row in `features_df`.

    Each reason is a dict with:
      - feature
      - impact (signed numeric value)
      - direction ("increase"/"decrease"/"neutral")
      - optional description (for rules-based fallback)
    """

    row = features_df.iloc[0]

    # Try SHAP-based explanation first
    try:
        explainer = _get_shap_explainer()
        shap_values = explainer(features_df)

        # shap_values can have different shapes depending on model type
        values = getattr(shap_values, "values", shap_values)

        if values.ndim == 3:  # (samples, classes, features) – pick positive class
            vals = values[0, 1, :]
        elif values.ndim == 2:  # (samples, features)
            vals = values[0, :]
        else:
            raise ExplanationNotAvailableError("Unexpected SHAP output shape")

        feature_names = list(getattr(shap_values, "feature_names", features_df.columns))

        pairs = [
            (name, float(val)) for name, val in zip(feature_names, vals)
        ]
        pairs.sort(key=lambda x: abs(x[1]), reverse=True)

        reasons: List[Dict[str, Any]] = []
        for name, val in pairs[:top_k]:
            direction = "increase" if val > 0 else "decrease" if val < 0 else "neutral"
            reasons.append(
                {
                    "feature": name,
                    "impact": val,
                    "direction": direction,
                }
            )

        if reasons:
            return reasons

    except (ExplanationNotAvailableError, ModelNotAvailableError, Exception):
        # Fall back to interpretable heuristics if SHAP is not available
        pass

    return _rules_based_reasons(row)
