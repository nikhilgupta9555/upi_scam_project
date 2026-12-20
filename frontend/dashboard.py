"""Streamlit Frontend Dashboard: UPI Payment Failures & Fraud Risk Analytics.

Separated from backend data access:
  - Direct Backend Mode (default): calls backend/analytics_service.py (zero extra setup)
  - REST API Mode (optional):      calls FastAPI server at backend/api.py via HTTP

Run frontend only (Direct Backend Mode):
    streamlit run frontend/dashboard.py

Or run both separated:
    Terminal 1: uvicorn backend.api:app --reload --port 8000
    Terminal 2: streamlit run frontend/dashboard.py
"""

from pathlib import Path
import sys
from typing import Optional
import pandas as pd
import requests
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend import analytics_service as svc

st.set_page_config(
    page_title="UPI Failures & Fraud Risk Analytics",
    page_icon="💳",
    layout="wide",
)


def _format_inr(amount: float) -> str:
    if amount >= 1e7:
        return f"₹{amount / 1e7:.2f} Cr"
    if amount >= 1e5:
        return f"₹{amount / 1e5:.2f} L"
    return f"₹{amount:,.0f}"


def _build_params(
    months: list[str],
    regions: list[str],
    categories: list[str],
    banks: list[str],
    bank_types: list[str],
    devices: list[str],
) -> dict[str, str]:
    params: dict[str, str] = {}
    for key, vals in [
        ("months", months),
        ("regions", regions),
        ("categories", categories),
        ("banks", banks),
        ("bank_types", bank_types),
        ("devices", devices),
    ]:
        if vals:
            params[key] = ",".join(vals)
    return params


def _fetch_json(api_url: str, endpoint: str, params: Optional[dict] = None):
    resp = requests.get(f"{api_url.rstrip('/')}{endpoint}", params=params or {}, timeout=10)
    resp.raise_for_status()
    return resp.json()


def load_filter_options(use_api: bool, api_url: str) -> dict[str, list[str]]:
    if use_api:
        return _fetch_json(api_url, "/api/filters")
    return svc.get_filter_options()


def main() -> None:
    st.title("UPI & Digital Payment Failures & Fraud Risk Analytics")
    st.caption(
        "Separated Frontend (Streamlit) + Backend (SQLite Analytics Service / FastAPI REST API) | 16 Indian UPI Banks"
    )

    # Sidebar — Backend connection selector
    st.sidebar.header("Backend Connection")
    mode = st.sidebar.radio(
        "Data Mode",
        ["Direct Service (backend/analytics_service.py)", "FastAPI REST API (backend/api.py)"],
        index=0,
    )
    use_api = mode.startswith("FastAPI")
    api_url = "https://upi-scam-project-omega.vercel.app"
    if use_api:
        api_url = st.sidebar.text_input("FastAPI Base URL", value=api_url)
        try:
            health = _fetch_json(api_url, "/api/health")
            st.sidebar.success(f"Connected ({health.get('bank_count', 0)} banks)")
        except Exception as exc:
            st.error(
                f"Could not connect to FastAPI backend at `{api_url}`. "
                f"Start it with `uvicorn backend.api:app --reload --port 8000` or switch to Direct Service mode.\n\nDetails: {exc}"
            )
            return

    options = load_filter_options(use_api, api_url)

    # Sidebar — Analytical Filters
    st.sidebar.header("Filters")
    sel_months = st.sidebar.multiselect("Month (2025)", options["months"], default=options["months"])
    sel_regions = st.sidebar.multiselect("Region", options["regions"], default=options["regions"])
    sel_categories = st.sidebar.multiselect("Merchant Category", options["categories"], default=options["categories"])
    sel_bank_types = st.sidebar.multiselect("Bank Type", options["bank_types"], default=options["bank_types"])

    # Narrow selectable bank list based on bank_type when in Direct mode; show all 16 banks
    all_banks = options["banks"]
    sel_banks = st.sidebar.multiselect(
        f"Bank ({len(all_banks)} options)",
        all_banks,
        default=all_banks,
        help="Search and compare across all 16 Public, Private, Payments, and Small Finance banks.",
    )
    sel_devices = st.sidebar.multiselect("Device Type", options["devices"], default=options["devices"])

    params = _build_params(sel_months, sel_regions, sel_categories, sel_banks, sel_bank_types, sel_devices)
    kw = dict(
        months=sel_months or None,
        regions=sel_regions or None,
        categories=sel_categories or None,
        banks=sel_banks or None,
        bank_types=sel_bank_types or None,
        devices=sel_devices or None,
    )

    if use_api:
        kpis = _fetch_json(api_url, "/api/kpis", params)
        monthly = pd.DataFrame(_fetch_json(api_url, "/api/monthly-trend", params))
        reg_df = pd.DataFrame(_fetch_json(api_url, "/api/regions", params))
        cat_df = pd.DataFrame(_fetch_json(api_url, "/api/categories", params))
        bank_df = pd.DataFrame(_fetch_json(api_url, "/api/banks", params))
        dev_df = pd.DataFrame(_fetch_json(api_url, "/api/devices", params))
        reason_df = pd.DataFrame(_fetch_json(api_url, "/api/root-causes", params))
        sample_df = pd.DataFrame(_fetch_json(api_url, "/api/transactions", {**params, "limit": 50}))
        qlog_df = pd.DataFrame(_fetch_json(api_url, "/api/data-quality"))
    else:
        kpis = svc.get_kpis(**kw)
        monthly = pd.DataFrame(svc.get_monthly_trend(**kw))
        reg_df = pd.DataFrame(svc.get_region_summary(**kw))
        cat_df = pd.DataFrame(svc.get_category_summary(**kw))
        bank_df = pd.DataFrame(svc.get_bank_summary(**kw))
        dev_df = pd.DataFrame(svc.get_device_summary(**kw))
        reason_df = pd.DataFrame(svc.get_root_causes(**kw))
        sample_df = pd.DataFrame(svc.get_sample_transactions(**kw, limit=50))
        qlog_df = pd.DataFrame(svc.get_data_quality_summary())

    if kpis["total_transactions"] == 0:
        st.warning("No transactions match the selected filters. Please widen your filter selection.")
        return

    # 4 KPI Tiles
    k1, k2, k3, k4 = st.columns(4)
    k1.metric(
        "Total Transactions",
        f"{kpis['total_transactions']:,}",
        f"Volume: {_format_inr(kpis['total_value_inr'])}",
    )
    k2.metric(
        "Failure / Issue Rate",
        f"{kpis['failure_rate_pct']:.2f}%",
        f"{kpis['issue_transactions']:,} issue txns",
        delta_color="inverse",
    )
    k3.metric(
        "Failed Value (At Risk)",
        _format_inr(kpis["failed_value_inr"]),
        f"Avg latency: {kpis['avg_response_time_ms']:.0f} ms",
    )
    k4.metric(
        "Fraud Flag Rate",
        f"{kpis['fraud_rate_pct']:.2f}%",
        f"{kpis['fraud_flagged_count']:,} flags ({_format_inr(kpis['fraud_exposure_inr'])})",
        delta_color="inverse",
    )

    st.divider()

    # Main 3 interactive charts
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("1. Monthly Failure & Fraud Rate Trend (%)")
        if not monthly.empty:
            chart_m = monthly.rename(
                columns={"failure_rate_pct": "Failure Rate (%)", "fraud_rate_pct": "Fraud Rate (%)"}
            ).set_index("year_month")
            st.line_chart(chart_m[["Failure Rate (%)", "Fraud Rate (%)"]], color=["#C0392B", "#E68A00"])

    with c2:
        st.subheader("2. Failure / Issue Rate by Region (%)")
        if not reg_df.empty:
            chart_r = reg_df.rename(columns={"failure_rate_pct": "Failure Rate (%)"}).set_index("region_name")
            st.bar_chart(chart_r[["Failure Rate (%)"]], color=["#2E75B6"])

    st.subheader("3. Failure Root Causes & Bank Reliability")
    t_banks, t_causes, t_cats, t_devices, t_txns, t_dq = st.tabs(
        [
            f"All Banks ({len(bank_df)})",
            "Root Causes",
            "Merchant Categories",
            "Devices & Channels",
            "Transaction Sample",
            "Data Quality Log",
        ]
    )

    with t_banks:
        if not bank_df.empty:
            b_chart = bank_df.rename(columns={"failure_rate_pct": "Failure Rate (%)"}).set_index("bank_name")
            st.bar_chart(b_chart[["Failure Rate (%)"]], color=["#1F8A70"])
            st.dataframe(
                bank_df[
                    [
                        "bank_id", "bank_name", "bank_type", "upi_handle", "total_txns",
                        "issue_txns", "failure_rate_pct", "server_down_txns", "timeout_txns",
                        "fraud_rate_pct", "avg_response_time_ms",
                    ]
                ],
                width="stretch",
                hide_index=True,
            )

    with t_causes:
        if not reason_df.empty:
            rc_chart = reason_df.rename(columns={"issue_txns": "Issue Count"}).set_index("failure_reason")
            st.bar_chart(rc_chart[["Issue Count"]], color=["#1B365D"])
            st.dataframe(reason_df, width="stretch", hide_index=True)
        else:
            st.info("No failure records in current selection.")

    with t_cats:
        if not cat_df.empty:
            c_left, c_right = st.columns(2)
            with c_left:
                st.bar_chart(cat_df.set_index("category_name")[["total_value_inr"]], color=["#2E75B6"])
            with c_right:
                st.bar_chart(cat_df.set_index("category_name")[["fraud_rate_pct"]], color=["#C0392B"])
            st.dataframe(cat_df, width="stretch", hide_index=True)

    with t_devices:
        if not dev_df.empty:
            st.dataframe(dev_df, width="stretch", hide_index=True)

    with t_txns:
        if not sample_df.empty:
            st.dataframe(sample_df, width="stretch", hide_index=True)

    with t_dq:
        st.dataframe(qlog_df, width="stretch", hide_index=True)

    st.caption(
        "Data Source: Synthetic UPI & Digital Payment dataset (12,000 cleaned transactions, 16 Indian banks, 2025) "
        "generated with fixed seed=42 via src/01_generate_data.py and served from data/upi_analytics.db."
    )


if __name__ == "__main__":
    main()
