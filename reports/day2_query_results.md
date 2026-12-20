# Day 2 query results

Source: `sql/queries.sql` on `bluestock_mf.db`. Showing up to 15 rows per query.

## Q1: Top 5 funds by AUM (scheme level, latest performance snapshot)

5 rows.

|   amfi_code | scheme_name                                           | fund_house        | sub_category    | plan    |   aum_crore |
|------------:|:------------------------------------------------------|:------------------|:----------------|:--------|------------:|
|      148568 | Mirae Asset Emerging Bluechip Fund - Regular - Growth | Mirae Asset MF    | Large & Mid Cap | Regular |       49046 |
|      120842 | Kotak Emerging Equity Fund - Regular - Growth         | Kotak Mahindra MF | Mid Cap         | Regular |       47469 |
|      118634 | Nippon India Small Cap Fund - Regular - Growth        | Nippon India MF   | Small Cap       | Regular |       43630 |
|      149322 | DSP Top 100 Equity Fund - Regular - Growth            | DSP Mutual Fund   | Large Cap       | Regular |       41828 |
|      102886 | UTI Mid Cap Fund - Regular - Growth                   | UTI Mutual Fund   | Mid Cap         | Regular |       41728 |

## Q2: Average NAV per month for each fund (trading days only, forward-filled days excluded)

2120 rows.

| scheme_name                                   | year_month   |   avg_nav |   trading_days |
|:----------------------------------------------|:-------------|----------:|---------------:|
| ABSL Frontline Equity Fund - Regular - Growth | 2022-01      |   310.272 |             21 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-02      |   311.167 |             20 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-03      |   305.81  |             23 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-04      |   307.37  |             21 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-05      |   306.402 |             22 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-06      |   315.387 |             22 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-07      |   325.493 |             21 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-08      |   329.822 |             23 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-09      |   320.104 |             22 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-10      |   310.284 |             21 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-11      |   329.819 |             22 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-12      |   341.259 |             22 |
| ABSL Frontline Equity Fund - Regular - Growth | 2023-01      |   346.51  |             22 |
| ABSL Frontline Equity Fund - Regular - Growth | 2023-02      |   353.166 |             20 |
| ABSL Frontline Equity Fund - Regular - Growth | 2023-03      |   350.668 |             23 |

## Q3: SIP inflow year-over-year growth (computed with a self-join vs the reported column)

48 rows.

| year_month   |   sip_inflow_crore |   sip_inflow_prev_year |   yoy_growth_pct_sql |   yoy_growth_pct_reported |
|:-------------|-------------------:|-----------------------:|---------------------:|--------------------------:|
| 2022-01      |              11517 |                    nan |               nan    |                    nan    |
| 2022-02      |              11438 |                    nan |               nan    |                    nan    |
| 2022-03      |              12328 |                    nan |               nan    |                    nan    |
| 2022-04      |              11863 |                    nan |               nan    |                    nan    |
| 2022-05      |              12286 |                    nan |               nan    |                    nan    |
| 2022-06      |              12276 |                    nan |               nan    |                    nan    |
| 2022-07      |              12140 |                    nan |               nan    |                    nan    |
| 2022-08      |              12694 |                    nan |               nan    |                    nan    |
| 2022-09      |              12976 |                    nan |               nan    |                    nan    |
| 2022-10      |              13040 |                    nan |               nan    |                    nan    |
| 2022-11      |              13306 |                    nan |               nan    |                    nan    |
| 2022-12      |              13573 |                    nan |               nan    |                    nan    |
| 2023-01      |              13856 |                  11517 |                20.31 |                     20.31 |
| 2023-02      |              13687 |                  11438 |                19.66 |                     19.66 |
| 2023-03      |              14276 |                  12328 |                15.8  |                     15.8  |

## Q4: Transactions by state (count, gross purchases, redemptions, net flow)

12 rows.

| state          |   txn_count |   investors |   gross_purchase_cr |   redemption_cr |   net_flow_cr |
|:---------------|------------:|------------:|--------------------:|----------------:|--------------:|
| Punjab         |        2965 |         441 |               20.43 |           11.15 |          9.27 |
| Madhya Pradesh |        2931 |         441 |               20.45 |           10.38 |         10.07 |
| Tamil Nadu     |        2806 |         425 |               19.61 |           11.91 |          7.71 |
| Gujarat        |        2780 |         433 |               19.93 |            9.9  |         10.03 |
| West Bengal    |        2748 |         422 |               17.86 |           11.86 |          6    |
| Haryana        |        2736 |         400 |               18.15 |            9.81 |          8.34 |
| Telangana      |        2718 |         410 |               19.3  |            9.73 |          9.57 |
| Uttar Pradesh  |        2695 |         422 |               18.31 |           10.22 |          8.09 |
| Delhi          |        2677 |         421 |               19.18 |            9.78 |          9.4  |
| Karnataka      |        2621 |         387 |               17.21 |           10.16 |          7.05 |
| Rajasthan      |        2577 |         413 |               19.2  |           10.66 |          8.54 |
| Maharashtra    |        2524 |         385 |               18.07 |            8.88 |          9.18 |

## Q5: Funds with expense ratio below 1 %

14 rows.

|   amfi_code | scheme_name                                          | sub_category   | plan    |   expense_ratio_pct |   return_3yr_pct |
|------------:|:-----------------------------------------------------|:---------------|:--------|--------------------:|-----------------:|
|      118636 | Nippon India Gilt Securities Fund - Regular - Growth | Gilt           | Regular |                0.55 |             5.31 |
|      100025 | HDFC Short Term Debt Fund - Regular - Growth         | Short Duration | Regular |                0.56 |             7.37 |
|      120844 | Kotak Liquid Fund - Regular - Growth                 | Liquid         | Regular |                0.6  |             6.18 |
|      119552 | SBI Bluechip Fund - Direct Plan - Growth             | Large Cap      | Direct  |                0.66 |            11.3  |
|      118633 | Nippon India Large Cap Fund - Direct - Growth        | Large Cap      | Direct  |                0.72 |            12.33 |
|      119599 | SBI Small Cap Fund - Direct Plan - Growth            | Small Cap      | Direct  |                0.72 |            23.14 |
|      120507 | ICICI Pru Liquid Fund - Regular - Growth             | Liquid         | Regular |                0.74 |             7.68 |
|      119093 | Axis Bluechip Fund - Direct - Growth                 | Large Cap      | Direct  |                0.75 |            12.14 |
|      119120 | SBI Magnum Gilt Fund - Regular Plan - Growth         | Gilt           | Regular |                0.77 |             6.07 |
|      125498 | HDFC Mid-Cap Opportunities Fund - Direct - Growth    | Mid Cap        | Direct  |                0.78 |            15.29 |
|      101208 | ABSL Liquid Fund - Regular - Growth                  | Liquid         | Regular |                0.79 |             5.14 |
|      120504 | ICICI Pru Bluechip Fund - Direct - Growth            | Large Cap      | Direct  |                0.8  |            14.41 |
|      118635 | Nippon India ETF Nifty 50 BeES                       | Index/ETF      | Direct  |                0.89 |            11.77 |
|      125497 | HDFC Top 100 Fund - Direct Plan - Growth             | Large Cap      | Direct  |                0.92 |            13.38 |

## Q6: Direct vs Regular plan of the same fund - expense ratio and 3-year return gap

7 rows.

| fund_name                       |   regular_expense_pct |   direct_expense_pct |   expense_saving_pct |   regular_3yr_pct |   direct_3yr_pct |   direct_return_edge_pct |
|:--------------------------------|----------------------:|---------------------:|---------------------:|------------------:|-----------------:|-------------------------:|
| Axis Bluechip Fund              |                  1.64 |                 0.75 |                 0.89 |             11.84 |            12.14 |                     0.3  |
| SBI Bluechip Fund               |                  1.54 |                 0.66 |                 0.88 |             12.36 |            11.3  |                    -1.06 |
| Nippon India Large Cap Fund     |                  1.51 |                 0.72 |                 0.79 |             14    |            12.33 |                    -1.67 |
| SBI Small Cap Fund              |                  1.43 |                 0.72 |                 0.71 |             23.39 |            23.14 |                    -0.25 |
| HDFC Top 100 Fund               |                  1.55 |                 0.92 |                 0.63 |             14.84 |            13.38 |                    -1.46 |
| ICICI Pru Bluechip Fund         |                  1.42 |                 0.8  |                 0.62 |             11.54 |            14.41 |                     2.87 |
| HDFC Mid-Cap Opportunities Fund |                  1.38 |                 0.78 |                 0.6  |             16.58 |            15.29 |                    -1.29 |

## Q7: Fund house AUM - latest snapshot, market share and growth since first snapshot

10 rows.

| fund_house               |   latest_aum_crore |   market_share_pct |   first_aum_crore |   growth_pct |
|:-------------------------|-------------------:|-------------------:|------------------:|-------------:|
| SBI Mutual Fund          |          1.25e+06  |              19.92 |            605000 |        106.6 |
| ICICI Prudential MF      |          1.074e+06 |              17.12 |            465000 |        131   |
| HDFC Mutual Fund         |     930000         |              14.82 |            435000 |        113.8 |
| Nippon India MF          |     700000         |              11.16 |            270000 |        159.3 |
| Kotak Mahindra MF        |     580000         |               9.24 |            270000 |        114.8 |
| Aditya Birla Sun Life MF |     460000         |               7.33 |            278000 |         65.5 |
| UTI Mutual Fund          |     410000         |               6.53 |            230000 |         78.3 |
| Axis Mutual Fund         |     350000         |               5.58 |            250000 |         40   |
| Mirae Asset MF           |     290000         |               4.62 |            105000 |        176.2 |
| DSP Mutual Fund          |     230000         |               3.67 |            110000 |        109.1 |

## Q8: Monthly investor flows by transaction type with running net flow

17 rows.

| year_month   |   sip_cr |   lumpsum_cr |   redemption_cr |   net_flow_cr |   cumulative_net_cr |
|:-------------|---------:|-------------:|----------------:|--------------:|--------------------:|
| 2024-01      |     1.26 |        12.55 |            7.95 |          5.86 |                5.86 |
| 2024-02      |     1.26 |        11.14 |            6.99 |          5.41 |               11.28 |
| 2024-03      |     1.21 |        12.48 |            7.66 |          6.03 |               17.31 |
| 2024-04      |     1.35 |        12.75 |            6.74 |          7.36 |               24.67 |
| 2024-05      |     1.32 |        11.47 |            7.72 |          5.07 |               29.74 |
| 2024-06      |     1.31 |        12.5  |            8.41 |          5.4  |               35.14 |
| 2024-07      |     1.35 |        11.71 |            6.71 |          6.36 |               41.49 |
| 2024-08      |     1.25 |        13.4  |            8.12 |          6.53 |               48.03 |
| 2024-09      |     1.23 |        11.38 |            6.25 |          6.36 |               54.38 |
| 2024-10      |     1.25 |        12.72 |            7.39 |          6.58 |               60.96 |
| 2024-11      |     1.23 |        11.47 |            7    |          5.7  |               66.66 |
| 2024-12      |     1.29 |        13.13 |            7.08 |          7.34 |               74.01 |
| 2025-01      |     1.31 |        11.83 |            7.53 |          5.61 |               79.62 |
| 2025-02      |     1.14 |        10.67 |            6.48 |          5.33 |               84.94 |
| 2025-03      |     1.34 |        12.8  |            7.82 |          6.33 |               91.27 |

## Q9: Best fund per sub-category by Sharpe ratio (window function), anomalies shown

13 rows.

| sub_category    | scheme_name                                           |   sharpe_ratio |   return_3yr_pct |   max_drawdown_pct | anomaly_flags            |
|:----------------|:------------------------------------------------------|---------------:|-----------------:|-------------------:|:-------------------------|
| Liquid          | ICICI Pru Liquid Fund - Regular - Growth              |           7.68 |             7.68 |              -2.62 | sharpe_gt_3;sortino_gt_5 |
| Short Duration  | HDFC Short Term Debt Fund - Regular - Growth          |           1.84 |             7.37 |              -6.01 | nan                      |
| Gilt            | SBI Magnum Gilt Fund - Regular Plan - Growth          |           1.52 |             6.07 |              -2.3  | nan                      |
| Large Cap       | HDFC Top 100 Fund - Regular Plan - Growth             |           1.06 |            14.84 |             -17.41 | nan                      |
| Large Cap       | Mirae Asset Large Cap Fund - Regular - Growth         |           1.06 |            14.81 |             -17.07 | nan                      |
| Flexi Cap       | Kotak Flexicap Fund - Regular - Growth                |           0.98 |            15.65 |             -19.5  | nan                      |
| Value           | ICICI Pru Value Discovery Fund - Regular - Growth     |           0.98 |            14.76 |             -21.89 | nan                      |
| Mid Cap         | Kotak Emerging Equity Fund - Regular - Growth         |           0.96 |            18.23 |             -21.92 | nan                      |
| Small Cap       | SBI Small Cap Fund - Regular Plan - Growth            |           0.94 |            23.39 |             -13.35 | nan                      |
| Index           | UTI Nifty 50 Index Fund - Regular - Growth            |           0.93 |            12.1  |             -24.42 | nan                      |
| Index/ETF       | Nippon India ETF Nifty 50 BeES                        |           0.91 |            11.77 |             -26.75 | nan                      |
| Large & Mid Cap | Mirae Asset Emerging Bluechip Fund - Regular - Growth |           0.91 |            14.56 |             -33.15 | nan                      |
| ELSS            | Mirae Asset Tax Saver Fund - Regular - Growth         |           0.8  |            13.58 |             -22.62 | nan                      |

## Q10: Trailing 1-year NAV return per fund vs its benchmark (computed from fact_nav / fact_benchmark)

40 rows.

| scheme_name                                        | benchmark_index   |   nav_1yr_return_pct |   bench_1yr_return_pct |   excess_return_pct |   reported_1yr_pct |
|:---------------------------------------------------|:------------------|---------------------:|-----------------------:|--------------------:|-------------------:|
| HDFC Mid-Cap Opportunities Fund - Regular - Growth | NIFTY_MIDCAP150   |                53.23 |                   5.99 |               47.24 |              15.43 |
| SBI Small Cap Fund - Regular Plan - Growth         | BSE_SMALLCAP      |                82.78 |                  39.42 |               43.36 |              24.56 |
| SBI Bluechip Fund - Regular Plan - Growth          | NIFTY100          |                60.44 |                  23.27 |               37.17 |              12.42 |
| Nippon India ETF Nifty 50 BeES                     | NIFTY50           |                22.49 |                 -11.22 |               33.71 |              10.14 |
| UTI Nifty 50 Index Fund - Regular - Growth         | NIFTY50           |                20.21 |                 -11.22 |               31.43 |              13.76 |
| DSP Small Cap Fund - Regular - Growth              | BSE_SMALLCAP      |                65.14 |                  39.42 |               25.72 |              20.2  |
| ABSL Frontline Equity Fund - Regular - Growth      | NIFTY100          |                47.92 |                  23.27 |               24.65 |              14.82 |
| ICICI Pru Midcap Fund - Regular - Growth           | NIFTY_MIDCAP150   |                29.6  |                   5.99 |               23.61 |              14.02 |
| Kotak Emerging Equity Fund - Regular - Growth      | NIFTY_MIDCAP150   |                22.5  |                   5.99 |               16.51 |              17.12 |
| Axis Midcap Fund - Regular - Growth                | NIFTY_MIDCAP150   |                22.26 |                   5.99 |               16.27 |              14.88 |
| DSP Midcap Fund - Regular - Growth                 | NIFTY_MIDCAP150   |                21.48 |                   5.99 |               15.49 |              14.12 |
| Nippon India Large Cap Fund - Regular - Growth     | NIFTY100          |                33.98 |                  23.27 |               10.71 |              15.84 |
| HDFC Mid-Cap Opportunities Fund - Direct - Growth  | NIFTY_MIDCAP150   |                15.44 |                   5.99 |                9.45 |              19.98 |
| ICICI Pru Value Discovery Fund - Regular - Growth  | NIFTY500          |                41.82 |                  36.12 |                5.7  |              16.67 |
| HDFC Top 100 Fund - Direct Plan - Growth           | NIFTY100          |                28.68 |                  23.27 |                5.41 |              11.48 |
