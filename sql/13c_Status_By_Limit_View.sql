USE CreditCardRisk_UCI;
GO

-- Does credit limit still matter once the repayment status is known?
-- Crosses the latest repayment status with the credit limit band (3 x 3 = 9 groups).
-- FIRST_VALUE compares each band with the lowest limit band in the same repayment group.
CREATE OR ALTER VIEW dbo.vw_StatusByLimit_V1 AS
WITH grouped AS (
 SELECT RecentDelayOrder, RecentDelayGroup, LimitBand,
        COUNT(*) AS Customers, SUM(DefaultNextMonth) AS Defaults
 FROM dbo.vw_CustomerRisk_V1
 GROUP BY RecentDelayOrder, RecentDelayGroup, LimitBand
), rates AS (
 SELECT *, CAST(1.0*Defaults/NULLIF(Customers,0) AS decimal(18,8)) AS DefaultRate FROM grouped
)
SELECT RecentDelayOrder, RecentDelayGroup, LimitBand, Customers, Defaults, DefaultRate,
 -- Gap to the lowest limit band inside the same repayment group, in percentage points.
 CAST(100*(DefaultRate-FIRST_VALUE(DefaultRate) OVER(PARTITION BY RecentDelayOrder ORDER BY LimitBand
      ROWS UNBOUNDED PRECEDING)) AS decimal(9,2)) AS GapToLowestLimitPts
FROM rates;
