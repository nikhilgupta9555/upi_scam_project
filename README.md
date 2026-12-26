<div align="center">

# 💳 UPI & Digital Payment Failures & Fraud Risk Analytics

**Turning 12,000 messy digital payment logs into clear reliability & fraud insights across 16 Indian UPI banks.**

*An end-to-end B.Tech Data Analytics project featuring a **Star-Schema SQLite Warehouse**, **FastAPI Backend**, **Streamlit Frontend**, **Automated Quality Tests**, and **Executive Visual Diagnostics**.*

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Star%20Schema-003B57?logo=sqlite&logoColor=white)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Banks](https://img.shields.io/badge/Indian%20Banks-16-1B365D)
![Tests](https://img.shields.io/badge/Pipeline%20Tests-10%2F10%20PASS-2EA44F)
![Data](https://img.shields.io/badge/Data-Synthetic%20(seed%3D42)-6C7A89)

[Key Findings](#-key-findings-the-story-in-the-data) · [Visual Gallery](#-visual-gallery) · [Architecture](#-architecture) · [Quickstart](#-quickstart) · [API Docs](#-backend-api-endpoints)

</div>

---

## 🎯 Why This Project Matters

Every failed UPI payment is a frustrated user and lost revenue — and every missed high-risk anomaly is potential fraud. This project simulates a **real-world payment operations analytics platform**:

1. **Ingests messy raw logs** with duplicates, nulls, invalid amounts, out-of-range risk scores, and inconsistent text.
2. **Cleans & audits every fix** with **0 silent drops** (`23` logged rules, `1,289` fixes).
3. **Models a normalized Star Schema** (`fact_transactions` + 5 dimension tables) in SQLite with Oracle migration notes.
4. **Serves live insights** through a cleanly separated **FastAPI Backend** and **Streamlit Frontend**.
5. **Proves accuracy automatically** with **10/10 PASS** integrity & Python-vs-SQL reconciliation checks.

---

## 📊 At-a-Glance KPIs (2025 Verified Snapshot)

| 🧾 Transactions | 💰 Total Value | ⚠️ Failure / Issue Rate | 💸 Value at Risk | 🛡️ Fraud Flagged | 🧪 Automated Tests |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **12,000** | **₹2.89 Cr** | **10.88%** | **₹30.77 L** | **2.67%** | **10 / 10 PASS** |
| *Zero nulls & dupes* | *Avg ticket ₹2,408* | *1,305 issue txns* | *41.38% retry recovery* | *320 flags (₹13.97 L)* | *Py = SQL to ₹0.00* |

---

## 🔍 Key Findings: The Story in the Data

- **⏱️ Network Timeouts Dominate:** `NETWORK_TIMEOUT` alone triggers **534 issues (40.92%)**, averaging **10,044 ms** latency — ahead of `BANK_SERVER_DOWN` (**24.60%**).
- **📅 Festive Volume Meets Summer Bottlenecks:** Volume peaks in **October 2025 (`1,280` txns)**, while failure rate peaks in **August 2025 (`13.96%`)**.
- **🗺️ Tier-3 Gap vs. Metro Exposure:** **Patna & Ranchi (Tier 3)** has the highest failure rate (**16.04%** vs. **Mumbai Metro at 9.18%**), while high-volume **Delhi NCR** carries the largest failed value (**₹6.32 L**).
- **🏦 Public vs. Private Bank Divide (16 Banks):** All **top 5 highest-failure banks** are Public Sector (**Punjab National Bank `15.16%`**, **Canara Bank `15.11%`**, **Union Bank of India `14.90%`**, **State Bank of India `14.75%`**, **Bank of Baroda `13.47%`**) — more than double **Federal Bank (`7.06%`)**.
- **🎮 High Fraud Rate vs. High Fraud Value:** **Gaming & Digital Goods** has the highest fraud-flag rate (**8.01%**), while **Electronics** accounts for **₹9.33 L** of fraud exposure (**₹1.23 Cr** total value).
- **📱 Browser Collect Fails ~2× More Than Native iOS:** **Mobile Browser (Web Collect)** fails **16.53%** of the time vs. **iPhone (Native UPI App)** at **8.66%**.
- **🌙 Highest-Risk Segment (SQL `CASE` Matrix):** `Micro (< ₹500)` × `Late Night (00–05)` × `Public` banks reaches a **22.35% combined risk rate** (`85` txns).

---

## 📈 Visual Gallery

<table>
  <tr>
    <td width="50%">
      <strong>1. Monthly Volume, Failure & Fraud Trend</strong>
      <img src="reports/charts/01_monthly_trend.png" alt="Monthly UPI Transaction Trend" />
    </td>
    <td width="50%">
      <strong>2. Regional Reliability & Value at Risk</strong>
      <img src="reports/charts/02_by_region.png" alt="Regional UPI Reliability" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>3. Merchant Category Value vs. Fraud Risk</strong>
      <img src="reports/charts/03_by_category.png" alt="Merchant Category Value and Fraud" />
    </td>
    <td width="50%">
      <strong>4. Root Causes & 16-Bank Reliability</strong>
      <img src="reports/charts/04_problem_area.png" alt="Root Causes and 16 Bank Reliability" />
    </td>
  </tr>
</table>

---

## 🏗️ Architecture

```mermaid
flowchart LR
    A["Raw CSVs (data/raw/)\n12,180 messy rows"] --> B["ETL & Cleaning\nsrc/02_clean_data.py"]
    B --> C["Clean CSVs (data/clean/)\n12,000 rows + Audit Log"]
    C --> D[("SQLite Star Schema\ndata/upi_analytics.db")]
    D --> E["7 SQL Queries\nsql/queries.sql"]
    D --> F["Backend Service\nbackend/analytics_service.py"]
    F --> G["FastAPI REST Server\nbackend/api.py"]
    G -- "HTTP JSON REST API" --> H["Streamlit Frontend\nfrontend/dashboard.py"]
    C --> I["Charts & KPIs\nsrc/04_analysis_charts.py"]
    D --> J["Automated Tests\ntests/test_pipeline.py"]
```

---

## 🚀 Quickstart

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Launch Frontend & Backend (Decoupled Architecture)

**Option A — Frontend only against the live Vercel Backend API** *(fastest)*:
```bash
pip install -r frontend/requirements.txt
streamlit run frontend/dashboard.py
```

**Option B — Run Both Locally (Two Terminals)**:
```bash
# Terminal 1 — FastAPI Backend (Swagger docs at http://127.0.0.1:8000/docs)
pip install -r backend/requirements.txt
uvicorn backend.api:app --reload --port 8000

# Terminal 2 — Streamlit Frontend (switch sidebar to "Local API (127.0.0.1:8000)")
pip install -r frontend/requirements.txt
streamlit run frontend/dashboard.py
```

### 3. Rebuild the Full Data Pipeline from Scratch *(optional)*
```bash
python src/01_generate_data.py   # Generate raw synthetic data (seed=42)
python src/02_clean_data.py      # Clean data + write reports/data_quality_log.csv
python src/03_load_sql.py        # Build SQLite star schema + export 7 SQL CSVs
python src/04_analysis_charts.py # Compute reports/kpis.json + 4 PNG charts
python tests/test_pipeline.py    # Verify 10/10 integrity & SQL reconciliation checks
```

---

## 💡 Actionable Recommendations

| Priority | Action | Target Impact |
| :---: | :--- | :--- |
| **P1** | Add exponential-backoff retries & dynamic PSP fallback for `NETWORK_TIMEOUT` | Cuts the **40.92%** largest failure bucket (especially Tier-2/3 cities) |
| **P2** | Pre-scale server capacity ahead of **Aug–Oct** spikes on Public bank connectors | Addresses **13.47%–15.16%** failure rates across top 5 Public banks |
| **P3** | Migrate **Web Collect** checkouts to **Native UPI App Intent** | Moves users off the **16.53%** failure browser flow toward **8.66%–10.36%** native flows |
| **P4** | Trigger step-up verification (velocity/OTP) on high-risk categories & late-night spikes | Protects **Gaming (`8.01%`)** and **Electronics (`₹9.33 L` exposure)** without adding friction to `Groceries` (`1.09%`) |

---

## 🏦 Banks Covered (16 Indian UPI Banks)

<details>
<summary><strong>Click to expand all 16 banks across 4 categories</strong></summary>

| Category | Count | Banks Included |
| :--- | :---: | :--- |
| **Public Sector** | 6 | State Bank of India (`@oksbi`), Punjab National Bank (`@okpnb`), Bank of Baroda (`@okbob`), Canara Bank (`@cnrb`), Union Bank of India (`@uboi`), Indian Bank (`@indianbk`) |
| **Private Sector** | 7 | HDFC Bank (`@okhdfcbank`), ICICI Bank (`@okicici`), Axis Bank (`@okaxis`), Kotak Mahindra Bank (`@okkotak`), IndusInd Bank (`@indus`), Yes Bank (`@ybl`), Federal Bank (`@fbl`) |
| **Payments Banks** | 2 | Paytm Payments Bank (`@paytm`), Airtel Payments Bank (`@airtel`) |
| **Small Finance** | 1 | AU Small Finance Bank (`@aubank`) |

</details>

---

## 🔌 Backend API Endpoints

<details>
<summary><strong>Click to expand all 11 FastAPI REST endpoints (<code>backend/api.py</code>)</strong></summary>

| Endpoint | Description |
| :--- | :--- |
| `GET /api/health` | Service status, SQLite DB path, and loaded bank count |
| `GET /api/filters` | Distinct filter values (months, regions, categories, bank types, banks, devices) |
| `GET /api/kpis` | Filtered headline KPIs (volume, value, failure rate, fraud exposure, avg latency) |
| `GET /api/monthly-trend` | Monthly volume, failure rate, and fraud rate |
| `GET /api/regions` | Regional failure rates, failed value, and fraud rates |
| `GET /api/categories` | Merchant category value, average ticket, and fraud rates |
| `GET /api/banks` | Per-bank reliability, downtime, timeouts, and latency (all 16 banks) |
| `GET /api/devices` | Device and app-channel breakdown |
| `GET /api/root-causes` | Failure root-cause counts, impacted value, and retry recovery rates |
| `GET /api/transactions?limit=50` | Filtered transaction sample preview (`1–500` rows) |
| `GET /api/data-quality` | Cleaning audit log from `reports/data_quality_log.csv` |

*All filterable endpoints accept optional comma-separated query params: `months`, `regions`, `categories`, `banks`, `bank_types`, `devices`.*

</details>

---

## 📂 Project Structure

<details>
<summary><strong>Click to expand folder tree</strong></summary>

```text
Data_analyst/
├── backend/
│   ├── analytics_service.py         # Parameterized SQLite query & KPI service (stdlib only)
│   ├── api.py                       # FastAPI REST server (/api/* + /docs)
│   ├── requirements.txt             # Backend-only dependencies
│   └── README.md                    # Backend run & Vercel deploy guide
├── frontend/
│   ├── dashboard.py                 # Standalone Streamlit UI (HTTP REST only)
│   ├── requirements.txt             # Frontend-only dependencies
│   └── README.md                    # Frontend run & config guide
├── data/
│   ├── raw/                         # Raw synthetic CSVs with injected issues
│   ├── clean/                       # Cleaned star-schema CSVs (16 banks)
│   └── upi_analytics.db             # SQLite star-schema warehouse
├── docs/
│   ├── 01_Synopsis.md               # One-page project synopsis (P2)
│   ├── 02_SRS.md                    # Software Requirements Specification (P3)
│   ├── 03_Report.md                 # Final academic report (P17)
│   ├── Data_Dictionary.xlsx         # 42-column metadata dictionary (P5)
│   └── ER_Diagram.md                # Mermaid ER diagram + draw.io guide (P7)
├── notebooks/
│   └── Analysis.ipynb               # Annotated 18-cell notebook (P10)
├── reports/
│   ├── charts/                      # 4 publication-ready PNG charts (P9)
│   ├── sql_results/                 # CSV outputs for all 7 SQL queries (P8)
│   ├── data_quality_log.csv         # Complete cleaning audit log (23 rules)
│   ├── kpis.json                    # Verified headline KPIs (P9)
│   └── test_results.csv             # Automated test results (10/10 PASS)
├── sql/
│   ├── schema.sql                   # SQLite star schema DDL + Oracle notes (P7)
│   └── queries.sql                  # 7 SQL queries (JOIN, GROUP BY, CASE, LAG)
├── src/
│   ├── 01_generate_data.py          # Synthetic data generator (seed=42)
│   ├── 02_clean_data.py             # Cleaning pipeline & audit logger
│   ├── 03_load_sql.py               # SQLite loader & query exporter
│   ├── 04_analysis_charts.py        # KPI calculator & 4 PNG charts
│   ├── 05_build_data_dictionary.py  # Excel data dictionary builder
│   └── 06_build_notebook.py         # Jupyter notebook builder
├── tests/
│   └── test_pipeline.py             # 10 integrity & reconciliation checks (P15)
├── requirements.txt
└── README.md
```

</details>

---

## 🧪 Testing & Verification

Run `python tests/test_pipeline.py` to execute all 10 automated checks saved in [`reports/test_results.csv`](reports/test_results.csv):
- **Primary Key & Null Checks** (`T01–T02`) — `0` duplicates, `0` nulls across all 6 tables
- **Range & Logic Checks** (`T03–T04`) — valid amounts, hours, latencies, risk scores, and `status ↔ failure_reason` rules
- **Referential Integrity** (`T05`, `T10`) — `0` orphan rows across all 5 foreign keys & SQLite `PRAGMA foreign_key_check`
- **Python vs. SQL Reconciliation** (`T06–T09`) — exact match on `12,000` txns, `₹2,88,94,081.80` total value, `1,305` issues (`₹30,76,554.93`), and `320` fraud flags

---

## 📝 Documentation Checklist

- [Project Synopsis](docs/01_Synopsis.md) · [SRS](docs/02_SRS.md) · [Data Dictionary (Excel)](docs/Data_Dictionary.xlsx) · [ER Diagram & draw.io Guide](docs/ER_Diagram.md) · [SQL Schema](sql/schema.sql) · [7 SQL Queries](sql/queries.sql) · [Jupyter Notebook](notebooks/Analysis.ipynb) · [Final Report](docs/03_Report.md)

---

## ⚠️ Data Source, Assumptions & Limitations

- **Data Source:** Synthetic 2025 UPI dataset generated deterministically with fixed `seed=42` (`src/01_generate_data.py`) across 16 Indian banks — no real customer or banking data is used.
- **Assumptions:** Transactions with `status` in `('FAILED', 'TIMEOUT', 'PENDING')` count as payment issues; missing `region_id` values (`40` rows, `0.33%`) are imputed with modal region `REG01`; all amounts are in INR (`₹`).
- **Limitations:** Fraud flags are simulated risk indicators rather than confirmed chargebacks; real-time streaming and live ML scoring are outside scope.
- **AI Usage:** AI assistance helped scaffold boilerplate scripts, backend/frontend structure, and documentation. All code, SQL queries, API endpoints, charts, KPIs, and test assertions were run and verified locally.

## 🔮 Future Roadmap
- [ ] Train an explainable ML model (`scikit-learn` / `XGBoost`) to predict `is_fraud_flagged` and compare precision/recall against threshold rules.
- [ ] Add Docker Compose to launch FastAPI + Streamlit with a single command.
- [ ] Connect a live streaming simulator to monitor real-time bank downtime alerts.

## 🔗 Live Demo Links
- **Live Frontend Dashboard (Streamlit Cloud):** [https://upiscamproject-iriskdnwnhpbs5rcxtafxk.streamlit.app](https://upiscamproject-iriskdnwnhpbs5rcxtafxk.streamlit.app)
- **Live Backend API (Vercel):** [https://upi-scam-project-omega.vercel.app](https://upi-scam-project-omega.vercel.app)
- **Interactive Swagger Docs (`/docs`):** [https://upi-scam-project-omega.vercel.app/docs](https://upi-scam-project-omega.vercel.app/docs)
- **Quick Live JSON:** [Health](https://upi-scam-project-omega.vercel.app/api/health) · [KPIs](https://upi-scam-project-omega.vercel.app/api/kpis) · [16 Banks](https://upi-scam-project-omega.vercel.app/api/banks)
