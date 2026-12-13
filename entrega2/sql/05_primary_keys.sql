-- ============================================================================
-- Entrega 2 - Anexo de consultas
-- Consulta 05: columnas de las claves primarias de la bodega.
-- ============================================================================
USE AdventureWorksDW2022;
GO

SELECT
    s.name          AS esquema,
    t.name          AS tabla,
    c.name          AS columna_pk,
    ic.key_ordinal  AS ordinal,
    CASE WHEN ic.is_descending_key = 1 THEN 'DESC' ELSE 'ASC' END AS orden
FROM sys.indexes AS i
JOIN sys.index_columns AS ic ON i.object_id = ic.object_id AND i.index_id = ic.index_id
JOIN sys.tables  AS t  ON i.object_id = t.object_id
JOIN sys.schemas AS s  ON t.schema_id = s.schema_id
JOIN sys.columns AS c  ON ic.object_id = c.object_id AND ic.column_id = c.column_id
WHERE i.is_primary_key = 1
ORDER BY s.name, t.name, ic.key_ordinal;
