import json
import pandas as pd
from .config import DATA, ARTIFACTS, DOCS, directories
from .download import download
from .preprocess import prepare, prepare_from_source
from .panel import forward_samples, retrospective_samples, assess, features
from .eda import analyze
from .models import train
from .reporting import reports
from .storage import read_json, write_json, write_csv, read_csv, progress, data_size

def prepare_stage(from_source=False):
    manifest=read_json(DATA/'manifest.json',{})
    panel,first=prepare_from_source() if from_source else prepare(manifest)
    forward=forward_samples(first)
    asof=first[['cik','accession','period_end','filing_date','company_age','same_day_version_ambiguity']].copy()
    for col,values in features(first).items():asof[col]=values
    asof=asof[~asof.same_day_version_ambiguity]
    write_csv(ARTIFACTS/'asof_features.csv',asof)
    main=forward[forward.company_age.between(0,10)].copy()
    samples,feasibility=assess(main)
    feasibility['forward']=dict(feasibility)
    if not feasibility['passed']:
        fallback=retrospective_samples(first)
        fallback=fallback[fallback.company_age.between(0,10)]
        samples,retro=assess(fallback)
        feasibility={**retro,'forward':feasibility,'fallback_reason':'前瞻闸门不足，显式采用报告内prior解释recent；两期同时公开，不是实时预测'}
    if feasibility['mode']=='forward':
        # Freeze the same time boundaries for age/version sensitivities. No outcome-driven resplitting.
        c1=pd.Timestamp(feasibility['split']['validation_start']);c2=pd.Timestamp(feasibility['split']['test_start'])
        expanded=forward.copy()
        expanded['split']='test'
        expanded.loc[pd.to_datetime(expanded.filing_date)<c2,'split']='validation'
        expanded.loc[pd.to_datetime(expanded.filing_date)<c1,'split']='train'
        expanded.loc[((expanded.split=='train')&(pd.to_datetime(expanded.label_date)>=c1))|((expanded.split=='validation')&(pd.to_datetime(expanded.label_date)>=c2)),'split']='purged'
        expanded['variant']='age_unrestricted'
        revised=samples.copy(); lookup=panel.set_index(['cik','period_end'])
        for idx,r in revised.iterrows():
            key=(r.cik,pd.Timestamp(r.label_period))
            if key in lookup.index:
                label=lookup.loc[key]
                revised.loc[idx,['revenue_target','profitable_target','label_accession','label_date']]=[label.revenue_recent,label.profitable,label.accession,label.filing_date]
        # Keep fixed split assignment; re-purge if a latest-version label was unavailable at the origin.
        revised.loc[((revised.split=='train')&(pd.to_datetime(revised.label_date)>=c1))|((revised.split=='validation')&(pd.to_datetime(revised.label_date)>=c2)),'split']='purged'
        revised['variant']='latest_label_version'
        write_csv(DATA/'processed'/'model_sensitivity_samples.csv',pd.concat([expanded,revised],ignore_index=True))
    write_json(ARTIFACTS/'model_feasibility.json',feasibility)
    write_csv(DATA/'processed'/'model_samples.csv',samples)
    split_cols=['sample_id','cik','accession','label_accession','filing_date','label_date','mode','split']
    write_csv(ARTIFACTS/'split_manifest.csv',samples[split_cols])
    analyze(panel,forward)
    write_json(ARTIFACTS/'model_card.json',{'status':'not_trained','mode':feasibility['mode']})
    reports(panel)
    progress('B 清洗与指标',f'公司财年 {len(panel)}，独立CIK {panel.cik.nunique()}，初创财年 {int(panel.startup.sum())}；前瞻配对 {len(main)}；最终模式 {feasibility["mode"]}，闸门 {feasibility["passed"]}。\n\n命令：prepare；数据字节 {data_size()["bytes"]}。')
    if not data_size()['passed']: raise RuntimeError('data/超过10,000,000 bytes；请缩小事先定义季度范围后重新prepare，不允许带超限数据交付。')
    return panel,samples,feasibility

def analyze_stage():
    panel=read_csv(DATA/'processed'/'company_year.csv')
    # A prepared pair audit is used only to describe follow-up, never to reconstruct features.
    pairs=read_csv(ARTIFACTS/'pair_audit.csv')
    pairs=pairs[pairs.exclusion_reason.isna()|pairs.exclusion_reason.eq('')]
    analyze(panel,pairs); reports(panel)
    progress('C 探索分析',f'真实公司财年 {len(panel)}；生成年度分位数、相关性与成对N、可比组及披露选择差异。命令：analyze。')

def train_stage():
    samples=read_csv(DATA/'processed'/'model_samples.csv')
    feasibility=read_json(ARTIFACTS/'model_feasibility.json')
    sensitivity_path=DATA/'processed'/'model_sensitivity_samples.csv'
    sensitivity=read_csv(sensitivity_path) if sensitivity_path.exists() else pd.DataFrame()
    card=train(samples,feasibility,sensitivity)
    reports(read_csv(DATA/'processed'/'company_year.csv'))
    progress('C 统计模型',f'命令：train；状态 {card["status"]}。模式 {card.get("mode")}；真实样本 {len(samples)}。失败/限制：{json.dumps(card.get("tasks",{}),ensure_ascii=False)}。')
    return card

def verify():
    result={'data_size':data_size(),'checks':{}}
    if (DATA/'processed'/'company_year.csv').exists():
        p=read_csv(DATA/'processed'/'company_year.csv')
        result['checks']['company_period_unique']=not p.duplicated(['cik','period_end']).any()
        result['checks']['period_not_after_filing']=bool((pd.to_datetime(p.period_end)<=pd.to_datetime(p.filing_date)).all())
        result['checks']['no_infinite']=not p.select_dtypes('number').isin([float('inf'),float('-inf')]).any().any()
    if (DATA/'processed'/'model_samples.csv').exists():
        s=read_csv(DATA/'processed'/'model_samples.csv')
        result['checks']['sample_id_unique']=not s.sample_id.duplicated().any()
        if len(s) and s['mode'].iloc[0]=='forward':
            result['checks']['true_forward']=bool((pd.to_datetime(s.label_period)>pd.to_datetime(s.filing_date)).all())
            meta=read_json(ARTIFACTS/'model_feasibility.json')['split']
            for split,cut in [('train','validation_start'),('validation','test_start')]:
                result['checks'][split+'_label_available']=bool((pd.to_datetime(s.loc[s.split==split,'label_date'])<pd.Timestamp(meta[cut])).all())
    source_columns=[]
    for f in (DATA/'source').glob('*.csv'):source_columns.extend(pd.read_csv(f,nrows=0).columns)
    result['checks']['no_signature_or_address_fields']=not any(any(token in c.upper() for token in ['SIGNATURE','STREET','ZIPCODE','EMAIL']) for c in source_columns)
    import subprocess
    from .config import ROOT
    ignored=subprocess.run(['git','check-ignore','.env','.cache/sec/index.html','.venv/pyvenv.cfg'],cwd=ROOT,capture_output=True,text=True)
    result['checks']['local_contact_ignored']=ignored.returncode==0 and '.env' in ignored.stdout.splitlines()
    result['passed']=result['data_size']['passed'] and bool(result['checks']) and all(result['checks'].values())
    write_json(ARTIFACTS/'verification.json',result)
    return result

def run(command,offline=False,start='2019Q1',end='2026Q3',from_source=False):
    directories()
    if command=='download':return download(start,end,offline)
    if command=='prepare':return prepare_stage(from_source)[2]
    if command=='analyze':analyze_stage();return {'status':'analyzed'}
    if command=='train':return train_stage()
    if command=='verify':return verify()
    if command=='all':
        if not from_source:download(start,end,offline)
        panel,samples,f=prepare_stage(from_source)
        analyze_stage();card=train_stage();checks=verify()
        return {'model_status':card['status'],'verification':checks['passed'],'data_bytes':checks['data_size']['bytes']}
