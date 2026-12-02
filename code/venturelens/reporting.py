import platform
import pandas as pd
from .config import DOCS, ARTIFACTS, DATA, FREEZE_DATE, INDEX_URL
from .storage import read_json, read_csv, data_size, write_json

def table(d):
    if d.empty:return '暂无可用记录。'
    # Avoid an extra optional tabulate dependency.
    cells=d.astype(str)
    return '| '+' | '.join(cells.columns)+' |\n| '+' | '.join(['---']*len(cells.columns))+' |\n'+'\n'.join('| '+' | '.join(row)+' |' for row in cells.to_numpy())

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
                  'log尺度拟合改善不等于美元误差改善；当前结果不支持将模型作为更可靠的经营决策依据。')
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

{table(tests.round(5))}

{findings}

主模型结果不会因测试集表现改变。winsor、插补、年龄0–5年、低基数排除和新公司留出结果见 `sensitivity_results.json` 与 metrics。无法达到预算的敏感性明确记录。CIK bootstrap区间见 `metric_bootstrap_ci.csv`；区间跨零时不宣称改进稳定。固定连续披露趋势仅取2021–2024每年均符合定义的共同CIK，不把构成变化当增长。

## 模型解释与实际应用

OLS连续变量按训练标准差解释；log目标系数的exp(beta)-1是条件几何尺度的相对变化，非美元利润。Logistic OR为优势比，非概率倍数。所有关联不证明因果，多参数p值属于探索性。企业研究页提供同财年、同年龄/上期规模可比组，排除目标公司；N<30不输出精确百分位。评估页只对真实合格企业计算，缺失核心营收或年龄、关键缺失过半时停止；训练范围外有警告。不提供未经验证个体预测区间。

## 创新、限制与反思

把版本时间、分母有效性、样本流和可比组规则直接呈现在分析产品中，避免将清洗结果包装为绝对潜力评分。主要限制是自行申报错误、披露选择偏差、未披露不等于失败、非随机样本、名义USD及缺少可靠行业分类。后续披露/未披露基线差异见 `followup_selection.csv`，仍含冻结末端的行政删失。

## 团队协作、过程与AI使用

当前由用户提出需求、提供课程PDF并确认范围，AI代理实现代码与文档。成员身份、分工与课堂模型清单尚未提供，不能虚构。真实执行过程见 `docs/progress.md`；本地Git提交可作为后续过程证据。AI用于代码编写、检查、文档整理；数值结果只能来自真实CLI运行。公开GitHub/Gitee仓库由用户完成，PPT及不超过5分钟视频按用户要求留到最后。课程要求组员不超过4人、介绍10分钟和问答5分钟，以课程实际通知为准。

## 交付状态

代码、数据和分析产物以实际文件为准；本报告Markdown可重建，运行 `python code/venturelens_cli.py report` 生成课程正式报告 `docs/report.pdf`。PPT、视频、远程仓库发布不作为本轮完成项。不得将测试合成数据作为分析结果。
'''
    (DOCS/'report.md').write_text(report,encoding='utf-8')
    write_json(ARTIFACTS/'data_size_audit.json',data_size())
