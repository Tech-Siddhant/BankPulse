-- ============================================================================
-- BankPulse: Data Quality Audit & Reconciliation Checks (Q14 - Q16)
-- ============================================================================

select * from data_quality_log

-- Q14: View all Python data-quality validation rules logged in PostgreSQL
SELECT
    rule_id,
    rule_name,
    total_rows,
    failed_rows,
    passed_rows,
    status
FROM data_quality_log
ORDER BY rule_id;


-- Q15: Reconciliation check — verify total rows and total value loaded into fact_transactions
SELECT
    COUNT(*) AS loaded_rows,
    COUNT(DISTINCT transaction_id) AS unique_transaction_ids,
    SUM(amount) AS total_loaded_amount,
    SUM(is_fraud) AS total_fraud_rows
FROM fact_transactions;


-- Q16: Referential integrity check — confirm zero orphan foreign keys (should return 0 rows)
SELECT
    COUNT(*) AS orphan_rows
FROM fact_transactions AS f
LEFT JOIN dim_date AS d ON f.date_key = d.date_key
LEFT JOIN dim_transaction_type AS t ON f.type_key = t.type_key
LEFT JOIN dim_account AS src ON f.source_account_key = src.account_key
LEFT JOIN dim_account AS dest ON f.destination_account_key = dest.account_key
WHERE d.date_key IS NULL
   OR t.type_key IS NULL
   OR src.account_key IS NULL
   OR dest.account_key IS NULL;