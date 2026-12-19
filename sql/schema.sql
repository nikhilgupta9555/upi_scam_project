-- =============================================================================
-- Star Schema DDL: UPI / Digital Payment Failures & Fraud Risk Analytics
-- Target DBMS: SQLite 3 (with Oracle migration differences noted inline)
-- =============================================================================

-- SQLite requires enabling foreign key enforcement per connection.
-- Oracle enforces FOREIGN KEY constraints automatically by default.
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_region;
DROP TABLE IF EXISTS dim_merchant_category;
DROP TABLE IF EXISTS dim_bank;
DROP TABLE IF EXISTS dim_device;

-- -----------------------------------------------------------------------------
-- Dimension 1: dim_date
-- Oracle changes:
--   INTEGER -> NUMBER(8) for date_key, NUMBER(4)/NUMBER(2)/NUMBER(1) for flags
--   TEXT    -> VARCHAR2(20) / DATE for full_date
-- -----------------------------------------------------------------------------
CREATE TABLE dim_date (
    date_key       INTEGER PRIMARY KEY,
    full_date      TEXT    NOT NULL UNIQUE,
    year           INTEGER NOT NULL CHECK (year BETWEEN 2000 AND 2100),
    quarter        TEXT    NOT NULL CHECK (quarter IN ('Q1', 'Q2', 'Q3', 'Q4')),
    month          INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name     TEXT    NOT NULL,
    year_month     TEXT    NOT NULL,
    day_of_week    TEXT    NOT NULL,
    is_weekend     INTEGER NOT NULL CHECK (is_weekend IN (0, 1)),
    is_salary_week INTEGER NOT NULL CHECK (is_salary_week IN (0, 1))
);

-- -----------------------------------------------------------------------------
-- Dimension 2: dim_region
-- Oracle changes: TEXT -> VARCHAR2(50) (e.g., region_id VARCHAR2(10))
-- -----------------------------------------------------------------------------
CREATE TABLE dim_region (
    region_id   TEXT PRIMARY KEY,
    region_name TEXT NOT NULL,
    state       TEXT NOT NULL,
    zone        TEXT NOT NULL CHECK (zone IN ('North', 'South', 'East', 'West')),
    tier        TEXT NOT NULL CHECK (tier IN ('Tier 1', 'Tier 2', 'Tier 3'))
);

-- -----------------------------------------------------------------------------
-- Dimension 3: dim_merchant_category
-- Oracle changes: TEXT -> VARCHAR2(50)
-- -----------------------------------------------------------------------------
CREATE TABLE dim_merchant_category (
    category_id     TEXT PRIMARY KEY,
    category_name   TEXT NOT NULL UNIQUE,
    risk_tier       TEXT NOT NULL CHECK (risk_tier IN ('Low', 'Medium', 'High')),
    avg_ticket_band TEXT NOT NULL CHECK (avg_ticket_band IN ('Low', 'Medium', 'High'))
);

-- -----------------------------------------------------------------------------
-- Dimension 4: dim_bank
-- Oracle changes: TEXT -> VARCHAR2(60)
-- -----------------------------------------------------------------------------
CREATE TABLE dim_bank (
    bank_id    TEXT PRIMARY KEY,
    bank_name  TEXT NOT NULL UNIQUE,
    bank_type  TEXT NOT NULL CHECK (bank_type IN ('Private', 'Public', 'Payments', 'Small Finance')),
    upi_handle TEXT NOT NULL
);

-- -----------------------------------------------------------------------------
-- Dimension 5: dim_device
-- Oracle changes: TEXT -> VARCHAR2(50)
-- -----------------------------------------------------------------------------
CREATE TABLE dim_device (
    device_id   TEXT PRIMARY KEY,
    device_type TEXT NOT NULL,
    os_family   TEXT NOT NULL,
    app_channel TEXT NOT NULL
);

-- -----------------------------------------------------------------------------
-- Fact Table: fact_transactions
-- Grain: 1 row per unique UPI / digital payment transaction attempt.
-- Oracle changes:
--   TEXT -> VARCHAR2(30), INTEGER -> NUMBER(10), REAL -> NUMBER(12,2) / NUMBER(5,1)
--   Use ON DELETE RESTRICT (default in Oracle; omit clause in Oracle DDL)
-- -----------------------------------------------------------------------------
CREATE TABLE fact_transactions (
    transaction_id     TEXT    PRIMARY KEY,
    date_key           INTEGER NOT NULL,
    region_id          TEXT    NOT NULL,
    category_id        TEXT    NOT NULL,
    bank_id            TEXT    NOT NULL,
    device_id          TEXT    NOT NULL,
    txn_hour           INTEGER NOT NULL CHECK (txn_hour BETWEEN 0 AND 23),
    txn_type           TEXT    NOT NULL CHECK (txn_type IN ('P2M', 'P2P', 'BillPay', 'AutoPay')),
    amount_inr         REAL    NOT NULL CHECK (amount_inr > 0),
    status             TEXT    NOT NULL CHECK (status IN ('SUCCESS', 'FAILED', 'TIMEOUT', 'PENDING')),
    failure_reason     TEXT    NOT NULL CHECK (
        failure_reason IN (
            'NONE',
            'BANK_SERVER_DOWN',
            'NETWORK_TIMEOUT',
            'INSUFFICIENT_FUNDS',
            'DAILY_LIMIT_EXCEEDED',
            'INVALID_PIN',
            'TECHNICAL_DECLINE'
        )
    ),
    response_time_ms   INTEGER NOT NULL CHECK (response_time_ms > 0),
    fraud_risk_score   REAL    NOT NULL CHECK (fraud_risk_score BETWEEN 0 AND 100),
    is_fraud_flagged   INTEGER NOT NULL CHECK (is_fraud_flagged IN (0, 1)),
    is_recovered_retry INTEGER NOT NULL CHECK (is_recovered_retry IN (0, 1)),
    FOREIGN KEY (date_key)    REFERENCES dim_date(date_key),
    FOREIGN KEY (region_id)   REFERENCES dim_region(region_id),
    FOREIGN KEY (category_id) REFERENCES dim_merchant_category(category_id),
    FOREIGN KEY (bank_id)     REFERENCES dim_bank(bank_id),
    FOREIGN KEY (device_id)   REFERENCES dim_device(device_id)
);

-- Indexes to speed up star-schema JOINs and dashboard filtering
CREATE INDEX idx_fact_date     ON fact_transactions(date_key);
CREATE INDEX idx_fact_region   ON fact_transactions(region_id);
CREATE INDEX idx_fact_category ON fact_transactions(category_id);
CREATE INDEX idx_fact_bank     ON fact_transactions(bank_id);
CREATE INDEX idx_fact_device   ON fact_transactions(device_id);
CREATE INDEX idx_fact_status   ON fact_transactions(status);
