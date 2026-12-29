"""Read-only held-out scores, diagnostics, historical comparisons and extra origins."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from .theme import plot, canvas, strip, choose, download, table
from .storage import read_json
from .presentation import FEATURE_LABELS, classification_counts, money, percent
from .views import render_parameters
from . import visuals as v, charts_3d as c

METRICS={'log_r2':'log R²','usd_mae':'MAE · USD','usd_rmse':'RMSE · USD','usd_median_ae':'绝对误差中位数 · USD',
         'roc_auc':'ROC-AUC','pr_ap':'AP','brier':'Brier','accuracy':'Accuracy','precision':'Precision',
         'recall':'Recall','f1':'F1'}
METHODS={'model':'正式模型','baseline':'基准','current_state_rule':'沿用盈利状态'}


def formatted(metric,value):
    return f'{value:,.0f}' if metric.startswith('usd') else f'{value:.4f}'


def scores(metrics,reg):
    main=metrics[(metrics.variant=='complete_case')&(metrics.split=='test')&metrics.estimator.isin(METHODS)]
    pivot=main.pivot(columns='estimator',index='metric',values='value')
    keys=['log_r2','usd_mae','usd_rmse','usd_median_ae'] if reg else ['roc_auc','pr_ap','brier','f1']
    strip('test',[(METRICS[k],formatted(k,pivot.at[k,'model'])) for k in keys])
    methods={**METHODS,'baseline':'沿用营收' if reg else '训练盈利比例'}
    rows=[]
    for key in METRICS:
        if key in pivot.index:
            row={'指标':METRICS[key]}
            for est in methods:
                if est in pivot:
                    row[methods[est]]=formatted(key,pivot.at[key,est])
            row['模型减基准']=formatted(key,pivot.at[key,'model']-pivot.at[key,'baseline'])
            rows.append(row)
    st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
    if reg:
        delta=pivot.model-pivot.baseline
        st.write(f'相对营收持平，模型 log R² 变化 {delta.log_r2:+.3f}，美元 MAE 变化 {delta.usd_mae:+,.0f}。误差越小越好，两个尺度衡量的表现不同。')
    else:
        delta=pivot.model-pivot.current_state_rule
        st.write(f'相对沿用盈利状态，AUC 变化 {delta.roc_auc:+.4f}，Brier 变化 {delta.brier:+.4f}，F1 变化 {delta.f1:+.4f}。Brier 越低，概率与真实标签的平方偏差越小。')
    return pivot


def reg_plots(d,folder,diag,retro):
    a,b=st.columns(2)
    with a:
        plot(v.predicted_actual(d),'fit')
        st.caption(f'等比例 log1p 坐标，虚线为完全准确。测试残差中位数 {d.residual_log.median():+.3f}。')
    with b:
        plot(v.simple_error_bars(d.predicted_usd.sub(d.revenue_target).abs().mean(),
             d.baseline_revenue.sub(d.revenue_target).abs().mean(),retro),'errors')
        st.caption('绝对误差按记录平均，保留实际零收入和大额误差。')
    state=read_json(folder/'regression_parameters.json',{})
    if state and not retro:
        with st.expander('固定资产输入的二维预测曲线'):
            plot(v.regression_curve(state),'curve')
            st.caption('本期 log1p 资产固定在训练均值，横轴为营收。两条线分别固定盈利状态。')


def residuals(d,folder,diag,data):
    st.caption(f'训练调整 R² {diag["train_adjusted_r2"]:.3f}，Breusch–Pagan 检验 p={diag["bp_pvalue"]:.2g}。系数区间采用 CIK 聚类稳健标准误，以下误差图使用测试记录。')
    left,right=st.columns(2)
    with left:
        st.subheader('残差与拟合值')
        fig=go.Figure(go.Scatter(x=d.model_prediction,y=d.residual_log,mode='markers',
            text=d.cik,marker=dict(color=c.BLUE,opacity=.65),hovertemplate='CIK %{text}<br>拟合 %{x:.2f} · 残差 %{y:.2f}<extra></extra>'))
        fig.add_hline(y=0,line_dash='dot')
        plot(v.finish(fig,300).update_xaxes(title='拟合 log1p 营收').update_yaxes(title='实际减拟合 · log'),'residual')
        st.caption(f'实际高于估计的有 {d.residual_log.gt(0).sum()} 条。')
        st.subheader('残差分布')
        plot(v.finish(go.Figure(go.Histogram(x=d.residual_log,marker_color=c.TEAL)),300).update_xaxes(title='log 残差').update_yaxes(title='记录数'),'res_hist')
        st.caption(f'残差 P25–P75 为 {d.residual_log.quantile(.25):.2f} 至 {d.residual_log.quantile(.75):.2f}。')
    with right:
        st.subheader('正态 Q-Q 图')
        qq=table(folder/'qq_data.csv')
        if len(qq):
            fig=go.Figure(go.Scatter(x=qq.theoretical,y=qq.residual_quantile,mode='markers',marker_color=c.BLUE,showlegend=False))
            x=qq.theoretical.to_numpy()
            fig.add_scatter(x=x,y=x*d.residual_log.std()+d.residual_log.mean(),mode='lines',line=dict(dash='dot',color=c.RED),showlegend=False)
            plot(v.finish(fig,300).update_xaxes(title='标准正态分位数').update_yaxes(title='log 残差分位数'),'qq')
            st.caption(f'按残差均值和标准差画参考线，尾部偏离提示正态近似有限。N={len(qq)}。')
        st.subheader('按基线营收比较 MAE')
        g=pd.cut(d.baseline_revenue,[-1,0,1e5,1e6,np.inf],labels=['零','≤10万','10万–100万','>100万'])
        errors=pd.DataFrame({'模型':abs(d.predicted_usd-d.revenue_target),'持平':abs(d.baseline_revenue-d.revenue_target)})
        means=errors.groupby(g,observed=True).mean()
        counts=errors.groupby(g,observed=True).size()
        fig=go.Figure()
        for k in means:
            fig.add_bar(x=means.index.astype(str),y=means[k],name=k,customdata=counts,hovertemplate='%{x} · n=%{customdata}<br>MAE $%{y:,.0f}<extra>'+k+'</extra>')
        plot(v.finish(fig,300).update_yaxes(title='USD'),'scale_error')
        st.caption(f'模型 MAE 最高的营收组为 {means.模型.idxmax()} 美元，组内 {counts.loc[means.模型.idxmax()]} 条。')
    st.subheader('三维误差空间')
    samples=table(data/'processed/model_samples.csv')
    if samples.empty:
        st.info('缺少资产输入，无法绘制。')
        return
    q=d.merge(samples[['sample_id','log_assets']],on='sample_id',validate='one_to_one')
    value=choose('error_type',['对数残差','绝对误差 · USD'])
    spatial=choose('error_dim',['三维','二维投影'])=='三维'
    z=q.residual_log if value=='对数残差' else abs(q.predicted_usd-q.revenue_target)
    args=dict(x=np.log1p(q.baseline_revenue),y=q.log_assets,mode='markers',
              marker=dict(color=z,colorscale='RdBu' if value=='对数残差' else 'Oranges',
                          cmid=0 if value=='对数残差' else None,size=5 if spatial else 9,showscale=True,colorbar_len=.6),
              text=q.cik,customdata=z,hovertemplate='CIK %{text}<br>'+value+' %{customdata:,.3f}<extra></extra>')
    axes=[dict(title=x) for x in ['本期营收 · log1p','本期资产 · log1p',value]]
    fig=(c.scene(go.Figure(go.Scatter3d(z=z,**args)),axes) if spatial else
         v.finish(go.Figure(go.Scattergl(**args))).update_xaxes(**axes[0]).update_yaxes(**axes[1]))
    canvas(fig,'error_space',spatial)
    st.caption(f'N={len(q)}。颜色表示{value}，范围 {z.min():,.2f} 至 {z.max():,.2f}。金额误差未截尾。')


def classify(d,threshold,retro):
    cnt=classification_counts(d.profitable_target,d.model_prediction,threshold)
    base=classification_counts(d.profitable_target,d.profitable_t,.5)
    a,b=st.columns(2)
    with a:
        plot(v.simple_classification_bars(cnt,base,retro),'test_counts')
    with b:
        tp,fp,fn=cnt['identified'],cnt['false_positive'],cnt['missed']
        st.subheader('正式阈值下的混淆矩阵')
        plot(v.confusion_chart([[len(d)-tp-fp-fn,fp],[fn,tp]]),'test_matrix')
    st.write(f'阈值 {threshold:.2f}，实际盈利 {cnt["actual_profitable"]} 条。正确识别了 {tp} 条，漏判 {fn} 条，另有 {fp} 条误报。')
    if base==cnt:
        st.caption('本次测试中，两种方法的混淆计数相同。')


def class_diagnostics(d,folder,diag):
    curves=table(folder/'classification_curves.csv')
    if curves.empty:
        st.info('曲线数据为空。')
        return
    status=lambda flag: '已收敛' if flag else '未确认收敛'
    st.caption(f'L2 {status(diag["converged"])} · GLM {status(diag.get("glm_converged"))} · 正式阈值 {diag["threshold"]:.2f}。')
    for i,kind in enumerate(['ROC','PR','校准','阈值响应']):
        if i%2==0:
            a,b=st.columns(2)
        with (a if i%2==0 else b):
            st.subheader(kind)
            if kind!='阈值响应':
                plot(v.curve_chart(curves,kind),'curve_'+kind)
                info={'ROC':'观察不同误报率下的盈利识别率，虚线对应随机排序。',
                      'PR':f'查准率与召回率的关系。AP 用平均精确率计算，正类比例 {d.profitable_target.mean():.1%}。',
                      '校准':'按预测概率分位分箱。点在虚线上方表示该组实际盈利比例更高，小样本下校准精度有限。'}
                st.caption(info[kind])
            else:
                grid=np.linspace(0,1,101)
                pred=d.model_prediction.to_numpy()[:,None]>=grid
                y=d.profitable_target.to_numpy()[:,None]
                tp=(pred*y).sum(axis=0)
                pr=tp/np.maximum(pred.sum(axis=0),1)
                rec=tp/max(1,y.sum())
                fig=go.Figure()
                for name,values in [('Precision',pr),('Recall',rec),('F1',2*tp/np.maximum(pred.sum(axis=0)+y.sum(),1))]:
                    fig.add_scatter(x=grid,y=values,mode='lines',name=name)
                fig.add_vline(x=diag['threshold'],line_dash='dot')
                plot(v.finish(fig,300).update_xaxes(title='分类阈值').update_yaxes(tickformat='.0%'),'thresholds')
                st.caption('虚线标出验证集确定的阈值。测试曲线仅作展示，分母为零记 0。')


def inference(task,folder):
    coef=table(folder/'model_coefficients.csv')
    if coef.empty:
        st.info('模型系数文件缺失或为空。')
        return
    render_parameters(task,folder)
    st.caption('置信区间为 95%，按企业聚类。每一单位对应一个训练标准差，包括二元盈利状态。')
    if task=='classification':
        st.caption('区间来自无惩罚 GLM，仅用于参数解释。L2 分类器用于概率预测。')
        plot(v.coefficients_chart(coef,'classification'),'or_ci')
    beta=coef[coef.task==task].assign(task='regression')
    plot(v.coefficients_chart(beta,'regression'),'coef_ci')
    st.dataframe(coef[coef.task==task],hide_index=True,width='stretch')


def compare(task,folder,total):
    d=table(folder/'model_simplification_comparison.csv')
    if d.empty:
        st.info('缺少同一测试样本的精简前后对照。')
        return
    d=d[d.task==task]
    if d.empty:
        st.info('本任务缺少共同测试样本。')
        return
    n=d.n.iloc[0]
    st.subheader('五项输入与三项输入的共同样本对照')
    st.write(f'本图使用 **{n} 条共同测试记录**（{d.companies.iloc[0]} 家），正式测试使用 **{total} 条**。')
    for key,label in [('previous','原模型'),('simplified','精简模型')]:
        r=d[d.estimator==key].iloc[0]
        st.caption(label+'　'+'、'.join(FEATURE_LABELS[k] for k in r.features.split(','))+(f'　阈值 {r.threshold:.2f}' if pd.notna(r.threshold) else ''))
    pivot=d.pivot(index='metric',columns='estimator',values='value')
    changes=(pivot.simplified-pivot.previous)/pivot.previous.abs().where(pivot.previous.ne(0))
    fig=go.Figure(go.Bar(x=changes,y=[METRICS[k] for k in pivot.index],orientation='h',marker_color=c.BLUE,
                         texttemplate='%{x:+.1%}',textposition='auto'))
    plot(v.finish(fig,350).update_xaxes(title='相对原模型的变化',tickformat='.0%'),'delta')
    rows=[{'指标':METRICS[k],'原模型':formatted(k,r.previous),'精简后':formatted(k,r.simplified),'变化':percent(changes[k],True)} for k,r in pivot.iterrows()]
    st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
    st.caption('误差和 Brier 降低更好。对照涉及特征组成、训练覆盖与分类阈值，难以单独判断各项影响。')
    old=read_json(folder/'previous_model_parameters.json',{}).get('tasks',{}).get(task)
    new=read_json(folder/f'{task}_parameters.json')
    if old and new:
        st.subheader('预测系数的变化')
        fig=go.Figure()
        for name,state in [('原模型',old),('精简后',new)]:
            fig.add_bar(name=name,x=[FEATURE_LABELS[k] for k in state['columns']],y=state['coefficients'][1:])
        plot(v.finish(fig,310).update_yaxes(title='各自标准化系数'),'coef_diff')
        st.caption('各模型按各自训练样本标准化。未纳入的输入没有系数，比较时需考虑标准化尺度的差异。')
    if task=='classification':
        diag=read_json(folder/'classification_diagnostics.json')
        st.caption('各候选 C 的验证 Brier，按最小得分固定正则强度。')
        st.dataframe(pd.DataFrame(diag['validation_tuning'])[['C','validation_brier']],hide_index=True)
    download(d,'common_test')


def rolling(task,folder):
    record=read_json(folder/'rolling_validation.json',{})
    if not record.get('folds') or 'baseline_year' not in record['folds'][0]:
        st.info('请运行 uv run --frozen python code/rolling_validation.py 重建基线窗口。')
        return
    st.write(record['design'])
    f=[x for x in record['folds'] if x['task']==task]
    rows=[]
    for x in f:
        reason=x['reason'].replace('train','训练集').replace('validation','验证集').replace('test','测试集')
        row={'基线年':str(x['baseline_year']),'训练':x['train_n'],'验证':x['validation_n'],'测试':x['test_n'],
             '时间剔除':x['purged'],'训练末标签':x['train_label_max'] or '—','验证末标签':x['validation_label_max'] or '—',
             '状态':reason or '通过'}
        if x['classes']:
            row['各段少数类']=' / '.join(str(min(x['classes'][k].values())) for k in ['train','validation','test'])
        rows.append(row)
    st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
    metrics=pd.DataFrame([m for m in record['metrics'] if m['task']==task])
    if metrics.empty:
        st.info('所有窗口均未达到门槛。')
        return
    st.caption(f'可评估 {metrics.baseline_year.nunique()} 折。每折独立拟合，间隔年和披露滞后使部分标签无法使用。窗口与正式测试有重叠。')
    for column,(metric,part) in zip(st.columns(2),metrics.groupby('metric')):
        with column:
            st.subheader(METRICS[metric])
            fig=go.Figure()
            for name,r in part.groupby('estimator'):
                label={'model':'当折重拟合','baseline':'持平' if task=='regression' else '常数概率',
                       'current_state_rule':'沿用盈利状态'}[name]
                fig.add_bar(x=r.baseline_year.astype(str),y=r.value,name=label,texttemplate='%{y:.4~g}')
            plot(v.finish(fig,340).update_xaxes(type='category',title='基线披露年'),'rolling_'+metric)
            st.caption(f'模型各折等权平均 {formatted(metric,part[part.estimator=="model"].value.mean())}。')
    download(metrics,'rolling')


def render_evaluation(data,folder,card):
    retro=card.get('mode')=='retrospective'
    if retro:
        st.info('当前为报告内两期财务的历史关联分析。')
    revenue_label='营收拟合' if retro else '营收预测'
    how=choose('model_task',[revenue_label,'盈利判断'])
    reg=how==revenue_label
    task='regression' if reg else 'classification'
    d=table(folder/f'{task}_predictions.csv')
    metrics=table(folder/'model_metrics.csv')
    diag=read_json(folder/f'{task}_diagnostics.json',{})
    if not metrics.empty:
        metrics=metrics[metrics.task==task]
    if d.empty or metrics.empty or not ((metrics.variant=='complete_case') & (metrics.split=='test')).any():
        st.info('该模型没有测试记录，请重新训练模型。')
        return
    threshold=diag.get('threshold')
    if not reg and (type(threshold) not in (int,float) or not 0<=threshold<=1):
        st.info('模型分类阈值缺失或超出范围，请重新训练模型。')
        return
    if not reg and ('profitable_t' not in d or d.profitable_t.isna().any()):
        st.info('测试记录缺少基线盈利状态，请重新生成分析结果。')
        return
    if not diag.get('split_ranges'):
        st.info('模型诊断文件缺少时间划分记录。')
        return
    ranges=diag['split_ranges']
    sections=['基准对照','模型诊断','参数解读','精简对照']
    if not retro:
        sections.append('滚动验证')
    section=choose('eval_section',sections)
    if section=='滚动验证':
        st.subheader('额外滚动验证 · 按基线披露年重新拟合')
    else:
        st.markdown(f'**正式测试集结果：{len(d)} 条记录，来自 {d.cik.nunique()} 家企业。**　训练 {ranges["train"]["n"]} 条　/　验证 {ranges["validation"]["n"]} 条')
        st.caption(f'基线披露 {d.filing_date.min()} 至 {d.filing_date.max()}。与训练集重叠 {diag.get("train_test_overlapping_companies")} 家，使用不同年度。全部测试记录均有任务目标与三项输入。')
    if section=='基准对照':
        scores(metrics,reg)
        if reg:
            reg_plots(d,folder,diag,retro)
        else:
            classify(d,threshold,retro)
        with st.expander('时间划分、敏感性与模型减基准区间'):
            st.dataframe(pd.DataFrame(ranges).T)
            ci=table(folder/'metric_bootstrap_ci.csv')
            if len(ci):
                st.caption('按 CIK 重抽样的差值区间，分类基准为训练盈利比例。')
                st.dataframe(ci[ci.task==task],hide_index=True)
            st.dataframe(metrics[metrics.estimator=='model'],hide_index=True)
    elif section=='模型诊断':
        if reg:
            residuals(d,folder,diag,data)
        else:
            class_diagnostics(d,folder,diag)
    elif section=='参数解读':
        inference(task,folder)
    elif section=='精简对照':
        compare(task,folder,len(d))
    else:
        rolling(task,folder)
    a,b=st.columns(2)
    with a:
        download(d,task+'_test','下载正式测试预测')
    details=folder/'model_details.md'
    if details.exists():
        b.download_button('下载模型详细说明',details.read_bytes(),file_name='model_details.md',mime='text/markdown')
