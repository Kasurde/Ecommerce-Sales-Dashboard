-- Step 3a: Database schema (SQLite).
-- One fact table (orders) plus two views you will reuse in the dashboard.
-- In a bigger project you would split customers/products into dimension
-- tables (star schema); the README explains that as a next step.

DROP TABLE IF EXISTS orders;

CREATE TABLE orders (
    order_id         TEXT PRIMARY KEY,
    order_date       DATE,
    customer_id      TEXT,
    customer_segment TEXT,
    city             TEXT,
    region           TEXT,
    category         TEXT,
    product_name     TEXT,
    channel          TEXT,
    payment_method   TEXT,
    quantity         INTEGER,
    unit_price       REAL,
    discount         REAL,
    sales            REAL,
    profit           REAL,
    returned         TEXT,
    year             INTEGER,
    month            INTEGER,
    year_month       TEXT,
    profit_margin    REAL
);

CREATE INDEX idx_orders_date     ON orders(order_date);
CREATE INDEX idx_orders_category ON orders(category);
CREATE INDEX idx_orders_region   ON orders(region);
CREATE INDEX idx_orders_customer ON orders(customer_id);

DROP VIEW IF EXISTS monthly_sales;
CREATE VIEW monthly_sales AS
SELECT
    year_month,
    COUNT(*)                                   AS orders,
    ROUND(SUM(sales), 2)                       AS total_sales,
    ROUND(SUM(profit), 2)                      AS total_profit,
    ROUND(100.0 * SUM(profit) / SUM(sales), 2) AS profit_margin_pct
FROM orders
GROUP BY year_month;

DROP VIEW IF EXISTS category_performance;
CREATE VIEW category_performance AS
SELECT
    category,
    COUNT(*)                                   AS orders,
    ROUND(SUM(sales), 2)                       AS total_sales,
    ROUND(SUM(profit), 2)                      AS total_profit,
    ROUND(100.0 * SUM(profit) / SUM(sales), 2) AS profit_margin_pct,
    ROUND(AVG(discount) * 100, 1)              AS avg_discount_pct
FROM orders
GROUP BY category;
