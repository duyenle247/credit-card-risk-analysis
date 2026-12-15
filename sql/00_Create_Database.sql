USE master;
GO
IF DB_ID(N'CreditCardRisk_UCI') IS NULL
    EXEC(N'CREATE DATABASE CreditCardRisk_UCI');
GO
