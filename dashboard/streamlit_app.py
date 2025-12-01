import requests
import streamlit as st

import os

API_URL = os.getenv("BACKEND_API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="No-Show Risk Dashboard", layout="wide")

st.title("Patient No-Show Prediction & Optimization")
st.markdown(
    "This is a demo clinic dashboard that predicts appointment no-show risk, explains key drivers, and suggests actions."
)

with st.sidebar:
    st.header("Backend API")
    st.caption("Configure this to point to your FastAPI backend (Render URL in the cloud, or localhost in development).")
    api_url = st.text_input("FastAPI base URL", API_URL)
    if st.button("Check API health"):
        try:
            resp = requests.get(f"{api_url}/health", timeout=5)
            st.write(resp.json())
        except Exception as e:
            st.error(f"Error contacting API: {e}")

    st.markdown("---")
    st.caption("Use the tabs above to switch between Single, Bulk, Insights, and Overbooking views.")

# Main navigation
single_tab, bulk_tab, insights_tab, overbook_tab = st.tabs(
    [
        "Single Prediction",
        "Bulk (CSV)",
        "Insights",
        "Overbooking Planner",
    ]
)

with single_tab:
    st.subheader("Single Appointment Risk Prediction & Explanation")

    col1, col2, col3 = st.columns(3)

    with col1:
        age = st.number_input("Age", min_value=0, max_value=120, value=40)
        gender = st.selectbox("Gender", ["M", "F"])
        neighbourhood = st.text_input("Neighbourhood", "JARDIM DA PENHA")

    with col2:
        scheduled_day = st.date_input("Scheduled Day")
        appointment_day = st.date_input("Appointment Day")
        sms_received = st.selectbox("SMS Received", [0, 1])

    with col3:
        scholarship = st.selectbox("Scholarship", [0, 1])
        hypertension = st.selectbox("Hypertension", [0, 1])
        diabetes = st.selectbox("Diabetes", [0, 1])
        alcoholism = st.selectbox("Alcoholism", [0, 1])
        handicap = st.selectbox("Handicap", [0, 1])

    if st.button("Predict & Explain", key="single_predict"):
        payload = {
            "age": age,
            "gender": gender,
            "scheduled_day": scheduled_day.isoformat(),
            "appointment_day": appointment_day.isoformat(),
            "sms_received": int(sms_received),
            "scholarship": int(scholarship),
            "hypertension": int(hypertension),
            "diabetes": int(diabetes),
            "alcoholism": int(alcoholism),
            "handicap": int(handicap),
            "neighbourhood": neighbourhood,
        }
        try:
            resp = requests.post(f"{api_url}/explain", json=payload, timeout=15)
            if resp.status_code == 200:
                data = resp.json()
                st.success(
                    f"Predicted no-show risk: {data['risk']*100:.1f}% (level: {data['risk_level']})"
                )
                st.write("**Top reasons:**")
                for r in data["reasons"]:
                    desc = r.get("description") or ""
                    st.markdown(
                        f"- **{r['feature']}** ({r['direction']}, impact={r['impact']:.3f}) {desc}"
                    )

                # Also show recommended actions from /predict
                try:
                    pred_resp = requests.post(
                        f"{api_url}/predict", json=payload, timeout=10
                    )
                    if pred_resp.status_code == 200:
                        pdata = pred_resp.json()
                        st.write("**Recommended actions:**")
                        for action in pdata["recommended_actions"]:
                            st.markdown(f"- {action}")
                except Exception:
                    pass

            else:
                st.error(f"API error: {resp.status_code} - {resp.text}")
        except Exception as e:
            st.error(f"Request failed: {e}")

with bulk_tab:
    st.subheader("Bulk Prediction from CSV")
    st.markdown(
        "Upload a CSV with columns: age, gender, neighbourhood, scholarship, hypertension, "
        "diabetes, alcoholism, handicap, sms_received, scheduled_day, appointment_day."
    )
    file = st.file_uploader("Upload CSV", type=["csv"], key="bulk_csv")

    if file is not None:
        try:
            df = st.session_state.get("bulk_df") or None
            df = None
            import pandas as _pd

            df = _pd.read_csv(file)
            st.write("Preview of uploaded data:")
            st.dataframe(df.head())

            # Map columns to AppointmentInput list
            required_cols = [
                "age",
                "gender",
                "neighbourhood",
                "scholarship",
                "hypertension",
                "diabetes",
                "alcoholism",
                "handicap",
                "sms_received",
                "scheduled_day",
                "appointment_day",
            ]
            missing = [c for c in required_cols if c not in df.columns]
            if missing:
                st.error(f"Missing required columns in CSV: {missing}")
            else:
                if st.button("Run Bulk Prediction", key="run_bulk"):
                    records = df[required_cols].to_dict(orient="records")
                    try:
                        resp = requests.post(
                            f"{api_url}/predict_bulk", json=records, timeout=60
                        )
                        if resp.status_code == 200:
                            results = resp.json()
                            # Merge risk back into dataframe
                            risks = [r["risk"] for r in results]
                            levels = [r["risk_level"] for r in results]
                            df_result = df.copy()
                            df_result["risk"] = risks
                            df_result["risk_level"] = levels

                            st.success("Bulk prediction completed")
                            st.dataframe(df_result)
                        else:
                            st.error(
                                f"API error: {resp.status_code} - {resp.text}"
                            )
                    except Exception as e:
                        st.error(f"Request failed: {e}")
        except Exception as e:
            st.error(f"Failed to read CSV: {e}")

with insights_tab:
    st.subheader("No-Show Insights & Model Performance")

    if st.button("Refresh Insights", key="refresh_insights"):
        try:
            resp = requests.get(f"{api_url}/risk_summary", timeout=15)
            if resp.status_code == 200:
                data = resp.json()
                metrics = data.get("model_metrics", {})
                insights = data.get("insights", {})

                colm1, colm2 = st.columns(2)
                with colm1:
                    st.markdown("### Model Metrics")
                    st.json(metrics)

                with colm2:
                    st.markdown("### Aggregate Insights (JSON)")
                    st.json(insights)

                # Optional: quick plots if seaborn/matplotlib available
                try:
                    import pandas as _pd
                    import matplotlib.pyplot as _plt

                    st.markdown("### No-show rate by day of week")
                    by_dow = insights.get("by_day_of_week", {})
                    if by_dow:
                        dow_df = _pd.DataFrame(
                            {
                                "day_of_week": list(by_dow.keys()),
                                "no_show_rate": list(by_dow.values()),
                            }
                        )
                        st.bar_chart(dow_df.set_index("day_of_week"))

                    st.markdown("### No-show rate by wait time bucket")
                    by_wait = insights.get("by_wait_time_bucket", {})
                    if by_wait:
                        wait_df = _pd.DataFrame(
                            {
                                "wait_time_bucket": list(by_wait.keys()),
                                "no_show_rate": list(by_wait.values()),
                            }
                        )
                        st.bar_chart(wait_df.set_index("wait_time_bucket"))

                except Exception:
                    pass

            else:
                st.error(f"API error: {resp.status_code} - {resp.text}")
        except Exception as e:
            st.error(f"Request failed: {e}")

with overbook_tab:
    st.subheader("Overbooking Planner")
    st.markdown(
        "Provide per-slot scheduled counts, capacity, and average risk to get overbooking suggestions."
    )

    num_slots = st.number_input("Number of slots", min_value=1, max_value=24, value=4)

    slot_rows = []
    for i in range(num_slots):
        with st.expander(f"Slot {i+1}"):
            slot_id = st.text_input(f"Slot ID {i+1}", value=f"2025-01-01T0{i+8}:00", key=f"slot_id_{i}")
            scheduled = st.number_input(
                f"Scheduled patients {i+1}", min_value=0, max_value=50, value=2, key=f"sched_{i}"
            )
            capacity = st.number_input(
                f"Capacity {i+1}", min_value=1, max_value=20, value=2, key=f"cap_{i}"
            )
            avg_risk = st.slider(
                f"Average no-show risk {i+1}", min_value=0.0, max_value=1.0, value=0.5, key=f"risk_{i}"
            )
            slot_rows.append(
                {
                    "slot_id": slot_id,
                    "scheduled": int(scheduled),
                    "capacity": int(capacity),
                    "avg_risk": float(avg_risk),
                }
            )

    if st.button("Get Overbooking Recommendations", key="overbook_btn"):
        try:
            resp = requests.post(
                f"{api_url}/overbooking_recommendation", json=slot_rows, timeout=15
            )
            if resp.status_code == 200:
                out = resp.json()
                st.success("Overbooking recommendations ready")
                st.dataframe(out)
            else:
                st.error(f"API error: {resp.status_code} - {resp.text}")
        except Exception as e:
            st.error(f"Request failed: {e}")

st.markdown("---")
st.caption(
    "Demo system – not for clinical use. For portfolio and prototype purposes only."
)
