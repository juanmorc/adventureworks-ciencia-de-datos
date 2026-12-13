"""Datos ficticios para probar la transformación y la carga en PostgreSQL."""

import os
from contextlib import closing

from etl import DEMO_SCHEMA, copy_rows, refresh


def stage_example(cursor):
    records = [
        (True, 1, 10, 2, "20.00", "2.0001", "1.1111"),
        (True, 1, 20, 1, "10.00", "2.0001", "1.1111"),
        (False, 2, 30, 2, "18.00", "3.5000", "2.5000"),
        (False, 3, 40, 1, "0", "0.0001", "0.0001"),
        (False, 3, 50, 1, "0", "0.0001", "0.0001"),
    ]
    rows = [
        (online, order, detail, f"SO{order}", "2022-01-01", "2022-01-05", None,
         100, "BK-100", 'Bicicleta, edición "demo"', "Bicicletas", "Montaña", "2.50",
         500 if online else 501, None if online else 600, None if online else "Tienda de ejemplo",
         None if online else 700, None if online else "Representante",
         1, "Sin promoción", 1, "Norte", "US", "Norteamérica", "USD", "US Dollar", 1,
         quantity, "0" if amount == "0" else "10", "0.1" if amount == "18.00" else "0",
         amount, tax, freight, "Seattle", "US")
        for online, order, detail, quantity, amount, tax, freight in records
    ]
    copy_rows(cursor, "stage_sales", rows)
    copy_rows(cursor, "stage_reasons", [(1, 1, "Precio", "Otro"), (1, 2, "Calidad", "Otro")])
    return [(True, 2), (False, 3)]


def load_example(postgres_dsn, progress=print, **postgres_parameters):
    import psycopg2

    progress("Usando datos ficticios en el esquema de demostración…")
    with closing(psycopg2.connect(postgres_dsn, connect_timeout=8, **postgres_parameters)) as connection:
        return refresh(connection, stage_example, DEMO_SCHEMA, progress)


def self_test(dsn):
    from decimal import Decimal

    import psycopg2

    with closing(psycopg2.connect(dsn, connect_timeout=8)) as connection:
        for _ in range(2):
            summary = refresh(connection, stage_example, DEMO_SCHEMA)
            assert [(row[0], row[2], row[4], row[6]) for row in summary] == [
                ("Internet", 1, 2, Decimal("30")),
                ("Revendedores", 2, 3, Decimal("18")),
            ]

        def invalid_promotion(cursor):
            expected = stage_example(cursor)
            cursor.execute("UPDATE stage_sales SET promotion_name = NULL WHERE sales_order_id = 2")
            return expected

        try:
            refresh(connection, invalid_promotion, DEMO_SCHEMA)
        except psycopg2.errors.NotNullViolation:
            pass
        else:
            raise AssertionError("Se esperaba el rechazo de una dimensión inválida.")

        with connection, connection.cursor() as cursor:
            cursor.execute("SELECT count(*), sum(importe_venta) FROM adventureworks_etl_demo.ventas_powerbi")
            assert cursor.fetchone() == (5, Decimal("48"))
            cursor.execute("SELECT count(*) FROM adventureworks_etl_demo.bridge_internet_sales_reason")
            assert cursor.fetchone() == (4,)
            cursor.execute("""
                SELECT sales_order_id, sum(tax_amount), sum(freight_amount)
                FROM adventureworks_etl_demo.fact_sales
                GROUP BY sales_order_id ORDER BY sales_order_id
            """)
            assert cursor.fetchall() == [
                (1, Decimal("2.0001"), Decimal("1.1111")),
                (2, Decimal("3.5000"), Decimal("2.5000")),
                (3, Decimal("0.0001"), Decimal("0.0001")),
            ]
    print("Prueba aprobada: dos cargas, conciliación, motivos, impuestos, flete y reversión ante error.")


if __name__ == "__main__":
    self_test(os.environ["AW_POSTGRES_TEST_DSN"])
