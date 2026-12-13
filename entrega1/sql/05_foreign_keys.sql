SET NOCOUNT ON;
-- ============================================================================
-- 05_foreign_keys.sql  ->  Llaves foráneas: origen, destino y acciones
-- ============================================================================
USE AdventureWorks2022;
GO

SELECT
    fk.name                            AS fk_name,
    s_src.name                         AS source_schema,
    t_src.name                         AS source_table,
    c_src.name                         AS source_column,
    s_dst.name                         AS referenced_schema,
    t_dst.name                         AS referenced_table,
    c_dst.name                         AS referenced_column,
    fkc.constraint_column_id           AS ordinal,
    fk.delete_referential_action_desc  AS on_delete,
    fk.update_referential_action_desc  AS on_update,
    fk.is_disabled
FROM sys.foreign_keys AS fk
JOIN sys.foreign_key_columns AS fkc
       ON fk.object_id = fkc.constraint_object_id
JOIN sys.tables  AS t_src
       ON fkc.parent_object_id = t_src.object_id
JOIN sys.schemas AS s_src
       ON t_src.schema_id = s_src.schema_id
JOIN sys.columns AS c_src
       ON fkc.parent_object_id = c_src.object_id
      AND fkc.parent_column_id = c_src.column_id
JOIN sys.tables  AS t_dst
       ON fkc.referenced_object_id = t_dst.object_id
JOIN sys.schemas AS s_dst
       ON t_dst.schema_id = s_dst.schema_id
JOIN sys.columns AS c_dst
       ON fkc.referenced_object_id = c_dst.object_id
      AND fkc.referenced_column_id = c_dst.column_id
ORDER BY s_src.name, t_src.name, fk.name, fkc.constraint_column_id;
GO
