"""Plotly WebGL scenes. All trace coordinates come from finite observations."""
from html import escape
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from .presentation import METRIC_LABELS as LABELS, money, percent
from .visuals import finish

BLUE, TEAL, RED, ORANGE, NEUTRAL = '#376dc2','#00877d','#d55e5a','#e08422','#7190ae'
DOLLARS = {'revenue_usd','assets_recent','cash_recent','net_income_recent','revenue_change_usd'}
MULTIPLES = {'asset_turnover','cash_short_debt_cover'}
STATUS = ['revenue_usd','assets_recent','net_income_recent']
GROWTH = ['revenue_growth','net_margin','roa']
STRUCTURE = ['cash_asset_ratio','debt_asset_ratio','asset_turnover']
FIELDS = STATUS + GROWTH + STRUCTURE + ['gross_margin','asset_growth','cash_short_debt_cover',
                                         'receivables_revenue','cash_recent','revenue_change_usd','company_age']


def fmt(key, value):
    if pd.isna(value) or not np.isfinite(value):
        return '暂缺'
    if key in DOLLARS:
        return f'${value:,.2f}'
    if key in MULTIPLES:
        return f'{value:,.2f} 倍'
    if key == 'company_age':
        return f'{value:.1f} 年'
    if key == 'profitable':
        return '盈利' if value else '亏损或持平'
    return percent(value)


def axis(key, values, compressed):
    a = np.asarray(values, dtype=float)
    unit = 'USD' if key in DOLLARS else '倍' if key in MULTIPLES else '年' if key=='company_age' else '%'
    title = LABELS[key]
    if compressed:
        z = np.sign(a)*np.log1p(np.abs(a))
        ticks = np.unique(np.linspace(z.min(),z.max(),5))
        if z.min() < 0 < z.max():
            ticks[np.argmin(abs(ticks))]=0
        if key in DOLLARS and np.ptp(z)>7:
            candidates=np.array([-1e12,-1e9,-1e6,-1e3,0,1e3,1e6,1e9,1e12])
            interior=candidates[(a.min()<=candidates)&(candidates<=a.max())]
            if len(interior)>=3:
                ticks=np.sign(interior)*np.log1p(abs(interior))
        originals = np.sign(ticks)*np.expm1(np.abs(ticks))
        text = [money(x,'') if key in DOLLARS else fmt(key,x).replace(' 年','').replace(' 倍','') for x in originals]
        return z, dict(title=title+' · '+unit, tickvals=ticks, ticktext=text)
    return a, dict(title=title+' · '+unit, tickformat='.0%' if unit=='%' else '~s', nticks=5)


def scene(fig, axes, height=500):
    base = dict(showbackground=True, backgroundcolor='#f3f7fc',gridcolor='#d1deed',
                zerolinecolor='#a6bdd3', showspikes=False, tickfont=dict(size=11,color='#47637f'))
    layout = {f'{key}axis': dict(base, **opts) for key,opts in zip('xyz',axes)}
    fig.update_layout(template='plotly_white',height=height, paper_bgcolor='white',
        scene=dict(**layout, aspectmode='manual',aspectratio=dict(x=1.33,y=1.08,z=.92),
                   camera=dict(eye=dict(x=1.44,y=-1.75,z=1.11),center=dict(z=-.09)), dragmode='orbit'),
        margin=dict(t=14,l=4,r=4,b=10), font=dict(family='Microsoft YaHei, sans-serif',color='#234360', size=12),
        legend=dict(orientation='h',yanchor='top',y=0,x=.5,xanchor='center',font_size=12),
        hoverlabel=dict(bgcolor='white',font_size=12))
    return fig


def displayed(frame, keys, trim=0):
    """Denominator precedes display-only trimming; count incomplete rows only once."""
    cols = list(dict.fromkeys(keys))
    d = frame.loc[np.isfinite(frame[cols].to_numpy(float)).all(axis=1)].copy()
    n = len(d)
    if trim and n:
        bounds = d[cols].quantile([trim,1-trim])
        matrix = d[cols]
        d = d[(matrix.ge(bounds.iloc[0]) & matrix.le(bounds.iloc[1])).all(axis=1)]
    return d, len(frame)-n, n-len(d)


def tooltip(row, extra=()):
    fields = list(dict.fromkeys(STATUS+['profitable','company_age']+list(extra)))
    lines = [f'<b>{escape(str(row["name"]))}</b>',f'CIK {row.cik} · {row.period_end}']
    lines += [LABELS[k]+'　'+fmt(k,row[k]) for k in fields]
    return '<br>'.join(lines+[str(row.accession)])


def reference_planes(fig, coords):
    edges = [np.array([min(a.min(),0.),max(a.max(),0.)]) for a in coords]
    for i in range(3):
        u,v = np.meshgrid(edges[(i+1)%3],edges[(i+2)%3])
        xyz = [None]*3
        xyz[i],xyz[(i+1)%3],xyz[(i+2)%3] = np.zeros_like(u),u,v
        fig.add_surface(x=xyz[0],y=xyz[1],z=xyz[2],opacity=.10,
                        colorscale=[[0,BLUE],[1,BLUE]],showscale=False,hoverinfo='skip')


def cloud(d, keys=STATUS, color='profitable', compressed=True, opacity=.72, size=5,
          uniform=False, highlight=None, peers=False, spatial=True, trajectory=False):
    fig = go.Figure()
    coords, axes = zip(*(axis(k,d[k],compressed) for k in keys))
    if spatial and keys==GROWTH:
        reference_planes(fig,coords)
    tips = [tooltip(r, [*keys,color]) for _,r in d.iterrows()]
    def trace(mask, **options):
        idx = np.flatnonzero(mask)
        if not len(idx):
            return
        args = dict(x=coords[0][idx], y=coords[1][idx], hovertext=[tips[i] for i in idx],
                    hovertemplate='%{hovertext}<extra></extra>', **options)
        if spatial:
            fig.add_scatter3d(**args, z=coords[2][idx])
        else:
            args['marker']['size'] = (np.asarray(args['marker']['size'])*1.8).tolist()
            fig.add_scattergl(**args)
    if trajectory:
        t = pd.to_datetime(d.period_end)
        lines = [[] for _ in coords]
        for i in range(len(d)):
            gap = i and (not 330 <= (t.iloc[i]-t.iloc[i-1]).days <= 400
                         or t.iloc[i].year != t.iloc[i-1].year+1)
            for l,a in zip(lines,coords):
                if gap:
                    l.append(None)
                l.append(a[i])
        opts = dict(x=lines[0], y=lines[1], mode='lines', line=dict(color=BLUE,width=4),
                    hoverinfo='skip',connectgaps=False,showlegend=False)
        if spatial:
            fig.add_scatter3d(z=lines[2],**opts)
        else:
            fig.add_scatter(**opts)
        labels=d.fiscal_year.astype(str).tolist()
        trace(np.ones(len(d),bool), mode='markers' if spatial else 'markers+text',text=labels,
              textposition='top center', marker=dict(size=6,color=[BLUE]*(len(d)-1)+[ORANGE]),showlegend=False)
        if spatial:
            # Scene annotations stay legible at the box boundary, even after a rotation.
            fig.update_layout(scene_annotations=[
                dict(x=x,y=y,z=z,text=label,ax=15 if i%2 else -15,ay=-22 if i%2 else 22,
                     arrowhead=0,arrowcolor=NEUTRAL,font_size=12,bgcolor='rgba(255,255,255,.9)')
                for i,(x,y,z,label) in enumerate(zip(*coords,labels))])
    else:
        selected = d.cik.eq(highlight).to_numpy() if highlight else np.zeros(len(d),bool)
        sizes = np.full(len(d),float(size))
        if not uniform:
            mass = np.log1p(d.assets_recent.fillna(0).clip(lower=0).to_numpy())
            sizes *= .6 + .85*mass/max(mass.max(),1)
        groups = [('同年样本',~selected,NEUTRAL)] if peers else [
            ('盈利',~selected & d.profitable.eq(1).to_numpy(),TEAL),
            ('亏损或持平',~selected & d.profitable.eq(0).to_numpy(),RED)]
        if not peers and color!='profitable':
            groups = [(LABELS[color],~selected,None)]
        for name, mask, hue in groups:
            marker = dict(size=sizes[mask],opacity=opacity,line=dict(width=.5,color='white'))
            if hue:
                marker['color']=hue
            else:
                marker.update(color=d.loc[mask,color],colorscale='Viridis',showscale=True,
                              colorbar=dict(title=LABELS[color],len=.6,thickness=10,x=.95,tickformat='~s'))
            trace(mask, mode='markers',name=name,marker=marker)
        if selected.any():
            names=[escape(str(n)) for n in d.loc[selected,'name']]
            trace(selected, mode='markers' if spatial else 'markers+text',name='选中企业',
                  text=names,textposition='top center',
                  marker=dict(size=10,color=ORANGE,symbol='diamond',line=dict(width=1,color='#743c05')))
            if spatial:
                i=np.flatnonzero(selected)[0]
                fig.update_layout(scene_annotations=[dict(x=coords[0][i],y=coords[1][i],z=coords[2][i],
                    text=names[0],showarrow=True,arrowcolor=ORANGE,arrowhead=0,ax=0,ay=-26,
                    bgcolor='rgba(255,255,255,.9)')])
    if spatial:
        return scene(fig,axes)
    return finish(fig,470).update_xaxes(**axes[0]).update_yaxes(**axes[1])
