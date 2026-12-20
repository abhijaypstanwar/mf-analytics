"""Day 2 - build bluestock_mf.db from data/processed/ using SQLAlchemy + df.to_sql().

Run: python clean_data.py && python load_db.py
1. Creates the star schema from sql/schema.sql (PKs, FKs, CHECKs).
2. Builds dim_date and appends every cleaned CSV with df.to_sql(if_exists="append").
3. Verifies row counts (raw CSV vs cleaned CSV vs DB table) and FK integrity,
   writes reports/day2_load_report.md and exits non-zero on any mismatch.
"""
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, event, text

ROOT = Path(__file__).resolve().parent
PROC = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
DB_PATH = ROOT / "bluestock_mf.db"
SCHEMA = ROOT / "sql" / "schema.sql"

# table -> (processed csv, raw csv, date column replaced by date_key)
TABLES = {
    "dim_fund": ("fund_master", "01_fund_master.csv", None),
    "fact_nav": ("nav_history", "02_nav_history.csv", "date"),
    "fact_aum": ("aum_by_fund_house", "03_aum_by_fund_house.csv", "date"),
    "fact_sip_inflows": ("monthly_sip_inflows", "04_monthly_sip_inflows.csv", "month"),
    "fact_category_inflows": ("category_inflows", "05_category_inflows.csv", "month"),
    "fact_folio_count": ("industry_folio_count", "06_industry_folio_count.csv", "month"),
    "fact_performance": ("scheme_performance", "07_scheme_performance.csv", None),
    "fact_transactions": ("investor_transactions", "08_investor_transactions.csv", "transaction_date"),
    "fact_holdings": ("portfolio_holdings", "09_portfolio_holdings.csv", "portfolio_date"),
    "fact_benchmark": ("benchmark_indices", "10_benchmark_indices.csv", "date"),
}


def get_engine(path=DB_PATH):
    engine = create_engine(f"sqlite:///{path}")

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys = ON")

    return engine


def date_key(s):
    return pd.to_datetime(s).dt.strftime("%Y%m%d").astype(int)


def build_dim_date(frames):
    dates = []
    for table, (_, _, col) in TABLES.items():
        if col:
            dates.append(pd.to_datetime(frames[table][col]))
    lo = min(d.min() for d in dates).replace(day=1)
    hi = max(d.max() for d in dates) + pd.offsets.MonthEnd(0)
    d = pd.Series(pd.date_range(lo, hi, freq="D"))
    fy_start = d.dt.year.where(d.dt.month >= 4, d.dt.year - 1)
    return pd.DataFrame({
        "date_key": d.dt.strftime("%Y%m%d").astype(int),
        "full_date": d.dt.strftime("%Y-%m-%d"),
        "year": d.dt.year,
        "quarter": d.dt.quarter,
        "month": d.dt.month,
        "month_name": d.dt.month_name(),
        "year_month": d.dt.strftime("%Y-%m"),
        "day": d.dt.day,
        "day_of_week": d.dt.dayofweek,
        "day_name": d.dt.day_name(),
        "is_weekend": (d.dt.dayofweek >= 5).astype(int),
        "is_month_end": d.dt.is_month_end.astype(int),
        "fiscal_year": "FY" + fy_start.astype(str) + "-" + ((fy_start + 1) % 100).astype(str).str.zfill(2),
    })


def shape_for_table(table, df):
    col = TABLES[table][2]
    if col:
        df = df.copy()
        df.insert(0, "date_key", date_key(df[col]))
        df = df.drop(columns=[col])
    if table == "fact_performance":   # descriptive columns live in dim_fund
        df = df.drop(columns=["scheme_name", "fund_house", "category", "plan"])
    return df


def main():
    if DB_PATH.exists():
        DB_PATH.unlink()
    engine = get_engine()
    with engine.begin() as conn:
        conn.connection.executescript(SCHEMA.read_text(encoding="utf-8"))

    frames = {t: pd.read_csv(PROC / f"{csv}.csv") for t, (csv, *_) in TABLES.items()}
    dim_date = build_dim_date(frames)

    with engine.begin() as conn:
        dim_date.to_sql("dim_date", conn, if_exists="append", index=False)
        frames["dim_fund"].to_sql("dim_fund", conn, if_exists="append", index=False)
        for table in TABLES:
            if table == "dim_fund":
                continue
            shape_for_table(table, frames[table]).to_sql(
                table, conn, if_exists="append", index=False, chunksize=5000)

    # ------------------------------------------------------------ verification
    lines = ["# Day 2 load report", "", f"Database: `{DB_PATH.name}`", "",
             "| table | raw CSV rows | cleaned CSV rows | DB rows | cleaned = DB |",
             "|---|---:|---:|---:|:---:|"]
    ok = True
    with engine.connect() as conn:
        for table, (_, raw, _) in TABLES.items():
            raw_n = len(pd.read_csv(RAW / raw))
            clean_n = len(frames[table])
            db_n = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
            match = clean_n == db_n
            ok &= match
            lines.append(f"| {table} | {raw_n} | {clean_n} | {db_n} | {'yes' if match else 'NO'} |")
            print(f"{table:24s} raw={raw_n:6d} clean={clean_n:6d} db={db_n:6d} {'OK' if match else 'MISMATCH'}")
        dd = conn.execute(text("SELECT COUNT(*) FROM dim_date")).scalar()
        lines.append(f"| dim_date | - | (generated) | {dd} | yes |")

        trading = conn.execute(text("SELECT COUNT(*) FROM fact_nav WHERE is_trading_day = 1")).scalar()
        raw_nav = len(pd.read_csv(RAW / "02_nav_history.csv"))
        ok &= trading == raw_nav
        fk = conn.execute(text("PRAGMA foreign_key_check")).fetchall()
        ok &= not fk
        integrity = conn.execute(text("PRAGMA integrity_check")).scalar()
        ok &= integrity == "ok"

    lines += ["", f"- fact_nav trading-day rows = {trading}, raw nav_history rows = {raw_nav} "
                  f"-> {'match' if trading == raw_nav else 'MISMATCH'}. The extra fact_nav rows are "
                  "forward-filled weekends (`is_trading_day = 0`).",
              f"- PRAGMA foreign_key_check: {len(fk)} violations",
              f"- PRAGMA integrity_check: {integrity}",
              f"- Overall: {'PASS' if ok else 'FAIL'}", ""]
    (ROOT / "reports" / "day2_load_report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"trading-day NAV rows {trading} vs raw {raw_nav}; FK violations {len(fk)}; integrity {integrity}")
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
