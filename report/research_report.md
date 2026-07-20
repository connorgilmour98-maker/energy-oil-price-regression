# Crude Sensitivity: Oil-Price Sensitivity of Energy-Producer Equities Before and After Commodity and Market Controls

**Prepared by Connor Gilmour**

*Monthly evidence from North American markets, 2005 to 2024*

---

> **Note on reproducibility.** Every number in this report is produced by the code in this repository. All reported estimates are generated from the repository outputs after a successful pipeline run. The final text was reconciled against the exported CSV files, and `python -m src.validate_publication` is used as the final check that no temporary result markers remain.

---

## Abstract

This project answers one question: how sensitive are publicly traded energy-sector equities to changes in crude oil prices, and does this sensitivity remain after accounting for each segment's underlying commodity price and broader market returns? Using twenty years of monthly data on North American oil, natural gas, coal, and uranium or nuclear-energy companies (21 companies, 4 ETFs), it estimates oil betas through a nested sequence: a baseline single-factor model, a market-adjusted model, a commodity-adjusted model that adds each segment's own product price, extended controls, and asymmetric, lagged, rolling, and regime-interaction specifications. Standard errors are Newey-West throughout, with the lag choice itself subjected to sensitivity testing. Headline estimates: market-adjusted oil betas were 0.356 for coal, 0.314 for oil producers, 0.268 for natural gas, and 0.220 for uranium/nuclear equities. After own-commodity controls, the oil coefficient remained positive for natural gas (0.222, p = 0.035) and uranium/nuclear (0.245, p = 0.003); coal could not be tested because no consistent coal-price series was supplied. The analysis measures historical association, not causation, over a sample containing the 2008 financial crisis, the 2014 to 2016 oil decline, the COVID-19 disruption, and the 2021 to 2022 energy surge.

## Executive Summary

Energy equities trade as a sector. The four producer segments inside that sector sell different fuels, and the question is whether the market prices them that way. When oil moves one percent in a month, how much do oil producers move? How much do gas, coal, and uranium producers move? And is what moves them actually oil, or the stock market, or their own commodity, with oil just standing nearby?

The model sequence is built to separate those explanations. The baseline regression measures raw co-movement with oil. Adding the market return removes the part that is ordinary equity beta. Adding each segment's own commodity price then asks the decisive question: once a gas producer's returns are allowed to follow gas, does oil still explain anything? A coefficient that survives all three steps is a genuine oil link. One that dies along the way tells you which channel it was proxying for, and that is a finding too.

Findings in brief: After controlling for the S&P 500, coal had the largest oil beta (0.356), followed by oil producers (0.314), natural gas (0.268), and uranium/nuclear (0.220). The market control reduced every coefficient, most sharply for uranium/nuclear. Natural gas retained a smaller oil coefficient after the gas-price control (0.222, p = 0.035); uranium/nuclear also retained a positive coefficient after uranium and market controls (0.245, p = 0.003). None of the four Wald tests rejected equality between positive- and negative-oil coefficients, so the sample does not establish directional asymmetry. The broad result is therefore positive cross-segment oil co-movement, with strength and robustness varying materially by segment.

Nothing here is investment advice. The report documents historical relationships over a specific sample and does not provide a forecast for future months.

## Research Question

**How sensitive are publicly traded energy-sector equities to changes in crude oil prices, and does this sensitivity remain after accounting for each segment's underlying commodity price and broader market returns?**

Supporting questions:

1. Which segment shows the largest raw and adjusted oil sensitivity?
2. How much of each raw oil beta is absorbed by the market factor, and how much by the segment's own commodity?
3. Do equities respond differently to rising versus falling oil prices?
4. Are the relationships stable across regimes, tested formally with interaction terms rather than eyeballed?
5. Do WTI and Brent benchmarks and the other robustness specifications tell the same story?
6. Do individual companies, subsegments, and diversified ETFs give different answers?
7. Do Canadian and US listings differ once each is measured against its home benchmark?

## Economic Motivation

Oil is the reference price of the global energy system. Producers of other fuels compete with it, substitute for it, and are financed by investors who treat "energy" as one allocation. Whether that treatment is justified is measurable, and the stakes are practical: a portfolio manager who buys uranium miners as an oil hedge, or assumes coal equities diversify oil exposure, is making a beta assumption this project tests directly.

Four channels could tie oil prices to non-oil energy equities. Direct revenue exposure applies to oil producers, whose cash flow tracks realized prices. Substitution applies to gas and coal, since power generators and industrial users switch fuels when relative prices move. Common demand shocks apply to everything: global growth lifts all energy demand together. Sentiment and fund flows apply through sector vehicles that buy the four segments as one block. The nested models cannot fully separate these channels, but they narrow the candidates: a coefficient that dies with the market control was a common-shock artifact; one that dies with the own-commodity control was substitution masquerading as oil exposure; one that survives both looks like a genuine oil channel.

## Literature Review

The oil-and-equities literature is large; the entries below are the ones this design leans on, each verified against publisher or index records (see `references.bib` for per-entry verification notes and the specific claim each source supports).

Hamilton (1983) established the macro starting point: oil price increases preceded most post-war US recessions. Jones and Kaul (1996) asked whether stock markets react rationally to oil and found US and Canadian reactions consistent with effects on real cash flows. Sadorsky (1999) showed oil shocks explain a meaningful share of stock return variance and reported asymmetry. Kilian (2009) supplies the interpretive caution that runs through this report: oil price changes driven by supply disruptions, aggregate demand, and precautionary demand have different effects, so a single oil-return coefficient mixes causes. Kilian and Park (2009) applied that decomposition to US equities.

Closest to this project, Boyer and Filion (2007) found Canadian oil and gas stock returns positively associated with both oil and gas prices alongside market and interest-rate factors, with exchange-rate effects differing between producers and integrateds. Ramos and Veiga (2011) found oil to be a globally priced factor for the oil and gas industry across 34 countries, with an asymmetry worth flagging against Sadorsky's: in their sample, oil price rises moved oil and gas equities more than drops did. The asymmetry question, including its direction, is therefore open going in, which is why H5 is stated as a hypothesis rather than a stylized fact.

The contribution here is narrow and practical: one consistent monthly framework applied symmetrically to four producer segments, including coal and uranium, which the producer-equity literature covers far more thinly than oil and gas, with the commodity-control step at the centre and the full pipeline published.

## Hypotheses

Stated before estimation, tested rather than assumed:

- **H1.** Oil-producer equities have positive, statistically significant oil sensitivity that survives the market control.
- **H2.** Natural-gas-producer equities have positive but smaller oil sensitivity, and a substantial part of it is absorbed by the gas-price control.
- **H3.** Coal-producer equities have an unstable, regime-dependent relationship with oil.
- **H4.** Uranium and nuclear equities show weak or no oil sensitivity once the market (and, where measurable, uranium prices) are controlled for.
- **H5.** Positive and negative oil weeks are priced differently; the direction of the asymmetry is left open given conflicting prior evidence.
- **H6.** Oil betas shift significantly inside major regimes, measured by interaction terms.

## Data Sources

| Series | Symbol | Source | Frequency | Units | Notes |
|---|---|---|---|---|---|
| WTI crude, continuous front-month futures | CL=F | Yahoo Finance | Daily | USD/bbl | Primary oil benchmark; futures chain, see roll note |
| Brent crude, continuous front-month futures | BZ=F | Yahoo Finance | Daily | USD/bbl | Robustness benchmark |
| WTI spot (Cushing) | DCOILWTICO | FRED | Daily | USD/bbl | Spot cross-check; not a futures series |
| Brent spot | DCOILBRENTEU | FRED | Daily | USD/bbl | Spot cross-check |
| Henry Hub gas, front-month futures | NG=F | Yahoo Finance | Daily | USD/MMBtu | Gas segment commodity control |
| Henry Hub spot | DHHNGSP | FRED | Daily | USD/MMBtu | Cross-check |
| S&P 500 | ^GSPC | Yahoo Finance | Daily | Index | US market benchmark |
| S&P/TSX Composite | ^GSPTSE | Yahoo Finance | Daily | Index | Canadian benchmark |
| CBOE VIX | ^VIX | Yahoo Finance | Daily | Index | Volatility control (log change) |
| 10-year Treasury yield | ^TNX / DGS10 | Yahoo / FRED | Daily | Percent | Rate control, entered as a LEVEL DIFFERENCE |
| USD/CAD | CAD=X / DEXCAUS | Yahoo / FRED | Daily | CAD per USD | FX control for Canadian names |
| Equity sample (21 companies, 4 ETFs) | see classification table | Yahoo Finance | Daily | Local currency | Adjusted closes, adjusted once at source |
| Coal spot (optional) | manual CSV | EIA coal spot | Resampled monthly | USD/short ton | Manual download; native frequency, never interpolated |
| Uranium spot (optional) | manual CSV | Cameco IR (UxC) | Monthly | USD/lb | Manual entry; native frequency |
| Sprott Physical Uranium Trust | U-UN.TO | Yahoo Finance | Daily | CAD | Clearly labelled traded-vehicle PROXY, not a commodity price |

CL=F and BZ=F are continuous front-month futures chains, not spot prices. Futures returns embed roll effects when the front contract changes, which can differ from spot dynamics especially in steep contango or backwardation; the April 2020 episode is the extreme case. The FRED spot series are collected precisely so the futures-versus-spot distinction can be checked rather than assumed, and neither series is ever labelled as the other. Retrieval date, row counts, and per-symbol status for every series are written automatically to `data/raw/retrieval_log.json`. Adjusted closes incorporate splits and dividends once, at the source, with no second adjustment downstream.

## Sample Selection and Classification

January 2005 through December 2024: twenty years spanning the pre-crisis boom and 2008 collapse, the shale-era 2014 to 2016 decline, the COVID-19 shock including the negative WTI print, and the 2021 to 2022 surge. The end date is frozen so the published estimates describe a fixed, citable sample; updating it is a one-line change in `src/config.py`, documented there.

Twenty-one companies and four ETFs across four segments, with subsegment labels because the economics differ inside segments:

| Ticker | Name | Segment | Subsegment | Country | Currency |
|---|---|---|---|---|---|
| XOM | Exxon Mobil | Oil | Integrated | US | USD |
| CVX | Chevron | Oil | Integrated | US | USD |
| COP | ConocoPhillips | Oil | Upstream | US | USD |
| CNQ.TO | Canadian Natural Resources | Oil | Upstream | CA | CAD |
| SU.TO | Suncor Energy | Oil | Integrated | CA | CAD |
| IMO.TO | Imperial Oil | Oil | Integrated | CA | CAD |
| XLE | Energy Select Sector SPDR | Oil | Sector ETF | US | USD |
| XEG.TO | iShares S&P/TSX Capped Energy | Oil | Sector ETF | CA | CAD |
| EQT | EQT Corporation | Natural gas | Gas-focused | US | USD |
| RRC | Range Resources | Natural gas | Gas-focused | US | USD |
| AR | Antero Resources (listed 2013) | Natural gas | Gas-focused | US | USD |
| TOU.TO | Tourmaline Oil (listed 2010) | Natural gas | Gas-focused | CA | CAD |
| ARX.TO | ARC Resources | Natural gas | Mixed oil and gas | CA | CAD |
| FCG | First Trust Natural Gas ETF | Natural gas | Sector ETF | US | USD |
| ARLP | Alliance Resource Partners | Coal | Thermal | US | USD |
| BTU | Peabody Energy (relisted 2017) | Coal | Thermal and met | US | USD |
| HCC | Warrior Met Coal (listed 2017) | Coal | Metallurgical | US | USD |
| CNR | Core Natural Resources / predecessor CONSOL Energy historical series | Coal | Thermal | US | USD |
| CCJ | Cameco | Uranium/nuclear | Miner | CA | USD listing used |
| DNN | Denison Mines | Uranium/nuclear | Developer | CA | USD listing used |
| NXE | NexGen Energy (listed 2016) | Uranium/nuclear | Developer | CA | USD listing used |
| UEC | Uranium Energy Corp | Uranium/nuclear | Developer | US | USD |
| LEU | Centrus Energy (relisted 2014) | Uranium/nuclear | Fuel cycle | US | USD |
| BWXT | BWX Technologies (spun off 2015) | Uranium/nuclear | Equipment | US | USD |
| URA | Global X Uranium ETF (inception 2010) | Uranium/nuclear | Sector ETF | US | USD |

Selection logic per segment. Oil: the largest liquid names with full sample history, split between integrateds (whose refining arms dampen crude sensitivity) and purer upstream exposure so the company-level results can show the difference. Natural gas: production mixes weighted to gas, with the caveat that no North American producer is 100% gas and ARX.TO is classified mixed after the 2021 Seven Generations merger. Coal: the investable US set, which is unavoidably a post-bankruptcy set; the 2015 to 2016 Chapter 11 wave restructured most of the industry, so full-period coal results describe survivors and relistings, thermal and metallurgical exposure are labelled separately, and pre-2016 versus post-2016 coal are treated as close to different samples. No coal ETF exists in usable form; KOL was liquidated in 2020, which is itself information about the segment. Uranium and nuclear: liquid North American names spanning miners, developers, fuel cycle, and equipment; several developers are pre-revenue and their equities behave like options on the uranium price. Regulated nuclear utilities are deliberately excluded: rate-based revenues make them utility stocks, and pooling them with miners would blur the segment rather than enlarge it. Where a subsegment is too thin to estimate on its own (single-name subsegments), the report says so and does not manufacture a portfolio.

Securities were chosen on size, liquidity, listing history, and commodity exposure, never on whether their results cooperate. Late-listing names enter the panel at their listing date; equal-weighted portfolios average over available names each month, so no look-ahead or backfill enters.

## Variable Definitions and Alignment

All price series become continuously compounded monthly log returns, r_t = ln(P_t / P_{t-1}), using calendar month-end observations. Each series is resampled independently to calendar month-end using the final available observation within that month. A month with no observation remains missing and is never filled forward. US and Canadian holiday calendars therefore need no special cases, and every regression drops incomplete months listwise with the resulting N recorded in its export.

Two variables are deliberately not log returns. The 10-year yield is a yield, not a price, and enters as the monthly first difference in percentage points (`d_rate_10y`). The VIX enters as a log change, an approximate percentage change in implied volatility. The USD/CAD log return joins the extended model for segments containing Canadian names, whose revenues are USD-linked while their listings are CAD; Boyer and Filion (2007) document exactly this exchange-rate channel for Canadian energy stocks.

Prices in levels are never regressed on levels. Equity and oil prices are near unit-root processes, and level-on-level regressions of integrated series produce spurious fits. Augmented Dickey-Fuller confirmations that every return series rejects the unit-root null appear in the Technical Appendix: tests on 6 benchmark and representative equity return series rejected the unit-root null at the 1% level for 6 series. By contrast, only 1 of 6 corresponding price-level series rejected at 5%; the complete results appear in the Technical Appendix.

## Descriptive Statistics

| Segment | Mean monthly | Monthly volatility | Annualised return | Annualised volatility | Skew | Excess kurtosis | Minimum | Maximum | N |
|---|---|---|---|---|---|---|---|---|---|
| Oil | 0.7% | 7.3% | 8.5% | 25.3% | -0.705 | 6.407 | -44.1% | 27.4% | 239 |
| Natural gas | 0.6% | 10.7% | 7.0% | 37.0% | 1.328 | 12.269 | -35.6% | 78.7% | 239 |
| Coal | 0.9% | 11.6% | 11.2% | 40.1% | -0.671 | 3.438 | -60.5% | 34.7% | 239 |
| Uranium/nuclear | 0.1% | 13.5% | 1.3% | 46.9% | 0.081 | 2.352 | -54.3% | 57.0% | 239 |

Uranium/nuclear was the most volatile portfolio on both monthly and annualised measures, followed by coal, natural gas, and oil. Natural gas had the largest positive extreme and the greatest excess kurtosis, while coal recorded the deepest monthly loss. All portfolios had 239 usable monthly observations; late listings change portfolio composition rather than the portfolio-level time span because equal weighting uses available constituents.


## Methodology

Eight specifications, estimated per equal-weighted segment portfolio and (M1, M2) per company. Model numbering is used consistently across the code, the exports, and this report.

**M1 baseline.**

    R_it = a + b1 * Oil_t + e_it

The unconditional monthly oil beta. With log returns on both sides, b1 reads as an elasticity: the average same-month percentage equity response to a one-percent oil move.

**M2 market-adjusted.**

    R_it = a + b1 * Oil_t + b2 * Mkt_t + e_it

The market return absorbs the common equity factor. The fall in b1 from M1 to M2 measures how much raw co-movement was shared market exposure.

**M3 commodity-adjusted.** The specification the research question turns on:

    R_it = a + b1 * Oil_t + b2 * OwnCommodity_t + b3 * Mkt_t + e_it

For gas producers the own commodity is Henry Hub futures. For coal and uranium it is the manual spot series where supplied, aligned to calendar month-end before monthly returns are calculated and never interpolated to a higher frequency; where absent, M3 is omitted for that segment and flagged, not faked. An oil beta that survives M3 is oil information beyond both the market and the segment's own product. A sector ETF is never used as a commodity series, and the Sprott physical trust appears only as a clearly labelled traded-vehicle proxy in supplementary results.

**M4 extended.**

    R_it = a + b1 Oil_t + b2 OwnCommodity_t + b3 Mkt_t + b4 dRate_t + b5 dVIX_t [+ b6 FX_t] + e_it

Rates (discounting channel), volatility (risk appetite), and, for segments with Canadian names, the USD/CAD return. Every control has the stated economic rationale; none is added to chase fit, and variance inflation factors for the full regressor set are reported.

**M5 asymmetric.** Oil returns split into positive and negative parts, estimated with the market control, with a Wald test of coefficient equality deciding whether the response is asymmetric and the coefficient comparison giving its direction.

**M6 lagged.** Contemporaneous oil plus two monthly lags. Two lags provide a short test for delayed adjustment while limiting overfitting in the monthly sample.

**M7 rolling.** The baseline beta over rolling 36-month windows (60 months as a check). Descriptive by design; formal inference about time variation belongs to M8 and the subperiod splits.

**M8 regime interaction.**

    R_it = a + b1 Oil_t + b2 Mkt_t + sum_r [ g_r D_rt + d_r (Oil_t x D_rt) ] + e_it

d_r is the change in oil beta inside regime r (GFC, 2014-16 oil bust, COVID, 2021-22 surge) relative to normal months, with its own standard error. This is the formal counterpart to the rolling chart.

Inference uses Newey-West standard errors with 2 lags on the monthly models, addressing volatility clustering and short-lag autocorrelation; coefficients are unchanged by the correction, only their uncertainty. Robustness block R8 re-estimates the headline models with 1, 2, and 3 lags so sensitivity to the HAC setting is reported rather than assumed. Residual diagnostics (Breusch-Pagan, Ljung-Box, Jarque-Bera, Cook's distance) are in the Technical Appendix. Statistical significance is never treated as economic significance: a precisely estimated 0.05 beta can matter to no portfolio decision, and the discussion keeps the two judgments separate throughout (see `docs/interpretation_guide.md`).

## Baseline Results (M1)

| Segment | Oil beta | NW SE | t | p-value | 95% CI | RÂ² | N | Sample |
|---|---|---|---|---|---|---|---|---|
| Oil | 0.421 | 0.066 | 6.384 | p < 0.001 | [0.291, 0.550] | 0.418 | 239 | 2005-02-28 to 2024-12-31 |
| Natural gas | 0.373 | 0.087 | 4.306 | p < 0.001 | [0.203, 0.543] | 0.154 | 239 | 2005-02-28 to 2024-12-31 |
| Coal | 0.457 | 0.105 | 4.346 | p < 0.001 | [0.251, 0.663] | 0.197 | 239 | 2005-02-28 to 2024-12-31 |
| Uranium/nuclear | 0.464 | 0.111 | 4.196 | p < 0.001 | [0.247, 0.680] | 0.148 | 239 | 2005-02-28 to 2024-12-31 |

All four unconditional oil betas were positive and statistically significant. A 1% monthly WTI return was associated with approximately 0.37% to 0.46% in same-month segment returns. Oil alone explained 41.8% of oil-producer return variance, but only 14.8% to 19.7% for the other segments, indicating much greater direct exposure among oil producers.

## Market-Adjusted Results (M2)

| Segment | M1 beta | M2 beta | Absolute drop | Drop from M1 | M2 p-value | 95% CI | M2 RÂ² |
|---|---|---|---|---|---|---|---|
| Oil | 0.421 | 0.314 | 0.107 | 25.3% | p < 0.001 | [0.183, 0.445] | 0.543 |
| Natural gas | 0.373 | 0.268 | 0.105 | 28.2% | p = 0.028 | [0.029, 0.506] | 0.212 |
| Coal | 0.457 | 0.356 | 0.100 | 22.0% | p = 0.001 | [0.139, 0.573] | 0.241 |
| Uranium/nuclear | 0.464 | 0.220 | 0.244 | 52.6% | p = 0.017 | [0.040, 0.400] | 0.339 |

The market factor reduced every oil coefficient, confirming that part of the raw relationship was ordinary equity-market exposure. The decline was roughly one quarter for oil, natural gas, and coal, but more than one half for uranium/nuclear. Every M2 coefficient nevertheless remained positive and significant at 5%. H1 is supported: the oil-producer beta remained 0.314 (p < 0.001) after market adjustment.

## Commodity-Adjusted Results (M3)

| Segment | Oil beta | NW SE | p-value | 95% CI | Own-commodity beta | Model RÂ² | N |
|---|---|---|---|---|---|---|---|
| Natural gas | 0.222 | 0.105 | p = 0.035 | [0.016, 0.427] | 0.301 (p < 0.001) | 0.389 | 239 |
| Uranium/nuclear | 0.245 | 0.084 | p = 0.003 | [0.081, 0.409] | 0.404 (p < 0.001) | 0.387 | 239 |

Natural gas retained a smaller but statistically significant oil beta after controlling for Henry Hub and the market. Relative to M1, its oil coefficient declined from 0.373 to 0.222, supporting H2's attenuation prediction, though not elimination. Uranium/nuclear also retained a positive oil coefficient after uranium-price and market controls, directly rejecting H4's prediction of weak or no residual sensitivity in this specification. Oil producers do not receive a separate own-commodity regressor because WTI is already the commodity of interest. Coal M3 is omitted because no consistent coal-price series was supplied, so coal's central own-commodity-adjusted question remains unanswered.

## Extended Controls (M4)

| Segment | Oil beta | NW SE | p-value | 95% CI | RÂ² |
|---|---|---|---|---|---|
| Oil | 0.290 | 0.074 | p < 0.001 | [0.145, 0.435] | 0.556 |
| Natural gas | 0.185 | 0.102 | p = 0.071 | [-0.016, 0.385] | 0.402 |
| Coal | 0.346 | 0.117 | p = 0.003 | [0.116, 0.575] | 0.243 |
| Uranium/nuclear | 0.092 | 0.075 | p = 0.219 | [-0.055, 0.238] | 0.453 |

The oil and coal coefficients remained positive and significant after rates, VIX, and applicable FX controls. Natural gas fell to 0.185 (p = 0.071), while uranium/nuclear fell to 0.092 (p = 0.219). Thus the natural-gas link becomes marginal and the uranium/nuclear link does not survive the most saturated specification. Multicollinearity is not a concern: the largest extended-model VIF was 2.84 for mkt_ret, below the pre-stated discussion threshold of 5.

## Asymmetric and Lagged Effects (M5, M6)

**Asymmetry (M5)**

| Segment | Positive-oil beta | Positive p | Negative-oil beta | Negative p | Wald statistic | Wald p |
|---|---|---|---|---|---|---|
| Oil | 0.252 | p = 0.118 | 0.365 | p < 0.001 | 0.300 | p = 0.584 |
| Natural gas | 0.214 | p = 0.254 | 0.312 | p = 0.003 | 0.297 | p = 0.586 |
| Coal | 0.186 | p = 0.375 | 0.497 | p < 0.001 | 1.075 | p = 0.300 |
| Uranium/nuclear | 0.247 | p = 0.063 | 0.197 | p = 0.107 | 0.078 | p = 0.779 |

No Wald test rejected equality at the 5% level. Negative-oil coefficients were numerically larger for oil, natural gas, and coal, but the differences were not statistically established. H5 is therefore not supported.

**Lagged effects (M6)**

| Segment | Contemporaneous | Lag 1 | Lag 2 |
|---|---|---|---|
| Oil | 0.338 (p < 0.001) | -0.094 (p = 0.017) | 0.035 (p = 0.545) |
| Natural gas | 0.355 (p < 0.001) | -0.289 (p = 0.041) | 0.153 (p = 0.010) |
| Coal | 0.402 (p < 0.001) | -0.085 (p = 0.275) | 0.156 (p = 0.054) |
| Uranium/nuclear | 0.241 (p = 0.003) | -0.115 (p = 0.138) | 0.004 (p = 0.953) |

Contemporaneous exposure remained positive and significant in every segment. Oil had a small negative first lag; natural gas had significant negative first- and positive second-lag coefficients; coal's second lag was marginal; uranium/nuclear had no significant lagged terms. The export does not contain a joint Wald test for the lag coefficients, so the report does not claim joint delayed effects. Overall, pricing appears primarily contemporaneous, with the natural-gas pattern the clearest exception.

## Rolling, Regime, and Subperiod Evidence (M7, M8)

**Rolling 36-month estimates (descriptive)**

| Segment | Minimum beta | Maximum beta | Latest beta | Windows with CI above zero |
|---|---|---|---|---|
| Oil | 0.207 (2015-08) | 0.724 (2023-06) | 0.657 | 100.0% |
| Natural gas | 0.066 (2023-03) | 0.735 (2020-01) | 0.589 | 81.9% |
| Coal | 0.125 (2023-03) | 0.767 (2008-09) | 0.358 | 78.4% |
| Uranium/nuclear | 0.012 (2024-11) | 1.085 (2008-11) | 0.033 | 84.3% |

All rolling point estimates remained positive, but their magnitudes varied substantially, particularly for uranium/nuclear, coal, and natural gas.

**Statistically significant M8 oil-beta interactions**

| Segment | Regime | Interaction | p-value | 95% CI |
|---|---|---|---|---|
| Oil | GFC | -0.246 | p < 0.001 | [-0.381, -0.112] |
| Oil | 2014â€“16 oil bust | -0.203 | p = 0.004 | [-0.341, -0.065] |
| Natural gas | GFC | -0.339 | p = 0.015 | [-0.612, -0.066] |
| Coal | GFC | -0.351 | p = 0.045 | [-0.695, -0.007] |
| Uranium/nuclear | COVID | -0.354 | p < 0.001 | [-0.549, -0.158] |

Oil sensitivity was significantly lower during the GFC for oil, natural gas, and coal; oil producers also had a lower beta during the 2014â€“16 oil bust, while uranium/nuclear had a sharply lower oil beta during COVID. H6 is supported in the limited sense that some regime interactions are significant, but shifts are not universal across segments or episodes.

**Pre- and post-2015 market-adjusted betas**

| Segment | Pre-2015 beta | Post-2015 beta | Post minus pre | Approx. difference p |
|---|---|---|---|---|
| Oil | 0.323 (p < 0.001) | 0.308 (p = 0.001) | -0.015 | p = 0.889 |
| Natural gas | 0.298 (p < 0.001) | 0.247 (p = 0.164) | -0.051 | p = 0.791 |
| Coal | 0.285 (p = 0.006) | 0.385 (p = 0.013) | 0.100 | p = 0.593 |
| Uranium/nuclear | 0.384 (p = 0.004) | 0.154 (p = 0.068) | -0.230 | p = 0.147 |

No pre/post difference was statistically distinguishable from zero under an approximate independent-subsample comparison. Coal's point estimate rose after 2015 and remained significant, but the difference was small relative to its uncertainty. H3 is therefore only partially supported: coal shows time variation and a significant GFC interaction, but not a decisive pre/post structural break.

## Robustness

Seven robustness families re-estimate or challenge the headline model: R1 substitutes Brent for WTI; R3 uses winsorized returns; R4 excludes months with absolute oil moves above 10%; R5 compares pre- and post-2015 subperiods; R6 uses country-specific market benchmarks; R7 compares ETFs with equal-weighted portfolios; and R8 varies the Newey-West setting across 1, 2, and 3 lags. The former frequency-comparison R2 specification was retired when monthly data became the primary design.

| Segment | WTI | Brent | Winsorized | No extreme months | Pre/Post 2015 | NW-lag p range |
|---|---|---|---|---|---|---|
| Oil | 0.314 | 0.368 | 0.350 | 0.351 (p < 0.001) | 0.323 / 0.308 | 7.85e-07â€“1.68e-05 |
| Natural gas | 0.268 | 0.386 | 0.408 | 0.192 (p = 0.320) | 0.298 / 0.247 | 0.0192â€“0.0295 |
| Coal | 0.356 | 0.510 | 0.383 | 0.200 (p = 0.169) | 0.285 / 0.385 | 0.000577â€“0.00294 |
| Uranium/nuclear | 0.220 | 0.294 | 0.312 | 0.305 (p = 0.048) | 0.384 / 0.154 | 0.0112â€“0.0211 |

Signs were positive throughout. Oil was the most stable result: it remained significant under every variation and its coefficient stayed near the headline estimate. Natural gas was directionally stable but lost significance after extreme months were removed and in the post-2015 sample. Coal also lost significance without extreme months and was materially larger under Brent. Uranium/nuclear generally remained positive, but the post-2015 estimate was only marginal and the URA ETF coefficient was not significant. All four headline coefficients remained significant under Newey-West lag settings of one, two, and three. The appropriate verdict is robust for oil and specification-dependent but consistently positive for the other segments.

## Discussion

The model sequence separates a broad energy factor from segment-specific exposure. Oil producers had the strongest fit and a market-adjusted beta of 0.314; the coefficient remained significant in M4. Within the segment, purer upstream exposures were generally larger (CNQ.TO 0.421 (p < 0.001); COP 0.365 (p < 0.001)) than the major integrated firms (XOM 0.208 (p < 0.001); CVX 0.190 (p < 0.001)), consistent with refining and diversification dampening crude sensitivity.

Natural gas moved with both oil and Henry Hub. Its oil beta declined from 0.373 in M1 to 0.222 in M3, but remained significant before the extended controls. Company estimates were heterogeneous, ranging from EQT 0.036 (p = 0.813) to AR 0.452 (p = 0.049), and the FCG ETF had a coefficient of 0.464. This is not a single pure gas factor.

Coal's market-adjusted beta was the largest of the four segment portfolios, but the absent coal-price control prevents a full causal-channel reading. BTU was highest at 0.486, while HCC and ARLP were similar at 0.357 and 0.353; the data do not reveal a clean thermal-versus-metallurgical split. Coal's loss of significance when extreme oil months are removed reinforces the specification-dependent verdict.

Uranium/nuclear's oil beta was cut sharply by the market control, yet remained positive in M3 at 0.245. It disappeared in M4, and the URA ETF estimate was only 0.081 (p = 0.285). Country results were also uneven: the Canadian uranium/nuclear basket was 0.034 (p = 0.738), while the US basket was 0.226 (p = 0.011). The portfolio-level oil link is therefore real in the narrower M3 specification but not universal across vehicles or extended controls.

The regime and lag evidence adds timing rather than a single stable structural story. Some crisis interactions reduced oil betas, and natural gas displayed the clearest delayed pattern. Country-specific oil estimates were similar (0.233 in Canada and 0.254 in the US), while gas and uranium results were more sensitive to geography and composition. Overall, investors appear to price a common energy component, but the strength and durability of that component depend on segment, constituent mix, benchmark, and sample treatment.

## Limitations

Six limitations matter most. Association is not causation, and Kilian's critique applies in full: a single oil-return regressor mixes supply, demand, and precautionary shocks that need not move equities alike. Survivorship bias is severe in coal and present everywhere; the sample necessarily holds firms that still exist, and coal's 2016 discontinuity makes its full-period estimates a blend of different capital structures. Classification is imperfect: integrateds refine, gas producers sell liquids, nuclear suppliers diversify, and the subsegment labels mitigate but cannot remove this. Several securities list mid-sample, so portfolio composition changes over time in ways equal weighting handles mechanically but not ideally. The coal commodity control is unavailable, so coal cannot receive the full M3 test. Uranium uses a manually documented monthly spot-price series, which supports M3 but remains a spot proxy for a market where long-term contracting is economically important. Front-month futures returns embed roll effects that differ from spot dynamics, which is why the FRED spot series exist as cross-checks.

In-sample estimates describe the past. No beta here is a forecast, and nothing in this report is investment advice.

## Conclusion

**H1 is supported:** oil producers retained a market-adjusted oil beta of 0.314 (p < 0.001). **H2 is supported with qualification:** natural gas fell to 0.222 after gas and market controls but remained significant (p = 0.035). **H3 is partially supported:** coal showed rolling and GFC-related variation, but its pre/post-2015 difference was not statistically decisive. **H4 is rejected in M3 but becomes plausible in M4:** uranium/nuclear retained an M3 beta of 0.245 (p = 0.003) but fell to 0.092 (p = 0.219) under extended controls. **H5 is not supported:** no positive-versus-negative Wald test was significant. **H6 is supported selectively:** significant interaction effects appeared in several crises, but not uniformly.

The most decision-relevant finding is that positive oil sensitivity extends beyond oil producers, yet only the oil-producer result is consistently robust across the full variation set. Natural gas, coal, and uranium/nuclear should not be treated as mechanically equivalent oil exposures. These estimates remain historical associations: the design cannot identify causal shock direction, separate oil-supply from demand shocks, or guarantee out-of-sample stability.

## Opportunities for Further Research

Kilian-style shock decomposition applied to producer equities would separate demand-driven from supply-driven oil-price changes. Firm fundamentals (hedge books, production mix, leverage) could turn the segment story cross-sectional. Term-price data would fit how the uranium market actually contracts far better than spot. A multi-country extension would test whether the segment ranking is a global regularity or a North American one.

## Marker Inventory

Every unresolved marker, what fills it, and what generates that file. `python -m src.validate_publication` fails while any row remains unfilled.

| Report section | Required output | Generated by | File | Type | Validation |
|---|---|---|---|---|---|
| Abstract, Baseline (M1) | M1 coefficient rows | `python -m src.run_analysis` | outputs/model_results/segment_regressions.csv | Table | file exists, m1 rows present |
| Executive Summary, Conclusion | Reviewed interpretation | `python -m src.generate_report_assets` then manual review | outputs/tables/interpretation_summary.csv, draft_interpretation.md | Written | manual review completed |
| Variable Definitions, Appendix A2 | ADF tests | notebook 02 / diagnostics | notebook output, appendix table | Table | returns reject unit root |
| Descriptive Statistics | Summary stats | `python -m src.generate_report_assets` | outputs/tables/descriptive_stats.csv | Table | file exists |
| M2 section | M2 rows + chart | run_analysis + generate_report_assets | segment_regressions.csv, figures/05_beta_comparison.png | Table + figure | both exist |
| M3 section | M3 rows | run_analysis (needs manual commodity CSVs for coal, uranium) | segment_regressions.csv | Table | rows present or omission flagged |
| M4 section | M4 rows + VIF | run_analysis | segment_regressions.csv, vif_*.csv | Tables | VIFs reviewed |
| M5/M6 section | Asymmetric + lagged rows | run_analysis | segment_regressions.csv | Table | wald columns present |
| M7/M8 section | Rolling chart + interactions + subperiods | run_analysis + generate_report_assets | figures/06_rolling_betas.png, segment_regressions.csv, robustness_all.csv | Figure + tables | all exist |
| Robustness | All robustness rows | run_analysis | outputs/model_results/robustness_all.csv | Table | R1-R8 model labels present |
| Discussion | Written synthesis | author, from all of the above | n/a | Written | consistent with tables |
| Appendix A3, A4, A6, A8 | Diagnostics, VIF, Wald, environment | run_analysis; pip freeze | diag_*.csv, vif_*.csv, segment_regressions.csv | Tables | files exist |

## References

Boyer, M. M., and D. Filion (2007). "Common and fundamental factors in stock returns of Canadian oil and gas companies." *Energy Economics*, 29(3), 428-453. doi:10.1016/j.eneco.2005.12.003.

Dickey, D. A., and W. A. Fuller (1979). "Distribution of the Estimators for Autoregressive Time Series with a Unit Root." *Journal of the American Statistical Association*, 74(366), 427-431.

Hamilton, J. D. (1983). "Oil and the Macroeconomy since World War II." *Journal of Political Economy*, 91(2), 228-248.

Jones, C. M., and G. Kaul (1996). "Oil and the Stock Markets." *Journal of Finance*, 51(2), 463-491.

Kilian, L. (2009). "Not All Oil Price Shocks Are Alike: Disentangling Demand and Supply Shocks in the Crude Oil Market." *American Economic Review*, 99(3), 1053-1069.

Kilian, L., and C. Park (2009). "The Impact of Oil Price Shocks on the U.S. Stock Market." *International Economic Review*, 50(4), 1267-1287. doi:10.1111/j.1468-2354.2009.00568.x.

Newey, W. K., and K. D. West (1987). "A Simple, Positive Semi-Definite, Heteroskedasticity and Autocorrelation Consistent Covariance Matrix." *Econometrica*, 55(3), 703-708.

Ramos, S. B., and H. Veiga (2011). "Risk factors in oil and gas industry returns: International evidence." *Energy Economics*, 33(3), 525-542.

Sadorsky, P. (1999). "Oil price shocks and stock market activity." *Energy Economics*, 21(5), 449-469.

Verification status per entry, including the dates non-canonical entries were checked against publisher records, is recorded in `references.bib`.

## Technical Appendix and Data Dictionary

Estimation detail, diagnostics, and stationarity tests: `report/technical_appendix.md`. Per-series definitions, units, sources, and manual-data instructions: `data/data_dictionary.md`. Reading guidance for every statistic: `docs/interpretation_guide.md`.

