-- ============================================================================
-- Consulta 22: DimProduct — versiones por clave de negocio (SCD Tipo 2)
-- ============================================================================
USE AdventureWorksDW2022;
GO

SELECT ProductAlternateKey, COUNT(*) AS versiones
FROM DimProduct
GROUP BY ProductAlternateKey
HAVING COUNT(*) > 1
ORDER BY ProductAlternateKey;
