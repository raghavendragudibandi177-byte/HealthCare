# Patient No-Show Prediction & Optimization Platform

This project is a realistic HealthTech-style product to reduce patient appointment no-shows for clinics and hospitals.

## Key Capabilities
- Predict patient no-show risk for upcoming appointments
- Explain key drivers of risk (wait time, reminders, time of day, etc.)
- Recommend actions (call, SMS, reschedule, overbook)
- Suggest safe overbooking levels per time slot
- Provide dashboards for front-desk staff and clinic managers

## Tech Stack
- **Backend / API**: FastAPI (Python)
- **ML / Data**: scikit-learn, XGBoost, pandas, numpy, SHAP
- **Dashboard**: Streamlit

## Project Structure (planned)
- `ml/` – data loading, feature engineering, model training & evaluation
- `backend/` – FastAPI app exposing prediction & explanation endpoints
- `dashboard/` – Streamlit app for clinic users (front desk & managers)
- `docs/` – problem definition, business case, and technical docs

## Getting Started (local)

1. Create and activate virtual environment (already created as `.venv` if you used the setup commands):
   ```bash
   cd patient-no-show-platform
   # Windows (PowerShell)
   .venv\\Scripts\\Activate.ps1
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the backend API:
   ```bash
   uvicorn backend.app.main:app --reload
   ```

4. Run the dashboard:
   ```bash
   streamlit run dashboard/streamlit_app.py
   ```

As we build the project, this README will be updated with more details, including model metrics, API docs, and deployment instructions.
