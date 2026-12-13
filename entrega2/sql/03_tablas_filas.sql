-- ============================================================================
-- Entrega 2 - Anexo de consultas
-- Consulta 03: tablas de la bodega con esquema, número de filas y clasificación
--              por prefijo (Fact*, Dim*, otras).
-- ============================================================================
USE AdventureWorksDW2022;
GO

SELECT
    s.name   AS esquema,
    t.name   AS tabla,
    SUM(p.rows) AS filas,
    CASE
        WHEN t.name LIKE 'Fact%' THEN 'Fact'
        WHEN t.name LIKE 'Dim%'  THEN 'Dim'
        ELSE 'Otra'
    END AS clasificacion
FROM sys.tables AS t
JOIN sys.schemas AS s ON t.schema_id = s.schema_id
JOIN sys.partitions AS p ON t.object_id = p.object_id AND p.index_id IN (0, 1)
GROUP BY s.name, t.name
ORDER BY s.name, t.name;
