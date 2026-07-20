"""
Publication-quality figures.

Semantic colour conventions used throughout:
  blue   = neutral / informational series
  green  = positive coefficients or gains
  red    = negative coefficients, losses, drawdown or crisis shading
  gray   = benchmark reference lines

Every function saves a PNG into outputs/figures/ and returns the Figure.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import config

COLORS = {
    "neutral": "#185FA5",
    "positive": "#3B6D11",
    "negative": "#A32D2D",
    "benchmark": "#888780",
    "shade": "#FCEBEB",
}

plt.rcParams.update(
    {
        "figure.dpi": 120,
        "savefig.dpi": 200,
        "font.size": 10,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def _save(fig: plt.Figure, name: str, source_note: str) -> plt.Figure:
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig.text(0.01, 0.005, source_note, fontsize=7, color="#666666")
    fig.savefig(config.FIGURES_DIR / name, bbox_inches="tight")
    return fig


def oil_price_history(prices: pd.Series, source_note: str) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(prices.index, prices.values, color=COLORS["neutral"], lw=1.4)
    for name, (start, end) in config.REGIMES.items():
        ax.axvspan(pd.Timestamp(start), pd.Timestamp(end),
                   color=COLORS["shade"], alpha=0.6)
    ax.set_title("WTI Crude Oil Price, Month-End Close (crisis periods shaded)")
    ax.set_ylabel("USD per barrel")
    ax.set_xlabel("")
    return _save(fig, "01_oil_price_history.png", source_note)


def indexed_performance(prices: pd.DataFrame, labels: dict,
                        source_note: str) -> plt.Figure:
    """Each series rebased to 100 at its first joint observation."""
    joint = prices.dropna()
    idx = 100 * joint / joint.iloc[0]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    cycle = ["#185FA5", "#3B6D11", "#A32D2D", "#854F0B", "#5A4FA2"]
    for i, col in enumerate(idx.columns):
        ax.plot(idx.index, idx[col], lw=1.3, label=labels.get(col, col),
                color=cycle[i % len(cycle)])
    ax.set_title("Indexed Performance by Energy Segment (first joint week = 100)")
    ax.set_ylabel("Index level")
    ax.legend(frameon=False, ncol=2, fontsize=8)
    return _save(fig, "02_indexed_performance.png", source_note)


def scatter_with_fit(equity_ret: pd.Series, oil_ret: pd.Series, label: str,
                     source_note: str, fname: str) -> plt.Figure:
    data = pd.concat([oil_ret.rename("x"), equity_ret.rename("y")],
                     axis=1).dropna()
    slope, intercept = np.polyfit(data["x"], data["y"], 1)
    xs = np.linspace(data["x"].min(), data["x"].max(), 100)
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    ax.scatter(data["x"], data["y"], s=8, alpha=0.35, color=COLORS["neutral"])
    ax.plot(xs, intercept + slope * xs, color=COLORS["negative"], lw=1.6,
            label=f"OLS fit (slope = {slope:.2f})")
    ax.axhline(0, color="#999999", lw=0.6)
    ax.axvline(0, color="#999999", lw=0.6)
    ax.set_xlabel("Monthly WTI log return")
    ax.set_ylabel(f"Monthly {label} log return")
    ax.set_title(f"{label} vs Oil Returns")
    ax.legend(frameon=False, fontsize=8)
    return _save(fig, fname, source_note)


def beta_comparison(betas: pd.Series, ci_low: pd.Series, ci_high: pd.Series,
                    source_note: str) -> plt.Figure:
    """Horizontal ranked coefficient plot with 95% confidence intervals."""
    order = betas.sort_values().index
    b, lo, hi = betas[order], ci_low[order], ci_high[order]
    colors = [COLORS["positive"] if v >= 0 else COLORS["negative"] for v in b]
    fig, ax = plt.subplots(figsize=(7, 0.55 * len(b) + 1.5))
    ax.barh(range(len(b)), b, color=colors, alpha=0.85)
    ax.errorbar(b, range(len(b)), xerr=[b - lo, hi - b], fmt="none",
                ecolor="#333333", elinewidth=1, capsize=3)
    ax.set_yticks(range(len(b)), order)
    ax.axvline(0, color="#333333", lw=0.8)
    ax.set_xlabel("Oil beta (monthly, with 95% CI)")
    ax.set_title("Oil-Price Sensitivity by Segment")
    return _save(fig, "05_beta_comparison.png", source_note)


def rolling_beta_chart(rolling: dict[str, pd.DataFrame],
                       source_note: str) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 4.5))
    cycle = ["#185FA5", "#3B6D11", "#A32D2D", "#854F0B"]
    for i, (label, df) in enumerate(rolling.items()):
        ax.plot(df.index, df["beta"], lw=1.4, label=label,
                color=cycle[i % len(cycle)])
    for name, (start, end) in config.REGIMES.items():
        ax.axvspan(pd.Timestamp(start), pd.Timestamp(end),
                   color=COLORS["shade"], alpha=0.5)
    ax.axhline(0, color="#333333", lw=0.8)
    ax.set_title("Rolling 36-Month Oil Betas by Segment (crisis periods shaded)")
    ax.set_ylabel("Oil beta")
    ax.legend(frameon=False, ncol=2, fontsize=8)
    return _save(fig, "06_rolling_betas.png", source_note)


def correlation_heatmap(returns: pd.DataFrame, source_note: str) -> plt.Figure:
    corr = returns.corr()
    fig, ax = plt.subplots(figsize=(0.6 * len(corr) + 2, 0.6 * len(corr) + 1))
    im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr)), corr.columns, rotation=45, ha="right",
                  fontsize=8)
    ax.set_yticks(range(len(corr)), corr.index, fontsize=8)
    for i in range(len(corr)):
        for j in range(len(corr)):
            ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center",
                    fontsize=7,
                    color="white" if abs(corr.iloc[i, j]) > 0.6 else "black")
    fig.colorbar(im, shrink=0.8)
    ax.set_title("Monthly Return Correlations")
    return _save(fig, "08_correlation_heatmap.png", source_note)


def residual_diagnostics(res, label: str, source_note: str,
                         fname: str) -> plt.Figure:
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.5))
    fitted, resid = res.fittedvalues, res.resid
    axes[0].scatter(fitted, resid, s=6, alpha=0.4, color=COLORS["neutral"])
    axes[0].axhline(0, color=COLORS["negative"], lw=1)
    axes[0].set_title("Residuals vs Fitted")
    axes[1].hist(resid, bins=40, color=COLORS["neutral"], alpha=0.8)
    axes[1].set_title("Residual Distribution")
    import statsmodels.api as sm
    sm.qqplot(resid, line="45", fit=True, ax=axes[2],
              markerfacecolor=COLORS["neutral"], markeredgecolor="none",
              alpha=0.4)
    axes[2].set_title("Q-Q Plot")
    fig.suptitle(f"Residual Diagnostics: {label}", y=1.02)
    fig.tight_layout()
    return _save(fig, fname, source_note)


def regime_performance(portfolios: pd.DataFrame, source_note: str) -> plt.Figure:
    """
    Figure 10: cumulative segment return inside each crisis regime.
    Bars are green for gains, red for losses; portfolios are the
    equal-weighted segment series.
    """
    rows = {}
    for name, (start, end) in config.REGIMES.items():
        window = portfolios.loc[pd.Timestamp(start):pd.Timestamp(end)]
        rows[name] = (np.exp(window.sum()) - 1) * 100  # log returns to simple %
    perf = pd.DataFrame(rows)

    fig, axes = plt.subplots(1, len(perf.columns),
                             figsize=(3.2 * len(perf.columns), 4), sharey=True)
    if len(perf.columns) == 1:
        axes = [axes]
    for ax, regime in zip(axes, perf.columns):
        vals = perf[regime]
        colors = [COLORS["positive"] if v >= 0 else COLORS["negative"] for v in vals]
        ax.bar(range(len(vals)), vals, color=colors, alpha=0.85)
        ax.set_xticks(range(len(vals)),
                      [i.replace("_ew", "").replace("_", "\n") for i in vals.index],
                      fontsize=7)
        ax.axhline(0, color="#333333", lw=0.8)
        ax.set_title(regime.replace("_", " "), fontsize=9)
    axes[0].set_ylabel("Cumulative return over regime (%)")
    fig.suptitle("Segment Performance During Major Market Regimes")
    fig.tight_layout()
    return _save(fig, "10_regime_performance.png", source_note)


