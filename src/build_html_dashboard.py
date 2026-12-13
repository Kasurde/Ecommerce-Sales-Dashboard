"""
Step 5 (alternative): Build a standalone HTML dashboard.

Use this when you want a single file you can open in any browser or attach
to a portfolio / LinkedIn post, without running Streamlit. Charts are
Plotly, so they stay interactive (hover, zoom) inside the HTML file.
"""

import pandas as pd
import plotly.express as px
import plotly.io as pio
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLEAN_PATH = ROOT / "data" / "clean_ecommerce_sales.csv"
OUT_PATH = ROOT / "outputs" / "dashboard.html"

TEMPLATE = "plotly_white"


def inr(x: float) -> str:
    if abs(x) >= 1e7:
        return f"₹{x/1e7:.2f} Cr"
    if abs(x) >= 1e5:
        return f"₹{x/1e5:.1f} L"
    return f"₹{x:,.0f}"


def main() -> None:
    df = pd.read_csv(CLEAN_PATH, parse_dates=["order_date"])

    total_sales, total_profit = df["sales"].sum(), df["profit"].sum()
    kpis = [
        ("Total Sales", inr(total_sales)),
        ("Total Profit", inr(total_profit)),
        ("Profit Margin", f"{100*total_profit/total_sales:.1f}%"),
        ("Total Orders", f"{len(df):,}"),
        ("Avg Order Value", inr(df["sales"].mean())),
        ("Return Rate", f"{100*(df['returned']=='Yes').mean():.1f}%"),
    ]
    cards = "".join(
        f'<div class="card"><div class="label">{label}</div>'
        f'<div class="value">{value}</div></div>'
        for label, value in kpis
    )

    monthly = df.groupby("year_month")[["sales", "profit"]].sum().reset_index()
    fig_trend = px.line(monthly, x="year_month", y=["sales", "profit"], markers=True,
                        title="Monthly Sales vs Profit (festive spike every Oct–Nov)",
                        labels={"value": "₹", "year_month": "Month", "variable": ""},
                        template=TEMPLATE)

    cat = (df.groupby("category")[["sales", "profit"]].sum()
           .reset_index().sort_values("sales"))
    fig_cat = px.bar(cat, x=["sales", "profit"], y="category", orientation="h",
                     barmode="group", title="Sales vs Profit by Category",
                     labels={"value": "₹", "category": "", "variable": ""},
                     template=TEMPLATE)

    reg = (df.groupby("region")[["sales", "profit"]].sum()
           .reset_index().sort_values("sales", ascending=False))
    fig_region = px.bar(reg, x="region", y=["sales", "profit"], barmode="group",
                        title="Sales vs Profit by Region",
                        labels={"value": "₹", "region": "", "variable": ""},
                        template=TEMPLATE)

    channel_year = (df.groupby(["year", "channel"])["sales"].sum().reset_index())
    fig_channel = px.bar(channel_year, x="year", y="sales", color="channel",
                         title="Sales by Channel and Year (Mobile App is taking over)",
                         labels={"sales": "₹", "year": ""}, template=TEMPLATE)

    top = (df.groupby("product_name")["profit"].sum()
           .sort_values(ascending=False).head(10).reset_index())
    fig_top = px.bar(top, x="profit", y="product_name", orientation="h",
                     title="Top 10 Products by Profit",
                     labels={"profit": "Profit (₹)", "product_name": ""},
                     template=TEMPLATE)
    fig_top.update_layout(yaxis={"categoryorder": "total ascending"})

    sample = df.sample(1500, random_state=1)
    fig_scatter = px.scatter(sample, x="discount", y="profit_margin", color="category",
                             opacity=0.5,
                             title="Discount vs Profit Margin — deeper discounts, thinner margins",
                             labels={"discount": "Discount", "profit_margin": "Profit margin"},
                             template=TEMPLATE)
    fig_scatter.update_layout(xaxis_tickformat=".0%", yaxis_tickformat=".0%")

    figs = [fig_trend, fig_cat, fig_region, fig_channel, fig_top, fig_scatter]
    chart_html = ""
    for i, fig in enumerate(figs):
        chart_html += pio.to_html(fig, full_html=False,
                                  include_plotlyjs=(i == 0))

    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>E-Commerce Sales Dashboard</title>
<style>
  body {{ font-family: -apple-system, Segoe UI, Roboto, sans-serif;
          margin: 0; background: #f6f7fb; color: #1a1d26; }}
  header {{ background: #232946; color: #fff; padding: 28px 32px; }}
  header h1 {{ margin: 0 0 6px; font-size: 28px; }}
  header p {{ margin: 0; opacity: .85; }}
  .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 14px; padding: 22px 32px 6px; }}
  .card {{ background: #fff; border-radius: 12px; padding: 16px 18px;
           box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
  .label {{ font-size: 12px; text-transform: uppercase; letter-spacing: .06em;
            color: #6b7280; }}
  .value {{ font-size: 26px; font-weight: 700; margin-top: 4px; }}
  .charts {{ padding: 10px 22px 30px; }}
  .charts > div {{ background: #fff; border-radius: 12px; margin: 14px 0;
                   box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
  footer {{ padding: 0 32px 28px; color: #6b7280; font-size: 13px; }}
</style></head><body>
<header>
  <h1>🛒 E-Commerce Sales Dashboard</h1>
  <p>{len(df):,} orders · {df['order_date'].min().date()} to {df['order_date'].max().date()}
     · Python (pandas + Plotly) + SQL (SQLite) · Synthetic data for portfolio use</p>
</header>
<section class="cards">{cards}</section>
<section class="charts">{chart_html}</section>
<footer>Key findings and recommendations are in outputs/insights.md.
Rebuild this file any time with: python src/build_html_dashboard.py</footer>
</body></html>"""

    OUT_PATH.parent.mkdir(exist_ok=True)
    OUT_PATH.write_text(html)
    print(f"Dashboard written: {OUT_PATH}")


if __name__ == "__main__":
    main()
