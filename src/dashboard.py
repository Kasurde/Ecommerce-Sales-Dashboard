"""
Step 5: Interactive dashboard with Streamlit + Plotly.

Run it with:
    streamlit run src/dashboard.py

Streamlit turns this plain Python file into a web app: every widget in
the sidebar filters the dataframe, and every chart below re-renders.
That interactivity is what makes this a "dashboard" instead of a report.
"""

import pandas as pd
import plotly.express as px
import streamlit as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLEAN_PATH = ROOT / "data" / "clean_ecommerce_sales.csv"

st.set_page_config(page_title="E-Commerce Sales Dashboard", layout="wide")


def inr(x: float) -> str:
    if abs(x) >= 1e7:
        return f"₹{x/1e7:.2f} Cr"
    if abs(x) >= 1e5:
        return f"₹{x/1e5:.1f} L"
    return f"₹{x:,.0f}"


@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(CLEAN_PATH, parse_dates=["order_date"])
    return df


df = load_data()

# ---------------- Sidebar filters ----------------
st.sidebar.title("Filters")
date_range = st.sidebar.date_input(
    "Order date",
    value=(df["order_date"].min().date(), df["order_date"].max().date()),
)
regions = st.sidebar.multiselect("Region", sorted(df["region"].unique()),
                                 default=sorted(df["region"].unique()))
categories = st.sidebar.multiselect("Category", sorted(df["category"].unique()),
                                    default=sorted(df["category"].unique()))
channels = st.sidebar.multiselect("Channel", sorted(df["channel"].unique()),
                                  default=sorted(df["channel"].unique()))

mask = (
    (df["order_date"].dt.date >= date_range[0])
    & (df["order_date"].dt.date <= date_range[1])
    & df["region"].isin(regions)
    & df["category"].isin(categories)
    & df["channel"].isin(channels)
)
data = df[mask]

# ---------------- Header + KPI cards ----------------
st.title("🛒 E-Commerce Sales Dashboard")
st.caption(f"Showing {len(data):,} orders · {date_range[0]} to {date_range[1]}")

total_sales = data["sales"].sum()
total_profit = data["profit"].sum()
margin = 100 * total_profit / total_sales if total_sales else 0
aov = data["sales"].mean() if len(data) else 0
return_rate = 100 * (data["returned"] == "Yes").mean() if len(data) else 0

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Sales", inr(total_sales))
c2.metric("Total Profit", inr(total_profit))
c3.metric("Profit Margin", f"{margin:.1f}%")
c4.metric("Avg Order Value", inr(aov))
c5.metric("Return Rate", f"{return_rate:.1f}%")

# ---------------- Row 1: trend + channel ----------------
left, right = st.columns([2, 1])
monthly = data.groupby("year_month")[["sales", "profit"]].sum().reset_index()
fig = px.line(monthly, x="year_month", y=["sales", "profit"], markers=True,
              title="Monthly Sales vs Profit",
              labels={"value": "₹", "year_month": "Month", "variable": ""})
left.plotly_chart(fig, use_container_width=True)

channel = data.groupby("channel")["sales"].sum().reset_index()
fig = px.pie(channel, names="channel", values="sales", hole=0.45,
             title="Sales by Channel")
right.plotly_chart(fig, use_container_width=True)

# ---------------- Row 2: category + region ----------------
left, right = st.columns(2)
cat = (data.groupby("category")[["sales", "profit"]].sum()
       .reset_index().sort_values("sales", ascending=True))
fig = px.bar(cat, x=["sales", "profit"], y="category", orientation="h",
             barmode="group", title="Sales vs Profit by Category",
             labels={"value": "₹", "category": "", "variable": ""})
left.plotly_chart(fig, use_container_width=True)

reg = (data.groupby("region")[["sales", "profit"]].sum()
       .reset_index().sort_values("sales", ascending=False))
fig = px.bar(reg, x="region", y=["sales", "profit"], barmode="group",
             title="Sales vs Profit by Region",
             labels={"value": "₹", "region": "", "variable": ""})
right.plotly_chart(fig, use_container_width=True)

# ---------------- Row 3: top products + discount damage ----------------
left, right = st.columns(2)
top = (data.groupby("product_name")["profit"].sum()
       .sort_values(ascending=False).head(10).reset_index())
fig = px.bar(top, x="profit", y="product_name", orientation="h",
             title="Top 10 Products by Profit",
             labels={"profit": "Profit (₹)", "product_name": ""})
fig.update_layout(yaxis={"categoryorder": "total ascending"})
left.plotly_chart(fig, use_container_width=True)

sample = data.sample(min(1500, len(data)), random_state=1)
fig = px.scatter(sample, x="discount", y="profit_margin", color="category",
                 opacity=0.5, title="Discount vs Profit Margin (sample of orders)",
                 labels={"discount": "Discount", "profit_margin": "Profit margin"})
fig.update_layout(xaxis_tickformat=".0%", yaxis_tickformat=".0%")
right.plotly_chart(fig, use_container_width=True)

# ---------------- Row 4: margin heatmap ----------------
heat = (data.groupby(["region", "category"])
        .apply(lambda g: 100 * g["profit"].sum() / g["sales"].sum(), include_groups=False)
        .unstack().round(1))
fig = px.imshow(heat, text_auto=True, aspect="auto",
                title="Profit Margin % by Region × Category",
                labels={"color": "Margin %"})
st.plotly_chart(fig, use_container_width=True)

st.caption("Data: synthetic e-commerce orders (2023–2025). "
           "Built with Python (pandas, Plotly, Streamlit) + SQL (SQLite).")
