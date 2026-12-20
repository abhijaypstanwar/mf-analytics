"""Day 2 checks on the cleaned CSVs and bluestock_mf.db. Run: pytest -q
Requires: python clean_data.py && python load_db.py
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
DB = ROOT / "bluestock_mf.db"

sys.path.insert(0, str(ROOT))

pytestmark = pytest.mark.skipif(not DB.exists(), reason="run clean_data.py and load_db.py first")


@pytest.fixture(scope="module")
def con():
    c = sqlite3.connect(DB)
    yield c
    c.close()


def q(con, sql):
    return con.execute(sql).fetchone()[0]


def test_ten_cleaned_csvs():
    assert len(list(PROC.glob("*.csv"))) == 10


def test_nav_clean(con):
    assert q(con, "SELECT COUNT(*) FROM fact_nav WHERE nav <= 0 OR nav IS NULL") == 0
    assert q(con, "SELECT COUNT(*) FROM fact_nav WHERE is_trading_day = 1") == 46000
    # every scheme has a NAV on every calendar day of its range
    gaps = q(con, """SELECT COUNT(*) FROM (SELECT amfi_code, COUNT(*) n,
                     julianday(MAX(d.full_date)) - julianday(MIN(d.full_date)) + 1 span
                     FROM fact_nav JOIN dim_date d USING (date_key) GROUP BY amfi_code) WHERE n <> span""")
    assert gaps == 0


def test_transactions_clean(con):
    assert q(con, "SELECT COUNT(*) FROM fact_transactions WHERE amount_inr <= 0") == 0
    types = {r[0] for r in con.execute("SELECT DISTINCT transaction_type FROM fact_transactions")}
    assert types <= {"SIP", "Lumpsum", "Redemption"}
    kyc = {r[0] for r in con.execute("SELECT DISTINCT kyc_status FROM fact_transactions")}
    assert kyc <= {"Verified", "Pending", "Rejected", "Unknown"}


def test_performance_flags(con):
    assert q(con, "SELECT COUNT(*) FROM fact_performance WHERE expense_ratio_in_range = 0") == 0
    assert q(con, "SELECT COUNT(*) FROM fact_performance WHERE is_anomaly = 1") == 3


def test_row_counts_match_cleaned_csvs(con):
    pairs = {"dim_fund": "fund_master", "fact_nav": "nav_history", "fact_transactions": "investor_transactions",
             "fact_performance": "scheme_performance", "fact_aum": "aum_by_fund_house",
             "fact_sip_inflows": "monthly_sip_inflows", "fact_category_inflows": "category_inflows",
             "fact_folio_count": "industry_folio_count", "fact_holdings": "portfolio_holdings",
             "fact_benchmark": "benchmark_indices"}
    for table, csv in pairs.items():
        assert q(con, f"SELECT COUNT(*) FROM {table}") == len(pd.read_csv(PROC / f"{csv}.csv")), table


def test_foreign_keys_hold(con):
    assert con.execute("PRAGMA foreign_key_check").fetchall() == []


def test_queries_all_run(con):
    import run_queries
    for title, sql in run_queries.split_queries((ROOT / "sql" / "queries.sql").read_text()):
        assert pd.read_sql_query(sql, con).shape[0] > 0, title


def test_cleaning_rules_on_dirty_sample():
    """The real file is already clean, so prove the rules fix messy input."""
    import clean_data as cd
    s = pd.Series(["sip", " Lump Sum", "REDEEM", "Systematic", "bonus"]).str.strip().str.lower()
    assert s.map(cd.TXN_TYPE_MAP).tolist()[:4] == ["SIP", "Lumpsum", "Redemption", "SIP"]
    assert pd.isna(s.map(cd.TXN_TYPE_MAP).iloc[4])
    d = cd.parse_dates(pd.Series(["2024-03-05", "05/03/2024", "5-Mar-2024", "garbage"]))
    assert d.iloc[:3].dt.strftime("%Y-%m-%d").tolist() == ["2024-03-05"] * 3
    assert pd.isna(d.iloc[3])
