import numpy as np
from venturelens.models import preprocess_fit,transform,regression_metrics,classification_metrics
from venturelens.panel import task_gate
from fixtures.builders import train_test_features

def test_imputation_fitted_only_train():
    train,test=train_test_features()
    _,state=preprocess_fit(train,['x','z'],impute=True)
    before=state['median'].copy();x=transform(test,state)
    assert state['median']['x']==2 and state['median']==before
    assert x.iloc[1]['x_missing']>0
    assert state['ranges']['x'][1]==3

def test_winsor_bounds_never_fit_test():
    train,test=train_test_features();_,state=preprocess_fit(train.dropna(),['x','z'],winsor=True)
    bounds=state['bounds'].copy();transform(test,state)
    assert state['bounds']==bounds and state['bounds']['x'][1]<4

def test_baseline_metrics_are_unclipped_targets():
    train,test=train_test_features();y=train.dropna().x.to_numpy()
    m=regression_metrics(y,np.log1p(y))
    assert m['usd_mae']<1e-10 and m['log_r2']==1

def test_single_class_auc_is_not_fabricated():
    train,test=train_test_features();y=(train.dropna().x.to_numpy()>0).astype(int)
    m=classification_metrics(y,np.repeat(.5,len(y)))
    assert np.isnan(m['roc_auc'])

def test_bootstrap_uses_frozen_classification_threshold():
    from venturelens.models import bootstrap_ci
    from fixtures.builders import classification_bootstrap_case
    test,model,base=classification_bootstrap_case()
    ci=bootstrap_ci(test,'classification',model,base,iterations=30,threshold=.25)
    row=next(x for x in ci if x['metric']=='f1')
    assert row['threshold']==.25 and row['delta_p025']>0


def test_incompatible_old_model_leaves_readable_empty_comparison(monkeypatch,tmp_path):
    import pandas as pd
    from venturelens.models import compare_previous_model
    from fixtures.builders import incompatible_previous_model
    incompatible_previous_model(tmp_path)
    monkeypatch.setattr('venturelens.models.ARTIFACTS',tmp_path)
    compare_previous_model(pd.DataFrame())
    comparison=pd.read_csv(tmp_path/'model_simplification_comparison.csv')
    assert comparison.empty and 'metric' in comparison.columns
