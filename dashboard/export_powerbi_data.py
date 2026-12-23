"""Export the star schema + analytics outputs as CSVs for Power BI (dashboard/powerbi_data/).

Run from the project root:  python dashboard/export_powerbi_data.py
Power BI: Get Data > Folder (or Text/CSV) > dashboard/powerbi_data
"""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dashboard" / "powerbi_data"
TABLES = ["dim_fund", "dim_date", "fact_nav", "fact_transactions", "fact_performance", "fact_aum",
          "fact_sip_inflows", "fact_category_inflows", "fact_folio_count", "fact_holdings", "fact_benchmark"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ROOT / "bluestock_mf.db")
    for t in TABLES:
        df = pd.read_sql_query(f"SELECT * FROM {t}", con)
        if "date_key" in df.columns and t != "dim_date":
            # Power BI relates on a real date column more easily than an integer key
            df.insert(1, "date", pd.to_datetime(df["date_key"].astype(str), format="%Y%m%d").dt.strftime("%Y-%m-%d"))
        df.to_csv(OUT / f"{t}.csv", index=False)
        print(f"{t:24s} {len(df):>7,} rows")
    con.close()
    for name in ["fund_scorecard", "var_cvar_report", "alpha_beta", "sector_hhi"]:
        src = ROOT / "reports" / f"{name}.csv"
        if src.exists():
            pd.read_csv(src).to_csv(OUT / f"{name}.csv", index=False)
            print(f"{name:24s} copied")
    # Industry-wide headline KPIs from the task brief (the dataset itself covers only 10 AMCs)
    pd.DataFrame([
        {"kpi": "Total industry AUM", "value": 81, "unit": "lakh crore", "as_of": "2025-12"},
        {"kpi": "Monthly SIP inflow", "value": 31002, "unit": "crore", "as_of": "2025-12"},
        {"kpi": "Total folios", "value": 26.12, "unit": "crore", "as_of": "2025-12"},
        {"kpi": "Number of schemes", "value": 1908, "unit": "schemes", "as_of": "2025-12"},
    ]).to_csv(OUT / "industry_kpis.csv", index=False)
    print("industry_kpis.csv written")


if __name__ == "__main__":
    main()
