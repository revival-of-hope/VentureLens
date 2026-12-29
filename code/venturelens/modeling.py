"""Feature engineering, fitted response surfaces and memory-only scenarios."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from .theme import table, choose, space, canvas, strip, plot, download, rebuild
from .storage import read_json
from .models import transform
from .panel import CORE, task_gate, forecast_eligibility
from .config import FIELDS, FORWARD_SPLIT
from .presentation import money, percent, FEATURE_LABELS, classification_counts
from .exploration import correlations, TASKS
from . import model_surfaces as ms, visuals as v
from .views import render_parameters

SPLITS={'训练集':'train','验证集':'validation','测试集':'test'}
LABELS={'log_revenue':'log1p 营收','log_assets':'log1p 资产','profitable_t':'本期盈利'}
TITLES={'regression':'OLS 营收估计','classification':'L2 盈利概率'}


def annotated(samples, panel):
    names=panel[['cik','period_end','name']]
    return samples.merge(names,on=['cik','period_end'],how='left',validate='many_to_one')


def task_rows(samples,task):
    gate,d=task_gate(samples,task,CORE)
    return d[d.split.isin(SPLITS.values())] if gate['passed'] else d.iloc[:0]


def formula(state):
    reg=state['task']=='regression'
    label='log(1+下期营收)' if reg else 'logit(P)'
    b=state['coefficients']
    st.markdown(f'**{label}**  =  {b[0]:.5f}  {b[1]:+.5f} × 营收标准值  {b[2]:+.5f} × 资产标准值  {b[3]:+.5f} × 盈利标准值')
    st.caption('营收、资产先取 ln(1+x)。三项均用本模型的训练均值与总体标准差换算。'+
        ('OLS 展示拟合部分，观测值还包含残差。美元值取 max(0, expm1(拟合值))，反映条件几何尺度。' if reg
         else 'P = 1 / (1 + exp(−logit(P)))。此处是正则化预测参数，推断另用 GLM。'))


def engineering(samples,states,folder):
    task=TASKS[choose('feature_model',list(TASKS))]
    state=states[task]
    train=task_rows(samples,task).query("split=='train'")
    original=samples[samples.split=='train']
    z=transform(train,state)
    st.markdown('**首次有效年报　→　隔离异常与缺失　→　金额取对数　→　训练集标准化　→　模型输入　→　下一财年**')
    st.caption(f'训练窗口 {len(original)} 条 · 本任务完整案例 {len(train)} 条 · {train.cik.nunique()} 家。缺失目标直接排除。正净利润记 1，亏损或持平记 0。')
    st.subheader('训练窗口的特征覆盖')
    df=pd.DataFrame({'特征':[LABELS[k] for k in CORE],'有效 N':original[CORE].count().tolist(),
                     '覆盖率':[percent(original[k].notna().mean()) for k in CORE],
                     '训练均值':[state['mean'][k] for k in CORE],'训练标准差':[state['std'][k] for k in CORE]})
    st.dataframe(df,hide_index=True,width='stretch')
    with st.expander('逐步核对一条真实训练记录'):
        idx=st.selectbox('选择训练样本',train.index.tolist(),
                         format_func=lambda i:f'{train.at[i,"cik"]} · {train.at[i,"period_end"]} · {train.at[i,"accession"]}')
        row=train.loc[idx]
        obs=ms.model_points(train.loc[[idx]],state).iloc[0]
        fields=pd.DataFrame({'原始输入':['营收 USD','总资产 USD','正净利润标记'],
            '数值':[row.baseline_revenue,np.expm1(row.log_assets),row.profitable_t],
            '变换后':row[CORE].astype(float).tolist(),'标准化后':z.loc[idx,CORE].tolist(),
            '系数':state['coefficients'][1:]})
        fields['对线性部分的贡献']=fields['系数']*fields['标准化后']
        st.dataframe(fields,hide_index=True,width='stretch')
        prediction=money(obs.prediction) if task=='regression' else percent(obs.prediction)
        actual=money(obs.revenue_target) if task=='regression' else ('盈利' if obs.profitable_target else '未盈利')
        st.caption(f'基线披露 {row.filing_date}，截距 {state["coefficients"][0]:.4f} 加三项贡献得 {obs.linear:.4f}。'
                   f'训练内估计 {prediction}，{row.label_date} 披露的后续实际结果为{actual}。')
    feature=st.selectbox('查看变换',CORE,format_func=LABELS.get)
    if feature!='profitable_t':
        a,b=st.columns(2)
        s=train[feature]
        raw=np.expm1(s)
        for col,data,label,unit in [(a,raw,'原始分布','USD'),(b,s,'对数变换','ln(1+x)')]:
            with col:
                st.subheader(label)
                fig=go.Figure(go.Histogram(x=data,nbinsx=32,marker_color=v.BLUE if col is a else v.TEAL))
                plot(v.finish(fig,255).update_xaxes(title=unit).update_yaxes(title='记录数'),feature+unit)
                st.caption(f'N={len(data)}，P50 {data.median():,.2f}，P99 {data.quantile(.99):,.2f}。')
        st.caption(f'原值为零的 {raw.eq(0).sum()} 条仍映射为零。对数压缩长尾，便于同时观察小额和大额经营记录。')
    fig=go.Figure()
    for label,x in [('标准化前',train[feature]),('标准化后',z[feature])]:
        fig.add_box(x=x,name=label,showlegend=False)
    plot(v.finish(fig,230).update_xaxes(title=LABELS[feature]+' · 原特征与标准值'),'standard')
    st.caption(f'换算后均值 {z[feature].mean():.3f}，标准差 {z[feature].std(ddof=0):.3f}。统一尺度使 L2 惩罚可比较，系数对应增加一个训练标准差。')
    left,right=st.columns(2)
    with left:
        st.subheader('训练特征相关性')
        correlations(train,CORE,LABELS,'feature_corr')
    with right:
        st.subheader('OLS 多重共线性')
        diag=read_json(folder/'regression_diagnostics.json',{})
        vif=diag.get('vif',{})
        if vif:
            fig=go.Figure(go.Bar(y=[LABELS[k] for k in vif],x=list(vif.values()),orientation='h',texttemplate='%{x:.3f}'))
            plot(v.finish(fig,300).update_xaxes(title='方差膨胀因子 VIF'),'vif')
            st.caption(f'OLS 训练集 N={states["regression"]["training_n"]}，最大 VIF {max(vif.values()):.2f}，秩 {diag["rank"]}/{diag["parameters"]}。数值越高，系数可能越不稳定。')
    formula(state)


def decision_counts(d,threshold,key):
    counts=classification_counts(d.observed,d.prediction,threshold)
    n,tp,fp,fn=[counts[k] for k in ['n','identified','false_positive','missed']]
    tn=n-tp-fn-fp
    pred=tp+fp
    strip(key,[('判为盈利',f'{pred} / {n} 条'),('Accuracy',percent((tp+tn)/n)),
        ('Precision',percent(tp/pred if pred else 0)),('Recall',percent(tp/(tp+fn) if tp+fn else 0)),
        ('F1',f'{2*tp/(2*tp+fp+fn):.3f}' if 2*tp+fp+fn else '0')])
    a,b=st.columns([1,1.4])
    with a:
        plot(v.confusion_chart([[tn,fp],[fn,tp]]),key+'_matrix')
    b.write(f'判为盈利的记录来自 {d.loc[d.prediction>=threshold,"cik"].nunique()} 家企业。正确识别 {tp} 条，误报 {fp} 条，漏判 {fn} 条。')
    b.caption('随阈值更新，仅用于演示。分母为零的精确率、召回率与 F1 记 0。正式阈值由验证集确定，始终保留。')


def surfaces(samples,state,folder):
    task=state['task']
    reg=task=='regression'
    d=task_rows(samples,task)
    tr=d[d.split=='train']
    left,right=space(task)
    with right:
        split=st.selectbox('真实观测',list(SPLITS),index=0,key=task+'_split')
        option=st.selectbox('本期盈利条件',['两个曲面','本期未盈利','本期盈利'],key=task+'_condition')
        conditions={'两个曲面':[0,1],'本期未盈利':[0],'本期盈利':[1]}[option]
        spatial=choose(task+'_dim',['三维曲面','二维投影'])=='三维曲面'
        dollars=reg and choose('unit',['对数尺度','美元尺度'])=='美元尺度'
        residuals=reg and spatial and st.toggle('显示残差线',key='resid')
        threshold=None
        if not reg:
            threshold=st.slider('演示阈值',0.,1.,float(state['threshold']),.01,key='demo_threshold')
            st.caption(f'验证集固定值 {state["threshold"]:.2f}，只对当前观测演示。')
        opacity=st.slider('曲面不透明度',.15,.85,.50,.05,key=task+'_alpha') if spatial else .5
        sub=d[(d.split==SPLITS[split])&d.profitable_t.isin(conditions)]
        points=ms.model_points(sub,state,dollars)
        focus=None
        if len(points):
            names={r.sample_id:f'{r.name} · {r.cik} · {r.period_end}' for r in points.itertuples()}
            selected=st.selectbox('定位预测点',list(names),index=None,format_func=names.get,
                placeholder='企业名称或 CIK',key=task+'_pick')
            if selected in names:
                focus=points[points.sample_id==selected]
                r=focus.iloc[0]
                st.write(f'申报 {r.filing_date} → 标签 {r.label_date}')
                if reg:
                    st.write(f'实际 {money(r.revenue_target)} · 预测 {money(r.prediction)} · 绝对误差 {money(r.abs_error)} · log 残差 {r.residual_log:+.3f}')
                else:
                    st.write(f'预测 {percent(r.prediction)}，实际{"盈利" if r.observed else "未盈利"}。')
                if ms.support(tr,focus,state,r.profitable_t)[0]<5:
                    st.warning('该输入组合附近训练记录少于 5 条。')
            download(points,task+'_observations','下载观测与预测')
    with left:
        purpose={'训练集':'拟合参数','验证集':'检查表现与选择分类设置','测试集':'最终留出检验'}[split]
        st.subheader(TITLES[task]+'　·　'+split)
        period=f'基线披露 {points.filing_date.min()} 至 {points.filing_date.max()}' if len(points) else '本条件暂无观测'
        st.caption(f'{purpose}　/　当前 {len(points)} 条　/　{points.cik.nunique()} 家　/　{period}')
        fig,absent=ms.response_figure(state,tr[CORE],points,conditions,threshold,dollars,residuals,focus,spatial,opacity)
        canvas(fig,task+str(spatial)+str(dollars),spatial)
        if absent:
            st.info('、'.join(absent)+'在当前范围内与阈值平面无交线。')
        if reg:
            st.caption('蓝色为本期未盈利，青绿为本期盈利。点是实际下期营收，残差线接到各自条件下的估计值。' if spatial else '等高线表示同一条件估计值，散点为本期输入。')
        else:
            st.caption('观测点位于 0 或 1。橙色水平面是阈值，深色线是与响应面的交线。蓝系为本期未盈利，青绿系为本期盈利，同色系内越深概率越高。' if spatial else '等高线表示概率，深色粗线为决策边界。坐标为本期对数营收与对数资产。')
        if spatial:
            st.caption('灰蓝或灰绿区域表示同一盈利条件下，两个标准化金额在半径 0.6 内的训练记录少于 5 条。网格仅表示模型响应。')
    if len(points):
        if reg:
            st.write(f'当前观测美元绝对误差中位数 {money(points.abs_error.median())}。{points.residual_log.gt(0).sum()} 条实际值高于拟合值。')
        else:
            decision_counts(points,threshold,'demo')
    else:
        st.info('该条件没有可用观测。')
    formula(state)
    with st.expander('系数、区间与统计解释'):
        render_parameters(task,folder)
        if not reg:
            st.caption('上述 OR 与区间来自解释用的非惩罚 GLM。')
        coef=table(folder/'model_coefficients.csv')
        if len(coef):
            st.dataframe(coef[coef.task==task],hide_index=True)


def scenario_base(data,folder,panel):
    """Use original first-version net income, never latest revised values."""
    first=table(folder/'asof_features.csv')
    raw=table(data/'source/form_c_disclosure.csv')
    if first.empty or raw.empty:
        return pd.DataFrame()
    first=first[first.company_age.between(0,10)&~first.same_day_version_ambiguity].dropna(subset=CORE)
    delay=(pd.to_datetime(first.filing_date)-pd.to_datetime(first.period_end)).dt.days
    first=first[delay.between(0,329)].copy()
    values=raw.set_index('ACCESSION_NUMBER')
    for k in ['net_income','assets','revenue']:
        first[k]=pd.to_numeric(first.accession.map(values[FIELDS[k][0]]),errors='coerce')
    valid=np.isfinite(first[['net_income','assets','revenue']]).all(axis=1)
    valid &= (first.net_income.gt(0)==first.profitable_t)&(first.assets>=0)&(first.revenue>=0)
    return annotated(first[valid],panel).sort_values('period_end',ascending=False)


def lab(samples,states,panel,data,folder):
    bases=scenario_base(data,folder,panel)
    if bases.empty:
        st.info('首次披露资料不足，暂时无法加载实验。')
        return
    names=bases.drop_duplicates('cik').set_index('cik').name.to_dict()
    companies=sorted(names,key=lambda k:str(names[k]))
    a,b=st.columns([3,1])
    cik=a.selectbox('加载真实企业',companies,index=companies.index('0001706024') if '0001706024' in companies else 0,
                    format_func=lambda k:f'{names[k]} · {k}',key='lab_cik')
    reports=bases[bases.cik==cik]
    period=b.selectbox('基线财年',reports.period_end.tolist(),key='lab_period')
    base=reports[reports.period_end==period].iloc[0]
    actual=samples[samples.accession==base.accession]
    if not forecast_eligibility(base,actual.label_period.iloc[0] if len(actual) else None)[0]:
        st.info('后续期末在披露前，停止估计。')
        return
    st.caption(f'首次有效披露 {base.filing_date} · {base.accession} · 期末年龄 {base.company_age:.1f} 年。仅在本页模拟，条件变化无法证明因果。')
    if base.filing_date < FORWARD_SPLIT['test_start']:
        st.caption('基线早于正式测试窗口。当前结果为冻结模型对历史输入的演示。')
    originals=[float(base[k]) for k in ['revenue','assets','net_income']]
    keys=['scenario_rev','scenario_assets','scenario_profit']
    reset=st.button('恢复企业原始数据')
    if reset or st.session_state.get('lab_source')!=base.accession:
        for k in keys:
            st.session_state.pop(k,None)
        st.session_state['lab_source']=base.accession
    inputs=[col.number_input(title,value=x,min_value=None if i==2 else 0.,key=keys[i],format='%.2f')
            for i,(col,title,x) in enumerate(zip(st.columns(3),['本期营收 · USD','总资产 · USD','净利润 · USD'],originals))]
    try:
        scenarios=pd.DataFrame([ms.scenario(*originals),ms.scenario(*inputs)])
    except ValueError as exc:
        st.info(str(exc))
        return
    scenarios['name']=['原始','情景']
    st.caption('情景状态为'+ms.CONDITION[scenarios.profitable_t.iloc[1]]+'。净利润仅通过是否大于零影响模型。')
    results={}
    for col,(task,state) in zip(st.columns(2),states.items()):
        p=ms.model_points(scenarios,state)
        results[task]=p
        old,new=p.prediction
        if task=='regression':
            col.metric('下一财年营收估计',money(new),f'{new-old:+,.2f} USD',delta_color='off')
        else:
            col.metric('下一财年盈利概率',percent(new),f'{100*(new-old):+.2f} 个百分点',delta_color='off')
        col.caption('原始估计 '+(money(old) if task=='regression' else percent(old)))
    task=TASKS[choose('lab_chart',list(TASKS))]
    state=states[task]
    tr=task_rows(samples,task).query("split=='train'")[CORE]
    p=results[task]
    bounds=state['ranges']
    st.caption('训练范围　'+'　·　'.join(name+' '+money(np.expm1(bounds[k][0]))+' 至 '+money(np.expm1(bounds[k][1])) for name,k in zip(['营收','资产'],ms.XY)))
    for i,r in p.iterrows():
        if any(not lo<=r[k]<=hi for k,(lo,hi) in bounds.items()):
            st.warning(r['name']+'输入超出训练范围，属模型外推。')
        elif ms.support(tr,p.iloc[[i]],state,r.profitable_t)[0]<5:
            st.warning(r['name']+'附近同状态训练记录少于 5 条，解释需谨慎。')
    spatial=choose('lab_dim',['三维曲面','二维投影'])=='三维曲面'
    fig,_=ms.response_figure(state,tr,p.iloc[:0],sorted(p.profitable_t.unique()),focus=p,spatial=spatial)
    canvas(fig,'lab_'+task+str(spatial),spatial)
    st.caption('紫点为原始估计，橙点为情景估计。输入相同则重合，连线仅标记两端位置。灰色区域训练覆盖稀疏。营收按条件几何尺度换算，未估计个体区间。')
    formula(state)
    z=transform(scenarios,state)
    st.dataframe(z.rename(columns=LABELS).assign(输入=['原始','情景'],线性部分=p.linear,条件估计=p.prediction),hide_index=True,width='stretch')
    beta=state['coefficients']
    expr=f'{beta[0]:.5f} '+ ' '.join(f'{b:+.5f} × ({x:.5f})' for b,x in zip(beta[1:],z.iloc[1]))
    st.code(expr+f' = {p.linear.iloc[1]:.5f}',language=None)


def render_modeling(panel,data,folder):
    samples=table(data/'processed/model_samples.csv')
    states={t:read_json(folder/f'{t}_parameters.json',{}) for t in TITLES}
    if samples.empty or not all(s.get('features')==CORE and s.get('mode')=='forward' for s in states.values()):
        st.info('前瞻模型或配对数据暂缺，无法构建条件曲面。')
        rebuild()
        return
    page=choose('model_page',['特征工程','OLS 回归曲面','Logistic 概率曲面','模型实验室'],default='OLS 回归曲面')
    if page=='特征工程':
        engineering(samples,states,folder)
    elif page=='模型实验室':
        lab(samples,states,panel,data,folder)
    else:
        task='regression' if page.startswith('OLS') else 'classification'
        surfaces(annotated(samples,panel),states[task],folder)
