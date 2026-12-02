# VentureLens：美国众筹年轻企业经营潜力分析

## 问题背景与研究目标

以美国 Regulation Crowdfunding 年度申报企业为研究对象，分析规模、盈利、财务安全与效率。检验已披露经营特征对后续营收和盈利的统计解释能力，并比较持平营收及常数盈利概率基准。经营潜力不等于商业成功，不形成投资评级。

## 数据与预处理

冻结日 2026-12-02，公司财年 4971，独立公司 2809；初创定义为财年期末年龄0–10年，未知年龄不进入主样本。范围与缺季详见 [数据审计](data_audit.md)。仅 C-AR/C-AR/A 构造面板，每公司财年一条最新有效版；首次有效版用于预测。逐字段处理缺失、原始零值与异常。负利润保留，负营收等未核验值在分析列隔离；保留原值和 accession。

样本流与质量表位于 artifacts；指标分母缺失、非有限或不大于零时返回NA，每个指标独立报告有效N。COGS不披露不补零，ROA和资产周转率使用两期平均资产。

### 真实可追溯样例（结构化数值，原件核验状态另见审计）

| name | cik | accession | period_end | revenue_usd | net_income_recent | assets_recent | filing_url |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Here To Serve Holding Corp | 0000732935 | 0000732935-23-000002 | 2022-09-30 | 2031903.0 | -450656.0 | 4609813.0 | https://www.sec.gov/Archives/edgar/data/732935/000073293523000002/ |
| EQUAL EXCHANGE INC | 0000797046 | 0000797046-24-000004 | 2024-05-01 | 72141679.0 | 324013.0 | 40742315.0 | https://www.sec.gov/Archives/edgar/data/797046/000079704624000004/ |
| Allibelle Foods, Inc. | 0001850281 | 0000891839-22-000005 | 2021-12-31 | 276314.34 | -391256.45 | 507084.34 | https://www.sec.gov/Archives/edgar/data/1850281/000089183922000005/ |
| Amplio.ai, Inc. | 0001798341 | 0000897069-22-000264 | 2021-12-31 | 701366.0 | -805603.0 | 214071.0 | https://www.sec.gov/Archives/edgar/data/1798341/000089706922000264/ |
| Backstage Capital, LLC | 0001839828 | 0000905718-21-000647 | 2020-12-31 | 0.0 | 0.0 | 0.0 | https://www.sec.gov/Archives/edgar/data/1839828/000090571821000647/ |

## 数据探索与结果

以下表为0–10年样本的年度横截面，同CIK同日历年有多个期末时取末次期末，金额为名义USD。各年度公司构成变化，不能将横截面中位数变化称作同一家企业的增长。精确分位数、异常与缺失率见 `eda_summary.csv`；相关性采用Spearman，成对N单列，Pearson作为补充。

| fiscal_year | company_years | companies | revenue_n | revenue_median | revenue_p25 | revenue_p75 | profitable_n | profitable_share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2013 | 1 | 1 | 1 | 35899.0 | 35899.0 | 35899.0 | 1 | 0.0 |
| 2014 | 1 | 1 | 1 | 3795277.0 | 3795277.0 | 3795277.0 | 1 | 0.0 |
| 2016 | 2 | 2 | 2 | 284600.0 | 193155.0 | 376045.0 | 2 | 0.0 |
| 2017 | 11 | 11 | 11 | 1420.59 | 0.0 | 280264.0 | 11 | 0.0909 |
| 2018 | 290 | 290 | 290 | 38995.0 | 0.0 | 431649.2925 | 290 | 0.131 |
| 2019 | 368 | 368 | 367 | 76247.28 | 59.295 | 588603.5 | 368 | 0.1114 |
| 2020 | 476 | 476 | 476 | 90341.0 | 215.5 | 533663.5 | 476 | 0.1071 |
| 2021 | 707 | 707 | 703 | 131339.76 | 0.0 | 725500.0 | 707 | 0.1612 |
| 2022 | 746 | 746 | 745 | 146618.0 | 24.25 | 894301.0 | 746 | 0.0992 |
| 2023 | 586 | 586 | 583 | 190311.32 | 1994.5 | 1082311.5 | 586 | 0.0836 |
| 2024 | 607 | 607 | 607 | 175168.0 | 557.0 | 990131.0 | 607 | 0.1236 |
| 2025 | 457 | 457 | 457 | 137329.0 | 1228.0 | 988848.5 | 457 | 0.1422 |
| 2026 | 16 | 16 | 16 | 127605.0 | 2193.25 | 311099.25 | 16 | 0.1875 |

最近较完整财年2025：0–10年样本457家，营收中位数137,329 USD，IQR为1,228–988,848 USD；有净利润数据457家，盈利比例14.2%。营收四分位跨度较大，不能用单一均值代表典型企业；这些为披露样本的描述，不能解释为全部初创企业的总体比例。

## 模型、评估与优化

实际模式：forward；模型状态：trained。前瞻可行性先检查连续配对、独立企业、时间划分、标签可用性及少数类参数预算；不足则显式转为回顾性内部历史验证（prior与recent同时公开），停用未来预测；备用亦不足则不拟合。

回归使用OLS解释log1p营收，以当前营收持平为基准。直接expm1预测代表条件几何尺度，不声称美元条件均值。分类使用L2 Logistic回归；C按验证Brier选择，阈值按验证F1固定；另拟合GLM做条件解释，分离/不收敛时撤去经典推断。预处理只拟合训练集；按季度分时段，purge未及时公开标签。重复公司用CIK聚类稳健SE，单公司截面HC3。误差不缩尾，零值使MAPE不适用。

| task | variant | split | estimator | metric | value | n | companies |
| --- | --- | --- | --- | --- | --- | --- | --- |
| regression | complete_case | test | model | log_r2 | 0.74854 | 220 | 214 |
| regression | complete_case | test | model | usd_mae | 1497125.11894 | 220 | 214 |
| regression | complete_case | test | model | usd_rmse | 6006608.8406 | 220 | 214 |
| regression | complete_case | test | model | usd_median_ae | 160086.26867 | 220 | 214 |
| regression | complete_case | test | baseline | log_r2 | 0.7134 | 220 | 214 |
| regression | complete_case | test | baseline | usd_mae | 1135827.5065 | 220 | 214 |
| regression | complete_case | test | baseline | usd_rmse | 4932132.26067 | 220 | 214 |
| regression | complete_case | test | baseline | usd_median_ae | 118569.985 | 220 | 214 |
| classification | complete_case | test | model | roc_auc | 0.54306 | 220 | 214 |
| classification | complete_case | test | model | pr_ap | 0.17732 | 220 | 214 |
| classification | complete_case | test | model | brier | 0.12093 | 220 | 214 |
| classification | complete_case | test | model | accuracy | 0.72727 | 220 | 214 |
| classification | complete_case | test | model | precision | 0.15556 | 220 | 214 |
| classification | complete_case | test | model | recall | 0.24138 | 220 | 214 |
| classification | complete_case | test | model | f1 | 0.18919 | 220 | 214 |
| classification | complete_case | test | baseline | roc_auc | 0.5 | 220 | 214 |
| classification | complete_case | test | baseline | pr_ap | 0.13182 | 220 | 214 |
| classification | complete_case | test | baseline | brier | 0.11499 | 220 | 214 |
| classification | complete_case | test | baseline | accuracy | 0.86818 | 220 | 214 |
| classification | complete_case | test | baseline | precision | 0.0 | 220 | 214 |
| classification | complete_case | test | baseline | recall | 0.0 | 220 | 214 |
| classification | complete_case | test | baseline | f1 | 0.0 | 220 | 214 |
| classification | complete_case | test | current_state_rule | roc_auc | 0.65824 | 220 | 214 |
| classification | complete_case | test | current_state_rule | pr_ap | 0.26323 | 220 | 214 |
| classification | complete_case | test | current_state_rule | brier | 0.13636 | 220 | 214 |
| classification | complete_case | test | current_state_rule | accuracy | 0.86364 | 220 | 214 |
| classification | complete_case | test | current_state_rule | precision | 0.47826 | 220 | 214 |
| classification | complete_case | test | current_state_rule | recall | 0.37931 | 220 | 214 |
| classification | complete_case | test | current_state_rule | f1 | 0.42308 | 220 | 214 |
| classification | complete_case | test | model_same_state_subset | roc_auc | 0.54306 | 220 | 214 |
| classification | complete_case | test | model_same_state_subset | pr_ap | 0.17732 | 220 | 214 |
| classification | complete_case | test | model_same_state_subset | brier | 0.12093 | 220 | 214 |
| classification | complete_case | test | model_same_state_subset | accuracy | 0.72727 | 220 | 214 |
| classification | complete_case | test | model_same_state_subset | precision | 0.15556 | 220 | 214 |
| classification | complete_case | test | model_same_state_subset | recall | 0.24138 | 220 | 214 |
| classification | complete_case | test | model_same_state_subset | f1 | 0.18919 | 220 | 214 |

真实最终测试集：OLS log R²=0.749，营收持平基准为0.713；模型美元MAE=1,497,125 USD，基准=1,135,828 USD。分类ROC-AUC=0.543，AP=0.177，Brier=0.1209，常数基准=0.1150。log尺度拟合改善不等于美元误差改善；当前结果不支持将模型作为更可靠的经营决策依据。

主模型结果不会因测试集表现改变。winsor、插补、年龄0–5年、低基数排除和新公司留出结果见 `sensitivity_results.json` 与 metrics。无法达到预算的敏感性明确记录。CIK bootstrap区间见 `metric_bootstrap_ci.csv`；区间跨零时不宣称改进稳定。固定连续披露趋势仅取2021–2024每年均符合定义的共同CIK，不把构成变化当增长。

## 模型解释与实际应用

OLS连续变量按训练标准差解释；log目标系数的exp(beta)-1是条件几何尺度的相对变化，非美元利润。Logistic OR为优势比，非概率倍数。所有关联不证明因果，多参数p值属于探索性。企业研究页提供同财年、同年龄/上期规模可比组，排除目标公司；N<30不输出精确百分位。评估页只对真实合格企业计算，缺失核心营收或年龄、关键缺失过半时停止；训练范围外有警告。不提供未经验证个体预测区间。

## 创新、限制与反思

把版本时间、分母有效性、样本流和可比组规则直接呈现在分析产品中，避免将清洗结果包装为绝对潜力评分。主要限制是自行申报错误、披露选择偏差、未披露不等于失败、非随机样本、名义USD及缺少可靠行业分类。后续披露/未披露基线差异见 `followup_selection.csv`，仍含冻结末端的行政删失。

## 团队协作、过程与AI使用

当前由用户提出需求、提供课程PDF并确认范围，AI代理实现代码与文档。成员身份、分工与课堂模型清单尚未提供，不能虚构。真实执行过程见 `docs/progress.md`；本地Git提交可作为后续过程证据。AI用于代码编写、检查、文档整理；数值结果只能来自真实CLI运行。公开GitHub/Gitee仓库由用户完成，PPT及不超过5分钟视频按用户要求留到最后。课程要求组员不超过4人、介绍10分钟和问答5分钟，以课程实际通知为准。

## 交付状态

代码、数据和分析产物以实际文件为准；本报告Markdown可重建，运行 `python code/venturelens_cli.py report` 生成课程正式报告 `docs/report.pdf`。PPT、视频、远程仓库发布不作为本轮完成项。不得将测试合成数据作为分析结果。
