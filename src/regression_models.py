"""
Regression models.

Specifications (numbering follows the report):

  M1 baseline:           R_t = a + b1*Oil_t + e
  M2 market-adjusted:    R_t = a + b1*Oil_t + b2*Mkt_t + e
  M3 commodity-adjusted: R_t = a + b1*Oil_t + b2*OwnCommodity_t + b3*Mkt_t + e
  M4 extended:           M3 + rate change + volatility change (+ FX for CA)
  M5 asymmetric:         positive / negative oil returns split, Wald equality
  M6 lagged:             contemporaneous oil plus k monthly lags
  M7 rolling:            b1 re-estimated over a moving window
  M8 regime interaction: M2 + regime dummies + oil x regime interactions

All estimates are OLS with Newey-West (HAC) standard errors by default.
Every tidy export carries full metadata: dependent variable, specification,
SE method, lag setting, sample start and end, N, and benchmark identifiers,
so a results CSV is self-describing without the code that produced it.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from . import config


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _fit(y: pd.Series, X: pd.DataFrame, hac_lags: int | None):
    """OLS with optional Newey-West covariance. Drops NaN rows listwise."""
    data = pd.concat([y, X], axis=1).dropna()
    if len(data) < X.shape[1] + 10:
        raise ValueError(
            f"Too few overlapping observations ({len(data)}) to estimate model"
        )
    yv = data.iloc[:, 0]
    Xv = sm.add_constant(data.iloc[:, 1:])
    model = sm.OLS(yv, Xv)
    if hac_lags is None:
        return model.fit()
    return model.fit(cov_type="HAC", cov_kwds={"maxlags": hac_lags})


def tidy(res, label: str, meta: dict | None = None) -> pd.DataFrame:
    """Long, export-ready coefficient table with self-describing metadata."""
    ci = res.conf_int()
    out = pd.DataFrame(
        {
            "model": label,
            "term": res.params.index,
            "coef": res.params.values,
            "std_err": res.bse.values,
            "t_stat": res.tvalues.values,
            "p_value": res.pvalues.values,
            "ci_low": ci.iloc[:, 0].values,
            "ci_high": ci.iloc[:, 1].values,
        }
    )
    out["r2"] = res.rsquared
    out["adj_r2"] = res.rsquared_adj
    out["n_obs"] = int(res.nobs)
    out["f_stat"] = getattr(res, "fvalue", np.nan)

    idx = res.model.data.row_labels
    out["sample_start"] = str(pd.Timestamp(min(idx)).date()) if idx is not None else ""
    out["sample_end"] = str(pd.Timestamp(max(idx)).date()) if idx is not None else ""
    out["se_method"] = "newey_west" if res.cov_type == "HAC" else "ols"
    out["nw_lags"] = (res.cov_kwds or {}).get("maxlags", 0) if res.cov_type == "HAC" else 0

    defaults = {
        "dep_var": "", "spec": label.split("__")[-1],
        "oil_benchmark": config.OIL_BENCHMARK,
        "market_benchmark": "", "commodity_control": "",
    }
    for k, v in {**defaults, **(meta or {})}.items():
        out[k] = v
    return out


# ---------------------------------------------------------------------------
# M1 - M4
# ---------------------------------------------------------------------------
def baseline(equity_ret, oil_ret, hac_lags: int | None = config.NEWEY_WEST_LAGS,
             label: str = "baseline", meta: dict | None = None):
    X = oil_ret.rename("oil_ret").to_frame()
    res = _fit(equity_ret, X, hac_lags)
    return res, tidy(res, label, {**{"dep_var": equity_ret.name}, **(meta or {})})


def market_adjusted(equity_ret, oil_ret, market_ret,
                    hac_lags: int | None = config.NEWEY_WEST_LAGS,
                    label: str = "market_adjusted", meta: dict | None = None):
    X = pd.concat([oil_ret.rename("oil_ret"), market_ret.rename("mkt_ret")], axis=1)
    res = _fit(equity_ret, X, hac_lags)
    m = {"dep_var": equity_ret.name, "market_benchmark": str(market_ret.name)}
    return res, tidy(res, label, {**m, **(meta or {})})


def commodity_adjusted(equity_ret, oil_ret, commodity_ret, market_ret,
                       hac_lags: int | None = config.NEWEY_WEST_LAGS,
                       label: str = "commodity_adjusted", meta: dict | None = None):
    """
    M3, the specification the central research question turns on: does oil
    sensitivity survive the segment's own commodity price and the market?
    """
    X = pd.concat(
        [oil_ret.rename("oil_ret"), commodity_ret.rename("commodity_ret"),
         market_ret.rename("mkt_ret")], axis=1)
    res = _fit(equity_ret, X, hac_lags)
    m = {"dep_var": equity_ret.name, "market_benchmark": str(market_ret.name),
         "commodity_control": str(commodity_ret.name)}
    return res, tidy(res, label, {**m, **(meta or {})})


def expanded(equity_ret, oil_ret, market_ret, extra: dict,
             hac_lags: int | None = config.NEWEY_WEST_LAGS,
             label: str = "expanded", meta: dict | None = None):
    """
    M4. `extra` maps column names to series (commodity_ret, d_rate, d_vix,
    fx_ret, ...). Each control needs an economic rationale documented in the
    report; this function does not decide that for you.
    """
    cols = [oil_ret.rename("oil_ret"), market_ret.rename("mkt_ret")]
    cols += [s.rename(k) for k, s in extra.items()]
    res = _fit(equity_ret, pd.concat(cols, axis=1), hac_lags)
    m = {"dep_var": equity_ret.name, "market_benchmark": str(market_ret.name),
         "commodity_control": str(extra.get("commodity_ret", pd.Series(name="")).name or "")}
    return res, tidy(res, label, {**m, **(meta or {})})


# ---------------------------------------------------------------------------
# M5 - M8
# ---------------------------------------------------------------------------
def asymmetric(equity_ret, oil_ret, market_ret=None,
               hac_lags: int | None = config.NEWEY_WEST_LAGS,
               label: str = "asymmetric", meta: dict | None = None):
    """Positive / negative oil split with a Wald test of equality."""
    X = pd.DataFrame(
        {"oil_pos": oil_ret.clip(lower=0), "oil_neg": oil_ret.clip(upper=0)},
        index=oil_ret.index)
    if market_ret is not None:
        X["mkt_ret"] = market_ret
    res = _fit(equity_ret, X, hac_lags)
    wald = res.wald_test("oil_pos = oil_neg", scalar=True)
    out = tidy(res, label, {**{"dep_var": equity_ret.name}, **(meta or {})})
    out["wald_stat"] = float(wald.statistic)
    out["wald_p"] = float(wald.pvalue)
    return res, out


def lagged(equity_ret, oil_ret, n_lags: int = 2, market_ret=None,
           hac_lags: int | None = config.NEWEY_WEST_LAGS,
           label: str = "lagged", meta: dict | None = None):
    cols = {"oil_ret_l0": oil_ret}
    for k in range(1, n_lags + 1):
        cols[f"oil_ret_l{k}"] = oil_ret.shift(k)
    X = pd.DataFrame(cols)
    if market_ret is not None:
        X["mkt_ret"] = market_ret
    res = _fit(equity_ret, X, hac_lags)
    return res, tidy(res, label, {**{"dep_var": equity_ret.name}, **(meta or {})})


def rolling_beta(equity_ret, oil_ret, window: int = 52) -> pd.DataFrame:
    """
    M7. Rolling baseline oil beta. Plain OLS within each window; the rolling
    chart is descriptive and formal inference stays with full-sample models.
    """
    data = pd.concat([equity_ret.rename("y"), oil_ret.rename("x")], axis=1).dropna()
    rows = []
    for end in range(window, len(data) + 1):
        chunk = data.iloc[end - window: end]
        X = sm.add_constant(chunk["x"])
        res = sm.OLS(chunk["y"], X).fit()
        b, se = res.params["x"], res.bse["x"]
        rows.append({"date": chunk.index[-1], "beta": b, "se": se,
                     "ci_low": b - 1.96 * se, "ci_high": b + 1.96 * se,
                     "n": window})
    return pd.DataFrame(rows).set_index("date")


def regime_interaction(equity_ret, oil_ret, market_ret, regime_dummies: pd.DataFrame,
                       hac_lags: int | None = config.NEWEY_WEST_LAGS,
                       label: str = "regime_interaction", meta: dict | None = None):
    """
    M8. Oil beta shifts by regime:

        R_t = a + b1*Oil_t + b2*Mkt_t
              + sum_r [ g_r*D_rt + d_r*(Oil_t x D_rt) ] + e_t

    d_r is the CHANGE in oil beta during regime r relative to normal weeks.
    """
    X = pd.concat([oil_ret.rename("oil_ret"), market_ret.rename("mkt_ret")], axis=1)
    for col in regime_dummies.columns:
        short = col.replace("regime_", "")
        X[f"d_{short}"] = regime_dummies[col]
        X[f"oil_x_{short}"] = oil_ret * regime_dummies[col]
    res = _fit(equity_ret, X, hac_lags)
    m = {"dep_var": equity_ret.name, "market_benchmark": str(market_ret.name)}
    return res, tidy(res, label, {**m, **(meta or {})})


def run_segment_suite(portfolios: pd.DataFrame, oil_ret, market_ret,
                      save: bool = True) -> pd.DataFrame:
    """
    Baseline, market-adjusted, and asymmetric models for every portfolio
    column, stacked and exported. run_analysis.py orchestrates the fuller
    M1-M8 suite; this function is kept for the notebooks and tests and writes to
    segment_regressions_demo.csv so the production export is never clobbered.
    """
    results = []
    for col in portfolios.columns:
        y = portfolios[col]
        for fn, kwargs, label in [
            (baseline, {}, "baseline"),
            (market_adjusted, {"market_ret": market_ret}, "market_adjusted"),
            (asymmetric, {"market_ret": market_ret}, "asymmetric"),
        ]:
            try:
                _, t = fn(y, oil_ret, label=f"{col}__{label}", **kwargs)
                results.append(t)
            except ValueError as exc:
                print(f"[suite] {col} {label}: skipped ({exc})")
    stacked = pd.concat(results, ignore_index=True)
    if save:
        config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        stacked.to_csv(config.RESULTS_DIR / "segment_regressions_demo.csv", index=False)
    return stacked


