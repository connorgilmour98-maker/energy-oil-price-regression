# How to Read the Regression Tables

**Prepared by Connor Gilmour**

A practical guide to every column in the exported tables and every judgment the report has to make. The worked example at the end uses invented numbers and is labelled as such; no hypothetical number appears in the empirical report.

## The columns

**Intercept (const).** The average monthly return of the equity when every regressor is zero: the drift left over after oil, the market, and the controls have explained what they can. In monthly data it is usually tiny and rarely the interesting number.

**Oil beta (oil_ret).** The heart of the project. With log returns on both sides, it reads as an elasticity: a beta of 0.60 means a 1% monthly oil move was associated with a 0.60% same-month equity move, on average, holding the other regressors fixed. "Holding fixed" matters: the M2 oil beta is the oil effect net of the market, and the M3 beta is net of the market and the segment's own commodity.

**Commodity beta (commodity_ret).** The response to the segment's own product price. For a gas producer, this is the coefficient economics says should dominate. If adding it kills the oil beta, oil was standing in for the own commodity all along.

**Market beta (mkt_ret).** Ordinary equity-market exposure. Expect values near or above 1 for cyclical producers; it is a control here, not the object of study.

**Standard error.** The precision of the estimate. The Newey-West version corrects for volatility clustering and short-lag autocorrelation in monthly returns; the coefficient itself is unchanged by the correction, only the uncertainty around it.

**t-statistic.** Coefficient divided by standard error: how many standard errors the estimate sits from zero. Rule of thumb, past roughly 2 in absolute value the estimate is unlikely to be zero-noise at conventional thresholds.

**p-value.** The probability of an estimate at least this extreme if the true coefficient were zero. Below 0.05 is the conventional line. It is a statement about sampling noise, nothing more.

**95% confidence interval (ci_low, ci_high).** The range of true values consistent with the data. Report and read the interval, not just the point: a beta of 0.55 with an interval of 0.45 to 0.65 and a beta of 0.55 with an interval of 0.05 to 1.05 are different findings that share a point estimate.

**R-squared and adjusted R-squared.** Share of monthly return variance the regressors explain. Adjusted penalizes added regressors. In monthly single-stock data these are typically modest; a low R-squared with a precise beta means oil matters but a lot else moves the stock too, which is exactly what you would expect.

**n_obs, sample_start, sample_end.** The rows actually used after listwise dropping of incomplete weeks. Compare n_obs across models before comparing coefficients: a coefficient that "changed" between M2 and M4 may just be estimated on fewer weeks. The tables carry the window so every estimate is self-describing.

**se_method, nw_lags, oil_benchmark, market_benchmark, commodity_control.** Provenance columns. A results CSV should not need the code that produced it to be interpretable.

**wald_stat, wald_p (asymmetric model only).** Test of oil_pos = oil_neg. A small wald_p says up-oil and down-oil weeks are priced differently; the direction comes from comparing the two coefficients.

**oil_x_&lt;regime&gt; (regime model only).** The change in oil beta inside that regime relative to normal weeks. A significant oil_x_covid of 0.3 means the segment was 0.3 more oil-sensitive during the COVID window than outside it.

## Statistical versus economic significance

A coefficient can clear p &lt; 0.05 and still be too small to matter: with a thousand weeks, a beta of 0.04 can be "significant" while implying that a huge 10% oil week moves the stock 0.4%, inside daily noise. The reverse also happens: a large beta with a wide interval is economically interesting and statistically fragile. The report keeps the two judgments separate and never promotes a result because its p-value cleared a line.

A workable economic-significance frame for this project: multiply the beta by a typical large oil week (3 to 5%) and ask whether the implied equity move would matter to a portfolio decision.

## Reading changes across models

The central research question lives in the M1 to M3 progression. Three patterns to recognize:

1. Beta shrinks from M1 to M2 but stays significant: part of the raw co-movement was shared market exposure, the rest is a commodity link.
2. Beta survives M2 but dies in M3: oil was proxying for the segment's own commodity. The segment is commodity-sensitive, not oil-sensitive.
3. Beta survives M3: oil carries information beyond the market and the own commodity, consistent with substitution effects or oil's role as the energy complex's reference price.

## Worked example (hypothetical, invented numbers, for reading practice only)

Suppose the gas segment table read:

| Model | oil beta | SE | p | 95% CI | R2 | N |
|---|---|---|---|---|---|---|
| M1 baseline | 0.52 | 0.06 | &lt;0.001 | 0.40 to 0.64 | 0.18 | 1,040 |
| M2 market-adjusted | 0.31 | 0.05 | &lt;0.001 | 0.21 to 0.41 | 0.34 | 1,040 |
| M3 commodity-adjusted | 0.09 | 0.05 | 0.08 | -0.01 to 0.19 | 0.41 | 1,038 |

The reading: gas equities co-move with oil (M1), less than half of that survives the market control (M2), and once their own commodity enters, the residual oil effect is small and marginal (M3). The economic translation: gas producers are commodity stocks, but the commodity is gas; oil's apparent influence mostly reflected the market factor and gas-oil correlation. These numbers are invented for this guide and appear nowhere in the empirical report.

## What the tables cannot tell you

Direction of causation, the mix of supply and demand shocks behind any oil move (Kilian's critique), out-of-sample stability, and anything about next week. Betas here are historical, in-sample descriptions.
