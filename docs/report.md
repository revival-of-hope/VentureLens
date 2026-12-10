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
| 2013.0 | 1.0 | 1.0 | 1.0 | 35899.0 | 35899.0 | 35899.0 | 1.0 | 0.0 |
| 2014.0 | 1.0 | 1.0 | 1.0 | 3795277.0 | 3795277.0 | 3795277.0 | 1.0 | 0.0 |
| 2016.0 | 2.0 | 2.0 | 2.0 | 284600.0 | 193155.0 | 376045.0 | 2.0 | 0.0 |
| 2017.0 | 11.0 | 11.0 | 11.0 | 1420.59 | 0.0 | 280264.0 | 11.0 | 0.0909 |
| 2018.0 | 290.0 | 290.0 | 290.0 | 38995.0 | 0.0 | 431649.2925 | 290.0 | 0.131 |
| 2019.0 | 368.0 | 368.0 | 367.0 | 76247.28 | 59.295 | 588603.5 | 368.0 | 0.1114 |
| 2020.0 | 476.0 | 476.0 | 476.0 | 90341.0 | 215.5 | 533663.5 | 476.0 | 0.1071 |
| 2021.0 | 707.0 | 707.0 | 703.0 | 131339.76 | 0.0 | 725500.0 | 707.0 | 0.1612 |
| 2022.0 | 746.0 | 746.0 | 745.0 | 146618.0 | 24.25 | 894301.0 | 746.0 | 0.0992 |
| 2023.0 | 586.0 | 586.0 | 583.0 | 190311.32 | 1994.5 | 1082311.5 | 586.0 | 0.0836 |
| 2024.0 | 607.0 | 607.0 | 607.0 | 175168.0 | 557.0 | 990131.0 | 607.0 | 0.1236 |
| 2025.0 | 457.0 | 457.0 | 457.0 | 137329.0 | 1228.0 | 988848.5 | 457.0 | 0.1422 |
| 2026.0 | 16.0 | 16.0 | 16.0 | 127605.0 | 2193.25 | 311099.25 | 16.0 | 0.1875 |

最近较完整财年2025：0–10年样本457家，营收中位数137,329 USD，IQR为1,228–988,848 USD；有净利润数据457家，盈利比例14.2%。营收四分位跨度较大，不能用单一均值代表典型企业；这些为披露样本的描述，不能解释为全部初创企业的总体比例。

## 模型、评估与优化

实际模式：forward；模型状态：trained。前瞻可行性先检查连续配对、独立企业、时间划分、标签可用性及少数类参数预算；不足则显式转为回顾性内部历史验证（prior与recent同时公开），停用未来预测；备用亦不足则不拟合。

回归使用OLS解释log1p营收，以当前营收持平为基准。直接expm1预测代表条件几何尺度，不声称美元条件均值。分类使用L2 Logistic回归；C按验证Brier选择，阈值按验证F1固定；另拟合GLM做条件解释，分离/不收敛时撤去经典推断。预处理只拟合训练集；按季度分时段，purge未及时公开标签。重复公司用CIK聚类稳健SE，单公司截面HC3。误差不缩尾，零值使MAPE不适用。

2026-12-10按用户确认的精简方案，两类模型统一固定三个输入：log1p本期营收、log1p本期总资产、本期净利润是否大于0。企业年龄仅用于样本筛选与敏感性。特征由可读性需求事先确定，没有按最终测试性能选择。固定划分起点为验证2023-01-01、最终测试2024-07-01；时间边界沿用精简前版本。

| task | variant | split | estimator | metric | value | n | companies |
| --- | --- | --- | --- | --- | --- | --- | --- |
| regression | complete_case | test | model | log_r2 | 0.76445 | 226 | 219 |
| regression | complete_case | test | model | usd_mae | 1386325.66931 | 226 | 219 |
| regression | complete_case | test | model | usd_rmse | 5009890.32201 | 226 | 219 |
| regression | complete_case | test | model | usd_median_ae | 118208.28659 | 226 | 219 |
| regression | complete_case | test | baseline | log_r2 | 0.73053 | 226 | 219 |
| regression | complete_case | test | baseline | usd_mae | 1105878.18509 | 226 | 219 |
| regression | complete_case | test | baseline | usd_rmse | 4866221.69445 | 226 | 219 |
| regression | complete_case | test | baseline | usd_median_ae | 104221.58 | 226 | 219 |
| classification | complete_case | test | model | roc_auc | 0.65955 | 226 | 219 |
| classification | complete_case | test | model | pr_ap | 0.35141 | 226 | 219 |
| classification | complete_case | test | model | brier | 0.1056 | 226 | 219 |
| classification | complete_case | test | model | accuracy | 0.86283 | 226 | 219 |
| classification | complete_case | test | model | precision | 0.5 | 226 | 219 |
| classification | complete_case | test | model | recall | 0.3871 | 226 | 219 |
| classification | complete_case | test | model | f1 | 0.43636 | 226 | 219 |
| classification | complete_case | test | baseline | roc_auc | 0.5 | 226 | 219 |
| classification | complete_case | test | baseline | pr_ap | 0.13717 | 226 | 219 |
| classification | complete_case | test | baseline | brier | 0.11872 | 226 | 219 |
| classification | complete_case | test | baseline | accuracy | 0.86283 | 226 | 219 |
| classification | complete_case | test | baseline | precision | 0.0 | 226 | 219 |
| classification | complete_case | test | baseline | recall | 0.0 | 226 | 219 |
| classification | complete_case | test | baseline | f1 | 0.0 | 226 | 219 |
| classification | complete_case | test | current_state_rule | roc_auc | 0.66278 | 226 | 219 |
| classification | complete_case | test | current_state_rule | pr_ap | 0.27762 | 226 | 219 |
| classification | complete_case | test | current_state_rule | brier | 0.13717 | 226 | 219 |
| classification | complete_case | test | current_state_rule | accuracy | 0.86283 | 226 | 219 |
| classification | complete_case | test | current_state_rule | precision | 0.5 | 226 | 219 |
| classification | complete_case | test | current_state_rule | recall | 0.3871 | 226 | 219 |
| classification | complete_case | test | current_state_rule | f1 | 0.43636 | 226 | 219 |
| classification | complete_case | test | model_same_state_subset | roc_auc | 0.65955 | 226 | 219 |
| classification | complete_case | test | model_same_state_subset | pr_ap | 0.35141 | 226 | 219 |
| classification | complete_case | test | model_same_state_subset | brier | 0.1056 | 226 | 219 |
| classification | complete_case | test | model_same_state_subset | accuracy | 0.86283 | 226 | 219 |
| classification | complete_case | test | model_same_state_subset | precision | 0.5 | 226 | 219 |
| classification | complete_case | test | model_same_state_subset | recall | 0.3871 | 226 | 219 |
| classification | complete_case | test | model_same_state_subset | f1 | 0.43636 | 226 | 219 |

真实最终测试集：OLS log R²=0.764，营收持平基准为0.731；模型美元MAE=1,386,326 USD，基准=1,105,878 USD。分类ROC-AUC=0.660，AP=0.351，Brier=0.1056，常数基准=0.1187。美元MAE较持平基准增加；分类概率误差较常数基准降低。各指标对应不同评价尺度。

### 参数解释与诊断

| task | feature | coefficient | ci_lower | ci_upper | p_value | odds_ratio | or_lower | or_upper | scale | inference_reliable |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regression | intercept | 10.191 | 9.89847 | 10.48354 | 0.0 | 暂缺 | 暂缺 | 暂缺 | 连续变量按训练标准差标准化；截距为训练中心 | True |
| regression | log_revenue | 4.3629 | 3.92363 | 4.80218 | 0.0 | 暂缺 | 暂缺 | 暂缺 | 连续变量按训练标准差标准化；截距为训练中心 | True |
| regression | log_assets | 0.14616 | -0.34167 | 0.634 | 0.55705 | 暂缺 | 暂缺 | 暂缺 | 连续变量按训练标准差标准化；截距为训练中心 | True |
| regression | profitable_t | 0.10662 | -0.1538 | 0.36705 | 0.42229 | 暂缺 | 暂缺 | 暂缺 | 连续变量按训练标准差标准化；截距为训练中心 | True |
| classification | intercept | -1.84161 | -2.13598 | -1.54723 | 0.0 | 0.15856 | 0.11813 | 0.21284 | 连续变量按训练标准差标准化；截距为训练中心 | True |
| classification | log_revenue | 0.48661 | 0.09722 | 0.87599 | 0.01431 | 1.62679 | 1.1021 | 2.40126 | 连续变量按训练标准差标准化；截距为训练中心 | True |
| classification | log_assets | -0.09362 | -0.44955 | 0.26232 | 0.60621 | 0.91063 | 0.63791 | 1.29994 | 连续变量按训练标准差标准化；截距为训练中心 | True |
| classification | profitable_t | 0.45756 | 0.2418 | 0.67332 | 3e-05 | 1.58022 | 1.27354 | 1.96074 | 连续变量按训练标准差标准化；截距为训练中心 | True |

| task | covariance | training_n | validation_n | test_n | threshold_or_bp_pvalue |
| --- | --- | --- | --- | --- | --- |
| regression | cluster | 434 | 211 | 226 | 2.011272442313283e-12 |
| classification | cluster | 435 | 211 | 226 | 0.2 |

完整时间范围、VIF、异方差检验、收敛与阈值规则见 regression_diagnostics.json 和 classification_diagnostics.json；残差见 regression_predictions.csv，Q-Q见qq_data.csv，ROC/PR/校准数据见classification_curves.csv。连续输入的系数按训练标准差解释；本期盈利状态也按训练均值和标准差编码，OR按该尺度解释。推断用GLM系数，部署用正则化逻辑回归系数，二者在产物中分开保存。

### 精简前后的相同记录对照

冻结49b16d6版本的两个模型参数于previous_model_parameters.json；使用旧、新模型共同具备完整特征的最终测试记录比较，两者采用各自训练时确定的预处理及分类阈值。共同记录数与当前完整测试样本数可能不同。该对照用于记录界面及模型精简的影响，不据此重新选择特征或参数。

| task | estimator | metric | value | n | companies | features | threshold | source_commit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regression | previous | log_r2 | 0.74854 | 220 | 214 | log_revenue,log_assets,company_age,zero_revenue,cash_asset_ratio | 暂缺 | 49b16d6 |
| regression | previous | usd_mae | 1497125.11894 | 220 | 214 | log_revenue,log_assets,company_age,zero_revenue,cash_asset_ratio | 暂缺 | 49b16d6 |
| regression | simplified | log_r2 | 0.75295 | 220 | 214 | log_revenue,log_assets,profitable_t | 暂缺 | 49b16d6 |
| regression | simplified | usd_mae | 1423655.05621 | 220 | 214 | log_revenue,log_assets,profitable_t | 暂缺 | 49b16d6 |
| classification | previous | roc_auc | 0.54306 | 220 | 214 | log_revenue,log_assets,company_age,zero_revenue,cash_asset_ratio | 0.25 | 49b16d6 |
| classification | previous | brier | 0.12093 | 220 | 214 | log_revenue,log_assets,company_age,zero_revenue,cash_asset_ratio | 0.25 | 49b16d6 |
| classification | previous | f1 | 0.18919 | 220 | 214 | log_revenue,log_assets,company_age,zero_revenue,cash_asset_ratio | 0.25 | 49b16d6 |
| classification | simplified | roc_auc | 0.66492 | 220 | 214 | log_revenue,log_assets,profitable_t | 0.2 | 49b16d6 |
| classification | simplified | brier | 0.10273 | 220 | 214 | log_revenue,log_assets,profitable_t | 0.2 | 49b16d6 |
| classification | simplified | f1 | 0.42308 | 220 | 214 | log_revenue,log_assets,profitable_t | 0.2 | 49b16d6 |

主模型结果不会因测试集表现改变。winsor、插补、年龄0–5年、低基数排除和新公司留出结果见 `sensitivity_results.json` 与 metrics。无法达到预算的敏感性明确记录。CIK bootstrap区间见 `metric_bootstrap_ci.csv`；区间跨零时不宣称改进稳定。固定连续披露趋势仅取2021–2024每年均符合定义的共同CIK，不把构成变化当增长。

## 模型解释与实际应用

OLS连续变量按训练标准差解释；log目标系数的exp(beta)-1是条件几何尺度的相对变化，非美元利润。Logistic OR为优势比，非概率倍数。所有关联不证明因果，多参数p值属于探索性。网站按“看企业”和“看模型效果”两个入口组织；企业页展示营收、净利润、营收同比和总资产，以及一张收入/利润趋势图；点击按钮后查看估计。模型页用美元平均误差和盈利识别/漏判/误判家次解释测试结果。财务安全、效率、可比分析与诊断保留在分析产物和本说明中。只对真实合格企业计算估计，缺失营收、资产、利润或无法核实年龄时显示资料状态；迟报和超出训练范围另作提示。不提供未经验证个体预测区间。

## 创新、限制与反思

把版本时间、分母有效性、样本流和可比组规则直接呈现在分析产品中，避免将清洗结果包装为绝对潜力评分。主要限制是自行申报错误、披露选择偏差、未披露不等于失败、非随机样本、名义USD及缺少可靠行业分类。后续披露/未披露基线差异见 `followup_selection.csv`，仍含冻结末端的行政删失。

## 团队协作、过程与AI使用

当前由用户提出需求、提供课程PDF并确认范围，AI代理实现代码与文档。已确认两位成员，姓名、学号与具体分工待填写；课堂模型清单尚未提供。真实执行过程见 `docs/progress.md`；本地Git提交记录开发节点。AI用于代码编写、检查、文档整理、PPT设计、字幕和原创配乐生成；数值结果来自真实CLI运行。公开GitHub/Gitee仓库由用户完成。课程要求介绍10分钟和问答5分钟，以课程实际通知为准。

## 交付状态

代码、数据和分析产物以实际文件为准；本报告Markdown可重建，运行 `python code/venturelens_cli.py report` 生成课程正式报告 `docs/report.pdf`。已生成20页可编辑PPT及150秒配乐字幕视频，见deliverables；两位成员姓名、学号、分工与公开仓库链接保留占位。 视频无配音和人物出镜。公开仓库由用户发布，当前维护本地Git。
