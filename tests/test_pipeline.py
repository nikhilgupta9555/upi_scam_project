"""Automated data-quality & pipeline integrity tests (P15).

Checks:
  - No duplicate primary keys across all cleaned tables
  - No missing required fields across all cleaned tables
  - Valid value ranges and allowed enum values
  - Logical consistency between status and failure_reason
  - Python totals equal SQLite SQL totals (count, total value, issue count, failed value, fraud count)
  - Referential integrity: every fact row matches a valid dimension row for all 5 FKs
  - SQLite PRAGMA foreign_key_check passes with 0 violations

Outputs:
  - Prints PASS/FAIL per test case
  - Saves reports/test_results.csv
"""

from pathlib import Path
import sqlite3
import sys
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
DB_PATH = BASE_DIR / "data" / "upi_analytics.db"
RESULTS_PATH = BASE_DIR / "reports" / "test_results.csv"

VALID_STATUS = {"SUCCESS", "FAILED", "TIMEOUT", "PENDING"}
VALID_TYPES = {"P2M", "P2P", "BillPay", "AutoPay"}
VALID_REASONS = {
    "NONE",
    "BANK_SERVER_DOWN",
    "NETWORK_TIMEOUT",
    "INSUFFICIENT_FUNDS",
    "DAILY_LIMIT_EXCEEDED",
    "INVALID_PIN",
    "TECHNICAL_DECLINE",
}


class TestRunner:
    def __init__(self) -> None:
        self.results: list[dict] = []

    def check(self, test_id: str, test_name: str, passed: bool, details: str) -> None:
        status = "PASS" if passed else "FAIL"
        self.results.append(
            {
                "test_id": test_id,
                "test_name": test_name,
                "status": status,
                "details": details,
            }
        )
        print(f"[{status}] {test_id} - {test_name}: {details}")

    def save(self) -> int:
        RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
        df = pd.DataFrame(self.results)
        df.to_csv(RESULTS_PATH, index=False)
        passed = int((df["status"] == "PASS").sum())
        total = len(df)
        print(f"\nSummary: {passed}/{total} tests PASSED | Saved to {RESULTS_PATH}")
        return 0 if passed == total else 1


def main() -> int:
    runner = TestRunner()

    tables = {
        "dim_date": (pd.read_csv(CLEAN_DIR / "dim_date.csv"), "date_key"),
        "dim_region": (pd.read_csv(CLEAN_DIR / "dim_region.csv"), "region_id"),
        "dim_merchant_category": (pd.read_csv(CLEAN_DIR / "dim_merchant_category.csv"), "category_id"),
        "dim_bank": (pd.read_csv(CLEAN_DIR / "dim_bank.csv"), "bank_id"),
        "dim_device": (pd.read_csv(CLEAN_DIR / "dim_device.csv"), "device_id"),
        "fact_transactions": (pd.read_csv(CLEAN_DIR / "fact_transactions.csv"), "transaction_id"),
    }

    # 1. No duplicate primary keys
    dup_issues = []
    for name, (df, pk) in tables.items():
        dups = int(df.duplicated(subset=[pk]).sum())
        if dups > 0:
            dup_issues.append(f"{name}({dups})")
    runner.check(
        "T01",
        "No duplicate primary keys (all tables)",
        len(dup_issues) == 0,
        "0 duplicates across 6 tables" if not dup_issues else f"Duplicates: {', '.join(dup_issues)}",
    )

    # 2. No missing required fields
    null_issues = []
    for name, (df, _) in tables.items():
        n_null = int(df.isna().sum().sum())
        if n_null > 0:
            null_issues.append(f"{name}({n_null})")
    runner.check(
        "T02",
        "No missing required fields (all tables)",
        len(null_issues) == 0,
        "0 null cells across all cleaned tables" if not null_issues else f"Nulls: {', '.join(null_issues)}",
    )

    fact = tables["fact_transactions"][0]

    # 3. Valid value ranges
    bad_amt = int((fact["amount_inr"] <= 0).sum())
    bad_score = int(((fact["fraud_risk_score"] < 0) | (fact["fraud_risk_score"] > 100)).sum())
    bad_hour = int(((fact["txn_hour"] < 0) | (fact["txn_hour"] > 23)).sum())
    bad_resp = int((fact["response_time_ms"] <= 0).sum())
    bad_flags = int(
        (~fact["is_fraud_flagged"].isin([0, 1]) | ~fact["is_recovered_retry"].isin([0, 1])).sum()
    )
    range_ok = (bad_amt + bad_score + bad_hour + bad_resp + bad_flags) == 0
    runner.check(
        "T03",
        "Valid numeric value ranges",
        range_ok,
        f"amt<=0:{bad_amt}, score_oob:{bad_score}, hour_oob:{bad_hour}, resp<=0:{bad_resp}, bad_flags:{bad_flags}",
    )

    # 4. Valid categorical values & logical consistency
    bad_status = int((~fact["status"].isin(VALID_STATUS)).sum())
    bad_type = int((~fact["txn_type"].isin(VALID_TYPES)).sum())
    bad_reason = int((~fact["failure_reason"].isin(VALID_REASONS)).sum())
    succ_conflict = int(((fact["status"] == "SUCCESS") & (fact["failure_reason"] != "NONE")).sum())
    fail_conflict = int(((fact["status"] != "SUCCESS") & (fact["failure_reason"] == "NONE")).sum())
    enum_ok = (bad_status + bad_type + bad_reason + succ_conflict + fail_conflict) == 0
    runner.check(
        "T04",
        "Valid categories and status/reason consistency",
        enum_ok,
        f"bad_status:{bad_status}, bad_type:{bad_type}, bad_reason:{bad_reason}, succ_conflict:{succ_conflict}, fail_conflict:{fail_conflict}",
    )

    # 5. Referential integrity (Python-side FK checks)
    fk_map = [
        ("date_key", "dim_date"),
        ("region_id", "dim_region"),
        ("category_id", "dim_merchant_category"),
        ("bank_id", "dim_bank"),
        ("device_id", "dim_device"),
    ]
    orphans = []
    for fk_col, dim_name in fk_map:
        dim_df, dim_pk = tables[dim_name]
        missing = int((~fact[fk_col].isin(set(dim_df[dim_pk]))).sum())
        if missing > 0:
            orphans.append(f"{fk_col}->{dim_name}({missing})")
    runner.check(
        "T05",
        "Every fact row matches dimension rows (5 FKs)",
        len(orphans) == 0,
        "0 orphan rows across all 5 foreign keys" if not orphans else f"Orphans: {', '.join(orphans)}",
    )

    # 6. Python vs SQL total reconciliation
    py_count = int(len(fact))
    py_total_amt = round(float(fact["amount_inr"].sum()), 2)
    is_issue = fact["status"].isin(["FAILED", "TIMEOUT", "PENDING"])
    py_issue_cnt = int(is_issue.sum())
    py_failed_amt = round(float(fact.loc[is_issue, "amount_inr"].sum()), 2)
    py_fraud_cnt = int(fact["is_fraud_flagged"].sum())

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        sql_row = conn.execute(
            """
            SELECT
                COUNT(*) AS cnt,
                ROUND(SUM(amount_inr), 2) AS total_amt,
                SUM(CASE WHEN status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END) AS issue_cnt,
                ROUND(SUM(CASE WHEN status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN amount_inr ELSE 0 END), 2) AS failed_amt,
                SUM(is_fraud_flagged) AS fraud_cnt
            FROM fact_transactions
            """
        ).fetchone()
        fk_violations = len(conn.execute("PRAGMA foreign_key_check;").fetchall())
    finally:
        conn.close()

    sql_count, sql_total_amt, sql_issue_cnt, sql_failed_amt, sql_fraud_cnt = sql_row

    runner.check(
        "T06",
        "Python vs SQL transaction count matches",
        py_count == sql_count,
        f"Python={py_count:,} | SQL={sql_count:,}",
    )
    runner.check(
        "T07",
        "Python vs SQL total amount matches",
        abs(py_total_amt - sql_total_amt) < 0.01,
        f"Python=Rs.{py_total_amt:,.2f} | SQL=Rs.{sql_total_amt:,.2f}",
    )
    runner.check(
        "T08",
        "Python vs SQL issue count & failed value match",
        (py_issue_cnt == sql_issue_cnt) and (abs(py_failed_amt - sql_failed_amt) < 0.01),
        f"Issues: Py={py_issue_cnt:,}/SQL={sql_issue_cnt:,} | FailedVal: Py=Rs.{py_failed_amt:,.2f}/SQL=Rs.{sql_failed_amt:,.2f}",
    )
    runner.check(
        "T09",
        "Python vs SQL fraud-flagged count matches",
        py_fraud_cnt == sql_fraud_cnt,
        f"Python={py_fraud_cnt:,} | SQL={sql_fraud_cnt:,}",
    )
    runner.check(
        "T10",
        "SQLite PRAGMA foreign_key_check",
        fk_violations == 0,
        f"{fk_violations} foreign-key violations",
    )

    return runner.save()


if __name__ == "__main__":
    sys.exit(main())
