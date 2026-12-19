-- =============================================================================
-- 7 Business Queries: UPI / Digital Payment Failures & Fraud Risk Analytics
-- Target DBMS: SQLite 3 (Oracle compatibility differences noted per query)
-- Format: Each query begins with "-- QUERY_NAME: <name>" for automated export.
-- =============================================================================

-- QUERY_NAME: q1_monthly_trend_mom
-- Business Question 1: How do volume, value, failure rate, and fraud rate change month-over-month?
-- SQL features: JOIN, GROUP BY, Window function (LAG), CTE.
-- Oracle note: ROUND(x, 2) works identically; ensure numeric division casts use 100.0 or CAST(... AS NUMBER).
WITH monthly_stats AS (
    SELECT
        d.year_month,
        COUNT(f.transaction_id) AS total_txns,
        ROUND(SUM(f.amount_inr), 2) AS total_amount_inr,
        SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END) AS failed_txns,
        ROUND(
            100.0 * SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END)
            / COUNT(f.transaction_id),
            2
        ) AS failure_rate_pct,
        SUM(f.is_fraud_flagged) AS fraud_flagged_txns,
        ROUND(100.0 * SUM(f.is_fraud_flagged) / COUNT(f.transaction_id), 2) AS fraud_rate_pct
    FROM fact_transactions f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year_month
)
SELECT
    year_month,
    total_txns,
    total_amount_inr,
    failed_txns,
    failure_rate_pct,
    ROUND(
        failure_rate_pct - LAG(failure_rate_pct, 1) OVER (ORDER BY year_month),
        2
    ) AS mom_failure_rate_change_pp,
    ROUND(
        100.0 * (total_txns - LAG(total_txns, 1) OVER (ORDER BY year_month))
        / NULLIF(LAG(total_txns, 1) OVER (ORDER BY year_month), 0),
        2
    ) AS mom_volume_growth_pct,
    fraud_flagged_txns,
    fraud_rate_pct
FROM monthly_stats
ORDER BY year_month;


-- QUERY_NAME: q2_region_performance
-- Business Question 2: Which regions have the highest failure rates and value at risk?
-- SQL features: JOIN, GROUP BY, CASE aggregation.
-- Oracle note: Identical standard ANSI SQL.
SELECT
    r.region_id,
    r.region_name,
    r.zone,
    r.tier,
    COUNT(f.transaction_id) AS total_txns,
    ROUND(SUM(f.amount_inr), 2) AS total_amount_inr,
    SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END) AS issue_txns,
    ROUND(
        100.0 * SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END)
        / COUNT(f.transaction_id),
        2
    ) AS failure_rate_pct,
    ROUND(
        SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN f.amount_inr ELSE 0 END),
        2
    ) AS failed_value_inr,
    ROUND(
        SUM(CASE WHEN f.is_fraud_flagged = 1 THEN f.amount_inr ELSE 0 END),
        2
    ) AS fraud_exposure_inr,
    ROUND(100.0 * SUM(f.is_fraud_flagged) / COUNT(f.transaction_id), 2) AS fraud_rate_pct
FROM fact_transactions f
JOIN dim_region r ON f.region_id = r.region_id
GROUP BY r.region_id, r.region_name, r.zone, r.tier
ORDER BY failure_rate_pct DESC, failed_value_inr DESC;


-- QUERY_NAME: q3_category_value_fraud
-- Business Question 3: Which merchant categories drive value and which carry the highest fraud risk?
-- SQL features: JOIN, GROUP BY, CASE.
-- Oracle note: Identical standard ANSI SQL.
SELECT
    c.category_id,
    c.category_name,
    c.risk_tier,
    COUNT(f.transaction_id) AS total_txns,
    ROUND(SUM(f.amount_inr), 2) AS total_amount_inr,
    ROUND(AVG(f.amount_inr), 2) AS avg_ticket_inr,
    SUM(f.is_fraud_flagged) AS fraud_flagged_txns,
    ROUND(100.0 * SUM(f.is_fraud_flagged) / COUNT(f.transaction_id), 2) AS fraud_rate_pct,
    ROUND(
        SUM(CASE WHEN f.is_fraud_flagged = 1 THEN f.amount_inr ELSE 0 END),
        2
    ) AS fraud_exposure_inr,
    ROUND(AVG(f.fraud_risk_score), 2) AS avg_fraud_score
FROM fact_transactions f
JOIN dim_merchant_category c ON f.category_id = c.category_id
GROUP BY c.category_id, c.category_name, c.risk_tier
ORDER BY fraud_rate_pct DESC, total_amount_inr DESC;


-- QUERY_NAME: q4_failure_root_causes
-- Business Question 4a: What are the top failure root causes, latency, and retry recovery rates?
-- SQL features: WHERE, GROUP BY, CASE.
-- Oracle note: Identical ANSI SQL.
SELECT
    f.failure_reason,
    COUNT(f.transaction_id) AS issue_txns,
    ROUND(100.0 * COUNT(f.transaction_id) / SUM(COUNT(f.transaction_id)) OVER (), 2) AS share_of_issues_pct,
    ROUND(SUM(f.amount_inr), 2) AS impacted_value_inr,
    ROUND(AVG(f.response_time_ms), 0) AS avg_response_time_ms,
    SUM(f.is_recovered_retry) AS recovered_txns,
    ROUND(100.0 * SUM(f.is_recovered_retry) / COUNT(f.transaction_id), 2) AS retry_recovery_pct
FROM fact_transactions f
WHERE f.status IN ('FAILED', 'TIMEOUT', 'PENDING')
GROUP BY f.failure_reason
ORDER BY issue_txns DESC;


-- QUERY_NAME: q5_bank_reliability
-- Business Question 4b: Which banks suffer the highest failure/timeout rates and server downtime?
-- SQL features: JOIN, GROUP BY, CASE.
-- Oracle note: Identical ANSI SQL.
SELECT
    b.bank_id,
    b.bank_name,
    b.bank_type,
    COUNT(f.transaction_id) AS total_txns,
    SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END) AS issue_txns,
    ROUND(
        100.0 * SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END)
        / COUNT(f.transaction_id),
        2
    ) AS failure_rate_pct,
    SUM(CASE WHEN f.failure_reason = 'BANK_SERVER_DOWN' THEN 1 ELSE 0 END) AS server_down_txns,
    SUM(CASE WHEN f.failure_reason = 'NETWORK_TIMEOUT' THEN 1 ELSE 0 END) AS timeout_txns,
    ROUND(AVG(f.response_time_ms), 0) AS avg_response_time_ms
FROM fact_transactions f
JOIN dim_bank b ON f.bank_id = b.bank_id
GROUP BY b.bank_id, b.bank_name, b.bank_type
ORDER BY failure_rate_pct DESC;


-- QUERY_NAME: q6_device_channel_analysis
-- Business Question 4c: How do device types and app channels compare on timeouts and fraud?
-- SQL features: JOIN, GROUP BY, CASE.
-- Oracle note: Identical ANSI SQL.
SELECT
    dv.device_id,
    dv.device_type,
    dv.os_family,
    dv.app_channel,
    COUNT(f.transaction_id) AS total_txns,
    ROUND(
        100.0 * SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END)
        / COUNT(f.transaction_id),
        2
    ) AS failure_rate_pct,
    ROUND(
        100.0 * SUM(CASE WHEN f.status = 'TIMEOUT' THEN 1 ELSE 0 END)
        / COUNT(f.transaction_id),
        2
    ) AS timeout_rate_pct,
    ROUND(100.0 * SUM(f.is_fraud_flagged) / COUNT(f.transaction_id), 2) AS fraud_rate_pct,
    ROUND(AVG(f.response_time_ms), 0) AS avg_response_time_ms
FROM fact_transactions f
JOIN dim_device dv ON f.device_id = dv.device_id
GROUP BY dv.device_id, dv.device_type, dv.os_family, dv.app_channel
ORDER BY failure_rate_pct DESC;


-- QUERY_NAME: q7_risk_segment_matrix
-- Business Question 5: Which payment segments (amount tier x time slot x bank type) show highest combined risk?
-- SQL features: JOIN, GROUP BY, multi-branch CASE expressions, HAVING.
-- Oracle note: In Oracle, replace LIMIT 12 with FETCH FIRST 12 ROWS ONLY.
SELECT
    CASE
        WHEN f.amount_inr < 500 THEN 'Micro (< Rs.500)'
        WHEN f.amount_inr < 5000 THEN 'Low (Rs.500-4,999)'
        WHEN f.amount_inr < 20000 THEN 'Medium (Rs.5k-19,999)'
        ELSE 'High (>= Rs.20,000)'
    END AS amount_tier,
    CASE
        WHEN f.txn_hour BETWEEN 0 AND 5 THEN 'Late Night (00-05)'
        WHEN f.txn_hour BETWEEN 6 AND 11 THEN 'Morning (06-11)'
        WHEN f.txn_hour BETWEEN 12 AND 17 THEN 'Afternoon (12-17)'
        ELSE 'Evening Peak (18-23)'
    END AS time_slot,
    b.bank_type,
    COUNT(f.transaction_id) AS total_txns,
    ROUND(
        100.0 * SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') THEN 1 ELSE 0 END)
        / COUNT(f.transaction_id),
        2
    ) AS failure_rate_pct,
    ROUND(100.0 * SUM(f.is_fraud_flagged) / COUNT(f.transaction_id), 2) AS fraud_rate_pct,
    ROUND(
        100.0 * SUM(CASE WHEN f.status IN ('FAILED', 'TIMEOUT', 'PENDING') OR f.is_fraud_flagged = 1 THEN 1 ELSE 0 END)
        / COUNT(f.transaction_id),
        2
    ) AS combined_risk_pct
FROM fact_transactions f
JOIN dim_bank b ON f.bank_id = b.bank_id
GROUP BY amount_tier, time_slot, b.bank_type
HAVING COUNT(f.transaction_id) >= 50
ORDER BY combined_risk_pct DESC
LIMIT 12;
