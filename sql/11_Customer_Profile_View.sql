USE CreditCardRisk_UCI;
GO

-- Customer profile: one row per client (30,000 rows). Main table of the Power BI model.
-- CROSS APPLY (VALUES ...) turns the six repayment columns into rows to count delayed months per client.
-- Codes above 0 count as delayed. Codes -2 and 0 are not explained by the source, so the label keeps the code.
-- NULLIF avoids division by zero when a credit limit is 0.
CREATE OR ALTER VIEW dbo.vw_CustomerRisk_V1 AS
WITH base AS (
 SELECT r.*, d.DelinquentMonths, d.MonthsAtLeast2Late, d.MaxRepaymentCode,
        CAST(1.0*r.BILL_AMT1/NULLIF(r.LIMIT_BAL,0) AS decimal(18,6)) AS StatementToLimitSep
 FROM dbo.UciCreditCardRaw AS r
 CROSS APPLY (SELECT SUM(CASE WHEN v.Code>0 THEN 1 ELSE 0 END) AS DelinquentMonths,
                     SUM(CASE WHEN v.Code>=2 THEN 1 ELSE 0 END) AS MonthsAtLeast2Late,
                     MAX(v.Code) AS MaxRepaymentCode
              FROM (VALUES(r.PAY_0),(r.PAY_2),(r.PAY_3),(r.PAY_4),(r.PAY_5),(r.PAY_6))v(Code))d
)
SELECT ID AS CustomerID, LIMIT_BAL AS CreditLimitNTD, AGE AS Age,
 SEX AS SexCode, EDUCATION AS EducationCode, MARRIAGE AS MarriageCode,
 DEFAULT_NEXT_MONTH AS DefaultNextMonth,
 CASE WHEN AGE<30 THEN '1. Under 30' WHEN AGE<40 THEN '2. 30-39'
      WHEN AGE<50 THEN '3. 40-49' WHEN AGE<60 THEN '4. 50-59' ELSE '5. 60+' END AS AgeBand,
 CASE WHEN LIMIT_BAL<100000 THEN '1. Below 100k' WHEN LIMIT_BAL<300000 THEN '2. 100k to below 300k'
      ELSE '3. 300k and above' END AS LimitBand,
 CASE EDUCATION WHEN 1 THEN 'Graduate school' WHEN 2 THEN 'University'
      WHEN 3 THEN 'High school' WHEN 4 THEN 'Others (source code 4)' ELSE 'Unclassified (0/5/6)' END AS EducationGroup,
 PAY_0 AS RecentRepaymentCode,
 CASE WHEN PAY_0>=2 THEN '5. Delay 2+ months' WHEN PAY_0=1 THEN '4. Delay 1 month'
      WHEN PAY_0=0 THEN '3. No delay (code 0)' WHEN PAY_0=-1 THEN '2. Paid on time (-1)'
      WHEN PAY_0=-2 THEN '1. No delay (code -2)' ELSE '6. Other code' END AS RecentStatusGroup,
 CASE WHEN PAY_0>=2 THEN '2+ months late' WHEN PAY_0=1 THEN '1 month late' ELSE 'Not late' END AS RecentDelayGroup,
 CASE WHEN PAY_0>=2 THEN 2 WHEN PAY_0=1 THEN 1 ELSE 0 END AS RecentDelayOrder,
 DelinquentMonths, MonthsAtLeast2Late, MaxRepaymentCode,
 CASE WHEN DelinquentMonths=0 THEN '1. 0 delayed months'
      WHEN DelinquentMonths<=2 THEN '2. 1-2 delayed months'
      WHEN DelinquentMonths<=4 THEN '3. 3-4 delayed months' ELSE '4. 5-6 delayed months' END AS DelinquencyBand,
 BILL_AMT1 AS SeptemberBillNTD, PAY_AMT1 AS SeptemberPaymentNTD, StatementToLimitSep,
 CASE WHEN StatementToLimitSep IS NULL THEN '6. Undefined'
      WHEN StatementToLimitSep<0 THEN '1. Below 0%'
      WHEN StatementToLimitSep<0.3 THEN '2. 0% to below 30%'
      WHEN StatementToLimitSep<0.7 THEN '3. 30% to below 70%'
      WHEN StatementToLimitSep<=1 THEN '4. 70% to 100%' ELSE '5. Above 100%' END AS StatementRatioBand,
 CASE WHEN PAY_0>=2 AND DelinquentMonths>=3 THEN 1 ELSE 0 END AS ReviewSegmentFlag
FROM base;
