CREATE TABLE IF NOT EXISTS dim_date (
    calendar_date date PRIMARY KEY,
    year integer NOT NULL,
    quarter integer NOT NULL,
    month integer NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_product (
    product_id integer PRIMARY KEY,
    product_number text NOT NULL,
    product_name text NOT NULL,
    category text,
    subcategory text
);

CREATE TABLE IF NOT EXISTS dim_customer (customer_id integer PRIMARY KEY);

CREATE TABLE IF NOT EXISTS dim_reseller (
    reseller_id integer PRIMARY KEY,
    reseller_name text NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_employee (
    employee_id integer PRIMARY KEY,
    job_title text NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_promotion (
    promotion_id integer PRIMARY KEY,
    promotion_name text NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_territory (
    territory_id integer PRIMARY KEY,
    territory_name text NOT NULL,
    country_code text NOT NULL,
    territory_group text NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_currency (
    currency_code text PRIMARY KEY,
    currency_name text NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_sales_reason (
    reason_id integer PRIMARY KEY,
    reason_name text NOT NULL,
    reason_type text NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_sales (
    online_order boolean NOT NULL,
    sales_order_id integer NOT NULL,
    sales_order_detail_id integer NOT NULL,
    sales_order_number text NOT NULL,
    sales_order_line_number integer NOT NULL,
    order_date date NOT NULL REFERENCES dim_date,
    due_date date NOT NULL REFERENCES dim_date,
    ship_date date REFERENCES dim_date,
    product_id integer NOT NULL REFERENCES dim_product,
    customer_id integer REFERENCES dim_customer,
    reseller_id integer REFERENCES dim_reseller,
    employee_id integer REFERENCES dim_employee,
    promotion_id integer NOT NULL REFERENCES dim_promotion,
    territory_id integer REFERENCES dim_territory,
    currency_code text NOT NULL REFERENCES dim_currency,
    exchange_rate numeric(19, 8) NOT NULL,
    quantity integer NOT NULL CHECK (quantity > 0),
    unit_price numeric(19, 4) NOT NULL,
    unit_price_discount_pct numeric(19, 6) NOT NULL,
    gross_amount numeric(19, 6) NOT NULL,
    discount_amount numeric(19, 6) NOT NULL,
    sales_amount numeric(19, 6) NOT NULL,
    tax_amount numeric(19, 4) NOT NULL,
    freight_amount numeric(19, 4) NOT NULL,
    standard_cost_at_extraction numeric(19, 4) NOT NULL,
    ship_city text,
    ship_country text,
    PRIMARY KEY (online_order, sales_order_id, sales_order_detail_id),
    UNIQUE (online_order, sales_order_id, sales_order_line_number),
    CHECK (
        (online_order AND customer_id IS NOT NULL AND reseller_id IS NULL AND employee_id IS NULL)
        OR
        (NOT online_order AND customer_id IS NULL AND reseller_id IS NOT NULL AND employee_id IS NOT NULL)
    )
) PARTITION BY LIST (online_order);

CREATE TABLE IF NOT EXISTS fact_internet_sales
    PARTITION OF fact_sales FOR VALUES IN (true);
CREATE TABLE IF NOT EXISTS fact_reseller_sales
    PARTITION OF fact_sales FOR VALUES IN (false);

CREATE TABLE IF NOT EXISTS bridge_internet_sales_reason (
    online_order boolean NOT NULL DEFAULT true CHECK (online_order),
    sales_order_id integer NOT NULL,
    sales_order_detail_id integer NOT NULL,
    reason_id integer NOT NULL REFERENCES dim_sales_reason,
    PRIMARY KEY (sales_order_id, sales_order_detail_id, reason_id),
    FOREIGN KEY (online_order, sales_order_id, sales_order_detail_id)
        REFERENCES fact_sales (online_order, sales_order_id, sales_order_detail_id)
);

CREATE TABLE IF NOT EXISTS conciliacion_powerbi (
    canal text PRIMARY KEY,
    pedidos_origen bigint NOT NULL,
    pedidos_cargados bigint NOT NULL,
    lineas_origen bigint NOT NULL,
    lineas_cargadas bigint NOT NULL,
    importe_origen numeric NOT NULL,
    importe_cargado numeric NOT NULL,
    cargado_en timestamp with time zone NOT NULL
);

CREATE OR REPLACE VIEW ventas_powerbi AS
SELECT CASE WHEN f.online_order THEN 'Internet' ELSE 'Revendedores' END AS canal,
       f.sales_order_id AS pedido_id, f.sales_order_number AS pedido,
       f.sales_order_detail_id AS detalle_id, f.sales_order_line_number AS numero_linea,
       f.order_date AS fecha_pedido, f.due_date AS fecha_vencimiento, f.ship_date AS fecha_envio,
       d.year AS anio, d.month AS mes,
       p.product_id AS producto_id, p.product_name AS producto, p.category AS categoria,
       p.subcategory AS subcategoria, f.customer_id AS cliente_id,
       f.reseller_id AS revendedor_id, r.reseller_name AS revendedor,
       f.employee_id AS vendedor_id, t.territory_name AS territorio, t.country_code AS pais,
       promo.promotion_name AS promocion, f.currency_code AS moneda_destino,
       f.exchange_rate AS tasa_cambio, f.quantity AS unidades, f.unit_price AS precio_unitario,
       f.gross_amount AS importe_bruto, f.discount_amount AS descuento,
       f.sales_amount AS importe_venta, f.tax_amount AS impuesto, f.freight_amount AS flete,
       f.ship_city AS ciudad_envio, f.ship_country AS pais_envio
FROM fact_sales AS f
JOIN dim_date AS d ON d.calendar_date = f.order_date
JOIN dim_product AS p USING (product_id)
JOIN dim_promotion AS promo USING (promotion_id)
LEFT JOIN dim_reseller AS r USING (reseller_id)
LEFT JOIN dim_territory AS t USING (territory_id);
