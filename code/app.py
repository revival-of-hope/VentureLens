import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from venturelens.config import DATA, ARTIFACTS, FREEZE_DATE
from venturelens.storage import read_csv, read_json
from venturelens.eda import summary, compare_company, cohort_groups
from venturelens.charts import histogram, scatter, boxes, heatmap, LABELS
from venturelens.models import predict_saved, transform
from venturelens.panel import forecast_eligibility

st.set_page_config(page_title='VentureLens · 经营研究',page_icon='◈',layout='wide')
st.markdown('''<style>
 .block-container {padding-top:2rem;max-width:1480px} h1 {letter-spacing:-1px;font-weight:650}
 [data-testid="stSidebar"] {border-right:1px solid #d3dfe9}
 [data-testid="stMetric"] {border-top:3px solid #177e89;padding:12px 0}
 [data-testid="stMetricValue"] {font-variant-numeric:tabular-nums;font-size:1.85rem}
 .vl-meta {color:#52687a;font-size:.9rem;margin-bottom:1.7rem}
 button:focus-visible,a:focus-visible {outline:3px solid #177e89}
 </style>''',unsafe_allow_html=True)

PAGES=['数据概览与质量','市场经营全景','企业研究','回归与分类建模','经营潜力评估']
st.sidebar.title('VentureLens')
st.sidebar.caption('初创企业经营研究')
page=st.sidebar.radio('研究工作台',PAGES,key='page')

@st.cache_data
def load_data(stamp):
    return read_csv(DATA/'processed'/'company_year.csv')

def optional_csv(name):
    p=ARTIFACTS/name
    if not p.exists() or p.stat().st_size<5:return pd.DataFrame()
    try:return read_csv(p)
    except pd.errors.EmptyDataError:return pd.DataFrame()

def show_table(d,label='下载当前表格',key=None):
    st.dataframe(d,hide_index=True,width='stretch')
    st.download_button(label,d.to_csv(index=False).encode('utf-8-sig'),file_name=(key or 'venturelens')+'.csv',mime='text/csv',key=key)

def note():
    st.caption(f'冻结 {FREEZE_DATE}｜SEC Crowdfunding Offerings Data Sets｜金额为名义USD，比率保存为小数。自行申报数据不等于经审计财务；经营潜力不构成投资建议。')

st.title(page)
st.markdown('<div class="vl-meta">从公开披露理解企业的规模、盈利、安全与效率</div>',unsafe_allow_html=True)
path=DATA/'processed'/'company_year.csv'
if not path.exists():
    st.warning('本地尚无真实冻结样本。请先完成数据构建；系统不会展示模拟企业或模型结果。')
    st.code('python code/venturelens_cli.py all\n# 手工ZIP放入.cache/sec/后：\npython code/venturelens_cli.py all --offline')
    errors=read_json(ARTIFACTS/'last_error.json',{})
    if errors:st.json(errors)
    note();st.stop()
panel=load_data(path.stat().st_mtime_ns)
if panel.empty:st.info('当前面板为空，请查看数据审计与排除原因。');note();st.stop()
years=sorted(panel.fiscal_year.dropna().astype(int).unique(),reverse=True)
complete=[y for y in years if y<int(FREEZE_DATE[:4]) and panel[panel.fiscal_year==y].cik.nunique()>=30]
default_year=complete[0] if complete else years[0]
year=st.sidebar.selectbox('财年（截面）',years,index=years.index(default_year),key='fiscal_year')
scope=st.sidebar.selectbox('企业年龄范围',['0–10年（主样本）','0–5年（敏感性）','不限年龄（含未知）'],key='scope')
scale=st.sidebar.selectbox('上期营收规模',['全部','零营收','(0,10万]','(10万,100万]','>100万'],key='scale')
query=st.sidebar.text_input('搜索公司名称或CIK',key='query').strip()
base=panel.copy()
if scope.startswith('0–10'):base=base[base.company_age.between(0,10)]
elif scope.startswith('0–5'):base=base[base.company_age.between(0,5)]
if scale!='全部':base=cohort_groups(base).loc[lambda x:x.size_group==scale]
if query:base=base[base.name.fillna('').str.contains(query,case=False,regex=False)|base.cik.str.contains(query,regex=False)]
current=base[base.fiscal_year==year].sort_values('period_end').drop_duplicates('cik',keep='last').copy()
st.sidebar.caption(f'当前截面：{current.cik.nunique():,} 家企业 / {len(current):,} 公司财年；同年多期末取末次。')
if year==int(FREEZE_DATE[:4]):st.sidebar.caption('当年财年覆盖尚不完整，解释时注意披露延迟。')

if page==PAGES[0]:
    c=st.columns(4)
    for col,label,value in zip(c,['冻结公司数','公司财年','主初创公司财年','当前筛选公司'],[panel.cik.nunique(),len(panel),int(panel.startup.sum()),len(current)]):col.metric(label,f'{value:,}')
    st.caption(f'全部面板财年：{int(panel.fiscal_year.min())}–{int(panel.fiscal_year.max())}；概览质量表使用全部冻结样本，右侧当前筛选下载独立标识。')
    flow=optional_csv('sample_flow.csv')
    if len(flow):st.plotly_chart(px.funnel(flow,x='rows',y='stage',title='哪些记录进入主分析？来源SEC；N为各阶段记录数'),width='stretch')
    a,b=st.columns([1.5,1])
    with a:
        quality=summary(current)
        st.plotly_chart(px.bar(quality,x='missing_rate',y='field',orientation='h',title=f'当前财年哪些指标缺失？财年{year}，N={len(current)}，单位：比例，SEC'),width='stretch')
        show_table(quality,'下载当前缺失与分位数',key='quality')
    with b:
        st.subheader('获取与版本审计')
        manifest=read_json(DATA/'manifest.json',{})
        st.write('缺失季度：',manifest.get('missing_quarters',[]))
        st.json(read_json(ARTIFACTS/'join_audit.json',{}),expanded=False)
        st.json(read_json(ARTIFACTS/'filing_verification.json',{'status':'原始申报尚未核验'}),expanded=False)
        st.write('最近财年取自PERIOD；prior仅作报告内比较，不拆成独立公司年度。C-TR不代表倒闭。')
    for name,label in [('excluded_reports.csv','年度报告排除原因'),('value_anomalies.csv','异常原值与处理'),('withdrawal_audit.csv','撤回关联审计'),('version_index.csv','有效历史版本'),('followup_selection.csv','后续有/无披露的差异'),('numeric_parsing.csv','清洗前后的解析质量')]:
        with st.expander(label):show_table(optional_csv(name),key=name)
    st.code('python code/venturelens_cli.py all --offline\n# 无ZIP时从提交的原始精简字段重建：\npython code/venturelens_cli.py all --offline --from-source\npython code/venturelens_cli.py verify')
    show_table(current,'下载当前公司财年',key='current_panel')

elif page==PAGES[1]:
    if current.empty:st.info('此筛选没有企业。请调整财年、年龄、规模或搜索内容。')
    else:
        n=int(current.profitable.notna().sum());share=current.profitable.mean()
        c=st.columns(4)
        c[0].metric('有效营收企业',f'{current.revenue_usd.count():,}')
        c[1].metric('营收中位数（USD）',f'{current.revenue_usd.median():,.0f}')
        c[2].metric(f'盈利比例 · 有效N={n}',f'{share:.1%}' if n else '缺失')
        c[3].metric('从零转为有收入',int(current.new_revenue.eq(1).sum()))
        st.caption(f'财年 {year}，当前样本{len(current)}家；上期营收(0,1000) USD小基数 {int(current.small_revenue_base.sum())} 家。零营收不赋予利润率0。')
        a,b=st.columns(2)
        with a:st.plotly_chart(histogram(current,'revenue_usd'),width='stretch')
        with b:st.plotly_chart(histogram(current,'net_income_recent'),width='stretch')
        st.plotly_chart(scatter(current,'revenue_growth','net_margin',True),width='stretch')
        st.caption('四象限对应增长/收缩与盈利/亏损的财务描述；小基数可造成极端增长，不能据此自动评级。')
        a,b=st.columns(2)
        with a:st.plotly_chart(scatter(current,'cash_asset_ratio','debt_asset_ratio'),width='stretch')
        with b:st.plotly_chart(boxes(current,['roa','asset_turnover','cash_short_debt_cover']),width='stretch')
        st.caption(f'确认无短债：{int(current.no_short_debt.fillna(False).sum())} 家；现金>资产：{int(current.cash_exceeds_assets.sum())} 家，保留并标记。')
        st.plotly_chart(heatmap(current),width='stretch')
        st.subheader('跨年覆盖与构成')
        trend=base.sort_values('period_end').drop_duplicates(['cik','fiscal_year'],keep='last').groupby('fiscal_year').agg(n=('cik','size'),revenue_median=('revenue_usd','median'),p25=('revenue_usd',lambda s:s.quantile(.25)),p75=('revenue_usd',lambda s:s.quantile(.75)),profitable_n=('profitable','count'),profitable_share=('profitable','mean')).reset_index()
        show_table(trend,key='trend')
        st.caption('各年企业构成变化；名义金额未作通胀调整。固定连续披露子样本表见下方。')
        show_table(optional_csv('continuous_disclosure_summary.csv'),key='continuous')

elif page==PAGES[2]:
    if current.empty:st.info('此筛选没有企业；可清空搜索并调整范围。')
    else:
        options=current.sort_values(['name','cik']).cik.tolist()
        names=current.set_index('cik').name.to_dict()
        cik=st.selectbox('选择真实企业',options,format_func=lambda c:f'{names[c]} · CIK {c}',key='company')
        target=current[current.cik==cik].iloc[0]
        st.subheader(target['name'])
        st.markdown(f'[查看该版本SEC原始披露]({target.filing_url})')
        st.caption(f'财年期末 {target.period_end}；申报 {target.filing_date}；accession {target.accession}。当前为截至冻结日最新有效版本。')
        st.caption(str(target.currency_status))
        c=st.columns(4)
        for col,field in zip(c,['revenue_usd','net_income_recent','cash_recent','assets_recent']):
            v=target[field];col.metric(LABELS[field],f'{v:,.0f}' if pd.notna(v) else '未披露/异常')
        history=panel[panel.cik==cik].sort_values('period_end')
        # Exact dates retained; line segments across missing years are disabled with explicit gaps.
        h=history[['period_end','revenue_usd','net_income_recent','cash_recent','short_debt_recent','long_debt_recent']].copy()
        h['披露债务']=h.short_debt_recent+h.long_debt_recent
        fig=go.Figure()
        for f in ['revenue_usd','net_income_recent','cash_recent','披露债务']:
            xx=[];yy=[];last=None
            for dt,v in zip(pd.to_datetime(h.period_end),h[f]):
                if last is not None and (dt-last).days>400:xx.append(dt-pd.Timedelta(days=1));yy.append(None)
                xx.append(dt);yy.append(v);last=dt
            fig.add_scatter(x=xx,y=yy,name=LABELS.get(f,f),mode='lines+markers',connectgaps=False)
        fig.update_layout(title=f'企业历史财务如何变化？最新有效版本，N={len(history)}公司财年，名义USD，来源SEC',yaxis_title='名义USD',template='plotly_white')
        st.plotly_chart(fig,width='stretch')
        st.subheader('同规模 / 同年龄可比企业')
        st.caption('同财年，先按年龄组与上期营收组匹配；不足30家依次放宽规模、年龄。排除目标公司；每个指标N<30不计算精确百分位。现金比和债务比只表达分布位置。')
        show_table(compare_company(panel[panel.company_age.between(0,10)],target),key='peers')
        st.write('营收同比',target.revenue_growth,'；绝对增量（USD）',target.revenue_change_usd,'；净利润率',target.net_margin)
        st.write('现金>资产异常标记',bool(target.cash_exceeds_assets),'；确认无短债',str(target.no_short_debt))
        show_table(history,key='history')
        versions=optional_csv('version_index.csv')
        if len(versions):show_table(versions[versions.cik==cik],key='versions')

elif page==PAGES[3]:
    feasibility=read_json(ARTIFACTS/'model_feasibility.json',{})
    card=read_json(ARTIFACTS/'model_card.json',{})
    st.info('模型使用冻结的数据划分；侧边栏截面筛选不改变训练或测试结果。')
    if card.get('mode')=='retrospective':st.warning('回顾性内部历史验证：prior与recent在同一报告公开，不能解释为实时未来预测。')
    st.json(feasibility,expanded=False)
    if card.get('status')!='trained':st.warning(f'模型未全部通过并完成训练：{card.get("status","尚未训练")}');st.json(card)
    else:
        st.write('回归：log1p(下一财年营收) = 截距 + Σ β × 训练标准化特征；分类：logit(下一财年盈利概率) = 截距 + Σ β × 特征。')
        show_table(optional_csv('model_metrics.csv'),key='metrics')
        st.caption('同一测试样本的营收持平 / 训练盈利比例基准。PR指标使用Average Precision。负log R²或不优于基准如实保留。')
        show_table(optional_csv('model_coefficients.csv'),key='coefficients')
        st.caption('OLS exp(beta)-1为条件几何尺度相对变化；OR为优势比，不是概率倍数。GLM不收敛或分离时不提供可靠经典推断；L2预测系数不使用普通MLE p值。')
        for task in ['regression','classification']:
            with st.expander(task+' 诊断与划分'):st.json(read_json(ARTIFACTS/f'{task}_diagnostics.json',{}))
        p=optional_csv('regression_predictions.csv')
        if len(p):
            a,b=st.columns(2)
            with a:st.plotly_chart(px.scatter(p,x='revenue_target',y='predicted_usd',hover_data=['cik'],title=f'测试预测与实际：N={len(p)}，名义USD，SEC'),width='stretch')
            with b:st.plotly_chart(px.scatter(p,x='model_prediction',y='residual_log',title=f'测试残差：N={len(p)}，log1p营收，SEC'),width='stretch')
        q=optional_csv('qq_data.csv')
        if len(q):st.plotly_chart(px.scatter(q,x='theoretical',y='residual_quantile',title=f'残差Q-Q：N={len(q)}，log1p尺度'),width='stretch')
        curves=optional_csv('classification_curves.csv')
        if len(curves):
            cols=st.columns(3)
            for col,kind in zip(cols,['ROC','PR','校准']):
                v=curves[curves.curve==kind]
                with col:st.plotly_chart(px.line(v,x='x',y='y',title=kind+'（冻结测试样本，SEC）'),width='stretch')
        p=optional_csv('classification_predictions.csv')
        if len(p):
            from sklearn.metrics import confusion_matrix
            threshold=st.slider('阈值演示（不改变已冻结模型及指标）',0.,1.,.5,.01,key='threshold')
            cm=confusion_matrix(p.profitable_target,p.model_prediction>=threshold,labels=[0,1])
            st.dataframe(pd.DataFrame(cm,index=['实际非盈利','实际盈利'],columns=['预测非盈利','预测盈利']))
            st.caption(f'阈值 {threshold:.2f}；N={len(p)}。此处仅作交互演示，不从测试集选择部署阈值。')
        show_table(optional_csv('metric_bootstrap_ci.csv'),key='bootstrap')
        st.json(read_json(ARTIFACTS/'sensitivity_results.json',[]),expanded=False)

elif page==PAGES[4]:
    card=read_json(ARTIFACTS/'model_card.json',{})
    if card.get('status')!='trained':st.warning('模型尚未达到可用条件，暂不输出经营估计。请查看模型可行性和失败记录。')
    else:
        retrospective=card['mode']=='retrospective'
        if retrospective:st.warning('当前仅作历史条件估计；报告内两期同时公开，未来预测已停用。')
        else:st.info('基于当时首次可用披露的条件估计；与企业页的最新修订版历史口径不同。无可靠个体预测区间。')
        sample_path=ARTIFACTS/'asof_features.csv'
        f=read_csv(sample_path) if sample_path.exists() and not retrospective else read_csv(DATA/'processed'/'model_samples.csv')
        selected=current[['cik','period_end']].copy()
        selected['period_end']=pd.to_datetime(selected.period_end).dt.strftime('%Y-%m-%d')
        f['period_end']=pd.to_datetime(f.period_end).dt.strftime('%Y-%m-%d')
        f=f.merge(selected,on=['cik','period_end'],how='inner',validate='one_to_one').sort_values('filing_date')
        if f.empty:st.info('当前筛选中没有合格基线；不能为未覆盖企业提供估计。')
        else:
            names=panel.drop_duplicates('cik').set_index('cik').name.to_dict()
            cik=st.selectbox('选择有真实披露基线的企业',f.cik.tolist(),format_func=lambda c:f'{names.get(c,c)} · {c}',key='assessment_company')
            row=f[f.cik==cik].copy()
            st.caption(f'基线财年期末 {row.iloc[0].period_end}；信息可用日期 {row.iloc[0].filing_date}；accession {row.iloc[0].accession}。')
            observations=read_csv(DATA/'processed'/'model_samples.csv')
            observed=observations[(observations.cik==cik)&(pd.to_datetime(observations.period_end)==pd.Timestamp(row.iloc[0].period_end))]
            if len(observed):
                o=observed.iloc[0]
                st.caption(f'已观察到的下一财年：{o.label_period}；标签披露 {o.label_date}；实际营收 {o.revenue_target:,.0f} USD，盈利标签 {o.profitable_target}。当前展示为该历史基线的条件估计。')
            else:st.caption('截至冻结日未找到该基线的合格后续年度标签；不将无披露解释为失败，未来财年精确期末未核实。')
            eligible,reason=forecast_eligibility(row.iloc[0],observed.iloc[0].label_period if len(observed) else None)
            if not retrospective and not eligible:st.warning(reason)
            metric_table=optional_csv('model_metrics.csv')
            if len(metric_table):
                check=metric_table[(metric_table.split=='test')&(metric_table.variant=='complete_case')&(metric_table.task=='classification')&(metric_table.metric=='brier')]
                if {'model','baseline'}.issubset(set(check.estimator)) and check.set_index('estimator').loc['model','value']>check.set_index('estimator').loc['baseline','value']:
                    st.warning('测试集盈利概率的Brier未优于常数基准，概率可靠性不足；以下结果仅用于研究演示，不作精确风险评级。')
            params={task:read_json(ARTIFACTS/f'{task}_parameters.json') for task in ['regression','classification']}
            for task,state in params.items():
                if not retrospective and not eligible:continue
                missing=row[state['features']].isna().mean(axis=1).iloc[0]
                if row[['log_revenue','company_age']].isna().any(axis=None) or missing>.5:
                    st.warning(f'{task}：核心营收/年龄缺失或特征缺失超过一半，停止估计。');continue
                if row[state['features']].isna().any(axis=None) and not state['impute']:
                    st.warning(f'{task}：完整案例主模型不支持此企业的缺失特征，停止估计。');continue
                outside=[c for c,(lo,hi) in state['ranges'].items() if row[c].iloc[0]<lo or row[c].iloc[0]>hi]
                if outside:st.warning('超出训练特征范围：'+', '.join(outside))
                prediction=float(predict_saved(row,state)[0])
                if task=='regression':
                    st.metric('历史条件营收估计（USD）' if retrospective else '下一财年营收条件估计（USD）',f'{prediction:,.0f}')
                    st.caption('直接expm1反变换；条件几何尺度，不是美元条件均值，不附未经验证的个体区间。')
                    r=float(row.baseline_revenue.iloc[0])
                    st.write('估计变化率：'+f'{prediction/r-1:.1%}' if r>0 else f'零基数：估计营收绝对增量 {prediction-r:,.0f} USD')
                else:st.metric('历史条件盈利概率' if retrospective else '下一财年条件盈利概率',f'{prediction:.1%}');st.caption('概率校准以测试校准图和Brier判断，不表示成功/倒闭概率。')
                contributions=np.asarray(transform(row,state))[0]*np.asarray(state['coefficients'])[1:]
                show_table(pd.DataFrame({'feature':state['columns'],'linear_contribution':contributions}).sort_values('linear_contribution'),key=task+'_contributions')
            st.caption('贡献是线性预测项的条件关联，非因果影响。数据覆盖仅限SEC众筹申报企业。')
            show_table(row,key='asof_baseline')
note()
