"""首次有效披露的 as-of 特征与连续年度标签；不反向填充历史。"""
import numpy as np
import pandas as pd
from .config import ARTIFACTS
from .storage import write_csv

CORE = ['log_revenue','log_assets','company_age','cash_asset_ratio','debt_asset_ratio','zero_revenue']

def forecast_eligibility(row, next_period=None):
    period=pd.to_datetime(row['period_end'],errors='coerce')
    filing=pd.to_datetime(row['filing_date'],errors='coerce')
    if pd.isna(period) or pd.isna(filing):return False,'基线日期无法核实'
    if (filing-period).days>=330:
        return False,'披露距期末已达330天，无法确认下一财年尚未结束，保守停止未来估计'
    if next_period is not None and pd.Timestamp(next_period)<=filing:
        return False,'已知下一财年期末不晚于基线披露，不符合真正向前时点'
    return True,''

def features(frame, suffix='recent'):
    out = pd.DataFrame(index=frame.index)
    def col(k): return pd.to_numeric(frame.get(k,pd.Series(np.nan,index=frame.index)),errors='coerce').astype(float)
    r,a,c,sd,ld,ni=[col(k+'_'+suffix) for k in ['revenue','assets','cash','short_debt','long_debt','net_income']]
    out['log_revenue']=np.log1p(r.where(r>=0))
    out['log_assets']=np.log1p(a.where(a>=0))
    # Retrospective age uses only known recent fiscal age minus relative one year, clearly marked approximate.
    out['company_age']=col('company_age') if suffix=='recent' else (col('company_age')-1).where(col('company_age')>=1)
    out['cash_asset_ratio']=c.div(a.where(a>0)).replace([np.inf,-np.inf],np.nan)
    out['debt_asset_ratio']=(sd+ld).div(a.where(a>0)).replace([np.inf,-np.inf],np.nan)
    out['zero_revenue']=r.eq(0).astype(float).where(r.notna())
    out['profitable_t']=ni.gt(0).astype(float).where(ni.notna())
    out['baseline_revenue']=r
    return out

def forward_samples(first, latest=None):
    rows=[]; mismatches=[]; pairs=[]
    for cik,group in first.groupby('cik',sort=True):
        group=group.sort_values('period_end')
        records=group.to_dict('records')
        for base,label in zip(records,records[1:]):
            end, next_end=pd.Timestamp(base['period_end']),pd.Timestamp(label['period_end'])
            filing, label_date=pd.Timestamp(base['filing_date']),pd.Timestamp(label['filing_date'])
            days=(next_end-end).days
            reason=''
            if not 330<=days<=400: reason='非连续财年'
            elif next_end<=filing: reason='下一财年期末不晚于基线披露（非真正向前）'
            elif label_date<=filing: reason='标签披露不晚于基线'
            elif base.get('same_day_version_ambiguity',False): reason='同日多版本无法确定时序'
            pairs.append({'cik':cik,'accession':base['accession'],'label_accession':label['accession'],'days':days,'exclusion_reason':reason})
            if reason: continue
            for field in ['revenue','net_income','assets']:
                x,y=base.get(field+'_recent'),label.get(field+'_prior')
                if pd.notna(x) and pd.notna(y) and not np.isclose(float(x),float(y),rtol=1e-6,atol=.01):
                    mismatches.append({'cik':cik,'accession':base['accession'],'label_accession':label['accession'],'field':field,'base_recent':x,'next_prior':y})
            row={k:base[k] for k in ['cik','accession','period_end','filing_date','company_age']}
            row.update(label_accession=label['accession'],label_period=next_end,label_date=label_date,
                       revenue_target=label.get('revenue_recent'),profitable_target=label.get('profitable'),
                       mode='forward',sample_id=base['accession']+'__'+label['accession'])
            row.update(features(pd.DataFrame([base])).iloc[0].to_dict()); rows.append(row)
    write_csv(ARTIFACTS/'pair_audit.csv',pd.DataFrame(pairs,columns=['cik','accession','label_accession','days','exclusion_reason']))
    write_csv(ARTIFACTS/'restatement_audit.csv',pd.DataFrame(mismatches,columns=['cik','accession','label_accession','field','base_recent','next_prior']))
    return pd.DataFrame(rows,columns=sample_columns()) if not rows else pd.DataFrame(rows)

def sample_columns():
    return list(dict.fromkeys(['cik','accession','period_end','filing_date','company_age','label_accession','label_period','label_date',
            'revenue_target','profitable_target','mode','sample_id']+CORE[:-1]+['zero_revenue','profitable_t','baseline_revenue']))

def retrospective_samples(first):
    # One pre-defined first valid two-year report per CIK, no outcome-dependent selection.
    x=first.sort_values(['filing_date','accession']).copy()
    x=x[x.revenue_prior.notna() & x.assets_prior.notna()]
    x=x.drop_duplicates('cik',keep='first')
    out=x[['cik','accession','period_end','filing_date','company_age']].copy()
    out['label_accession']=x.accession
    out['label_period']=x.period_end
    out['label_date']=x.filing_date
    out['revenue_target']=x.revenue_recent
    out['profitable_target']=x.profitable
    out['mode']='retrospective'
    out['sample_id']=x.accession
    f=features(x,'prior')
    for col in f: out[col]=f[col]
    return out

def temporal_split(samples):
    """Dates fixed from baseline time blocks; purge labels unavailable at subsequent origins."""
    s=samples.copy()
    if s.empty: s['split']=pd.Series(dtype=str); return s,{}
    for col in ['filing_date','label_date']: s[col]=pd.to_datetime(s[col])
    days=sorted(s.filing_date.dt.to_period('Q').unique())
    if len(days)<3:
        s['split']='purged'; return s,{'error':'基线时间块少于3个季度'}
    cut1=days[max(1,int(len(days)*.6))].start_time
    cut2=days[min(len(days)-1,max(2,int(len(days)*.8)))].start_time
    s['split']=np.select([s.filing_date<cut1,s.filing_date<cut2],['train','validation'],default='test')
    purge=((s.split=='train')&(s.label_date>=cut1))|((s.split=='validation')&(s.label_date>=cut2))
    s.loc[purge,'split']='purged'
    return s,{'validation_start':cut1.isoformat(),'test_start':cut2.isoformat(),'unit':'整季度时间块','purged':int(purge.sum()),'rule':'60/20/20季度数；标签披露严格早于后续阶段起点'}

def task_gate(s, task, feature_names):
    target='revenue_target' if task=='regression' else 'profitable_target'
    valid=s[s[target].notna() & s[feature_names].notna().all(axis=1)].copy()
    if task=='regression': valid=valid[valid[target]>=0]
    n={k:int((valid.split==k).sum()) for k in ['train','validation','test','purged']}
    params=len(feature_names)+1
    reasons=[]
    if len(valid)<300: reasons.append('有效样本<300')
    if valid.cik.nunique()<150: reasons.append('独立公司<150')
    if n['train']<max(150,15*params if task=='regression' else 150): reasons.append('训练样本/参数预算不足')
    if n['test']<50: reasons.append('测试样本<50')
    if n['validation']<20: reasons.append('验证样本<20')
    counts={}
    if task=='classification':
        for split in ['train','validation','test']:
            c=valid.loc[valid.split==split,target].value_counts().reindex([0.,1.],fill_value=0)
            counts[split]={str(int(k)):int(v) for k,v in c.items()}
            minimum=max(30,10*params) if split=='train' else 20
            if int(c.min())<minimum: reasons.append(f'{split}少数类<{minimum}')
    return {'passed':not reasons,'reasons':reasons,'n':len(valid),'companies':int(valid.cik.nunique()),'split_n':n,
            'classes':counts,'parameters':params,'features':feature_names,'feature_missing':s[feature_names].isna().mean().to_dict()},valid

def assess(samples):
    # Shrink based on training coverage/rank only, before any test evaluation.
    s,split_meta=temporal_split(samples)
    selected=[]; removed={}
    for col in CORE:
        train=s[s.split=='train']
        if train.empty or train[col].notna().mean()<.6: removed[col]='训练覆盖<60%'; continue
        if train[col].nunique()<2: removed[col]='训练集常数'; continue
        selected.append(col)
    # Revenue and age are essential. Retrospective age is explicitly approximate.
    for col in ['log_revenue','company_age']:
        if col not in selected: selected.append(col)
    # Rank checks use training complete cases only, deterministic feature priority.
    kept=[]
    for col in selected:
        t=s.loc[s.split=='train',kept+[col]].dropna()
        if len(t)>0 and np.linalg.matrix_rank(np.column_stack([np.ones(len(t)),t]))<len(kept)+2:
            removed[col]='训练设计矩阵共线'; continue
        kept.append(col)
    if not kept: kept=['log_revenue','company_age']
    # Parameter budget comes from training targets only, never test effects or correlations.
    priority=['log_revenue','log_assets','company_age','zero_revenue','cash_asset_ratio','debt_asset_ratio']
    kept=sorted(kept,key=priority.index)
    while len(kept)>2:
        t=s[(s.split=='train') & s[kept].notna().all(axis=1)]
        minority=t.profitable_target.value_counts().reindex([0.,1.],fill_value=0).min()
        budget=min(len(t)//15, int(minority)//10)
        if len(kept)+1<=budget:break
        removable=next((c for c in reversed(kept) if c not in ['log_revenue','company_age','zero_revenue']),None)
        if removable is None:break
        kept.remove(removable);removed[removable]='训练少数类/参数预算（事前特征优先级缩减）'
    tasks={k:task_gate(s,k,kept)[0] for k in ['regression','classification']}
    return s,{'mode':samples['mode'].iloc[0] if len(samples) else 'none','pairs':len(samples),
              'companies':int(samples.cik.nunique()),'split':split_meta,'tasks':tasks,'removed_features':removed,
              'passed':all(t['passed'] for t in tasks.values())}
