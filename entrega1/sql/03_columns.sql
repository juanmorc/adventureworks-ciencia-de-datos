SET NOCOUNT ON;
-- ============================================================================
-- 03_columns.sql  ->  Todas las columnas: tipo, longitud, nulabilidad,
--                     valores por defecto, columnas calculadas, identity
-- ============================================================================
USE AdventureWorks2022;
GO

SELECT
    s.name                            AS schema_name,
    t.name                            AS table_name,
    c.name                            AS column_name,
    ty.name                           AS data_type,
    TYPE_NAME(c.system_type_id)       AS base_type,
    c.max_length                      AS max_length_bytes,
    c.precision                       AS numeric_precision,
    c.scale                           AS numeric_scale,
    c.is_nullable,
    c.is_computed,
    c.is_identity,
    dc.definition                     AS default_definition,
    cc.definition                     AS computed_definition,
    c.column_id
FROM sys.columns AS c
JOIN sys.tables  AS t
       ON c.object_id = t.object_id
JOIN sys.schemas AS s
       ON t.schema_id = s.schema_id
JOIN sys.types   AS ty
       ON c.user_type_id = ty.user_type_id
LEFT JOIN sys.default_constraints AS dc
       ON dc.object_id = c.default_object_id
LEFT JOIN sys.computed_columns    AS cc
       ON cc.object_id = c.object_id
      AND cc.column_id = c.column_id
ORDER BY s.name, t.name, c.column_id;
GO
