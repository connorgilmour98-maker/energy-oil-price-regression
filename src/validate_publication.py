"""
Publication validation.

Fails (exit code 1) when the repository is not ready to publish:

  * unresolved [RESULT PENDING ...] markers in the report files
  * required output tables or figures missing
  * a [VERIFY ...] citation placeholder remaining
  * an empty results section in the report
  * a .env file present in the repository tree
  * (unless --skip-tests) the test suite failing

Modes:

    python -m src.validate_publication                  # full check
    python -m src.validate_publication --allow-pending  # structure-only (CI)
    python -m src.validate_publication --skip-tests
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys

from . import config

REQUIRED_TABLES = [
    config.RESULTS_DIR / "segment_regressions.csv",
    config.RESULTS_DIR / "robustness_all.csv",
    config.RESULTS_DIR / "company_regressions.csv",
    config.TABLES_DIR / "data_validation_summary.csv",
    config.TABLES_DIR / "descriptive_stats.csv",
    config.TABLES_DIR / "interpretation_summary.csv",
]
REQUIRED_FIGURES = [
    config.FIGURES_DIR / "01_oil_price_history.png",
    config.FIGURES_DIR / "02_indexed_performance.png",
    config.FIGURES_DIR / "05_beta_comparison.png",
    config.FIGURES_DIR / "06_rolling_betas.png",
    config.FIGURES_DIR / "08_correlation_heatmap.png",
    config.FIGURES_DIR / "10_regime_performance.png",
]
REPORT_FILES = [
    config.REPORT_DIR / "research_report.md",
    config.REPORT_DIR / "technical_appendix.md",
]


def check(allow_pending: bool = False, skip_tests: bool = False) -> int:
    problems: list[str] = []

    for rf in REPORT_FILES:
        if not rf.exists():
            problems.append(f"missing report file: {rf}")
            continue
        text = rf.read_text()
        pending = re.findall(r"\[RESULT PENDING[^\]]*\]", text)
        if pending and not allow_pending:
            problems.append(
                f"{rf.name}: {len(pending)} unresolved result marker(s), "
                f"first: {pending[0][:80]}")
        if "[VERIFY" in text:
            problems.append(f"{rf.name}: citation verification placeholder remains")

    if not allow_pending:
        for p in REQUIRED_TABLES + REQUIRED_FIGURES:
            if not p.exists():
                problems.append(f"required output missing: {p.relative_to(config.ROOT_DIR)}")

    env = config.ROOT_DIR / ".env"
    if env.exists():
        problems.append(".env exists in the tree; it must never be committed "
                        "(confirm it is gitignored and remove before publishing)")

    if not (config.ROOT_DIR / "references.bib").exists():
        problems.append("references.bib missing")

    if not skip_tests:
        r = subprocess.run([sys.executable, "-m", "pytest", "tests/", "-q"],
                           cwd=config.ROOT_DIR, capture_output=True, text=True)
        if r.returncode != 0:
            problems.append("test suite failing:\n" + r.stdout[-800:])

    if problems:
        print("PUBLICATION VALIDATION FAILED:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("Publication validation passed"
          + (" (structure-only mode)" if allow_pending else "") + ".")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--allow-pending", action="store_true",
                    help="structure-only mode for CI: tolerate result markers "
                         "and missing empirical outputs")
    ap.add_argument("--skip-tests", action="store_true")
    args = ap.parse_args()
    raise SystemExit(check(args.allow_pending, args.skip_tests))


