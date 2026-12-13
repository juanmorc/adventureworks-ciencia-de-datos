-- ============================================================================
-- Consulta 16: granularidad de FactSalesQuota
-- Grano candidato: (EmployeeKey, DateKey)
-- ============================================================================
USE AdventureWorksDW2022;
GO

WITH g AS (
    SELECT EmployeeKey, DateKey, COUNT(*) AS n
    FROM FactSalesQuota
    GROUP BY EmployeeKey, DateKey
)
SELECT
    (SELECT COUNT(*) FROM FactSalesQuota) AS filas_totales,
    (SELECT COUNT(*) FROM g)              AS grupos_grano,
    (SELECT COUNT(*) FROM g WHERE n > 1)  AS grupos_con_duplicados,
    (SELECT MAX(n) FROM g)                AS max_filas_por_grupo;
