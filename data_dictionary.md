# BlueStock MF Analytics - Data dictionary

Database `bluestock_mf.db` (SQLite star schema, see `sql/schema.sql`). Cleaned CSVs are in `data/processed/`, raw sources in `data/raw/` (renamed copies of the 10 provided files). Built by `clean_data.py` -> `load_db.py`. The cleaned CSVs have the same columns as these tables, except that their original ISO date column (`date`, `month`, `transaction_date`, `portfolio_date`) is replaced in the DB by `date_key`, and `scheme_performance.csv` also carries the descriptive scheme columns that live in `dim_fund`. Units: 1 lakh = 100,000; 1 crore = 10,000,000.

Star layout: `dim_fund` and `dim_date` are the dimensions. `fact_nav`, `fact_transactions`, `fact_performance` and `fact_aum` are the core facts; the other five facts share the same dimensions.

Note: the provided data looks synthetic, so treat values as illustrative.

## dim_fund

Scheme master: one row per AMFI scheme code.

- **Source:** `01_fund_master.csv -> fund_master.csv`
- **Primary key:** amfi_code
- **Rows:** 40

| column | type | key | definition |
|---|---|---|---|
| amfi_code | INTEGER | PK | AMFI scheme code, 6-digit unique identifier assigned by AMFI. PK of dim_fund; FK in fact tables. |
| fund_house | TEXT NOT NULL |  | Asset Management Company (AMC) name, e.g. 'SBI Mutual Fund'. |
| scheme_name | TEXT NOT NULL |  | Full scheme name including plan and option. |
| category | TEXT NOT NULL |  | dim_fund: asset class (Equity/Debt). fact_category_inflows: SEBI sub-category (Large Cap, Liquid, ...). |
| sub_category | TEXT NOT NULL |  | SEBI scheme sub-category (Large Cap, Mid Cap, Liquid, Gilt, ...). |
| plan | TEXT NOT NULL |  | 'Direct' (bought from AMC, no distributor commission) or 'Regular' (via distributor). |
| launch_date | TEXT |  | Scheme launch / NFO allotment date (ISO). |
| benchmark | TEXT |  | Benchmark index declared in the scheme information document. |
| expense_ratio_pct | REAL |  | Total Expense Ratio (TER), % of AUM charged annually. Valid range 0.1-2.5 %. |
| exit_load_pct | REAL |  | Exit load % charged on redemption within the lock period. |
| min_sip_amount | INTEGER |  | Minimum SIP instalment, INR. |
| min_lumpsum_amount | INTEGER |  | Minimum one-time purchase, INR. |
| fund_manager | TEXT |  | Lead fund manager name. |
| risk_category | TEXT |  | SEBI riskometer level (Low ... Very High). |
| sebi_category_code | TEXT |  | Internal SEBI category code from the source file. |
| expense_ratio_out_of_range | INTEGER NOT NULL |  | Cleaning flag: 1 if expense ratio is outside 0.1-2.5 %. |

## dim_date

Calendar dimension, one row per day 2022-01-01 to 2026-05-31.

- **Source:** `generated in load_db.py`
- **Primary key:** date_key
- **Rows:** 1,612

| column | type | key | definition |
|---|---|---|---|
| date_key | INTEGER | PK | Date as integer YYYYMMDD. FK to dim_date. Monthly data uses the 1st of the month; snapshots use the snapshot date. |
| full_date | TEXT NOT NULL |  | Calendar date, ISO YYYY-MM-DD. |
| year | INTEGER NOT NULL |  | Calendar year. |
| quarter | INTEGER NOT NULL |  | Calendar quarter 1-4. |
| month | INTEGER NOT NULL |  | Month number 1-12. |
| month_name | TEXT NOT NULL |  | Month name (January ...). |
| year_month | TEXT NOT NULL |  | YYYY-MM, handy for monthly grouping. |
| day | INTEGER NOT NULL |  | Day of month. |
| day_of_week | INTEGER NOT NULL |  | 0 = Monday ... 6 = Sunday. |
| day_name | TEXT NOT NULL |  | Weekday name. |
| is_weekend | INTEGER NOT NULL |  | 1 for Saturday/Sunday. |
| is_month_end | INTEGER NOT NULL |  | 1 on the last day of the month. |
| fiscal_year | TEXT NOT NULL |  | Indian financial year (April-March), e.g. FY2024-25. |

## fact_nav

Daily NAV per scheme on a calendar-day grid; weekends/holidays forward-filled.

- **Source:** `02_nav_history.csv -> nav_history.csv`
- **Primary key:** amfi_code + date_key
- **Rows:** 64,320

| column | type | key | definition |
|---|---|---|---|
| amfi_code | INTEGER NOT NULL | PK, FK -> dim_fund.amfi_code | AMFI scheme code, 6-digit unique identifier assigned by AMFI. PK of dim_fund; FK in fact tables. |
| date_key | INTEGER NOT NULL | PK, FK -> dim_date.date_key | Date as integer YYYYMMDD. FK to dim_date. Monthly data uses the 1st of the month; snapshots use the snapshot date. |
| nav | REAL NOT NULL |  | Net Asset Value per unit, INR. Validated > 0. |
| is_trading_day | INTEGER NOT NULL |  | 1 = NAV published that day (source row); 0 = weekend/holiday, NAV forward-filled. |
| daily_return_pct | REAL |  | Percent change vs the previous row of the same series. NULL on the first day. |

## fact_aum

Industry AUM per fund house at irregular snapshot dates.

- **Source:** `03_aum_by_fund_house.csv -> aum_by_fund_house.csv`
- **Primary key:** date_key + fund_house
- **Rows:** 90

| column | type | key | definition |
|---|---|---|---|
| date_key | INTEGER NOT NULL | PK, FK -> dim_date.date_key | Date as integer YYYYMMDD. FK to dim_date. Monthly data uses the 1st of the month; snapshots use the snapshot date. |
| fund_house | TEXT NOT NULL | PK | Asset Management Company (AMC) name, e.g. 'SBI Mutual Fund'. |
| aum_lakh_crore | REAL NOT NULL |  | Assets under management, INR lakh crore (1 lakh crore = 100,000 crore). |
| aum_crore | REAL NOT NULL |  | Assets under management, INR crore (1 crore = 10 million). |
| num_schemes | INTEGER |  | Number of schemes the AMC runs at the snapshot. |
| aum_unit_mismatch | INTEGER NOT NULL |  | Flag: 1 if aum_crore != aum_lakh_crore x 100,000. |
| aum_unchanged_vs_prev | INTEGER NOT NULL |  | Flag: 1 if AUM is identical to the AMC's previous snapshot (stale data). |

## fact_sip_inflows

Industry-wide monthly SIP statistics.

- **Source:** `04_monthly_sip_inflows.csv -> monthly_sip_inflows.csv`
- **Primary key:** date_key (1st of month)
- **Rows:** 48

| column | type | key | definition |
|---|---|---|---|
| date_key | INTEGER | PK, FK -> dim_date.date_key | Date as integer YYYYMMDD. FK to dim_date. Monthly data uses the 1st of the month; snapshots use the snapshot date. |
| sip_inflow_crore | REAL NOT NULL |  | Total monthly SIP contributions across the industry, INR crore. |
| active_sip_accounts_crore | REAL |  | Live SIP accounts, crore (10 million). |
| new_sip_accounts_lakh | REAL |  | SIP accounts registered that month, lakh (100,000). |
| sip_aum_lakh_crore | REAL |  | AUM attributable to SIPs, INR lakh crore. |
| yoy_growth_pct | REAL |  | Reported year-over-year growth of SIP inflow, %. NULL for 2022 (no prior year). |
| yoy_growth_pct_calc | REAL |  | YoY growth recomputed in cleaning: inflow / inflow 12 months earlier - 1. |
| flag_new_accounts_outlier | INTEGER NOT NULL |  | Flag: new SIP accounts > 3x the median month (2025-04 = 46.0). |
| flag_aum_jump | INTEGER NOT NULL |  | Flag: SIP AUM jumped > 20 % month-on-month. |
| flag_repeated_inflow | INTEGER NOT NULL |  | Flag: SIP inflow identical to the previous month. |

## fact_category_inflows

Monthly net inflows by SEBI fund category.

- **Source:** `05_category_inflows.csv -> category_inflows.csv`
- **Primary key:** date_key + category
- **Rows:** 144

| column | type | key | definition |
|---|---|---|---|
| date_key | INTEGER NOT NULL | PK, FK -> dim_date.date_key | Date as integer YYYYMMDD. FK to dim_date. Monthly data uses the 1st of the month; snapshots use the snapshot date. |
| category | TEXT NOT NULL | PK | dim_fund: asset class (Equity/Debt). fact_category_inflows: SEBI sub-category (Large Cap, Liquid, ...). |
| net_inflow_crore | REAL NOT NULL |  | Net inflow (purchases - redemptions) for the category, INR crore. Negative = outflow. |

## fact_folio_count

Industry folio counts by asset class.

- **Source:** `06_industry_folio_count.csv -> industry_folio_count.csv`
- **Primary key:** date_key (1st of month)
- **Rows:** 21

| column | type | key | definition |
|---|---|---|---|
| date_key | INTEGER | PK, FK -> dim_date.date_key | Date as integer YYYYMMDD. FK to dim_date. Monthly data uses the 1st of the month; snapshots use the snapshot date. |
| total_folios_crore | REAL NOT NULL |  | Total investor folios (accounts), crore. |
| equity_folios_crore | REAL |  | Equity scheme folios, crore. |
| debt_folios_crore | REAL |  | Debt scheme folios, crore. |
| hybrid_folios_crore | REAL |  | Hybrid scheme folios, crore. |
| others_folios_crore | REAL |  | Other (ETF/FoF/index) folios, crore. |
| flag_components_mismatch | INTEGER NOT NULL |  | Flag: segment folios don't sum to the total (tolerance 0.05 cr). |

## fact_performance

Point-in-time risk/return metrics per scheme, with anomaly flags.

- **Source:** `07_scheme_performance.csv -> scheme_performance.csv`
- **Primary key:** amfi_code
- **Rows:** 40

| column | type | key | definition |
|---|---|---|---|
| amfi_code | INTEGER | PK, FK -> dim_fund.amfi_code | AMFI scheme code, 6-digit unique identifier assigned by AMFI. PK of dim_fund; FK in fact tables. |
| return_1yr_pct | REAL |  | Trailing 1-year return, %. |
| return_3yr_pct | REAL |  | Trailing 3-year annualised (CAGR) return, %. |
| return_5yr_pct | REAL |  | Trailing 5-year annualised (CAGR) return, %. |
| benchmark_3yr_pct | REAL |  | Benchmark's 3-year annualised return, %. |
| alpha | REAL |  | Jensen's alpha: excess return over what beta predicts, % p.a. |
| beta | REAL |  | Sensitivity to benchmark moves (1 = moves with market). |
| sharpe_ratio | REAL |  | (Return - risk-free rate) / standard deviation. Higher is better. |
| sortino_ratio | REAL |  | Like Sharpe but divides by downside deviation only. |
| std_dev_ann_pct | REAL |  | Annualised standard deviation of returns, % (volatility). |
| max_drawdown_pct | REAL |  | Largest peak-to-trough fall, % (negative). |
| aum_crore | REAL |  | Assets under management, INR crore (1 crore = 10 million). |
| expense_ratio_pct | REAL |  | Total Expense Ratio (TER), % of AUM charged annually. Valid range 0.1-2.5 %. |
| morningstar_rating | INTEGER |  | Morningstar star rating 1-5. |
| risk_grade | TEXT |  | Risk grade label from the source (matches risk_category). |
| expense_ratio_in_range | INTEGER NOT NULL |  | Flag: 1 if expense ratio within 0.1-2.5 %. |
| is_anomaly | INTEGER NOT NULL |  | 1 if any anomaly rule fired for the scheme (row kept, not dropped). |
| anomaly_flags | TEXT |  | Semicolon-separated rule names that fired, e.g. 'sharpe_gt_3;sortino_gt_5'. NULL if none. |

## fact_transactions

Individual investor transactions (Jan 2024 - May 2025).

- **Source:** `08_investor_transactions.csv -> investor_transactions.csv`
- **Primary key:** transaction_id
- **Rows:** 32,778

| column | type | key | definition |
|---|---|---|---|
| transaction_id | INTEGER | PK | Surrogate key assigned in cleaning (sorted by date, investor, scheme). |
| investor_id | TEXT NOT NULL |  | Anonymised investor identifier (INVnnnnnn). |
| date_key | INTEGER NOT NULL | FK -> dim_date.date_key | Date as integer YYYYMMDD. FK to dim_date. Monthly data uses the 1st of the month; snapshots use the snapshot date. |
| amfi_code | INTEGER NOT NULL | FK -> dim_fund.amfi_code | AMFI scheme code, 6-digit unique identifier assigned by AMFI. PK of dim_fund; FK in fact tables. |
| transaction_type | TEXT NOT NULL |  | Standardised to SIP, Lumpsum or Redemption. |
| amount_inr | REAL NOT NULL |  | Transaction amount, INR. Validated > 0. |
| signed_amount_inr | REAL NOT NULL |  | amount_inr, negative for Redemption. Sum = net flow. |
| state | TEXT |  | Investor's Indian state. |
| city | TEXT |  | Investor's city. |
| city_tier | TEXT |  | AMFI city classification: T30 = top 30 cities, B30 = beyond top 30. |
| age_group | TEXT |  | Investor age band (18-25 ... 56+). |
| gender | TEXT |  | Investor gender. |
| annual_income_lakh | REAL |  | Investor's annual income, INR lakh. |
| payment_mode | TEXT |  | UPI, Net Banking, Cheque or Mandate (auto-debit). |
| kyc_status | TEXT NOT NULL |  | Know-Your-Customer status. Enum: Verified, Pending, Rejected; invalid values -> Unknown. |

## fact_holdings

Top stock holdings per equity scheme at the portfolio date.

- **Source:** `09_portfolio_holdings.csv -> portfolio_holdings.csv`
- **Primary key:** amfi_code + date_key + stock_symbol
- **Rows:** 322

| column | type | key | definition |
|---|---|---|---|
| amfi_code | INTEGER NOT NULL | PK, FK -> dim_fund.amfi_code | AMFI scheme code, 6-digit unique identifier assigned by AMFI. PK of dim_fund; FK in fact tables. |
| date_key | INTEGER NOT NULL | PK, FK -> dim_date.date_key | Date as integer YYYYMMDD. FK to dim_date. Monthly data uses the 1st of the month; snapshots use the snapshot date. |
| stock_symbol | TEXT NOT NULL | PK | NSE ticker of the holding. |
| stock_name | TEXT |  | Company name. |
| sector | TEXT |  | Sector classification of the stock. |
| weight_pct | REAL |  | Share of the scheme's portfolio in this stock, %. |
| market_value_cr | REAL |  | Market value of the holding, INR crore. |
| current_price_inr | REAL |  | Stock price, INR. Unreliable: differs across schemes for the same stock. |
| flag_weight_over_10pct | INTEGER NOT NULL |  | Flag: weight > 10 % (SEBI single-stock limit for most equity schemes). |
| flag_price_inconsistent | INTEGER NOT NULL |  | Flag: same stock's price differs > 1.5x across schemes. |

## fact_benchmark

Daily closing values of benchmark indices.

- **Source:** `10_benchmark_indices.csv -> benchmark_indices.csv`
- **Primary key:** index_name + date_key
- **Rows:** 8,050

| column | type | key | definition |
|---|---|---|---|
| index_name | TEXT NOT NULL | PK | Benchmark index id: NIFTY50, NIFTY100, NIFTY_MIDCAP150, BSE_SMALLCAP, NIFTY500, CRISIL_LIQUID, CRISIL_GILT. |
| date_key | INTEGER NOT NULL | PK, FK -> dim_date.date_key | Date as integer YYYYMMDD. FK to dim_date. Monthly data uses the 1st of the month; snapshots use the snapshot date. |
| close_value | REAL NOT NULL |  | Index closing value. Validated > 0. |
| daily_return_pct | REAL |  | Percent change vs the previous row of the same series. NULL on the first day. |
