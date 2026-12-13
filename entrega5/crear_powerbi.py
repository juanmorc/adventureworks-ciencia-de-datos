"""Genera el informe Power BI portátil desde los datos verificados de PostgreSQL."""

import base64
import csv
import io
import json
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "Sustentación AdventureWorks"
NAME = "AdventureWorks"
REPORT = f"{NAME}.Report"
MODEL = f"{NAME}.SemanticModel"
DEFINITION = f"{REPORT}/definition"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"
MONEY, INTEGER, PERCENT = "$#,0.00", "#,0", "0.0%"
DATA = {}
PAGES = []


def save(path, content, schema=None):
    file = DEST / path
    file.parent.mkdir(parents=True, exist_ok=True)
    if schema:
        content = {"$schema": f"{SCHEMA}/{schema}/schema.json", **content}
    file.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def table(name, columns, measures, description):
    rows = DATA[name]
    assert rows and all(len(row) == len(columns) for row in rows), name
    types = {"s": ("string", "type text"), "i": ("int64", "Int64.Type"),
             "m": ("double", "type number"), "n": ("double", "type number")}
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(col for col, _ in columns)
    writer.writerows(rows)
    compressor = zlib.compressobj(level=7, wbits=-15)
    encoded = base64.b64encode(compressor.compress(buffer.getvalue().encode("utf-8")) +
                               compressor.flush()).decode("ascii")
    chunks = [f'        "{encoded[start:start + 10000]}"'
              for start in range(0, len(encoded), 10000)]
    column_types = ", ".join(f'{{"{col}", {types[kind][1]}}}' for col, kind in columns)
    return {
        "name": name,
        "description": description,
        "columns": [
            {"name": col, "dataType": types[kind][0], "sourceColumn": col, "summarizeBy": "none"}
            for col, kind in columns
        ],
        "measures": [{"name": label, "expression": dax, "formatString": fmt}
                     for label, dax, fmt in measures],
        "partitions": [{"name": name, "mode": "import", "source": {"type": "m", "expression": [
            "let",
            "    Base64 = Text.Combine({",
            ",\n".join(chunks),
            '    }),',
            "    Bytes = Binary.Decompress(Binary.FromText(Base64, BinaryEncoding.Base64), Compression.Deflate),",
            f'    Csv = Csv.Document(Bytes, [Delimiter=",", Columns={len(columns)}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            "    Cabeceras = Table.PromoteHeaders(Csv, [PromoteAllScalars=true]),",
            f'    Tipos = Table.TransformColumnTypes(Cabeceras, {{{column_types}}}, "en-US")',
            "in",
            "    Tipos",
        ]}}],
    }


def tables():
    return [
        table("Ventas", [
            ("Canal", "s"), ("Pedido ID", "i"), ("Detalle ID", "i"), ("Mes", "s"), ("Año", "i"),
            ("Trimestre", "i"), ("País de envío", "s"), ("Ciudad de envío", "s"), ("Categoría", "s"),
            ("Subcategoría", "s"), ("Producto", "s"), ("Territorio", "s"), ("Promoción", "s"),
            ("Revendedor", "s"), ("Cliente ID", "i"), ("Unidades", "i"), ("Importe bruto", "m"),
            ("Descuento", "m"), ("Importe neto", "m"), ("Impuesto", "m"), ("Flete", "m"),
            ("Días a despacho", "i"),
        ], [
            ("Ventas netas", "SUM(Ventas[Importe neto])", MONEY),
            ("Pedidos", "DISTINCTCOUNT(Ventas[Pedido ID])", INTEGER),
            ("Unidades vendidas", "SUM(Ventas[Unidades])", INTEGER),
            ("Ticket promedio", "DIVIDE([Ventas netas], [Pedidos])", MONEY),
            ("Descuento total", "SUM(Ventas[Descuento])", MONEY),
            ("% de descuento", "DIVIDE([Descuento total], SUM(Ventas[Importe bruto]))", PERCENT),
            ("% del canal", "DIVIDE([Ventas netas], CALCULATE([Ventas netas], REMOVEFILTERS(Ventas[Canal])))", PERCENT),
            ("Días promedio a despacho", "AVERAGEX(VALUES(Ventas[Pedido ID]), CALCULATE(MAX(Ventas[Días a despacho])))", "0.0"),
            ("Ventas principales ciudades",
             "IF(RANKX(ALLSELECTED(Ventas[Ciudad de envío]), [Ventas netas], , DESC, DENSE) <= 10, [Ventas netas])", MONEY),
            ("Ventas principales revendedores",
             'IF(LEN(TRIM(SELECTEDVALUE(Ventas[Revendedor], ""))) > 0 && RANKX(FILTER(ALLSELECTED(Ventas[Revendedor]), LEN(TRIM(Ventas[Revendedor])) > 0), [Ventas netas], , DESC, DENSE) <= 10, [Ventas netas])',
             MONEY),
        ], "Ventas operacionales procesadas por el ETL. Una fila por línea de pedido. País y ciudad corresponden al envío."),
        table("Inventario", [("Mes", "s"), ("Categoría", "s"), ("Producto", "s"), ("Filas diarias", "i"),
                             ("Entradas", "i"), ("Salidas", "i"), ("Saldo de cierre", "i"), ("Saldos negativos", "i")], [
            ("Unidades ingresadas", "SUM(Inventario[Entradas])", INTEGER),
            ("Unidades salientes", "SUM(Inventario[Salidas])", INTEGER),
            ("Saldo al último mes", "VAR Ultimo = MAX(Inventario[Mes]) RETURN CALCULATE(SUM(Inventario[Saldo de cierre]), Inventario[Mes] = Ultimo)", INTEGER),
            ("Registros con saldo negativo", "SUM(Inventario[Saldos negativos])", INTEGER),
        ], "Bodega original. Entradas y salidas aditivas. Saldo del último día registrado por producto y mes."),
        table("Finanzas", [("Mes", "s"), ("Escenario", "s"), ("Clase de cuenta", "s"), ("Cuenta", "s"),
                          ("Organización", "s"), ("Departamento", "s"), ("Importe", "n"), ("Filas", "i")], [
            ("Importe de cuentas", "SUM(Finanzas[Importe])", "#,0"),
            ("Ingresos reales",
             'VAR Org = IF(ISFILTERED(Finanzas[Organización]), SELECTEDVALUE(Finanzas[Organización]), "Southeast Division") '
             'RETURN CALCULATE([Importe de cuentas], Finanzas[Organización] = Org, Finanzas[Escenario] = "Actual", Finanzas[Clase de cuenta] = "Revenue")', "#,0"),
            ("Ingresos presupuestados",
             'VAR Org = IF(ISFILTERED(Finanzas[Organización]), SELECTEDVALUE(Finanzas[Organización]), "Southeast Division") '
             'RETURN CALCULATE([Importe de cuentas], Finanzas[Organización] = Org, Finanzas[Escenario] = "Budget", Finanzas[Clase de cuenta] = "Revenue")', "#,0"),
        ], "Importes de cuentas hoja. Las cifras siguen la moneda de cada organización; no se consolidan como USD."),
        table("Metas", [("Trimestre", "s"), ("Vendedor", "s"), ("Tipo", "s"), ("Importe", "m")], [
            ("Cuota de ventas", 'CALCULATE(SUM(Metas[Importe]), Metas[Tipo] = "Cuota")', MONEY),
            ("Ventas a revendedores DW", 'CALCULATE(SUM(Metas[Importe]), Metas[Tipo] = "Ventas")', MONEY),
            ("% cumplimiento", "DIVIDE([Ventas a revendedores DW], [Cuota de ventas])", PERCENT),
        ], "FactSalesQuota usa año y trimestre declarados. Se compara con los pedidos de FactResellerSales por trimestre calendario."),
        table("Servicio", [("Fecha", "s"), ("Salario", "s"), ("Turno", "s"), ("Llamadas", "i"), ("Pedidos", "i"),
                          ("Incidencias", "i"), ("Respuestas automáticas", "i"), ("Tiempo por incidencia", "n"),
                          ("Grado de servicio", "n")], [
            ("Llamadas atendidas", "SUM(Servicio[Llamadas])", INTEGER),
            ("Incidencias por llamada", "DIVIDE(SUM(Servicio[Incidencias]), [Llamadas atendidas])", PERCENT),
            ("Pedidos de call center", "SUM(Servicio[Pedidos])", INTEGER),
        ], "FactCallCenter, por fecha, tipo de salario y turno."),
        table("Tipos de cambio", [("Mes", "s"), ("Moneda", "s"), ("Observaciones", "i"),
                                ("Suma tasa promedio", "n"), ("Suma tasa de cierre", "n")], [
            ("Tasa promedio por moneda",
             "IF(HASONEVALUE('Tipos de cambio'[Moneda]), DIVIDE(SUM('Tipos de cambio'[Suma tasa promedio]), SUM('Tipos de cambio'[Observaciones])))", "0.0000"),
            ("Días observados", "SUM('Tipos de cambio'[Observaciones])", INTEGER),
        ], "Promedio diario de tasas por moneda. Se requiere una moneda para interpretar el promedio."),
        table("Motivos", [("Mes", "s"), ("Motivo", "s"), ("Tipo de motivo", "s"), ("Registros", "i")], [
            ("Asociaciones de motivo", "SUM(Motivos[Registros])", INTEGER),
        ], "Puente de motivos de Internet. Una línea puede estar vinculada a varios motivos."),
        table("Encuestas", [("Mes", "s"), ("Categoría", "s"), ("Subcategoría", "s"), ("Registros", "i")], [
            ("Respuestas", "SUM(Encuestas[Registros])", INTEGER),
        ], "Respuestas de FactSurveyResponse, por categoría y subcategoría declaradas."),
        table("Catálogo", [("Idioma", "s"), ("Registros", "i"), ("Productos", "i")], [
            ("Descripciones", "SUM('Catálogo'[Registros])", INTEGER),
        ], "Descripciones internacionales. Un producto puede aparecer en varios idiomas."),
        table("Validación", [("Canal", "s"), ("Pedidos OLTP", "i"), ("Pedidos ETL", "i"), ("Pedidos DW", "i"),
                            ("Líneas OLTP", "i"), ("Líneas ETL", "i"), ("Líneas DW", "i"),
                            ("ETL menos DW", "i"), ("Importe ETL", "m")], [
            ("Líneas procesadas", "SUM('Validación'[Líneas ETL])", INTEGER),
            ("Diferencia con el origen", "SUM('Validación'[Líneas ETL]) - SUM('Validación'[Líneas OLTP])", INTEGER),
        ], "Comparación de la carga con el OLTP y con la bodega de referencia independiente."),
        table("Cobertura", [("Tabla", "s"), ("Clase", "s"), ("SQL Server", "i"), ("PostgreSQL", "i")], [
            ("Tablas migradas", "DISTINCTCOUNT(Cobertura[Tabla])", INTEGER),
            ("Filas migradas", "SUM(Cobertura[PostgreSQL])", INTEGER),
            ("Filas en SQL Server", "SUM(Cobertura[SQL Server])", INTEGER),
        ], "Conteos conciliados por tabla después de cargar AdventureWorksDW2022 en PostgreSQL."),
    ]


def column(table_name, field, kind="Column"):
    return {"field": {kind: {"Expression": {"SourceRef": {"Entity": table_name}}, "Property": field}},
            "queryRef": f"{table_name}.{field}", "nativeQueryRef": field}


def measure(table_name, field):
    return column(table_name, field, "Measure")


def literal(value):
    return {"expr": {"Literal": {"Value": value}}}


def solid(color):
    return {"solid": {"color": literal(f"'{color}'")}}


def visual(page, name, position, kind, roles=None, *, title=None, objects=None, sort=None, background=True):
    x, y, width, height = position
    body = {"visualType": kind, "drillFilterOtherVisuals": True}
    if roles:
        body["query"] = {"queryState": {role: {"projections": fields} for role, fields in roles.items()}}
    if sort:
        field, direction = sort
        body["query"]["sortDefinition"] = {"sort": [{"field": field["field"], "direction": direction}]}
    if objects:
        body["objects"] = objects
    container = {"background": [{"properties": {
        "show": literal("true" if background else "false"), "color": solid("#FFFFFF"),
        "transparency": literal("0D"),
    }}]}
    if title:
        container["title"] = [{"properties": {
            "show": literal("true"), "text": literal(f"'{title}'"), "fontSize": literal("13D"),
            "fontColor": solid("#183348"),
        }}]
    body["visualContainerObjects"] = container
    save(f"{DEFINITION}/pages/{page}/visuals/{name}/visual.json", {
        "name": name, "position": {"x": x, "y": y, "z": 0, "height": height, "width": width, "tabOrder": 0},
        "visual": body,
    }, "item/report/definition/visualContainer/2.0.0")


def textbox(page, name, position, *lines, background=False):
    paragraphs = [{"textRuns": [{"value": value, "textStyle": {
        "fontFamily": "Segoe UI Semibold" if size >= 16 else "Segoe UI",
        "fontSize": f"{size}pt", "color": "#132E42" if size >= 16 else "#385367",
    }}]} for value, size in lines]
    visual(page, name, position, "textbox", objects={"general": [{"properties": {"paragraphs": paragraphs}}]},
           background=background)


def page(id, label, title, subtitle):
    PAGES.append(id)
    save(f"{DEFINITION}/pages/{id}/page.json", {
        "name": id, "displayName": label, "displayOption": "FitToPage", "height": 810, "width": 1440,
        "objects": {"background": [{"properties": {"color": solid("#EDF4F7"), "transparency": literal("0D")}}]},
    }, "item/report/definition/page/2.0.0")
    textbox(id, "Titulo", (22, 9, 1386, 91), (title, 29), (subtitle, 13))


def slicers(page, *fields):
    width = (1384 - 10 * (len(fields) - 1)) // len(fields)
    for index, (entity, field) in enumerate(fields):
        visual(page, f"Filtro{index}", (28 + index * (width + 10), 103, width, 57), "slicer",
               {"Values": [column(entity, field)]},
               objects={"data": [{"properties": {"mode": literal("'Dropdown'")}}]})


def cards(page, *fields, y=172):
    width = (1384 - 12 * (len(fields) - 1)) // len(fields)
    for index, (entity, field) in enumerate(fields):
        visual(page, f"Kpi{index}", (28 + index * (width + 12), y, width, 98), "card",
               {"Values": [measure(entity, field)]}, objects={
                   "labels": [{"properties": {"color": solid("#087B73"), "fontSize": literal("28D")}}],
               })


def chart(page, name, box, kind, entity, axis, metrics, title, series=None, value_sort=False):
    x = column(entity, axis)
    y = [measure(entity, value) for value in metrics]
    roles = {"Category": [{**x, "active": True}], "Y": y}
    if series:
        roles["Series"] = [column(entity, series)]
    visual(page, name, box, kind, roles, title=title, sort=(y[0], "Descending") if value_sort else (x, "Ascending"))


def grid(page, name, box, entity, fields, title):
    projections = [measure(entity, item[0]) if isinstance(item, tuple) else column(entity, item) for item in fields]
    visual(page, name, box, "tableEx", {"Values": projections}, title=title, objects={
        "grid": [{"properties": {"textSize": literal("13D")}}],
    })


def footer(page_id, note):
    textbox(page_id, "Fuente", (23, 778, 1390, 30), (note, 10))


def report_pages():
    sales = "Ventas"
    page("Resumen", "Resumen", "AdventureWorks | Ventas por canal",
         "Ventas netas, pedidos, unidades y ticket promedio. Selecciona un canal y compara los mismos indicadores.")
    slicers("Resumen", (sales, "Año"), (sales, "Trimestre"), (sales, "Canal"), (sales, "País de envío"), (sales, "Ciudad de envío"))
    cards("Resumen", (sales, "Ventas netas"), (sales, "Pedidos"), (sales, "Unidades vendidas"), (sales, "Ticket promedio"))
    chart("Resumen", "Tendencia", (28, 285, 865, 267), "lineChart", sales, "Mes", ["Ventas netas"], "Ventas netas mensuales", "Canal")
    chart("Resumen", "Paises", (905, 285, 507, 267), "clusteredBarChart", sales, "País de envío", ["Ventas netas"], "Ventas netas por país de envío", value_sort=True)
    chart("Resumen", "Categorias", (28, 563, 681, 205), "clusteredColumnChart", sales, "Categoría", ["Ventas netas"], "Ventas netas por categoría", value_sort=True)
    chart("Resumen", "Canales", (722, 563, 690, 205), "clusteredColumnChart", sales, "Canal", ["Ventas netas"], "Ventas netas por canal", value_sort=True)
    footer("Resumen", "Fuente: ETL de AdventureWorks2022 en PostgreSQL · Importe neto de la línea antes de impuestos y flete.")

    page("Destinos", "Productos y destinos", "Productos y destinos de envío",
         "Cruza la composición de ventas con los destinos y el tiempo de despacho por pedido.")
    slicers("Destinos", (sales, "Canal"), (sales, "Año"), (sales, "Categoría"), (sales, "País de envío"))
    chart("Destinos", "Subcats", (28, 174, 684, 282), "clusteredBarChart", sales, "Subcategoría", ["Ventas netas"], "Ventas por subcategoría", value_sort=True)
    chart("Destinos", "Ciudades", (725, 174, 687, 282), "clusteredBarChart", sales, "Ciudad de envío", ["Ventas principales ciudades"], "Principales ciudades por ventas", value_sort=True)
    chart("Destinos", "Despacho", (28, 468, 684, 300), "clusteredBarChart", sales, "País de envío", ["Días promedio a despacho"], "Días promedio de pedido a despacho", value_sort=True)
    grid("Destinos", "Detalle", (725, 468, 687, 300), sales, ["Categoría", ("Ventas netas",), ("Pedidos",), ("Ticket promedio",)], "Composición por categoría")
    footer("Destinos", "Las órdenes se cuentan una vez por contexto. Un pedido con varias categorías puede aparecer en más de una fila.")

    page("Promociones", "Promociones", "Promociones y revendedores",
         "Compara descuentos y ventas observadas por promoción. La comparación es descriptiva.")
    slicers("Promociones", (sales, "Canal"), (sales, "Año"), (sales, "Promoción"))
    cards("Promociones", (sales, "Ventas netas"), (sales, "Descuento total"), (sales, "% de descuento"))
    chart("Promociones", "Promos", (28, 286, 680, 341), "clusteredBarChart", sales, "Promoción", ["Descuento total"], "Descuento total por promoción", value_sort=True)
    chart("Promociones", "Resellers", (720, 286, 692, 341), "clusteredBarChart", sales, "Revendedor", ["Ventas principales revendedores"], "Principales revendedores por ventas", value_sort=True)
    grid("Promociones", "Canal", (28, 642, 1384, 126), sales, ["Canal", ("Ventas netas",), ("% de descuento",), ("Pedidos",), ("Ticket promedio",)], "Comparación por canal")
    footer("Promociones", "Descuento efectivo = descuento total / importe bruto. El ranking de revendedores aplica al canal Revendedores.")

    page("Inventario", "Inventario y servicio", "Inventario y centro de llamadas",
         "Movimientos y saldos de inventario acompañados de los indicadores operativos del centro de llamadas.")
    slicers("Inventario", ("Inventario", "Categoría"), ("Inventario", "Mes"), ("Servicio", "Turno"))
    cards("Inventario", ("Inventario", "Saldo al último mes"), ("Inventario", "Registros con saldo negativo"),
          ("Servicio", "Llamadas atendidas"), ("Servicio", "Incidencias por llamada"))
    chart("Inventario", "Movimientos", (28, 286, 680, 254), "lineChart", "Inventario", "Mes",
          ["Unidades ingresadas", "Unidades salientes"], "Entradas y salidas de inventario")
    chart("Inventario", "Saldo", (720, 286, 692, 254), "lineChart", "Inventario", "Mes",
          ["Saldo al último mes"], "Saldo al cierre de cada mes")
    chart("Inventario", "Llamadas", (28, 551, 680, 217), "lineChart", "Servicio", "Fecha",
          ["Llamadas atendidas"], "Llamadas diarias")
    chart("Inventario", "Turnos", (720, 551, 692, 217), "clusteredColumnChart", "Servicio", "Turno",
          ["Pedidos de call center"], "Pedidos del centro de llamadas por turno")
    footer("Inventario", "El saldo es semiaditivo y se toma al cierre. Los saldos negativos se muestran como hallazgo de calidad.")

    page("Finanzas", "Finanzas y metas", "Finanzas y metas comerciales",
         "Resultados y presupuesto por organización. Cuotas y ventas de la bodega dimensional por trimestre.")
    slicers("Finanzas", ("Finanzas", "Organización"), ("Finanzas", "Departamento"), ("Metas", "Vendedor"))
    chart("Finanzas", "Ingresos", (28, 175, 1384, 266), "lineChart", "Finanzas", "Mes",
          ["Ingresos reales", "Ingresos presupuestados"], "Ingresos registrados y presupuestados, cuentas hoja")
    chart("Finanzas", "Cuotas", (28, 455, 790, 308), "clusteredColumnChart", "Metas", "Trimestre",
          ["Ventas a revendedores DW", "Cuota de ventas"], "Ventas a revendedores y cuotas declaradas")
    grid("Finanzas", "Vendedores", (831, 455, 581, 308), "Metas",
         ["Vendedor", ("Ventas a revendedores DW",), ("Cuota de ventas",), ("% cumplimiento",)], "Comparación por vendedor")
    footer("Finanzas", "Sin filtro se muestra Southeast Division. Selecciona una organización para ver su moneda. Las cuotas usan los períodos declarados.")

    page("Clientes", "Motivos, encuestas y moneda", "Motivos, encuestas, catálogo y divisas",
         "Explora los procesos complementarios de la bodega. Cada panel conserva su propia granularidad.")
    slicers("Clientes", ("Motivos", "Tipo de motivo"), ("Encuestas", "Categoría"), ("Tipos de cambio", "Moneda"))
    chart("Clientes", "Motivos", (28, 175, 680, 290), "clusteredBarChart", "Motivos", "Motivo",
          ["Asociaciones de motivo"], "Motivos de compra en Internet", value_sort=True)
    chart("Clientes", "Encuestas", (720, 175, 692, 290), "clusteredBarChart", "Encuestas", "Subcategoría",
          ["Respuestas"], "Respuestas por subcategoría", value_sort=True)
    chart("Clientes", "Catalogo", (28, 478, 680, 284), "clusteredBarChart", "Catálogo", "Idioma",
          ["Descripciones"], "Descripciones internacionales por idioma", value_sort=True)
    chart("Clientes", "Divisas", (720, 478, 692, 284), "lineChart", "Tipos de cambio", "Mes",
          ["Tasa promedio por moneda"], "Tasa promedio mensual · selecciona una moneda")
    footer("Clientes", "Un motivo es una asociación a una línea de pedido. Las tasas se interpretan por moneda y no se promedian entre monedas.")

    page("Auditoria", "ETL y conciliación", "Migración, ETL y conciliación",
         "AdventureWorksDW2022 se migró a PostgreSQL. El ETL obtuvo los datamarts desde AdventureWorks2022 operacional.")
    cards("Auditoria", ("Cobertura", "Tablas migradas"), ("Cobertura", "Filas migradas"),
          ("Validación", "Líneas procesadas"), ("Validación", "Diferencia con el origen"), y=102)
    grid("Auditoria", "Validacion", (28, 214, 1384, 148), "Validación", [
        "Canal", "Pedidos OLTP", "Pedidos ETL", "Pedidos DW", "Líneas OLTP", "Líneas ETL", "Líneas DW", "ETL menos DW",
    ], "Conciliación por canal · el DW oficial es una referencia")
    grid("Auditoria", "Cobertura", (28, 374, 719, 393), "Cobertura",
         ["Tabla", "Clase", "SQL Server", "PostgreSQL"], "Conteo de cada tabla de la bodega migrada")
    textbox("Auditoria", "Interpretacion", (760, 374, 652, 393),
            ("Qué mostrar en la sustentación", 19),
            ("1. El origen guarda cabecera y detalle. OnlineOrderFlag distingue los canales.", 14),
            ("2. El ETL reparte impuesto y flete conservando el total por pedido. Cada fila cargada representa una línea.", 14),
            ("3. Los dos datamarts cuadran con el OLTP. El DW oficial tiene 64 líneas menos de revendedores.", 14),
            ("4. Las páginas comerciales usan la salida del ETL. Las páginas de inventario, finanzas y servicio usan la bodega migrada.", 14),
            background=True)
    footer("Auditoria", "Migración física: 31 tablas, 28 claves primarias y 44 claves foráneas. Conteo de filas verificado tabla por tabla.")


def main():
    global DATA
    DATA = json.loads((ROOT / ".tmp" / "adventureworks_snapshot.json").read_text(encoding="utf-8"))
    save(f"{NAME}.pbip", {"version": "1.0", "artifacts": [{"report": {"path": REPORT}}]},
         "pbip/pbipProperties/1.0.0")
    save(f"{REPORT}/definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{MODEL}"}}},
         "item/report/definitionProperties/2.0.0")
    save(f"{MODEL}/definition.pbism", {"version": "1.0", "settings": {}}, "item/semanticModel/definitionProperties/1.0.0")
    save(f"{MODEL}/model.bim", {"name": NAME, "compatibilityLevel": 1600, "model": {
        "culture": "es-CO", "defaultPowerBIDataSourceVersion": "powerBI_V3", "tables": tables(),
    }})
    save(f"{DEFINITION}/version.json", {"version": "2.0.0"}, "item/report/definition/versionMetadata/1.0.0")
    save(f"{DEFINITION}/report.json", {"themeCollection": {}}, "item/report/definition/report/3.0.0")
    report_pages()
    save(f"{DEFINITION}/pages/pages.json", {"pageOrder": PAGES, "activePageName": PAGES[0]},
         "item/report/definition/pagesMetadata/1.0.0")
    print(DEST / f"{NAME}.pbip")


if __name__ == "__main__":
    main()
