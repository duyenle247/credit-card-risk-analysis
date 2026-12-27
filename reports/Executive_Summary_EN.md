# Credit Card Risk Analysis — Findings

## Objective

Describe how repayment history, credit limits and statement-to-limit ratios relate to next-month default in the public UCI sample. The analysis covers 30,000 Taiwan cardholders and six historical months in 2005; money is NT$ (TWD).

## Findings

- The sample has 6,636 defaults, a 22.12% observed rate.
- Latest repayment code >=2: 3,130 clients, 2,177 defaults, 69.55% rate.
- No positive historical delay codes: 19,931 clients, 11.71% default rate. Positive codes in 5–6 periods: 1,639 clients, 67.97% rate.
- Limits below NT$100,000: 29.80% default rate versus 13.68% for limits at least NT$300,000. This association does not establish a benefit from raising limits.
- The exploratory review rule identifies 1,952 clients (6.51% of the sample), 1,433 defaults (21.59% of all defaults), and a 73.41% observed rate within the segment. The rule is evaluated on the same sample in which it was selected.
- Latest code >=2 alone identifies 3,130 clients and 32.81% of all defaults at a 69.55% rate. The three-month condition removes 1,178 clients who still default at 63.16%, so the broader rule is preferable when coverage matters and the narrower one when review capacity is limited.
- Among clients who are not late, the default rate falls from 18.30% (limit below NT$100,000) to 9.77% (at least NT$300,000). Among clients 2+ months late it is 68.72% to 70.08% in every limit band.
- The August-to-September rise in positive delay codes (14.8% to 22.7%) coincides with a coding break: code 1 covers 3,688 clients in September and at most 28 in any earlier month. It is not interpreted as a trend.

## Suggested follow-up

Validate the review rule on a later cohort, examine the size and stability of the resulting review list, and investigate statement-to-limit outliers with verified billing-cycle definitions before considering an operational use.

## Evidence and limitations

All 25 raw numeric column totals reconcile between the input CSV and SQL Server. The monthly table contains 180,000 unique client-month keys, and each month's statements, payments and codes are checked against source columns. All segment dimensions reconcile to the portfolio count and default total.

No source rows were removed. Unclassified codes and unusual statement values remain visible. The dataset is historical and does not represent a current Vietnamese bank. No out-of-sample prediction accuracy, causal effect, reduction in default or realized financial saving is claimed. See the methodology and validation evidence for definitions and checks.

Data: Yeh, I. (2009), [UCI Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), DOI 10.24432/C55S3H, CC BY 4.0.
