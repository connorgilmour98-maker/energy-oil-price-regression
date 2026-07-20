"""
Structured interpretation support.

Reads the real regression exports and produces, per segment: the baseline,
market-adjusted, and commodity-adjusted oil betas side by side, coefficient
and significance changes across specifications, and stability flags across
the WTI/Brent robustness block.

Also writes draft interpretation sentences. The draft is generated wording
about real numbers, marked as a draft: every sentence must be reviewed for
economic accuracy before any of it enters the report. The script cannot
judge economic significance; it only reports magnitudes.

Run after src.run_analysis:

    python -m src.interpretation
"""

from __future__ import annotations

import sys

import pandas as pd

from . import config

SIG = 0.05


def _oil_row(df: pd.DataFrame, model_suffix: str, portfolio: str) -> pd.Series | None:
    sel = df[(df["model"] == f"{portfolio}__{model_suffix}") & (df["term"] == "oil_ret")]
    return sel.iloc[0] if len(sel) else None


def build_summary() -> pd.DataFrame:
    path = config.RESULTS_DIR / "segment_regressions.csv"
    rpath = config.RESULTS_DIR / "robustness_all.csv"
    if not path.exists():
        print("[fatal] segment_regressions.csv not found. Run "
              "python -m src.run_analysis first.", file=sys.stderr)
        raise SystemExit(1)
    seg = pd.read_csv(path)
    rob = pd.read_csv(rpath) if rpath.exists() else pd.DataFrame()

    rows = []
    for portfolio in sorted({m.split("__")[0] for m in seg["model"]}):
        if not portfolio.endswith("_ew"):
            continue
        b1 = _oil_row(seg, "m1_baseline", portfolio)
        b2 = _oil_row(seg, "m2_market", portfolio)
        b3 = _oil_row(seg, "m3_commodity", portfolio)
        if b1 is None or b2 is None:
            continue

        row = {
            "portfolio": portfolio,
            "beta_baseline": b1["coef"], "p_baseline": b1["p_value"],
            "beta_market_adj": b2["coef"], "p_market_adj": b2["p_value"],
            "ci_low_market_adj": b2["ci_low"], "ci_high_market_adj": b2["ci_high"],
            "r2_market_adj": b2["r2"], "n_obs": b2["n_obs"],
            "beta_commodity_adj": b3["coef"] if b3 is not None else None,
            "p_commodity_adj": b3["p_value"] if b3 is not None else None,
            "drop_after_market": b1["coef"] - b2["coef"],
            "sig_baseline": b1["p_value"] < SIG,
            "sig_market_adj": b2["p_value"] < SIG,
            "sig_commodity_adj": (b3["p_value"] < SIG) if b3 is not None else None,
            "sign_stable_m1_to_m3": _sign_stable([b1, b2, b3]),
        }
        if not rob.empty:
            wti = rob[rob["model"] == f"{portfolio}__r1_wti"]
            brn = rob[rob["model"] == f"{portfolio}__r1_brent"]

            row["robust_wti_brent_same_sign"] = (
                bool(len(wti))
                and bool(len(brn))
                and (wti["coef"].iloc[0] * brn["coef"].iloc[0] > 0)
            ) or None

        rows.append(row)
    return pd.DataFrame(rows)


def _sign_stable(entries) -> bool:
    signs = {1 if e["coef"] > 0 else -1 for e in entries if e is not None}
    return len(signs) == 1


def draft_sentences(summary: pd.DataFrame) -> str:
    lines = [
        "# DRAFT interpretation (auto-generated)",
        "",
        "Machine-drafted sentences describing the estimated numbers. Review "
        "every sentence for economic accuracy before moving any of it into "
        "the report. Delete this header only after review.",
        "",
    ]
    for _, r in summary.iterrows():
        seg = r["portfolio"].replace("_ew", "").replace("_", " ")
        lines.append(
            f"{seg}: the baseline monthly oil beta is {r['beta_baseline']:.3f} "
            f"(p = {r['p_baseline']:.3g}). Adding the market factor moves it to "
            f"{r['beta_market_adj']:.3f} "
            f"(95% CI {r['ci_low_market_adj']:.3f} to {r['ci_high_market_adj']:.3f}, "
            f"p = {r['p_market_adj']:.3g}, R2 = {r['r2_market_adj']:.2f}, "
            f"N = {int(r['n_obs'])})."
        )
        if pd.notna(r.get("beta_commodity_adj")):
            lines.append(
                f"  With the segment's own commodity added, the oil beta is "
                f"{r['beta_commodity_adj']:.3f} (p = {r['p_commodity_adj']:.3g})."
            )
        lines.append("")
    return "\n".join(lines)


def run(save: bool = True) -> pd.DataFrame:
    summary = build_summary()
    print(summary.round(4).to_string(index=False))
    if save:
        config.TABLES_DIR.mkdir(parents=True, exist_ok=True)
        summary.to_csv(config.TABLES_DIR / "interpretation_summary.csv", index=False)
        with open(config.TABLES_DIR / "draft_interpretation.md", "w") as fh:
            fh.write(draft_sentences(summary))
        print(f"\nSaved interpretation_summary.csv and draft_interpretation.md "
              f"to {config.TABLES_DIR}")
    return summary


if __name__ == "__main__":
    run()


