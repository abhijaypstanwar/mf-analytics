# Day 1 - Data Quality Summary

## Dataset inventory

| Dataset | Rows | Cols |
|---|---|---|
| fund_master | 40 | 15 |
| nav_history | 46,000 | 3 |
| aum_by_fund_house | 90 | 5 |
| monthly_sip_inflows | 48 | 6 |
| category_inflows | 144 | 3 |
| industry_folio_count | 21 | 6 |
| scheme_performance | 40 | 19 |
| investor_transactions | 32,778 | 13 |
| portfolio_holdings | 322 | 8 |
| benchmark_indices | 8,050 | 3 |

## AMFI code validation

- Every one of the 40 fund_master codes exists in nav_history: **YES**
- master missing in nav_history: none
- nav_history codes not in master: none
- perf codes not in master: none
- holdings codes not in master: none
- transaction codes not in master: none
- master codes with no holdings (debt/liquid/ETF-type, expected): 6

## Anomalies


**monthly_sip_inflows**
- 12 nulls in 'yoy_growth_pct'

**aum_by_fund_house**
- snapshot dates: 2022-03-31, 2022-09-30, 2023-03-31, 2023-09-30, 2024-03-31, 2024-09-30, 2024-12-31, 2025-03-31, 2025-12-31 (irregular - no 2025-09 / 2025-06 snapshot; gap 2025-03 -> 2025-12)
- num_schemes is constant per fund house across all dates (static, not time-varying)
- SBI Mutual Fund: AUM unchanged at 2025-12-31 (1,250,000 cr)

**monthly_sip_inflows**
- 2025-04-01: new_sip_accounts_lakh=46.0 (outlier, typical ~7-10)
- 2025-01-01: sip_aum_lakh_crore jumps 9.7 -> 13.0 (level shift)
- 2025-01-01: active_sip_accounts_crore falls 8.5 -> 8.22
- 2025-03-01: active_sip_accounts_crore falls 8.3 -> 8.11
- identical sip_inflow_crore=14749 in 2023-04, 2023-05 (likely copy-forward)
- identical sip_inflow_crore=20371 in 2024-03, 2024-04 (likely copy-forward)
- identical sip_inflow_crore=21262 in 2024-05, 2024-06 (likely copy-forward)
- yoy_growth_pct is null for all 2022 rows (no prior year) - expected

**industry_folio_count**
- irregular month spacing (quarterly early, monthly later): 2022-01, 2022-04, 2022-07, 2022-10, 2023-01, 2023-04, 2023-07, 2023-10, 2024-01, 2024-04, 2024-07, 2024-10, 2024-12, 2025-01, 2025-03, 2025-04, 2025-07, 2025-08, 2025-09, 2025-10, 2025-12

**scheme_performance**
- ICICI Pru Liquid Fund - Regular - Growth: sharpe=7.68, std_dev=0.5 (liquid fund, near-zero vol inflates ratios)
- Kotak Liquid Fund - Regular - Growth: sharpe=6.18, std_dev=0.5 (liquid fund, near-zero vol inflates ratios)
- ABSL Liquid Fund - Regular - Growth: sharpe=5.14, std_dev=0.5 (liquid fund, near-zero vol inflates ratios)
- alpha > 0 for all 40 schemes (min 0.51) - no negative alpha, looks synthetic
- Direct plan 3yr return < Regular plan in 5/7 paired funds (Direct should normally beat Regular by the TER gap)
- max_drawdown_pct differs between Direct & Regular of same fund in 7/7 pairs (same portfolio should have ~same drawdown)
- std_dev_ann_pct is identical for every scheme within a category (e.g. all Large Cap = 14.0) - synthetic
- Direct plan aum_crore > Regular in 4/7 pairs (unusual; Regular normally larger); per-scheme AUM is not reconcilable with fund-house AUM (single scheme up to 49,046 cr)
- Nippon India ETF Nifty 50 BeES has plan='Direct' and expense_ratio 0.89 (ETF TER is ~0.04)

**fund_master vs scheme_performance**
- expense_ratio mismatches: 0
- risk_grade vs risk_category mismatches: 0

**fund_master**
- 7 Direct rows carry launch_date 2013-01-01 (regulatory direct-plan start, not the scheme's own launch); exception(s): ['Nippon India ETF Nifty 50 BeES'] launched ['2001-12-28'] - an ETF has no Direct/Regular split
- min_lumpsum_amount differs for Liquid funds (5000) and ETF (100) - fine

**nav_history**
- 0 daily moves >10% (check for splits/bonus/outliers)
- rows per scheme min/max = 1150/1150; date range 2022-01-03 to 2026-05-29; weekdays only=True

**investor_transactions**
- transaction_type values: Lumpsum, Redemption, SIP
- date range 2024-01-01 to 2025-05-30; unique investors=5,000
- kyc_status values: {'Verified': 30146, 'Pending': 2632}
- cities mapped to >1 state: ['Gurugram']

**portfolio_holdings**
- weight_pct sums to 100 (+/-0.02) for all 34 schemes, so only 8-12 holdings per scheme - real funds hold 30-80 stocks
- 149/322 holdings have weight > 10% (max 38.18%); SEBI caps single-stock weight at 10% for diversified equity funds
- 34 schemes covered (equity only; debt/liquid funds have no holdings)
- current_price_inr differs wildly for the SAME stock across schemes (29/30 symbols with >3x spread, e.g. RELIANCE 315-7819) - prices are random, unusable
- market_value_cr unrelated to weight_pct (e.g. POWERGRID 13.85% = 737 cr vs ICICIBANK 10.19% = 1006 cr in same scheme type) - synthetic
- sector label 'Diversified' for Grasim, 'Paints' separate sector - non-standard taxonomy
- single snapshot date 2025-12-31 only

**benchmark_indices**
- indices: ['BSE_SMALLCAP', 'CRISIL_GILT', 'CRISIL_LIQUID', 'NIFTY100', 'NIFTY50', 'NIFTY500', 'NIFTY_MIDCAP150']; range 2022-01-03 to 2026-05-29