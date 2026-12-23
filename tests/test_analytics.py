"""Checks on mf_metrics formulas and the analytics outputs. Run: pytest -q"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import mf_metrics as m  # noqa: E402
import recommender  # noqa: E402


def test_cagr_on_known_series():
    idx = pd.bdate_range("2020-01-01", "2023-01-02")
    nav = pd.Series(np.linspace(100, 133.1, len(idx)), index=idx)
    assert m.cagr(nav, 3) == pytest.approx(0.10, abs=0.002)
    assert np.isnan(m.cagr(nav, 5))


def test_drawdown_and_var():
    nav = pd.Series([100, 120, 90, 95, 130], index=pd.date_range("2024-01-01", periods=5))
    dd = m.max_drawdown(nav)
    assert dd["max_drawdown"] == pytest.approx(-0.25)
    assert dd["peak_date"] == nav.index[1] and dd["trough_date"] == nav.index[2]
    r = pd.Series(np.arange(-50, 50) / 1000)
    var, cvar = m.var_cvar(r)
    assert var == pytest.approx(r.quantile(0.05)) and cvar < var


def test_sharpe_sortino_sign():
    rng = np.random.default_rng(0)
    r = pd.Series(rng.normal(0.001, 0.01, 1000))
    assert m.sharpe(r) > 0 and m.sortino(r) > m.sharpe(r)


@pytest.mark.skipif(not (ROOT / "reports" / "fund_scorecard.csv").exists(), reason="run the notebooks first")
def test_scorecard_and_reports():
    sc = pd.read_csv(ROOT / "reports" / "fund_scorecard.csv")
    assert len(sc) == 40 and sc["score"].between(0, 100).all()
    assert len(pd.read_csv(ROOT / "reports" / "alpha_beta.csv")) == 40
    assert len(pd.read_csv(ROOT / "reports" / "var_cvar_report.csv")) == 40


def test_recommender_respects_risk_grade():
    table = recommender.fund_table("reported")
    for appetite, grades in recommender.RISK_MAP.items():
        rec = recommender.recommend(appetite, 3, table=table)
        assert len(rec) == 3 and rec["risk_grade"].isin(grades).all()
        assert rec["sharpe"].is_monotonic_decreasing
