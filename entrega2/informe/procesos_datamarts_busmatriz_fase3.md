# Procesos de negocio, datamarts y matriz de bus — Fase 3

> Fuentes: matriz construida desde las FK reales (consulta `26_matriz_bus.sql`);
> mapeo OLTP→bodega coherente con el informe de la Entrega 1 (base
> AdventureWorks2022, esquema Sales/Person/Production).

## 1. Procesos de negocio

| Hecho(s) | Proceso de negocio | Descripción |
|---|---|---|
| FactInternetSales (+ FactInternetSalesReason) | **Ventas por Internet** | Registra cada línea de pedido de los clientes individuales que compran en el sitio web (canal `OnlineOrderFlag = 1`); el puente de motivos guarda las razones declaradas por orden. |
| FactResellerSales | **Ventas por Revendedor** | Registra cada línea de pedido de las tiendas revendedoras atendidas por un vendedor (canal `OnlineOrderFlag = 0`). |
| FactCurrencyRate | **Tasas de cambio** | Tasa de cambio diaria (promedio y de cierre) del dólar frente a cada moneda. |
| FactFinance | **Finanzas** | Importe financiero por día, organización, grupo de departamento, escenario y cuenta. |
| FactProductInventory | **Inventario de productos** | Movimiento y saldo diario de inventario por producto (entradas, salidas, saldo). |
| FactSalesQuota | **Cuotas de venta** | Cuota de venta asignada a cada vendedor/empleado por fecha. |
| FactCallCenter | **Centro de llamadas** | Métricas operativas diarias del centro de llamadas por tipo de salario y turno. |
| FactSurveyResponse | **Encuestas de satisfacción** | Respuesta de cada cliente a la encuesta sobre una subcategoría de producto. |
| FactAdditionalInternationalProductDescription | **Descripciones de producto** | Descripción de producto por idioma/cultura. |

## 2. Datamarts

| Datamart | Hecho(s) | Dimensiones |
|---|---|---|
| **Ventas por Internet** ⭐ | FactInternetSales, FactInternetSalesReason | DimDate (orden/vencimiento/envío), DimProduct, DimCustomer, DimPromotion, DimCurrency, DimSalesTerritory, DimSalesReason |
| **Ventas por Revendedor** ⭐ | FactResellerSales | DimDate (orden/vencimiento/envío), DimProduct, DimReseller, DimEmployee, DimPromotion, DimCurrency, DimSalesTerritory |
| Finanzas | FactFinance | DimDate, DimOrganization, DimDepartmentGroup, DimScenario, DimAccount |
| Tasas de cambio | FactCurrencyRate | DimCurrency, DimDate |
| Inventario | FactProductInventory | DimProduct, DimDate |
| Cuotas de venta | FactSalesQuota | DimEmployee, DimDate |
| Centro de llamadas | FactCallCenter | DimDate |
| Encuestas | FactSurveyResponse | DimDate, DimCustomer, DimProductCategory, DimProductSubcategory |
| Descripciones de producto | FactAdditionalInternationalProductDescription | DimProduct |

⭐ = datamarts de ventas por Internet y por revendedores (objeto de la Entrega 4/ETL).

## 3. Matriz de bus (procesos × dimensiones, desde las FK reales)

Leyenda: ✓ = FK declarada; ✓(×3) = dimensión de fecha con 3 roles; ° = columna clave sin FK declarada.

| Proceso | Fecha | Producto | Cliente | Revendedor | Empleado | Promoción | Moneda | Territorio | Cuenta | Organización | Grupo Depto. | Escenario | Motivo | Cat. Producto | Subcat. Producto |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ventas por Internet | ✓(×3) | ✓ | ✓ |  |  | ✓ | ✓ | ✓ |  |  |  |  | ✓ |  |  |
| Ventas por Revendedor | ✓(×3) | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  |  |  |  |  |
| Tasas de cambio | ✓ |  |  |  |  |  | ✓ |  |  |  |  |  |  |  |  |
| Finanzas | ✓ |  |  |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ |  |  |  |
| Inventario | ✓ | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Cuotas de venta | ✓ |  |  |  | ✓ |  |  |  |  |  |  |  |  |  |  |
| Centro de llamadas | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Encuestas | ✓ |  | ✓ |  |  |  |  |  |  |  |  |  |  | ° | ° |
| Descripciones de producto |  | ° |  |  |  |  |  |  |  |  |  |  |  |  |  |

## 4. Dimensiones conformadas (compartidas por ≥2 procesos)

| Dimensión | Procesos que la usan |
|---|---|
| **DimDate** | 8 procesos (Ventas Internet, Ventas Revendedor, Tasas, Finanzas, Inventario, Cuotas, Call Center, Encuestas); con 3 roles en los dos de ventas |
| **DimProduct** | 4 (Ventas Internet, Ventas Revendedor, Inventario, Descripciones) |
| **DimCurrency** | 3 (Ventas Internet, Ventas Revendedor, Tasas) |
| **DimCustomer** | 2 (Ventas Internet, Encuestas) |
| **DimSalesTerritory** | 2 (Ventas Internet, Ventas Revendedor) |
| **DimPromotion** | 2 (Ventas Internet, Ventas Revendedor) |
| **DimEmployee** | 2 (Ventas Revendedor, Cuotas) |

Dimensiones de un solo proceso: DimReseller, DimAccount, DimOrganization, DimDepartmentGroup, DimScenario, DimSalesReason, DimProductCategory, DimProductSubcategory.

Outriggers/snowflake conformados (compartidos por varias dimensiones): DimGeography (← DimCustomer y DimReseller), DimSalesTerritory (← DimGeography y DimEmployee, además de los hechos), DimProductSubcategory y DimProductCategory (← DimProduct), DimCurrency (← DimOrganization).

## 5. Mapeo OLTP → bodega (datamarts de ventas)

Base OLTP: AdventureWorks2022 (esquemas `Sales`, `Person`, `Production`, `HumanResources`).
Regla de canal: `Sales.SalesOrderHeader.OnlineOrderFlag` — **1 = Ventas por Internet**, **0 = Ventas por Revendedor** (verificado en la Entrega 1).

### FactInternetSales ← Sales.SalesOrderHeader (OnlineOrderFlag=1) + Sales.SalesOrderDetail

| Columna DW | Origen OLTP |
|---|---|
| SalesOrderNumber | SalesOrderHeader.SalesOrderNumber |
| SalesOrderLineNumber | generado (no existe en OLTP; se genera dentro de la orden) |
| ProductKey | SalesOrderDetail.ProductID → DimProduct |
| OrderDateKey / DueDateKey / ShipDateKey | SalesOrderHeader.OrderDate / DueDate / ShipDate → DimDate |
| CustomerKey | SalesOrderHeader.CustomerID → Sales.Customer (PersonID → Person.Person) → DimCustomer |
| PromotionKey | SalesOrderDetail.SpecialOfferID + ProductID → Sales.SpecialOfferProduct → DimPromotion |
| CurrencyKey | SalesOrderHeader.CurrencyRateID → Sales.CurrencyRate (ToCurrencyCode) → DimCurrency (nulo = USD) |
| SalesTerritoryKey | SalesOrderHeader.TerritoryID → Sales.SalesTerritory → DimSalesTerritory |
| OrderQuantity | SalesOrderDetail.OrderQty |
| UnitPrice | SalesOrderDetail.UnitPrice |
| UnitPriceDiscountPct | SalesOrderDetail.UnitPriceDiscount |
| SalesAmount / ExtendedAmount | SalesOrderDetail.LineTotal |
| TaxAmt / Freight | SalesOrderHeader.TaxAmt / Freight (a nivel de orden; se reparten entre líneas) |
| CarrierTrackingNumber | SalesOrderDetail.CarrierTrackingNumber |
| CustomerPONumber | SalesOrderHeader.PurchaseOrderNumber |

### FactResellerSales ← Sales.SalesOrderHeader (OnlineOrderFlag=0) + Sales.SalesOrderDetail + Sales.SalesPerson

| Columna DW | Origen OLTP |
|---|---|
| ResellerKey | SalesOrderHeader.CustomerID → Sales.Customer (StoreID → Sales.Store) → DimReseller |
| EmployeeKey | SalesOrderHeader.SalesPersonID → Sales.SalesPerson → HumanResources.Employee → DimEmployee |
| (resto de columnas) | iguales a FactInternetSales (ProductKey, fechas, PromotionKey, CurrencyKey, SalesTerritoryKey, medidas) |

### FactInternetSalesReason ← Sales.SalesOrderHeaderSalesReason (solo órdenes en línea)

| Columna DW | Origen OLTP |
|---|---|
| SalesReasonKey | SalesReasonID → DimSalesReason |
| SalesOrderNumber / SalesOrderLineNumber | SalesOrderID / línea → FactInternetSales |

### Dimensiones (origen OLTP)

| Dimensión DW | Tablas OLTP que la alimentan |
|---|---|
| DimCustomer | Sales.Customer + Person.Person + Person.BusinessEntity (+ Person.Address → StateProvince/CountryRegion) |
| DimProduct | Production.Product + Production.ProductSubcategory + Production.ProductCategory |
| DimProductSubcategory | Production.ProductSubcategory |
| DimProductCategory | Production.ProductCategory |
| DimDate | generada (calendario); FullDateAlternateKey = fecha |
| DimSalesTerritory | Sales.SalesTerritory |
| DimCurrency | Sales.Currency |
| DimPromotion | Sales.SpecialOffer |
| DimReseller | Sales.Store (+ Sales.SalesPerson, Person.Address) |
| DimEmployee | HumanResources.Employee + Sales.SalesPerson + Sales.SalesTerritory |
| DimSalesReason | Sales.SalesReason |
| DimGeography | Person.StateProvince + Person.CountryRegion + Sales.SalesTerritory (+ Person.Address) |

### Nota de conciliación (coherencia con la Entrega 1)

- Internet Sales: `OnlineOrderFlag = 1` → 60.398 líneas = FactInternetSales (60.398 filas, 27.659 órdenes). Coincidencia exacta.
- Reseller Sales: `OnlineOrderFlag = 0` → 60.919 líneas en OLTP, pero FactResellerSales tiene **60.855** filas (64 líneas / 10 órdenes menos). Diferencia ya señalada en la Entrega 1; se debe tener en cuenta al reconciliar el ETL.
