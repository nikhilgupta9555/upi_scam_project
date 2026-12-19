"""Clean raw UPI payment CSV files and log every data-quality rule applied.

Reads:  data/raw/*.csv
Writes: data/clean/*.csv
        reports/data_quality_log.csv
"""

from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"

VALID_STATUSES = {"SUCCESS", "FAILED", "TIMEOUT", "PENDING"}
VALID_TXN_TYPES = {
    "p2m": "P2M",
    "p2p": "P2P",
    "billpay": "BillPay",
    "bill pay": "BillPay",
    "autopay": "AutoPay",
}
VALID_REASONS = {
    "NONE",
    "BANK_SERVER_DOWN",
    "NETWORK_TIMEOUT",
    "INSUFFICIENT_FUNDS",
    "DAILY_LIMIT_EXCEEDED",
    "INVALID_PIN",
    "TECHNICAL_DECLINE",
}


class QualityLogger:
    """Tracks every cleaning operation with exact rows affected."""

    def __init__(self) -> None:
        self.entries: list[dict] = []

    def log(self, table_name: str, issue: str, rule_applied: str, rows_affected: int) -> None:
        self.entries.append(
            {
                "issue": issue,
                "rule_applied": rule_applied,
                "rows_affected": int(rows_affected),
                "table_name": table_name,
            }
        )

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(
            self.entries, columns=["issue", "rule_applied", "rows_affected", "table_name"]
        )


def clean_dim_date(df: pd.DataFrame, qlog: QualityLogger) -> pd.DataFrame:
    df = df.copy()
    original = df["full_date"].astype(str).str.strip()
    iso_mask = original.str.match(r"^\d{4}-\d{2}-\d{2}$")
    mixed_mask = ~iso_mask

    parsed = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    parsed.loc[iso_mask] = pd.to_datetime(original.loc[iso_mask], format="%Y-%m-%d", errors="coerce")
    parsed.loc[mixed_mask] = pd.to_datetime(original.loc[mixed_mask], format="%d/%m/%Y", errors="coerce")
    df["full_date"] = parsed.dt.strftime("%Y-%m-%d")
    qlog.log(
        "dim_date",
        "Mixed date format (DD/MM/YYYY instead of YYYY-MM-DD)",
        "Parse ISO dates with %Y-%m-%d and slash dates with %d/%m/%Y, then format as YYYY-MM-DD.",
        int(mixed_mask.sum()),
    )
    return df


def clean_dim_region(df: pd.DataFrame, qlog: QualityLogger) -> pd.DataFrame:
    df = df.copy()
    before = len(df)
    df = df.drop_duplicates(subset=["region_id"], keep="first").reset_index(drop=True)
    qlog.log(
        "dim_region",
        "Duplicate region_id primary key rows",
        "Drop duplicate region_id rows keeping the first valid record.",
        before - len(df),
    )

    changed = 0
    for col, mode in [("region_name", "title"), ("state", "title"), ("zone", "title"), ("tier", "title")]:
        old = df[col].astype(str)
        cleaned = old.str.strip().str.replace(r"\s+", " ", regex=True)
        if mode == "title":
            cleaned = cleaned.str.title().str.replace(" Ncr", " NCR", regex=False)
        changed += int((old != cleaned).sum())
        df[col] = cleaned

    qlog.log(
        "dim_region",
        "Inconsistent whitespace and letter casing in text columns",
        "Trim spaces, collapse repeated whitespace, and apply Title Case to region text fields.",
        changed,
    )
    return df


def clean_dim_merchant_category(df: pd.DataFrame, qlog: QualityLogger) -> pd.DataFrame:
    df = df.copy()
    before = len(df)
    df = df.drop_duplicates(subset=["category_id"], keep="first").reset_index(drop=True)
    if before - len(df) > 0:
        qlog.log(
            "dim_merchant_category",
            "Duplicate category_id primary key rows",
            "Drop duplicate category_id rows keeping the first record.",
            before - len(df),
        )

    changed = 0
    # Preserve canonical "E-Commerce" capitalization cleanly
    old_name = df["category_name"].astype(str)
    clean_name = (
        old_name.str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .str.title()
        .str.replace("E-Commerce", "E-Commerce", regex=False)
    )
    changed += int((old_name != clean_name).sum())
    df["category_name"] = clean_name

    for col in ("risk_tier", "avg_ticket_band"):
        old = df[col].astype(str)
        cleaned = old.str.strip().str.title()
        changed += int((old != cleaned).sum())
        df[col] = cleaned

    qlog.log(
        "dim_merchant_category",
        "Inconsistent whitespace and casing in category labels",
        "Trim whitespace and normalize category_name, risk_tier, and avg_ticket_band to Title Case.",
        changed,
    )
    return df


def clean_dim_bank(df: pd.DataFrame, qlog: QualityLogger) -> pd.DataFrame:
    df = df.copy()
    before = len(df)
    df = df.drop_duplicates(subset=["bank_id"], keep="first").reset_index(drop=True)
    qlog.log(
        "dim_bank",
        "Duplicate bank_id primary key rows",
        "Drop duplicate bank_id rows keeping the first valid record.",
        before - len(df),
    )

    changed = 0
    old_name = df["bank_name"].astype(str)
    clean_name = (
        old_name.str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .str.title()
        .str.replace(" Of ", " of ", regex=False)
        .str.replace("Hdfc ", "HDFC ", regex=False)
        .str.replace("Icici ", "ICICI ", regex=False)
        .str.replace("Au ", "AU ", regex=False)
        .str.replace("Indusind ", "IndusInd ", regex=False)
    )
    changed += int((old_name != clean_name).sum())
    df["bank_name"] = clean_name

    old_type = df["bank_type"].astype(str)
    clean_type = old_type.str.strip().str.title()
    changed += int((old_type != clean_type).sum())
    df["bank_type"] = clean_type

    df["upi_handle"] = df["upi_handle"].astype(str).str.strip().str.lower()

    qlog.log(
        "dim_bank",
        "Inconsistent whitespace and casing in bank text fields",
        "Trim whitespace, standardize bank_name/bank_type to Title Case, and lowercase upi_handle.",
        changed,
    )
    return df


def clean_dim_device(df: pd.DataFrame, qlog: QualityLogger) -> pd.DataFrame:
    df = df.copy()
    changed = 0
    old = df["device_type"].astype(str)
    cleaned = (
        old.str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .str.title()
        .str.replace("Iphone", "iPhone", regex=False)
    )
    changed += int((old != cleaned).sum())
    df["device_type"] = cleaned
    df["os_family"] = df["os_family"].astype(str).str.strip()
    df["app_channel"] = df["app_channel"].astype(str).str.strip()

    qlog.log(
        "dim_device",
        "Inconsistent whitespace and casing in device_type",
        "Trim whitespace and normalize device_type to Title Case.",
        changed,
    )
    return df


def clean_fact_transactions(
    df: pd.DataFrame,
    valid_regions: set[str],
    qlog: QualityLogger,
) -> pd.DataFrame:
    df = df.copy()

    # 1. Remove duplicate transaction_id rows
    before = len(df)
    df = df.drop_duplicates(subset=["transaction_id"], keep="first").reset_index(drop=True)
    qlog.log(
        "fact_transactions",
        "Duplicate transaction_id primary keys",
        "Drop exact duplicate transaction_id rows keeping the first occurrence (logged explicitly).",
        before - len(df),
    )

    # 2. Standardize txn_type text casing, whitespace, and aliases
    raw_type = df["txn_type"].astype(str)
    norm_type = raw_type.str.strip().str.replace(r"\s+", " ", regex=True).str.lower()
    mapped_type = norm_type.map(VALID_TXN_TYPES).fillna("P2M")
    type_changed = int((raw_type != mapped_type).sum())
    df["txn_type"] = mapped_type
    qlog.log(
        "fact_transactions",
        "Inconsistent casing/whitespace/aliases in txn_type",
        "Trim, lowercase, and map txn_type values to canonical labels (P2M, P2P, BillPay, AutoPay).",
        type_changed,
    )

    # 3. Standardize status text casing/whitespace and alias FAIL -> FAILED
    raw_status = df["status"].astype(str)
    norm_status = raw_status.str.strip().str.upper().replace({"FAIL": "FAILED"})
    text_status_changed = int(((raw_status != norm_status) & norm_status.isin(VALID_STATUSES)).sum())
    df["status"] = norm_status
    qlog.log(
        "fact_transactions",
        "Inconsistent casing/whitespace/alias in status",
        "Trim, uppercase status values, and map alias 'FAIL' to canonical 'FAILED'.",
        text_status_changed,
    )

    # 4. Standardize failure_reason text BEFORE resolving invalid status
    raw_reason = df["failure_reason"]
    non_null_reason = raw_reason.notna()
    norm_reason = (
        raw_reason.fillna("")
        .astype(str)
        .str.strip()
        .str.replace(r"\s+", "_", regex=True)
        .str.upper()
    )
    reason_text_changed = int(
        (non_null_reason & (raw_reason.astype(str) != norm_reason)).sum()
    )
    df.loc[non_null_reason, "failure_reason"] = norm_reason[non_null_reason]
    df.loc[~non_null_reason, "failure_reason"] = np.nan
    qlog.log(
        "fact_transactions",
        "Inconsistent casing/whitespace/separators in failure_reason",
        "Trim whitespace, uppercase, and replace internal spaces with underscores in failure_reason.",
        reason_text_changed,
    )

    # 5. Repair invalid status values using failure_reason evidence
    invalid_status_mask = ~df["status"].isin(VALID_STATUSES)
    invalid_status_count = int(invalid_status_mask.sum())
    inferred_status = np.where(
        df.loc[invalid_status_mask, "failure_reason"].fillna("NONE") == "NONE",
        "SUCCESS",
        "FAILED",
    )
    df.loc[invalid_status_mask, "status"] = inferred_status
    qlog.log(
        "fact_transactions",
        "Invalid status tokens (UNKNOWN, ERR, N/A)",
        "Infer status from failure_reason: 'SUCCESS' if NONE, otherwise 'FAILED'.",
        invalid_status_count,
    )

    # 6. Fix missing failure_reason on non-SUCCESS rows
    miss_reason_mask = df["failure_reason"].isna() | (~df["failure_reason"].isin(VALID_REASONS))
    miss_non_succ = miss_reason_mask & (df["status"] != "SUCCESS")
    miss_non_succ_count = int(miss_non_succ.sum())
    df.loc[miss_non_succ, "failure_reason"] = "TECHNICAL_DECLINE"
    qlog.log(
        "fact_transactions",
        "Missing or unrecognized failure_reason on failed/pending/timeout rows",
        "Fill missing/unrecognized failure_reason on non-SUCCESS rows with 'TECHNICAL_DECLINE'.",
        miss_non_succ_count,
    )

    # 7. Fix logical mismatch: SUCCESS rows carrying a failure_reason (or missing)
    succ_mismatch = (df["status"] == "SUCCESS") & (df["failure_reason"] != "NONE")
    succ_mismatch_count = int(succ_mismatch.sum())
    df.loc[succ_mismatch, "failure_reason"] = "NONE"
    qlog.log(
        "fact_transactions",
        "Logical conflict: SUCCESS rows with non-NONE failure_reason",
        "Reset failure_reason to 'NONE' for all rows whose status is 'SUCCESS'.",
        succ_mismatch_count,
    )

    # 8. Impute missing region_id with mode region
    miss_reg_mask = df["region_id"].isna() | (~df["region_id"].isin(valid_regions))
    mode_region = df.loc[~miss_reg_mask, "region_id"].mode().iloc[0]
    miss_reg_count = int(miss_reg_mask.sum())
    df.loc[miss_reg_mask, "region_id"] = mode_region
    qlog.log(
        "fact_transactions",
        "Missing region_id foreign key values",
        f"Impute missing region_id values with the modal region ('{mode_region}') to preserve rows.",
        miss_reg_count,
    )

    # 9. Fix negative amount_inr values
    neg_amt_mask = df["amount_inr"] < 0
    neg_amt_count = int(neg_amt_mask.sum())
    df.loc[neg_amt_mask, "amount_inr"] = df.loc[neg_amt_mask, "amount_inr"].abs()
    qlog.log(
        "fact_transactions",
        "Negative amount_inr values",
        "Convert negative transaction amounts to positive using absolute value (sign-entry fix).",
        neg_amt_count,
    )

    # 10. Impute zero and missing amount_inr using category median
    cat_medians = df.loc[df["amount_inr"] > 0].groupby("category_id")["amount_inr"].median()
    global_amt_med = float(df.loc[df["amount_inr"] > 0, "amount_inr"].median())

    zero_amt_mask = df["amount_inr"] == 0
    zero_amt_count = int(zero_amt_mask.sum())
    df.loc[zero_amt_mask, "amount_inr"] = (
        df.loc[zero_amt_mask, "category_id"].map(cat_medians).fillna(global_amt_med).round(2)
    )
    qlog.log(
        "fact_transactions",
        "Zero amount_inr values",
        "Replace zero transaction amounts with the merchant category median amount.",
        zero_amt_count,
    )

    miss_amt_mask = df["amount_inr"].isna()
    miss_amt_count = int(miss_amt_mask.sum())
    df.loc[miss_amt_mask, "amount_inr"] = (
        df.loc[miss_amt_mask, "category_id"].map(cat_medians).fillna(global_amt_med).round(2)
    )
    qlog.log(
        "fact_transactions",
        "Missing amount_inr values",
        "Impute missing transaction amounts with the merchant category median amount.",
        miss_amt_count,
    )

    # 11. Fix invalid txn_hour (<0 or >23) using modal hour per txn_type
    bad_hour_mask = df["txn_hour"].isna() | (df["txn_hour"] < 0) | (df["txn_hour"] > 23)
    bad_hour_count = int(bad_hour_mask.sum())
    hour_modes = (
        df.loc[~bad_hour_mask].groupby("txn_type")["txn_hour"].agg(lambda s: int(s.mode().iloc[0]))
    )
    global_hour_mode = int(df.loc[~bad_hour_mask, "txn_hour"].mode().iloc[0])
    df.loc[bad_hour_mask, "txn_hour"] = (
        df.loc[bad_hour_mask, "txn_type"].map(hour_modes).fillna(global_hour_mode)
    )
    df["txn_hour"] = df["txn_hour"].astype(int)
    qlog.log(
        "fact_transactions",
        "Invalid txn_hour outside 0-23 range",
        "Replace out-of-range txn_hour values with the modal hour for the matching txn_type.",
        bad_hour_count,
    )

    # 12. Fix missing or non-positive response_time_ms using median per status
    valid_resp = df["response_time_ms"].notna() & (df["response_time_ms"] > 0)
    resp_medians = df.loc[valid_resp].groupby("status")["response_time_ms"].median()
    global_resp_med = float(df.loc[valid_resp, "response_time_ms"].median())

    bad_resp_mask = df["response_time_ms"].notna() & (df["response_time_ms"] <= 0)
    bad_resp_count = int(bad_resp_mask.sum())
    df.loc[bad_resp_mask, "response_time_ms"] = (
        df.loc[bad_resp_mask, "status"].map(resp_medians).fillna(global_resp_med).round()
    )
    qlog.log(
        "fact_transactions",
        "Non-positive response_time_ms (<= 0)",
        "Replace non-positive response_time_ms with the median latency for the same status.",
        bad_resp_count,
    )

    miss_resp_mask = df["response_time_ms"].isna()
    miss_resp_count = int(miss_resp_mask.sum())
    df.loc[miss_resp_mask, "response_time_ms"] = (
        df.loc[miss_resp_mask, "status"].map(resp_medians).fillna(global_resp_med).round()
    )
    df["response_time_ms"] = df["response_time_ms"].astype(int)
    qlog.log(
        "fact_transactions",
        "Missing response_time_ms values",
        "Impute missing response_time_ms with the median latency for the same status.",
        miss_resp_count,
    )

    # 13. Fix out-of-range and missing fraud_risk_score (valid range: 0-100)
    out_fraud_mask = df["fraud_risk_score"].notna() & (
        (df["fraud_risk_score"] < 0) | (df["fraud_risk_score"] > 100)
    )
    out_fraud_count = int(out_fraud_mask.sum())
    df.loc[out_fraud_mask, "fraud_risk_score"] = df.loc[out_fraud_mask, "fraud_risk_score"].clip(
        0.0, 100.0
    )
    qlog.log(
        "fact_transactions",
        "Out-of-range fraud_risk_score (< 0 or > 100)",
        "Clip out-of-range fraud_risk_score values to the valid [0, 100] interval.",
        out_fraud_count,
    )

    miss_fraud_mask = df["fraud_risk_score"].isna()
    miss_fraud_count = int(miss_fraud_mask.sum())
    fraud_medians = (
        df.loc[~miss_fraud_mask].groupby("is_fraud_flagged")["fraud_risk_score"].median()
    )
    global_fraud_med = float(df.loc[~miss_fraud_mask, "fraud_risk_score"].median())
    df.loc[miss_fraud_mask, "fraud_risk_score"] = (
        df.loc[miss_fraud_mask, "is_fraud_flagged"]
        .map(fraud_medians)
        .fillna(global_fraud_med)
        .round(1)
    )
    qlog.log(
        "fact_transactions",
        "Missing fraud_risk_score values",
        "Impute missing fraud_risk_score with the median score for the matching is_fraud_flagged group.",
        miss_fraud_count,
    )

    # Enforce clean column types
    df["date_key"] = df["date_key"].astype(int)
    df["amount_inr"] = df["amount_inr"].round(2)
    df["fraud_risk_score"] = df["fraud_risk_score"].round(1)
    df["is_fraud_flagged"] = df["is_fraud_flagged"].astype(int)
    df["is_recovered_retry"] = df["is_recovered_retry"].astype(int)

    return df


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    qlog = QualityLogger()

    dim_date = clean_dim_date(pd.read_csv(RAW_DIR / "dim_date_raw.csv"), qlog)
    dim_region = clean_dim_region(pd.read_csv(RAW_DIR / "dim_region_raw.csv"), qlog)
    dim_cat = clean_dim_merchant_category(
        pd.read_csv(RAW_DIR / "dim_merchant_category_raw.csv"), qlog
    )
    dim_bank = clean_dim_bank(pd.read_csv(RAW_DIR / "dim_bank_raw.csv"), qlog)
    dim_device = clean_dim_device(pd.read_csv(RAW_DIR / "dim_device_raw.csv"), qlog)

    fact = clean_fact_transactions(
        pd.read_csv(RAW_DIR / "fact_transactions_raw.csv"),
        valid_regions=set(dim_region["region_id"]),
        qlog=qlog,
    )

    dim_date.to_csv(CLEAN_DIR / "dim_date.csv", index=False)
    dim_region.to_csv(CLEAN_DIR / "dim_region.csv", index=False)
    dim_cat.to_csv(CLEAN_DIR / "dim_merchant_category.csv", index=False)
    dim_bank.to_csv(CLEAN_DIR / "dim_bank.csv", index=False)
    dim_device.to_csv(CLEAN_DIR / "dim_device.csv", index=False)
    fact.to_csv(CLEAN_DIR / "fact_transactions.csv", index=False)

    log_df = qlog.to_dataframe()
    log_df.to_csv(REPORTS_DIR / "data_quality_log.csv", index=False)

    print("Cleaned data saved to:", CLEAN_DIR)
    print(f"Quality log saved to: {REPORTS_DIR / 'data_quality_log.csv'}")
    print(f"Total rules logged: {len(log_df)} | Total cell/row fixes: {log_df['rows_affected'].sum():,}")
    print(f"Clean fact_transactions rows: {len(fact):,}")


if __name__ == "__main__":
    main()
