"""
Build a one-page dashboard preview image for the README.

GitHub READMEs cannot run Streamlit/Plotly, so this script renders the
same headline view as a static image (SVG for the README, PNG for
sharing) with matplotlib: KPI cards, monthly trend, channel mix,
category and region performance, and top products.

Run:  python src/build_dashboard_image.py
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLEAN_PATH = ROOT / "data" / "clean_ecommerce_sales.csv"
ASSETS = ROOT / "assets"

NAVY, TEAL, CORAL, AMBER, PURPLE, GREY = (
    "#232946", "#0e9594", "#f45b69", "#f2a541", "#6c5ce7", "#6b7280")
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#d1d5db",
    "axes.labelcolor": GREY,
    "xtick.color": GREY,
    "ytick.color": GREY,
    "svg.fonttype": "none",
})


def inr(x: float) -> str:
    if abs(x) >= 1e7:
        return f"₹{x/1e7:.2f} Cr"
    if abs(x) >= 1e5:
        return f"₹{x/1e5:.1f} L"
    return f"₹{x:,.0f}"


def style_ax(ax, title):
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold",
                 color=NAVY, pad=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#e5e7eb", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=9)


def main() -> None:
    df = pd.read_csv(CLEAN_PATH, parse_dates=["order_date"])
    total_sales, total_profit = df["sales"].sum(), df["profit"].sum()

    fig = plt.figure(figsize=(16, 9), facecolor="#f6f7fb")
    gs = fig.add_gridspec(2, 6, height_ratios=[1, 1],
                          hspace=0.6, wspace=0.55,
                          left=0.07, right=0.975, top=0.68, bottom=0.07)
    fig.text(0.045, 0.945, "E-Commerce Sales Dashboard", fontsize=24,
             fontweight="bold", color=NAVY)
    fig.text(0.045, 0.915,
             f"{len(df):,} orders  ·  {df['order_date'].min().date()} to "
             f"{df['order_date'].max().date()}  ·  Python + SQL",
             fontsize=12, color=GREY)

    # ---- KPI cards ----
    kpis = [
        ("TOTAL SALES", inr(total_sales)),
        ("TOTAL PROFIT", inr(total_profit)),
        ("PROFIT MARGIN", f"{100*total_profit/total_sales:.1f}%"),
        ("TOTAL ORDERS", f"{len(df):,}"),
        ("AVG ORDER VALUE", inr(df["sales"].mean())),
        ("RETURN RATE", f"{100*(df['returned']=='Yes').mean():.1f}%"),
    ]
    for i, (label, value) in enumerate(kpis):
        ax = fig.add_axes([0.045 + i * 0.156, 0.745, 0.142, 0.115])
        ax.axis("off")
        ax.add_patch(FancyBboxPatch(
            (0, 0), 1, 1, boxstyle="round,pad=0.02,rounding_size=0.06",
            facecolor="white", edgecolor="#e5e7eb", transform=ax.transAxes))
        ax.text(0.08, 0.68, label, fontsize=9, color=GREY,
                fontweight="bold", transform=ax.transAxes)
        ax.text(0.08, 0.28, value, fontsize=17, color=NAVY,
                fontweight="bold", transform=ax.transAxes)

    # ---- Monthly trend ----
    ax = fig.add_subplot(gs[0, 0:4])
    monthly = df.groupby("year_month")[["sales", "profit"]].sum() / 1e5
    ax.plot(monthly.index, monthly["sales"], color=NAVY, lw=2.4,
            marker="o", ms=3.5, label="Sales")
    ax.plot(monthly.index, monthly["profit"], color=TEAL, lw=2.4,
            marker="o", ms=3.5, label="Profit")
    ax.fill_between(monthly.index, monthly["sales"], color=NAVY, alpha=0.07)
    ticks = list(range(0, len(monthly), 3))
    ax.set_xticks(ticks)
    ax.set_xticklabels([pd.Period(monthly.index[t]).strftime("%b %y")
                        for t in ticks], rotation=0)
    ax.set_ylabel("₹ lakh")
    ax.legend(frameon=False, fontsize=10, loc="upper left")
    style_ax(ax, "Monthly Sales vs Profit  (festive spike every Oct–Nov)")
    ax.grid(axis="y", color="#e5e7eb", linewidth=0.7)

    # ---- Channel mix ----
    ax = fig.add_subplot(gs[0, 4:6])
    channel = df.groupby("channel")["sales"].sum()
    ax.pie(channel, colors=[TEAL, NAVY, AMBER], startangle=90,
           wedgeprops={"width": 0.46, "edgecolor": "white", "linewidth": 2})
    shares = 100 * channel / channel.sum()
    labels = [f"{name} {shares[name]:.0f}%" for name in channel.index]
    ax.legend(labels, loc="center", bbox_to_anchor=(0.5, -0.12),
              ncol=3, frameon=False, fontsize=9)
    ax.set_title("Sales by Channel", loc="left", fontsize=12,
                 fontweight="bold", color=NAVY)

    # ---- Category: sales vs profit ----
    ax = fig.add_subplot(gs[1, 0:2])
    cat = (df.groupby("category")[["sales", "profit"]].sum() / 1e5)
    cat = cat.sort_values("sales")
    y = range(len(cat))
    ax.barh([i + 0.21 for i in y], cat["sales"], height=0.4,
            color=NAVY, label="Sales")
    ax.barh([i - 0.21 for i in y], cat["profit"], height=0.4,
            color=TEAL, label="Profit")
    ax.set_yticks(list(y))
    ax.set_yticklabels([c.replace("Home & Kitchen", "Home/Kitchen") for c in cat.index], fontsize=8.5)
    ax.set_xlabel("₹ lakh")
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    style_ax(ax, "Sales vs Profit by Category")

    # ---- Region ----
    ax = fig.add_subplot(gs[1, 2:4])
    reg = (df.groupby("region")[["sales", "profit"]].sum() / 1e5)
    reg = reg.sort_values("sales", ascending=False)
    x = range(len(reg))
    ax.bar([i - 0.21 for i in x], reg["sales"], width=0.4,
           color=PURPLE, label="Sales")
    ax.bar([i + 0.21 for i in x], reg["profit"], width=0.4,
           color=AMBER, label="Profit")
    ax.set_xticks(list(x))
    ax.set_xticklabels(reg.index)
    ax.set_ylabel("₹ lakh")
    ax.legend(frameon=False, fontsize=9)
    style_ax(ax, "Sales vs Profit by Region")
    ax.grid(axis="y", color="#e5e7eb", linewidth=0.7)

    # ---- Top products ----
    ax = fig.add_subplot(gs[1, 4:6])
    top = (df.groupby("product_name")["profit"].sum()
           .sort_values(ascending=False).head(5) / 1e5).sort_values()
    bars = ax.barh(top.index, top.values, height=0.55, color=CORAL)
    for bar, value in zip(bars, top.values):
        ax.text(value + 0.15, bar.get_y() + bar.get_height() / 2,
                f"₹{value:.1f} L", va="center", fontsize=9, color=NAVY)
    ax.set_xlim(0, top.max() * 1.22)
    ax.set_xlabel("Profit (₹ lakh)")
    style_ax(ax, "Top 5 Products by Profit")

    ASSETS.mkdir(exist_ok=True)
    fig.savefig(ASSETS / "dashboard.svg", facecolor=fig.get_facecolor())
    fig.savefig(ASSETS / "dashboard.png", dpi=150,
                facecolor=fig.get_facecolor())
    print(f"Dashboard preview written: {ASSETS / 'dashboard.svg'}")
    print(f"Dashboard preview written: {ASSETS / 'dashboard.png'}")


if __name__ == "__main__":
    main()
