-- ============================================================================
-- Consulta 15: granularidad de FactResellerSales
-- Grano candidato: (SalesOrderNumber, SalesOrderLineNumber)
-- ============================================================================
USE AdventureWorksDW2022;
GO

WITH g AS (
    SELECT SalesOrderNumber, SalesOrderLineNumber, COUNT(*) AS n
    FROM FactResellerSales
    GROUP BY SalesOrderNumber, SalesOrderLineNumber
)
SELECT
    (SELECT COUNT(*) FROM FactResellerSales) AS filas_totales,
    (SELECT COUNT(*) FROM g)                 AS grupos_grano,
    (SELECT COUNT(*) FROM g WHERE n > 1)     AS grupos_con_duplicados,
    (SELECT MAX(n) FROM g)                   AS max_filas_por_grupo;
