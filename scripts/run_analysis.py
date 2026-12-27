"""Build an auditable SQL analysis from the unchanged public UCI CSV."""
from pathlib import Path
import argparse, hashlib, json, shutil, subprocess
import pandas as pd

parser=argparse.ArgumentParser()
parser.add_argument('--project-dir', type=Path, default=Path(__file__).resolve().parents[1])
parser.add_argument('--server', default=r'lpc:.\SQLEXPRESS')
parser.add_argument('--sqlcmd', help='Path to the ODBC sqlcmd executable, if not on PATH')
args=parser.parse_args()
ROOT=Path(args.project_dir)
OUT=ROOT
for folder in ['sql','data/processed','reports','build']:
    (OUT/folder).mkdir(parents=True,exist_ok=True)
source=ROOT/'data'/'raw'/'credit_card_clients.csv'
data=pd.read_csv(source)
assert data.shape==(30000,25) and data.ID.is_unique and data.notna().all().all()
SQLCMD=args.sqlcmd or shutil.which('sqlcmd')
if not SQLCMD:
    fallback=Path(r'C:\Program Files\Microsoft SQL Server\Client SDK\ODBC\180\Tools\Binn\SQLCMD.EXE')
    if fallback.is_file():
        SQLCMD=str(fallback)
if not SQLCMD:
    parser.error('ODBC sqlcmd was not found. Install it or pass --sqlcmd with its executable path.')
def run_sql(sql=None, database='CreditCardRisk_UCI', input_file=None):
    command=[SQLCMD,'-S',args.server,'-E','-C','-b','-l','15','-d',database,'-y','0','-w','65535']
    query_text=sql if sql and sql.lstrip().upper().startswith('CREATE') else 'SET NOCOUNT ON; '+(sql or '')
    command += ['-i',str(input_file),'-f','65001'] if input_file else ['-Q',query_text]
    result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',errors='replace')
    if result.returncode: raise RuntimeError(result.stderr+'\n'+result.stdout[:3000])
    return result.stdout
def query_rows(sql):
    output=run_sql(sql.rstrip().rstrip(';')+' FOR JSON PATH, INCLUDE_NULL_VALUES')
    start=output.find('[')
    if start<0: raise RuntimeError('SQL did not return a JSON array: '+output[:400])
    return json.loads(''.join(output[start:].splitlines()).strip())
run_sql("IF DB_ID(N'CreditCardRisk_UCI') IS NULL EXEC(N'CREATE DATABASE CreditCardRisk_UCI')",database='master')
ddl='IF OBJECT_ID(N\'dbo.UciCreditCardRaw\',N\'U\') IS NULL\nCREATE TABLE dbo.UciCreditCardRaw (\n'+',\n'.join('    ['+c+'] int NOT NULL'+(' PRIMARY KEY' if c=='ID' else '') for c in data.columns)+'\n);'
run_sql(ddl)
count=query_rows('SELECT COUNT(*) AS n FROM dbo.UciCreditCardRaw')[0]['n']
if count==0:
    load_sql=['SET NOCOUNT ON; SET XACT_ABORT ON; BEGIN TRANSACTION;']
    for start in range(0,len(data),500):
        load_sql.append('INSERT INTO dbo.UciCreditCardRaw VALUES\n'+',\n'.join('('+','.join(str(int(x)) for x in row)+')' for row in data.iloc[start:start+500].itertuples(index=False,name=None))+';')
    load_sql.append('COMMIT;')
    load_path=OUT/'build'/'Load_Public_UCI_Rows.sql'
    load_path.write_text('\n'.join(load_sql),encoding='utf-8')
    run_sql(input_file=load_path)
elif count!=len(data):
    raise RuntimeError('Existing raw table has unexpected size; no data overwritten.')
expected=[int(data[c].sum()) for c in data.columns]
observed_row=query_rows('SELECT '+','.join('SUM(CAST(['+c+'] AS bigint)) AS ['+c+']' for c in data.columns)+' FROM dbo.UciCreditCardRaw')[0]
observed=[observed_row[c] for c in data.columns]
assert observed==expected, 'SQL raw column totals disagree with CSV'

customer_sql=r'''
CREATE OR ALTER VIEW dbo.vw_CustomerRisk_V1 AS
WITH base AS (
 SELECT r.*, d.DelinquentMonths, d.MonthsAtLeast2Late, d.MaxRepaymentCode,
        CAST(1.0*r.BILL_AMT1/NULLIF(r.LIMIT_BAL,0) AS decimal(18,6)) AS StatementToLimitSep
 FROM dbo.UciCreditCardRaw AS r
 CROSS APPLY (SELECT SUM(CASE WHEN v.Code>0 THEN 1 ELSE 0 END) AS DelinquentMonths,
                     SUM(CASE WHEN v.Code>=2 THEN 1 ELSE 0 END) AS MonthsAtLeast2Late,
                     MAX(v.Code) AS MaxRepaymentCode
              FROM (VALUES(r.PAY_0),(r.PAY_2),(r.PAY_3),(r.PAY_4),(r.PAY_5),(r.PAY_6))v(Code))d
)
SELECT ID AS CustomerID, LIMIT_BAL AS CreditLimitNTD, AGE AS Age,
 SEX AS SexCode, EDUCATION AS EducationCode, MARRIAGE AS MarriageCode,
 DEFAULT_NEXT_MONTH AS DefaultNextMonth,
 CASE WHEN AGE<30 THEN '1. Under 30' WHEN AGE<40 THEN '2. 30-39'
      WHEN AGE<50 THEN '3. 40-49' WHEN AGE<60 THEN '4. 50-59' ELSE '5. 60+' END AS AgeBand,
 CASE WHEN LIMIT_BAL<100000 THEN '1. Below 100k' WHEN LIMIT_BAL<300000 THEN '2. 100k to below 300k'
      ELSE '3. 300k and above' END AS LimitBand,
 CASE EDUCATION WHEN 1 THEN 'Graduate school' WHEN 2 THEN 'University'
      WHEN 3 THEN 'High school' WHEN 4 THEN 'Others (source code 4)' ELSE 'Unclassified (0/5/6)' END AS EducationGroup,
 PAY_0 AS RecentRepaymentCode,
 CASE WHEN PAY_0>=2 THEN '5. Delay 2+ months' WHEN PAY_0=1 THEN '4. Delay 1 month'
      WHEN PAY_0=0 THEN '3. No delay (code 0)' WHEN PAY_0=-1 THEN '2. Paid on time (-1)'
      WHEN PAY_0=-2 THEN '1. No delay (code -2)' ELSE '6. Other code' END AS RecentStatusGroup,
 CASE WHEN PAY_0>=2 THEN '2+ months late' WHEN PAY_0=1 THEN '1 month late' ELSE 'Not late' END AS RecentDelayGroup,
 CASE WHEN PAY_0>=2 THEN 2 WHEN PAY_0=1 THEN 1 ELSE 0 END AS RecentDelayOrder,
 DelinquentMonths, MonthsAtLeast2Late, MaxRepaymentCode,
 CASE WHEN DelinquentMonths=0 THEN '1. 0 delayed months'
      WHEN DelinquentMonths<=2 THEN '2. 1-2 delayed months'
      WHEN DelinquentMonths<=4 THEN '3. 3-4 delayed months' ELSE '4. 5-6 delayed months' END AS DelinquencyBand,
 BILL_AMT1 AS SeptemberBillNTD, PAY_AMT1 AS SeptemberPaymentNTD, StatementToLimitSep,
 CASE WHEN StatementToLimitSep IS NULL THEN '6. Undefined'
      WHEN StatementToLimitSep<0 THEN '1. Below 0%'
      WHEN StatementToLimitSep<0.3 THEN '2. 0% to below 30%'
      WHEN StatementToLimitSep<0.7 THEN '3. 30% to below 70%'
      WHEN StatementToLimitSep<=1 THEN '4. 70% to 100%' ELSE '5. Above 100%' END AS StatementRatioBand,
 CASE WHEN PAY_0>=2 AND DelinquentMonths>=3 THEN 1 ELSE 0 END AS ReviewSegmentFlag
FROM base;
'''
monthly_sql=r'''
CREATE OR ALTER VIEW dbo.vw_Monthly_V1 AS
SELECT r.ID AS CustomerID, m.MonthStart, CONVERT(char(7),m.MonthStart,126) AS MonthLabel,
       m.RepaymentCode, m.StatementNTD, m.PaymentNTD,
       CASE WHEN m.RepaymentCode>0 THEN 1 ELSE 0 END AS DelayedFlag,
       CASE WHEN m.RepaymentCode=1 THEN 1 ELSE 0 END AS Code1Flag,
       CASE WHEN m.RepaymentCode>=2 THEN 1 ELSE 0 END AS Code2PlusFlag
FROM dbo.UciCreditCardRaw AS r
CROSS APPLY (VALUES
 (DATEFROMPARTS(2005,4,1),r.PAY_6,r.BILL_AMT6,r.PAY_AMT6),
 (DATEFROMPARTS(2005,5,1),r.PAY_5,r.BILL_AMT5,r.PAY_AMT5),
 (DATEFROMPARTS(2005,6,1),r.PAY_4,r.BILL_AMT4,r.PAY_AMT4),
 (DATEFROMPARTS(2005,7,1),r.PAY_3,r.BILL_AMT3,r.PAY_AMT3),
 (DATEFROMPARTS(2005,8,1),r.PAY_2,r.BILL_AMT2,r.PAY_AMT2),
 (DATEFROMPARTS(2005,9,1),r.PAY_0,r.BILL_AMT1,r.PAY_AMT1)
)m(MonthStart,RepaymentCode,StatementNTD,PaymentNTD);
'''
segment_sql=r'''
CREATE OR ALTER VIEW dbo.vw_Segments_V1 AS
SELECT s.Dimension, s.Segment, COUNT(*) AS Customers,
       SUM(c.DefaultNextMonth) AS Defaults,
       CAST(AVG(CAST(c.DefaultNextMonth AS decimal(18,8))) AS decimal(18,8)) AS DefaultRate
FROM dbo.vw_CustomerRisk_V1 c
CROSS APPLY(VALUES('LimitBand',c.LimitBand),('AgeBand',c.AgeBand),
 ('RecentStatusGroup',c.RecentStatusGroup),('DelinquencyBand',c.DelinquencyBand),
 ('StatementRatioBand',c.StatementRatioBand),('EducationGroup',c.EducationGroup))s(Dimension,Segment)
GROUP BY s.Dimension,s.Segment;
'''
comparison_sql=r'''
CREATE OR ALTER VIEW dbo.vw_ReviewRuleComparison_V1 AS
WITH rules AS (
 SELECT c.MinRecentCode, m.MinDelayedMonths
 FROM (VALUES(1),(2),(3))c(MinRecentCode)
 CROSS JOIN (VALUES(1),(2),(3),(4))m(MinDelayedMonths)
), totals AS (
 SELECT COUNT(*) AS AllCustomers, SUM(DefaultNextMonth) AS AllDefaults FROM dbo.vw_CustomerRisk_V1
), selected AS (
 SELECT r.MinRecentCode, r.MinDelayedMonths, COUNT(*) AS Customers, SUM(k.DefaultNextMonth) AS Defaults
 FROM rules r
 JOIN dbo.vw_CustomerRisk_V1 k
   ON k.RecentRepaymentCode>=r.MinRecentCode AND k.DelinquentMonths>=r.MinDelayedMonths
 GROUP BY r.MinRecentCode, r.MinDelayedMonths
), excluded AS (
 -- Clients dropped from the list when the delayed-month condition is added to the latest-code condition.
 SELECT s.*,
  FIRST_VALUE(s.Customers) OVER(PARTITION BY s.MinRecentCode ORDER BY s.MinDelayedMonths ROWS UNBOUNDED PRECEDING)-s.Customers AS ExcludedCustomers,
  FIRST_VALUE(s.Defaults) OVER(PARTITION BY s.MinRecentCode ORDER BY s.MinDelayedMonths ROWS UNBOUNDED PRECEDING)-s.Defaults AS ExcludedDefaults
 FROM selected s
)
SELECT CAST(ROW_NUMBER() OVER(ORDER BY e.MinRecentCode,e.MinDelayedMonths) AS int) AS RuleOrder,
 CONCAT('Code ',e.MinRecentCode,'+ | ',CASE WHEN e.MinDelayedMonths=1 THEN 'any months'
        ELSE CONCAT(e.MinDelayedMonths,'+ months') END) AS RuleLabel,
 e.MinRecentCode, e.MinDelayedMonths, e.Customers,
 CAST(1.0*e.Customers/t.AllCustomers AS decimal(18,8)) AS CustomerShare,
 e.Defaults,
 CAST(1.0*e.Defaults/NULLIF(e.Customers,0) AS decimal(18,8)) AS DefaultRate,
 CAST(1.0*e.Defaults/NULLIF(t.AllDefaults,0) AS decimal(18,8)) AS ShareOfDefaults,
 e.ExcludedCustomers, e.ExcludedDefaults,
 CAST(1.0*e.ExcludedDefaults/NULLIF(e.ExcludedCustomers,0) AS decimal(18,8)) AS ExcludedDefaultRate
FROM excluded e CROSS JOIN totals t;
'''
status_limit_sql=r'''
CREATE OR ALTER VIEW dbo.vw_StatusByLimit_V1 AS
WITH grouped AS (
 SELECT RecentDelayOrder, RecentDelayGroup, LimitBand,
        COUNT(*) AS Customers, SUM(DefaultNextMonth) AS Defaults
 FROM dbo.vw_CustomerRisk_V1
 GROUP BY RecentDelayOrder, RecentDelayGroup, LimitBand
), rates AS (
 SELECT *, CAST(1.0*Defaults/NULLIF(Customers,0) AS decimal(18,8)) AS DefaultRate FROM grouped
)
SELECT RecentDelayOrder, RecentDelayGroup, LimitBand, Customers, Defaults, DefaultRate,
 -- Gap to the lowest limit band inside the same repayment group, in percentage points.
 CAST(100*(DefaultRate-FIRST_VALUE(DefaultRate) OVER(PARTITION BY RecentDelayOrder ORDER BY LimitBand
      ROWS UNBOUNDED PRECEDING)) AS decimal(9,2)) AS GapToLowestLimitPts
FROM rates;
'''
# Purpose of each SQL file; written as a header comment.
file_notes={
 '10_Create_Raw_Table.sql':"""Raw table: one row per client, same 25 columns and values as the source CSV.
Nothing is cleaned here, so every later number can be traced back to the source.""",
 '11_Customer_Profile_View.sql':"""Customer profile: one row per client (30,000 rows). Main table of the Power BI model.
CROSS APPLY (VALUES ...) turns the six repayment columns into rows to count delayed months per client.
Codes above 0 count as delayed. Codes -2 and 0 are not explained by the source, so the label keeps the code.
NULLIF avoids division by zero when a credit limit is 0.""",
 '12_Monthly_View.sql':"""Monthly history: one row per client and month (180,000 rows), unpivoted from the wide source.
PAY_0 is September 2005 and PAY_6 is April 2005; the source has no PAY_1.
Code 1 and code 2+ have separate flags because code 1 is almost unused before September.""",
 '13_Segment_Summary_View.sql':"""Segment summary: client count, defaults and default rate for six one-way segmentations.
CROSS APPLY gives each client one row per dimension, so a single GROUP BY covers all of them.""",
 '13b_Review_Rule_Comparison_View.sql':"""Which clients should be reviewed first? Compares 12 threshold combinations.
DefaultRate shows how risky a list is; ShareOfDefaults shows how many of all defaults it contains.
FIRST_VALUE takes the list without a month condition, to show what the extra condition leaves out.
The rules overlap, so their rows must not be added together.""",
 '13c_Status_By_Limit_View.sql':"""Does credit limit still matter once the repayment status is known?
Crosses the latest repayment status with the credit limit band (3 x 3 = 9 groups).
FIRST_VALUE compares each band with the lowest limit band in the same repayment group.""",
 '14_Analysis_and_Exports.sql':"""Final queries. Each named result is exported to data/processed; Power BI reads those CSV files.""",
 '15_Quality_Checks.sql':"""Checks to run after loading. Expected: 30,000 unique clients, 6,636 defaults, 180,000 monthly rows,
no duplicate client-month, and the same totals in every segmentation."""}
def with_note(filename,body):
    return 'USE CreditCardRisk_UCI;\nGO\n\n'+'\n'.join('-- '+line for line in file_notes[filename].splitlines())+('\n\n' if body.lstrip('\n').startswith('--') else '\n')+body.lstrip('\n')
for filename,sql in [('11_Customer_Profile_View.sql',customer_sql),('12_Monthly_View.sql',monthly_sql),('13_Segment_Summary_View.sql',segment_sql),('13b_Review_Rule_Comparison_View.sql',comparison_sql),('13c_Status_By_Limit_View.sql',status_limit_sql)]:
    (OUT/'sql'/filename).write_text(with_note(filename,sql),encoding='utf-8-sig')
    run_sql(sql)

queries={
 'CustomerRisk':'SELECT * FROM dbo.vw_CustomerRisk_V1 ORDER BY CustomerID',
 'CustomerMonthly':'SELECT * FROM dbo.vw_Monthly_V1 ORDER BY CustomerID,MonthStart',
 'Segments':'SELECT * FROM dbo.vw_Segments_V1 ORDER BY Dimension,Segment',
 'MonthlySummary':'''SELECT MonthLabel, COUNT(*) AS Customers,
 SUM(CAST(StatementNTD AS bigint)) AS TotalStatementsNTD,
 SUM(CAST(PaymentNTD AS bigint)) AS TotalPaymentsNTD,
 SUM(DelayedFlag) AS DelayedCustomers,
 AVG(CAST(DelayedFlag AS float)) AS DelayedCustomerRate,
 SUM(Code1Flag) AS Code1Customers,
 SUM(Code2PlusFlag) AS Code2PlusCustomers,
 AVG(CAST(Code2PlusFlag AS float)) AS Code2PlusRate
 FROM dbo.vw_Monthly_V1 GROUP BY MonthLabel ORDER BY MonthLabel''',
 'ReviewRuleComparison':'SELECT * FROM dbo.vw_ReviewRuleComparison_V1 ORDER BY RuleOrder',
 'StatusByLimit':'SELECT * FROM dbo.vw_StatusByLimit_V1 ORDER BY RecentDelayOrder,LimitBand',
}
tables={}
for name,query in queries.items():
    frame=pd.DataFrame.from_records(query_rows(query))
    for c in frame.columns:
        if c in ['StatementToLimitSep','DefaultRate','CustomerShare','ShareOfDefaults','ExcludedDefaultRate','GapToLowestLimitPts']:
            frame[c]=pd.to_numeric(frame[c],errors='coerce')
    frame.to_csv(OUT/'data'/'processed'/(name+'.csv'),index=False,encoding='utf-8',lineterminator='\n')
    tables[name]=frame
customers=tables['CustomerRisk']; months=tables['CustomerMonthly']; seg=tables['Segments']
assert len(customers)==30000 and customers.CustomerID.nunique()==30000
assert len(months)==180000 and not months.duplicated(['CustomerID','MonthStart']).any()
assert int(customers.DefaultNextMonth.sum())==6636
for dim,g in seg.groupby('Dimension'):
    assert int(g.Customers.sum())==30000 and int(g.Defaults.sum())==6636
for month,idx in [('2005-04',6),('2005-05',5),('2005-06',4),('2005-07',3),('2005-08',2),('2005-09',1)]:
    g=months[months.MonthLabel==month]
    assert len(g)==30000
    assert int(g.StatementNTD.sum())==int(data['BILL_AMT'+str(idx)].sum())
    assert int(g.PaymentNTD.sum())==int(data['PAY_AMT'+str(idx)].sum())

assert (months.Code1Flag+months.Code2PlusFlag==months.DelayedFlag).all()

review=customers[customers.ReviewSegmentFlag==1]
other=customers[customers.ReviewSegmentFlag==0]
assert len(tables['StatusByLimit'])==9 and int(tables['StatusByLimit'].Defaults.sum())==6636
rules=tables['ReviewRuleComparison'].set_index(['MinRecentCode','MinDelayedMonths'])
broad=rules.loc[(2,1)]; strict=rules.loc[(2,3)]
assert len(rules)==12 and int(strict.Customers)==len(review)
stats={'customers':30000,'defaults':6636,'default_rate':0.2212,'customer_month_rows':180000,
       'review_rule':'RecentRepaymentCode >= 2 AND DelinquentMonths >= 3',
       'review_customers':len(review),'review_defaults':int(review.DefaultNextMonth.sum()),
       'review_default_rate':float(review.DefaultNextMonth.mean()),
       'review_share_of_all_defaults':float(review.DefaultNextMonth.sum()/6636),
       'broad_rule':'RecentRepaymentCode >= 2',
       'broad_customers':int(broad.Customers),'broad_defaults':int(broad.Defaults),
       'broad_default_rate':float(broad.Defaults/broad.Customers),
       'broad_share_of_all_defaults':float(broad.Defaults/6636),
       'excluded_by_month_condition':{'customers':int(strict.ExcludedCustomers),'defaults':int(strict.ExcludedDefaults),
                                      'default_rate':float(strict.ExcludedDefaults/strict.ExcludedCustomers)},
       'other_customers':len(other),'other_default_rate':float(other.DefaultNextMonth.mean()),
       'duplicate_attributes_excluding_id':int(data.drop(columns=['ID']).duplicated().sum()),
       'negative_september_statements':int((data.BILL_AMT1<0).sum()),
       'over_limit_september_statements':int((data.BILL_AMT1>data.LIMIT_BAL).sum()),
       'education_unclassified':int(data.EDUCATION.isin([0,5,6]).sum()),
       'marriage_unclassified':int((data.MARRIAGE==0).sum()),
       'raw_source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
       'checks':{'raw_sql_numeric_totals_equal_source':True,'customer_ids_unique':True,
                 'monthly_keys_unique':True,'six_month_totals_equal_source':True,
                 'every_segment_dimension_reconciles_to_total':True}}
(OUT/'reports'/'Validation_and_Results.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
analysis_sql='\n'+'\n\n'.join('-- '+name+'\n'+query+';' for name,query in queries.items())
analysis_sql+='''\n\n-- Rule-based retrospective segment; not a prediction model or a validated policy.\nSELECT ReviewSegmentFlag, COUNT(*) AS Customers, SUM(DefaultNextMonth) AS Defaults,\n AVG(CAST(DefaultNextMonth AS float)) AS DefaultRate\nFROM dbo.vw_CustomerRisk_V1 GROUP BY ReviewSegmentFlag;\n'''
(OUT/'sql'/'14_Analysis_and_Exports.sql').write_text(with_note('14_Analysis_and_Exports.sql',analysis_sql),encoding='utf-8-sig')
(OUT/'sql'/'10_Create_Raw_Table.sql').write_text(with_note('10_Create_Raw_Table.sql',ddl+'\n'),encoding='utf-8-sig')
qa='''\n-- Raw table size, unique clients and defaults.\nSELECT COUNT(*) AS RawRows,COUNT(DISTINCT ID) AS UniqueIDs,SUM(DEFAULT_NEXT_MONTH) AS Defaults FROM dbo.UciCreditCardRaw;\n\n-- Six months per client: 30,000 x 6.\nSELECT COUNT(*) AS MonthlyRows FROM dbo.vw_Monthly_V1;\n\n-- Duplicate client-months. Expected: no rows.\nSELECT CustomerID,MonthStart,COUNT(*) AS N FROM dbo.vw_Monthly_V1 GROUP BY CustomerID,MonthStart HAVING COUNT(*)>1;\n\n-- Every segmentation must add up to the same totals.\nSELECT Dimension,SUM(Customers) AS Customers,SUM(Defaults) AS Defaults FROM dbo.vw_Segments_V1 GROUP BY Dimension;\n\n-- Coding break: code 1 is almost unused before September.\nSELECT MonthLabel,SUM(Code1Flag) AS Code1Customers,SUM(Code2PlusFlag) AS Code2PlusCustomers FROM dbo.vw_Monthly_V1 GROUP BY MonthLabel ORDER BY MonthLabel;\n\n-- Where do clients go when they first become late? LAG reads the code of the previous month.\nWITH steps AS (SELECT MonthLabel,RepaymentCode,LAG(RepaymentCode) OVER(PARTITION BY CustomerID ORDER BY MonthStart) AS PreviousCode FROM dbo.vw_Monthly_V1)\nSELECT MonthLabel,SUM(CASE WHEN RepaymentCode=1 THEN 1 ELSE 0 END) AS NewAtCode1,SUM(CASE WHEN RepaymentCode>=2 THEN 1 ELSE 0 END) AS NewAtCode2Plus\nFROM steps WHERE PreviousCode<=0 GROUP BY MonthLabel ORDER BY MonthLabel;\n'''
(OUT/'sql'/'15_Quality_Checks.sql').write_text(with_note('15_Quality_Checks.sql',qa),encoding='utf-8-sig')
(OUT/'build'/'requirements.generated.txt').write_text('pandas>=2.2\n# SQL Server sqlcmd (ODBC) must be installed.\n',encoding='utf-8')
print(json.dumps(stats,ensure_ascii=False,indent=2))
print(seg.to_string(index=False))
