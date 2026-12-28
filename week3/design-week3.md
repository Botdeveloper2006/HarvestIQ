# HarvestIQ | Week 3 | Client measures
Bhavani Turmeric Traders • December 2025 through November 2026 • Provisional

## Rebuild
Use Python 3.11+ and DuckDB (tested with 2.0.1). Run `python -m pip install duckdb`, then `python run.py ../raw` with twelve original BTT_book_*.csv files in ../raw. Run `python test.py` for an isolated synthetic March–October case. Keep results, market extracts and raw files private. Only publish code and reviewed documentation.

## Input and decisions
The temporary staging adapter uses the twelve supplied headers. Replace with the team's validated trades table once available. Exact repeats across all source fields and TEST party names are excluded. TXN_NO can recur, so use id within a build. Dates are day-first or ISO. Bags weigh 70 kg. Rates below 300 are per kg. Price × normalized quantity drives trade values. Retain AMOUNT and discrepancy for review. The recorded form takes precedence over a mixed remark. Viral means finger, Gatta, Root and Kizhangu mean bulb. P, Pol and Polished mean polished. Old is old, blank is unknown, and 25-26, 2025-26, 2026 and New are current. Blank buyer codes remain unassigned.

## SQL index
All tables are defined in measures.sql. run.py supplies FIFO allocations and the two external inputs. CSV filenames match table names.

|Requirement|Table and definition|
|---|---|
|Daily comparisons|comparisons joins date, form, finish and age to Erode. Gap = trade price minus modal INR/q. Positive means paid or received above market. Missing bulb uses 88% of matching finger. No interpolation.|
|R12|purchases uses quantity-weighted buy rate by month and type. Market averages and gaps use matched quantities only.|
|R13|sales uses quantity-weighted selling rate and matched gap by buyer, month and type.|
|R14|delays groups by sale month and buyer. Calendar days from TXN_DATE to PAY_DATE. Missing and negative intervals counted separately and excluded from mean and maximum.|
|R15|weekly totals observed Erode arrivals and averages daily mean modal prices in Monday weeks. Partial boundary weeks included.|
|R16, R18|stock rolls purchases less sales forward by form, finish and age. monthly combines ages for the client format. Opening balance assumed zero for movement analysis. Negative values indicate missing history.|
|R17 and margins|margins allocates sales in date and transaction order to earlier available purchases within form, finish and age. Gross = units × (sale rate − buy rate). Net subtracts polishing and holding. Holding gain instead compares sale rate with mean available Erode benchmark in purchase month, then deducts both costs. Polishing charged once at ₹150/q on polished sales. Unmatched units have no purchase basis.|
|Checks|audit reconciles files by status. excluded lists exceptions. coverage counts rows and identifies entirely empty columns.|

## Pending inputs
Place a normalized market.csv beside run.py with header `d,market,form,finish,age,modal,arrivals_q`. Use ISO dates, Erode or Nizamabad, lowercase type values, INR/q and nonduplicated arrivals in quintals per combination. Never repeat market totals across varieties. Preserve source, download date and gaps separately. Omit unavailable observations. Only Erode is used for client comparisons.

The client left ₹90/q/month open on 27 December. scenario_cost and scenario_gain use that rate and calendar month differences. Pass the approved daily ₹/kg rate as the second argument to run.py for the working calculation. Without it, holding_cost and dependent outputs stay NA. Do not infer a daily rate from the monthly scenario.
