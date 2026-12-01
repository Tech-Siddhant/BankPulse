-- ============================================================================
-- BankPulse: Transaction Overview & Time-Series Analysis (Q1 - Q5)
-- ============================================================================

-- Q1: Overall transaction KPIs (count, total value, average, min, and max)
select * from fact_transactions 
select 
 count(*) as total_transaction,
 sum(amount) as total_transaction_value,
 round(AVG(amount), 2) AS avg_transaction_amount,
 min(amount) as min_amount,
 max(amount) as max_amount
 from fact_transactions 

-- Q2: Transaction volume, total value, average, and share (%) by transaction type
-- Uses SUM(COUNT(*)) OVER () to compute percentage without collapsing groups
 select 
 d.transaction_type,
 count(*) as transaction_count,
 sum(f.amount) as total_amount,
 round(avg(f.amount),2) as avg_amount,
 round(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_transactions
 from dim_transaction_type d join fact_transactions f
 on d.type_key = f.type_key
 group by d.transaction_type
 order by total_amount desc;

-- Q3: Hourly transaction volume and value (ordered from busiest to quietest hour)
select 
d.transaction_hour as transaction_hour,
count(f.transaction_id) as transaction_count,
sum(f.amount) as total_amount
from fact_transactions f join dim_date d
on d.date_key = f.date_key
group by transaction_hour
order by transaction_count desc;


-- Q4: Daily transaction trend with cumulative running total (CTE + Window Function)
with daily_total as (
select d.transaction_day,
sum (f.amount) as daily_amount
from fact_transactions f join dim_date d
on f.date_key = d.date_key
group by transaction_day
)
select 
transaction_day,
sum(daily_amount) over (order by transaction_day) as cumulative_amount
from daily_total
order by transaction_dayselect daily_amount,
lag(daily_amount) over (order by transaction_days) as prev_day_amount,
daily_amount - lag(daily_amount) over (order by transaction_days) as day_over_day_changes
from daily_total
order by transaction_days;


-- Q5: Day-over-day transaction value change using CTE + LAG() window function
with daily_total as (
select d.transaction_day,
sum (f.amount) as daily_amount
from fact_transactions f join dim_date d
on f.date_key = d.date_key
group by transaction_day
)
select daily_amount,
lag(daily_amount) over (order by transaction_day) as prev_day_amount,
daily_amount - lag(daily_amount) over (order by transaction_day) as day_over_day_changes
from daily_total
order by transaction_day;










 