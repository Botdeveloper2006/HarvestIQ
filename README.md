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


## Week 3 – DuckDB Clean Transaction Tables

### Purpose
Build a standardized transaction table from the 12 monthly client CSV files using DuckDB SQL.

### SQL file
- `sql/01_clean_transactions.sql`

### Build command
Run from the repository root after placing the authorized source CSV files in the expected local `Data` folder:

```powershell
python -c "import duckdb; c=duckdb.connect('harvestiq.duckdb'); c.execute(open('sql/01_clean_transactions.sql').read()); print(c.execute('SELECT COUNT(*) FROM clean_transactions').fetchone()); c.close()"
```

### Current validation results
- Total source rows: 2,476
- Clean table rows: 2,476
- Missing transaction dates after parsing: 0
- Missing payment dates: 204, also blank in the source files
- Invalid or non-positive quantity values: 0
- Invalid or non-positive rate values: 0
- Invalid or non-positive amount values: 0

### Data privacy
The clean table excludes `PARTY_NAME` and `MOBILE`. Raw client CSV files, generated reports, and local DuckDB database files must not be committed to Git.

### Pending clarification
- Confirm transaction type mappings such as `PUR`, `KHARID`, and `PURCHASE`.
- Confirm variety and grade mappings before standardizing category labels.
- Confirm bag-to-kg conversion before calculating comparable quantities.

### Important
The validation results describe the current source data and cleaning checks. They do not mean all business mappings have been approved.
