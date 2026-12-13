SELECT
    h.OnlineOrderFlag, h.SalesOrderID, d.SalesOrderDetailID, h.SalesOrderNumber,
    CAST(h.OrderDate AS date), CAST(h.DueDate AS date), CAST(h.ShipDate AS date),
    d.ProductID, p.ProductNumber, p.Name, pc.Name, ps.Name, p.StandardCost,
    h.CustomerID, c.StoreID, s.Name, h.SalesPersonID, e.JobTitle,
    d.SpecialOfferID, o.Description,
    h.TerritoryID, t.Name, t.CountryRegionCode, t.[Group],
    COALESCE(r.ToCurrencyCode, 'USD'), cur.Name, COALESCE(r.AverageRate, 1),
    d.OrderQty, d.UnitPrice, d.UnitPriceDiscount, d.LineTotal,
    h.TaxAmt, h.Freight, ship.City, state.CountryRegionCode
FROM Sales.SalesOrderHeader AS h
JOIN Sales.SalesOrderDetail AS d ON d.SalesOrderID = h.SalesOrderID
LEFT JOIN Production.Product AS p ON p.ProductID = d.ProductID
LEFT JOIN Production.ProductSubcategory AS ps ON ps.ProductSubcategoryID = p.ProductSubcategoryID
LEFT JOIN Production.ProductCategory AS pc ON pc.ProductCategoryID = ps.ProductCategoryID
LEFT JOIN Sales.Customer AS c ON c.CustomerID = h.CustomerID
LEFT JOIN Sales.Store AS s ON s.BusinessEntityID = c.StoreID
LEFT JOIN HumanResources.Employee AS e ON e.BusinessEntityID = h.SalesPersonID
LEFT JOIN Sales.SpecialOffer AS o ON o.SpecialOfferID = d.SpecialOfferID
LEFT JOIN Sales.SalesTerritory AS t ON t.TerritoryID = h.TerritoryID
LEFT JOIN Sales.CurrencyRate AS r ON r.CurrencyRateID = h.CurrencyRateID
LEFT JOIN Sales.Currency AS cur ON cur.CurrencyCode = COALESCE(r.ToCurrencyCode, 'USD')
LEFT JOIN Person.Address AS ship ON ship.AddressID = h.ShipToAddressID
LEFT JOIN Person.StateProvince AS state ON state.StateProvinceID = ship.StateProvinceID;
