# Deployment Guide: How to Use This Project From Other Devices

Your code is already pushed to GitHub here:

- **Repo**: `https://github.com/raghavendragudibandi177-byte/HealthCare`

There are two different ideas of “deploying”:

1. **Access the code from another device** (clone the repo and run locally there).
2. **Make the app available on the internet** so any device can open it via URL (requires a cloud host in addition to GitHub).

GitHub alone **cannot run** your FastAPI + Streamlit app; it only stores the code. To use the project on another device, you clone it and run it locally again. To make it public, you deploy to a cloud platform (Render, Railway, AWS, etc.).

This guide focuses on:
- A. Cloning and running the project on another device.
- B. Explaining what you’d do to deploy it to the cloud.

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
## B. Deploying to the Cloud (Conceptual Overview)

If you want **any device** (without installing Python) to access your app via a URL, you need:

1. A server to run FastAPI + model.
2. Hosting for the Streamlit frontend (could be the same server).
3. Optionally, a managed database and storage.

GitHub is still used for **code**, but you connect it to a cloud platform that does the actual hosting.

### Option 1: Deploy both FastAPI and Streamlit on Render or Railway

High-level steps (Render as example):

1. Push your latest code to GitHub (already done).
2. Create a **Render** account (render.com) and connect your GitHub.
3. Create a **Web Service** for FastAPI:
   - Connect to your `HealthCare` repo.
   - Specify build command (example):
     ```bash
     pip install -r requirements.txt
     ```
   - Specify start command:
     ```bash
     uvicorn backend.app.main:app --host 0.0.0.0 --port 10000
     ```
   - Set environment variable `PORT=10000` or as required by Render.
   - Add environment variables for any secrets (none yet except Kaggle if automated).
4. Create another **Web Service** (or Static Site using Streamlit Cloud instead) for the Streamlit app:
   - Build command:
     ```bash
     pip install -r requirements.txt
     ```
   - Start command:
     ```bash
     streamlit run dashboard/streamlit_app.py --server.port 8501 --server.address 0.0.0.0
     ```
   - Configure Streamlit to call your FastAPI base URL (the URL Render gives you).

You would then access the dashboard via the Render URL (e.g. `https://your-app.onrender.com`) and the backend via its own Render URL.

> Note: Free tiers sometimes sleep after inactivity; for a stable demo, consider paid tiers or another provider.

### Option 2: Streamlit Cloud for the dashboard + an API host

- Use **Streamlit Community Cloud** (streamlit.io) to host just `dashboard/streamlit_app.py`, pointing it to your FastAPI API hosted on Render/AWS/etc.
- This is often the easiest way to make the UI public.

### Option 3: Full Docker + AWS (more advanced)

- Create a `Dockerfile` for FastAPI + model.
- (Optionally) another `Dockerfile` for Streamlit.
- Push images to a container registry.
- Deploy to **AWS ECS/Fargate**, **Azure App Service**, or **Kubernetes**.

This is more complex but more “enterprise”.

---
## C. What GitHub Alone Gives You

Just pushing to GitHub **does not** deploy your app; it gives you:

- A central place to store and version your code.
- Ability to **clone** the project on any other device and run it locally by following section A.
- Ability to connect GitHub to cloud platforms (Render, Railway, Streamlit Cloud, etc.) for deployment.

So to “access it on other device” you have two choices:

1. **Clone and run locally** on that device (recommended for now).  
2. Later, connect your GitHub repo to a cloud host if you want a public URL.

---
## D. Next Steps (Recommended for You Now)

For now, to use it on another machine:

1. Install Python + Git there.
2. Clone your repo:
   ```bash
   git clone https://github.com/raghavendragudibandi177-byte/HealthCare.git
   ```
3. Follow steps A.3–A.7 above.

If you decide you want a real cloud deployment (Render, Streamlit Cloud, etc.), tell me **which platform** you prefer, and I can:
- Add the necessary config files (Dockerfile / Procfile / Render YAML / Streamlit Cloud config) directly into your repo.
- Give you exact click-by-click deployment steps for that platform.
