-- ============================================================================
-- Consulta 25: DimProduct — total de filas vs claves de negocio distintas y
--               filas sin subcategoría (para interpretar la jerarquía).
-- ============================================================================
USE AdventureWorksDW2022;
GO

SELECT
    (SELECT COUNT(*) FROM DimProduct)                        AS filas_total,
    (SELECT COUNT(DISTINCT ProductAlternateKey) FROM DimProduct) AS claves_negocio_distintas,
    (SELECT COUNT(*) FROM DimProduct WHERE ProductSubcategoryKey IS NULL) AS filas_sin_subcategoria;
