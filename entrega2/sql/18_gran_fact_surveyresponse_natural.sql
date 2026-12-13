-- ============================================================================
-- Consulta 18: FactSurveyResponse — combinación natural candidata
-- ¿(DateKey, CustomerKey, ProductSubcategoryKey) es única? (para contrastar)
-- ============================================================================
USE AdventureWorksDW2022;
GO

WITH g AS (
    SELECT DateKey, CustomerKey, ProductSubcategoryKey, COUNT(*) AS n
    FROM FactSurveyResponse
    GROUP BY DateKey, CustomerKey, ProductSubcategoryKey
)
SELECT
    (SELECT COUNT(*) FROM g)                 AS grupos_naturales,
    (SELECT COUNT(*) FROM g WHERE n > 1)     AS grupos_con_duplicados,
    (SELECT MAX(n) FROM g)                   AS max_filas_por_grupo;
