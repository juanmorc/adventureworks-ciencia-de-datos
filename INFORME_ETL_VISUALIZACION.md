---
title: "Proyecto AdventureWorks — Informe de entregas 4 y 5: ETL y visualización"
subtitle: "Introducción a la Ciencia de Datos (750025C) · Universidad del Valle · 2026-II"
author: "Jhon Antony Murillo Olave · Juan Manuel Moreno Correa · Jaider Bermudez Giron"
date: "14 de diciembre de 2026"
lang: es
---

# Informe · ETL a PostgreSQL y módulo de visualización (entregas 4 y 5)

**Grupo:** Jhon Antony Murillo Olave · Juan Manuel Moreno Correa · Jaider Bermudez Giron

**Contenido:** 1 Resumen · 2 Diseño de los *data marts* (dimensiones y medidas) ·
3 El ETL paso a paso · 4 Validación del resultado · 5 Módulo de visualización ·
6 Análisis de los resultados y conclusiones · 7 Migración conservada ·
8 Limitaciones y mejoras · 9 Archivos de esta entrega · 10 Referencias

## 1. Resumen

La solución construye, desde la base operacional `AdventureWorks2022`
(SQL Server), una bodega propia en **PostgreSQL** (esquema
`adventureworks_etl`) con los dos *data marts* del enunciado —**ventas por
Internet** y **ventas a revendedores**— mediante un ETL en **Python**
(`entrega4/etl.py`, con aplicación gráfica opcional en `entrega4/app.py`).
Encima de esa bodega (y de la bodega oficial migrada, entrega 3) se generó el
informe de **Power BI** de la entrega 5 (`AdventureWorks.pbix`, con datos
incorporados): toma decisiones con filtros, KPI en grande y detalle, más una
página de auditoría que concilia el ETL contra el origen y contra la bodega
de Microsoft.

El ETL es **transaccional y repetible**: una sola transacción en PostgreSQL
con *staging* temporal, bloqueo advisory por esquema y reversión completa si
falla cualquier restricción o la conciliación. La corrida de referencia
(13-dic-2026) cargó **60 398 líneas de Internet** y **60 919 de revendedores**,
con pedidos e importes idénticos a la fuente.

## 2. Diseño de los data marts

Siguiendo los cuatro pasos de Kimball:

| Paso | Internet Sales | Reseller Sales |
|---|---|---|
| 1. Proceso | Venta en línea a clientes persona | Venta a tiendas revendedoras mediante vendedor |
| 2. Grano | Una fila por **línea de pedido** en línea | Una fila por **línea de pedido** de revendedor |
| 3. Dimensiones | Fecha (pedido, vencimiento, envío), Producto, Cliente, Promoción, Territorio, Moneda; Motivo de venta (puente) | Fecha (×3), Producto, Revendedor, Empleado, Promoción, Territorio, Moneda |
| 4. Medidas | Cantidad, precio unitario, % descuento, importe bruto, descuento, **importe neto**, impuesto, flete, costo estándar de catálogo, tasa de cambio | Las mismas |

Implementación física (`entrega4/esquema.sql`): una sola tabla particionada
`fact_sales PARTITION BY LIST (online_order)`, con dos particiones que son
los dos hechos —`fact_internet_sales` (`online_order = true`) y
`fact_reseller_sales` (`false`)—, lo cual permite consultar cada *mart* por
separado y compartir el modelo. La PK es
`(online_order, sales_order_id, sales_order_detail_id)` y hay unicidad de
`(online_order, sales_order_id, sales_order_line_number)`, donde el número
de línea se genera en la transformación ordenando por
`SalesOrderDetailID` (la fuente no lo trae). Restricciones `CHECK` garantizan
que Internet lleve cliente y nunca revendedor/empleado, y que revendedores
lleve tienda y empleado y nunca cliente.

### 2.1 Dimensiones que participan

**Conformadas** (una sola tabla compartida por ambos hechos):

| Dimensión | Atributos cargados | Origen en la OLTP |
|---|---|---|
| `dim_date` | fecha (`calendar_date`, PK), año, trimestre, mes; se genera cubriendo orden/vencimiento/envío y sirve los tres roles | Generada (`generate_series`) |
| `dim_product` | `product_id` (PK), número, nombre, categoría, subcategoría | `Production.Product` + subcategoría + categoría |
| `dim_promotion` | `promotion_id` (PK), nombre | `Sales.SpecialOffer` |
| `dim_territory` | `territory_id` (PK), nombre, código de país, grupo | `Sales.SalesTerritory` |
| `dim_currency` | `currency_code` (PK), nombre | `Sales.Currency` (vía tasa de cambio; sin tasa → USD) |

**Solo Internet:** `dim_customer` (`customer_id`, PK), `dim_sales_reason`
(`reason_id`, nombre, tipo) y el puente `bridge_internet_sales_reason`
(una fila por línea × motivo; una orden puede declarar varios motivos).

**Solo revendedores:** `dim_reseller` (`reseller_id`, nombre de la tienda),
`dim_employee` (`employee_id`, cargo del vendedor).

La ciudad y el país de **envío** (`ship_city`, `ship_country`) van
desnormalizados en el hecho, tomados de la dirección de envío de la orden.
Las claves son las **naturales de la fuente** (enteras y estables en
AdventureWorks): se documenta como limitación no usar claves suplentes
ni SCD en las dimensiones de esta versión (ver §8).

### 2.2 Medidas de cada tabla de hechos

Ambos hechos llevan las mismas medidas (el canal es la partición):

| Medida (en `fact_sales`) | Significado | Cálculo |
|---|---|---|
| `quantity` | Unidades de la línea | `SalesOrderDetail.OrderQty` |
| `unit_price` | Precio unitario | `UnitPrice` |
| `unit_price_discount_pct` | % de descuento | `UnitPriceDiscount` |
| `gross_amount` | Importe bruto | cantidad × precio unitario |
| `discount_amount` | Valor del descuento | bruto − `LineTotal` |
| `sales_amount` | **Importe neto de la línea** | `LineTotal` |
| `tax_amount`, `freight_amount` | Impuesto y flete asignados a la línea | Reparto acumulado por pedido (§3) |
| `standard_cost_at_extraction` | Costo estándar del catálogo al extraer | `Product.StandardCost` |
| `exchange_rate` | Tasa de cambio de la moneda destino | `CurrencyRate.AverageRate`; sin tasa → 1 (USD) |

Son hechos transaccionales: cada fila es un evento (una línea vendida) que
ocurre una vez. Las medidas monetarias son aditivas; el precio y el costo
unitarios no se suman (se promedian ponderando por cantidad si hiciera
falta).

## 3. El ETL paso a paso (`entrega4/`)

- **Extraer.** Desde SQL Server (`pyodbc` con autenticación de Windows o
  `pymssql` con usuario SQL, según la configuración —nunca contraseñas en el
  código: van por variables de entorno o se piden en la app—) se lee en una
  transacción `SERIALIZABLE` el encabezado unido con el detalle, producto y
  su jerarquía, cliente/tienda, empleado, promoción, territorio, moneda y
  dirección de envío (`extraer_ventas.sql`), más los motivos declarados. El
  flujo se copia a tablas temporales de *staging* en PostgreSQL sin cargar
  todo en memoria; antes de transformar se verifica que el conteo por canal
  en *staging* coincide con el conteo directo de la fuente.
- **Transformar.** Todo ocurre en SQL dentro de PostgreSQL
  (`cargar_ventas.sql`): se genera `dim_date`; el número de línea por pedido
  con `ROW_NUMBER()`; y el **reparto de impuesto y flete** a las líneas con
  redondeo acumulado por pedido (la fracción se calcula sobre el total
  acumulado y cada línea recibe la diferencia del redondeo anterior), de modo
  que la suma de las líneas reproduce **exacto** el impuesto y el flete de la
  orden a 4 decimales —verificado después con una consulta de errores de
  asignación en `etl.py`—.
- **Cargar.** En la misma transacción, con bloqueo advisory para serializar
  corridas: `TRUNCATE` del esquema y carga de dimensiones → hechos →
  puente → tabla de conciliación `conciliacion_powerbi`. Si la conciliación
  o cualquier restricción falla, la transacción se revierte (no queda carga
  parcial). La app (`app.py`) permite correrlo con interfaz o en modo demo
  sobre un esquema independiente (`adventureworks_etl_demo`, `muestra.py`).
- **Validar.** La propia carga deja la conciliación por canal en
  `conciliacion_powerbi` y el script escribe `conciliacion.json` (ver §4).

## 4. Validación del resultado

Corrida de referencia 13-dic-2026 (`entrega4/conciliacion.json`):

| Canal | Pedidos origen | Pedidos cargados | Líneas origen | Líneas cargadas | Importe origen | Importe cargado |
|---|---:|---:|---:|---:|---:|---:|
| Internet | 27 659 | **27 659** | 60 398 | **60 398** | 29 358 677,220700 | **29 358 677,220700** |
| Revendedores | 3 806 | **3 806** | 60 919 | **60 919** | 80 487 704,179188 | **80 487 704,179188** |

Pruebas adicionales, fuera del ETL:

- **Contraste SSMS ↔ Power BI** (`entrega5/control_ssms.sql` +
  `entrega5/verificar.py` → `verificacion.json`): los totales por canal y el
  subconjunto filtrado *Año = 2013, Territorio = Northwest* coinciden entre
  la OLTP en SSMS y la vista del informe; un pedido de control (con 3 líneas
  y 2 motivos) cuadra en detalle, impuesto (186,7976) y flete (58,3743).
- **Frente a la bodega oficial de Microsoft:** en Internet el ETL coincide
  (60 398 líneas); en revendedores la DW oficial tiene **60 855** frente a
  **60 919** de la OLTP (le faltan 10 órdenes completas y 44 líneas en otras
  13). Nuestro ETL parte de la OLTP, así que carga las 60 919: la página
  *Auditoría* del PBIX muestra esa diferencia por canal. Las fechas de la DW
  de Microsoft van además 153 días antes que las de la OLTP, por lo que la
  comparación se hizo por número de pedido, no por fecha.

## 5. Módulo de visualización (entrega 5)

El informe de Power BI (`entrega5/crear_powerbi.py` genera la definición
PBIP; el `.pbix` de entrega lleva los datos **importados**, así que abre sin
depender de los servidores) se alimenta de dos fuentes:

- `adventureworks_etl.ventas_powerbi`: una fila por línea con canal, fechas,
  producto/categoría/subcategoría, cliente/revendedor/vendedor, territorio,
  país y ciudad de envío, promoción, moneda y tasa, unidades, precios,
  importes, impuesto y flete. Sobre ella: **filtros** (año, trimestre, canal,
  país, ciudad, categoría, promoción), **KPI** en tarjetas (ventas netas,
  pedidos con `DISTINCTCOUNT` del pedido —una orden ocupa varias líneas—,
  unidades y ticket promedio) y **detalle** (tendencia mensual, ventas por
  país/categoría/canal, principales ciudades y revendedores, días promedio
  de pedido a despacho).
- La bodega migrada (`adventureworks_dw`) agregada en `preparar_datos.py`:
  inventario (saldo **semiaditivo**: se toma el último movimiento de cada mes,
  nunca se suma en el tiempo), finanzas por cuentas hoja, metas vs. ventas
  de revendedores por vendedor, centro de llamadas, motivos, encuestas,
  catálogo internacional y tasas de cambio (sin promediar entre monedas).
- La página **Auditoría** muestra la conciliación pedida en la sustentación:
  cobertura de la migración tabla por tabla y, por canal, pedidos/líneas de
  la OLTP vs. ETL vs. DW oficial.

Para regenerar el proyecto PBIP se ejecutan, en orden,
`preparar_datos.py` → `crear_powerbi.py` → `conectar_informe.py` (ver
`README.md` raíz). La verificación completa (catálogo de consultas,
control SSMS y detalle de un pedido con motivos) se repite con
`python entrega5/verificar.py`.

## 6. Análisis de los resultados y conclusiones

### 6.1 Análisis de los resultados

Sobre los datos ya conciliados (§4), el tablero permite responder preguntas
de negocio sin volver a la OLTP. Los hallazgos principales de la corrida de
referencia son:

- **El canal revendedor concentra el valor, el de Internet concentra los
  pedidos.** Revendedores aporta el **73,3 %** de las ventas
  (80 487 704,18 sobre un total de 109 846 381,40) con solo 3 806 pedidos,
  mientras Internet aporta el 26,7 % (29 358 677,22) con 27 659 pedidos. El
  **ticket promedio** lo confirma: **21 147,58** por pedido de revendedor
  frente a **1 061,45** en Internet —la operación mayorista vende mucho
  menos seguido y mucho más grande—.
- **La intensidad por línea es distinta.** Internet mueve 60 398 unidades en
  60 398 líneas (1,0 por línea: compras individuales); revendedores mueve
  214 516 unidades en 60 919 líneas (**3,52 por línea**: pedidos de tienda
  con varias unidades del mismo producto).
- **Internet creció fuerte entre años completos.** Por fecha de pedido,
  Internet pasó de 3 863 120,21 en 2011 (año parcial, desde el 31-may) a
  6 390 599,95 en 2012 y a **10 732 127,33 en 2013 (+67,9 % frente a 2012)**;
  2014 (8 372 829,73) es parcial —los pedidos llegan al 30-jun— y no es
  comparable en bruto. La página *Resumen* del informe muestra esta
  tendencia mensual por canal.
- **Un corte de territorio lo ilustra.** En 2013, *Northwest* sumó 1 837
  pedidos y 1 244 425,44 en Internet, y 216 pedidos y 4 770 749,30 en
  revendedores (4,2 % y 5,9 % de las ventas de su canal, respectivamente):
  el mismo patrón —pocos pedidos, mucho valor— se repite por territorio.
- **Los motivos no inflan las ventas.** Internet registra 64 515
  asociaciones línea×motivo en el puente; como el conteo de pedidos se hace
  con `DISTINCTCOUNT` sobre el pedido, un pedido con varios motivos cuenta
  una sola vez en los KPI (verificado con el pedido de control de §4).

### 6.2 Conclusiones

1. **El ETL cumple el enunciado de la entrega 4**: construye desde la OLTP
   los dos *data marts* con grano de línea de pedido, dimensiones conformadas
   compartidas y las medidas documentadas en §2, y lo hace **sin perder ni
   duplicar una sola línea** (conciliación exacta por canal, §4).
2. **La carga es segura y repetible**: una sola transacción en PostgreSQL con
   reversión ante cualquier falla, reparto de impuesto/flete exacto por
   pedido y evidencia reproducible (`conciliacion.json`).
3. **La visualización (entrega 5) responde el análisis pedido**: filtros,
   KPI en grande y detalle por año, categoría, territorio y canal, más la
   página de auditoría que contrasta el ETL contra la OLTP y contra la
   bodega oficial (diferencia de 64 líneas de revendedores explicada).
4. **La migración conservada** (§7) deja una copia completa y conciliada de
   la bodega oficial en PostgreSQL, útil como referencia de los demás
   procesos (inventario, finanzas, metas) que el tablero explota.
5. **Las limitaciones son conocidas y tienen mejora definida** (§8):
   dimensiones mínimas sin suplentes ni SCD, costo no histórico, PBIX
   importado como foto y carga completa en vez de incremental. Ninguna
   afecta la conciliación de ventas, que es el resultado central.

## 7. Migración de la bodega oficial (entrega 3, conservada como referencia)

Aunque la entrega 3 fue eliminada del cronograma en clase, la migración se
conservó porque las páginas complementarias del informe y la auditoría la
usan como referencia: `entrega3/migrar_bodega.py` copió las **31 tablas** de
`AdventureWorksDW2022` a PostgreSQL (esquema `adventureworks_dw`, 28 PK y
44 FK) conciliando el conteo de **cada tabla** contra SQL Server
(`entrega3/conciliacion.json`; 1 060 820 filas en total). La copia completa
viaja en `AdventureWorks_PostgreSQL.dump` y se restaura con:

```powershell
pg_restore --no-owner --no-privileges --exit-on-error -d NOMBRE_BASE AdventureWorks_PostgreSQL.dump
```

## 8. Limitaciones y mejoras

- **Dimensiones mínimas y claves naturales.** `dim_customer` solo guarda el
  identificador (sin atributos demográficos) y ninguna dimensión usa clave
  suplente ni SCD: el producto conserva una sola versión con su costo de
  catálogo actual. La mejora natural es enriquecer las dimensiones y
  versionar producto (y empleado) como hace la bodega oficial.
- **Costo no histórico.** `standard_cost_at_extraction` es el costo vigente
  al extraer, no el de la fecha de cada venta; por eso la vista de ventas no
  calcula utilidad ni margen (el costo quedó fuera de `ventas_powerbi`).
- **Geografía de envío desnormalizada** en el hecho (`ship_city`,
  `ship_country`) en lugar de una dimensión de geografía conformada.
- **PBIX importado (foto), no en vivo.** Abrir el `.pbix` no necesita
  servidores; refrescarlo exige volver a correr el pipeline de la entrega 5
  contra el PostgreSQL de la corrida, con sus credenciales por entorno.
- **Reproducibilidad con parámetros.** La corrida de referencia usó los
  puertos locales de los autores (SQL Server 1433, PostgreSQL 55438); en
  otro equipo se ajustan `AW_SQL_HOST/PORT`, credenciales y `AW_POSTGRES_DSN`.
- La carga es **completa y repetible** (reemplaza el esquema en transacción),
  no incremental; la mejora es usar `ModifiedDate` como marca de agua.

## 9. Archivos de esta entrega

| Ruta | Contenido |
|---|---|
| `entrega4/etl.py` · `app.py` | ETL (sin interfaz / con interfaz) |
| `entrega4/extraer_ventas.sql` · `cargar_ventas.sql` · `esquema.sql` | Extracción, transformación/carga y DDL del esquema `adventureworks_etl` |
| `entrega4/conciliacion.json` | Evidencia de la corrida de referencia |
| `entrega4/muestra.py` | Prueba con datos ficticios sobre un esquema demo |
| `entrega5/preparar_datos.py` · `crear_powerbi.py` · `conectar_informe.py` | Generación del informe Power BI (PBIP) |
| `entrega5/verificar.py` · `verificacion.json` · `control_ssms.sql` | Verificación cruzada SSMS ↔ Power BI |
| `entrega3/migrar_bodega.py` · `conciliacion.json` | Migración de la bodega oficial y su conciliación |
| `INFORME_ETL_VISUALIZACION.md` | Este informe (entregas 4 y 5) |

## 10. Referencias y anexos

**Referencias**

- Kimball, R. y Ross, M. (2013). *The Data Warehouse Toolkit* (3.ª ed.).
  Cuatro pasos de diseño dimensional (§2), dimensiones conformadas y tipos
  de hechos/medidas.
- Microsoft. *AdventureWorks sample databases*: documentación oficial de
  descarga e instalación de `AdventureWorks2022` y `AdventureWorksDW2022`
  (enlace en el `README.md` raíz).
- PostgreSQL. *Documentación oficial*: particionado declarativo por lista,
  bloqueo advisory y comportamiento transaccional usados en `entrega4/`.
- Microsoft. *Documentación de Power BI*: informes PBIP/PBIX, modo Import y
  medidas DAX (`DISTINCTCOUNT`, `DIVIDE`) usados en `entrega5/`.

**Anexos en este repositorio**

- Diagramas estrella de los procesos de la bodega oficial (entrega 2):
  `entrega2/diagramas/estrella_ventas_internet.svg` y
  `estrella_ventas_revendedor.svg` (los dos *marts* de este informe), junto
  con la matriz de bus en `entrega2/informe/`.
- Consultas de exploración de la OLTP y de la bodega: `entrega1/sql/` y
  `entrega2/sql/`.
- Evidencia de corridas: `entrega4/conciliacion.json`,
  `entrega3/conciliacion.json` y `entrega5/verificacion.json`.
