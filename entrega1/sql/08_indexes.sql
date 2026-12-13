SET NOCOUNT ON;
-- ============================================================================
-- 08_indexes.sql  ->  Índices (no PK) relevantes
-- ============================================================================
USE AdventureWorks2022;
GO

SELECT
    s.name                 AS schema_name,
    t.name                 AS table_name,
    i.name                 AS index_name,
    i.type_desc,
    i.is_unique,
    c.name                 AS column_name,
    ic.key_ordinal,
    ic.is_included_column,
    ic.is_descending_key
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
WHERE i.is_primary_key = 0
  AND i.is_hypothetical = 0
  AND i.name IS NOT NULL
ORDER BY s.name, t.name, i.name, ic.key_ordinal;
GO
