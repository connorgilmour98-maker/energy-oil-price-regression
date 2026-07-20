"""
Data validation summary.

Inspects the processed monthly panel and reports, per series: first and last
observation, monthly coverage share, longest internal gap, and count of
extreme observations. Exits non-zero when the panel is unusable (missing
file, empty panel, or a critical series absent or empty) so the pipeline
stops before estimating regressions on nothing.

Run from the repository root:

    python -m src.data_validation
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from . import config


def _longest_gap_months(s: pd.Series) -> int:
    """Longest run of consecutive missing months strictly inside the series."""
    obs = s.dropna()
    if obs.empty:
        return len(s)
    inner = s.loc[obs.index[0]: obs.index[-1]]
    missing = inner.isna().astype(int)
    if missing.sum() == 0:
        return 0
    groups = (missing.diff() != 0).cumsum()
    runs = missing.groupby(groups).sum()
    return int(runs.max())


def validate(save: bool = True) -> pd.DataFrame:
    path = config.DATA_PROCESSED / "returns_monthly.csv"
    if not path.exists():
        print(f"[fatal] {path} not found. Run python -m src.data_cleaning first.",
              file=sys.stderr)
        raise SystemExit(1)

    panel = pd.read_csv(path, index_col=0, parse_dates=True)
    series_cols = [c for c in panel.columns if not c.startswith("regime_")]
    if panel.empty or not series_cols:
        print("[fatal] Processed panel is empty.", file=sys.stderr)
        raise SystemExit(1)

    rows = []
    for col in series_cols:
        s = panel[col]
        obs = s.dropna()
        rows.append({
            "series": col,
            "first_obs": obs.index.min().date() if not obs.empty else None,
            "last_obs": obs.index.max().date() if not obs.empty else None,
            "n_obs": int(obs.size),
            "coverage": round(float(s.notna().mean()), 3),
            "longest_gap_months": _longest_gap_months(s),
            "abs_moves_gt_25pct": int((obs.abs() > 0.25).sum()),
        })
    summary = pd.DataFrame(rows).set_index("series")

    print(summary.to_string())
    problems = []
    for crit in config.CRITICAL_SERIES:
        if crit not in summary.index or summary.loc[crit, "n_obs"] < 100:
            problems.append(
                f"critical series {crit} missing or has under 100 monthly observations")
    empty = summary[summary["n_obs"] == 0].index.tolist()
    if empty:
        problems.append(f"series with zero observations: {empty}")

    if save:
        config.TABLES_DIR.mkdir(parents=True, exist_ok=True)
        summary.to_csv(config.TABLES_DIR / "data_validation_summary.csv")
        print(f"\nSaved summary to {config.TABLES_DIR / 'data_validation_summary.csv'}")

    if problems:
        for p in problems:
            print(f"[fatal] {p}", file=sys.stderr)
        raise SystemExit(1)
    print("\nData validation passed.")
    return summary


if __name__ == "__main__":
    validate()




