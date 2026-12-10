# VentureLens 答辩材料

20页PPT（含封面）、PDF、2分30秒项目短片和字幕已集中放在此目录。统一使用深蓝背景、青色和蓝色数据图形、中文大标题；PPT中的文字、形状和5张原生统计图均可编辑。网页截图来自当前真实原型。

| 文件 | 用途 |
|---|---|
| `VentureLens_Defense_20slides.pptx` | 20页答辩稿，正文与图表可编辑 |
| `VentureLens_Defense_20slides.pdf` | 20页预览和备用放映文件 |
| `VentureLens_Project_Video.mp4` | 1920×1080、30fps、150秒，纯配乐和中文字幕 |
| `VentureLens_Project_Video.srt` | 可修改的独立字幕，成片已内嵌相同字幕 |
| `ppt_preview/` | PPT逐页预览；`pdf/`内为最终PDF实际渲染的20页 |
| `video_preview/` | 20个场景的检查帧 |
| `source/facts.json` | 从冻结数据、模型参数和Git记录采集的共同事实来源 |
| `source/video_storyboard.json` | 20段时间轴、标题、字幕和图形类型 |
| `source/venturelens_music.mp3` | 本项目合成的原创电子配乐，无人声与外部采样 |
| `source/verification.json` | 页数、视频音轨、源文件哈希等检查结果 |

PPT第1、19页留有两位成员的姓名、学号占位，第19页分工和第19、20页公开仓库链接待填写。实际分工需要根据你们的工作补充。本地Git只记录实际开发节点，远程仓库由用户发布。

内容从灵感和研究问题出发，覆盖SEC收集、版本处理、缺失和异常、财务指标、2025年探索、预测时点、训练/验证/测试划分、OLS与逻辑回归、系数解释、基准对照、精简优化、网页应用、复现、AI使用和局限。主测试226条/219家与新旧方案共同测试220条/214家分别标明。回归误差高于持平基准的结果原样展示。

GoSun示例中2025为实际披露，2026营收93.9万美元及盈利概率15.8%为条件估计。营收由对数目标直接 `expm1` 反变换，属于条件几何尺度估计；美元条件均值需要额外校正。当前没有经过验证的个体预测区间。冻结范围为美国众筹披露样本、名义美元，部分原件币种仍待核验。

## 修改与重建

媒体工具放在 `code/delivery/`，使用独立的uv锁文件和虚拟环境；网页项目仍由根目录的uv配置与Docker管理。视频需要Node.js/npm和FFmpeg；PPT导出已用本机PowerPoint COM验证，PDF转图需要Poppler。中文字体采用本机Microsoft YaHei，字体文件未随仓库分发。

从项目根目录执行。先准备根项目环境（供事实采集器导入统计模型）以及媒体环境（供PPT和配乐生成）：

```powershell
uv sync --frozen --extra pdf
uv sync --frozen --project code/delivery

.venv/Scripts/python.exe -X utf8 code/delivery/collect_facts.py
code/delivery/.venv/Scripts/python.exe -X utf8 code/delivery/build_deck.py
code/delivery/.venv/Scripts/python.exe -X utf8 code/delivery/make_music.py
code/delivery/.venv/Scripts/python.exe -X utf8 code/delivery/prepare_video.py

powershell -NoProfile -ExecutionPolicy Bypass -File ppt-design-skill/scripts/render_pptx.ps1 -InFile deliverables/VentureLens_Defense_20slides.pptx -OutDir deliverables/ppt_preview
Copy-Item deliverables/ppt_preview/VentureLens_Defense_20slides.pdf deliverables/VentureLens_Defense_20slides.pdf -Force
pdftoppm -png -scale-to 1280 deliverables/VentureLens_Defense_20slides.pdf deliverables/ppt_preview/pdf/slide
```

`collect_facts.py`必须使用根项目环境，它依赖statsmodels/scipy/scikit-learn；媒体环境只负责演示稿和音视频资产。若uv因代理或原生轮子下载失败，`bootstrap_wheels.py`会按媒体锁文件下载并校验Windows Python 3.13轮子至`.cache/delivery/wheels/`，随后可用 `uv pip install --python code/delivery/.venv/Scripts/python.exe --no-index --find-links .cache/delivery/wheels --prerelease=allow --link-mode=copy pptx-designer==1.0.0b11 numpy==2.5.5 pillow==13.0.0 pandas==3.1.2` 离线安装。该备用步骤已在本机验证。

视频源文件为 `code/delivery/video/src/Video.tsx`。每段标题、字幕和起止时间可在Remotion Studio中编辑；数值图形按冻结事实计算。修改字幕后重新运行`prepare_video.py`，以同步SRT和时间轴JSON。改动数据后也应检查带定量结论的标题与数值标注。

```powershell
Push-Location code/delivery/video
npm ci --no-audit --no-fund
npm run studio
# 打开终端实际显示的本地地址；停止预览后也可单独导出
npx tsc --noEmit
npm run render -- --concurrency=2
Pop-Location

code/delivery/.venv/Scripts/python.exe -X utf8 code/delivery/verify_delivery.py
```

独立媒体环境本次Python 3.13.5、pptx-designer 1.0.0b11；视频Remotion 4.0.549，版本分别锁定于 `code/delivery/uv.lock` 与 `code/delivery/video/package-lock.json`。渲染器使用Remotion官方自带浏览器。依赖安装和首次浏览器下载需要联网；素材复制、事实采集、已有依赖下的构建与渲染均读取本地数据。

## 技能与素材来源

用户要求的两项技能均已实际下载到项目根目录：

- [ppt-design-skill](../ppt-design-skill/SKILL.md)：[sunchaokun/PPT-Design-Skill](https://github.com/sunchaokun/PPT-Design-Skill)，保留上游MIT `LICENSE`。
- [remotion-best-practices](../remotion-best-practices/SKILL.md)：[Remotion官方skills](https://github.com/remotion-dev/skills)，版本4.0.549。下载目录保留本地，未将上游技能文档纳入Git分发；上游技能仓库未附独立LICENSE，项目MIT许可不覆盖它。可运行 `code/delivery/install_media_skills.py` 恢复下载。

下载来源、下载后记录的上游main版本和本地技能文件哈希见 `source/skill_versions.json`；整库ZIP的额外在线比对因下载停滞未完成，本地逐文件指纹已保存。两人课程项目使用Remotion Free License，渲染命令显式设置`free-license`；运行时许可保存在 `code/delivery/REMOTION_LICENSE.md`。技能文档许可与运行时许可分别记录。

配乐由 `make_music.py` 的振荡器与确定性噪声生成，96 BPM、Am–F–C–G、seed=42。网页截图由本地原型实际截取。没有使用外部歌曲、库存视频、真人形象或合成语音。课程PDF仅用来读取要求，全文未复制进交付材料。
