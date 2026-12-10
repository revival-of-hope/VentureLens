import React from 'react';
import {AbsoluteFill, CanvasImage, Interactive, Track, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Audio} from '@remotion/media';
import {facts} from './facts';

const C={bg:'#091321',ink:'#EAF4FF',muted:'#9AB0C7',cyan:'#49E3DB',blue:'#75A7FF',line:'#25435D',orange:'#FF9E84'};
type Kind='opening'|'inspiration'|'questions'|'process'|'source'|'flow'|'quality'|'metrics'|'eda'|'time'|'split'|'models'|'ols'|'logit'|'regression'|'classification'|'optimization'|'application'|'reproducibility'|'ending';
const metric=(task:string,key:string,estimator='model')=>facts.metrics.find(r=>r.task===task&&r.metric===key&&r.estimator===estimator)?.value??0;
const Txt=({x,y,children,size=42,color=C.ink,anchor='start',weight=400}:{x:number;y:number;children:React.ReactNode;size?:number;color?:string;anchor?:'start'|'middle'|'end';weight?:number})=><text x={x} y={y} fill={color} fontSize={size} textAnchor={anchor} fontWeight={weight} fontFamily="Microsoft YaHei, sans-serif">{children}</text>;
const Link=({x1,y1,x2,y2,color=C.line,width=3}:{x1:number;y1:number;x2:number;y2:number;color?:string;width?:number})=><line x1={x1} y1={y1} x2={x2} y2={y2} stroke={color} strokeWidth={width}/>;

const Backdrop=()=>{
  const frame=useCurrentFrame();
  return <AbsoluteFill style={{backgroundColor:'#091321'}}>
    <svg width="1920" height="1080" style={{position:'absolute',opacity:.34}}>
      <defs><radialGradient id="glow"><stop stopColor="#164967" stopOpacity=".55"/><stop offset="1" stopColor="#091321" stopOpacity="0"/></radialGradient></defs>
      <ellipse cx={1480} cy={460} rx={760} ry={650} fill="url(#glow)"/>
      {Array.from({length:25},(_,i)=><line key={'v'+i} x1={i*80} y1="0" x2={i*80} y2="1080" stroke={C.line} strokeWidth=".6"/>)}
      {Array.from({length:15},(_,i)=><line key={'h'+i} x1="0" y1={i*80} x2="1920" y2={i*80} stroke={C.line} strokeWidth=".6"/>)}
      <line x1={frame/4500*1920} y1="0" x2={frame/4500*1920} y2="1080" stroke={C.cyan} strokeOpacity=".2" strokeWidth="2"/>
    </svg>
    <div style={{position:'absolute',left:100,top:55,color:'#9AB0C7',fontSize:26,letterSpacing:5,fontFamily:'Microsoft YaHei'}}>VENTURELENS / PROJECT FILM</div>
    <div style={{position:'absolute',left:100,right:100,bottom:38,height:2,backgroundColor:'#25435D'}}><div style={{height:2,width:`${(frame+1)/4500*100}%`,backgroundColor:'#49E3DB'}}/></div>
  </AbsoluteFill>;
};

// Financial graphics are intentionally data-driven; titles, captions and scene timing are editable.
const Graphic=({kind}:{kind:Kind})=>{
  const f=useCurrentFrame();
  const reveal=interpolate(f,[8,48],[0,1],{extrapolateLeft:'clamp',extrapolateRight:'clamp'});
  const svg=(child:React.ReactNode)=><svg width="1720" height="600" viewBox="0 0 1720 600" style={{overflow:'visible'}}>{child}</svg>;
  switch(kind){
    case 'opening':return svg(<>
      <g transform={`translate(1295,290) rotate(${f*.12})`}>
        {[170,225,270].map((r,i)=><circle key={r} r={r} fill="none" stroke={i===0?C.cyan:C.line} strokeWidth={i===0?3:2}/>)}
        {[20,125,240].map(a=><circle key={a} cx={225*Math.cos(a*Math.PI/180)} cy={225*Math.sin(a*Math.PI/180)} r="10" fill={C.cyan}/>)}
      </g>
      <Txt x={0} y={280} size={126} weight={700}>VentureLens</Txt>
      <Txt x={8} y={375} size={42} color={C.cyan}>经营事实 / 统计模型 / 可视化原型</Txt>
      <Txt x={1295} y={320} size={88} anchor="middle">V / L</Txt>
    </>);
    case 'inspiration':return svg(<>
      <Txt x={70} y={195} size={82} weight={700}>“这家公司</Txt><Txt x={70} y={305} size={82} weight={700}>经营得怎么样？”</Txt>
      <Link x1={820} y1={80} x2={820} y2={500}/>
      {['收入','赚亏','可追溯的证据'].map((v,i)=><g key={v} opacity={interpolate(f,[15+i*12,35+i*12],[0,1],{extrapolateLeft:'clamp',extrapolateRight:'clamp'})}><circle cx={945} cy={145+i*145} r="11" fill={C.cyan}/><Txt x={1000} y={165+i*145} size={66} color={C.cyan}>{v}</Txt></g>)}
    </>);
    case 'questions':return svg(<>
      <circle cx="420" cy="260" r="210" fill="none" stroke={C.cyan} strokeWidth="3"/><circle cx="1290" cy="260" r="210" fill="none" stroke={C.blue} strokeWidth="3"/>
      <Txt x={420} y={240} size={72} anchor="middle">下一年营收</Txt><Txt x={420} y={335} size={48} color={C.cyan} anchor="middle">有多少？</Txt>
      <Txt x={1290} y={240} size={72} anchor="middle">下一年盈利</Txt><Txt x={1290} y={335} size={48} color={C.blue} anchor="middle">可能性多大？</Txt>
      <Link x1={680} y1={260} x2={1030} y2={260}/>
    </>);
    case 'process':return svg(<>
      <Link x1={110} y1={240} x2={1610} y2={240} width={5}/>
      {['问题','收集','清洗探索','建模','评估优化','应用'].map((v,i)=><g key={v} opacity={interpolate(f,[8+i*9,24+i*9],[.15,1],{extrapolateLeft:'clamp',extrapolateRight:'clamp'})}><circle cx={110+i*300} cy={240} r="20" fill={i%2?C.blue:C.cyan}/><Txt x={110+i*300} y={350} size={44} anchor="middle">{v}</Txt><Txt x={110+i*300} y={170} size={32} color={C.muted} anchor="middle">0{i+1}</Txt></g>)}
      <Txt x={860} y={500} size={44} color={C.muted} anchor="middle">原始记录 → 冻结数据 → 模型产物 → 中文网页</Txt>
    </>);
    case 'source':return svg(<>
      {[[`${facts.download_quarters}`,'下载季度'],[facts.companies.toLocaleString(),'独立企业'],[facts.company_years.toLocaleString(),'有效公司财年']].map(([n,label],i)=><g key={label}><Txt x={100+i*575} y={280} size={118} color={C.cyan} weight={700}>{n}</Txt><Txt x={100+i*575} y={385} size={44}>{label}</Txt></g>)}
      <Txt x={860} y={505} size={36} color={C.muted} anchor="middle">2019Q1—2026Q3 官方ZIP / 提交数据 6.47 MB</Txt>
    </>);
    case 'flow':return svg(<>
      {[[32567,'原始申报'],[4971,'有效公司财年'],[4350,'0–10年初创样本']].map(([n,label],i)=><g key={label}><Txt x={100+i*575} y={280} size={100} color={i===0?C.muted:C.cyan} weight={700}>{Number(n).toLocaleString()}</Txt><Txt x={100+i*575} y={390} size={39}>{label}</Txt>{i<2&&<Txt x={540+i*575} y={280} size={65} color={C.line}>→</Txt>}</g>)}
      <Txt x={860} y={505} size={38} color={C.muted} anchor="middle">一对一合并 / 年报筛选 / 版本审计 / 财年去重</Txt>
    </>);
    case 'quality':return svg(<>
      {[[C.blue,'0','真实零值保留'],[C.orange,'−','亏损原值保留'],[C.muted,'?','缺失记录原因']].map(([col,v,label],i)=><g key={label}><circle cx={280+i*575} cy="240" r="155" fill="none" stroke={col} strokeWidth="3"/><Txt x={280+i*575} y={280} size={118} anchor="middle" color={col}>{v}</Txt><Txt x={280+i*575} y={485} size={40} anchor="middle">{label}</Txt></g>)}
    </>);
    case 'metrics':return svg(<>
      {['年营收','净利润','营收同比','总资产'].map((v,i)=><g key={v}><circle cx={300+(i%2)*850} cy={155+Math.floor(i/2)*290} r="20" fill={i===1?C.blue:C.cyan}/><Txt x={355+(i%2)*850} y={180+Math.floor(i/2)*290} size={70} weight={700}>{v}</Txt></g>)}
    </>);
    case 'eda':return svg(<>
      {Array.from({length:facts.eda_2025.n},(_,i)=><circle key={i} cx={35+(i%25)*32} cy={35+Math.floor(i/25)*29} r="7" fill={i<facts.eda_2025.profitable?C.cyan:C.line} opacity={reveal}/>)}
      <Txt x={990} y={240} size={128} color={C.cyan} weight={700}>{(facts.eda_2025.profitable/facts.eda_2025.profit_valid*100).toFixed(1)}%</Txt>
      <Txt x={1000} y={340} size={44}>65 / 457 家实现盈利</Txt><Txt x={1000} y={450} size={38} color={C.muted}>2025财年 · 成立0–10年</Txt>
    </>);
    case 'time':return svg(<>
      <Link x1={100} y1={230} x2={1600} y2={230} color={C.blue} width={5}/>
      {[[facts.prediction_example.filing_date,'基线年报披露'],[facts.prediction_example.label_period,'下一财年期末'],[facts.prediction_example.label_date,'结果首次披露']].map(([date,label],i)=><g key={label}><circle cx={180+i*680} cy="230" r="21" fill={C.cyan}/><Txt x={180+i*680} y={135} size={43} anchor="middle">{label}</Txt><Txt x={180+i*680} y={360} size={42} color={C.cyan} anchor="middle">{String(date).slice(0,10)}</Txt></g>)}
    </>);
    case 'split':return svg(<>
      {[[434,435,'训练集','学习规律'],[211,211,'验证集','选择设置'],[226,226,'测试集','最终评估']].map(([a,b,label,job],i)=><g key={label}><rect x={30+i*580} y="65" width="510" height="400" fill="#10243A"/><Txt x={70+i*580} y={165} size={58} color={C.cyan} weight={700}>{label}</Txt><Txt x={70+i*580} y={285} size={70} weight={700}>{a} / {b}</Txt><Txt x={70+i*580} y={400} size={38} color={C.muted}>{job}</Txt></g>)}
      <Txt x={860} y={550} size={34} color={C.muted} anchor="middle">数量依次为回归 / 分类；测试集来自219家企业</Txt>
    </>);
    case 'models':return svg(<>
      {['本期营收','本期资产','本期盈利状态'].map((t,i)=><g key={t}><Txt x={30} y={125+i*175} size={50}>{t}</Txt><Link x1={440} y1={105+i*175} x2={740} y2={280} color={C.line}/></g>)}
      <Link x1={740} y1={280} x2={950} y2={150} color={C.cyan}/><Link x1={740} y1={280} x2={950} y2={420} color={C.blue}/>
      <Txt x={1010} y={165} size={66} color={C.cyan} weight={700}>多元线性回归</Txt><Txt x={1010} y={250} size={42}>估计下一年营收</Txt>
      <Txt x={1010} y={435} size={66} color={C.blue} weight={700}>逻辑回归</Txt><Txt x={1010} y={520} size={42}>估计下一年盈利概率</Txt>
    </>);
    case 'ols':return svg(<>
      <Txt x={100} y={275} size={148} color={C.cyan} weight={700}>0.772</Txt><Txt x={110} y={380} size={42}>本期营收的变换尺度系数</Txt>
      <Link x1={850} y1={250} x2={1570} y2={250} color={C.blue} width={5}/><circle cx="1224" cy="250" r="20" fill={C.cyan}/>
      <Link x1={850} y1={230} x2={850} y2={270} color={C.blue}/><Link x1={1570} y1={230} x2={1570} y2={270} color={C.blue}/>
      <Txt x={850} y={350} size={42}>0.694</Txt><Txt x={1570} y={350} size={42} anchor="end">0.849</Txt>
      <Txt x={1210} y={460} size={42} color={C.muted} anchor="middle">95% 置信区间</Txt>
    </>);
    case 'logit':return svg(<>
      <Txt x={60} y={275} size={152} color={C.cyan} weight={700}>{facts.profitable_raw_or.odds_ratio.toFixed(2)}</Txt><Txt x={70} y={380} size={45}>条件优势比 OR</Txt>
      <Txt x={820} y={190} size={56}>本期亏损或盈亏平衡</Txt><Txt x={820} y={295} size={82} color={C.blue}>0 → 1</Txt><Txt x={820} y={395} size={56}>本期盈利</Txt>
      <Txt x={820} y={500} size={38} color={C.muted}>95% CI：2.23–9.33 / 控制营收与资产</Txt>
    </>);
    case 'regression':return svg(<>
      {[[metric('regression','usd_mae','baseline')/10000,'沿用本期营收',C.muted],[metric('regression','usd_mae')/10000,'多元线性回归',C.blue]].map(([v,label,col],i)=><g key={label}><Txt x={0} y={160+i*210} size={42}>{label}</Txt><rect x="420" y={105+i*210} width={Number(v)*7*reveal} height="70" fill={String(col)}/><Txt x={460+Number(v)*7} y={160+i*210} size={54} color={String(col)}>{Number(v).toFixed(1)}</Txt></g>)}
      <Txt x={420} y={520} size={38} color={C.muted}>平均绝对误差 / 万美元 / 越小越好</Txt>
    </>);
    case 'classification':return svg(<>
      {Array.from({length:31},(_,i)=><circle key={i} cx={75+(i%8)*85} cy={90+Math.floor(i/8)*110} r="23" fill={i<12?C.cyan:C.line}/>)}
      <Txt x={930} y={235} size={135} color={C.cyan} weight={700}>12 / 31</Txt><Txt x={940} y={335} size={44}>正确识别的盈利记录</Txt><Txt x={940} y={455} size={40} color={C.muted}>测试 ROC-AUC：{metric('classification','roc_auc').toFixed(3)}</Txt>
      <Txt x={75} y={555} size={34} color={C.muted}>验证集确定阈值 0.20 · 测试集226条</Txt>
    </>);
    case 'optimization':return svg(<>
      <Txt x={100} y={230} size={126} color={C.muted}>5</Txt><Txt x={400} y={230} size={105} color={C.line}>→</Txt><Txt x={650} y={230} size={126} color={C.cyan}>3</Txt>
      <Txt x={100} y={340} size={42}>特征数量</Txt>
      <Txt x={1000} y={200} size={44}>盈利 ROC-AUC</Txt><Txt x={1000} y={320} size={68} color={C.cyan}>0.543 → 0.665</Txt>
      <Txt x={1000} y={440} size={36} color={C.muted}>共同测试220条 / 214家企业</Txt>
      <Txt x={100} y={530} size={38} color={C.muted}>同时调整特征组成与样本覆盖，记录方案变化。</Txt>
    </>);
    case 'application':{
      const h=facts.company_history;const max=Math.max(...h.map(r=>r.revenue_usd));
      const points=h.map((r,i)=>`${620+i*120},${440-r.revenue_usd/max*330}`).join(' ');
      return <div style={{position:'relative',height:600}}>
        <CanvasImage src={staticFile('ui_company.jpg')} style={{position:'absolute',left:65,top:0,width:300,height:573,objectFit:'contain',borderRadius:12}}/>
        {svg(<><Txt x={620} y={50} size={46} color={C.cyan}>GoSun · 实际营收趋势</Txt>
          <Link x1={600} y1={440} x2={1560} y2={440}/><polyline points={points} fill="none" stroke={C.blue} strokeWidth="7" strokeDasharray="2500" strokeDashoffset={2500*(1-reveal)}/>
          {h.map((r,i)=><g key={r.period_end}><circle cx={620+i*120} cy={440-r.revenue_usd/max*330} r="7" fill={C.blue}/><Txt x={620+i*120} y={490} size={26} anchor="middle">{r.fiscal_year}</Txt></g>)}
          <Txt x={620} y={575} size={36}>2025实际：$98.8万</Txt><Txt x={1130} y={575} size={36} color={C.cyan}>2026估计：$93.9万</Txt>
        </>)}
      </div>;
    }
    case 'reproducibility':return svg(<>
      <Txt x={85} y={210} size={96} color={C.cyan} weight={700}>Docker + uv</Txt><Txt x={90} y={330} size={43}>启动容器，浏览网页</Txt>
      <Txt x={1060} y={210} size={115} color={C.blue} weight={700}>51</Txt><Txt x={1060} y={320} size={42}>项完整测试通过</Txt>
      <Link x1={90} y1={430} x2={1600} y2={430}/><Txt x={90} y={525} size={36} color={C.muted}>本地Git记录 / 数据溯源 / 冻结参数 / 复现脚本</Txt>
    </>);
    case 'ending':return svg(<>
      <Txt x={70} y={210} size={94} color={C.cyan} weight={700}>先展示事实</Txt><Txt x={70} y={350} size={94} weight={700}>再检验模型</Txt>
      <Txt x={1050} y={180} size={40} color={C.muted}>继续完善</Txt><Txt x={1050} y={270} size={48}>披露覆盖</Txt><Txt x={1050} y={360} size={48}>币种核验</Txt><Txt x={1050} y={450} size={48}>新企业独立测试</Txt>
      <Txt x={75} y={555} size={30} color={C.muted}>AI协助实现与设计；统计结果来自项目真实计算。</Txt>
    </>);
  }
};

type SceneProps={title:string;subtitle:string;kind:Kind;step:number};
const SceneInner=({title,subtitle,kind,step}:SceneProps)=>{
  const frame=useCurrentFrame();const {durationInFrames}=useVideoConfig();
  return <div style={{position:'absolute',inset:0,fontFamily:'Microsoft YaHei, sans-serif',color:'#EAF4FF',opacity:interpolate(frame,[0,12,durationInFrames-10,durationInFrames-1],[0,1,1,0],{extrapolateLeft:'clamp',extrapolateRight:'clamp'})}}>
    <div style={{position:'absolute',right:100,top:55,fontSize:26,color:'#49E3DB',letterSpacing:3}}>{String(step).padStart(2,'0')} / 20</div>
    <div style={{position:'absolute',left:100,right:100,top:135,fontSize:70,lineHeight:1.25,fontWeight:700}}>{title}</div>
    <div style={{position:'absolute',left:100,top:285,width:1720,height:600}}><Graphic kind={kind}/></div>
    <div style={{position:'absolute',left:100,right:100,bottom:105,fontSize:42,lineHeight:1.45,color:'#9AB0C7',whiteSpace:'pre-line'}}>{subtitle}</div>
  </div>;
};
const Scene=Interactive.create({Component:SceneInner,layout:'absolute-fill',schema:{
  title:{type:'string',default:'',description:'画面标题'},subtitle:{type:'string',default:'',description:'精简字幕'},
  step:{type:'number',default:1,description:'段落编号',integer:true,min:1,max:20,hiddenFromList:false},
  kind:{type:'enum',default:'opening',description:'数据图形',variants:Object.fromEntries(['opening','inspiration','questions','process','source','flow','quality','metrics','eda','time','split','models','ols','logit','regression','classification','optimization','application','reproducibility','ending'].map(k=>[k,{}]))}
}});

export const VentureLensVideo=()=>{
  const {fps}=useVideoConfig();
  return <>
    <Backdrop/>
    <Track name="项目流程与字幕">
      <Scene name="开场" from={0 * fps} durationInFrames={7.5 * fps} step={1} kind="opening" title="从公开年报，读懂年轻企业" subtitle="VentureLens · 统计分析与建模期末项目"/>
      <Scene name="选题灵感" from={7.5 * fps} durationInFrames={7.5 * fps} step={2} kind="inspiration" title="灵感：让经营判断有据可查" subtitle="从收入、赚亏和公开证据，理解企业经营。"/>
      <Scene name="研究问题" from={15 * fps} durationInFrames={7.5 * fps} step={3} kind="questions" title="两个问题，连接两类统计模型" subtitle="先读懂已披露的经营情况，再检验后续年度。"/>
      <Scene name="项目流程" from={22.5 * fps} durationInFrames={7.5 * fps} step={4} kind="process" title="沿着课程流程，完成分析与应用" subtitle="数据收集、探索、预处理、建模、评估优化与原型。"/>
      <Scene name="真实来源" from={30 * fps} durationInFrames={7.5 * fps} step={5} kind="source" title="数据来自 SEC 众筹企业年度披露" subtitle="下载31个季度；一条公司财年记录对应企业的一年。"/>
      <Scene name="清洗审计" from={37.5 * fps} durationInFrames={7.5 * fps} step={6} kind="flow" title="从原始申报，整理成可追溯样本" subtitle="保留原值与来源；历史展示和预测使用各自的版本视图。"/>
      <Scene name="质量处理" from={45 * fps} durationInFrames={7.5 * fps} step={7} kind="quality" title="零收入、亏损与缺失，分别处理" subtitle="保留真实零值和负利润，逐项记录缺失与异常原因。"/>
      <Scene name="四项指标" from={52.5 * fps} durationInFrames={7.5 * fps} step={8} kind="metrics" title="界面聚焦四个容易理解的指标" subtitle="先看收入、赚亏、变化与规模，详细分析放进报告。"/>
      <Scene name="数据探索" from={60 * fps} durationInFrames={7.5 * fps} step={9} kind="eda" title="2025年，盈利企业占少数" subtitle="成立0–10年的457家披露企业中，65家净利润为正。"/>
      <Scene name="预测时点" from={67.5 * fps} durationInFrames={7.5 * fps} step={10} kind="time" title="预测从当时已经披露的信息出发" subtitle="下一财年期末须晚于基线披露；未来年报只提供结果标签。"/>
      <Scene name="数据划分" from={75 * fps} durationInFrames={7.5 * fps} step={11} kind="split" title="训练、验证、测试，各有明确用途" subtitle="按披露时间划分；训练与测试共有27家企业的不同年度。"/>
      <Scene name="两个模型" from={82.5 * fps} durationInFrames={7.5 * fps} step={12} kind="models" title="三项共同输入，保留两类模型" subtitle="营收和资产取log(1+x)，盈利状态保留为0或1。"/>
      <Scene name="回归解释" from={90 * fps} durationInFrames={7.5 * fps} step={13} kind="ols" title="本期营收与后续营收呈正关联" subtitle="OLS解释下一年log(1+营收)，控制本期资产与盈利状态。"/>
      <Scene name="分类解释" from={97.5 * fps} durationInFrames={7.5 * fps} step={14} kind="logit" title="本期盈利，与后续盈利呈正关联" subtitle="条件优势比用于解释关联；盈利概率由完整模型计算。"/>
      <Scene name="回归测试" from={105 * fps} durationInFrames={7.5 * fps} step={15} kind="regression" title="测试集上，简单对照的营收误差更小" subtitle="同一批226条记录上，多元线性回归的美元误差更大。"/>
      <Scene name="分类测试" from={112.5 * fps} durationInFrames={7.5 * fps} step={16} kind="classification" title="31条盈利记录，模型识别出12条" subtitle="概率误差低于常数基准；阈值判断与本期状态规则一致。"/>
      <Scene name="方案优化" from={120 * fps} durationInFrames={7.5 * fps} step={17} kind="optimization" title="精简后，在共同测试记录上重新比较" subtitle="5项输入改为3项；新旧方案的表现和样本口径一并保留。"/>
      <Scene name="原型应用" from={127.5 * fps} durationInFrames={7.5 * fps} step={18} kind="application" title="在网页中，先看实际披露，再看模型估计" subtitle="真实GoSun年报示例；2026年数字为模型条件估计。"/>
      <Scene name="工程复现" from={135 * fps} durationInFrames={7.5 * fps} step={19} kind="reproducibility" title="让项目能够复现，也便于继续修改" subtitle="数据、代码、参数和本地提交记录，共同支撑项目过程。"/>
      <Scene name="结尾" from={142.5 * fps} durationInFrames={7.5 * fps} step={20} kind="ending" title="让经营判断，回到事实与证据" subtitle="众筹披露样本 · 名义美元 · 数据冻结于2026-12-02"/>
    </Track>
    <Track name="原创配乐"><Audio name="Evidence in Motion" src={staticFile('venturelens_music.mp3')} durationInFrames={150 * fps}/></Track>
  </>;
};
