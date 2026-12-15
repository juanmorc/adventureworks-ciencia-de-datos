# ETL de ventas de AdventureWorks

> Diseño (dimensiones, grano y medidas), transformaciones y validación de esta
> entrega, junto con el módulo de visualización: [`../INFORME_ETL_VISUALIZACION.md`](../INFORME_ETL_VISUALIZACION.md).

En Windows, abre [Abrir ETL.cmd](Abrir%20ETL.cmd). Para instalar y ejecutar desde esta carpeta con Python 3.12 o posterior:

    python -m pip install -r requirements.txt
    python app.py

La aplicación pide la conexión a AdventureWorks2022 en SQL Server y el destino en PostgreSQL. Con un usuario de SQL Server usa pymssql. Para autenticación de Windows usa el controlador ODBC indicado. El botón **Cargar ejemplo en PostgreSQL** escribe en un esquema independiente.

La corrida de sustentación usó SQL Server local en el puerto 1433 y PostgreSQL local en el puerto 55438, base postgres. Si se usa otro servidor o se restaura el respaldo en una base distinta, ingresa sus parámetros en la aplicación.

## Datos y controles

- SalesOrderHeader se une con SalesOrderDetail. OnlineOrderFlag dirige cada línea a fact_internet_sales o fact_reseller_sales. El identificador del detalle determina el orden de las líneas dentro de cada pedido.
- Las dos tablas de hechos comparten calendario, producto, promoción, territorio y moneda. Internet usa cliente. Revendedores usa tienda y empleado. El puente de motivos conserva las asociaciones de Internet.
- Cada fila conserva cantidad, precio unitario, porcentaje de descuento, importe bruto, descuento, importe neto, impuesto y flete. El impuesto y el flete se reparten a cuatro decimales, conservando el monto original de cada pedido. El costo de producto corresponde al valor del catálogo en el momento de extracción.
- La carga reemplaza los datos del esquema adventureworks_etl dentro de una transacción y serializa corridas concurrentes. Si falla una restricción o la conciliación, PostgreSQL revierte la carga.
- Power BI puede importar las vistas ventas_powerbi y conciliacion_powerbi del esquema adventureworks_etl. El informe de la sustentación incorpora una instantánea de esta carga.

## Ejecución sin interfaz

Configura AW_POSTGRES_DSN, AW_SQL_USER y AW_SQL_PASSWORD. AW_SQL_HOST y AW_SQL_PORT se pueden ajustar. Para autenticación de Windows configura AW_SQLSERVER_DSN en lugar de las variables de usuario SQL.

    python etl.py

La ejecución exitosa escribe [conciliacion.json](conciliacion.json). Para repetir la prueba con datos ficticios configura AW_POSTGRES_TEST_DSN y ejecuta **python muestra.py**.
