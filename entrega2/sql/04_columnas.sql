-- ============================================================================
-- Entrega 2 - Anexo de consultas
-- Consulta 04: columnas de todas las tablas con tipo, longitud, precisión,
--              escala, nulabilidad e identidad.
-- ============================================================================
USE AdventureWorksDW2022;
GO

SELECT
    s.name      AS esquema,
    t.name      AS tabla,
    c.name      AS columna,
    ty.name     AS tipo,
    c.max_length AS longitud_max,
    c.precision AS precision,
    c.scale     AS escala,
    c.is_nullable AS admite_null,
    c.is_identity AS identidad
FROM sys.columns AS c
JOIN sys.tables  AS t  ON c.object_id = t.object_id
JOIN sys.schemas AS s  ON t.schema_id = s.schema_id
JOIN sys.types   AS ty ON c.user_type_id = ty.user_type_id
ORDER BY s.name, t.name, c.column_id;
