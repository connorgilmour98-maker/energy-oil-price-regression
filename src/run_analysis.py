"""
Complete scripted analysis: models M1 through M8, diagnostics, and the
robustness blocks, without requiring notebook execution. The notebooks
demonstrate and explain; this module is the reproducible production path.

Run from the repository root, after collection, cleaning, and validation:

    python -m src.run_analysis

Everything is exported to outputs/model_results/ and outputs/tables/.
The script stops with a clear message when required inputs are missing.
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from . import config
from . import regression_models as rm
from .diagnostics import full_diagnostic_report, vif_table
from .portfolio_construction import build_segment_portfolios, equal_weighted


def _load_inputs():
    ret_path = config.DATA_PROCESSED / "returns_monthly.csv"
    if not ret_path.exists():
        print("[fatal] data/processed/returns_monthly.csv not found. Run the "
              "collection and cleaning steps first (see README).", file=sys.stderr)
        raise SystemExit(1)
    returns = pd.read_csv(ret_path, index_col=0, parse_dates=True)
    for crit in config.CRITICAL_SERIES:
        if crit not in returns.columns or returns[crit].dropna().empty:
            print(f"[fatal] critical series {crit} missing from the processed "
                  "panel. Re-run collection and cleaning.", file=sys.stderr)
            raise SystemExit(1)
    return returns


def _commodity_series(segment: str, returns: pd.DataFrame) -> pd.Series | None:
    """
    The own-commodity return for a segment, or None with an explanation.
    Manual CSVs are used at native frequency only when present; nothing is
    interpolated.
    """
    control = config.SEGMENTS[segment]["commodity_control"]
    if control == "oil_is_own_commodity":
        return None  # oil is already the regressor of interest
    if control == config.NATGAS_BENCHMARK:
        return returns[config.NATGAS_BENCHMARK].rename("gas_ret")
    if control == "manual_csv":
        path = (config.COAL_SPOT_CSV if segment == "coal"
                else config.URANIUM_SPOT_CSV)
        if path.exists():
            raw = pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0]
            monthly = raw.resample(config.RETURN_FREQUENCY).last()
            r = np.log(monthly / monthly.shift(1))
            return r.rename(f"{segment}_spot_ret")
        print(f"[note] {segment}: manual commodity CSV not found at {path.name}; "
              "M3/M4 for this segment omit the own-commodity control and the "
              "report flags the omission.")
        return None
    return None


def run(save: bool = True) -> dict:
    returns = _load_inputs()
    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    config.TABLES_DIR.mkdir(parents=True, exist_ok=True)

    oil = returns[config.OIL_BENCHMARK]
    mkt = returns[config.MARKET_BENCHMARK_US]
    regimes = returns[[c for c in returns.columns if c.startswith("regime_")]]

    ports = build_segment_portfolios(returns)
    if save:
        config.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
        ports.to_csv(config.DATA_PROCESSED / "segment_portfolios.csv")

    all_tidy: list[pd.DataFrame] = []
    ew_cols = [c for c in ports.columns if c.endswith("_ew")]

    # ---- M1, M2, M3, M4, M5, M6, M8 per segment portfolio -----------------
    for col in ew_cols:
        seg = col.replace("_ew", "")
        y = ports[col]
        commodity = _commodity_series(seg, returns)

        _, t = rm.baseline(y, oil, label=f"{col}__m1_baseline")
        all_tidy.append(t)
        _, t = rm.market_adjusted(y, oil, mkt, label=f"{col}__m2_market")
        all_tidy.append(t)

        if commodity is not None:
            try:
                _, t = rm.commodity_adjusted(y, oil, commodity, mkt,
                                             label=f"{col}__m3_commodity")
                all_tidy.append(t)
            except ValueError as exc:
                print(f"[m3] {col}: skipped ({exc})")

        extra = {"d_rate": returns["d_rate_10y"],
                 "d_vix": returns[config.VOLATILITY_INDEX]}
        if commodity is not None:
            extra = {"commodity_ret": commodity, **extra}
        if any(meta["country"] == "CA"
               for meta in config.SEGMENTS[seg]["companies"].values()):
            extra["fx_ret"] = returns[config.USDCAD].rename("fx_ret")
        try:
            res4, t = rm.expanded(y, oil, mkt, extra, label=f"{col}__m4_extended")
            all_tidy.append(t)
            X4 = pd.concat([oil.rename("oil_ret"), mkt.rename("mkt_ret")] +
                           [s.rename(k) for k, s in extra.items()], axis=1)
            vif = vif_table(X4)
            vif.insert(0, "model", f"{col}__m4_extended")
            if save:
                vif.to_csv(config.RESULTS_DIR / f"vif_{col}.csv", index=False)
        except (ValueError, KeyError) as exc:
            print(f"[m4] {col}: skipped ({exc})")

        _, t = rm.asymmetric(y, oil, mkt, label=f"{col}__m5_asymmetric")
        all_tidy.append(t)
        _, t = rm.lagged(y, oil, n_lags=2, market_ret=mkt, label=f"{col}__m6_lagged")
        all_tidy.append(t)
        try:
            _, t = rm.regime_interaction(y, oil, mkt, regimes,
                                         label=f"{col}__m8_regime")
            all_tidy.append(t)
        except ValueError as exc:
            print(f"[m8] {col}: skipped ({exc})")

        # M7 rolling
        for window in config.ROLLING_WINDOWS:
            roll = rm.rolling_beta(y, oil, window=window)
            if save:
                roll.to_csv(config.RESULTS_DIR / f"rolling_beta_{col}_{window}.csv")

        # Diagnostics on the headline M2
        res2, _ = rm.market_adjusted(y, oil, mkt)
        X2 = pd.concat([oil.rename("oil_ret"), mkt.rename("mkt_ret")], axis=1)
        diag = full_diagnostic_report(res2, X2, f"{col}__m2_market")
        if save:
            for name, frame in diag.items():
                out = config.RESULTS_DIR / f"diag_{name}.csv"
                header = not out.exists()
                frame.to_csv(out, mode="a", header=header, index=False)

    # ---- Company-level M1 and M2 ------------------------------------------
    company_rows = []
    for tick in config.all_tickers():
        if tick not in returns.columns:
            continue
        try:
            _, b = rm.baseline(returns[tick], oil, label=f"{tick}__m1_baseline")
            _, m = rm.market_adjusted(returns[tick], oil, mkt,
                                      label=f"{tick}__m2_market")
            company_rows += [b, m]
        except ValueError as exc:
            print(f"[company] {tick}: skipped ({exc})")
    if company_rows and save:
        pd.concat(company_rows, ignore_index=True).to_csv(
            config.RESULTS_DIR / "company_regressions.csv", index=False)

    # ---- Robustness blocks -------------------------------------------------
    robust: list[pd.DataFrame] = []
    brent = returns.get(config.OIL_ALTERNATIVE)
    tsx = returns.get(config.MARKET_BENCHMARK_CA)

    def keep_oil(t):
        return t[t["term"] == "oil_ret"]

    for col in ew_cols:
        y = ports[col]
        # R1 WTI vs Brent
        if brent is not None:
            for oser, tag in [(oil, "r1_wti"), (brent, "r1_brent")]:
                _, t = rm.market_adjusted(y, oser, mkt, label=f"{col}__{tag}",
                                          meta={"oil_benchmark": str(oser.name)})
                robust.append(keep_oil(t))
        # R3 winsorized
        w = lambda s: s.clip(s.quantile(0.01), s.quantile(0.99))
        _, t = rm.market_adjusted(w(y), w(oil), w(mkt), label=f"{col}__r3_winsor")
        robust.append(keep_oil(t))
        # R4 excluding extreme oil weeks
        mask = oil.abs() <= 0.10
        _, t = rm.market_adjusted(y[mask], oil[mask], mkt[mask],
                                  label=f"{col}__r4_no_extremes")
        robust.append(keep_oil(t))
        # R5 subperiods
        split = pd.Timestamp("2015-01-01")
        for tag, m in [("r5_pre2015", ports.index < split),
                       ("r5_post2015", ports.index >= split)]:
            try:
                _, t = rm.market_adjusted(y[m], oil[m], mkt[m],
                                          label=f"{col}__{tag}")
                robust.append(keep_oil(t))
            except ValueError as exc:
                print(f"[r5] {col} {tag}: skipped ({exc})")
        # R8 Newey-West lag sensitivity
        for lags in config.NEWEY_WEST_SENSITIVITY:
            _, t = rm.market_adjusted(y, oil, mkt, hac_lags=lags,
                                      label=f"{col}__r8_nw{lags}")
            robust.append(keep_oil(t))

    # R6 country splits
    if tsx is not None:
        for seg, d in config.SEGMENTS.items():
            for country, bench, tag in [("CA", tsx, "r6_ca_tsx"),
                                        ("US", mkt, "r6_us_spx")]:
                ticks = [t for t, meta in d["companies"].items()
                         if meta["country"] == country and t in returns.columns]
                if not ticks:
                    continue
                try:
                    p = equal_weighted(returns, ticks).rename(f"{seg}_{country}")
                    _, t = rm.market_adjusted(p, oil, bench, label=f"{seg}__{tag}")
                    robust.append(keep_oil(t))
                except ValueError as exc:
                    print(f"[r6] {seg} {country}: skipped ({exc})")

    # R7 ETF vs equal-weighted portfolio
    for seg, d in config.SEGMENTS.items():
        for etf in d["etfs"]:
            if etf in returns.columns:
                try:
                    _, t = rm.market_adjusted(returns[etf], oil, mkt,
                                              label=f"{etf}__r7_etf")
                    robust.append(keep_oil(t))
                except ValueError as exc:
                    print(f"[r7] {etf}: skipped ({exc})")

    stacked = pd.concat(all_tidy, ignore_index=True)
    robust_df = pd.concat(robust, ignore_index=True) if robust else pd.DataFrame()
    if save:
        stacked.to_csv(config.RESULTS_DIR / "segment_regressions.csv", index=False)
        robust_df.to_csv(config.RESULTS_DIR / "robustness_all.csv", index=False)

    n_models = stacked["model"].nunique() + (robust_df["model"].nunique()
                                             if not robust_df.empty else 0)
    print(f"\nAnalysis complete: {n_models} models estimated, "
          f"{len(ew_cols)} segment portfolios, outputs in {config.RESULTS_DIR}")
    return {"segment": stacked, "robustness": robust_df, "portfolios": ports}


if __name__ == "__main__":
    run()


