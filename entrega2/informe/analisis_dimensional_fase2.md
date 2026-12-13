# Análisis dimensional — AdventureWorksDW2022 (Fase 2)

> Todo lo que aquí se afirma proviene de las consultas guardadas en `entrega2/sql/`
> (08–25) y de los catálogos ya extraídos en Fase 1 (`04_columnas`, `06_foreign_keys`).

## 1. Verificación de granularidad (hechos)

Método: `GROUP BY` sobre la combinación candidata de claves; se verifica que
`filas_totales == grupos_grano`, que no haya grupos duplicados y que el máximo de
filas por grupo sea 1.

| Hecho | Granularidad (grano) | Filas | Grupos | Duplicados | Verif. |
|---|---|---|---|---|---|
| FactInternetSales | (SalesOrderNumber, SalesOrderLineNumber) — línea de pedido | 60.398 | 60.398 | 0 | ✅ |
| FactResellerSales | (SalesOrderNumber, SalesOrderLineNumber) — línea de pedido | 60.855 | 60.855 | 0 | ✅ |
| FactCurrencyRate | (CurrencyKey, DateKey) — moneda × día | 14.264 | 14.264 | 0 | ✅ |
| FactFinance | (DateKey, OrganizationKey, DepartmentGroupKey, ScenarioKey, AccountKey) | 39.409 | 39.409 | 0 | ✅ |
| FactProductInventory | (ProductKey, DateKey) — producto × día | 776.286 | 776.286 | 0 | ✅ |
| FactSalesQuota | (EmployeeKey, DateKey) — empleado × día | 163 | 163 | 0 | ✅ |
| FactCallCenter | (DateKey, WageType, Shift) — día × tipo salario × turno | 120 | 120 | 0 | ✅ |
| FactInternetSalesReason | (SalesOrderNumber, SalesOrderLineNumber, SalesReasonKey) — puente | 64.515 | 64.515 | 0 | ✅ |
| FactSurveyResponse | SurveyResponseKey — evento de respuesta | 2.727 | 2.727 | 0 | ✅ |
| FactAdditionalInternationalProductDescription | (ProductKey, CultureName) — producto × cultura | 15.168 | 15.168 | 0 | ✅ |

Nota (FactSurveyResponse): la combinación natural (DateKey, CustomerKey,
ProductSubcategoryKey) **no** es única (2.726 grupos, 1 grupo con 2 filas), lo que
confirma que el grano es el evento de respuesta (clave sustituta), no la tríada natural.

## 2. Tabla por hecho (granularidad, medidas, dimensiones)

### FactInternetSales — ventas por internet
- **Grano:** línea de pedido `(SalesOrderNumber, SalesOrderLineNumber)`.
- **Medidas:**
  | Medida | Tipo | Clasificación | Justificación |
  |---|---|---|---|
  | OrderQuantity | smallint | Aditiva | conteo de unidades; suma válida en cualquier dimensión |
  | UnitPrice | money | No aditiva | precio unitario; no se suma (se promedia) |
  | ExtendedAmount | money | Aditiva | importe = cantidad × precio; suma válida |
  | UnitPriceDiscountPct | float (0..0) | No aditiva | porcentaje de descuento (rango 0) |
  | DiscountAmount | float | Aditiva | importe de descuento |
  | ProductStandardCost | money | No aditiva | costo estándar unitario; se promedia |
  | TotalProductCost | money | Aditiva | costo total por línea |
  | SalesAmount | money | Aditiva | importe de venta |
  | TaxAmt | money | Aditiva | impuesto |
  | Freight | money | Aditiva | flete |
- **Dimensiones (FK):** DimProduct (ProductKey), **DimDate ×3 roles** (OrderDateKey, DueDateKey, ShipDateKey), DimCustomer (CustomerKey), DimPromotion (PromotionKey), DimCurrency (CurrencyKey), DimSalesTerritory (SalesTerritoryKey). Degenerada: SalesOrderNumber.

### FactResellerSales — ventas por revendedor
- **Grano:** línea de pedido `(SalesOrderNumber, SalesOrderLineNumber)`.
- **Medidas:** iguales que FactInternetSales; `UnitPriceDiscountPct` con rango 0–0.4.
- **Dimensiones (FK):** DimProduct, **DimDate ×3 roles** (OrderDateKey, DueDateKey, ShipDateKey), DimReseller (ResellerKey), DimEmployee (EmployeeKey), DimPromotion, DimCurrency, DimSalesTerritory. Degenerada: SalesOrderNumber.

### FactCurrencyRate — tasas de cambio
- **Grano:** moneda × día `(CurrencyKey, DateKey)`.
- **Medidas:**
  | Medida | Tipo | Clasificación | Justificación |
  |---|---|---|---|
  | AverageRate | float (0.0007–1.65) | No aditiva | tasa promedio; no se suma |
  | EndOfDayRate | float (0.0007–1.65) | Semiaditiva | tasa de cierre; se toma el último valor del periodo, no se suma |
- **Dimensiones (FK):** DimCurrency, DimDate.

### FactFinance — finanzas
- **Grano:** día × organización × grupo de departamento × escenario × cuenta `(DateKey, OrganizationKey, DepartmentGroupKey, ScenarioKey, AccountKey)`.
- **Medidas:**
  | Medida | Tipo | Clasificación | Justificación |
  |---|---|---|---|
  | Amount | float | Aditiva | importe financiero sumable (en cuentas de balance se comporta como saldo semiactivo respecto del tiempo) |
- **Dimensiones (FK declaradas):** DimDate (DateKey), DimOrganization (OrganizationKey), DimDepartmentGroup (DepartmentGroupKey), DimScenario (ScenarioKey), DimAccount (AccountKey). Nota: la tabla **no** tiene PK declarada (FinanceKey es identidad sin restricción PK), pero sí tiene 5 FK declaradas.

### FactProductInventory — inventario de producto
- **Grano:** producto × día `(ProductKey, DateKey)`.
- **Medidas:**
  | Medida | Tipo | Clasificación | Justificación |
  |---|---|---|---|
  | UnitCost | money | No aditiva | costo unitario; se promedia |
  | UnitsIn | int | Aditiva | flujo de entrada; suma válida |
  | UnitsOut | int | Aditiva | flujo de salida; suma válida |
  | UnitsBalance | int | Semiaditiva | saldo instantáneo; suma entre productos, no entre días |
- **Dimensiones (FK):** DimProduct, DimDate. Degenerada: MovementDate.

### FactSalesQuota — cuotas de venta
- **Grano:** empleado × día `(EmployeeKey, DateKey)`.
- **Medidas:**
  | Medida | Tipo | Clasificación | Justificación |
  |---|---|---|---|
  | SalesAmountQuota | money | Aditiva | cuotas sumables |
- **Dimensiones (FK):** DimEmployee, DimDate. Degeneradas: CalendarYear, CalendarQuarter.

### FactCallCenter — centro de llamadas
- **Grano:** día × tipo de salario × turno `(DateKey, WageType, Shift)`.
- **Medidas:**
  | Medida | Tipo | Clasificación | Justificación |
  |---|---|---|---|
  | LevelOneOperators, LevelTwoOperators, TotalOperators | smallint | Aditivas | conteos de operadores |
  | Calls, AutomaticResponses, Orders, IssuesRaised | int/smallint | Aditivas | conteos |
  | AverageTimePerIssue | smallint | No aditiva | promedio de tiempo; no se suma |
  | ServiceGrade | float (0.03–0.21) | No aditiva | nivel de servicio (ratio) |
- **Dimensiones (FK):** DimDate (DateKey). Degeneradas: WageType, Shift.

### FactInternetSalesReason — motivos de venta por internet (puente)
- **Grano:** línea de pedido × motivo `(SalesOrderNumber, SalesOrderLineNumber, SalesReasonKey)`.
- **Medidas:** ninguna (hecho sin hechos / factless).
- **Dimensiones (FK):** DimSalesReason (SalesReasonKey); referencia a FactInternetSales (SalesOrderNumber + SalesOrderLineNumber).

### FactSurveyResponse — respuestas de encuesta
- **Grano:** evento de respuesta (clave sustituta SurveyResponseKey).
- **Medidas:** ninguna numérica (EnglishProductCategoryName / EnglishProductSubcategoryName son texto degenerado).
- **Dimensiones (FK):** DimDate (DateKey), DimCustomer (CustomerKey). Sin FK declarada: DimProductCategory (ProductCategoryKey), DimProductSubcategory (ProductSubcategoryKey).

### FactAdditionalInternationalProductDescription — descripciones de producto por idioma
- **Grano:** producto × cultura `(ProductKey, CultureName)`.
- **Medidas:** ninguna (ProductDescription es texto).
- **Dimensiones:** DimProduct (ProductKey, sin FK declarada). Degenerada: CultureName.

## 3. Dimensiones: claves, jerarquías y SCD

| Dimensión | Clave sustituta | Clave de negocio | Jerarquía | SCD |
|---|---|---|---|---|
| DimDate | DateKey (entero, **no** identidad) | FullDateAlternateKey | Día→Mes→Trimestre→Año (calendario y fiscal) | — (estática) |
| DimProduct | ProductKey (identidad) | ProductAlternateKey | Producto→Subcategoría→Categoría (snowflake) | **Tipo 2** (StartDate, EndDate, Status) |
| DimProductSubcategory | ProductSubcategoryKey (identidad) | ProductSubcategoryAlternateKey | →Categoría | — |
| DimProductCategory | ProductCategoryKey (identidad) | ProductCategoryAlternateKey | — | — |
| DimCustomer | CustomerKey (identidad) | CustomerAlternateKey | Cliente→Geografía (snowflake) | — (Tipo 1) |
| DimGeography | GeographyKey (identidad) | (sin AlternateKey) | Ciudad→Estado→País; →SalesTerritory | — |
| DimSalesTerritory | SalesTerritoryKey (identidad) | SalesTerritoryAlternateKey | Territorio→País→Grupo | — |
| DimReseller | ResellerKey (identidad) | ResellerAlternateKey | Revendedor→Geografía | — (Tipo 1) |
| DimEmployee | EmployeeKey (identidad) | EmployeeNationalIDAlternateKey | Empleado→Jefe (parent-child); →SalesTerritory | **Tipo 2** (CurrentFlag, StartDate, EndDate, Status) |
| DimAccount | AccountKey (identidad) | AccountCodeAlternateKey | parent-child (ParentAccountKey) | — |
| DimDepartmentGroup | DepartmentGroupKey (identidad) | (sin AlternateKey) | parent-child (ParentDepartmentGroupKey) | — |
| DimOrganization | OrganizationKey (identidad) | (sin AlternateKey) | parent-child (ParentOrganizationKey); →Currency | — |
| DimCurrency | CurrencyKey (identidad) | CurrencyAlternateKey | — | — |
| DimPromotion | PromotionKey (identidad) | PromotionAlternateKey | — | **Tipo 2** (StartDate, EndDate) |
| DimSalesReason | SalesReasonKey (identidad) | SalesReasonAlternateKey | — | — |
| DimScenario | ScenarioKey (identidad) | (sin AlternateKey) | — | — |

### Roles repetidos de dimensiones
- **DimDate** aparece con 3 roles en FactInternetSales y FactResellerSales: `OrderDateKey` (orden), `DueDateKey` (vencimiento) y `ShipDateKey` (envío). En los demás hechos aparece con un solo `DateKey` (más una columna `Date` datetime redundante).

### Evidencia de SCD Tipo 2 (consultas 21–22)
- DimEmployee: 5 empleados con más de una versión por `EmployeeNationalIDAlternateKey` (4 con 2, 1 con 3).
- DimProduct: 77 productos con 2–3 versiones por `ProductAlternateKey` (606 filas para 504 productos distintos).
- DimPromotion: tiene StartDate/EndDate (vigencia), aunque sin columna Status.

### Jerarquía Producto→Subcategoría→Categoría (consulta 24)
| Categoría | Subcategorías | Productos |
|---|---|---|
| Bikes | 3 | 125 |
| Components | 14 | 189 |
| Clothing | 8 | 48 |
| Accessories | 12 | 35 |

DimProduct: 606 filas = 504 productos distintos (clave de negocio); 397 filas con subcategoría y 209 sin subcategoría (consulta 25). La diferencia de filas se debe a las versiones SCD.
