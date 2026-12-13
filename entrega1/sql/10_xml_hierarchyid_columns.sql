SET NOCOUNT ON;
-- ============================================================================
-- 10_xml_hierarchyid_columns.sql  ->  Columnas XML, hierarchyid y espaciales
-- ============================================================================
USE AdventureWorks2022;
GO

SELECT
    s.name          AS schema_name,
    t.name          AS table_name,
    c.name          AS column_name,
    ty.name         AS data_type,
    c.is_nullable
FROM sys.columns AS c
JOIN sys.tables  AS t
       ON c.object_id = t.object_id
JOIN sys.schemas AS s
       ON t.schema_id = s.schema_id
JOIN sys.types   AS ty
       ON c.user_type_id = ty.user_type_id
WHERE ty.name IN ('xml', 'hierarchyid', 'geography', 'geometry')
ORDER BY s.name, t.name, c.column_id;
GO
