SET NOCOUNT ON;
-- ============================================================================
-- 09_user_defined_types.sql  ->  Tipos de datos definidos por el usuario
--                                (ej. Name, Flag, Phone, AccountNumber, etc.)
-- ============================================================================
USE AdventureWorks2022;
GO

SELECT
    s.name                       AS schema_name,
    t.name                       AS type_name,
    TYPE_NAME(t.system_type_id)  AS base_type,
    t.max_length                 AS max_length_bytes,
    t.precision                  AS numeric_precision,
    t.scale                      AS numeric_scale,
    t.is_nullable,
    t.is_table_type
FROM sys.types AS t
JOIN sys.schemas AS s
       ON t.schema_id = s.schema_id
WHERE t.is_user_defined = 1
ORDER BY s.name, t.name;
GO
