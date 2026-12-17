
# HarvestIQ – Data Design Document

**Client:** Bhavani Turmeric Traders  
**Project:** Turmeric Trading Analytics  
**Prepared by:** HarvestIQ Project Team  
**Status:** Submitted for client review and approval  
**Date:** 17 December 2026

---

## 1. Purpose and Scope

This document describes the proposed data structure, data processing, validation checks, business measures, public market data source and project risks for HarvestIQ.

The system will analyse the client's twelve monthly day-book files from December 2025 to November 2026 and public turmeric market data.

The initial analysis will focus on purchase and sale price comparison, profit, stock holding and buyer payment delays.

No development beyond the first working data slice will proceed until written client approval is received.

## 2. Input Data Sources

### 2.1 Client Transaction Data

- Source: Twelve monthly day-book exports provided under Client Documents.
- Period: December 2025 to November 2026.
- Expected transaction rows: 2,476.
- Important fields: Transaction number, date, transaction type, party, variety, grade, quantity, unit, rate, crop year and curcumin information.

The original files will be preserved without manual editing.

### 2.2 Public Market Data

- Primary source: Government of India's Agmarknet.
- Alternative access: Variety-wise Daily Market Prices on data.gov.in.
- Markets: Erode and Nizamabad.
- Data required: Daily modal prices and arrivals.
- Period: 1 December 2025 to the latest available date within the project period.

The source, download date, retrieval details and missing market dates will be recorded. Public data will not be manually modified.

## 3. Proposed Data Tables

The following tables will be created using documented transformations and SQL.

### 3.1 Transactions Table

**Purpose:** Stores cleaned purchase and sale records.

Proposed fields:
- Transaction ID
- Transaction date
- Transaction type
- Farmer code or buyer code
- Variety (Finger or Bulb)
- Grade (Polished or Unpolished)
- Crop year
- Quantity in quintals
- Rate per quintal
- Transaction value
- Curcumin value, where available
- Source file and row reference
- Row processing status

**Construction:** Built from the twelve monthly day-book files after date, type, variety, grade, quantity and rate standardisation.

### 3.2 Farmers Table

**Purpose:** Identifies farmers without exposing personal information.

Proposed fields:
- Farmer code
- Other approved non-personal attributes, if required

**Construction:** Farmer identities will be represented by codes. Names and mobile numbers will not appear in outputs.

### 3.3 Buyers Table

**Purpose:** Identifies buyers for sales and payment analysis.

Proposed fields:
- Buyer code
- Other approved non-personal attributes, if required

**Construction:** Buyer references will be standardised and linked to transactions using codes.

### 3.4 Markets Table

**Purpose:** Stores market reference information.

Proposed fields:
- Market ID
- Market name
- State
- Commodity

**Construction:** Created from the public market data reference values for Erode and Nizamabad.

### 3.5 Calendar Table

**Purpose:** Supports daily, monthly and weekly analysis.

Proposed fields:
- Date
- Day
- Month
- Month number
- Year
- Week
- Financial or crop-year reference, where applicable

**Construction:** Generated for the transaction and public market data date range.

### 3.6 Daily Public Prices Table

**Purpose:** Stores daily public turmeric prices and arrivals by market.

Proposed fields:
- Market ID
- Date
- Commodity
- Variety, where separately reported
- Minimum price
- Maximum price
- Modal price
- Arrivals
- Price unit
- Source
- Download date

**Construction:** Built from Agmarknet downloads. Public prices will be converted to the client's comparison unit before analysis.

### 3.7 Supporting Row Audit and Decision Records

A processing audit will record the source file, source row, processing status, correction applied and reason for setting aside a row.

A decision log will record assumptions, unresolved questions, decisions, dates and their impact.

These records support traceability and do not replace the required business tables.

## 4. Row Accounting and Data Processing

All twelve monthly files will be loaded as received.

Every source row must have exactly one recorded outcome:

1. **Loaded:** Row accepted without correction.
2. **Loaded with correction:** Row accepted after a documented transformation.
3. **Set aside:** Row excluded from analytical tables with a recorded reason.

The processing process will be:

1. Identify each input file and record its row count.
2. Load the original data without manually changing it.
3. Attach source file and source row references.
4. Standardise fields using documented rules.
5. Run validation checks.
6. Identify exact duplicates and test rows.
7. Record corrections and excluded rows with reasons.
8. Reconcile the counts for every monthly file.

**Reconciliation rule:**

Input rows = Loaded rows + Corrected rows + Set-aside rows.

Monthly counts and overall counts must reconcile to the original files. No row will be silently deleted or ignored.

## 5. Data Cleaning and Validation Checks

Validation will run every time the pipeline executes. A failed mandatory check will stop the run with a clear error message.

### 5.1 Transaction Checks

- Transaction dates must be valid and consistently formatted.
- Transaction types such as Purchase, Kharid, Sale and Desp will be standardised.
- Variety values such as Finger, Fngr, Viral, Bulb, Kizhangu, Root and Gatta will be mapped using documented rules.
- Grade values such as Polished, Pol, P, Unpolished, Raw and UP will be standardised.
- Missing or invalid required values will be reported.

### 5.2 Quantity and Rate Checks

- Quantities will be converted to quintals.
- One bag will be treated as 70 kg unless the record states otherwise.
- Rates below Rs. 300 will be treated as per kg, following the BRD rule.
- Rates will be converted to a per-quintal basis before comparison.
- Unclear units or values will be flagged rather than silently assumed.


### 5.3 Crop, Variety and Curcumin Checks

- Old crop means 2024–25.
- New crop means 2025–26.
- Polished and unpolished values will follow the records.
- Finger and bulb will be maintained as separate variety categories.
- Mixed finger and bulb lots will be classified as bulb, the lower grade.
- Unknown variety values will be flagged for review.
- Curcumin will be taken from the CURCUMIN column whenever it is populated.
- Remarks will be used as the curcumin source only when the CURCUMIN column is blank.
- Values such as "high" will be retained as unverified text and not converted into a numeric percentage without confirmation.


### 5.4 Duplicate and Privacy Checks

- Exact duplicate rows will be identified and set aside.
- Test rows will be identified and listed.
- Farmer names and mobile numbers will not appear in dashboards, reports, logs, screenshots or the GitHub repository.
- Raw client files will remain outside version control.

A data quality note will report every issue, its handling method and the number of affected rows.

## 6. Business Measures

Each measure will be defined once and calculated in one place to ensure consistent results.

### 6.1 Purchase Price Comparison

Calculate average purchase price per quintal by:
- Month
- Variety
- Grade
- Crop year

Compare the purchase rate with the Erode modal price on the same date.

### 6.2 Sale Price Analysis

Calculate average sale price per quintal by buyer, variety, grade and month.

### 6.3 Profit Analysis

Show the following separately:
- Purchase cost
- Selling value
- Transport expenses
- Other expenses

Profit will be calculated from recorded transaction values and expenses. Missing expense information will be identified rather than invented.

### 6.4 Buyer Payment Delay

Calculate the number of days between the sale date and payment date.

Use the payment dates and amounts recorded in the day books. Outstanding amounts will be counted from the sale date.

### 6.5 Stock Holding

Calculate month-end stock by variety and grade using purchases and sales.

The BRD specifies First In, First Out (FIFO) within each type for matching purchases and sales.

Old-crop stock will be shown separately.

### 6.6 Gain from Holding

Compare the sale value with the value of the stock at the Erode market price in the purchase month, less holding costs.

The BRD specifies:
- Holding cost: Rs. 90 per quintal per month.
- Polishing cost: Rs. 150 per quintal once, where applicable.

The holding period starts from the purchase month and ends in the sale month. The exact month-count convention and start-date assumption will be recorded in the decision log.


## 7. Public Market Price Comparison

Agmarknet will be the primary source for daily turmeric modal prices and arrivals for Erode and Nizamabad.

The comparison process will:

1. Retrieve daily public market data and record its source and download date.
2. Check missing dates and market records.
3. Convert public prices to rupees per quintal.
4. Tag every transaction and reference price as Finger or Bulb.
5. Compare finger transactions only with the Erode modal price for finger.
6. Calculate the bulb reference price as 88% of the Erode modal price for the same date.
7. Compare bulb transactions only with the bulb reference price.
8. Never compare a finger transaction with a bulb price or a bulb transaction with a finger price.

If separate finger and bulb prices are not published, the agreed Erode modal and 88% rule will be applied and disclosed in the analysis.

Missing public market dates will be reported and will not be silently filled.


## 8. Proposed Technology and Architecture

The project will use the technology specified in the BRD:

- Python 3.11 or later for processing.
- DuckDB for analytical queries.
- Parquet for stored datasets.
- Polars or pandas for data transformation.
- Pandera or Great Expectations for validation.
- Streamlit for the dashboard.
- Docker for reproducible execution.
- GitHub Actions for automated checks.

The pipeline will preserve raw inputs and rebuild outputs using documented code and rules.

A reviewer should be able to reproduce the outputs with one command.

Forecasting is outside Release 1.0 and is not part of this design.

## 9. Risks and Mitigation

| Risk | Proposed handling |
|---|---|
| Different date formats | Standardise and validate dates |
| Different quantity units | Convert to quintals using documented rules |
| Rate recorded per kg | Convert to per-quintal rates |
| Duplicate or test rows | Set aside and record reasons |
| Missing transaction values | Flag and report affected rows |
| Missing Agmarknet dates | Report gaps without silent filling |
| Finger and bulb not separately reported | Apply the client-confirmed comparison rule |
| Mixed finger and bulb lots | Record as unresolved until the classification rule is confirmed |
| Unknown crop-year values | Apply confirmed mapping or mark unknown |
| Conflicting curcumin values | Record the issue and follow the confirmed rule |
| Personal information exposure | Use codes and keep raw files outside Git |
| Unclear holding start date | Record the assumption in the decision log |


## 10. Decision Log

The following rules have been confirmed by the client, Karthikeyan S:

| No. | Decision | Confirmed rule |
|---|---|---|
| 1 | Mixed lots | Mixed finger and bulb lots are counted as bulb, the lower grade. |
| 2 | New crop | "New" means 2025–26. |
| 3 | Old crop | "Old" means 2024–25. |
| 4 | Curcumin priority | Use the CURCUMIN column first. Use remarks only when the column is blank. |
| 5 | Finger market comparison | Compare finger transactions with the Erode modal price. |
| 6 | Bulb market comparison | Compare bulb transactions with 88% of the Erode modal price. |
| 7 | Separate comparisons | Finger and bulb prices must remain separately tagged. Never compare one type against the other type's price. |

These decisions will be applied consistently in data cleaning, validation, price comparison and reporting.

The date and client confirmation for these decisions will be recorded in the project decision log.

## 11. First Working Slice and Approval Boundary

The first working slice is planned to demonstrate:

- Loading all twelve monthly files.
- Reconciling the input row counts.
- Recording corrections and set-aside reasons.
- Joining one month of public market prices.

The first working slice is planned for the test server by 22 December 2026, as specified in the BRD.

**No development beyond this first slice will proceed until written approval of this design document is received from the client.**

## 12. Approval

This document is submitted for review and written approval.

**For Bhavani Turmeric Traders**

Name: Karthikeyan S

Designation: Partner

Approval status: Pending

**For LogicVeda Technologies**

Name: Project Team Lead

Approval status: Pending
