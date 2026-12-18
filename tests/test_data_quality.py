"""Data-quality checks. Run: pytest -q   (from project root)

Hard checks must pass. Known synthetic-data quirks are asserted as 'xfail-style'
documented expectations so a data refresh that changes them gets noticed.
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_ingestion import load_all  # noqa: E402


@pytest.fixture(scope="module")
def d():
    return load_all()


def test_all_ten_datasets_load(d):
    assert len(d) == 10 and all(len(df) > 0 for df in d.values())


def test_master_codes_unique_and_six_digit(d):
    c = d["fund_master"].amfi_code.astype(int)
    assert c.is_unique and c.between(100000, 999999).all()


def test_every_master_code_in_nav_history(d):
    assert set(d["fund_master"].amfi_code) <= set(d["nav_history"].amfi_code)


def test_no_orphan_codes_in_other_tables(d):
    m = set(d["fund_master"].amfi_code)
    for t in ["nav_history", "scheme_performance", "portfolio_holdings", "investor_transactions"]:
        assert set(d[t].amfi_code) <= m, t


def test_nav_no_duplicates_nonpositive_or_nulls(d):
    n = d["nav_history"]
    assert not n.duplicated(["amfi_code", "date"]).any()
    assert (n.nav > 0).all() and n.nav.notna().all()


def test_nav_equal_history_length_per_scheme(d):
    assert d["nav_history"].groupby("amfi_code").size().nunique() == 1


def test_nav_no_extreme_daily_moves(d):
    n = d["nav_history"].sort_values(["amfi_code", "date"])
    assert (n.groupby("amfi_code").nav.pct_change().dropna().abs() < 0.10).all()


def test_aum_units_consistent(d):
    a = d["aum_by_fund_house"]
    assert ((a.aum_lakh_crore * 1e5 - a.aum_crore).abs() <= 1).all()


def test_holdings_weights_sum_to_100(d):
    w = d["portfolio_holdings"].groupby("amfi_code").weight_pct.sum()
    assert ((w - 100).abs() < 0.1).all()


def test_transactions_amounts_positive_and_types_known(d):
    t = d["investor_transactions"]
    assert (t.amount_inr > 0).all()
    assert set(t.transaction_type) == {"SIP", "Lumpsum", "Redemption"}


def test_master_vs_performance_consistent(d):
    m = d["fund_master"].merge(d["scheme_performance"], on="amfi_code", suffixes=("_m", "_p"))
    assert (m.expense_ratio_pct_m == m.expense_ratio_pct_p).all()
    assert (m.risk_category == m.risk_grade).all()


# ---- documented known quirks (fail => data changed, re-review) ----
def test_known_sip_outlier_2025_04(d):
    s = d["monthly_sip_inflows"]
    assert (s.new_sip_accounts_lakh > 30).sum() == 1


def test_known_holdings_over_10pct_cap(d):
    assert (d["portfolio_holdings"].weight_pct > 10).sum() > 0
