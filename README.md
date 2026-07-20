# Crude Sensitivity

**How sensitive are publicly traded energy-sector equities to changes in crude oil prices, and does this sensitivity remain after accounting for each segment's underlying commodity price and broader market returns?**

Author: **Connor Gilmour** · Monthly North American data, 2005 to 2024 · Python, statsmodels

## Motivation

Energy equities trade as one sector while the producers inside it sell four different fuels. Whether the market prices them as one thing or four is measurable, and the answer matters to anyone using energy equities for commodity exposure or diversification: buying uranium miners as an oil play, or assuming coal stocks diversify oil risk, is a beta assumption this project tests directly.

## Methodology summary

Monthly month-end log returns from daily adjusted closes. Eight nested and companion models per segment: M1 baseline oil regression, M2 adds the market, M3 adds each segment's own commodity price (the specification the research question turns on), M4 adds rates, volatility, and FX for Canadian names, M5 splits positive and negative oil months, M6 adds lags, M7 estimates rolling betas, M8 interacts oil with crisis-regime dummies. Newey-West standard errors throughout, with the lag setting itself sensitivity-tested. Seven robustness blocks (Brent, winsorized, extreme-month exclusion, subperiods, country benchmarks, ETFs, and lag lengths). Full model definitions in [`report/research_report.md`](report/research_report.md); reading guidance for every statistic in [`docs/interpretation_guide.md`](docs/interpretation_guide.md).

## Security sample

Twenty-two companies and four ETFs across oil, natural gas, coal, and uranium or nuclear energy, on US and Canadian exchanges, with subsegment labels (integrated versus upstream, thermal versus metallurgical, miner versus developer versus fuel cycle versus equipment). The full classification table with listing caveats is in the report's Sample Selection section and [`data/data_dictionary.md`](data/data_dictionary.md). Coal has no ETF (KOL liquidated 2020) and carries a documented survivorship discontinuity from the 2016 bankruptcy wave. Regulated nuclear utilities are deliberately excluded, with the rationale stated in the report.

## Data sources

Yahoo Finance via `yfinance` (equities, continuous front-month futures CL=F / BZ=F / NG=F, indices, FX) and FRED via `pandas-datareader` or `fredapi` (spot oil and gas, yields, USD/CAD). Coal and uranium commodity prices enter through separately documented historical CSVs documented in the data dictionary. Every retrieval is logged to `data/raw/retrieval_log.json`. No raw market data are committed; the pipeline regenerates them under each provider's own terms.

## Repository structure

```
energy-oil-price-regression/
├── README.md · LICENSE · requirements.txt · environment.yml · Makefile
├── run_pipeline.py            one-command pipeline
├── .env.example               FRED key template (optional; .env is gitignored)
├── .github/workflows/ci.yml   tests + structure validation, synthetic only
├── references.bib             bibliography with per-entry verification notes
├── data/
│   ├── raw/                   created by the pipeline, gitignored
│   ├── processed/             created by the pipeline, gitignored
│   └── data_dictionary.md
├── notebooks/                 01 collection · 02 cleaning · 03 EDA
│                              04 regressions · 05 rolling and robustness
├── src/
│   ├── config.py              every ticker, date, source, and setting
│   ├── data_collection.py     cached downloads, hard fail on critical series
│   ├── data_cleaning.py       month-end alignment, log returns, d_rate_10y
│   ├── data_validation.py     coverage and gap audit, hard fail when unusable
│   ├── portfolio_construction.py
│   ├── regression_models.py   M1-M8, self-describing exports
│   ├── run_analysis.py        full production suite incl. robustness
│   ├── diagnostics.py
│   ├── visualizations.py      figures 01-10
│   ├── generate_report_assets.py
│   ├── interpretation.py      structured summary + reviewed-draft wording
│   └── validate_publication.py
├── outputs/                   figures/ · tables/ · model_results/
├── report/                    research_report.md · technical_appendix.md
├── docs/                      repository_audit.md · interpretation_guide.md
│                              windows_setup.md · publishing_github.md
│                              pre_publication_checklist.md
└── tests/                     22 synthetic tests + integration test
```

## Requirements

Python 3.10 or newer (3.11 recommended and used in CI). Internet access for the data-collection step only; everything else, including the full test suite, runs offline.

## Installation

Unix-style shell (macOS, Linux, WSL):

```bash
git clone https://github.com/connorgilmour98-maker/energy-oil-price-regression.git
cd energy-oil-price-regression
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Windows PowerShell:

```powershell
git clone https://github.com/connorgilmour98-maker/energy-oil-price-regression.git
cd energy-oil-price-regression
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell refuses to activate the environment, allow scripts for the current session only: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process`, then activate again. Full Windows walkthrough, including Git and Python installation: [`docs/windows_setup.md`](docs/windows_setup.md).

Conda alternative: `conda env create -f environment.yml && conda activate energy-oil`.

## API key setup (optional)

The pipeline runs with no key. To use a FRED key: copy `.env.example` to `.env` and fill in `FRED_API_KEY=...` (free keys at fred.stlouisfed.org). `.env` is gitignored; never commit it.

## Reproducing the analysis

One command, from the repository root, environment active:

```bash
pytest tests/ -v          # 1. verify the machinery, no internet needed
python run_pipeline.py    # 2. collect, clean, validate, estimate, chart
```

`run_pipeline.py --skip-download` reuses cached raw data; `--refresh` forces re-download. Equivalent step-by-step commands (identical on Windows PowerShell):

```bash
python -m src.data_collection
python -m src.data_cleaning
python -m src.data_validation
python -m src.run_analysis
python -m src.generate_report_assets
```

Each step stops with a specific error rather than continuing on empty data: the collection step exits non-zero if the oil or market benchmark fails, and the validation step exits non-zero on an unusable panel.

## Notebook execution order

After the pipeline (or instead of steps 4 and 5), run the notebooks top to bottom in order: `01_data_collection`, `02_data_cleaning`, `03_exploratory_analysis`, `04_regression_analysis`, `05_robustness_tests`. All core logic lives in `src/`; the notebooks demonstrate and explain it. Launch with `jupyter notebook` from the repository root.

## Tests

```bash
pytest tests/ -v
```

Twenty-two tests verify the production functions against synthetic data with known coefficients (recovery of oil, market, and commodity betas, intercepts, Newey-West selection, lag and asymmetric-split construction, portfolio weighting with missing data and lagged cap weights, yield differencing) plus an end-to-end integration test running raw CSVs through cleaning, portfolios, regression, and export. Synthetic tests prove the machinery operates correctly; they do not validate the empirical market data, which is the data-validation step's job at run time.

## Output locations

Figures: `outputs/figures/` (01 oil history, 02 indexed performance, 03 scatters, 05 beta comparison, 06 rolling betas, 08 correlation heatmap, 09 residual diagnostics, 10 regime performance). Regression tables: `outputs/model_results/` (`segment_regressions.csv`, `company_regressions.csv`, `robustness_all.csv`, rolling betas, diagnostics, VIFs), all self-describing with sample window, SE method, and benchmark columns. Summary tables: `outputs/tables/` including `interpretation_summary.csv` and `draft_interpretation.md` (machine-drafted wording that requires manual review before any of it enters the report).

## Publication validation

```bash
python -m src.validate_publication
```

Fails while the report contains unresolved `[RESULT PENDING]` markers, required outputs are missing, tests fail, or a `.env` exists in the tree. CI runs a structure-only variant that never touches live market data. Before pushing, work through [`docs/pre_publication_checklist.md`](docs/pre_publication_checklist.md); publishing commands and troubleshooting are in [`docs/publishing_github.md`](docs/publishing_github.md).

## Troubleshooting

**Collection fails for every symbol.** No internet, or the network blocks finance.yahoo.com. Run the collection step on an unrestricted connection, copy `data/raw/` over, and continue with `python run_pipeline.py --skip-download`.

**One ticker fails.** Read its entry in `data/raw/retrieval_log.json`; delisted or renamed symbols log a specific message, the run continues, and re-running retries only what is missing.

**FRED fails.** The datareader path needs no key; if FRED changed a series ID the error names it, and every series can be downloaded manually from fred.stlouisfed.org as `data/raw/fred_<name>.csv`.

**`ModuleNotFoundError: src`.** Run module commands from the repository root, and run notebooks from the `notebooks/` folder (they add the root to the path themselves).

**Windows problems.** See the dedicated section at the end of `docs/windows_setup.md`.

## Known data limitations

Regression measures historical association, not causation, and a single oil-return regressor mixes supply and demand shocks (Kilian 2009). Coal carries severe survivorship bias around the 2016 bankruptcy wave. Segment boundaries are imperfect (integrateds refine, gas producers sell liquids). Several names list mid-sample. Coal and uranium commodity controls rely on manual, coarser-frequency data, so the commodity-adjusted model is weakest exactly where it is most interesting. CL=F and BZ=F are continuous futures chains whose returns embed roll effects; FRED spot series are retained as cross-checks. Full discussion in the report's Limitations section.

## Citation

> Gilmour, C. (2026). *Crude Sensitivity: Oil-Price Sensitivity of Energy-Producer Equities Before and After Commodity and Market Controls.* GitHub repository: https://github.com/connorgilmour98-maker/energy-oil-price-regression

## License

MIT for the code (see [LICENSE](LICENSE)). The report text and figures are the author's original work; no third-party market data are redistributed in this repository. Licensing detail, including how to add a separate license for the prose if preferred, is in `docs/publishing_github.md`.

## Disclaimer

This project is for educational and research purposes only. Nothing in it constitutes investment advice, a recommendation, or an offer to buy or sell any security. Historical relationships documented here are in-sample estimates over a specific period and carry no implication for future performance.
