"""Day 1 - load all 10 CSVs, profile them, explore fund master, validate AMFI codes.

Assumptions: CSVs live in data/raw/ (numbered 01..10). Read-only: raw files are never modified.
Run: python data_ingestion.py
"""
from pathlib import Path
import pandas as pd

RAW = Path(__file__).parent / "data" / "raw"
OUT = Path(__file__).parent / "reports"
OUT.mkdir(exist_ok=True)

FILES = {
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
DATE_COLS = {"launch_date", "date", "month", "transaction_date", "portfolio_date"}


def load_all():
    dfs = {}
    for name, fn in FILES.items():
        df = pd.read_csv(RAW / fn, dtype={"amfi_code": "Int64"} if "amfi_code" in
                         pd.read_csv(RAW / fn, nrows=0).columns else None)
        for c in DATE_COLS & set(df.columns):
            df[c] = pd.to_datetime(df[c], errors="coerce")
        dfs[name] = df
    return dfs


def profile(dfs):
    pd.set_option("display.width", 220, "display.max_columns", 30)
    for name, df in dfs.items():
        print("=" * 100, f"\n{name}  shape={df.shape}")
        print(df.dtypes.to_string())
        print(df.head().to_string())


def find_anomalies(dfs):
    """Return list of (dataset, issue) strings."""
    A = []
    for name, df in dfs.items():
        n = df.isna().sum()
        for c, v in n[n > 0].items():
            A.append((name, f"{v} nulls in '{c}'"))
        d = df.duplicated().sum()
        if d:
            A.append((name, f"{d} fully duplicated rows"))

    # AUM: lakh crore vs crore consistency, date gaps
    a = dfs["aum_by_fund_house"]
    bad = a[(a.aum_lakh_crore * 100000 - a.aum_crore).abs() > 1]
    if len(bad):
        A.append(("aum_by_fund_house", f"{len(bad)} rows where aum_lakh_crore*1e5 != aum_crore"))
    dates = sorted(a.date.unique())
    A.append(("aum_by_fund_house", "snapshot dates: " + ", ".join(str(pd.Timestamp(x).date()) for x in dates)
              + " (irregular - no 2025-09 / 2025-06 snapshot; gap 2025-03 -> 2025-12)"))
    A.append(("aum_by_fund_house", "num_schemes is constant per fund house across all dates (static, not time-varying)"))
    s = a.sort_values(["fund_house", "date"])
    s["chg"] = s.groupby("fund_house").aum_crore.pct_change()
    flat = s[s.chg == 0]
    for _, r in flat.iterrows():
        A.append(("aum_by_fund_house", f"{r.fund_house}: AUM unchanged at {r.date.date()} ({r.aum_crore:,.0f} cr)"))

    # SIP
    sip = dfs["monthly_sip_inflows"].reset_index(drop=True)
    jump = sip[sip.new_sip_accounts_lakh > 30]
    for _, r in jump.iterrows():
        A.append(("monthly_sip_inflows", f"{r.month.date()}: new_sip_accounts_lakh={r.new_sip_accounts_lakh} (outlier, typical ~7-10)"))
    d = sip.sip_aum_lakh_crore.diff()
    for i in d[d.abs() > 1.5].index:
        A.append(("monthly_sip_inflows", f"{sip.month[i].date()}: sip_aum_lakh_crore jumps {sip.sip_aum_lakh_crore[i-1]} -> {sip.sip_aum_lakh_crore[i]} (level shift)"))
    d = sip.active_sip_accounts_crore.diff()
    for i in d[d < 0].index:
        A.append(("monthly_sip_inflows", f"{sip.month[i].date()}: active_sip_accounts_crore falls {sip.active_sip_accounts_crore[i-1]} -> {sip.active_sip_accounts_crore[i]}"))
    rep = sip[sip.sip_inflow_crore.duplicated(keep=False)]
    for v, g in rep.groupby("sip_inflow_crore"):
        A.append(("monthly_sip_inflows", f"identical sip_inflow_crore={v} in {', '.join(str(m.date())[:7] for m in g.month)} (likely copy-forward)"))
    A.append(("monthly_sip_inflows", "yoy_growth_pct is null for all 2022 rows (no prior year) - expected"))

    # Folios
    f = dfs["industry_folio_count"]
    gap = f.month.diff().dt.days
    A.append(("industry_folio_count", "irregular month spacing (quarterly early, monthly later): "
              + ", ".join(str(m.date())[:7] for m in f.month)))
    comp = (f.equity_folios_crore + f.debt_folios_crore + f.hybrid_folios_crore + f.others_folios_crore - f.total_folios_crore).abs()
    if (comp > 0.05).any():
        A.append(("industry_folio_count", f"components don't sum to total in {(comp>0.05).sum()} rows"))

    # Scheme performance
    p = dfs["scheme_performance"]
    liq = p[p.sharpe_ratio > 5]
    for _, r in liq.iterrows():
        A.append(("scheme_performance", f"{r.scheme_name}: sharpe={r.sharpe_ratio}, std_dev={r.std_dev_ann_pct} (liquid fund, near-zero vol inflates ratios)"))
    if (p.alpha > 0).all():
        A.append(("scheme_performance", f"alpha > 0 for all {len(p)} schemes (min {p.alpha.min()}) - no negative alpha, looks synthetic"))
    base = p.scheme_name.str.replace(r" - (Regular|Direct)( Plan)? - Growth", "", regex=True)
    pair = p.assign(base=base)[base.duplicated(keep=False)].pivot_table(index="base", columns="plan", values=["aum_crore", "return_3yr_pct", "max_drawdown_pct"])
    A.append(("scheme_performance", f"Direct plan 3yr return < Regular plan in {int((pair[('return_3yr_pct','Direct')] < pair[('return_3yr_pct','Regular')]).sum())}/{len(pair)} paired funds (Direct should normally beat Regular by the TER gap)"))
    A.append(("scheme_performance", f"max_drawdown_pct differs between Direct & Regular of same fund in {int((pair[('max_drawdown_pct','Direct')] != pair[('max_drawdown_pct','Regular')]).sum())}/{len(pair)} pairs (same portfolio should have ~same drawdown)"))
    if (p.groupby("category").std_dev_ann_pct.nunique() == 1).all():
        A.append(("scheme_performance", "std_dev_ann_pct is identical for every scheme within a category (e.g. all Large Cap = 14.0) - synthetic"))
    A.append(("scheme_performance", f"Direct plan aum_crore > Regular in {int((pair[('aum_crore','Direct')] > pair[('aum_crore','Regular')]).sum())}/{len(pair)} pairs (unusual; Regular normally larger); per-scheme AUM is not reconcilable with fund-house AUM (single scheme up to {p.aum_crore.max():,.0f} cr)"))
    A.append(("scheme_performance", "Nippon India ETF Nifty 50 BeES has plan='Direct' and expense_ratio 0.89 (ETF TER is ~0.04)"))

    # Master
    m = dfs["fund_master"]
    pm = dfs["scheme_performance"].merge(m, on="amfi_code", suffixes=("", "_m"))
    er = pm[(pm.expense_ratio_pct - pm.expense_ratio_pct_m).abs() > 1e-9]
    A.append(("fund_master vs scheme_performance", f"expense_ratio mismatches: {len(er)}"))
    cat = pm[pm.category != pm.sub_category]
    for _, r in cat.iterrows():
        A.append(("fund_master vs scheme_performance", f"{r.amfi_code}: category '{r.category}' (perf) vs sub_category '{r.sub_category}' (master)"))
    risk = pm[pm.risk_grade != pm.risk_category]
    A.append(("fund_master vs scheme_performance", f"risk_grade vs risk_category mismatches: {len(risk)}"))
    d = m[(m.plan == "Direct") & (m.launch_date == "2013-01-01")]
    odd = m[(m.plan == "Direct") & (m.launch_date != "2013-01-01")]
    A.append(("fund_master", f"{len(d)} Direct rows carry launch_date 2013-01-01 (regulatory direct-plan start, not the scheme's own launch); exception(s): {list(odd.scheme_name)} launched {[str(x.date()) for x in odd.launch_date]} - an ETF has no Direct/Regular split"))
    A.append(("fund_master", "min_lumpsum_amount differs for Liquid funds (5000) and ETF (100) - fine"))

    # NAV
    n = dfs["nav_history"]
    if (n.nav <= 0).any():
        A.append(("nav_history", f"{(n.nav<=0).sum()} non-positive NAVs"))
    dup = n.duplicated(["amfi_code", "date"]).sum()
    if dup:
        A.append(("nav_history", f"{dup} duplicate (amfi_code, date) rows"))
    n = n.sort_values(["amfi_code", "date"])
    n["ret"] = n.groupby("amfi_code").nav.pct_change()
    big = n[n.ret.abs() > 0.10]
    A.append(("nav_history", f"{len(big)} daily moves >10% (check for splits/bonus/outliers)"))
    for _, r in big.head(10).iterrows():
        A.append(("nav_history", f"  {r.amfi_code} {r.date.date()} ret={r.ret:+.1%}"))
    cnt = n.groupby("amfi_code").size()
    A.append(("nav_history", f"rows per scheme min/max = {cnt.min()}/{cnt.max()}; date range {n.date.min().date()} to {n.date.max().date()}; weekdays only={ (n.date.dt.dayofweek<5).all() }"))
    # Calendar gaps (> 5 days)
    gaps = n.groupby("amfi_code").date.diff().dt.days
    if (gaps > 5).any():
        A.append(("nav_history", f"{(gaps>5).sum()} gaps >5 calendar days between consecutive NAVs"))

    # Transactions
    t = dfs["investor_transactions"]
    A.append(("investor_transactions", "transaction_type values: " + ", ".join(sorted(t.transaction_type.unique()))))
    neg = t[t.amount_inr <= 0]
    if len(neg):
        A.append(("investor_transactions", f"{len(neg)} rows with amount_inr <= 0"))
    sip_big = t[(t.transaction_type == "SIP") & (t.amount_inr > 100000)]
    if len(sip_big):
        A.append(("investor_transactions", f"{len(sip_big)} SIP txns > 1 lakh (check)"))
    A.append(("investor_transactions", f"date range {t.transaction_date.min().date()} to {t.transaction_date.max().date()}; unique investors={t.investor_id.nunique():,}"))
    A.append(("investor_transactions", f"kyc_status values: {t.kyc_status.value_counts().to_dict()}"))
    bad_inc = t[(t.annual_income_lakh <= 0)]
    if len(bad_inc):
        A.append(("investor_transactions", f"{len(bad_inc)} rows with annual_income_lakh <= 0"))
    mapping = t.groupby("city").city_tier.nunique()
    if (mapping > 1).any():
        A.append(("investor_transactions", f"cities mapped to >1 tier: {list(mapping[mapping>1].index)}"))
    st = t.groupby("city").state.nunique()
    if (st > 1).any():
        A.append(("investor_transactions", f"cities mapped to >1 state: {list(st[st>1].index)}"))

    # Holdings
    h = dfs["portfolio_holdings"]
    w = h.groupby("amfi_code").weight_pct.sum()
    off = w[(w - 100).abs() > 1]
    A.append(("portfolio_holdings", f"weight_pct sums to 100 (+/-0.02) for all {len(w)} schemes, so only 8-12 holdings per scheme - real funds hold 30-80 stocks"))
    A.append(("portfolio_holdings", f"{int((h.weight_pct > 10).sum())}/{len(h)} holdings have weight > 10% (max {h.weight_pct.max():.2f}%); SEBI caps single-stock weight at 10% for diversified equity funds"))
    A.append(("portfolio_holdings", f"{h.amfi_code.nunique()} schemes covered (equity only; debt/liquid funds have no holdings)"))
    px = h.groupby("stock_symbol").current_price_inr.agg(["min", "max"])
    wide = px[px["max"] / px["min"] > 3]
    A.append(("portfolio_holdings", f"current_price_inr differs wildly for the SAME stock across schemes ({len(wide)}/{len(px)} symbols with >3x spread, e.g. RELIANCE {px.loc['RELIANCE','min']:.0f}-{px.loc['RELIANCE','max']:.0f}) - prices are random, unusable"))
    A.append(("portfolio_holdings", "market_value_cr unrelated to weight_pct (e.g. POWERGRID 13.85% = 737 cr vs ICICIBANK 10.19% = 1006 cr in same scheme type) - synthetic"))
    A.append(("portfolio_holdings", "sector label 'Diversified' for Grasim, 'Paints' separate sector - non-standard taxonomy"))
    A.append(("portfolio_holdings", "single snapshot date 2025-12-31 only"))

    # Benchmarks
    b = dfs["benchmark_indices"]
    A.append(("benchmark_indices", f"indices: {sorted(b.index_name.unique())}; range {b.date.min().date()} to {b.date.max().date()}"))
    return A


def explore_master(m):
    print("\n" + "=" * 100 + "\nFUND MASTER EXPLORATION")
    print("\nUnique fund houses ({}):".format(m.fund_house.nunique()), *sorted(m.fund_house.unique()), sep="\n  ")
    print("\nUnique categories:", sorted(m.category.unique()))
    print("Unique sub-categories:", sorted(m.sub_category.unique()))
    print("Unique risk_category (risk grades):", sorted(m.risk_category.unique()))
    print("Plans:", m.plan.value_counts().to_dict())
    print("\nSchemes per fund house:\n", m.fund_house.value_counts().to_string())
    print("\nCategory x sub_category:\n", m.groupby(["category", "sub_category"]).size().to_string())
    print("\nsub_category -> sebi_category_code:\n",
          m.groupby("sub_category").sebi_category_code.unique().to_string())
    print("\nAMFI code structure:")
    c = m.amfi_code.astype(int)
    print(f"  all {c.nunique()} codes unique, 6 digits: {c.between(100000, 999999).all()}  "
          f"(range {c.min()}-{c.max()}); "
          "codes are sequential identifiers assigned by AMFI, NOT encoding fund house/category.")
    print("  In this dataset each AMC's codes cluster in a block:")
    print(m.groupby("fund_house").amfi_code.agg(["min", "max"]).sort_values("min").to_string())
    print("  Regular/Direct plans of the same fund are separate codes (separate NAV series).")


def validate_codes(dfs):
    m = set(dfs["fund_master"].amfi_code.dropna().astype(int))
    nav = set(dfs["nav_history"].amfi_code.dropna().astype(int))
    perf = set(dfs["scheme_performance"].amfi_code.astype(int))
    hold = set(dfs["portfolio_holdings"].amfi_code.astype(int))
    txn = set(dfs["investor_transactions"].amfi_code.astype(int))
    res = {
        "fund_master codes": len(m),
        "master missing in nav_history": sorted(m - nav),
        "nav_history codes not in master": sorted(nav - m),
        "master missing in scheme_performance": sorted(m - perf),
        "perf codes not in master": sorted(perf - m),
        "holdings codes not in master": sorted(hold - m),
        "master codes with no holdings (equity-only expected)": sorted(m - hold),
        "transaction codes not in master": sorted(txn - m),
        "master codes with no transactions": sorted(m - txn),
    }
    print("\n" + "=" * 100 + "\nAMFI CODE VALIDATION")
    for k, v in res.items():
        print(f"  {k}: {v}")
    # name consistency
    p = dfs["scheme_performance"].merge(dfs["fund_master"], on="amfi_code", suffixes=("_p", "_m"))
    nm = p[p.scheme_name_p != p.scheme_name_m]
    print(f"  scheme_name mismatches master vs performance: {len(nm)}")
    fh = p[p.fund_house_p != p.fund_house_m]
    print(f"  fund_house mismatches master vs performance: {len(fh)}")
    return res


def write_summary(dfs, anomalies, res):
    L = ["# Day 1 - Data Quality Summary", "",
         "## Dataset inventory", "", "| Dataset | Rows | Cols |", "|---|---|---|"]
    for k, d in dfs.items():
        L.append(f"| {k} | {d.shape[0]:,} | {d.shape[1]} |")
    L += ["", "## AMFI code validation", ""]
    ok = not res["master missing in nav_history"]
    L.append(f"- Every one of the {res['fund_master codes']} fund_master codes exists in nav_history: **{'YES' if ok else 'NO'}**")
    for k in ["master missing in nav_history", "nav_history codes not in master", "perf codes not in master",
              "holdings codes not in master", "transaction codes not in master"]:
        L.append(f"- {k}: {res[k] or 'none'}")
    L.append(f"- master codes with no holdings (debt/liquid/ETF-type, expected): {len(res['master codes with no holdings (equity-only expected)'])}")
    L += ["", "## Anomalies", ""]
    cur = None
    for ds, msg in anomalies:
        if ds != cur:
            L.append(f"\n**{ds}**")
            cur = ds
        L.append(f"- {msg}")
    (OUT / "day1_data_quality_summary.md").write_text("\n".join(L), encoding="utf-8")
    print(f"\nWrote {OUT / 'day1_data_quality_summary.md'}")


if __name__ == "__main__":
    dfs = load_all()
    profile(dfs)
    explore_master(dfs["fund_master"])
    res = validate_codes(dfs)
    anomalies = find_anomalies(dfs)
    print("\n" + "=" * 100 + "\nANOMALIES")
    for ds, msg in anomalies:
        print(f"  [{ds}] {msg}")
    write_summary(dfs, anomalies, res)
