"""
Report asset generation: all publication figures plus the interpretation
summary, from processed data and model results.

Run after src.run_analysis:

    python -m src.generate_report_assets
"""

from __future__ import annotations

import sys

import pandas as pd

from . import config, interpretation
from . import visualizations as viz

SRC_NOTE = ("Source: Yahoo Finance adjusted closes and FRED, retrieved per "
            "data/raw/retrieval_log.json; author's estimates")


def run() -> None:
    px_path = config.DATA_PROCESSED / "prices_monthly.csv"
    ret_path = config.DATA_PROCESSED / "returns_monthly.csv"
    port_path = config.DATA_PROCESSED / "segment_portfolios.csv"
    res_path = config.RESULTS_DIR / "segment_regressions.csv"
    for p in [px_path, ret_path, port_path, res_path]:
        if not p.exists():
            print(f"[fatal] {p} not found. Run the pipeline steps in order "
                  "(see README).", file=sys.stderr)
            raise SystemExit(1)

    prices = pd.read_csv(px_path, index_col=0, parse_dates=True)
    returns = pd.read_csv(ret_path, index_col=0, parse_dates=True)
    ports = pd.read_csv(port_path, index_col=0, parse_dates=True)
    suite = pd.read_csv(res_path)
    ew_cols = [c for c in ports.columns if c.endswith("_ew")]

    # Descriptive statistics table for the report
    import numpy as np
    desc = pd.DataFrame({
        "mean_monthly": ports[ew_cols].mean(),
    "vol_monthly": ports[ew_cols].std(),
    "ann_return": ports[ew_cols].mean() * config.PERIODS_PER_YEAR,
    "ann_vol": ports[ew_cols].std() * np.sqrt(config.PERIODS_PER_YEAR),
        "skew": ports[ew_cols].skew(),
        "kurtosis": ports[ew_cols].kurtosis(),
        "min": ports[ew_cols].min(),
        "max": ports[ew_cols].max(),
        "n_obs": ports[ew_cols].count(),
    }).round(4)
    config.TABLES_DIR.mkdir(parents=True, exist_ok=True)
    desc.to_csv(config.TABLES_DIR / "descriptive_stats.csv")

    # Figures 1 and 2
    viz.oil_price_history(prices[config.OIL_BENCHMARK].dropna(), SRC_NOTE)
    cum = (1 + ports[ew_cols]).cumprod()
    labels = {c: c.replace("_ew", "").replace("_", " ").title() for c in ew_cols}
    viz.indexed_performance(cum, labels, SRC_NOTE)

    # Figures 3/4: scatter with fitted line per segment
    oil = returns[config.OIL_BENCHMARK]
    for col in ew_cols:
        viz.scatter_with_fit(ports[col], oil,
                             col.replace("_ew", "").replace("_", " ").title(),
                             SRC_NOTE, f"03_scatter_{col}.png")

    # Figure 5: ranked market-adjusted oil betas with CIs
    ma = suite[(suite["model"].str.endswith("m2_market")) &
               (suite["term"] == "oil_ret")].copy()
    ma["segment"] = ma["model"].str.replace("__m2_market", "", regex=False)
    ma = ma.set_index("segment")
    if not ma.empty:
        viz.beta_comparison(ma["coef"], ma["ci_low"], ma["ci_high"], SRC_NOTE)

    # Figure 6: rolling betas
    rolls = {}
    window = config.ROLLING_WINDOWS[0]

    for col in ew_cols:
        rp = config.RESULTS_DIR / f"rolling_beta_{col}_{window}.csv"

        if rp.exists():
            label = col.replace("_ew", "").replace("_", " ").title()
            rolls[label] = pd.read_csv(
                rp,
                index_col=0,
                parse_dates=True,
            )

    if rolls:
        viz.rolling_beta_chart(rolls, SRC_NOTE)

    # Figure 8: correlation heatmap
    heat_cols = ew_cols + [config.OIL_BENCHMARK, config.NATGAS_BENCHMARK,
                           config.MARKET_BENCHMARK_US]
    heat = pd.concat([ports[ew_cols],
                      returns[[c for c in heat_cols if c in returns.columns]]],
                     axis=1)
    viz.correlation_heatmap(heat.loc[:, ~heat.columns.duplicated()], SRC_NOTE)

    # Figure 9: residual diagnostics for headline M2 per segment
    from . import regression_models as rm
    mkt = returns[config.MARKET_BENCHMARK_US]
    for col in ew_cols:
        try:
            res, _ = rm.market_adjusted(ports[col], oil, mkt)
            viz.residual_diagnostics(res, col, SRC_NOTE, f"09_residuals_{col}.png")
        except ValueError as exc:
            print(f"[fig9] {col}: skipped ({exc})")

    # Figure 10: regime performance
    viz.regime_performance(ports[ew_cols], SRC_NOTE)

    # Interpretation summary + draft wording
    interpretation.run(save=True)

    print(f"\nFigures in {config.FIGURES_DIR}, tables in {config.TABLES_DIR}")


if __name__ == "__main__":
    run()


