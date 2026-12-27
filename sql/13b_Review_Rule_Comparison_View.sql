USE CreditCardRisk_UCI;
GO

-- Which clients should be reviewed first? Compares 12 threshold combinations.
-- DefaultRate shows how risky a list is; ShareOfDefaults shows how many of all defaults it contains.
-- FIRST_VALUE takes the list without a month condition, to show what the extra condition leaves out.
-- The rules overlap, so their rows must not be added together.
CREATE OR ALTER VIEW dbo.vw_ReviewRuleComparison_V1 AS
WITH rules AS (
 SELECT c.MinRecentCode, m.MinDelayedMonths
 FROM (VALUES(1),(2),(3))c(MinRecentCode)
 CROSS JOIN (VALUES(1),(2),(3),(4))m(MinDelayedMonths)
), totals AS (
 SELECT COUNT(*) AS AllCustomers, SUM(DefaultNextMonth) AS AllDefaults FROM dbo.vw_CustomerRisk_V1
), selected AS (
 SELECT r.MinRecentCode, r.MinDelayedMonths, COUNT(*) AS Customers, SUM(k.DefaultNextMonth) AS Defaults
 FROM rules r
 JOIN dbo.vw_CustomerRisk_V1 k
   ON k.RecentRepaymentCode>=r.MinRecentCode AND k.DelinquentMonths>=r.MinDelayedMonths
 GROUP BY r.MinRecentCode, r.MinDelayedMonths
), excluded AS (
 -- Clients dropped from the list when the delayed-month condition is added to the latest-code condition.
 SELECT s.*,
  FIRST_VALUE(s.Customers) OVER(PARTITION BY s.MinRecentCode ORDER BY s.MinDelayedMonths ROWS UNBOUNDED PRECEDING)-s.Customers AS ExcludedCustomers,
  FIRST_VALUE(s.Defaults) OVER(PARTITION BY s.MinRecentCode ORDER BY s.MinDelayedMonths ROWS UNBOUNDED PRECEDING)-s.Defaults AS ExcludedDefaults
 FROM selected s
)
SELECT CAST(ROW_NUMBER() OVER(ORDER BY e.MinRecentCode,e.MinDelayedMonths) AS int) AS RuleOrder,
 CONCAT('Code ',e.MinRecentCode,'+ | ',CASE WHEN e.MinDelayedMonths=1 THEN 'any months'
        ELSE CONCAT(e.MinDelayedMonths,'+ months') END) AS RuleLabel,
 e.MinRecentCode, e.MinDelayedMonths, e.Customers,
 CAST(1.0*e.Customers/t.AllCustomers AS decimal(18,8)) AS CustomerShare,
 e.Defaults,
 CAST(1.0*e.Defaults/NULLIF(e.Customers,0) AS decimal(18,8)) AS DefaultRate,
 CAST(1.0*e.Defaults/NULLIF(t.AllDefaults,0) AS decimal(18,8)) AS ShareOfDefaults,
 e.ExcludedCustomers, e.ExcludedDefaults,
 CAST(1.0*e.ExcludedDefaults/NULLIF(e.ExcludedCustomers,0) AS decimal(18,8)) AS ExcludedDefaultRate
FROM excluded e CROSS JOIN totals t;
