-- ============================================================================
-- Consulta 10: granularidad de FactCurrencyRate
-- Grano candidato: (CurrencyKey, DateKey)
-- ============================================================================
USE AdventureWorksDW2022;
GO

WITH g AS (
    SELECT CurrencyKey, DateKey, COUNT(*) AS n
    FROM FactCurrencyRate
    GROUP BY CurrencyKey, DateKey
)
SELECT
    (SELECT COUNT(*) FROM FactCurrencyRate)  AS filas_totales,
    (SELECT COUNT(*) FROM g)                 AS grupos_grano,
    (SELECT COUNT(*) FROM g WHERE n > 1)     AS grupos_con_duplicados,
    (SELECT MAX(n) FROM g)                   AS max_filas_por_grupo;
