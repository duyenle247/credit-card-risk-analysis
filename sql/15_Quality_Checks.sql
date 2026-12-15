USE CreditCardRisk_UCI;
GO
SELECT COUNT(*) AS RawRows,COUNT(DISTINCT ID) AS UniqueIDs,SUM(DEFAULT_NEXT_MONTH) AS Defaults FROM dbo.UciCreditCardRaw;
SELECT COUNT(*) AS MonthlyRows FROM dbo.vw_Monthly_V1;
SELECT CustomerID,MonthStart,COUNT(*) AS N FROM dbo.vw_Monthly_V1 GROUP BY CustomerID,MonthStart HAVING COUNT(*)>1;
SELECT Dimension,SUM(Customers) AS Customers,SUM(Defaults) AS Defaults FROM dbo.vw_Segments_V1 GROUP BY Dimension;
