"""将可复现报告正文导出课程要求的中文PDF。"""
from html import escape
import re
from .config import DOCS

def export_pdf():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_LEFT
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,KeepTogether
    from reportlab.lib.pagesizes import A4
    from reportlab.graphics.shapes import Drawing,Rect,Line,String,Circle
    import numpy as np
    import pandas as pd
    from .config import DATA,ARTIFACTS,FREEZE_DATE
    from pathlib import Path
    from reportlab.pdfbase.ttfonts import TTFont
    font='STSong-Light'
    pdfmetrics.registerFont(UnicodeCIDFont(font))
    # Embed a local CJK TrueType font when present; no font is copied into the repository.
    for candidate in [Path('C:/Windows/Fonts/simsun.ttc'),Path('/usr/share/fonts/truetype/arphic/uming.ttc')]:
        if candidate.exists():
            try:
                pdfmetrics.registerFont(TTFont('VentureCJK',str(candidate),subfontIndex=0));font='VentureCJK';break
            except Exception:pass
    body=ParagraphStyle('body',fontName=font,fontSize=10.5,leading=17,spaceAfter=7,wordWrap='CJK')
    h1=ParagraphStyle('title',parent=body,fontSize=21,leading=29,spaceAfter=20,textColor=colors.HexColor('#183149'))
    h2=ParagraphStyle('h2',parent=body,fontSize=14,leading=22,spaceBefore=13,spaceAfter=9,textColor=colors.HexColor('#177E89'),keepWithNext=True)
    small=ParagraphStyle('small',parent=body,fontSize=7.5,leading=11,spaceAfter=0)
    def text_at(d,x,y,text,size=9,color='#183149'):
        d.add(String(x,y,str(text),fontName=font,fontSize=size,fillColor=colors.HexColor(color)))
    def revenue_figure():
        p=pd.read_csv(DATA/'processed'/'company_year.csv')
        p=p[p.company_age.between(0,10)].sort_values('period_end').drop_duplicates(['cik','fiscal_year'],keep='last')
        counts=p.groupby('fiscal_year').cik.nunique()
        candidate=counts[(counts.index<int(FREEZE_DATE[:4]))&(counts>=30)]
        if not len(candidate):return None
        year=int(candidate.index.max());p=p[p.fiscal_year==year];r=p.revenue_usd.dropna();pos=r[r>0]
        if not len(pos):return None
        d=Drawing(A4[0]-82,215);w=d.width-58;bottom=42;height=123
        vals,edges=np.histogram(np.log10(pos),bins=14);maximum=max(1,int(vals.max()))
        text_at(d,0,199,f'营收分布：{year}财年0–10年企业，每家公司一条',11)
        text_at(d,0,181,f'有效N={len(r)} / {len(p)}；缺失率={1-len(r)/len(p):.1%}；零营收={int((r==0).sum())}家；来源SEC',8)
        d.add(Line(37,bottom,37+w,bottom,strokeColor=colors.HexColor('#8396A6')))
        for i,value in enumerate(vals):
            x=39+i*w/len(vals);bar=value/maximum*height
            d.add(Rect(x,bottom,w/len(vals)-3,bar,fillColor=colors.HexColor('#177E89'),strokeColor=None))
        for q in [0,.5,1]:
            y=bottom+q*height;text_at(d,0,y,f'{q*maximum:.0f}',8)
        text_at(d,37,25,f'{edges[0]:.1f}',8);text_at(d,37+w-18,25,f'{edges[-1]:.1f}',8)
        text_at(d,120,8,'横轴：log10(名义USD)，仅正值；纵轴：企业数',8)
        return d
    def model_figure():
        m=pd.read_csv(ARTIFACTS/'model_metrics.csv');p=m[(m.split=='test')&(m.variant=='complete_case')&(m.task=='regression')&(m.metric=='usd_mae')]
        if len(p)<2:return None
        d=Drawing(A4[0]-82,185);text_at(d,0,169,'美元营收预测误差是否优于持平基准？',11)
        text_at(d,0,151,f'冻结测试N={int(p.n.iloc[0])}；误差越低越好；名义USD；来源SEC',8)
        maximum=float(p.value.max())*1.08
        for i,(label,key,color) in enumerate([('营收持平基准','baseline','#365A9C'),('OLS条件估计','model','#C1574A')]):
            v=float(p.loc[p.estimator==key,'value'].iloc[0]);y=95-i*42
            text_at(d,0,y+8,label,9)
            d.add(Rect(111,y,300*v/maximum,25,fillColor=colors.HexColor(color),strokeColor=None))
            text_at(d,420,y+8,f'{v/1e6:.3f}百万',9)
        text_at(d,0,10,'MAE；测试目标与误差未缩尾。log尺度R²改善不能替代美元误差比较。',8)
        return d
    def markup(s):
        s=escape(s)
        s=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',r'<a href="\2" color="#177E89">\1</a>',s)
        s=re.sub(r'`([^`]+)`',r'\1',s)
        return s
    lines=(DOCS/'report.md').read_text(encoding='utf-8').splitlines()
    story=[];i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                cells=[x.strip() for x in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[-: ]+',x) for x in cells):rows.append(cells)
                i+=1
            width=max(len(r) for r in rows)
            for r in rows:
                r.extend(['']*(width-len(r)))
            wrapped=[]
            for r in rows:
                wrapped.append([Paragraph(markup('SEC原件' if c.startswith('https://www.sec.gov/Archives') else c),small) for c in r])
            t=Table(wrapped,colWidths=[(A4[0]-82)/width]*width,repeatRows=1,hAlign='LEFT')
            t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E9F0F6')),
                ('LINEBELOW',(0,0),(-1,0),.7,colors.HexColor('#177E89')),('VALIGN',(0,0),(-1,-1),'TOP'),
                ('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),
                ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
                ('LINEBELOW',(0,1),(-1,-1),.25,colors.HexColor('#D3DFE9'))]))
            story.extend([t,Spacer(1,10)]);continue
        if line.startswith('# '):style=h1;text=line[2:]
        elif line.startswith('## '):style=h2;text=line[3:]
        elif line.startswith('### '):style=h2;text=line[4:]
        else:style=body;text=line
        paragraph=Paragraph(markup(text),style)
        figure=None
        if text=='数据探索与结果':
            figure=revenue_figure()
        if text=='模型、评估与优化' and (ARTIFACTS/'model_metrics.csv').exists():
            figure=model_figure()
        if figure:story.append(KeepTogether([paragraph,Spacer(1,6),figure,Spacer(1,9)]))
        else:story.append(paragraph)
        i+=1
    def footer(canvas,doc):
        canvas.setFont(font,8);canvas.setFillColor(colors.HexColor('#52687A'))
        canvas.drawString(41,25,'VentureLens · SEC公开披露研究 · 冻结2026-12-02')
        canvas.drawRightString(A4[0]-41,25,str(doc.page))
    target=DOCS/'report.pdf'
    document=SimpleDocTemplate(str(target),pagesize=A4,rightMargin=41,leftMargin=41,topMargin=40,bottomMargin=43,
                               title='VentureLens 初创企业经营潜力评估',author='VentureLens')
    document.build(story,onFirstPage=footer,onLaterPages=footer)
    return {'path':'docs/report.pdf','bytes':target.stat().st_size}
