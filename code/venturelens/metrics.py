"""指标计算不覆盖原字段；每个比率附独立的分母失败原因。"""
import numpy as np
import pandas as pd

METRICS = {
    'revenue_usd': ('revenue_recent', 'R_t', 'USD', '经营规模'),
    'revenue_growth': ('revenue_recent,revenue_prior', 'R_t/R_prev-1', '小数', '营收同比；小基数另列'),
    'revenue_change_usd': ('revenue_recent,revenue_prior', 'R_t-R_prev', 'USD', '营收绝对增量'),
    'new_revenue': ('revenue_recent,revenue_prior', 'R_prev=0 且 R_t>0', '0/1', '从无收入转为有收入'),
    'asset_growth': ('assets_recent,assets_prior', 'A_t/A_prev-1', '小数', '资产扩张'),
    'net_margin': ('net_income_recent,revenue_recent', 'NI_t/R_t', '小数', '净利润率'),
    'gross_margin': ('revenue_recent,cogs_recent', '(R_t-COGS_t)/R_t', '小数', '毛利率，非营业利润率'),
    'roa': ('net_income_recent,assets_recent,assets_prior', 'NI_t/mean(A_t,A_prev)', '小数', '平均资产盈利效率'),
    'cash_asset_ratio': ('cash_recent,assets_recent', 'Cash_t/A_t', '小数', '现金占资产比，高不必然好'),
    'debt_asset_ratio': ('short_debt_recent,long_debt_recent,assets_recent', '(SD_t+LD_t)/A_t', '小数', '披露债务比，非完整负债率'),
    'cash_short_debt_cover': ('cash_recent,short_debt_recent', 'Cash_t/SD_t', '倍', '短债现金覆盖'),
    'asset_turnover': ('revenue_recent,assets_recent,assets_prior', 'R_t/mean(A_t,A_prev)', '倍', '平均资产使用效率'),
    'receivables_revenue': ('receivables_recent,revenue_recent', 'AR_t/R_t', '小数', '应收相对年营收，非周转天数'),
    'profitable': ('net_income_recent', 'NI_t>0', '0/1', '正净利润；零为非盈利'),
    'company_age': ('period_end,incorporation_date', 'days/365.2425', '年', '企业年龄，非经营成功指标'),
}

def safe_divide(numerator, denominator):
    n = pd.to_numeric(numerator, errors='coerce').astype(float)
    d = pd.to_numeric(denominator, errors='coerce').astype(float)
    valid = np.isfinite(n) & np.isfinite(d) & d.gt(0)
    value = pd.Series(np.nan, index=n.index)
    value.loc[valid] = n.loc[valid] / d.loc[valid]
    reason = pd.Series('', index=n.index)
    reason.loc[~np.isfinite(n)] = '分子缺失或非有限'
    reason.loc[~np.isfinite(d)] = '分母缺失或非有限'
    reason.loc[np.isfinite(d) & d.le(0)] = '分母不大于零'
    reason.loc[~np.isfinite(value) & valid] = '计算溢出'
    value = value.where(np.isfinite(value))
    return value, reason

def compute_metrics(frame):
    d = frame.copy()
    def col(n): return pd.to_numeric(d[n], errors='coerce').astype(float) if n in d else pd.Series(np.nan,index=d.index)
    r, rp, a, ap = map(col, ['revenue_recent','revenue_prior','assets_recent','assets_prior'])
    ni, cash, sd, ld, cogs, ar = map(col,['net_income_recent','cash_recent','short_debt_recent','long_debt_recent','cogs_recent','receivables_recent'])
    avg = ((a+ap)/2).where(a.ge(0) & ap.ge(0))
    ratios = {'revenue_growth': (r.where(r.ge(0)),rp), 'asset_growth': (a.where(a.ge(0)),ap),
              'net_margin': (ni,r), 'gross_margin': (r-cogs,r), 'roa': (ni,avg),
              'cash_asset_ratio': (cash,a), 'debt_asset_ratio': (sd+ld,a),
              'cash_short_debt_cover': (cash,sd), 'asset_turnover': (r,avg), 'receivables_revenue': (ar,r)}
    for name,(n,denom) in ratios.items():
        d[name],d[name+'_reason'] = safe_divide(n,denom)
    for name in ['revenue_growth','asset_growth']: d[name] = d[name]-1
    d['revenue_usd'] = r
    d['revenue_change_usd'] = r-rp
    d['new_revenue'] = ((rp==0)&(r>0)).astype(float).where(r.notna() & rp.notna())
    d['profitable'] = ni.gt(0).astype(float).where(ni.notna())
    d['no_short_debt'] = sd.eq(0).where(sd.notna()).astype('boolean')
    d['small_revenue_base'] = rp.gt(0)&rp.lt(1000)
    d['cash_exceeds_assets'] = (cash>a)&cash.notna()&a.notna()
    d['zero_assets_positive_components'] = a.eq(0)&(cash.gt(0)|ar.gt(0))
    period = pd.to_datetime(d.get('period_end',pd.Series(index=d.index,dtype=str)),errors='coerce')
    inc = pd.to_datetime(d.get('incorporation_date',pd.Series(index=d.index,dtype=str)),errors='coerce')
    age = (period-inc).dt.days/365.2425
    d['company_age'] = age.where(age.ge(0))
    d['negative_age'] = age.lt(0)
    d['startup'] = d.company_age.between(0,10)
    d['fiscal_year'] = period.dt.year.astype('Int64')
    return d

def metric_dictionary():
    from .config import FIELDS
    mapping={f'{key}_{suffix}':raw for key,pair in FIELDS.items() for suffix,raw in zip(['recent','prior'],pair)}
    items=[{'field': k, 'raw_columns': v[0], 'source_columns':','.join(mapping.get(c,c) for c in v[0].split(',')), 'formula': v[1], 'unit': v[2],
                          'denominator_rule': '缺失、非有限或<=0返回NA；平均资产需要两期非负' if k not in ['revenue_usd','revenue_change_usd','new_revenue','profitable','company_age'] else '按公式，缺失保持NA',
                          'meaning': v[3], 'model_use': k in ['revenue_growth','cash_asset_ratio','debt_asset_ratio','company_age','profitable']}
                         for k,v in METRICS.items()]
    items.extend({'field':k,'raw_columns':raw,'source_columns':raw,'formula':'SEC原值转数值；异常隔离，不覆盖source',
                  'unit':'名义USD','denominator_rule':'不适用；非有限/无从核验负值设NA（净利润可负）','meaning':'原始财务披露字段',
                  'model_use':k in ['revenue_recent','assets_recent','cash_recent']} for k,raw in mapping.items())
    return pd.DataFrame(items)
