"""Contrasta consultas SSMS y vistas de Power BI, incluso para un pedido con varios motivos."""
import json
import os
import re
from contextlib import closing
from pathlib import Path

import psycopg2
import pymssql

ROOT = Path(__file__).resolve().parents[1]


def run_script(cursor, path):
    rows = []
    for batch in re.split(r"^\s*GO\s*$", path.read_text(encoding="utf-8-sig"), flags=re.I | re.M):
        if batch.strip():
            cursor.execute(batch)
            while True:
                if cursor.description:
                    rows = cursor.fetchall()
                if not cursor.nextset():
                    break
    return rows


def verify():
    with closing(pymssql.connect(os.environ["AW_SQL_HOST"], os.environ["AW_SQL_USER"],
                 os.environ["AW_SQL_PASSWORD"], port=os.environ["AW_SQL_PORT"],
                 database="AdventureWorks2022")) as ms, closing(psycopg2.connect(os.environ["AW_POSTGRES_DSN"])) as pg:
        src, dst = ms.cursor(), pg.cursor()
        catalog = {}
        for delivery in ("entrega1", "entrega2"):
            for path in sorted((ROOT / delivery / "sql").glob("*.sql")):
                catalog[str(path.relative_to(ROOT))] = len(run_script(src, path))
        order = run_script(src, ROOT / "entrega1/sql/12_seguimiento_pedido.sql")
        totals = run_script(src, ROOT / "entrega5/control_ssms.sql")
        dst.execute("""SELECT "Canal", count(DISTINCT "Pedido ID"), count(*), sum("Unidades"),
            sum("Importe neto"), seleccion FROM adventureworks_etl.bi_ventas
            CROSS JOIN LATERAL (SELECT 'Total' seleccion UNION ALL SELECT '2013 Northwest'
            WHERE "Año"=2013 AND "Territorio"='Northwest') a GROUP BY 1,6 ORDER BY 6,1""")
        if totals != dst.fetchall() or len(totals) != 4:
            raise ValueError("Diferencia en los indicadores de la vista de Power BI.")
        dst.execute("""SELECT "Detalle ID","Cliente ID","Producto","Canal","Unidades","Importe neto",
            "Impuesto","Flete" FROM adventureworks_etl.bi_ventas WHERE "Pedido ID"=%s ORDER BY 1""",
            (order[0][0],))
        detail = dst.fetchall()
        if [(r[1], r[2], r[3], 'Internet', r[5], r[6]) for r in order] != [r[:6] for r in detail]:
            raise ValueError("Diferencia en el detalle del pedido.")
        if (sum(r[6] for r in detail), sum(r[7] for r in detail)) != order[0][7:9]:
            raise ValueError("El reparto difiere de la cabecera.")
        dst.execute("""SELECT count(DISTINCT v.pedido_id), sum(v.importe_venta)
            FROM adventureworks_etl.ventas_powerbi v
            WHERE v.pedido_id=%s AND EXISTS (SELECT 1 FROM adventureworks_etl.bridge_internet_sales_reason
                          WHERE sales_order_detail_id=v.detalle_id AND sales_order_id=v.pedido_id)
            """, (order[0][0],))
        orders, net = dst.fetchone()
        dst.execute("""SELECT count(DISTINCT reason_id) FROM adventureworks_etl.bridge_internet_sales_reason
            WHERE sales_order_id=%s""", (order[0][0],))
        reasons = dst.fetchone()[0]
        if reasons < 2 or orders != 1 or net != sum(r[6] for r in order):
            raise ValueError("Diferencia al comprobar los motivos.")
        return {"consultas_catalogo_filas": catalog, "controles": [dict(zip(
            ("canal","pedidos","lineas","unidades","venta_neta","seleccion"), row)) for row in totals],
            "pedido": order[0][0], "lineas_pedido": len(order), "motivos": reasons, "neto_pedido": net,
            "impuesto_pedido": order[0][7], "flete_pedido": order[0][8]}


if __name__ == "__main__":
    Path(__file__).with_name("verificacion.json").write_text(
        json.dumps(verify(), ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")

