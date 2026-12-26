# Software Requirements Specification (SRS)

**Project:** UPI / Digital Payment Failures & Fraud Risk Analytics  
**Version:** 1.0  

---

## 1. Introduction
### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional, non-functional, data, and acceptance requirements for the **UPI / Digital Payment Failures & Fraud Risk Analytics** system. It serves as a contract between project design, implementation, testing, and academic evaluation.

### 1.2 Scope
The system ingests raw UPI payment CSV logs into a Python ETL pipeline, outputs cleaned star-schema CSV tables and a quality audit log, loads a SQLite relational warehouse, executes 7 analytical SQL queries, generates KPI summaries and static charts, serves an interactive Streamlit web dashboard, and validates data integrity via an automated test suite.

---

## 2. Overall Description
### 2.1 Users
| User Role | Needs |
|---|---|
| **Data Analyst / Student** | Run ETL scripts, inspect data-quality logs, query SQLite, and review notebook insights. |
| **Operations / Payment Manager** | Monitor failure rates, bank/region bottlenecks, and monthly trends on the Streamlit dashboard. |
| **Risk / Fraud Analyst** | Track fraud-flagged transaction volume, exposure value, and high-risk merchant categories/segments. |
| **Faculty Evaluator / Reviewer** | Verify schema design, SQL accuracy, reproducible execution, test results, and clear documentation. |

### 2.2 Assumptions
- Transactions represent synthetic 2025 UPI attempts with no real personal or banking data.
- A transaction with `status` in `('FAILED', 'TIMEOUT', 'PENDING')` is counted as a payment issue.
- Missing `region_id` values (0.33% of rows) are imputed to the modal region (`REG01`) to preserve row count.
- All monetary values are expressed in Indian Rupees (`INR` / `Rs.`).

### 2.3 Constraints
- Must run locally on standard Windows/Linux/macOS machines using Python 3 and open-source libraries.
- Must use SQLite 3 locally while documenting Oracle SQL migration differences.
- Must not silently drop rows during cleaning; all deduplication and imputation steps must be logged.

---

## 3. Functional Requirements
| ID | Requirement | Priority |
|---|---|---|
| **FR1** | Generate 6 raw CSV star-schema tables with fixed seed (`seed=42`) and injected duplicates, nulls, invalid values, and inconsistent text into `data/raw/`. | High |
| **FR2** | Clean all raw CSVs into `data/clean/`, fixing text casing, date formats, duplicates, missing values, invalid ranges, and status/reason conflicts. | High |
| **FR3** | Record every cleaning rule applied and exact count of affected rows in `reports/data_quality_log.csv`. | High |
| **FR4** | Define a star schema (`sql/schema.sql`) with primary keys, foreign keys, `CHECK` constraints, indexes, and Oracle migration notes. | High |
| **FR5** | Load cleaned CSVs into `data/upi_analytics.db` with foreign-key enforcement enabled (`PRAGMA foreign_keys = ON`). | High |
| **FR6** | Execute 7 analytical SQL queries (`sql/queries.sql`) using `JOIN`, `GROUP BY`, `CASE`, and `LAG`, exporting each result as CSV in `reports/sql_results/`. | High |
| **FR7** | Compute project KPIs into `reports/kpis.json` and save 4 annotated PNG charts (monthly trend, by region, by category, problem area) to `reports/charts/`. | High |
| **FR8** | Provide a documented Jupyter notebook (`notebooks/Analysis.ipynb`) explaining every code cell with a preceding markdown cell and citing real numbers. | Medium |
| **FR9** | Provide decoupled backend (`backend/analytics_service.py`, FastAPI `backend/api.py`) and HTTP-only Streamlit frontend (`frontend/dashboard.py`) with sidebar filters (incl. Bank Type & all 16 banks), 4 KPI tiles, 3 dynamic charts, and a data-source caption. | High |
| **FR10** | Run automated tests (`tests/test_pipeline.py`) checking PK uniqueness, nulls, valid ranges, referential integrity, and Python-vs-SQL reconciliation; save `reports/test_results.csv`. | High |

---

## 4. Non-Functional Requirements
| ID | Requirement | How It Is Measured |
|---|---|---|
| **NFR1** | **Reproducibility** — Pipeline produces identical cleaned rows, KPIs, and DB totals across runs. | Re-running `01_generate_data.py` → `04_analysis_charts.py` with `seed=42` yields exact matching `reports/kpis.json`. |
| **NFR2** | **Data Accuracy & Reconciliation** — Analytics totals must match SQL warehouse totals exactly. | `tests/test_pipeline.py` asserts `abs(Python_total - SQL_total) < 0.01` and exact count equality (`T06`–`T09`). |
| **NFR3** | **Performance** — Full ETL, DB load, SQL queries, and chart generation complete quickly on a student laptop. | End-to-end execution of scripts `01` through `04` completes in under 60 seconds for 12,000 rows. |
| **NFR4** | **Usability** — Dashboard controls are self-explanatory and charts have clear titles, labels, and legends. | Visual review of all 4 PNG charts and Streamlit sidebar filtering with zero overlapping labels. |
| **NFR5** | **Maintainability** — Modular pipeline separated into numbered scripts, SQL files, docs, and tests. | Each stage resides in its dedicated script/folder with docstrings and inline comments. |
| **NFR6** | **Portability** — Schema and SQL queries document exact Oracle differences alongside SQLite. | Verified inline comments in `sql/schema.sql` and `sql/queries.sql` + table in `docs/ER_Diagram.md`. |

---

## 5. Data Requirements
- **Tables:** `dim_date` (365 rows), `dim_region` (8 rows), `dim_merchant_category` (8 rows), `dim_bank` (16 rows), `dim_device` (6 rows), `fact_transactions` (12,000 clean rows).
- **Primary Keys:** Unique, non-null IDs on all 6 tables (`date_key`, `region_id`, `category_id`, `bank_id`, `device_id`, `transaction_id`).
- **Domain Constraints:** `amount_inr > 0`, `response_time_ms > 0`, `txn_hour BETWEEN 0 AND 23`, `fraud_risk_score BETWEEN 0 AND 100`, binary flags in `{0, 1}`.
- **Referential Integrity:** All 5 foreign keys in `fact_transactions` must resolve to valid dimension records with 0 orphan rows.
- **Metadata:** Every column is documented in `docs/Data_Dictionary.xlsx`.

---

## 6. Acceptance Criteria
1. All raw CSVs exist in `data/raw/` and all cleaned CSVs exist in `data/clean/` with `12,000` unique `transaction_id` rows.
2. `reports/data_quality_log.csv` logs every applied cleaning rule with exact non-negative row counts.
3. `data/upi_analytics.db` loads cleanly with `PRAGMA foreign_key_check` returning **0 violations**.
4. All **7 SQL query CSVs** are generated under `reports/sql_results/`.
5. All **4 PNG charts** exist in `reports/charts/` with titles, axis labels, legends, and readable values.
6. `frontend/dashboard.py` compiles cleanly with zero imports from `backend/`, and updates KPIs and charts over HTTP when sidebar filters change.
7. `tests/test_pipeline.py` outputs **10/10 PASS** and writes `reports/test_results.csv`.
