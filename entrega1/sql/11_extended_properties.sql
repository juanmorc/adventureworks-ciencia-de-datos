SET NOCOUNT ON;
-- ============================================================================
-- 11_extended_properties.sql  ->  Descripciones oficiales (MS_Description)
--                                 de tablas y columnas
-- ============================================================================
USE AdventureWorks2022;
GO

SELECT
    s.name          AS schema_name,
    o.name          AS object_name,
    o.type_desc     AS object_type,
    c.name          AS column_name,
    ep.value        AS description
FROM sys.extended_properties AS ep
JOIN sys.objects AS o
       ON ep.major_id = o.object_id
JOIN sys.schemas AS s
       ON o.schema_id = s.schema_id
LEFT JOIN sys.columns AS c
       ON ep.class    = 1
      AND ep.minor_id = c.column_id
      AND c.object_id = ep.major_id
WHERE ep.name = 'MS_Description'
  AND ep.class = 1
ORDER BY s.name, o.name, ep.minor_id;
GO
