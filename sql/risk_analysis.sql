-- ============================================================================
-- BankPulse: Risk Analysis (Q10 - Q13)
-- measuring fraud rates, testing how well the existing rule (is_flagged_fraud) performs, 
-- and grouping transactions into amount risk tiers.
-- ============================================================================

-- Q10 — Overall Fraud Summary: 
-- Return total transactions, total fraud count (SUM(is_fraud)), overall 
-- fraud rate % (ROUND(100.0 * SUM(is_fraud) / NULLIF(COUNT(*), 0), 4)), 
-- total fraud value (SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END)), 
-- and share of total value that is fraudulent.

select * from fact_transactions
select count(transaction_id) as total_transactions,
sum(is_fraud) as total_fraud_count,
ROUND(100.0 * SUM(is_fraud) / NULLIF(COUNT(*), 0), 3) as fraud_rate_percent,
sum(case 
when is_fraud = 1 then amount
else 0 end) as total_fraud_value,
ROUND(
    100.0 * SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END)
    / NULLIF(SUM(amount), 0),3)
	AS fraudulent
from fact_transactions

-- Q11 — Fraud Rate by Transaction Type:
-- Join fact_transactions with dim_transaction_type. For each transaction_type, 
-- return total_transactions, fraud_count, fraud_rate_pct, and fraud_amount, ordered by fraud_count DESC

select d.transaction_type,
count (f.transaction_id) as total_transactions,
sum(f.is_fraud) as  fraud_count,
round(100.0 * sum(f.is_fraud)/nullif(count(*),0),3) as fraude_rate_pct,
sum (case when f.is_fraud = 1 then amount else 0 end)
from fact_transactions f join dim_transaction_type d
on f.type_key = d.type_key
group by d.transaction_type
order by fraud_count

-- Q12 — Existing Rule (is_flagged_fraud) vs. Actual Fraud (is_fraud): Group by is_fraud 
-- and is_flagged_fraud and return COUNT(*) and SUM(amount)—this builds a SQL confusion matrix 
-- showing how many frauds the existing rule caught vs. missed.

SELECT
    is_fraud,
    is_flagged_fraud,
    COUNT(*) AS transaction_count,
    SUM(amount) AS total_amount
FROM fact_transactions
GROUP BY is_fraud, is_flagged_fraud
ORDER BY is_fraud DESC, is_flagged_fraud DESC;

-- Q13 — Fraud Rate by Amount Bucket (CASE WHEN): Use CASE WHEN to group amount into 4 buckets:
-- < 1,000 ('Small (<1K)') 1,000 to < 50,000 ('Medium (1K-50K)') 50,000 to < 200,000 ('Large (50K-200K)')
-- >= 200,000 ('Very Large (200K+)') For each bucket, return transaction_count, fraud_count, and fraud_rate_pct.

select 
case
   when amount < 1000 then 'small'
   when amount < 50000 THEN 'Medium (1K-50K)'
   when amount < 200000 THEN 'Large (50K-200K)'
   else 'Very Large'
   end as group_amount,
count (*) as transaction_count,
sum(is_fraud) as fraud_count,
round (100.0 * sum(is_fraud)/nullif(count(*),0),3) as fraud_rate_pct
from fact_transactions 
group by group_amount
order by fraud_rate_pct










