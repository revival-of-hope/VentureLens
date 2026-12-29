import numpy as np
import pandas as pd
import pytest
from rolling_validation import fold_samples, evaluate, FOLD_YEARS
from venturelens.config import DATA, ARTIFACTS
from venturelens.storage import read_csv, read_json
from venturelens.panel import CORE, task_gate


@pytest.mark.parametrize('year', FOLD_YEARS)
def test_origin_purges_late_and_same_day_labels(year):
    s = read_csv(DATA/'processed/model_samples.csv')
    fold = fold_samples(s, year)
    assert fold[fold.split == 'train'].label_date.lt(pd.Timestamp(year-2, 1, 1)).all()
    assert fold[fold.split == 'validation'].label_date.lt(pd.Timestamp(year, 1, 1)).all()
    assert (fold.split.eq('test') == fold.filing_date.dt.year.eq(year)).all()
    assert (fold.split.eq('future') == (fold.filing_date.dt.year > year)).all()
    for offset in [0, 2]:
        cut = pd.Timestamp(year-offset, 1, 1)
        d = fold[fold.filing_date.lt(cut)].tail(1).copy()
        d['label_date'] = cut
        assert len(d) and fold_samples(d, year).split.eq('purged').all()


def test_each_fold_relearns_preprocessing_and_skips_failed_gates():
    s = read_csv(DATA/'processed/model_samples.csv')
    original = s.copy()
    result = evaluate(s)
    pd.testing.assert_frame_equal(s, original)
    saved = read_json(ARTIFACTS/'rolling_validation.json')
    assert len(result['folds']) == len(FOLD_YEARS)*2
    for f, ref in zip(result['folds'], saved['folds'], strict=True):
        year, task = f['baseline_year'], f['task']
        d = fold_samples(s, year)
        gate, valid = task_gate(d[d.split.isin(['train','validation','test'])], task, CORE)
        assert ref['status'] == f['status']
        metrics = [m for m in result['metrics'] if m['task']==task and m['baseline_year']==year]
        if not gate['passed']:
            assert f['status']=='insufficient' and f['reason'] and not metrics
            continue
        tr = valid[valid.split=='train'][CORE]
        assert metrics and f['status']=='evaluated'
        for k in CORE:
            assert np.isclose(f['preprocessing']['mean'][k],tr[k].mean())
            assert np.isclose(ref['preprocessing']['std'][k],tr[k].std(ddof=0))
        assert f['train_label_max'] < f['validation_start']
        assert f['validation_label_max'] < f['test_start']
