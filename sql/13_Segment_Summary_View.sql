USE CreditCardRisk_UCI;
GO

CREATE OR ALTER VIEW dbo.vw_Segments_V1 AS
SELECT s.Dimension, s.Segment, COUNT(*) AS Customers,
       SUM(c.DefaultNextMonth) AS Defaults,
       CAST(AVG(CAST(c.DefaultNextMonth AS decimal(18,8))) AS decimal(18,8)) AS DefaultRate
FROM dbo.vw_CustomerRisk_V1 c
CROSS APPLY(VALUES('LimitBand',c.LimitBand),('AgeBand',c.AgeBand),
 ('RecentStatusGroup',c.RecentStatusGroup),('DelinquencyBand',c.DelinquencyBand),
 ('StatementRatioBand',c.StatementRatioBand),('EducationGroup',c.EducationGroup))s(Dimension,Segment)
GROUP BY s.Dimension,s.Segment;
