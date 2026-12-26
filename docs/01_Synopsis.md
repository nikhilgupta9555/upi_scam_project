# Project Synopsis

**Project Title:** UPI / Digital Payment Failures & Fraud Risk Analytics  
**Program:** B.Tech 2nd Year — Data Analytics Project  

---

## 1. Problem
Digital payments through UPI have grown very fast across India. Because millions of payments pass through different banks, regions, and apps every day, payment failures (timeouts, server crashes, declined requests) and suspicious high-value fraud attempts hurt customer trust and cause lost business. This project cleans transaction-level payment data, organizes it into a star-schema database, and analyzes where failures and fraud happen most so teams can fix them.

## 2. Objectives
1. Build a repeatable Python cleaning script that fixes duplicates, missing values, invalid values, and inconsistent text, and logs **100%** of changes in `reports/data_quality_log.csv`.
2. Design and load a **SQLite star schema** (`fact_transactions` + 5 dimension tables) and answer all business questions with **7 SQL queries** (including `JOIN`, `GROUP BY`, `CASE`, and `LAG`).
3. Compute headline KPIs and generate **4 clear PNG charts** showing monthly trends, regional reliability, merchant category fraud risk, and top failure root causes.
4. Build an interactive **Streamlit dashboard** and an automated **test script** (`tests/test_pipeline.py`) that verifies data quality and reconciles Python totals against SQL totals.

## 3. Scope
### In Scope
- Synthetic 2025 UPI transaction dataset (12,000 clean rows across 8 regions, 8 merchant categories, **16 Indian banks** across Public/Private/Payments/Small Finance, and 6 device/channel types).
- End-to-end ETL in Python (`pandas` + `numpy`) with an explicit data-quality audit log.
- SQLite star-schema warehouse (`sql/schema.sql`) with Oracle migration notes and 7 analytical SQL queries.
- Separated **backend** (`backend/analytics_service.py` + FastAPI `backend/api.py`) and **frontend** (`frontend/dashboard.py`) architecture, plus 4 static matplotlib charts and 1 documented Jupyter notebook (`notebooks/Analysis.ipynb`).
- Automated integrity testing (`tests/test_pipeline.py`), data dictionary (`docs/Data_Dictionary.xlsx`), SRS, README, and final report.

### Out of Scope
- Live banking/NPCI API integration or real customer PII data.
- Production machine-learning fraud-blocking models deployed in real time.
- Mobile app UI development or payment gateway transaction settlement.

## 4. Data Source
A **synthetic dataset** generated deterministically with fixed random seed (`seed=42`) using `src/01_generate_data.py`. Realistic operational patterns (festive volume surges, evening peak congestion, public-vs-private bank latency gaps, and category fraud profiles) and intentional raw data-quality issues (duplicates, missing values, negative/zero amounts, out-of-range scores, and inconsistent text) are injected into `data/raw/` to simulate real-world messy payment logs.

## 5. Tools & Technologies
- **Programming & ETL:** Python 3, `pandas`, `numpy`
- **Database & SQL:** SQLite 3 (with Oracle compatibility notes)
- **Visualization & Dashboard:** `matplotlib`, Streamlit
- **Documentation & Notebook:** Jupyter Notebook (`.ipynb`), `openpyxl` (`.xlsx`), Markdown, Mermaid / draw.io
- **Version Control:** Git / GitHub

## 6. Deliverables
- Data generation, cleaning, SQL loading, and chart scripts (`src/01_*.py` – `src/06_*.py`)
- Raw and cleaned CSV datasets (`data/raw/`, `data/clean/`) and SQLite DB (`data/upi_analytics.db`)
- Star schema DDL (`sql/schema.sql`), ER diagram (`docs/ER_Diagram.md`), and 7 SQL queries (`sql/queries.sql`)
- Data dictionary (`docs/Data_Dictionary.xlsx`), KPI JSON (`reports/kpis.json`), 4 PNG charts (`reports/charts/`), SQL outputs (`reports/sql_results/`), and quality log (`reports/data_quality_log.csv`)
- Jupyter notebook (`notebooks/Analysis.ipynb`) and decoupled Streamlit dashboard (`frontend/dashboard.py`) + FastAPI backend (`backend/api.py`)
- Automated pipeline tests (`tests/test_pipeline.py`, `reports/test_results.csv`)
- Synopsis, SRS, README, and final report

## 7. 6-Week Plan
| Week | Milestone | Key Output |
|---|---|---|
| Week 1 | Topic selection, problem definition, synopsis & SRS | `docs/01_Synopsis.md`, `docs/02_SRS.md` |
| Week 2 | Synthetic dataset design, raw data generation & data dictionary | `src/01_generate_data.py`, `data/raw/`, `docs/Data_Dictionary.xlsx` |
| Week 3 | Data cleaning pipeline & audit logging | `src/02_clean_data.py`, `data/clean/`, `reports/data_quality_log.csv` |
| Week 4 | Star schema modeling, SQLite load & 7 SQL queries | `sql/schema.sql`, `sql/queries.sql`, `data/upi_analytics.db` |
| Week 5 | KPI computation, 4 PNG charts, notebook & Streamlit dashboard | `reports/charts/`, `notebooks/Analysis.ipynb`, `frontend/dashboard.py` |
| Week 6 | Automated testing, final report, README & viva preparation | `tests/test_pipeline.py`, `docs/03_Report.md`, `README.md` |

## 8. Expected Outcome
A reproducible, fully tested analytics solution that clearly highlights which months, regions, banks, device channels, and merchant categories drive UPI payment failures and fraud risk, accompanied by practical, number-backed recommendations to improve payment success rates and reduce fraud exposure.
