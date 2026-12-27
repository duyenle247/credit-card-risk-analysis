from pathlib import Path
import argparse, json
import pandas as pd

parser=argparse.ArgumentParser(description='Generate the editable Power BI project for this checkout.')
parser.add_argument('--project-dir', type=Path, default=Path(__file__).resolve().parents[1])
args=parser.parse_args()
ROOT=args.project_dir.resolve()
PBI=ROOT/'powerbi'
REPORT=PBI/'CreditRisk.Report'
MODEL=PBI/'CreditRisk.SemanticModel'
DEF=REPORT/'definition'
def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

schema='https://developer.microsoft.com/json-schemas/fabric/item/report/'
dump(PBI/'Credit_Card_Risk.pbip',{'version':'1.0','artifacts':[{'report':{'path':'CreditRisk.Report'}}],'settings':{'enableAutoRecovery':True}})
dump(REPORT/'definition.pbir',{'$schema':schema+'definitionProperties/2.0.0/schema.json','version':'4.0','datasetReference':{'byPath':{'path':'../CreditRisk.SemanticModel'}}})
dump(MODEL/'definition.pbism',{'version':'1.0','settings':{}})
measures=[
 ('Customers','COUNTROWS(CustomerRisk)','#,0'),
 ('Defaults','SUM(CustomerRisk[DefaultNextMonth])','#,0'),
 ('Default Rate','DIVIDE([Defaults], [Customers])','0.00%'),
 ('Average Credit Limit','AVERAGE(CustomerRisk[CreditLimitNTD])','#,0'),
 ('Review Customers','CALCULATE([Customers], CustomerRisk[ReviewSegmentFlag] = 1)','#,0'),
 ('Review Defaults','CALCULATE([Defaults], CustomerRisk[ReviewSegmentFlag] = 1)','#,0'),
 ('Review Default Rate','DIVIDE([Review Defaults], [Review Customers])','0.00%'),
 ('Review Share of Defaults','DIVIDE([Review Defaults], [Defaults])','0.00%'),
 ('Broad Review Customers','CALCULATE([Customers], KEEPFILTERS(CustomerRisk[RecentRepaymentCode] >= 2))','#,0'),
 ('Broad Review Default Rate','CALCULATE([Default Rate], KEEPFILTERS(CustomerRisk[RecentRepaymentCode] >= 2))','0.00%'),
 ('Broad Review Share of Defaults','DIVIDE(CALCULATE([Defaults], KEEPFILTERS(CustomerRisk[RecentRepaymentCode] >= 2)), [Defaults])','0.00%'),
 ('Full Sample Default Rate','CALCULATE([Default Rate], REMOVEFILTERS(CustomerRisk))','0.00%')
]
monthly_measures=[
 ('Statement Amount','SUM(CustomerMonthly[StatementNTD])','#,0'),
 ('Payment Amount','SUM(CustomerMonthly[PaymentNTD])','#,0'),
 ('Monthly Customers','DISTINCTCOUNT(CustomerMonthly[CustomerID])','#,0'),
 ('Delayed Customer Months','SUM(CustomerMonthly[DelayedFlag])','#,0'),
 ('Delayed Customer Month Rate','DIVIDE([Delayed Customer Months], COUNTROWS(CustomerMonthly))','0.00%'),
 ('Share at Code 1','DIVIDE(SUM(CustomerMonthly[Code1Flag]), COUNTROWS(CustomerMonthly))','0.00%'),
 ('Share at Code 2+','DIVIDE(SUM(CustomerMonthly[Code2PlusFlag]), COUNTROWS(CustomerMonthly))','0.00%'),
 ('Avg Monthly Statements','DIVIDE(AVERAGEX(VALUES(CustomerMonthly[MonthLabel]), [Statement Amount]), 1000000)','#,0.0'),
 ('Avg Monthly Payments','DIVIDE(AVERAGEX(VALUES(CustomerMonthly[MonthLabel]), [Payment Amount]), 1000000)','#,0.0')
]
# Rules overlap, so these return blank unless exactly one rule is in context.
rule_measures=[
 ('Rule Clients','SELECTEDVALUE(ReviewRuleComparison[Customers])','#,0'),
 ('Rule Default Rate','SELECTEDVALUE(ReviewRuleComparison[DefaultRate])','0.0%'),
 ('Rule Share of Defaults','SELECTEDVALUE(ReviewRuleComparison[ShareOfDefaults])','0.0%'),
 ('Excluded Clients','SELECTEDVALUE(ReviewRuleComparison[ExcludedCustomers])','#,0'),
 ('Excluded Default Rate','SELECTEDVALUE(ReviewRuleComparison[ExcludedDefaultRate])','0.0%')
]
SORT_BY={'RuleLabel':'RuleOrder','RecentDelayGroup':'RecentDelayOrder'}
tables=[]
for name,measure_list in [('CustomerRisk',measures),('CustomerMonthly',monthly_measures),('ReviewRuleComparison',rule_measures)]:
    file=ROOT/'data'/'processed'/(name+'.csv')
    frame=pd.read_csv(file)
    columns=[]; type_pairs=[]
    for col in frame.columns:
        if col=='MonthStart': dt='dateTime'; mt='type date'
        elif pd.api.types.is_integer_dtype(frame[col]): dt='int64'; mt='Int64.Type'
        elif pd.api.types.is_numeric_dtype(frame[col]): dt='double'; mt='type number'
        else: dt='string'; mt='type text'
        entry={'name':col,'dataType':dt,'sourceColumn':col,'summarizeBy':'none'}
        if col=='CustomerID' and name=='CustomerRisk': entry['isKey']=True
        if col in SORT_BY: entry['sortByColumn']=SORT_BY[col]
        if dt=='dateTime': entry['formatString']='yyyy-MM'
        columns.append(entry)
        type_pairs.append('{"'+col+'", '+mt+'}')
    expression=[
      'let',
      '    Source = Csv.Document(File.Contents(DataFolder & "\\'+file.name+'"), [Delimiter=",", Columns='+str(len(columns))+', Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
      '    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
      '    Typed = Table.TransformColumnTypes(Headers, {'+', '.join(type_pairs)+'}, "en-US")',
      'in','    Typed'
    ]
    tables.append({'name':name,'columns':columns,'partitions':[{'name':name,'mode':'import','source':{'type':'m','expression':expression}}],
                   'measures':[{'name':n,'expression':e,'formatString':f} for n,e,f in measure_list]})
model={'name':'CreditRisk','compatibilityLevel':1600,'model':{'culture':'en-US','defaultPowerBIDataSourceVersion':'powerBI_V3',
 'sourceQueryCulture':'en-US','dataAccessOptions':{'legacyRedirects':True,'returnErrorValuesAsNull':True},'tables':tables,
 'relationships':[{'name':'Customer_to_Month','fromTable':'CustomerMonthly','fromColumn':'CustomerID','toTable':'CustomerRisk','toColumn':'CustomerID','crossFilteringBehavior':'oneDirection'}],
 'expressions':[{'name':'DataFolder','kind':'m','expression':'"'+str(ROOT/'data'/'processed')+'" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'}],
 'annotations':[{'name':'PBI_QueryOrder','value':'["CustomerRisk","CustomerMonthly","ReviewRuleComparison"]'},{'name':'__PBI_TimeIntelligenceEnabled','value':'0'}]}}
dump(MODEL/'model.bim',model)

dump(DEF/'version.json',{'$schema':schema+'definition/versionMetadata/1.0.0/schema.json','version':'2.0.0'})
dump(DEF/'report.json',{'$schema':schema+'definition/report/1.0.0/schema.json','layoutOptimization':'None',
 'themeCollection':{'baseTheme':{'name':'CY24SU06','reportVersionAtImport':'5.55','type':'SharedResources'}},
 'settings':{'defaultFilterActionIsDataFilter':True,'useEnhancedTooltips':True},
 'annotations':[{'name':'Data provenance','value':'UCI 350. SQL Server views -> verified CSV extracts -> Power BI import. Amounts NT$, history Apr-Sep 2005.'}]})

NAVY='#16324F'; TEAL='#087F8C'; INK='#203449'; MUTED='#536579'; BG='#F2F5F8'; PALE='#9DB4C0'
def literal(value): return {'expr':{'Literal':{'Value':value}}}
def text_literal(value): return literal("'"+value.replace("'","''")+"'")
def fill(color): return {'solid':{'color':text_literal(color)}}
def column(table,name,active=True):
    x={'field':{'Column':{'Expression':{'SourceRef':{'Entity':table}},'Property':name}},'queryRef':table+'.'+name,'nativeQueryRef':name}
    if active: x['active']=True
    return x
def measure(table,name):
    return {'field':{'Measure':{'Expression':{'SourceRef':{'Entity':table}},'Property':name}},'queryRef':table+'.'+name,'nativeQueryRef':name}
def write_visual(page,name,x,y,w,h,visual):
    obj={'$schema':schema+'definition/visualContainer/2.7.0/schema.json','name':page+'_'+name,
         'position':{'x':x,'y':y,'z':len(list((DEF/'pages'/page/'visuals').glob('*'))) if (DEF/'pages'/page/'visuals').exists() else 0,'width':w,'height':h,'tabOrder':y*10+x},'visual':visual}
    dump(DEF/'pages'/page/'visuals'/obj['name']/'visual.json',obj)
def container(title):
    return {'title':[{'properties':{'show':literal('true'),'text':text_literal(title),'fontColor':fill(INK),'fontSize':literal('12D'),'fontFamily':text_literal('Segoe UI')}}],
            'background':[{'properties':{'show':literal('true'),'color':fill('#FFFFFF'),'transparency':literal('0D')}}],
            'border':[{'properties':{'show':literal('false')}}]}
def textbox(page,name,text,x,y,w,h,size=14,color=INK,bold=False):
    visual={'visualType':'textbox','objects':{'general':[{'properties':{'paragraphs':[{'textRuns':[{'value':text,'textStyle':{'fontFamily':'Segoe UI','fontSize':str(size)+'pt','fontWeight':'bold' if bold else 'normal','color':color}}]}]}}]},
      'visualContainerObjects':{'background':[{'properties':{'show':literal('false')}}],'border':[{'properties':{'show':literal('false')}}],
        'padding':[{'properties':{side:literal('0D') for side in ['top','bottom','left','right']}}]},'drillFilterOtherVisuals':True}
    write_visual(page,name,x,y,w,h,visual)
def card(page,name,table,metric,title,x,y,w=284):
    visual={'visualType':'card','query':{'queryState':{'Values':{'projections':[measure(table,metric)]}}},
       'objects':{'labels':[{'properties':{'color':fill(NAVY),'fontSize':literal('32D'),'labelDisplayUnits':literal('1D')}}],
                  'categoryLabels':[{'properties':{'show':literal('false')}}]},
       'visualContainerObjects':container(title),'drillFilterOtherVisuals':True}
    write_visual(page,name,x,y,w,110,visual)
def value_color(table,name,value,color):
    field=column(table,name)['field']
    return {'properties':{'fill':fill(color)},'selector':{'data':[{'scopeId':{'Comparison':{'ComparisonKind':0,'Left':field,'Right':{'Literal':{'Value':"'"+value+"'"}}}}}]}}
def chart(page,name,table,category,metrics,title,x,y,w,h=340,kind='clusteredBarChart',ascending=True,label_space=None,series=None,names=None,highlight=None):
    qs={'Category':{'projections':[column(table,category)]},'Y':{'projections':[measure(table,m) for m in metrics]}}
    for projection,shown in zip(qs['Y']['projections'],names or []): projection['displayName']=shown
    if series: qs['Series']={'projections':[column(table,series[0])]}
    visual={'visualType':kind,'query':{'queryState':qs,'sortDefinition':{'sort':[{'field':column(table,category)['field'],'direction':'Ascending' if ascending else 'Descending'}],'isDefaultSort':True}},
      'objects':{'categoryAxis':[{'properties':{'fontSize':literal('9D' if kind=='clusteredBarChart' else '11D'),'fontColor':fill(MUTED),'showAxisTitle':literal('false')}}],
                 'valueAxis':[{'properties':{'fontSize':literal('10D'),'fontColor':fill(MUTED),'showAxisTitle':literal('false')}}],
                 'dataPoint':([{'properties':{'fill':fill([TEAL,'#B7791F','#536579'][i%3])},'selector':{'metadata':table+'.'+metric}} for i,metric in enumerate(metrics)] if len(metrics)>1 else [{'properties':{'defaultColor':fill(TEAL)}}]),
                 'labels':[{'properties':{'show':literal('true' if kind!='lineChart' else 'false'),'fontSize':literal('11D'),'labelPrecision':literal('1D')}}],
                 'legend':[{'properties':{'show':literal('true' if len(metrics)>1 else 'false'),'position':text_literal('Top')}}]},
      'visualContainerObjects':container(title),'drillFilterOtherVisuals':True}
    if series:
        visual['objects']['dataPoint']=[value_color(table,series[0],value,color) for value,color in series[1]]
        visual['objects']['legend']=[{'properties':{'show':literal('true'),'position':text_literal('Top'),'showTitle':literal('false')}}]
    if highlight:
        visual['objects']['dataPoint']=[{'properties':{'defaultColor':fill(PALE)}},value_color(table,category,highlight,TEAL)]
    if label_space: visual['objects']['categoryAxis'][0]['properties']['maxMarginFactor']=literal(str(label_space)+'L')
    write_visual(page,name,x,y,w,h,visual)
def slicer(page,name,field,title,x=966,y=28):
    visual={'visualType':'slicer','query':{'queryState':{'Values':{'projections':[column('CustomerRisk',field)]}}},
      'objects':{'data':[{'properties':{'mode':text_literal('Dropdown')}}],'header':[{'properties':{'show':literal('false')}}]},'visualContainerObjects':container(title),'drillFilterOtherVisuals':True}
    write_visual(page,name,x,y,286,84,visual)
def table_visual(page,name,fields,title,x,y,w,h,totals=True,text_size=12,row_padding=8,headers=None):
    projections=[]
    for table,field,is_measure in fields:
        projections.append(measure(table,field) if is_measure else column(table,field,False))
    for projection,header in zip(projections,headers or []): projection['displayName']=header
    visual={'visualType':'tableEx','query':{'queryState':{'Values':{'projections':projections}}},
      'objects':{'grid':[{'properties':{'textSize':literal(str(text_size)+'D'),'rowPadding':literal(str(row_padding)+'D')}}]},
      'visualContainerObjects':container(title),'drillFilterOtherVisuals':True}
    if not totals: visual['objects']['total']=[{'properties':{'totals':literal('false')}}]
    write_visual(page,name,x,y,w,h,visual)

pages=[('overview','01 | Portfolio overview'),('segments','02 | Risk segments'),('history','03 | Payment history'),('rules','04 | Review rule comparison')]
dump(DEF/'pages'/'pages.json',{'$schema':schema+'definition/pagesMetadata/1.0.0/schema.json','pageOrder':[p[0] for p in pages],'activePageName':'overview'})
for key,label in pages:
    dump(DEF/'pages'/key/'page.json',{'$schema':schema+'definition/page/1.0.0/schema.json','name':key,'displayName':label,'displayOption':'FitToPage','width':1280,'height':800,
      'objects':{'background':[{'properties':{'color':fill(BG),'transparency':literal('0D')}}]}})

def frame(p,title,subtitle,action,note):
    """Same frame on every page: conclusion as title, one action line, one note."""
    textbox(p,'title',title,28,20,920,48,22,NAVY,True)
    textbox(p,'subtitle',subtitle,28,72,920,42,12,MUTED)
    textbox(p,'finding',action,28,664,1224,48,15,NAVY,True)
    textbox(p,'footer',note,28,726,1224,48,11,MUTED)
def cards(p,table,items):
    for i,(m,t) in enumerate(items): card(p,'kpi_'+str(i),table,m,t,28+i*306,130)

p='overview'
frame(p,'Clients 2+ months late default at 3x the average rate',
      'All 30,000 clients: 69.6% default when 2+ months late, against 22.1% overall. Taiwan, 2005, amounts in NT$.',
      'WHAT TO DO  |  Review the 3,130 clients who are 2+ months late first: 10.4% of clients, 32.8% of all defaults.',
      'Past association in one sample, not a lending policy. Source: UCI Default of Credit Card Clients (CC BY 4.0).')
slicer(p,'limit_filter','LimitBand','Credit limit (NT$)')
cards(p,'CustomerRisk',[('Customers','CLIENTS'),('Defaults','DEFAULTS NEXT MONTH'),('Default Rate','DEFAULT RATE'),('Average Credit Limit','AVERAGE CREDIT LIMIT (NT$)')])
chart(p,'recent','CustomerRisk','RecentStatusGroup',['Default Rate'],'Default rate by latest repayment status',28,264,596,380,label_space=40,highlight='5. Delay 2+ months')
chart(p,'limit','CustomerRisk','LimitBand',['Default Rate'],'Default rate by credit limit (NT$)',648,264,604,380,label_space=40)

p='segments'
frame(p,'At 2+ months late, default is about 70% at every credit limit',
      'All 30,000 clients: credit limit separates risk only below 2 months late (not late: 18.3% at low limits, 9.8% at high limits).',
      'WHAT TO DO  |  Rank clients by repayment status first; use credit limit only to rank those below 2 months late.',
      'Late = latest repayment code above 0. Association only: it does not show that raising a limit would lower default.')
slicer(p,'age_filter','AgeBand','Age')
cards(p,'CustomerRisk',[('Broad Review Customers','CLIENTS 2+ MONTHS LATE'),('Broad Review Default Rate','THEIR DEFAULT RATE'),('Broad Review Share of Defaults','SHARE OF ALL DEFAULTS'),('Full Sample Default Rate','AVERAGE, ALL CLIENTS')])
chart(p,'status_limit','CustomerRisk','RecentDelayGroup',['Default Rate'],'Default rate by latest repayment status and credit limit (NT$)',28,264,700,380,kind='clusteredColumnChart',
      series=('LimitBand',[('1. Below 100k',NAVY),('2. 100k to below 300k',TEAL),('3. 300k and above',PALE)]))
table_visual(p,'table',[('CustomerRisk','DelinquencyBand',False),('CustomerRisk','Customers',True),('CustomerRisk','Defaults',True),('CustomerRisk','Default Rate',True)],'More delayed months, higher default rate',752,264,500,380,
    headers=['Months delayed (of 6)','Clients','Defaults','Default rate'])

p='history'
frame(p,"September's jump in delays coincides with a coding change",
      'Code 1 (1 month late) covers 3,688 clients in September, but at most 28 in any earlier month.',
      'HOW TO READ  |  Compare April to August only: clients with a reported delay rose from 10.3% to 14.8%.',
      'Monthly amounts are snapshots: do not add them up as current debt, and do not read payments / statements as a recovery rate.')
slicer(p,'history_filter','DelinquencyBand','Months delayed (of 6)')
cards(p,'CustomerMonthly',[('Monthly Customers','CLIENTS'),('Avg Monthly Statements','AVG MONTHLY STATEMENTS (NT$ m)'),('Avg Monthly Payments','AVG MONTHLY PAYMENTS (NT$ m)'),('Delayed Customer Month Rate','CLIENT-MONTHS WITH A DELAY')])
chart(p,'amounts','CustomerMonthly','MonthLabel',['Statement Amount','Payment Amount'],'Total statements and payments by month (NT$)',28,264,596,380,kind='lineChart',names=['Statements','Payments'])
chart(p,'delayed','CustomerMonthly','MonthLabel',['Share at Code 2+','Share at Code 1'],'Share of clients with a reported delay, by month',648,264,604,380,kind='columnChart',names=['Code 2+ (2+ months late)','Code 1 (1 month late)'])

p='rules'
frame(p,'The 3-month rule leaves out clients who still default at 63%',
      'Code 2+ = 2 or more months late now. "3+ months" = also late in at least 3 of the last 6 months.',
      'WHAT TO DO  |  Review all 3,130 clients at code 2+; add the 3-month rule only if the team can review about 2,000.',
      'Excluded = clients who meet the code condition but not the month condition. Rules overlap and were tested on this sample only.')
cards(p,'CustomerRisk',[('Broad Review Default Rate','CODE 2+ | DEFAULT RATE'),('Broad Review Share of Defaults','CODE 2+ | SHARE OF DEFAULTS'),('Review Default Rate','CODE 2+ & 3 MONTHS | RATE'),('Review Share of Defaults','CODE 2+ & 3 MONTHS | SHARE')])
table_visual(p,'table',[('ReviewRuleComparison','RuleLabel',False)]+[('ReviewRuleComparison',m,True) for m,_,_ in rule_measures],'Size and default rate of each rule, and who it leaves out',28,264,740,380,totals=False,
    text_size=10,row_padding=3,headers=['Rule','Clients','Default rate','Share of defaults','Excluded clients','Excluded default rate'])
chart(p,'capture','ReviewRuleComparison','RuleLabel',['Rule Share of Defaults'],'Share of all defaults inside each rule',788,264,464,380,label_space=45,highlight='Code 2+ | any months')

print(json.dumps({'entry_point':str(PBI/'Credit_Card_Risk.pbip'),'pages':len(pages),'visuals':len(list(DEF.rglob('visual.json'))),'tables':len(tables),'measures':len(measures)+len(monthly_measures)+len(rule_measures)},indent=2))
