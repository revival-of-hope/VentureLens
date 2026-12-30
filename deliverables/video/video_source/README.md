# VentureLens 影片源工程

在本目录运行命令。原型版本为 4795981。影片采用 Python、Pillow 和 NumPy 软件透视投影与 FFmpeg 合成。安装过 Remotion 工具链用于环境评估，最终工程不依赖其浏览器渲染器。所有成片镜头可从本目录内的几何数据、界面图像、语音和原创配乐重新生成。重新编码的文件散列值可能不同。

## Windows 重制

需要 Python 3.13、Microsoft YaHei 字体，以及 PATH 中含 libx264 的 FFmpeg 和 FFprobe。工作区也可使用 tmp/vtools 下的隔离环境。复制到新位置时先备份上一级成片，渲染会写入同名文件。

```powershell
python -m pip install pillow==13.0.0 numpy==2.6.0 scipy==1.18.1 qrcode
python mix.py
python render.py
python docs.py
python render.py final
python verify.py
```

- script.txt 每行一章，竖线分句。local/ 内为 Microsoft Kangkang 逐句合成的 76 个 WAV。修改文字后先在有微软康康语音的 PowerShell 7 运行 ./offline.ps1。保留原录音则无需重合成。
- mix.py 根据实测有效语音长度及章节时长分配语速并生成 SRT。配乐为本次用 Sound 创建的 80 秒无歌词电子乐，经交叉淡化编排，章节提示音由程序合成。mix.wav 可直接用作剪辑音轨。
- render.py 的 shots 控制 52 个镜头及取景。space.py 使用透视坐标计算三维点、逐年轨迹、条件面与阈值。geometry.json 保存数值，55×55 网格每隔一个节点采样制作网面。没有改动企业标签和预测值。独立场景为讲解示意，透明面上的真实点以前景标记显示。
- 如需更新几何数据，在项目原有 Python 环境中运行 data.py，保留仓库相对结构。程序按当前正式参数核对回归对数值、分类概率与落盘测试预测。只重制现有影片无需这一步。
- ui/ 是 1920×1080 实机画面和 40 帧拖动序列。非连续录屏。浏览器打开本地 8539，需重新采集时从仓库根目录运行 uv run --frozen streamlit run code/app.py --server.port 8539，随后在这里用带 Playwright 的 Node.js 运行 capture.cjs、company.cjs、more.cjs、hover.cjs。需本机 Chrome。页面加载时间受机器影响，替换素材前检查控件和图表。SEC 页采用源字段摘录和编号复排。play.cjs 可检查成片是否在 Chrome 播放到结尾。
- verify.py 在上级目录写出机器检查记录。proof/ 为实际成片抽帧，qa/ 是镜头预览。片尾仓库指向主项目，二维码指向已核验的三维版本 PR #2。发布前确认分支状态和团队成员学号的公开范围。
