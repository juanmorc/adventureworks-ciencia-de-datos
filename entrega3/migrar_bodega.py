"""Copia tablas, claves y filas de AdventureWorksDW2022 a PostgreSQL."""

import csv
import json
import os
import sys
from collections import defaultdict
from contextlib import closing
from pathlib import Path

import pymssql
import psycopg2
from psycopg2 import sql

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "entrega4"))
from etl import copy_rows


SCHEMA = "adventureworks_dw"
META = Path(__file__).resolve().parents[1] / "entrega2" / "metadata"
TYPES = {
    "bit": "boolean", "char": "text", "date": "date", "datetime": "timestamp",
    "float": "double precision", "int": "integer", "money": "numeric(19,4)",
    "nchar": "text", "nvarchar": "text", "real": "real", "smallint": "smallint",
    "sysname": "text", "tinyint": "smallint", "varbinary": "bytea",
    "varchar": "text", "xml": "xml",
}


def catalog(filename):
    with (META / filename).open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source, delimiter="|"))


def identifiers(names):
    return sql.SQL(", ").join(map(sql.Identifier, names))


def quote_ms(identifier):
    return "[" + identifier.replace("]", "]]") + "]"


def open_dw():
    return pymssql.connect(
        server=os.environ.get("AW_SQL_HOST", "127.0.0.1"),
        port=os.environ.get("AW_SQL_PORT", "1433"),
        user=os.environ["AW_SQL_USER"], password=os.environ["AW_SQL_PASSWORD"],
        database="AdventureWorksDW2022", login_timeout=10, timeout=120,
    )


def migrate():
    tables, pk, fk = defaultdict(list), defaultdict(list), defaultdict(list)
    for row in catalog("04_columnas.txt"):
        tables[row["tabla"]].append(row)
    for row in catalog("05_primary_keys.txt"):
        pk[row["tabla"]].append(row)
    for row in catalog("06_foreign_keys.txt"):
        fk[(row["tabla_hija"], row["tabla_padre"], row["nombre_fk"])].append(row)

    results = []
    with (closing(open_dw()) as ms, closing(psycopg2.connect(os.environ["AW_POSTGRES_DSN"])) as pg,
          closing(ms.cursor()) as source, pg, pg.cursor() as target):
        target.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(SCHEMA)))
        target.execute(sql.SQL("SET LOCAL search_path TO {}, pg_catalog").format(sql.Identifier(SCHEMA)))
        source.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")
        source.execute("SELECT name FROM sys.tables WHERE schema_id = SCHEMA_ID('dbo')")
        if set(tables) != {name for name, in source.fetchall()}:
            raise ValueError("El catálogo local y las tablas de SQL Server difieren.")

        for table, columns in tables.items():
            declarations = [
                sql.SQL("{} {}{}").format(
                    sql.Identifier(col["columna"]), sql.SQL(TYPES[col["tipo"]]),
                    sql.SQL("" if col["admite_null"] == "True" else " NOT NULL")
                ) for col in columns
            ]
            keys = sorted(pk[table], key=lambda item: int(item["ordinal"]))
            if keys:
                declarations.append(sql.SQL("PRIMARY KEY ({})").format(
                    identifiers(item["columna_pk"] for item in keys)
                ))
            target.execute(sql.SQL("CREATE TABLE {} ({})").format(
                sql.Identifier(table), sql.SQL(", ").join(declarations)
            ))
            fields = []
            binary_positions = []
            for index, col in enumerate(columns):
                quoted = quote_ms(col["columna"])
                fields.append(f"CONVERT(nvarchar(max), {quoted})" if col["tipo"] == "xml" else quoted)
                if col["tipo"] == "varbinary":
                    binary_positions.append(index)
            source.execute(f"SELECT {', '.join(fields)} FROM dbo.{quote_ms(table)}")
            if binary_positions:
                def encode_binary():
                    for row in source:
                        values = list(row)
                        for position in binary_positions:
                            if values[position] is not None:
                                values[position] = "\\x" + values[position].hex()
                        yield values

                copy_rows(target, table, encode_binary())
            else:
                copy_rows(target, table, source)

            source.execute(f"SELECT COUNT_BIG(*) FROM dbo.{quote_ms(table)}")
            original = source.fetchone()[0]
            target.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table)))
            loaded = target.fetchone()[0]
            if original != loaded:
                raise ValueError(f"Conteo distinto en {table}: {original} frente a {loaded}.")
            results.append({"tabla": table, "sql_server": original, "postgresql": loaded})
            print(f"{table}: {loaded:,}", flush=True)

        for (child, parent, name), keys in fk.items():
            target.execute(sql.SQL("ALTER TABLE {} ADD CONSTRAINT {} FOREIGN KEY ({}) REFERENCES {} ({})").format(
                sql.Identifier(child), sql.Identifier(name),
                identifiers(k["columna_hija"] for k in keys),
                sql.Identifier(parent), identifiers(k["columna_padre"] for k in keys)
            ))
    return {"esquema": SCHEMA, "tablas": len(results), "claves_primarias": sum(bool(v) for v in pk.values()),
            "claves_foraneas": len(fk), "filas": sum(item["postgresql"] for item in results),
            "conciliacion": results}


if __name__ == "__main__":
    report = migrate()
    path = Path(__file__).with_name("conciliacion.json")
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print(f"Migración confirmada: {report['tablas']} tablas y {report['filas']:,} filas.")
