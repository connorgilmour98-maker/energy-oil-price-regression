# Pre-Publication Checklist

Work through every line before `git push`. `python -m src.validate_publication` automates the starred items; the rest are eyeball checks.

## Secrets and credentials

- [ ] * No `.env` file anywhere in the tree
- [ ] No API keys, tokens, or passwords in any file (`git grep -i "api_key\|token\|password"` returns only documentation)
- [ ] No credentials in notebook outputs or retrieval logs

## Data and licensing

- [ ] No raw Yahoo Finance or FRED data committed (`data/raw/` contains only `.gitkeep` and, if you created them, your manual CSVs)
- [ ] Manual coal and uranium CSVs excluded unless their source permits redistribution
- [ ] No file over 50 MB (`git ls-files -s` plus a size check, or let the push warn you)

## Results integrity

- [ ] * No `[RESULT PENDING ...]` markers remain in the report or appendix
- [ ] * No `[VERIFY ...]` citation placeholders remain
- [ ] * Required tables exist: segment_regressions.csv, robustness_all.csv, company_regressions.csv, data_validation_summary.csv, descriptive_stats.csv, interpretation_summary.csv
- [ ] * Required figures exist (01, 02, 05, 06, 08, 10)
- [ ] Every number in the report traces to a file in `outputs/`; nothing typed from memory
- [ ] Draft interpretation wording was manually reviewed before any of it entered the report
- [ ] No conclusion is stated as important solely because p < 0.05

## Code quality

- [ ] * `pytest tests/` passes (22 tests)
- [ ] Notebooks run top to bottom after a kernel restart
- [ ] No temporary or scratch notebooks committed
- [ ] No `__pycache__/`, `.pytest_cache/`, or `.ipynb_checkpoints/` directories (gitignored, but confirm `git status`)
- [ ] No OS junk (`.DS_Store`, `Thumbs.db`)
- [ ] No local absolute paths anywhere (`git grep "C:\\\\Users\|/home/"` returns only documentation examples)

## Content review

- [ ] No client names, account details, or employer-internal information anywhere, including notebook outputs
- [ ] No investment recommendations presented as research conclusions; the disclaimer is present in the README and report
- [ ] All links in README and docs resolve
- [ ] Citations in the report match `references.bib`, and each entry's verification note is accurate
- [ ] README commands were executed as written on a clean environment at least once

## Final sequence

- [ ] `python -m src.validate_publication` exits cleanly
- [ ] `git status` shows only files you intend to publish
- [ ] Push, then open the GitHub page and confirm the README renders, figures display (if committed), and no sensitive file slipped through
