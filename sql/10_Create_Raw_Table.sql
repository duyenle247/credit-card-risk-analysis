USE CreditCardRisk_UCI;
GO

-- Raw table: one row per client, same 25 columns and values as the source CSV.
-- Nothing is cleaned here, so every later number can be traced back to the source.
IF OBJECT_ID(N'dbo.UciCreditCardRaw',N'U') IS NULL
CREATE TABLE dbo.UciCreditCardRaw (
    [ID] int NOT NULL PRIMARY KEY,
    [LIMIT_BAL] int NOT NULL,
    [SEX] int NOT NULL,
    [EDUCATION] int NOT NULL,
    [MARRIAGE] int NOT NULL,
    [AGE] int NOT NULL,
    [PAY_0] int NOT NULL,
    [PAY_2] int NOT NULL,
    [PAY_3] int NOT NULL,
    [PAY_4] int NOT NULL,
    [PAY_5] int NOT NULL,
    [PAY_6] int NOT NULL,
    [BILL_AMT1] int NOT NULL,
    [BILL_AMT2] int NOT NULL,
    [BILL_AMT3] int NOT NULL,
    [BILL_AMT4] int NOT NULL,
    [BILL_AMT5] int NOT NULL,
    [BILL_AMT6] int NOT NULL,
    [PAY_AMT1] int NOT NULL,
    [PAY_AMT2] int NOT NULL,
    [PAY_AMT3] int NOT NULL,
    [PAY_AMT4] int NOT NULL,
    [PAY_AMT5] int NOT NULL,
    [PAY_AMT6] int NOT NULL,
    [DEFAULT_NEXT_MONTH] int NOT NULL
);
