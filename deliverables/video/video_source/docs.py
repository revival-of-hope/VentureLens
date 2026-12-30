from render import *
def stamp(t):
 return f'{int(t)//60:02}:{int(t)%60:02}'+('.5' if t%1==.5 else (f'.{round(t%1*10)}' if t%1 else ''))
sources=['2025 年 453 家坐标齐全的企业，金额作有符号对数变换。橙色点为 GoSun。','SEC Crowdfunding Offerings Data Sets，GoSun 三年申报原值，来源编号可在 data/source/form_c_disclosure.csv 追溯。','artifacts/sample_flow.csv 和时间配对规则。漏斗列出实际阶段人数，条形保留最小宽度以放置标签。','按公司与财年选最后期末后筛选年龄。457 家中 94 家零营收、65 家盈利。营收中位数 137,329 美元。','CIK 0001706024。2018 至 2025 财年营收、资产、净利润。独立轨迹按本企业的坐标范围绘制。','用训练集参数标准化三个输入。R 为营收、A 为资产。对数变换仅用于金额。图中 b 为截距，Z 为标准化输入，求和项覆盖三项特征。','二元 L2 Logistic，C 为 0.1。橙色阈值平面演示 0.20 至 0.39 再返回，模型概率不变。','2025 年首次披露，营收 987,762、总资产 2,423,162、净利润 −1,124,120 美元。假设净利润 +100,000 美元，仅切换盈利状态。','正式测试 226 条、219 家。参照 model_metrics.csv。五项与三项特征对照另用 220 条、214 家，参照 model_simplification_comparison.csv。','回顾四个页面。结尾二维码指向公开 PR #2。样本受持续披露条件限制。']
doc=['# VentureLens · Video Abstract 分镜','时长 04:15。所有财务金额均为名义美元。每句配音的准确起止时间见同目录 SRT。','网页采集自本地 4795981 的 1920 × 1080 浏览器。使用真实操作关键帧、点云拖动序列和局部推镜。深色三维镜头由 Python 对真实空间坐标逐帧透视投影。模型页浅色画面展示训练样本，深色独立镜头使用测试样本。两者均调用同一组正式参数。','[SEC 数据源](https://www.sec.gov/data-research/sec-markets-data/crowdfunding-offerings-data-sets) · [三维版 PR](https://github.com/revival-of-hope/VentureLens/pull/2)']
for k,n in enumerate(names):
 doc+=['## '+stamp(chap[k])+'  '+n,sources[k],'| 时间 | 镜头 | 素材 |\n|---|---|---|\n'+'\n'.join('| '+stamp(z[0])+'–'+stamp(shots[i+1][0])+' | '+z[2].replace('|','，')+' | '+('程序动画 '+z[1] if z[1][0]=='@' else ('ui/turn0–39.jpg' if z[1]=='turn' else 'ui/'+z[1]+'.png'))+' |' for i,z in enumerate(shots[:-1]) if chap[k]<=z[0]<(chap+[255])[k+1])]
Path('../VentureLens_Storyboard.md').write_text('\n\n'.join(doc),encoding='utf8')

