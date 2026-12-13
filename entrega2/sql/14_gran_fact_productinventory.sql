-- ============================================================================
-- Consulta 14: granularidad de FactProductInventory
-- Grano candidato: (ProductKey, DateKey)
-- ============================================================================
USE AdventureWorksDW2022;
GO

WITH g AS (
    SELECT ProductKey, DateKey, COUNT(*) AS n
    FROM FactProductInventory
    GROUP BY ProductKey, DateKey
)
SELECT
    (SELECT COUNT(*) FROM FactProductInventory) AS filas_totales,
    (SELECT COUNT(*) FROM g)                    AS grupos_grano,
    (SELECT COUNT(*) FROM g WHERE n > 1)        AS grupos_con_duplicados,
    (SELECT MAX(n) FROM g)                      AS max_filas_por_grupo;
