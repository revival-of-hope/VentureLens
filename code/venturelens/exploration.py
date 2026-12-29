"""Descriptive cross sections, immutable audit flow and distribution views."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from .config import FIELDS, FREEZE_DATE
from .presentation import METRIC_LABELS as LABELS, cross_section, annual_trend, money, percent
from .eda import cohort_groups
from .panel import task_gate, CORE
from .theme import table, choose, space, strip, plot, download, canvas, rebuild
from . import charts_3d as c, visuals as v

SCENES = {'经营状态':c.STATUS,'成长与盈利':c.GROWTH,'财务结构':c.STRUCTURE}
TASKS = {'营收回归':'regression','盈利分类':'classification'}


def audited_flow(flow, samples, task):
    counts = flow.rows.astype(int).tolist()
    remaining = samples[samples.split.isin(['train','validation','test'])]
    _, valid = task_gate(remaining,task,CORE)
    counts += [len(samples),len(remaining),len(valid)]
    steps = ['全部申报','一对一合并','年度报告','有效版本','公司财年','初创公司财年','前瞻配对','时间划分','建模完整案例']
    why = ['SEC 季度申报','按 accession 对齐三张表','仅 C-AR 与 C-AR/A',
           '隔离共同发行、日期异常及撤回冲突','同一公司期末取最新整版','期末年龄 0–10 年',
           '首次有效版为基线，连续且下一期末晚于披露','清除下一窗口开始时仍未知的标签',
           '三项输入及任务目标均有效，含训练、验证、测试']
    d = pd.DataFrame({'阶段':steps,'处理前':[counts[0]]+counts[:-1],'保留':counts,'原因':why})
    d['排除'] = d.处理前-d.保留
    d['保留比例'] = d.保留/d.处理前.where(d.处理前>0)
    return d[['阶段','处理前','保留','排除','保留比例','原因']], valid


def quality(panel, flow, samples, data, folder):
    if flow.empty or samples.empty or not samples['mode'].eq('forward').all():
        st.info('前瞻审计资料暂缺，请先检查可行性。')
        rebuild()
        return
    task = TASKS[choose('flow_task',list(TASKS))]
    d, valid = audited_flow(flow, samples, task)
    left,right=space('audit')
    with left:
        fig = go.Figure(go.Funnel(y=d.阶段,x=d.保留,texttemplate='%{value:,.0f}',textposition='outside',
            cliponaxis=False,connector=dict(fillcolor='#d4dfeb',line_width=0),
            marker=dict(color=['#163c67','#194878','#235890','#316dad','#3981bd','#349698','#23938d','#178176','#0a7166']),
            customdata=d[['处理前','排除','保留比例','原因']].values.tolist(),
            hovertemplate='%{y}<br>原有 %{customdata[0]} · 剔除 %{customdata[1]}<br>保留 %{x} · %{customdata[2]:.1%}<br>%{customdata[3]}<extra></extra>'))
        plot(v.finish(fig,435).update_layout(margin=dict(r=66)), 'funnel')
    with right:
        st.subheader('从申报到模型')
        st.write(f'每个财年保留一份有效年报。{len(samples):,} 条前瞻配对中，有 {samples.split.eq("purged").sum()} 条在分界日尚未披露标签。')
        for name, label in [('train','训练'),('validation','验证'),('test','测试')]:
            st.write(f'{label}集　**{valid.split.eq(name).sum():,}** 条')
        st.caption('描述采用最新整版。前瞻配对从首次有效披露重新构建，年龄按基线时点计算。')
        download(d,'flow')
    st.dataframe(d.assign(保留比例=d.保留比例.map(percent)), hide_index=True, width='stretch')
    st.subheader('字段可用性与原值')
    scope = st.selectbox('字段范围',['完整公司财年','初创公司财年'])
    frame = panel if scope.startswith('完整') else panel[panel.startup]
    q = frame[c.FIELDS]
    names = [LABELS[k] for k in q]
    fig = go.Figure()
    for name,values,color in [('缺失或不可计算',q.isna().mean(),c.RED),('有效零值',q.eq(0).mean(),c.TEAL)]:
        fig.add_bar(y=names,x=values,orientation='h',name=name,marker_color=color,
                    hovertemplate='%{y} · %{x:.2%}<extra>'+name+'</extra>')
    plot(v.finish(fig,490).update_xaxes(tickformat='.0%'),'missing')
    st.caption(f'{scope} N={len(q):,}，两项均以全部记录为分母。缺失率最高的是{LABELS[q.isna().mean().idxmax()]}，占 {q.isna().mean().max():.1%}。')
    raw = table(data/'source/form_c_disclosure.csv')
    anomalies = table(folder/'value_anomalies.csv')
    if not raw.empty:
        selected = st.selectbox('在相同 accession 上核对清洗效果',['revenue','assets','net_income','cash','cogs'],
                                format_func=lambda x:dict(revenue='营收',assets='总资产',net_income='净利润',cash='现金',cogs='销售成本')[x])
        key = selected+'_recent'
        before = pd.to_numeric(raw.set_index('ACCESSION_NUMBER')[FIELDS[selected][0]].reindex(frame.accession),errors='coerce')
        orig = before[np.isfinite(before)]
        clean = frame[key].dropna()
        fig=go.Figure()
        for n,a,color in [('原始披露',orig,c.RED),('分析值',clean,c.TEAL)]:
            fig.add_box(x=np.sign(a)*np.log1p(abs(a)),y=[n]*len(a),name=n,customdata=a,
                      orientation='h',boxpoints='outliers',marker_color=color,showlegend=False,
                        hovertemplate='USD %{customdata:,.2f}<extra>'+n+'</extra>')
        plot(v.finish(fig,245).update_xaxes(title='有符号 log1p（USD）· 须外点为分布极端值'),'cleaning')
        st.caption(f'固定 {len(frame):,} 个最新版本。原始有限值 {len(orig):,}，清洗后 {len(clean):,}，清洗后缺失率 {1-len(clean)/len(frame):.2%}。负营收、负资产等未经确认的值隔离，原值可追溯。')
        examples = frame[frame.revenue_usd.eq(0)&frame.net_income_recent.lt(0)]
        if len(examples):
            r=examples.iloc[0]
            st.write(f'例如 {r["name"]}（{r.period_end}）营收为零，净亏损 {money(-r.net_income_recent)}。保留这条经营记录，净利润率因分母为零留空。')
            st.link_button('核对该企业年报',r.filing_url)
    excluded=table(folder/'excluded_reports.csv')
    versions=table(folder/'version_index.csv')
    withdrawals=table(folder/'withdrawal_audit.csv')
    st.subheader('异常与版本审计')
    st.caption(f'全量有效版本 {len(versions):,}，其中修订 {versions.form.eq("C-AR/A").sum() if len(versions) else 0} 条。撤回记录 {len(withdrawals)} 条，年度排除记录 {len(excluded)} 条。撤回关联不清时保守排除相关财年。')
    if len(anomalies):
        st.dataframe(anomalies[anomalies.field.isin(['revenue_recent','assets_recent'])],hide_index=True,height=210)
        download(anomalies,'anomalies','下载全部异常记录')
    with st.expander('排除原因、版本与离线重建'):
        for name,t in [('年度报告排除',excluded),('撤回申报',withdrawals),('原始字段解析',table(folder/'numeric_parsing.csv')),
                       ('后续披露差异',table(folder/'followup_selection.csv'))]:
            if not t.empty:
                st.write(name)
                st.dataframe(t,hide_index=True,height=190)
        st.caption('未进入后续样本可能源于申报中止、迟报或观察窗口结束。结构化披露未经逐家审计。')
        rebuild()


def correlations(frame, fields, labels, key):
    method=choose(key,['Spearman','Pearson'])
    x=frame[fields]
    valid=x.notna().astype(int)
    count=valid.T @ valid
    corr=x.corr(method=method.lower())
    names=[labels[k] for k in fields]
    text=[[f'{r:.2f}<br>n={n}' if np.isfinite(r) else f'—<br>n={n}' for r,n in zip(rs,ns)]
          for rs,ns in zip(corr.to_numpy(),count.to_numpy())]
    fig=go.Figure(go.Heatmap(z=corr,x=names,y=names,text=text,texttemplate='%{text}',zmin=-1,zmax=1,
            colorscale=[[0,'#c4524c'],[.5,'#f7fafc'],[1,'#168a87']],showscale=False,
            hovertemplate='%{x} × %{y}<br>%{text}<extra></extra>'))
    plot(v.finish(fig, max(300,len(fields)*66)).update_yaxes(autorange='reversed'),key+'_map')
    pairs=corr.where(np.triu(np.ones(corr.shape),1).astype(bool)).stack()
    if len(pairs):
        a,b=pairs.abs().idxmax()
        st.caption(f'绝对相关最高的一对为{labels[a]}与{labels[b]}，{method} 系数 {corr.at[a,b]:.3f}，有效 {count.at[a,b]} 条，缺失 {1-count.at[a,b]/len(x):.1%}。相关分析仅描述共同变化。')
    else:
        st.info('样本太少或变量没有变化，无法计算有效相关系数。')


def distribution(d, history):
    def note(key):
        s=d[key].dropna()
        return f'有效 {len(s):,} 家，缺失 {1-len(s)/len(d):.1%}，中位数 {c.fmt(key,s.median())}。'
    a,b=st.columns(2)
    with a:
        st.subheader('正营收分布')
        plot(v.revenue_distribution(d),'hist_rev')
        st.caption(note('revenue_usd')+f'正值按对数分箱，零营收另计 {d.revenue_usd.eq(0).sum()} 家。')
        st.subheader('净利润分布')
        s=d.net_income_recent.dropna()
        fig=go.Figure()
        for x,color,title in [(s[s<=0],c.RED,'亏损或持平'),(s[s>0],c.TEAL,'盈利')]:
            fig.add_histogram(x=np.sign(x)*np.log1p(abs(x)),name=title,marker_color=color)
        plot(v.finish(fig,320).update_xaxes(title='有符号 log1p（净利润 USD）').update_yaxes(title='企业数'),'hist_ni')
        st.caption(note('net_income_recent')+f'净亏损 {s.lt(0).sum()} 家。')
    with b:
        st.subheader('盈利企业比例')
        plot(v.profit_share(d),'share')
        st.caption(f'净利润有效 {d.profitable.count()} 家，缺失 {d.profitable.isna().mean():.1%}，其中 {percent(d.profitable.mean())} 实现正净利润。')
        st.subheader('营收增长率与极端值')
        s=d.revenue_growth.dropna()
        fig=go.Figure(go.Box(x=np.sign(s)*np.log1p(abs(s)),customdata=s,marker_color=c.BLUE,name='同比',
            hovertemplate='%{customdata:.1%}<extra></extra>'))
        plot(v.finish(fig,320).update_xaxes(title='有符号 log1p（同比小数）'),'growth_box')
        st.caption(note('revenue_growth')+f'上期营收在 (0, 1,000) 美元的有 {d.small_revenue_base.sum()} 家，从零转正 {int(d.new_revenue.sum())} 家。')
    st.subheader('增长与利润率四象限')
    pairs,missing,hidden=c.displayed(d,c.GROWTH[:2],0 if st.toggle('展示全部极端比率') else .01)
    if len(pairs):
        plot(v.landscape(pairs,'增长与盈利',full=True),'quadrant')
        st.caption(f'气泡大小随总资产变化。有效 {len(d)-missing} 家，缺失 {missing/len(d):.1%}，隐藏两轴 P1–P99 外 {hidden} 家。图内增长且盈利 {((pairs.revenue_growth>0)&(pairs.net_margin>0)).sum()} 家。')
    else:
        st.info('所选样本缺乏可用的增长率与利润率组合。')
    st.subheader('不同年龄组的经营表现')
    by=cohort_groups(d).groupby('age_group',observed=True).agg(n=('cik','size'),valid=('revenue_usd','count'),
                  median_rev=('revenue_usd','median'),share=('profitable','mean'),profit_n=('profitable','count'))
    if len(by):
        fig=go.Figure(go.Bar(x=by.index.astype(str),y=by.median_rev,marker_color=c.TEAL,
                customdata=by[['valid','profit_n','share']].values.tolist(),hovertemplate='%{x} 年 · 营收中位数 $%{y:,.0f}<br>营收 n=%{customdata[0]} · 盈利 %{customdata[2]:.1%} (n=%{customdata[1]})<extra></extra>'))
        plot(v.finish(fig,280).update_xaxes(title='期末年龄 · 年',type='category').update_yaxes(title='营收中位数 · USD'),'age')
        st.caption(f'年龄与营收均有效 {by.valid.sum()} 家，缺失 {1-by.valid.sum()/len(d):.1%}，各组中位数从 {money(by.median_rev.min())} 到 {money(by.median_rev.max())}。')
    st.subheader('各财年营收与四分位区间')
    t=annual_trend(history)
    plot(v.trend_chart(t),'annual')
    st.caption(f'沿用年龄、规模和盈亏条件，跨 {t.fiscal_year.min()}–{t.fiscal_year.max()} 财年。有效 {t.valid_n.sum()} 条，缺失 {1-t.valid_n.sum()/len(history):.1%}。阴影为 P25–P75，每年样本构成不同，跨年金额未调整通胀。')
    download(t,'annual')


def explore_space(d):
    left,right=space('market')
    with right:
        preset=st.selectbox('分析空间',list(SCENES)+['自定义'])
        keys=SCENES.get(preset,[])
        if not keys:
            keys=[]
            for i,name in enumerate('XYZ'):
                choices=[k for k in c.FIELDS if k not in keys]
                keys.append(st.selectbox(name+' 轴',choices,format_func=LABELS.get,key='axis_'+name))
        color=st.selectbox('颜色',['profitable']+c.FIELDS,index=1+c.FIELDS.index('company_age') if preset=='成长与盈利' else 0,
                           format_func=LABELS.get,key='color_'+preset)
        trim=st.selectbox('显示范围',[0,.01,.05], index=int(preset in ['成长与盈利','财务结构']),
                          format_func={0:'全部观测',.01:'各轴 P1 – P99',.05:'各轴 P5 – P95'}.get,key='trim_'+preset)
        scale=choose('scale',['对数压缩','原始尺度'])
        spatial=choose('market_mode',['三维','二维投影'])=='三维'
        valid,miss,_=c.displayed(d,keys+[color])
        shown,_,hidden=c.displayed(valid,keys,trim)
        names=shown.set_index('cik')['name'].to_dict()
        picked=st.selectbox('高亮企业',list(names),index=None,placeholder='搜索名称或 CIK',
                          format_func=lambda k:f'{names[k]} · {k}',key='highlight') if len(shown) else None
        with st.expander('点大小与透明度'):
            uniform=st.toggle('统一大小',value=False)
            size=st.slider('点半径',2,10,5)
            opacity=st.slider('不透明度',.1,1.,.72,.01)
        download(shown,'observations')
    with left:
        st.subheader(' × '.join(LABELS[k] for k in keys[:3 if spatial else 2]))
        st.caption(f'完整 {len(valid):,} 家　·　缺失 {miss} 家 ({miss/len(d):.1%})　·　范围外 {hidden} 家　·　绘制 {len(shown):,} 家')
        if shown.empty:
            st.info('没有同时具备所选指标的记录，请调整坐标或筛选条件。')
            return
        fig=c.cloud(shown,keys,color,scale=='对数压缩',opacity,size,uniform,picked,spatial=spatial)
        canvas(fig,'market_'+str(spatial)+'_'.join(keys),spatial)
        st.caption('对数压缩采用 sign(x) × ln(1+|x|)，刻度还原原值。点大小默认按资产对数缩放。' if scale=='对数压缩' else '坐标使用原始尺度，极端观测可能压缩其他点。')
        st.write(f'图中企业营收中位数 {money(shown.revenue_usd.median())}，净利润为正的占 {percent(shown.profitable.mean())}（有效 {shown.profitable.count()} 家）。')
        if keys!=c.STATUS:
            st.caption('图中中位数　'+'　·　'.join(LABELS[k]+' '+c.fmt(k,shown[k].median()) for k in keys))
        if keys==c.GROWTH:
            st.caption('透明平面表示零增长、零利润率和零 ROA。象限仅描述经营状态。')
        if keys==c.STRUCTURE:
            st.caption('债务仅含披露的长短债。现金和债务占比应结合企业资金需求解释。')
        if picked:
            r=shown[shown.cik==picked].iloc[0]
            st.link_button(f'{r["name"]} · 核对原始年报',r.filing_url)


def render_exploration(panel,data,folder):
    flow=table(folder/'sample_flow.csv')
    samples=table(data/'processed/model_samples.csv')
    young=panel[panel.startup]
    strip('main',[('原始申报',f'{flow.rows.iloc[0]:,}' if len(flow) else '暂缺'),('有效公司财年',f'{len(panel):,}'),
           ('独立企业',f'{panel.cik.nunique():,}'),('初创企业',f'{young.cik.nunique():,}'),
           ('前瞻配对',f'{samples["mode"].eq("forward").sum():,}' if len(samples) else '暂缺'),
           ('申报覆盖',f'{panel.source_quarter.min()[:4]}–{panel.source_quarter.max()[:4]}')])
    page=choose('explore',['三维探索','清洗与质量','经营分布','相关性'])
    if page=='清洗与质量':
        quality(panel,flow,samples,data,folder)
        return
    years=sorted(panel.fiscal_year.unique(),reverse=True)
    a,b,e,f=st.columns([1,1.3,1.6,1.3])
    year=a.selectbox('财年',years,index=next((i for i,y in enumerate(years) if y<int(FREEZE_DATE[:4])),0),key='fy')
    age=b.selectbox('企业年龄',['0–10 年','0–5 年','0–2 年','>2–5 年','>5–10 年','不限年龄'])
    scale=e.selectbox('本期营收 · USD',['所有规模','零营收','(0, 10万]','(10万, 100万]','>100万'])
    status=f.selectbox('净利润',['全部状态','盈利','亏损','盈亏平衡','亏损或持平'])
    h=cross_section(panel)
    r,ag,ni=h.revenue_usd,h.company_age,h.net_income_recent
    mask={'0–10 年':ag.between(0,10),'0–5 年':ag.between(0,5),'0–2 年':ag.between(0,2),
          '>2–5 年':(ag>2)&(ag<=5),'>5–10 年':(ag>5)&(ag<=10)}.get(age,h.cik.notna())
    mask &= {'零营收':r==0,'(0, 10万]':(r>0)&(r<=1e5),'(10万, 100万]':(r>1e5)&(r<=1e6),'>100万':r>1e6}.get(scale,True)
    mask &= {'盈利':ni>0,'亏损':ni<0,'盈亏平衡':ni==0,'亏损或持平':ni<=0}.get(status,True)
    h=h[mask]
    d=h[h.fiscal_year==year]
    if d.empty:
        st.info('当前条件没有匹配企业，请放宽筛选。')
        return
    if page=='三维探索':
        explore_space(d)
    else:
        st.caption(f'SEC · {year} 财年 · {age} · {len(d)} 家 · 同年多期末取末次')
        if page=='经营分布':
            distribution(d,h)
        else:
            correlations(d,c.STATUS+c.GROWTH+c.STRUCTURE,LABELS,'correlation')
        download(d,'cross_section')
