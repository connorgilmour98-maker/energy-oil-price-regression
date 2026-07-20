"""
One-command pipeline runner.

    python run_pipeline.py                 # full run (needs internet)
    python run_pipeline.py --skip-download # reuse existing raw data
    python run_pipeline.py --refresh       # force re-download

Sequence: dependency check -> directories -> collection -> cleaning ->
validation -> analysis (M1-M8, diagnostics, robustness) -> figures and
interpretation -> completion summary. The run stops at the first failed
step with the step's own error message; nothing continues on empty data.
"""

from __future__ import annotations

import argparse
import importlib
import sys

REQUIRED = ["pandas", "numpy", "matplotlib", "statsmodels", "scipy"]
DOWNLOAD_ONLY = ["yfinance", "pandas_datareader"]


def check_dependencies(need_download: bool) -> None:
    missing = []
    for mod in REQUIRED + (DOWNLOAD_ONLY if need_download else []):
        try:
            importlib.import_module(mod)
        except ImportError:
            missing.append(mod)
    if missing:
        print(f"[fatal] missing packages: {missing}. "
              "Run: pip install -r requirements.txt", file=sys.stderr)
        raise SystemExit(1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skip-download", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()

    check_dependencies(need_download=not args.skip_download)

    from src import config
    for d in [config.DATA_RAW, config.DATA_PROCESSED, config.FIGURES_DIR,
              config.TABLES_DIR, config.RESULTS_DIR]:
        d.mkdir(parents=True, exist_ok=True)

    steps = []
    if not args.skip_download:
        from src.data_collection import collect_all
        steps.append(("1/5 data collection",
                      lambda: collect_all(refresh=args.refresh)))
    from src.data_cleaning import build_processed_dataset
    from src.data_validation import validate
    from src.run_analysis import run as run_models
    from src.generate_report_assets import run as run_assets
    steps += [
        ("2/5 data cleaning", build_processed_dataset),
        ("3/5 data validation", validate),
        ("4/5 regression analysis", run_models),
        ("5/5 figures and interpretation", run_assets),
    ]

    for name, fn in steps:
        print(f"\n=== {name} ===")
        fn()   # each step raises SystemExit with its own message on failure

    print("\nPipeline complete. Next: review outputs/, fill the report's "
          "pending markers from the generated tables, then run "
          "python -m src.validate_publication before publishing.")


if __name__ == "__main__":
    main()
