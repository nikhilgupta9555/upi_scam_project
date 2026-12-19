"""Generate synthetic UPI / digital payment dataset with injected data-quality issues.

Outputs raw CSV files into data/raw/ using a fixed random seed for reproducibility.
Tables follow a star schema:
  - dim_date_raw.csv
  - dim_region_raw.csv
  - dim_merchant_category_raw.csv
  - dim_bank_raw.csv
  - dim_device_raw.csv
  - fact_transactions_raw.csv
"""

from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
N_TRANSACTIONS = 12000
START_DATE = "2025-01-01"
END_DATE = "2025-12-31"

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"


def build_dim_date() -> pd.DataFrame:
    dates = pd.date_range(start=START_DATE, end=END_DATE, freq="D")
    df = pd.DataFrame(
        {
            "date_key": dates.strftime("%Y%m%d").astype(int),
            "full_date": dates.strftime("%Y-%m-%d"),
            "year": dates.year,
            "quarter": "Q" + dates.quarter.astype(str),
            "month": dates.month,
            "month_name": dates.strftime("%b"),
            "year_month": dates.strftime("%Y-%m"),
            "day_of_week": dates.strftime("%A"),
            "is_weekend": (dates.dayofweek >= 5).astype(int),
            "is_salary_week": (dates.day <= 7).astype(int),
        }
    )
    return df


def build_dim_region() -> pd.DataFrame:
    rows = [
        ("REG01", "Mumbai Metro", "Maharashtra", "West", "Tier 1"),
        ("REG02", "Bengaluru Urban", "Karnataka", "South", "Tier 1"),
        ("REG03", "Delhi NCR", "Delhi", "North", "Tier 1"),
        ("REG04", "Hyderabad Metro", "Telangana", "South", "Tier 1"),
        ("REG05", "Pune & Nashik", "Maharashtra", "West", "Tier 2"),
        ("REG06", "Lucknow & Kanpur", "Uttar Pradesh", "North", "Tier 2"),
        ("REG07", "Kolkata Metro", "West Bengal", "East", "Tier 1"),
        ("REG08", "Patna & Ranchi", "Bihar/Jharkhand", "East", "Tier 3"),
    ]
    return pd.DataFrame(
        rows, columns=["region_id", "region_name", "state", "zone", "tier"]
    )


def build_dim_merchant_category() -> pd.DataFrame:
    rows = [
        ("CAT01", "Groceries", "Low", "Low"),
        ("CAT02", "Food & Dining", "Low", "Low"),
        ("CAT03", "Utilities & Bills", "Low", "Medium"),
        ("CAT04", "E-Commerce", "Medium", "Medium"),
        ("CAT05", "Travel & Transport", "Medium", "High"),
        ("CAT06", "Healthcare", "Low", "Medium"),
        ("CAT07", "Electronics", "High", "High"),
        ("CAT08", "Gaming & Digital Goods", "High", "Medium"),
    ]
    return pd.DataFrame(
        rows, columns=["category_id", "category_name", "risk_tier", "avg_ticket_band"]
    )


def build_dim_bank() -> pd.DataFrame:
    rows = [
        ("BNK01", "HDFC Bank", "Private", "@okhdfcbank"),
        ("BNK02", "ICICI Bank", "Private", "@okicici"),
        ("BNK03", "Axis Bank", "Private", "@okaxis"),
        ("BNK04", "State Bank of India", "Public", "@oksbi"),
        ("BNK05", "Punjab National Bank", "Public", "@okpnb"),
        ("BNK06", "Bank of Baroda", "Public", "@okbob"),
        ("BNK07", "Kotak Mahindra Bank", "Private", "@okkotak"),
        ("BNK08", "Paytm Payments Bank", "Payments", "@paytm"),
        ("BNK09", "Canara Bank", "Public", "@cnrb"),
        ("BNK10", "Union Bank of India", "Public", "@uboi"),
        ("BNK11", "Indian Bank", "Public", "@indianbk"),
        ("BNK12", "IndusInd Bank", "Private", "@indus"),
        ("BNK13", "Yes Bank", "Private", "@ybl"),
        ("BNK14", "Federal Bank", "Private", "@fbl"),
        ("BNK15", "Airtel Payments Bank", "Payments", "@airtel"),
        ("BNK16", "AU Small Finance Bank", "Small Finance", "@aubank"),
    ]
    return pd.DataFrame(
        rows, columns=["bank_id", "bank_name", "bank_type", "upi_handle"]
    )


def build_dim_device() -> pd.DataFrame:
    rows = [
        ("DEV01", "Android Phone", "Android", "Native UPI App"),
        ("DEV02", "iPhone", "iOS", "Native UPI App"),
        ("DEV03", "Android Phone", "Android", "Merchant Intent App"),
        ("DEV04", "Desktop Browser", "Windows/macOS", "Web Collect Request"),
        ("DEV05", "Mobile Browser", "Android/iOS", "Web Collect Request"),
        ("DEV06", "Feature/Lite Phone", "UPI Lite/123PAY", "Lite Wallet"),
    ]
    return pd.DataFrame(
        rows, columns=["device_id", "device_type", "os_family", "app_channel"]
    )


def build_fact_transactions(
    rng: np.random.Generator,
    dim_date: pd.DataFrame,
    dim_region: pd.DataFrame,
    dim_cat: pd.DataFrame,
    dim_bank: pd.DataFrame,
    dim_device: pd.DataFrame,
) -> pd.DataFrame:
    # Monthly seasonality: gradual growth + Oct/Nov festive surge
    month_weights = {
        1: 0.85,
        2: 0.82,
        3: 0.94,
        4: 0.90,
        5: 0.96,
        6: 0.95,
        7: 1.00,
        8: 1.08,
        9: 1.05,
        10: 1.28,
        11: 1.22,
        12: 1.15,
    }
    d_weights = np.array(
        [
            month_weights[m] * (1.18 if sw == 1 else 1.0) * (1.08 if we == 1 else 1.0)
            for m, sw, we in zip(
                dim_date["month"], dim_date["is_salary_week"], dim_date["is_weekend"]
            )
        ]
    )
    d_weights /= d_weights.sum()

    region_weights = np.array([0.19, 0.17, 0.17, 0.13, 0.10, 0.09, 0.09, 0.06])
    cat_weights = np.array([0.20, 0.18, 0.14, 0.16, 0.09, 0.07, 0.08, 0.08])
    bank_weights = np.array([
        0.13, 0.11, 0.08, 0.14, 0.06, 0.06, 0.05, 0.05,
        0.05, 0.05, 0.04, 0.04, 0.05, 0.03, 0.03, 0.03,
    ])
    bank_weights /= bank_weights.sum()
    device_weights = np.array([0.42, 0.22, 0.14, 0.08, 0.09, 0.05])

    date_idx = rng.choice(len(dim_date), size=N_TRANSACTIONS, p=d_weights)
    reg_idx = rng.choice(len(dim_region), size=N_TRANSACTIONS, p=region_weights)
    cat_idx = rng.choice(len(dim_cat), size=N_TRANSACTIONS, p=cat_weights)
    bank_idx = rng.choice(len(dim_bank), size=N_TRANSACTIONS, p=bank_weights)
    dev_idx = rng.choice(len(dim_device), size=N_TRANSACTIONS, p=device_weights)

    # Transaction hours weighted toward daytime & evening peaks
    hour_probs = np.array(
        [
            0.010, 0.008, 0.006, 0.005, 0.006, 0.012,
            0.025, 0.038, 0.050, 0.058, 0.060, 0.062,
            0.070, 0.065, 0.052, 0.048, 0.052, 0.062,
            0.078, 0.082, 0.068, 0.045, 0.024, 0.014,
        ]
    )
    hour_probs /= hour_probs.sum()
    txn_hour = rng.choice(np.arange(24), size=N_TRANSACTIONS, p=hour_probs)

    txn_types = rng.choice(
        ["P2M", "P2P", "BillPay", "AutoPay"],
        size=N_TRANSACTIONS,
        p=[0.52, 0.28, 0.13, 0.07],
    )

    # Category-specific lognormal amount distributions (INR)
    cat_amount_params = {
        "CAT01": (5.9, 0.72),   # Groceries
        "CAT02": (5.7, 0.68),   # Food & Dining
        "CAT03": (7.1, 0.75),   # Utilities & Bills
        "CAT04": (7.3, 0.90),   # E-Commerce
        "CAT05": (7.9, 0.85),   # Travel & Transport
        "CAT06": (7.2, 0.80),   # Healthcare
        "CAT07": (9.2, 0.75),   # Electronics
        "CAT08": (6.9, 1.05),   # Gaming & Digital Goods
    }

    region_fail_bump = {
        "REG01": -0.012, "REG02": -0.010, "REG03": -0.005, "REG04": -0.006,
        "REG05": 0.012, "REG06": 0.028, "REG07": 0.014, "REG08": 0.048,
    }
    bank_fail_bump = {
        "BNK01": -0.018, "BNK02": -0.012, "BNK03": -0.006, "BNK04": 0.036,
        "BNK05": 0.045, "BNK06": 0.026, "BNK07": -0.008, "BNK08": 0.018,
        "BNK09": 0.028, "BNK10": 0.034, "BNK11": 0.030, "BNK12": 0.002,
        "BNK13": -0.003, "BNK14": -0.005, "BNK15": 0.014, "BNK16": 0.010,
    }
    dev_fail_bump = {
        "DEV01": 0.000, "DEV02": -0.015, "DEV03": 0.008,
        "DEV04": 0.032, "DEV05": 0.042, "DEV06": 0.020,
    }
    cat_fraud_base = {
        "CAT01": 0.006, "CAT02": 0.007, "CAT03": 0.008, "CAT04": 0.022,
        "CAT05": 0.024, "CAT06": 0.009, "CAT07": 0.045, "CAT08": 0.068,
    }

    records = []
    for i in range(N_TRANSACTIONS):
        d_row = dim_date.iloc[date_idx[i]]
        reg_id = dim_region.iloc[reg_idx[i]]["region_id"]
        cat_id = dim_cat.iloc[cat_idx[i]]["category_id"]
        bank_id = dim_bank.iloc[bank_idx[i]]["bank_id"]
        dev_id = dim_device.iloc[dev_idx[i]]["device_id"]
        hour = int(txn_hour[i])
        month = int(d_row["month"])

        mu, sigma = cat_amount_params[cat_id]
        amount = float(np.round(np.clip(rng.lognormal(mu, sigma), 15.0, 99999.0), 2))

        # Base failure probability adjusted by realistic operational factors
        p_issue = 0.075 + region_fail_bump[reg_id] + bank_fail_bump[bank_id] + dev_fail_bump[dev_id]
        if hour in (12, 13, 19, 20, 21):
            p_issue += 0.022
        if month in (8, 10, 11):
            p_issue += 0.018
        if bank_id in ("BNK04", "BNK05", "BNK09", "BNK10") and month in (8, 10):
            p_issue += 0.035
        p_issue = float(np.clip(p_issue, 0.02, 0.34))

        roll = rng.random()
        if roll < 1.0 - p_issue:
            status = "SUCCESS"
            failure_reason = "NONE"
            response_ms = int(np.clip(rng.normal(1450, 420), 280, 4900))
            is_recovered = 0
        elif roll < 1.0 - p_issue * 0.42:
            status = "FAILED"
            if bank_id in ("BNK04", "BNK05", "BNK06", "BNK09", "BNK10", "BNK11"):
                reason_p = [0.36, 0.14, 0.20, 0.10, 0.08, 0.12]
            else:
                reason_p = [0.18, 0.16, 0.30, 0.14, 0.12, 0.10]
            failure_reason = rng.choice(
                [
                    "BANK_SERVER_DOWN",
                    "NETWORK_TIMEOUT",
                    "INSUFFICIENT_FUNDS",
                    "DAILY_LIMIT_EXCEEDED",
                    "INVALID_PIN",
                    "TECHNICAL_DECLINE",
                ],
                p=reason_p,
            )
            response_ms = int(np.clip(rng.normal(3800, 1200), 600, 12000))
            is_recovered = int(rng.random() < 0.44)
        elif roll < 1.0 - p_issue * 0.10:
            status = "TIMEOUT"
            failure_reason = "NETWORK_TIMEOUT"
            response_ms = int(np.clip(rng.normal(11500, 2600), 5000, 28000))
            is_recovered = int(rng.random() < 0.36)
        else:
            status = "PENDING"
            failure_reason = "BANK_SERVER_DOWN"
            response_ms = int(np.clip(rng.normal(7600, 1900), 3000, 18000))
            is_recovered = int(rng.random() < 0.62)

        # Fraud risk score & flag
        p_fraud = cat_fraud_base[cat_id]
        if amount >= 20000:
            p_fraud += 0.055
        elif amount >= 10000:
            p_fraud += 0.025
        if hour >= 23 or hour <= 4:
            p_fraud += 0.032
        if dev_id in ("DEV04", "DEV05"):
            p_fraud += 0.018
        if status == "FAILED" and failure_reason == "INVALID_PIN":
            p_fraud += 0.030

        is_fraud_flagged = int(rng.random() < min(p_fraud, 0.35))
        if is_fraud_flagged:
            fraud_score = float(np.round(np.clip(rng.normal(81, 9.5), 65.0, 99.8), 1))
        else:
            fraud_score = float(np.round(np.clip(rng.beta(1.8, 7.0) * 80.0, 1.0, 64.9), 1))

        records.append(
            {
                "transaction_id": f"TXN{i + 1:06d}",
                "date_key": int(d_row["date_key"]),
                "region_id": reg_id,
                "category_id": cat_id,
                "bank_id": bank_id,
                "device_id": dev_id,
                "txn_hour": hour,
                "txn_type": txn_types[i],
                "amount_inr": amount,
                "status": status,
                "failure_reason": failure_reason,
                "response_time_ms": response_ms,
                "fraud_risk_score": fraud_score,
                "is_fraud_flagged": is_fraud_flagged,
                "is_recovered_retry": is_recovered,
            }
        )

    return pd.DataFrame(records)


def inject_data_quality_issues(
    rng: np.random.Generator,
    dim_date: pd.DataFrame,
    dim_region: pd.DataFrame,
    dim_cat: pd.DataFrame,
    dim_bank: pd.DataFrame,
    dim_device: pd.DataFrame,
    fact: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Inject realistic, documented raw data problems for the cleaning pipeline."""
    # Copy all tables
    dd = dim_date.copy()
    dr = dim_region.copy()
    dc = dim_cat.copy()
    db = dim_bank.copy()
    dv = dim_device.copy()
    ft = fact.copy()

    # --- Dimension issues ---
    # 1. Mixed date format (DD/MM/YYYY) in dim_date
    date_mess_idx = rng.choice(dd.index, size=18, replace=False)
    for idx in date_mess_idx:
        parts = dd.loc[idx, "full_date"].split("-")
        dd.loc[idx, "full_date"] = f"{parts[2]}/{parts[1]}/{parts[0]}"

    # 2. Inconsistent casing & whitespace in dim_region, plus 1 duplicate row
    dr.loc[0, "region_name"] = "  mumbai metro "
    dr.loc[2, "zone"] = "north"
    dr.loc[5, "tier"] = "tier 2 "
    dr = pd.concat([dr, dr.iloc[[1]]], ignore_index=True)

    # 3. Inconsistent text in dim_merchant_category
    dc.loc[3, "category_name"] = "e-commerce  "
    dc.loc[7, "risk_tier"] = "HIGH"

    # 4. Inconsistent text & duplicate row in dim_bank
    db.loc[3, "bank_name"] = "  state bank of india"
    db.loc[7, "bank_type"] = "payments "
    db.loc[15, "bank_name"] = "au small finance bank "
    db.loc[12, "bank_type"] = "PRIVATE"
    db = pd.concat([db, db.iloc[[0]]], ignore_index=True)

    # 5. Inconsistent whitespace in dim_device
    dv.loc[0, "device_type"] = "android phone "

    # --- Fact table issues ---
    n = len(ft)

    # Helper to pick non-overlapping indices for numeric/status corruptions
    pool = rng.permutation(n)
    cursor = 0

    def take(count: int):
        nonlocal cursor
        idx = pool[cursor : cursor + count]
        cursor += count
        return idx

    # 6. Missing values
    miss_amount_idx = take(85)
    ft.loc[miss_amount_idx, "amount_inr"] = np.nan

    miss_region_idx = take(40)
    ft.loc[miss_region_idx, "region_id"] = np.nan

    miss_resp_idx = take(65)
    ft.loc[miss_resp_idx, "response_time_ms"] = np.nan

    miss_fraud_idx = take(55)
    ft.loc[miss_fraud_idx, "fraud_risk_score"] = np.nan

    miss_reason_idx = ft.index[(ft["status"] != "SUCCESS")].to_numpy()
    miss_reason_pick = rng.choice(miss_reason_idx, size=45, replace=False)
    ft.loc[miss_reason_pick, "failure_reason"] = np.nan

    # 7. Invalid values
    neg_amount_idx = take(32)
    ft.loc[neg_amount_idx, "amount_inr"] = -ft.loc[neg_amount_idx, "amount_inr"].abs()

    zero_amount_idx = take(18)
    ft.loc[zero_amount_idx, "amount_inr"] = 0.0

    bad_fraud_high_idx = take(24)
    ft.loc[bad_fraud_high_idx, "fraud_risk_score"] = rng.uniform(105.0, 145.0, size=24).round(1)

    bad_fraud_low_idx = take(16)
    ft.loc[bad_fraud_low_idx, "fraud_risk_score"] = rng.uniform(-25.0, -2.0, size=16).round(1)

    bad_hour_idx = take(22)
    ft.loc[bad_hour_idx, "txn_hour"] = rng.choice([-1, 24, 25, 29], size=22)

    bad_resp_idx = take(20)
    ft.loc[bad_resp_idx, "response_time_ms"] = rng.choice([-500, -120, 0], size=20)

    bad_status_idx = take(28)
    ft.loc[bad_status_idx, "status"] = rng.choice(["UNKNOWN", "ERR", "N/A"], size=28)

    # Logical inconsistency: SUCCESS row with a non-NONE failure_reason
    succ_idx = ft.index[(ft["status"] == "SUCCESS") & (ft["failure_reason"] == "NONE")].to_numpy()
    bad_succ_reason = rng.choice(succ_idx, size=30, replace=False)
    ft.loc[bad_succ_reason, "failure_reason"] = "NETWORK_TIMEOUT"

    # 8. Inconsistent text casing / whitespace / aliases
    text_status_idx = rng.choice(ft.index, size=260, replace=False)
    status_variants = {
        "SUCCESS": [" success ", "Success", "SUCCESS "],
        "FAILED": ["failed", " Failed ", "FAIL"],
        "TIMEOUT": [" timeout", "TimeOut", "TIMEOUT "],
        "PENDING": ["pending ", "Pending"],
    }
    for idx in text_status_idx:
        cur = ft.loc[idx, "status"]
        if cur in status_variants:
            ft.loc[idx, "status"] = rng.choice(status_variants[cur])

    text_type_idx = rng.choice(ft.index, size=190, replace=False)
    type_variants = {
        "P2M": ["p2m", " P2M ", "p2m "],
        "P2P": ["p2p ", " P2P"],
        "BillPay": ["billpay", "BILLPAY", "bill pay"],
        "AutoPay": ["autopay", "AUTOPAY "],
    }
    for idx in text_type_idx:
        cur = ft.loc[idx, "txn_type"]
        if cur in type_variants:
            ft.loc[idx, "txn_type"] = rng.choice(type_variants[cur])

    text_reason_idx = rng.choice(ft.index[ft["failure_reason"].notna()], size=150, replace=False)
    for idx in text_reason_idx:
        cur = str(ft.loc[idx, "failure_reason"])
        ft.loc[idx, "failure_reason"] = f"  {cur.lower().replace('_', ' ')} "

    # 9. Exact duplicate transaction rows (180 duplicates)
    dup_rows = ft.sample(n=180, random_state=SEED)
    ft = pd.concat([ft, dup_rows], ignore_index=True)

    return dd, dr, dc, db, dv, ft


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    dim_date = build_dim_date()
    dim_region = build_dim_region()
    dim_cat = build_dim_merchant_category()
    dim_bank = build_dim_bank()
    dim_device = build_dim_device()
    fact = build_fact_transactions(rng, dim_date, dim_region, dim_cat, dim_bank, dim_device)

    dd, dr, dc, db, dv, ft = inject_data_quality_issues(
        rng, dim_date, dim_region, dim_cat, dim_bank, dim_device, fact
    )

    dd.to_csv(RAW_DIR / "dim_date_raw.csv", index=False)
    dr.to_csv(RAW_DIR / "dim_region_raw.csv", index=False)
    dc.to_csv(RAW_DIR / "dim_merchant_category_raw.csv", index=False)
    db.to_csv(RAW_DIR / "dim_bank_raw.csv", index=False)
    dv.to_csv(RAW_DIR / "dim_device_raw.csv", index=False)
    ft.to_csv(RAW_DIR / "fact_transactions_raw.csv", index=False)

    print("Generated raw dataset in:", RAW_DIR)
    print(f"  dim_date_raw.csv:              {len(dd):,} rows")
    print(f"  dim_region_raw.csv:            {len(dr):,} rows")
    print(f"  dim_merchant_category_raw.csv: {len(dc):,} rows")
    print(f"  dim_bank_raw.csv:              {len(db):,} rows")
    print(f"  dim_device_raw.csv:            {len(dv):,} rows")
    print(f"  fact_transactions_raw.csv:     {len(ft):,} rows (includes 180 duplicates)")


if __name__ == "__main__":
    main()
