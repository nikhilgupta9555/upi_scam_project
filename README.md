# UPI & Digital Payment Failures & Fraud Risk Analytics

An end-to-end B.Tech 2nd-Year Data Analytics project with a **separated Backend (SQLite + FastAPI) and Frontend (Streamlit)** architecture across **16 Indian UPI banks**.

## Problem Statement
Rapid growth in UPI and digital payments has increased transaction volumes across banks, regions, and merchant categories, making payment reliability and fraud monitoring critical for user trust and revenue retention. However, recurring technical failures (timeouts, server declines, network errors) and suspicious high-value anomalies cause lost transactions, customer churn, and potential financial fraud. This project analyzes cleaned transaction-level payment data using a star-schema warehouse, SQL, a FastAPI backend, and an interactive Streamlit frontend to pinpoint failure bottlenecks, quantify fraud risk patterns, and recommend actionable fixes.

## Key Results (Verified from `reports/kpis.json` & `tests/test_pipeline.py`)
| Metric | Result |
|---|---|
| Cleaned Transactions | **12,000** (2025, zero duplicates/nulls) |
| Banks Covered | **16** (Public, Private, Payments, Small Finance) |
| Total Transaction Value | **Rs. 2,88,94,081.80** (Avg ticket: Rs. 2,407.84) |
| Success Rate / Failure Rate | **89.12%** success / **10.88%** issue rate (1,305 txns) |
| Failed / At-Risk Value | **Rs. 30,76,554.93** (Retry recovery: 41.38%) |
| Fraud-Flagged Transactions | **320** (**2.67%**) \| Exposure: **Rs. 13,97,291.43** |
| Peak Volume / Worst Failure Month | **2025-10** (1,280 txns) / **2025-08** (13.96% failures) |
| Highest Failure Region | **Patna & Ranchi** (16.04%) vs. Mumbai Metro (9.18%) |
| Highest vs. Lowest Failure Bank | **Punjab National Bank** (15.16%) vs. **Federal Bank** (7.06%) |
| Top Failure Root Cause | **NETWORK_TIMEOUT** (534 issues, **40.92%**) |
| Highest Fraud Category | **Gaming & Digital Goods** (**8.01%**) |
| Top Value Category | **Electronics** (**Rs. 1,23,40,495.62**) |
| Data Quality Audit | **23 rules**, **1,289** logged fixes, 0 silent drops |
| Automated Tests | **10/10 PASS** (incl. Python vs. SQL reconciliation) |

## Folder Structure
```text
Data_analyst/
├── backend/
│   ├── __init__.py
│   ├── analytics_service.py         # Parameterized SQLite query & KPI service
│   └── api.py                       # FastAPI REST server (/api/* + /docs)
├── frontend/
│   ├── __init__.py
│   └── dashboard.py                 # Streamlit UI (Direct Service or REST API mode)
├── app/
│   └── streamlit_app.py             # Compatibility wrapper -> frontend/dashboard.py
├── data/
│   ├── raw/                         # Raw synthetic CSVs with injected issues
│   ├── clean/                       # Cleaned star-schema CSVs (16 banks)
│   └── upi_analytics.db             # SQLite star-schema warehouse
├── docs/
│   ├── 01_Synopsis.md               # One-page project synopsis (P2)
│   ├── 02_SRS.md                    # Software Requirements Specification (P3)
│   ├── 03_Report.md                 # Final project report (P17)
│   ├── Data_Dictionary.xlsx         # Column-level metadata dictionary (P5)
│   └── ER_Diagram.md                # Mermaid ER diagram + draw.io guide (P7)
├── notebooks/
│   └── Analysis.ipynb               # Step-by-step annotated notebook (P10)
├── reports/
│   ├── charts/                      # 4 PNG analytical charts (P9)
│   ├── sql_results/                 # CSV outputs for all 7 SQL queries (P8)
│   ├── data_quality_log.csv         # Complete cleaning audit log (P6)
│   ├── kpis.json                    # Verified headline KPIs (P9)
│   └── test_results.csv             # Automated test results (P15)
├── sql/
│   ├── schema.sql                   # SQLite star schema DDL + Oracle notes (P7)
│   └── queries.sql                  # 7 SQL queries (JOIN, GROUP BY, CASE, LAG)
├── src/
│   ├── 01_generate_data.py          # Synthetic raw data generator (P4)
│   ├── 02_clean_data.py             # Cleaning pipeline & quality logger (P6)
│   ├── 03_load_sql.py               # SQLite loader & query runner (P8)
│   ├── 04_analysis_charts.py        # KPI calculator & 4 PNG charts (P9)
│   ├── 05_build_data_dictionary.py  # Generates docs/Data_Dictionary.xlsx
│   └── 06_build_notebook.py         # Generates notebooks/Analysis.ipynb
├── tests/
│   └── test_pipeline.py             # Integrity & reconciliation tests (P15)
├── requirements.txt
└── README.md
```

## How to Run (Separated Backend & Frontend)
1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Generate & clean data (`data/raw/` → `data/clean/`):**
   ```bash
   python src/01_generate_data.py
   python src/02_clean_data.py
   ```
3. **Load SQLite star schema, run 7 SQL queries, build KPIs/charts & verify tests:**
   ```bash
   python src/03_load_sql.py
   python src/04_analysis_charts.py
   python tests/test_pipeline.py
   ```
4. **Start the Backend API (Terminal 1 — optional if using Direct mode):**
   ```bash
   uvicorn backend.api:app --reload --port 8000
   ```
   Interactive Swagger docs: `http://127.0.0.1:8000/docs`
5. **Start the Frontend Dashboard (Terminal 2):**
   ```bash
   streamlit run frontend/dashboard.py
   ```
   *(You can switch between **Direct Service** mode and **FastAPI REST API** mode right from the sidebar.)*

## Banks Covered (16 Indian UPI Banks)
- **Public (6):** State Bank of India, Punjab National Bank, Bank of Baroda, Canara Bank, Union Bank of India, Indian Bank
- **Private (7):** HDFC Bank, ICICI Bank, Axis Bank, Kotak Mahindra Bank, IndusInd Bank, Yes Bank, Federal Bank
- **Payments (2):** Paytm Payments Bank, Airtel Payments Bank
- **Small Finance (1):** AU Small Finance Bank

## Backend API Endpoints (`backend/api.py`)
| Endpoint | Description |
|---|---|
| `GET /api/health` | API status, SQLite DB path, and loaded bank count |
| `GET /api/filters` | Distinct values for months, regions, categories, bank types, banks, and devices |
| `GET /api/kpis` | Filtered headline KPIs (volume, value, failure rate, fraud exposure, latency) |
| `GET /api/monthly-trend` | Monthly volume, failure rate, and fraud rate |
| `GET /api/regions` | Regional failure rates, failed value, and fraud rates |
| `GET /api/categories` | Merchant category value, average ticket, and fraud rates |
| `GET /api/banks` | Per-bank reliability, server-down count, timeouts, and latency (all 16 banks) |
| `GET /api/devices` | Device and app-channel breakdown |
| `GET /api/root-causes` | Failure root-cause counts, impacted value, and retry recovery rates |
| `GET /api/transactions?limit=50` | Filtered transaction sample preview (`1–500` rows) |
| `GET /api/data-quality` | Cleaning audit log from `reports/data_quality_log.csv` |

*(All filterable endpoints accept optional comma-separated query parameters: `months`, `regions`, `categories`, `banks`, `bank_types`, `devices`.)*

## Data Source
Synthetic UPI & Digital Payment dataset generated deterministically with fixed `seed=42` (`src/01_generate_data.py`) across **16 Indian banks** for academic analytics demonstration. No real personal or bank customer data is used.

## Key Assumptions
- Any transaction with `status` in `('FAILED', 'TIMEOUT', 'PENDING')` is classified as a payment issue.
- Missing `region_id` values (40 rows, 0.33%) are imputed with the modal region (`REG01`) to preserve row count.
- All currency figures are in Indian Rupees (`INR` / `Rs.`).

## AI Usage
AI assistance was used to scaffold the modular backend/frontend architecture, ETL/SQL/visualization scripts, and documentation. All scripts, API endpoints, database constraints, charts, KPI outputs, and test assertions were executed and verified locally in this workspace.

## Demo Link
*(Add your deployed Streamlit Community Cloud / API URL or local recording link here after pushing to GitHub.)*
