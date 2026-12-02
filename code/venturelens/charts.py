import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

LABELS={'revenue_usd':'营收（名义USD）','revenue_growth':'营收同比（小数）','net_margin':'净利润率（小数）',
        'net_income_recent':'净利润（名义USD）','assets_recent':'资产（名义USD）','cash_recent':'现金（名义USD）',
        'cash_asset_ratio':'现金/资产','debt_asset_ratio':'披露债务/资产','roa':'ROA（小数）',
        'asset_turnover':'资产周转率（倍）','cash_short_debt_cover':'短债现金覆盖（倍）'}
COLORS=['#177E89','#365A9C','#C1574A','#A47926','#726299']

def style(fig,title,frame,valid_n,unit='名义USD / 比率为小数'):
    year=frame.fiscal_year.dropna() if 'fiscal_year' in frame else pd.Series(dtype=int)
    period=f'{int(year.min())}–{int(year.max())}' if len(year) else '无财年'
    missing=1-valid_n/len(frame) if len(frame) else 0
    fig.update_layout(title=title,template='plotly_white',colorway=COLORS,margin=dict(l=20,r=20,t=65,b=65),
                      font=dict(family='Microsoft YaHei, sans-serif',color='#183149'),paper_bgcolor='#FFFFFF',
                      annotations=[dict(text=f'当前筛选 · 财年 {period} · 有效 N={valid_n} · 缺失 {missing:.1%} · {unit} · 来源 SEC C-AR',
                                        x=0,y=-.2,xref='paper',yref='paper',showarrow=False,xanchor='left',font=dict(size=11,color='#52687A'))])
    return fig

def histogram(d,field):
    s=d[field].dropna()
    x=pd.DataFrame({'value':s})
    if field in ['revenue_usd','assets_recent']:
        x=x[x.value>0].copy();x['log10_value']=np.log10(x.value)
        fig=px.histogram(x,x='log10_value',nbins=40,labels={'log10_value':LABELS.get(field,field)+'的log10','count':'企业数'})
        title=f'{LABELS.get(field,field)}如何分布？正值分布；零值 {int((s==0).sum())} 家'
    else:
        x['signed_log']=np.sign(x.value)*np.log1p(abs(x.value))
        fig=px.histogram(x,x='signed_log',nbins=40,labels={'signed_log':'sign(x) × log1p(|x|)；原值见下载','count':'企业数'})
        title=f'{LABELS.get(field,field)}如何分布？'
    fig.update_traces(marker_color=COLORS[0])
    return style(fig,title,d,len(s))

def scatter(d,x,y,bubble=False):
    cols=[x,y]+(['assets_recent'] if bubble else [])
    v=d.dropna(subset=cols).copy()
    if bubble:
        v=v[v.assets_recent>=0];v['bubble_size']=np.log1p(v.assets_recent)+1
    fig=px.scatter(v,x=x,y=y,size='bubble_size' if bubble else None,size_max=23,
                   hover_name='name',hover_data=['cik','fiscal_year'],labels=LABELS,opacity=.65)
    if x=='revenue_growth': fig.add_vline(x=0,line_dash='dash',line_color='#8396A6');fig.add_hline(y=0,line_dash='dash',line_color='#8396A6')
    return style(fig,f'{LABELS.get(x,x)}与{LABELS.get(y,y)}呈现什么关系？',d,len(v),'比率为小数；气泡按log1p资产' if bubble else '比率为小数')

def boxes(d,fields):
    melted=d[fields].melt(var_name='指标',value_name='数值').dropna()
    melted['指标']=melted['指标'].replace(LABELS)
    fig=px.box(melted,x='指标',y='数值',points=False,labels={'数值':'倍数 / 小数（按指标）'})
    n=d[fields].notna().sum().to_dict()
    return style(fig,'效率与短债覆盖的离散程度如何？',d,int(d[fields].notna().all(axis=1).sum()),'；'.join(f'{LABELS.get(k,k)} N={v}' for k,v in n.items())+'；保留极值')

def heatmap(d):
    fields=['revenue_usd','revenue_growth','net_margin','cash_asset_ratio','debt_asset_ratio','roa','asset_turnover']
    c=d[fields].corr(method='spearman'); mask=d[fields].notna().astype(int); n=mask.T@mask
    fig=go.Figure(go.Heatmap(z=c.to_numpy(),x=[LABELS[k] for k in fields],y=[LABELS[k] for k in fields],
                    customdata=n.to_numpy(),zmin=-1,zmax=1,colorscale='RdBu',reversescale=True,
                    hovertemplate='%{x} × %{y}<br>Spearman=%{z:.3f}<br>成对N=%{customdata}<extra></extra>'))
    return style(fig,'哪些经营指标相关？相关不代表因果',d,int(d[fields].notna().all(axis=1).sum()),'Spearman；成对N见悬停')
