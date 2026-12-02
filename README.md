# VentureLens · 初创企业经营潜力评估

使用 SEC Regulation Crowdfunding 年度申报的真实公开财务数据，研究年轻企业的营收、盈利、财务安全和资产使用效率。以 OLS 与 Logistic 回归检验条件关联/预测是否优于简单基准。中文 Streamlit 原型提供数据质量、经营全景、企业研究、统计建模、经营评估五个页面。

**不预测倒闭、估值或融资成功，不输出投资评级。** 众筹申报企业不代表所有初创公司；申报终止与没有后续披露不等于失败。

## 环境与启动

在仓库根目录执行。Python 3.11+；本次验证的Python版本、依赖与检查结果见 `artifacts/verification.json`、`requirements.txt`、`docs/progress.md`。

```powershell
python -m venv .venv
# 如果ensurepip不可用，可由已有pip管理项目虚拟环境：
python -m pip --python .venv install -r requirements.txt
.venv/Scripts/Activate.ps1
python code/venturelens_cli.py all --offline --from-source
python -m pytest code/tests -q
python code/venturelens_cli.py verify
python code/venturelens_cli.py report
streamlit run code/app.py
```

以上是一套CLI入口。Windows不激活环境时，把命令中的 `python` 替换为 `.venv/Scripts/python`，把UI命令替换为 `.venv/Scripts/python -m streamlit run code/app.py`。

## 数据获取及离线复现

唯一主数据来源：[SEC Crowdfunding Offerings Data Sets](https://www.sec.gov/data-research/sec-markets-data/crowdfunding-offerings-data-sets)。[官方字段字典](https://www.sec.gov/dera/data/crowdfund.pdf)、[年度报告说明](https://www.sec.gov/resources-small-businesses/small-business-compliance-guides/regulation-crowdfunding-guidance-issuers)。冻结日为2026-12-02；当时官方下载页最新季度为2026Q3，实际范围与缺失季度以 `data/manifest.json` 为准。

自动下载需要真实联系邮箱。将以下内容填写到环境变量，或仓库根目录被忽略的 `.env` 中；不要把真实邮箱写进代码或提交Git。

```powershell
$env:SEC_USER_AGENT = 'VentureLens 你自己的联系邮箱'
python code/venturelens_cli.py download --start 2019Q1 --end 2026Q3
python code/venturelens_cli.py prepare
python code/venturelens_cli.py analyze
python code/venturelens_cli.py train
python code/venturelens_cli.py verify
```

程序解析官方页面中的真实ZIP链接，串行访问，间隔至少0.6秒，429/503及临时连接失败退避，403停止。ZIP保存在 `.cache/sec/`，只读不覆盖，记录来源、季度、字节、SHA256和获取时间。缓存优先；失败不生成模拟结果。

手工下载：从官方页面保存季度ZIP到 `.cache/sec/`，文件名保留 `2022q1_cf.zip` 一类季度标记，同季度只放一个原件，然后运行：

```powershell
python code/venturelens_cli.py all --offline --start 2019Q1 --end 2026Q3
```

提交数据已经包含 `data/source/` 精简真实原始字段，无需联网或原始ZIP即可重建：

```powershell
python code/venturelens_cli.py all --offline --from-source
```

`data/` 全部实际文件合计严格小于10,000,000 bytes；校验包含CSV、字典、manifest，ZIP体积不作为数据规模。完整ZIP、SEC附件、个人签名和详细地址不随作业分发。若将来扩展范围超限，CLI失败并要求缩小事先定义的季度范围后重新审计。

## 口径与模型

- 每行一个公司财年，CIK保持10位字符串。只用C-AR/C-AR/A；PERIOD为最近财年期末，不以申报年份冒充财年。
- 描述使用最新有效整条版本；预测使用首次可用整条版本。同键冲突隔离，撤回关联不明确时保守排除相关公司财年，不拼接不同版本字段。
- 初创主样本：财年期末年龄0–10年；UI支持0–5年和不限年龄。不可靠推测行业。
- 原始0、缺失、解析失败和异常分别统计。负利润保留，未核实的负营收/资产等隔离分析值。安全除法禁止无穷值，ROA和周转率用两期平均资产。
- 真正前瞻样本要求同CIK连续财年330–400天，下一期末晚于基线披露。训练标签须早于验证起点，验证标签须早于测试起点；按时间块purge，不随机打散面板。
- 拟合前输出可行性闸门。前瞻不足时显式采用报告内prior解释recent的回顾性方案，两期同时公开，不能称实时预测；备用不足则停止建模。
- OLS解释log1p营收；营收持平基准。L2 Logistic预测正净利润概率，训练盈利比例与本期盈利状态为基准；C和阈值仅用验证集确定。GLM参数推断单独标识，按CIK聚类稳健标准误。
- 所有预处理仅用训练集。完整案例、训练中位数插补与缺失指示、训练1%/99%缩尾、年龄窗口和新企业留出敏感性分别报告。测试目标及误差不缩尾。无法完成的分析明确标记。
- 直接expm1反变换是条件几何尺度，不是美元条件均值。OR是优势比，不是概率倍数；相关不代表因果。

详细定义见 [方法](docs/methodology.md)、[数据审计](docs/data_audit.md)、[限制](docs/limitations.md)、[实际报告](docs/report.md)。真实N和结果以生成的报告/CSV为准，本README不手工填写模型性能。

## 页面

1. 数据概览与质量：公司/公司财年数、样本漏斗、字段有效N、缺失、异常、版本、排除原因和重建说明。
2. 市场经营全景：当前财年截面分布、盈利比例、增长/盈利四象限、安全与效率、Spearman及成对N、跨年构成。
3. 企业研究：名称/CIK搜索，SEC原始披露链接，历史趋势、版本、同财年年龄/规模可比组、每指标有效N。可比组不足30不计算精确百分位。
4. 回归与分类：冻结任务、划分、特征、基准、系数/CI/OR、残差/Q-Q、ROC/PR/校准、阈值演示和敏感性。
5. 经营评估：真实企业as-of基线、条件营收/盈利估计、特征贡献、训练范围警告。缺少核心营收/年龄、特征缺失过半或主模型不支持缺失时停止估计；回顾性模式停用未来预测。

UI只读本地产物；刷新页面不下载、不训练。CSV下载反映当前表格，所有金额为名义USD。

## 目录与交付

`code/`为源码及离线测试；`data/source/`保留原字段与accession溯源，`data/processed/`为面板和最小模型样本；`artifacts/`存审计、划分、指标、参数JSON及图表数据；`docs/`存方法、限制、执行记录、报告和演示脚本。

课程要求公开GitHub/Gitee由用户负责；本项目维护本地Git。PPT与5分钟以内视频按用户要求留到最后，不声称已完成。正式报告为 `docs/report.pdf`，可通过report命令从当前正文和真实统计结果重新生成；逐页渲染检查记录见progress。本地仓库尚不代表已公开。

## 许可与来源限制

项目代码采用MIT许可，见LICENSE。[SEC官方FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions)说明政府创作及EDGAR公开申报内容可访问和再利用（核查2026-12-02）。本仓库只再分发必要财务和企业标识字段，不包含第三方附件或图库素材；MIT代码许可不自动覆盖第三方内容。SEC数据按原申报提供，不保证准确，不替代阅读原件；原件抽查状态见审计文件，不等同审计认证。
