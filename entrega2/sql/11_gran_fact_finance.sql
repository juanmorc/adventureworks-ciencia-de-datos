-- ============================================================================
-- Consulta 11: granularidad de FactFinance
-- Grano candidato: (DateKey, OrganizationKey, DepartmentGroupKey, ScenarioKey, AccountKey)
-- ============================================================================
USE AdventureWorksDW2022;
GO

WITH g AS (
    SELECT DateKey, OrganizationKey, DepartmentGroupKey, ScenarioKey, AccountKey, COUNT(*) AS n
    FROM FactFinance
    GROUP BY DateKey, OrganizationKey, DepartmentGroupKey, ScenarioKey, AccountKey
)
SELECT
    (SELECT COUNT(*) FROM FactFinance)       AS filas_totales,
    (SELECT COUNT(*) FROM g)                 AS grupos_grano,
    (SELECT COUNT(*) FROM g WHERE n > 1)     AS grupos_con_duplicados,
    (SELECT MAX(n) FROM g)                   AS max_filas_por_grupo;
