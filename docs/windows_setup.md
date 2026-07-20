# Windows Setup and Execution

Exact PowerShell commands from a fresh Windows machine to a completed run. Copy each block as written; replace `<USERNAME>` with your Windows user name.

## 1. Install Git and Python

Download and install Git from https://git-scm.com/download/win (defaults are fine) and Python 3.11 or newer from https://www.python.org/downloads/windows/. In the Python installer, tick "Add python.exe to PATH".

Verify both in a new PowerShell window (Start menu, type PowerShell, Enter):

```powershell
git --version
py --version
```

If `git` is not recognized, close and reopen PowerShell; if it still fails, sign out and back in so the PATH change takes effect.

## 2. Get the project and create the environment

```powershell
cd "C:\Users\<USERNAME>\Downloads"
git clone https://github.com/connorgilmour98-maker/energy-oil-price-regression.git
cd energy-oil-price-regression
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If activation fails with "running scripts is disabled on this system", allow signed scripts for THIS PowerShell session only, which changes nothing permanently:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\.venv\Scripts\Activate.ps1
```

Do not set a machine-wide execution policy; the process-scoped command above is sufficient and disappears when the window closes.

With the environment active (the prompt shows `(.venv)`):

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Optional FRED key

The pipeline works without a key. To use one:

```powershell
Copy-Item .env.example .env
notepad .env
```

Paste your key after `FRED_API_KEY=`, save, close. The `.env` file is gitignored and must never be committed.

## 4. Run

```powershell
pytest tests/ -v                       # 22 tests, no internet needed
python run_pipeline.py                 # full run, needs internet
```

Or step by step:

```powershell
python -m src.data_collection
python -m src.data_cleaning
python -m src.data_validation
python -m src.run_analysis
python -m src.generate_report_assets
```

## 5. Notebooks (optional, after the pipeline)

```powershell
pip install jupyter
jupyter notebook
```

Open the notebooks folder in the browser window that appears and run 01 through 05 in order, top to bottom.

## 6. Verify outputs

```powershell
dir outputs\figures
dir outputs\tables
dir outputs\model_results
python -m src.validate_publication
```

## 7. Deactivate when finished

```powershell
deactivate
```

## Common Windows problems

**pip installs but python cannot import.** Two Pythons are on the machine and the wrong one is active. Always work inside the activated `.venv`; the prompt prefix confirms it.

**Long path errors on clone.** Run `git config --system core.longpaths true` in an administrator PowerShell, or clone to a shorter path such as `C:\proj`.

**Firewall blocks downloads.** The collection step needs finance.yahoo.com and fred.stlouisfed.org. Corporate networks sometimes block these; run the collection step on an unrestricted connection, then copy `data/raw/` across and use `python run_pipeline.py --skip-download`.
