const {chromium}=require('playwright'),fs=require('fs')
;(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true,args:['--no-proxy-server','--enable-unsafe-swiftshader','--use-angle=swiftshader']})
try{
const p=await b.newPage({viewport:{width:1920,height:1080},locale:'zh-CN'}),delay=n=>p.waitForTimeout(n),chart=p.locator('.js-plotly-plot'),txt=t=>p.getByText(t,{exact:true}).first()
p.setDefaultTimeout(9000)
fs.mkdirSync('ui',{recursive:true})
await p.goto('http://127.0.0.1:8539/')
await chart.first().waitFor({timeout:35000})
const snap=async(n,at)=>{if(at===undefined)await p.locator('[data-testid=stMain]').evaluate(e=>e.scrollTo(0,0));else if(at!==null)await (typeof at==='string'?txt(at):chart.nth(at)).evaluate(e=>e.scrollIntoView({block:'center'})).catch(()=>{})
await delay(650);if(await p.locator('[data-testid=stException]').count())throw Error(await p.locator('[data-testid=stException]').innerText())
await p.screenshot({path:'ui/'+n+'.png'});console.log(n)}
const click=async(t)=>{await txt(t).click();await delay(3550)}
const spin=async(n)=>{let el=chart.first();await el.evaluate(e=>e.scrollIntoView({block:'center'}));await delay(800)
let box=await el.boundingBox(),x=box.x+box.width*.48,y=box.y+box.height*.51
await p.mouse.move(x,y);await p.mouse.down()
for(let i=0;i<40;i++){await p.mouse.move(x+4*i,y-i*1.4);await delay(55);await p.screenshot({path:'ui/'+n+i+'.jpg',quality:93})}
await p.mouse.up();await delay(800);await snap(n+'end',null)}
await click('统计建模');await delay(4500);await click('Logistic 概率曲面');await delay(3200);await snap('logit');await click('二维投影');await snap('proj');await click('模型实验室');await snap('lab');const ni=p.locator('input[type=number]').last()
await ni.fill('100000');await snap('edit',null);await ni.press('Enter');await delay(1400);await snap('scenario');await click('盈利分类');await snap('points',0);await click('恢复企业原始数据');await snap('restore')
await click('特征工程');await snap('feat');await snap('hist',0)
await click('模型评估');await snap('eval');await click('模型诊断');await snap('diag');await snap('err',-1);await click('精简对照');await snap('compare');await click('基准对照');await click('盈利判断');await snap('matrix');await click('模型诊断');await snap('roc')
}finally{await b.close()}
})()

