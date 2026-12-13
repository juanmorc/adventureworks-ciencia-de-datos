"""Extrae los conjuntos analíticos de la bodega migrada y del ETL confirmado."""

import json
import os
from collections import defaultdict
from contextlib import closing
from pathlib import Path

import psycopg2


ROOT = Path(__file__).resolve().parents[1]

QUERIES = {
    "Ventas": """
        SELECT canal, pedido_id, detalle_id, to_char(fecha_pedido, 'YYYY-MM'),
               extract(year FROM fecha_pedido)::int, extract(quarter FROM fecha_pedido)::int,
               coalesce(pais_envio, 'N/D'), coalesce(ciudad_envio, 'N/D'),
               coalesce(categoria, 'Sin categoría'), coalesce(subcategoria, 'Sin subcategoría'),
               producto, coalesce(territorio, 'Sin territorio'), promocion, revendedor,
               cliente_id, unidades, importe_bruto, descuento, importe_venta, impuesto, flete,
               fecha_envio - fecha_pedido
        FROM adventureworks_etl.ventas_powerbi
        ORDER BY pedido_id, detalle_id
    """,
    "Inventario": """
        WITH snapshots AS (
            SELECT to_char(i."MovementDate", 'YYYY-MM') AS month,
                   p."EnglishProductName" AS product,
                   coalesce(c."SpanishProductCategoryName", 'Sin categoría') AS category,
                   i."UnitsIn" AS units_in, i."UnitsOut" AS units_out, i."UnitsBalance" AS balance,
                   row_number() OVER (
                       PARTITION BY i."ProductKey", date_trunc('month', i."MovementDate")
                       ORDER BY i."MovementDate" DESC
                   ) AS last_in_month
            FROM "FactProductInventory" i JOIN "DimProduct" p USING ("ProductKey")
            LEFT JOIN "DimProductSubcategory" s USING ("ProductSubcategoryKey")
            LEFT JOIN "DimProductCategory" c USING ("ProductCategoryKey")
        )
        SELECT month, category, product, count(*), sum(units_in), sum(units_out),
               sum(balance) FILTER (WHERE last_in_month = 1), count(*) FILTER (WHERE balance < 0)
        FROM snapshots GROUP BY 1,2,3 ORDER BY 1,2,3
    """,
    "Finanzas": """
        SELECT to_char(f."Date", 'YYYY-MM'), s."ScenarioName", a."AccountType",
               a."AccountDescription", o."OrganizationName", d."DepartmentGroupName", sum(f."Amount"), count(*)
        FROM "FactFinance" f JOIN "DimScenario" s USING ("ScenarioKey")
        JOIN "DimAccount" a USING ("AccountKey") JOIN "DimOrganization" o USING ("OrganizationKey")
        JOIN "DimDepartmentGroup" d USING ("DepartmentGroupKey")
        WHERE NOT EXISTS (SELECT 1 FROM "DimAccount" child WHERE child."ParentAccountKey" = a."AccountKey")
        GROUP BY 1,2,3,4,5,6 ORDER BY 1,2,3,4,5,6
    """,
    "Metas": """
        WITH rows AS (
            SELECT q."CalendarYear" AS year, q."CalendarQuarter" AS quarter, q."EmployeeKey",
                   q."SalesAmountQuota" AS amount, 'Cuota' AS metric
            FROM "FactSalesQuota" q
            UNION ALL
            SELECT extract(year FROM s."OrderDate")::int, extract(quarter FROM s."OrderDate")::int,
                   s."EmployeeKey", s."SalesAmount", 'Ventas'
            FROM "FactResellerSales" s
        )
        SELECT year::text || '-T' || quarter::text, concat(e."FirstName", ' ', e."LastName"),
               metric, sum(amount)
        FROM rows JOIN "DimEmployee" e USING ("EmployeeKey")
        GROUP BY 1,2,3 ORDER BY 1,2,3
    """,
    "Servicio": """
        SELECT to_char("Date", 'YYYY-MM-DD'), "WageType", "Shift", "Calls", "Orders",
               "IssuesRaised", "AutomaticResponses", "AverageTimePerIssue", "ServiceGrade"
        FROM "FactCallCenter" ORDER BY "Date", "Shift", "WageType"
    """,
    "Tipos de cambio": """
        SELECT to_char(f."Date", 'YYYY-MM'), c."CurrencyAlternateKey", count(*),
               sum(f."AverageRate"), sum(f."EndOfDayRate")
        FROM "FactCurrencyRate" f JOIN "DimCurrency" c USING ("CurrencyKey")
        GROUP BY 1,2 ORDER BY 1,2
    """,
    "Motivos": """
        SELECT to_char(f."OrderDate", 'YYYY-MM'), d."SalesReasonName", d."SalesReasonReasonType",
               count(*)
        FROM "FactInternetSalesReason" r JOIN "FactInternetSales" f
          USING ("SalesOrderNumber", "SalesOrderLineNumber")
        JOIN "DimSalesReason" d USING ("SalesReasonKey")
        GROUP BY 1,2,3 ORDER BY 1,2,3
    """,
    "Encuestas": """
        SELECT to_char("Date", 'YYYY-MM'), "EnglishProductCategoryName", "EnglishProductSubcategoryName",
               count(*)
        FROM "FactSurveyResponse" GROUP BY 1,2,3 ORDER BY 1,2,3
    """,
    "Catálogo": """
        SELECT "CultureName", count(*), count(DISTINCT "ProductKey")
        FROM "FactAdditionalInternationalProductDescription"
        GROUP BY 1 ORDER BY 1
    """,
    "Validación": """
        WITH reference AS (
          SELECT 'Internet' canal, count(*) AS lines, count(DISTINCT "SalesOrderNumber") AS orders
          FROM "FactInternetSales"
          UNION ALL
          SELECT 'Revendedores', count(*), count(DISTINCT "SalesOrderNumber") FROM "FactResellerSales"
        )
        SELECT c.canal, c.pedidos_origen, c.pedidos_cargados, r.orders,
               c.lineas_origen, c.lineas_cargadas, r.lines,
               c.lineas_cargadas - r.lines, c.importe_cargado
        FROM adventureworks_etl.conciliacion_powerbi c JOIN reference r USING (canal)
        ORDER BY 1
    """,
}


def extract():
    snapshot = {}
    with closing(psycopg2.connect(os.environ["AW_POSTGRES_DSN"])) as connection, connection.cursor() as cursor:
        cursor.execute("SET search_path TO adventureworks_dw, pg_catalog")
        for name, query in QUERIES.items():
            cursor.execute(query)
            snapshot[name] = cursor.fetchall()
            if not snapshot[name]:
                raise ValueError(f"El conjunto {name} está vacío.")
            print(f"{name}: {len(snapshot[name]):,} filas de análisis", flush=True)

        commercial = defaultdict(lambda: [set(), 0, 0, 0])
        for row in snapshot["Ventas"]:
            stats = commercial[row[0]]
            stats[0].add(row[1])
            stats[1] += 1
            stats[2] += row[15]
            stats[3] += row[18]
        for channel, _, orders, _, _, lines, _, _, amount in snapshot["Validación"]:
            ids, line_count, units, total = commercial[channel]
            if (len(ids), line_count, total) != (orders, lines, amount):
                raise ValueError(f"Las ventas de {channel} no coinciden con el ETL.")
            print(f"{channel}: {orders:,} pedidos, {lines:,} líneas, {units:,} unidades, {total:,.2f}")

    migration = json.loads((ROOT / "entrega3" / "conciliacion.json").read_text(encoding="utf8"))
    snapshot["Cobertura"] = [
        (row["tabla"], "Hecho" if row["tabla"].startswith("Fact") else
         "Dimensión" if row["tabla"].startswith("Dim") else "Auxiliar",
         row["sql_server"], row["postgresql"])
        for row in migration["conciliacion"]
    ]
    path = ROOT / ".tmp" / "adventureworks_snapshot.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(snapshot, ensure_ascii=False, default=str, separators=(",", ":")), encoding="utf8")
    print(path)


if __name__ == "__main__":
    extract()
