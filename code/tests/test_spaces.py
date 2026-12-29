"""Integration checks against the actual immutable snapshot and its saved models."""
import numpy as np
import pandas as pd
import pytest
from venturelens import charts_3d as charts, model_surfaces as ms
from venturelens.config import DATA, ARTIFACTS
from venturelens.eda import compare_company, peer_pool
from venturelens.exploration import audited_flow
from venturelens.modeling import annotated, task_rows, scenario_base
from venturelens.models import predict_saved, transform, regression_metrics, classification_metrics
from venturelens.panel import CORE
from venturelens.storage import read_csv,read_json,data_size


@pytest.fixture(scope='module')
def panel():
    return read_csv(DATA/'processed/company_year.csv')


@pytest.fixture(scope='module')
def samples():
    return read_csv(DATA/'processed/model_samples.csv')


@pytest.mark.parametrize('task',['regression','classification'])
def test_flow_matches_audit_files_and_predictions(task,samples,panel):
    f,valid=audited_flow(read_csv(ARTIFACTS/'sample_flow.csv'),samples,task)
    assert f.保留.iloc[0]==read_json(ARTIFACTS/'join_audit.json')['merged_rows']
    assert f.保留.iloc[3]==len(read_csv(ARTIFACTS/'version_index.csv'))
    assert f.保留.iloc[4]==len(panel) and f.保留.iloc[5]==panel.startup.sum()
    assert f.保留.iloc[-1]==sum(read_json(ARTIFACTS/f'{task}_diagnostics.json')['split_ranges'][k]['n']
                               for k in ['train','validation','test'])
    assert (f.处理前-f.排除==f.保留).all() and data_size()['passed']
    assert not panel.duplicated(['cik','period_end']).any()
    state=read_json(ARTIFACTS/f'{task}_parameters.json')
    test=valid[valid.split=='test'].set_index('sample_id').sort_index()
    saved=read_csv(ARTIFACTS/f'{task}_predictions.csv').set_index('sample_id').sort_index()
    assert test.index.equals(saved.index)
    pred=ms.model_points(test,state)
    np.testing.assert_allclose(pred.prediction,saved.predicted_usd if task=='regression' else saved.model_prediction)
    if task=='regression':
        actual=regression_metrics(test.revenue_target,pred.linear)
    else:
        actual=classification_metrics(test.profitable_target,pred.prediction,state['threshold'])
    scores=read_csv(ARTIFACTS/'model_metrics.csv')
    for m in scores[(scores.task==task)&(scores.variant=='complete_case')&(scores.split=='test')&(scores.estimator=='model')].itertuples():
        assert np.isclose(actual[m.metric],m.value) and len(test)==m.n and test.cik.nunique()==m.companies


@pytest.mark.parametrize('task,dollars',[('regression',False),('regression',True),('classification',False)])
def test_conditional_mesh_residuals_and_projection(task,dollars,samples,panel):
    state=read_json(ARTIFACTS/f'{task}_parameters.json')
    d=task_rows(annotated(samples,panel),task)
    tr=d[d.split=='train'][CORE]
    points=ms.model_points(d[d.split=='test'],state,dollars)
    limits=ms.domain(state,points)
    surfaces=[]
    for cond in (0,1):
        x,y,z,n=ms.grid(state,tr,limits,cond,dollars)
        assert z.shape==n.shape==(55,55) and np.isfinite(z).all()
        xx,yy=np.meshgrid(x,y)
        inputs=pd.DataFrame(dict(log_revenue=xx.ravel(),log_assets=yy.ravel(),profitable_t=cond))
        if dollars:
            inputs[ms.XY]=np.log1p(inputs[ms.XY])
        expected=predict_saved(inputs,state)
        if task=='regression' and not dollars:
            expected=np.log1p(expected)
        np.testing.assert_allclose(z.ravel(),expected,rtol=1e-10)
        surfaces.append(z)
        selected=points[points.profitable_t==cond].iloc[:1]
        fig,absent=ms.response_figure(state,tr,points,[cond],state.get('threshold'),dollars,True,selected)
        assert np.isclose(fig.data[-1].z[0],selected.z.iloc[0])
        assert sum(len(t.x) for t in fig.data if t.type=='scatter3d' and t.mode=='markers')==points.profitable_t.eq(cond).sum()
        assert 'Infinity' not in fig.to_json()
        if task=='classification':
            line=ms.boundary(state,limits,cond,state['threshold'])
            if line is None:
                assert absent and not z.min()<state['threshold']<z.max()
            else:
                query=pd.DataFrame(dict(log_revenue=line[0],log_assets=line[1],profitable_t=cond))
                np.testing.assert_allclose(predict_saved(query,state),state['threshold'])
            assert ms.boundary(state,limits,cond,.99) is None
        else:
            subset=points[points.profitable_t==cond]
            a,b,h=ms.segments(subset)
            np.testing.assert_allclose(h[::3],subset.observed)
            np.testing.assert_allclose(h[1::3],subset.z)
            assert a[::3]==a[1::3] and b[::3]==b[1::3] and all(v is None for v in h[2::3])
    assert np.all(surfaces[1]>surfaces[0])


def test_saved_lab_inputs_use_first_versions(panel):
    base=scenario_base(DATA,ARTIFACTS,panel)
    assert len(base) and (base.net_income.gt(0)==base.profitable_t).all()
    assert (base.accession!=base.merge(panel,on=['cik','period_end'],validate='one_to_one').accession_y.to_numpy()).any()
    np.testing.assert_allclose(np.log1p(base.assets),base.log_assets)
    np.testing.assert_allclose(np.log1p(base.revenue),base.log_revenue)
    row=base.iloc[0]
    assert ms.scenario(row.revenue,row.assets,0)['profitable_t']==0
    with pytest.raises(ValueError):
        ms.scenario(-1,row.assets,row.net_income)


def test_display_only_trimming_and_traceability(panel):
    d=panel[panel.startup & (panel.fiscal_year==2025)]
    for fields in [charts.STATUS,charts.GROWTH,charts.STRUCTURE]:
        frame,missing,trimmed=charts.displayed(d,fields+['profitable'],.01)
        assert len(frame)+missing+trimmed==len(d)
        fig=charts.cloud(frame,fields)
        points=[t for t in fig.data if t.type=='scatter3d']
        assert sum(len(t.x) for t in points)==len(frame)
        text=''.join(tip for t in points for tip in t.hovertext)
        assert all(k in text for k in frame.accession)
        assert all(np.isfinite(v).all() for t in points for v in (t.x,t.y,t.z))


def test_peer_cohort_and_gap(panel):
    history=panel[panel.cik=='0001706024'].sort_values('period_end')
    target=history.iloc[-1]
    peers,rule=peer_pool(panel,target)
    assert not peers.cik.eq(target.cik).any() and peers.fiscal_year.eq(target.fiscal_year).all()
    assert compare_company(panel,target).rule.eq(rule).all()
    assert compare_company(peers.head(10),target).percentile.isna().all()
    track=charts.cloud(history.iloc[[0,-1]],trajectory=True)
    assert track.data[0].x[1] is None and track.data[0].connectgaps is False
