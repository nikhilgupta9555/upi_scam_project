"""Streamlit Frontend Dashboard: UPI Payment Failures & Fraud Risk Analytics.

Strictly decoupled from the backend:
  - Contains ZERO Python imports from `backend/`.
  - Communicates ONLY over HTTP with the FastAPI REST API (`backend/api.py`).

Run locally:
    pip install -r frontend/requirements.txt
    streamlit run frontend/dashboard.py

Optional env var:
    BACKEND_API_URL=http://127.0.0.1:8000
"""

import os
from typing import Optional
import pandas as pd
import requests
import streamlit as st

DEFAULT_DEPLOYED_API = "https://upi-scam-project-omega.vercel.app"
DEFAULT_LOCAL_API = "http://127.0.0.1:8000"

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


@st.cache_data(ttl=60, show_spinner=False)
def _fetch_json(api_url: str, endpoint: str, params_items: tuple[tuple[str, str], ...] = ()):
    url = f"{api_url.rstrip('/')}{endpoint}"
    resp = requests.get(url, params=dict(params_items), timeout=15)
    resp.raise_for_status()
    return resp.json()


def fetch_endpoint(api_url: str, endpoint: str, params: Optional[dict[str, str]] = None):
    items = tuple(sorted((params or {}).items()))
    return _fetch_json(api_url, endpoint, items)


def main() -> None:
    st.title("UPI & Digital Payment Failures & Fraud Risk Analytics")
    st.caption(
        "Decoupled Frontend (Streamlit) → HTTP REST API → Backend (FastAPI + SQLite) | 16 Indian UPI Banks"
    )

    # Sidebar — REST API endpoint selector (no direct Python import from backend/)
    st.sidebar.header("Backend REST API")
    env_url = os.getenv("BACKEND_API_URL", "").strip()
    target = st.sidebar.radio(
        "API Target",
        ["Live API (Vercel)", "Local API (127.0.0.1:8000)", "Custom URL"],
        index=2 if env_url and env_url not in (DEFAULT_DEPLOYED_API, DEFAULT_LOCAL_API) else (
            1 if env_url == DEFAULT_LOCAL_API else 0
        ),
    )

    if target == "Live API (Vercel)":
        api_url = DEFAULT_DEPLOYED_API
    elif target == "Local API (127.0.0.1:8000)":
        api_url = DEFAULT_LOCAL_API
    else:
        api_url = st.sidebar.text_input(
            "Custom FastAPI Base URL",
            value=env_url or DEFAULT_DEPLOYED_API,
        ).strip()

    try:
        health = fetch_endpoint(api_url, "/api/health")
        st.sidebar.success(f"API Connected ({health.get('bank_count', 0)} banks)")
        options = fetch_endpoint(api_url, "/api/filters")
    except Exception as exc:
        st.error(
            f"Could not connect to FastAPI backend at `{api_url}`.\n\n"
            f"- For local backend: run `uvicorn backend.api:app --reload --port 8000`\n"
            f"- Or select **Live API (Vercel)** in the sidebar.\n\n"
            f"Details: {exc}"
        )
        return

    # Sidebar — Analytical Filters
    st.sidebar.header("Filters")
    sel_months = st.sidebar.multiselect("Month (2025)", options["months"], default=options["months"])
    sel_regions = st.sidebar.multiselect("Region", options["regions"], default=options["regions"])
    sel_categories = st.sidebar.multiselect("Merchant Category", options["categories"], default=options["categories"])
    sel_bank_types = st.sidebar.multiselect("Bank Type", options["bank_types"], default=options["bank_types"])

    all_banks = options["banks"]
    sel_banks = st.sidebar.multiselect(
        f"Bank ({len(all_banks)} options)",
        all_banks,
        default=all_banks,
        help="Search and compare across all 16 Public, Private, Payments, and Small Finance banks.",
    )
    sel_devices = st.sidebar.multiselect("Device Type", options["devices"], default=options["devices"])

    params = _build_params(sel_months, sel_regions, sel_categories, sel_banks, sel_bank_types, sel_devices)

    try:
        kpis = fetch_endpoint(api_url, "/api/kpis", params)
        monthly = pd.DataFrame(fetch_endpoint(api_url, "/api/monthly-trend", params))
        reg_df = pd.DataFrame(fetch_endpoint(api_url, "/api/regions", params))
        cat_df = pd.DataFrame(fetch_endpoint(api_url, "/api/categories", params))
        bank_df = pd.DataFrame(fetch_endpoint(api_url, "/api/banks", params))
        dev_df = pd.DataFrame(fetch_endpoint(api_url, "/api/devices", params))
        reason_df = pd.DataFrame(fetch_endpoint(api_url, "/api/root-causes", params))
        sample_df = pd.DataFrame(fetch_endpoint(api_url, "/api/transactions", {**params, "limit": "50"}))
        qlog_df = pd.DataFrame(fetch_endpoint(api_url, "/api/data-quality"))
    except Exception as exc:
        st.error(f"Error fetching analytics data from `{api_url}`: {exc}")
        return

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
        f"Data Source: Synthetic UPI & Digital Payment dataset (12,000 cleaned transactions, 16 Indian banks, 2025) "
        f"served via REST API (`{api_url}`)."
    )


if __name__ == "__main__":
    main()
