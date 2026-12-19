# Star Schema ER Diagram & draw.io Guide

## Visual Diagram (Mermaid)

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_TRANSACTIONS : "date_key"
    DIM_REGION ||--o{ FACT_TRANSACTIONS : "region_id"
    DIM_MERCHANT_CATEGORY ||--o{ FACT_TRANSACTIONS : "category_id"
    DIM_BANK ||--o{ FACT_TRANSACTIONS : "bank_id"
    DIM_DEVICE ||--o{ FACT_TRANSACTIONS : "device_id"

    DIM_DATE {
        int date_key PK
        text full_date UK
        int year
        text quarter
        int month
        text month_name
        text year_month
        text day_of_week
        int is_weekend
        int is_salary_week
    }

    DIM_REGION {
        text region_id PK
        text region_name
        text state
        text zone
        text tier
    }

    DIM_MERCHANT_CATEGORY {
        text category_id PK
        text category_name UK
        text risk_tier
        text avg_ticket_band
    }

    DIM_BANK {
        text bank_id PK
        text bank_name UK
        text bank_type
        text upi_handle
    }

    DIM_DEVICE {
        text device_id PK
        text device_type
        text os_family
        text app_channel
    }

    FACT_TRANSACTIONS {
        text transaction_id PK
        int date_key FK
        text region_id FK
        text category_id FK
        text bank_id FK
        text device_id FK
        int txn_hour
        text txn_type
        real amount_inr
        text status
        text failure_reason
        int response_time_ms
        real fraud_risk_score
        int is_fraud_flagged
        int is_recovered_retry
    }
```

## How to Draw This in draw.io (5 Minutes)
1. Open [draw.io](https://app.diagrams.net/) and choose **Blank Diagram**.
2. In the left panel, open **Entity Relation** shapes.
3. Drag 1 **Table** shape into the center and name it `fact_transactions` (color header dark blue `#1F4E79`). Add the 15 columns listed above, marking `transaction_id` as **PK** and the 5 dimension IDs as **FK**.
4. Drag 5 **Table** shapes around it (color headers teal `#2E75B6`):
   - Top-left: `dim_date`
   - Top-right: `dim_region`
   - Bottom-left: `dim_merchant_category`
   - Bottom-center: `dim_bank`
   - Bottom-right: `dim_device`
5. Connect each dimension's **PK** to its matching **FK** in `fact_transactions` using **Crow's Foot** connectors (`1` on dimension side, `0..N` on fact side).
6. Export as **PNG** (`docs/ER_Diagram.png`) for your final report and presentation.

## Oracle Migration Summary (vs. SQLite)
| Item | SQLite | Oracle |
|---|---|---|
| Text / String | `TEXT` | `VARCHAR2(n)` |
| Integer / Flag | `INTEGER` | `NUMBER(10)` / `NUMBER(1)` |
| Decimal / Currency | `REAL` | `NUMBER(12, 2)` / `NUMBER(5, 1)` |
| Foreign Keys | `PRAGMA foreign_keys = ON;` | Enabled automatically by default |
| Row Limit (`q7`) | `LIMIT 12` | `FETCH FIRST 12 ROWS ONLY` |
