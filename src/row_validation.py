import pandas as pd
from pathlib import Path

# Project folders
DATA_FOLDER = Path("Data/BTT_turmeric_book_Dec25_Nov26")
REPORT_FOLDER = Path("reports")
REPORT_FOLDER.mkdir(exist_ok=True)

all_data = []

# Read all monthly CSV files
for file in sorted(DATA_FOLDER.glob("*.csv")):
    df = pd.read_csv(file)
    df["SOURCE_FILE"] = file.name
    all_data.append(df)

if not all_data:
    raise FileNotFoundError("No CSV files found in the Data folder.")

combined_df = pd.concat(all_data, ignore_index=True)

# Keep original row information
combined_df.insert(0, "ROW_ID", range(1, len(combined_df) + 1))

# Validation flags
combined_df["VALIDATION_ISSUES"] = ""
combined_df["STATUS"] = "LOADED"

def add_issue(condition, message):
    combined_df.loc[condition, "VALIDATION_ISSUES"] += message + "; "

# 1. Missing transaction number
add_issue(
    combined_df["TXN_NO"].isna() | (combined_df["TXN_NO"].astype(str).str.strip() == ""),
    "MISSING_TXN_NO"
)

# 2. Invalid transaction date
parsed_dates = pd.to_datetime(
    combined_df["TXN_DATE"],
    errors="coerce",
    dayfirst=True,
    format="mixed"
)

add_issue(parsed_dates.isna(), "INVALID_TXN_DATE")

# 3. Invalid quantity
add_issue(
    combined_df["QTY"].isna() | (combined_df["QTY"] <= 0),
    "INVALID_QTY"
)

# 4. Invalid rate
add_issue(
    combined_df["RATE"].isna() | (combined_df["RATE"] <= 0),
    "INVALID_RATE"
)

# 5. Invalid amount
add_issue(
    combined_df["AMOUNT"].isna() | (combined_df["AMOUNT"] <= 0),
    "INVALID_AMOUNT"
)

# 6. Unknown transaction type (flag for review, do not guess)
valid_types = ["PURCHASE", "KHARID", "PUR", "SALE", "DESP"]
add_issue(
    ~combined_df["TYPE"].astype(str).str.strip().str.upper().isin(valid_types),
    "UNKNOWN_TYPE_REVIEW"
)

# 7. Unknown unit (flag for review)
valid_units = ["BAG", "BAGS", "KG", "KGS", "QTL", "QUINTAL", "QUINTALS"]
add_issue(
    ~combined_df["UNIT"].astype(str).str.strip().str.upper().isin(valid_units),
    "UNKNOWN_UNIT_REVIEW"
)

# 8. Exact duplicate detection (SOURCE_FILE excluded)
original_columns = [
    col for col in combined_df.columns
    if col not in ["SOURCE_FILE", "ROW_ID", "VALIDATION_ISSUES", "STATUS"]
]

duplicate_mask = combined_df.duplicated(
    subset=original_columns,
    keep="first"
)

combined_df.loc[duplicate_mask, "STATUS"] = "SET_ASIDE"
combined_df.loc[duplicate_mask, "VALIDATION_ISSUES"] += "EXACT_DUPLICATE_EXTRA_COPY; "

# 9. Rows needing review
# Keep rows loaded until client confirmation.
# Record review reasons without creating an extra status.

review_mask = combined_df["VALIDATION_ISSUES"].str.contains(
    "REVIEW", na=False
)

combined_df.loc[
    review_mask & (combined_df["STATUS"] != "SET_ASIDE"),
    "STATUS"
] = "LOADED"

# 10. Save detailed validation report
output_file = REPORT_FOLDER / "row_validation_audit.csv"
combined_df.to_csv(output_file, index=False)

# Summary
print("\n========== ROW VALIDATION SUMMARY ==========")
print("Total rows:", len(combined_df))
print("\nStatus counts:")
print(combined_df["STATUS"].value_counts(dropna=False))

print("\nValidation issues:")
print(combined_df["VALIDATION_ISSUES"].value_counts())

print("\nReport saved at:", output_file)

print("\n========== MONTHLY ROW ACCOUNTING ==========")

monthly_summary = combined_df.groupby("SOURCE_FILE").agg(
    TOTAL_ROWS=("ROW_ID", "count"),
    LOADED=("STATUS", lambda x: (x == "LOADED").sum()),
    SET_ASIDE=("STATUS", lambda x: (x == "SET_ASIDE").sum())
).reset_index()

print(monthly_summary)

monthly_summary.to_csv(
    REPORT_FOLDER / "monthly_row_accounting.csv",
    index=False
)

print("\nMonthly accounting report saved successfully.")

# Separate exact duplicate investigation report

exact_duplicates = combined_df[
    combined_df.duplicated(
        subset=original_columns,
        keep=False
    )
].copy()

exact_duplicates.to_csv(
    REPORT_FOLDER / "exact_duplicate_groups.csv",
    index=False
)

print("\nExact duplicate group rows:", len(exact_duplicates))
print("Exact duplicate report saved successfully.")

# Duplicate transaction summary

duplicate_summary = (
    exact_duplicates.groupby("TXN_NO")
    .agg(
        TOTAL_OCCURRENCES=("TXN_NO", "size"),
        SOURCE_FILE=("SOURCE_FILE", "first"),
        TRANSACTION_DATE=("TXN_DATE", "first"),
        QUANTITY=("QTY", "first"),
        UNIT=("UNIT", "first"),
        AMOUNT=("AMOUNT", "first")
    )
    .reset_index()
)

duplicate_summary["EXTRA_COPIES"] = (
    duplicate_summary["TOTAL_OCCURRENCES"] - 1
)

duplicate_summary.to_csv(
    REPORT_FOLDER / "duplicate_summary.csv",
    index=False
)

print("\nDuplicate transaction summary created.")
print("Duplicate transaction groups:", len(duplicate_summary))
print("Total extra copies:", duplicate_summary["EXTRA_COPIES"].sum())

# Repeated transaction numbers with different quantities

repeated_txn = combined_df[
    combined_df["TXN_NO"].duplicated(keep=False)
].copy()

txn_summary = repeated_txn.groupby("TXN_NO").agg(
    ROW_COUNT=("TXN_NO", "size"),
    DIFFERENT_QTY=("QTY", "nunique"),
    DIFFERENT_RATE=("RATE", "nunique"),
    DIFFERENT_AMOUNT=("AMOUNT", "nunique")
).reset_index()

different_qty_ids = txn_summary.loc[
    txn_summary["DIFFERENT_QTY"] > 1,
    "TXN_NO"
]

quantity_review = repeated_txn[
    repeated_txn["TXN_NO"].isin(different_qty_ids)
].copy()

quantity_review.to_csv(
    REPORT_FOLDER / "quantity_difference_review.csv",
    index=False
)

print(
    "\nRepeated transaction numbers with different quantities:",
    quantity_review["TXN_NO"].nunique()
)

print("Quantity difference review report saved.")

# Possible test/demo record investigation

test_pattern = r"test|demo"

test_mask = (
    combined_df["PARTY_NAME"]
    .astype(str)
    .str.contains(test_pattern, case=False, na=False)
)

test_records = combined_df[test_mask].copy()

test_records.to_csv(
    REPORT_FOLDER / "possible_test_records.csv",
    index=False
)

print("\nPossible test/demo records:", len(test_records))
print("Unique transaction numbers:",
      test_records["TXN_NO"].nunique())

print("Possible test records report saved.")

# Test/demo record review classification

test_records["REVIEW_REASON"] = (
    "PARTY_NAME contains TEST or DEMO"
)

test_records["RECOMMENDED_ACTION"] = (
    "CLIENT_CONFIRMATION_REQUIRED"
)

test_records.to_csv(
    REPORT_FOLDER / "test_record_review.csv",
    index=False
)

print("\nTest record review report created.")
print("Total records:", len(test_records))
print("Client confirmation required before exclusion.")

# ==========================================
# CONSOLIDATED DATA QUALITY SUMMARY
# ==========================================

summary_data = [
    {
        "CHECK": "Monthly CSV files processed",
        "RESULT": len(list(DATA_FOLDER.glob("*.csv"))),
        "STATUS": "COMPLETED"
    },
    {
        "CHECK": "Total source rows",
        "RESULT": len(combined_df),
        "STATUS": "COMPLETED"
    },
    {
        "CHECK": "Loaded rows",
        "RESULT": (combined_df["STATUS"] == "LOADED").sum(),
        "STATUS": "PRELIMINARY"
    },
    {
        "CHECK": "Exact duplicate extra copies",
        "RESULT": duplicate_mask.sum(),
        "STATUS": "IDENTIFIED"
    },
    {
        "CHECK": "Exact duplicate groups",
        "RESULT": len(duplicate_summary),
        "STATUS": "IDENTIFIED"
    },
    {
        "CHECK": "Rows involved in duplicate groups",
        "RESULT": len(exact_duplicates),
        "STATUS": "IDENTIFIED"
    },
    {
        "CHECK": "Repeated transaction numbers",
        "RESULT": len(txn_summary),
        "STATUS": "REVIEW REQUIRED"
    },
    {
        "CHECK": "Transaction numbers with different quantities",
        "RESULT": quantity_review["TXN_NO"].nunique(),
        "STATUS": "REVIEW REQUIRED"
    },
    {
        "CHECK": "Possible test/demo records",
        "RESULT": len(test_records),
        "STATUS": "CLIENT CONFIRMATION REQUIRED"
    },
    {
        "CHECK": "Rows set aside as exact duplicate extra copies",
        "RESULT": (combined_df["STATUS"] == "SET_ASIDE").sum(),
        "STATUS": "PRELIMINARY"
    }
]

quality_summary = pd.DataFrame(summary_data)

quality_summary.to_csv(
    REPORT_FOLDER / "data_quality_summary.csv",
    index=False
)

print("\n========== DATA QUALITY SUMMARY ==========")
print(quality_summary.to_string(index=False))

print("\nData quality summary saved successfully.")