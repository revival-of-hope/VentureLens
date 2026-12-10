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
    st.subheader('历年实际营收与净利润')
    plot(v.company_history(history,'收入与利润'),'company_history')
    valid=int(history[['revenue_usd','net_income_recent']].notna().all(axis=1).sum())
    missing=1-valid/len(history)
    lo=int(history.fiscal_year.min());hi=int(history.fiscal_year.max())
    st.caption(f'{lo}–{hi} 财年，已披露 {len(history)} 期，其中 {valid} 期收入和利润齐全，暂缺 {missing:.0%}。金额为名义美元，来源 SEC。')
    retrospective=read_json(artifacts/'model_card.json',{}).get('mode')=='retrospective'
    if st.button('查看本期历史估计' if retrospective else '查看模型对下一财年的估计',key='show_estimate'):
        st.session_state['estimate_for']=(cik,str(period))
    if st.session_state.get('estimate_for')==(cik,str(period)):
        render_estimate(target,data_dir,artifacts)
    st.write('')
    a,b=st.columns(2)
    a.link_button('阅读这份年报',target.filing_url)
    b.download_button('下载企业财务记录',history.to_csv(index=False).encode('utf-8-sig'),
                      file_name=f'company_{cik}.csv',mime='text/csv')


def render_estimate(target, data_dir, artifacts):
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
    st.subheader(title)
    st.caption(f'估计依据：财年截至 {str(base.period_end)[:10]}，首次披露于 {str(base.filing_date)[:10]}。')
    if base.accession!=target.accession:
        st.caption('这份年报有修订。上方展示修订后的财务，估计采用首次披露的营收、资产和盈利状态。')
    if retrospective:st.caption('使用同一报告内的上一年财务，两期数据同时披露。')
    a,b=st.columns(2)
    for task,column,label in [('regression',a,'模型估计的营收'),('classification',b,'模型估计的盈利概率')]:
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
        st.metric('测试集平均营收误差',money(error))
        st.caption('每条测试记录的预测营收与实际营收之差取绝对值后求平均，金额越小越好。')
        st.write('简单对照：把本期营收作为下一财年的预测值。两种办法使用相同测试记录。' if not retrospective else
                 '简单对照：把上期营收作为本期的估计值。两种办法使用相同测试记录。')
        plot(v.simple_error_bars(error,baseline,retrospective),'model_error')
        if error>baseline:st.write('在这个测试集上，简单对照的平均营收误差更小。')
        elif error<baseline:st.write('在这个测试集上，模型的平均营收误差更小。')
        else:st.write('在这个测试集上，两种办法的平均营收误差相同。')
        st.caption('柱子越短，测试集上的平均误差越小。金额为美元。')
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
    st.caption('一条记录对应一家企业的一个财年。同一企业的不同年度分别计数。样本为成立0–10年的美国众筹企业，来源 SEC。')
    overlap=diagnostic.get('train_test_overlapping_companies')
    if overlap and not retrospective:
        st.caption(f'训练集与测试集共有 {int(overlap)} 家企业，使用各自不同年度的记录；这里主要检验企业后续年度的表现。')
    detail=artifacts/'model_details.md'
    if detail.exists():
        st.download_button('下载模型详细说明',detail.read_bytes(),file_name='model_details.md',mime='text/markdown')
