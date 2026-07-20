# Repository Audit

Audit of every file, the defects found, and the corrections applied. Conducted before finalization; the Corrections column describes changes already made in this version, not future work.

## Audit method

Three passes. Static review of every module for the defect classes that matter in return regressions (look-ahead, survivorship, silent sample loss, level-on-level estimation, double adjustment, misaligned calendars). Behavioral probes run in a live interpreter (Friday-holiday resampling, empty-week handling, duplicate dates, timezone mixing). The synthetic test suite, expanded from 12 to 22 tests including an end-to-end integration test, verifying that production functions recover known coefficients. Passing synthetic tests proves the machinery, not the market data; the data-validation step audits the data at run time.

## File-by-file table

| Path | Purpose | Complete | Executable | Inputs | Outputs | Weakness found | Correction applied | Change required pre-publication |
|---|---|---|---|---|---|---|---|---|
| src/config.py | All tickers, dates, sources, paths | Yes | Yes (import) | none | none | End date policy undocumented; ^TNX treated as a price; no subsegments; no critical-series list; futures vs spot labels loose | Frozen-sample policy documented; DIFF_SERIES for yields; subsegment labels; CRITICAL_SERIES; futures roll effects documented; FRED key helper | No |
| src/data_collection.py | Download equities, futures, indices, FRED | Yes | Yes (needs internet) | network | data/raw/*.csv, retrieval_log.json | Deprecated utcnow; no caching; silent continuation when the oil benchmark itself failed; tz-aware indices could leak; no key handling | Timezone-aware timestamps; cache with --refresh; SystemExit(1) on critical failures; tz normalized; fredapi-with-key path plus keyless datareader fallback; actionable error messages | No |
| src/data_cleaning.py | Validate, resample to month-end, compute returns | Yes | Yes | data/raw/ | data/processed/*.csv | 10y yield log-returned (a yield is not a price); alignment rule implicit | d_rate_10y level difference in percentage points; alignment rule documented and tested; empty-file skip; duplicate-index guard after concat | No |
| src/portfolio_construction.py | EW and cap-weighted portfolios | Yes | Yes | processed returns | segment_portfolios.csv | none material; cap weights already lagged internally | none needed | No |
| src/regression_models.py | Models M1 through M8 | Yes | Yes | series | tidy DataFrames | Exports lacked sample window, SE method, benchmarks; no commodity-adjusted or regime-interaction models; notebook and pipeline wrote the same CSV | Self-describing metadata on every export; M3 and M8 implemented; notebook path writes segment_regressions_demo.csv | No |
| src/diagnostics.py | ADF, BP, LB, JB, VIF, influence | Yes | Yes | fitted models | small DataFrames | none material | none needed | No |
| src/visualizations.py | Ten publication figures | Yes | Yes | data, results | outputs/figures/*.png | No regime-performance figure | Figure 10 added | No |
| src/data_validation.py | Coverage, gaps, extreme counts; hard fail on unusable data | New | Yes | processed panel | data_validation_summary.csv | (new file) | n/a | No |
| src/run_analysis.py | Scripted production suite: M1-M8, diagnostics, R1-R8 | New | Yes | processed data | model_results/*.csv | (new file) | n/a | No |
| src/interpretation.py | Structured summary and draft wording from real tables | New | Yes | model_results | interpretation_summary.csv, draft_interpretation.md | (new file) | n/a | Draft wording must be manually reviewed |
| src/generate_report_assets.py | Figures and descriptive stats from results | New | Yes | processed + results | figures, tables | (new file) | n/a | No |
| src/validate_publication.py | Fails on pending markers, missing outputs, failing tests, stray .env | New | Yes | repo tree | exit code | (new file) | n/a | No |
| run_pipeline.py | One-command pipeline with hard stops | New | Yes | network or cache | everything above | (new file) | n/a | No |
| Makefile | Convenience targets | New | Yes | none | none | (new file) | n/a | No |
| notebooks/01-03 | Collection, cleaning, EDA walk-throughs | Yes | Yes (after data) | src modules | raw/processed/figures | Ordering and paths sound | none needed | Execute against live data |
| notebooks/04-05 | Model demonstrations; robustness inspection | Yes | Yes (after data) | src modules | model_results | Referenced old rate column and old label scheme; duplicated production robustness code | Regenerated: demonstrate via src functions, read production exports, no duplication | Execute against live data |
| tests/test_analysis_functions.py | 22 synthetic tests + integration | Yes | Yes | none | none | Original 12 did not cover intercepts, NW selection, lags, metadata, M3, M8, or the pipeline end-to-end | Ten tests added incl. yield-differencing check and integration test | No |
| report/research_report.md | Full report | Structure complete | n/a | model outputs | n/a | Research question wording weaker than final; WTI labeling needed futures/spot precision | Rewritten around the final research question, with a marker inventory | Fill markers from real outputs, then re-validate |
| report/technical_appendix.md | Estimation and diagnostics detail | Structure complete | n/a | model outputs | n/a | Missing lag-sensitivity discussion | Updated | Fill markers |
| data/data_dictionary.md | Per-series documentation | Yes | n/a | none | none | No d_rate_10y, no proxy documentation, futures/spot labels loose | Updated | No |
| references.bib | Bibliography with verification status | New | n/a | none | none | (new file; three non-canonical entries verified against publisher records, dated) | n/a | No |
| README.md | Reproduction guide | Yes | n/a | none | none | Missing Windows commands, .env setup, validation and publishing steps | Rewritten to the full checklist | No |
| .env.example / .gitignore / requirements.txt / environment.yml / LICENSE | Environment and legal | Yes | n/a | none | none | .env machinery absent | Added; .env gitignored | No |
| .github/workflows/ci.yml | CI on synthetic fixtures only | New | Yes | none | none | (new file; no live downloads in CI by design) | n/a | No |

## Methodological findings

**Sample period.** 2005 through 2024 stands. Frozen end date recommended and documented in config.py: a published report should describe a fixed, citable sample, and updating is a one-line change for anyone who wants a living version. The alternative (always-latest) was rejected because published coefficients that drift silently are worse than a dated study.

**Sample size correction.** The repository was previously described as 19 companies and 4 ETFs. The actual configured sample is 22 companies and 4 ETFs (oil 6, gas 5, coal 5, uranium and nuclear 6). All documentation now states 22 and 4.

**Monthly alignment.** Each series is resampled independently to calendar month-end using the last available observation within the month. A month with no observations remains missing and is never forward-filled. Differences in trading calendars therefore require no special-casing.

**WTI labeling.** CL=F and BZ=F are continuous front-month futures chains and are now labelled as such everywhere, with roll effects documented; the FRED series are spot cross-checks and are never called futures. Neither is mislabelled as the other.

**Standard errors.** Newey-West with 2 monthly lags is used in the primary specifications, with an R8 sensitivity block at 1, 2, and 3 lags so the choice is shown rather than asserted.

**Commodity controls.** Gas: Henry Hub futures. Coal and uranium: manual CSVs at native frequency, never interpolated, with the omission flagged when absent. The Sprott Physical Uranium Trust is collected as a clearly labelled traded-vehicle proxy and is never presented as a commodity price. Sector ETFs are never used as commodity series. Regulated nuclear utilities are excluded deliberately rather than forced into the miner portfolio.
