"""合成数据仅服务离线测试，绝不写入 data/ 或模型分析样本。"""
import numpy as np
import pandas as pd

def financial_rows():
    return pd.DataFrame({
        'revenue_recent':[200.,0.,100.,np.nan,100.], 'revenue_prior':[100.,0.,0.,50.,1.],
        'net_income_recent':[-20.,0.,10.,np.nan,0.], 'assets_recent':[300.,0.,100.,100.,100.],
        'assets_prior':[100.,0.,np.nan,100.,-1.], 'cash_recent':[60.,0.,120.,10.,10.],
        'short_debt_recent':[30.,0.,10.,np.nan,1.], 'long_debt_recent':[70.,0.,np.nan,2.,2.],
        'cogs_recent':[80.,np.nan,20.,2.,2.], 'receivables_recent':[20.,0.,10.,2.,2.],
        'period_end':['2023-12-31']*5,'incorporation_date':['2020-01-01']*5})

def reports():
    d=financial_rows().iloc[:3].copy()
    d['cik']='0000000001';d['name']='合成测试企业'
    d['accession']=['0000000001-23-000001','0000000001-24-000001','0000000001-25-000001']
    d['file_number']='020-00001';d['coissuer']='N';d['form']='C-AR'
    d['period_end']=pd.to_datetime(['2022-12-31','2023-12-31','2024-12-31'])
    d['filing_date']=pd.to_datetime(['2023-04-30','2024-04-30','2025-04-30'])
    d['company_age']=[3.,4.,5.];d['profitable']=[0.,0.,1.]
    d['same_day_version_ambiguity']=False
    return d

def time_samples():
    dates=pd.date_range('2019-01-01',periods=20,freq='QS')
    return pd.DataFrame({'cik':[str(i) for i in range(20)],'filing_date':dates,
                         'label_date':dates+pd.Timedelta(days=400)})

def train_test_features():
    train=pd.DataFrame({'x':[1.,np.nan,3.],'z':[2.,4.,6.]})
    test=pd.DataFrame({'x':[100000.,np.nan],'z':[100000.,4.]})
    return train,test

def classification_bootstrap_case():
    d=financial_rows().iloc[:3]
    return pd.DataFrame({'cik':['fixture-a','fixture-b','fixture-c'],
                         'profitable_target':d.net_income_recent.gt(0).astype(float)}),np.array([.15,.2,.4]),np.repeat(.15,3)

def blocked_model_card():
    return {'mode':'forward','status':'blocked','reason':'测试用可行性闸门不足'}

def late_report():
    d=reports().iloc[0].copy();d['filing_date']=pd.Timestamp('2024-02-01')
    return d
