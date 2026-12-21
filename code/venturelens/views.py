"""先看一家企业，再看两个模型的实际表现。"""
import pandas as pd
import streamlit as st
from .config import FREEZE_DATE
from .storage import read_csv, read_json
from .models import predict_saved
from .panel import forecast_eligibility
from .presentation import money, percent, match_baselines, main_metrics, metric_value, company_summary, classification_counts
from . import visuals as v


def artifact_csv(folder, name):
    path=folder/name
    if not path.exists() or path.stat().st_size<5:return pd.DataFrame()
    try:return read_csv(path)
    except pd.errors.EmptyDataError:return pd.DataFrame()


def plot(fig, key):
    st.plotly_chart(fig,width='stretch',key=key,config={'displayModeBar':False,'scrollZoom':False})


def render_company(panel, data_dir, artifacts):
    eligible=panel[panel.company_age.between(0,10)].copy()
    if eligible.empty:
        st.info('暂时没有成立十年以内的企业资料。');return
    names=eligible.sort_values('period_end').drop_duplicates('cik',keep='last').set_index('cik')['name'].to_dict()
    companies=sorted(names,key=lambda cik:(str(names[cik]),cik))
    default=companies.index('0001706024') if '0001706024' in companies else 0
    a,b=st.columns([3,1])
    with a:
        cik=st.selectbox('选择企业',companies,index=default,
                         format_func=lambda c:f'{names[c]}（{c}）',key='company')
    history=panel[panel.cik==cik].sort_values('period_end')
    choices=eligible[eligible.cik==cik].sort_values('period_end',ascending=False)
    periods=choices.period_end.tolist()
    complete=[p for p in periods if int(str(p)[:4])<int(FREEZE_DATE[:4])]
    default_period=complete[0] if complete else periods[0]
    with b:
        period=st.selectbox('查看财年',periods,index=periods.index(default_period),
                           format_func=lambda p:str(p)[:10],key='company_period')
    target=choices[choices.period_end==period].iloc[0]
    context=(cik,str(period))
    if st.session_state.get('active_report')!=context:
        st.session_state.pop('estimate_for',None)
        st.session_state['active_report']=context
    st.sidebar.divider()
    st.sidebar.markdown('**当前查看**')
    st.sidebar.caption(f'{str(target["name"]).strip()} · {str(period)[:10]}')
    st.sidebar.markdown('**本页读法**')
    st.sidebar.caption('① 看四个实际指标')
    st.sidebar.caption('② 看历年趋势')
    st.sidebar.caption('③ 点右侧按钮看估计')
    st.sidebar.markdown('**数据快照**')
    st.sidebar.caption('31 个季度 · 2,568 家初创企业')
    st.sidebar.caption('测试集 226 条 / 219 家企业')
    st.subheader(str(target['name']))
    st.caption('以下为所选财年年报中已披露的实际数据。')
    st.write(company_summary(target))
    with st.container(key='company_metrics'):
        a,b,c,d=st.columns(4)
        with a:
            st.metric('年营收',money(target.revenue_usd));st.caption('这一年卖出了多少钱')
        with b:
            st.metric('净利润',money(target.net_income_recent));st.caption('赚了或亏了多少钱')
        with c:
            if pd.notna(target.revenue_growth):growth=percent(target.revenue_growth,signed=True)
            elif pd.notna(target.revenue_prior) and target.revenue_prior==0:
                growth='新增营收' if target.revenue_usd>0 else ('持续为零' if target.revenue_usd==0 else '暂缺')
            else:growth='暂缺'
            st.metric('营收同比',growth);st.caption('收入相比上一年的变化')
        with d:
            st.metric('总资产',money(target.assets_recent));st.caption('财年末拥有多少资产')
    retrospective=read_json(artifacts/'model_card.json',{}).get('mode')=='retrospective'
    st.subheader('历年实际营收与净利润')
    left,right=st.columns([1.55,1])
    with left:
        plot(v.company_history(history,'收入与利润'),'company_history')
        valid=int(history[['revenue_usd','net_income_recent']].notna().all(axis=1).sum())
        missing=1-valid/len(history)
        lo=int(history.fiscal_year.min());hi=int(history.fiscal_year.max())
        st.caption(f'{lo}–{hi} 财年，已披露 {len(history)} 期，其中 {valid} 期收入和利润齐全，暂缺 {missing:.0%}。金额为名义美元，来源 SEC。')
    with right:
        with st.container(border=True,key='estimate_panel'):
            st.subheader('本期历史估计' if retrospective else '下一财年模型估计')
            st.caption('用本期营收、总资产和是否盈利得到条件估计。')
            if st.button('查看本期历史估计' if retrospective else '查看模型对下一财年的估计',key='show_estimate'):
                st.session_state['estimate_for']=(cik,str(period))
            if st.session_state.get('estimate_for')==(cik,str(period)):
                render_estimate(target,data_dir,artifacts,compact=True)
            else:
                st.caption('点击按钮后显示估计结果；估计仅供条件参考。')
    st.write('')
    a,b=st.columns(2)
    a.link_button('阅读这份年报',target.filing_url)
    b.download_button('下载企业财务记录',history.to_csv(index=False).encode('utf-8-sig'),
                      file_name=f'company_{cik}.csv',mime='text/csv')


def render_estimate(target, data_dir, artifacts, compact=False):
    card=read_json(artifacts/'model_card.json',{})
    if card.get('status')!='trained':
        st.info('模型资料准备中，可先查看已披露的经营情况。');return
    retrospective=card.get('mode')=='retrospective'
    path=data_dir/'processed'/'model_samples.csv' if retrospective else artifacts/'asof_features.csv'
    if not path.exists():st.info('这份年报的估计资料暂缺。');return
    row=match_baselines(read_csv(path),pd.DataFrame([target]))
    if row.empty:st.info('这份年报的估计资料暂缺。请选择其他财年。');return
    base=row.iloc[0]
    observation_path=data_dir/'processed'/'model_samples.csv'
    if not observation_path.exists():
        st.info('后续观察期资料暂缺，请重新运行 prepare 和 train 命令。');return
    observed=read_csv(observation_path)
    observed=observed[(observed.cik==target.cik)&(pd.to_datetime(observed.period_end)==pd.Timestamp(base.period_end))]
    label_period=observed.iloc[0].label_period if len(observed) else None
    if not retrospective and not forecast_eligibility(base,label_period)[0]:
        st.info('这份年报披露较晚，请选择更早披露的财年查看估计。');return
    states={task:read_json(artifacts/f'{task}_parameters.json',{}) for task in ['regression','classification']}
    if not all(states.values()):
        st.info('模型参数资料暂缺，请重新运行 train 命令。');return
    required=list(dict.fromkeys(c for state in states.values() for c in state.get('features',[])))
    if not required or pd.isna(base.company_age) or row[required].isna().any(axis=None):
        st.info('估计需要营收、总资产和净利润齐全。当前年报有资料暂缺，请选择其他财年。');return
    title='模型估计：本报告财年的历史结果' if retrospective else '模型估计：下一财年的营收与盈利概率'
    if not compact:
        st.subheader(title)
    st.caption(f'估计依据：财年截至 {str(base.period_end)[:10]}，首次披露于 {str(base.filing_date)[:10]}。')
    if base.accession!=target.accession:
        st.caption('这份年报有修订。上方展示修订后的财务，估计采用首次披露的营收、资产和盈利状态。')
    if retrospective:st.caption('使用同一报告内的上一年财务，两期数据同时披露。')
    labels=[('regression','估计营收'),('classification','盈利概率')] if compact else [('regression','模型估计的营收'),('classification','模型估计的盈利概率')]
    a,b=st.columns(2)
    for (task,label),column in zip(labels,[a,b]):
        state=states[task]
        if not state:continue
        value=float(predict_saved(row,state)[0])
        column.metric(label,money(value) if task=='regression' else percent(value))
        column.caption('多元线性回归' if task=='regression' else '逻辑回归')
    if len(observed):
        actual=observed.iloc[0]
        profit='已实现盈利' if actual.profitable_target==1 else ('亏损或持平' if actual.profitable_target==0 else '净利润暂缺')
        st.write(f'已有后续记录：{str(actual.label_period)[:10]} 财年实际营收 {money(actual.revenue_target)}，{profit}。')
    outside=[]
    for state in states.values():
        for c,(lo,hi) in state.get('ranges',{}).items():
            if base[c]<lo or base[c]>hi:outside.append(c)
    if outside:st.caption('这家企业的部分经营数值超出模型训练时见过的范围，估计的参考性较弱。')
    st.caption('营收由对数模型换算为美元。“看模型效果”展示两个模型在测试集上的误差与判断结果。')


def _comparison_value(rows, estimator, metric):
    hit=rows[(rows.estimator==estimator)&(rows.metric==metric)]
    return float(hit.value.iloc[0]) if len(hit) else None


def render_optimization(task, artifacts):
    rows=artifact_csv(artifacts,'model_simplification_comparison.csv')
    if rows.empty:
        st.info('优化对照资料暂缺。');return
    rows=rows[rows.task==task]
    if rows.empty:
        st.info('优化对照资料暂缺。');return
    n=int(rows.n.iloc[0]);companies=int(rows.companies.iloc[0])
    st.markdown('#### 优化过程')
    st.markdown('**5 项特征 → 3 项特征**，固定时间边界，只比较共同可评估记录。')
    if task=='regression':
        prev_mae=_comparison_value(rows,'previous','usd_mae')
        new_mae=_comparison_value(rows,'simplified','usd_mae')
        prev_r2=_comparison_value(rows,'previous','log_r2')
        new_r2=_comparison_value(rows,'simplified','log_r2')
        if None not in (prev_mae,new_mae,prev_r2,new_r2):
            st.write(f'共同测试 {n} 条 / {companies} 家企业：美元 MAE {money(prev_mae)} → {money(new_mae)}；log R² {prev_r2:.3f} → {new_r2:.3f}。')
        st.caption('测试集只做最终评估；本轮同时调整特征组成与样本覆盖，后续仍需新样本检验。')
        st.caption('精简后 log 尺度拟合改善；当前完整测试集的美元 MAE 仍高于持平基准。')
    else:
        prev_auc=_comparison_value(rows,'previous','roc_auc')
        new_auc=_comparison_value(rows,'simplified','roc_auc')
        prev_brier=_comparison_value(rows,'previous','brier')
        new_brier=_comparison_value(rows,'simplified','brier')
        if None not in (prev_auc,new_auc,prev_brier,new_brier):
            st.write(f'共同测试 {n} 条 / {companies} 家企业：AUC {prev_auc:.3f} → {new_auc:.3f}；Brier {prev_brier:.3f} → {new_brier:.3f}。')
        diagnostics=read_json(artifacts/'classification_diagnostics.json',{})
        threshold=diagnostics.get('threshold')
        params=read_json(artifacts/'classification_parameters.json',{})
        c_value=params.get('C')
        if isinstance(c_value,(int,float)) and isinstance(threshold,(int,float)):
            st.caption(f'验证集选择 C={c_value:g}，阈值={threshold:.2f}；测试集只做最终评估。')
        st.caption('当前阈值下，混淆计数与沿用本期盈利状态相同；改善主要在概率排序与 Brier。')


def render_parameters(task, artifacts):
    coefficients=artifact_csv(artifacts,'model_coefficients.csv')
    params=read_json(artifacts/f'{task}_parameters.json',{})
    if coefficients.empty or not params:
        st.info('参数资料暂缺。');return
    coefficients=coefficients[(coefficients.task==task)&
        coefficients.inference_reliable.astype(str).str.lower().eq('true')]
    st.markdown('#### 参数解读')
    if task=='regression':
        row=coefficients[coefficients.feature=='log_revenue']
        scale=params.get('std',{}).get('log_revenue')
        if len(row) and scale:
            raw=float(row.coefficient.iloc[0])/scale
            low=float(row.ci_lower.iloc[0])/scale
            high=float(row.ci_upper.iloc[0])/scale
            st.markdown(f'**本期营收**每增加 1 个 log 单位，后续年度 log(1+营收) 平均高 **{raw:.3f}**（95% CI {low:.3f}–{high:.3f}）。')
        st.caption('连续输入按训练标准差标准化后拟合，这里换算回原始 log 单位；系数表示条件关联。')
        st.caption('资产与盈利状态的系数区间跨零，当前样本下关联不确定。')
    else:
        row=coefficients[coefficients.feature=='profitable_t']
        scale=params.get('std',{}).get('profitable_t')
        if len(row) and scale:
            odds=float(row.odds_ratio.iloc[0])**(1.0/scale)
            low=float(row.or_lower.iloc[0])**(1.0/scale)
            high=float(row.or_upper.iloc[0])**(1.0/scale)
            st.markdown(f'**本期盈利状态 0→1**：后续年度盈利的条件优势比 OR **{odds:.2f}**（95% CI {low:.2f}–{high:.2f}）。')
        st.caption('OR 表示优势比，和概率变化的含义不同；这里只解释条件关联。')
        st.caption('营收与资产作为控制变量进入模型。')


def _rolling_value(data, task, year, estimator, metric):
    hits=[m['value'] for m in data.get('metrics',[]) if m.get('task')==task and
          m.get('target_year')==year and m.get('estimator')==estimator and m.get('metric')==metric]
    return float(hits[0]) if hits else float('nan')


def render_rolling(task, artifacts):
    data=read_json(artifacts/'rolling_validation.json',{})
    summary=data.get('summary',{}).get(task,{})
    folds=summary.get('folds',[])
    if not folds:
        st.info('滚动验证资料暂缺。');return
    st.markdown('#### 滚动时间验证')
    st.caption('按目标披露年份扩展窗口：训练 y-2 及更早，验证 y-1，测试 y；每个折重新拟合。')
    if task=='regression':
        c1,c2=st.columns(2)
        c1.metric('平均 log R²（模型）',f"{summary.get('model_log_r2_mean',float('nan')):.3f}")
        c1.caption(f"沿用本期营收 {summary.get('baseline_log_r2_mean',float('nan')):.3f}")
        c2.metric('平均 USD MAE（模型）',money(summary.get('model_usd_mae_mean')))
        c2.caption(f"沿用本期营收 {money(summary.get('baseline_usd_mae_mean'))}")
        table=['| 目标年 | log R² 模型 | log R² 基准 | USD MAE 模型 | USD MAE 基准 |',
               '| ---: | ---: | ---: | ---: | ---: |']
        for year in folds:
            table.append(f"| {year} | {_rolling_value(data,'regression',year,'model','log_r2'):.3f} | "
                         f"{_rolling_value(data,'regression',year,'baseline','log_r2'):.3f} | "
                         f"{_rolling_value(data,'regression',year,'model','usd_mae'):,.0f} | "
                         f"{_rolling_value(data,'regression',year,'baseline','usd_mae'):,.0f} |")
        st.markdown('\n'.join(table))
        st.caption('三个折中模型 log R² 均高于基准，USD MAE 均高于基准；与主测试集结论一致。2022 折因训练样本预算不足未纳入。')
    else:
        c1,c2=st.columns(2)
        c1.metric('平均 AUC（模型）',f"{summary.get('model_roc_auc_mean',float('nan')):.3f}")
        c1.caption(f"沿用本期状态 {summary.get('current_state_rule_roc_auc_mean',float('nan')):.3f}")
        c2.metric('平均 Brier（模型）',f"{summary.get('model_brier_mean',float('nan')):.3f}")
        c2.caption(f"沿用本期状态 {summary.get('current_state_rule_brier_mean',float('nan')):.3f}；"
                   f"常数基准 {summary.get('baseline_brier_mean',float('nan')):.3f}")
        table=['| 目标年 | AUC 模型 | AUC 规则 | Brier 模型 | Brier 规则 |',
               '| ---: | ---: | ---: | ---: | ---: |']
        for year in folds:
            table.append(f"| {year} | {_rolling_value(data,'classification',year,'model','roc_auc'):.3f} | "
                         f"{_rolling_value(data,'classification',year,'current_state_rule','roc_auc'):.3f} | "
                         f"{_rolling_value(data,'classification',year,'model','brier'):.3f} | "
                         f"{_rolling_value(data,'classification',year,'current_state_rule','brier'):.3f} |")
        st.markdown('\n'.join(table))
        st.caption('2024、2025 两折可评估；2023 折因训练少数类不足未纳入。Brier 两折均优于规则；AUC 2024 更高、2025 略低。')


def render_models(artifacts):
    card=read_json(artifacts/'model_card.json',{})
    if card.get('status')!='trained':st.info('模型资料准备中。');return
    retrospective=card.get('mode')=='retrospective'
    if retrospective:st.info('当前为报告内两期财务的历史关联分析，企业页提供历史估计。')
    choice=st.radio('选择模型',['营收估计','盈利判断'],horizontal=True,key='model_task',label_visibility='collapsed')
    task='regression' if choice=='营收估计' else 'classification'
    st.subheader('多元线性回归' if task=='regression' else '逻辑回归')
    if retrospective:
        description=('根据报告内上期营收、总资产和是否盈利，估计本期营收。' if task=='regression' else
                     '根据报告内上期营收、总资产和是否盈利，解释本期盈利状态。')
    else:
        description=('根据本期营收、总资产和是否盈利，估计下一财年的营收。' if task=='regression' else
                     '根据本期营收、总资产和是否盈利，判断下一财年能否盈利。')
    st.write(description)
    main=main_metrics(artifact_csv(artifacts,'model_metrics.csv'),task)
    predictions=artifact_csv(artifacts,f'{task}_predictions.csv')
    if main.empty or predictions.empty:
        st.info('这个模型的测试记录暂缺，请重新运行 train 命令。');return
    n=int(main.n.iloc[0]);companies=int(main.companies.iloc[0])
    diagnostic=read_json(artifacts/f'{task}_diagnostics.json',{})
    ranges=diagnostic.get('split_ranges',{})
    train_n=ranges.get('train',{}).get('n','资料暂缺')
    validation_n=ranges.get('validation',{}).get('n','资料暂缺')
    st.markdown(f'**以下为测试集结果：{n} 条记录，来自 {companies} 家企业。**')
    st.caption(f'训练集 {train_n} 条用于学习规律，验证集 {validation_n} 条用于检查效果和选择设置，测试集用于最终评估。按年报披露时间先后划分。')
    test_range=ranges.get('test',{})
    if test_range.get('baseline_min') and test_range.get('baseline_max'):
        st.caption(f'测试集输入年报披露于 {str(test_range["baseline_min"])[:10]} 至 {str(test_range["baseline_max"])[:10]}。')
    if task=='regression':
        error=metric_value(main,'model','usd_mae');baseline=metric_value(main,'baseline','usd_mae')
        r2=metric_value(main,'model','log_r2')
        c1,c2=st.columns([1,1])
        c1.metric('测试集平均营收误差',money(error))
        c2.metric('测试集 log R²',f'{r2:.3f}')
        st.caption('每条测试记录的预测营收与实际营收之差取绝对值后求平均，金额越小越好。')
        st.write('简单对照：把本期营收作为下一财年的预测值。两种办法使用相同测试记录。' if not retrospective else
                 '简单对照：把上期营收作为本期的估计值。两种办法使用相同测试记录。')
        view=st.radio('回归图',['拟合效果','预测曲线','基准对比'],horizontal=True,key='regression_view',label_visibility='collapsed')
        if view=='拟合效果':
            plot(v.predicted_actual(predictions),'model_fit')
            st.caption('横轴为实际营收，纵轴为模型估计；点越靠近对角线，拟合越好。')
        elif view=='预测曲线':
            params=read_json(artifacts/'regression_parameters.json',{})
            if params:
                st.markdown('**模型预测曲线：本期营收 → 后续年度估计营收**')
                plot(v.regression_curve(params),'regression_curve')
                st.caption('本期总资产固定为训练均值；两条曲线分别对应本期未盈利和本期盈利。横轴为本期营收，纵轴为后续年度估计营收。')
            else:
                st.info('预测曲线资料暂缺。')
        else:
            plot(v.simple_error_bars(error,baseline,retrospective),'model_error')
            st.caption('柱子越短，测试集上的平均误差越小。金额为美元。')
        if error>baseline:st.write('在这个测试集上，简单对照的平均营收误差更小。')
        elif error<baseline:st.write('在这个测试集上，模型的平均营收误差更小。')
        else:st.write('在这个测试集上，两种办法的平均营收误差相同。')
    else:
        threshold=diagnostic.get('threshold')
        if not isinstance(threshold,(int,float)) or not 0<=threshold<=1:
            st.info('盈利判断分界资料暂缺，请重新运行 train 命令。');return
        if 'profitable_t' not in predictions or predictions.profitable_t.isna().any():
            st.info('本期盈利状态资料暂缺，请重新运行 train 命令。');return
        counts=classification_counts(predictions.profitable_target,predictions.model_prediction,threshold)
        baseline_counts=classification_counts(predictions.profitable_target,predictions.profitable_t,.5)
        st.write(f'测试集中，{counts["actual_profitable"]} 条记录实际盈利。模型正确识别了 {counts["identified"]} 条，漏判了 {counts["missed"]} 条。')
        st.write(f'另有 {counts["false_positive"]} 条实际亏损或持平的记录，被模型误判为盈利。')
        st.caption('简单对照：沿用输入年报中的盈利状态。两种办法使用相同测试记录。')
        plot(v.simple_classification_bars(counts,baseline_counts,retrospective),'model_counts')
        if counts==baseline_counts:st.write('在这个测试集上，两种办法的正确识别、漏判和误判记录数相同。')
        st.caption('正确识别的盈利记录越多越好，漏判和误判记录越少越好。')
        st.caption(f'模型把盈利概率达到 {threshold:.0%} 的记录判断为盈利；该分界在验证集上选定。')
    st.divider()
    left,right=st.columns([1.1,1])
    with left:
        render_optimization(task,artifacts)
    with right:
        render_parameters(task,artifacts)
    st.divider()
    render_rolling(task,artifacts)
    st.caption('一条记录对应一家企业的一个财年。同一企业的不同年度分别计数。样本为成立0–10年的美国众筹企业，来源 SEC。')
    overlap=diagnostic.get('train_test_overlapping_companies')
    if overlap and not retrospective:
        st.caption(f'训练集与测试集共有 {int(overlap)} 家企业，使用各自不同年度的记录；这里主要检验企业后续年度的表现。')
    detail=artifacts/'model_details.md'
    if detail.exists():
        st.download_button('下载模型详细说明',detail.read_bytes(),file_name='model_details.md',mime='text/markdown')
