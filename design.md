# Data flow

**Input files:** Twelve monthly day-book transaction exports (December 2025 to November 2026) and daily turmeric market price and arrivals data from Agmarknet for Erode and Nizamabad.

**Cleaning steps:** Standardise transaction dates, transaction types, turmeric varieties, grades, quantities and units; handle rate conversions, crop-year values and curcumin information; identify duplicates and test rows; validate and reconcile every row with a recorded correction or reason for setting it aside.

**Output tables:** Transactions, Farmers (code only), Buyers (code only), Markets, Calendar and Daily Public Prices by market.