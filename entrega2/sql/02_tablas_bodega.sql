-- ============================================================================
-- Entrega 2 - Anexo de consultas
-- Consulta 02: número de tablas de la bodega (aceptación Fase 0)
-- ============================================================================
USE AdventureWorksDW2022;
GO

SELECT COUNT(*) AS total_tablas
FROM sys.tables;
