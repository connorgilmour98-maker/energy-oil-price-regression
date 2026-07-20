# Data Dictionary

Every series used in the project, its source, symbol, units, native frequency, and how it enters the analysis. Retrieval timestamps and per-symbol status are written automatically to `data/raw/retrieval_log.json` when `src/data_collection.py` runs.

## Market variables

| Column | Symbol | Source | Native freq | Units | Role |
|---|---|---|---|---|---|
| CL=F | WTI front-month futures | Yahoo Finance | Daily | USD/bbl | Primary oil benchmark |
| BZ=F | Brent front-month futures | Yahoo Finance | Daily | USD/bbl | Robustness oil benchmark |
| fred_wti_spot | DCOILWTICO | FRED | Daily | USD/bbl | Spot cross-check |
| fred_brent_spot | DCOILBRENTEU | FRED | Daily | USD/bbl | Spot cross-check |
| NG=F | Henry Hub front-month futures | Yahoo Finance | Daily | USD/MMBtu | Gas own-commodity control |
| ^GSPC | S&P 500 index | Yahoo Finance | Daily | Index pts | US market benchmark |
| ^GSPTSE | S&P/TSX Composite | Yahoo Finance | Daily | Index pts | Canadian market benchmark |
| ^VIX | CBOE Volatility Index | Yahoo Finance | Daily | Index pts | Risk-appetite control |
| ^TNX | 10-year Treasury yield x10 | Yahoo Finance | Daily | Percent x10 | Rate control |
| fred_treasury_10y | DGS10 | FRED | Daily | Percent | Rate cross-check |
| CAD=X | USD/CAD | Yahoo Finance | Daily | CAD per USD | FX control for Canadian names |
| fred_usdcad | DEXCAUS | FRED | Daily | CAD per USD | FX cross-check |

## Equity sample

All equity series are Yahoo Finance adjusted daily closes (`auto_adjust=True`), so dividends and splits are incorporated. Canadian tickers carry the `.TO` suffix and are quoted in CAD.

| Ticker | Company / fund | Segment | Country | Listing caveat |
|---|---|---|---|---|
| XOM | Exxon Mobil | Oil | US | Integrated; refining dampens crude beta |
| CVX | Chevron | Oil | US | Integrated |
| COP | ConocoPhillips | Oil | US | Refining spun off as PSX in 2012 |
| CNQ.TO | Canadian Natural Resources | Oil | CA | |
| SU.TO | Suncor Energy | Oil | CA | Integrated with refining |
| IMO.TO | Imperial Oil | Oil | CA | Integrated |
| XLE | Energy Select Sector SPDR | Oil (ETF) | US | Broad energy, oil-dominated |
| XEG.TO | iShares S&P/TSX Capped Energy | Oil (ETF) | CA | |
| EQT | EQT Corporation | Natural gas | US | Midstream separated 2018 (ETRN) |
| RRC | Range Resources | Natural gas | US | |
| AR | Antero Resources | Natural gas | US | Listed Oct 2013 |
| TOU.TO | Tourmaline Oil | Natural gas | CA | Listed Nov 2010; gas-weighted despite name |
| ARX.TO | ARC Resources | Natural gas | CA | Merged with Seven Generations 2021 |
| FCG | First Trust Natural Gas ETF | Natural gas (ETF) | US | Holds liquids-exposed E&Ps too |
| ARLP | Alliance Resource Partners | Coal | US | MLP structure; thermal |
| BTU | Peabody Energy | Coal | US | Chapter 11 2016, relisted Apr 2017; pre/post series are different capital structures |
| ARCH | Arch Resources | Coal | US | Chapter 11 2016, relisted Oct 2016; shifted to met coal |
| HCC | Warrior Met Coal | Coal | US | Listed Apr 2017; metallurgical |
| CEIX | CONSOL Energy | Coal | US | Spun off Nov 2017; thermal |
| CCJ | Cameco | Uranium/nuclear | CA | US listing used for liquidity |
| DNN | Denison Mines | Uranium/nuclear | CA | Development stage |
| NXE | NexGen Energy | Uranium/nuclear | CA | Listed 2016; development stage |
| UEC | Uranium Energy Corp | Uranium/nuclear | US | |
| LEU | Centrus Energy | Uranium/nuclear | US | USEC Chapter 11, relisted 2014; fuel cycle |
| BWXT | BWX Technologies | Uranium/nuclear | US | Spun off from B&W Jun 2015; reactor components |
| URA | Global X Uranium ETF | Uranium/nuclear (ETF) | US | Inception Nov 2010 |

Known gaps accepted as limitations: no surviving coal ETF (KOL liquidated 2020); coal names relisted after the 2016 bankruptcy wave give the segment a structural break; several uranium names are development-stage with option-like equity behavior.

## Processed files

| File | Produced by | Contents |
|---|---|---|
| data/processed/prices_monthly.csv | src.data_cleaning | Month-end monthly prices, all symbols |
| data/processed/returns_monthly.csv | src.data_cleaning | Monthly log returns + regime dummy columns |
| data/processed/segment_portfolios.csv | notebook 03 | Equal-weighted (and cap-weighted if supplied) segment returns |

Return definition everywhere: r_t = ln(P_t / P_{t-1}). Regime dummies (`regime_gfc`, `regime_oil_bust_2014_16`, `regime_covid`, `regime_energy_surge_2021_22`) equal 1 inside the windows defined in `src/config.py`.

## Optional manual series

Coal and uranium commodity controls require separately documented historical price series. To enable the expanded models for those segments, create the following files by hand and re-run notebook 04.

**`data/raw/coal_spot_manual.csv`** with columns `date,price_usd_short_ton`. Source: EIA coal spot prices (Central Appalachia or Powder River Basin, state which), https://www.eia.gov/coal/markets/. Record the retrieval date in a comment row or in your commit message.

**`data/raw/uranium_spot_manual.csv`** with columns `date,price_usd_lb`. Source: Cameco investor relations publishes the UxC month-end spot indicator, https://www.cameco.com/invest/markets/uranium-price. Monthly frequency only; models using it are estimated monthly and labelled accordingly.

Do not interpolate either series to a higher frequency. All commodity controls are aligned to calendar month-end before monthly returns are calculated.

## Return and change definitions by variable type

| Variable | Enters models as | Column | Why |
|---|---|---|---|
| Equity, ETF, futures, FX prices | Monthly log return | ticker symbol | Prices; elasticity reading |
| 10-year yield (^TNX) | Monthly first difference, percentage points | d_rate_10y | A yield is a rate, not a price; ^TNX quotes yield x 10 and is scaled before differencing |
| VIX | Monthly log change | ^VIX | Approximate percent change in implied volatility |

## Futures versus spot

CL=F and BZ=F are continuous front-month FUTURES chains. Their returns embed roll effects when the front contract changes, which can diverge from spot dynamics in steep contango or backwardation (April 2020 is the extreme case). DCOILWTICO and DCOILBRENTEU are SPOT series collected as cross-checks. The two kinds are never conflated, and the report documents the distinction where the benchmark is introduced.

## Uranium proxy vehicle

U-UN.TO, the Sprott Physical Uranium Trust, is collected as a clearly labelled traded-vehicle PROXY for uranium exposure: an exchange-listed claim on physical uranium, in its current form since July 2021, trading at premiums and discounts to net asset value. It is never presented as a commodity price series, and results using it are labelled as proxy analyses with the short history stated. Sector ETFs (URA) are equity funds and are never used as commodity series either.

## Environment variables

`FRED_API_KEY` (optional) is read from the environment or a local `.env` file (see `.env.example`). pandas-datareader's FRED reader works without a key; when the key is set and `fredapi` is installed, `fredapi` is used. `.env` is gitignored and must never be committed.
