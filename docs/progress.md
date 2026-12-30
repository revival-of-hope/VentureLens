# 实施记录

## 可视化升级 A · 冻结数据核查

逐页核读课程 PDF 与仓库约定。用 Python csv、Get-FileHash 和 Get-ChildItem 检查原始审计、季度、面板和预测文件。31 季度共 32,567 条，年度报告 5,362，版本 5,191，公司财年 4,971，初创公司财年 4,350，前瞻配对 1,375。时间剔除 499，完整案例筛选前训练 435、验证 212、测试 229。data 共 6,472,917 字节。正式两任务测试各 226 条，另有共同对照 220 条。已在 tmp/before.csv 记录参数、划分、预测与面板哈希。Windows 原虚拟环境缺包，检查 uv 和已有 Linux 环境。下一步按真实披露日重算额外滚动窗口。

## 可视化升级 B · 额外滚动验证

在 Ubuntu 项目环境执行 .venv-linux/bin/python code/rolling_validation.py，重建 CSV、JSON 和 docs/rolling_validation.md。基线自然年 2022–2025，验证窗预留两年以容纳标签披露滞后。先排除未来和时间冲突再过闸门。回归 2024、2025 分别测试 201、206 条，分类仅 2025 年 206 条。其余五个任务窗口预算不足，表中保留原因。uv sync --locked 已恢复 Windows 环境。运行 pytest code/tests/test_rolling.py code/tests/test_panel.py code/tests/test_models.py -q，20 passed。下一步接入冻结参数与图表。

## 可视化升级 C · 真实数据与模型显示

新增四页入口、按时间戳缓存的本地表、可旋转的企业点云和轨迹、按任务的 55×55 条件网格、决策投影、实验室、诊断与优化对照。单独运行 .venv/Scripts/python.exe -X utf8 -m pytest code/tests/test_spaces.py -q --tb=short，8 passed。通过全部网格与 predict_saved、测试样本 ID 与落盘预测、真实首次版本、残差端点、阈值交线和缺年断线检查。未重训正式模型。uv lock --check --offline 解析 61 项，CLI verify 九项检查通过。下一步实机核对图表、补齐界面说明。

## 可视化升级 D · 页面与环境试运行

用 Streamlit AppTest 切换四页、场景、自定义坐标、任务、训练/验证/测试、企业、估计重置、情景和空样本。Windows 首轮 64 passed，追加三维测试后 Ubuntu 下 .venv-linux/bin/python -m pytest code/tests -q --basetemp=tmp/pytest-linux --junitxml=tmp/upgrade-linux.xml 为 72 passed。Chrome 的首次检查发现侧栏重复编号、季度截断和默认视角遮挡，已调整。用 Playwright 驱动 Chrome 观察拖动、缩放、复位和全屏。视角复位差为 0。初次 412 px 截图中坐标被裁，增加 Streamlit 屏宽监听，将手机画布高度改为 355 px 后再次截图核对。

宿主系统最初没有 Docker。获授权后在 WSL Ubuntu 24.04 安装 docker.io、docker-compose-v2、docker-buildx。旧索引导致 libnftables1 返回 404，apt-get update 后重试成功。WSL 的 PID 1 为 init，service docker start 不可用，改用 dockerd 启动本地守护进程。Compose 容器只读且仅监听回环地址 8517，初建后健康状态 healthy。Docker test 阶段首次 72 passed。图表标注与真实单条样本讲解完成后重新构建镜像并复核。

## 可视化升级 E · 交付复核

- Windows 执行 `uv run --frozen --offline --no-sync python -X utf8 -m pytest code/tests -q --tb=short --junitxml=tmp/upgrade_tests.xml`，72 项通过，用时 44.85 秒。WSL Ubuntu 执行 `docker build --progress plain --target test -t venturelens:test .`，72 项通过，用时 26.96 秒。
- 使用 `VENTURELENS_PORT=8517 docker compose up -d --wait --wait-timeout 60` 启动服务。WSL 停机后曾出现本机端口无法访问，按 README 重启 dockerd 和 Compose，复查 docker compose ps 为 healthy，Windows 访问 /_stcore/health 返回 ok。容器内评估与三维绘图模块的 SHA256 与工作区相同。
- 正式测试集共 226 条，涉及 219 家企业。正式模型参数、指标、预测、时间划分和处理后数据共 10 个文件的 SHA256 与升级前逐一相同。data 目录共 6,472,917 字节。额外滚动验证通过样本门槛的年份为回归 2024、2025 年与分类 2025 年，无法据此评价分类跨年稳定性。
- Chrome 实机检查覆盖 1536、1280、960 和 412 px 宽度。回归页首次截图过早，等待诊断图加载后重新截取。已检查[演示流程](interface_direction.md)中的 21 条截图链接均对应不同的 PNG 文件。现场演示前需确认 WSL 服务仍在运行和投影设备支持 WebGL，备用二维投影与截图见演示流程。

## 清洗箱线图复核

营收原始 4,971 条，分析值 4,961 条。Chrome 复现 Plotly 默认纵向分组导致箱体退化，指定横向后用 docker compose up -d --build --wait 重建，node tmp/boxweb.cjs 实测两箱高度均约 42 px。见[修复截图](screenshots/cleaning-box.png)。

## PR #2 合并冲突处理 · 2026-12-29

在 `095f968` 和 `2222a7b` 之间处理 12 个文件的冲突。保留四页导航、真实三维图和按基线披露日划分的滚动验证，合入主分支对缺失值、分类阈值和历史拟合的检查。模型详情通过分段按钮按需加载。沿用主分支对旧课程清单的删除，保留本次新增的演示说明、方法和实施记录。

- Python 3.13.7 环境中执行 `python -X utf8 -m pytest code/tests -q --tb=short --junitxml=tmp/pr2-conflict-tests.xml`，75 项通过。覆盖四页、按需展示、回顾性模式、分类阈值缺失与越界等情形。
- 执行 `python -X utf8 code/venturelens_cli.py verify`，9 项检查通过。数据共 6,472,917 字节，4,971 个公司财年，1,375 条前瞻配对。两项正式测试各 226 条，涉及 219 家企业。
- 将 `rolling_validation.main()` 的输出路径设为临时目录，使用冻结样本重算。CSV 和 JSON 的 14 条指标在浮点容差内一致，Markdown 逐字一致。回归 2024、2025 年和分类 2025 年通过门槛，其余 5 个窗口样本不足。未改动正式模型或数据。
- 本轮验证在本地执行。合并前仍需核对 GitHub 上的分支状态。

## Video Abstract · 四页三维版

使用本地 4795981 版本，在 8539 端口采集四页浏览器画面。未替换原有交付素材。SEC 来源页以原始表格字段和编号复排。云端旁白传输未获自动审批，使用 Windows 本机康康男声。独立视频工程在 deliverables/video/video_source，逐句配音 76 段，实机交互关键帧与 Python 透视投影组成 52 个镜头。首版公式有字体缺字，已修正并检查成片抽帧。

在源工程运行 data.py 核对两项模型各 226 条测试预测与 GoSun 情景输出。mix.py 合成音频及字幕，render.py 生成视频，verify.py 使用 FFprobe 和 FFmpeg 完整核验。高清与压缩版均为 255 秒、30 fps、7650 帧，H.264/AAC。全片解码通过，无检测到的黑屏及 1.5 秒以上静音。片尾二维码从视频帧解出 PR #2。正式模型和冻结数据没有改写。未发布到课程平台或远端。

### 3D 工具切换保留视角
在 theme.py 的共享视口组件中仅处理 Plotly 的四种场景拖动模式，保留原生复位。用本地 Chrome 执行 node tmp/camera.cjs，在数据探索和 OLS 页核对拖动后切换工具时 eye、center、up 到小数点后四位均一致，OLS 工具栏复位恢复初始位置。依赖当前 Plotly 场景接口，接口缺失时回退原生处理。运行 python -X utf8 -m pytest code/tests -q --tb=short --basetemp=tmp/pytest-camera，75 项通过。未改数据与模型。

### 修复旋转模式切换时的短暂回弹
在共享 3D 工具切换逻辑中绕过转台的 500 ms 自动摆正，切换后清理旧控制器插值历史。Chrome 运行 node tmp/camera.cjs，对 OLS 每次切换后 800 ms 逐帧采样视图矩阵，自由旋转、转台、缩放、平移之间切换的最大元素偏差为 1.34e-15 以内，手动复位正常。python -X utf8 -m pytest code/tests -q --tb=short --basetemp=tmp/cam-regression 通过 75 项。数据与模型未修改。
