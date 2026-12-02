import pandas as pd
from venturelens.preprocess import unique_records,merge_tables,parse_date,resolve_versions
from venturelens.config import TABLES
from fixtures.builders import reports

def test_conflicting_accession_isolation():
    r=reports()
    frame=r[['accession','name']].rename(columns={'accession':'ACCESSION_NUMBER'})
    duplicate=frame.iloc[[0]].copy()
    conflict=frame.iloc[[1]].copy();conflict['name']='冲突值'
    clean,bad,stats=unique_records(pd.concat([frame,duplicate,conflict]))
    assert len(clean)==2 and len(bad)==2 and stats['exact_duplicates']==1

def test_strict_date_and_not_filing_year():
    d=reports()
    raw=d.period_end.dt.strftime('%Y%m%d')
    parsed=parse_date(raw,[('%Y%m%d',r'\d{8}')])
    assert parsed.iloc[0].year==2022 and d.filing_date.iloc[0].year==2023
    assert parse_date(pd.Series(['20230230','not-date']),[('%Y%m%d',r'\d{8}')]).isna().all()

def test_whole_version_not_groupby_first(monkeypatch,tmp_path):
    monkeypatch.setattr('venturelens.preprocess.ARTIFACTS',tmp_path)
    d=reports()
    revised=d.iloc[[0]].copy();revised['accession']='0000000001-23-000002';revised['form']='C-AR/A'
    revised['filing_date']=pd.Timestamp('2023-05-10');revised['revenue_recent']=float('nan')
    valid,first,latest=resolve_versions(pd.concat([d,revised],ignore_index=True))
    assert first.iloc[0].accession=='0000000001-23-000001'
    assert pd.isna(latest.iloc[0].revenue_recent)

def test_withdrawal_only_related_period(monkeypatch,tmp_path):
    monkeypatch.setattr('venturelens.preprocess.ARTIFACTS',tmp_path)
    d=reports();w=d.iloc[[0]].copy();w['form']='C-AR-W';w['accession']='0000000001-23-000002'
    valid,first,latest=resolve_versions(pd.concat([d,w],ignore_index=True))
    assert len(latest)==2
    assert pd.Timestamp('2023-12-31') in set(latest.period_end)

def test_invalid_or_coissuer_excluded(monkeypatch,tmp_path):
    monkeypatch.setattr('venturelens.preprocess.ARTIFACTS',tmp_path)
    d=reports();d.loc[0,'coissuer']='Y';d.loc[1,'filing_date']=pd.Timestamp('2023-01-01')
    _,_,latest=resolve_versions(d)
    assert len(latest)==1
