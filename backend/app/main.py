from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import random
import json
from pathlib import Path

import pandas as pd

from ml.features.feature_pipeline import engineer_features
from backend.app.services.model_loader import get_model, ModelNotAvailableError
from backend.app.services.explainability import explain_single


PROJECT_ROOT = Path(__file__).resolve().parents[3]
METRICS_PATH = (
    PROJECT_ROOT
    / "ml"
    / "models"
    / "artifacts"
    / "xgb_no_show_metrics.json"
)
INSIGHTS_PATH = (
    PROJECT_ROOT
    / "ml"
    / "models"
    / "artifacts"
    / "xgb_no_show_insights.json"
)


class AppointmentInput(BaseModel):
    patient_id: Optional[str] = None
    age: int
    gender: str
    scheduled_day: str  # ISO date string
    appointment_day: str  # ISO date string
    sms_received: int
    scholarship: int
    hypertension: int
    diabetes: int
    alcoholism: int
    handicap: int
    neighbourhood: str


class PredictionOutput(BaseModel):
    risk: float
    risk_level: str
    recommended_actions: List[str]


class ExplanationItem(BaseModel):
    feature: str
    impact: float
    direction: str
    description: Optional[str] = None


class ExplanationResponse(BaseModel):
    risk: float
    risk_level: str
    reasons: List[ExplanationItem]


class RiskSummaryResponse(BaseModel):
    model_metrics: Dict[str, Any]
    insights: Dict[str, Any]


class SlotRiskInput(BaseModel):
    slot_id: str
    scheduled: int
    capacity: int
    avg_risk: float


class SlotOverbookingOutput(BaseModel):
    slot_id: str
    scheduled: int
    capacity: int
    expected_shows: float
    recommended_overbook: int


app = FastAPI(title="Patient No-Show Prediction API", version="0.1.0")

# Allow local dev frontends (Streamlit, React, etc.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


def _mock_risk_score() -> float:
    """Temporary placeholder until we plug in the real ML model."""
    return round(random.uniform(0.05, 0.95), 2)


def _risk_level_from_score(score: float) -> str:
    if score >= 0.7:
        return "high"
    if score >= 0.4:
        return "medium"
    return "low"


def _actions_for_risk(score: float) -> List[str]:
    if score >= 0.7:
        return [
            "Call patient to confirm",
            "Send SMS reminder 24h before",
            "Consider offering earlier slot or tele-visit",
        ]
    if score >= 0.4:
        return [
            "Send SMS reminder 24h before",
        ]
    return ["No special action"]


@app.post("/predict", response_model=PredictionOutput)
async def predict_no_show(input_data: AppointmentInput):
    """Single-appointment risk prediction.

    Uses the trained XGBoost pipeline if available; otherwise falls back to a
    mock score so the UI still works in demo mode.
    """

    # Map API payload to canonical dataframe format
    raw_df = pd.DataFrame(
        [
            {
                "age": input_data.age,
                "gender": input_data.gender,
                "neighbourhood": input_data.neighbourhood,
                "scholarship": input_data.scholarship,
                "hypertension": input_data.hypertension,
                "diabetes": input_data.diabetes,
                "alcoholism": input_data.alcoholism,
                "handicap": input_data.handicap,
                "sms_received": input_data.sms_received,
                "scheduled_day": input_data.scheduled_day,
                "appointment_day": input_data.appointment_day,
            }
        ]
    )

    try:
        features_df = engineer_features(raw_df)
        model = get_model()
        proba = model.predict_proba(features_df)[:, 1]
        score = float(proba[0])
    except ModelNotAvailableError:
        # Graceful fallback for initial demos before training is done
        score = _mock_risk_score()
    except Exception:
        # In case of any unexpected error, avoid crashing the API
        score = _mock_risk_score()

    level = _risk_level_from_score(score)
    actions = _actions_for_risk(score)

    return PredictionOutput(risk=score, risk_level=level, recommended_actions=actions)


@app.post("/predict_bulk", response_model=List[PredictionOutput])
async def predict_no_show_bulk(inputs: List[AppointmentInput]):
    """Bulk prediction for a list of appointments.

    This is useful for daily schedules, CSV uploads, etc.
    """
    if not inputs:
        return []

    raw_rows = []
    for item in inputs:
        raw_rows.append(
            {
                "age": item.age,
                "gender": item.gender,
                "neighbourhood": item.neighbourhood,
                "scholarship": item.scholarship,
                "hypertension": item.hypertension,
                "diabetes": item.diabetes,
                "alcoholism": item.alcoholism,
                "handicap": item.handicap,
                "sms_received": item.sms_received,
                "scheduled_day": item.scheduled_day,
                "appointment_day": item.appointment_day,
            }
        )

    try:
        raw_df = pd.DataFrame(raw_rows)
        features_df = engineer_features(raw_df)
        model = get_model()
        proba = model.predict_proba(features_df)[:, 1]
        scores = [float(s) for s in proba]
    except ModelNotAvailableError:
        scores = [_mock_risk_score() for _ in inputs]
    except Exception:
        scores = [_mock_risk_score() for _ in inputs]

    outputs: List[PredictionOutput] = []
    for score in scores:
        level = _risk_level_from_score(score)
        actions = _actions_for_risk(score)
        outputs.append(
            PredictionOutput(
                risk=score,
                risk_level=level,
                recommended_actions=actions,
            )
        )

    return outputs


@app.post("/explain", response_model=ExplanationResponse)
async def explain_prediction(input_data: AppointmentInput):
    """Return risk and top contributing factors for a single appointment."""

    raw_df = pd.DataFrame(
        [
            {
                "age": input_data.age,
                "gender": input_data.gender,
                "neighbourhood": input_data.neighbourhood,
                "scholarship": input_data.scholarship,
                "hypertension": input_data.hypertension,
                "diabetes": input_data.diabetes,
                "alcoholism": input_data.alcoholism,
                "handicap": input_data.handicap,
                "sms_received": input_data.sms_received,
                "scheduled_day": input_data.scheduled_day,
                "appointment_day": input_data.appointment_day,
            }
        ]
    )

    try:
        features_df = engineer_features(raw_df)
        model = get_model()
        proba = model.predict_proba(features_df)[:, 1]
        score = float(proba[0])
    except ModelNotAvailableError:
        score = _mock_risk_score()
        features_df = engineer_features(raw_df)
    except Exception:
        score = _mock_risk_score()
        features_df = engineer_features(raw_df)

    level = _risk_level_from_score(score)
    raw_reasons = explain_single(features_df)

    reasons: List[ExplanationItem] = []
    for r in raw_reasons:
        reasons.append(
            ExplanationItem(
                feature=str(r.get("feature")),
                impact=float(r.get("impact", 0.0)),
                direction=str(r.get("direction", "neutral")),
                description=r.get("description"),
            )
        )

    return ExplanationResponse(risk=score, risk_level=level, reasons=reasons)


@app.get("/risk_summary", response_model=RiskSummaryResponse)
async def risk_summary():
    """Return stored model metrics and aggregate insights for dashboards."""

    metrics: Dict[str, Any] = {}
    insights: Dict[str, Any] = {}

    if METRICS_PATH.exists():
        try:
            with METRICS_PATH.open("r", encoding="utf-8") as f:
                metrics = json.load(f)
        except Exception:
            metrics = {}

    if INSIGHTS_PATH.exists():
        try:
            with INSIGHTS_PATH.open("r", encoding="utf-8") as f:
                insights = json.load(f)
        except Exception:
            insights = {}

    return RiskSummaryResponse(model_metrics=metrics, insights=insights)


@app.post("/overbooking_recommendation", response_model=List[SlotOverbookingOutput])
async def overbooking_recommendation(slots: List[SlotRiskInput]):
    """Suggest safe overbooking for each time slot based on average risk.

    Expected shows = scheduled * (1 - avg_risk)
    Recommended overbook = max(0, round(capacity - expected_shows))
    """
    outputs: List[SlotOverbookingOutput] = []
    for slot in slots:
        expected_shows = slot.scheduled * (1.0 - slot.avg_risk)
        recommended = int(round(slot.capacity - expected_shows))
        if recommended < 0:
            recommended = 0

        outputs.append(
            SlotOverbookingOutput(
                slot_id=slot.slot_id,
                scheduled=slot.scheduled,
                capacity=slot.capacity,
                expected_shows=expected_shows,
                recommended_overbook=recommended,
            )
        )

    return outputs
