-- =====================================================================
-- BlueStock MF Analytics - 10 analytical queries (Day 2)
-- Database: bluestock_mf.db   Run all: python run_queries.py
-- Each query starts with a "-- Qn:" header line used by the runner.
-- =====================================================================

-- Q1: Top 5 funds by AUM (scheme level, latest performance snapshot)
SELECT f.amfi_code,
       f.scheme_name,
       f.fund_house,
       f.sub_category,
       f.plan,
       p.aum_crore
FROM fact_performance p
JOIN dim_fund f ON f.amfi_code = p.amfi_code
ORDER BY p.aum_crore DESC
LIMIT 5;

-- Q2: Average NAV per month for each fund (trading days only, forward-filled days excluded)
SELECT f.scheme_name,
       d.year_month,
       ROUND(AVG(n.nav), 4) AS avg_nav,
       COUNT(*)             AS trading_days
FROM fact_nav n
JOIN dim_date d ON d.date_key = n.date_key
JOIN dim_fund f ON f.amfi_code = n.amfi_code
WHERE n.is_trading_day = 1
GROUP BY f.scheme_name, d.year_month
ORDER BY f.scheme_name, d.year_month;

-- Q3: SIP inflow year-over-year growth (computed with a self-join vs the reported column)
SELECT d.year_month,
       cur.sip_inflow_crore,
       prev.sip_inflow_crore                                              AS sip_inflow_prev_year,
       ROUND((cur.sip_inflow_crore * 1.0 / prev.sip_inflow_crore - 1) * 100, 2) AS yoy_growth_pct_sql,
       cur.yoy_growth_pct                                                 AS yoy_growth_pct_reported
FROM fact_sip_inflows cur
JOIN dim_date d ON d.date_key = cur.date_key
LEFT JOIN fact_sip_inflows prev ON prev.date_key = cur.date_key - 10000
ORDER BY d.year_month;

-- Q4: Transactions by state (count, gross purchases, redemptions, net flow)
SELECT state,
       COUNT(*)                                                             AS txn_count,
       COUNT(DISTINCT investor_id)                                          AS investors,
       ROUND(SUM(CASE WHEN transaction_type <> 'Redemption' THEN amount_inr END) / 1e7, 2) AS gross_purchase_cr,
       ROUND(SUM(CASE WHEN transaction_type =  'Redemption' THEN amount_inr END) / 1e7, 2) AS redemption_cr,
       ROUND(SUM(signed_amount_inr) / 1e7, 2)                               AS net_flow_cr
FROM fact_transactions
GROUP BY state
ORDER BY txn_count DESC;

-- Q5: Funds with expense ratio below 1 %
SELECT f.amfi_code,
       f.scheme_name,
       f.sub_category,
       f.plan,
       f.expense_ratio_pct,
       p.return_3yr_pct
FROM dim_fund f
JOIN fact_performance p ON p.amfi_code = f.amfi_code
WHERE f.expense_ratio_pct < 1
ORDER BY f.expense_ratio_pct;

-- Q6: Direct vs Regular plan of the same fund - expense ratio and 3-year return gap
WITH base AS (
    SELECT f.amfi_code, f.plan, f.fund_house, f.sub_category, f.expense_ratio_pct, p.return_3yr_pct,
           TRIM(SUBSTR(f.scheme_name, 1, INSTR(f.scheme_name, ' - ') - 1)) AS fund_name
    FROM dim_fund f JOIN fact_performance p ON p.amfi_code = f.amfi_code
)
SELECT r.fund_name,
       r.expense_ratio_pct                              AS regular_expense_pct,
       d.expense_ratio_pct                              AS direct_expense_pct,
       ROUND(r.expense_ratio_pct - d.expense_ratio_pct, 2) AS expense_saving_pct,
       r.return_3yr_pct                                 AS regular_3yr_pct,
       d.return_3yr_pct                                 AS direct_3yr_pct,
       ROUND(d.return_3yr_pct - r.return_3yr_pct, 2)    AS direct_return_edge_pct
FROM base r
JOIN base d ON d.fund_name = r.fund_name AND r.plan = 'Regular' AND d.plan = 'Direct'
ORDER BY expense_saving_pct DESC;

-- Q7: Fund house AUM - latest snapshot, market share and growth since first snapshot
WITH snap AS (
    SELECT fund_house, date_key, aum_crore,
           ROW_NUMBER() OVER (PARTITION BY fund_house ORDER BY date_key DESC) AS rn_last,
           ROW_NUMBER() OVER (PARTITION BY fund_house ORDER BY date_key ASC)  AS rn_first
    FROM fact_aum
)
SELECT l.fund_house,
       l.aum_crore                                                     AS latest_aum_crore,
       ROUND(100.0 * l.aum_crore / SUM(l.aum_crore) OVER (), 2)        AS market_share_pct,
       f.aum_crore                                                     AS first_aum_crore,
       ROUND((l.aum_crore * 1.0 / f.aum_crore - 1) * 100, 1)           AS growth_pct
FROM snap l
JOIN snap f ON f.fund_house = l.fund_house AND f.rn_first = 1
WHERE l.rn_last = 1
ORDER BY latest_aum_crore DESC;

-- Q8: Monthly investor flows by transaction type with running net flow
SELECT d.year_month,
       ROUND(SUM(CASE WHEN t.transaction_type = 'SIP'        THEN t.amount_inr END) / 1e7, 2) AS sip_cr,
       ROUND(SUM(CASE WHEN t.transaction_type = 'Lumpsum'    THEN t.amount_inr END) / 1e7, 2) AS lumpsum_cr,
       ROUND(SUM(CASE WHEN t.transaction_type = 'Redemption' THEN t.amount_inr END) / 1e7, 2) AS redemption_cr,
       ROUND(SUM(t.signed_amount_inr) / 1e7, 2)                                              AS net_flow_cr,
       ROUND(SUM(SUM(t.signed_amount_inr)) OVER (ORDER BY d.year_month) / 1e7, 2)            AS cumulative_net_cr
FROM fact_transactions t
JOIN dim_date d ON d.date_key = t.date_key
GROUP BY d.year_month
ORDER BY d.year_month;

-- Q9: Best fund per sub-category by Sharpe ratio (window function), anomalies shown
WITH ranked AS (
    SELECT f.sub_category, f.scheme_name, p.sharpe_ratio, p.return_3yr_pct, p.max_drawdown_pct,
           p.anomaly_flags,
           RANK() OVER (PARTITION BY f.sub_category ORDER BY p.sharpe_ratio DESC) AS rnk
    FROM fact_performance p JOIN dim_fund f ON f.amfi_code = p.amfi_code
)
SELECT sub_category, scheme_name, sharpe_ratio, return_3yr_pct, max_drawdown_pct, anomaly_flags
FROM ranked
WHERE rnk = 1
ORDER BY sharpe_ratio DESC;

-- Q10: Trailing 1-year NAV return per fund vs its benchmark (computed from fact_nav / fact_benchmark)
WITH bounds AS (
    SELECT MAX(date_key) AS end_key FROM fact_nav WHERE is_trading_day = 1
),
nav_ret AS (
    SELECT n_end.amfi_code,
           ROUND((n_end.nav / n_start.nav - 1) * 100, 2) AS nav_1yr_return_pct
    FROM fact_nav n_end
    JOIN bounds b ON n_end.date_key = b.end_key
    JOIN fact_nav n_start ON n_start.amfi_code = n_end.amfi_code
                         AND n_start.date_key = b.end_key - 10000
),
bench_map AS (   -- map each fund's benchmark onto the index series available (LIKE is case-insensitive)
    SELECT amfi_code,
           CASE
               WHEN benchmark LIKE 'NIFTY 50 %'            THEN 'NIFTY50'
               WHEN benchmark LIKE 'NIFTY 100 %'           THEN 'NIFTY100'
               WHEN benchmark LIKE '%Midcap 150%'          THEN 'NIFTY_MIDCAP150'
               WHEN benchmark LIKE '%Midcap 50 %'          THEN 'NIFTY_MIDCAP150'  -- closest proxy
               WHEN benchmark LIKE '%SmallCap%'            THEN 'BSE_SMALLCAP'
               WHEN benchmark LIKE 'NIFTY 500 %'           THEN 'NIFTY500'
               WHEN benchmark LIKE '%Large Midcap 250%'    THEN 'NIFTY500'         -- closest proxy
               WHEN benchmark LIKE '%Liquid%'              THEN 'CRISIL_LIQUID'
               WHEN benchmark LIKE '%Gilt%'                THEN 'CRISIL_GILT'
           END AS index_name                                -- short-term bond: no series -> NULL
    FROM dim_fund
),
bench_ret AS (
    SELECT e.index_name,
           ROUND((e.close_value / s.close_value - 1) * 100, 2) AS bench_1yr_return_pct
    FROM fact_benchmark e
    JOIN bounds b ON e.date_key = b.end_key
    JOIN fact_benchmark s ON s.index_name = e.index_name
                         AND s.date_key = (SELECT MAX(date_key) FROM fact_benchmark
                                           WHERE index_name = e.index_name AND date_key <= b.end_key - 10000)
)
SELECT f.scheme_name,
       bm.index_name                                       AS benchmark_index,
       r.nav_1yr_return_pct,
       br.bench_1yr_return_pct,
       ROUND(r.nav_1yr_return_pct - br.bench_1yr_return_pct, 2) AS excess_return_pct,
       p.return_1yr_pct                                    AS reported_1yr_pct
FROM nav_ret r
JOIN dim_fund f          ON f.amfi_code = r.amfi_code
JOIN fact_performance p  ON p.amfi_code = r.amfi_code
LEFT JOIN bench_map bm   ON bm.amfi_code = r.amfi_code
LEFT JOIN bench_ret br   ON br.index_name = bm.index_name
ORDER BY excess_return_pct DESC;
