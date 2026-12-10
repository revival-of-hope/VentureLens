"""界面共用的显示口径；分析值来自冻结数据与模型产物。"""
import numpy as np
import pandas as pd

FEATURE_LABELS = {
    'log_revenue': '本期营收', 'log_assets': '本期资产', 'company_age': '成立年限',
    'cash_asset_ratio': '现金占资产', 'debt_asset_ratio': '债务占资产',
    'zero_revenue': '零营收状态', 'profitable_t': '本期盈利状态',
    'revenue_growth': '营收增长', 'net_margin': '净利润率',
    'asset_turnover': '资产周转率', 'intercept': '截距',
}
METRIC_LABELS = {
    'revenue_usd': '营收', 'net_income_recent': '净利润', 'assets_recent': '资产',
    'cash_recent': '现金', 'revenue_growth': '营收增长', 'net_margin': '净利润率',
    'gross_margin': '毛利率', 'roa': '资产回报率', 'asset_turnover': '资产周转率',
    'cash_asset_ratio': '现金占资产', 'debt_asset_ratio': '债务占资产',
    'cash_short_debt_cover': '短债现金覆盖', 'receivables_revenue': '应收占营收',
    'profitable': '盈利状态', 'company_age': '成立年限', 'asset_growth': '资产增长',
    'revenue_change_usd': '营收增量', 'new_revenue': '新增收入',
}

def money(value, prefix='$'):
    if pd.isna(value) or not np.isfinite(value): return '暂缺'
    sign='−' if value<0 else ''; value=abs(float(value))
    if value>=1e8: text=f'{value/1e8:,.2f}'.rstrip('0').rstrip('.')+'亿'
    elif value>=1e4: text=f'{value/1e4:,.1f}'.rstrip('0').rstrip('.')+'万'
    else: text=f'{value:,.0f}'
    return f'{sign}{prefix}{text}'

def percent(value, signed=False):
    if pd.isna(value) or not np.isfinite(value): return '暂缺'
    return f'{value:+.1%}' if signed else f'{value:.1%}'

def cross_section(frame, year=None):
    d=frame if year is None else frame[frame.fiscal_year==year]
    return d.sort_values('period_end').drop_duplicates(['cik','fiscal_year'],keep='last').copy()

def annual_trend(frame):
    return cross_section(frame).groupby('fiscal_year').agg(
        companies=('cik','nunique'), valid_n=('revenue_usd','count'), revenue_median=('revenue_usd','median'),
        p25=('revenue_usd',lambda s:s.quantile(.25)), p75=('revenue_usd',lambda s:s.quantile(.75)),
        profitable_n=('profitable','count'), profitable_share=('profitable','mean')).reset_index()

def main_metrics(metrics,task):
    if metrics.empty:return metrics
    return metrics[(metrics.task==task)&(metrics.variant=='complete_case')&
                   (metrics.split=='test')&metrics.estimator.isin(['model','baseline'])].copy()

def metric_value(metrics,estimator,metric):
    found=metrics[(metrics.estimator==estimator)&(metrics.metric==metric)]
    return float(found.value.iloc[0]) if len(found) else np.nan

def match_baselines(frame,current):
    f=frame.copy(); selected=current[['cik','period_end']].copy()
    for d in [f,selected]:d['period_end']=pd.to_datetime(d.period_end).dt.strftime('%Y-%m-%d')
    return f.merge(selected,on=['cik','period_end'],how='inner',validate='one_to_one')

def chart_sample(frame,fields):
    n=int(frame[fields].notna().all(axis=1).sum()) if len(frame) else 0
    return n,1-n/len(frame) if len(frame) else 0


def company_summary(row):
    parts=[]
    growth=row.get('revenue_growth',np.nan)
    if pd.notna(growth):
        parts.append(f'收入比上年{"增加" if growth>0 else "减少"}{abs(growth):.1%}' if growth!=0 else '收入与上年持平')
    elif row.get('revenue_prior')==0 and pd.notna(row.get('revenue_usd')):
        parts.append('上年营收为零，今年有了收入' if row.revenue_usd>0 else '这一年营收为零')
    profit=row.get('net_income_recent',np.nan)
    if pd.notna(profit):
        if profit>0:parts.append(f'实现净利润 {money(profit)}')
        elif profit<0:parts.append(f'净亏损 {money(abs(profit))}')
        else:parts.append('净利润为零')
    return '；'.join(parts)+'。' if parts else '这份年报的收入和利润资料暂缺。'


def classification_counts(actual, probability, threshold):
    y=np.asarray(actual,dtype=float);p=np.asarray(probability,dtype=float)
    valid=np.isfinite(y)&np.isfinite(p)
    y=y[valid]>0;p=p[valid]>=threshold
    return {'n':int(valid.sum()),'actual_profitable':int(y.sum()),
            'identified':int((y&p).sum()),'missed':int((y&~p).sum()),
            'false_positive':int((~y&p).sum())}
