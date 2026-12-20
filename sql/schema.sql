-- =====================================================================
-- BlueStock MF Analytics - SQLite star schema (Day 2)
-- Core star:  dim_fund, dim_date  <-  fact_nav, fact_transactions,
--             fact_performance, fact_aum
-- Supporting facts (same dims): fact_sip_inflows, fact_category_inflows,
--             fact_folio_count, fact_holdings, fact_benchmark
-- date_key = YYYYMMDD integer. Monthly facts use the 1st of the month.
-- Load with: python load_db.py   (runs this file, then df.to_sql append)
-- =====================================================================
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_benchmark;
DROP TABLE IF EXISTS fact_holdings;
DROP TABLE IF EXISTS fact_folio_count;
DROP TABLE IF EXISTS fact_category_inflows;
DROP TABLE IF EXISTS fact_sip_inflows;
DROP TABLE IF EXISTS fact_aum;
DROP TABLE IF EXISTS fact_performance;
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS fact_nav;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_fund;

-- ---------------------------------------------------------------- dimensions
CREATE TABLE dim_fund (
    amfi_code            INTEGER PRIMARY KEY,          -- AMFI scheme code (natural key)
    fund_house           TEXT    NOT NULL,
    scheme_name          TEXT    NOT NULL,
    category             TEXT    NOT NULL,             -- Equity / Debt
    sub_category         TEXT    NOT NULL,             -- Large Cap, Liquid, ...
    plan                 TEXT    NOT NULL CHECK (plan IN ('Regular', 'Direct')),
    launch_date          TEXT,                         -- ISO YYYY-MM-DD
    benchmark            TEXT,
    expense_ratio_pct    REAL    CHECK (expense_ratio_pct BETWEEN 0 AND 5),
    exit_load_pct        REAL,
    min_sip_amount       INTEGER,
    min_lumpsum_amount   INTEGER,
    fund_manager         TEXT,
    risk_category        TEXT,
    sebi_category_code   TEXT,
    expense_ratio_out_of_range INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE dim_date (
    date_key        INTEGER PRIMARY KEY,               -- YYYYMMDD
    full_date       TEXT    NOT NULL UNIQUE,           -- ISO YYYY-MM-DD
    year            INTEGER NOT NULL,
    quarter         INTEGER NOT NULL,
    month           INTEGER NOT NULL,
    month_name      TEXT    NOT NULL,
    year_month      TEXT    NOT NULL,                  -- YYYY-MM
    day             INTEGER NOT NULL,
    day_of_week     INTEGER NOT NULL,                  -- 0 = Monday
    day_name        TEXT    NOT NULL,
    is_weekend      INTEGER NOT NULL,
    is_month_end    INTEGER NOT NULL,
    fiscal_year     TEXT    NOT NULL                   -- Indian FY, e.g. FY2024-25
);

-- ---------------------------------------------------------------- core facts
CREATE TABLE fact_nav (
    amfi_code         INTEGER NOT NULL REFERENCES dim_fund(amfi_code),
    date_key          INTEGER NOT NULL REFERENCES dim_date(date_key),
    nav               REAL    NOT NULL CHECK (nav > 0),
    is_trading_day    INTEGER NOT NULL,                -- 0 = forward-filled weekend/holiday
    daily_return_pct  REAL,
    PRIMARY KEY (amfi_code, date_key)
);

CREATE TABLE fact_transactions (
    transaction_id     INTEGER PRIMARY KEY,
    investor_id        TEXT    NOT NULL,
    date_key           INTEGER NOT NULL REFERENCES dim_date(date_key),
    amfi_code          INTEGER NOT NULL REFERENCES dim_fund(amfi_code),
    transaction_type   TEXT    NOT NULL CHECK (transaction_type IN ('SIP', 'Lumpsum', 'Redemption')),
    amount_inr         REAL    NOT NULL CHECK (amount_inr > 0),
    signed_amount_inr  REAL    NOT NULL,
    state              TEXT,
    city               TEXT,
    city_tier          TEXT,
    age_group          TEXT,
    gender             TEXT,
    annual_income_lakh REAL,
    payment_mode       TEXT,
    kyc_status         TEXT    NOT NULL CHECK (kyc_status IN ('Verified', 'Pending', 'Rejected', 'Unknown'))
);

CREATE TABLE fact_performance (
    amfi_code          INTEGER PRIMARY KEY REFERENCES dim_fund(amfi_code),
    return_1yr_pct     REAL,
    return_3yr_pct     REAL,
    return_5yr_pct     REAL,
    benchmark_3yr_pct  REAL,
    alpha              REAL,
    beta               REAL,
    sharpe_ratio       REAL,
    sortino_ratio      REAL,
    std_dev_ann_pct    REAL,
    max_drawdown_pct   REAL,
    aum_crore          REAL,
    expense_ratio_pct  REAL,
    morningstar_rating INTEGER CHECK (morningstar_rating BETWEEN 1 AND 5),
    risk_grade         TEXT,
    expense_ratio_in_range INTEGER NOT NULL,
    is_anomaly         INTEGER NOT NULL,
    anomaly_flags      TEXT
);

CREATE TABLE fact_aum (
    date_key              INTEGER NOT NULL REFERENCES dim_date(date_key),
    fund_house            TEXT    NOT NULL,            -- matches dim_fund.fund_house
    aum_lakh_crore        REAL    NOT NULL,
    aum_crore             REAL    NOT NULL,
    num_schemes           INTEGER,
    aum_unit_mismatch     INTEGER NOT NULL,
    aum_unchanged_vs_prev INTEGER NOT NULL,
    PRIMARY KEY (date_key, fund_house)
);

-- ---------------------------------------------------------------- supporting facts
CREATE TABLE fact_sip_inflows (
    date_key                  INTEGER PRIMARY KEY REFERENCES dim_date(date_key),
    sip_inflow_crore          REAL NOT NULL,
    active_sip_accounts_crore REAL,
    new_sip_accounts_lakh     REAL,
    sip_aum_lakh_crore        REAL,
    yoy_growth_pct            REAL,
    yoy_growth_pct_calc       REAL,
    flag_new_accounts_outlier INTEGER NOT NULL,
    flag_aum_jump             INTEGER NOT NULL,
    flag_repeated_inflow      INTEGER NOT NULL
);

CREATE TABLE fact_category_inflows (
    date_key          INTEGER NOT NULL REFERENCES dim_date(date_key),
    category          TEXT    NOT NULL,
    net_inflow_crore  REAL    NOT NULL,
    PRIMARY KEY (date_key, category)
);

CREATE TABLE fact_folio_count (
    date_key                 INTEGER PRIMARY KEY REFERENCES dim_date(date_key),
    total_folios_crore       REAL NOT NULL,
    equity_folios_crore      REAL,
    debt_folios_crore        REAL,
    hybrid_folios_crore      REAL,
    others_folios_crore      REAL,
    flag_components_mismatch INTEGER NOT NULL
);

CREATE TABLE fact_holdings (
    amfi_code               INTEGER NOT NULL REFERENCES dim_fund(amfi_code),
    date_key                INTEGER NOT NULL REFERENCES dim_date(date_key),
    stock_symbol            TEXT    NOT NULL,
    stock_name              TEXT,
    sector                  TEXT,
    weight_pct              REAL,
    market_value_cr         REAL,
    current_price_inr       REAL,
    flag_weight_over_10pct  INTEGER NOT NULL,
    flag_price_inconsistent INTEGER NOT NULL,
    PRIMARY KEY (amfi_code, date_key, stock_symbol)
);

CREATE TABLE fact_benchmark (
    index_name        TEXT    NOT NULL,
    date_key          INTEGER NOT NULL REFERENCES dim_date(date_key),
    close_value       REAL    NOT NULL CHECK (close_value > 0),
    daily_return_pct  REAL,
    PRIMARY KEY (index_name, date_key)
);

-- ---------------------------------------------------------------- indexes
CREATE INDEX ix_nav_date        ON fact_nav (date_key);
CREATE INDEX ix_txn_date        ON fact_transactions (date_key);
CREATE INDEX ix_txn_fund        ON fact_transactions (amfi_code);
CREATE INDEX ix_txn_state       ON fact_transactions (state);
CREATE INDEX ix_aum_house       ON fact_aum (fund_house);
CREATE INDEX ix_fund_house      ON dim_fund (fund_house);
