SET NOCOUNT ON;
-- ============================================================================
-- 04_primary_keys.sql  ->  Llaves primarias (incluyendo compuestas)
-- ============================================================================
USE AdventureWorks2022;
GO

SELECT
    s.name          AS schema_name,
    t.name          AS table_name,
    i.name          AS pk_name,
    c.name          AS column_name,
    ic.key_ordinal,
    i.type_desc     AS index_type
FROM sys.indexes AS i
JOIN sys.tables  AS t
       ON i.object_id = t.object_id
JOIN sys.schemas AS s
       ON t.schema_id = s.schema_id
JOIN sys.index_columns AS ic
       ON ic.object_id = i.object_id
      AND ic.index_id  = i.index_id
JOIN sys.columns AS c
       ON c.object_id = ic.object_id
      AND c.column_id = ic.column_id
WHERE i.is_primary_key = 1
ORDER BY s.name, t.name, ic.key_ordinal;
GO
