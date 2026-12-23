# DAX measures for bluestock_mf_dashboard.pbix

Create each measure in the `_Measures` table: **Modeling > New measure**, then paste.

## Page 1: Industry overview

```DAX
Industry AUM (L Cr) =
CALCULATE ( MAX ( industry_kpis[value] ), industry_kpis[kpi] = "Total industry AUM" )

Industry Schemes =
CALCULATE ( MAX ( industry_kpis[value] ), industry_kpis[kpi] = "Number of schemes" )

Total AUM (L Cr) =
SUM ( fact_aum[aum_lakh_crore] )

AUM 10 AMCs (L Cr) =
VAR LastSnap = CALCULATE ( MAX ( fact_aum[date] ), ALL ( dim_date ) )
RETURN CALCULATE ( SUM ( fact_aum[aum_lakh_crore] ), ALL ( dim_date ), fact_aum[date] = LastSnap )

Latest AUM by AMC (L Cr) =
VAR LastSnap = CALCULATE ( MAX ( fact_aum[date] ), ALL ( dim_date ) )
RETURN CALCULATE ( SUM ( fact_aum[aum_lakh_crore] ), ALL ( dim_date ), fact_aum[date] = LastSnap )

Schemes 10 AMCs =
VAR LastSnap = CALCULATE ( MAX ( fact_aum[date] ), ALL ( dim_date ) )
RETURN CALCULATE ( SUM ( fact_aum[num_schemes] ), ALL ( dim_date ), fact_aum[date] = LastSnap )

Latest SIP Inflow (Cr) =
VAR LastM = CALCULATE ( MAX ( fact_sip_inflows[date] ), ALL ( dim_date ) )
RETURN CALCULATE ( SUM ( fact_sip_inflows[sip_inflow_crore] ), ALL ( dim_date ), fact_sip_inflows[date] = LastM )

Latest Folios (Cr) =
VAR LastM = CALCULATE ( MAX ( fact_folio_count[date] ), ALL ( dim_date ) )
RETURN CALCULATE ( SUM ( fact_folio_count[total_folios_crore] ), ALL ( dim_date ), fact_folio_count[date] = LastM )
```

## Page 2: Fund performance

```DAX
Avg NAV =
CALCULATE ( AVERAGE ( fact_nav[nav] ), fact_nav[is_trading_day] = 1 )

NAV Rebased =
VAR FirstDate = CALCULATE ( MIN ( fact_nav[date] ), ALLSELECTED ( dim_date ) )
VAR FirstNav  = CALCULATE ( AVERAGE ( fact_nav[nav] ), ALLSELECTED ( dim_date ), fact_nav[date] = FirstDate )
RETURN DIVIDE ( AVERAGE ( fact_nav[nav] ), FirstNav ) * 100

NIFTY 100 Rebased =
VAR FirstDate = CALCULATE ( MIN ( fact_benchmark[date] ), ALLSELECTED ( dim_date ), fact_benchmark[index_name] = "NIFTY100" )
VAR FirstVal  = CALCULATE ( AVERAGE ( fact_benchmark[close_value] ), ALLSELECTED ( dim_date ),
                            fact_benchmark[index_name] = "NIFTY100", fact_benchmark[date] = FirstDate )
RETURN DIVIDE ( CALCULATE ( AVERAGE ( fact_benchmark[close_value] ), fact_benchmark[index_name] = "NIFTY100" ), FirstVal ) * 100

NIFTY 50 Rebased =
VAR FirstDate = CALCULATE ( MIN ( fact_benchmark[date] ), ALLSELECTED ( dim_date ), fact_benchmark[index_name] = "NIFTY50" )
VAR FirstVal  = CALCULATE ( AVERAGE ( fact_benchmark[close_value] ), ALLSELECTED ( dim_date ),
                            fact_benchmark[index_name] = "NIFTY50", fact_benchmark[date] = FirstDate )
RETURN DIVIDE ( CALCULATE ( AVERAGE ( fact_benchmark[close_value] ), fact_benchmark[index_name] = "NIFTY50" ), FirstVal ) * 100

Avg Expense Ratio % =
AVERAGE ( dim_fund[expense_ratio_pct] )

Avg Fund Score =
AVERAGE ( fund_scorecard[score] )
```

## Page 3: Investor analytics

```DAX
Transaction Amount (Cr) =
DIVIDE ( SUM ( fact_transactions[amount_inr] ), 1e7 )

Transaction Count =
COUNTROWS ( fact_transactions )

Avg SIP Amount =
CALCULATE ( AVERAGE ( fact_transactions[amount_inr] ), fact_transactions[transaction_type] = "SIP" )

Net Flow (Cr) =
DIVIDE ( SUM ( fact_transactions[signed_amount_inr] ), 1e7 )

Unique Investors =
DISTINCTCOUNT ( fact_transactions[investor_id] )
```

## Page 4: SIP and market trends

```DAX
SIP Inflow (Cr) =
SUM ( fact_sip_inflows[sip_inflow_crore] )

NIFTY 50 Close =
VAR LastDay = CALCULATE ( MAX ( fact_benchmark[date] ), fact_benchmark[index_name] = "NIFTY50" )
RETURN CALCULATE ( AVERAGE ( fact_benchmark[close_value] ), fact_benchmark[index_name] = "NIFTY50", fact_benchmark[date] = LastDay )

Net Inflow (Cr) =
SUM ( fact_category_inflows[net_inflow_crore] )

SIP YoY Growth % =
VAR Cur  = [SIP Inflow (Cr)]
VAR Prev = CALCULATE ( [SIP Inflow (Cr)], DATEADD ( dim_date[full_date], -1, YEAR ) )
RETURN DIVIDE ( Cur - Prev, Prev ) * 100
```

## NAV Detail drill-through page

```DAX
Latest NAV =
VAR LastDay = CALCULATE ( MAX ( fact_nav[date] ), fact_nav[is_trading_day] = 1 )
RETURN CALCULATE ( AVERAGE ( fact_nav[nav] ), fact_nav[date] = LastDay )

NAV 1Y Return % =
VAR LastDay  = CALCULATE ( MAX ( fact_nav[date] ), ALL ( dim_date ), fact_nav[is_trading_day] = 1 )
VAR NavEnd   = CALCULATE ( AVERAGE ( fact_nav[nav] ), ALL ( dim_date ), fact_nav[date] = LastDay )
VAR NavStart = CALCULATE ( AVERAGE ( fact_nav[nav] ), ALL ( dim_date ), fact_nav[date] = EDATE ( LastDay, -12 ) )
RETURN DIVIDE ( NavEnd, NavStart ) * 100 - 100

Max Drawdown % =
MAX ( fund_scorecard[max_drawdown_pct] )
```

`fact_nav` has a row for every calendar day (weekends forward-filled), so `EDATE(LastDay, -12)` always finds a NAV.
