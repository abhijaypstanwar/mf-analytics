# Mutual Fund Analytics

Python + SQL + dashboard project analysing Indian mutual fund data (10 AMCs, 40 schemes, 2022-2026).

## Project layout
```
data/raw/          original CSVs (01-10) + live NAV downloads (live_nav_*.csv)
data/processed/    10 cleaned CSVs (clean_data.py) - anomalies flagged, not dropped
notebooks/         EDA_Analysis, Performance_Analytics, Advanced_Analytics (.ipynb); src/ holds the .py sources
sql/               schema.sql (star schema) + queries.sql (10 analytical queries)
dashboard/         Power BI kit: data export, theme, DAX measures, build guide
reports/           data quality summary, cleaning log, load report, query results
bluestock_mf.db    SQLite database (built by load_db.py)
data_dictionary.md every table/column with type, keys and business definition
tests/             data quality tests (pytest)
```

## Setup
```
python -m venv .venv
.venv\Scripts\activate        # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

## Run (Day 1)
| Command | What it does |
|---|---|
| `python data_ingestion.py` | Loads 10 CSVs, prints shape/dtypes/head, explores fund master, validates AMFI codes, writes `reports/day1_data_quality_summary.md` |
| `python live_nav_fetch.py` | Fetches live NAV from [mfapi.in](https://api.mfapi.in) for 6 schemes (needs internet). Skips failures, exits 1 if any failed |
| `pytest -q` | Runs data quality tests |

## Run (Day 2)
| Command | What it does |
|---|---|
| `python clean_data.py` | Cleans all 10 raw CSVs into `data/processed/`, logs every rule to `reports/day2_cleaning_log.md` |
| `python load_db.py` | Creates `bluestock_mf.db` from `sql/schema.sql`, loads the cleaned CSVs with SQLAlchemy `df.to_sql()`, verifies row counts + FKs (`reports/day2_load_report.md`) |
| `python run_queries.py` | Runs the 10 queries in `sql/queries.sql`, writes `reports/day2_query_results.md` |
| `python make_data_dictionary.py` | Regenerates `data_dictionary.md` from the live DB schema |

Star schema: `dim_fund`, `dim_date` + `fact_nav`, `fact_transactions`, `fact_performance`, `fact_aum`, plus supporting facts for SIP, category inflows, folios, holdings and benchmarks. `fact_nav` is on a calendar-day grid: weekends are forward-filled and marked `is_trading_day = 0`.

## Run (analytics)
| Command | What it does |
|---|---|
| `jupyter notebook notebooks/` | Open the 3 notebooks (already executed, outputs included) |
| `python recommender.py --risk Moderate` | Top 3 funds by Sharpe for a Low / Moderate / High risk appetite |
| `python dashboard/export_powerbi_data.py` | Writes Power BI-ready CSVs to `dashboard/powerbi_data/` |

Outputs: `reports/charts/*.png` (26 charts), `reports/fund_scorecard.csv`, `alpha_beta.csv`, `var_cvar_report.csv`,
`sector_hhi.csv`, `sip_continuity.csv`. Shared formulas (CAGR, Sharpe, Sortino, alpha/beta, drawdown, VaR) are in `mf_metrics.py`.
To rebuild a notebook from its source: `jupytext --to ipynb -o notebooks/X.ipynb notebooks/src/X.py`.

## Datasets
fund_master, nav_history, aum_by_fund_house, monthly_sip_inflows, category_inflows, industry_folio_count, scheme_performance, investor_transactions, portfolio_holdings, benchmark_indices.

## Known data issues (full list in `reports/day1_data_quality_summary.md`)
- Data appears synthetic: performance stats and holdings prices are not realistic.
- SIP file: outlier (46 lakh new accounts in 2025-04), level shift in `sip_aum_lakh_crore` in 2025-01, repeated inflow values.
- Irregular snapshot dates in AUM and folio files.
- Transactions cover only 2024-01 to 2025-05; NAV history runs to 2026-05-29.
- AMFI codes are consistent across all tables (no orphans).

## Roadmap
Day 1 ingestion -> Day 2 cleaning + SQLite -> EDA -> performance + advanced analytics -> Power BI dashboard.
