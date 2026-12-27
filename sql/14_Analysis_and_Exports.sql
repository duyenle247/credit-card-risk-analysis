USE CreditCardRisk_UCI;
GO

-- Final queries. Each named result is exported to data/processed; Power BI reads those CSV files.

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
 AVG(CAST(DelayedFlag AS float)) AS DelayedCustomerRate,
 SUM(Code1Flag) AS Code1Customers,
 SUM(Code2PlusFlag) AS Code2PlusCustomers,
 AVG(CAST(Code2PlusFlag AS float)) AS Code2PlusRate
 FROM dbo.vw_Monthly_V1 GROUP BY MonthLabel ORDER BY MonthLabel;

-- ReviewRuleComparison
SELECT * FROM dbo.vw_ReviewRuleComparison_V1 ORDER BY RuleOrder;

-- StatusByLimit
SELECT * FROM dbo.vw_StatusByLimit_V1 ORDER BY RecentDelayOrder,LimitBand;

-- Rule-based retrospective segment; not a prediction model or a validated policy.
SELECT ReviewSegmentFlag, COUNT(*) AS Customers, SUM(DefaultNextMonth) AS Defaults,
 AVG(CAST(DefaultNextMonth AS float)) AS DefaultRate
FROM dbo.vw_CustomerRisk_V1 GROUP BY ReviewSegmentFlag;
