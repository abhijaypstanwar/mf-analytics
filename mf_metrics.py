"""Shared loaders and risk/return metrics used by the notebooks and recommender.py.

All return maths uses trading days only (fact_nav rows with is_trading_day = 1),
so forward-filled weekends never count as zero-return days.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent
PROC = ROOT / "data" / "processed"
CHARTS = ROOT / "reports" / "charts"
OUTPUTS = ROOT / "reports"

TRADING_DAYS = 252
RF_ANNUAL = 0.065                      # RBI repo rate proxy
RF_DAILY = RF_ANNUAL / TRADING_DAYS

KEY_FUNDS = {                          # the 5 key schemes from Day 1
    119551: "SBI Bluechip",
    120503: "ICICI Pru Bluechip",
    118632: "Nippon Large Cap",
    119092: "Axis Bluechip",
    120841: "Kotak Bluechip",
}


def load(name):
    df = pd.read_csv(PROC / f"{name}.csv")
    for c in ("date", "month", "transaction_date", "portfolio_date", "launch_date"):
        if c in df.columns:
            df[c] = pd.to_datetime(df[c])
    return df


def fund_master():
    return load("fund_master").set_index("amfi_code")


def nav_wide(trading_only=True):
    """NAV matrix: index = date, columns = amfi_code."""
    nav = load("nav_history")
    if trading_only:
        nav = nav[nav["is_trading_day"] == 1]
    return nav.pivot(index="date", columns="amfi_code", values="nav").sort_index()


def daily_returns(nav=None):
    """daily_return = nav_t / nav_(t-1) - 1."""
    nav = nav_wide() if nav is None else nav
    return nav / nav.shift(1) - 1


def benchmark_wide():
    b = load("benchmark_indices")
    return b.pivot(index="date", columns="index_name", values="close_value").sort_index()


def cagr(nav: pd.Series, years: int):
    """CAGR = (NAV_end / NAV_start) ** (1 / n) - 1, start = last trading day on/before end - n years.
    Returns NaN when the history is shorter than n years."""
    nav = nav.dropna()
    end_date = nav.index[-1]
    start_target = end_date - pd.DateOffset(years=years)
    if nav.index[0] > start_target:
        return np.nan
    start = nav[nav.index <= start_target].iloc[-1]
    return (nav.iloc[-1] / start) ** (1 / years) - 1


def sharpe(r: pd.Series, rf_daily=RF_DAILY):
    """(mean(Rp) - Rf) / std(Rp) * sqrt(252), on daily returns."""
    r = r.dropna()
    return (r.mean() - rf_daily) / r.std() * np.sqrt(TRADING_DAYS)


def sortino(r: pd.Series, rf_daily=RF_DAILY):
    """Like Sharpe, but the denominator is the std of negative-return days only."""
    r = r.dropna()
    downside = r[r < 0].std()
    return (r.mean() - rf_daily) / downside * np.sqrt(TRADING_DAYS)


def alpha_beta(fund_r: pd.Series, bench_r: pd.Series):
    """OLS of fund returns on benchmark returns (scipy.stats.linregress).
    alpha = intercept x 252 (annualised), beta = slope."""
    df = pd.concat([fund_r, bench_r], axis=1, join="inner").dropna()
    res = stats.linregress(df.iloc[:, 1], df.iloc[:, 0])
    return {"alpha_annual": res.intercept * TRADING_DAYS, "beta": res.slope,
            "r_squared": res.rvalue ** 2, "p_value_beta": res.pvalue, "n_obs": len(df)}


def max_drawdown(nav: pd.Series):
    """min(NAV / running_max - 1) plus the peak and trough dates of that drawdown,
    and the recovery date (first date back at the old peak), if any."""
    nav = nav.dropna()
    dd = nav / nav.cummax() - 1
    trough = dd.idxmin()
    peak = nav[:trough].idxmax()
    after = nav[trough:]
    recovered = after[after >= nav[peak]]
    return {"max_drawdown": dd.min(), "peak_date": peak, "trough_date": trough,
            "recovery_date": recovered.index[0] if len(recovered) else pd.NaT,
            "drawdown_days": (trough - peak).days}


def var_cvar(r: pd.Series, level=0.95):
    """Historical VaR = 5th percentile of daily returns; CVaR = mean of returns below it."""
    r = r.dropna()
    var = r.quantile(1 - level)
    return var, r[r <= var].mean()


def tracking_error(fund_r: pd.Series, bench_r: pd.Series):
    """std(fund_return - benchmark_return) x sqrt(252)."""
    diff = (fund_r - bench_r).dropna()
    return diff.std() * np.sqrt(TRADING_DAYS)


def save_plotly(fig, name, width=1200, height=600):
    """Write a Plotly figure to reports/charts/<name>.png (needs kaleido + Chrome)."""
    CHARTS.mkdir(parents=True, exist_ok=True)
    try:
        fig.write_image(CHARTS / f"{name}.png", width=width, height=height, scale=2)
    except Exception as e:  # kaleido / Chrome missing on this machine
        print(f"PNG export skipped for {name}: {e}. Run `pip install kaleido` "
              "and `plotly_get_chrome` to enable it.")


def save_mpl(fig, name):
    CHARTS.mkdir(parents=True, exist_ok=True)
    fig.savefig(CHARTS / f"{name}.png", dpi=150, bbox_inches="tight")
