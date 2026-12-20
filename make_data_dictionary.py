"""Day 2 - generate data_dictionary.md from bluestock_mf.db + the definitions below.

Run: python make_data_dictionary.py  (after load_db.py)
Column names and SQLite types are read live from the database, so the dictionary
cannot drift from the schema. The script fails if any column lacks a definition.
"""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "bluestock_mf.db"

TABLE_INFO = {
    "dim_fund": ("Scheme master: one row per AMFI scheme code.", "01_fund_master.csv -> fund_master.csv", "amfi_code"),
    "dim_date": ("Calendar dimension, one row per day 2022-01-01 to 2026-05-31.", "generated in load_db.py", "date_key"),
    "fact_nav": ("Daily NAV per scheme on a calendar-day grid; weekends/holidays forward-filled.", "02_nav_history.csv -> nav_history.csv", "amfi_code + date_key"),
    "fact_aum": ("Industry AUM per fund house at irregular snapshot dates.", "03_aum_by_fund_house.csv -> aum_by_fund_house.csv", "date_key + fund_house"),
    "fact_sip_inflows": ("Industry-wide monthly SIP statistics.", "04_monthly_sip_inflows.csv -> monthly_sip_inflows.csv", "date_key (1st of month)"),
    "fact_category_inflows": ("Monthly net inflows by SEBI fund category.", "05_category_inflows.csv -> category_inflows.csv", "date_key + category"),
    "fact_folio_count": ("Industry folio counts by asset class.", "06_industry_folio_count.csv -> industry_folio_count.csv", "date_key (1st of month)"),
    "fact_performance": ("Point-in-time risk/return metrics per scheme, with anomaly flags.", "07_scheme_performance.csv -> scheme_performance.csv", "amfi_code"),
    "fact_transactions": ("Individual investor transactions (Jan 2024 - May 2025).", "08_investor_transactions.csv -> investor_transactions.csv", "transaction_id"),
    "fact_holdings": ("Top stock holdings per equity scheme at the portfolio date.", "09_portfolio_holdings.csv -> portfolio_holdings.csv", "amfi_code + date_key + stock_symbol"),
    "fact_benchmark": ("Daily closing values of benchmark indices.", "10_benchmark_indices.csv -> benchmark_indices.csv", "index_name + date_key"),
}

D = {
    # shared
    "amfi_code": "AMFI scheme code, 6-digit unique identifier assigned by AMFI. PK of dim_fund; FK in fact tables.",
    "date_key": "Date as integer YYYYMMDD. FK to dim_date. Monthly data uses the 1st of the month; snapshots use the snapshot date.",
    "fund_house": "Asset Management Company (AMC) name, e.g. 'SBI Mutual Fund'.",
    "scheme_name": "Full scheme name including plan and option.",
    "category": "dim_fund: asset class (Equity/Debt). fact_category_inflows: SEBI sub-category (Large Cap, Liquid, ...).",
    "expense_ratio_pct": "Total Expense Ratio (TER), % of AUM charged annually. Valid range 0.1-2.5 %.",
    "daily_return_pct": "Percent change vs the previous row of the same series. NULL on the first day.",
    # dim_fund
    "sub_category": "SEBI scheme sub-category (Large Cap, Mid Cap, Liquid, Gilt, ...).",
    "plan": "'Direct' (bought from AMC, no distributor commission) or 'Regular' (via distributor).",
    "launch_date": "Scheme launch / NFO allotment date (ISO).",
    "benchmark": "Benchmark index declared in the scheme information document.",
    "exit_load_pct": "Exit load % charged on redemption within the lock period.",
    "min_sip_amount": "Minimum SIP instalment, INR.",
    "min_lumpsum_amount": "Minimum one-time purchase, INR.",
    "fund_manager": "Lead fund manager name.",
    "risk_category": "SEBI riskometer level (Low ... Very High).",
    "sebi_category_code": "Internal SEBI category code from the source file.",
    "expense_ratio_out_of_range": "Cleaning flag: 1 if expense ratio is outside 0.1-2.5 %.",
    # dim_date
    "full_date": "Calendar date, ISO YYYY-MM-DD.",
    "year": "Calendar year.", "quarter": "Calendar quarter 1-4.", "month": "Month number 1-12.",
    "month_name": "Month name (January ...).", "year_month": "YYYY-MM, handy for monthly grouping.",
    "day": "Day of month.", "day_of_week": "0 = Monday ... 6 = Sunday.", "day_name": "Weekday name.",
    "is_weekend": "1 for Saturday/Sunday.", "is_month_end": "1 on the last day of the month.",
    "fiscal_year": "Indian financial year (April-March), e.g. FY2024-25.",
    # fact_nav
    "nav": "Net Asset Value per unit, INR. Validated > 0.",
    "is_trading_day": "1 = NAV published that day (source row); 0 = weekend/holiday, NAV forward-filled.",
    # fact_aum
    "aum_lakh_crore": "Assets under management, INR lakh crore (1 lakh crore = 100,000 crore).",
    "aum_crore": "Assets under management, INR crore (1 crore = 10 million).",
    "num_schemes": "Number of schemes the AMC runs at the snapshot.",
    "aum_unit_mismatch": "Flag: 1 if aum_crore != aum_lakh_crore x 100,000.",
    "aum_unchanged_vs_prev": "Flag: 1 if AUM is identical to the AMC's previous snapshot (stale data).",
    # SIP
    "sip_inflow_crore": "Total monthly SIP contributions across the industry, INR crore.",
    "active_sip_accounts_crore": "Live SIP accounts, crore (10 million).",
    "new_sip_accounts_lakh": "SIP accounts registered that month, lakh (100,000).",
    "sip_aum_lakh_crore": "AUM attributable to SIPs, INR lakh crore.",
    "yoy_growth_pct": "Reported year-over-year growth of SIP inflow, %. NULL for 2022 (no prior year).",
    "yoy_growth_pct_calc": "YoY growth recomputed in cleaning: inflow / inflow 12 months earlier - 1.",
    "flag_new_accounts_outlier": "Flag: new SIP accounts > 3x the median month (2025-04 = 46.0).",
    "flag_aum_jump": "Flag: SIP AUM jumped > 20 % month-on-month.",
    "flag_repeated_inflow": "Flag: SIP inflow identical to the previous month.",
    # category inflows
    "net_inflow_crore": "Net inflow (purchases - redemptions) for the category, INR crore. Negative = outflow.",
    # folio
    "total_folios_crore": "Total investor folios (accounts), crore.",
    "equity_folios_crore": "Equity scheme folios, crore.", "debt_folios_crore": "Debt scheme folios, crore.",
    "hybrid_folios_crore": "Hybrid scheme folios, crore.", "others_folios_crore": "Other (ETF/FoF/index) folios, crore.",
    "flag_components_mismatch": "Flag: segment folios don't sum to the total (tolerance 0.05 cr).",
    # performance
    "return_1yr_pct": "Trailing 1-year return, %.", "return_3yr_pct": "Trailing 3-year annualised (CAGR) return, %.",
    "return_5yr_pct": "Trailing 5-year annualised (CAGR) return, %.",
    "benchmark_3yr_pct": "Benchmark's 3-year annualised return, %.",
    "alpha": "Jensen's alpha: excess return over what beta predicts, % p.a.",
    "beta": "Sensitivity to benchmark moves (1 = moves with market).",
    "sharpe_ratio": "(Return - risk-free rate) / standard deviation. Higher is better.",
    "sortino_ratio": "Like Sharpe but divides by downside deviation only.",
    "std_dev_ann_pct": "Annualised standard deviation of returns, % (volatility).",
    "max_drawdown_pct": "Largest peak-to-trough fall, % (negative).",
    "morningstar_rating": "Morningstar star rating 1-5.",
    "risk_grade": "Risk grade label from the source (matches risk_category).",
    "expense_ratio_in_range": "Flag: 1 if expense ratio within 0.1-2.5 %.",
    "is_anomaly": "1 if any anomaly rule fired for the scheme (row kept, not dropped).",
    "anomaly_flags": "Semicolon-separated rule names that fired, e.g. 'sharpe_gt_3;sortino_gt_5'. NULL if none.",
    # transactions
    "transaction_id": "Surrogate key assigned in cleaning (sorted by date, investor, scheme).",
    "investor_id": "Anonymised investor identifier (INVnnnnnn).",
    "transaction_type": "Standardised to SIP, Lumpsum or Redemption.",
    "amount_inr": "Transaction amount, INR. Validated > 0.",
    "signed_amount_inr": "amount_inr, negative for Redemption. Sum = net flow.",
    "state": "Investor's Indian state.", "city": "Investor's city.",
    "city_tier": "AMFI city classification: T30 = top 30 cities, B30 = beyond top 30.",
    "age_group": "Investor age band (18-25 ... 56+).", "gender": "Investor gender.",
    "annual_income_lakh": "Investor's annual income, INR lakh.",
    "payment_mode": "UPI, Net Banking, Cheque or Mandate (auto-debit).",
    "kyc_status": "Know-Your-Customer status. Enum: Verified, Pending, Rejected; invalid values -> Unknown.",
    # holdings
    "stock_symbol": "NSE ticker of the holding.", "stock_name": "Company name.",
    "sector": "Sector classification of the stock.",
    "weight_pct": "Share of the scheme's portfolio in this stock, %.",
    "market_value_cr": "Market value of the holding, INR crore.",
    "current_price_inr": "Stock price, INR. Unreliable: differs across schemes for the same stock.",
    "flag_weight_over_10pct": "Flag: weight > 10 % (SEBI single-stock limit for most equity schemes).",
    "flag_price_inconsistent": "Flag: same stock's price differs > 1.5x across schemes.",
    # benchmark
    "index_name": "Benchmark index id: NIFTY50, NIFTY100, NIFTY_MIDCAP150, BSE_SMALLCAP, NIFTY500, CRISIL_LIQUID, CRISIL_GILT.",
    "close_value": "Index closing value. Validated > 0.",
}


def main():
    con = sqlite3.connect(DB)
    out = ["# BlueStock MF Analytics - Data dictionary", "",
           "Database `bluestock_mf.db` (SQLite star schema, see `sql/schema.sql`). Cleaned CSVs are in "
           "`data/processed/`, raw sources in `data/raw/` (renamed copies of the 10 provided files). "
           "Built by `clean_data.py` -> `load_db.py`. The cleaned CSVs have the same columns as these tables, "
           "except that their original ISO date column (`date`, `month`, `transaction_date`, `portfolio_date`) "
           "is replaced in the DB by `date_key`, and `scheme_performance.csv` also carries the descriptive "
           "scheme columns that live in `dim_fund`. Units: 1 lakh = 100,000; 1 crore = 10,000,000.", "",
           "Star layout: `dim_fund` and `dim_date` are the dimensions. `fact_nav`, `fact_transactions`, "
           "`fact_performance` and `fact_aum` are the core facts; the other five facts share the same dimensions.",
           "", "Note: the provided data looks synthetic, so treat values as illustrative.", ""]
    missing = []
    for table, (desc, source, pk) in TABLE_INFO.items():
        rows = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        fks = {r[3]: f"{r[2]}.{r[4]}" for r in con.execute(f"PRAGMA foreign_key_list({table})")}
        out += [f"## {table}", "", desc, "", f"- **Source:** `{source}`", f"- **Primary key:** {pk}",
                f"- **Rows:** {rows:,}", "", "| column | type | key | definition |", "|---|---|---|---|"]
        for _, col, typ, notnull, _, pkpos in con.execute(f"PRAGMA table_info({table})"):
            key = "PK" if pkpos else ""
            if col in fks:
                key = (key + ", " if key else "") + f"FK -> {fks[col]}"
            if col not in D:
                missing.append(f"{table}.{col}")
            out.append(f"| {col} | {typ}{' NOT NULL' if notnull else ''} | {key} | {D.get(col, '')} |")
        out.append("")
    if missing:
        raise SystemExit(f"Columns without definitions: {missing}")
    (ROOT / "data_dictionary.md").write_text("\n".join(out), encoding="utf-8")
    print(f"data_dictionary.md written ({len(TABLE_INFO)} tables)")


if __name__ == "__main__":
    main()
