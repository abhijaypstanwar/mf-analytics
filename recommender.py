"""Simple fund recommender: top N funds by Sharpe ratio within a risk appetite.

Usage:
    python recommender.py                 # asks for Low / Moderate / High
    python recommender.py --risk High --top 3
    python recommender.py --risk Low --source reported   # use scheme_performance.csv Sharpe

Risk appetite -> risk_grade mapping (SEBI riskometer levels in the data):
    Low      -> Low
    Moderate -> Moderate, Moderately High
    High     -> High, Very High
Sharpe is computed from NAV history by default (Rf = 6.5%, see mf_metrics.py).
"""
import argparse

import pandas as pd

import mf_metrics as m

RISK_MAP = {
    "Low": ["Low"],
    "Moderate": ["Moderate", "Moderately High"],
    "High": ["High", "Very High"],
}


def fund_table(source="computed"):
    fm = m.fund_master()
    perf = m.load("scheme_performance").set_index("amfi_code")
    df = fm[["scheme_name", "fund_house", "sub_category", "plan", "expense_ratio_pct"]].copy()
    df["risk_grade"] = perf["risk_grade"]
    if source == "computed":
        rets = m.daily_returns()
        df["sharpe"] = rets.apply(m.sharpe)
        nav = m.nav_wide()
        df["cagr_3y_pct"] = nav.apply(m.cagr, years=3) * 100
    else:
        df["sharpe"] = perf["sharpe_ratio"]
        df["cagr_3y_pct"] = perf["return_3yr_pct"]
    return df


def recommend(risk: str, top: int = 3, source: str = "computed", table: pd.DataFrame | None = None):
    risk = risk.strip().title()
    if risk not in RISK_MAP:
        raise ValueError(f"risk must be one of {list(RISK_MAP)}, got {risk!r}")
    df = fund_table(source) if table is None else table
    picks = df[df["risk_grade"].isin(RISK_MAP[risk])].sort_values("sharpe", ascending=False).head(top)
    out = picks.reset_index()[["amfi_code", "scheme_name", "sub_category", "plan", "risk_grade",
                               "sharpe", "cagr_3y_pct", "expense_ratio_pct"]]
    out.insert(0, "rank", range(1, len(out) + 1))
    return out.round({"sharpe": 2, "cagr_3y_pct": 2})


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--risk", choices=list(RISK_MAP), help="risk appetite")
    p.add_argument("--top", type=int, default=3)
    p.add_argument("--source", choices=["computed", "reported"], default="computed")
    a = p.parse_args()
    risk = a.risk or input("Risk appetite (Low / Moderate / High): ")
    rec = recommend(risk, a.top, a.source)
    print(f"\nTop {a.top} funds for a {risk.title()} risk appetite (by Sharpe, {a.source}):\n")
    print(rec.to_string(index=False))


if __name__ == "__main__":
    main()
