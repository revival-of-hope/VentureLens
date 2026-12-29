# VentureLens · 初创企业经营潜力评估

使用 SEC Regulation Crowdfunding 公开年报，研究年轻企业的经营变化。四个入口连起数据清洗、企业画像、三维统计建模与时间验证。应用直接读取冻结的本地数据和模型参数，打开页面无需重新训练。可先看 [10 分钟答辩流程与实机截图](docs/interface_direction.md)。

研究范围限美国众筹申报企业。缺少后续年报无法说明企业是否倒闭。模型用于经营分析，不用于估值或投资评级。

## 启动页面

使用已启动的 Linux Docker 引擎和 Compose v2。在仓库根目录执行

```powershell
docker compose up --build -d --wait
```

打开 [http://localhost:8501](http://localhost:8501)。镜像自带冻结的真实数据和模型，启动后直接显示页面。首次构建需要下载基础镜像与 Python 依赖；后续启动使用本地镜像。

用 `docker compose ps` 查看健康状态，`docker compose stop` 停止服务。端口默认为 8501。在 PowerShell 中可先设置 `$env:VENTURELENS_PORT = '8517'`，再运行上面的启动命令，访问 [http://localhost:8517](http://localhost:8517)。

## 用 uv 开发与复现

依赖统一维护在 `pyproject.toml` 与 `uv.lock`；Python版本固定为3.13.7。默认安装应用与测试依赖，PDF生成和原件抽查通过 `pdf` extra 安装。

```powershell
uv sync --locked
uv run --frozen streamlit run code/app.py
```

分析和验证也从仓库根目录运行：

```powershell
uv run --frozen python code/venturelens_cli.py all --offline --from-source
uv run --frozen python code/rolling_validation.py
uv run --frozen pytest code/tests -q
uv run --frozen python code/venturelens_cli.py verify
uv run --frozen --extra pdf python code/venturelens_cli.py report
```

添加依赖使用 `uv add 包名`，测试依赖使用 `uv add --group dev 包名`。提交依赖调整时同时提交 `pyproject.toml` 和 `uv.lock`。锁文件检查：`uv lock --check`。

Docker构建按同一锁文件安装应用依赖；测试阶段可单独运行：

```powershell
docker build --target test -t venturelens:test .
```

## 数据获取及离线复现

唯一主数据来源：[SEC Crowdfunding Offerings Data Sets](https://www.sec.gov/data-research/sec-markets-data/crowdfunding-offerings-data-sets)。[官方字段字典](https://www.sec.gov/dera/data/crowdfund.pdf)、[年度报告说明](https://www.sec.gov/resources-small-businesses/small-business-compliance-guides/regulation-crowdfunding-guidance-issuers)。冻结日为2026-12-02；当时官方下载页最新季度为2026Q3，实际范围与缺失季度以 `data/manifest.json` 为准。

仓库包含精简源数据，可直接用上面的 `all --offline --from-source` 离线重建。需要重新获取 SEC 数据时，先将含真实联系邮箱的 `SEC_USER_AGENT` 设为环境变量，再执行 `uv run --frozen python code/venturelens_cli.py download --start 2019Q1 --end 2026Q3`。手工下载的季度 ZIP 放入 `.cache/sec/`，用 `uv run --frozen python code/venturelens_cli.py all --offline --start 2019Q1 --end 2026Q3` 重建。

描述分析使用最新有效年报。前瞻预测按首次有效披露取数，训练和验证标签须在下一阶段开始前公开。详见[研究方法](docs/methodology.md)、[指标字典](data/data_dictionary.csv)和[样本流](artifacts/sample_flow.csv)。

## 四个入口

1. **数据探索** 提供样本漏斗、异常原值、版本和字段质量。选定财年、年龄、规模和盈亏后，切换经营、成长、财务结构或自定义点云。分布和相关性采用同一筛选，支持查看成对 N。
2. **企业研究** 默认展示 GoSun Inc.。按名称或 CIK 选企业，按期末选年报，查看经营轨迹和同年可比位置。点击按钮后查看基于首次披露数据的预测，切换公司或财年后需重新请求。保留原始年报链接、企业 CSV 和后续观测。
3. **统计建模** 展示训练集特征、OLS 与 L2 Logistic 条件曲面。可切换样本和盈利条件，打开残差、决策边界或二维投影。实验室按首次申报加载营收、资产和净利润，情景只保存在当前会话。
4. **模型评估** 默认展示同样本基准对照。按需切换到误差空间、校准与残差诊断、参数和区间、五项输入与三项输入对照，以及[额外滚动验证](docs/rolling_validation.md)。

三维图使用原生 WebGL，使用支持 WebGL 的浏览器。拖动旋转，滚轮缩放，悬停查看原始值，右上角工具栏支持重置相机和全屏。页面参数只影响展示。重算额外验证时单独运行 `uv run --frozen python code/rolling_validation.py`。重新准备数据和训练会更新正式产物，日常演示只需启动 Streamlit。

## 冻结快照的主要结果

截至 2026-12-02，31 季度共有 32,567 条申报，形成 4,971 个公司财年。初创范围含 2,568 家企业、4,350 个公司财年。有 1,375 条前瞻配对，时间剔除 499 条，按任务再排除不完整记录。

两个任务各测试 226 条，来自 219 家企业。OLS 的 log R² 为 0.7645，持平基准为 0.7305。模型美元 MAE 为 1,386,326，高于持平的 1,105,878。L2 的 ROC-AUC 为 0.6596，Brier 为 0.1056，常数概率基准 Brier 为 0.1187。阈值 0.20 时，模型与沿用盈利状态的混淆计数相同。精简对照单独使用 220 条共同记录。详见 [主指标](artifacts/model_metrics.csv) 和 [精简对照](artifacts/model_simplification_comparison.csv)。

[答辩材料和视频素材](deliverables/)中有早期界面截图。当前四页操作流程见[演示说明](docs/interface_direction.md)。

## 许可与来源限制

项目代码采用 [MIT 许可](LICENSE)。[SEC官方FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions)说明政府创作及EDGAR公开申报内容可访问和再利用（核查2026-12-02）。本仓库只再分发必要财务和企业标识字段，不包含第三方附件或图库素材；MIT代码许可不自动覆盖第三方内容。SEC数据按原申报提供，不保证准确，不替代阅读原件；原件抽查状态见审计文件，不等同审计认证。
