"""
Step 1: Generate a realistic (synthetic) e-commerce dataset.

Why synthetic? It lets you practise the full workflow immediately, and the
data contains deliberate patterns (festive-season spikes, discount damage,
channel growth) plus deliberate mess (duplicates, missing values, mixed
date formats, inconsistent casing) so the cleaning step is real work.

In your portfolio, say clearly that the data is synthetic. Later you can
swap in a Kaggle dataset (Superstore / Olist) without changing the rest
of the pipeline, as long as the column names match.
"""

import numpy as np
import pandas as pd
from pathlib import Path

rng = np.random.default_rng(42)

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw_ecommerce_sales.csv"

# product: (category, base_price_inr, cost_ratio)  cost_ratio = cost / price
PRODUCTS = {
    "Smartphone": ("Electronics", 24999, 0.82),
    "Laptop": ("Electronics", 64999, 0.85),
    "Wireless Earbuds": ("Electronics", 2999, 0.68),
    "Smartwatch": ("Electronics", 8999, 0.72),
    "Bluetooth Speaker": ("Electronics", 3999, 0.70),
    "Running Shoes": ("Fashion", 3499, 0.58),
    "Denim Jacket": ("Fashion", 2799, 0.55),
    "Cotton T-Shirt": ("Fashion", 899, 0.50),
    "Handbag": ("Fashion", 4499, 0.52),
    "Sunglasses": ("Fashion", 1499, 0.45),
    "Air Fryer": ("Home & Kitchen", 7999, 0.66),
    "Mixer Grinder": ("Home & Kitchen", 4499, 0.62),
    "Non-Stick Cookware Set": ("Home & Kitchen", 3299, 0.60),
    "Bedsheet Set": ("Home & Kitchen", 1299, 0.48),
    "Desk Lamp": ("Home & Kitchen", 1199, 0.50),
    "Vitamin C Serum": ("Beauty", 699, 0.32),
    "Lipstick": ("Beauty", 499, 0.30),
    "Hair Dryer": ("Beauty", 1899, 0.55),
    "Perfume": ("Beauty", 2499, 0.38),
    "Moisturizer": ("Beauty", 449, 0.35),
    "Yoga Mat": ("Sports", 999, 0.45),
    "Dumbbell Set": ("Sports", 2499, 0.58),
    "Cricket Bat": ("Sports", 3999, 0.60),
    "Fitness Band": ("Sports", 1999, 0.62),
    "Backpack": ("Sports", 1799, 0.50),
}

CITIES = {  # city: region
    "Delhi": "North", "Jaipur": "North", "Lucknow": "North",
    "Mumbai": "West", "Pune": "West", "Ahmedabad": "West",
    "Bengaluru": "South", "Chennai": "South", "Hyderabad": "South",
    "Kolkata": "East", "Patna": "East", "Guwahati": "East",
    "Indore": "Central", "Bhopal": "Central", "Nagpur": "Central",
}
CITY_WEIGHTS = np.array([14, 6, 5, 15, 8, 7, 16, 9, 11, 9, 4, 3, 5, 4, 4], dtype=float)
CITY_WEIGHTS /= CITY_WEIGHTS.sum()

SEGMENTS = ["Consumer", "Corporate", "Home Office"]
SEGMENT_P = [0.68, 0.17, 0.15]
PAYMENTS = ["UPI", "Credit Card", "Debit Card", "Cash on Delivery", "Net Banking"]
PAYMENT_P = [0.46, 0.20, 0.14, 0.14, 0.06]

# Average discount by category: Fashion is discounted hardest, which is
# exactly what destroys its margin. This is a story your dashboard can tell.
DISCOUNT_MEAN = {
    "Electronics": 0.12, "Fashion": 0.32, "Home & Kitchen": 0.20,
    "Beauty": 0.15, "Sports": 0.18,
}


def main(n_orders: int = 9000) -> None:
    start = pd.Timestamp("2023-01-01")
    end = pd.Timestamp("2025-12-31")
    all_days = pd.date_range(start, end, freq="D")

    # Seasonal weights: festive spike in Oct-Nov, smaller bump in Dec,
    # dip in Feb; plus steady year-on-year growth.
    weights = np.ones(len(all_days))
    for i, d in enumerate(all_days):
        if d.month in (10, 11):
            weights[i] *= 1.9
        elif d.month == 12:
            weights[i] *= 1.35
        elif d.month == 2:
            weights[i] *= 0.8
        weights[i] *= 1 + 0.22 * (d.year - 2023)  # ~22% YoY growth
    weights /= weights.sum()

    order_dates = rng.choice(all_days, size=n_orders, p=weights)
    product_names = list(PRODUCTS)
    # Cheaper products sell more often.
    prices = np.array([PRODUCTS[p][1] for p in product_names], dtype=float)
    product_p = 1 / np.sqrt(prices)
    product_p /= product_p.sum()
    chosen = rng.choice(product_names, size=n_orders, p=product_p)

    cities = rng.choice(list(CITIES), size=n_orders, p=CITY_WEIGHTS)
    # Mobile App share grows over time; Marketplace slowly shrinks.
    years = pd.DatetimeIndex(order_dates).year.values
    app_p = np.where(years == 2023, 0.34, np.where(years == 2024, 0.44, 0.54))
    u = rng.random(n_orders)
    channels = np.where(u < app_p, "Mobile App",
                        np.where(u < app_p + 0.30, "Website", "Marketplace"))

    rows = []
    customer_pool = [f"CUST-{i:04d}" for i in range(1, 2601)]
    # A minority of customers order often (repeat buyers). Log-normal
    # weights give a realistic spread without one customer dominating.
    cust_weights = np.exp(rng.normal(0, 0.9, size=len(customer_pool)))
    cust_weights /= cust_weights.sum()
    customers = rng.choice(customer_pool, size=n_orders, p=cust_weights)

    for i in range(n_orders):
        product = chosen[i]
        category, base_price, cost_ratio = PRODUCTS[product]
        unit_price = round(base_price * rng.normal(1, 0.05), 2)
        quantity = int(rng.choice([1, 1, 1, 2, 2, 3, 4]))
        discount = float(np.clip(rng.normal(DISCOUNT_MEAN[category], 0.09), 0, 0.60))
        discount = round(discount, 2)
        sales = round(unit_price * quantity * (1 - discount), 2)
        cost = unit_price * cost_ratio * quantity
        shipping = 0 if sales > 999 else 79
        profit = round(sales - cost - shipping, 2)
        payment = rng.choice(PAYMENTS, p=PAYMENT_P)
        # COD orders are returned far more often.
        return_p = 0.16 if payment == "Cash on Delivery" else 0.05
        if category == "Fashion":
            return_p += 0.05
        returned = "Yes" if rng.random() < return_p else "No"

        rows.append({
            "order_id": f"ORD-{100001 + i}",
            "order_date": pd.Timestamp(order_dates[i]).strftime("%Y-%m-%d"),
            "customer_id": customers[i],
            "customer_segment": rng.choice(SEGMENTS, p=SEGMENT_P),
            "city": cities[i],
            "region": CITIES[cities[i]],
            "category": category,
            "product_name": product,
            "channel": channels[i],
            "payment_method": payment,
            "quantity": quantity,
            "unit_price": unit_price,
            "discount": discount,
            "sales": sales,
            "profit": profit,
            "returned": returned,
        })

    df = pd.DataFrame(rows)

    # ---- Inject realistic mess for the cleaning step ----
    # 1) Duplicate rows
    df = pd.concat([df, df.sample(90, random_state=1)], ignore_index=True)
    # 2) Missing regions and segments
    df.loc[df.sample(140, random_state=2).index, "region"] = np.nan
    df.loc[df.sample(90, random_state=3).index, "customer_segment"] = np.nan
    # 3) Inconsistent category casing / whitespace
    idx = df.sample(500, random_state=4).index
    df.loc[idx, "category"] = df.loc[idx, "category"].str.lower()
    idx = df.sample(250, random_state=5).index
    df.loc[idx, "category"] = " " + df.loc[idx, "category"] + " "
    # 4) Some dates in DD/MM/YYYY format
    idx = df.sample(700, random_state=6).index
    df.loc[idx, "order_date"] = pd.to_datetime(df.loc[idx, "order_date"]).dt.strftime("%d/%m/%Y")
    # 5) A few impossible quantities
    df.loc[df.sample(25, random_state=7).index, "quantity"] = 0

    df = df.sample(frac=1, random_state=8).reset_index(drop=True)  # shuffle
    RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(RAW_PATH, index=False)
    print(f"Raw data written: {RAW_PATH}  ({len(df):,} rows)")


if __name__ == "__main__":
    main()
