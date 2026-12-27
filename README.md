# Credit Card Risk Analysis

**SQL Server · Power BI · Python** | Personal data analytics project | [Tiếng Việt](README.vi.md)

Which credit-card clients should a risk team review first? This project analyses **30,000 clients** and six months of repayment history to find the groups with the highest next-month default rates, and compares 12 possible review rules.

**[Dashboard PDF](reports/Credit_Card_Risk_Dashboard.pdf)** · [Power BI file](powerbi/Credit_Card_Risk.pbix) · [SQL](sql) · [DAX measures](powerbi/Measures.dax) · [Summary of findings](reports/Executive_Summary_EN.md)

![Dashboard page 1: clients 2+ months late default at 3x the average rate](reports/screenshots/overview.png)

## Three key insights

1. **Clients who are 2+ months late default at three times the average rate.** Their default rate is 69.55%, against 22.12% overall. They are 10.4% of clients but 32.8% of all defaults.
2. **Repayment status matters more than credit limit.** At 2+ months late, about 70% of clients default at every credit limit. Credit limit separates risk only among clients who are less late: for those not late, the rate falls from 18.3% at low limits to 9.8% at high limits.
3. **September's jump in late payments should not be read as a trend.** The share of late clients appears to rise from 14.8% to 22.7%, but delays appear to be coded differently from that month. Code 1 (one month late) covers 3,688 clients in September and at most 28 in any earlier month.

**Recommendation:** review the 3,130 clients who are 2+ months late first. Also requiring three or more late months cuts the list to 1,952 clients, but the 1,178 clients it drops still default at 63.2%. Use the narrower rule only if the team can review about 2,000 clients.

> These are patterns in one historical sample (Taiwan, 2005). They do not prove cause and effect, and the rules have not been tested on new data.

## Dashboard

The Power BI report has four pages and 26 DAX measures. Each page title states its main finding.

| Page | Question it answers |
|---|---|
| 1. Portfolio overview | How many clients default, and which groups stand out? |
| 2. Risk segments | Does credit limit still matter once a client is late? |
| 3. Payment history | How do statements, payments and delays change by month? |
| 4. Review rule comparison | Which clients should be reviewed, and who does each rule miss? |

![Dashboard page 2: at 2+ months late, default is about 70% at every credit limit](reports/screenshots/risk-segments.png)

<details>
<summary>View pages 3 and 4</summary>

![Dashboard page 3: September's jump in delays coincides with a coding change](reports/screenshots/payment-history.png)

![Dashboard page 4: the 3-month rule leaves out clients who still default at 63%](reports/screenshots/review-rules.png)

</details>

## Results in detail

**Default rate by repayment status and credit limit** ([data](data/processed/StatusByLimit.csv))

| Latest repayment status | Below NT$100k | NT$100k to below 300k | NT$300k and above |
|---|---:|---:|---:|
| Not late | 18.30% | 12.20% | 9.77% |
| 1 month late | 40.48% | 29.12% | 27.91% |
| **2+ months late** | **70.08%** | **68.72%** | **69.27%** |

The group that is 2+ months late with the highest limit has only 179 clients, so its rate is less precise.

**Comparing review rules** ([all 12 rules](data/processed/ReviewRuleComparison.csv))

| Rule | Clients | Default rate | Share of all defaults |
|---|---:|---:|---:|
| 1+ month late | 6,818 | 50.29% | 51.67% |
| **2+ months late** | **3,130** | **69.55%** | **32.81%** |
| 2+ months late, and late in 3+ of 6 months | 1,952 | 73.41% | 21.59% |
| 3+ months late | 463 | 71.92% | 5.02% |

## How it works

```text
UCI CSV → SQL Server table → 5 SQL views → checked CSV extracts → Power BI
```

- **SQL Server:** cleans and reshapes the data into 180,000 client-month rows, using CTEs, `CASE`, `CROSS APPLY`, and the window functions `LAG`, `FIRST_VALUE` and `ROW_NUMBER`.
- **Python:** loads the data, runs the SQL, exports the results and checks them against the source file.
- **Power BI:** a one-to-many model from clients to monthly history, plus a separate table for the review rules.

**Data checks:** totals for all 25 source columns match between the CSV and SQL Server, every client-month is unique, and every segment adds up to 30,000 clients and 6,636 defaults. No source rows were removed. Unusual values, such as 590 negative September statements, were kept and documented. See the [methodology](docs/METHODOLOGY.md) and [check results](reports/publication_validation.json).

## Run it yourself

**View the report:** open the [PDF](reports/Credit_Card_Risk_Dashboard.pdf), or download the [PBIX](powerbi/Credit_Card_Risk.pbix) and open it in Power BI Desktop. The data is included, so SQL Server is not needed.

**Check the numbers** (Python only, in PowerShell):

```powershell
git clone https://github.com/duyenle247/credit-card-risk-analysis.git
cd credit-card-risk-analysis
python -m pip install -r requirements.txt
python scripts/validate_outputs.py
```

**Rebuild everything:** this needs Windows, SQL Server, sqlcmd and Power BI Desktop. Follow the [reproduction guide](docs/REPRODUCE.md).

## Repository structure

```text
data/      Source CSV and the extracts produced by SQL
sql/       Table, views, analysis queries and quality checks
powerbi/   PBIX report, editable PBIP project and DAX measures
reports/   Dashboard PDF, screenshots and written findings
scripts/   SQL pipeline, Power BI builder and output checks
docs/      Methodology, data dictionary (Vietnamese) and reproduction guide
```

## Limitations

- The data covers Taiwan in 2005 and does not represent a bank in Vietnam today. Amounts are in NT$ (TWD).
- The review rules were chosen and assessed on the same sample. A next step is to test them on a later group of clients.
- There is one default outcome per client, so a default rate cannot be calculated for each historical month.
- The source does not fully explain repayment codes `-2` and `0`. They are kept as separate categories, and "not late" means no reported delay.

## Data source

Yeh, I. (2009). [Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients) [Dataset]. UCI Machine Learning Repository. [DOI: 10.24432/C55S3H](https://doi.org/10.24432/C55S3H). Licensed under CC BY 4.0; see [DATA_LICENSE.md](DATA_LICENSE.md).

Background references: [Power BI example](https://github.com/joseayonwu/credit-risk-analysis-powerbi) and [visual analytics notebook](https://github.com/mario-melo-data/credit-risk-visual-analytics). The SQL workflow, segment rules, findings and report layout here were created for this project.
