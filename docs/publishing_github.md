# Publishing to GitHub

Everything needed to publish, present, and release the repository at https://github.com/connorgilmour98-maker/energy-oil-price-regression.

## Before anything else

Work through `docs/pre_publication_checklist.md` and run:

```bash
python -m src.validate_publication
```

Publication validation must pass. It fails on unresolved result markers, missing outputs, failing tests, or a `.env` in the tree, and each of those is a real reason not to publish yet.

## Create the empty repository

On github.com, signed in as `connorgilmour98-maker`: New repository, name `energy-oil-price-regression`, Public, and create it EMPTY (no README, no license, no .gitignore; the project already has all three). If you already created it with a README, see the troubleshooting entry below.

## Publish

From the project root:

```bash
git init
git add .
git status
```

Read the `git status` output. Confirm `.env` is absent, `data/raw/` shows only `.gitkeep` (raw CSVs are gitignored), and nothing unexpected is staged. Then:

```bash
git commit -m "Initial publication of Crude Sensitivity research project"
git branch -M main
git remote add origin https://github.com/connorgilmour98-maker/energy-oil-price-regression.git
git push -u origin main
```

If you deliberately want the generated figures and result tables published (recommended once the empirical run is reviewed), remove the corresponding lines from `.gitignore` before `git add .`, since outputs are ignored by default.

## Troubleshooting

**git is not recognized.** Git is not installed or not on PATH. Install from git-scm.com and reopen the terminal (Windows: see docs/windows_setup.md).

**"Reinitialized existing Git repository."** A `.git` folder already exists. Harmless; skip `git init` and continue.

**"remote origin already exists."** Point it at the right URL instead of adding:

```bash
git remote set-url origin https://github.com/connorgilmour98-maker/energy-oil-price-regression.git
```

**Push rejected because the remote contains work (for example a README created on GitHub).** Pull the remote commit underneath yours, then push:

```bash
git pull --rebase origin main
git push -u origin main
```

If the rebase reports a conflict in README.md, open the file, keep the version you want, then `git add README.md` and `git rebase --continue`.

**Authentication fails / GitHub asks for a password.** GitHub no longer accepts account passwords over HTTPS. Create a personal access token (github.com, Settings, Developer settings, Personal access tokens, fine-grained, scoped to this repository with contents read and write), and paste the token when prompted for a password. Alternatively install GitHub CLI and run `gh auth login`.

**Wrong account is authenticated.** Check with `gh auth status` or push and read the rejection message. Clear stored credentials (Windows: Credential Manager, remove github.com entries; macOS: Keychain Access) and authenticate as `connorgilmour98-maker`.

**A file is too large (over 100 MB).** Almost certainly a raw data file that should not be committed. Confirm `.gitignore` covers it, then untrack it:

```bash
git rm --cached path/to/big_file.csv
git commit -m "Remove oversized data file from tracking"
```

**You accidentally committed `.env`.** Treat the key as exposed. First untrack and recommit:

```bash
git rm --cached .env
git commit -m "Remove .env from tracking"
```

If the commit was already pushed, rotate the FRED key at fred.stlouisfed.org immediately (this is the step that actually protects you), then rewrite history so the file is not in past commits. History rewriting plus force-push is genuinely necessary here and only here: it changes public history, so anyone who cloned in the meantime must re-clone. For a repository published minutes ago that cost is zero.

```bash
git filter-repo --invert-paths --path .env
git push --force origin main
```

(`pip install git-filter-repo` if absent.) Outside this secret-exposure case, do not force-push published branches.

## Repository presentation

**Description (About box).** "Measuring how sensitively oil, natural gas, coal, and uranium producer equities respond to crude oil prices, before and after commodity and market controls. Monthly North American data, 2005-2024, full reproducible pipeline."

**Topics.** `energy`, `oil`, `econometrics`, `finance`, `regression-analysis`, `python`, `statsmodels`, `reproducible-research`, `commodities`, `equity-research`

**Social preview description.** "Do coal and uranium stocks actually move with oil? A reproducible monthly regression study of four energy segments, 2005-2024."

**Website field.** Leave blank or link the rendered report file.

## Citation

Add this to the About section or keep it in the README:

> Gilmour, C. (2026). Crude Sensitivity: Oil-Price Sensitivity of Energy-Producer Equities Before and After Commodity and Market Controls. GitHub repository, https://github.com/connorgilmour98-maker/energy-oil-price-regression

## First release

After the empirical run is complete, reviewed, and validation passes:

```bash
git tag -a v1.0.0 -m "First complete release"
git push origin v1.0.0
```

Then on GitHub: Releases, Draft a new release, choose tag `v1.0.0`.

**Release title.** "v1.0.0: Crude Sensitivity, first complete release"

**Release description.** "First full release of the Crude Sensitivity research project: complete data pipeline (Yahoo Finance and FRED), models M1 through M8 with Newey-West inference, seven robustness families, 22-test suite with an end-to-end integration test, and the finalized report. Sample: 22 companies and 4 ETFs across oil, natural gas, coal, and uranium segments, monthly, 2005-2024. See README for one-command reproduction."

Use `v1.0.x` for corrections that do not change results, `v1.1.0` for extended samples or added models.

## Licensing note

The MIT license in this repository covers the CODE. The written report and figures are the author's original text and charts; MIT permits their reuse too, and if you prefer the prose to carry attribution requirements, add a line to the README stating the report text is CC BY 4.0 while code remains MIT. The underlying MARKET DATA are not redistributed at all: the repository ships no Yahoo Finance or FRED observations, only the pipeline that retrieves them under each provider's own terms, which is why `data/raw/` is gitignored. Manual coal and uranium CSVs you create from EIA or Cameco pages are for your own analysis; do not commit them unless you have confirmed the source permits redistribution.
