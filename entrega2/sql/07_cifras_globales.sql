-- ============================================================================
-- Entrega 2 - Anexo de consultas
-- Consulta 07: cifras globales de la bodega (Tabla 3 equivalente).
-- ============================================================================
USE AdventureWorksDW2022;
GO

SELECT 'Tablas'          AS objeto, COUNT(*) AS cantidad FROM sys.tables
UNION ALL
SELECT 'Columnas',        COUNT(*) FROM sys.columns AS c JOIN sys.tables AS t ON c.object_id = t.object_id
UNION ALL
SELECT 'Filas (total)',   SUM(p.rows) FROM sys.tables AS t JOIN sys.partitions AS p ON t.object_id = p.object_id AND p.index_id IN (0,1)
UNION ALL
SELECT 'Claves primarias', COUNT(*) FROM sys.indexes AS i JOIN sys.tables AS t ON i.object_id = t.object_id WHERE i.is_primary_key = 1
UNION ALL
SELECT 'Claves foraneas', COUNT(*) FROM sys.foreign_keys;
