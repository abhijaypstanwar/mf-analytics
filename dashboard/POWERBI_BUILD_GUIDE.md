# Power BI dashboard: build guide (bluestock_mf_dashboard.pbix)

Power BI Desktop runs only on Windows, so build the `.pbix` on your PC by following these steps. Everything it
needs is in this folder:

| File | Use |
|---|---|
| `powerbi_data/*.csv` | Star schema tables + analytics outputs (regenerate with `python dashboard/export_powerbi_data.py`) |
| `bluestock_theme.json` | Colour theme (navy/blue palette). If Bluestock gave you official brand hex codes, replace `dataColors` with them |
| `DAX_measures.md` | Every measure used below, ready to paste |
| `pdf_to_png.py` | Turns the exported `Dashboard.pdf` into one PNG per page |

Time needed: about 2–3 hours.

---

## Task 1: Load the data and build relationships

1. **Home > Get data > Text/CSV**, and load these tables from `dashboard/powerbi_data/`:
   `dim_fund`, `dim_date`, `fact_nav`, `fact_transactions`, `fact_performance`, `fact_aum`,
   `fact_sip_inflows`, `fact_category_inflows`, `fact_benchmark`, `fact_folio_count`, `fund_scorecard`, `industry_kpis`.
   The core 8 are dim_fund, dim_date, fact_nav, fact_transactions, fact_performance, fact_aum, fact_sip_inflows and fact_benchmark.
   *(Alternative: install the SQLite ODBC driver from http://www.ch-werner.de/sqliteodbc/, then use Get data > ODBC and point it at `bluestock_mf.db`.)*
2. Click **Transform data** and check the column types:
   - `dim_date[full_date]` and every `date` column must be **Date**.
   - `amfi_code` must be **Whole number** in every table.
   - Click **Close & Apply**.
3. Check row counts in **Table view**. They should be: dim_fund 40, dim_date 1,612, fact_nav 64,320, fact_transactions 32,778,
   fact_performance 40, fact_aum 90, fact_sip_inflows 48, fact_benchmark 8,050.
4. Open **Model view** and drag these relationships. All are many-to-one with single cross-filter direction:

   | From (many) | To (one) |
   |---|---|
   | fact_nav[amfi_code] | dim_fund[amfi_code] |
   | fact_transactions[amfi_code] | dim_fund[amfi_code] |
   | fact_performance[amfi_code] | dim_fund[amfi_code] (1:1 is fine) |
   | fund_scorecard[amfi_code] | dim_fund[amfi_code] |
   | fact_nav[date] | dim_date[full_date] |
   | fact_transactions[date] | dim_date[full_date] |
   | fact_aum[date] | dim_date[full_date] |
   | fact_sip_inflows[date] | dim_date[full_date] |
   | fact_category_inflows[date] | dim_date[full_date] |
   | fact_benchmark[date] | dim_date[full_date] |
   | fact_folio_count[date] | dim_date[full_date] |

5. Right-click `dim_date` and choose **Mark as date table**, using `full_date`.
6. Create a measures table with **Home > Enter data**, name it `_Measures`, then paste the measures from `DAX_measures.md`.
7. Apply the theme with **View > Themes > Browse for themes > bluestock_theme.json**.

## Task 2: Page 1, Industry Overview

- **Title bar:** add a text box "Indian MF Industry Overview" and insert the Bluestock logo with **Insert > Image**. Use the logo PNG from your internship kit or the Bluestock website.
- **4 KPI cards (Card visual):**
  - `[Industry AUM (L Cr)]` shows ₹81L Cr
  - `[Latest SIP Inflow (Cr)]` shows ₹31,002 Cr
  - `[Latest Folios (Cr)]` shows 26.12 Cr
  - `[Industry Schemes]` shows 1,908
  > The dataset covers only 10 AMCs, whose combined AUM is ₹62.7L Cr across 1,522 schemes. The ₹81L Cr and 1,908 headline figures are industry-wide numbers from the brief, so they come from `industry_kpis.csv`. Add `[AUM 10 AMCs (L Cr)]` as a subtitle card so both are visible.
- **Line chart:** X = `dim_date[full_date]` (Date hierarchy: Year, Quarter, Month), Y = `[Total AUM (L Cr)]`. Filter years 2022–2025.
- **Clustered bar chart:** Y = `fact_aum[fund_house]`, X = `[Latest AUM by AMC (L Cr)]`, sorted descending. Turn on data labels.

## Task 3: Page 2, Fund Performance

- **Scatter chart:** X = `fact_performance[return_3yr_pct]`, Y = `fact_performance[std_dev_ann_pct]`, Size = `fact_performance[aum_crore]`,
  Values/Details = `dim_fund[scheme_name]`, Legend = `dim_fund[sub_category]`.
- **Scorecard table (Table visual):** `dim_fund[scheme_name]`, `fund_scorecard[score]`, `fund_scorecard[rank]`, `cagr_3y_pct`, `sharpe`,
  `alpha_annual_pct`, `expense_ratio_pct`, `max_drawdown_pct`. Columns are sortable by clicking the header. Add **Conditional formatting > Data bars** on `score`.
- **NAV vs benchmark (Line chart):** X = `dim_date[full_date]`, Y = `[NAV Rebased]`, `[NIFTY 100 Rebased]` and `[NIFTY 50 Rebased]`.
  Pick one fund with a slicer, and the lines start at 100 on the first selected date.
- **Slicers:** `dim_fund[fund_house]`, `dim_fund[sub_category]` (or `category`) and `dim_fund[plan]`. Use the Dropdown style and sync them across pages via **View > Sync slicers**.

## Task 4: Page 3, Investor Analytics

- **Bar chart:** Y = `fact_transactions[state]`, X = `[Transaction Amount (Cr)]`.
- **Donut:** Legend = `fact_transactions[transaction_type]`, Values = `[Transaction Amount (Cr)]`.
- **Column chart:** X = `fact_transactions[age_group]`, Y = `[Avg SIP Amount]`.
- **Line chart:** X = `dim_date[full_date]` (Month level), Y = `[Transaction Count]`, Legend = `transaction_type`.
- **Slicers:** `state`, `age_group` and `city_tier`.

## Task 5: Page 4, SIP & Market Trends

- **Line and clustered column chart (dual axis):** X = `dim_date[year_month]`, Column y-axis = `[SIP Inflow (Cr)]`, Line y-axis = `[NIFTY 50 Close]`.
  Filter `dim_date[year]` to 2022–2025. In Format > Y-axis, turn on **Secondary axis**.
- **Category inflow heatmap (Matrix):** Rows = `fact_category_inflows[category]`, Columns = `dim_date[year_month]`, Values = `[Net Inflow (Cr)]`.
  Then go to **Conditional formatting > Background color > Gradient** (light blue to navy) and turn off subtotals.
- **Top 5 categories FY25 (Bar chart):** Y = `category`, X = `[Net Inflow (Cr)]`, with a visual filter `dim_date[fiscal_year] = FY2024-25`.
  In the Filters pane, set `category` to **Top N = 5 by [Net Inflow (Cr)]**.

## Task 6: Interactivity

1. **Drill-through page:** add a new page called **NAV Detail**.
   - In the Drill through well, add `dim_fund[scheme_name]`.
   - Add a card with the scheme name, cards for `[Latest NAV]`, `[NAV 1Y Return %]` and `[Max Drawdown %]`, a line chart of `[Avg NAV]` by date with a date-range slicer, and a table of `fact_holdings`. Load that table too if you want holdings.
   - Power BI adds a Back button automatically.
   - To test it, on Page 2 right-click a row in the scorecard table and choose **Drill through > NAV Detail**.
2. **Tooltips:** they're on by default. For each visual, use **Format > Tooltips** and drag extra fields into the Tooltips well, such as `plan`, `expense_ratio_pct` and `sharpe` on the scatter. For a richer one, build a small page with Page information > **Allow use as tooltip** on and canvas size Tooltip, then pick it under Format > Tooltips > Page.
3. **Theme and logo:** apply the theme from Task 1. Copy the logo and title bar to every page.
4. **Navigation (optional):** use **Insert > Buttons > Navigator > Page navigator** across the top.

## Task 7: Export

1. **File > Save as** `bluestock_mf_dashboard.pbix` in `dashboard/`.
2. **File > Export > Export to PDF** and save it as `dashboard/Dashboard.pdf`. All pages are included.
3. Run this from the project root:
   ```
   pip install pymupdf
   python dashboard/pdf_to_png.py dashboard/Dashboard.pdf
   ```
   It writes `dashboard/screenshots/page_1.png` … `page_5.png`. The first 4 are your page screenshots.
   You can also take each page with **Win + Shift + S** while viewing it in Focus mode.
4. Commit:
   ```
   git add dashboard
   git commit -m "Dashboard: Power BI report + exports"
   git push
   ```
