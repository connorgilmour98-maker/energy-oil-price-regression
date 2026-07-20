"""
Central configuration for the energy-oil-price-regression project.

All tickers, date ranges, data sources, and file paths are defined here.
No other module hard-codes these values.

Sample-period policy. END_DATE is fixed at 2024-12-31 so the published report
describes a frozen, citable sample: every reader who runs the pipeline gets
the same observation window and the same estimates. To refresh the study,
change END_DATE here and re-run the pipeline; nothing else needs editing.
The repository is therefore a fixed historical study by default and an
updateable one by a single-line change, with the fixed default preferred
because published coefficients should not drift under readers' feet.
"""

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths (relative to repository root; never hard-code local machine paths)
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT_DIR / "data" / "raw"
DATA_PROCESSED = ROOT_DIR / "data" / "processed"
FIGURES_DIR = ROOT_DIR / "outputs" / "figures"
TABLES_DIR = ROOT_DIR / "outputs" / "tables"
RESULTS_DIR = ROOT_DIR / "outputs" / "model_results"
REPORT_DIR = ROOT_DIR / "report"

# ---------------------------------------------------------------------------
# Sample period and frequency
# ---------------------------------------------------------------------------
START_DATE = "2005-01-01"
END_DATE = "2024-12-31"          # frozen sample; see module docstring
RETURN_FREQUENCY = "ME"
PERIODS_PER_YEAR = 12
FREQUENCY_LABEL = "monthly"

# Monthly alignment rule: each series is resampled independently to month-end
# using the LAST observation inside the Monday-to-Friday window. When Friday
# is a market holiday the Thursday close is used automatically. When a series
# has no observation in a month the monthly value is missing (never filled
# forward). US and Canadian holiday calendars therefore need no special
# handling: each series aligns on its own trading calendar and regressions
# drop weeks listwise per model. This rule is verified by automated tests.

RANDOM_SEED = 42

# ---------------------------------------------------------------------------
# Market variables (Yahoo Finance symbols unless noted)
# ---------------------------------------------------------------------------
# CL=F and BZ=F are CONTINUOUS FRONT-MONTH FUTURES chains, not spot prices.
# Futures returns embed roll effects near contract expiry; the FRED SPOT
# series below are collected as cross-checks and the WTI-vs-Brent and
# futures-vs-spot comparisons are part of the robustness design. Do not
# label either series as the other.
OIL_BENCHMARK = "CL=F"            # WTI front-month futures (primary)
OIL_ALTERNATIVE = "BZ=F"          # Brent front-month futures (robustness)
MARKET_BENCHMARK_US = "^GSPC"     # S&P 500
MARKET_BENCHMARK_CA = "^GSPTSE"   # S&P/TSX Composite
NATGAS_BENCHMARK = "NG=F"         # Henry Hub front-month futures
VOLATILITY_INDEX = "^VIX"
TREASURY_10Y = "^TNX"             # CBOE 10y yield index: level = yield x 10
USDCAD = "CAD=X"                  # CAD per USD

# ^TNX is a YIELD, not a price. It is first-differenced (in percentage
# points, after dividing by 10), never log-returned. data_cleaning.py
# produces the column named below.
DIFF_SERIES = {TREASURY_10Y: {"scale": 0.1, "out_col": "d_rate_10y"}}

# Series whose failure must abort the pipeline rather than continue silently
CRITICAL_SERIES = [OIL_BENCHMARK, MARKET_BENCHMARK_US]

# FRED series (spot / cross-check source, via pandas-datareader; an API key
# is NOT required for pandas-datareader's FRED reader. If FRED_API_KEY is
# set in the environment and the optional fredapi package is installed,
# fredapi is used instead.)
FRED_SERIES = {
    "wti_spot": "DCOILWTICO",        # WTI spot, Cushing, USD/bbl
    "brent_spot": "DCOILBRENTEU",    # Brent spot, USD/bbl
    "henry_hub_spot": "DHHNGSP",     # Henry Hub spot, USD/MMBtu
    "treasury_10y": "DGS10",         # 10y constant maturity, percent
    "usdcad": "DEXCAUS",             # CAD per USD, noon rate
}
FRED_API_KEY_ENV = "FRED_API_KEY"    # read from environment, never committed

# Coal and uranium commodity prices require separately documented historical sources.
# They enter as manual CSVs (see data/data_dictionary.md) at their native
# frequency. The Sprott Physical Uranium Trust is collected as a clearly
# labelled TRADED-VEHICLE PROXY for uranium exposure; it is an equity claim
# on physical uranium (listed in current form July 2021, trades at premiums
# and discounts to NAV) and is never presented as a commodity price series.
COAL_SPOT_CSV = DATA_RAW / "coal_spot_manual.csv"
URANIUM_SPOT_CSV = DATA_RAW / "uranium_spot_manual.csv"
URANIUM_PHYSICAL_PROXY = "U-UN.TO"   # Sprott Physical Uranium Trust (proxy only)

# ---------------------------------------------------------------------------
# Equity sample. Subsegment labels drive the classification table in the
# report. Listing caveats are documented in data/data_dictionary.md.
# ---------------------------------------------------------------------------
SEGMENTS = {
    "oil": {
        "companies": {
            "XOM": {"name": "Exxon Mobil", "country": "US", "subsegment": "integrated"},
            "CVX": {"name": "Chevron", "country": "US", "subsegment": "integrated"},
            "COP": {"name": "ConocoPhillips", "country": "US", "subsegment": "upstream"},
            "CNQ.TO": {"name": "Canadian Natural Resources", "country": "CA", "subsegment": "upstream"},
            "SU.TO": {"name": "Suncor Energy", "country": "CA", "subsegment": "integrated"},
            "IMO.TO": {"name": "Imperial Oil", "country": "CA", "subsegment": "integrated"},
        },
        "etfs": {
            "XLE": {"name": "Energy Select Sector SPDR", "country": "US", "subsegment": "sector_etf"},
            "XEG.TO": {"name": "iShares S&P/TSX Capped Energy", "country": "CA", "subsegment": "sector_etf"},
        },
        "commodity_control": "oil_is_own_commodity",
    },
    "natural_gas": {
        "companies": {
            "EQT": {"name": "EQT Corporation", "country": "US", "subsegment": "gas_focused"},
            "RRC": {"name": "Range Resources", "country": "US", "subsegment": "gas_focused"},
            "AR": {"name": "Antero Resources (listed 2013)", "country": "US", "subsegment": "gas_focused"},
            "TOU.TO": {"name": "Tourmaline Oil (listed 2010)", "country": "CA", "subsegment": "gas_focused"},
            "ARX.TO": {"name": "ARC Resources", "country": "CA", "subsegment": "mixed_oil_gas"},
        },
        "etfs": {
            "FCG": {"name": "First Trust Natural Gas ETF", "country": "US", "subsegment": "sector_etf"},
        },
        "commodity_control": NATGAS_BENCHMARK,
    },
    "coal": {
        "companies": {
        	"ARLP": {"name": "Alliance Resource Partners", "country": "US", "subsegment": "thermal"},
        	"BTU": {"name": "Peabody Energy (relisted 2017)", "country": "US", "subsegment": "thermal_and_met"},
        	"HCC": {"name": "Warrior Met Coal (listed 2017)", "country": "US", "subsegment": "metallurgical"},
        	"CNR": {"name": "Core Natural Resources (formerly CONSOL Energy / CEIX)", "country": "US", "subsegment": "thermal"},
    	},
    	"etfs": {}, # KOL liquidated 2020; documented as a limitation
    		"commodity_control": "manual_csv",
    },
    "uranium_nuclear": {
        "companies": {
            "CCJ": {"name": "Cameco", "country": "CA", "subsegment": "miner"},
            "DNN": {"name": "Denison Mines", "country": "CA", "subsegment": "developer"},
            "NXE": {"name": "NexGen Energy (listed 2016)", "country": "CA", "subsegment": "developer"},
            "UEC": {"name": "Uranium Energy Corp", "country": "US", "subsegment": "developer"},
            "LEU": {"name": "Centrus Energy (relisted 2014)", "country": "US", "subsegment": "fuel_cycle"},
            "BWXT": {"name": "BWX Technologies (spun off 2015)", "country": "US", "subsegment": "equipment"},
        },
        "etfs": {
            "URA": {"name": "Global X Uranium ETF (inception 2010)", "country": "US", "subsegment": "sector_etf"},
        },
        "commodity_control": "manual_csv",
    },
}

# Regulated nuclear utilities are deliberately excluded: their revenues are
# rate-based and their equity behavior is utility-like, so pooling them with
# miners would blur rather than sharpen the uranium segment. The exclusion
# is stated in the report rather than papered over with a forced portfolio.

# Crisis / regime windows used for dummies, interactions, and subperiods
REGIMES = {
    "gfc": ("2008-09-01", "2009-06-30"),
    "oil_bust_2014_16": ("2014-06-01", "2016-02-29"),
    "covid": ("2020-02-15", "2020-06-30"),
    "energy_surge_2021_22": ("2021-09-01", "2022-12-31"),
}

# Rolling regression windows (monthly observations)
ROLLING_WINDOWS = [36, 60]

# Newey-West lag length for monthly data. Rationale: with monthly returns,
# residual autocorrelation is short-lived; four lags covers roughly one
# month of dependence, close to the common floor(4*(T/100)^(2/9)) rule for
# T near 1,000. Sensitivity to this choice is itself tested.
NEWEY_WEST_LAGS = 2
NEWEY_WEST_SENSITIVITY = [1, 2, 3]
NEWEY_WEST_LAGS_MONTHLY = 2


def all_tickers() -> list:
    """Every equity ticker in the sample, companies and ETFs."""
    tickers = []
    for seg in SEGMENTS.values():
        tickers.extend(seg["companies"].keys())
        tickers.extend(seg["etfs"].keys())
    return tickers


def segment_of(ticker: str) -> str:
    """Segment name a ticker belongs to, or KeyError."""
    for name, seg in SEGMENTS.items():
        if ticker in seg["companies"] or ticker in seg["etfs"]:
            return name
    raise KeyError(f"Ticker {ticker} not found in any segment")


def company_table() -> list:
    """Rows for the sample-classification table."""
    rows = []
    for seg_name, seg in SEGMENTS.items():
        for kind, group in (("company", "companies"), ("etf", "etfs")):
            for tick, meta in seg[group].items():
                rows.append({
                    "ticker": tick, "name": meta["name"], "kind": kind,
                    "segment": seg_name, "subsegment": meta["subsegment"],
                    "country": meta["country"],
                    "currency": "CAD" if tick.endswith(".TO") else "USD",
                    "exchange": "TSX" if tick.endswith(".TO") else "NYSE/Nasdaq/ARCA",
                })
    return rows


def fred_api_key() -> str | None:
    """FRED key from the environment (optionally via a local .env file)."""
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT_DIR / ".env")
    except ImportError:
        pass
    return os.environ.get(FRED_API_KEY_ENV) or None


