-- ============================================================================
-- BankPulse: Customer & Account Behaviour Analysis (Q6 - Q9)
-- Uses role-playing dim_account for both source (sender) and destination (receiver)
-- ============================================================================


-- Q6: — Top 10 Originating (Sender) Accounts by Total Value:
select 
a.account_id,
count(*) as transaction_count,
sum(f.amount) as total_amount
from fact_transactions f join dim_account a
on f.source_account_key = a.account_key
group by a.account_id
order by total_amount desc limit (10);

-- Q7: Rank Originating Accounts (DENSE_RANK): 
-- Using the same join and GROUP BY a.account_id, add a ranking column:

select 
a.account_id,
count(*) as transaction_count,
sum(f.amount) as total_amount,
dense_rank() over (order by sum(f.amount) desc) as value_rank
from fact_transactions f join dim_account a
on f.source_account_key = a.account_key
group by a.account_id

-- Q8: How Many Unique Active Sender vs. Receiver Accounts Exist?

select 
count (distinct source_account_key)  as unique_active_sender,
count (distinct destination_account_key) as unique_active_reciever
from fact_transactions 

-- Q9: Customer ('C') vs. Merchant ('M') Destination Breakdown (CASE WHEN):

SELECT
    CASE
        WHEN dest.account_prefix = 'C' THEN 'Customer'
        WHEN dest.account_prefix = 'M' THEN 'Merchant'
        ELSE 'Other'
    END AS destination_type,
    COUNT(*) AS transaction_count,
    SUM(f.amount) AS total_amount,
    ROUND(AVG(f.amount), 2) AS avg_amount
FROM fact_transactions AS f
JOIN dim_account AS dest
    ON f.destination_account_key = dest.account_key
GROUP BY destination_type
ORDER BY total_amount DESC;









