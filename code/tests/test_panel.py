import pandas as pd
from venturelens.panel import forward_samples,retrospective_samples,temporal_split,features
from fixtures.builders import reports,time_samples

def test_forward_temporal_counterexample(monkeypatch,tmp_path):
    monkeypatch.setattr('venturelens.panel.ARTIFACTS',tmp_path)
    d=reports();d.loc[0,'filing_date']=pd.Timestamp('2024-02-01')
    s=forward_samples(d)
    assert len(s)==1
    assert s.iloc[0].accession==d.iloc[1].accession

def test_no_future_prior_backfill(monkeypatch,tmp_path):
    monkeypatch.setattr('venturelens.panel.ARTIFACTS',tmp_path)
    d=reports();d.loc[0,'revenue_recent']=float('nan');d.loc[1,'revenue_prior']=999999
    s=forward_samples(d)
    assert pd.isna(s.iloc[0].log_revenue)

def test_non_contiguous_year_not_paired(monkeypatch,tmp_path):
    monkeypatch.setattr('venturelens.panel.ARTIFACTS',tmp_path)
    d=reports().iloc[[0,2]]
    assert forward_samples(d).empty

def test_purge_unavailable_labels():
    s,meta=temporal_split(time_samples())
    for split,cut in [('train','validation_start'),('validation','test_start')]:
        assert (s.loc[s.split==split,'label_date']<pd.Timestamp(meta[cut])).all()
    assert (s.split=='purged').any()

def test_retrospective_one_company_prior_only():
    d=reports();s=retrospective_samples(d)
    assert len(s)==1 and s.iloc[0].baseline_revenue==d.iloc[0].revenue_prior
    changed=d.copy();changed['revenue_recent']=999999999
    assert s.iloc[0].log_revenue==retrospective_samples(changed).iloc[0].log_revenue

def test_same_day_ambiguity_not_used(monkeypatch,tmp_path):
    monkeypatch.setattr('venturelens.panel.ARTIFACTS',tmp_path)
    d=reports();d.loc[0,'same_day_version_ambiguity']=True
    assert len(forward_samples(d))==1

def test_late_disclosure_stops_deployment_forecast():
    from venturelens.panel import forecast_eligibility
    from fixtures.builders import late_report
    valid,_=forecast_eligibility(late_report())
    assert valid is False
    assert forecast_eligibility(reports().iloc[0])[0] is True
