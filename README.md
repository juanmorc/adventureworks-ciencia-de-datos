# AdventureWorks 2022

Código del proyecto de Introducción a Ciencia de Datos. La migración copia la bodega dimensional de SQL Server a PostgreSQL. El ETL construye los datamarts de Internet y revendedores desde la base operacional.

## Documentación principal

| Documento | Qué contiene |
|---|---|
| [`INFORME_ETL_VISUALIZACION.md`](INFORME_ETL_VISUALIZACION.md) | **Informe de las entregas 4 y 5**: diseño de los *data marts*, dimensiones y medidas, el ETL paso a paso, validación de la carga y descripción del informe Power BI |
| [`entrega4/README.md`](entrega4/README.md) | Cómo correr el ETL y sus controles |
| [`entrega5/README.md`](entrega5/README.md) | Páginas del informe Power BI y cómo regenerarlo/verificarlo |

## Reproducción

1. Restaure AdventureWorks2022 y AdventureWorksDW2022 en SQL Server. Los respaldos de ejemplo están disponibles en la [documentación de Microsoft](https://learn.microsoft.com/sql/samples/adventureworks-install-configure). Ejecute las consultas de entrega1/sql y entrega2/sql desde SSMS.
2. Cree una base PostgreSQL de prueba. Desde la raíz, con Python 3.12 o superior, ejecute `python -m pip install -r entrega4/requirements.txt`. Configure AW_SQL_HOST, AW_SQL_PORT, AW_SQL_USER, AW_SQL_PASSWORD y AW_POSTGRES_DSN para las instancias locales.
3. Ejecute `python entrega3/migrar_bodega.py` en una base sin el esquema adventureworks_dw. Ejecute `python entrega4/etl.py` para cargar adventureworks_etl. La segunda carga reemplaza los datos de este esquema.
4. Para regenerar el proyecto de Power BI ejecute, en orden, `python entrega5/preparar_datos.py`, `python entrega5/crear_powerbi.py` y `python entrega5/conectar_informe.py --servidor localhost:5432 --base NOMBRE_BASE`, ajustando la conexión. Abra el PBIP generado en entrega5/Informe conectado.
5. Ejecute `python entrega5/verificar.py` y consulte entrega5/verificacion.json. La consulta entrega5/control_ssms.sql permite repetir el contraste por canal en SSMS.

El archivo de entrega del campus incluye el informe PBIX con datos incorporados y la copia de PostgreSQL. Para restaurar la copia en una base nueva utilice `pg_restore --no-owner --no-privileges --exit-on-error -d NOMBRE_BASE AdventureWorks_PostgreSQL.dump`.
