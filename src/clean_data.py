"""
Step 2: Clean the raw data with pandas.

Every fix is printed so you can describe your cleaning process in an
interview and in the README. Cleaning decisions:
  - drop exact duplicates
  - standardise category text (strip spaces, title case)
  - parse mixed date formats
  - drop rows with quantity <= 0 (impossible orders)
  - fill missing region from the city -> region mapping (not a guess)
  - fill missing segment with "Unknown" (keeps the row, stays honest)
  - add analysis columns: year, month, year_month, profit_margin
"""

import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw_ecommerce_sales.csv"
CLEAN_PATH = ROOT / "data" / "clean_ecommerce_sales.csv"

CITY_TO_REGION = {
    "Delhi": "North", "Jaipur": "North", "Lucknow": "North",
    "Mumbai": "West", "Pune": "West", "Ahmedabad": "West",
    "Bengaluru": "South", "Chennai": "South", "Hyderabad": "South",
    "Kolkata": "East", "Patna": "East", "Guwahati": "East",
    "Indore": "Central", "Bhopal": "Central", "Nagpur": "Central",
}


def main() -> pd.DataFrame:
    df = pd.read_csv(RAW_PATH)
    print(f"Raw rows: {len(df):,}")

    before = len(df)
    df = df.drop_duplicates()
    print(f"Removed exact duplicate rows: {before - len(df)}")

    # Some duplicated orders were later edited (missing values, reformatted
    # dates), so they are no longer exact duplicates. order_id is the
    # primary key, so keep one row per order_id.
    before = len(df)
    df = df.drop_duplicates(subset="order_id", keep="first")
    print(f"Removed duplicate order_ids: {before - len(df)}")

    df["category"] = df["category"].astype(str).str.strip().str.title()
    # .title() turns "Home & Kitchen" fine, but keep "&" spacing consistent
    df["category"] = df["category"].replace({"Home & Kitchen": "Home & Kitchen"})

    # dayfirst=True handles the DD/MM/YYYY rows; ISO rows still parse correctly
    df["order_date"] = pd.to_datetime(df["order_date"], dayfirst=True, format="mixed")

    before = len(df)
    df = df[df["quantity"] > 0]
    print(f"Removed rows with quantity <= 0: {before - len(df)}")

    missing_region = df["region"].isna().sum()
    df["region"] = df["region"].fillna(df["city"].map(CITY_TO_REGION))
    print(f"Filled missing regions from city mapping: {missing_region}")

    missing_segment = df["customer_segment"].isna().sum()
    df["customer_segment"] = df["customer_segment"].fillna("Unknown")
    print(f"Filled missing segments with 'Unknown': {missing_segment}")

    df["year"] = df["order_date"].dt.year
    df["month"] = df["order_date"].dt.month
    df["year_month"] = df["order_date"].dt.to_period("M").astype(str)
    df["profit_margin"] = (df["profit"] / df["sales"]).round(4)

    df = df.sort_values("order_date").reset_index(drop=True)
    df.to_csv(CLEAN_PATH, index=False)
    print(f"Clean data written: {CLEAN_PATH}  ({len(df):,} rows)")
    print("\nMissing values remaining:\n", df.isna().sum()[df.isna().sum() > 0])
    return df


if __name__ == "__main__":
    main()
