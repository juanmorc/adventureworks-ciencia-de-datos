-- ============================================================================
-- Consulta 24: jerarquía Producto -> Subcategoría -> Categoría
-- ============================================================================
USE AdventureWorksDW2022;
GO

SELECT
    c.EnglishProductCategoryName AS categoria,
    COUNT(DISTINCT sc.ProductSubcategoryKey) AS n_subcategorias,
    COUNT(DISTINCT p.ProductKey)             AS n_productos
FROM DimProduct AS p
JOIN DimProductSubcategory AS sc ON p.ProductSubcategoryKey = sc.ProductSubcategoryKey
JOIN DimProductCategory    AS c  ON sc.ProductCategoryKey = c.ProductCategoryKey
GROUP BY c.ProductCategoryKey, c.EnglishProductCategoryName
ORDER BY c.ProductCategoryKey;
