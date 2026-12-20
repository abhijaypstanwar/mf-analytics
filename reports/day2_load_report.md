# Day 2 load report

Database: `bluestock_mf.db`

| table | raw CSV rows | cleaned CSV rows | DB rows | cleaned = DB |
|---|---:|---:|---:|:---:|
| dim_fund | 40 | 40 | 40 | yes |
| fact_nav | 46000 | 64320 | 64320 | yes |
| fact_aum | 90 | 90 | 90 | yes |
| fact_sip_inflows | 48 | 48 | 48 | yes |
| fact_category_inflows | 144 | 144 | 144 | yes |
| fact_folio_count | 21 | 21 | 21 | yes |
| fact_performance | 40 | 40 | 40 | yes |
| fact_transactions | 32778 | 32778 | 32778 | yes |
| fact_holdings | 322 | 322 | 322 | yes |
| fact_benchmark | 8050 | 8050 | 8050 | yes |
| dim_date | - | (generated) | 1612 | yes |

- fact_nav trading-day rows = 46000, raw nav_history rows = 46000 -> match. The extra fact_nav rows are forward-filled weekends (`is_trading_day = 0`).
- PRAGMA foreign_key_check: 0 violations
- PRAGMA integrity_check: ok
- Overall: PASS
