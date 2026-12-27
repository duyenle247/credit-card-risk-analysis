USE CreditCardRisk_UCI;
GO

-- Checks to run after loading. Expected: 30,000 unique clients, 6,636 defaults, 180,000 monthly rows,
-- no duplicate client-month, and the same totals in every segmentation.

-- Raw table size, unique clients and defaults.
SELECT COUNT(*) AS RawRows,COUNT(DISTINCT ID) AS UniqueIDs,SUM(DEFAULT_NEXT_MONTH) AS Defaults FROM dbo.UciCreditCardRaw;

-- Six months per client: 30,000 x 6.
SELECT COUNT(*) AS MonthlyRows FROM dbo.vw_Monthly_V1;

-- Duplicate client-months. Expected: no rows.
SELECT CustomerID,MonthStart,COUNT(*) AS N FROM dbo.vw_Monthly_V1 GROUP BY CustomerID,MonthStart HAVING COUNT(*)>1;

-- Every segmentation must add up to the same totals.
SELECT Dimension,SUM(Customers) AS Customers,SUM(Defaults) AS Defaults FROM dbo.vw_Segments_V1 GROUP BY Dimension;

-- Coding break: code 1 is almost unused before September.
SELECT MonthLabel,SUM(Code1Flag) AS Code1Customers,SUM(Code2PlusFlag) AS Code2PlusCustomers FROM dbo.vw_Monthly_V1 GROUP BY MonthLabel ORDER BY MonthLabel;

-- Where do clients go when they first become late? LAG reads the code of the previous month.
WITH steps AS (SELECT MonthLabel,RepaymentCode,LAG(RepaymentCode) OVER(PARTITION BY CustomerID ORDER BY MonthStart) AS PreviousCode FROM dbo.vw_Monthly_V1)
SELECT MonthLabel,SUM(CASE WHEN RepaymentCode=1 THEN 1 ELSE 0 END) AS NewAtCode1,SUM(CASE WHEN RepaymentCode>=2 THEN 1 ELSE 0 END) AS NewAtCode2Plus
FROM steps WHERE PreviousCode<=0 GROUP BY MonthLabel ORDER BY MonthLabel;
