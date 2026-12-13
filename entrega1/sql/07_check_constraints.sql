SET NOCOUNT ON;
-- ============================================================================
-- 07_check_constraints.sql  ->  Restricciones CHECK
-- ============================================================================
USE AdventureWorks2022;
GO

SELECT
    s.name          AS schema_name,
    t.name          AS table_name,
    cc.name         AS constraint_name,
    cc.definition,
    cc.is_disabled
FROM sys.check_constraints AS cc
JOIN sys.tables  AS t
       ON cc.parent_object_id = t.object_id
JOIN sys.schemas AS s
       ON t.schema_id = s.schema_id
ORDER BY s.name, t.name, cc.name;
GO
