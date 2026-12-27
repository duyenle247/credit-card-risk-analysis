# Reproduce the analysis

## 1. Review the saved outputs

Open `powerbi/Credit_Card_Risk.pbix` in Power BI Desktop to inspect the saved imported data. The PDF in `reports/` does not need Power BI. Screenshots are available on the repository home page.

## 2. Prepare Python

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/validate_outputs.py
```

If PowerShell does not allow activation, call `.\.venv\Scripts\python.exe` directly for the commands instead of changing the machine's execution policy.

## 3. Prepare SQL Server

Use a SQL Server instance accessible with your Windows account and the **ODBC sqlcmd** utility. SQL Server Express 2025 was used for the saved results. The loader first looks for `sqlcmd` on PATH, then checks the standard SQL Server ODBC tools installation path. For a different installation:

```powershell
python scripts/run_analysis.py --sqlcmd "C:\path\to\SQLCMD.EXE" --server "lpc:.\SQLEXPRESS"
```

The script uses Windows authentication, encryption and trust of the local server certificate. It contains no passwords. Your account needs permission to create `CreditCardRisk_UCI` if it does not exist, and to create the project table/views. For another server, set `--server`; the connection options are written for this local learning setup and should be reviewed for a different deployment.

## 4. Run the SQL pipeline

```powershell
python scripts/run_analysis.py --server "lpc:.\SQLEXPRESS"
```

It reads `data/raw/credit_card_clients.csv`, creates the dedicated database/table if missing, loads an empty raw table in a transaction, reconciles numeric totals, creates the five V1 views, exports six CSV files and writes `reports/Validation_and_Results.json`. Existing raw data is not deleted; an unexpected size or totals stops the pipeline. The generated loading SQL is temporary and stays in ignored `build/`.

SQL objects:

| Object | Grain / purpose |
|---|---|
| dbo.UciCreditCardRaw | One source client per row |
| dbo.vw_CustomerRisk_V1 | One client with descriptive features |
| dbo.vw_Monthly_V1 | One client-month |
| dbo.vw_Segments_V1 | One segment within one analysis dimension |
| dbo.vw_ReviewRuleComparison_V1 | One review rule (12 threshold combinations) |
| dbo.vw_StatusByLimit_V1 | One repayment status and credit limit combination |

The readable SQL files in `sql/` contain the table, views, analysis and checks. When inspecting manually in SSMS, create the database first; the pipeline handles loading. View scripts use `CREATE OR ALTER`; the final analysis and quality-check scripts are read-only.

## 5. Rebuild the editable Power BI source

```powershell
python scripts/build_powerbi_project.py
```

This uses the local repository root, generates `powerbi/Credit_Card_Risk.pbip`, report/model folders and a Power Query parameter named `DataFolder`. Open the PBIP in Power BI Desktop, select **Refresh**, and save a PBIX if desired. A source project without the excluded local data cache initially shows empty visuals until refresh.

The builder overwrites its generated PBIP report/model definitions. Save separate copies of manual report edits before rebuilding.

### Move or clone the project

Rerun the builder from the new checkout, or update **Transform data → Manage parameters → DataFolder** in the editable PBIP model to the absolute path of `data/processed`.

The checked-in PBIX is a saved snapshot of the PBIP project, with imported data. Its `DataFolder` parameter points to the folder used when it was saved. To refresh that PBIX directly, set `DataFolder` to this checkout's `data/processed` folder. The PBIP + builder route is the recommended refreshable workflow.

### Refresh order

SQL edits → rerun `run_analysis.py` → CSV extracts updated → Refresh in Power BI. Power BI does not query SQL Server directly in this version.

## 6. Check the result

```powershell
python scripts/validate_outputs.py --write-report
```

Expected: 30,000 distinct clients, 6,636 defaults, 22.12% overall default rate, 180,000 unique customer-month keys, six monthly reconciliations, 1,952 clients in the review segment and 12 compared rules. The validator compares individual monthly values with their source columns, not only portfolio totals.
