-- ============================================================================
-- Consulta 26: matriz hecho -> dimensión (FK declaradas + columnas clave sin FK)
--   a) FK declaradas (incluye roles repetidos de fecha)
--   b) columnas del hecho cuyo nombre coincide con la PK de una dimensión
--      y que no tienen FK declarada
-- ============================================================================
USE AdventureWorksDW2022;
GO

WITH fk_rel AS (
    SELECT DISTINCT
        tp.name AS hecho,
        tr.name AS dimension,
        cp.name AS columna
    FROM sys.foreign_keys AS fk
    JOIN sys.foreign_key_columns AS fkc ON fk.object_id = fkc.constraint_object_id
    JOIN sys.tables  AS tp ON fkc.parent_object_id = tp.object_id
    JOIN sys.columns AS cp ON fkc.parent_object_id = cp.object_id AND fkc.parent_column_id = cp.column_id
    JOIN sys.tables  AS tr ON fkc.referenced_object_id = tr.object_id
    WHERE tp.name LIKE 'Fact%' AND tr.name LIKE 'Dim%'
),
key_col AS (
    SELECT
        t.name AS hecho,
        d.name AS dimension,
        c.name AS columna
    FROM sys.tables  AS t
    JOIN sys.columns AS c ON c.object_id = t.object_id
    JOIN sys.tables  AS d ON d.name LIKE 'Dim%'
    WHERE t.name LIKE 'Fact%'
      AND EXISTS (
          SELECT 1
          FROM sys.index_columns AS ic
          JOIN sys.indexes   AS i  ON ic.object_id = i.object_id AND ic.index_id = i.index_id
          JOIN sys.columns   AS dc ON ic.object_id = dc.object_id AND ic.column_id = dc.column_id
          WHERE i.object_id = d.object_id AND i.is_primary_key = 1 AND dc.name = c.name
      )
)
SELECT hecho, dimension, columna, 'FK declarada' AS origen FROM fk_rel
UNION ALL
SELECT hecho, dimension, columna, 'columna clave (sin FK)' AS origen
FROM key_col
WHERE NOT EXISTS (
    SELECT 1 FROM fk_rel
    WHERE fk_rel.hecho = key_col.hecho
      AND fk_rel.dimension = key_col.dimension
      AND fk_rel.columna = key_col.columna
)
ORDER BY hecho, dimension, columna;
