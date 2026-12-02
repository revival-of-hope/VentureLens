import numpy as np
import pandas as pd
import pytest
from venturelens.metrics import compute_metrics,safe_divide
from fixtures.builders import financial_rows

def test_normal_and_loss():
    d=compute_metrics(financial_rows())
    assert d.loc[0,'revenue_growth']==1
    assert d.loc[0,'net_margin']==-.1
    assert d.loc[0,'roa']==-.1
    assert d.loc[0,'asset_turnover']==1
    assert d.loc[0,'debt_asset_ratio']==pytest.approx(1/3)
    assert d.loc[0,'gross_margin']==.6

def test_zero_base_no_epsilon():
    d=compute_metrics(financial_rows())
    assert pd.isna(d.loc[1,'net_margin'])
    assert pd.isna(d.loc[2,'revenue_growth'])
    assert d.loc[2,'new_revenue']==1
    assert d.loc[2,'revenue_change_usd']==100
    assert pd.isna(d.loc[1,'cash_short_debt_cover'])
    assert d.loc[1,'no_short_debt']

def test_missing_not_zero_and_average_assets():
    raw=financial_rows(); d=compute_metrics(raw)
    assert pd.isna(d.loc[2,'debt_asset_ratio'])
    assert pd.isna(d.loc[2,'roa'])
    assert pd.isna(d.loc[4,'asset_turnover'])
    assert pd.isna(d.loc[3,'profitable'])
    assert d.loc[1,'profitable']==0
    assert 'revenue_growth' not in raw

def test_anomalies_flagged_and_no_inf():
    d=compute_metrics(financial_rows())
    assert d.loc[2,'cash_exceeds_assets']
    assert d.loc[4,'small_revenue_base']
    assert not d.select_dtypes('number').isin([np.inf,-np.inf]).any(axis=None)

def test_safe_divide_reasons():
    d=financial_rows()
    v,why=safe_divide(d.revenue_recent,d.revenue_prior)
    assert v.isna().sum()==3
    assert why.loc[1]=='分母不大于零'
