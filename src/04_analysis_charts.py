"""Compute KPIs from cleaned UPI data and generate 4 publication-ready PNG charts.

Reads:  data/clean/*.csv
Writes: reports/kpis.json
        reports/charts/01_monthly_trend.png
        reports/charts/02_by_region.png
        reports/charts/03_by_category.png
        reports/charts/04_problem_area.png

Key analytical assumptions:
  - "Issue transaction" = any row with status in ('FAILED', 'TIMEOUT', 'PENDING').
  - "Failed value (at risk)" = sum of amount_inr for issue transactions.
  - "Fraud exposure" = sum of amount_inr where is_fraud_flagged == 1.
  - All currency figures are reported in Indian Rupees (INR / Rs.).
"""

from pathlib import Path
import json
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"

# Cohesive executive palette
NAVY = "#1B365D"
BLUE = "#2E75B6"
TEAL = "#1F8A70"
AMBER = "#E68A00"
RED = "#C0392B"
SLATE = "#6C7A89"
LIGHT_BG = "#F8FAFC"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.8,
        "axes.facecolor": "white",
        "figure.facecolor": "white",
        "grid.color": "#E2E8F0",
        "grid.linestyle": "--",
        "grid.linewidth": 0.6,
    }
)


def load_merged() -> pd.DataFrame:
    fact = pd.read_csv(CLEAN_DIR / "fact_transactions.csv")
    d_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    d_reg = pd.read_csv(CLEAN_DIR / "dim_region.csv")
    d_cat = pd.read_csv(CLEAN_DIR / "dim_merchant_category.csv")
    d_bank = pd.read_csv(CLEAN_DIR / "dim_bank.csv")
    d_dev = pd.read_csv(CLEAN_DIR / "dim_device.csv")

    df = (
        fact.merge(d_date, on="date_key", how="left")
        .merge(d_reg, on="region_id", how="left")
        .merge(d_cat, on="category_id", how="left")
        .merge(d_bank, on="bank_id", how="left")
        .merge(d_dev, on="device_id", how="left")
    )
    # Assumption: non-SUCCESS transactions (FAILED, TIMEOUT, PENDING) represent payment issues
    df["is_issue"] = df["status"].isin(["FAILED", "TIMEOUT", "PENDING"]).astype(int)
    return df


def compute_kpis(df: pd.DataFrame) -> dict:
    total_txns = int(len(df))
    total_value = float(df["amount_inr"].sum())
    success_txns = int((df["status"] == "SUCCESS").sum())
    issue_txns = int(df["is_issue"].sum())
    failed_only = int((df["status"] == "FAILED").sum())
    timeout_only = int((df["status"] == "TIMEOUT").sum())
    pending_only = int((df["status"] == "PENDING").sum())
    failed_value = float(df.loc[df["is_issue"] == 1, "amount_inr"].sum())
    fraud_txns = int(df["is_fraud_flagged"].sum())
    fraud_value = float(df.loc[df["is_fraud_flagged"] == 1, "amount_inr"].sum())
    recovered_txns = int(df.loc[df["is_issue"] == 1, "is_recovered_retry"].sum())

    # Top highlights for report & README
    reg_grp = (
        df.groupby("region_name", as_index=False)
        .agg(total=("transaction_id", "count"), issues=("is_issue", "sum"))
        .assign(fail_pct=lambda x: 100.0 * x["issues"] / x["total"])
        .sort_values("fail_pct", ascending=False)
    )
    bank_grp = (
        df.groupby("bank_name", as_index=False)
        .agg(total=("transaction_id", "count"), issues=("is_issue", "sum"))
        .assign(fail_pct=lambda x: 100.0 * x["issues"] / x["total"])
        .sort_values("fail_pct", ascending=False)
    )
    cat_fraud = (
        df.groupby("category_name", as_index=False)
        .agg(total=("transaction_id", "count"), fraud=("is_fraud_flagged", "sum"))
        .assign(fraud_pct=lambda x: 100.0 * x["fraud"] / x["total"])
        .sort_values("fraud_pct", ascending=False)
    )
    cat_val = (
        df.groupby("category_name", as_index=False)["amount_inr"]
        .sum()
        .sort_values("amount_inr", ascending=False)
    )
    reason_grp = (
        df.loc[df["is_issue"] == 1]
        .groupby("failure_reason", as_index=False)["transaction_id"]
        .count()
        .rename(columns={"transaction_id": "count"})
        .sort_values("count", ascending=False)
    )
    month_grp = (
        df.groupby("year_month", as_index=False)
        .agg(txns=("transaction_id", "count"), issues=("is_issue", "sum"))
        .assign(fail_pct=lambda x: 100.0 * x["issues"] / x["txns"])
    )
    peak_month = month_grp.loc[month_grp["txns"].idxmax()]
    worst_fail_month = month_grp.loc[month_grp["fail_pct"].idxmax()]

    return {
        "total_transactions": total_txns,
        "total_value_inr": round(total_value, 2),
        "avg_ticket_inr": round(total_value / total_txns, 2),
        "success_transactions": success_txns,
        "success_rate_pct": round(100.0 * success_txns / total_txns, 2),
        "issue_transactions": issue_txns,
        "failure_rate_pct": round(100.0 * issue_txns / total_txns, 2),
        "failed_only_count": failed_only,
        "timeout_only_count": timeout_only,
        "pending_only_count": pending_only,
        "failed_value_inr": round(failed_value, 2),
        "retry_recovery_count": recovered_txns,
        "retry_recovery_rate_pct": round(100.0 * recovered_txns / issue_txns, 2),
        "fraud_flagged_count": fraud_txns,
        "fraud_rate_pct": round(100.0 * fraud_txns / total_txns, 2),
        "fraud_exposure_inr": round(fraud_value, 2),
        "avg_response_time_ms": round(float(df["response_time_ms"].mean()), 1),
        "avg_fraud_risk_score": round(float(df["fraud_risk_score"].mean()), 2),
        "peak_volume_month": str(peak_month["year_month"]),
        "peak_volume_txns": int(peak_month["txns"]),
        "worst_failure_month": str(worst_fail_month["year_month"]),
        "worst_failure_rate_pct": round(float(worst_fail_month["fail_pct"]), 2),
        "highest_failure_region": str(reg_grp.iloc[0]["region_name"]),
        "highest_failure_region_pct": round(float(reg_grp.iloc[0]["fail_pct"]), 2),
        "lowest_failure_region": str(reg_grp.iloc[-1]["region_name"]),
        "lowest_failure_region_pct": round(float(reg_grp.iloc[-1]["fail_pct"]), 2),
        "highest_failure_bank": str(bank_grp.iloc[0]["bank_name"]),
        "highest_failure_bank_pct": round(float(bank_grp.iloc[0]["fail_pct"]), 2),
        "lowest_failure_bank": str(bank_grp.iloc[-1]["bank_name"]),
        "lowest_failure_bank_pct": round(float(bank_grp.iloc[-1]["fail_pct"]), 2),
        "top_value_category": str(cat_val.iloc[0]["category_name"]),
        "top_value_category_inr": round(float(cat_val.iloc[0]["amount_inr"]), 2),
        "highest_fraud_category": str(cat_fraud.iloc[0]["category_name"]),
        "highest_fraud_category_pct": round(float(cat_fraud.iloc[0]["fraud_pct"]), 2),
        "top_failure_reason": str(reason_grp.iloc[0]["failure_reason"]),
        "top_failure_reason_count": int(reason_grp.iloc[0]["count"]),
        "top_failure_reason_share_pct": round(100.0 * float(reason_grp.iloc[0]["count"]) / issue_txns, 2),
    }


def plot_monthly_trend(df: pd.DataFrame) -> None:
    m = (
        df.groupby("year_month", as_index=False)
        .agg(
            txns=("transaction_id", "count"),
            issues=("is_issue", "sum"),
            fraud=("is_fraud_flagged", "sum"),
        )
        .sort_values("year_month")
    )
    m["fail_pct"] = 100.0 * m["issues"] / m["txns"]
    m["fraud_pct"] = 100.0 * m["fraud"] / m["txns"]
    labels = pd.to_datetime(m["year_month"] + "-01").dt.strftime("%b\n%Y")
    x = np.arange(len(m))

    fig, ax1 = plt.subplots(figsize=(11.5, 5.4))
    bars = ax1.bar(x, m["txns"], color=BLUE, alpha=0.35, width=0.62, label="Transaction Volume")
    ax1.set_ylabel("Total Transactions", color=NAVY, fontsize=11, fontweight="bold")
    ax1.set_xlabel("Month (2025)", fontsize=11, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9)
    ax1.set_ylim(0, m["txns"].max() * 1.32)
    ax1.grid(axis="y", zorder=0)
    for bar, val in zip(bars, m["txns"]):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            val * 0.45,
            f"{val:,}",
            ha="center",
            va="center",
            fontsize=8.2,
            color=NAVY,
            fontweight="bold",
        )

    ax2 = ax1.twinx()
    l1 = ax2.plot(
        x, m["fail_pct"], color=RED, marker="o", linewidth=2.3, markersize=6, label="Failure / Issue Rate (%)"
    )
    l2 = ax2.plot(
        x, m["fraud_pct"], color=AMBER, marker="s", linewidth=2.1, markersize=5.5, linestyle="--", label="Fraud Flag Rate (%)"
    )
    ax2.set_ylabel("Rate (%)", color=RED, fontsize=11, fontweight="bold")
    ax2.set_ylim(0, max(m["fail_pct"].max(), m["fraud_pct"].max()) * 1.35)
    ax2.spines["top"].set_visible(False)
    ax1.spines["top"].set_visible(False)

    for xi, fp in zip(x, m["fail_pct"]):
        ax2.text(xi, fp + 0.45, f"{fp:.1f}%", ha="center", va="bottom", fontsize=7.5, color=RED, fontweight="bold")

    handles = [bars, l1[0], l2[0]]
    lbls = [h.get_label() for h in handles]
    ax1.legend(handles, lbls, loc="upper left", ncol=3, frameon=True, fontsize=9)

    fig.suptitle("Monthly UPI Transaction Volume, Failure Rate & Fraud Risk Trend (2025)", fontsize=14, fontweight="bold", color=NAVY, y=0.97)
    ax1.set_title("Festive surge in Oct–Nov drives peak volume alongside elevated payment failures", fontsize=10, color=SLATE, pad=12)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(CHARTS_DIR / "01_monthly_trend.png", dpi=180)
    plt.close(fig)


def plot_by_region(df: pd.DataFrame) -> None:
    r = (
        df.groupby(["region_name", "tier"], as_index=False)
        .agg(
            txns=("transaction_id", "count"),
            issues=("is_issue", "sum"),
            failed_val=("amount_inr", lambda s: s[df.loc[s.index, "is_issue"] == 1].sum()),
        )
    )
    r["fail_pct"] = 100.0 * r["issues"] / r["txns"]
    r["failed_lakhs"] = r["failed_val"] / 1e5
    r = r.sort_values("fail_pct", ascending=True)

    tier_colors = {"Tier 1": BLUE, "Tier 2": AMBER, "Tier 3": RED}
    colors = [tier_colors[t] for t in r["tier"]]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.2), sharey=True)

    bars1 = ax1.barh(r["region_name"], r["fail_pct"], color=colors, height=0.62)
    ax1.set_title("Failure / Issue Rate by Region (%)", fontsize=11.5, fontweight="bold", color=NAVY)
    ax1.set_xlabel("Failure / Issue Rate (%)", fontsize=10, fontweight="bold")
    ax1.set_xlim(0, r["fail_pct"].max() * 1.28)
    ax1.grid(axis="x")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    for bar, val in zip(bars1, r["fail_pct"]):
        ax1.text(val + 0.25, bar.get_y() + bar.get_height() / 2, f"{val:.2f}%", va="center", fontsize=8.8, color=NAVY, fontweight="bold")

    bars2 = ax2.barh(r["region_name"], r["failed_lakhs"], color=TEAL, alpha=0.85, height=0.62)
    ax2.set_title("Failed / At-Risk Value (Rs. Lakhs)", fontsize=11.5, fontweight="bold", color=NAVY)
    ax2.set_xlabel("Value at Risk (Rs. Lakhs)", fontsize=10, fontweight="bold")
    ax2.set_xlim(0, r["failed_lakhs"].max() * 1.28)
    ax2.grid(axis="x")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    for bar, val in zip(bars2, r["failed_lakhs"]):
        ax2.text(val + 0.15, bar.get_y() + bar.get_height() / 2, f"Rs.{val:.2f}L", va="center", fontsize=8.8, color=NAVY, fontweight="bold")

    legend_handles = [
        plt.Rectangle((0, 0), 1, 1, color=c, label=t) for t, c in tier_colors.items()
    ]
    ax1.legend(handles=legend_handles, title="City Tier", loc="lower right", fontsize=8.5, title_fontsize=8.5)

    fig.suptitle("Regional UPI Payment Reliability & Value at Risk (2025)", fontsize=14, fontweight="bold", color=NAVY, y=0.97)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(CHARTS_DIR / "02_by_region.png", dpi=180)
    plt.close(fig)


def plot_by_category(df: pd.DataFrame) -> None:
    c = (
        df.groupby(["category_name", "risk_tier"], as_index=False)
        .agg(
            txns=("transaction_id", "count"),
            total_val=("amount_inr", "sum"),
            fraud=("is_fraud_flagged", "sum"),
        )
    )
    c["val_lakhs"] = c["total_val"] / 1e5
    c["fraud_pct"] = 100.0 * c["fraud"] / c["txns"]

    c_val = c.sort_values("val_lakhs", ascending=True)
    c_fr = c.sort_values("fraud_pct", ascending=True)
    risk_colors = {"Low": TEAL, "Medium": AMBER, "High": RED}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.2))

    b1 = ax1.barh(c_val["category_name"], c_val["val_lakhs"], color=BLUE, height=0.62)
    ax1.set_title("Total Transaction Value (Rs. Lakhs)", fontsize=11.5, fontweight="bold", color=NAVY)
    ax1.set_xlabel("Value (Rs. Lakhs)", fontsize=10, fontweight="bold")
    ax1.set_xlim(0, c_val["val_lakhs"].max() * 1.25)
    ax1.grid(axis="x")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    for bar, val in zip(b1, c_val["val_lakhs"]):
        ax1.text(val + 1.5, bar.get_y() + bar.get_height() / 2, f"Rs.{val:.1f}L", va="center", fontsize=8.5, color=NAVY, fontweight="bold")

    colors_fr = [risk_colors[rt] for rt in c_fr["risk_tier"]]
    b2 = ax2.barh(c_fr["category_name"], c_fr["fraud_pct"], color=colors_fr, height=0.62)
    ax2.set_title("Fraud-Flag Rate by Category (%)", fontsize=11.5, fontweight="bold", color=NAVY)
    ax2.set_xlabel("Fraud Flag Rate (%)", fontsize=10, fontweight="bold")
    ax2.set_xlim(0, c_fr["fraud_pct"].max() * 1.28)
    ax2.grid(axis="x")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    for bar, val in zip(b2, c_fr["fraud_pct"]):
        ax2.text(val + 0.12, bar.get_y() + bar.get_height() / 2, f"{val:.2f}%", va="center", fontsize=8.5, color=NAVY, fontweight="bold")

    leg = [plt.Rectangle((0, 0), 1, 1, color=col, label=f"{rt} Risk") for rt, col in risk_colors.items()]
    ax2.legend(handles=leg, loc="lower right", fontsize=8.5)

    fig.suptitle("Merchant Category Performance: Transaction Value vs. Fraud Risk", fontsize=14, fontweight="bold", color=NAVY, y=0.97)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(CHARTS_DIR / "03_by_category.png", dpi=180)
    plt.close(fig)


def plot_problem_area(df: pd.DataFrame) -> None:
    issues = df.loc[df["is_issue"] == 1].copy()
    reasons = (
        issues.groupby("failure_reason", as_index=False)
        .agg(count=("transaction_id", "count"), recovered=("is_recovered_retry", "sum"))
        .sort_values("count", ascending=True)
    )
    reasons["share_pct"] = 100.0 * reasons["count"] / reasons["count"].sum()
    reasons["label"] = (
        reasons["failure_reason"]
        .str.replace("_", " ")
        .str.title()
        .str.replace(" Pin", " PIN", regex=False)
    )

    banks = (
        df.groupby(["bank_name", "bank_type"], as_index=False)
        .agg(total=("transaction_id", "count"), issues=("is_issue", "sum"))
    )
    banks["fail_pct"] = 100.0 * banks["issues"] / banks["total"]
    banks = banks.sort_values("fail_pct", ascending=True)
    btype_colors = {"Private": TEAL, "Payments": AMBER, "Public": RED, "Small Finance": BLUE}
    bcolors = [btype_colors[bt] for bt in banks["bank_type"]]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 6.8))

    bars1 = ax1.barh(reasons["label"], reasons["count"], color=NAVY, alpha=0.88, height=0.60)
    ax1.set_title("Top Failure Root Causes (Count & Share)", fontsize=11.5, fontweight="bold", color=NAVY)
    ax1.set_xlabel("Number of Issue Transactions", fontsize=10, fontweight="bold")
    ax1.set_xlim(0, reasons["count"].max() * 1.32)
    ax1.grid(axis="x")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    for bar, cnt, sh in zip(bars1, reasons["count"], reasons["share_pct"]):
        ax1.text(cnt + 8, bar.get_y() + bar.get_height() / 2, f"{cnt:,} ({sh:.1f}%)", va="center", fontsize=8.5, color=NAVY, fontweight="bold")

    bars2 = ax2.barh(banks["bank_name"], banks["fail_pct"], color=bcolors, height=0.62)
    ax2.set_title("Failure / Issue Rate by Bank (%)", fontsize=11.5, fontweight="bold", color=NAVY)
    ax2.set_xlabel("Failure / Issue Rate (%)", fontsize=10, fontweight="bold")
    ax2.set_xlim(0, banks["fail_pct"].max() * 1.28)
    ax2.grid(axis="x")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    for bar, val in zip(bars2, banks["fail_pct"]):
        ax2.text(val + 0.25, bar.get_y() + bar.get_height() / 2, f"{val:.2f}%", va="center", fontsize=8.5, color=NAVY, fontweight="bold")

    leg = [plt.Rectangle((0, 0), 1, 1, color=col, label=bt) for bt, col in btype_colors.items()]
    ax2.legend(handles=leg, title="Bank Type", loc="lower right", fontsize=8.5, title_fontsize=8.5)

    fig.suptitle("Problem Area Deep Dive: Root Causes & Bank Reliability Bottlenecks", fontsize=14, fontweight="bold", color=NAVY, y=0.97)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(CHARTS_DIR / "04_problem_area.png", dpi=180)
    plt.close(fig)


def main() -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    df = load_merged()

    kpis = compute_kpis(df)
    kpi_path = REPORTS_DIR / "kpis.json"
    kpi_path.write_text(json.dumps(kpis, indent=2), encoding="utf-8")

    plot_monthly_trend(df)
    plot_by_region(df)
    plot_by_category(df)
    plot_problem_area(df)

    print("Saved KPIs:", kpi_path)
    print(json.dumps(kpis, indent=2))
    print("\nSaved 4 PNG charts to:", CHARTS_DIR)


if __name__ == "__main__":
    main()
