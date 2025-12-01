# How to Use the Dashboard and Verify It Works

Your backend and Streamlit app are already running.

- **Backend (FastAPI)**: http://127.0.0.1:8000
- **Dashboard (Streamlit)**: http://localhost:8501

Follow these steps in your browser to use each tab and confirm everything is working.

---
## 1. Open the Dashboard

1. Open Chrome/Edge.
2. Go to:
   ```text
   http://localhost:8501
   ```
3. You should see:
   - Title: **Patient No-Show Prediction & Optimization**
   - Sidebar on the left
   - Tabs: **Single Prediction**, **Bulk (CSV)**, **Insights**, **Overbooking Planner**

If the page loads, Streamlit is running.

---
## 2. Check Backend Connection (Sidebar)

1. In the **left sidebar**:
   - Make sure the FastAPI base URL is:
     ```text
     http://127.0.0.1:8000
     ```
   - Click **Check API health**.
2. Expected result:
   ```json
   {"status": "ok"}
   ```

If you see this, the dashboard can talk to the backend.

If you get an error, check that the uvicorn terminal is still running.

---
## 3. Single Prediction Tab – Test One Appointment

1. Click the **Single Prediction** tab.
2. Fill the form (example values):

   **Column 1**
   - Age: `45`
   - Gender: `F`
   - Neighbourhood: `JARDIM DA PENHA` (or any valid name)

   **Column 2**
   - Scheduled Day: today’s date
   - Appointment Day: 7 days from today
   - SMS Received: `0`

   **Column 3**
   - Scholarship: `0`
   - Hypertension: `1`
   - Diabetes: `0`
   - Alcoholism: `0`
   - Handicap: `0`

3. Click **Predict & Explain**.

You should see:
- A green success box, for example:
  > Predicted no-show risk: 63.2% (level: high)
- Under **Top reasons**: a list of features with direction and impact.
- Under **Recommended actions**: a list of actions (e.g., call patient, send SMS).

If you see all three, then:
- The model prediction works.
- Explainability works.
- The recommendation rules work.

---
## 4. Bulk (CSV) Tab – Test Many Appointments

1. Click **Bulk (CSV)** tab.
2. Create a small CSV file (e.g. in Excel or Notepad) with this content:

   ```csv
   age,gender,neighbourhood,scholarship,hypertension,diabetes,alcoholism,handicap,sms_received,scheduled_day,appointment_day
   40,F,JARDIM DA PENHA,0,1,0,0,0,0,2025-01-01,2025-01-10
   30,M,JARDIM CAMBURI,1,0,0,0,0,1,2025-01-02,2025-01-05
   ```

   Save it as `test_bulk.csv`.

3. In the dashboard:
   - Click **Upload CSV**, choose `test_bulk.csv`.
   - You should see a preview table.
4. Click **Run Bulk Prediction**.

Expected result:
- The output table shows all original columns *plus* two new ones:
  - `risk`
  - `risk_level`

If you see that, `/predict_bulk` is working.

---
## 5. Insights Tab – Check Metrics & Patterns

1. Click **Insights** tab.
2. Click **Refresh Insights**.

You should see:
- **Model Metrics** JSON (AUC, F1, confusion matrix).
- **Aggregate Insights (JSON)**.
- Charts:
  - Bar chart: no-show rate by **day_of_week**.
  - Bar chart: no-show rate by **wait_time_bucket**.

If these appear, that confirms:
- Training outputs (metrics + insights) were saved.
- `/risk_summary` is working.

---
## 6. Overbooking Planner Tab – Test Overbooking Logic

1. Click **Overbooking Planner** tab.
2. Set **Number of slots** to `2`.
3. For each slot (inside its expander):

   **Slot 1**
   - Slot ID: `2025-01-10T09:00`
   - Scheduled patients: `2`
   - Capacity: `2`
   - Average no-show risk: `0.7`

   **Slot 2**
   - Slot ID: `2025-01-10T10:00`
   - Scheduled patients: `2`
   - Capacity: `2`
   - Average no-show risk: `0.2`

4. Click **Get Overbooking Recommendations**.

Expected result:
- A table appears with columns like:
  - `slot_id`
  - `scheduled`
  - `capacity`
  - `expected_shows`
  - `recommended_overbook`

If this table appears, `/overbooking_recommendation` is working.

---
## 7. How to Decide “It Works”

Your system is working correctly if:

- Sidebar health check shows `{ "status": "ok" }`.
- Single Prediction tab gives:
  - Risk %, reasons, and recommended actions without errors.
- Bulk (CSV) tab:
  - Accepts a CSV and outputs new `risk` and `risk_level` columns.
- Insights tab:
  - Shows metrics/insights JSON and bar charts.
- Overbooking Planner tab:
  - Shows a table with `expected_shows` and `recommended_overbook` after you submit slots.

If any step fails, note the **exact red error message** in Streamlit and share it; that tells you (and me) exactly which part of the stack needs to be fixed.
