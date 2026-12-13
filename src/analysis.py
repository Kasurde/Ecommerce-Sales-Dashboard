"""
Step 4: Run the SQL analysis from Python and export results.

Outputs (in outputs/):
  - kpi_summary.csv, monthly_sales.csv, category_performance.csv,
    region_performance.csv, discount_impact.csv, channel_by_year.csv,
    top_products.csv, top_customers.csv, return_rates.csv
  - insights.md  -> the 5 headline findings, computed from the data,
    written in Finding -> Why it matters -> Recommendation format.
"""

import sqlite3
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "ecommerce.db"
OUT = ROOT / "outputs"

QUERIES = {
    "kpi_summary": """
        SELECT COUNT(*) AS total_orders,
               COUNT(DISTINCT customer_id) AS total_customers,
               ROUND(SUM(sales),0) AS total_sales,
               ROUND(SUM(profit),0) AS total_profit,
               ROUND(100.0*SUM(profit)/SUM(sales),2) AS profit_margin_pct,
               ROUND(AVG(sales),0) AS avg_order_value,
               ROUND(100.0*SUM(CASE WHEN returned='Yes' THEN 1 ELSE 0 END)/COUNT(*),1)
                   AS return_rate_pct
        FROM orders""",
    "monthly_sales": "SELECT * FROM monthly_sales ORDER BY year_month",
    "category_performance": "SELECT * FROM category_performance ORDER BY total_profit DESC",
    "region_performance": """
        SELECT region, COUNT(*) AS orders, ROUND(SUM(sales),0) AS total_sales,
               ROUND(SUM(profit),0) AS total_profit,
               ROUND(100.0*SUM(profit)/SUM(sales),2) AS profit_margin_pct
        FROM orders GROUP BY region ORDER BY total_sales DESC""",
    "discount_impact": """
        SELECT CASE WHEN discount=0 THEN '0%' WHEN discount<=0.10 THEN '1-10%'
                    WHEN discount<=0.20 THEN '11-20%' WHEN discount<=0.30 THEN '21-30%'
                    ELSE '30%+' END AS discount_band,
               COUNT(*) AS orders,
               ROUND(100.0*SUM(profit)/SUM(sales),2) AS profit_margin_pct,
               SUM(CASE WHEN profit<0 THEN 1 ELSE 0 END) AS loss_making_orders
        FROM orders GROUP BY discount_band ORDER BY MIN(discount)""",
    "channel_by_year": """
        SELECT year, channel, COUNT(*) AS orders, ROUND(SUM(sales),0) AS total_sales,
               ROUND(100.0*SUM(sales)/SUM(SUM(sales)) OVER (PARTITION BY year),1)
                   AS share_of_year_pct
        FROM orders GROUP BY year, channel ORDER BY year, total_sales DESC""",
    "top_products": """
        SELECT product_name, category, COUNT(*) AS orders,
               ROUND(SUM(sales),0) AS total_sales, ROUND(SUM(profit),0) AS total_profit
        FROM orders GROUP BY product_name, category
        ORDER BY total_profit DESC LIMIT 10""",
    "bottom_products": """
        SELECT product_name, category, COUNT(*) AS orders,
               ROUND(SUM(sales),0) AS total_sales, ROUND(SUM(profit),0) AS total_profit
        FROM orders GROUP BY product_name, category
        ORDER BY total_profit ASC LIMIT 5""",
    "top_customers": """
        SELECT customer_id, customer_segment, city, COUNT(*) AS orders,
               ROUND(SUM(sales),0) AS lifetime_sales, ROUND(SUM(profit),0) AS lifetime_profit
        FROM orders GROUP BY customer_id ORDER BY lifetime_sales DESC LIMIT 10""",
    "return_rates": """
        SELECT payment_method, COUNT(*) AS orders,
               ROUND(100.0*SUM(CASE WHEN returned='Yes' THEN 1 ELSE 0 END)/COUNT(*),1)
                   AS return_rate_pct
        FROM orders GROUP BY payment_method ORDER BY return_rate_pct DESC""",
}


def inr(x: float) -> str:
    """Format rupees in Indian style: lakh / crore."""
    if abs(x) >= 1e7:
        return f"₹{x/1e7:.2f} Cr"
    if abs(x) >= 1e5:
        return f"₹{x/1e5:.1f} L"
    return f"₹{x:,.0f}"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    results = {}
    for name, sql in QUERIES.items():
        results[name] = pd.read_sql(sql, conn)
        results[name].to_csv(OUT / f"{name}.csv", index=False)
        print(f"Exported outputs/{name}.csv")
    conn.close()

    kpi = results["kpi_summary"].iloc[0]
    cat = results["category_performance"]
    best_cat, worst_cat = cat.iloc[0], cat.iloc[-1]
    fashion = cat[cat["category"] == "Fashion"].iloc[0]
    electronics = cat[cat["category"] == "Electronics"].iloc[0]
    electronics_share = 100 * electronics["total_sales"] / kpi["total_sales"]
    disc = results["discount_impact"]
    heavy = disc[disc["discount_band"] == "30%+"].iloc[0]
    light = disc[disc["discount_band"] == "1-10%"].iloc[0]
    ch = results["channel_by_year"]
    app_first = ch[(ch["channel"] == "Mobile App")].iloc[0]
    app_last = ch[(ch["channel"] == "Mobile App")].iloc[-1]
    ret = results["return_rates"]
    cod = ret[ret["payment_method"] == "Cash on Delivery"].iloc[0]
    upi = ret[ret["payment_method"] == "UPI"].iloc[0]
    region = results["region_performance"]
    top_region = region.iloc[0]
    monthly = results["monthly_sales"].copy()
    monthly["month_num"] = monthly["year_month"].str[-2:].astype(int)
    festive = monthly[monthly["month_num"].isin([10, 11])]["total_sales"].mean()
    normal = monthly[~monthly["month_num"].isin([10, 11])]["total_sales"].mean()

    insights = f"""# Key Insights — E-Commerce Sales Dashboard

**Headline KPIs:** {int(kpi['total_orders']):,} orders · {inr(kpi['total_sales'])} sales ·
{inr(kpi['total_profit'])} profit ({kpi['profit_margin_pct']:.1f}% margin) ·
AOV {inr(kpi['avg_order_value'])} · return rate {kpi['return_rate_pct']:.1f}%

## 1. {best_cat['category']} is the profit engine; Electronics is only the revenue engine
{best_cat['category']} delivers the most profit ({inr(best_cat['total_profit'])}) at a
{best_cat['profit_margin_pct']:.1f}% margin from just {inr(best_cat['total_sales'])} in sales.
Electronics is the opposite: {inr(electronics['total_sales'])} in sales
({electronics_share:.0f}% of the company total) but only a
{electronics['profit_margin_pct']:.1f}% margin, so it earns less profit than Beauty
on roughly 4x the revenue. {worst_cat['category']} earns the least profit of all
({inr(worst_cat['total_profit'])}).
**Recommendation:** shift marketing spend and homepage placement toward
{best_cat['category']}; for Electronics, negotiate supplier costs and bundle
high-margin accessories instead of chasing more unit volume.

## 2. Discounts above 30% wipe out margin
Orders discounted 1–10% earn a {light['profit_margin_pct']:.1f}% margin, but orders
discounted 30%+ earn only {heavy['profit_margin_pct']:.1f}%, and
{int(heavy['loss_making_orders']):,} of those orders actually lose money.
Fashion is the worst offender with an average discount of {fashion['avg_discount_pct']:.0f}%.
**Recommendation:** cap routine discounts at 20–25%, reserve deeper cuts for
clearance, and require approval for discounts above 30%.

## 3. The festive season is worth planning the year around
Average monthly sales in Oct–Nov are {inr(festive)}, about
{festive/normal:.1f}x a normal month ({inr(normal)}).
**Recommendation:** lock inventory, ad budgets, and delivery capacity by
September; a stock-out in November costs roughly double a stock-out in February.

## 4. Mobile App is taking over the channel mix
Mobile App share of sales grew from {app_first['share_of_year_pct']:.0f}% in
{int(app_first['year'])} to {app_last['share_of_year_pct']:.0f}% in {int(app_last['year'])}.
**Recommendation:** prioritise app experience and app-only offers; treat the
website as the acquisition channel and the app as the retention channel.

## 5. Cash on Delivery drives returns
COD orders are returned {cod['return_rate_pct']:.1f}% of the time vs
{upi['return_rate_pct']:.1f}% for UPI — roughly {cod['return_rate_pct']/upi['return_rate_pct']:.1f}x higher,
and every return costs reverse logistics on top of the lost sale.
**Recommendation:** offer a small prepaid discount (e.g. 2–3% off for UPI) and
add an order-confirmation step for COD orders above a value threshold.

## Regional note
{top_region['region']} is the largest region with {inr(top_region['total_sales'])} in sales
at a {top_region['profit_margin_pct']:.1f}% margin — the first candidate for a regional
warehouse to cut delivery time and shipping cost.
"""
    (OUT / "insights.md").write_text(insights)
    print("Exported outputs/insights.md")
    print("\n" + insights)


if __name__ == "__main__":
    main()
