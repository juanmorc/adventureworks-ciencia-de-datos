-- ============================================================================
-- Consulta 09: granularidad de FactCallCenter
-- Grano candidato: (DateKey, WageType, Shift)
-- ============================================================================
USE AdventureWorksDW2022;
GO

WITH g AS (
    SELECT DateKey, WageType, Shift, COUNT(*) AS n
    FROM FactCallCenter
    GROUP BY DateKey, WageType, Shift
)
SELECT
    (SELECT COUNT(*) FROM FactCallCenter)     AS filas_totales,
    (SELECT COUNT(*) FROM g)                  AS grupos_grano,
    (SELECT COUNT(*) FROM g WHERE n > 1)      AS grupos_con_duplicados,
    (SELECT MAX(n) FROM g)                    AS max_filas_por_grupo;
