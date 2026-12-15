# Methodology and metric definitions

## Unit of analysis

The customer table has 30,000 rows with one source-defined next-month outcome per client. The monthly table has six rows per client, 180,000 in total. The one-to-many Power BI relationship filters from clients to history. Monthly statement snapshots are not added together and described as a point-in-time exposure.

## Descriptive features

- `DelinquentMonths`: count of six historical periods with positive repayment codes; this does not imply consecutive periods or a sum of delay severity codes.
- `MonthsAtLeast2Late`: number of periods with repayment code >=2.
- `MaxRepaymentCode`: maximum original code among the six periods.
- `StatementToLimitSep`: September statement divided by credit limit, using a decimal numerator and a zero-denominator guard.
- `ReviewSegmentFlag`: latest repayment code >=2 AND at least three periods with positive codes.
- Bands for age, limit and statement-to-limit ratio are analyst-chosen reporting categories, not regulatory or validated policy thresholds.

## Rates and denominators

| Metric | Numerator | Denominator | Full-sample result |
|---|---|---|---:|
| Default Rate | Clients with target = 1 | Clients | 6,636 / 30,000 = 22.12% |
| Review Default Rate | Defaults in review segment | Review clients | 1,433 / 1,952 = 73.41% |
| Review Share of Defaults | Defaults in review segment | All defaults in current client scope | 1,433 / 6,636 = 21.59% |
| Review client share | Review clients | All clients | 1,952 / 30,000 = 6.51% |
| Delayed Customer Month Rate | Client-month rows with positive codes | Client-month rows | 25,026 / 180,000 = 13.90% |

`Full Sample Default Rate` removes filters from the customer table to provide a benchmark. Other measures respond to their filter context. Notes marked FULL-SAMPLE FINDING are static full-sample observations; cards and charts update with the slicers.

`Avg Monthly Statements` and `Avg Monthly Payments` average monthly portfolio totals and divide by one million for display. They are not per-client averages. Statements and same-month payments need not refer to the same billing obligation, so their ratio is not labeled a debt recovery rate.

## Data-quality decisions

Preserve all source IDs and all original numeric values. Retain 35 matching attribute profiles with different IDs because there is insufficient evidence of duplicate clients. Keep the 590 negative September statements and 2,115 above-limit September statements. Classify undocumented education codes separately while retaining source codes; keep repayment codes -2 and 0 distinct rather than guessing their meaning.

## Interpretation boundaries

The findings are historical associations on a Taiwan 2005 sample. The review rule was selected and assessed in the same data and has not been tested on a later cohort. It is not a trained scoring model or a validated lending decision. There is no causal analysis, measured intervention benefit, realized loss estimate or Vietnamese regulatory NPL classification in this project.
