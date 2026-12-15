# HarvestIQ Phase 1

Data Foundation and Market Analytics for Bhavani Turmeric Traders.

## Week 1 setup

Requires Python 3.11 or newer and Git. Run these commands from the repository root in PowerShell.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m ensurepip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "import duckdb, polars, pandas, pandera; print('HarvestIQ imports OK')"
```

The virtual environment and raw and processed data are excluded from Git. Keep client source files out of the public repository.

## Market comparison rules

Compare like-for-like turmeric lots using form (finger or bulb), finish (polished or unpolished), and crop age (new or old). Where a matching bulb price is unavailable, use 88% of the matching finger price. Holding costs are INR 90 per quintal per month.

