"""Day 2 - clean all 10 raw CSVs and write them to data/processed/.

Run: python clean_data.py
Raw files in data/raw/ are never modified. Every rule below logs how many rows it
touched, and the log is written to reports/day2_cleaning_log.md.

Deep cleaning (tasks 1-3):
  nav_history            parse dates, sort by amfi_code+date, drop duplicates, NAV > 0,
                         forward-fill weekends/holidays onto a full calendar-day grid
  investor_transactions  standardise transaction_type (SIP/Lumpsum/Redemption),
                         amount > 0, fix date formats, KYC status enum check
  scheme_performance     numeric returns, expense_ratio range 0.1-2.5 %, anomaly flags
The other 7 files get type fixes, de-duplication, range checks and anomaly flags.
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

RAW_FILES = {
    "fund_master": "01_fund_master.csv",
    "nav_history": "02_nav_history.csv",
    "aum_by_fund_house": "03_aum_by_fund_house.csv",
    "monthly_sip_inflows": "04_monthly_sip_inflows.csv",
    "category_inflows": "05_category_inflows.csv",
    "industry_folio_count": "06_industry_folio_count.csv",
    "scheme_performance": "07_scheme_performance.csv",
    "investor_transactions": "08_investor_transactions.csv",
    "portfolio_holdings": "09_portfolio_holdings.csv",
    "benchmark_indices": "10_benchmark_indices.csv",
}

TXN_TYPE_MAP = {
    "sip": "SIP", "systematic": "SIP", "systematic investment plan": "SIP",
    "lumpsum": "Lumpsum", "lump sum": "Lumpsum", "lump-sum": "Lumpsum",
    "one time": "Lumpsum", "onetime": "Lumpsum", "purchase": "Lumpsum",
    "redemption": "Redemption", "redeem": "Redemption", "withdrawal": "Redemption",
    "sell": "Redemption",
}
KYC_ENUM = {"Verified", "Pending", "Rejected"}
EXPENSE_MIN, EXPENSE_MAX = 0.1, 2.5

LOG: list[str] = []


def log(dataset, msg):
    line = f"- **{dataset}**: {msg}"
    LOG.append(line)
    print(line)


def strip_strings(df):
    for c in df.select_dtypes(include=["object", "string"]).columns:
        df[c] = df[c].astype("string").str.strip().replace("", pd.NA)
    return df


def parse_dates(s: pd.Series) -> pd.Series:
    """Parse mixed date formats: ISO first, then day-first (Indian convention)."""
    iso = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    rest = iso.isna() & s.notna()
    if rest.any():
        iso[rest] = pd.to_datetime(s[rest], dayfirst=True, errors="coerce", format="mixed")
    return iso


def drop_dupes(df, name, subset=None):
    n = len(df)
    df = df.drop_duplicates(subset=subset, keep="first")
    log(name, f"{n - len(df)} duplicate rows removed" + (f" (key {subset})" if subset else ""))
    return df


def to_month(s):
    return pd.to_datetime(s.astype(str).str[:7], format="%Y-%m", errors="coerce")


# ----------------------------------------------------------------------------- loaders
def read(name):
    return strip_strings(pd.read_csv(RAW / RAW_FILES[name]))


def clean_fund_master():
    name = "fund_master"
    df = read(name)
    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce").astype("Int64")
    df["launch_date"] = parse_dates(df["launch_date"])
    df = drop_dupes(df, name, ["amfi_code"])
    num = ["expense_ratio_pct", "exit_load_pct", "min_sip_amount", "min_lumpsum_amount"]
    df[num] = df[num].apply(pd.to_numeric, errors="coerce")
    bad = ~df["expense_ratio_pct"].between(EXPENSE_MIN, EXPENSE_MAX)
    df["expense_ratio_out_of_range"] = bad.astype(int)
    log(name, f"{bad.sum()} schemes with expense ratio outside {EXPENSE_MIN}-{EXPENSE_MAX} %")
    return df.sort_values("amfi_code").reset_index(drop=True)


def clean_nav_history(valid_codes):
    """Task 1."""
    name = "nav_history"
    df = read(name)
    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce").astype("Int64")
    df["date"] = parse_dates(df["date"])
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")

    bad_date = df["date"].isna() | df["amfi_code"].isna()
    log(name, f"{bad_date.sum()} rows with unparseable date or code dropped")
    df = df[~bad_date]

    df = df.sort_values(["amfi_code", "date"])
    df = drop_dupes(df, name, ["amfi_code", "date"])

    nonpos = df["nav"].notna() & (df["nav"] <= 0)
    log(name, f"{nonpos.sum()} rows with NAV <= 0 set to missing (then forward-filled)")
    df.loc[nonpos, "nav"] = np.nan

    unknown = ~df["amfi_code"].isin(valid_codes)
    log(name, f"{unknown.sum()} rows for codes not in fund_master dropped")
    df = df[~unknown]

    source_rows = len(df)
    # Full calendar-day grid per scheme, forward-fill weekends + market holidays.
    parts = []
    for code, g in df.groupby("amfi_code"):
        g = g.set_index("date")
        grid = pd.date_range(g.index.min(), g.index.max(), freq="D")
        g = g.reindex(grid)
        g["is_trading_day"] = g["nav"].notna().astype(int)
        g["nav"] = g["nav"].ffill()
        g["amfi_code"] = code
        parts.append(g.rename_axis("date").reset_index())
    out = pd.concat(parts, ignore_index=True)[["amfi_code", "date", "nav", "is_trading_day"]]
    filled = (out["is_trading_day"] == 0).sum()
    weekend = ((out["is_trading_day"] == 0) & (out["date"].dt.dayofweek >= 5)).sum()
    log(name, f"{filled} calendar days forward-filled ({weekend} weekend, "
              f"{filled - weekend} weekday holidays/gaps); {source_rows} source trading rows kept")
    assert (out["nav"] > 0).all(), "NAV must be > 0 after cleaning"
    log(name, "validated: every NAV > 0, no nulls, unique (amfi_code, date)")
    out["daily_return_pct"] = (out.groupby("amfi_code")["nav"].pct_change() * 100).round(4)
    return out


def clean_investor_transactions(valid_codes):
    """Task 2."""
    name = "investor_transactions"
    df = read(name)
    n0 = len(df)

    raw_type = df["transaction_type"].str.lower().str.replace(r"\s+", " ", regex=True)
    df["transaction_type"] = raw_type.map(TXN_TYPE_MAP)
    unmapped = df["transaction_type"].isna()
    log(name, f"transaction_type standardised to SIP/Lumpsum/Redemption; "
              f"{unmapped.sum()} unrecognised rows dropped")
    df = df[~unmapped]

    df["amount_inr"] = pd.to_numeric(
        df["amount_inr"].astype(str).str.replace(r"[,₹\s]|INR|Rs\.?", "", regex=True),
        errors="coerce")
    bad_amt = ~(df["amount_inr"] > 0)
    log(name, f"{bad_amt.sum()} rows with amount <= 0 or non-numeric dropped")
    df = df[~bad_amt]

    raw_dates = df["transaction_date"].astype(str)
    non_iso = ~raw_dates.str.fullmatch(r"\d{4}-\d{2}-\d{2}")
    df["transaction_date"] = parse_dates(df["transaction_date"])
    bad_dt = df["transaction_date"].isna()
    log(name, f"{non_iso.sum()} non-ISO dates reformatted to YYYY-MM-DD; "
              f"{bad_dt.sum()} unparseable dates dropped")
    df = df[~bad_dt]

    kyc = df["kyc_status"].str.title()
    invalid_kyc = ~kyc.isin(KYC_ENUM)
    df["kyc_status"] = kyc.where(~invalid_kyc, "Unknown")
    log(name, f"KYC enum {sorted(KYC_ENUM)} checked; {invalid_kyc.sum()} invalid values set to 'Unknown'. "
              f"Counts: {df['kyc_status'].value_counts().to_dict()}")

    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce").astype("Int64")
    orphan = ~df["amfi_code"].isin(valid_codes)
    log(name, f"{orphan.sum()} rows with amfi_code not in fund_master dropped")
    df = df[~orphan]

    for c, f in [("gender", str.title), ("payment_mode", str.title)]:
        df[c] = df[c].map(lambda v: f(v) if isinstance(v, str) else v)
    df["payment_mode"] = df["payment_mode"].replace({"Upi": "UPI"})
    df["city_tier"] = df["city_tier"].str.upper()
    df["annual_income_lakh"] = pd.to_numeric(df["annual_income_lakh"], errors="coerce")

    df = drop_dupes(df, name)
    df = df.sort_values(["transaction_date", "investor_id", "amfi_code"]).reset_index(drop=True)
    df.insert(0, "transaction_id", np.arange(1, len(df) + 1))
    df["signed_amount_inr"] = np.where(df["transaction_type"] == "Redemption",
                                       -df["amount_inr"], df["amount_inr"])
    log(name, f"{n0} raw rows -> {len(df)} clean rows")
    return df


def clean_scheme_performance(valid_codes):
    """Task 3."""
    name = "scheme_performance"
    df = read(name)
    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce").astype("Int64")
    df = drop_dupes(df, name, ["amfi_code"])

    numeric = ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct",
               "alpha", "beta", "sharpe_ratio", "sortino_ratio", "std_dev_ann_pct",
               "max_drawdown_pct", "aum_crore", "expense_ratio_pct", "morningstar_rating"]
    for c in numeric:
        before = df[c].notna().sum()
        df[c] = pd.to_numeric(df[c], errors="coerce")
        lost = before - df[c].notna().sum()
        if lost:
            log(name, f"{lost} non-numeric values in {c} set to NULL")
    log(name, f"all {len(numeric)} metric columns validated numeric; "
              f"nulls: {int(df[numeric].isna().sum().sum())}")

    rules = {
        "expense_ratio_out_of_range": ~df["expense_ratio_pct"].between(EXPENSE_MIN, EXPENSE_MAX),
        "return_out_of_range": ~df[["return_1yr_pct", "return_3yr_pct", "return_5yr_pct"]]
                               .apply(lambda s: s.between(-60, 100)).all(axis=1),
        "sharpe_gt_3": df["sharpe_ratio"] > 3,
        "sortino_gt_5": df["sortino_ratio"] > 5,
        "beta_out_of_range": ~df["beta"].between(0, 2),
        "drawdown_positive": df["max_drawdown_pct"] > 0,
        "rating_out_of_range": ~df["morningstar_rating"].between(1, 5),
        "alpha_vs_excess_return_mismatch":
            ((df["return_3yr_pct"] - df["benchmark_3yr_pct"]) - df["alpha"]).abs() > 3,
    }
    # Direct plans should be cheaper than the Regular plan of the same fund.
    base = df["scheme_name"].str.replace(r"\s*-\s*(Regular|Direct).*$", "", regex=True)
    reg = df[df["plan"] == "Regular"].assign(base=base).set_index("base")["expense_ratio_pct"]
    rules["direct_not_cheaper_than_regular"] = (
        (df["plan"] == "Direct") & (base.map(reg) <= df["expense_ratio_pct"]))
    rules["unknown_amfi_code"] = ~df["amfi_code"].isin(valid_codes)

    flags = pd.DataFrame(rules).fillna(False)
    df["anomaly_flags"] = flags.apply(lambda r: ";".join(k for k, v in r.items() if v), axis=1)
    df["is_anomaly"] = (df["anomaly_flags"] != "").astype(int)
    df["expense_ratio_in_range"] = (~rules["expense_ratio_out_of_range"]).astype(int)
    for k, v in flags.sum().items():
        log(name, f"flag `{k}`: {int(v)} scheme(s)"
                  + (f" -> {df.loc[flags[k], 'scheme_name'].tolist()}" if 0 < v <= 6 else ""))
    log(name, f"{df['is_anomaly'].sum()} of {len(df)} schemes carry at least one flag (kept, not dropped)")
    return df.sort_values("amfi_code").reset_index(drop=True)


def clean_aum():
    name = "aum_by_fund_house"
    df = read(name)
    df["date"] = parse_dates(df["date"])
    df = drop_dupes(df, name, ["date", "fund_house"])
    mismatch = (df["aum_lakh_crore"] * 1e5 - df["aum_crore"]).abs() > 1e3
    log(name, f"{mismatch.sum()} rows where aum_crore != aum_lakh_crore x 1e5")
    df["aum_unit_mismatch"] = mismatch.astype(int)
    df = df.sort_values(["fund_house", "date"])
    prev = df.groupby("fund_house")["aum_crore"].shift()
    df["aum_unchanged_vs_prev"] = (df["aum_crore"] == prev).astype(int)
    log(name, f"{df['aum_unchanged_vs_prev'].sum()} snapshots identical to the previous one (flagged)")
    return df.sort_values(["date", "fund_house"]).reset_index(drop=True)


def clean_sip():
    name = "monthly_sip_inflows"
    df = read(name)
    df["month"] = to_month(df["month"])
    df = drop_dupes(df, name, ["month"]).sort_values("month").reset_index(drop=True)
    med = df["new_sip_accounts_lakh"].median()
    df["flag_new_accounts_outlier"] = (df["new_sip_accounts_lakh"] > 3 * med).astype(int)
    jump = df["sip_aum_lakh_crore"].pct_change() > 0.2
    df["flag_aum_jump"] = jump.astype(int)
    df["flag_repeated_inflow"] = (df["sip_inflow_crore"].diff() == 0).astype(int)
    calc = (df["sip_inflow_crore"] / df["sip_inflow_crore"].shift(12) - 1) * 100
    df["yoy_growth_pct_calc"] = calc.round(2)
    log(name, f"flags: new-accounts outlier {df['flag_new_accounts_outlier'].sum()}, "
              f"SIP AUM jump >20 % {jump.sum()}, repeated inflow {df['flag_repeated_inflow'].sum()}; "
              f"yoy_growth_pct NULL for first 12 months (no prior year), recomputed as yoy_growth_pct_calc")
    return df


def clean_category_inflows():
    name = "category_inflows"
    df = read(name)
    df["month"] = to_month(df["month"])
    df["net_inflow_crore"] = pd.to_numeric(df["net_inflow_crore"], errors="coerce")
    df = drop_dupes(df, name, ["month", "category"])
    log(name, f"{(df['net_inflow_crore'] < 0).sum()} months with net outflow (valid, kept)")
    return df.sort_values(["month", "category"]).reset_index(drop=True)


def clean_folio():
    name = "industry_folio_count"
    df = read(name)
    df["month"] = to_month(df["month"])
    df = drop_dupes(df, name, ["month"]).sort_values("month").reset_index(drop=True)
    parts = ["equity_folios_crore", "debt_folios_crore", "hybrid_folios_crore", "others_folios_crore"]
    gap = (df[parts].sum(axis=1) - df["total_folios_crore"]).abs() > 0.05
    df["flag_components_mismatch"] = gap.astype(int)
    log(name, f"{gap.sum()} months where segment folios don't sum to total (+-0.05 cr)")
    return df


def clean_holdings(valid_codes):
    name = "portfolio_holdings"
    df = read(name)
    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce").astype("Int64")
    df["portfolio_date"] = parse_dates(df["portfolio_date"])
    df = drop_dupes(df, name, ["amfi_code", "stock_symbol", "portfolio_date"])
    orphan = ~df["amfi_code"].isin(valid_codes)
    log(name, f"{orphan.sum()} rows with unknown amfi_code dropped")
    df = df[~orphan]
    df["flag_weight_over_10pct"] = (df["weight_pct"] > 10).astype(int)
    spread = df.groupby("stock_symbol")["current_price_inr"].transform(lambda s: s.max() / s.min())
    df["flag_price_inconsistent"] = (spread > 1.5).astype(int)
    log(name, f"{df['flag_weight_over_10pct'].sum()} holdings > 10 % weight; "
              f"{df['flag_price_inconsistent'].sum()} rows whose stock price differs >1.5x across schemes")
    return df.sort_values(["amfi_code", "weight_pct"], ascending=[True, False]).reset_index(drop=True)


def clean_benchmark():
    name = "benchmark_indices"
    df = read(name)
    df["date"] = parse_dates(df["date"])
    df["close_value"] = pd.to_numeric(df["close_value"], errors="coerce")
    df = drop_dupes(df, name, ["index_name", "date"])
    bad = ~(df["close_value"] > 0)
    log(name, f"{bad.sum()} rows with close_value <= 0 or missing dropped")
    df = df[~bad].sort_values(["index_name", "date"]).reset_index(drop=True)
    df["daily_return_pct"] = (df.groupby("index_name")["close_value"].pct_change() * 100).round(4)
    return df


# ----------------------------------------------------------------------------- main
def fmt_dates(df):
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            df[c] = df[c].dt.strftime("%Y-%m-%d")
    return df


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    fm = clean_fund_master()
    codes = set(fm["amfi_code"].dropna().astype(int))
    cleaned = {
        "fund_master": fm,
        "nav_history": clean_nav_history(codes),
        "aum_by_fund_house": clean_aum(),
        "monthly_sip_inflows": clean_sip(),
        "category_inflows": clean_category_inflows(),
        "industry_folio_count": clean_folio(),
        "scheme_performance": clean_scheme_performance(codes),
        "investor_transactions": clean_investor_transactions(codes),
        "portfolio_holdings": clean_holdings(codes),
        "benchmark_indices": clean_benchmark(),
    }
    rows = ["| dataset | raw rows | clean rows |", "|---|---:|---:|"]
    for name, df in cleaned.items():
        raw_n = sum(1 for _ in open(RAW / RAW_FILES[name], encoding="utf-8")) - 1
        fmt_dates(df.copy()).to_csv(OUT / f"{name}.csv", index=False)
        rows.append(f"| {name} | {raw_n} | {len(df)} |")
        print(f"{name}: {raw_n} raw -> {len(df)} clean -> data/processed/{name}.csv")
    text = ["# Day 2 cleaning log", "", "Generated by `clean_data.py`.", "", *rows, "",
            "nav_history has more clean rows than raw because weekends and holidays are "
            "forward-filled onto a calendar-day grid (`is_trading_day = 0`).", "",
            "## Rules applied", "", *LOG, ""]
    (REPORTS / "day2_cleaning_log.md").write_text("\n".join(text), encoding="utf-8")
    return cleaned


if __name__ == "__main__":
    main()
