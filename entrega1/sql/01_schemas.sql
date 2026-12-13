SET NOCOUNT ON;
-- ============================================================================
-- Entrega 1 - AdventureWorks OLTP - Paso 1: Extracción de metadatos
-- 01_schemas.sql  ->  Esquemas de usuario y número de tablas por esquema
-- ============================================================================
USE AdventureWorks2022;
GO

SELECT
    s.name                     AS schema_name,
    COUNT(t.object_id)         AS table_count
FROM sys.schemas AS s
LEFT JOIN sys.tables AS t
       ON t.schema_id = s.schema_id
WHERE s.name NOT IN (
        'sys','INFORMATION_SCHEMA','guest','db_owner','db_accessadmin',
        'db_securityadmin','db_ddladmin','db_backupoperator','db_datareader',
        'db_datawriter','db_denydatareader','db_denydatawriter'
      )
GROUP BY s.name, s.schema_id
ORDER BY s.name;
GO
