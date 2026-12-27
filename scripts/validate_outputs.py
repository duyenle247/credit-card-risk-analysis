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
status_limit=pd.read_csv(root/'data/processed/StatusByLimit.csv')
rules=pd.read_csv(root/'data/processed/ReviewRuleComparison.csv')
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
    assert m.Code1Flag.tolist()==r[pay].eq(1).astype(int).tolist()
    assert m.Code2PlusFlag.tolist()==r[pay].ge(2).astype(int).tolist()
    s=summary[summary.MonthLabel==month].iloc[0]
    assert int(s.Customers)==30000
    assert int(s.TotalStatementsNTD)==int(r[bill].sum())
    assert int(s.TotalPaymentsNTD)==int(r[amount].sum())
    assert int(s.DelayedCustomers)==int(r[pay].gt(0).sum())
    assert int(s.Code1Customers)==int(r[pay].eq(1).sum())
    assert int(s.Code2PlusCustomers)==int(r[pay].ge(2).sum())
    assert math.isclose(s.Code2PlusRate,r[pay].ge(2).mean(),abs_tol=1e-8)
for dimension,group in segments.groupby('Dimension'):
    assert int(group.Customers.sum())==30000 and int(group.Defaults.sum())==6636
    expected=c.groupby(dimension).DefaultNextMonth.agg(['size','sum','mean'])
    for row in group.itertuples(index=False):
        assert int(expected.loc[row.Segment,'size'])==row.Customers
        assert int(expected.loc[row.Segment,'sum'])==row.Defaults
        assert math.isclose(float(expected.loc[row.Segment,'mean']),row.DefaultRate,abs_tol=1e-8)
delay=r.PAY_0.clip(0,2)
assert c.RecentDelayOrder.tolist()==delay.tolist()
limit=pd.cut(r.LIMIT_BAL,[0,99999,299999,float('inf')],labels=['1. Below 100k','2. 100k to below 300k','3. 300k and above']).astype(str)
cross=r.DEFAULT_NEXT_MONTH.groupby([delay,limit]).agg(['size','sum','mean'])
assert len(status_limit)==len(cross)==9
for row in status_limit.itertuples(index=False):
    size,defaults,rate=cross.loc[(row.RecentDelayOrder,row.LimitBand)]
    assert int(size)==row.Customers and int(defaults)==row.Defaults
    assert math.isclose(rate,row.DefaultRate,abs_tol=1e-7)
    assert math.isclose(100*(rate-cross.loc[(row.RecentDelayOrder,'1. Below 100k'),'mean']),row.GapToLowestLimitPts,abs_tol=0.0051)
assert len(rules)==12 and rules.RuleLabel.is_unique
for rule in rules.itertuples(index=False):
    base=r[r.PAY_0>=rule.MinRecentCode]
    keep=delayed_periods.loc[base.index]>=rule.MinDelayedMonths
    chosen=base[keep]; dropped=base[~keep]
    assert len(chosen)==rule.Customers and int(chosen.DEFAULT_NEXT_MONTH.sum())==rule.Defaults
    assert len(dropped)==rule.ExcludedCustomers and int(dropped.DEFAULT_NEXT_MONTH.sum())==rule.ExcludedDefaults
    assert math.isclose(rule.CustomerShare,len(chosen)/30000,abs_tol=1e-7)
    assert math.isclose(rule.DefaultRate,chosen.DEFAULT_NEXT_MONTH.mean(),abs_tol=1e-7)
    assert math.isclose(rule.ShareOfDefaults,chosen.DEFAULT_NEXT_MONTH.sum()/6636,abs_tol=1e-7)
    if len(dropped): assert math.isclose(rule.ExcludedDefaultRate,dropped.DEFAULT_NEXT_MONTH.mean(),abs_tol=1e-7)
review=c[c.ReviewSegmentFlag==1]
assert int(c.DefaultNextMonth.sum())==6636
assert len(review)==1952 and int(review.DefaultNextMonth.sum())==1433
assert int(monthly.DelayedFlag.sum())==25026
result={'status':'passed','checks':{'source_shape':[30000,25], 'unique_customers':30000,
    'default_count':6636,'default_rate':0.2212,'customer_month_rows':180000,
    'monthly_value_reconciliation':'All 180,000 repayment codes, statements and payments match the source columns.',
    'customer_features_and_rule_match_source':True,'segmentation_dimensions_checked':int(segments.Dimension.nunique()),
    'status_by_limit_groups':len(status_limit),
    'review_rules_compared':len(rules),
    'review_clients':1952,'review_defaults':1433,'delayed_customer_months':25026},
    'source_sha256':hashlib.sha256(source_path.read_bytes()).hexdigest()}
if args.write_report:
    (root/'reports/publication_validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2))
