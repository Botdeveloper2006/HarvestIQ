
import pandas as pd
import glob
import os
import re

DATA_FOLDER = "data/raw"
REPORT_FOLDER = "reports"

EXPECTED_COLUMNS = [
    "TXN_NO", "TXN_DATE", "TYPE", "PARTY_CODE",
    "PARTY_NAME", "MOBILE", "VILLAGE", "VARIETY",
    "GRADE", "QTY", "UNIT", "RATE", "AMOUNT",
    "MARKET", "PAY_DATE", "REMARKS",
    "CROP_YEAR", "CURCUMIN"
]

REQUIRED_COLUMNS = [
    "TXN_NO", "TXN_DATE", "TYPE", "PARTY_NAME",
    "VARIETY", "GRADE", "QTY", "UNIT", "RATE", "AMOUNT"
]

ALLOWED_VALUES = {
    "TYPE": {"PUR", "PURCHASE", "KHARID", "DESP", "SALE"},
    "VARIETY": {
        "VIRAL", "BULB", "FINGER", "FNGR",
        "ROOT", "GATTA", "KIZHANGU"
    },
    "GRADE": {
        "POLISHED", "POL", "UNPOL", "P",
        "RAW", "UP", "UNPOLISHED"
    },
    "UNIT": {"BAGS", "QTL", "KG"},
    "CROP_YEAR": {"OLD", "NEW", "25-26", "2025-26", "2026"}
}

NUMERIC_COLUMNS = ["QTY", "RATE", "AMOUNT"]
DATE_COLUMNS = ["TXN_DATE", "PAY_DATE"]

# Text fields checked for possible test records.
TEST_CHECK_COLUMNS = [
    "TXN_NO", "TYPE", "PARTY_NAME", "VILLAGE",
    "VARIETY", "GRADE", "MARKET", "REMARKS"
]

TEST_PATTERN = r"\b(?:test|dummy|sample|demo)\b"

report = []
flagged_rows = []
total_rows = 0
total_files = 0


def add_result(file, column, check, status, count, note):
    report.append({
        "file": file,
        "column": column,
        "check": check,
        "status": status,
        "count": count,
        "note": note
    })


files = sorted(glob.glob(os.path.join(DATA_FOLDER, "*.csv")))

if not files:
    print("ERROR: No CSV files found in data/raw/")
    raise SystemExit(1)

print("=" * 65)
print("HARVESTIQ - DATA VALIDATION REPORT")
print("=" * 65)

for file in files:
    filename = os.path.basename(file)
    total_files += 1

    try:
        # Read values as text to preserve original recorded values.
        df = pd.read_csv(file, dtype=str)
    except Exception as error:
        print(f"\nFAILED TO READ: {filename}")
        print("Reason:", error)
        add_result(
            filename, "ALL", "File reading",
            "FAIL", 1, "Could not read CSV file"
        )
        continue

    rows = len(df)
    total_rows += rows

    print(f"\nFILE: {filename}")
    print("Rows:", rows)

    # 1. Header validation
    missing_headers = set(EXPECTED_COLUMNS) - set(df.columns)
    extra_headers = set(df.columns) - set(EXPECTED_COLUMNS)

    if not missing_headers and not extra_headers:
        add_result(
            filename, "ALL", "Column headers",
            "PASS", 0, "All expected columns present"
        )
    else:
        add_result(
            filename, "ALL", "Column headers",
            "FAIL",
            len(missing_headers) + len(extra_headers),
            f"Missing: {sorted(missing_headers)}; "
            f"Extra: {sorted(extra_headers)}"
        )

    if missing_headers:
        print("Missing headers:", sorted(missing_headers))
        print("Remaining checks skipped for this file.")
        continue

    # 2. Missing-value validation
    for col in EXPECTED_COLUMNS:
        missing_mask = (
            df[col].isna() |
            df[col].fillna("").astype(str).str.strip().eq("")
        )
        missing = int(missing_mask.sum())

        if col in REQUIRED_COLUMNS and missing:
            status = "FAIL"
            note = "Required values are missing"
        elif missing:
            status = "WARNING"
            note = "Optional values are missing"
        else:
            status = "PASS"
            note = "No missing values"

        add_result(
            filename, col, "Missing values",
            status, missing, note
        )

    # 3. Numeric validation
    for col in NUMERIC_COLUMNS:
        values = pd.to_numeric(df[col], errors="coerce")
        present = df[col].fillna("").astype(str).str.strip().ne("")

        invalid = int((present & values.isna()).sum())
        non_positive = int(
            (values.notna() & (values <= 0)).sum()
        )

        add_result(
            filename, col, "Numeric format",
            "FAIL" if invalid else "PASS",
            invalid, "Invalid numeric values"
        )

        add_result(
            filename, col, "Positive values",
            "FAIL" if non_positive else "PASS",
            non_positive, "Values must be greater than zero"
        )

    # 4. Date validation
    for col in DATE_COLUMNS:
        present = df[col].fillna("").astype(str).str.strip().ne("")

        dates = pd.to_datetime(
            df[col],
            format="mixed",
            dayfirst=True,
            errors="coerce"
        )

        invalid_mask = present & dates.isna()
        invalid = int(invalid_mask.sum())

        add_result(
            filename, col, "Date format",
            "FAIL" if invalid else "PASS",
            invalid, "Unrecognized date values"
        )

    # 5. Category validation
    for col, allowed in ALLOWED_VALUES.items():
        present = df[col].fillna("").astype(str).str.strip().ne("")
        values = df[col].fillna("").astype(str).str.strip().str.upper()

        unknown_mask = present & ~values.isin(allowed)
        unknown = int(unknown_mask.sum())

        add_result(
            filename, col, "Recognized categories",
            "WARNING" if unknown else "PASS",
            unknown, "Unrecognized category values; review required"
        )

    # 6. CURCUMIN validation
    curcumin = df["CURCUMIN"].fillna("").astype(str).str.strip()
    present = curcumin.ne("")

    numeric_curcumin = pd.to_numeric(
        curcumin.str.replace("%", "", regex=False),
        errors="coerce"
    )

    accepted_text = curcumin.str.lower().isin({"high"})
    invalid_mask = present & numeric_curcumin.isna() & ~accepted_text
    invalid_curcumin = int(invalid_mask.sum())

    add_result(
        filename, "CURCUMIN", "Numeric/qualitative values",
        "FAIL" if invalid_curcumin else "PASS",
        invalid_curcumin,
        "Accepts numeric values, percentages and 'high'"
    )

    # 7. Exact duplicate rows
    duplicate_mask = df.duplicated(keep="first")
    duplicate_count = int(duplicate_mask.sum())

    first_occurrence = {}

    for index, row in df.iterrows():
        row_key = tuple(row.fillna("").astype(str).tolist())
        csv_row_number = index + 2

        if row_key in first_occurrence:
            if duplicate_mask.iloc[index]:
                flagged_rows.append({
                    "file": filename,
                    "row_number": csv_row_number,
                    "reason": "Exact duplicate row",
                    "duplicate_of_row": first_occurrence[row_key]
                })
        else:
            first_occurrence[row_key] = csv_row_number

    add_result(
        filename, "ALL", "Exact duplicate rows",
        "WARNING" if duplicate_count else "PASS",
        duplicate_count, "Duplicate rows listed for review; not deleted"
    )

    # 8. Possible test rows
    available_test_columns = [
        col for col in TEST_CHECK_COLUMNS if col in df.columns
    ]

    test_mask = df[available_test_columns].fillna("").astype(str).apply(
        lambda column: column.str.contains(
            TEST_PATTERN, case=False, regex=True
        )
    ).any(axis=1)

    test_count = int(test_mask.sum())

    for index in df.index[test_mask]:
        flagged_rows.append({
            "file": filename,
            "row_number": index + 2,
            "reason": "Possible test record",
            "duplicate_of_row": ""
        })

    add_result(
        filename, "ALL", "Possible test rows",
        "WARNING" if test_count else "PASS",
        test_count, "Possible test rows listed for review; not deleted"
    )
    # Print validation results for every column on each load
    print("\nColumn validation results:")

    for result in report:
        if result["file"] == filename:
            print(
                f"Column: {result['column']} | "
                f"Check: {result['check']} | "
                f"Status: {result['status']} | "
                f"Count: {result['count']} | "
                f"Note: {result['note']}"
            )
    print("Validation checks completed.")


# 9. Save reports
os.makedirs(REPORT_FOLDER, exist_ok=True)

report_df = pd.DataFrame(report)
report_path = os.path.join(REPORT_FOLDER, "validation_summary.csv")
report_df.to_csv(report_path, index=False)

flagged_df = pd.DataFrame(
    flagged_rows,
    columns=["file", "row_number", "reason", "duplicate_of_row"]
)

flagged_path = os.path.join(REPORT_FOLDER, "flagged_rows.csv")
flagged_df.to_csv(flagged_path, index=False)

# 10. Final summary
print("\n" + "=" * 65)
print("VALIDATION COMPLETED")
print("=" * 65)

print("Files checked:", total_files)
print("Total rows checked:", total_rows)
print("PASS:", (report_df["status"] == "PASS").sum())
print("WARNING:", (report_df["status"] == "WARNING").sum())
print("FAIL:", (report_df["status"] == "FAIL").sum())
print("Flagged rows:", len(flagged_df))
print("Summary report:", report_path)
print("Flagged rows report:", flagged_path)

print("=" * 65)

if (report_df["status"] == "FAIL").any():
    print("VALIDATION FAILED. Review the FAIL results before proceeding.")
    raise SystemExit(1)
else:
    print("VALIDATION PASSED WITH ANY WARNINGS LISTED FOR REVIEW.")
