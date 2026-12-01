-- ============================================================================
-- BankPulse Star Schema (PostgreSQL)
-- Stores cleaned PaySim transactions in normalized dimension and fact tables
-- ============================================================================

-- Time dimension derived from PaySim hourly simulation steps (1 to 743)
CREATE TABLE dim_date (
    date_key INT PRIMARY KEY,
    transaction_hour INT NOT NULL,
    transaction_day INT NOT NULL
);

-- Lookup table for the 5 valid transaction categories
CREATE TABLE dim_transaction_type (
    type_key SERIAL PRIMARY KEY,
    transaction_type VARCHAR(20) NOT NULL UNIQUE
);

-- Role-playing account dimension used for both senders and receivers ('C' or 'M')
CREATE TABLE dim_account (
    account_key SERIAL PRIMARY KEY,
    account_id VARCHAR(30) NOT NULL UNIQUE,
    account_prefix CHAR(1) NOT NULL
);

-- Central fact table holding transaction amounts, fraud flags, and foreign keys
CREATE TABLE fact_transactions (
    transaction_id VARCHAR(20) PRIMARY KEY,
    date_key INT NOT NULL REFERENCES dim_date(date_key),
    type_key INT NOT NULL REFERENCES dim_transaction_type(type_key),
    source_account_key INT NOT NULL REFERENCES dim_account(account_key),
    destination_account_key INT NOT NULL REFERENCES dim_account(account_key),
    amount NUMERIC(15, 2) NOT NULL CHECK (amount >= 0),
    log_amount DOUBLE PRECISION NOT NULL,
    is_fraud SMALLINT NOT NULL CHECK (is_fraud IN (0, 1)),
    is_flagged_fraud SMALLINT NOT NULL CHECK (is_flagged_fraud IN (0, 1))
);

-- Audit table recording Python validation rule pass/fail counts
CREATE TABLE data_quality_log (
    rule_id SERIAL PRIMARY KEY,
    rule_name VARCHAR(50) NOT NULL,
    total_rows INT NOT NULL,
    failed_rows INT NOT NULL,
    passed_rows INT NOT NULL,
    status VARCHAR(10) NOT NULL,
    checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes on foreign keys and fraud flag to speed up JOIN and WHERE queries
CREATE INDEX idx_fact_date_key ON fact_transactions(date_key);
CREATE INDEX idx_fact_type_key ON fact_transactions(type_key);
CREATE INDEX idx_fact_source_account ON fact_transactions(source_account_key);
CREATE INDEX idx_fact_is_fraud ON fact_transactions(is_fraud);