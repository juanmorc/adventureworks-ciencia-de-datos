-- ============================================================================
-- Entrega 2 - Anexo de consultas
-- Consulta 06: claves foráneas de la bodega (tabla hija -> tabla padre).
-- ============================================================================
USE AdventureWorksDW2022;
GO

SELECT
    fk.name            AS nombre_fk,
    sch.name           AS esquema_hija,
    tp.name            AS tabla_hija,
    cp.name            AS columna_hija,
    refsch.name        AS esquema_padre,
    tr.name            AS tabla_padre,
    cr.name            AS columna_padre
FROM sys.foreign_keys AS fk
JOIN sys.foreign_key_columns AS fkc ON fk.object_id = fkc.constraint_object_id
JOIN sys.tables  AS tp  ON fkc.parent_object_id = tp.object_id
JOIN sys.schemas AS sch ON tp.schema_id = sch.schema_id
JOIN sys.columns AS cp  ON fkc.parent_object_id = cp.object_id AND fkc.parent_column_id = cp.column_id
JOIN sys.tables  AS tr  ON fkc.referenced_object_id = tr.object_id
JOIN sys.schemas AS refsch ON tr.schema_id = refsch.schema_id
JOIN sys.columns AS cr  ON fkc.referenced_object_id = cr.object_id AND fkc.referenced_column_id = cr.column_id
ORDER BY sch.name, tp.name, fk.name, fkc.constraint_column_id;
