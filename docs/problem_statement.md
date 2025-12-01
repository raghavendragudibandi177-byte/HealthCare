# Patient Appointment No-Show Prediction & Optimization – Problem Definition

## 1. Business Problem

Across hospitals and clinics, 20–50% of scheduled outpatient appointments are missed ("no-shows"). This creates:

- Lost revenue per provider (often $150,000–$1,000,000 per year)
- Underutilized clinical capacity
- Wasted staff time (front desk, nursing, physicians)
- Longer wait times for other patients
- Poor continuity of care and worse health outcomes

Despite years of research and tooling, **the problem is still not consistently solved in practice**.

## 2. Why the Problem Is Still Unsolved (2025)

1. **High no-show rates persist**  
   - Primary care: ~25–35%  
   - Psychiatry/therapy: ~30–50%  
   - Radiology/imaging: ~15–25%  
   - Medicaid-heavy clinics: up to 60%

2. **No universal model fits every clinic**  
   Each clinic has unique:
   - Patient demographics and socio-economic context  
   - Neighbourhoods and travel distance patterns  
   - Scheduling workflows and reminder policies  
   - Insurance mix and appointment types  
   A static, one-size-fits-all model fails once deployed in a real clinic.

3. **Hospitals rarely operationalize AI**  
   Even where some analytics exist, typical interventions are:
   - Manual reminder calls  
   - Generic SMS reminders  
   - Blanket overbooking based on rules of thumb  
   - Front-desk staff judgment  
   There is little **closed-loop decision support** that turns risk predictions into concrete scheduling and outreach actions.

4. **Significant financial and operational impact**  
   Missed appointments lead to:
   - Direct revenue loss for providers  
   - Underused exam rooms and imaging equipment  
   - Poor staff scheduling (overstaffed during empty slots, understaffed during peaks)

5. **Limited startup focus**  
   Few companies specialize purely on no-show optimization, and EMR add-ons are often underused due to poor integration or lack of trust/interpretability.

6. **Model drift**  
   Even when a model is built:
   - Patient behaviour changes (e.g., telemedicine adoption, pandemics, economic shifts)  
   - New insurance rules and appointment types appear  
   - Clinic workflows change (new reminder policies, new schedulers)  
   Without monitoring and retraining, model performance degrades within 6–12 months.

7. **Broad applicability**  
   Almost every provider organization with scheduled appointments suffers from no-shows:
   - Large systems (Optum, UnitedHealth, Kaiser, Mayo, Cleveland Clinic)  
   - Regional hospitals and FQHCs  
   - Small specialty clinics and telemedicine startups

## 3. Stakeholders

- **Front Desk Staff**  
  Need a daily worklist of high-risk patients to call, text, or reschedule.

- **Scheduling Managers / Contact Center**  
  Need tools to prioritize outreach, manage bulk reminders, and adjust schedules.

- **Providers (Doctors, NPs, Therapists)**  
  Need predictable schedules and fewer last-minute gaps while avoiding unsafe overbooking.

- **Clinic / Operations Manager**  
  Needs dashboards to monitor utilization, no-show trends, and impact of interventions.

- **IT / Data / Analytics Teams**  
  Need a system that is explainable, monitorable, and integrates with existing EMR/scheduling systems.

## 4. Use Cases for the Product

1. **Per-appointment risk scoring**  
   For each upcoming appointment, compute the probability that the patient will no-show.

2. **Reason codes and explainability**  
   For each prediction, highlight main risk drivers in human language:
   - Long wait time between scheduling and appointment  
   - No SMS reminder sent  
   - Afternoon time slot historically high risk  
   - High-risk neighbourhood, etc.

3. **Actionable recommendations**  
   Based on risk band and drivers, recommend:
   - Call patient / send SMS / send email / WhatsApp  
   - Offer earlier or telemedicine slots  
   - Mark as safe/not safe to overbook that time block

4. **Bulk daily schedule triage**  
   For tomorrow’s schedule, produce a sorted list of appointments by risk so staff can focus on the top X% of at-risk patients.

5. **Overbooking planning**  
   For a given clinic day, use predicted risks to compute safe overbooking levels per time slot (e.g., 2pm slot: safe to overbook +1).

6. **Insight dashboards**  
   - No-show rate by day of week, hour of day, neighbourhood, wait-time buckets  
   - Effect of reminder policies  
   - Long-term trend of model performance and behaviour shifts

## 5. Desired Outcomes & KPIs

- **Clinical / Operational KPIs**
  - Relative reduction in no-show rate (e.g., 10–20%)  
  - Increase in appointment utilization / provider capacity  
  - Reduction in wasted provider hours per week  
  - Improved on-time access for patients (shorter wait lists)

- **Financial KPIs**
  - Incremental revenue captured per provider per year  
  - ROI of the system (additional revenue vs system + outreach costs)

- **Technical / Product KPIs**
  - Model performance: AUC, recall on no-shows, F1 score  
  - Adoption: % of front-desk staff actively using the daily risk list  
  - Time to update / retrain model when behaviour shifts

## 6. Scope of This Project

This project focuses on building a **realistic, product-like prototype** that includes:

- End-to-end ML pipeline (data → features → model → evaluation)
- API layer (FastAPI) for predictions, explanations, insights, and overbooking suggestions
- Interactive dashboard (Streamlit) for:
  - Single prediction with explanations & recommendations
  - Bulk CSV predictions
  - Insights visualization
  - Overbooking planner
- Monitoring artifacts (metrics & aggregate insights) to support drift analysis and retraining

Integration with live EMR / scheduling systems, real SMS/phone automation, and production-grade security are out of scope for the prototype but are considered in the architecture for future extension.
