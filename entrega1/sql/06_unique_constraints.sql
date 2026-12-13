SET NOCOUNT ON;
-- ============================================================================
-- 06_unique_constraints.sql  ->  Restricciones UNIQUE
-- ============================================================================
USE AdventureWorks2022;
GO

SELECT
    s.name          AS schema_name,
    t.name          AS table_name,
    kc.name         AS constraint_name,
    c.name          AS column_name,
    ic.key_ordinal
FROM sys.key_constraints AS kc
JOIN sys.tables  AS t
       ON kc.parent_object_id = t.object_id
JOIN sys.schemas AS s
       ON t.schema_id = s.schema_id
JOIN sys.index_columns AS ic
       ON ic.object_id = kc.parent_object_id
      AND ic.index_id  = kc.unique_index_id
JOIN sys.columns AS c
       ON c.object_id = ic.object_id
      AND c.column_id = ic.column_id
WHERE kc.type = 'UQ'
ORDER BY s.name, t.name, kc.name, ic.key_ordinal;
GO
