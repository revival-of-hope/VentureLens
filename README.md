# VentureLens · 初创企业经营潜力评估

使用 SEC Regulation Crowdfunding 年度申报的真实公开财务数据，研究年轻企业的经营情况。网站提供“看企业”和“看模型效果”两个入口：先读懂一家企业的营收与赚亏，再看多元线性回归和逻辑回归的实际表现。

## 启动页面

启动 Docker Desktop，使用 Linux 容器。在仓库根目录执行：

```powershell
docker compose up --build -d --wait
```

打开 [http://localhost:8501](http://localhost:8501)。镜像自带冻结的真实数据和模型，启动后直接显示页面。首次构建需要下载基础镜像与 Python 依赖；后续启动使用本地镜像。

## 用 uv 开发与复现

依赖统一维护在 `pyproject.toml` 与 `uv.lock`；Python版本固定为3.13.7。默认安装应用与测试依赖，PDF生成和原件抽查通过 `pdf` extra 安装。

```powershell
uv sync --locked
uv run --frozen streamlit run code/app.py
```

分析和验证也从仓库根目录运行：

```powershell
uv run --frozen python code/venturelens_cli.py all --offline --from-source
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

## 页面

1. 看企业：选择名称/CIK和财年，展示一段经营概况、年营收/净利润/营收同比/总资产四项指标，以及一张收入与利润趋势图。点击“查看模型对下一财年的估计”才出现营收估计和盈利概率。企业或财年切换后，按新选择重新请求估计；保留原始年报和财务CSV入口。
2. 看模型效果：切换多元线性回归或逻辑回归，每次展示一张对照图。营收看测试集美元平均误差；盈利看测试集中正确识别、漏判和误判的记录数，并与沿用本期盈利状态比较。下载“模型详细说明”查看完整数据处理、训练划分、技术指标、系数、诊断及精简前后对照。

模型页突出“测试集结果”：列出当前任务的训练/验证/测试记录数及用途、测试集输入年报的披露日期。误差和盈利判断均来自留出的测试记录；每条记录为一个企业财年，训练与测试中相同企业采用不同年度。企业页先展示年报实际数据，点击按钮后才显示明确标注的模型估计。

主界面突出四项容易理解的经营指标。财务安全、效率、可比分析、市场全景和数据质量继续在分析产物及报告中复算；15项指标定义见 `data/data_dictionary.csv`。核心数据缺失或迟报时显示具体资料状态。更新设计见 [界面调整](docs/interface_direction.md)。

UI只读本地产物；刷新页面不下载、不训练。CSV下载反映当前表格，所有金额为名义USD。

## 许可与来源限制

项目代码采用MIT许可，见LICENSE。[SEC官方FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions)说明政府创作及EDGAR公开申报内容可访问和再利用。