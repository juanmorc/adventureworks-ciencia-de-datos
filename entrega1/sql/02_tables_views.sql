SET NOCOUNT ON;
-- ============================================================================
-- 02_tables_views.sql  ->  Tablas y vistas con conteo de filas
-- ============================================================================
USE AdventureWorks2022;
GO

SELECT
    s.name                        AS schema_name,
    o.name                        AS object_name,
    o.type_desc                   AS object_type,
    ISNULL(SUM(p.rows), 0)        AS row_count
FROM sys.objects AS o
JOIN sys.schemas AS s
       ON o.schema_id = s.schema_id
LEFT JOIN sys.partitions AS p
       ON p.object_id = o.object_id
      AND p.index_id IN (0, 1)
WHERE o.type IN ('U', 'V')
  AND o.is_ms_shipped = 0
GROUP BY s.name, o.name, o.type_desc, o.type
ORDER BY o.type, s.name, o.name;
GO
