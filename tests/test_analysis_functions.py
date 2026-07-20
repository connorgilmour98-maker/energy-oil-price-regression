"""
Automated tests for the analysis pipeline.

Uses synthetic data with a KNOWN data-generating process so that the
regression machinery can be verified without network access. A seeded
random generator makes every run reproducible.

Run from the repository root:

    pytest tests/ -v
"""

import numpy as np
import pandas as pd
import pytest

from src import config, data_cleaning, portfolio_construction
from src import regression_models as rm
from src import diagnostics as dg

RNG = np.random.default_rng(config.RANDOM_SEED)
N = 1500
DATES = pd.date_range("2000-01-07", periods=N, freq="ME")


@pytest.fixture(scope="module")
def synthetic():
    """Equity returns generated as y = 0.001 + 0.60*oil + 0.90*mkt + noise."""
    gen = np.random.default_rng(config.RANDOM_SEED)  # independent of RNG order
    oil = pd.Series(gen.normal(0, 0.04, N), index=DATES, name="oil")
    mkt = pd.Series(gen.normal(0.001, 0.02, N), index=DATES, name="mkt")
    noise = gen.normal(0, 0.02, N)
    y = pd.Series(0.001 + 0.60 * oil + 0.90 * mkt + noise,
                  index=DATES, name="y")
    return y, oil, mkt


def test_log_returns_definition():
    prices = pd.DataFrame({"P": [100.0, 110.0, 99.0]},
                          index=pd.date_range("2020-01-03", periods=3,
                                              freq="ME"))
    r = data_cleaning.log_returns(prices)
    assert np.isnan(r.iloc[0, 0])
    assert r.iloc[1, 0] == pytest.approx(np.log(1.10))
    assert r.iloc[2, 0] == pytest.approx(np.log(99 / 110))


def test_validate_prices_removes_bad_rows():
    idx = pd.to_datetime(["2020-01-03", "2020-01-03", "2020-01-10"])
    df = pd.DataFrame({"X": [100.0, 101.0, -5.0]}, index=idx)
    clean = data_cleaning.validate_prices(df, "X")
    assert len(clean) == 1 and clean.iloc[0, 0] == 101.0


def test_baseline_recovers_true_beta(synthetic):
    y, oil, _ = synthetic
    res, t = rm.baseline(y, oil, hac_lags=None)
    beta = t.loc[t["term"] == "oil_ret", "coef"].iloc[0]
    # y loads on oil directly at 0.60; tolerance reflects sampling noise
    assert beta == pytest.approx(0.60, abs=0.08)
    assert t["n_obs"].iloc[0] == N


def test_market_adjusted_recovers_both_betas(synthetic):
    y, oil, mkt = synthetic
    _, t = rm.market_adjusted(y, oil, mkt, hac_lags=None)
    b_oil = t.loc[t["term"] == "oil_ret", "coef"].iloc[0]
    b_mkt = t.loc[t["term"] == "mkt_ret", "coef"].iloc[0]
    assert b_oil == pytest.approx(0.60, abs=0.06)
    assert b_mkt == pytest.approx(0.90, abs=0.12)


def test_asymmetric_wald_output(synthetic):
    y, oil, mkt = synthetic
    _, t = rm.asymmetric(y, oil, mkt)
    assert {"oil_pos", "oil_neg"} <= set(t["term"])
    # symmetric DGP: both split coefficients should recover beta ~= 0.60
    b_pos = t.loc[t["term"] == "oil_pos", "coef"].iloc[0]
    b_neg = t.loc[t["term"] == "oil_neg", "coef"].iloc[0]
    assert b_pos == pytest.approx(0.60, abs=0.15)
    assert b_neg == pytest.approx(0.60, abs=0.15)
    assert 0.0 <= t["wald_p"].iloc[0] <= 1.0


def test_rolling_beta_shape(synthetic):
    y, oil, _ = synthetic
    roll = rm.rolling_beta(y, oil, window=52)
    assert len(roll) == N - 52 + 1
    assert {"beta", "ci_low", "ci_high"} <= set(roll.columns)


def test_equal_weighted_ignores_missing():
    idx = pd.date_range("2020-01-03", periods=3, freq="ME")
    rets = pd.DataFrame({"A": [0.01, np.nan, 0.03],
                         "B": [0.03, 0.02, 0.01]}, index=idx)
    ew = portfolio_construction.equal_weighted(rets, ["A", "B"])
    assert ew.iloc[0] == pytest.approx(0.02)
    assert ew.iloc[1] == pytest.approx(0.02)  # only B available that week


def test_cap_weighted_lags_weights():
    idx = pd.date_range("2020-01-03", periods=3, freq="ME")
    rets = pd.DataFrame({"A": [0.10, 0.10, 0.10],
                         "B": [0.00, 0.00, 0.00]}, index=idx)
    caps = pd.DataFrame({"A": [100, 300, 100],
                         "B": [100, 100, 300]}, index=idx, dtype=float)
    cw = portfolio_construction.cap_weighted(rets, caps, ["A", "B"])
    # week 2 uses week-1 caps (50/50): 0.05 ; week 3 uses week-2 caps (75/25)
    assert cw.iloc[1] == pytest.approx(0.05)
    assert cw.iloc[2] == pytest.approx(0.075)


def test_adf_flags_stationary_series(synthetic):
    y, _, _ = synthetic
    out = dg.adf_test(y, "synthetic_returns")
    assert bool(out["stationary_at_5pct"].iloc[0]) is True


def test_adf_flags_random_walk():
    walk = pd.Series(np.cumsum(RNG.normal(0, 1, 300)),
                     index=pd.date_range("2015-01-02", periods=300,
                                         freq="ME"))
    out = dg.adf_test(walk, "random_walk")
    assert bool(out["stationary_at_5pct"].iloc[0]) is False


def test_vif_detects_collinearity():
    x1 = pd.Series(RNG.normal(0, 1, 200))
    X = pd.DataFrame({"x1": x1, "x2": x1 * 0.98 + RNG.normal(0, 0.05, 200)})
    vif = dg.vif_table(X)
    assert (vif["vif"] > 10).all()


def test_segment_config_integrity():
    tickers = config.all_tickers()
    assert len(tickers) == len(set(tickers)), "duplicate tickers in config"
    for t in tickers:
        assert config.segment_of(t) in config.SEGMENTS


# ---------------------------------------------------------------------------
# Expanded validations. Synthetic tests prove the functions operate
# correctly; they do NOT validate the empirical market data.
# ---------------------------------------------------------------------------

def test_intercept_recovery(synthetic):
    y, oil, mkt = synthetic
    _, t = rm.market_adjusted(y, oil, mkt, hac_lags=None)
    alpha = t.loc[t["term"] == "const", "coef"].iloc[0]
    assert alpha == pytest.approx(0.001, abs=0.004)


def test_newey_west_covariance_selected(synthetic):
    y, oil, _ = synthetic
    res_hac, t_hac = rm.baseline(y, oil, hac_lags=4)
    res_ols, t_ols = rm.baseline(y, oil, hac_lags=None)
    assert res_hac.cov_type == "HAC"
    assert res_ols.cov_type == "nonrobust"
    assert t_hac["se_method"].iloc[0] == "newey_west"
    assert t_hac["nw_lags"].iloc[0] == 4
    assert t_ols["se_method"].iloc[0] == "ols"


def test_tidy_metadata_columns(synthetic):
    y, oil, mkt = synthetic
    _, t = rm.market_adjusted(y, oil, mkt)
    for col in ["dep_var", "spec", "se_method", "nw_lags", "sample_start",
                "sample_end", "oil_benchmark", "market_benchmark"]:
        assert col in t.columns, f"missing metadata column {col}"
    assert t["dep_var"].iloc[0] == "y"
    assert t["sample_start"].iloc[0] == str(DATES.min().date())
    assert t["sample_end"].iloc[0] == str(DATES.max().date())


def test_missing_observations_reduce_sample(synthetic):
    y, oil, _ = synthetic
    y2 = y.copy()
    y2.iloc[10:30] = np.nan          # 20 missing weeks
    _, t = rm.baseline(y2, oil, hac_lags=None)
    assert t["n_obs"].iloc[0] == N - 20


def test_lag_construction(synthetic):
    y, oil, _ = synthetic
    res, t = rm.lagged(y, oil, n_lags=2, hac_lags=None)
    # regressor matrix inside the model must equal manual shifts
    exog = pd.DataFrame(res.model.exog, columns=res.model.exog_names,
                        index=res.model.data.row_labels)
    manual = oil.shift(2).reindex(exog.index)
    assert np.allclose(exog["oil_ret_l2"].values, manual.values)
    # first two rows are lost to the shift
    assert t["n_obs"].iloc[0] == N - 2


def test_positive_negative_split_construction(synthetic):
    y, oil, _ = synthetic
    res, _ = rm.asymmetric(y, oil, hac_lags=None)
    exog = pd.DataFrame(res.model.exog, columns=res.model.exog_names,
                        index=res.model.data.row_labels)
    x = oil.reindex(exog.index)
    assert np.allclose(exog["oil_pos"], x.clip(lower=0))
    assert np.allclose(exog["oil_neg"], x.clip(upper=0))
    assert np.allclose(exog["oil_pos"] + exog["oil_neg"], x)


def test_commodity_adjusted_recovers_betas():
    gen = np.random.default_rng(7)
    n = 1500
    idx = pd.date_range("2000-01-07", periods=n, freq="ME")
    oil = pd.Series(gen.normal(0, 0.04, n), index=idx, name="oil")
    gas = pd.Series(0.5 * oil + gen.normal(0, 0.05, n), index=idx, name="gas")
    mkt = pd.Series(gen.normal(0, 0.02, n), index=idx, name="mkt")
    y = pd.Series(0.10 * oil + 0.70 * gas + 0.90 * mkt
                  + gen.normal(0, 0.02, n), index=idx, name="y")
    _, t = rm.commodity_adjusted(y, oil, gas, mkt, hac_lags=None)
    assert t.loc[t["term"] == "oil_ret", "coef"].iloc[0] == pytest.approx(0.10, abs=0.06)
    assert t.loc[t["term"] == "commodity_ret", "coef"].iloc[0] == pytest.approx(0.70, abs=0.05)
    assert t["commodity_control"].iloc[0] == "gas"


def test_regime_interaction_recovers_shift():
    gen = np.random.default_rng(11)
    n = 1500
    idx = pd.date_range("2000-01-07", periods=n, freq="ME")
    oil = pd.Series(gen.normal(0, 0.04, n), index=idx, name="oil")
    mkt = pd.Series(gen.normal(0, 0.02, n), index=idx, name="mkt")
    dummy = pd.Series((np.arange(n) % 5 == 0).astype(int), index=idx)
    regs = pd.DataFrame({"regime_test": dummy})
    # oil beta is 0.4 normally, 0.4 + 0.5 inside the regime
    y = pd.Series(0.4 * oil + 0.5 * oil * dummy + 0.9 * mkt
                  + gen.normal(0, 0.02, n), index=idx, name="y")
    _, t = rm.regime_interaction(y, oil, mkt, regs, hac_lags=None)
    base = t.loc[t["term"] == "oil_ret", "coef"].iloc[0]
    shift = t.loc[t["term"] == "oil_x_test", "coef"].iloc[0]
    assert base == pytest.approx(0.40, abs=0.05)
    assert shift == pytest.approx(0.50, abs=0.10)


def test_yield_series_differenced_not_log_returned(tmp_path, monkeypatch):
    """^TNX must enter as a level difference in percentage points."""
    monkeypatch.setattr(config, "DATA_RAW", tmp_path / "raw")
    monkeypatch.setattr(config, "DATA_PROCESSED", tmp_path / "proc")
    (tmp_path / "raw").mkdir()
    days = pd.date_range("2020-01-06", periods=15, freq="B")
    # ^TNX quoted as yield*10: 40.0 -> 4.00%
    tnx = pd.DataFrame({"^TNX": np.linspace(40.0, 47.0, 15)}, index=days)
    tnx.index.name = "date"
    tnx.to_csv(tmp_path / "raw" / "_idx_TNX.csv")
    spx = pd.DataFrame({"^GSPC": np.linspace(3200, 3300, 15)}, index=days)
    spx.index.name = "date"
    spx.to_csv(tmp_path / "raw" / "_idx_GSPC.csv")

    panel = data_cleaning.build_processed_dataset(save=False)
    assert "d_rate_10y" in panel.columns
    assert "^TNX" not in [c for c in panel.columns if not c.startswith("regime_")]
    # monthly differences of the 4.0->4.7 path are ~0.23-0.25 percentage points
    diffs = panel["d_rate_10y"].dropna()
    assert (diffs.between(0.15, 0.35)).all()


def test_integration_pipeline_on_synthetic_csvs(tmp_path, monkeypatch):
    """
    End-to-end on local synthetic CSVs: raw files -> cleaning -> portfolios
    -> regression suite -> exports on disk. No network access involved.
    """
    raw, proc, res = tmp_path / "raw", tmp_path / "proc", tmp_path / "results"
    monkeypatch.setattr(config, "DATA_RAW", raw)
    monkeypatch.setattr(config, "DATA_PROCESSED", proc)
    monkeypatch.setattr(config, "RESULTS_DIR", res)
    raw.mkdir()

    gen = np.random.default_rng(config.RANDOM_SEED)
    days = pd.date_range("2018-01-01", periods=750, freq="B")

    def walk(mu, sigma, start):
        return start * np.exp(np.cumsum(gen.normal(mu, sigma, len(days))))

    oil_px = walk(0.0002, 0.02, 60.0)
    series = {
        config.OIL_BENCHMARK: oil_px,
        config.MARKET_BENCHMARK_US: walk(0.0003, 0.01, 3000.0),
        "XOM": oil_px ** 0.7 * np.exp(np.cumsum(gen.normal(0, 0.012, len(days)))),
        "CVX": oil_px ** 0.6 * np.exp(np.cumsum(gen.normal(0, 0.012, len(days)))),
        "CCJ": walk(0.0002, 0.025, 20.0),
    }
    for sym, px in series.items():
        fn = sym.replace("^", "_idx_").replace("=", "_").replace(".", "_")
        df = pd.DataFrame({sym: px}, index=days)
        df.index.name = "date"
        df.to_csv(raw / f"{fn}.csv")

    panel = data_cleaning.build_processed_dataset(save=True)
    assert (proc / "returns_monthly.csv").exists()

    ports = portfolio_construction.equal_weighted(panel, ["XOM", "CVX"])
    suite = rm.run_segment_suite(
        ports.to_frame("oil_ew"), panel[config.OIL_BENCHMARK],
        panel[config.MARKET_BENCHMARK_US], save=True)
    assert (res / "segment_regressions_demo.csv").exists()

    oil_beta = suite[(suite["model"] == "oil_ew__baseline")
                     & (suite["term"] == "oil_ret")]["coef"].iloc[0]
    assert oil_beta > 0.2   # equities built to load positively on oil
    exported = pd.read_csv(res / "segment_regressions_demo.csv")
    assert {"se_method", "sample_start", "dep_var"} <= set(exported.columns)


