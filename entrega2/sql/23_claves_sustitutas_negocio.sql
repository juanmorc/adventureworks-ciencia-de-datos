-- ============================================================================
-- Consulta 23: claves sustitutas (identidad) vs claves de negocio (*AlternateKey)
--               en las tablas de dimensión.
-- ============================================================================
USE AdventureWorksDW2022;
GO

SELECT
    t.name        AS tabla,
    c.name        AS columna,
    c.is_identity AS es_identidad,
    CASE
        WHEN c.name LIKE '%AlternateKey%' THEN 'clave de negocio'
        WHEN c.is_identity = 1          THEN 'clave sustituta (identidad)'
        ELSE 'otro'
    END AS rol
FROM sys.columns AS c
JOIN sys.tables  AS t ON c.object_id = t.object_id
JOIN sys.schemas AS s ON t.schema_id = s.schema_id
WHERE s.name = 'dbo'
  AND t.name LIKE 'Dim%'
  AND c.name LIKE '%Key%'
ORDER BY t.name, c.column_id;
