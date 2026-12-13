-- Step 3b: Business questions answered in SQL.
-- Each query is labelled with the question it answers. Run them one by one
-- in DB Browser for SQLite (free) or through src/analysis.py.
-- Techniques used: aggregation, CASE, CTEs, window functions, subqueries.

-- Q1. What are the headline KPIs?
SELECT
    COUNT(*)                                        AS total_orders,
    COUNT(DISTINCT customer_id)                     AS total_customers,
    ROUND(SUM(sales), 0)                            AS total_sales,
    ROUND(SUM(profit), 0)                           AS total_profit,
    ROUND(100.0 * SUM(profit) / SUM(sales), 2)      AS profit_margin_pct,
    ROUND(AVG(sales), 0)                            AS avg_order_value
FROM orders;

-- Q2. How do sales trend month by month, and what is the MoM growth?
WITH monthly AS (
    SELECT year_month, SUM(sales) AS sales
    FROM orders
    GROUP BY year_month
)
SELECT
    year_month,
    ROUND(sales, 0) AS sales,
    ROUND(100.0 * (sales - LAG(sales) OVER (ORDER BY year_month))
          / LAG(sales) OVER (ORDER BY year_month), 1) AS mom_growth_pct
FROM monthly
ORDER BY year_month;

-- Q3. Which categories make money, and which only make revenue?
SELECT * FROM category_performance
ORDER BY total_profit DESC;

-- Q4. Top 10 products by profit (and bottom 5: change DESC to ASC)
SELECT
    product_name, category,
    COUNT(*) AS orders,
    ROUND(SUM(sales), 0)  AS total_sales,
    ROUND(SUM(profit), 0) AS total_profit
FROM orders
GROUP BY product_name, category
ORDER BY total_profit DESC
LIMIT 10;

-- Q5. Which regions perform best?
SELECT
    region,
    COUNT(*) AS orders,
    ROUND(SUM(sales), 0)                       AS total_sales,
    ROUND(SUM(profit), 0)                      AS total_profit,
    ROUND(100.0 * SUM(profit) / SUM(sales), 2) AS profit_margin_pct
FROM orders
GROUP BY region
ORDER BY total_sales DESC;

-- Q6. Does heavy discounting destroy profit?
SELECT
    CASE
        WHEN discount = 0        THEN '0% (no discount)'
        WHEN discount <= 0.10    THEN '1-10%'
        WHEN discount <= 0.20    THEN '11-20%'
        WHEN discount <= 0.30    THEN '21-30%'
        ELSE '30%+'
    END AS discount_band,
    COUNT(*) AS orders,
    ROUND(AVG(sales), 0)                       AS avg_order_value,
    ROUND(100.0 * SUM(profit) / SUM(sales), 2) AS profit_margin_pct,
    SUM(CASE WHEN profit < 0 THEN 1 ELSE 0 END) AS loss_making_orders
FROM orders
GROUP BY discount_band
ORDER BY MIN(discount);

-- Q7. Which sales channel is growing fastest, year by year?
SELECT
    year, channel,
    COUNT(*) AS orders,
    ROUND(SUM(sales), 0) AS total_sales,
    ROUND(100.0 * SUM(sales) / SUM(SUM(sales)) OVER (PARTITION BY year), 1)
        AS share_of_year_pct
FROM orders
GROUP BY year, channel
ORDER BY year, total_sales DESC;

-- Q8. Who are our top 10 customers by lifetime value?
SELECT
    customer_id, customer_segment, city,
    COUNT(*) AS orders,
    ROUND(SUM(sales), 0)  AS lifetime_sales,
    ROUND(SUM(profit), 0) AS lifetime_profit
FROM orders
GROUP BY customer_id
ORDER BY lifetime_sales DESC
LIMIT 10;

-- Q9. What share of customers come back? (repeat customer rate)
WITH customer_orders AS (
    SELECT customer_id, COUNT(*) AS order_count
    FROM orders
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS total_customers,
    SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(100.0 * SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) / COUNT(*), 1)
        AS repeat_rate_pct
FROM customer_orders;

-- Q10. Where do returns hurt most: payment method and category?
SELECT
    payment_method,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(CASE WHEN returned = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1)
        AS return_rate_pct
FROM orders
GROUP BY payment_method
ORDER BY return_rate_pct DESC;

-- Q11. Rank products within each category by profit (window function)
WITH product_profit AS (
    SELECT category, product_name, SUM(profit) AS profit
    FROM orders
    GROUP BY category, product_name
)
SELECT
    category, product_name,
    ROUND(profit, 0) AS profit,
    RANK() OVER (PARTITION BY category ORDER BY profit DESC) AS rank_in_category
FROM product_profit
ORDER BY category, rank_in_category;

-- Q12. Festive season effect: Oct-Nov vs the rest of the year
SELECT
    CASE WHEN month IN (10, 11) THEN 'Festive (Oct-Nov)' ELSE 'Rest of year' END AS period,
    COUNT(*) AS orders,
    ROUND(AVG(sales), 0) AS avg_order_value,
    ROUND(SUM(sales) / COUNT(DISTINCT year_month), 0) AS avg_monthly_sales
FROM orders
GROUP BY period;
