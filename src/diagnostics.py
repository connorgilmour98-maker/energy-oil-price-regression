"""
Statistical diagnostics.

Provides the tests reported in the Technical Appendix:

  adf_test            Augmented Dickey-Fuller stationarity test
  breusch_pagan       heteroskedasticity
  ljung_box           residual autocorrelation
  jarque_bera         residual normality
  vif_table           variance inflation factors
  influence_summary   outliers / influential observations (Cook's distance)

Each returns a small DataFrame so results can be exported directly.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.diagnostic import acorr_ljungbox, het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import jarque_bera
from statsmodels.tsa.stattools import adfuller


def adf_test(series: pd.Series, name: str = "") -> pd.DataFrame:
    """ADF test. Null hypothesis: series has a unit root (non-stationary)."""
    clean = series.dropna()
    stat, pval, usedlag, nobs, crit, _ = adfuller(clean, autolag="AIC")
    return pd.DataFrame(
        [
            {
                "series": name or series.name,
                "adf_stat": stat,
                "p_value": pval,
                "lags_used": usedlag,
                "n_obs": nobs,
                "crit_1pct": crit["1%"],
                "crit_5pct": crit["5%"],
                "stationary_at_5pct": pval < 0.05,
            }
        ]
    )


def breusch_pagan(res) -> pd.DataFrame:
    """Breusch-Pagan test. Null: homoskedastic residuals."""
    lm, lm_p, f, f_p = het_breuschpagan(res.resid, res.model.exog)
    return pd.DataFrame(
        [{"lm_stat": lm, "lm_p": lm_p, "f_stat": f, "f_p": f_p,
          "heteroskedastic_at_5pct": lm_p < 0.05}]
    )


def ljung_box(res, lags: int = 8) -> pd.DataFrame:
    """Ljung-Box test on residuals. Null: no autocorrelation up to `lags`."""
    out = acorr_ljungbox(res.resid, lags=[lags], return_df=True)
    out = out.rename(columns={"lb_stat": "lb_stat", "lb_pvalue": "lb_p"})
    out["autocorrelated_at_5pct"] = out["lb_p"] < 0.05
    out.insert(0, "lags", lags)
    return out.reset_index(drop=True)


def jarque_bera_test(res) -> pd.DataFrame:
    """Jarque-Bera test on residuals. Null: normally distributed."""
    jb, jb_p, skew, kurt = jarque_bera(res.resid)
    return pd.DataFrame(
        [{"jb_stat": jb, "jb_p": jb_p, "skew": skew, "kurtosis": kurt,
          "non_normal_at_5pct": jb_p < 0.05}]
    )


def vif_table(X: pd.DataFrame) -> pd.DataFrame:
    """
    Variance inflation factors for a regressor matrix (no constant needed;
    one is added internally). VIF above roughly 5 signals multicollinearity
    worth discussing; above 10 is a problem.
    """
    Xc = sm.add_constant(X.dropna())
    rows = []
    for i, col in enumerate(Xc.columns):
        if col == "const":
            continue
        rows.append({"variable": col,
                     "vif": variance_inflation_factor(Xc.values, i)})
    return pd.DataFrame(rows)


def influence_summary(res, top_n: int = 10) -> pd.DataFrame:
    """
    Cook's distance for each observation; returns the `top_n` most
    influential with their dates for inspection, not automatic removal.
    """
    infl = res.get_influence()
    cooks = pd.Series(infl.cooks_distance[0], index=res.model.data.row_labels,
                      name="cooks_d")
    threshold = 4 / len(cooks)
    out = cooks.sort_values(ascending=False).head(top_n).reset_index()
    out.columns = ["date", "cooks_d"]
    out["above_4_over_n"] = out["cooks_d"] > threshold
    return out


def full_diagnostic_report(res, X: pd.DataFrame, label: str) -> dict:
    """Run every residual diagnostic on a fitted model; returns dict of DFs."""
    report = {
        "breusch_pagan": breusch_pagan(res),
        "ljung_box": ljung_box(res),
        "jarque_bera": jarque_bera_test(res),
        "influence": influence_summary(res),
    }
    if X.shape[1] > 1:
        report["vif"] = vif_table(X)
    for k in report.values():
        k.insert(0, "model", label)
    return report


