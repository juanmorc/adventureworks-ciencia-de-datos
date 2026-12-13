-- ============================================================================
-- Consulta 19: rangos de medidas tipo tasa/porcentaje/grado
-- Evidencia para clasificar medidas no aditivas (valores acotados 0..1 o pequeños).
-- ============================================================================
USE AdventureWorksDW2022;
GO

SELECT 'FactCallCenter.ServiceGrade'            AS medida, MIN(ServiceGrade) AS minimo, MAX(ServiceGrade) AS maximo FROM FactCallCenter
UNION ALL SELECT 'FactCurrencyRate.AverageRate',      MIN(AverageRate), MAX(AverageRate) FROM FactCurrencyRate
UNION ALL SELECT 'FactCurrencyRate.EndOfDayRate',     MIN(EndOfDayRate), MAX(EndOfDayRate) FROM FactCurrencyRate
UNION ALL SELECT 'FactInternetSales.UnitPriceDiscountPct', MIN(UnitPriceDiscountPct), MAX(UnitPriceDiscountPct) FROM FactInternetSales
UNION ALL SELECT 'FactResellerSales.UnitPriceDiscountPct', MIN(UnitPriceDiscountPct), MAX(UnitPriceDiscountPct) FROM FactResellerSales
UNION ALL SELECT 'DimPromotion.DiscountPct',           MIN(DiscountPct), MAX(DiscountPct) FROM DimPromotion;
