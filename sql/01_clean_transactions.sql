-- Purpose: Build a clean transaction table from the raw HarvestIQ transaction data.
-- This file standardizes transaction fields and prepares data for analysis.

-- Read all monthly transaction CSV files and create a standardized clean table.

CREATE OR REPLACE TABLE clean_transactions AS
SELECT
    TRIM(TXN_NO) AS txn_no,
COALESCE(
    TRY_STRPTIME(TRIM(TXN_DATE), '%d-%m-%Y'),
    TRY_STRPTIME(TRIM(TXN_DATE), '%d/%m/%y'),
    TRY_STRPTIME(TRIM(TXN_DATE), '%d-%b-%y'),
    TRY_STRPTIME(TRIM(TXN_DATE), '%d-%B-%y'),
    TRY_STRPTIME(TRIM(TXN_DATE), '%Y-%m-%d')
)::DATE AS txn_date,
    UPPER(TRIM(TYPE)) AS txn_type,
    TRIM(PARTY_CODE) AS party_code,
    TRIM(VILLAGE) AS village,
    UPPER(TRIM(VARIETY)) AS variety,
    UPPER(TRIM(GRADE)) AS grade,
    TRY_CAST(QTY AS DOUBLE) AS quantity,
    UPPER(TRIM(UNIT)) AS unit,
    TRY_CAST(RATE AS DOUBLE) AS rate,
    TRY_CAST(AMOUNT AS DOUBLE) AS amount,
    TRIM(MARKET) AS market,
COALESCE(
    TRY_STRPTIME(TRIM(PAY_DATE), '%d-%m-%Y'),
    TRY_STRPTIME(TRIM(PAY_DATE), '%d/%m/%y'),
    TRY_STRPTIME(TRIM(PAY_DATE), '%d-%b-%y'),
    TRY_STRPTIME(TRIM(PAY_DATE), '%d-%B-%y'),
    TRY_STRPTIME(TRIM(PAY_DATE), '%Y-%m-%d')
)::DATE AS pay_date,
    TRIM(REMARKS) AS remarks,
    TRIM(CROP_YEAR) AS crop_year,
    TRY_CAST(CURCUMIN AS DOUBLE) AS curcumin
FROM read_csv(
    'D:/HarvestIQ/Data/BTT_turmeric_book_Dec25_Nov26/*.csv',
    union_by_name = TRUE,
    all_varchar = TRUE
)
WHERE TXN_NO IS NOT NULL
  AND TRIM(TXN_NO) != '';