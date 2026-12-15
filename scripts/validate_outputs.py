"""Validate committed outputs directly against the public source CSV."""
from pathlib import Path
import argparse, hashlib, json, math
import pandas as pd

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--project-dir',type=Path,default=Path(__file__).resolve().parents[1])
parser.add_argument('--write-report',action='store_true')
args=parser.parse_args()
root=args.project_dir.resolve()
source_path=root/'data/raw/credit_card_clients.csv'
raw=pd.read_csv(source_path)
customers=pd.read_csv(root/'data/processed/CustomerRisk.csv')
monthly=pd.read_csv(root/'data/processed/CustomerMonthly.csv')
segments=pd.read_csv(root/'data/processed/Segments.csv')
summary=pd.read_csv(root/'data/processed/MonthlySummary.csv')
assert raw.shape==(30000,25)
assert raw.ID.is_unique and not raw.isna().any().any()
assert raw.DEFAULT_NEXT_MONTH.isin([0,1]).all()
assert len(customers)==30000 and customers.CustomerID.is_unique
assert set(customers.CustomerID)==set(raw.ID)
r=raw.set_index('ID').sort_index()
c=customers.set_index('CustomerID').sort_index()
assert c.DefaultNextMonth.tolist()==r.DEFAULT_NEXT_MONTH.tolist()
assert c.CreditLimitNTD.tolist()==r.LIMIT_BAL.tolist()
codes=['PAY_0','PAY_2','PAY_3','PAY_4','PAY_5','PAY_6']
delayed_periods=r[codes].gt(0).sum(axis=1)
expected_rule=((r.PAY_0>=2)&(delayed_periods>=3)).astype(int)
assert c.DelinquentMonths.tolist()==delayed_periods.tolist()
assert c.ReviewSegmentFlag.tolist()==expected_rule.tolist()
for customer_id in c.index:
    assert math.isclose(c.loc[customer_id,'StatementToLimitSep'],r.loc[customer_id,'BILL_AMT1']/r.loc[customer_id,'LIMIT_BAL'],abs_tol=0.000001)
assert len(monthly)==180000 and not monthly.duplicated(['CustomerID','MonthLabel']).any()
mapping={'2005-04':('PAY_6','BILL_AMT6','PAY_AMT6'),'2005-05':('PAY_5','BILL_AMT5','PAY_AMT5'),
         '2005-06':('PAY_4','BILL_AMT4','PAY_AMT4'),'2005-07':('PAY_3','BILL_AMT3','PAY_AMT3'),
         '2005-08':('PAY_2','BILL_AMT2','PAY_AMT2'),'2005-09':('PAY_0','BILL_AMT1','PAY_AMT1')}
assert set(monthly.MonthLabel)==set(mapping)
for month,(pay,bill,amount) in mapping.items():
    m=monthly[monthly.MonthLabel==month].set_index('CustomerID').sort_index()
    assert len(m)==30000 and m.index.tolist()==r.index.tolist()
    assert m.RepaymentCode.tolist()==r[pay].tolist()
    assert m.StatementNTD.tolist()==r[bill].tolist()
    assert m.PaymentNTD.tolist()==r[amount].tolist()
    assert m.DelayedFlag.tolist()==r[pay].gt(0).astype(int).tolist()
    s=summary[summary.MonthLabel==month].iloc[0]
    assert int(s.Customers)==30000
    assert int(s.TotalStatementsNTD)==int(r[bill].sum())
    assert int(s.TotalPaymentsNTD)==int(r[amount].sum())
    assert int(s.DelayedCustomers)==int(r[pay].gt(0).sum())
for dimension,group in segments.groupby('Dimension'):
    assert int(group.Customers.sum())==30000 and int(group.Defaults.sum())==6636
    expected=c.groupby(dimension).DefaultNextMonth.agg(['size','sum','mean'])
    for row in group.itertuples(index=False):
        assert int(expected.loc[row.Segment,'size'])==row.Customers
        assert int(expected.loc[row.Segment,'sum'])==row.Defaults
        assert math.isclose(float(expected.loc[row.Segment,'mean']),row.DefaultRate,abs_tol=1e-8)
review=c[c.ReviewSegmentFlag==1]
assert int(c.DefaultNextMonth.sum())==6636
assert len(review)==1952 and int(review.DefaultNextMonth.sum())==1433
assert int(monthly.DelayedFlag.sum())==25026
result={'status':'passed','checks':{'source_shape':[30000,25], 'unique_customers':30000,
    'default_count':6636,'default_rate':0.2212,'customer_month_rows':180000,
    'monthly_value_reconciliation':'All 180,000 repayment codes, statements and payments match the source columns.',
    'customer_features_and_rule_match_source':True,'segmentation_dimensions_checked':int(segments.Dimension.nunique()),
    'review_clients':1952,'review_defaults':1433,'delayed_customer_months':25026},
    'source_sha256':hashlib.sha256(source_path.read_bytes()).hexdigest()}
if args.write_report:
    (root/'reports/publication_validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2))
