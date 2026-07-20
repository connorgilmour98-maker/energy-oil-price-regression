"""
Data cleaning and return construction.

Reads raw CSVs from data/raw/, validates them (duplicate dates, non-positive
prices), resamples each series independently to Friday-labelled weeks, builds
the analysis panel, and writes processed files to data/processed/.

Monthly alignment rule (also stated in config.py and the report): month-end
resampling takes the LAST observation inside each Monday-to-Friday window.
Friday market holidays fall back to the Thursday close automatically. A week
with no observation for a series is missing for that series, never filled
forward, so US and Canadian holiday calendars and partial trading weeks
require no special-casing: each series aligns on its own calendar and each
regression drops incomplete weeks listwise.

Return definitions:
  * Prices: continuously compounded log returns, r_t = ln(P_t / P_{t-1}).
  * The 10-year yield (^TNX) is a YIELD, not a price. It enters as the
    monthly first difference in percentage points (column d_rate_10y).
  * VIX enters as a log change, an approximate percentage change in implied
    volatility.
  * USD/CAD enters as a log return (positive = CAD depreciation).

Run from the repository root:

    python -m src.data_cleaning
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


def validate_prices(df: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """
    Integrity checks on a single-symbol frame. Removes duplicate dates
    (keeping the last observation) and non-positive prices, warning loudly
    rather than failing silently. Yields (^TNX) may legitimately be small
    but must still be positive over this sample.
    """
    if df.index.has_duplicates:
        n = int(df.index.duplicated().sum())
        print(f"[clean] {symbol}: dropping {n} duplicate dates")
        df = df[~df.index.duplicated(keep="last")]

    col = df.columns[0]
    bad = df[col] <= 0
    if bad.any():
        print(f"[clean] {symbol}: dropping {int(bad.sum())} non-positive values")
        df = df[~bad]

    return df.sort_index()


def load_raw_prices() -> pd.DataFrame:
    """Load every raw Yahoo CSV in data/raw/ into one daily panel."""
    frames = []
    for path in sorted(config.DATA_RAW.glob("*.csv")):
        if path.name.startswith("fred_") or path.name.endswith("_manual.csv"):
            continue  # FRED and manual series handled separately
        df = pd.read_csv(path, index_col=0, parse_dates=True)
        df = df.apply(pd.to_numeric, errors="coerce").dropna(how="all")
        if df.empty:
            print(f"[clean] {path.name}: empty after parsing, skipped")
            continue
        symbol = df.columns[0]
        frames.append(validate_prices(df, symbol))
    if not frames:
        raise FileNotFoundError(
            "No raw price files found in data/raw/. Run "
            "`python -m src.data_collection` first."
        )
    panel = pd.concat(frames, axis=1)
    panel = panel.loc[~panel.index.duplicated(keep="last")].sort_index()
    panel.index.name = "date"
    return panel


def to_monthly(prices: pd.DataFrame) -> pd.DataFrame:
    """Resample daily prices to the configured monthly frequency (last obs)."""
    return prices.resample(config.RETURN_FREQUENCY).last()


def log_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """
    Continuously compounded returns. Missing prices yield missing returns
    (never zeros), so gaps cannot fabricate observations. A return spanning
    a missing week is also missing, because the shifted price is NaN.
    """
    return np.log(prices / prices.shift(1))


def add_regime_dummies(returns: pd.DataFrame) -> pd.DataFrame:
    """Append 0/1 regime dummy columns defined in config.REGIMES."""
    out = returns.copy()
    for name, (start, end) in config.REGIMES.items():
        out[f"regime_{name}"] = (
            (out.index >= pd.Timestamp(start)) & (out.index <= pd.Timestamp(end))
        ).astype(int)
    return out


def build_processed_dataset(save: bool = True) -> pd.DataFrame:
    """Full cleaning pipeline. Returns the monthly analysis panel."""
    daily = load_raw_prices()
    monthly_prices = to_monthly(daily)

    price_cols = [c for c in monthly_prices.columns if c not in config.DIFF_SERIES]
    returns = log_returns(monthly_prices[price_cols])

    # Yield series enter as level differences, not log returns
    for symbol, spec in config.DIFF_SERIES.items():
        if symbol in monthly_prices.columns:
            level = monthly_prices[symbol] * spec["scale"]  # percentage points
            returns[spec["out_col"]] = level.diff()

    returns = add_regime_dummies(returns)

    if save:
        config.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
        monthly_prices.to_csv(config.DATA_PROCESSED / "prices_monthly.csv")
        returns.to_csv(config.DATA_PROCESSED / "returns_monthly.csv")
        print(f"Saved processed files to {config.DATA_PROCESSED}")
    return returns


if __name__ == "__main__":
    panel = build_processed_dataset()
    coverage = panel.drop(
        columns=[c for c in panel.columns if c.startswith("regime_")]
    ).notna().mean()
    print("Monthly coverage by series (share of months with an observation):")
    print(coverage.sort_values().to_string(float_format=lambda x: f"{x:.2f}"))




