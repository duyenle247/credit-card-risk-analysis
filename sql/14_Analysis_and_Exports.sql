USE CreditCardRisk_UCI;
GO

-- CustomerRisk
SELECT * FROM dbo.vw_CustomerRisk_V1 ORDER BY CustomerID;

-- CustomerMonthly
SELECT * FROM dbo.vw_Monthly_V1 ORDER BY CustomerID,MonthStart;

-- Segments
SELECT * FROM dbo.vw_Segments_V1 ORDER BY Dimension,Segment;

-- MonthlySummary
SELECT MonthLabel, COUNT(*) AS Customers,
 SUM(CAST(StatementNTD AS bigint)) AS TotalStatementsNTD,
 SUM(CAST(PaymentNTD AS bigint)) AS TotalPaymentsNTD,
 SUM(DelayedFlag) AS DelayedCustomers,
 AVG(CAST(DelayedFlag AS float)) AS DelayedCustomerRate
 FROM dbo.vw_Monthly_V1 GROUP BY MonthLabel ORDER BY MonthLabel;

-- Rule-based retrospective segment; not a prediction model or a validated policy.
SELECT ReviewSegmentFlag, COUNT(*) AS Customers, SUM(DefaultNextMonth) AS Defaults,
 AVG(CAST(DefaultNextMonth AS float)) AS DefaultRate
FROM dbo.vw_CustomerRisk_V1 GROUP BY ReviewSegmentFlag;
