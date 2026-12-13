# Inventario de la bodega AdventureWorksDW2022 — Fase 1

## Cifras globales

| Objeto | Cantidad |
|---|---|
| Tablas | 31 |
| Columnas | 359 |
| Filas (total) | 1060820 |
| Claves primarias | 28 |
| Claves foraneas | 44 |
| Tablas Fact | 10 |
| Tablas Dim  | 16 |
| Tablas Otra | 5 |

Nota: las 28 claves primarias (índices) suman 35 columnas PK (6 son compuestas); las 44 claves foráneas (restricciones) suman 45 referencias de columna (1 es compuesta).

## Tablas de hechos (Fact)

| Tabla | Esquema | Filas |
|---|---|---|
| FactAdditionalInternationalProductDescription | dbo | 15.168 |
| FactCallCenter | dbo | 120 |
| FactCurrencyRate | dbo | 14.264 |
| FactFinance | dbo | 39.409 |
| FactInternetSales | dbo | 60.398 |
| FactInternetSalesReason | dbo | 64.515 |
| FactProductInventory | dbo | 776.286 |
| FactResellerSales | dbo | 60.855 |
| FactSalesQuota | dbo | 163 |
| FactSurveyResponse | dbo | 2.727 |

## Tablas de dimensión (Dim)

| Tabla | Esquema | Filas |
|---|---|---|
| DimAccount | dbo | 99 |
| DimCurrency | dbo | 105 |
| DimCustomer | dbo | 18.484 |
| DimDate | dbo | 3.652 |
| DimDepartmentGroup | dbo | 7 |
| DimEmployee | dbo | 296 |
| DimGeography | dbo | 655 |
| DimOrganization | dbo | 14 |
| DimProduct | dbo | 606 |
| DimProductCategory | dbo | 4 |
| DimProductSubcategory | dbo | 37 |
| DimPromotion | dbo | 16 |
| DimReseller | dbo | 701 |
| DimSalesReason | dbo | 10 |
| DimSalesTerritory | dbo | 11 |
| DimScenario | dbo | 3 |

## Otras tablas

| Tabla | Esquema | Filas |
|---|---|---|
| AdventureWorksDWBuildVersion | dbo | 1 |
| DatabaseLog | dbo | 96 |
| NewFactCurrencyRate | dbo | 50 |
| ProspectiveBuyer | dbo | 2.059 |
| sysdiagrams | dbo | 9 |

