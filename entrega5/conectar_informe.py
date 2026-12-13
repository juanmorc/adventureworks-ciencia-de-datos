"""Prepara las vistas del informe y genera su proyecto conectado desde el PBIP de sustentación."""
import argparse
import json
import os
import shutil
from contextlib import closing
from pathlib import Path

import psycopg2
from psycopg2 import sql

from preparar_datos import QUERIES, ROOT

SOURCE = ROOT / "Sustentación AdventureWorks"
DEST = Path(__file__).resolve().parent / "Informe conectado"
VIEWS = {
    "Ventas": "bi_ventas", "Inventario": "bi_inventario", "Finanzas": "bi_finanzas",
    "Metas": "bi_metas", "Servicio": "bi_servicio", "Tipos de cambio": "bi_divisas",
    "Motivos": "bi_motivos", "Encuestas": "bi_encuestas", "Catálogo": "bi_catalogo",
    "Validación": "bi_validacion",
}


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def m_literal(value):
    return '"' + value.replace('#', '#(#)').replace('"', '""') + '"'


def build(server, database):
    model_file = Path("AdventureWorks.SemanticModel/model.bim")
    document = json.loads((SOURCE / model_file).read_text(encoding="utf-8-sig"))
    model = document["model"]
    model["expressions"] = [
        {"name": key, "kind": "m", "expression": m_literal(value) +
         ' meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'}
        for key, value in [("ServidorPostgreSQL", server), ("BasePostgreSQL", database)]
    ]
    with closing(psycopg2.connect(os.environ["AW_POSTGRES_DSN"])) as connection, connection, connection.cursor() as cursor:
        cursor.execute("SET LOCAL search_path TO adventureworks_dw, pg_catalog")
        for table in model["tables"]:
            name = table["name"]
            if name == "Cobertura":  # Evidencia de la migración incluida en el informe original.
                continue
            view = VIEWS[name]
            fields = [sql.Identifier(col["sourceColumn"]) for col in table["columns"]]
            cursor.execute(sql.SQL("CREATE OR REPLACE VIEW adventureworks_etl.{} ({}) AS ").format(
                sql.Identifier(view), sql.SQL(", ").join(fields)) + sql.SQL(QUERIES[name]))
            table["partitions"][0]["source"] = {"type": "m", "expression": [
                "let",
                "    Origen = PostgreSQL.Database(ServidorPostgreSQL, BasePostgreSQL),",
                f'    Datos = Origen{{[Schema="adventureworks_etl",Item="{view}"]}}[Data]',
                "in", "    Datos",
            ]}
    DEST.mkdir(exist_ok=True)
    shutil.copy2(SOURCE / "AdventureWorks.pbip", DEST)
    for part in ["AdventureWorks.Report", "AdventureWorks.SemanticModel"]:
        shutil.copytree(SOURCE / part, DEST / part, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns(".pbi", ".platform", "model.bim"))
    write_json(DEST / model_file, document)
    for index, field in [(3, "Producto"), (4, "Territorio")]:
        path = DEST / f"AdventureWorks.Report/definition/pages/Resumen/visuals/Filtro{index}/visual.json"
        visual = json.loads(path.read_text(encoding="utf-8-sig"))
        projection = visual["visual"]["query"]["queryState"]["Values"]["projections"][0]
        projection["field"]["Column"]["Property"] = field
        projection.update(queryRef=f"Ventas.{field}", nativeQueryRef=field)
        write_json(path, visual)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--servidor", default="127.0.0.1:55438")
    parser.add_argument("--base", default="aw_validacion")
    args = parser.parse_args()
    build(args.servidor, args.base)
