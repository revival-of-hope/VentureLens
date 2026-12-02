"""三个研究入口。图形呈现主要信息，原始数据保留下载。"""
from pathlib import Path
import io
import zipfile
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sklearn.metrics import confusion_matrix
from .storage import read_csv, read_json
from .eda import compare_company
from .models import predict_saved, transform
from .panel import forecast_eligibility
from .presentation import (money, percent, annual_trend, main_metrics, metric_value,
                           match_baselines, chart_sample, FEATURE_LABELS, METRIC_LABELS)
from . import visuals as v

def artifact_csv(folder,name):
    path=folder/name
    if not path.exists() or path.stat().st_size<5:return pd.DataFrame()
    try:return read_csv(path)
    except pd.errors.EmptyDataError:return pd.DataFrame()

def plot(fig,key):
    st.plotly_chart(fig,width='stretch',key=key,config={'displayModeBar':False,'scrollZoom':False})

def download_csv(frame,label,name):
    st.download_button(label,frame.to_csv(index=False).encode('utf-8-sig'),file_name=name+'.csv',
                       mime='text/csv',key='download_'+name)

def chart_caption(frame,fields,scope,unit='比率'):
    n,missing=chart_sample(frame,fields)
    years=frame.fiscal_year.dropna()
    year=f'{int(years.min())}年' if len(years) and years.min()==years.max() else '当前财年范围'
    st.caption(f'{year} · {scope} · 有效 {n:,} 家 · 暂缺 {missing:.0%} · {unit} · SEC')

def render_overview(current,base,panel,scope,data_dir,artifacts):
    if current.empty:
        st.info('这个范围暂时没有企业，试试其他财年或放宽筛选。');return
    yes=int(current.profitable.eq(1).sum());valid=int(current.profitable.notna().sum())
    st.markdown(f'<p class="lead">这一年，{len(current):,} 家企业中有 <strong>{yes:,} 家</strong>实现盈利。</p>',unsafe_allow_html=True)
    with st.container(key='overview_metrics'):
        a,b,c=st.columns(3)
        a.metric('营收中位数',money(current.revenue_usd.median()))
        b.metric('零营收企业',f'{int(current.revenue_usd.eq(0).sum()):,} 家')
        c.metric('新增营收企业',f'{int(current.new_revenue.eq(1).sum()):,} 家',help='上期营收为零，本期出现营收的企业数。')
    st.write('')
    a,b=st.columns([1.8,1])
    with a:
        st.subheader('收入落在哪个区间')
        plot(v.revenue_distribution(current),'revenue_distribution')
        st.caption(f'图中正营收 {int(current.revenue_usd.gt(0).sum()):,} 家，按金额数量级展开。')
        chart_caption(current,['revenue_usd'],scope,'名义 USD')
    with b:
        st.subheader('盈利的企业有多少')
        plot(v.profit_share(current),'profit_share')
        st.caption(f'亏损或持平 {valid-yes:,} 家')
        chart_caption(current,['profitable'],scope,'企业占比')
    st.divider()
    selected=st.segmented_control('看一看企业的另一面',['增长与盈利','财务结构','经营效率'],default='增长与盈利',key='analysis_view') or '增长与盈利'
    full=st.toggle('展开全部数值',key='full_landscape',value=False)
    plot(v.landscape(current,selected,full),'landscape')
    fields={'增长与盈利':['revenue_growth','net_margin'],'财务结构':['cash_asset_ratio','debt_asset_ratio'],
            '经营效率':['asset_turnover','roa']}[selected]
    chart_caption(current,fields,scope,'周转率为倍，其余为比率' if selected=='经营效率' else '百分比')
    if not full and len(current)>=20:st.caption('视窗聚焦 5%–95% 分位，打开上方开关可查看全范围。')
    if selected=='增长与盈利':st.caption('右上：增长且盈利；右下：增长但亏损。气泡大小对应资产规模。')
    elif selected=='财务结构':st.caption('横轴看现金储备，纵轴看已披露的短期与长期债务。')
    else:st.caption('横轴看资产创造收入的效率，纵轴看平均资产对应的净利润。')
    with st.expander('再看几年：收入和盈利的变化'):
        trend=annual_trend(base)
        trend=trend[trend.companies>=30]
        kind=st.segmented_control('年度指标',['营收中位数','盈利比例'],default='营收中位数',key='trend_view') or '营收中位数'
        plot(v.trend_chart(trend,kind),'annual_trend')
        st.caption('每家公司在同一年取末次财年记录。企业构成随年份变化；阴影为中间50%的企业。')
        st.caption('当前筛选范围 · 各年样本数见悬停 · 营收为名义USD · 来源 SEC')
        fixed=artifact_csv(artifacts,'continuous_disclosure_summary.csv')
        if len(fixed):
            st.markdown('**同一批企业的连续披露**')
            fixed=fixed.rename(columns={'n':'companies'})
            fig=go.Figure(go.Scatter(x=fixed.fiscal_year,y=fixed.revenue_median,mode='lines+markers',line=dict(color=v.TEAL,width=2.5),
                hovertemplate='%{x}年<br>营收中位数 $%{y:,.0f}<extra></extra>'))
            fig.update_xaxes(dtick=1,tickformat='d');fig.update_yaxes(title='营收中位数 · USD',tickformat='~s')
            plot(v.finish(fig,240),'fixed_trend')
            st.caption(f'2021–2024 年连续披露的同一批 {int(fixed.companies.iloc[0])} 家企业 · 0–10年样本 · SEC')
    render_data_notes(current,panel,scope,data_dir,artifacts)

def render_data_notes(current,panel,scope,data_dir,artifacts):
    with st.expander('样本来源与数据质量'):
        manifest=read_json(data_dir/'manifest.json',{})
        count=sum(f.get('status') in ['cached','downloaded'] for f in manifest.get('files',[]))
        a,b,c=st.columns(3)
        a.metric('官方季度数据',f'{count} 季');b.metric('覆盖企业',f'{panel.cik.nunique():,} 家');c.metric('公司财年',f'{len(panel):,} 条')
        st.caption('美国众筹企业年度报告；同一财年有修订时，经营图表采用最新有效版本。年龄和财年按原报告日期计算。')
        a,b=st.columns(2)
        with a:
            st.markdown('**从申报到研究样本**')
            flow=artifact_csv(artifacts,'sample_flow.csv')
            if len(flow):plot(v.sample_flow(flow),'data_flow')
            st.caption('全量申报至成立0–10年样本 · 记录数 · 2019Q1–2026Q3 · SEC')
        with b:
            st.markdown('**当前样本的数据覆盖**')
            plot(v.quality_coverage(current),'quality_coverage')
            st.caption(f'{scope} · {len(current):,}家 · 每项可用及暂缺数见悬停 · SEC')
        audit=read_json(artifacts/'filing_verification.json',{})
        matched=sum(r.get('status')=='financial_xml_fields_matched' for r in audit.get('results',[]))
        st.caption(f'原件抽查：{matched} 家企业的财务字段已核对；币种及附件财务报表待核验。')
        missing=manifest.get('missing_quarters',[])
        if missing:st.caption('待补季度：'+'、'.join(missing))
        st.link_button('SEC 数据来源','https://www.sec.gov/data-research/sec-markets-data/crowdfunding-offerings-data-sets')
        download_csv(current,'下载当前样本','current_sample')
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as archive:
            for name in ['excluded_reports.csv','value_anomalies.csv','withdrawal_audit.csv','version_index.csv','numeric_parsing.csv','followup_selection.csv']:
                if (artifacts/name).exists():archive.write(artifacts/name,name)
        st.download_button('下载清洗与版本记录',buffer.getvalue(),file_name='data_notes.zip',mime='application/zip',key='data_notes_download')

def render_company(panel,current,peer_pool,scope,data_dir,artifacts):
    if current.empty:st.info('这个范围暂时没有企业，试试其他财年或放宽筛选。');return
    search=st.text_input('找一家企业',placeholder='输入公司名称或 CIK',key='company_search').strip()
    choices=current
    if search:choices=choices[choices.name.fillna('').str.contains(search,case=False,regex=False)|choices.cik.str.contains(search,regex=False)]
    if choices.empty:st.info('暂时没有匹配结果，试试完整名称或 CIK。');return
    names=choices.set_index('cik').name.to_dict()
    cik=st.selectbox('企业',choices.sort_values(['name','cik']).cik.tolist(),
                     format_func=lambda c:f'{names[c]} · {c}',key='company',label_visibility='collapsed')
    target=choices[choices.cik==cik].iloc[0];history=panel[panel.cik==cik].sort_values('period_end')
    st.subheader(target['name'])
    st.caption(f'CIK {cik} · 财年截至 {target.period_end} · 年报披露 {target.filing_date} · {len(history)} 份历史财年')
    a,b,c,d=st.columns(4)
    a.metric('年营收',money(target.revenue_usd),delta=percent(target.revenue_growth,signed=True) if pd.notna(target.revenue_growth) else None,delta_color='off')
    b.metric('净利润',money(target.net_income_recent))
    c.metric('现金',money(target.cash_recent))
    debt=target.short_debt_recent+target.long_debt_recent
    d.metric('披露债务',money(debt))
    kind=st.segmented_control('历史经营',['收入与利润','现金与债务'],default='收入与利润',key='company_history_view') or '收入与利润'
    plot(v.company_history(history,kind),'company_history')
    fields=['revenue_usd','net_income_recent'] if kind=='收入与利润' else ['cash_recent','short_debt_recent','long_debt_recent']
    n,missing=chart_sample(history,fields)
    st.caption(f'{len(history)} 个财年，{n} 期数据齐全 · 暂缺 {missing:.0%} · 名义 USD · SEC最新有效年报')
    st.link_button('阅读原始年报',target.filing_url)
    st.divider();st.subheader('和相近企业放在一起看')
    peers=compare_company(peer_pool,target)
    valid=peers[peers.percentile.notna()]
    if len(valid):
        plot(v.peer_positions(peers),'peer_positions')
        st.caption('圆点是这家企业的位置，浅色区间涵盖中间50%的可比企业；每个指标的企业数与原值见悬停。')
    else:
        st.info('这个财年的可比企业较少。下方保留各项中位数与四分位范围供下载。')
    rule=peers.rule.iloc[0] if len(peers) else '同财年'
    st.caption(f'{rule} · {scope} · 每项有效样本达到30家时展示分布位置 · SEC')
    with st.expander('经营估计'):
        render_estimate(target,current,data_dir,artifacts)
    with st.expander('披露记录与数据下载'):
        versions=artifact_csv(artifacts,'version_index.csv')
        if len(versions):
            versions=versions[versions.cik==cik].sort_values('filing_date')
            for _,row in versions.tail(6).iterrows():
                link='https://www.sec.gov/Archives/edgar/data/'+str(int(cik))+'/'+row.accession.replace('-','')+'/'
                label='修订年报' if row.form=='C-AR/A' else '年度报告'
                st.markdown(f'{row.filing_date}　[{label} · {row.period_end}]({link})')
        download_csv(history,'下载企业财务历史','company_history')
        download_csv(peers,'下载可比指标','company_peers')

def render_estimate(target,current,data_dir,artifacts):
    card=read_json(artifacts/'model_card.json',{})
    if card.get('status')!='trained':st.info('经营估计暂缺。模型表现页可查看样本准备情况。');return
    retrospective=card.get('mode')=='retrospective'
    path=data_dir/'processed'/'model_samples.csv' if retrospective else artifacts/'asof_features.csv'
    if not path.exists():st.info('这份年报的估计资料暂缺。');return
    features=match_baselines(read_csv(path),current)
    row=features[features.cik==target.cik].copy()
    if row.empty:st.info('这份年报的估计资料暂缺。试试该企业的其他财年。');return
    observations=read_csv(data_dir/'processed'/'model_samples.csv')
    observed=observations[(observations.cik==target.cik)&(pd.to_datetime(observations.period_end)==pd.Timestamp(row.iloc[0].period_end))]
    st.caption(f'估计依据：财年截至 {row.iloc[0].period_end}，首次披露 {row.iloc[0].filing_date}。')
    if len(observed):
        actual=observed.iloc[0]
        label='本报告财年' if retrospective else '后续观察期'
        st.caption(f'{label}：{actual.label_period} · 实际营收 {money(actual.revenue_target)} · 披露于 {actual.label_date}')
    else:st.caption('后续年度披露待补充。')
    eligible,_=forecast_eligibility(row.iloc[0],observed.iloc[0].label_period if len(observed) else None)
    if not retrospective and not eligible:st.info('这份年报披露较晚，请选择较早披露的财年查看经营估计。');return
    if retrospective:st.caption('历史估计：使用同一报告内的上一年度财务。')
    results={};states={}
    for task in ['regression','classification']:
        state=read_json(artifacts/f'{task}_parameters.json',{})
        if not state:continue
        missing=row[state['features']].isna().mean(axis=1).iloc[0]
        if row[['log_revenue','company_age']].isna().any(axis=None) or missing>.5:continue
        if row[state['features']].isna().any(axis=None) and not state['impute']:continue
        results[task]=float(predict_saved(row,state)[0]);states[task]=state
    if not results:st.info('经营估计所需的营收、资产或现金资料暂缺，当前可查看已披露财务。');return
    a,b=st.columns([1.5,1])
    with a:
        if 'regression' in results:
            estimate=results['regression'];base=float(row.baseline_revenue.iloc[0])
            st.metric('下一财年营收估计' if not retrospective else '历史营收估计',money(estimate),
                      delta=percent(estimate/base-1,signed=True) if base>0 else f'增量 {money(estimate-base)}',delta_color='off')
            plot(v.forecast_revenue(base,estimate,observed.iloc[0].revenue_target if len(observed) else None,retrospective),'forecast_revenue')
    with b:
        if 'classification' in results:
            st.metric('盈利概率估计',percent(results['classification']))
            plot(v.probability_bar(results['classification']),'profit_probability')
    metrics=artifact_csv(artifacts,'model_metrics.csv');classification=main_metrics(metrics,'classification')
    if len(classification):
        st.caption(f'测试集概率误差：模型 {metric_value(classification,"model","brier"):.3f}，常数基准 {metric_value(classification,"baseline","brier"):.3f}。')
    outside=set()
    for state in states.values():
        outside.update(FEATURE_LABELS.get(c,c) for c,(lo,hi) in state['ranges'].items() if row[c].iloc[0]<lo or row[c].iloc[0]>hi)
    if outside:st.caption('较少见的经营特征：'+'、'.join(sorted(outside))+'超出训练样本范围。')
    st.caption('营收估计取 log 模型的几何尺度；模型表现页提供误差对照与参数说明。')

def render_models(artifacts):
    card=read_json(artifacts/'model_card.json',{})
    feasibility=read_json(artifacts/'model_feasibility.json',{})
    if card.get('status')!='trained':
        st.info('模型资料准备中。')
        pairs=feasibility.get('pairs',0)
        st.caption(f'当前研究样本 {pairs:,} 对，完整可行性记录可在项目文档查看。');return
    retrospective=card.get('mode')=='retrospective'
    if retrospective:st.caption('报告内两期财务的历史关联分析 · 上期财务与本期结果同时披露')
    kind=st.segmented_control('研究任务',['营收估计','盈利判断'],default='营收估计',key='model_task') or '营收估计'
    task='regression' if kind=='营收估计' else 'classification'
    metrics=artifact_csv(artifacts,'model_metrics.csv');main=main_metrics(metrics,task)
    if main.empty:st.info('这一任务的评估结果暂缺。');return
    diagnostics=read_json(artifacts/f'{task}_diagnostics.json',{})
    n=int(main.n.iloc[0]);companies=int(main.companies.iloc[0])
    metric='usd_mae' if task=='regression' else 'brier'
    model_value=metric_value(main,'model',metric);baseline=metric_value(main,'baseline',metric)
    if task=='regression':
        lead='营收持平基准的平均误差更小。' if model_value>baseline else '模型估计的平均误差更小。'
    else:lead='用样本盈利比例估计，概率误差更小。' if model_value>baseline else '模型给出的盈利概率误差更小。'
    st.markdown(f'<p class="lead">{lead}</p>',unsafe_allow_html=True)
    a,b,c=st.columns(3)
    if task=='regression':
        a.metric('模型平均误差',money(model_value));b.metric('持平基准平均误差',money(baseline))
        c.metric('营收拟合度 · log R²',f'{metric_value(main,"model","log_r2"):.3f}')
    else:
        a.metric('模型概率误差',f'{model_value:.3f}');b.metric('常数基准误差',f'{baseline:.3f}')
        c.metric('区分盈利能力 · AUC',f'{metric_value(main,"model","roc_auc"):.3f}')
    baseline_period='上期' if retrospective else '本期'
    st.caption(f'成立0–10年样本 · 最终测试 {n:,} 条记录、{companies:,} 家企业。营收基准沿用{baseline_period}金额；盈利基准采用训练样本盈利比例。')
    a,b=st.columns(2)
    with a:
        st.subheader('模型和简单基准')
        plot(v.benchmark_bars(main,metric),'benchmark')
        st.caption('图中误差越小，估计越贴近实际。')
    with b:
        if task=='regression':
            st.subheader('估计与实际收入')
            p=artifact_csv(artifacts,'regression_predictions.csv')
            if len(p):plot(v.predicted_actual(p),'predicted_actual')
            st.caption(f'{n} 条测试记录 · 对数间距 · 金额 USD · SEC')
        else:
            st.subheader('概率和实际盈利')
            curves=artifact_csv(artifacts,'classification_curves.csv')
            if len(curves):
                plot(v.curve_chart(curves,'校准'),'calibration')
                st.caption(f'{n} 条测试记录 · 点为分组后的实际盈利比例 · SEC')
            else:st.caption('校准曲线资料待补充。')
    if task=='classification':
        with st.expander('试试不同的盈利分界值'):
            p=artifact_csv(artifacts,'classification_predictions.csv')
            default=float(diagnostics.get('threshold',.5))
            threshold=st.slider('盈利概率达到多少时归为盈利',0.,1.,default,.05,key='threshold',format='%.2f')
            if len(p):
                matrix=confusion_matrix(p.profitable_target,p.model_prediction>=threshold,labels=[0,1])
                plot(v.confusion_chart(matrix),'confusion_matrix')
                st.caption(f'当前分界 {threshold:.0%} · {len(p)} 条测试记录 · 正式评估分界 {default:.0%}')
                if len(curves):
                    a,b=st.columns(2)
                    with a:plot(v.curve_chart(curves,'ROC'),'roc_curve')
                    with b:plot(v.curve_chart(curves,'PR'),'pr_curve')
                    st.caption('PR 使用 Average Precision 汇总；曲线与混淆图共用这批测试记录。')
                else:st.caption('ROC 与 PR 曲线资料待补充。')
    with st.expander('模型怎样得到这些结果'):
        split=diagnostics.get('split_ranges',{})
        counts=[split.get(s,{}).get('n',0) for s in ['train','validation','test']]
        fig=go.Figure(go.Bar(x=['训练','验证','测试'],y=counts,marker_color=[v.GRAY,v.TEAL,v.BLUE],text=counts,textposition='outside'))
        fig.update_yaxes(title='有效记录数');plot(v.finish(fig,240),'model_split')
        for key,label in [('train','训练'),('validation','验证'),('test','测试')]:
            r=split.get(key,{})
            if r:st.caption(f'{label}：{str(r.get("baseline_min",""))[:10]} 至 {str(r.get("baseline_max",""))[:10]}，{r.get("n",0)} 条记录。')
        st.caption('按真实披露时间划分；前一阶段的标签在后一阶段开始前已公开。')
        st.markdown('**经营特征与估计的关联**')
        coefficients=artifact_csv(artifacts,'model_coefficients.csv')
        available=coefficients[(coefficients.task==task)&coefficients.feature.ne('intercept')&coefficients.inference_reliable.astype(str).str.lower().eq('true')] if len(coefficients) else pd.DataFrame()
        if len(available):
            plot(v.coefficients_chart(coefficients,task,retrospective),'model_coefficients')
            st.caption('圆点为估计值，横线为95%区间；连续特征按训练样本标准差计量。')
        else:
            reason='GLM 拟合尚待收敛。' if diagnostics.get('glm_converged') is False else '参数稳定性待核验。'
            st.caption('参数区间暂缺，'+reason)
        if task=='classification':st.caption('优势比描述盈利优势随特征的相对变化。预测采用 L2 Logistic，图中参数来自单独拟合的 GLM。')
        else:
            st.caption('OLS 拟合 log1p 营收；重复企业使用 CIK 聚类标准误。')
            p=artifact_csv(artifacts,'regression_predictions.csv');qq=artifact_csv(artifacts,'qq_data.csv')
            a,b=st.columns(2)
            with a:
                if len(p):
                    fig=go.Figure(go.Scatter(x=p.model_prediction,y=p.residual_log,mode='markers',marker=dict(color=v.BLUE,size=5,opacity=.6)))
                    fig.add_hline(y=0,line_color=v.GRAY);fig.update_xaxes(title='拟合的 log 营收');fig.update_yaxes(title='残差')
                    plot(v.finish(fig,240),'regression_residual')
            with b:
                if len(qq):
                    fig=go.Figure(go.Scatter(x=qq.theoretical,y=qq.residual_quantile,mode='markers',marker=dict(color=v.BLUE,size=5)))
                    fig.update_xaxes(title='正态理论分位');fig.update_yaxes(title='残差分位');plot(v.finish(fig,240),'regression_qq')
        st.markdown('**换一种处理方法**')
        sensitivity=metrics[(metrics.task==task)&(metrics.split=='test')&(metrics.estimator=='model')&(metrics.metric==metric)].copy()
        names={'complete_case':'完整案例','age_0_5':'成立0–5年','winsor_train_1_99':'训练内分位缩尾',
               'train_median_missing_indicators':'训练内补齐缺失','exclude_small_revenue_base':'上期营收至少1000美元或为零',
               'age_unrestricted':'全部年龄','latest_label_version':'最新修订标签','unseen_cik_future':'新企业留出'}
        if len(sensitivity):
            fig=go.Figure(go.Bar(x=sensitivity.value,y=sensitivity.variant.map(names),orientation='h',marker_color=v.BLUE,
                                customdata=sensitivity.n,hovertemplate='%{y}<br>误差 %{x:.4g}<br>%{customdata} 条记录<extra></extra>'))
            fig.update_xaxes(title='平均绝对误差 · USD' if task=='regression' else 'Brier 概率误差',tickformat='~s' if task=='regression' else '.2f')
            fig.update_yaxes(autorange='reversed',showgrid=False);plot(v.finish(fig,300),'sensitivity')
            st.caption('各方法对应的有效记录数见悬停；当前图展示已完成且通过样本门槛的分析。')
    with st.expander('下载完整评估结果'):
        download_csv(metrics,'下载模型与基准指标','model_metrics')
        download_csv(artifact_csv(artifacts,'model_coefficients.csv'),'下载参数与区间','model_coefficients')
        download_csv(artifact_csv(artifacts,'metric_bootstrap_ci.csv'),'下载误差差值区间','bootstrap_intervals')
