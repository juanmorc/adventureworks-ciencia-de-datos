"""Carga de los datamarts de ventas de AdventureWorks."""

import csv
import json
import os
import sys
from contextlib import closing
from pathlib import Path
from tempfile import SpooledTemporaryFile


DIRECTORY = Path(__file__).resolve().parent
SCHEMA = "adventureworks_etl"
DEMO_SCHEMA = "adventureworks_etl_demo"

STAGING = """
CREATE TEMP TABLE stage_sales (
    online_order boolean NOT NULL,
    sales_order_id integer NOT NULL,
    sales_order_detail_id integer NOT NULL,
    sales_order_number text NOT NULL,
    order_date date NOT NULL, due_date date NOT NULL, ship_date date,
    product_id integer NOT NULL, product_number text, product_name text,
    category text, subcategory text, standard_cost numeric,
    customer_id integer NOT NULL, reseller_id integer, reseller_name text,
    employee_id integer, job_title text, promotion_id integer NOT NULL, promotion_name text,
    territory_id integer, territory_name text, country_code text, territory_group text,
    currency_code text NOT NULL, currency_name text, exchange_rate numeric NOT NULL,
    quantity integer NOT NULL, unit_price numeric NOT NULL, unit_price_discount_pct numeric NOT NULL,
    line_total numeric NOT NULL, tax numeric NOT NULL, freight numeric NOT NULL,
    ship_city text, ship_country text,
    PRIMARY KEY (sales_order_id, sales_order_detail_id)
) ON COMMIT DROP;

CREATE TEMP TABLE stage_reasons (
    sales_order_id integer NOT NULL, reason_id integer NOT NULL,
    reason_name text NOT NULL, reason_type text NOT NULL,
    PRIMARY KEY (sales_order_id, reason_id)
) ON COMMIT DROP;
"""

SOURCE_COUNTS = """
SELECT h.OnlineOrderFlag, COUNT_BIG(*)
FROM Sales.SalesOrderHeader AS h
JOIN Sales.SalesOrderDetail AS d ON d.SalesOrderID = h.SalesOrderID
GROUP BY h.OnlineOrderFlag;
"""

SOURCE_REASONS = """
SELECT sr.SalesOrderID, sr.SalesReasonID, r.Name, r.ReasonType
FROM Sales.SalesOrderHeaderSalesReason AS sr
JOIN Sales.SalesOrderHeader AS h ON h.SalesOrderID = sr.SalesOrderID
JOIN Sales.SalesReason AS r ON r.SalesReasonID = sr.SalesReasonID
WHERE h.OnlineOrderFlag = 1;
"""

ALLOCATION_ERRORS = """
WITH source AS (
    SELECT sales_order_id, max(tax) AS tax, max(freight) AS freight
    FROM stage_sales GROUP BY sales_order_id
), target AS (
    SELECT sales_order_id, sum(tax_amount) AS tax, sum(freight_amount) AS freight
    FROM fact_sales GROUP BY sales_order_id
)
SELECT count(*) FROM source JOIN target USING (sales_order_id)
WHERE source.tax <> target.tax OR source.freight <> target.freight;
"""


def read_sql(filename):
    return (DIRECTORY / filename).read_text(encoding="utf-8")


def copy_rows(cursor, table, rows):
    from psycopg2 import sql

    # PostgreSQL treats unquoted empty CSV fields as NULL and quoted empty fields as text.
    with SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+", encoding="utf-8", newline="") as payload:
        writer = csv.writer(payload, quoting=csv.QUOTE_NOTNULL)
        writer.writerows(rows)
        payload.seek(0)
        query = sql.SQL("COPY {} FROM STDIN WITH (FORMAT CSV)").format(sql.Identifier(table))
        cursor.copy_expert(query, payload)


def refresh(connection, stage, schema, progress=print):
    from psycopg2 import sql

    with connection, connection.cursor() as cursor:
        cursor.execute(STAGING)
        expected = dict(stage(cursor))
        cursor.execute("SELECT online_order, count(*) FROM stage_sales GROUP BY online_order")
        actual = dict(cursor.fetchall())
        if not actual or actual != expected:
            raise ValueError("La extracción está vacía o su conteo no coincide con las líneas del origen.")

        progress(f"Extraídas {sum(actual.values()):,} líneas. Transformando dimensiones y medidas…")
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (schema,))
        destination = sql.Identifier(schema)
        cursor.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(destination))
        cursor.execute(sql.SQL("SET LOCAL search_path TO {}, pg_catalog").format(destination))
        cursor.execute(read_sql("esquema.sql"))
        cursor.execute(read_sql("cargar_ventas.sql"))

        progress("Conciliando el origen con las tablas de hechos…")
        cursor.execute("SELECT * FROM conciliacion_powerbi ORDER BY canal")
        summary = cursor.fetchall()
        if any(orders != loaded_orders or lines != loaded_lines or amount != loaded_amount
               for _, orders, loaded_orders, lines, loaded_lines, amount, loaded_amount, _ in summary):
            raise ValueError("La conciliación de pedidos, líneas o importes falló. Carga revertida.")
        cursor.execute(ALLOCATION_ERRORS)
        if cursor.fetchone()[0]:
            raise ValueError("El reparto de impuesto o flete no conserva los totales. Carga revertida.")
    return summary


def run_connections(open_source, postgres_dsn, progress=print, **postgres_parameters):
    import psycopg2

    def stage(destination):
        progress("Extrayendo pedidos, líneas y motivos desde SQL Server…")
        with closing(open_source()) as source, closing(source.cursor()) as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")
            cursor.execute(SOURCE_COUNTS)
            expected = cursor.fetchall()
            cursor.execute(read_sql("extraer_ventas.sql"))
            copy_rows(destination, "stage_sales", cursor)
            cursor.execute(SOURCE_REASONS)
            copy_rows(destination, "stage_reasons", cursor)
        return expected

    progress("Conectando a PostgreSQL…")
    with closing(psycopg2.connect(postgres_dsn, connect_timeout=8, **postgres_parameters)) as connection:
        return refresh(connection, stage, SCHEMA, progress)


def run(source_dsn, postgres_dsn, progress=print, **postgres_parameters):
    import pyodbc

    return run_connections(
        lambda: pyodbc.connect(source_dsn, timeout=8), postgres_dsn, progress, **postgres_parameters
    )


def run_sql_login(server, database, sql_user, sql_password, postgres_dsn, progress=print, **postgres_parameters):
    import pymssql

    host, separator, port = server.partition(",")
    return run_connections(
        lambda: pymssql.connect(server=host, port=port if separator else "1433", user=sql_user,
                               password=sql_password, database=database, login_timeout=8, timeout=120),
        postgres_dsn, progress, **postgres_parameters,
    )


def describe(summary, progress=print):
    for channel, _, orders, _, lines, _, amount, _ in summary:
        progress(f"{channel} · {orders:,} pedidos · {lines:,} líneas · {amount:,.2f} de importe")


def error_message(error):
    if isinstance(error, ModuleNotFoundError):
        return f"Falta la dependencia {error.name}. Instala requirements.txt."
    if isinstance(error, (KeyError, ValueError)):
        return str(error)
    if isinstance(error, TypeError):
        return "Ocurrió un error interno de la aplicación (TypeError)."
    if error.args and error.args[0] == 18456:
        return "SQL Server rechazó el inicio de sesión (18456). Revisa el usuario y la contraseña de origen."
    # Connection errors can include user-provided connection-string values.
    code = getattr(error, "pgcode", None) or type(error).__name__
    return f"Falló la ejecución ({code}). Verifica el servidor, el controlador y los permisos."


if __name__ == "__main__":
    try:
        postgres_dsn = os.environ["AW_POSTGRES_DSN"]
        if "AW_SQLSERVER_DSN" in os.environ:
            result = run(os.environ["AW_SQLSERVER_DSN"], postgres_dsn)
        else:
            result = run_sql_login(
                os.environ.get("AW_SQL_HOST", "127.0.0.1") + "," + os.environ.get("AW_SQL_PORT", "1433"),
                "AdventureWorks2022", os.environ["AW_SQL_USER"], os.environ["AW_SQL_PASSWORD"], postgres_dsn,
            )
        describe(result)
        evidence = [
            {"canal": channel, "pedidos_origen": orders, "pedidos_cargados": loaded_orders,
             "lineas_origen": lines, "lineas_cargadas": loaded_lines,
             "importe_origen": str(amount), "importe_cargado": str(loaded_amount),
             "cargado_en": timestamp.isoformat()}
            for channel, orders, loaded_orders, lines, loaded_lines, amount, loaded_amount, timestamp in result
        ]
        (DIRECTORY / "conciliacion.json").write_text(
            json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    except Exception as error:
        sys.exit(error_message(error))
