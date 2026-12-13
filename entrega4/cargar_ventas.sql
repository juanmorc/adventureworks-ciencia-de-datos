-- All tables are scoped to the ETL schema and the refresh runs in one transaction.
TRUNCATE bridge_internet_sales_reason, fact_sales, dim_date, dim_product, dim_customer,
         dim_reseller, dim_employee, dim_promotion, dim_territory, dim_currency,
         dim_sales_reason, conciliacion_powerbi;

INSERT INTO dim_date
SELECT day::date, EXTRACT(YEAR FROM day), EXTRACT(QUARTER FROM day), EXTRACT(MONTH FROM day)
FROM generate_series(
    (SELECT min(least(order_date, due_date, ship_date)) FROM stage_sales)::timestamp,
    (SELECT max(greatest(order_date, due_date, ship_date)) FROM stage_sales)::timestamp,
    interval '1 day'
) AS days(day);

INSERT INTO dim_product
SELECT DISTINCT product_id, product_number, product_name, category, subcategory FROM stage_sales;

INSERT INTO dim_customer SELECT DISTINCT customer_id FROM stage_sales WHERE online_order;
INSERT INTO dim_reseller
SELECT DISTINCT reseller_id, reseller_name FROM stage_sales WHERE NOT online_order;
INSERT INTO dim_employee
SELECT DISTINCT employee_id, job_title FROM stage_sales WHERE NOT online_order;
INSERT INTO dim_promotion SELECT DISTINCT promotion_id, promotion_name FROM stage_sales;
INSERT INTO dim_territory
SELECT DISTINCT territory_id, territory_name, country_code, territory_group
FROM stage_sales WHERE territory_id IS NOT NULL;
INSERT INTO dim_currency SELECT DISTINCT currency_code, currency_name FROM stage_sales;
INSERT INTO dim_sales_reason SELECT DISTINCT reason_id, reason_name, reason_type FROM stage_reasons;

-- Cumulative allocation conserves source amounts exactly to four decimal places.
WITH totals AS (
    SELECT s.*,
           row_number() OVER ordered_lines AS line_number,
           count(*) OVER (PARTITION BY sales_order_id) AS line_count,
           sum(line_total) OVER (PARTITION BY sales_order_id) AS order_total,
           sum(line_total) OVER ordered_lines AS running_total
    FROM stage_sales AS s
    WINDOW ordered_lines AS (
        PARTITION BY sales_order_id ORDER BY sales_order_detail_id ROWS UNBOUNDED PRECEDING
    )
), allocated AS (
    SELECT *,
           CASE WHEN order_total = 0 THEN line_number::numeric / line_count
                ELSE running_total / order_total END AS share
    FROM totals
), cumulative AS (
    SELECT *,
           round(tax * share, 4) AS tax_to_line,
           round(freight * share, 4) AS freight_to_line
    FROM allocated
)
INSERT INTO fact_sales
SELECT online_order, sales_order_id, sales_order_detail_id, sales_order_number, line_number,
       order_date, due_date, ship_date, product_id,
       CASE WHEN online_order THEN customer_id END,
       CASE WHEN NOT online_order THEN reseller_id END,
       CASE WHEN NOT online_order THEN employee_id END,
       promotion_id, territory_id, currency_code, exchange_rate,
       quantity, unit_price, unit_price_discount_pct, quantity * unit_price,
       quantity * unit_price - line_total, line_total,
       tax_to_line - lag(tax_to_line, 1, 0::numeric) OVER ordered_lines,
       freight_to_line - lag(freight_to_line, 1, 0::numeric) OVER ordered_lines,
       standard_cost, ship_city, ship_country
FROM cumulative
WINDOW ordered_lines AS (PARTITION BY sales_order_id ORDER BY sales_order_detail_id);

INSERT INTO bridge_internet_sales_reason (sales_order_id, sales_order_detail_id, reason_id)
SELECT f.sales_order_id, f.sales_order_detail_id, r.reason_id
FROM stage_reasons AS r
JOIN fact_internet_sales AS f USING (sales_order_id);

WITH channels (online_order, canal) AS (
    VALUES (true, 'Internet'), (false, 'Revendedores')
), source AS (
    SELECT online_order, count(DISTINCT sales_order_id) AS orders, count(*) AS lines,
           sum(line_total) AS amount
    FROM stage_sales GROUP BY online_order
), target AS (
    SELECT online_order, count(DISTINCT sales_order_id) AS orders, count(*) AS lines,
           sum(sales_amount) AS amount
    FROM fact_sales GROUP BY online_order
)
INSERT INTO conciliacion_powerbi
SELECT c.canal, coalesce(s.orders, 0), coalesce(t.orders, 0), coalesce(s.lines, 0),
       coalesce(t.lines, 0), coalesce(s.amount, 0), coalesce(t.amount, 0), current_timestamp
FROM channels AS c
LEFT JOIN source AS s USING (online_order)
LEFT JOIN target AS t USING (online_order);
