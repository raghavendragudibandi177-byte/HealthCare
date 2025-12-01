"""Utilities for loading the trained no-show prediction model.

This module centralizes model loading so the FastAPI routes can easily
call `get_model()` without worrying about file paths.

If the trained model artifact is missing, `get_model()` will raise a
RuntimeError with a clear message so the API can respond accordingly.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib


# Path to the trained model artifact produced by ml.models.train
PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODEL_PATH = (
    PROJECT_ROOT
    / "ml"
    / "models"
    / "artifacts"
    / "xgb_no_show_model.joblib"
)


class ModelNotAvailableError(RuntimeError):
    """Raised when the model artifact cannot be found or loaded."""


@lru_cache(maxsize=1)
def get_model() -> Any:
    """Load and cache the trained pipeline model.

    The returned object is the sklearn Pipeline saved by ml.models.train,
    which supports `.predict_proba(X)`.
    """

    if not MODEL_PATH.exists():
        raise ModelNotAvailableError(
            f"Model artifact not found at {MODEL_PATH}. "
            "Run `python -m ml.models.train` from the project root after "
            "placing the Kaggle CSV at ml/data/raw/medical_appointment_no_shows.csv."
        )

    model = joblib.load(MODEL_PATH)
    return model
