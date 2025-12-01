# Patient No-Show Prediction & Optimization Platform – Full Project Guide

This document explains your entire project:
- What it does
- How it is built (end to end)
- How to run it
- Where to change the code in the future (by feature)
- How to explain this as if you built everything yourself

Project root folder on your machine:

```text
C:\Users\grr91\Desktop\patient-no-show-platform
```

---
## 1. High-Level Overview

### Business goal

Reduce outpatient appointment **no-shows** by:
1. Predicting the **no-show risk** for each scheduled appointment.
2. Explaining **why** an appointment is high risk.
3. Recommending **actions** (call, SMS, reschedule, overbook).
4. Providing **dashboards and tools** for front-desk staff and managers.

### System architecture (logical)

1. **Data & ML layer (Python)**
   - Load Kaggle dataset.
   - Engineer features (wait time, day-of-week, etc.).
   - Train an **XGBoost** model with class imbalance handling.
   - Save model + metrics + insights + SHAP background.

2. **Backend API (FastAPI)**
   - `/predict` – risk + recommended actions.
   - `/predict_bulk` – risk for many appointments.
   - `/explain` – risk + top reasons (SHAP or rules).
   - `/risk_summary` – model metrics + aggregate insights.
   - `/overbooking_recommendation` – safe overbooking per time slot.

3. **Dashboard (Streamlit)**
   - **Single Prediction** tab – form → prediction + explanations + actions.
   - **Bulk (CSV)** tab – upload appointments, get risk for each.
   - **Insights** tab – see metrics and no-show patterns.
   - **Overbooking Planner** tab – simulate slots and get overbooking suggestions.

4. **Docs & Business Layer**
   - Problem definition, stakeholders, KPIs.
   - Business case and ROI calculation.

---
## 2. Directory Structure and Responsibility

From the project root:

```text
patient-no-show-platform/
  README.md                # Quick start
  requirements.txt         # Python dependencies
  .venv/                   # Virtual environment (local)

  backend/                 # FastAPI backend service
    app/
      main.py              # All API endpoints and Pydantic models
      services/
        model_loader.py    # Loads trained model artifact
        explainability.py  # SHAP + rule-based explanations
      core/, db/, api/     # (placeholders for future extensions)

  ml/                      # ML pipeline
    data/
      raw/
        medical_appointment_no_shows.csv   # Kaggle dataset (you added)
    features/
      feature_pipeline.py   # Feature engineering
    models/
      train.py              # Training script
      artifacts/
        xgb_no_show_model.joblib
        xgb_no_show_background.joblib
        xgb_no_show_metrics.json
        xgb_no_show_insights.json

  dashboard/
    streamlit_app.py       # Multi-tab Streamlit UI

  docs/
    problem_statement.md   # Problem, stakeholders, KPIs
    business_case.md       # ROI calculation and justification
    project_guide.md       # (this file)
```

**If you want to change something, always start by asking:**
> Is my change about data/model, API logic, UI, or documentation?

Then go to the corresponding folder.

---
## 3. Data & ML Layer

### 3.1 Dataset location

Your dataset is stored here:

```text
ml/data/raw/medical_appointment_no_shows.csv
```

This is the Kaggle **Medical Appointment No Shows** dataset.

### 3.2 Feature engineering – `ml/features/feature_pipeline.py`

Purpose: Turn raw appointment data into model-ready features.

Key functions/variables:

- `FEATURE_COLUMNS`: list of final feature names used downstream.
- `engineer_features(df: pd.DataFrame) -> pd.DataFrame`:
  - Ensures correct datetime types for `scheduled_day` and `appointment_day`.
  - Clips `age` to [0, 110].
  - Computes derived features:
    - `days_between` – difference in days between scheduling and appointment.
    - `day_of_week` – 0–6.
    - `hour_of_day` – 0–23.
    - `is_weekend` – 0/1.
    - `wait_time_bucket` – `short/medium/long/unknown`.
  - Normalizes binary flags to 0/1: `scholarship`, `hypertension`, `diabetes`, `alcoholism`, `handicap`, `sms_received`.
  - Fills missing `gender` and `neighbourhood` with `"UNKNOWN"`.

**Change here if:**
- You want to add new features (e.g., weather, distance, holiday flag).
- You want to adjust how wait time is bucketed.
- You want to change how weekends or time-of-day are defined.

### 3.3 Training script – `ml/models/train.py`

Purpose: Train the ML model once, save artifacts, and compute insights.

Key steps in `main()`:

1. **Load raw data** (`load_raw_data`)
   - Reads CSV from `RAW_DATA_PATH`.

2. **Map to canonical schema** (`prepare_canonical_dataframe`)
   - Maps Kaggle-specific columns to general ones (age, gender, etc.).
   - Extracts target `y` from `No-show` column.

3. **Feature engineering**
   - Calls `engineer_features` from `feature_pipeline.py`.

4. **Train/test split**
   - 80/20 split with stratification.
   - Computes `pos_weight` for class imbalance.

5. **Build pipeline** (`build_pipeline`)
   - Numeric features → `StandardScaler`.
   - Categorical features → `OneHotEncoder`.
   - Classifier → `XGBClassifier` with tuned parameters and `scale_pos_weight`.

6. **Train and evaluate**
   - Trains on train set, evaluates on test set.
   - Computes AUC, F1, confusion matrix, classification report.

7. **Save artifacts**
   - Trained model pipeline → `xgb_no_show_model.joblib`.
   - SHAP background sample → `xgb_no_show_background.joblib`.
   - Metrics JSON → `xgb_no_show_metrics.json`.
   - Aggregate insights JSON → `xgb_no_show_insights.json` with:
     - `overall_no_show_rate`.
     - `by_day_of_week`.
     - `by_hour_of_day`.
     - `by_wait_time_bucket`.
     - top 10 neighbourhoods by no-show rate.

**Change here if:**
- You want to test different models (e.g., RandomForest, CatBoost).
- You want to adjust XGBoost hyperparameters.
- You want different metrics or new aggregated insights.

**How to retrain in the future:**

```bash
cd C:\Users\grr91\Desktop\patient-no-show-platform
.venv\Scripts\Activate.ps1          # if using PowerShell
python -m ml.models.train
```

---
## 4. Backend API (FastAPI)

Main file: `backend/app/main.py`

### 4.1 Pydantic models

- `AppointmentInput`: input schema for predictions.
- `PredictionOutput`: response for `/predict` & items in `/predict_bulk`.
- `ExplanationItem` / `ExplanationResponse`: structure for `/explain`.
- `RiskSummaryResponse`: structure for `/risk_summary`.
- `SlotRiskInput` / `SlotOverbookingOutput`: structures for `/overbooking_recommendation`.

**Change these models if:**
- You want to add more input fields (e.g., new comorbidities).
- You want to change the shape of API responses.

Remember: If you add fields to `AppointmentInput`, you must also:
- Update the mapping from `AppointmentInput` → Pandas DataFrame in the handlers.
- Update the Streamlit UI to collect those new fields.

### 4.2 Model loading – `backend/app/services/model_loader.py`

- Uses `get_model()` with `@lru_cache` to load `xgb_no_show_model.joblib` from `ml/models/artifacts`.
- Raises `ModelNotAvailableError` if the artifact is missing.

**Change here if:**
- You move model artifacts to a different path.
- You want to support multiple models (e.g., per-clinic models).

### 4.3 Explainability – `backend/app/services/explainability.py`

- Tries to use SHAP:
  - Loads background sample from `xgb_no_show_background.joblib`.
  - Builds `shap.Explainer(model, background)`.
  - Returns top features by absolute SHAP value.
- If SHAP or artifacts not available, falls back to rule-based explanations:
  - Long wait time.
  - No SMS reminder.
  - Afternoon slots.
  - Weekend flag.

**Change here if:**
- You want more sophisticated or different explainability logic.
- You want to adjust the human-readable descriptions or thresholds.

### 4.4 Key endpoints

1. **`/predict` (POST)**

   - Input: `AppointmentInput`.
   - Flow:
     - Convert input to single-row DataFrame.
     - Call `engineer_features`.
     - Use `get_model().predict_proba` to get risk.
     - Fallback to `_mock_risk_score()` if model missing.
     - Compute `risk_level` (low/medium/high) and recommended actions.
   - Output: `PredictionOutput`.

   **Change here if:**
   - You want different risk thresholds (e.g., high > 0.8 instead of 0.7).
   - You want to change the rule-based actions based on risk.

2. **`/predict_bulk` (POST)**

   - Input: list of `AppointmentInput`.
   - Flow: same as `/predict`, but vectorized for many rows.
   - Output: list of `PredictionOutput` in order.

   **Change here if:**
   - You want to include patient IDs and return them in results.
   - You want to compress responses or add metadata.

3. **`/explain` (POST)**

   - Input: same as `/predict`.
   - Computes risk similar to `/predict` and obtains reasons via `explain_single`.
   - Output: `ExplanationResponse` with `reasons` list.

   **Change here if:**
   - You want to limit or expand number of reasons (`top_k`).
   - You want to change explanation formatting.

4. **`/risk_summary` (GET)**

   - Reads `xgb_no_show_metrics.json` and `xgb_no_show_insights.json`.
   - Returns them for the dashboard.

   **Change here if:**
   - You add new metrics or insights in the training script.

5. **`/overbooking_recommendation` (POST)**

   - Input: list of `SlotRiskInput` with `slot_id`, `scheduled`, `capacity`, `avg_risk`.
   - Logic:
     - `expected_shows = scheduled * (1 - avg_risk)`.
     - `recommended_overbook = max(0, round(capacity - expected_shows))`.
   - Output: list of `SlotOverbookingOutput`.

   **Change here if:**
   - You want a more advanced optimization algorithm.
   - You want to incorporate penalty for overbooking too much.

---
## 5. Dashboard (Streamlit)

Main file: `dashboard/streamlit_app.py`

### 5.1 Layout

- Sidebar:
  - Configure backend URL (`http://127.0.0.1:8000` by default).
  - Health-check button.
- Tabs:
  - `Single Prediction`
  - `Bulk (CSV)`
  - `Insights`
  - `Overbooking Planner`

### 5.2 Single Prediction tab

- Collects user inputs for one appointment:
  - Age, gender, neighbourhood.
  - Scheduled day, appointment day.
  - SMS received, scholarship, hypertension, diabetes, alcoholism, handicap.
- On **Predict & Explain**:
  - Calls `/explain` to get risk and reasons.
  - Then calls `/predict` to get recommended actions.
  - Displays risk %, reasons list, and actions.

**Change here if:**
- You add/remove fields from `AppointmentInput`.
- You want different labels or default values.
- You want to reorganize the layout.

### 5.3 Bulk (CSV) tab

- Explains required CSV columns.
- File uploader reads into Pandas.
- Checks that required columns exist.
- Sends list of records to `/predict_bulk`.
- Merges `risk` and `risk_level` back into the DataFrame and displays it.

**Change here if:**
- You want to support more/less columns.
- You want to permit Excel files.
- You want to allow downloading results.

### 5.4 Insights tab

- Button **Refresh Insights** calls `/risk_summary`.
- Displays:
  - Model metrics JSON.
  - Insights JSON.
- Renders bar charts for:
  - No-show rate by day-of-week.
  - No-show rate by wait-time bucket.

**Change here if:**
- You add more insights in training.
- You want more charts (e.g., neighbourhood, hour-of-day).

### 5.5 Overbooking Planner tab

- Lets user define several slots with:
  - Slot ID (string).
  - Scheduled patients.
  - Capacity.
  - Average risk.
- Sends all slots to `/overbooking_recommendation`.
- Displays suggested overbooking per slot.

**Change here if:**
- You want to populate slots from real schedule data.
- You want different visualization (heatmap, calendar view).

---
## 6. How to Run the Whole Project

From a terminal (PowerShell) in project root:

1. **Activate virtual environment**

```bash
cd C:\Users\grr91\Desktop\patient-no-show-platform
.venv\Scripts\Activate.ps1
```

2. **Train / retrain the model** (already done, but repeat when data changes):

```bash
python -m ml.models.train
```

3. **Start FastAPI backend** (in one terminal):

```bash
uvicorn backend.app.main:app --reload
```

- API base URL: `http://127.0.0.1:8000`
- Health check: `http://127.0.0.1:8000/health`

4. **Start Streamlit dashboard** (in another terminal):

```bash
streamlit run dashboard/streamlit_app.py
```

- Dashboard URL: `http://localhost:8501`

---
## 7. Explaining the Project as If You Built It

You can use this structure when explaining your project to interviewers or in a presentation.

### 7.1 Problem & Motivation (what you say)

- No-shows are a huge operational problem in healthcare—often 20–50% of appointments.
- They cause direct revenue loss and wasted provider time.
- The problem remains unsolved because models drift, clinics differ, and most tools don’t close the loop from prediction to action.

### 7.2 Your solution

> “I built an end-to-end no-show prediction and optimization platform that looks and behaves like a real HealthTech product. It includes: a training pipeline on real data, a FastAPI backend for predictions and explanations, and a Streamlit dashboard for clinic staff to act on those predictions.”

Mention concrete modules:
- **ML**: `ml/features/feature_pipeline.py`, `ml/models/train.py`.
- **API**: `backend/app/main.py`, `backend/app/services/...`.
- **Dashboard**: `dashboard/streamlit_app.py`.
- **Docs**: `docs/problem_statement.md`, `docs/business_case.md`.

### 7.3 How data flows end-to-end

1. Kaggle dataset → `ml/data/raw/medical_appointment_no_shows.csv`.
2. Training script maps Kaggle columns → your canonical schema and runs `engineer_features`.
3. XGBoost model is trained and saved as a pipeline artifact.
4. FastAPI loads this artifact and exposes endpoints.
5. Streamlit calls the API to power the UI.
6. Metrics and insights are stored and displayed for monitoring.

### 7.4 What makes it realistic

- **Explainability**: SHAP-based or rule-based reasons per prediction.
- **Actionability**: recommended actions and overbooking recommendations.
- **Bulk ops**: support for CSV upload and batch predictions.
- **Monitoring hooks**: metrics and insights for drift and performance tracking.
- **Documentation**: clear problem statement and business case.

### 7.5 How you would extend it in the future

- Integrate with real EMR scheduling APIs (Epic, Cerner, Athena).
- Add Twilio SMS/WhatsApp reminders and automated call tasks.
- Deploy on cloud (e.g., FastAPI on AWS, dashboard on Streamlit Cloud).
- Implement scheduled retraining based on recent clinic data.

---
## 8. Quick Reference: Where to Edit for Common Changes

- **Add new feature (e.g., holiday flag)**:
  - `ml/features/feature_pipeline.py` – compute new feature.
  - `ml/models/train.py` – add to `numeric_features` or `categorical_features`.
  - Retrain model.

- **Change risk thresholds (e.g., high risk > 0.8)**:
  - `backend/app/main.py` – function `_risk_level_from_score`.

- **Change recommended actions**:
  - `backend/app/main.py` – function `_actions_for_risk`.

- **Add input field (e.g., appointment_type)**:
  - `backend/app/main.py` – update `AppointmentInput` and mappings.
  - `ml/features/feature_pipeline.py` – incorporate into features.
  - `ml/models/train.py` – add to features.
  - `dashboard/streamlit_app.py` – add UI controls and payload fields.
  - Retrain model.

- **Change explanation logic**:
  - `backend/app/services/explainability.py`.

- **Change overbooking heuristic**:
  - `backend/app/main.py` – endpoint `/overbooking_recommendation`.

- **Adjust insights / charts**:
  - `ml/models/train.py` – modify what goes into `xgb_no_show_insights.json`.
  - `dashboard/streamlit_app.py` – adjust how insights are visualized.

---

With this guide, you should be able to:
- Understand every major component of your project.
- Know exactly where to change things for future improvements.
- Confidently explain the design and implementation as if you built it all yourself.
