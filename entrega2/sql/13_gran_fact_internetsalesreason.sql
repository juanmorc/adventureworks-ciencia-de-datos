-- ============================================================================
-- Consulta 13: granularidad de FactInternetSalesReason
-- Grano candidato: (SalesOrderNumber, SalesOrderLineNumber, SalesReasonKey)
-- ============================================================================
USE AdventureWorksDW2022;
GO

WITH g AS (
    SELECT SalesOrderNumber, SalesOrderLineNumber, SalesReasonKey, COUNT(*) AS n
    FROM FactInternetSalesReason
    GROUP BY SalesOrderNumber, SalesOrderLineNumber, SalesReasonKey
)
SELECT
    (SELECT COUNT(*) FROM FactInternetSalesReason) AS filas_totales,
    (SELECT COUNT(*) FROM g)                       AS grupos_grano,
    (SELECT COUNT(*) FROM g WHERE n > 1)           AS grupos_con_duplicados,
    (SELECT MAX(n) FROM g)                         AS max_filas_por_grupo;
