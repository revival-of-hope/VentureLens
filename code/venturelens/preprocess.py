import io
import re
import zipfile
import numpy as np
import pandas as pd
from .config import TABLES, FIELDS, CACHE, DATA, ARTIFACTS, FREEZE_DATE
from .storage import write_csv, write_json, read_json
from .metrics import compute_metrics, metric_dictionary

def unique_records(frame, key='ACCESSION_NUMBER'):
    """完全相同行去重；同键冲突整组隔离，绝不跨版本拼字段。"""
    raw = len(frame)
    frame = frame.drop_duplicates()
    conflicts = frame[frame.duplicated(key,keep=False)].copy()
    clean = frame[~frame[key].isin(conflicts[key])].copy()
    return clean, conflicts, {'input': raw, 'exact_duplicates': raw-len(frame), 'conflict_rows':len(conflicts)}

def read_archives(manifest):
    tables = {k: [] for k in TABLES}
    schema = []
    for item in manifest.get('files',[]):
        if item['status'] == 'missing': continue
        with zipfile.ZipFile(CACHE.parent.parent / item['path']) as z:
            members = {re.sub(r'\.(txt|tsv)$','',p.split('/')[-1],flags=re.I).upper():p for p in z.namelist()}
            local = {}
            quarter_ok = True
            for name, columns in TABLES.items():
                member = members.get(name)
                if member is None:
                    schema.append({'quarter':item['quarter'],'table':name,'error':'缺少核心表，整个季度隔离'})
                    quarter_ok=False; continue
                d = pd.read_csv(io.BytesIO(z.read(member)),sep='\t',encoding='utf-8-sig',dtype=str,keep_default_na=False)
                d.columns = d.columns.str.strip().str.upper()
                missing = sorted(set(columns)-set(d.columns))
                entry = {'quarter':item['quarter'],'table':name,'member':member,'encoding':'utf-8','separator':'TAB',
                         'rows':len(d),'columns':list(d.columns),'dtype':'string','missing':missing,
                         'extra':sorted(set(d.columns)-set(columns)), 'blank_counts': {k:int(d[k].str.strip().eq('').sum()) for k in columns if k in d}}
                schema.append(entry)
                core = {'ACCESSION_NUMBER'} | ({'CIK','PERIOD','FILING_DATE','SUBMISSION_TYPE'} if name=='FORM_C_SUBMISSION' else set())
                if core-set(d.columns): quarter_ok=False
                for c in missing: d[c]=''
                local[name]=d[columns].copy()
            if quarter_ok:
                for name,d in local.items():
                    d['source_quarter']=item['quarter']; tables[name].append(d)
            # Preserve SEC metadata locally without reading signature/address tables.
            for member in z.namelist():
                if member.lower().endswith('.json'):
                    (CACHE / f'{item["quarter"]}_{member.split("/")[-1]}').write_bytes(z.read(member))
    write_json(ARTIFACTS/'schema_audit.json',schema)
    if not any(tables.values()): raise RuntimeError('没有可读真实季度数据；请运行 download 或手工放置 ZIP。')
    result={}
    join_audit={}
    for name,parts in tables.items():
        d=pd.concat(parts,ignore_index=True) if parts else pd.DataFrame(columns=TABLES[name]+['source_quarter'])
        # Provenance is excluded from content equality across quarter re-postings.
        prov=d.groupby('ACCESSION_NUMBER')['source_quarter'].agg(lambda x:'|'.join(sorted(set(x))))
        d=d.drop(columns='source_quarter')
        clean,conflict,stats=unique_records(d)
        clean['source_quarter']=clean.ACCESSION_NUMBER.map(prov)
        write_csv(ARTIFACTS/f'conflicts_{name.lower()}.csv',conflict)
        result[name]=clean; join_audit[name]=stats
    return result,join_audit

def merge_tables(tables):
    sub=tables['FORM_C_SUBMISSION']
    stats={}
    d=sub.copy()
    for name in ['FORM_C_ISSUER_INFORMATION','FORM_C_DISCLOSURE']:
        right=tables[name].drop(columns='source_quarter',errors='ignore')
        joined=d.merge(right,on='ACCESSION_NUMBER',how='outer',validate='one_to_one',indicator=True)
        stats[name]=joined['_merge'].value_counts().to_dict()
        d=joined[joined['_merge']!='right_only'].drop(columns='_merge')
    assert len(d)==len(sub)
    return d,stats

def parse_date(series, formats):
    raw=series.fillna('').str.strip()
    out=pd.Series(pd.NaT,index=raw.index,dtype='datetime64[ns]')
    for fmt,pattern in formats:
        select=raw.str.fullmatch(pattern)
        out.loc[select]=pd.to_datetime(raw.loc[select],format=fmt,errors='coerce')
    return out

def normalize(merged):
    d=merged.rename(columns={'ACCESSION_NUMBER':'accession','CIK':'cik','FILE_NUMBER':'file_number',
                             'SUBMISSION_TYPE':'form','NAMEOFISSUER':'name','ISCOISSUER':'coissuer'}).copy()
    d['cik']=d.cik.fillna('').str.strip()
    valid=d.cik.str.fullmatch(r'\d{1,10}')&pd.to_numeric(d.cik,errors='coerce').gt(0)
    d['cik']=d.cik.where(valid).str.zfill(10)
    d['period_end']=parse_date(d.PERIOD,[('%Y%m%d',r'\d{8}'),('%Y-%m-%d',r'\d{4}-\d{2}-\d{2}')])
    d['filing_date']=parse_date(d.FILING_DATE,[('%Y%m%d',r'\d{8}'),('%Y-%m-%d',r'\d{4}-\d{2}-\d{2}')])
    d['incorporation_date']=parse_date(d.DATEINCORPORATION,[('%Y-%m-%d',r'\d{4}-\d{2}-\d{2}')])
    d['form']=d.form.fillna('').str.strip().str.upper()
    issues=[]; parsing=[]
    tokens={'NA','N/A','NULL','NONE','-','--'}
    for metric,pair in FIELDS.items():
        for suffix,raw in zip(['recent','prior'],pair):
            col=f'{metric}_{suffix}'
            s=d[raw].fillna('').str.strip()
            empty=s.eq(''); explicit=s.str.upper().isin(tokens)
            # SEC structured NUMERIC columns: no implicit currency conversion or punctuation repairs.
            num=pd.to_numeric(s.mask(empty|explicit),errors='coerce').astype(float)
            failed=~empty&~explicit&num.isna()
            bad=(num.notna()&~np.isfinite(num)) | ((num<0) if metric!='net_income' else False)
            for idx in d.index[bad|failed]:
                issues.append({'accession':d.at[idx,'accession'],'cik':d.at[idx,'cik'],'field':col,'raw_value':s[idx],
                               'reason':'解析失败' if failed[idx] else '负值或非有限；未核验，分析值设NA'})
            d[col]=num.mask(bad)
            parsing.append({'field':col,'blank':int(empty.sum()),'explicit_missing':int(explicit.sum()),
                            'parse_failed':int(failed.sum()),'anomalies':int(bad.sum()),'zeros':int(num.eq(0).sum()),'n':len(d)})
    write_csv(ARTIFACTS/'value_anomalies.csv',pd.DataFrame(issues,columns=['accession','cik','field','raw_value','reason']))
    write_csv(ARTIFACTS/'numeric_parsing.csv',pd.DataFrame(parsing))
    d['currency_status']='结构化数值按名义USD；原件币种待抽查'
    d['filing_url']=['https://www.sec.gov/Archives/edgar/data/'+str(int(c))+'/'+str(a).replace('-','')+'/' if pd.notna(c) else '' for c,a in zip(d.cik,d.accession)]
    return d

def resolve_versions(d):
    annual=d[d.form.isin(['C-AR','C-AR/A'])].copy()
    annual['exclusion_reason']=''
    tests=[(annual.cik.isna(),'CIK缺失或非法'),(annual.period_end.isna(),'财年日期缺失或非法'),
           (annual.filing_date.isna(),'披露日期缺失或非法'),(annual.period_end>annual.filing_date,'期末晚于申报'),
           (annual.filing_date>pd.Timestamp(FREEZE_DATE),'晚于冻结日'),
           (annual.coissuer.fillna('').str.upper().isin(['Y','1','TRUE']),'共同发行人'),
           (~annual.accession.fillna('').str.fullmatch(r'\d{10}-\d{2}-\d{6}'),'accession非法')]
    for mask,reason in tests: annual.loc[mask,'exclusion_reason']+=reason+';'
    withdrawals=d[d.form.isin(['C-AR-W','C-AR/A-W'])].copy()
    # No direct version reference in the three tables: do not guess a withdrawn accession.
    for _,w in withdrawals.iterrows():
        mask=annual.cik.eq(w.cik)
        if pd.notna(w.period_end): mask &= annual.period_end.eq(w.period_end)
        elif pd.notna(w.file_number) and str(w.file_number).strip(): mask &= annual.file_number.eq(w.file_number)
        annual.loc[mask,'exclusion_reason']+='撤回关联待原件核验（保守排除）;'
    write_csv(ARTIFACTS/'withdrawal_audit.csv',withdrawals[['accession','cik','file_number','period_end','filing_date','form']])
    rejected=annual[annual.exclusion_reason.ne('')]
    write_csv(ARTIFACTS/'excluded_reports.csv',rejected[['accession','cik','period_end','form','exclusion_reason']])
    valid=annual[annual.exclusion_reason.eq('')].sort_values(['cik','period_end','filing_date','accession'])
    # Same-day versions have no intraday acceptance time: baseline use is conservative, latest as-of day.
    same_day=valid.duplicated(['cik','period_end','filing_date'],keep=False)
    valid['same_day_version_ambiguity']=same_day
    first=valid.drop_duplicates(['cik','period_end'],keep='first')
    latest=valid.drop_duplicates(['cik','period_end'],keep='last')
    return valid,first,latest

def prepare(manifest):
    tables,audit=read_archives(manifest)
    merged,joins=merge_tables(tables)
    # Submit annual and version/withdrawal/termination audit rows, not unnecessary offering fields.
    keys=merged.loc[merged.SUBMISSION_TYPE.isin(['C-AR','C-AR/A','C-AR-W','C-AR/A-W','C-TR','C-TR-W']),'ACCESSION_NUMBER']
    for name,d in tables.items(): write_csv(DATA/'source'/f'{name.lower()}.csv',d[d.ACCESSION_NUMBER.isin(keys)])
    write_json(DATA/'source'/'audit_context.json',{'raw_duplicate_audit':audit,'raw_join_audit':joins,
               'raw_submission_rows':len(merged),'schema_audit':read_json(ARTIFACTS/'schema_audit.json',[]),
               'note':'原ZIP全量计数；精简source仅保留年度/版本/终止记录，不可把其行数冒称原始全量。'})
    d=normalize(merged[merged.ACCESSION_NUMBER.isin(keys)])
    valid,first,latest=resolve_versions(d)
    columns=['cik','accession','file_number','name','form','period_end','filing_date','incorporation_date','source_quarter','filing_url','currency_status','same_day_version_ambiguity']+[f'{k}_{s}' for k in FIELDS for s in ['recent','prior']]
    latest=compute_metrics(latest[columns])
    first=compute_metrics(first[columns])
    # All versions retained as raw source; concise version index supports the UI.
    write_csv(ARTIFACTS/'version_index.csv',valid[['cik','period_end','accession','filing_date','form','same_day_version_ambiguity']])
    write_csv(DATA/'processed'/'company_year.csv',latest)
    write_csv(DATA/'data_dictionary.csv',metric_dictionary())
    flow=pd.DataFrame({'stage':['原始submission','一对一合并','年度报告','有效版本','公司财年','0–10年初创公司财年'],
                       'rows':[audit['FORM_C_SUBMISSION']['input'],len(merged),int(d.form.isin(['C-AR','C-AR/A']).sum()),len(valid),len(latest),int(latest.startup.sum())]})
    write_csv(ARTIFACTS/'sample_flow.csv',flow)
    write_json(ARTIFACTS/'join_audit.json',{'duplicates':audit,'joins':joins,'merged_rows':len(merged)})
    return latest,first

def prepare_from_source():
    tables={k:pd.read_csv(DATA/'source'/f'{k.lower()}.csv',dtype=str,keep_default_na=False) for k in TABLES}
    audit={}
    for name,frame in tables.items():
        clean,conflicts,stats=unique_records(frame.drop(columns='source_quarter',errors='ignore'))
        if len(conflicts):raise ValueError(f'精简源数据存在冲突键：{name}')
        if stats['exact_duplicates']:raise ValueError(f'精简源数据应保持唯一：{name}')
        audit[name]=stats
    merged,joins=merge_tables(tables)
    d=normalize(merged)
    valid,first,latest=resolve_versions(d)
    cols=['cik','accession','file_number','name','form','period_end','filing_date','incorporation_date','source_quarter','filing_url','currency_status','same_day_version_ambiguity']+[f'{k}_{s}' for k in FIELDS for s in ['recent','prior']]
    latest,first=compute_metrics(latest[cols]),compute_metrics(first[cols])
    write_csv(DATA/'processed'/'company_year.csv',latest)
    write_csv(DATA/'data_dictionary.csv',metric_dictionary())
    write_csv(ARTIFACTS/'version_index.csv',valid[['cik','period_end','accession','filing_date','form','same_day_version_ambiguity']])
    context=read_json(DATA/'source'/'audit_context.json',{})
    raw_rows=context.get('raw_submission_rows',len(merged))
    flow=pd.DataFrame({'stage':['原始submission','一对一合并','年度报告','有效版本','公司财年','0–10年初创公司财年'],
        'rows':[context.get('raw_duplicate_audit',{}).get('FORM_C_SUBMISSION',{}).get('input',raw_rows),raw_rows,
                int(d.form.isin(['C-AR','C-AR/A']).sum()),len(valid),len(latest),int(latest.startup.sum())]})
    write_csv(ARTIFACTS/'sample_flow.csv',flow)
    write_json(ARTIFACTS/'join_audit.json',{'duplicates':context.get('raw_duplicate_audit',audit),
               'joins':context.get('raw_join_audit',joins),'merged_rows':raw_rows,'rebuild_mode':'submitted_source',
               'source_subset_rows':len(merged),'source_subset_joins':joins})
    write_json(ARTIFACTS/'schema_audit.json',context.get('schema_audit',[]))
    return latest,first
