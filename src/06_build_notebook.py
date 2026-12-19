"""Build notebooks/Analysis.ipynb (P10) directly from the verified KPIs and SQL results.

Every code cell is preceded by a markdown cell explaining WHAT and WHY.
The final section cites exact computed numbers from reports/kpis.json and data_quality_log.csv.
"""

from pathlib import Path
import json
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
NB_PATH = BASE_DIR / "notebooks" / "Analysis.ipynb"
REPORTS_DIR = BASE_DIR / "reports"


def md_cell(text: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in text.splitlines()],
    }


def code_cell(code: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in code.splitlines()],
    }


def main() -> None:
    kpis = json.loads((REPORTS_DIR / "kpis.json").read_text(encoding="utf-8"))
    qlog = pd.read_csv(REPORTS_DIR / "data_quality_log.csv")
    q7 = pd.read_csv(REPORTS_DIR / "sql_results" / "q7_risk_segment_matrix.csv")
    top_seg = q7.iloc[0]

    cells = [
        md_cell(
            "# UPI & Digital Payment Failures & Fraud Risk Analytics\n\n"
            "**Objective:** Explore the cleaned star-schema dataset (`data/clean/`), verify SQL warehouse queries, "
            "visualize the 4 core analytical views (monthly trend, regional reliability, merchant categories, "
            "and failure/bank problem areas), and summarize data-backed recommendations.\n\n"
            "**Data Source:** Synthetic UPI dataset generated with fixed `seed=42` (`src/01_generate_data.py`), "
            "cleaned via `src/02_clean_data.py`, and validated in `data/upi_analytics.db`."
        ),
        md_cell(
            "## 1. Setup & Data Loading\n"
            "**What:** Import core Python libraries (`pandas`, `sqlite3`, `json`, `matplotlib`) and load the cleaned CSV tables.\n"
            "**Why:** Loading from `data/clean/` ensures the notebook uses the exact validated dataset audited in `reports/data_quality_log.csv`."
        ),
        code_cell(
            "from pathlib import Path\n"
            "import json\n"
            "import sqlite3\n"
            "import pandas as pd\n"
            "import matplotlib.pyplot as plt\n\n"
            "BASE_DIR = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
            "CLEAN_DIR = BASE_DIR / 'data' / 'clean'\n"
            "DB_PATH = BASE_DIR / 'data' / 'upi_analytics.db'\n\n"
            "fact = pd.read_csv(CLEAN_DIR / 'fact_transactions.csv')\n"
            "dim_date = pd.read_csv(CLEAN_DIR / 'dim_date.csv')\n"
            "dim_region = pd.read_csv(CLEAN_DIR / 'dim_region.csv')\n"
            "dim_cat = pd.read_csv(CLEAN_DIR / 'dim_merchant_category.csv')\n"
            "dim_bank = pd.read_csv(CLEAN_DIR / 'dim_bank.csv')\n"
            "dim_device = pd.read_csv(CLEAN_DIR / 'dim_device.csv')\n\n"
            "df = (\n"
            "    fact.merge(dim_date, on='date_key', how='left')\n"
            "        .merge(dim_region, on='region_id', how='left')\n"
            "        .merge(dim_cat, on='category_id', how='left')\n"
            "        .merge(dim_bank, on='bank_id', how='left')\n"
            "        .merge(dim_device, on='device_id', how='left')\n"
            ")\n"
            "df['is_issue'] = df['status'].isin(['FAILED', 'TIMEOUT', 'PENDING']).astype(int)\n"
            "print(f'Merged shape: {df.shape}')\n"
            "df.head(3)"
        ),
        md_cell(
            "## 2. Data Quality Audit Summary\n"
            "**What:** Read and inspect `reports/data_quality_log.csv`.\n"
            "**Why:** Confirm every duplicate, missing value, invalid value, and text inconsistency was explicitly fixed and counted without silent row drops."
        ),
        code_cell(
            "qlog = pd.read_csv(BASE_DIR / 'reports' / 'data_quality_log.csv')\n"
            "print(f\"Rules applied: {len(qlog)} | Total fixes: {qlog['rows_affected'].sum():,}\")\n"
            "qlog"
        ),
        md_cell(
            "## 3. Headline KPIs\n"
            "**What:** Compute overall transaction volume, value, success/failure rates, retry recovery rate, and fraud exposure.\n"
            "**Why:** Establishes the executive baseline before drilling into trends, regions, categories, and root causes."
        ),
        code_cell(
            "with open(BASE_DIR / 'reports' / 'kpis.json', encoding='utf-8') as f:\n"
            "    kpis = json.load(f)\n"
            "pd.Series(kpis, name='value').to_frame()"
        ),
        md_cell(
            "## 4. Monthly Trend & Month-over-Month Change (SQL `LAG`)\n"
            "**What:** Query monthly transaction volume, failure rate, and MoM changes directly from the SQLite star schema (`q1_monthly_trend_mom.csv`).\n"
            "**Why:** Detects seasonal surges (such as festive months) and tracks whether payment reliability improves or degrades over time."
        ),
        code_cell(
            "q1 = pd.read_csv(BASE_DIR / 'reports' / 'sql_results' / 'q1_monthly_trend_mom.csv')\n"
            "display(q1)\n\n"
            "fig, ax = plt.subplots(figsize=(10, 4))\n"
            "ax.plot(q1['year_month'], q1['failure_rate_pct'], marker='o', color='#C0392B', label='Failure Rate (%)')\n"
            "ax.plot(q1['year_month'], q1['fraud_rate_pct'], marker='s', linestyle='--', color='#E68A00', label='Fraud Flag Rate (%)')\n"
            "ax.set_title('Monthly Failure & Fraud Flag Rates (2025)')\n"
            "ax.set_ylabel('Rate (%)')\n"
            "ax.tick_params(axis='x', rotation=45)\n"
            "ax.grid(axis='y', linestyle='--', alpha=0.5)\n"
            "ax.legend()\n"
            "plt.tight_layout()\n"
            "plt.show()"
        ),
        md_cell(
            "## 5. Regional Payment Reliability\n"
            "**What:** Review failure rates, failed value at risk, and fraud exposure by city region.\n"
            "**Why:** Identifies where Tier-2/Tier-3 network issues hit reliability versus where high-volume Tier-1 metros drive monetary loss."
        ),
        code_cell(
            "q2 = pd.read_csv(BASE_DIR / 'reports' / 'sql_results' / 'q2_region_performance.csv')\n"
            "display(q2)\n\n"
            "q2_sorted = q2.sort_values('failure_rate_pct')\n"
            "plt.figure(figsize=(9, 4))\n"
            "plt.barh(q2_sorted['region_name'], q2_sorted['failure_rate_pct'], color='#2E75B6')\n"
            "plt.title('Failure / Issue Rate by Region (%)')\n"
            "plt.xlabel('Failure Rate (%)')\n"
            "plt.grid(axis='x', linestyle='--', alpha=0.5)\n"
            "plt.tight_layout()\n"
            "plt.show()"
        ),
        md_cell(
            "## 6. Merchant Category Value vs. Fraud Risk\n"
            "**What:** Compare total transaction value against fraud-flag rate across all 8 merchant categories.\n"
            "**Why:** Separates high-value revenue drivers from high-risk fraud hotspots so fraud rules target the right transactions without hurting low-risk everyday spending."
        ),
        code_cell(
            "q3 = pd.read_csv(BASE_DIR / 'reports' / 'sql_results' / 'q3_category_value_fraud.csv')\n"
            "q3"
        ),
        md_cell(
            "## 7. Problem Area Deep Dive: Root Causes, Banks & Risk Segments\n"
            "**What:** Inspect failure root causes (`q4`), bank reliability (`q5`), device/channel reliability (`q6`), and the highest-risk payment segments (`q7`).\n"
            "**Why:** Translates headline failure percentages into specific technical, partner-bank, and time-of-day interventions."
        ),
        code_cell(
            "q4 = pd.read_csv(BASE_DIR / 'reports' / 'sql_results' / 'q4_failure_root_causes.csv')\n"
            "q5 = pd.read_csv(BASE_DIR / 'reports' / 'sql_results' / 'q5_bank_reliability.csv')\n"
            "q6 = pd.read_csv(BASE_DIR / 'reports' / 'sql_results' / 'q6_device_channel_analysis.csv')\n"
            "q7 = pd.read_csv(BASE_DIR / 'reports' / 'sql_results' / 'q7_risk_segment_matrix.csv')\n"
            "print('--- Failure Root Causes ---')\n"
            "display(q4)\n"
            "print('--- Bank Reliability ---')\n"
            "display(q5)\n"
            "print('--- Device & Channel ---')\n"
            "display(q6)\n"
            "print('--- Top Combined-Risk Segments ---')\n"
            "display(q7.head(5))"
        ),
        md_cell(
            "## 8. Key SQL Reconciliation Check\n"
            "**What:** Cross-check total transaction count and INR value between pandas and SQLite.\n"
            "**Why:** Guarantees the Python analytical layer and SQL warehouse agree to the paisa."
        ),
        code_cell(
            "conn = sqlite3.connect(DB_PATH)\n"
            "sql_cnt, sql_val = conn.execute('SELECT COUNT(*), ROUND(SUM(amount_inr), 2) FROM fact_transactions').fetchone()\n"
            "conn.close()\n"
            "py_cnt, py_val = len(fact), round(fact['amount_inr'].sum(), 2)\n"
            "print(f'Python: {py_cnt:,} txns | Rs. {py_val:,.2f}')\n"
            "print(f'SQLite: {sql_cnt:,} txns | Rs. {sql_val:,.2f}')\n"
            "assert py_cnt == sql_cnt and abs(py_val - sql_val) < 0.01, 'Mismatch detected!'\n"
            "print('Reconciliation Status: PASS')"
        ),
        md_cell(
            "## 9. Insights & Actionable Recommendations\n\n"
            f"- **Overall Reliability & Exposure:** Across **{kpis['total_transactions']:,}** cleaned transactions worth "
            f"**Rs. {kpis['total_value_inr']:,.2f}**, **{kpis['issue_transactions']:,}** transactions "
            f"(**{kpis['failure_rate_pct']:.2f}%**) experienced issues (FAILED/TIMEOUT/PENDING), putting "
            f"**Rs. {kpis['failed_value_inr']:,.2f}** at risk. Only **{kpis['retry_recovery_rate_pct']:.2f}%** "
            f"({kpis['retry_recovery_count']:,} txns) recovered on retry.\n"
            f"- **Peak Surge Bottleneck:** Monthly volume peaked in **{kpis['peak_volume_month']}** with "
            f"**{kpis['peak_volume_txns']:,}** transactions, while the worst failure rate occurred in "
            f"**{kpis['worst_failure_month']}** (**{kpis['worst_failure_rate_pct']:.2f}%**).\n"
            f"- **Regional Gap:** **{kpis['highest_failure_region']}** recorded the highest failure rate "
            f"(**{kpis['highest_failure_region_pct']:.2f}%**) — more than double **{kpis['lowest_failure_region']}** "
            f"(**{kpis['lowest_failure_region_pct']:.2f}%**).\n"
            f"- **Primary Root Cause & Bank Gap:** **{kpis['top_failure_reason']}** caused "
            f"**{kpis['top_failure_reason_count']:,}** issues (**{kpis['top_failure_reason_share_pct']:.2f}%** of all failures). "
            f"**{kpis['highest_failure_bank']}** had the highest failure rate (**{kpis['highest_failure_bank_pct']:.2f}%**) "
            f"versus **{kpis['lowest_failure_bank']}** (**{kpis['lowest_failure_bank_pct']:.2f}%**).\n"
            f"- **Fraud Concentration:** **{kpis['fraud_flagged_count']:,}** transactions (**{kpis['fraud_rate_pct']:.2f}%**) "
            f"were fraud-flagged, representing **Rs. {kpis['fraud_exposure_inr']:,.2f}** in exposure. "
            f"**{kpis['highest_fraud_category']}** posted the highest fraud-flag rate (**{kpis['highest_fraud_category_pct']:.2f}%**), "
            f"while **{kpis['top_value_category']}** generated the largest value (**Rs. {kpis['top_value_category_inr']:,.2f}**).\n"
            f"- **Highest-Risk Segment (`q7`):** `{top_seg['amount_tier']}` × `{top_seg['time_slot']}` × `{top_seg['bank_type']}` "
            f"recorded a combined risk rate of **{top_seg['combined_risk_pct']:.2f}%** across **{int(top_seg['total_txns']):,}** transactions.\n"
            f"- **Data Cleaning Impact:** **{len(qlog)}** cleaning rules resolved **{int(qlog['rows_affected'].sum()):,}** cell/row issues "
            "with zero silent drops.\n\n"
            "### Recommendations\n"
            "1. **Smart Timeout Retry & Routing:** Implement exponential-backoff retry prompts and dynamic PSP switchover for `NETWORK_TIMEOUT` spikes, especially in Tier-2/Tier-3 regions.\n"
            "2. **Festive-Season Capacity Scaling:** Pre-scale server pools and circuit-breakers ahead of Aug/Oct peak volumes, targeting public-sector bank connectors first.\n"
            "3. **Risk-Based Step-Up Authentication:** Apply additional velocity checks and OTP/biometric verification on high-value transactions (`>= Rs. 20,000`) and `Gaming & Digital Goods` / `Electronics` checkouts.\n"
            "4. **Migrate Web Collect Flows to Native Intent:** Reduce timeout rates from browser-based collect requests by prioritizing mobile native UPI intent flows."
        ),
    ]

    notebook = {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.14",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }

    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    NB_PATH.write_text(json.dumps(notebook, indent=2), encoding="utf-8")
    print(f"Saved Jupyter notebook: {NB_PATH} ({len(cells)} cells)")


if __name__ == "__main__":
    main()
