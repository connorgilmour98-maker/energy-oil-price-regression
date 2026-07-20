"""
Data collection.

Downloads adjusted closing prices for the equity sample and market variables
from Yahoo Finance (yfinance) and FRED, saves raw CSVs to data/raw/, and
writes a retrieval log recording source, symbol, row count, and retrieval
timestamp for every series.

Run from the repository root:

    python -m src.data_collection            # uses cached files if present
    python -m src.data_collection --refresh  # force re-download

Behavior on failure. Individual symbols may fail (delisted, renamed,
rate-limited); each failure is logged with a specific message and the run
continues. If a CRITICAL series (the oil benchmark or the US market
benchmark) fails, the script exits non-zero: the analysis cannot proceed
without them and silent continuation would produce empty regressions.

FRED access. pandas-datareader's FRED reader needs no API key. If the
FRED_API_KEY environment variable is set (see .env.example) and the optional
fredapi package is installed, fredapi is used instead. Manual fallback: every
FRED series can be downloaded as CSV from https://fred.stlouisfed.org by
series ID and saved to data/raw/fred_<name>.csv with columns date,<SERIES_ID>.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys

import pandas as pd

from . import config


def _log(entries: list, symbol: str, source: str, status: str, note: str = "") -> None:
    entries.append(
        {
            "symbol": symbol,
            "source": source,
            "status": status,
            "note": note,
            "retrieved_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        }
    )


def _safe_name(symbol: str) -> str:
    return symbol.replace("^", "_idx_").replace("=", "_").replace(".", "_")


def fetch_yahoo(symbol: str) -> pd.DataFrame:
    """Daily adjusted closes for one Yahoo Finance symbol."""
    import yfinance as yf  # imported here so the module loads without it

    df = yf.download(
        symbol,
        start=config.START_DATE,
        end=config.END_DATE,
        auto_adjust=True,   # splits and dividends folded into Close ONCE here;
        progress=False,     # no further adjustment happens downstream
        threads=False,
    )
    if df is None or df.empty:
        raise ValueError(
            f"No data returned for {symbol}. Check the ticker spelling, whether "
            "the security is delisted, and whether Yahoo Finance is reachable."
        )
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    out = df[["Close"]].rename(columns={"Close": symbol})
    if getattr(out.index, "tz", None) is not None:
        out.index = out.index.tz_localize(None)   # naive timestamps everywhere
    out.index.name = "date"
    if out[symbol].notna().sum() < 10:
        raise ValueError(f"{symbol}: fewer than 10 usable observations returned")
    return out


def fetch_fred(series_id: str) -> pd.DataFrame:
    """One FRED series, via fredapi when a key is configured, else datareader."""
    key = config.fred_api_key()
    if key:
        try:
            from fredapi import Fred
            s = Fred(api_key=key).get_series(
                series_id, observation_start=config.START_DATE,
                observation_end=config.END_DATE)
            df = s.to_frame(series_id)
        except ImportError:
            df = _fred_datareader(series_id)
    else:
        df = _fred_datareader(series_id)
    if df is None or df.empty:
        raise ValueError(
            f"FRED series {series_id} returned no data. Verify the series ID at "
            f"https://fred.stlouisfed.org/series/{series_id} (series are "
            "occasionally renamed) or download the CSV manually per the module "
            "docstring."
        )
    df.index.name = "date"
    return df


def _fred_datareader(series_id: str) -> pd.DataFrame:
    from pandas_datareader import data as pdr
    return pdr.DataReader(series_id, "fred", config.START_DATE, config.END_DATE)


def collect_all(save: bool = True, refresh: bool = False) -> dict:
    """
    Download every series. Cached raw CSVs are reused unless refresh=True.
    Exits non-zero when a critical series is unavailable.
    """
    config.DATA_RAW.mkdir(parents=True, exist_ok=True)
    log_entries: list = []
    frames: dict = {}

    market_symbols = [
        config.OIL_BENCHMARK, config.OIL_ALTERNATIVE,
        config.MARKET_BENCHMARK_US, config.MARKET_BENCHMARK_CA,
        config.NATGAS_BENCHMARK, config.VOLATILITY_INDEX,
        config.TREASURY_10Y, config.USDCAD,
        config.URANIUM_PHYSICAL_PROXY,   # proxy vehicle, non-critical
    ]

    for symbol in market_symbols + config.all_tickers():
        path = config.DATA_RAW / f"{_safe_name(symbol)}.csv"
        if path.exists() and not refresh:
            df = pd.read_csv(path, index_col=0, parse_dates=True)
            frames[symbol] = df
            _log(log_entries, symbol, "cache", "ok", f"{len(df)} rows from {path.name}")
            continue
        try:
            df = fetch_yahoo(symbol)
            frames[symbol] = df
            if save:
                df.to_csv(path)
            _log(log_entries, symbol, "yahoo_finance", "ok",
                 f"{len(df)} rows, {df.index.min().date()} to {df.index.max().date()}")
        except Exception as exc:  # noqa: BLE001 - log and continue
            _log(log_entries, symbol, "yahoo_finance", "failed", str(exc))
            print(f"[warn] {symbol}: {exc}", file=sys.stderr)

    for name, series_id in config.FRED_SERIES.items():
        path = config.DATA_RAW / f"fred_{name}.csv"
        if path.exists() and not refresh:
            frames[f"fred_{name}"] = pd.read_csv(path, index_col=0, parse_dates=True)
            _log(log_entries, series_id, "cache", "ok", f"reused {path.name}")
            continue
        try:
            df = fetch_fred(series_id)
            frames[f"fred_{name}"] = df
            if save:
                df.to_csv(path)
            _log(log_entries, series_id, "fred", "ok", f"{len(df)} rows")
        except Exception as exc:  # noqa: BLE001
            _log(log_entries, series_id, "fred", "failed", str(exc))
            print(f"[warn] FRED {series_id}: {exc}", file=sys.stderr)

    if save:
        with open(config.DATA_RAW / "retrieval_log.json", "w") as fh:
            json.dump(log_entries, fh, indent=2)

    ok = sum(1 for e in log_entries if e["status"] == "ok")
    print(f"Collected {ok}/{len(log_entries)} series. Log: data/raw/retrieval_log.json")

    failed = {e["symbol"] for e in log_entries if e["status"] == "failed"}
    critical_down = failed.intersection(config.CRITICAL_SERIES)
    if critical_down:
        print(
            f"[fatal] Critical series failed: {sorted(critical_down)}. "
            "The analysis cannot run without the oil benchmark and the US "
            "market benchmark. Check your internet connection, then re-run "
            "python -m src.data_collection. If the container or network blocks "
            "finance.yahoo.com, run this step on an unrestricted machine.",
            file=sys.stderr,
        )
        raise SystemExit(1)
    return frames


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true",
                        help="re-download even when cached raw files exist")
    args = parser.parse_args()
    collect_all(refresh=args.refresh)


