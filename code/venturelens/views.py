"""Company-level research and parameter explanations."""
import pandas as pd
import streamlit as st
from .config import FREEZE_DATE, FORWARD_SPLIT
from .storage import read_json
from .models import predict_saved
from .panel import forecast_eligibility
from .presentation import (money, percent, match_baselines, company_summary, cross_section,
                           METRIC_LABELS, FEATURE_LABELS)
from .theme import plot, table, choose, canvas, download
from .eda import peer_pool,compare_company
from . import charts_3d as c, visuals as v


def render_company(panel, data_dir, artifacts):
    eligible=panel[panel.company_age.between(0,10)].copy()
    if eligible.empty:
        st.info('当前数据中，成立 0–10 年的企业数为 0。');return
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
    st.subheader(str(target['name']))
    st.caption(f'CIK {cik}　·　期末 {period}　·　最新有效版 {target.form}　·　披露 {target.filing_date}　·　名义 USD')
    st.write(company_summary(target))
    with st.container(key='strip_company'):
        a,b,c,d=st.columns(4)
        with a:
            st.metric('年营收',money(target.revenue_usd));st.caption('这一年卖出了多少钱')
        with b:
            st.metric('净利润',money(target.net_income_recent));st.caption('赚了或亏了多少钱')
        with c:
            if pd.notna(target.revenue_growth):growth=percent(target.revenue_growth,signed=True)
            elif pd.notna(target.revenue_prior) and target.revenue_prior==0:
                growth='新增营收' if target.revenue_usd>0 else ('持续为零' if target.revenue_usd==0 else '—')
            else:growth='—'
            st.metric('营收同比',growth);st.caption('收入相比上一年的变化')
        with d:
            st.metric('总资产',money(target.assets_recent));st.caption('财年末拥有多少资产')
    retrospective=read_json(artifacts/'model_card.json',{}).get('mode')=='retrospective'
    with st.expander('财务明细与版本记录'):
        details(target,artifacts)
    page=choose('company_sub',['企业定位','经营轨迹','历史与估计'],default='历史与估计')
    if page=='历史与估计':
        historical(history,target,data_dir,artifacts,retrospective)
    elif page=='企业定位':
        position(panel,target)
    else:
        trajectory(history)
    a,b=st.columns(2)
    a.link_button('阅读这份年报 ↗',target.filing_url)
    with b:
        download(history,'company_'+cik,'下载企业财务记录')


def historical(history,target,data_dir,artifacts,retrospective):
    cik,period=target.cik,target.period_end
    left,right=st.columns([1.55,1])
    with left:
        group=choose('history_series',['收入与利润','现金与债务'])
        plot(v.company_history(history,group),'company_history')
        history=history.assign(total_debt=history.short_debt_recent+history.long_debt_recent)
        fields=['revenue_usd','net_income_recent'] if group=='收入与利润' else ['cash_recent','total_debt']
        valid=int(history[fields].notna().all(axis=1).sum())
        missing=1-valid/len(history)
        lo=int(history.fiscal_year.min());hi=int(history.fiscal_year.max())
        st.caption(f'{lo}–{hi} 财年，已披露 {len(history)} 期，其中 {valid} 期两项数据齐全，缺失率 {missing:.0%}。金额为名义美元，来源 SEC。')
    with right:
        with st.container(border=True,key='estimate_panel'):
            st.subheader('本期历史拟合' if retrospective else '下一财年模型预测')
            st.caption('使用报告内上期营收、总资产和盈利状态，拟合本期营收与盈利状态。' if retrospective else
                       '输入本期营收、总资产和盈利状态，计算下一财年营收及盈利概率。')
            if st.button('查看本期历史拟合' if retrospective else '查看模型对下一财年的预测',key='show_estimate'):
                st.session_state['estimate_for']=(cik,str(period))
            if st.session_state.get('estimate_for')==(cik,str(period)):
                render_estimate(target,data_dir,artifacts,compact=True)
            else:
                st.caption('点击按钮，查看历史拟合结果。' if retrospective else '点击按钮，查看营收预测和盈利概率。')


def render_estimate(target, data_dir, artifacts, compact=False):
    card=read_json(artifacts/'model_card.json',{})
    if card.get('status')!='trained':
        st.info('模型训练结果为空，请先完成模型训练。');return
    retrospective=card.get('mode')=='retrospective'
    path=data_dir/'processed'/'model_samples.csv' if retrospective else artifacts/'asof_features.csv'
    inputs=table(path)
    if inputs.empty:st.info('模型输入文件缺失或为空，请重新生成分析结果。');return
    row=match_baselines(inputs,pd.DataFrame([target]))
    if row.empty:st.info('该财年没有模型输入记录，请选择其他财年。');return
    base=row.iloc[0]
    observation_path=data_dir/'processed'/'model_samples.csv'
    observed=inputs if retrospective else table(observation_path)
    if observed.empty:
        st.info('后续财年数据文件缺失或为空，请重新生成分析结果。');return
    observed=observed[(observed.cik==target.cik)&(pd.to_datetime(observed.period_end)==pd.Timestamp(base.period_end))]
    label_period=observed.iloc[0].label_period if len(observed) else None
    if not retrospective and (base.same_day_version_ambiguity or not forecast_eligibility(base,label_period)[0]):
        st.info('披露较晚或同日版本时序不清，暂停估计。');return
    states={task:read_json(artifacts/f'{task}_parameters.json',{}) for task in ['regression','classification']}
    if not all(states.values()):
        st.info('模型参数文件缺失，请重新训练模型。');return
    required=list(dict.fromkeys(c for state in states.values() for c in state.get('features',[])))
    if not required or pd.isna(base.company_age) or not 0<=base.company_age<=10 or row[required].isna().any(axis=None):
        st.info('请选择成立 0–10 年且营收、资产、净利润和成立日期齐全的财年。');return
    title='本报告财年的历史拟合' if retrospective else '下一财年的营收与盈利概率预测'
    if not compact:
        st.subheader(title)
    basis='拟合依据' if retrospective else '预测依据'
    st.caption(f'{basis} · 财年截至 {str(base.period_end)[:10]}，首次披露于 {str(base.filing_date)[:10]}。')
    if not retrospective and base.filing_date < FORWARD_SPLIT['test_start']:
        st.caption('该年报早于正式测试窗口。此处用冻结模型回看历史，涵盖训练或验证阶段。')
    if base.accession!=target.accession:
        st.caption('这份年报有修订。上方展示修订后的财务，估计采用首次披露的营收、资产和盈利状态。')
    if retrospective:st.caption('使用同一报告内的上一年财务，两期数据同时披露。')
    revenue_label='拟合营收' if retrospective else '预测营收'
    labels=[('regression',revenue_label),('classification','盈利概率')] if compact else [('regression','模型'+revenue_label),('classification','模型盈利概率')]
    a,b=st.columns(2)
    for (task,label),column in zip(labels,[a,b]):
        state=states[task]
        value=float(predict_saved(row,state)[0])
        column.metric(label,money(value) if task=='regression' else percent(value))
        column.caption('多元线性回归' if task=='regression' else '逻辑回归')
    if len(observed):
        actual=observed.iloc[0]
        profit='已实现盈利' if actual.profitable_target==1 else ('亏损或持平' if actual.profitable_target==0 else '净利润字段为空')
        period_label='本期记录' if retrospective else '后续记录'
        st.write(f'{period_label} · {str(actual.label_period)[:10]} 财年实际营收 {money(actual.revenue_target)}，{profit}。')
    outside=[]
    for state in states.values():
        for c,(lo,hi) in state.get('ranges',{}).items():
            if base[c]<lo or base[c]>hi:outside.append(c)
    if outside:st.warning('该企业的部分输入超出训练样本取值范围。')
    st.caption('营收为直接反变换的条件几何尺度估计，未给出个体预测区间。详见模型评估。')



def render_parameters(task, artifacts):
    coefficients=table(artifacts/'model_coefficients.csv')
    params=read_json(artifacts/f'{task}_parameters.json',{})
    if coefficients.empty or not params:
        st.info('模型系数文件缺失，请重新训练模型。');return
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
        uncertain=coefficients[(coefficients.ci_lower<=0)&(coefficients.ci_upper>=0)]
        if len(uncertain):
            st.caption('区间跨零的参数包括'+'、'.join(uncertain.feature.map(FEATURE_LABELS))+'，证据有限。')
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



def details(target,folder):
    fields=['net_margin','gross_margin','roa','cash_asset_ratio','debt_asset_ratio',
            'cash_short_debt_cover','asset_turnover']
    rows=[]
    for k in fields:
        desc=target.get(k+'_reason')
        if k=='cash_short_debt_cover' and target.short_debt_recent==0:
            desc='已披露无短债'
        rows.append({'指标':METRIC_LABELS[k],'实际值':c.fmt(k,target[k]),'缺失说明':desc})
    st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
    st.caption(f'较上年营收变动 {money(target.revenue_change_usd)}。ROA 和周转率使用两期平均资产。债务仅含已披露的长短债。')
    for k,txt in [('small_revenue_base','上期营收低于 1,000 USD，增速易受小基数影响。'),
                  ('cash_exceeds_assets','现金高于总资产，原值需核实。'),
                  ('zero_assets_positive_components','总资产为零但部分资产为正，原值需核实。')]:
        if target[k]:
            st.warning(txt)
    versions=table(folder/'version_index.csv')
    if len(versions):
        group=versions[(versions.cik==target.cik)&(versions.period_end==target.period_end)]
        st.caption(f'有效版本 {len(group)} 份。历史用最新整版，估计用首次有效披露。')
        st.dataframe(group,hide_index=True)
    issues=table(folder/'value_anomalies.csv')
    if len(issues) and issues.accession.eq(target.accession).any():
        st.dataframe(issues[issues.accession.eq(target.accession)],hide_index=True)


def position(panel,target):
    peers,rule=peer_pool(panel,target)
    pool=choose('peer_scope',['可比企业','同年全样本'])
    spatial=choose('peer_dim',['三维','二维投影'])=='三维'
    others=peers if pool=='可比企业' else cross_section(panel[panel.cik!=target.cik],target.fiscal_year)
    group=pd.concat([others,target.to_frame().T.infer_objects()],ignore_index=True)
    valid,miss,_=c.displayed(group,c.STATUS)
    if target.cik not in valid.cik.values:
        st.info('目标企业缺少营收、总资产或净利润数据，无法定位。')
    else:
        canvas(c.cloud(valid,peers=True,opacity=.35,uniform=True,highlight=target.cik,spatial=spatial),'peer_map',spatial)
        st.caption(f'橙色为目标企业。{pool}含目标共 {len(valid)} 家可定位，缺失 {miss/len(group):.1%}。坐标按有符号 log1p 压缩，刻度为美元。')
    st.subheader('可比位置')
    st.caption(f'{rule} · 排除自身后 {len(peers)} 家。规模按上期营收分组。按指标计算有效 N，少于 30 家隐藏百分位。现金和债务占比仅描述分布位置。')
    out=compare_company(panel,target)
    rows=[]
    for r in out.itertuples():
        rows.append({'指标':METRIC_LABELS[r.metric],'本企业':c.fmt(r.metric,r.company_value),
                     'P25':c.fmt(r.metric,r.peer_p25),'中位数':c.fmt(r.metric,r.peer_median),
                     'P75':c.fmt(r.metric,r.peer_p75),'有效 N':r.valid_n,
                     '百分位':f'{r.percentile:.1f}%' if pd.notna(r.percentile) else '—'})
    st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
    download(out,'peer_comparison')


def trajectory(history):
    if len(history)<2:
        st.info('仅有一期披露，尚无跨年轨迹。')
        return
    periods=history.period_end.tolist()
    end=st.select_slider('观察至财年末',options=periods,value=periods[-1],key='through_'+history.cik.iloc[0])
    spatial=choose('track_dim',['三维','二维投影'])=='三维'
    d=history[history.period_end<=end]
    valid,miss,_=c.displayed(d,c.STATUS)
    if not len(valid):
        st.info('该区间缺乏完整三维坐标。')
        return
    canvas(c.cloud(valid,trajectory=True,spatial=spatial),'trajectory',spatial)
    st.caption(f'本企业全部年龄段，{len(valid)} 期可定位，缺失 {miss/len(d):.1%}。橙色是最后可定位财年，断线表示不连续。金额按有符号 log1p 压缩。')
