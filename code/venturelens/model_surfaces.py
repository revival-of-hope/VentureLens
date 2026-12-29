"""Conditional responses and exact decision contours in log1p input space."""
from html import escape
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scipy.spatial import cKDTree
from scipy.special import logit
from .models import linear_saved, predict_saved, transform
from .charts_3d import scene, BLUE, TEAL, RED, ORANGE, NEUTRAL
from .visuals import finish
from .presentation import money

XY = ['log_revenue','log_assets']
CONDITION = {0:'本期未盈利',1:'本期盈利'}
PALETTES = {0:['#96c5fb','#2353b4'],1:['#70e3c6','#00695d']}
CLASSES = [('正确未盈利',NEUTRAL),('误报',ORANGE),('漏判',RED),('正确盈利',TEAL)]


def scenario(revenue, assets, income):
    if not np.isfinite([revenue,assets,income]).all() or min(revenue,assets)<0:
        raise ValueError('营收与资产须非负，输入须为有限数。')
    return dict(log_revenue=np.log1p(revenue),log_assets=np.log1p(assets),profitable_t=float(income>0))


def model_points(rows,state,dollars=False):
    d=rows.copy()
    d['linear']=linear_saved(d,state)
    d['prediction']=predict_saved(d,state)
    d['x']=np.expm1(d.log_revenue) if dollars else d.log_revenue
    d['y']=np.expm1(d.log_assets) if dollars else d.log_assets
    reg=state['task']=='regression'
    d['z']=d.linear if reg and not dollars else d.prediction
    if reg and 'revenue_target' in d:
        d['observed']=d.revenue_target if dollars else np.log1p(d.revenue_target)
        d['residual_log']=np.log1p(d.revenue_target)-d.linear
        d['abs_error']=(d.revenue_target-d.prediction).abs()
    elif not reg and 'profitable_target' in d:
        d['observed']=d.profitable_target
    return d


def domain(state,points):
    return tuple((min(lo,float(points[k].min())),max(hi,float(points[k].max())))
                 for k in XY for lo,hi in [state['ranges'][k]])


def support(train, points, state, condition):
    # Density warning only. Model and displayed sample remain untouched.
    ref=train[train.profitable_t==condition]
    if ref.empty:
        return np.zeros(len(points),int)
    tree=cKDTree(transform(ref,state)[XY].to_numpy())
    return tree.query_ball_point(transform(points,state)[XY].to_numpy(),.60,return_length=True)


@st.cache_data(show_spinner=False,max_entries=32)
def grid(state, train, limits, condition, dollars=False, resolution=55):
    x,y=[np.linspace(lo,hi,resolution) for lo,hi in limits]
    xx,yy=np.meshgrid(x,y)
    d=pd.DataFrame(dict(log_revenue=xx.ravel(),log_assets=yy.ravel(),profitable_t=float(condition)))
    z=model_points(d,state,dollars).z.to_numpy().reshape(xx.shape)
    n=support(train,d,state,condition).reshape(xx.shape)
    return (np.expm1(x) if dollars else x, np.expm1(y) if dollars else y,z,n)


def boundary(state, limits, condition, threshold):
    """Intersect affine log-odds with the observed input rectangle; no extrapolated lines."""
    if not 0<threshold<1:
        return None
    slopes={k:b/state['std'][k] for k,b in zip(state['columns'],state['coefficients'][1:])}
    a,b=(slopes[k] for k in XY)
    constant=state['coefficients'][0]-sum(slopes[k]*state['mean'][k] for k in slopes)
    target=logit(threshold)-constant-condition*slopes['profitable_t']
    (xl,xh),(yl,yh)=limits
    hits=[]
    if b:
        hits.extend((x,(target-a*x)/b) for x in (xl,xh))
    if a:
        hits.extend(((target-b*y)/a,y) for y in (yl,yh))
    segment=sorted((x,y) for x,y in hits if xl<=x<=xh and yl<=y<=yh)
    if len(segment)<2 or np.allclose(segment[0],segment[-1]):
        return None
    return np.linspace(segment[0],segment[-1],80).T


def segments(d):
    return [[p for u,v in zip(d[col],d[end]) for p in (u,v,None)]
            for col,end in [('x','x'),('y','y'),('observed','z')]]


def observation_traces(fig,d,reg,threshold,residuals,spatial):
    if d.empty:
        return
    if reg:
        groups=[(d.profitable_t==p,CONDITION[p],[BLUE,TEAL][p]) for p in (0,1)]
    else:
        category=2*d.observed+(d.prediction>=threshold).astype(int)
        groups=[(category==i,name,col) for i,(name,col) in enumerate(CLASSES)]
    for mask,name,color in groups:
        q=d[mask]
        if q.empty:
            continue
        tips=[]
        for r in q.itertuples():
            tip=(f'<b>{escape(str(r.name))}</b> · {r.cik}<br>{r.period_end} → {r.label_period}'
                 f'<br>本期营收 ${np.expm1(r.log_revenue):,.2f} · 资产 ${np.expm1(r.log_assets):,.2f}'
                 f'<br>{CONDITION[r.profitable_t]} · {r.accession}')
            if reg:
                tip+=f'<br>实际 ${r.revenue_target:,.2f} · 估计 ${r.prediction:,.2f}<br>绝对误差 ${r.abs_error:,.2f} · log 残差 {r.residual_log:+.3f}'
            else:
                tip+=f'<br>实际 {r.observed:.0f} · 概率 {r.prediction:.2%} · {name}'
            tips.append(tip)
        opts=dict(x=q.x,y=q.y,name=name,mode='markers',hovertext=tips,
                  hovertemplate='%{hovertext}<extra></extra>',
                  marker=dict(color=color,size=4 if spatial else 8,opacity=.85,line=dict(color='white',width=.6)))
        if spatial:
            fig.add_scatter3d(z=q.observed,**opts)
        else:
            fig.add_scattergl(**opts)
    if residuals and reg and spatial:
        for mask,label,color in [(d.observed>d.z,'实际偏高',ORANGE),(d.observed<d.z,'实际偏低',RED)]:
            if mask.any():
                x,y,z=segments(d[mask])
                fig.add_scatter3d(x=x,y=y,z=z,mode='lines',connectgaps=False,
                                  line=dict(color=color,width=2),opacity=.64,name=label,hoverinfo='skip')


def response_figure(state,train,points,conditions,threshold=None,dollars=False,residuals=False,
                    focus=None,spatial=True,opacity=.52):
    reg=state['task']=='regression'
    points=points[points.profitable_t.isin(conditions)]
    limits=domain(state,points if focus is None else pd.concat([points,focus]))
    fig=go.Figure()
    absent=[]
    for p in conditions:
        x,y,z,n=grid(state,train,limits,p,dollars)
        palette=PALETTES[p]
        if spatial:
            height='估计 %{z:,.2f}' if reg else '概率 %{z:.2%}'
            # Mark weakly supported nodes with a neutral hue. Preserve every z coordinate.
            low,high=(float(z.min()),float(z.max())) if reg else (0,1)
            normalized=(z-low)/max(high-low,1e-12)
            color=np.where(n<5,.45*normalized,.55+.45*normalized)
            sparse=['#d3ddeb','#849bbd'] if p==0 else ['#d5e5e4','#81aba7']
            fig.add_surface(x=x,y=y,z=z,customdata=n,name=CONDITION[p]+'面',showlegend=True,
                surfacecolor=color,cmin=0,cmax=1,colorscale=[[0,sparse[0]],[.45,sparse[1]],[.55,palette[0]],[1,palette[1]]],
                showscale=False,opacity=opacity,lighting=dict(ambient=.84,diffuse=.65,specular=.08),
                hovertemplate='条件网格 · '+CONDITION[p]+'<br>'+height+'<br>附近训练记录 %{customdata}<extra></extra>')
        else:
            fig.add_contour(x=x,y=y,z=z,contours=dict(coloring='lines',showlabels=True),
                colorscale=palette,showscale=False,ncontours=7,hoverinfo='skip',
                line=dict(width=1.6),name=CONDITION[p]+'面',showlegend=True)
        if threshold is not None:
            line=boundary(state,limits,p,threshold)
            if line is None:
                absent.append(CONDITION[p])
            else:
                opts=dict(x=line[0],y=line[1],mode='lines',name=CONDITION[p]+'边界',
                          line=dict(color=['#173985','#006650'][p],width=6 if spatial else 3),
                          hovertemplate='概率 = '+f'{threshold:.1%}'+'<extra></extra>')
                if spatial:
                    fig.add_scatter3d(z=np.full(len(line[0]),threshold),**opts)
                else:
                    fig.add_scatter(**opts)
    if spatial and threshold is not None:
        fig.add_surface(x=limits[0],y=limits[1],z=np.full((2,2),threshold),
                        colorscale=[[0,ORANGE],[1,ORANGE]],opacity=.18,showscale=False,
                        name=f'阈值 {threshold:.0%}',showlegend=True,hoverinfo='skip')
    observation_traces(fig,points,reg,threshold,residuals,spatial)
    if focus is not None and len(focus):
        if spatial and len(focus)==1:
            r=focus.iloc[0]
            fig.add_scatter3d(x=[r.x,r.x,limits[0][0]],y=[r.y,r.y,r.y],z=[0,r.z,r.z],
                   mode='lines',line=dict(color=ORANGE,dash='dot',width=4),showlegend=False,hoverinfo='skip')
        args=dict(x=focus.x,y=focus.y,mode='lines+markers',line=dict(color=ORANGE,width=5),
                  name='预测位置' if len(focus)==1 else '原始 → 情景',
                  marker=dict(size=8 if spatial else 12,symbol='diamond',color=[ORANGE] if len(focus)==1 else ['#382982',ORANGE],
                              line=dict(color='white',width=1)),
                  hovertext=[str(label)+' · '+(money(z) if reg else f'{z:.2%}') for label,z in zip(focus['name'],focus.prediction)],
                  hovertemplate='%{hovertext}<extra></extra>')
        if spatial:
            fig.add_scatter3d(z=focus.z,**args)
        else:
            fig.add_scatter(**args)
    axes=[dict(title=label+(' · USD' if dollars else ' · log1p'),nticks=5,tickformat='~s' if dollars else '.1f')
          for label in ['本期营收','本期资产','下期营收']]
    if not reg:
        axes[-1]=dict(title='下期盈利概率',range=[0,1],tickformat='.0%',dtick=.25)
    if spatial:
        scene(fig,axes,545)
        if reg:
            fig.update_layout(scene_camera_eye=dict(x=-1.35,y=-1.92,z=1.13))
        return fig,absent
    return finish(fig,470).update_xaxes(**axes[0]).update_yaxes(**axes[1]),absent
