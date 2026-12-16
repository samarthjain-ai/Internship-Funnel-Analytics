# Internship Funnel Analytics

A recruitment funnel analysis of a simulated Data Science and Analytics internship, using Python, SQL, Power BI and Streamlit.

> **Synthetic data.** Every record is generated. It is not QuantNexs Techno Innovations Pvt. Ltd.'s applicant database and says nothing about real recruitment performance. College names are used only as labels and imply no relationship.

## Overview

Funnel analytics shows how many candidates progress through each recruitment stage and where they drop out. This project demonstrates data validation, SQL funnel analysis, two dashboards and evidence-based recommendations.

## Objectives

- Analyse progression through Applied → Task Submitted → Interview → Selected → Joined.
- Calculate stage-wise and overall conversion rates.
- Identify colleges and application sources contributing joined and selected candidates.
- Measure average application-to-joining duration.
- Present results in dashboards and translate them into recommendations.

## Dataset

| Property | Value |
|---|---|
| Records / columns | 750 / 36 |
| Track | Data Science and Analytics only |
| Application dates | 1 July 2026 to 12 December 2026 |
| Snapshot date | 31 January 2027 (simulated) |
| Sources | LinkedIn, Website, WhatsApp, College / Faculty Referral, College Visit |

Column groups: applicant identity, education, application details, profile and documents, stage dates, outcome and derived fields. See [assumptions.md](assumptions.md).

## Tools

| Tool | Role |
|---|---|
| Python, Pandas, Jupyter | Loading, profiling and validation |
| SQLite, SQL (via SQLAlchemy) | Storage and funnel queries |
| Power BI Desktop | Dashboard |
| Streamlit, Plotly, custom CSS | Interactive web dashboard |

## Repository structure

```text
Internship-Funnel-Analytics/
├── README.md
├── requirements.txt
├── .gitignore
├── assumptions.md
├── internship_applications.csv
├── internship_funnel.db
├── internship_funnel_analysis.ipynb
├── dashboard/
│   ├── powerbi/
│   │   ├── internship Assignment.pbix
│   │   └── Internship_Funnel_Dashboard.png
│   └── streamlit/
│       ├── app.py
│       ├── requirements.txt
│       ├── streamlit_dashboard.png
│       └── assets/style.css
└── report/
    ├── Internship_Funnel_Analytics_Final_Report.docx
    └── Internship_Funnel_Analytics_Final_Report.pdf
```

## Workflow

1. Synthetic data generation.
2. Inspection and validation in Pandas.
3. SQLite database creation.
4. SQL funnel analysis.
5. Power BI and Streamlit dashboards.
6. Insights and recommendations.

## Key results

| Stage | Candidates (cumulative) | Conversion from previous stage |
|---|---:|---:|
| Applied | 750 | – |
| Task Submitted | 385 | 51.33% |
| Interview | 218 | 56.62% |
| Selected | 106 | 48.62% |
| Joined | 87 | 82.08% |

- Overall application to joining: **11.60%**
- Average days to join (87 joined candidates): **111.20**
- Top colleges by joined candidates: Graphic Era University (5), Thapar Institute of Engineering and Technology (5), College of Engineering Trivandrum (4), PES University (4), Vishwakarma Institute of Technology (4)
- Share of selected candidates: LinkedIn 25.47%, Website 21.70%, College / Faculty Referral 19.81%, WhatsApp 17.92%, College Visit 15.09%

## Business insights

1. **Task submission is the largest drop in volume:** 365 of 750 applicants did not submit, including 245 recorded as "Task not submitted".
2. **Interview to selection is the lowest conversion:** 48.62%.
3. **Most selected candidates join:** 82.08%. Of the other 19, 10 withdrew and 9 are pending.
4. **Source share is not source efficiency:** LinkedIn has the most selected candidates (27) but also the most applications (258); its selection rate is 10.47%.
5. **Days to join reflects application timing:** joining is anchored to January 2027, so 111.20 days does not measure recruiter speed.

Outcomes were generated independently of source and college, so differences between those groups are sampling noise.

## Recommendations (to test on real data)

1. Add clear task instructions and reminders; track submissions among assigned candidates (baseline 57.04%).
2. Use a structured interview scorecard; track Interview → Selected (baseline 48.62%).
3. Report each source's own funnel and each stage's duration before changing channel spending.

## Dashboards

### Power BI

![Power BI dashboard](dashboard/powerbi/Internship_Funnel_Dashboard.png)

[Download the .pbix file](dashboard/powerbi/internship%20Assignment.pbix) (requires Power BI Desktop).

### Streamlit

![Streamlit dashboard](dashboard/streamlit/streamlit_dashboard.png)

## Setup

```bash
git clone <your-repository-url>
cd Internship-Funnel-Analytics
python -m venv .venv
```

Activate the environment:

```bash
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

Install and run from the repository root:

```bash
pip install -r requirements.txt
jupyter notebook internship_funnel_analysis.ipynb
streamlit run dashboard/streamlit/app.py
```

Running the notebook rebuilds the table in `internship_funnel.db` from the CSV.

`requirements.txt` covers the whole project. `dashboard/streamlit/requirements.txt` covers a dashboard-only deployment.

## Limitations

- Synthetic data with a single internship track and simulated stage transitions.
- Source share is not source-wise conversion.
- College comparisons are descriptive and say nothing about institutional quality.
- Events after 12 December 2026 are projections, including all joining dates.
- No causal conclusions can be drawn.

## Deliverables

Dataset, SQLite database, notebook, assumptions, Power BI dashboard, Streamlit dashboard and the final report (DOCX and PDF).