# %% [markdown]
# # Advanced Analytics: tail risk, investor behaviour and portfolio concentration
#
# 1. Historical VaR / CVaR (95%) &nbsp; 2. Rolling 90-day Sharpe &nbsp; 3. Investor cohorts &nbsp;
# 4. SIP continuity &nbsp; 5. Fund recommender &nbsp; 6. Sector HHI &nbsp; 7. Insights

# %%
import sys
from pathlib import Path

ROOT = Path.cwd() if (Path.cwd() / "data").exists() else Path.cwd().parent
sys.path.insert(0, str(ROOT))

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

import mf_metrics as m
import recommender

sns.set_theme(style="whitegrid")
pd.set_option("display.width", 200, "display.max_columns", 30)

fm = m.fund_master()
nav = m.nav_wide()
rets = m.daily_returns(nav)
txn = m.load("investor_transactions")
hold = m.load("portfolio_holdings")
short = fm["scheme_name"].str.replace(r" - (Regular|Direct).*$", "", regex=True) + " (" + fm["plan"].str[0] + ")"

# %% [markdown]
# ## 1. Historical VaR and CVaR (95%, 1-day)
# VaR = 5th percentile of daily returns. CVaR (expected shortfall) = mean of the returns at or below VaR.
# The ₹ columns show the 1-day loss on a ₹1 lakh holding.

# %%
vc = pd.DataFrame({c: m.var_cvar(rets[c]) for c in rets.columns}, index=["var_95", "cvar_95"]).T
vc.insert(0, "scheme_name", fm["scheme_name"])
vc.insert(1, "sub_category", fm["sub_category"])
vc.insert(2, "category", fm["category"])
vc["var_95_inr_per_lakh"] = (vc["var_95"] * 1e5).round(0)
vc["cvar_95_inr_per_lakh"] = (vc["cvar_95"] * 1e5).round(0)
vc["cvar_to_var"] = (vc["cvar_95"] / vc["var_95"]).round(3)
vc["ann_vol"] = rets.std() * np.sqrt(252)
vc = vc.sort_values("var_95")
vc["var_rank_worst_first"] = range(1, len(vc) + 1)
vc.index.name = "amfi_code"
vc.to_csv(m.OUTPUTS / "var_cvar_report.csv", float_format="%.6f")
vc.head(10)

# %%
fig, ax = plt.subplots(figsize=(11, 10))
v = vc.sort_values("var_95", ascending=False)
ax.barh(short[v.index], v["cvar_95"] * 100, color="#e07b91", label="CVaR 95%")
ax.barh(short[v.index], v["var_95"] * 100, color="#0B3D91", label="VaR 95%")
ax.set(title="1-day historical VaR and CVaR (95%)", xlabel="Daily return (%)")
ax.legend()
m.save_mpl(fig, "adv_01_var_cvar")
plt.show()

# %% [markdown]
# ## 2. Rolling 90-day Sharpe: 5 key funds
# `returns.rolling(90).mean() / returns.rolling(90).std() × √252`, exactly as specified (no risk-free deduction).

# %%
roll = (rets.rolling(90).mean() / rets.rolling(90).std() * np.sqrt(252))[list(m.KEY_FUNDS)]
roll = roll.rename(columns=m.KEY_FUNDS).dropna()
fig, ax = plt.subplots(figsize=(14, 6))
roll.plot(ax=ax, lw=1.4)
ax.axhline(0, color="black", lw=0.8)
ax.set(title="Rolling 90-day Sharpe ratio: 5 key large-cap funds", ylabel="Annualised Sharpe (90-day window)", xlabel="")
ax.legend(loc="upper left", ncol=5, fontsize=9)
m.save_mpl(fig, "rolling_sharpe_chart")
plt.show()
roll.describe().T.round(2)

# %% [markdown]
# ## 3. Investor cohort analysis
# Cohort = year of an investor's first transaction. The data covers Jan 2024 to May 2025, so there are only two cohorts.
# A quarterly cohort table follows for more detail.

# %%
first = txn.groupby("investor_id")["transaction_date"].min()
txn["cohort_year"] = txn["investor_id"].map(first.dt.year)
txn["cohort_quarter"] = txn["investor_id"].map(first.dt.to_period("Q").astype(str))
txn["scheme"] = txn["amfi_code"].map(short)
purchases = txn[txn["transaction_type"] != "Redemption"]


def cohort_table(key):
    g = txn.groupby(key)
    t = pd.DataFrame({
        "investors": g["investor_id"].nunique(),
        "transactions": g.size(),
        "avg_sip_amount": txn[txn["transaction_type"] == "SIP"].groupby(key)["amount_inr"].mean().round(0),
        "total_invested_cr": (purchases.groupby(key)["amount_inr"].sum() / 1e7).round(2),
        "total_redeemed_cr": (txn[txn["transaction_type"] == "Redemption"].groupby(key)["amount_inr"].sum() / 1e7).round(2),
    })
    t["invested_per_investor_lakh"] = (t["total_invested_cr"] * 100 / t["investors"]).round(2)
    top = purchases.groupby([key, "scheme"])["amount_inr"].sum().reset_index() \
        .sort_values("amount_inr", ascending=False).drop_duplicates(key).set_index(key)
    t["top_fund_by_amount"] = top["scheme"]
    t["top_fund_share_pct"] = (top["amount_inr"] / purchases.groupby(key)["amount_inr"].sum() * 100).round(1)
    t["top_fund_by_count"] = purchases.groupby([key, "scheme"]).size().reset_index(name="n") \
        .sort_values("n", ascending=False).drop_duplicates(key).set_index(key)["scheme"]
    return t


cohort_year = cohort_table("cohort_year")
cohort_year

# %%
cohort_q = cohort_table("cohort_quarter")
fig, axes = plt.subplots(1, 2, figsize=(15, 4.5))
cohort_q["investors"].plot.bar(ax=axes[0], color="#0B3D91", title="New investors by first-transaction quarter")
cohort_q["invested_per_investor_lakh"].plot.bar(ax=axes[1], color="#8fb3de", title="Invested per investor (₹ lakh) by cohort")
for ax in axes:
    ax.set_xlabel("")
m.save_mpl(fig, "adv_02_cohorts")
plt.show()
cohort_q

# %% [markdown]
# ## 4. SIP continuity
# For investors with 6 or more SIP transactions: the average gap in days between consecutive SIP dates (across all their SIPs).
# Investors whose average gap is over 35 days are flagged **at-risk**, a sign of a missed or irregular instalment.

# %%
sips = txn[txn["transaction_type"] == "SIP"].sort_values(["investor_id", "transaction_date"])
counts = sips.groupby("investor_id").size()
eligible = counts[counts >= 6].index
s6 = sips[sips["investor_id"].isin(eligible)].copy()
s6["gap_days"] = s6.groupby("investor_id")["transaction_date"].diff().dt.days
cont = s6.groupby("investor_id").agg(sip_count=("amount_inr", "size"), avg_gap_days=("gap_days", "mean"),
                                     max_gap_days=("gap_days", "max"), first_sip=("transaction_date", "min"),
                                     last_sip=("transaction_date", "max"), avg_sip_amount=("amount_inr", "mean"))
cont["at_risk"] = cont["avg_gap_days"] > 35
cont = cont.round(1)
cont.to_csv(m.OUTPUTS / "sip_continuity.csv")
rate = 1 - cont["at_risk"].mean()
print(f"Investors with any SIP: {counts.size:,}; with 6+ SIPs: {len(cont):,} ({len(cont) / counts.size:.1%})")
print(f"At-risk (avg gap > 35 days): {cont['at_risk'].sum():,}  ->  SIP continuity rate {rate:.1%}")
print(f"Median avg gap: {cont['avg_gap_days'].median():.1f} days")

# %%
fig, ax = plt.subplots(figsize=(11, 4.5))
sns.histplot(cont["avg_gap_days"], bins=40, ax=ax, color="#0B3D91")
ax.axvline(35, color="crimson", ls="--", label="35-day at-risk threshold")
ax.set(title="Average gap between SIP instalments (investors with 6+ SIPs)", xlabel="Average gap (days)")
ax.legend()
m.save_mpl(fig, "adv_03_sip_gap_distribution")
plt.show()
cont.sort_values("avg_gap_days", ascending=False).head(10)

# %% [markdown]
# ## 5. Simple fund recommender
# The logic lives in `recommender.py` (run it from the command line with `python recommender.py --risk High`).
# Risk appetite maps to `risk_grade` as follows: Low → Low; Moderate → Moderate or Moderately High; High → High or Very High.

# %%
table = recommender.fund_table("computed")
for appetite in ["Low", "Moderate", "High"]:
    print(f"\n=== {appetite} risk appetite ===")
    print(recommender.recommend(appetite, top=3, table=table).to_string(index=False))

# %% [markdown]
# ## 6. Sector HHI concentration
# HHI = Σ(weight_i²), with sector weights in % so the scale runs 0–10,000. A single sector would score 10,000.
# Below 1,500 is unconcentrated, 1,500–2,500 is moderate, and above 2,500 is highly concentrated (US DoJ convention).
# Stock-level HHI is shown alongside.

# %%
equity_codes = fm.index[fm["category"] == "Equity"]
h = hold[hold["amfi_code"].isin(equity_codes)].copy()
h["w"] = h["weight_pct"] / h.groupby("amfi_code")["weight_pct"].transform("sum") * 100   # normalise to 100
sector_w = h.groupby(["amfi_code", "sector"])["w"].sum()
hhi = pd.DataFrame({
    "scheme": short,
    "sub_category": fm["sub_category"],
    "n_holdings": h.groupby("amfi_code").size(),
    "n_sectors": sector_w.groupby(level=0).size(),
    "sector_hhi": (sector_w ** 2).groupby(level=0).sum(),
    "stock_hhi": (h.set_index("amfi_code")["w"] ** 2).groupby(level=0).sum(),
    "top_sector": sector_w.groupby(level=0).idxmax().str[1],
    "top_sector_weight": sector_w.groupby(level=0).max(),
}).dropna(subset=["sector_hhi"]).round(1)
hhi["concentration"] = pd.cut(hhi["sector_hhi"], [0, 1500, 2500, 10001], labels=["Low", "Moderate", "High"])
hhi = hhi.sort_values("sector_hhi", ascending=False)
hhi.to_csv(m.OUTPUTS / "sector_hhi.csv")
missing = sorted(set(equity_codes) - set(hhi.index))
print(f"{len(hhi)} equity funds with holdings; equity funds without holdings data: {[short[c] for c in missing]}")
hhi

# %%
fig, ax = plt.subplots(figsize=(11, 9))
pal = {"Low": "#7fb069", "Moderate": "#f2c14e", "High": "#d1495b"}
hs = hhi.sort_values("sector_hhi")
ax.barh(hs["scheme"], hs["sector_hhi"], color=hs["concentration"].map(pal))
for x in (1500, 2500):
    ax.axvline(x, ls="--", color="grey", lw=0.8)
ax.set(title="Sector HHI by equity fund (green < 1,500 < amber < 2,500 < red)", xlabel="Sector HHI")
m.save_mpl(fig, "adv_04_sector_hhi")
plt.show()
print(hhi.groupby("sub_category")["sector_hhi"].mean().sort_values(ascending=False).round(0))

# %%
summary = {
    "worst_var": vc.head(3)[["scheme_name", "var_95", "cvar_95"]].to_dict("records"),
    "safest_var": vc.tail(3)[["scheme_name", "var_95"]].to_dict("records"),
    "var_by_cat": vc.groupby("sub_category")["var_95"].mean().sort_values().round(4).to_dict(),
    "cohort_year": cohort_year.to_dict("index"),
    "continuity_rate": rate, "n6": len(cont), "at_risk": int(cont["at_risk"].sum()),
    "median_gap": cont["avg_gap_days"].median(),
    "roll_neg_share": (roll < 0).mean().round(2).to_dict(),
    "roll_range": (roll.min().min(), roll.max().max()),
    "hhi_top": hhi.head(3)[["scheme", "sector_hhi", "top_sector"]].to_dict("records"),
    "hhi_low": hhi.tail(3)[["scheme", "sector_hhi"]].to_dict("records"),
    "hhi_levels": hhi["concentration"].value_counts().to_dict(),
}
summary

# %% [markdown]
# ## 7. Five advanced insights
#
# 1. **Small-cap funds carry the highest tail risk.** SBI Small Cap (Direct) has the worst 1-day 95% VaR at −2.69% (CVaR −3.24%), followed by Axis and ABSL Small Cap. On a ₹1 lakh holding, that means a loss of about ₹2,700 or more on 1 trading day in 20. Liquid funds sit at about −0.03%, roughly 100× safer. Average VaR rises steadily from Liquid through Gilt, Index, Large Cap and Mid Cap to Small Cap, as expected. *(var_cvar_report.csv, adv_01_var_cvar)*
# 2. **The 2024 cohort dominates investment.** 4,803 investors first transacted in 2024 and invested ₹225.8 Cr, about ₹4.7 lakh each. The 2025 cohort has only 197 investors with ₹1.9 Cr, partly because the data stops in May 2025. Newer investors have a higher average SIP (₹13,505 vs ₹10,997), and both cohorts favour mid- and small-cap funds (Axis Small Cap, Axis Midcap, HDFC Mid-Cap). *(cohort tables, adv_02_cohorts)*
# 3. **SIP continuity is very weak.** Only 1,362 of 4,762 SIP investors (29%) have 6 or more instalments. Of those, 1,332 have an average gap above 35 days, so the continuity rate is just 2.2% and the median gap is about 65 days. Either instalments are missing from the extract or SIPs here aren't monthly. Either way, the at-risk list (`sip_continuity.csv`) is effectively the whole base, so check the data source before using it for retention campaigns. *(adv_03_sip_gap_distribution)*
# 4. **Risk-adjusted returns are unstable over short windows.** Rolling 90-day Sharpe for the 5 key large-cap funds swings between −3.6 and +6.8. Axis Bluechip spends 37% of the period below zero, against 17% for SBI Bluechip, so a single trailing Sharpe can be misleading. *(rolling_sharpe_chart)*
# 5. **Most equity portfolios are moderately concentrated by sector.** Of the 34 equity funds, 27 fall in the 1,500–2,500 HHI band, 4 are highly concentrated and only 3 are diversified. Axis Bluechip is the most concentrated (HHI 2,968, IT-heavy). UTI Mid Cap (1,241) and Kotak Flexicap (1,362) are the most diversified. Because each fund lists only 8–12 holdings, concentration is overstated compared with full portfolios. *(sector_hhi.csv, adv_04_sector_hhi)*
#
# **Recommender:** for a Moderate appetite it picks Mirae Asset Large Cap, Kotak Flexicap and SBI Bluechip. For High it picks Mirae Asset Tax Saver, ICICI Pru Midcap and DSP Midcap. For Low, only ICICI Pru Liquid has a positive Sharpe after the 6.5% risk-free rate.
