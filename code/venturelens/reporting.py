import platform
import pandas as pd
from .config import DOCS, ARTIFACTS, DATA, FREEZE_DATE, INDEX_URL
from .storage import read_json, read_csv, data_size, write_json

def table(d):
    if d.empty:return '暂无可用记录。'
    # Avoid an extra optional tabulate dependency.
    cells=d.to_numpy()
    return '| '+' | '.join(str(c) for c in d.columns)+' |\n| '+' | '.join(['---']*len(d.columns))+' |\n'+'\n'.join(
        '| '+' | '.join(str(value) if pd.notna(value) else '暂缺' for value in row)+' |' for row in cells)

def reports(panel=None):
    manifest=read_json(DATA/'manifest.json',{})
    feasibility=read_json(ARTIFACTS/'model_feasibility.json',{})
    card=read_json(ARTIFACTS/'model_card.json',{'status':'blocked'})
    missing=manifest.get('missing_quarters',[])
    files=manifest.get('files',[])
    schema=read_json(ARTIFACTS/'schema_audit.json',[])
    filing_audit=read_json(ARTIFACTS/'filing_verification.json',{})
    observations=filing_audit.get('results',[])
    xml_matches=sum(x.get('status')=='financial_xml_fields_matched' for x in observations)
    period_matches=sum(bool(x.get('period_verified')) for x in observations)
    rows=len(panel) if panel is not None else 0
    companies=panel.cik.nunique() if panel is not None else 0
    delivery=DOCS.parent/'deliverables'
    media_ready=all((delivery/name).is_file() for name in ['VentureLens_Defense_20slides.pptx','VentureLens_Project_Video.mp4'])
    media_status=('已生成20页可编辑PPT及150秒配乐字幕视频，见deliverables；两位成员姓名、学号、分工与公开仓库链接保留占位。' if media_ready else '答辩PPT与项目视频以deliverables目录中的实际文件为准。')
    audit=f'''# 数据可行性审计

冻结日：{FREEZE_DATE}。Python {platform.python_version()}。来源：[SEC Crowdfunding Offerings Data Sets]({INDEX_URL})。

## 实际获取

请求范围：{manifest.get('requested_start','尚未请求')}–{manifest.get('requested_end','尚未请求')}。成功/缓存 ZIP：{sum(x.get('status')!='missing' for x in files)}。缺失季度：{', '.join(missing) or '无'}。

实际公司财年 {rows}，独立公司 {companies}；schema 审计条目 {len(schema)}，详见 `artifacts/schema_audit.json`。字段缺列、额外列、编码、分隔符和空白数量保存在该文件；原 ZIP 不修改。合并核查见 `join_audit.json`，解析/异常/撤回见同目录审计表。

三表只读取必要原始列；source 保留年度申报、修订、撤回和终止记录。财务值为企业自行申报，存在结构化数据不表示经过审计。结构化金额暂按名义 USD，需结合原件核对；币种不明的原件核验不能声称已完成。

## 原件抽查

已抽查原始XML {len(observations)} 家，其中营收、净利润、资产三项均匹配 {xml_matches} 家，XML财年与PERIOD匹配 {period_matches} 家。完整币种及附件财务报表核验 {filing_audit.get('fully_verified',0)} 家。附件TLS连接失败和无明确币种文本等实际限制见 `artifacts/filing_verification.json`；不能将XML字段一致称为财务审计，也不能由美元符号或美国地址推定币种。

## 版本与预测可行性

撤回无法确定对应 accession 时，保守排除相关公司财年，不将整家公司视为倒闭。同日版本无法确定先后者不进入向前预测。最新有效版用于描述，首次有效版用于 as-of 特征；未填充未来 prior 数据。相邻财年间隔 330–400 天；下一期末须晚于基线披露，标签披露须晚于基线。

模式：{feasibility.get('mode','blocked')}。闸门通过：{feasibility.get('passed',False)}。完整理由与各任务 N、类别、参数数、时间界限：`artifacts/model_feasibility.json`。

## 数据体积与再利用

数据字节预算以 `python code/venturelens_cli.py verify` 重新计算，严格小于10,000,000 bytes，包含全部 data 文件。ZIP 不作为提交数据，也不以压缩体积替代该预算。

[SEC Webmaster FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions)说明政府创作内容及 EDGAR 公开申报内容可以访问和再利用。本项目只保留必要财务/标识字段，不发布签名、街道地址或附件；代码许可不覆盖第三方内容。2026-12-02核查。
'''
    (DOCS/'data_audit.md').write_text(audit,encoding='utf-8')
    examples=panel.sort_values('accession').drop_duplicates('cik').head(5)[['name','cik','accession','period_end','revenue_usd','net_income_recent','assets_recent','filing_url']] if rows else pd.DataFrame()
    if rows: examples.to_csv(ARTIFACTS/'traceable_examples.csv',index=False)
    annual=read_csv(ARTIFACTS/'annual_summary.csv') if (ARTIFACTS/'annual_summary.csv').exists() else pd.DataFrame()
    eda_finding='暂无可报告的年度横截面。'
    if len(annual):
        complete=annual[(annual.fiscal_year<int(FREEZE_DATE[:4]))&(annual.companies>=30)]
        if len(complete):
            r=complete.iloc[-1]
            eda_finding=(f'最近较完整财年{int(r.fiscal_year)}：0–10年样本{int(r.companies)}家，营收中位数{r.revenue_median:,.0f} USD，'
                         f'IQR为{r.revenue_p25:,.0f}–{r.revenue_p75:,.0f} USD；有净利润数据{int(r.profitable_n)}家，盈利比例{r.profitable_share:.1%}。'
                         '营收四分位跨度较大，不能用单一均值代表典型企业；这些为披露样本的描述，不能解释为全部初创企业的总体比例。')
    m=read_csv(ARTIFACTS/'model_metrics.csv') if (ARTIFACTS/'model_metrics.csv').exists() and (ARTIFACTS/'model_metrics.csv').stat().st_size>5 else pd.DataFrame()
    tests=m[(m.split=='test')&(m.variant=='complete_case')] if len(m) else m
    findings='模型未完成，暂无可报告的测试结论。'
    if len(tests):
        def val(task,est,metric):
            v=tests[(tests.task==task)&(tests.estimator==est)&(tests.metric==metric)]
            return float(v.value.iloc[0]) if len(v) else float('nan')
        findings=(f'真实最终测试集：OLS log R²={val("regression","model","log_r2"):.3f}，营收持平基准为{val("regression","baseline","log_r2"):.3f}；'
                  f'模型美元MAE={val("regression","model","usd_mae"):,.0f} USD，基准={val("regression","baseline","usd_mae"):,.0f} USD。'
                  f'分类ROC-AUC={val("classification","model","roc_auc"):.3f}，AP={val("classification","model","pr_ap"):.3f}，'
                  f'Brier={val("classification","model","brier"):.4f}，常数基准={val("classification","baseline","brier"):.4f}。'
                  f'美元MAE较持平基准{"降低" if val("regression","model","usd_mae")<val("regression","baseline","usd_mae") else "增加"}；'
                  f'分类概率误差较常数基准{"降低" if val("classification","model","brier")<val("classification","baseline","brier") else "增加"}。各指标对应不同评价尺度。')
    coefficients=read_csv(ARTIFACTS/'model_coefficients.csv') if (ARTIFACTS/'model_coefficients.csv').exists() else pd.DataFrame()
    comparison_path=ARTIFACTS/'model_simplification_comparison.csv'
    comparison=read_csv(comparison_path) if comparison_path.exists() and comparison_path.stat().st_size>5 else pd.DataFrame()
    comparison=comparison[comparison.metric.isin(['usd_mae','log_r2','roc_auc','brier','f1'])] if len(comparison) else comparison
    diagnostics=[]
    for task in ['regression','classification']:
        d=read_json(ARTIFACTS/f'{task}_diagnostics.json',{})
        diagnostics.append({'task':task,'covariance':d.get('covariance'),
            'training_n':d.get('split_ranges',{}).get('train',{}).get('n'),
            'validation_n':d.get('split_ranges',{}).get('validation',{}).get('n'),
            'test_n':d.get('split_ranges',{}).get('test',{}).get('n'),
            'threshold_or_bp_pvalue':d.get('threshold',d.get('bp_pvalue'))})
    report=f'''# VentureLens：美国众筹年轻企业经营潜力分析

## 问题背景与研究目标

以美国 Regulation Crowdfunding 年度申报企业为研究对象，分析规模、盈利、财务安全与效率。检验已披露经营特征对后续营收和盈利的统计解释能力，并比较持平营收及常数盈利概率基准。经营潜力不等于商业成功，不形成投资评级。

## 数据与预处理

冻结日 {FREEZE_DATE}，公司财年 {rows}，独立公司 {companies}；初创定义为财年期末年龄0–10年，未知年龄不进入主样本。范围与缺季详见 [数据审计](data_audit.md)。仅 C-AR/C-AR/A 构造面板，每公司财年一条最新有效版；首次有效版用于预测。逐字段处理缺失、原始零值与异常。负利润保留，负营收等未核验值在分析列隔离；保留原值和 accession。

样本流与质量表位于 artifacts；指标分母缺失、非有限或不大于零时返回NA，每个指标独立报告有效N。COGS不披露不补零，ROA和资产周转率使用两期平均资产。

### 真实可追溯样例（结构化数值，原件核验状态另见审计）

{table(examples)}

## 数据探索与结果

以下表为0–10年样本的年度横截面，同CIK同日历年有多个期末时取末次期末，金额为名义USD。各年度公司构成变化，不能将横截面中位数变化称作同一家企业的增长。精确分位数、异常与缺失率见 `eda_summary.csv`；相关性采用Spearman，成对N单列，Pearson作为补充。

{table(annual.round(4))}

{eda_finding}

## 模型、评估与优化

实际模式：{feasibility.get('mode','blocked')}；模型状态：{card.get('status')}。前瞻可行性先检查连续配对、独立企业、时间划分、标签可用性及少数类参数预算；不足则显式转为回顾性内部历史验证（prior与recent同时公开），停用未来预测；备用亦不足则不拟合。

回归使用OLS解释log1p营收，以当前营收持平为基准。直接expm1预测代表条件几何尺度，不声称美元条件均值。分类使用L2 Logistic回归；C按验证Brier选择，阈值按验证F1固定；另拟合GLM做条件解释，分离/不收敛时撤去经典推断。预处理只拟合训练集；按季度分时段，purge未及时公开标签。重复公司用CIK聚类稳健SE，单公司截面HC3。误差不缩尾，零值使MAPE不适用。

2026-12-10按用户确认的精简方案，两类模型统一固定三个输入：log1p本期营收、log1p本期总资产、本期净利润是否大于0。企业年龄仅用于样本筛选与敏感性。特征由可读性需求事先确定，没有按最终测试性能选择。固定划分起点为验证2023-01-01、最终测试2024-07-01；时间边界沿用精简前版本。

{table(tests.round(5))}

{findings}

### 参数解释与诊断

{table(coefficients.round(5))}

{table(pd.DataFrame(diagnostics))}

完整时间范围、VIF、异方差检验、收敛与阈值规则见 regression_diagnostics.json 和 classification_diagnostics.json；残差见 regression_predictions.csv，Q-Q见qq_data.csv，ROC/PR/校准数据见classification_curves.csv。连续输入的系数按训练标准差解释；本期盈利状态也按训练均值和标准差编码，OR按该尺度解释。推断用GLM系数，部署用正则化逻辑回归系数，二者在产物中分开保存。

### 精简前后的相同记录对照

冻结49b16d6版本的两个模型参数于previous_model_parameters.json；使用旧、新模型共同具备完整特征的最终测试记录比较，两者采用各自训练时确定的预处理及分类阈值。共同记录数与当前完整测试样本数可能不同。该对照用于记录界面及模型精简的影响，不据此重新选择特征或参数。

{table(comparison.round(5))}

主模型结果不会因测试集表现改变。winsor、插补、年龄0–5年、低基数排除和新公司留出结果见 `sensitivity_results.json` 与 metrics。无法达到预算的敏感性明确记录。CIK bootstrap区间见 `metric_bootstrap_ci.csv`；区间跨零时不宣称改进稳定。固定连续披露趋势仅取2021–2024每年均符合定义的共同CIK，不把构成变化当增长。

## 模型解释与实际应用

OLS连续变量按训练标准差解释；log目标系数的exp(beta)-1是条件几何尺度的相对变化，非美元利润。Logistic OR为优势比，非概率倍数。所有关联不证明因果，多参数p值属于探索性。网站按“看企业”和“看模型效果”两个入口组织；企业页展示营收、净利润、营收同比和总资产，以及一张收入/利润趋势图；点击按钮后查看估计。模型页用美元平均误差和盈利识别/漏判/误判家次解释测试结果。财务安全、效率、可比分析与诊断保留在分析产物和本说明中。只对真实合格企业计算估计，缺失营收、资产、利润或无法核实年龄时显示资料状态；迟报和超出训练范围另作提示。不提供未经验证个体预测区间。

## 创新、限制与反思

把版本时间、分母有效性、样本流和可比组规则直接呈现在分析产品中，避免将清洗结果包装为绝对潜力评分。主要限制是自行申报错误、披露选择偏差、未披露不等于失败、非随机样本、名义USD及缺少可靠行业分类。后续披露/未披露基线差异见 `followup_selection.csv`，仍含冻结末端的行政删失。

## 团队协作、过程与AI使用

当前由用户提出需求、提供课程PDF并确认范围，AI代理实现代码与文档。已确认两位成员，姓名、学号与具体分工待填写；课堂模型清单尚未提供。真实执行过程见 `docs/progress.md`；本地Git提交记录开发节点。AI用于代码编写、检查、文档整理、PPT设计、字幕和原创配乐生成；数值结果来自真实CLI运行。公开GitHub/Gitee仓库由用户完成。课程要求介绍10分钟和问答5分钟，以课程实际通知为准。

## 交付状态

代码、数据和分析产物以实际文件为准；本报告Markdown可重建，运行 `python code/venturelens_cli.py report` 生成课程正式报告 `docs/report.pdf`。{media_status} 视频无配音和人物出镜。公开仓库由用户发布，当前维护本地Git。
'''
    (DOCS/'report.md').write_text(report,encoding='utf-8')
    (ARTIFACTS/'model_details.md').write_text(report,encoding='utf-8')
    write_json(ARTIFACTS/'data_size_audit.json',data_size())
