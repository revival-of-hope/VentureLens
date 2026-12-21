# 实施记录

## A 数据获取 · 2026-12-02T08:06:38.182596+00:00

请求范围 2022Q1–2026Q3；成功/缓存 0，缺失 19。

错误：ProxyError: HTTPSConnectionPool(host='www.sec.gov', port=443): Max retries exceeded with url: /data-research/sec-markets-data/crowdfunding-offerings-data-sets (Caused by ProxyError('Unable to connect to proxy', NewConnectionError("HTTPSConnection(host='127.0.0.1', port=7892): Failed to establish a new connection: [WinError 10013] 以一种访问权限不允许的方式做了一个访问套接字的尝试。")))；原始 ZIP 保留 .cache/sec/。

## A 数据获取 · 2026-12-02T08:08:14.964904+00:00

请求范围 2022Q1–2026Q3；成功/缓存 19，缺失 0。

错误：无；原始 ZIP 保留 .cache/sec/。

## A 数据获取 · 2026-12-02T08:12:20.273850+00:00

请求范围 2019Q1–2026Q3；成功/缓存 19，缺失 12。

错误：HTTPSConnectionPool(host='www.sec.gov', port=443): Max retries exceeded with url: /files/dera/data/crowdfunding-offerings-data-sets/2019q1_cf.zip (Caused by SSLError(SSLEOFError(8, '[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1032)')))；原始 ZIP 保留 .cache/sec/。

## A 数据获取 · 2026-12-02T08:13:33.185904+00:00

请求范围 2019Q1–2026Q3；成功/缓存 31，缺失 0。

错误：无；原始 ZIP 保留 .cache/sec/。

## A 原始申报抽查 · 2026-12-02T08:17:53.866810+00:00

命令 verify-filings；抽查 5 家，XML字段匹配 5；完整币种/财年核验0，原因见filing_verification.json。

## A 数据获取 · 2026-12-02T08:21:30.262855+00:00

请求范围 2019Q1–2026Q3；成功/缓存 31，缺失 0。

错误：无；原始 ZIP 保留 .cache/sec/。

## B 清洗与指标 · 2026-12-02T08:22:19.485983+00:00

公司财年 4971，独立CIK 2809，初创财年 4350；前瞻配对 1375；最终模式 forward，闸门 True。

命令：prepare；数据字节 6316218。

## C 探索分析 · 2026-12-02T08:22:22.441245+00:00

真实公司财年 4971；生成年度分位数、相关性与成对N、可比组及披露选择差异。命令：analyze。

## C 统计模型 · 2026-12-02T08:22:24.621529+00:00

命令：train；状态 partial_or_failed。模式 forward；真实样本 1375。失败/限制：{"regression": {"status": "trained", "features": ["log_revenue", "log_assets", "company_age", "zero_revenue", "cash_asset_ratio"], "diagnostics_file": "regression_diagnostics.json"}, "classification": {"status": "failed", "error": "TypeError: bool"}}。

## C 统计模型 · 2026-12-02T08:23:15.214452+00:00

命令：train；状态 trained。模式 forward；真实样本 1375。失败/限制：{"regression": {"status": "trained", "features": ["log_revenue", "log_assets", "company_age", "zero_revenue", "cash_asset_ratio"], "diagnostics_file": "regression_diagnostics.json"}, "classification": {"status": "trained", "features": ["log_revenue", "log_assets", "company_age", "zero_revenue", "cash_asset_ratio"], "diagnostics_file": "classification_diagnostics.json"}}。

## A 数据获取 · 2026-12-02T08:29:23.914091+00:00

请求范围 2019Q1–2026Q3；成功/缓存 31，缺失 0。

错误：无；原始 ZIP 保留 .cache/sec/。

## B 清洗与指标 · 2026-12-02T08:30:09.512515+00:00

公司财年 4971，独立CIK 2809，初创财年 4350；前瞻配对 1375；最终模式 forward，闸门 True。

命令：prepare；数据字节 6467852。

## C 探索分析 · 2026-12-02T08:30:12.974550+00:00

真实公司财年 4971；生成年度分位数、相关性与成对N、可比组及披露选择差异。命令：analyze。

## C 统计模型 · 2026-12-02T08:30:22.654651+00:00

命令：train；状态 trained。模式 forward；真实样本 1375。失败/限制：{"regression": {"status": "trained", "features": ["log_revenue", "log_assets", "company_age", "zero_revenue", "cash_asset_ratio"], "diagnostics_file": "regression_diagnostics.json"}, "classification": {"status": "trained", "features": ["log_revenue", "log_assets", "company_age", "zero_revenue", "cash_asset_ratio"], "diagnostics_file": "classification_diagnostics.json"}}。

## B 清洗与指标 · 2026-12-02T08:33:00.060761+00:00

公司财年 4971，独立CIK 2809，初创财年 4350；前瞻配对 1375；最终模式 forward，闸门 True。

命令：prepare；数据字节 6467852。

## C 探索分析 · 2026-12-02T08:33:03.280135+00:00

真实公司财年 4971；生成年度分位数、相关性与成对N、可比组及披露选择差异。命令：analyze。

## C 统计模型 · 2026-12-02T08:33:13.356746+00:00

命令：train；状态 trained。模式 forward；真实样本 1375。失败/限制：{"regression": {"status": "trained", "features": ["log_revenue", "log_assets", "company_age", "zero_revenue", "cash_asset_ratio"], "diagnostics_file": "regression_diagnostics.json"}, "classification": {"status": "trained", "features": ["log_revenue", "log_assets", "company_age", "zero_revenue", "cash_asset_ratio"], "diagnostics_file": "classification_diagnostics.json"}}。

## C 探索分析 · 2026-12-02T08:34:22.144804+00:00

真实公司财年 4971；生成年度分位数、相关性与成对N、可比组及披露选择差异。命令：analyze。

## A 原始申报抽查 · 2026-12-02T08:34:42.936942+00:00

命令 verify-filings；抽查 5 家，XML字段匹配 5；完整币种/财年核验0，原因见filing_verification.json。

## C 探索分析 · 2026-12-02T08:35:46.913757+00:00

真实公司财年 4971；生成年度分位数、相关性与成对N、可比组及披露选择差异。命令：analyze。

## D 五页原型与E交付验证 · 2026-12-02T16:38:18.160638+08:00

完整测试：python -m pytest code/tests -q --junitxml=artifacts/test_results.xml；32 passed，0 failed。Streamlit AppTest需本机回环套接字，沙箱socketpair阻塞后使用获批权限运行。

离线重建：python code/venturelens_cli.py all --offline --from-source；三个processed CSV的SHA256全部与ZIP构建一致。最终数据6,472,914 bytes <10,000,000。company_year 4,971行 / 2,809 CIK；初创4,350公司财年 / 2,568 CIK；主前瞻1,375对。模型训练/验证/测试分别为回归418/209/220、分类419/209/220。

已修复审查发现：bootstrap使用冻结0.25阈值；评估按选中公司财年对齐并排除同日版本歧义；后续披露按公司财年识别；2021–2024固定72家连续披露；精简源重建审计上下文；截面每CIK同年只取末次期末。

报告：python code/venturelens_cli.py report；5页PDF，渲染后逐页检查。只读审查未发现主模型明确未来特征泄漏。真实XML抽查5家公司15项财务数值和5个财年匹配；币种完整核验仍为0，附件存在TLS下载失败/无明确单位文本。

模型不能宣称优于基准：OLS log R² 0.7485但美元MAE 1,497,125高于持平1,135,828；分类AUC 0.5431、Brier0.1209高于常数0.1150。

依赖：Python3.13.7，实际安装版本锁定requirements.txt。原始venv ensurepip不可用，通过python -m pip --python .venv安装。未生成PPT/视频，未远程公开；下一步为用户核对团队/课堂清单及币种原件。

## C 探索分析 · 2026-12-02T16:38:26.580111+08:00

真实公司财年 4971；生成年度分位数、相关性与成对N、可比组及披露选择差异。命令：analyze。

## E 最终补充检查 · 2026-12-02T16:44:08.389852+08:00

新增迟报部署反例及停止估计逻辑，显示基线对应真实观察期，并在测试Brier未优于常数基准时显式警告概率可靠性不足。完整pytest重新运行：33项、失败0、错误0。数据+artifacts所有文件合计约8.60 MB，亦小于10,000,000 bytes。原始ZIP、.venv和.env均忽略，不加入本地提交。

## 界面精简与中文文案调整 · 2026-12-02T17:50:52.066433+08:00

按用户最新要求将五页合为经营概览、企业研究、模型表现三个入口；经营估计并入企业，质量与参数按需展开。主界面原始表格/JSON调用为0，增加下载入口，新增直方图、盈利环图、企业趋势、可比位置、误差对照、校准和混淆热图。

应用frontend-design；通过skill-installer安装并读取Humanizer-zh（op7418/Humanizer-zh），后续对话可调用。网站防御性句式扫描0处；数据和模型参数/性能文件逐个与Git HEAD比较，变更0处。

浏览器检查桌面与390px窄屏，窄屏内容宽390px、视窗390px；指标并排。修复可比区间遮挡圆点及概率图默认trace图例。审查的3项Important与2项Minor均复核关闭：回顾标签、缺曲线、参数区间暂缺、趋势有效N、年度文字。

真实数据仍为4,971公司财年、2,809公司，data目录6,472,914 bytes。完整44项测试通过记录见test_results.xml；包含三页、零表格、文案扫描、时点对齐及边界。下一步为用户体验这版页面；PPT/视频继续留待最后。

## Docker与uv运行交付 · 2026-12-02T18:11:57.448456+08:00

依赖迁移到pyproject.toml与uv.lock；uv0.9.28、Python3.13.7，锁文件解析61个包。应用运行依赖、pytest开发依赖和PDF可选依赖分别管理，移除requirements.txt。Docker多阶段构建固定官方Python/uv镜像digest，runtime按锁安装45个包，附带MIT LICENSE；普通用户10001、只读根目录、/tmp临时目录、127.0.0.1端口和健康检查。

真实命令：uv lock；uv sync --locked --all-extras；uv lock --check --offline --cache-dir .cache/uv --quiet；uv run --frozen --no-sync --cache-dir .cache/uv pytest code/tests -q --tb=short --junitxml=artifacts/test_results.xml（44 passed，82.24秒）；docker build --target test -t venturelens:test --progress plain .（44 passed，11.66秒）；docker compose up --build -d --wait（exit 0，healthy）。

首次本机同步因旧Streamlit占用wrapt.pyd失败；停止原本机服务后同步成功，8501交由容器。首次Linux测试发现干净构建缺少tmp父目录，修复tests/conftest.py后44项全部通过。Docker引擎连接和依赖下载在获批权限下执行。代码审查无Critical/Important；许可文件建议已修复。

容器读取4,971公司财年、2,809公司；data目录6,472,914 bytes，三份processed CSV与宿主SHA256全部一致。首页及健康端点HTTP200；浏览器确认经营概览、企业研究、模型表现正常，2025默认457家企业，GoSun真实企业趋势可见。运行容器未包含.env、.git、.cache、code/tests。详细结果见artifacts/docker_verification.json。

uv run --frozen --no-sync --cache-dir .cache/uv python code/venturelens_cli.py verify返回passed=true；公司财年唯一性、无无限值、预测时点与标签可用时间等9项检查全部通过。

README已给出一键启动、停止、更换端口、uv开发和离线复现命令。页面http://localhost:8501保持运行。未变更数据和模型结果，PPT/视频仍留到最后；公开仓库仍由用户负责。下一步为用户体验容器页面。

## 失败记录 · 2026-12-10T14:20:16.152512+08:00

{"command": "all", "type": "TypeError", "error": "sequence item 6: expected str instance, float found"}

## B 清洗与指标 · 2026-12-10T14:21:59.845686+08:00

公司财年 4971，独立CIK 2809，初创财年 4350；前瞻配对 1375；最终模式 forward，闸门 True。

命令：prepare；数据字节 6472914。

## C 探索分析 · 2026-12-10T14:22:04.605084+08:00

真实公司财年 4971；生成年度分位数、相关性与成对N、可比组及披露选择差异。命令：analyze。

## C 统计模型 · 2026-12-10T14:22:20.713637+08:00

命令：train；状态 trained。模式 forward；真实样本 1375。失败/限制：{"regression": {"status": "trained", "features": ["log_revenue", "log_assets", "profitable_t"], "diagnostics_file": "regression_diagnostics.json"}, "classification": {"status": "trained", "features": ["log_revenue", "log_assets", "profitable_t"], "diagnostics_file": "classification_diagnostics.json"}}。

## B 清洗与指标 · 2026-12-10T14:27:47.468263+08:00

公司财年 4971，独立CIK 2809，初创财年 4350；前瞻配对 1375；最终模式 forward，闸门 True。

命令：prepare；数据字节 6472914。

## C 探索分析 · 2026-12-10T14:27:53.670651+08:00

真实公司财年 4971；生成年度分位数、相关性与成对N、可比组及披露选择差异。命令：analyze。

## C 统计模型 · 2026-12-10T14:28:13.833284+08:00

命令：train；状态 trained。模式 forward；真实样本 1375。失败/限制：{"regression": {"status": "trained", "features": ["log_revenue", "log_assets", "profitable_t"], "diagnostics_file": "regression_diagnostics.json"}, "classification": {"status": "trained", "features": ["log_revenue", "log_assets", "profitable_t"], "diagnostics_file": "classification_diagnostics.json"}}。

## 模型与页面再次精简 · 2026-12-10T14:41:08.256574+08:00

按用户2026-12-10确认方案，将主导航改为看企业、看模型效果。默认一家企业，四项指标为年营收、净利润、营收同比和总资产；保留一张收入/利润趋势图，估计由按钮触发。切换企业或财年后清除旧估计；缺观察记录、缺冻结阈值和缺参数显示资料状态。多元线性回归和逻辑回归统一使用log1p本期营收、log1p本期总资产、本期是否盈利。年龄仅作初创样本筛选。

命令：uv run --frozen --no-sync --cache-dir .cache/uv python code/venturelens_cli.py all --offline --from-source，实际返回trained/verification=true。主前瞻配对1,375条/764家公司。验证/最终测试起点固定为2023-01-01/2024-07-01，沿用原边界；新回归训练/验证/测试434/211/226，分类435/211/226。完整测试226条/219家公司；原始及processed CSV均与49b16d6一致，仅data_dictionary的实际模型使用标记更新。data目录6,472,917 bytes。

保存49b16d6旧参数和原测试ID，220条/214家共同测试记录上，OLS美元MAE由1,497,125降至1,423,655；分类AUC由0.5431变为0.6649，Brier由0.1209变为0.1027。新完整测试OLS MAE1,386,326，高于持平基准1,105,878；分类识别12、漏判19、误判12家次，与沿用本期状态的混淆计数相同。所有结果见model_metrics.csv与model_simplification_comparison.csv，未据测试结果再选变量。

测试命令：uv run --frozen --no-sync --cache-dir .cache/uv pytest code/tests -q --tb=short --junitxml=artifacts/test_results.xml：51 passed，23.07秒，12条现有importlib元数据弃用警告；docker build --target test -t venturelens:test --progress plain .：51 passed，4.67秒。最后图表金额格式微调后，presentation子集11 passed，1.25秒。uv lock --check --offline通过，git diff --check通过。网页防御性句式扫描0处，整张数据表/JSON调用0处。

运行中错误及修复：首次报告输出因pandas缺失值转字符串后仍含NaN，表格拼接失败；统一将缺失显示为暂缺后离线all重跑成功。新增测试初稿用NaN直接相等导致失败，改为有prior净利润的合成fixture并验证前瞻/回顾输入隔离。代码审查发现并修复切回旧财年恢复估计、阈值缺失默认0.5、空旧模型对照CSV、动态边界、观察文件缺失及修订版提示。最终只读审查无未解决Critical/Important。

Docker最终一键构建启动成功且healthy，首页与健康端点HTTP200；容器三个processed CSV与宿主SHA256一致，模型输入均为三项。浏览器检查1280桌面和390手机，手机内容宽390无横向溢出、指标两列，实际GoSun 2025年报点击后显示两项估计。企业历史图改为财年标签、中文金额单位，缺年保留断线与原值悬停。

模型详细说明、README、方法、演示脚本及正式报告同步。PDF使用uv的pdf extra导出，7页逐页渲染检查通过。数据仍冻结2026-12-02；PPT/视频留待最后，公开仓库由用户负责。保留会话开始前用户对README端口示例的删除，不并入本次本地提交。

## 网页明确测试集口径 · 2026-12-10T15:20:31.001741+08:00

按用户要求优化标题和说明：企业页改为“企业年报中的实际经营数据”，模型页改为“模型在测试集上的表现”。企业图表写明历年实际营收/净利润；估计按钮和输出标签明确模型估计。

模型页在指标上方显示测试集226条/219家，回归训练434条、分类训练435条、验证均211条及各集合用途；说明按披露时间划分，测试集输入年报披露范围2024-07-19至2025-12-05。训练与测试共有27家企业但采用不同财年，页末明确该口径。营收指标改为测试集平均营收误差，定义绝对差后求平均；两个对照图标题和结果句均明确测试集。盈利图从家次改为条记录，解释一条记录=一家企业的一个财年，阈值说明注明验证集选定。

验证命令：uv run --frozen --no-sync --cache-dir .cache/uv pytest code/tests/test_app.py code/tests/test_presentation.py -q --tb=short --junitxml=tmp/test_dataset_labels.xml：24 passed，6.61秒，12条已有importlib元数据弃用警告。网站防御性句式扫描通过，git diff --check通过。数据与模型性能/参数文件相对445e183变更0处，本轮未重新训练。

docker compose up --build -d --wait完成，容器healthy，健康接口HTTP200。浏览器刷新后核对实际经营数据标题、回归/分类任务的测试集与训练/验证数量、日期、营收误差及盈利图；窄屏图标题和图例分开显示。运行记录采集初次按GBK解码Docker输出失败，显式指定UTF-8后完成。README和界面说明同步；保留会话前README端口示例删除，不混入本次提交。

## 20页答辩稿与配乐字幕视频 · 2026-12-10

按课程PDF三页要求，完成中文20页未来风格PPT、20页PDF、150秒项目视频和20段SRT/JSON字幕。两位成员的姓名、学号、分工及公开仓库链接保留可编辑占位；公开发布由用户执行。视频采用最新要求：仅音乐与精简字幕，无配音、人物或合成语音。结构包含灵感、问题、数据收集、清洗探索、真实预测时点、训练/验证/测试、两类统计模型、系数解释、基准对照、方案精简、网页应用、工程过程、AI使用和限制。

已用skill-installer下载两项技能到项目根：ppt-design-skill、remotion-best-practices。PPT技能上游MIT LICENSE已保存。Remotion技能仓库未附独立许可，文档保留本地并加入Git排除；运行时另保留官方许可。下载后通过git ls-remote记录main版本，本地187个技能文件的SHA256见deliverables/source/skill_versions.json。额外整库ZIP在线复核下载停滞后中止，未宣称远端逐文件复核完成。

事实采集命令：根项目环境执行code/delivery/collect_facts.py。来源为现有冻结CSV/JSON与git log；全有效面板4,971公司财年/2,809家、初创4,350公司财年/2,568家、主测试226条/219家、共同测试220条/214家。data仍6,472,917 bytes；模型参数与数值产物未重训。独立只读审查复算主测试、共同测试、时点、优势比和GoSun估计，未发现未解决的重要事实错误。

媒体环境由code/delivery/pyproject.toml与uv.lock管理，Python3.13.5、pptx-designer1.0.0b11。build_deck.py生成20页、5张原生可编辑图表与20页讲者备注；PowerPoint COM导出PDF/PNG，Poppler再次渲染最终PDF。逐页检查1–20页，修复第6页挤行、第7页覆盖率坐标、第10页文本框边界、第14页孤行；第18页加入真实网页截图及2026条件几何尺度估计注释。最终几何边界0越界，PPT/PDF均20页；完整检查见ppt_tasks/venturelens-defense/visual-review.md。

视频Remotion4.0.549，源码及npm锁文件位于code/delivery/video。make_music.py使用振荡器及seed42噪声合成原创96BPM电子配乐，无外部采样。prepare_video.py复制本地素材并导出字幕。npx tsc --noEmit通过；先渲染20段检查帧，再执行npm run render -- --concurrency=2。FFprobe实际150.016秒、4500帧、1920×1080、30fps、H264视频与AAC双声道；MP4为16,629,018 bytes。FFmpeg全片解码成功，综合响度−18.07 LUFS、真峰值−4.51 dBTP；字幕20段，无重叠或越界。verify_delivery.py通过，结果保存deliverables/source/verification.json。

失败及恢复：create-video模板克隆ECONNRESET后按官方空白工程结构初始化；初次npm部分安装缺previewEntry.js，npm ci修复；uv原生轮子下载停滞，使用bootstrap_wheels.py按锁文件URL下载并校验SHA256后离线安装。GitHub API许可元数据查询遇403限流，停止该API请求，保留官方README与实际可读的许可证。网页模型页截图未成功，应用页采用已保存的真实企业页截图与可编辑趋势图。根uv运行在受限环境无输出后终止，使用现有根虚拟环境直接完成测试。

最终验证：.venv/Scripts/python.exe -X utf8 -m pytest code/tests -q --tb=short --junitxml=tmp/delivery_tests.xml：51 passed，19.45秒，12条原有importlib元数据弃用警告。根/媒体uv lock --check --offline分别解析61/12包通过。docker compose up --build -d --wait完成，容器healthy；本轮将媒体与技能目录从网页Docker构建上下文排除。正式报告同步交付状态，仍7页，更新末页渲染核对。媒体源码、双环境重建步骤、许可与占位说明见deliverables/README.md。仅维护本地Git，并保留会话前README端口示例删除。

## 滚动时间验证 · 2026-12-21T15:01:53.669074+08:00

目标年 [2022, 2023, 2024, 2025]；已生成 artifacts/rolling_validation.csv/json 与 docs/rolling_validation.md。

## 滚动时间验证 · 2026-12-21T15:02:43.433892+08:00

目标年 [2022, 2023, 2024, 2025]；已生成 artifacts/rolling_validation.csv/json 与 docs/rolling_validation.md。
