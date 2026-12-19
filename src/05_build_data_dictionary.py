"""Build docs/Data_Dictionary.xlsx (P5) with styled formatting using openpyxl.

Columns match the prompt-pack specification:
  table | column | type | description | example/rule
"""

from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_PATH = BASE_DIR / "docs" / "Data_Dictionary.xlsx"

ROWS = [
    # dim_date
    ("dim_date", "date_key", "INTEGER (PK)", "Surrogate calendar date key in YYYYMMDD format.", "20250115 | Unique, NOT NULL"),
    ("dim_date", "full_date", "TEXT (UNIQUE)", "ISO-standardized calendar date.", "2025-01-15 | Format YYYY-MM-DD"),
    ("dim_date", "year", "INTEGER", "Four-digit calendar year.", "2025 | BETWEEN 2000 AND 2100"),
    ("dim_date", "quarter", "TEXT", "Calendar quarter label.", "Q1 | IN ('Q1','Q2','Q3','Q4')"),
    ("dim_date", "month", "INTEGER", "Numeric month of the year.", "10 | BETWEEN 1 AND 12"),
    ("dim_date", "month_name", "TEXT", "Short 3-letter month name.", "Oct | Jan-Dec"),
    ("dim_date", "year_month", "TEXT", "Year and month label for time-series grouping.", "2025-10 | Format YYYY-MM"),
    ("dim_date", "day_of_week", "TEXT", "Full weekday name.", "Monday | Monday-Sunday"),
    ("dim_date", "is_weekend", "INTEGER", "Flag indicating Saturday or Sunday.", "1 = Weekend, 0 = Weekday"),
    ("dim_date", "is_salary_week", "INTEGER", "Flag indicating days 1 to 7 of the month.", "1 = Days 1-7, 0 = Otherwise"),
    # dim_region
    ("dim_region", "region_id", "TEXT (PK)", "Unique region identifier.", "REG01 | Unique, NOT NULL"),
    ("dim_region", "region_name", "TEXT", "City/metro cluster name.", "Mumbai Metro | Title Case, trimmed"),
    ("dim_region", "state", "TEXT", "State or state pair for the region.", "Maharashtra | NOT NULL"),
    ("dim_region", "zone", "TEXT", "Geographic zone of India.", "West | IN ('North','South','East','West')"),
    ("dim_region", "tier", "TEXT", "Urban city tier classification.", "Tier 1 | IN ('Tier 1','Tier 2','Tier 3')"),
    # dim_merchant_category
    ("dim_merchant_category", "category_id", "TEXT (PK)", "Unique merchant category identifier.", "CAT01 | Unique, NOT NULL"),
    ("dim_merchant_category", "category_name", "TEXT (UNIQUE)", "Human-readable merchant category.", "Electronics | Title Case, unique"),
    ("dim_merchant_category", "risk_tier", "TEXT", "Baseline fraud risk tier for the category.", "High | IN ('Low','Medium','High')"),
    ("dim_merchant_category", "avg_ticket_band", "TEXT", "Typical transaction value band.", "High | IN ('Low','Medium','High')"),
    # dim_bank
    ("dim_bank", "bank_id", "TEXT (PK)", "Unique PSP / issuer bank identifier.", "BNK01 | Unique, NOT NULL"),
    ("dim_bank", "bank_name", "TEXT (UNIQUE)", "Standardized bank name.", "HDFC Bank | Preserves acronyms"),
    ("dim_bank", "bank_type", "TEXT", "Bank category (Private, Public, Payments, Small Finance).", "Public | IN ('Private','Public','Payments','Small Finance')"),
    ("dim_bank", "upi_handle", "TEXT", "Representative UPI VPA suffix handle.", "@oksbi | Lowercase, starts with '@'"),
    # dim_device
    ("dim_device", "device_id", "TEXT (PK)", "Unique device/channel identifier.", "DEV01 | Unique, NOT NULL"),
    ("dim_device", "device_type", "TEXT", "User device form factor.", "Android Phone | Title Case"),
    ("dim_device", "os_family", "TEXT", "Operating system / platform family.", "Android | NOT NULL"),
    ("dim_device", "app_channel", "TEXT", "Initiation channel for the UPI payment.", "Native UPI App | NOT NULL"),
    # fact_transactions
    ("fact_transactions", "transaction_id", "TEXT (PK)", "Unique payment attempt identifier.", "TXN000001 | Unique, NOT NULL"),
    ("fact_transactions", "date_key", "INTEGER (FK)", "Foreign key referencing dim_date(date_key).", "20251022 | Must exist in dim_date"),
    ("fact_transactions", "region_id", "TEXT (FK)", "Foreign key referencing dim_region(region_id).", "REG01 | Missing imputed with mode"),
    ("fact_transactions", "category_id", "TEXT (FK)", "Foreign key referencing dim_merchant_category(category_id).", "CAT07 | Must exist in dimension"),
    ("fact_transactions", "bank_id", "TEXT (FK)", "Foreign key referencing dim_bank(bank_id).", "BNK04 | Must exist in dimension"),
    ("fact_transactions", "device_id", "TEXT (FK)", "Foreign key referencing dim_device(device_id).", "DEV01 | Must exist in dimension"),
    ("fact_transactions", "txn_hour", "INTEGER", "Hour of day (24-hour clock) when payment occurred.", "19 | BETWEEN 0 AND 23"),
    ("fact_transactions", "txn_type", "TEXT", "UPI transaction type.", "P2M | IN ('P2M','P2P','BillPay','AutoPay')"),
    ("fact_transactions", "amount_inr", "REAL", "Transaction amount in Indian Rupees (INR).", "1249.50 | > 0; rounded to 2 decimals"),
    ("fact_transactions", "status", "TEXT", "Final outcome of the transaction attempt.", "FAILED | IN ('SUCCESS','FAILED','TIMEOUT','PENDING')"),
    ("fact_transactions", "failure_reason", "TEXT", "Root cause code for non-SUCCESS transactions.", "NETWORK_TIMEOUT | 'NONE' if SUCCESS"),
    ("fact_transactions", "response_time_ms", "INTEGER", "End-to-end payment gateway latency in ms.", "1450 | > 0 milliseconds"),
    ("fact_transactions", "fraud_risk_score", "REAL", "Model-assigned risk score on a 0-100 scale.", "81.4 | BETWEEN 0 AND 100"),
    ("fact_transactions", "is_fraud_flagged", "INTEGER", "Binary flag indicating suspicious/fraud alert.", "1 = Flagged, 0 = Normal"),
    ("fact_transactions", "is_recovered_retry", "INTEGER", "Binary flag if an issue txn succeeded on retry.", "1 = Recovered, 0 = Not recovered"),
]


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "Data Dictionary"

    headers = ["table", "column", "type", "description", "example/rule"]
    ws.append(headers)

    header_fill = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11, name="Calibri")
    alt_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    thin = Side(border_style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    ws.row_dimensions[1].height = 24

    for r_idx, row in enumerate(ROWS, start=2):
        ws.append(list(row))
        is_alt = r_idx % 2 == 1
        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            if is_alt:
                cell.fill = alt_fill
            cell.font = Font(name="Calibri", size=10, bold=(c_idx == 1))
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.border = border
        ws.row_dimensions[r_idx].height = 20

    col_widths = [24, 22, 18, 54, 38]
    for i, w in enumerate(col_widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:E{len(ROWS) + 1}"

    # Add a concise Summary sheet noting row counts & star schema grain
    ws2 = wb.create_sheet(title="Schema Overview")
    overview_headers = ["table", "role", "primary_key", "expected_rows", "grain_description"]
    ws2.append(overview_headers)
    for col_idx in range(1, len(overview_headers) + 1):
        cell = ws2.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border

    overview_rows = [
        ("dim_date", "Dimension", "date_key", 365, "One row per calendar day in 2025."),
        ("dim_region", "Dimension", "region_id", 8, "One row per geographic city/metro cluster."),
        ("dim_merchant_category", "Dimension", "category_id", 8, "One row per merchant business category."),
        ("dim_bank", "Dimension", "bank_id", 16, "One row per issuing/PSP bank (Public, Private, Payments, Small Finance)."),
        ("dim_device", "Dimension", "device_id", 6, "One row per device & UPI channel combination."),
        ("fact_transactions", "Fact", "transaction_id", 12000, "One row per unique UPI/digital payment attempt."),
    ]
    for r_idx, row in enumerate(overview_rows, start=2):
        ws2.append(list(row))
        for c_idx in range(1, len(overview_headers) + 1):
            cell = ws2.cell(row=r_idx, column=c_idx)
            cell.font = Font(name="Calibri", size=10, bold=(c_idx == 1))
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.border = border
    for i, w in enumerate([24, 14, 18, 16, 48], start=1):
        ws2.column_dimensions[get_column_letter(i)].width = w
    ws2.freeze_panes = "A2"

    wb.save(OUT_PATH)
    print(f"Saved data dictionary: {OUT_PATH} ({len(ROWS)} column definitions)")


if __name__ == "__main__":
    main()
