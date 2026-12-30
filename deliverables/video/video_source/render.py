from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from functools import lru_cache
from space import *
import qrcode,sys,subprocess as sp,shutil
W,H=1920,1080
blue='#86aeff';aqua='#47e0cc';gold='#ffc068';dim='#a8bfdd';white='#f6faff'
ff=shutil.which('ffmpeg') or '../../../tmp/vtools/node_modules/@ffmpeg-installer/win32-x64/ffmpeg.exe'
cues=json.load(open('cues.json',encoding='utf8'))
chap=[0,18,40,65,90,112,147,175,200,235]
names=['研究问题','数据来源','清洗与配对','数据探索','企业研究','营收回归','盈利分类','模型实验室','模型评估','研究边界']
shots=[
(0,'@cloud','今天的财务数据|能解释明天吗？'),(10.6,'@brand','初创企业经营潜力评估'),
(18,'@sec','公开申报，从哪里来？'),(25,'@raw','一份年报，一个申报编号'),(32,'@numbers','从申报到公司财年'),
(40,'clean','筛选年度报告，核对版本',0,0,1920),(44,'@flow','把申报还原为经营记录'),(49,'box','保留零营收和亏损，隔离异常值',330,180,1530),(55,'@time','预测时，哪些信息已经公开？'),
(65,'turn','2025 财年    /    营收 × 总资产 × 净利润',360,438,1150),(71,'hover','悬停查看企业披露',350,415,1190),(74,'growth','切换视角    /    成长与盈利',320,125,1500),(77,'dist','2025 财年    /    经营分布',340,134,1510),(82,'@fy','2025 财年   ·   年轻企业'),
(90,'firm','企业研究    /    GoSun Inc.',320,10,1540),(94,'trend','营收与净利润    /    名义美元',340,160,1510),(99,'peer','同财年可比企业    /    橙色为 GoSun',370,255,1460),(104,'track','连续财年    /    经营轨迹',355,150,1500),(106,'@path','GoSun Inc.|下一年会怎样？'),
(112,'feat','特征工程    /    从披露值到模型输入',325,0,1540),(117.8,'hist','金额加一取对数    /    训练集标准化',335,110,1520),(124,'@formula','三个输入，两个问题'),(130,'ols','OLS    /    训练观测与条件曲面',340,140,1500),(132,'@ols','下一年营收|如何估计？'),(141,'res','残差线    /    实际值减去估计值',340,280,1130),(143.6,'usd','美元尺度    /    指数反变换',345,300,1130),
(147,'logit','Logistic    /    下一年净利润是否大于零',335,130,1530),(151,'@prob','下一年盈利|概率有多大？'),(164,'proj','二维投影    /    分类边界',330,45,1530),(170.5,'logit','恢复正式阈值    /    0.20',330,140,1520),
(175,'lab','GoSun    /    2025 财年首次有效披露',340,0,1500),(179,'@base','下一财年估计    /    GoSun'),(184.7,'edit','假设输入    /    仅将净利润改为 +100,000 美元',330,130,1530),(187,'scenario','假设情景    /    两项金额特征保持原值',330,135,1530),(189,'@lab','盈利状态|从 0 切换到 1'),(195,'points','假设情景    /    条件响应不能证明因果',325,240,1540),(198,'restore','恢复企业原始数据',330,0,1530),
(200,'eval','模型评估    /    与营收持平基准比较',330,315,1530),(203,'@split','按披露时间留出测试集'),(209,'@reg','营收回归    /    正式测试 226 条'),(214,'diag','残差分布与正态 Q-Q 图',330,90,1530),(215.9,'err','三维误差空间    /    对数残差',330,260,1530),(217.6,'roc','ROC-AUC   0.660      /      Brier   0.1056    常数基准   0.1187',330,115,1520),(220,'matrix','盈利判断    /    阈值 0.20',330,365,1530),(223,'@cm','实际盈利的 31 条，找回多少？'),(227.6,'@compare','精简对照    /    仅限共同样本'),
(235,'turn','01   数据探索    /    真实经营点云',360,438,1150),(237,'track','02   企业研究    /    逐年轨迹',340,160,1500),(239,'res','03   统计建模    /    条件曲面',340,180,1190),(241,'points','03   模型实验室    /    假设情景',325,0,1540),(243,'eval','04   模型评估    /    留出检验',330,95,1530),(245,'@end','从真实披露出发|用统计模型理解企业经营'),(255,'','')]
@lru_cache(None)
def font(n,b=True):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',n)
@lru_cache(450)
def label(s,n,c,b):
 f=font(n,b);l,t,r,bt=f.getbbox(s);im=Image.new('RGBA',(r-l+4,bt-t+4));ImageDraw.Draw(im).text((2-l,2-t),s,font=f,fill=c);return im
@lru_cache(5)
def load(n):return Image.open('ui/'+n).convert('RGB')
yy,xx=np.mgrid[0:H,0:W];v=np.exp(-((xx-1420)**2+(yy-340)**2)/560000)
bg=Image.fromarray(np.stack([8+v*9,17+v*30,33+v*54],2).astype('uint8'))
qr=qrcode.make('https://github.com/revival-of-hope/VentureLens/pull/2').convert('RGB').resize((314,314),0)
def frame(t,cover=False):
 i=max(j for j,z in enumerate(shots) if z[0]<=t);start,tag,title,*crop=shots[i];u=(t-start)/(shots[i+1][0]-start);sec=t-start
 k=max(j for j,z in enumerate(chap) if z<=t)
 im=bg.copy();d=ImageDraw.Draw(im)
 def tx(x,y,s,n=36,c=white,anchor='lt',b=True):
  m=label(str(s),n,c,b);w,h=m.size;x=int(x-({'m':w/2,'r':w}.get(anchor[0],0)));y=int(y-(h/2 if anchor[1]=='m' else 0))
  im.paste(m,(x,y),m)
 def rect(x,y,w,h,c,r=10):d.rounded_rectangle((x,y,x+max(1,w),y+h),r,fill=c)
 def head():
  tx(106,165+20*(1-ease(sec*2)),title,60)
 def row(j,txt,val,c=aqua):
  x=110+j*580;rect(x,368,540,282,'#142c49',23);tx(x+34,415,txt,32,dim);tx(x+34,504,val,65,c)
 def multi(s,x,y,n,col=white):
  for j,l in enumerate(s.split('|')):tx(x,y+j*int(n*1.36),l,n,col)
 if not cover:
  tx(79,44,'VENTURELENS',26,aqua);tx(1825,46,'%02d    /    '%(k+1)+names[k],26,dim,'rt')
  rect(80,93,1760,2,'#2c4161');rect(80,93,1760*t/255,3,aqua)
 if not tag.startswith('@'):
  tx(400,43,title,29)
  x,y,w=crop;z=1+.065*ease(u);ww=w/z;hh=ww*.461
  if w>=1450 and x>300:x=285
  x=min(W-ww,x+(w-ww)*.25);y=min(H-hh,y+hh*.055*u)
  src=load('turn%d.jpg'%round(39*ease(u)) if tag=='turn' else tag+'.png')
  ui=src.resize((1760,812),Image.Resampling.BILINEAR,box=(x,y,x+ww,y+hh))
  im.paste(ui,(80,114))
  rect(80,114,5,812,aqua)
 elif tag in ('@cloud','@ols','@prob','@lab','@path') or cover:
  key='ols' if cover else tag[1:]
  scene(im,key,u,tx,1340)
  if cover:
   tx(107,135,'统计分析与建模   /   2026 期末项目',34,aqua);tx(98,325,'VentureLens',113);tx(105,493,'初创企业经营潜力评估',57)
   tx(108,635,'从公开年报到三维统计模型',37,dim);tx(110,905,'周禹佟  2453727       彭浩  2453273',30,aqua);return im
  tx(110,206,dict(cloud='FY 2025     /     453 家坐标齐全',path='2018 — 2025     /     财年',ols='01    /    OLS     ·     对数尺度',prob='02    /    L2 LOGISTIC',lab='GOSUN     /     假设情景')[key],28,aqua)
  multi(title,106,300,67)
  if key in ['ols','prob']:
   tx(110,541,'ln(1 + 次年营收) = b + Σ β·Z + ε' if key=='ols' else 'P = 1 / (1 + exp(−z))',35)
   tx(110,745,'蓝色   本期未盈利       青色   本期盈利',30,aqua)
   tx(110,815,'测试观测 226 条    /    两项金额采用 ln(1+x)',26,dim)
  if key=='lab':
   tx(110,550,'原始     $938,879     ·     15.8%',34,'#c7adff')
   if u>.31:tx(110,624,'假设  $1,336,671     ·     42.9%',34,gold)
   tx(110,780,'仅分析模型响应   /   2026 财年估计',28,dim)
  if key=='cloud':tx(110,605,'营收  ×  总资产  ×  净利润     /     有符号对数',28,dim)
 elif tag in ('@brand','@end'):
  end=tag=='@end'
  tx(107,188,'VentureLens',100);tx(112,360,'Startup Operating Potential Analysis',36,aqua)
  multi(title,110,465,53)
  tx(110,709,'统计分析与建模   ·   2026期末项目',34,dim)
  tx(110,785,'周禹佟  2453727      /      彭浩  2453273',33)
  if end:
   im.paste(qr,(1440,240));tx(1597,596,'扫码查看三维版  ·  PR #2',26,aqua,'mt')
   tx(110,874,'https://github.com/revival-of-hope/VentureLens',28,aqua)
   tx(1820,877,'数据来源  U.S. SEC    /    企业经营分析与统计建模',24,dim,'rt')
  else:scene(im,'cloud',.6+u*.38,tx,1430)
 else:
  head()
  if tag in ('@numbers','@fy','@split','@base'):
   entries,foot={
   '@numbers':([('原始申报',32567),('独立企业',2809),('有效公司财年',4971)],'31 个季度    /    2019 Q1 — 2026 Q3    /    冻结于 2026-12-02'),
   '@fy':([('营收中位数 · USD','$137,329'),('零营收企业',94),('盈利企业  /  457 家','65  ·  14.2%')],'2025 财年    /    457 家年轻企业    /    453 家三维坐标齐全'),
   '@split':([('训练 · 回归 / 分类','434 / 435'),('验证记录',211),('测试记录',226)],'测试集来自 219 家企业    /    阶段分界前必须已披露相应标签'),
   '@base':([('本期净利润 · USD','−1,124,120'),('次年营收估计 · USD','$938,879'),('次年盈利概率','15.8%')],'GoSun Inc.     /     2025 实际披露  →  2026 条件估计')}[tag]
   for j,(l,val) in enumerate(entries):
    if sec>.27*j:row(j,l,f'{round(val*ease((sec-.27*j)*.88)):,}' if type(val)==int else val,[blue,aqua,gold][j])
   tx(110,757,foot,34)
  if tag=='@sec':
   tx(110,332,'U.S. SEC',82,aqua);tx(110,474,'Crowdfunding Offerings Data Sets',55)
   for j in range(31):rect(110+55*j,688,42,65 if j%4==0 else 41,aqua if u*39>j else '#274363')
   tx(110,795,'2019 Q1',32);tx(1800,795,'2026 Q3',32,white,'rt')
  if tag=='@raw':
   tx(110,310,'GoSun Inc.    /    FORM C-AR    /    USD',35,aqua)
   for j,line in enumerate(['财年          ACCESSION NUMBER                  营收                    净利润','2023        0001665160-24-000462           2,818,617          −1,364,392','2024        0001665160-25-000918           2,600,039          −1,220,051','2025        0001706024-26-000002               987,762          −1,124,120']):
    if sec>j*.55:tx(115,427+97*j,line,37,dim if not j else white)
   tx(110,867,'Source   /   U.S. SEC Crowdfunding Offerings Data Sets',27,aqua)
  if tag=='@flow':
   for j,(l,n) in enumerate(zip(['原始申报','年度报告','有效版本','公司财年','成立十年以内','前瞻配对'],[32567,5362,5191,4971,4350,1375])):
    q=ease((sec-j*.45)*2)
    if q:
     tx(110,310+j*92,l,33);rect(445,308+j*92,(280+950*n/32567)*q,51,['#3975e7','#258da9','#178b94','#148d8b','#148780','#117275'][j]);tx(470,314+j*92,f'{n:,}',30)
  if tag=='@time':
   for j,l in enumerate(['本期财年结束','本期年报披露','下一财年结束','下一期年报披露']):
    x=124+430*j;tx(x,406,l,36);rect(x,527,330,3,'#486381')
    if u*5>j:rect(x,514,28,28,aqua,14);tx(x,614,['取本期财务值','特征开始可用','观察经营结果','标签开始可用'][j],30,aqua)
   tx(120,804,'成立 0–10 年     /     1,375 条前瞻配对',41,gold)
  if tag=='@formula':
   for j,l in enumerate(['营收   ln(1+R)','资产   ln(1+A)','盈利   0 / 1']):
    tx(114+548*j,350,l,42,aqua if j==min(2,int(u*4)) else dim)
   tx(114,535,'Z = (X − μ) / σ',55)
   tx(114,686,'μ 与 σ 仅从训练集计算     →     OLS  /  Logistic',38,blue)
  if tag in ('@reg','@compare','@cm'):
   pairs,foot={'@reg':([('对数 R²',.764,.731),('MAE · 万美元',138.63,110.59)],'青色  OLS       灰蓝  营收持平    /    对数拟合改善，美元误差更高'),
   '@compare':([('MAE · 万美元',142.37,149.71),('分类 AUC',.665,.543)],'青色  三项输入       灰蓝  五项输入    /    220 条共同记录，214 家企业'),
   '@cm':([('正确识别 / 漏判',12,19),('误报 / 正确未盈利',12,183)],'阈值 0.20     /     与沿用本期盈利状态的混淆计数一致')}[tag]
   for j,(l,a,b) in enumerate(pairs):
    x=110+885*j;tx(x,337,l,38)
    for m,n in enumerate((a,b)):
     y=464+114*m;rect(x,y,531*n/max(a,b)*ease(sec-.23*m),59,[aqua,'#718fc2'][m]);tx(x+568,y+4,str(n),39)
   tx(110,794,foot,32,dim)
 for a,b,s in cues:
  if a<=t<b:
   lines=s.splitlines();yy=1006-29*(len(lines)-1)
   for j,l in enumerate(lines):tx(960,yy+57*j,l,43,white,'mm')
   break
 return im

if __name__=='__main__':
 Path('qa').mkdir(exist_ok=True)
 if len(sys.argv)==1:
  frame(137.5,True).save('../VentureLens_Cover.png')
  for i,s in enumerate(shots[:-1]):frame(s[0]*.37+shots[i+1][0]*.63).resize((640,360)).save('qa/%02d.jpg'%i)
 else:
  out='../VentureLens_Video_Abstract.mp4'
  cmd=[ff,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','30','-i','-','-i','mix.wav','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-ar','48000','-movflags','+faststart',out]
  proc=sp.Popen(cmd,stdin=sp.PIPE)
  for i in range(7650):
   if i%300==0:print(i//30,flush=True)
   proc.stdin.write(frame(i/30).tobytes())
  proc.stdin.close();assert proc.wait()==0
  sp.run([ff,'-loglevel','error','-y','-i',out,'-vf','scale=1280:720','-c:v','libx264','-crf','23','-preset','veryfast','-c:a','aac','-b:a','112k','-movflags','+faststart',out.replace('.mp4','_Small.mp4')],check=True)
