# Mutual Fund Analytics

Python + SQL + dashboard project analysing Indian mutual fund data (10 AMCs, 40 schemes, 2022-2026).

## Project layout
```
data/raw/          original CSVs (01-10) + live NAV downloads (live_nav_*.csv)
data/processed/    typed, sorted copies (build_processed.py) - anomalies kept
notebooks/         exploration notebooks
sql/               SQL queries
dashboard/         dashboard code
reports/           data quality summary + ingestion log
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
| `python build_processed.py` | Writes typed CSVs to `data/processed/` |
| `python live_nav_fetch.py` | Fetches live NAV from [mfapi.in](https://api.mfapi.in) for 6 schemes (needs internet). Skips failures, exits 1 if any failed |
| `pytest -q` | Runs data quality tests |

## Datasets
fund_master, nav_history, aum_by_fund_house, monthly_sip_inflows, category_inflows, industry_folio_count, scheme_performance, investor_transactions, portfolio_holdings, benchmark_indices.

## Known data issues (full list in `reports/day1_data_quality_summary.md`)
- Data appears synthetic: performance stats and holdings prices are not realistic.
- SIP file: outlier (46 lakh new accounts in 2025-04), level shift in `sip_aum_lakh_crore` in 2025-01, repeated inflow values.
- Irregular snapshot dates in AUM and folio files.
- Transactions cover only 2024-01 to 2025-05; NAV history runs to 2026-05-29.
- AMFI codes are consistent across all tables (no orphans).

## Roadmap
Day 1 ingestion -> EDA -> SQL layer -> performance/risk metrics -> dashboard.
