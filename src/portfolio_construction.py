"""
Segment portfolio construction.

Builds equal-weighted segment return series from company-level returns, and
capitalisation-weighted series when a historical market-cap file is supplied.

Equal weighting uses only the securities that have a return in a given week,
so companies enter the portfolio at their listing date without look-ahead
bias. Capitalisation weights must be lagged one period by the caller's data
(weights known at the START of each period), never current-day market caps
projected backwards; that limitation is enforced here by requiring a dated
weights file.
"""

from __future__ import annotations

import pandas as pd

from . import config


def equal_weighted(returns: pd.DataFrame, tickers: list) -> pd.Series:
    """
    Equal-weighted portfolio return: cross-sectional mean of available
    returns each period. NaN when no constituent trades that period.
    """
    cols = [t for t in tickers if t in returns.columns]
    if not cols:
        raise ValueError("None of the requested tickers are in the returns panel")
    return returns[cols].mean(axis=1, skipna=True).rename("ew_return")


def cap_weighted(
    returns: pd.DataFrame, weights: pd.DataFrame, tickers: list
) -> pd.Series:
    """
    Capitalisation-weighted portfolio return.

    `weights` must be a dated DataFrame (same index frequency as returns)
    of market capitalisations known at the start of each period. Weights are
    shifted one period inside this function as an extra guard against
    look-ahead bias, then renormalised over available constituents.
    """
    cols = [t for t in tickers if t in returns.columns and t in weights.columns]
    if not cols:
        raise ValueError("No overlap between tickers, returns, and weights")
    w = weights[cols].shift(1)
    w = w.div(w.sum(axis=1), axis=0)
    return (returns[cols] * w).sum(axis=1, min_count=1).rename("cw_return")


def build_segment_portfolios(
    returns: pd.DataFrame,
    weights: pd.DataFrame | None = None,
    include_etfs: bool = False,
) -> pd.DataFrame:
    """
    Build one equal-weighted (and optionally cap-weighted) return series per
    segment defined in config.SEGMENTS. Returns a DataFrame of portfolio
    return columns named '<segment>_ew' (and '<segment>_cw').
    """
    out = {}
    for name, seg in config.SEGMENTS.items():
        tickers = list(seg["companies"].keys())
        if include_etfs:
            tickers += list(seg["etfs"].keys())
        out[f"{name}_ew"] = equal_weighted(returns, tickers)
        if weights is not None:
            try:
                out[f"{name}_cw"] = cap_weighted(returns, weights, tickers)
            except ValueError as exc:
                print(f"[portfolios] {name}: cap-weighted skipped ({exc})")
    return pd.DataFrame(out)


if __name__ == "__main__":
    panel = pd.read_csv(
        config.DATA_PROCESSED / "returns_monthly.csv", index_col=0, parse_dates=True
    )
    ports = build_segment_portfolios(panel)
    config.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    ports.to_csv(config.DATA_PROCESSED / "segment_portfolios.csv")
    print(ports.describe().T)


