-- ============================================================================
-- Consulta 08: granularidad de FactAdditionalInternationalProductDescription
-- Grano candidato: (ProductKey, CultureName)
-- ============================================================================
USE AdventureWorksDW2022;
GO

WITH g AS (
    SELECT ProductKey, CultureName, COUNT(*) AS n
    FROM FactAdditionalInternationalProductDescription
    GROUP BY ProductKey, CultureName
)
SELECT
    (SELECT COUNT(*) FROM FactAdditionalInternationalProductDescription) AS filas_totales,
    (SELECT COUNT(*) FROM g)                                            AS grupos_grano,
    (SELECT COUNT(*) FROM g WHERE n > 1)                                AS grupos_con_duplicados,
    (SELECT MAX(n) FROM g)                                              AS max_filas_por_grupo;
