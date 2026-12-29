import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (r2_score, mean_absolute_error, mean_squared_error, median_absolute_error,
    roc_auc_score, average_precision_score, brier_score_loss, accuracy_score, precision_score,
    recall_score, f1_score, confusion_matrix, roc_curve, precision_recall_curve)
from sklearn.calibration import calibration_curve
from .config import ARTIFACTS, SEED
from .storage import write_json, write_csv, read_json
from .panel import task_gate

def regression_metrics(y, log_pred):
    pred=np.maximum(0,np.expm1(np.clip(log_pred,-700,700)))
    return {'log_r2':r2_score(np.log1p(y),log_pred),'usd_mae':mean_absolute_error(y,pred),
            'usd_rmse':np.sqrt(mean_squared_error(y,pred)),'usd_median_ae':median_absolute_error(y,pred)}

def classification_metrics(y,p,threshold=.5):
    label=np.asarray(p)>=threshold
    both=len(np.unique(y))==2
    return {'roc_auc':roc_auc_score(y,p) if both else np.nan,
            'pr_ap':average_precision_score(y,p) if both else np.nan,'brier':brier_score_loss(y,p),
            'accuracy':accuracy_score(y,label),'precision':precision_score(y,label,zero_division=0),
            'recall':recall_score(y,label,zero_division=0),'f1':f1_score(y,label,zero_division=0)}

def preprocess_fit(train,features,impute=False,winsor=False):
    x=train[features].astype(float).copy()
    state={'features':features,'median':{},'bounds':{},'mean':{},'std':{},'indicators':[],'impute':impute}
    if impute:
        state['indicators']=[c for c in features if x[c].isna().any()]
        state['median']={c:float(x[c].median()) for c in features}
        for c in state['indicators']: x[c+'_missing']=x[c].isna().astype(float)
        x[features]=x[features].fillna(state['median'])
    if winsor:
        state['bounds']={c:[float(x[c].quantile(.01)),float(x[c].quantile(.99))] for c in features}
        for c,(lo,hi) in state['bounds'].items(): x[c]=x[c].clip(lo,hi)
    state['columns']=list(x.columns)
    state['mean']=x.mean().to_dict()
    state['std']=x.std(ddof=0).replace(0,1).to_dict()
    state['ranges']={c:[float(train[c].min()),float(train[c].max())] for c in features}
    return transform(train,state),state

def transform(frame,state):
    x=frame[state['features']].astype(float).copy()
    for c in state['indicators']: x[c+'_missing']=x[c].isna().astype(float)
    if state['impute']: x[state['features']]=x[state['features']].fillna(state['median'])
    for c,(lo,hi) in state['bounds'].items(): x[c]=x[c].clip(lo,hi)
    return (x[state['columns']]-pd.Series(state['mean']))/pd.Series(state['std'])

def coefficient_rows(result,task,features,reliable=True):
    ci=np.asarray(result.conf_int())
    beta=np.asarray(result.params)
    names=['intercept']+list(features)
    return [{'task':task,'feature':name,'coefficient':beta[i], 'ci_lower':ci[i,0] if reliable else np.nan,
             'ci_upper':ci[i,1] if reliable else np.nan,'p_value':np.asarray(result.pvalues)[i] if reliable else np.nan,
             'odds_ratio':np.exp(np.clip(beta[i],-700,700)) if task=='classification' else np.nan,
             'or_lower':np.exp(np.clip(ci[i,0],-700,700)) if task=='classification' and reliable else np.nan,
             'or_upper':np.exp(np.clip(ci[i,1],-700,700)) if task=='classification' and reliable else np.nan,
             'scale':'连续变量按训练标准差标准化；截距为训练中心', 'inference_reliable':reliable} for i,name in enumerate(names)]

def bootstrap_ci(test,task,model_pred,base_pred,iterations=200,threshold=.5):
    rng=np.random.default_rng(SEED)
    groups={k:v.index.to_numpy() for k,v in test.reset_index(drop=True).groupby('cik')}
    keys=list(groups); values=[]; skipped=0
    y=test['revenue_target' if task=='regression' else 'profitable_target'].to_numpy()
    for _ in range(iterations):
        ids=np.concatenate([groups[k] for k in rng.choice(keys,len(keys),replace=True)])
        if task=='classification' and len(np.unique(y[ids]))<2: skipped+=1; continue
        if task=='regression':
            a=regression_metrics(y[ids],np.asarray(model_pred)[ids]); b=regression_metrics(y[ids],np.asarray(base_pred)[ids])
        else:
            a=classification_metrics(y[ids],np.asarray(model_pred)[ids],threshold);b=classification_metrics(y[ids],np.asarray(base_pred)[ids],threshold)
        values.append({k:a[k]-b[k] for k in a})
    v=pd.DataFrame(values)
    return [{'task':task,'metric':k,'delta_p025':v[k].quantile(.025),'delta_p975':v[k].quantile(.975),
             'iterations':iterations,'valid_iterations':len(v),'skipped_single_class':skipped,
             'threshold':threshold if task=='classification' else np.nan,
             'interpretation':'模型减基准；误差为负更好，R2/AUC为正更好；CI按公司bootstrap'} for k in v]

def fit_task(samples,task,features,variant='complete_case',impute=False,winsor=False,save=True):
    gate,valid=task_gate(samples,task,features)
    if impute:
        # Targets never imputed; core revenue and age are required for deployment.
        target='revenue_target' if task=='regression' else 'profitable_target'
        valid=samples[samples[target].notna() & samples.log_revenue.notna() & samples.company_age.notna()].copy()
    tr=valid[valid.split=='train'].copy(); va=valid[valid.split=='validation'].copy(); te=valid[valid.split=='test'].copy()
    if min(len(tr),len(va),len(te))==0: raise ValueError('划分为空')
    x,state=preprocess_fit(tr,features,impute,winsor)
    xv,xt=transform(va,state),transform(te,state)
    parameters=len(state['columns'])+1
    if len(tr)<max(150,15*parameters): raise ValueError('训练参数预算不足')
    target='revenue_target' if task=='regression' else 'profitable_target'
    if task=='classification':
        for split,part in [('train',tr),('validation',va),('test',te)]:
            if part[target].value_counts().reindex([0.,1.],fill_value=0).min()<(max(30,10*parameters) if split=='train' else 20):
                raise ValueError(f'{split}分类少数类预算不足')
    cov='cluster' if tr.cik.duplicated().any() else 'HC3'
    kw={'groups':tr.cik.to_numpy()} if cov=='cluster' else {}
    coefficients=[]; curves=[]; diagnostics={}; tuning=[]
    if task=='regression':
        fit=sm.OLS(np.log1p(tr[target]),sm.add_constant(x,has_constant='add')).fit(cov_type=cov,cov_kwds=kw)
        coefficients=coefficient_rows(fit,task,state['columns'])
        predict=lambda z:np.asarray(fit.predict(sm.add_constant(z,has_constant='add')))
        p,pv,pt=predict(x),predict(xv),predict(xt)
        baseline=lambda d:np.log1p(d.baseline_revenue.to_numpy())
        score=regression_metrics
        state.update(coefficients=np.asarray(fit.params).tolist(),smearing=float(np.exp(np.asarray(fit.resid)).mean()),task=task)
        bp=het_breuschpagan(np.asarray(fit.resid),np.asarray(fit.model.exog))
        diagnostics={'covariance':cov,'train_adjusted_r2':fit.rsquared_adj,'bp_lm':bp[0],'bp_pvalue':bp[1],
                     'rank':int(np.linalg.matrix_rank(fit.model.exog)), 'parameters':parameters,
                     'vif':{c:float(variance_inflation_factor(np.asarray(fit.model.exog),i+1)) for i,c in enumerate(state['columns'])},
                     'prediction_scale':'直接expm1为条件几何尺度估计；不作为美元条件均值；UI不展示未经验证预测区间'}
        residual=np.log1p(te[target].to_numpy())-pt
        if save:
            osm,osr=stats.probplot(residual,dist='norm',fit=False)
            write_csv(ARTIFACTS/'qq_data.csv',pd.DataFrame({'theoretical':osm,'residual_quantile':osr}))
    else:
        candidates=[]
        for c in [.1,1.,10.]:
            model=LogisticRegression(C=c,penalty='l2',solver='lbfgs',max_iter=2000,random_state=SEED)
            with warnings.catch_warnings(record=True) as ws:
                warnings.simplefilter('always'); model.fit(x,tr[target])
            brier=brier_score_loss(va[target],model.predict_proba(xv)[:,1])
            tuning.append({'C':c,'validation_brier':brier,'warnings':[str(w.message) for w in ws]})
            candidates.append((brier,c,model))
        _,best_c,model=min(candidates,key=lambda t:(t[0],t[1]))
        p,pv,pt=[model.predict_proba(z)[:,1] for z in [x,xv,xt]]
        # Validation-only threshold; baseline metrics are also saved at 0.5.
        threshold=max(np.linspace(.1,.9,17),key=lambda t:(f1_score(va[target],pv>=t,zero_division=0),-abs(t-.5)))
        state.update(coefficients=[float(model.intercept_[0])]+model.coef_[0].tolist(),task=task,threshold=float(threshold),C=best_c)
        baseline=lambda d:np.repeat(float(tr[target].mean()),len(d))
        score=lambda y,p:classification_metrics(y,p,float(threshold))
        diagnostics={'covariance':cov,'converged':bool(model.n_iter_[0]<2000),'regularization':'L2','validation_tuning':tuning,
                     'threshold':float(threshold),'threshold_rule':'验证集F1，网格0.1–0.9；测试集不调参','inference_note':'正则预测系数不提供普通MLE p值；另拟合GLM用于解释'}
        try:
            with warnings.catch_warnings(record=True) as ws:
                warnings.simplefilter('always')
                glm=sm.GLM(tr[target],sm.add_constant(x,has_constant='add'),family=sm.families.Binomial()).fit(cov_type=cov,cov_kwds=kw)
            reliable=bool(glm.converged) and not any('separat' in str(w.message).lower() for w in ws) and np.isfinite(np.asarray(glm.bse)).all() and np.max(np.abs(glm.params))<30
            diagnostics.update(glm_converged=bool(glm.converged),glm_inference_reliable=reliable,glm_warnings=[str(w.message) for w in ws])
            coefficients=coefficient_rows(glm,task,state['columns'],reliable)
        except Exception as exc: diagnostics['glm_error']=str(exc)
        fpr,tpr,t=roc_curve(te[target],pt)
        curves.extend({'curve':'ROC','x':a,'y':b,'threshold':c} for a,b,c in zip(fpr,tpr,t))
        precision,recall,t=precision_recall_curve(te[target],pt)
        curves.extend({'curve':'PR','x':a,'y':b,'threshold':c} for a,b,c in zip(recall,precision,np.r_[t,np.nan]))
        fraction,mean=calibration_curve(te[target],pt,n_bins=8,strategy='quantile')
        curves.extend({'curve':'校准','x':a,'y':b,'threshold':np.nan} for a,b in zip(mean,fraction))
        diagnostics['confusion_matrix']=confusion_matrix(te[target],pt>=threshold,labels=[0,1]).tolist()
        diagnostics['confusion_matrix_05']=confusion_matrix(te[target],pt>=.5,labels=[0,1]).tolist()
        diagnostics['test_05']=classification_metrics(te[target],pt,.5)
    metrics=[]
    for split,part,pred in [('train',tr,p),('validation',va,pv),('test',te,pt)]:
        for name,pr in [('model',pred),('baseline',baseline(part))]:
            for key,value in score(part[target].to_numpy(),pr).items():
                metrics.append({'task':task,'variant':variant,'split':split,'estimator':name,'metric':key,'value':value,'n':len(part),'companies':part.cik.nunique()})
    if task=='classification':
        known=te.profitable_t.notna()
        if known.any():
            for name,pr in [('current_state_rule',te.loc[known,'profitable_t'].to_numpy()),('model_same_state_subset',pt[known])]:
                for key,value in classification_metrics(te.loc[known,target],pr,float(threshold)).items():
                    metrics.append({'task':task,'variant':variant,'split':'test','estimator':name,'metric':key,'value':value,'n':int(known.sum()),'companies':te.loc[known,'cik'].nunique()})
    predictions=te[['sample_id','cik','accession','label_accession','period_end','label_period','filing_date','label_date',target,'baseline_revenue','profitable_t']].copy()
    predictions['model_prediction']=pt; predictions['baseline_prediction']=baseline(te)
    predictions['task']=task
    if task=='regression': predictions['predicted_usd']=np.maximum(0,np.expm1(pt)); predictions['residual_log']=np.log1p(te[target])-pt
    state['mode']=samples['mode'].iloc[0]; state['training_n']=len(tr)
    overlap=set(tr.cik)&set(te.cik)
    diagnostics['train_test_overlapping_companies']=len(overlap)
    diagnostics['split_ranges']={name:{'n':len(part),'companies':int(part.cik.nunique()),'baseline_min':str(part.filing_date.min()),'baseline_max':str(part.filing_date.max()),'label_max':str(part.label_date.max())} for name,part in [('train',tr),('validation',va),('test',te)]}
    if not save:
        diagnostics['preprocessing'] = {k: state[k] for k in ('mean', 'std', 'ranges')}
    if save:
        write_json(ARTIFACTS/f'{task}_parameters.json',state)
        write_json(ARTIFACTS/f'{task}_diagnostics.json',diagnostics)
        write_csv(ARTIFACTS/f'{task}_predictions.csv',predictions)
        if curves: write_csv(ARTIFACTS/'classification_curves.csv',pd.DataFrame(curves))
    ci=bootstrap_ci(te,task,pt,baseline(te),threshold=state.get('threshold',.5)) if save else []
    return metrics,coefficients,diagnostics,ci

def train(samples,feasibility,extra_sensitivities=None):
    metrics=[]; coefficients=[]; cis=[]; sensitivities=[]
    card={'mode':feasibility.get('mode'),'status':'blocked','tasks':{},'seed':SEED,
          'limits':['仅SEC众筹披露企业，不代表全部初创企业','相关关联不是因果，不预测倒闭/融资/估值','不提供未经验证的个体预测区间','跨年金额为名义USD'],
          'retrospective_notice':'备用方案的prior和recent同时公开，只能解释历史关联，不能实时预测。'}
    if not feasibility.get('passed'):
        card['reason']='可行性闸门未通过；没有训练或生成模型性能。'
        write_json(ARTIFACTS/'model_card.json',card); return card
    for task,gate in feasibility['tasks'].items():
        features=gate['features']
        try:
            m,c,diagnostics,ci=fit_task(samples,task,features)
            metrics.extend(m);coefficients.extend(c);cis.extend(ci)
            card['tasks'][task]={'status':'trained','features':features,'diagnostics_file':task+'_diagnostics.json'}
            # Each sensitivity is independently gated, never changes the frozen main model.
            variants=[
                ('age_0_5',samples[samples.company_age.between(0,5)],{}),
                ('winsor_train_1_99',samples,{'winsor':True}),
                ('train_median_missing_indicators',samples,{'impute':True}),
                ('exclude_small_revenue_base',samples[(samples.baseline_revenue==0)|(samples.baseline_revenue>=1000)],{}),
            ]
            if extra_sensitivities is not None and len(extra_sensitivities):
                variants.extend((name,part,{}) for name,part in extra_sensitivities.groupby('variant'))
            for variant,subset,opts in variants:
                try:
                    g,_=task_gate(subset,task,features)
                    if not g['passed']: raise ValueError(';'.join(g['reasons']))
                    mm,_,_,_=fit_task(subset,task,features,variant=variant,save=False,**opts)
                    metrics.extend(mm);sensitivities.append({'task':task,'variant':variant,'status':'evaluated'})
                except Exception as exc: sensitivities.append({'task':task,'variant':variant,'status':'insufficient_or_failed','reason':str(exc)})
            # Deterministic CIK holdout chosen without labels; no held CIK row used in fitting.
            import hashlib
            held={c for c in samples.cik.unique() if int(hashlib.sha256((str(SEED)+c).encode()).hexdigest()[:8],16)%5==0}
            fresh=samples[(~samples.cik.isin(held)&samples.split.isin(['train','validation'])) | (samples.cik.isin(held)&samples.split.eq('test'))]
            try:
                g,_=task_gate(fresh,task,features)
                if not g['passed']: raise ValueError(';'.join(g['reasons']))
                mm,_,_,_=fit_task(fresh,task,features,variant='unseen_cik_future',save=False)
                metrics.extend(mm);sensitivities.append({'task':task,'variant':'unseen_cik_future','status':'evaluated'})
            except Exception as exc: sensitivities.append({'task':task,'variant':'unseen_cik_future','status':'insufficient_or_failed','reason':str(exc)})
        except Exception as exc:
            import traceback
            card['tasks'][task]={'status':'failed','error':f'{type(exc).__name__}: {exc}','traceback':traceback.format_exc()}
    card['status']='trained' if len(card['tasks'])==2 and all(t['status']=='trained' for t in card['tasks'].values()) else 'partial_or_failed'
    write_csv(ARTIFACTS/'model_metrics.csv',pd.DataFrame(metrics))
    write_csv(ARTIFACTS/'model_coefficients.csv',pd.DataFrame(coefficients))
    write_csv(ARTIFACTS/'metric_bootstrap_ci.csv',pd.DataFrame(cis))
    write_json(ARTIFACTS/'sensitivity_results.json',sensitivities)
    write_json(ARTIFACTS/'model_card.json',card)
    if card['status']=='trained': compare_previous_model(samples)
    return card

def compare_previous_model(samples):
    """Compare frozen old and new parameters on identical held-out IDs."""
    archive=read_json(ARTIFACTS/'previous_model_parameters.json',{})
    rows=[]
    for task,old in archive.get('tasks',{}).items():
        current=read_json(ARTIFACTS/f'{task}_parameters.json')
        if old.get('mode')!=current.get('mode'): continue
        target='revenue_target' if task=='regression' else 'profitable_target'
        fields=list(dict.fromkeys(old['features']+current['features']+[target]))
        test=samples[samples.split.eq('test')].dropna(subset=fields)
        ids=archive.get('test_sample_ids',{}).get(task,[])
        if ids:test=test[test.sample_id.isin(ids)]
        if task=='regression':test=test[test[target]>=0]
        if test.empty:continue
        for name,state in [('previous',old),('simplified',current)]:
            if task=='regression':
                x=transform(test,state)
                linear=state['coefficients'][0]+np.asarray(x)@np.asarray(state['coefficients'][1:])
                scores=regression_metrics(test[target],linear)
            else:
                scores=classification_metrics(test[target],predict_saved(test,state),state['threshold'])
            for metric,value in scores.items():
                rows.append({'task':task,'estimator':name,'metric':metric,'value':value,
                    'n':len(test),'companies':test.cik.nunique(),'features':','.join(state['features']),
                    'threshold':state.get('threshold',np.nan),'source_commit':archive.get('source_commit','')})
    columns=['task','estimator','metric','value','n','companies','features','threshold','source_commit']
    write_csv(ARTIFACTS/'model_simplification_comparison.csv',pd.DataFrame(rows,columns=columns))


def linear_saved(frame,state):
    x=transform(frame,state)
    beta=np.asarray(state['coefficients'])
    return beta[0]+np.asarray(x)@beta[1:]

def predict_saved(frame,state):
    linear=linear_saved(frame,state)
    if state['task']=='regression': return np.maximum(0,np.expm1(np.clip(linear,-700,700)))
    return 1/(1+np.exp(-np.clip(linear,-700,700)))
