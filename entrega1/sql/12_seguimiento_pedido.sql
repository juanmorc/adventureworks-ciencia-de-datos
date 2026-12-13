USE AdventureWorks2022;
GO
-- Primer pedido en Internet con varias líneas y varios motivos de compra.
DECLARE @pedido int = (
    SELECT MIN(h.SalesOrderID)
    FROM Sales.SalesOrderHeader h
    WHERE h.OnlineOrderFlag = 1
      AND (SELECT COUNT(*) FROM Sales.SalesOrderDetail d WHERE d.SalesOrderID=h.SalesOrderID)>1
      AND (SELECT COUNT(*) FROM Sales.SalesOrderHeaderSalesReason r WHERE r.SalesOrderID=h.SalesOrderID)>1
);
SELECT h.SalesOrderID, d.SalesOrderDetailID, h.CustomerID, p.Name AS Producto,
       h.OnlineOrderFlag, d.OrderQty, d.LineTotal, h.TaxAmt AS ImpuestoPedido,
       h.Freight AS FletePedido
FROM Sales.SalesOrderHeader h
JOIN Sales.Customer c ON c.CustomerID=h.CustomerID
JOIN Sales.SalesOrderDetail d ON d.SalesOrderID=h.SalesOrderID
JOIN Production.Product p ON p.ProductID=d.ProductID
WHERE h.SalesOrderID=@pedido
ORDER BY d.SalesOrderDetailID;
