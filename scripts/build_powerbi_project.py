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
 ('Full Sample Default Rate','CALCULATE([Default Rate], REMOVEFILTERS(CustomerRisk))','0.00%')
]
monthly_measures=[
 ('Statement Amount','SUM(CustomerMonthly[StatementNTD])','#,0'),
 ('Payment Amount','SUM(CustomerMonthly[PaymentNTD])','#,0'),
 ('Monthly Customers','DISTINCTCOUNT(CustomerMonthly[CustomerID])','#,0'),
 ('Delayed Customer Months','SUM(CustomerMonthly[DelayedFlag])','#,0'),
 ('Delayed Customer Month Rate','DIVIDE([Delayed Customer Months], COUNTROWS(CustomerMonthly))','0.00%'),
 ('Avg Monthly Statements','DIVIDE(AVERAGEX(VALUES(CustomerMonthly[MonthLabel]), [Statement Amount]), 1000000)','#,0.0'),
 ('Avg Monthly Payments','DIVIDE(AVERAGEX(VALUES(CustomerMonthly[MonthLabel]), [Payment Amount]), 1000000)','#,0.0')
]
tables=[]
for name,measure_list in [('CustomerRisk',measures),('CustomerMonthly',monthly_measures)]:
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
 'annotations':[{'name':'PBI_QueryOrder','value':'["CustomerRisk","CustomerMonthly"]'},{'name':'__PBI_TimeIntelligenceEnabled','value':'0'}]}}
dump(MODEL/'model.bim',model)

dump(DEF/'version.json',{'$schema':schema+'definition/versionMetadata/1.0.0/schema.json','version':'2.0.0'})
dump(DEF/'report.json',{'$schema':schema+'definition/report/1.0.0/schema.json','layoutOptimization':'None',
 'themeCollection':{'baseTheme':{'name':'CY24SU06','reportVersionAtImport':'5.55','type':'SharedResources'}},
 'settings':{'defaultFilterActionIsDataFilter':True,'useEnhancedTooltips':True},
 'annotations':[{'name':'Data provenance','value':'UCI 350. SQL Server views -> verified CSV extracts -> Power BI import. Amounts NT$, history Apr-Sep 2005.'}]})

NAVY='#16324F'; TEAL='#087F8C'; INK='#203449'; MUTED='#536579'; BG='#F2F5F8'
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
def chart(page,name,table,category,metrics,title,x,y,w,h=340,kind='clusteredBarChart',ascending=True):
    qs={'Category':{'projections':[column(table,category)]},'Y':{'projections':[measure(table,m) for m in metrics]}}
    visual={'visualType':kind,'query':{'queryState':qs,'sortDefinition':{'sort':[{'field':column(table,category)['field'],'direction':'Ascending' if ascending else 'Descending'}],'isDefaultSort':True}},
      'objects':{'categoryAxis':[{'properties':{'fontSize':literal('9D' if kind=='clusteredBarChart' else '11D'),'fontColor':fill(MUTED),'showAxisTitle':literal('false')}}],
                 'valueAxis':[{'properties':{'fontSize':literal('10D'),'fontColor':fill(MUTED),'showAxisTitle':literal('false')}}],
                 'dataPoint':([{'properties':{'fill':fill([TEAL,'#B7791F','#536579'][i%3])},'selector':{'metadata':table+'.'+metric}} for i,metric in enumerate(metrics)] if len(metrics)>1 else [{'properties':{'defaultColor':fill(TEAL)}}]),
                 'labels':[{'properties':{'show':literal('true' if kind!='lineChart' else 'false'),'fontSize':literal('11D'),'labelPrecision':literal('1D')}}],
                 'legend':[{'properties':{'show':literal('true' if len(metrics)>1 else 'false'),'position':text_literal('Top')}}]},
      'visualContainerObjects':container(title),'drillFilterOtherVisuals':True}
    write_visual(page,name,x,y,w,h,visual)
def slicer(page,name,field,title,x=966,y=28):
    visual={'visualType':'slicer','query':{'queryState':{'Values':{'projections':[column('CustomerRisk',field)]}}},
      'objects':{'data':[{'properties':{'mode':text_literal('Dropdown')}}]},'visualContainerObjects':container(title),'drillFilterOtherVisuals':True}
    write_visual(page,name,x,y,286,84,visual)
def table_visual(page,name,fields,title,x,y,w,h):
    projections=[]
    for table,field,is_measure in fields:
        projections.append(measure(table,field) if is_measure else column(table,field,False))
    visual={'visualType':'tableEx','query':{'queryState':{'Values':{'projections':projections}}},
      'objects':{'grid':[{'properties':{'textSize':literal('12D'),'rowPadding':literal('8D')}}]},
      'visualContainerObjects':container(title),'drillFilterOtherVisuals':True}
    write_visual(page,name,x,y,w,h,visual)

pages=[('overview','01 | Portfolio overview'),('segments','02 | Risk segments'),('history','03 | Payment history')]
dump(DEF/'pages'/'pages.json',{'$schema':schema+'definition/pagesMetadata/1.0.0/schema.json','pageOrder':[p[0] for p in pages],'activePageName':'overview'})
for key,label in pages:
    dump(DEF/'pages'/key/'page.json',{'$schema':schema+'definition/page/1.0.0/schema.json','name':key,'displayName':label,'displayOption':'FitToPage','width':1280,'height':800,
      'objects':{'background':[{'properties':{'color':fill(BG),'transparency':literal('0D')}}]}})

p='overview'
textbox(p,'title','CREDIT CARD RISK | PORTFOLIO',28,20,900,48,25,NAVY,True)
textbox(p,'subtitle','UCI 350 • 30,000 clients • Taiwan • Apr–Sep 2005 history • Amounts in NT$',28,72,900,30,12,MUTED)
slicer(p,'limit_filter','LimitBand','Filter: credit limit band')
for i,(m,t) in enumerate([('Customers','CUSTOMERS'),('Defaults','NEXT-MONTH DEFAULTS'),('Default Rate','DEFAULT RATE'),('Average Credit Limit','AVG CREDIT LIMIT (NT$)')]):
    card(p,'kpi_'+str(i),'CustomerRisk',m,t,28+i*306,130)
chart(p,'recent','CustomerRisk','RecentStatusGroup',['Default Rate'],'Default rate by latest repayment status',28,264,596)
chart(p,'limit','CustomerRisk','LimitBand',['Default Rate'],'Default rate by credit limit band (NT$)',648,264,604)
textbox(p,'finding','FULL-SAMPLE FINDING  |  Latest delay of 2+ months: 3,130 clients; 69.55% default vs 22.12% overall.',28,626,1224,54,15,NAVY,True)
textbox(p,'scope','Historical association, not a validated lending rule. Source codes -2 and 0 are retained as separate categories.',28,690,1224,44,12,MUTED)
textbox(p,'footer','SOURCE  UCI Default of Credit Card Clients (CC BY 4.0)  |  Personal portfolio project  |  Filters update charts and KPI cards.',28,753,1224,30,10,MUTED)

p='segments'
textbox(p,'title','RISK SEGMENTS | FREQUENCY & SCALE',28,20,900,48,25,NAVY,True)
textbox(p,'subtitle','Exploratory review rule: latest repayment code ≥2 AND 3+ historical months with positive delay codes.',28,72,900,42,12,MUTED)
slicer(p,'age_filter','AgeBand','Filter: age band')
for i,(m,t) in enumerate([('Review Customers','REVIEW SEGMENT CLIENTS'),('Review Default Rate','REVIEW SEGMENT DEFAULT RATE'),('Review Share of Defaults','SHARE OF DEFAULT CASES'),('Full Sample Default Rate','FULL-SAMPLE BENCHMARK')]):
    card(p,'kpi_'+str(i),'CustomerRisk',m,t,28+i*306,130)
chart(p,'frequency','CustomerRisk','DelinquencyBand',['Default Rate'],'Default rate by number of delayed months',28,264,596)
table_visual(p,'table',[('CustomerRisk','DelinquencyBand',False),('CustomerRisk','Customers',True),('CustomerRisk','Defaults',True),('CustomerRisk','Default Rate',True)],'Segment size alongside default rate',648,264,604,340)
textbox(p,'finding','FULL-SAMPLE FINDING  |  The review segment contains 1,952 clients (6.51% of the sample) and 1,433 defaults.',28,626,1224,54,15,NAVY,True)
textbox(p,'scope','Rule selected and assessed on the same historical sample. Its 73.41% default rate is descriptive; it is not out-of-sample model performance.',28,690,1224,46,12,MUTED)
textbox(p,'footer','No observed revenue, realized loss or intervention outcome is available. No claim of reduced defaults or financial savings.',28,753,1224,30,10,MUTED)

p='history'
textbox(p,'title','PAYMENT HISTORY | SIX MONTHS',28,20,900,48,25,NAVY,True)
textbox(p,'subtitle','180,000 client-month rows • Monthly amounts are snapshots; the outcome label is observed once per client.',28,72,900,42,12,MUTED)
slicer(p,'history_filter','DelinquencyBand','Filter: delay frequency group')
for i,(m,t) in enumerate([('Monthly Customers','CLIENTS IN HISTORY'),('Avg Monthly Statements','AVG MONTHLY STATEMENTS (NT$ m)'),('Avg Monthly Payments','AVG MONTHLY PAYMENTS (NT$ m)'),('Delayed Customer Month Rate','DELAYED CLIENT-MONTH SHARE')]):
    card(p,'kpi_'+str(i),'CustomerMonthly',m,t,28+i*306,130)
chart(p,'amounts','CustomerMonthly','MonthLabel',['Statement Amount','Payment Amount'],'Monthly statement and payment amounts (NT$)',28,264,596,kind='lineChart')
chart(p,'delayed','CustomerMonthly','MonthLabel',['Delayed Customer Month Rate'],'Share of clients with positive delay codes by month',648,264,604,kind='clusteredColumnChart')
textbox(p,'finding','READING THE CHARTS  |  Each monthly period contains 30,000 clients before filtering. Positive codes identify reported delays.',28,626,1224,54,15,NAVY,True)
textbox(p,'scope','Statement amounts and payment amounts describe different quantities. Their same-month ratio is not a validated debt recovery rate.',28,690,1224,46,12,MUTED)
textbox(p,'footer','Do not sum six monthly balances and call the result current exposure. Historical monthly default rates are unavailable in this dataset.',28,753,1224,30,10,MUTED)

print(json.dumps({'entry_point':str(PBI/'Credit_Card_Risk.pbip'),'pages':len(pages),'visuals':len(list(DEF.rglob('visual.json'))),'tables':len(tables),'measures':len(measures)+len(monthly_measures)},indent=2))
