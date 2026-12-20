"""Backend data-access and analytics service backed by SQLite (data/upi_analytics.db).

Uses only the Python standard library (sqlite3 + csv) so the FastAPI backend stays
lightweight for serverless deployments such as Vercel.

Consumed by:
  - backend/api.py        (FastAPI REST server)
  - frontend/dashboard.py (Streamlit UI in direct mode)
"""

import csv
from pathlib import Path
import sqlite3
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "upi_analytics.db"
QUALITY_LOG_PATH = BASE_DIR / "reports" / "data_quality_log.csv"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _query_records(sql: str, params: Optional[list] = None) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(sql, params or []).fetchall()
    return [dict(row) for row in rows]


def _build_where_clause(
    months: Optional[list[str]] = None,
    regions: Optional[list[str]] = None,
    categories: Optional[list[str]] = None,
    banks: Optional[list[str]] = None,
    bank_types: Optional[list[str]] = None,
    devices: Optional[list[str]] = None,
) -> tuple[str, list[str]]:
    """Build a parameterized WHERE clause for star-schema JOIN queries."""
    clauses: list[str] = []
    params: list[str] = []

    filters = [
        ("d.year_month", months),
        ("r.region_name", regions),
        ("c.category_name", categories),
        ("b.bank_name", banks),
        ("b.bank_type", bank_types),
        ("dv.device_type", devices),
    ]
    for column, values in filters:
        if values:
            placeholders = ", ".join(["?"] * len(values))
            clauses.append(f"{column} IN ({placeholders})")
            params.extend(values)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return where_sql, params


BASE_JOIN_SQL = """
FROM fact_transactions f
JOIN dim_date d ON f.date_key = d.date_key
JOIN dim_region r ON f.region_id = r.region_id
JOIN dim_merchant_category c ON f.category_id = c.category_id
JOIN dim_bank b ON f.bank_id = b.bank_id
JOIN dim_device dv ON f.device_id = dv.device_id
"""


def get_filter_options() -> dict[str, list[str]]:
    """Return sorted filter values from all dimension tables."""
    with _connect() as conn:
        months = [r[0] for r in conn.execute("SELECT DISTINCT year_month FROM dim_date ORDER BY year_month")]
        regions = [r[0] for r in conn.execute("SELECT DISTINCT region_name FROM dim_region ORDER BY region_name")]
        categories = [r[0] for r in conn.execute("SELECT DISTINCT category_name FROM dim_merchant_category ORDER BY category_name")]
        bank_types = [r[0] for r in conn.execute("SELECT DISTINCT bank_type FROM dim_bank ORDER BY bank_type")]
        banks = [r[0] for r in conn.execute("SELECT DISTINCT bank_name FROM dim_bank ORDER BY bank_name")]
        devices = [r[0] for r in conn.execute("SELECT DISTINCT device_type FROM dim_device ORDER BY device_type")]
    return {
        "months": months,
        "regions": regions,
        "categories": categories,
        "bank_types": bank_types,
        "banks": banks,
        "devices": devices,
    }


def get_kpis(
    months: Optional[list[str]] = None,
    regions: Optional[list[str]] = None,
    categories: Optional[list[str]] = None,
    banks: Optional[list[str]] = None,
    bank_types: Optional[list[str]] = None,
    devices: Optional[list[str]] = None,
) -> dict:
    """Compute headline KPIs directly in SQLite."""
    where_sql, params = _build_where_clause(months, regions, categories, banks, bank_types, devices)
    sql = f"""
        SELECT
            COUNT(f.transaction_id) AS total_transactions,
            COALESCE(ROUND(SUM(f.amount_inr), 2), 0.0) AS total_value_inr,
            COALESCE(SUM(CASE WHEN f.status = 'SUCCESS' THEN 1 ELSE 0 END), 0) AS success_transactions,
            COALESCE(SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END), 0) AS issue_transactions,
            COALESCE(ROUND(SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN f.amount_inr ELSE 0 END), 2), 0.0) AS failed_value_inr,
            COALESCE(SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') AND f.is_recovered_retry = 1 THEN 1 ELSE 0 END), 0) AS retry_recovery_count,
            COALESCE(SUM(f.is_fraud_flagged), 0) AS fraud_flagged_count,
            COALESCE(ROUND(SUM(CASE WHEN f.is_fraud_flagged = 1 THEN f.amount_inr ELSE 0 END), 2), 0.0) AS fraud_exposure_inr,
            COALESCE(ROUND(AVG(f.response_time_ms), 1), 0.0) AS avg_response_time_ms
        {BASE_JOIN_SQL}
        {where_sql}
    """
    with _connect() as conn:
        row = conn.execute(sql, params).fetchone()

    total_txns = row["total_transactions"]
    total_val = row["total_value_inr"]
    succ_txns = row["success_transactions"]
    issue_txns = row["issue_transactions"]
    failed_val = row["failed_value_inr"]
    rec_cnt = row["retry_recovery_count"]
    fraud_cnt = row["fraud_flagged_count"]
    fraud_val = row["fraud_exposure_inr"]
    avg_ms = row["avg_response_time_ms"]

    fail_rate = round(100.0 * issue_txns / total_txns, 2) if total_txns else 0.0
    fraud_rate = round(100.0 * fraud_cnt / total_txns, 2) if total_txns else 0.0
    succ_rate = round(100.0 * succ_txns / total_txns, 2) if total_txns else 0.0
    rec_rate = round(100.0 * rec_cnt / issue_txns, 2) if issue_txns else 0.0

    return {
        "total_transactions": int(total_txns),
        "total_value_inr": float(total_val),
        "success_transactions": int(succ_txns),
        "success_rate_pct": succ_rate,
        "issue_transactions": int(issue_txns),
        "failure_rate_pct": fail_rate,
        "failed_value_inr": float(failed_val),
        "retry_recovery_count": int(rec_cnt),
        "retry_recovery_rate_pct": rec_rate,
        "fraud_flagged_count": int(fraud_cnt),
        "fraud_rate_pct": fraud_rate,
        "fraud_exposure_inr": float(fraud_val),
        "avg_response_time_ms": float(avg_ms),
    }


def get_monthly_trend(
    months: Optional[list[str]] = None,
    regions: Optional[list[str]] = None,
    categories: Optional[list[str]] = None,
    banks: Optional[list[str]] = None,
    bank_types: Optional[list[str]] = None,
    devices: Optional[list[str]] = None,
) -> list[dict]:
    where_sql, params = _build_where_clause(months, regions, categories, banks, bank_types, devices)
    sql = f"""
        SELECT
            d.year_month,
            COUNT(f.transaction_id) AS total_txns,
            ROUND(SUM(f.amount_inr), 2) AS total_value_inr,
            SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END) AS issue_txns,
            ROUND(100.0 * SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END) / COUNT(f.transaction_id), 2) AS failure_rate_pct,
            ROUND(100.0 * SUM(f.is_fraud_flagged) / COUNT(f.transaction_id), 2) AS fraud_rate_pct
        {BASE_JOIN_SQL}
        {where_sql}
        GROUP BY d.year_month
        ORDER BY d.year_month
    """
    return _query_records(sql, params)


def get_region_summary(
    months: Optional[list[str]] = None,
    regions: Optional[list[str]] = None,
    categories: Optional[list[str]] = None,
    banks: Optional[list[str]] = None,
    bank_types: Optional[list[str]] = None,
    devices: Optional[list[str]] = None,
) -> list[dict]:
    where_sql, params = _build_where_clause(months, regions, categories, banks, bank_types, devices)
    sql = f"""
        SELECT
            r.region_name,
            r.zone,
            r.tier,
            COUNT(f.transaction_id) AS total_txns,
            SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END) AS issue_txns,
            ROUND(100.0 * SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END) / COUNT(f.transaction_id), 2) AS failure_rate_pct,
            ROUND(SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN f.amount_inr ELSE 0 END), 2) AS failed_value_inr,
            ROUND(100.0 * SUM(f.is_fraud_flagged) / COUNT(f.transaction_id), 2) AS fraud_rate_pct
        {BASE_JOIN_SQL}
        {where_sql}
        GROUP BY r.region_name, r.zone, r.tier
        ORDER BY failure_rate_pct DESC
    """
    return _query_records(sql, params)


def get_category_summary(
    months: Optional[list[str]] = None,
    regions: Optional[list[str]] = None,
    categories: Optional[list[str]] = None,
    banks: Optional[list[str]] = None,
    bank_types: Optional[list[str]] = None,
    devices: Optional[list[str]] = None,
) -> list[dict]:
    where_sql, params = _build_where_clause(months, regions, categories, banks, bank_types, devices)
    sql = f"""
        SELECT
            c.category_name,
            c.risk_tier,
            COUNT(f.transaction_id) AS total_txns,
            ROUND(SUM(f.amount_inr), 2) AS total_value_inr,
            ROUND(AVG(f.amount_inr), 2) AS avg_ticket_inr,
            SUM(f.is_fraud_flagged) AS fraud_flagged_txns,
            ROUND(100.0 * SUM(f.is_fraud_flagged) / COUNT(f.transaction_id), 2) AS fraud_rate_pct,
            ROUND(SUM(CASE WHEN f.is_fraud_flagged = 1 THEN f.amount_inr ELSE 0 END), 2) AS fraud_exposure_inr
        {BASE_JOIN_SQL}
        {where_sql}
        GROUP BY c.category_name, c.risk_tier
        ORDER BY fraud_rate_pct DESC, total_value_inr DESC
    """
    return _query_records(sql, params)


def get_bank_summary(
    months: Optional[list[str]] = None,
    regions: Optional[list[str]] = None,
    categories: Optional[list[str]] = None,
    banks: Optional[list[str]] = None,
    bank_types: Optional[list[str]] = None,
    devices: Optional[list[str]] = None,
) -> list[dict]:
    where_sql, params = _build_where_clause(months, regions, categories, banks, bank_types, devices)
    sql = f"""
        SELECT
            b.bank_id,
            b.bank_name,
            b.bank_type,
            b.upi_handle,
            COUNT(f.transaction_id) AS total_txns,
            SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END) AS issue_txns,
            ROUND(100.0 * SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END) / COUNT(f.transaction_id), 2) AS failure_rate_pct,
            SUM(CASE WHEN f.failure_reason = 'BANK_SERVER_DOWN' THEN 1 ELSE 0 END) AS server_down_txns,
            SUM(CASE WHEN f.failure_reason = 'NETWORK_TIMEOUT' THEN 1 ELSE 0 END) AS timeout_txns,
            SUM(f.is_fraud_flagged) AS fraud_flagged_txns,
            ROUND(100.0 * SUM(f.is_fraud_flagged) / COUNT(f.transaction_id), 2) AS fraud_rate_pct,
            ROUND(AVG(f.response_time_ms), 0) AS avg_response_time_ms
        {BASE_JOIN_SQL}
        {where_sql}
        GROUP BY b.bank_id, b.bank_name, b.bank_type, b.upi_handle
        ORDER BY failure_rate_pct DESC
    """
    return _query_records(sql, params)


def get_device_summary(
    months: Optional[list[str]] = None,
    regions: Optional[list[str]] = None,
    categories: Optional[list[str]] = None,
    banks: Optional[list[str]] = None,
    bank_types: Optional[list[str]] = None,
    devices: Optional[list[str]] = None,
) -> list[dict]:
    where_sql, params = _build_where_clause(months, regions, categories, banks, bank_types, devices)
    sql = f"""
        SELECT
            dv.device_type,
            dv.os_family,
            dv.app_channel,
            COUNT(f.transaction_id) AS total_txns,
            ROUND(100.0 * SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END) / COUNT(f.transaction_id), 2) AS failure_rate_pct,
            ROUND(100.0 * SUM(CASE WHEN f.status = 'TIMEOUT' THEN 1 ELSE 0 END) / COUNT(f.transaction_id), 2) AS timeout_rate_pct,
            ROUND(100.0 * SUM(f.is_fraud_flagged) / COUNT(f.transaction_id), 2) AS fraud_rate_pct,
            ROUND(AVG(f.response_time_ms), 0) AS avg_response_time_ms
        {BASE_JOIN_SQL}
        {where_sql}
        GROUP BY dv.device_type, dv.os_family, dv.app_channel
        ORDER BY failure_rate_pct DESC
    """
    return _query_records(sql, params)


def get_root_causes(
    months: Optional[list[str]] = None,
    regions: Optional[list[str]] = None,
    categories: Optional[list[str]] = None,
    banks: Optional[list[str]] = None,
    bank_types: Optional[list[str]] = None,
    devices: Optional[list[str]] = None,
) -> list[dict]:
    where_sql, params = _build_where_clause(months, regions, categories, banks, bank_types, devices)
    issue_clause = "f.status IN ('FAILED', 'TIMEOUT', 'PENDING')"
    combined_where = f"{where_sql} AND {issue_clause}" if where_sql else f"WHERE {issue_clause}"
    sql = f"""
        SELECT
            f.failure_reason,
            COUNT(f.transaction_id) AS issue_txns,
            ROUND(SUM(f.amount_inr), 2) AS impacted_value_inr,
            ROUND(AVG(f.response_time_ms), 0) AS avg_response_time_ms,
            ROUND(100.0 * SUM(f.is_recovered_retry) / COUNT(f.transaction_id), 2) AS retry_recovery_pct
        {BASE_JOIN_SQL}
        {combined_where}
        GROUP BY f.failure_reason
        ORDER BY issue_txns DESC
    """
    return _query_records(sql, params)


def get_sample_transactions(
    months: Optional[list[str]] = None,
    regions: Optional[list[str]] = None,
    categories: Optional[list[str]] = None,
    banks: Optional[list[str]] = None,
    bank_types: Optional[list[str]] = None,
    devices: Optional[list[str]] = None,
    limit: int = 50,
) -> list[dict]:
    where_sql, params = _build_where_clause(months, regions, categories, banks, bank_types, devices)
    safe_limit = max(1, min(int(limit), 500))
    sql = f"""
        SELECT
            f.transaction_id,
            d.full_date,
            f.txn_hour,
            r.region_name,
            c.category_name,
            b.bank_name,
            b.bank_type,
            dv.device_type,
            f.txn_type,
            f.amount_inr,
            f.status,
            f.failure_reason,
            f.response_time_ms,
            f.fraud_risk_score,
            f.is_fraud_flagged
        {BASE_JOIN_SQL}
        {where_sql}
        ORDER BY d.full_date DESC, f.transaction_id ASC
        LIMIT ?
    """
    return _query_records(sql, [*params, safe_limit])


def get_data_quality_summary() -> list[dict]:
    if not QUALITY_LOG_PATH.exists():
        return []
    with QUALITY_LOG_PATH.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        if "rows_affected" in row:
            try:
                row["rows_affected"] = int(row["rows_affected"])
            except ValueError:
                pass
    return rows
