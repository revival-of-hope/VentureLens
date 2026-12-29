import numpy as np
import pandas as pd
from .metrics import METRICS
from .config import ARTIFACTS
from .storage import write_csv

def summary(frame):
    rows=[]
    for field in [k for k in METRICS if k in frame]:
        s=pd.to_numeric(frame[field],errors='coerce').dropna()
        rows.append({'field':field,'rows':len(frame),'companies':frame.cik.nunique(),'valid_n':len(s),
                     'missing_rate':1-len(s)/len(frame) if len(frame) else np.nan,
                     'zero_rate':float((s==0).mean()) if len(s) else np.nan,
                     **{f'p{int(q*100)}':s.quantile(q) for q in [.01,.25,.5,.75,.99]}})
    return pd.DataFrame(rows)

def cohort_groups(d):
    x=d.copy()
    x['age_group']=pd.cut(x.company_age,[-.00001,2,5,10,np.inf],labels=['0–2','>2–5','>5–10','>10'])
    r=x.revenue_prior
    x['size_group']=np.select([r.eq(0),r.gt(0)&r.le(100000),r.gt(100000)&r.le(1000000),r.gt(1000000)],
                              ['零营收','(0,10万]','(10万,100万]','>100万'],default='未知')
    return x

def peer_pool(panel,target):
    x=cohort_groups(panel)
    t=cohort_groups(pd.DataFrame([target])).iloc[0]
    pool=x[(x.fiscal_year==t.fiscal_year)&(x.cik!=t.cik)].sort_values('period_end').drop_duplicates('cik',keep='last')
    peers=pool[(pool.age_group==t.age_group)&(pool.size_group==t.size_group)]
    rule='同财年、同年龄组、同上期营收组'
    if peers.cik.nunique()<30: peers=pool[pool.age_group==t.age_group];rule='同财年、同年龄组（放宽规模）'
    if peers.cik.nunique()<30: peers=pool;rule='同财年（放宽规模及年龄）'
    return peers, rule

def compare_company(panel,target):
    peers,rule=peer_pool(panel,target)
    t=target
    rows=[]
    for field in ['revenue_usd','net_income_recent','assets_recent','revenue_growth','net_margin','gross_margin','roa','cash_asset_ratio','debt_asset_ratio','cash_short_debt_cover','asset_turnover']:
        s=peers[field].dropna(); value=t[field]
        rows.append({'metric':field,'company_value':value,'peer_median':s.median(),'peer_p25':s.quantile(.25),'peer_p75':s.quantile(.75),
                     'valid_n':len(s),'percentile':float(((s<value).sum()+.5*(s==value).sum())/len(s)*100) if len(s)>=30 and pd.notna(value) else np.nan,
                     'rule':rule,'interpretation':'仅分布位置，非优劣评分' if field in ['cash_asset_ratio','debt_asset_ratio'] else '经验百分位；非投资评级'})
    return pd.DataFrame(rows)

def analyze(panel,forward):
    base=panel[panel.startup].copy()
    cross=base.sort_values('period_end').drop_duplicates(['cik','fiscal_year'],keep='last')
    write_csv(ARTIFACTS/'eda_summary.csv',summary(base))
    cohorts=cohort_groups(cross).groupby(['fiscal_year','age_group','size_group'],observed=True).agg(
        company_years=('cik','size'),companies=('cik','nunique'),revenue_valid_n=('revenue_usd','count'),revenue_median=('revenue_usd','median'),
        revenue_p25=('revenue_usd',lambda s:s.quantile(.25)),revenue_p75=('revenue_usd',lambda s:s.quantile(.75)),
        profitable_n=('profitable','count'),profitable_share=('profitable','mean')).reset_index()
    write_csv(ARTIFACTS/'cohort_summary.csv',cohorts)
    annual=cross.groupby('fiscal_year').agg(company_years=('cik','size'),companies=('cik','nunique'),revenue_n=('revenue_usd','count'),
        revenue_median=('revenue_usd','median'),revenue_p25=('revenue_usd',lambda s:s.quantile(.25)),revenue_p75=('revenue_usd',lambda s:s.quantile(.75)),
        profitable_n=('profitable','count'),profitable_share=('profitable','mean')).reset_index()
    write_csv(ARTIFACTS/'annual_summary.csv',annual)
    fields=['revenue_usd','revenue_growth','net_margin','cash_asset_ratio','debt_asset_ratio','roa','asset_turnover']
    for name,method in [('spearman','spearman'),('pearson','pearson')]:
        corr=base[fields].corr(method=method)
        write_csv(ARTIFACTS/f'{name}_correlation.csv',corr.rename_axis('field').reset_index())
    n=base[fields].notna().astype(int).T@base[fields].notna().astype(int)
    write_csv(ARTIFACTS/'correlation_pair_n.csv',n.rename_axis('field').reset_index())
    missing=[]
    for group in ['source_quarter','fiscal_year']:
        for value,d in panel.groupby(group):
            s=summary(d);s['group_type']=group;s['group_value']=str(value);missing.append(s)
    write_csv(ARTIFACTS/'field_quality_by_group.csv',pd.concat(missing,ignore_index=True) if missing else pd.DataFrame())
    # Baseline records with/without an eligible future disclosure; administrative right censoring remains.
    b=panel.copy()
    if len(forward) and 'period_end' in forward:
        eligible=set(zip(forward.cik,pd.to_datetime(forward.period_end)))
    elif len(forward):
        # Pair audit retains first-version accessions: map through version index to company-year keys.
        from .storage import read_csv
        versions=read_csv(ARTIFACTS/'version_index.csv')
        v=versions[versions.accession.isin(forward.accession)]
        eligible=set(zip(v.cik,pd.to_datetime(v.period_end)))
    else:eligible=set()
    b['has_eligible_followup']=[(c,pd.Timestamp(p)) in eligible for c,p in zip(b.cik,b.period_end)]
    selection=b.groupby('has_eligible_followup').agg(n=('cik','size'),companies=('cik','nunique'),
        revenue_median=('revenue_usd','median'),profitable_share=('profitable','mean'),age_median=('company_age','median')).reset_index()
    write_csv(ARTIFACTS/'followup_selection.csv',selection)
    window=list(range(2021,2025))
    eligible=cross[cross.fiscal_year.isin(window)].groupby('cik').fiscal_year.nunique()
    fixed=set(eligible[eligible==len(window)].index)
    stable=cross[cross.cik.isin(fixed)&cross.fiscal_year.isin(window)]
    fixed_summary=stable.groupby('fiscal_year').agg(n=('cik','size'),revenue_median=('revenue_usd','median')).reset_index()
    fixed_summary['rule']='2021–2024每年均披露且每年符合0–10岁；固定CIK；同年多期末取末次'
    write_csv(ARTIFACTS/'continuous_disclosure_summary.csv',fixed_summary)
    return annual
