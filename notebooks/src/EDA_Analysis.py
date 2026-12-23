# %% [markdown]
# # EDA Analysis: Indian Mutual Fund Industry (2022–2026)
#
# Exploratory analysis of the 10 cleaned BlueStock datasets (`data/processed/`).
# Every chart is saved as a PNG to `reports/charts/` for the final report.
#
# **Note:** the provided data looks synthetic, so treat the numbers as illustrative.

# %%
import sys
from pathlib import Path

ROOT = Path.cwd() if (Path.cwd() / "data").exists() else Path.cwd().parent
sys.path.insert(0, str(ROOT))

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import seaborn as sns

import mf_metrics as m

pio.renderers.default = "notebook_connected"  # keeps the .ipynb small; needs internet to view
sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams["figure.dpi"] = 110
BLUE = "#0B3D91"

fm = m.fund_master()
nav = m.nav_wide()
bench = m.benchmark_wide()
aum = m.load("aum_by_fund_house")
sip = m.load("monthly_sip_inflows")
cat = m.load("category_inflows")
folio = m.load("industry_folio_count")
txn = m.load("investor_transactions")
hold = m.load("portfolio_holdings")
print(nav.shape, txn.shape, hold.shape)

# %% [markdown]
# ## 1. NAV trend analysis (Plotly)
# All 40 schemes, 2022–2026. The shaded bands come from the NIFTY 50 series:
# the 2023 bull run (calendar 2023) and the 2024 correction (NIFTY 50's peak-to-trough fall within 2024).

# %%
n50 = bench["NIFTY50"]
dd24 = m.max_drawdown(n50["2024"])
bull_ret = n50["2023"].iloc[-1] / n50["2022"].iloc[-1] - 1
print(f"NIFTY 50 2023 return: {bull_ret:.1%}; 2024 correction: {dd24['max_drawdown']:.1%} "
      f"({dd24['peak_date']:%d %b %Y} -> {dd24['trough_date']:%d %b %Y})")

long = nav.reset_index().melt(id_vars="date", var_name="amfi_code", value_name="nav")
long["scheme"] = long["amfi_code"].map(fm["scheme_name"])
long["sub_category"] = long["amfi_code"].map(fm["sub_category"])
fig = px.line(long, x="date", y="nav", color="scheme", hover_data=["sub_category"],
              title="Daily NAV - all 40 schemes (2022-2026)", labels={"nav": "NAV (INR)", "date": ""})
fig.add_vrect(x0="2023-01-01", x1="2023-12-31", fillcolor="green", opacity=0.08, line_width=0,
              annotation_text=f"2023 bull run (NIFTY 50 {bull_ret:+.0%})", annotation_position="top left")
fig.add_vrect(x0=dd24["peak_date"], x1=dd24["trough_date"], fillcolor="red", opacity=0.08, line_width=0,
              annotation_text=f"2024 correction ({dd24['max_drawdown']:.0%})", annotation_position="top left")
fig.update_layout(showlegend=False, template="plotly_white", yaxis_type="log", yaxis_title="NAV (INR, log scale)")
m.save_plotly(fig, "01_nav_trend_all_schemes")
fig.show()

# %% [markdown]
# Raw NAVs sit on very different scales, so the next chart rebases each sub-category to 100.

# %%
rebased = nav / nav.iloc[0] * 100
by_cat = rebased.T.groupby(fm["sub_category"]).mean().T
fig = px.line(by_cat, title="NAV rebased to 100 - average by sub-category",
              labels={"value": "Index (Jan 2022 = 100)", "date": "", "sub_category": "Sub-category"})
fig.add_vrect(x0="2023-01-01", x1="2023-12-31", fillcolor="green", opacity=0.08, line_width=0)
fig.add_vrect(x0=dd24["peak_date"], x1=dd24["trough_date"], fillcolor="red", opacity=0.08, line_width=0)
fig.update_layout(template="plotly_white")
m.save_plotly(fig, "02_nav_rebased_by_category")
fig.show()

# %% [markdown]
# ## 2. AUM growth by fund house (Seaborn)
# Last snapshot of each calendar year 2022–2025, grouped by AMC.

# %%
aum["year"] = aum["date"].dt.year
yearly = aum[aum["year"].between(2022, 2025)].sort_values("date").groupby(["year", "fund_house"]).last().reset_index()
order = yearly[yearly["year"] == 2025].sort_values("aum_lakh_crore", ascending=False)["fund_house"]
fig, ax = plt.subplots(figsize=(13, 6))
sns.barplot(data=yearly, x="fund_house", y="aum_lakh_crore", hue="year", order=order, palette="Blues", ax=ax)
sbi = yearly[(yearly["fund_house"] == "SBI Mutual Fund") & (yearly["year"] == 2025)]["aum_lakh_crore"].iloc[0]
ax.annotate(f"SBI dominance: \u20b9{sbi:.1f}L Cr", xy=(0.3, sbi), xytext=(1.5, sbi + 0.5),
            arrowprops=dict(arrowstyle="->", color="crimson"), color="crimson", fontsize=11, fontweight="bold")
ax.patches[len(order) * 3].set_edgecolor("crimson")  # SBI 2025 bar
ax.set(title="AUM by fund house, year-end snapshot (\u20b9 lakh crore)", xlabel="", ylabel="AUM (\u20b9 lakh crore)")
plt.xticks(rotation=30, ha="right")
m.save_mpl(fig, "03_aum_by_fund_house_yearly")
plt.show()

# %% [markdown]
# ## 3. Monthly SIP inflows (Plotly)

# %%
peak = sip.loc[sip["sip_inflow_crore"].idxmax()]
fig = go.Figure(go.Scatter(x=sip["month"], y=sip["sip_inflow_crore"], mode="lines+markers",
                           line=dict(color=BLUE), name="SIP inflow"))
fig.add_annotation(x=peak["month"], y=peak["sip_inflow_crore"], ax=-80, ay=-40, showarrow=True, arrowhead=2,
                   text=f"All-time high \u20b9{peak['sip_inflow_crore']:,.0f} Cr ({peak['month']:%b %Y})")
fig.update_layout(title="Monthly SIP inflows, Jan 2022 - Dec 2025", yaxis_title="\u20b9 crore",
                  template="plotly_white")
m.save_plotly(fig, "04_sip_inflow_trend")
fig.show()
print(f"SIP inflow grew {sip['sip_inflow_crore'].iloc[-1] / sip['sip_inflow_crore'].iloc[0] - 1:.0%} "
      f"from {sip['month'].iloc[0]:%b %Y} to {sip['month'].iloc[-1]:%b %Y}")

# %% [markdown]
# ## 4. Category inflow heatmap (Seaborn)

# %%
heat = cat.pivot(index="category", columns="month", values="net_inflow_crore")
heat.columns = heat.columns.strftime("%b %y")
heat = heat.loc[heat.sum(axis=1).sort_values(ascending=False).index]
fig, ax = plt.subplots(figsize=(13, 6))
sns.heatmap(heat, cmap="Blues", annot=True, fmt=".0f", annot_kws={"size": 7}, cbar_kws={"label": "\u20b9 crore"}, ax=ax)
ax.set(title="Net inflow by category and month (FY 2024-25)", xlabel="", ylabel="")
m.save_mpl(fig, "05_category_inflow_heatmap")
plt.show()

# %% [markdown]
# ## 5. Investor demographics

# %%
investors = txn.drop_duplicates("investor_id")
sip_txn = txn[txn["transaction_type"] == "SIP"]
age_order = ["18-25", "26-35", "36-45", "46-55", "56+"]

fig, axes = plt.subplots(1, 3, figsize=(17, 5.5))
ages = investors["age_group"].value_counts().reindex(age_order)
axes[0].pie(ages, labels=ages.index, autopct="%1.0f%%", startangle=90, colors=sns.color_palette("Blues_r", 5))
axes[0].set_title("Investors by age group")
sns.boxplot(data=sip_txn, x="age_group", y="amount_inr", order=age_order, ax=axes[1], color="#8fb3de",
            showfliers=False)
axes[1].set(title="SIP amount by age group (outliers hidden)", xlabel="", ylabel="SIP amount (\u20b9)")
g = investors["gender"].value_counts()
axes[2].bar(g.index, g.values, color=[BLUE, "#e07b91"])
for i, v in enumerate(g.values):
    axes[2].text(i, v, f"{v:,} ({v / g.sum():.0%})", ha="center", va="bottom")
axes[2].set_title("Investors by gender")
m.save_mpl(fig, "06_investor_demographics")
plt.show()

# %% [markdown]
# ## 6. Geographic distribution

# %%
fig, axes = plt.subplots(1, 2, figsize=(16, 6), gridspec_kw={"width_ratios": [2, 1]})
state = sip_txn.groupby("state")["amount_inr"].sum().sort_values() / 1e5
axes[0].barh(state.index, state.values, color=BLUE)
axes[0].set(title="Total SIP amount by state (\u20b9 lakh)", xlabel="\u20b9 lakh")
tier = txn.groupby("city_tier")["amount_inr"].sum()
axes[1].pie(tier, labels=[f"{t} cities" for t in tier.index], autopct="%1.0f%%", colors=[BLUE, "#8fb3de"],
            startangle=90, wedgeprops=dict(width=0.45))
axes[1].set_title("Transaction value: T30 vs B30")
m.save_mpl(fig, "07_geography_state_tier")
plt.show()

# %% [markdown]
# ## 7. Folio count growth

# %%
fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(folio["month"], folio["total_folios_crore"], marker="o", color=BLUE)
for level in (15, 20, 25):
    hit = folio[folio["total_folios_crore"] >= level].iloc[0]
    ax.axhline(level, ls=":", color="grey", lw=0.8)
    ax.annotate(f"{level} Cr crossed\n{hit['month']:%b %Y}", (hit["month"], hit["total_folios_crore"]),
                xytext=(-60, 15), textcoords="offset points", fontsize=9,
                arrowprops=dict(arrowstyle="->", color="grey"))
first, last = folio.iloc[0], folio.iloc[-1]
ax.set(title=f"Industry folios: {first['total_folios_crore']} Cr ({first['month']:%b %Y}) -> "
             f"{last['total_folios_crore']} Cr ({last['month']:%b %Y})", ylabel="Folios (crore)")
m.save_mpl(fig, "08_folio_growth")
plt.show()

# %% [markdown]
# ## 8. Return correlation matrix (10 selected funds)
# Two funds from each of large cap, mid cap, small cap, index and debt.

# %%
rets = m.daily_returns(nav)
pick = [119551, 120503, 100033, 120505, 119598, 118634, 102885, 118635, 120507, 119120]
corr = rets[pick].corr()
labels = [fm.loc[c, "scheme_name"].split(" - ")[0].replace(" Fund", "") for c in pick]
fig, ax = plt.subplots(figsize=(10, 8))
sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, xticklabels=labels, yticklabels=labels, ax=ax)
ax.set_title("Correlation of daily returns - 10 selected funds")
m.save_mpl(fig, "09_return_correlation")
plt.show()

# %% [markdown]
# ## 9. Sector allocation (all equity funds)
# Average portfolio weight per sector across the 34 equity funds with holdings.

# %%
sector = hold.groupby(["amfi_code", "sector"])["weight_pct"].sum().unstack(fill_value=0).mean().sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(9, 9))
ax.pie(sector, labels=sector.index, autopct="%1.1f%%", startangle=90, pctdistance=0.8,
       colors=sns.color_palette("Blues_r", len(sector)), wedgeprops=dict(width=0.4, edgecolor="white"))
ax.set_title("Average sector allocation across equity funds")
m.save_mpl(fig, "10_sector_allocation_donut")
plt.show()

# %% [markdown]
# ## 10. Additional charts

# %%
# 10a. Distribution of daily returns by asset class
r_long = rets.stack().rename("ret").reset_index()
r_long["class"] = r_long["amfi_code"].map(fm["category"])
fig, ax = plt.subplots(figsize=(11, 5))
sns.histplot(data=r_long, x="ret", hue="class", bins=150, stat="density", common_norm=False, element="step", ax=ax)
ax.set(xlim=(-0.05, 0.05), title="Distribution of daily returns: Equity vs Debt", xlabel="Daily return")
m.save_mpl(fig, "11_daily_return_distribution")
plt.show()

# %%
# 10b. Transaction mix and monthly volume
fig, axes = plt.subplots(1, 2, figsize=(16, 5), gridspec_kw={"width_ratios": [1, 2]})
mix = txn.groupby("transaction_type")["amount_inr"].sum()
axes[0].pie(mix, labels=mix.index, autopct="%1.0f%%", colors=[BLUE, "#8fb3de", "#e07b91"],
            wedgeprops=dict(width=0.45))
axes[0].set_title("Transaction value by type")
monthly = txn.groupby([txn["transaction_date"].dt.to_period("M"), "transaction_type"]).size().unstack()
monthly.index = monthly.index.to_timestamp()
monthly.plot(ax=axes[1], marker="o", color=[BLUE, "#8fb3de", "#e07b91"])
axes[1].set(title="Monthly transaction count by type", xlabel="", ylabel="Transactions")
m.save_mpl(fig, "12_transaction_mix_volume")
plt.show()

# %%
# 10c. Risk vs return, and expense ratio vs return (scheme_performance)
perf = m.load("scheme_performance")
fig = px.scatter(perf, x="std_dev_ann_pct", y="return_3yr_pct", size="aum_crore", color="category",
                 hover_name="scheme_name", title="3-year return vs volatility (bubble = AUM)",
                 labels={"std_dev_ann_pct": "Std dev (% p.a.)", "return_3yr_pct": "3-yr CAGR (%)"})
fig.update_layout(template="plotly_white")
m.save_plotly(fig, "13_risk_return_scatter")
fig.show()

fig, ax = plt.subplots(figsize=(10, 5))
sns.regplot(data=perf, x="expense_ratio_pct", y="return_3yr_pct", ax=ax, color=BLUE)
for plan, mk in (("Direct", "D"), ("Regular", "o")):
    s = perf[perf["plan"] == plan]
    ax.scatter(s["expense_ratio_pct"], s["return_3yr_pct"], marker=mk, label=plan, zorder=3)
ax.legend(); ax.set(title="Expense ratio vs 3-year return", xlabel="Expense ratio (%)", ylabel="3-yr CAGR (%)")
m.save_mpl(fig, "14_expense_vs_return")
plt.show()

# %%
# 10d. Market share and SIP accounts
fig, axes = plt.subplots(1, 2, figsize=(16, 5.5))
latest = aum[aum["date"] == aum["date"].max()].set_index("fund_house")["aum_lakh_crore"].sort_values(ascending=False)
axes[0].pie(latest, labels=latest.index, autopct="%1.0f%%", startangle=90, colors=sns.color_palette("Blues_r", 10),
            textprops={"fontsize": 8})
axes[0].set_title(f"AUM market share, {aum['date'].max():%b %Y}")
axes[1].plot(sip["month"], sip["active_sip_accounts_crore"], color=BLUE, label="Active SIP accounts (crore)")
ax2 = axes[1].twinx()
ax2.bar(sip["month"], sip["new_sip_accounts_lakh"], width=20, alpha=0.35, color="grey", label="New accounts (lakh)")
axes[1].set_title("Active vs new SIP accounts"); axes[1].legend(loc="upper left"); ax2.legend(loc="upper center")
m.save_mpl(fig, "15_market_share_sip_accounts")
plt.show()

# %%
# 10e. Average NAV-based annual return by sub-category and year
yr = nav.resample("YE").last().pct_change().iloc[1:]
yr.index = yr.index.year
yr_cat = (yr.T.groupby(fm["sub_category"]).mean() * 100).round(1)
fig, ax = plt.subplots(figsize=(10, 6))
sns.heatmap(yr_cat, annot=True, fmt=".1f", cmap="RdYlGn", center=0, ax=ax, cbar_kws={"label": "%"})
ax.set(title="Calendar-year NAV return by sub-category (%)", xlabel="", ylabel="")
m.save_mpl(fig, "16_yearly_return_by_category")
plt.show()

# %%
print("Charts saved:", len(list(m.CHARTS.glob("*.png"))))
summary = {
    "sip_growth": sip["sip_inflow_crore"].iloc[-1] / sip["sip_inflow_crore"].iloc[0] - 1,
    "sbi_share": latest.iloc[0] / latest.sum(),
    "top_state_sip": state.idxmax(), "low_state_sip": state.idxmin(),
    "t30_share": tier.get("T30", 0) / tier.sum(),
    "age_26_35_share": ages["26-35"] / ages.sum(),
    "male_share": g.get("Male", 0) / g.sum(),
    "median_sip_by_age": sip_txn.groupby("age_group")["amount_inr"].median().to_dict(),
    "top_sector": sector.index[0], "top_sector_w": sector.iloc[0],
    "top_category_inflow": heat.sum(axis=1).idxmax(),
    "corr_equity_mean": corr.iloc[:8, :8].values[np.triu_indices(8, 1)].mean(),
    "corr_debt_equity": corr.iloc[8:, :8].values.mean(),
    "folio_growth": last["total_folios_crore"] / first["total_folios_crore"] - 1,
    "yearly_cat": yr_cat.to_dict(),
}
summary

# %% [markdown]
# ## 10 key EDA findings
#
# 1. **SIP inflows grew 169%**, from ₹11,517 Cr (Jan 2022) to an all-time high of ₹31,002 Cr (Dec 2025). Growth was steady except for a flat patch from Jan to Mar 2025. *(Chart 04_sip_inflow_trend)*
# 2. **SBI Mutual Fund dominates**, with ₹12.5L Cr AUM in Dec 2025, about 20% of the 10 AMCs' combined ₹62.7L Cr. ICICI Prudential (₹10.7L Cr) and HDFC (₹9.3L Cr) follow. *(03_aum_by_fund_house_yearly, 15_market_share_sip_accounts)*
# 3. **Industry folios almost doubled (+97%)**, from 13.26 Cr to 26.12 Cr. They crossed 20 Cr in Oct 2024 and 25 Cr in Sep 2025. *(08_folio_growth)*
# 4. **Liquid funds attracted the most net inflow in FY25**, ahead of every equity category. This is the typical treasury-parking pattern. *(05_category_inflow_heatmap)*
# 5. **Investors aged 26–35 make up 41% of the investor base**, but median SIP size barely changes with age, from ₹5,020 (18–25) to ₹5,420 (56+). *(06_investor_demographics)*
# 6. **Investors are 67% male**, and T30 cities contribute 66% of transaction value, so B30 penetration is still the growth opportunity. *(06_investor_demographics, 07_geography_state_tier)*
# 7. **Madhya Pradesh leads on SIP amount and Maharashtra ranks last.** This is the opposite of real AMFI data, where Maharashtra dominates, and is another sign the dataset is synthetic. *(07_geography_state_tier)*
# 8. **Banking is the largest sector exposure**, at about 19% average weight across equity funds, followed by IT and Pharma. *(10_sector_allocation_donut)*
# 9. **Fund returns are essentially uncorrelated.** The average pairwise correlation is about 0.00, even between two large-cap funds. Real large-cap funds correlate above 0.9, so the NAV series were generated independently and diversification conclusions from them aren't reliable. *(09_return_correlation)*
# 10. **NAVs don't follow the benchmark.** NIFTY 50 rose 16% in 2023 and fell 24% from Mar to Oct 2024. Yet index funds returned +6% in 2024 and Value funds −6%, while Flexi Cap made +47%. Category returns swing widely year to year, and the debt funds (Liquid, Gilt, Short Duration) are the only steady 3–9% performers. *(02_nav_rebased_by_category, 16_yearly_return_by_category)*
