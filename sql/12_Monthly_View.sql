USE CreditCardRisk_UCI;
GO

CREATE OR ALTER VIEW dbo.vw_Monthly_V1 AS
SELECT r.ID AS CustomerID, m.MonthStart, CONVERT(char(7),m.MonthStart,126) AS MonthLabel,
       m.RepaymentCode, m.StatementNTD, m.PaymentNTD,
       CASE WHEN m.RepaymentCode>0 THEN 1 ELSE 0 END AS DelayedFlag
FROM dbo.UciCreditCardRaw AS r
CROSS APPLY (VALUES
 (DATEFROMPARTS(2005,4,1),r.PAY_6,r.BILL_AMT6,r.PAY_AMT6),
 (DATEFROMPARTS(2005,5,1),r.PAY_5,r.BILL_AMT5,r.PAY_AMT5),
 (DATEFROMPARTS(2005,6,1),r.PAY_4,r.BILL_AMT4,r.PAY_AMT4),
 (DATEFROMPARTS(2005,7,1),r.PAY_3,r.BILL_AMT3,r.PAY_AMT3),
 (DATEFROMPARTS(2005,8,1),r.PAY_2,r.BILL_AMT2,r.PAY_AMT2),
 (DATEFROMPARTS(2005,9,1),r.PAY_0,r.BILL_AMT1,r.PAY_AMT1)
)m(MonthStart,RepaymentCode,StatementNTD,PaymentNTD);
