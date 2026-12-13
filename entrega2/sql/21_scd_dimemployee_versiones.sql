-- ============================================================================
-- Consulta 21: DimEmployee — versiones por clave de negocio (SCD Tipo 2)
-- ============================================================================
USE AdventureWorksDW2022;
GO

SELECT EmployeeNationalIDAlternateKey, COUNT(*) AS versiones
FROM DimEmployee
GROUP BY EmployeeNationalIDAlternateKey
HAVING COUNT(*) > 1
ORDER BY EmployeeNationalIDAlternateKey;
