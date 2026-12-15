# Credit Card Risk Analysis

**SQL Server · Power BI · Python | Personal data analytics project**

[Tiếng Việt](README.vi.md) · [Power BI report](powerbi/Credit_Card_Risk.pbix) · [Dashboard PDF](reports/Credit_Card_Risk_Dashboard.pdf) · [SQL](sql) · [DAX measures](powerbi/Measures.dax)

An analysis of **30,000 credit-card clients** that examines how repayment history, credit limits and statement-to-limit ratios relate to next-month default. The workflow reshapes six months of history into **180,000 customer-month observations** and presents the results in a three-page Power BI report with **16 DAX measures**.

![Portfolio overview: customer counts, default rate and repayment-status segments](reports/screenshots/overview.png)

## Business question

Which historical customer segments have higher observed default rates, how large are those segments, and which patterns warrant further investigation?

This is descriptive analysis and rule-based segmentation. It does not claim a trained prediction model, a causal effect or a measured reduction in credit losses.

## Key findings

| Historical segment | Clients | Next-month defaults | Observed default rate |
|---|---:|---:|---:|
| Full sample | 30,000 | 6,636 | 22.12% |
| Latest repayment code ≥2 | 3,130 | 2,177 | 69.55% |
| No positive delay code in the six historical periods | 19,931 | 2,334 | 11.71% |
| Positive delay codes in 5–6 historical periods | 1,639 | 1,114 | 67.97% |
| Credit limit below NT$100,000 | 11,450 | 3,412 | 29.80% |
| Credit limit at least NT$300,000 | 5,117 | 700 | 13.68% |

An exploratory review segment combines **latest repayment code ≥2** with **positive delay codes in at least three historical periods**. It contains **1,952 clients (6.51% of the sample)** and **1,433 defaults (21.59% of all defaults)**, with a 73.41% observed default rate. The rule was selected and assessed on the same sample; these are not out-of-sample model metrics.

The findings support hypotheses for further analysis. For example, a lower default rate among high-limit clients does not establish that increasing limits reduces default.

## Dashboard

1. **Portfolio overview:** customer/default counts, sample default rate, average credit limit, and repayment/limit segments.
2. **Risk segments:** frequency of positive delay codes, segment sizes and the exploratory review rule.
3. **Payment history:** monthly statement/payment amounts and the share of customer-month records with positive delay codes.

<details>
<summary>View risk-segment and payment-history pages</summary>

![Risk-segment analysis](reports/screenshots/risk-segments.png)

![Six-month statement and payment history](reports/screenshots/payment-history.png)

</details>

## Data and definitions

- **Source:** [UCI Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), Yeh, I. (2009), [DOI: 10.24432/C55S3H](https://doi.org/10.24432/C55S3H).
- **Coverage:** Taiwan; April–September 2005 history; one next-month default label per client.
- **Currency:** NT$ / TWD, not VND.
- **License:** CC BY 4.0; attribution and conversion details are in [DATA_LICENSE.md](DATA_LICENSE.md).
- The input CSV preserves the 30,000 × 25 numeric source cells. The original target header was renamed to `DEFAULT_NEXT_MONTH`.
- `PAY_0` represents September, followed by `PAY_2` through `PAY_6` for August through April. Source codes `-2` and `0` are retained as separate categories because the public description reviewed does not fully explain them.

The source-defined default label is not treated as a Vietnamese regulatory NPL definition. Read the [data dictionary](docs/data-dictionary.vi.md) for field mappings and interpretation limits.

## Workflow and model

```text
UCI input CSV → SQL Server raw table → SQL views → verified CSV extracts → Power BI
```

SQL uses CTEs, `CASE`, `CROSS APPLY (VALUES ...)`, aggregation, `CAST` and `NULLIF` to build customer profiles, monthly history and segment summaries. Python orchestrates SQL loading, exports and reconciliation. Power BI imports the verified CSV extracts; it does not use DirectQuery.

```text
CustomerRisk[CustomerID] (1) ──→ CustomerMonthly[CustomerID] (many)
```

Filtering is one-way from customer profiles to monthly history. Customer counts/default rates use the 30,000-row table. Monthly trends use the 180,000-row table. There is one outcome label per client, so historical monthly default rates cannot be inferred from this dataset.

## Quick start

### View the completed analysis

Download and open [Credit_Card_Risk.pbix](powerbi/Credit_Card_Risk.pbix) in Power BI Desktop. It includes the saved imported data, so viewing the snapshot does not require SQL Server. Alternatively, open the [three-page PDF](reports/Credit_Card_Risk_Dashboard.pdf) or [English summary](reports/Executive_Summary_EN.md).

### Validate the included data without SQL Server

```powershell
git clone https://github.com/duyenle247/credit-card-risk-analysis.git
cd credit-card-risk-analysis
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/validate_outputs.py
```

### Reproduce SQL and rebuild the editable Power BI project

Prerequisites: Windows, SQL Server with a local instance, the **ODBC sqlcmd** utility and Power BI Desktop. The original analysis was run on SQL Server Express 2025.

```powershell
python scripts/run_analysis.py --server "lpc:.\SQLEXPRESS"
python scripts/build_powerbi_project.py
```

Then open `powerbi/Credit_Card_Risk.pbip` and select **Refresh**. The builder sets a `DataFolder` Power Query parameter to this checkout's `data/processed` folder. After moving the project, rerun the builder or update that parameter. See the [complete reproduction guide](docs/REPRODUCE.md) for database permissions, sqlcmd discovery, manual SQL steps and PBIX refresh instructions.

Refreshing Power BI reads the CSV exports. To incorporate SQL changes, rerun the SQL pipeline first, then refresh Power BI. Rebuilding the PBIP files rewrites the generated report definition, so save a copy of manual report edits first.

## Repository structure

```text
data/raw/          Public UCI input CSV and provenance
data/processed/    Customer, monthly and summary extracts from SQL
sql/               Table/view definitions, analysis and quality checks
powerbi/           Saved PBIX, editable PBIP project and DAX
reports/           PDF, screenshots, findings and validation evidence
docs/              Dictionary, methodology and reproduction guide
scripts/           SQL pipeline, Power BI builder and output validator
```

## Validation and cleaning decisions

- 30,000 unique customer IDs and no missing input cells.
- All 25 raw numeric column totals reconciled between CSV and SQL Server.
- All 180,000 customer-month keys are unique; monthly amounts and repayment codes are checked against their source columns.
- Every segmentation dimension reconciles to 30,000 clients and 6,636 defaults.
- The saved report was opened and refreshed in Power BI Desktop; credit-limit filtering and customer-to-month filtering were checked against SQL.
- Preserve 35 duplicate attribute profiles with different IDs, 590 negative September statements, and 2,115 above-limit September statements for investigation rather than assuming errors. Unclassified demographic codes retain their source values.

Evidence: [SQL results](reports/Validation_and_Results.json), [native Power BI checks](reports/PowerBI_Native_QA.json), and [publication checks](reports/publication_validation.json).

## Limitations and next steps

The historical sample is not representative of a current Vietnamese bank. Associations do not establish causation. No realized loss, recovery amount, intervention result or out-of-sample model performance is available. Same-month payments divided by statements are not treated as a validated recovery rate, and six statement snapshots are not summed and called current exposure.

Next steps are validation on a later cohort, sensitivity checks on segment thresholds, and a prediction baseline with a clearly defined evaluation design if suitable data becomes available.

## References

Dataset: Yeh, I. (2009), UCI, DOI 10.24432/C55S3H, CC BY 4.0. Topic/background references: [Power BI example](https://github.com/joseayonwu/credit-risk-analysis-powerbi) and [visual analytics notebook](https://github.com/mario-melo-data/credit-risk-visual-analytics). The SQL workflow, segment rules, calculated findings and report layout in this repository were created for this project.
