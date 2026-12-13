USE AdventureWorks2022;
GO
-- Resultado para el resumen y para la selección Año=2013, Territorio=Northwest.
SELECT CASE h.OnlineOrderFlag WHEN 1 THEN 'Internet' ELSE 'Revendedores' END AS canal,
       COUNT(DISTINCT h.SalesOrderID) AS pedidos, COUNT_BIG(*) AS lineas,
       SUM(d.OrderQty) AS unidades, SUM(d.LineTotal) AS venta_neta, a.seleccion
FROM Sales.SalesOrderHeader h
JOIN Sales.SalesOrderDetail d ON d.SalesOrderID=h.SalesOrderID
JOIN Sales.SalesTerritory t ON t.TerritoryID=h.TerritoryID
CROSS APPLY (SELECT 'Total' AS seleccion UNION ALL
             SELECT '2013 Northwest' WHERE h.OrderDate>='20130101'
               AND h.OrderDate<'20140101' AND t.Name='Northwest') a
GROUP BY h.OnlineOrderFlag, a.seleccion ORDER BY a.seleccion, canal;
