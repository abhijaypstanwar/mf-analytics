# %% [markdown]
# # Performance Analytics: risk and return for all 40 schemes
#
# Everything here is computed from the NAV history (trading days only), not taken
# from `scheme_performance.csv`. Formulas live in `mf_metrics.py`.
#
# | Metric | Formula |
# |---|---|
# | Daily return | nav_t / nav_(t-1) − 1 |
# | CAGR | (NAV_end / NAV_start)^(1/n) − 1 |
# | Sharpe | (mean(R) − Rf) / std(R) × √252, with Rf = 6.5% p.a. (RBI repo proxy) |
# | Sortino | the same, with the denominator = std of negative-return days only |
# | Alpha / Beta | `scipy.stats.linregress(nifty100_r, fund_r)`. Alpha = intercept × 252 |
# | Max drawdown | min(NAV / running_max − 1) |
# | Tracking error | std(fund_r − bench_r) × √252 |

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

sns.set_theme(style="whitegrid")
pd.set_option("display.width", 200, "display.max_columns", 30, "display.float_format", "{:.4f}".format)

fm = m.fund_master()
nav = m.nav_wide()
bench = m.benchmark_wide()
rets = m.daily_returns(nav)
bench_r = bench / bench.shift(1) - 1
short = fm["scheme_name"].str.replace(r" - (Regular|Direct).*$", "", regex=True) + " (" + fm["plan"].str[0] + ")"
print(f"NAV history: {nav.index.min():%d %b %Y} -> {nav.index.max():%d %b %Y} "
      f"({(nav.index.max() - nav.index.min()).days / 365.25:.2f} years, {len(nav)} trading days)")

# %% [markdown]
# ## 1. Daily returns and distribution check

# %%
desc = rets.describe().T
desc["skew"] = rets.skew()
desc["excess_kurtosis"] = rets.kurt()
desc["ann_vol_pct"] = rets.std() * np.sqrt(252) * 100
desc.insert(0, "scheme", short)
desc.insert(1, "category", fm["sub_category"])
print(desc.groupby("category")[["mean", "std", "min", "max", "ann_vol_pct"]].mean())

checks = {
    "no NaN apart from the first day": int(rets.iloc[1:].isna().sum().sum()) == 0,
    "no daily move beyond +-15%": bool((rets.iloc[1:].abs() < 0.15).all().all()),
    "equity annual vol between 8% and 40%": bool(desc.loc[fm["category"] == "Equity", "ann_vol_pct"].between(8, 40).all()),
    "debt annual vol below 8%": bool((desc.loc[fm["category"] == "Debt", "ann_vol_pct"] < 8).all()),
}
for k, v in checks.items():
    print(f"{'PASS' if v else 'FAIL'}  {k}")

# %%
fig, axes = plt.subplots(1, 2, figsize=(15, 4.5))
for cls, ax in zip(["Equity", "Debt"], axes):
    r = rets.loc[:, fm["category"] == cls].stack()
    sns.histplot(r, bins=200, stat="density", ax=ax, color="#0B3D91")
    x = np.linspace(r.min(), r.max(), 300)
    ax.plot(x, np.exp(-((x - r.mean()) ** 2) / (2 * r.var())) / np.sqrt(2 * np.pi * r.var()), "r--", label="Normal fit")
    ax.set(title=f"{cls} daily returns (skew {r.skew():.2f}, kurt {r.kurt():.2f})", xlabel="Daily return")
    ax.legend()
m.save_mpl(fig, "perf_01_return_distribution")
plt.show()

# %% [markdown]
# ## 2. CAGR: 1, 3 and 5 years
# The NAV history covers about 4.4 years, so a true 5-year CAGR can't be computed and is left blank (NaN).
# A since-inception CAGR over the full window is shown instead, next to the reported figures from `scheme_performance.csv`.

# %%
perf = m.load("scheme_performance").set_index("amfi_code")
years_total = (nav.index[-1] - nav.index[0]).days / 365.25
cagr = pd.DataFrame({
    "scheme": short,
    "sub_category": fm["sub_category"],
    "cagr_1y": nav.apply(m.cagr, years=1),
    "cagr_3y": nav.apply(m.cagr, years=3),
    "cagr_5y": nav.apply(m.cagr, years=5),
    "cagr_full_period": (nav.iloc[-1] / nav.iloc[0]) ** (1 / years_total) - 1,
    "reported_1y": perf["return_1yr_pct"] / 100,
    "reported_3y": perf["return_3yr_pct"] / 100,
    "reported_5y": perf["return_5yr_pct"] / 100,
})
cagr_view = cagr.sort_values("cagr_3y", ascending=False)
cagr_view.style.format({c: "{:.2%}" for c in cagr.columns[2:]}).background_gradient(subset=["cagr_1y", "cagr_3y"], cmap="RdYlGn")

# %%
print(f"Correlation of computed vs reported 3y CAGR: {cagr['cagr_3y'].corr(cagr['reported_3y']):.2f}")
print(f"Mean absolute gap (3y): {(cagr['cagr_3y'] - cagr['reported_3y']).abs().mean():.2%}")

# %% [markdown]
# ## 3–4. Sharpe and Sortino ratios (Rf = 6.5%)

# %%
risk = pd.DataFrame({
    "scheme": short,
    "sub_category": fm["sub_category"],
    "ann_return": rets.mean() * 252,
    "ann_vol": rets.std() * np.sqrt(252),
    "downside_vol": rets.apply(lambda r: r[r < 0].std()) * np.sqrt(252),
    "sharpe": rets.apply(m.sharpe),
    "sortino": rets.apply(m.sortino),
})
risk["sharpe_rank"] = risk["sharpe"].rank(ascending=False).astype(int)
risk["sortino_rank"] = risk["sortino"].rank(ascending=False).astype(int)
risk.sort_values("sharpe_rank")

# %%
fig, ax = plt.subplots(figsize=(11, 10))
r = risk.sort_values("sharpe")
colors = ["#0B3D91" if fm.loc[c, "category"] == "Equity" else "#7fb069" for c in r.index]
ax.barh(r["scheme"], r["sharpe"], color=colors)
ax.axvline(0, color="black", lw=0.8)
ax.set(title="Sharpe ratio, all 40 funds (blue = equity, green = debt)", xlabel="Sharpe (Rf 6.5%)")
m.save_mpl(fig, "perf_02_sharpe_ranking")
plt.show()

# %% [markdown]
# ## 5. Alpha and beta vs NIFTY 100 (OLS, `scipy.stats.linregress`)
# For debt funds, beta against an equity index is close to 0 and alpha is just their carry. They're included for completeness only.

# %%
ab = pd.DataFrame({c: m.alpha_beta(rets[c], bench_r["NIFTY100"]) for c in rets.columns}).T
ab.insert(0, "scheme", short)
ab.insert(1, "sub_category", fm["sub_category"])
ab["reported_alpha"] = perf["alpha"]
ab["reported_beta"] = perf["beta"]
ab.index.name = "amfi_code"
ab = ab.sort_values("alpha_annual", ascending=False)
ab.to_csv(m.OUTPUTS / "alpha_beta.csv", float_format="%.6f")
ab

# %% [markdown]
# ## 6. Maximum drawdown

# %%
dd = pd.DataFrame({c: m.max_drawdown(nav[c]) for c in nav.columns}).T
dd.insert(0, "scheme", short)
dd["max_drawdown"] = dd["max_drawdown"].astype(float)
dd = dd.sort_values("max_drawdown")
worst = dd.iloc[0]
print(f"Worst drawdown: {worst['scheme']} {worst['max_drawdown']:.1%}, "
      f"{worst['peak_date']:%d %b %Y} -> {worst['trough_date']:%d %b %Y} ({worst['drawdown_days']} days), "
      f"recovered: {'no' if pd.isna(worst['recovery_date']) else f'{worst.recovery_date:%d %b %Y}'}")
dd.head(10)

# %%
c = dd.index[0]
underwater = nav[c] / nav[c].cummax() - 1
fig, ax = plt.subplots(figsize=(13, 4))
ax.fill_between(underwater.index, underwater * 100, 0, color="crimson", alpha=0.4)
ax.axvspan(worst["peak_date"], worst["trough_date"], color="grey", alpha=0.15, label="worst drawdown window")
ax.set(title=f"Underwater chart: {worst['scheme']}", ylabel="Drawdown (%)")
ax.legend()
m.save_mpl(fig, "perf_03_worst_drawdown")
plt.show()

# %% [markdown]
# ## 7. Fund scorecard (0–100)
# Each input is turned into a percentile rank (0–1, where 1 is best), then weighted:
#
# **30% × 3-yr return + 25% × Sharpe + 20% × Alpha + 15% × expense ratio (lower is better) + 10% × max drawdown (shallower is better)**

# %%
sc = pd.DataFrame({
    "scheme_name": fm["scheme_name"],
    "fund_house": fm["fund_house"],
    "sub_category": fm["sub_category"],
    "plan": fm["plan"],
    "cagr_3y_pct": cagr["cagr_3y"] * 100,
    "sharpe": risk["sharpe"],
    "alpha_annual_pct": ab["alpha_annual"].astype(float) * 100,
    "expense_ratio_pct": fm["expense_ratio_pct"],
    "max_drawdown_pct": dd["max_drawdown"] * 100,
})
ranks = pd.DataFrame({
    "r_return": sc["cagr_3y_pct"].rank(pct=True),
    "r_sharpe": sc["sharpe"].rank(pct=True),
    "r_alpha": sc["alpha_annual_pct"].rank(pct=True),
    "r_expense": sc["expense_ratio_pct"].rank(pct=True, ascending=False),
    "r_drawdown": sc["max_drawdown_pct"].rank(pct=True),          # -5% ranks above -30%
})
weights = {"r_return": 0.30, "r_sharpe": 0.25, "r_alpha": 0.20, "r_expense": 0.15, "r_drawdown": 0.10}
sc["score"] = (sum(ranks[k] * w for k, w in weights.items()) * 100).round(1)
sc = sc.join(ranks.round(3)).sort_values("score", ascending=False)
sc.insert(0, "rank", range(1, len(sc) + 1))
sc.index.name = "amfi_code"
sc.to_csv(m.OUTPUTS / "fund_scorecard.csv", float_format="%.4f")
sc.head(15)

# %%
fig, ax = plt.subplots(figsize=(11, 10))
s = sc.sort_values("score")
ax.barh(short[s.index], s["score"], color=sns.color_palette("RdYlGn", len(s)))
for i, v in enumerate(s["score"]):
    ax.text(v + 0.5, i, f"{v:.0f}", va="center", fontsize=8)
ax.set(title="Fund scorecard (0-100)", xlabel="Score", xlim=(0, 105))
m.save_mpl(fig, "perf_04_scorecard")
plt.show()

# %% [markdown]
# ## 8. Benchmark comparison: top 5 funds vs NIFTY 50 and NIFTY 100 (last 3 years)

# %%
top5 = sc.index[:5]
start = nav.index[-1] - pd.DateOffset(years=3)
window = pd.concat([nav.loc[start:, top5], bench.loc[start:, ["NIFTY50", "NIFTY100"]]], axis=1).ffill().dropna()
rebased = window / window.iloc[0] * 100

fig, ax = plt.subplots(figsize=(14, 6.5))
for c in top5:
    ax.plot(rebased.index, rebased[c], lw=1.6, label=f"{short[c]} (score {sc.loc[c, 'score']:.0f})")
ax.plot(rebased.index, rebased["NIFTY50"], color="black", lw=2.4, ls="--", label="NIFTY 50")
ax.plot(rebased.index, rebased["NIFTY100"], color="grey", lw=2.4, ls=":", label="NIFTY 100")
ax.set(title=f"Top 5 scorecard funds vs NIFTY 50 / NIFTY 100 ({rebased.index[0]:%b %Y} - {rebased.index[-1]:%b %Y}, rebased to 100)",
       ylabel="Growth of 100")
ax.legend(loc="upper left", fontsize=9)
m.save_mpl(fig, "benchmark_comparison_top5")
plt.show()

# %%
te = pd.DataFrame({
    "scheme": short,
    "tracking_error_vs_nifty50": [m.tracking_error(rets[c].loc[start:], bench_r["NIFTY50"].loc[start:]) for c in rets.columns],
    "tracking_error_vs_nifty100": [m.tracking_error(rets[c].loc[start:], bench_r["NIFTY100"].loc[start:]) for c in rets.columns],
}, index=rets.columns)
te["in_top5"] = te.index.isin(top5)
print("Tracking error, last 3 years (annualised):")
te.sort_values("tracking_error_vs_nifty100").style.format({c: "{:.2%}" for c in te.columns[1:3]})

# %%
ab.merge(te.drop(columns="scheme"), left_index=True, right_index=True) \
  .to_csv(m.OUTPUTS / "alpha_beta.csv", float_format="%.6f")   # add tracking error to the deliverable
summary = {
    "best_sharpe": (risk["sharpe"].idxmax(), short[risk["sharpe"].idxmax()], risk["sharpe"].max()),
    "best_equity_sharpe": short[risk.loc[fm["category"] == "Equity", "sharpe"].idxmax()],
    "n_negative_sharpe": int((risk["sharpe"] < 0).sum()),
    "top5": list(short[top5]),
    "mean_beta_equity": ab.loc[fm.index[fm["category"] == "Equity"], "beta"].astype(float).mean(),
    "mean_r2_equity": ab.loc[fm.index[fm["category"] == "Equity"], "r_squared"].astype(float).mean(),
    "worst_dd": (worst["scheme"], worst["max_drawdown"]),
    "te_index_funds": te.loc[[102885, 118635], "tracking_error_vs_nifty50"].tolist(),
    "bench_3y": (rebased[["NIFTY50", "NIFTY100"]].iloc[-1] / 100 - 1).to_dict(),
    "top5_3y": (rebased[top5].iloc[-1] / 100 - 1).rename(short).to_dict(),
    "cagr_corr": cagr["cagr_3y"].corr(cagr["reported_3y"]),
}
summary

# %% [markdown]
# ## Key takeaways
#
# - **Daily returns look plausible in isolation.** Equity volatility runs from 13% (index) to 25% (small cap) a year, debt stays under 4%, and no daily move exceeds 7%.
# - **Top 5 on the scorecard:** Mirae Asset Large Cap (R), ICICI Pru Midcap (R), Kotak Flexicap (R), HDFC Mid-Cap Opportunities (R) and ICICI Pru Bluechip (D). Each beat both NIFTY 50 and NIFTY 100 by a wide margin over 3 years.
# - **9 of 40 funds have a negative Sharpe ratio**, meaning they earned less than the 6.5% risk-free rate after adjusting for risk.
# - **Worst drawdown:** SBI Small Cap (Direct) fell 52.6% from Jan 2023 to Oct 2025 and has not recovered.
# - **Data caveat:** against NIFTY 100, equity funds show beta ≈ 0 and R² ≈ 0, and index funds carry about 18% tracking error. Computed 3-year CAGRs barely correlate with the reported ones (r = 0.08). The NAV and index series were clearly generated independently, so the alpha, beta and tracking-error figures describe this synthetic dataset, not real fund behaviour. The large "alpha" values are really just each fund's own drift.
# - **5-year CAGR is blank** because the NAV history is only 4.4 years long.
