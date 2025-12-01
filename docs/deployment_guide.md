# Deployment Guide: How to Use This Project From Other Devices & Deploy to Cloud

Your code is already pushed to GitHub here:

- **Repo**: `https://github.com/raghavendragudibandi177-byte/HealthCare`

There are two main ways to "use" this project:

1. **Clone & run locally** on another device (no internet deployment, just runs on that machine).
2. **Deploy to the cloud** so you get a public URL that works from any device.

Below I cover both.

---
## A. Use the Project on Another Device (Local Run)

On the *other* machine (Windows / Mac / Linux):

### 1. Install prerequisites

- Python 3.10+ installed
- Git installed

### 2. Clone the GitHub repo

Open a terminal (PowerShell / bash) and run:

```bash
git clone https://github.com/raghavendragudibandi177-byte/HealthCare.git
cd HealthCare
```

Now you have the same code as on your current machine.

### 3. Create and activate virtual environment

**Windows (PowerShell):**

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux/macOS (bash):**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Add the Kaggle dataset on the new device

On the new machine:

1. Download the Kaggle **Medical Appointment No Shows** dataset.
2. Create the folder if needed:
   ```
   ml/data/raw/
   ```
3. Save/rename the CSV to:
   ```
   ml/data/raw/medical_appointment_no_shows.csv
   ```

(Dataset is *not* in the repo by design; you must add it manually.)

### 6. Train the model on the new device

From the project root with the venv active:

```bash
python -m ml.models.train
```

This will recreate:
- `ml/models/artifacts/xgb_no_show_model.joblib`
- `ml/models/artifacts/xgb_no_show_background.joblib`
- `ml/models/artifacts/xgb_no_show_metrics.json`
- `ml/models/artifacts/xgb_no_show_insights.json`

### 7. Run backend and dashboard

In one terminal (with venv active):

```bash
uvicorn backend.app.main:app --reload
```

In another terminal (also with venv active):

```bash
streamlit run dashboard/streamlit_app.py
```

- Backend: `http://127.0.0.1:8000`
- Dashboard: `http://localhost:8501`

Now the other device has the same running system.

---
## B. Cloud Deployment: Streamlit Cloud + Render

Goal: You want a URL that works on any device without installing Python.

We will:
- Host the **FastAPI backend + model** on **Render**.
- Host the **Streamlit dashboard** on **Streamlit Community Cloud**.

### Overview of URLs

- Backend (Render): `https://<your-backend-service>.onrender.com`
- Dashboard (Streamlit Cloud): `https://<your-streamlit-app>.streamlit.app`

You will configure the dashboard to call the backend URL.

Your Streamlit app is already set up to read the backend URL from:

- Environment variable: `BACKEND_API_URL` (preferred in cloud), or
- The sidebar text box in the UI.

### B1. Prepare the repo for cloud

We already:
- Committed model artifacts under `ml/models/artifacts/` so Render can load them.
- Updated `dashboard/streamlit_app.py` to read:

```python
import os
API_URL = os.getenv("BACKEND_API_URL", "http://127.0.0.1:8000")
```

So no extra code changes are required.

---
## B2. Deploy FastAPI backend to Render

1. **Create a Render account**
   - Go to https://render.com and sign up (GitHub login recommended).

2. **Connect your GitHub repo**
   - In Render dashboard, click **New +** → **Web Service**.
   - Choose the `HealthCare` repo.

3. **Configure the service**
   - Name: `no-show-backend` (any name is fine).
   - Environment: `Python 3`.
   - Region: pick closest region.
   - Build command:
     ```bash
     pip install -r requirements.txt
     ```
   - Start command:
     ```bash
     uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT
     ```
   - Set environment variables:
     - `PYTHONUNBUFFERED=1` (optional but recommended)
   - Leave `PORT` as Render’s default (it injects the value automatically).

4. **Deploy**
   - Click **Create Web Service**.
   - Render will:
     - Clone your GitHub repo.
     - Install dependencies.
     - Start `uvicorn` with your app.

5. **Get the backend URL**
   - Once deployed, Render gives you a URL, e.g.:
     ```
     https://no-show-backend.onrender.com
     ```
   - Test it in your browser:
     - `https://no-show-backend.onrender.com/health` → should return `{ "status": "ok" }`.

Keep this URL handy; you’ll use it as `BACKEND_API_URL` for Streamlit.

---
## B3. Deploy Streamlit dashboard to Streamlit Cloud

1. **Create Streamlit Community Cloud account**
   - Go to https://share.streamlit.io and sign in with GitHub.

2. **Create a new app**
   - Click **New app**.
   - Select your repo: `raghavendragudibandi177-byte/HealthCare`.
   - Branch: `main`.
   - Main file path: `dashboard/streamlit_app.py`.

3. **Set environment variables**
   - In the Streamlit Cloud app settings, find **Secrets** or **Environment variables** section.
   - Add:

     - Key: `BACKEND_API_URL`
     - Value: your Render backend URL, e.g.:
       ```
       https://no-show-backend.onrender.com
       ```

   - Save.

4. **Deploy the app**
   - Click **Deploy**.
   - Streamlit Cloud will:
     - Clone your repo.
     - Install `requirements.txt`.
     - Run `streamlit_app.py`.

5. **Test the cloud dashboard**
   - You’ll get a URL like:
     ```
     https://your-username-healthcare.streamlit.app
     ```
   - Open it in your browser.
   - In the sidebar, the FastAPI base URL will default from `BACKEND_API_URL` (your Render backend).
   - Click **Check API health** → you should see `{ "status": "ok" }`.
   - Then use the Single Prediction, Bulk, Insights, and Overbooking tabs as usual.

---
## C. Notes and Troubleshooting

- If Streamlit Cloud shows an error like *"Cannot connect to host"*:
  - Confirm your Render backend is up and not sleeping.
  - Test `https://<render-url>/health` directly in your browser.
  - Check that `BACKEND_API_URL` in Streamlit Cloud exactly matches the Render URL (including `https://`).

- If Render build fails:
  - Check Render logs for any missing dependencies or Python version issues.
  - Ensure `pip install -r requirements.txt` succeeds locally.

- If you retrain the model:
  - Re-run `python -m ml.models.train` locally.
  - Commit and push updated artifacts under `ml/models/artifacts/` to GitHub.
  - Render will pull the updated artifacts on the next deploy.

---
## D. Summary

- **Local use on any device**: clone the repo, create venv, install requirements, add Kaggle CSV, train, run FastAPI + Streamlit.
- **Online use from any device**:
  - Render hosts FastAPI + model.
  - Streamlit Cloud hosts the dashboard and calls the Render backend using `BACKEND_API_URL`.

With this setup, you’ll have a permanent GitHub repo, a cloud backend URL from Render, and a Streamlit dashboard URL that you can open from any device.
