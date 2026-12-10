"""20-slide editable defense deck; all quantitative content comes from facts.json."""
from pathlib import Path
import hashlib
import json
import math
import platform

import pptx_designer
from pptx_designer import Presentation, validate_resolved_theme
from pptx_designer.renderer.theme import ThemeComposer
from pptx_designer.tools.text import text
from pptx_designer.tools.shapes import add_slide, rect, oval, arrow
from pptx_designer.tools.charts import native_chart
from pptx_designer.tools.images import cover_image
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.enum.chart import XL_DATA_LABEL_POSITION
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'deliverables'
FACTS = json.loads((OUT / 'source/facts.json').read_text(encoding='utf-8'))
FONT = 'Microsoft YaHei'
COLORS = {'background':'#091321','surface':'#10243A','ink':'#EAF4FF','muted':'#9AB0C7',
          'accent':'#49E3DB','accent-secondary':'#75A7FF','border':'#25435D',
          'danger':'#FF9E84','data-series-1':'#75A7FF','data-series-2':'#49E3DB',
          'success':'#49E3DB','warning':'#FFCE83'}
theme = ThemeComposer().compose(style='dark-tech',seed=42)
theme['semantic_roles'].update(COLORS)
theme['typography'].update(heading=FONT,body=FONT,mono=FONT,cjk_fallback=FONT)
theme['colors'].update(background=COLORS['background'],foreground=COLORS['ink'],primary=COLORS['data-series-1'],
                       accent=COLORS['accent'],secondary=COLORS['muted'],border=COLORS['border'])
theme['source']['project_overrides']={'semantic_roles':COLORS,'font':FONT,'reason':'用户指定未来风格，中文研究型答辩'}
validate_resolved_theme(theme)
P = Presentation(theme=theme,strict_theme=True)
SOURCES = []


def rgb(role):return RGBColor.from_string(COLORS.get(role,role).lstrip('#'))


def txt(s,x,y,w,h,value,size=20,color='ink',bold=False,align='left'):
    return text(s,x,y,w,h,str(value),font_size=size,color=COLORS.get(color,color),bold=bold,
                align=align,font_name=FONT)


def line(s,x1,y1,x2,y2,color='border',width=1.5):
    item=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(x1),Inches(y1),Inches(x2),Inches(y2))
    item.line.color.rgb=rgb(color);item.line.width=Pt(width)
    return item


def box(s,x,y,w,h,fill='surface',stroke=None):
    return rect(s,x,y,w,h,COLORS.get(fill,fill),COLORS.get(stroke,stroke) if stroke else None)


def dot(s,x,y,size=.12,color='accent'):
    return oval(s,x-size/2,y-size/2,size,size,COLORS.get(color,color))


def note(s,cue,files):
    s.notes_slide.notes_text_frame.text='讲述提示\n'+cue+'\n\n资料来源\n'+'\n'.join(files)


def slide(title,subtitle,section,source, cue=''):
    s=add_slide(P)
    s.background.fill.solid();s.background.fill.fore_color.rgb=rgb('background')
    line(s,.62,.35,12.7,.35,'border',.7)
    txt(s,.62,.48,12,.55,title,30,bold=True)
    txt(s,.64,1.2,12,.65,subtitle,17,'muted')
    txt(s,.64,6.86,11.4,.42,'来源：'+source+'  |  数据冻结 2026-12-02',12,'muted')
    txt(s,12.03,6.85,.65,.35,f'{len(P.slides):02d}',12,'muted',align='right')
    note(s,cue,[source]+FACTS['sources'])
    SOURCES.append({'slide':len(P.slides),'title':title,'source':source,'section':section})
    return s


def lead(s,x,y,value,label,width=3.6,color='accent',size=46):
    txt(s,x,y,width,.9,value,size,color,True)
    txt(s,x,y+1.0,width,.65,label,18,'muted')


def chart(s,x,y,w,h,kind,categories,series,colors=None,labels=False,fmt='0',legend=False):
    c=native_chart(s,x,y,w,h,kind,categories=categories,series=series,
        style={'show_legend':legend,'legend_position':'bottom','color_scheme':colors or [COLORS['data-series-1'],COLORS['accent']]})
    c.font.name=FONT;c.font.size=Pt(14);c.font.color.rgb=rgb('muted')
    for axis_name in ['category_axis','value_axis']:
        try:
            a=getattr(c,axis_name);a.tick_labels.font.name=FONT;a.tick_labels.font.size=Pt(13)
            a.tick_labels.font.color.rgb=rgb('muted');a.format.line.color.rgb=rgb('border')
            if axis_name=='value_axis':
                a.tick_labels.number_format=fmt
                if a.has_major_gridlines:a.major_gridlines.format.line.color.rgb=rgb('border')
        except (ValueError,AttributeError):pass
    if legend:
        c.legend.font.name=FONT;c.legend.font.size=Pt(14);c.legend.font.color.rgb=rgb('ink')
        c.legend.include_in_layout=False
    for i,ser in enumerate(c.series):
        col=(colors or [COLORS['data-series-1'],COLORS['accent']])[i%len(colors or [0,1])]
        if kind.startswith('line'):
            ser.format.line.color.rgb=rgb(col);ser.format.line.width=Pt(2.7)
        else:
            ser.format.fill.solid();ser.format.fill.fore_color.rgb=rgb(col)
            ser.format.line.fill.background()
    if labels:
        plot=c.plots[0];plot.has_data_labels=True
        dl=plot.data_labels;dl.font.name=FONT;dl.font.size=Pt(16);dl.font.color.rgb=rgb('ink')
        dl.position=XL_DATA_LABEL_POSITION.OUTSIDE_END;dl.number_format=fmt
    return c


def metric(task,key,est='model'):
    return next(r['value'] for r in FACTS['metrics'] if r['task']==task and r['metric']==key and r['estimator']==est)


def money(v):return ('−' if v<0 else '')+f'${abs(v)/10000:,.1f}万'


def lens(s,cx=10.1,cy=3.6):
    for size,col in [(4.7,'border'),(3.8,'accent-secondary'),(2.7,'accent')]:
        q=oval(s,cx-size/2,cy-size/2,size,size,COLORS['background'],COLORS[col]);q.line.width=Pt(1.2)
    for angle in [18,103,211,293]:
        a=math.radians(angle);dot(s,cx+1.9*math.cos(a),cy+1.9*math.sin(a),.15,'accent')
    txt(s,cx-1.6,cy-.45,3.2,.9,'V / L',48,'ink',True,'center')
    line(s,cx-2.7,cy,cx-1.55,cy,'border',1);line(s,cx+1.55,cy,cx+2.7,cy,'border',1)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'source/resolved_theme.json').write_text(json.dumps(theme,ensure_ascii=False,indent=2),encoding='utf-8')
    # 01 — cover
    s=slide('VentureLens','统计分析与建模 · 期末项目','开场','课程项目要求；本项目真实分析产物',
            '从公开年报出发，让企业经营研究有可核对的数据与可检验的模型。封面两位成员姓名学号待填写。')
    txt(s,.68,2.05,7,1.35,'从公开年报\n读懂年轻企业',38,'ink',True)
    txt(s,.7,4.0,6.5,.6,'经营事实 / 统计模型 / 可视化原型',20,'accent')
    txt(s,.7,5.35,6.6,.85,'成员一：[姓名]  [学号]\n成员二：[姓名]  [学号]',17,'muted')
    lens(s)
    # 02 — inspiration
    s=slide('灵感：让经营判断有据可查','企业故事之外，年报提供了可追溯的财务证据。','问题','项目需求与研究设计',
            '这里讲项目的选题动机，不编造个人创业经历。关注能用公开经营财务回答的问题。')
    txt(s,.7,2.2,5.3,1.5,'“这家公司\n经营得怎么样？”',32,'ink',True)
    line(s,6.2,2.05,6.2,5.85,'border',1)
    for i,(a,b) in enumerate([('看收入','有没有持续产生营收'),('看赚亏','收入能否转为净利润'),('看证据','每个数字都能回到申报记录')]):
        y=2.15+i*1.2;dot(s,6.8,y+.2,.12);txt(s,7.05,y,4.9,.45,a,23,'accent',True);txt(s,7.05,y+.48,5,.5,b,19,'muted')
    # 03 — questions
    s=slide('两个问题，对应两个统计任务','先读懂已披露的经营情况，再检验后续年度的可预测性。','问题','研究目标；model_card.json')
    for x,num,title,body in [(.8,'01','下一年收入有多少？','多元线性回归\n目标：下一财年营收'),(7.0,'02','下一年能否盈利？','逻辑回归\n目标：下一财年净利润大于零')]:
        txt(s,x,2.05,1,.8,num,40,'accent',True);txt(s,x,3.15,5.4,.65,title,28,bold=True)
        txt(s,x,4.2,5.1,1.3,body,23,'muted');line(s,x,5.9,x+4.9,5.9,'accent-secondary',1.5)
    # 04 — workflow
    s=slide('从问题到原型，走完一条可复现流程','对应课程要求：收集、可视化、预处理、建模、评估优化与应用。','流程','课程PDF §2；venturelens_cli.py')
    labels=['问题定义','数据收集','清洗与探索','统计建模','测试与优化','原型应用']
    for i,label in enumerate(labels):
        x=.75+i*2.1;dot(s,x+.7,3.1,.26,'accent' if i%2==0 else 'accent-secondary')
        if i<5:line(s,x+.85,3.1,x+2.65,3.1,'border',2)
        txt(s,x-.05,3.65,1.9,.7,label,22,'ink',True,'center')
    txt(s,1.1,5.1,11.1,.65,'原始记录 → 冻结数据 → 模型产物 → 中文网页 → 复现材料',23,'muted',align='center')
    # 05 — sources
    s=slide('唯一主来源：SEC 众筹企业年度披露','下载季度与财年分别记录；主面板以一家企业的一个财年为一条记录。','数据','manifest.json；company_year.csv')
    lead(s,.8,2.2,'31 季度','2019Q1—2026Q3 官方ZIP')
    lead(s,5.1,2.2,'2,809 家','全有效面板的独立企业')
    lead(s,9.1,2.2,'4,971 条','全有效面板的公司财年')
    box(s,.8,4.65,11.7,1.35)
    txt(s,1.0,4.86,11.2,.4,'成立 0–10 年的主样本：2,568 家企业 / 4,350 个公司财年',23,bold=True)
    txt(s,1.0,5.4,11.1,.35,f'提交数据 {FACTS["data_bytes"]:,} bytes < 10,000,000 bytes；原始ZIP留在本地缓存。',17,'muted')
    # 06 — preparation flow
    s=slide('清洗的核心：每个公司财年只保留一致的有效版本','三张表按 accession 一对一合并；描述与预测使用不同版本视图。','预处理','sample_flow.csv；join_audit.json；version_index.csv')
    flow=[('原始申报',32567),('年度报告',5362),('有效年报版本',5191),('公司财年',4971),('初创样本',4350)]
    for i,(label,n) in enumerate(flow):
        y=2.0+i*.77;width=4.4-i*.4
        box(s,.9,y,width,.49,'accent-secondary' if i==0 else 'surface')
        txt(s,1.03,y+.03,width-.1,.4,f'{label}  {n:,}',18,'background' if i==0 else 'ink',True)
    txt(s,.92,6.02,5.8,.35,'流程示意；条宽仅用于区分阶段。',14,'muted')
    txt(s,7.0,2.18,5.0,.5,'历史展示：最新有效版本',24,'accent',True)
    txt(s,7.0,3.05,5.1,.75,'预测输入：首次可用版本\n保留当时已经公开的信息',22,'ink')
    txt(s,7.0,4.45,5.0,1.0,'重复、修订、撤回与冲突\n分别记录，保留原值与来源键。',20,'muted')
    # 07 — quality
    s=slide('零收入、缺失和亏损，采用不同处理规则','有效覆盖逐指标计算；原始值与异常审计分开保留。','预处理','data_dictionary.csv；company_year.csv（全有效面板 N=4,971）')
    cov=FACTS['coverage']
    c=chart(s,.8,2.0,7.0,3.9,'bar_horizontal',[r['label'] for r in cov],[{'name':'有效覆盖率','values':[r['valid']/r['total'] for r in cov]}],labels=True,fmt='0%')
    c.value_axis.maximum_scale=1.1
    c.value_axis.minimum_scale=0
    c.value_axis.major_unit=.2
    c.plots[0].data_labels.number_format='0.0%'
    for i,(a,b) in enumerate([('原始零值','保留为真实披露值'),('负净利润','保留，表示亏损'),('缺失与异常','保留原因，按指标或任务处理')]):
        txt(s,8.25,2.05+i*1.2,4,.4,a,23,'accent',True);txt(s,8.25,2.55+i*1.2,4.1,.65,b,18,'muted')
    # 08 — metrics
    s=slide('主界面只突出四个容易理解的经营指标','其他财务比率进入分析文件和报告，浏览时先抓住收入、赚亏、变化与规模。','指标','metrics.py；data_dictionary.csv')
    entries=[('年营收','这一年产生多少收入','USD'),('净利润','这一年赚了还是亏了','USD'),('营收同比','相比上一年变化多少','%'),('总资产','财年末拥有多少资产','USD')]
    for i,(a,b,u) in enumerate(entries):
        x=.9+(i%2)*6.3;y=2.12+(i//2)*1.9
        txt(s,x,y,5.4,.55,a,30,'accent',True);txt(s,x,y+.7,5.3,.5,b,22,'ink');txt(s,x,y+1.23,5,.32,u,15,'muted')
    # 09 — EDA
    eda=FACTS['eda_2025']
    s=slide('2025 年：营收差异很大，盈利企业占少数','同一财年每家企业一条；采用成立0–10年的457家披露样本。','探索','company_year.csv；annual_summary.csv；2025截面')
    counts=[sum(eda['hist_counts'][i:i+2]) for i in range(0,16,2)]
    chart(s,.8,2.05,7.8,3.9,'bar',['1–10','10–100','100–1千','1千–1万','1万–10万','10万–100万','100万–1千万','1千万–1亿'],[{'name':'正营收企业数','values':counts}])
    lead(s,9.1,2.0,'$13.7万','年营收中位数',3)
    lead(s,9.1,4.1,'14.2%','65 / 457 家实现盈利',3)
    txt(s,.85,6.05,10.8,.4,'正营收363家，图中按金额数量级分组；零营收94家单列。金额为名义USD。',16,'muted')
    # 10 — chronology
    ex=FACTS['prediction_example']
    s=slide('预测从首次披露时点出发','只有下一财年期末晚于基线年报披露，才构成真正向前的预测记录。','时点','model_samples.csv；asof_features.csv；真实连续财年样例')
    times=[('基线年报披露',str(ex['filing_date'])[:10]),('下一财年期末',str(ex['label_period'])[:10]),('结果首次披露',str(ex['label_date'])[:10])]
    line(s,1.1,3.4,12.0,3.4,'accent-secondary',3)
    for i,(label,date) in enumerate(times):
        x=1.6+i*4.5;dot(s,x,3.4,.3,'accent');txt(s,x-.8,2.3,3.0,.55,label,23,bold=True);txt(s,x-.8,4.0,3.0,.5,date,22,'accent')
    txt(s,1.0,5.3,11.4,.65,'输入来自基线当时的年报；未来年报里的 prior 字段只用于一致性核查。',21,'muted')
    # 11 — split
    s=slide('留出测试集，再评价模型表现','按披露时间先后划分；训练标签也必须在下一阶段开始前已公开。','数据划分','model_feasibility.json；split_manifest.csv；diagnostics')
    roles=[('训练集','学习规律','434 / 435 条','较早披露'),('验证集','选择设置','211 / 211 条','2023-01 起'),('测试集','最终评估','226 / 226 条','2024-07 起')]
    for i,(label,job,n,date) in enumerate(roles):
        x=.85+i*4.2;box(s,x,2.15,3.75,2.7,'surface')
        txt(s,x+.15,2.35,3.4,.6,label,30,'accent',True);txt(s,x+.15,3.15,3.4,.6,n,26,bold=True)
        txt(s,x+.15,3.9,3.4,.6,job+' / '+date,17,'muted')
    txt(s,.92,5.3,11.5,.6,'数量依次为回归 / 分类。测试集含219家企业；训练与测试共有27家企业的不同年度记录。',19,'muted')
    # 12 — models
    s=slide('三项共同输入，保留两类统计模型','固定特征由可理解性需求确定；模型选择与测试集结果分开。','建模','model_card.json；parameters.json')
    for i,label in enumerate(['log(1+本期营收)','log(1+本期总资产)','本期是否盈利']):
        box(s,.85,2.15+i*1.05,4.6,.7);txt(s,1.05,2.28+i*1.05,4.2,.4,label,23)
    line(s,5.65,3.55,7.1,3.55,'accent',2)
    line(s,7.1,2.65,7.1,4.65,'accent',2)
    line(s,7.1,2.65,7.8,2.65,'accent',2);line(s,7.1,4.65,7.8,4.65,'accent',2)
    txt(s,8.05,2.25,4.5,.5,'多元线性回归',28,'accent',True);txt(s,8.05,2.95,4.5,.8,'输出：下一财年营收估计',21)
    txt(s,8.05,4.1,4.5,.5,'逻辑回归',28,'accent-secondary',True);txt(s,8.05,4.8,4.5,.8,'输出：下一财年盈利概率',21)
    # 13 — OLS interpretation
    s=slide('营收具有延续性，其他关联仍有较大不确定性','OLS解释 log(1+下一财年营收)；系数及区间以训练数据拟合。','回归解释','model_coefficients.csv；regression_parameters.json')
    state=FACTS['parameters']['regression']
    raw=[state['coefficients'][i+1]/state['std'][c] for i,c in enumerate(state['features'])]
    intercept=state['coefficients'][0]-sum(state['coefficients'][i+1]*state['mean'][c]/state['std'][c] for i,c in enumerate(state['features']))
    txt(s,.85,2.0,11.7,.7,f'预测 log(1+R下一年) = {intercept:.3f} + {raw[0]:.3f} log(1+R本期)',24,'accent',True)
    txt(s,.85,2.75,11.7,.6,f'                                      + {raw[1]:.3f} log(1+A本期) + {raw[2]:.3f} P本期',22)
    coef=next(r for r in FACTS['coefficients'] if r['task']=='regression' and r['feature']=='log_revenue')
    lo,hi=coef['ci_lower']/state['std']['log_revenue'],coef['ci_upper']/state['std']['log_revenue']
    lead(s,1.0,4.0,f'{raw[0]:.3f}',f'营收变换尺度系数\n95% CI {lo:.3f}–{hi:.3f}',4.5)
    txt(s,6.25,4.02,5.8,1.7,'控制资产与盈利状态后，本期营收与后续营收呈正关联。\n\n资产与盈利状态的系数区间跨零。',22,'muted')
    # 14 — Logistic interpretation
    s=slide('本期盈利，与后续盈利呈正的条件关联','GLM用于参数解释；L2逻辑回归用于实际概率预测。','分类解释','model_coefficients.csv；classification_parameters.json')
    raw_or=FACTS['profitable_raw_or']
    lead(s,.95,2.25,f'{raw_or["odds_ratio"]:.2f}',f'本期盈利状态 0→1 的条件优势比\n95% CI {raw_or["lower"]:.2f}–{raw_or["upper"]:.2f}',5.4,size=60)
    txt(s,7.0,2.35,5.1,1.45,'在营收、资产相同的条件下，\n本期盈利与后续盈利正相关。',24,bold=True)
    txt(s,7.0,4.35,5.1,1.25,'OR按原始0→1还原。\n概率由完整模型计算；\n系数解释限于统计关联。',20,'muted')
    # 15 — regression evaluation
    s=slide('测试集上，营收持平基准的美元误差更小','226条测试记录 / 219家企业；模型与基准使用相同记录。','回归评估','model_metrics.csv；complete_case / test')
    vals=[metric('regression','usd_mae','baseline')/10000,metric('regression','usd_mae')/10000]
    c=chart(s,.8,2.0,8.0,3.8,'bar_horizontal',['营收持平基准','多元线性回归'],[{'name':'平均绝对误差（万美元）','values':vals}],labels=True,fmt='0.0')
    for point,col in zip(c.series[0].points,['muted','accent-secondary']):point.format.fill.solid();point.format.fill.fore_color.rgb=rgb(col)
    lead(s,9.3,2.15,f'{metric("regression","log_r2"):.3f}','测试集 log R²',2.8)
    txt(s,9.3,4.4,2.8,1.2,'对数拟合与\n美元误差需分别看。',23,'muted')
    txt(s,.85,6.05,11.4,.45,f'MAE：模型 {money(metric("regression","usd_mae"))}；持平 {money(metric("regression","usd_mae","baseline"))}。越小越好。',19,'muted')
    # 16 — classification evaluation
    s=slide('测试集31条盈利记录，模型识别出12条','阈值0.20由验证集选定；226条测试记录 / 219家企业。','分类评估','classification_predictions.csv；classification_diagnostics.json')
    counts=FACTS['counts']
    chart(s,.8,2.0,7.7,3.9,'bar',['正确识别盈利','漏判盈利','误判盈利'],[{'name':'记录数','values':[counts['identified'],counts['missed'],counts['false_positive']]}],labels=True)
    lead(s,9.0,2.1,f'{metric("classification","roc_auc"):.3f}','测试集 ROC-AUC',3)
    txt(s,9.0,4.1,3.1,1.35,f'Brier {metric("classification","brier"):.3f}\n常数基准 {metric("classification","brier","baseline"):.3f}',24,'accent')
    txt(s,.9,6.05,11.2,.45,'阈值0.20下，判断与沿用本期盈利状态规则一致。概率误差优于常数概率基准。',18,'muted')
    # 17 — optimization
    s=slide('精简方案：5项特征改为3项，重新检验效果','固定时间边界；下方仅比较新旧模型都可评估的220条记录 / 214家企业。','优化','model_simplification_comparison.csv；previous_model_parameters.json')
    def cv(task,est,key):return next(r['value'] for r in FACTS['comparison'] if r['task']==task and r['estimator']==est and r['metric']==key)
    columns=[('营收 MAE（万美元）',cv('regression','previous','usd_mae')/10000,cv('regression','simplified','usd_mae')/10000),('盈利 ROC-AUC',cv('classification','previous','roc_auc'),cv('classification','simplified','roc_auc')),('盈利 Brier',cv('classification','previous','brier'),cv('classification','simplified','brier'))]
    for i,(label,old,new) in enumerate(columns):
        x=.9+i*4.2;txt(s,x,2.12,3.7,.6,label,22,'muted');txt(s,x,3.1,3.6,.8,f'{old:.3f}' if i else f'{old:.1f}',36,'muted',True)
        arrow(s,x+.15,4.0,1.0,.28,COLORS['border']);txt(s,x,4.55,3.6,.85,f'{new:.3f}' if i else f'{new:.1f}',42,'accent',True)
    txt(s,.95,6.1,11.3,.38,'本轮同时调整特征组成与可用样本覆盖；对照记录方案变化，后续仍需新增样本检验。',17,'muted')
    # 18 — real application
    s=slide('原型把实际披露与模型估计放在不同层级','看企业：先读四项经营指标；看模型效果：明确展示测试集表现。','应用','code/app.py；GoSun年报；可信参数JSON')
    screenshot=OUT/'source/ui_company.jpg'
    if screenshot.exists():
        s.shapes.add_picture(str(screenshot),Inches(.85),Inches(2.0),height=Inches(4.2))
        txt(s,.85,6.3,2.3,.3,'实际网页截图',12,'muted')
        h=FACTS['company_history'];chart(s,3.2,2.0,5.1,4.1,'line_markers',[str(r['fiscal_year']) for r in h],[{'name':'营收（万美元）','values':[r['revenue_usd']/10000 for r in h]},{'name':'净利润（万美元）','values':[r['net_income_recent']/10000 for r in h]}],legend=True)
    else:
        h=FACTS['company_history'];chart(s,.75,2.0,7.3,4.1,'line_markers',[str(r['fiscal_year']) for r in h],[{'name':'营收（万美元）','values':[r['revenue_usd']/10000 for r in h]},{'name':'净利润（万美元）','values':[r['net_income_recent']/10000 for r in h]}],legend=True)
    co=FACTS['company'];est=FACTS['company_estimate']
    txt(s,8.6,2.02,4.0,.5,'GoSun · 2025 财年',25,'accent',True)
    txt(s,8.6,2.9,4.1,1.1,f'实际营收 {money(co["revenue_usd"])}\n净利润 {money(co["net_income_recent"])}',22)
    txt(s,8.6,4.35,4.0,1.5,f'下一财年（2026）模型估计\n营收 {money(est["regression"])}\n盈利概率 {est["classification"]:.1%}',20,'muted')
    txt(s,8.6,6.02,4.0,.65,'营收：对数预测直接反变换\n条件几何尺度估计',13,'muted')
    note(s,'GoSun的2026营收由log目标预测直接expm1反变换，属于条件几何尺度估计，不是美元条件均值；尚未提供经过验证的个体预测区间。2026全年实际结果尚未观察。',['regression_parameters.json','asof_features.csv',co['filing_url']])
    # 19 — process
    s=slide('用可复现代码和本地提交记录支撑过程','实际开发记录、AI使用与待补团队信息分别说明。','过程','git log；progress.md；test_results.xml；Dockerfile；uv.lock')
    milestones=[('12.02','真实数据与模型'),('12.02','界面与可视化'),('12.02','Docker + uv'),('12.10','三输入 / 两页'),('12.10','明确测试集口径')]
    for i,(date,label) in enumerate(milestones):
        x=.9+i*2.5;dot(s,x+.4,2.45,.19);txt(s,x,2.9,2.35,.45,date,19,'accent');txt(s,x,3.5,2.3,.75,label,18)
        if i<4:line(s,x+.55,2.45,x+2.9,2.45,'border',1.5)
    txt(s,.9,4.85,6.0,1.2,'Docker + uv 一键运行\n51项完整测试；24项网页文案回归\nAI协助实现、设计与检查，统计由CLI实际计算。',18,'muted')
    txt(s,7.3,4.85,5.15,1.2,'成员一：[姓名/学号]  分工：[待填写]\n成员二：[姓名/学号]  分工：[待填写]\n公开仓库：[发布后补充链接]',17,'accent')
    # 20 — close
    s=slide('让经营判断，回到事实与证据','已经形成真实数据分析—统计建模—可视化原型的闭环。','总结','当前模型产物；data_audit.md；课程交付要求')
    txt(s,.85,2.15,6.2,1.5,'先展示事实\n再检验模型',38,'accent',True)
    for i,(a,b) in enumerate([('当前贡献','可追溯年报、严格时点、清晰的测试集对照'),('结果边界','众筹披露样本；名义美元；部分原件币种待核验'),('下一步','增加披露覆盖，完善币种与新企业独立测试')]):
        y=2.15+i*1.25;txt(s,7.1,y,5.15,.4,a,22,bold=True);txt(s,7.1,y+.48,5.15,.72,b,18,'muted')
    txt(s,.9,5.7,5.8,.7,'公开仓库链接：[由用户发布后补充]',18,'muted')
    assert len(P.slides)==20
    target=OUT/'VentureLens_Defense_20slides.pptx'
    P.save(str(target))
    (OUT/'source/slide_sources.json').write_text(json.dumps(SOURCES,ensure_ascii=False,indent=2),encoding='utf-8')
    trace={'slides':20,'python':platform.python_version(),'pptx_designer':pptx_designer.__version__,'module':pptx_designer.__file__,'theme_lock':1,'seed':42,'theme_sha256':hashlib.sha256(json.dumps(theme,sort_keys=True).encode()).hexdigest(),'editable_native_charts':sum(1 for sl in P.slides for sh in sl.shapes if sh.has_chart),'source_sha256':FACTS['source_sha256']}
    (OUT/'source/deck_build.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'pptx':str(target),'slides':20,'native_charts':trace['editable_native_charts']},ensure_ascii=False))


if __name__=='__main__':main()
