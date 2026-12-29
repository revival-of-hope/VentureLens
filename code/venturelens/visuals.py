"""研究界面的图表：单位放在坐标轴，原值留在悬停。"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from .presentation import METRIC_LABELS, FEATURE_LABELS, money

BLUE='#3769AD'; TEAL='#317E83'; RED='#BE6A60'; GRAY='#B8C5D3'; INK='#243852'; PALE='#EAF0F7'

def finish(fig,height=350):
    fig.update_layout(template='plotly_white',height=height,paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',font=dict(family='Segoe UI, Microsoft YaHei, sans-serif',size=12,color=INK),
        colorway=[BLUE,TEAL,RED,GRAY],margin=dict(l=12,r=45,t=20,b=35),
        legend=dict(orientation='h',y=1.13,x=0,font=dict(size=12)),
        hoverlabel=dict(bgcolor='white',font_size=12),hovermode='closest')
    fig.update_xaxes(showline=False,zeroline=False,gridcolor='#EEF2F6',automargin=True)
    fig.update_yaxes(showline=False,zeroline=False,gridcolor='#EEF2F6',automargin=True)
    return fig

def revenue_distribution(frame):
    positive=frame.revenue_usd.dropna().loc[lambda s:s>0]; fig=go.Figure()
    if len(positive):
        counts,edges=np.histogram(np.log10(positive),bins=min(22,max(6,int(np.sqrt(len(positive))))))
        labels=[f'{money(10**lo)}–{money(10**hi)}' for lo,hi in zip(edges[:-1],edges[1:])]
        fig.add_bar(x=(edges[:-1]+edges[1:])/2,y=counts,width=np.diff(edges)*.85,marker_color=BLUE,customdata=labels,
                    hovertemplate='%{customdata}<br>%{y} 家<extra></extra>')
        ticks=list(range(int(np.floor(edges.min())),int(np.ceil(edges.max()))+1))
        fig.update_xaxes(tickvals=ticks,ticktext=[money(10**x) for x in ticks],title='年营收 · USD（对数间距）')
    fig.update_yaxes(title='企业数',rangemode='tozero')
    return finish(fig,320)

def profit_share(frame):
    s=frame.profitable.dropna(); yes=int(s.eq(1).sum());no=int(s.eq(0).sum());fig=go.Figure()
    if len(s):
        fig.add_pie(labels=['盈利','亏损或持平'],values=[yes,no],hole=.76,sort=False,
                    marker=dict(colors=[TEAL,PALE],line=dict(width=3,color='white')),
                    textinfo='none',hovertemplate='%{label}：%{value} 家 · %{percent}<extra></extra>',showlegend=False)
        fig.add_annotation(text=f'<b>{yes/len(s):.1%}</b>',x=.5,y=.53,showarrow=False,font=dict(size=32,color=INK))
        fig.add_annotation(text=f'{yes:,} 家实现盈利',x=.5,y=.36,showarrow=False,font=dict(size=13,color=INK))
    else:fig.add_annotation(text='净利润字段为空',showarrow=False)
    return finish(fig,320)

def landscape(frame,kind,full=False):
    fields={'增长与盈利':('revenue_growth','net_margin'),'财务结构':('cash_asset_ratio','debt_asset_ratio'),'经营效率':('asset_turnover','roa')}
    x,y=fields[kind]; d=frame.dropna(subset=[x,y]).copy();sizes=np.log1p(d.assets_recent.clip(lower=0).fillna(0))+5
    hover='%{customdata[0]}<br>CIK %{customdata[1]} · %{customdata[2]} 财年<br>'+METRIC_LABELS[x]+': %{x:.1%}<br>'+METRIC_LABELS[y]+': %{y:.1%}<extra></extra>'
    if x=='asset_turnover':hover='%{customdata[0]}<br>资产周转 %{x:.2f} 倍<br>资产回报 %{y:.1%}<extra></extra>'
    fig=go.Figure(go.Scatter(x=d[x],y=d[y],mode='markers',
        marker=dict(size=sizes/sizes.max()*15+4 if len(d) else [],color=BLUE,opacity=.65,line=dict(width=.5,color='white')),
        customdata=d[['name','cik','fiscal_year']].values.tolist() if len(d) else [],hovertemplate=hover))
    fig.update_xaxes(title=METRIC_LABELS[x]+(' · 倍' if x=='asset_turnover' else ''),tickformat='.0%' if x!='asset_turnover' else '.1f')
    fig.update_yaxes(title=METRIC_LABELS[y],tickformat='.0%')
    if kind=='增长与盈利':
        fig.add_vline(x=0,line_color=GRAY,line_dash='dot');fig.add_hline(y=0,line_color=GRAY,line_dash='dot')
    if not full and len(d)>=20:
        for axis,col in [('x',x),('y',y)]:
            lo,hi=d[col].quantile([.05,.95]);pad=(hi-lo)*.1
            if hi>lo:getattr(fig,f'update_{axis}axes')(range=[lo-pad,hi+pad])
    return finish(fig,390)

def trend_chart(trend,kind='营收中位数'):
    fig=go.Figure()
    if kind=='营收中位数':
        fig.add_scatter(x=trend.fiscal_year,y=trend.p75,line=dict(width=0),showlegend=False,hoverinfo='skip')
        fig.add_scatter(x=trend.fiscal_year,y=trend.p25,fill='tonexty',fillcolor='rgba(55,105,173,.12)',line=dict(width=0),name='中间50%企业',hoverinfo='skip')
        fig.add_scatter(x=trend.fiscal_year,y=trend.revenue_median,mode='lines+markers',name='营收中位数',line=dict(color=BLUE,width=2.5),
            customdata=np.column_stack([trend.companies,trend.valid_n,1-trend.valid_n/trend.companies]),
            hovertemplate='%{x}年<br>营收中位数 $%{y:,.0f}<br>覆盖 %{customdata[0]} 家，营收有效 %{customdata[1]} 家<br>缺失率 %{customdata[2]:.1%}<extra></extra>')
        fig.update_yaxes(title='年营收 · USD',tickformat='~s')
    else:
        fig.add_scatter(x=trend.fiscal_year,y=trend.profitable_share,mode='lines+markers',line=dict(color=TEAL,width=2.5),
            customdata=trend.profitable_n,hovertemplate='%{x}年<br>盈利比例 %{y:.1%}<br>净利润有效 %{customdata} 家<extra></extra>')
        fig.update_yaxes(title='盈利企业比例',tickformat='.0%',rangemode='tozero')
    fig.update_xaxes(dtick=1,title='财年',tickformat='d')
    return finish(fig,300)

def company_history(history,kind):
    fields=['revenue_usd','net_income_recent'] if kind=='收入与利润' else ['cash_recent','total_debt']
    labels={**METRIC_LABELS,'total_debt':'披露债务'}
    h=history.copy();h['total_debt']=h.short_debt_recent+h.long_debt_recent;fig=go.Figure()
    h=h.sort_values('period_end')
    maximum=h[fields].abs().max().max()
    unit=1e8 if maximum>=1e8 else (1e4 if maximum>=1e4 else 1)
    unit_label='亿美元' if unit==1e8 else ('万美元' if unit==1e4 else '美元')
    for field,color in zip(fields,[BLUE,TEAL if kind=='收入与利润' else RED]):
        xx=[];yy=[];raw=[];last=None
        for date,value in zip(pd.to_datetime(h.period_end),h[field]):
            if last is not None and (date-last).days>400:
                xx.append(date-pd.Timedelta(days=1));yy.append(None);raw.append(None)
            xx.append(date);yy.append(value/unit);raw.append(value);last=date
        fig.add_scatter(x=xx,y=yy,customdata=raw,mode='lines+markers',name=labels[field],connectgaps=False,
                        line=dict(color=color,width=2.5),marker=dict(size=7),hovertemplate='%{x|%Y-%m-%d}<br>$%{customdata:,.0f}<extra>'+labels[field]+'</extra>')
    dates=pd.to_datetime(h.period_end)
    step=max(1,int(np.ceil(len(dates)/8)))
    positions=sorted(set(list(range(0,len(dates),step))+([len(dates)-1] if len(dates) else [])))
    ticks=dates.iloc[positions]
    text=ticks.dt.strftime('%Y-%m' if dates.dt.year.duplicated().any() else '%Y').tolist()
    fig.add_hline(y=0,line_color=GRAY,line_width=1)
    fig.update_xaxes(title='财年',tickmode='array',tickvals=ticks,ticktext=text)
    fig.update_yaxes(title=unit_label,tickformat=',.2~f')
    return finish(fig,340)

def peer_positions(peers):
    d=peers[peers.percentile.notna()].copy().iloc[::-1];names=[METRIC_LABELS[k] for k in d.metric];fig=go.Figure()
    for label in names:fig.add_shape(type='line',x0=25,x1=75,y0=label,y1=label,xref='x',yref='y',layer='below',line=dict(color=PALE,width=16))
    if len(d):
        fig.add_scatter(x=d.percentile,y=names,mode='markers',marker=dict(size=12,color=BLUE,line=dict(width=2,color='white')),
            customdata=np.column_stack([d.company_value,d.peer_median,d.valid_n]),
            hovertemplate='%{y}<br>分布位置 %{x:.0f}%<br>企业值 %{customdata[0]:.3g}<br>可比中位数 %{customdata[1]:.3g}<br>有效 %{customdata[2]} 家<extra></extra>')
    fig.add_vline(x=50,line_dash='dot',line_color=GRAY);fig.update_xaxes(range=[0,100],tickvals=[0,25,50,75,100],ticksuffix='%',title='在可比企业中的分布位置',showgrid=False);fig.update_yaxes(showgrid=False)
    return finish(fig,310)

def forecast_revenue(baseline,estimate,observed=None,retrospective=False):
    labels=['上期营收','本期历史拟合'] if retrospective else ['本期营收','模型预测']
    values=[baseline,estimate];colors=[GRAY,BLUE]
    if observed is not None and pd.notna(observed):labels.append('本期实际' if retrospective else '后续实际');values.append(observed);colors.append(TEAL)
    fig=go.Figure(go.Bar(y=labels,x=values,orientation='h',marker_color=colors,text=[money(v) for v in values],textposition='outside',cliponaxis=False,hovertemplate='%{y}<br>$%{x:,.0f}<extra></extra>'))
    fig.update_xaxes(title='营收 · USD',tickformat='~s',range=[0,max(1,max(values))*1.3]);fig.update_yaxes(autorange='reversed',showgrid=False)
    return finish(fig,210)

def probability_bar(probability):
    fig=go.Figure();fig.add_bar(x=[1],y=[''],orientation='h',marker_color=PALE,hoverinfo='skip',width=.5)
    fig.add_bar(x=[probability],y=[''],orientation='h',marker_color=TEAL,hovertemplate='盈利概率 %{x:.1%}<extra></extra>',width=.5)
    fig.update_layout(barmode='overlay',showlegend=False);fig.update_xaxes(range=[0,1],tickvals=[0,.25,.5,.75,1],tickformat='.0%',showgrid=False);fig.update_yaxes(visible=False)
    return finish(fig,110)

def benchmark_bars(rows,metric):
    d=rows[rows.metric==metric].set_index('estimator').reindex(['baseline','model']);v=d.value.to_numpy()
    labels=[money(x) if metric=='usd_mae' else f'{x:.3f}' for x in v]
    fig=go.Figure(go.Bar(x=v,y=['简单基准','统计模型'],orientation='h',marker_color=[GRAY,BLUE],text=labels,textposition='outside',cliponaxis=False,hovertemplate='%{y}：%{x:,.4g}<extra></extra>'))
    fig.update_xaxes(title='平均绝对误差 · USD' if metric=='usd_mae' else 'Brier 概率误差',range=[0,float(np.nanmax(v))*1.3],tickformat='~s' if metric=='usd_mae' else '.2f');fig.update_yaxes(autorange='reversed',showgrid=False)
    return finish(fig,260)

def regression_curve(parameters):
    features=parameters.get('features',[])
    coef=parameters.get('coefficients',[])
    mean=parameters.get('mean',{})
    std=parameters.get('std',{})
    ranges=parameters.get('ranges',{})
    required={'log_revenue','log_assets','profitable_t'}
    fig=go.Figure()
    if not required.issubset(set(features)) or len(coef)!=len(features)+1 or not ranges:
        fig.add_annotation(text='预测曲线缺少模型参数',showarrow=False)
        return finish(fig,320)
    index={name:i+1 for i,name in enumerate(features)}
    high=float(ranges['log_revenue'][1])
    grid=np.linspace(0.0,high,240)
    z_rev=(grid-mean['log_revenue'])/std['log_revenue']
    for state,label,color in [(0.0,'本期未盈利',GRAY),(1.0,'本期盈利',TEAL)]:
        z_state=(state-mean['profitable_t'])/std['profitable_t']
        pred_log=(coef[0]+coef[index['log_revenue']]*z_rev+
                  coef[index['log_assets']]*0.0+coef[index['profitable_t']]*z_state)
        pred=np.maximum(0,np.expm1(np.clip(pred_log,-700,700)))
        current=np.expm1(grid)
        fig.add_scatter(x=grid,y=np.log1p(pred),mode='lines',name=label,line=dict(color=color,width=2.5),
                        customdata=np.column_stack([current,pred]),
                        hovertemplate='本期营收 $%{customdata[0]:,.0f}<br>预测营收 $%{customdata[1]:,.0f}<extra>'+label+'</extra>')
    ticks=[0,np.log1p(1e3),np.log1p(1e5),np.log1p(1e7)]
    fig.update_xaxes(title='本期营收 · USD',tickvals=ticks,ticktext=['0','1千','10万','1千万'])
    fig.update_yaxes(title='后续年度预测营收 · USD',tickvals=ticks,ticktext=['0','1千','10万','1千万'])
    return finish(fig,360).update_layout(margin=dict(t=50),legend=dict(y=1.18))


def predicted_actual(frame):
    fig=go.Figure(go.Scatter(x=np.log1p(frame.revenue_target),y=np.log1p(frame.predicted_usd),mode='markers',marker=dict(color=BLUE,opacity=.55,size=6),
        customdata=np.column_stack([frame.revenue_target,frame.predicted_usd,frame.cik]),hovertemplate='实际 $%{customdata[0]:,.0f}<br>预测 $%{customdata[1]:,.0f}<br>CIK %{customdata[2]}<extra></extra>'))
    maximum=max(float(np.log1p(frame.revenue_target).max()),float(frame.model_prediction.max()))
    fig.add_shape(type='line',x0=0,y0=0,x1=maximum,y1=maximum,line=dict(color=GRAY,dash='dot'));ticks=[0,np.log1p(1e3),np.log1p(1e5),np.log1p(1e7)]
    fig.update_xaxes(title='实际营收 · USD',tickvals=ticks,ticktext=['0','1千','10万','1千万']);fig.update_yaxes(title='预测营收 · USD',tickvals=ticks,ticktext=['0','1千','10万','1千万'])
    fig.update_yaxes(scaleanchor='x',scaleratio=1)
    fig.update_layout(title=dict(text='测试集拟合：实际营收 vs 模型预测',font=dict(size=14)))
    return finish(fig,360).update_layout(margin=dict(t=45))

def curve_chart(curves,kind):
    if curves.empty or not {'curve','x','y'}.issubset(curves.columns):
        fig=go.Figure();fig.add_annotation(text='曲线数据为空',showarrow=False)
        return finish(fig,300)
    d=curves[curves.curve==kind];fig=go.Figure(go.Scatter(x=d.x,y=d.y,mode='lines+markers' if kind=='校准' else 'lines',line=dict(color=BLUE,width=2.5),marker=dict(size=7),showlegend=False,hovertemplate='横轴 %{x:.1%}<br>纵轴 %{y:.1%}<extra></extra>'))
    if kind in ['校准','ROC']:fig.add_shape(type='line',x0=0,y0=0,x1=1,y1=1,line=dict(color=GRAY,dash='dot'))
    axes={'校准':('模型给出的概率','实际盈利比例'),'ROC':('误报比例','识别到的盈利比例'),'PR':('识别到的盈利比例','预测盈利中的真实比例')}
    x,y=axes[kind];fig.update_xaxes(title=x,range=[0,1],tickformat='.0%');fig.update_yaxes(title=y,range=[0,1],tickformat='.0%')
    return finish(fig,300)

def confusion_chart(matrix):
    fig=go.Figure(go.Heatmap(z=matrix,x=['预测亏损或持平','预测盈利'],y=['实际亏损或持平','实际盈利'],text=matrix,texttemplate='%{text} 条',colorscale=[[0,'#F0F4F9'],[1,BLUE]],showscale=False,hovertemplate='%{y}<br>%{x}<br>%{z} 条<extra></extra>'))
    fig.update_yaxes(autorange='reversed',showgrid=False)
    return finish(fig,260)

def coefficients_chart(coefficients,task,retrospective=False):
    d=coefficients[(coefficients.task==task)&coefficients.feature.ne('intercept')].copy().iloc[::-1]
    d=d[d.inference_reliable.astype(str).str.lower().eq('true')]
    if d.empty:
        fig=go.Figure();fig.add_annotation(text='系数区间数据为空',showarrow=False)
        return finish(fig,220)
    value,lower,upper,center=('odds_ratio','or_lower','or_upper',1) if task=='classification' else ('coefficient','ci_lower','ci_upper',0)
    labels={**FEATURE_LABELS}
    if retrospective:labels.update(log_revenue='上期营收',log_assets='上期资产',cash_asset_ratio='上期现金占资产',profitable_t='上期盈利状态')
    fig=go.Figure(go.Scatter(x=d[value],y=[labels.get(k,k) for k in d.feature],mode='markers',marker=dict(size=9,color=BLUE),error_x=dict(type='data',array=d[upper]-d[value],arrayminus=d[value]-d[lower],color=BLUE,thickness=1.5),hovertemplate='%{y}<br>%{x:.3f}<extra></extra>'))
    fig.add_vline(x=center,line_color=GRAY,line_dash='dot');fig.update_xaxes(title='优势比（OR）' if task=='classification' else '标准化回归系数');fig.update_yaxes(showgrid=False)
    return finish(fig,280)

def quality_coverage(frame):
    fields=['revenue_usd','net_margin','roa','cash_asset_ratio','debt_asset_ratio'];valid=[int(frame[k].notna().sum()) for k in fields];missing=[len(frame)-n for n in valid];labels=[METRIC_LABELS[k] for k in fields];fig=go.Figure()
    for name,values,color in [('可用',valid,BLUE),('缺失',missing,PALE)]:fig.add_bar(y=labels,x=values,name=name,orientation='h',marker_color=color,hovertemplate='%{y}：%{x} 家<extra>'+name+'</extra>')
    fig.update_layout(barmode='stack');fig.update_yaxes(autorange='reversed',showgrid=False);fig.update_xaxes(title='企业数')
    return finish(fig,250)

def sample_flow(flow):
    d=flow[flow.stage.ne('一对一合并')].copy();labels={'原始submission':'全部申报','年度报告':'年度报告','有效版本':'有效年报版本','公司财年':'公司财年','0–10年初创公司财年':'年轻企业样本'}
    fig=go.Figure(go.Bar(y=d.stage.map(labels),x=d.rows,orientation='h',marker_color=BLUE,text=d.rows.map(lambda n:f'{n:,}'),textposition='outside',cliponaxis=False,hovertemplate='%{y}：%{x:,}<extra></extra>'))
    fig.update_yaxes(autorange='reversed',showgrid=False);fig.update_xaxes(title='记录数')
    return finish(fig,280)


def simple_error_bars(model_error, baseline_error, retrospective=False):
    values=[baseline_error,model_error]
    fig=go.Figure(go.Bar(y=['沿用上期营收' if retrospective else '沿用本期营收','多元线性回归'],x=values,orientation='h',
        marker_color=[GRAY,BLUE],text=[money(x) for x in values],textposition='outside',cliponaxis=False,
        hovertemplate='%{y}<br>测试集平均营收误差 $%{x:,.0f}<extra></extra>'))
    fig.update_layout(title=dict(text='同一测试集的平均营收误差',font=dict(size=14)))
    fig.update_xaxes(visible=False,range=[0,max(1,max(values))*1.35])
    fig.update_yaxes(autorange='reversed',showgrid=False)
    return finish(fig,260).update_layout(margin=dict(t=45))


def simple_classification_bars(model_counts, baseline_counts, retrospective=False):
    labels=['正确识别盈利','漏判盈利','误判盈利']
    fig=go.Figure()
    for name,counts,color in [('沿用上期状态' if retrospective else '沿用本期状态',baseline_counts,GRAY),('逻辑回归',model_counts,BLUE)]:
        values=[counts['identified'],counts['missed'],counts['false_positive']]
        fig.add_bar(y=labels,x=values,name=name,orientation='h',marker_color=color,
                    text=[f'{x} 条' for x in values],textposition='outside',cliponaxis=False,
                    hovertemplate='测试集%{y}：%{x} 条<extra>'+name+'</extra>')
    maximum=max(*(c[k] for c in [model_counts,baseline_counts] for k in ['identified','missed','false_positive']),1)
    fig.update_layout(barmode='group',bargap=.35,title=dict(text='同一测试集的盈利判断结果',font=dict(size=14)))
    fig.update_xaxes(visible=False,range=[0,maximum*1.35])
    fig.update_yaxes(autorange='reversed',showgrid=False)
    return finish(fig,330).update_layout(margin=dict(t=75),legend=dict(y=1.18))
