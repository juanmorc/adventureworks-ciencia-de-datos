-- ============================================================================
-- Consulta 20: dimensiones con columnas de vigencia/estado (posible SCD Tipo 2)
-- ============================================================================
USE AdventureWorksDW2022;
GO

SELECT t.name AS tabla, c.name AS columna
FROM sys.columns AS c
JOIN sys.tables  AS t ON c.object_id = t.object_id
JOIN sys.schemas AS s ON t.schema_id = s.schema_id
WHERE s.name = 'dbo'
  AND t.name LIKE 'Dim%'
  AND c.name IN ('StartDate', 'EndDate', 'Status', 'CurrentFlag')
ORDER BY t.name, c.column_id;
