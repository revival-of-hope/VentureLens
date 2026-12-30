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
const click=async(t)=>{await txt(t).click();await delay(1500)}
const spin=async(n)=>{let el=chart.first();await el.evaluate(e=>e.scrollIntoView({block:'center'}));await delay(800)
let box=await el.boundingBox(),x=box.x+box.width*.48,y=box.y+box.height*.51
await p.mouse.move(x,y);await p.mouse.down()
for(let i=0;i<40;i++){await p.mouse.move(x+4*i,y-i*1.4);await delay(55);await p.screenshot({path:'ui/'+n+i+'.jpg',quality:93})}
await p.mouse.up();await delay(800);await snap(n+'end',null)}
await delay(2200);const el=chart.first();let a=await el.boundingBox()
outer:for(let i=0;i<5;i++)for(let j=0;j<6;j++){
await p.mouse.move(a.x+a.width*(.44+.03*j),a.y+a.height*(.45+i*.045));await delay(270)
if(await el.locator('.hovertext').count()){await snap('hover',null);break outer}}
let r=await p.goto('https://www.sec.gov/data-research/sec-markets-data/crowdfunding-offerings-data-sets',{waitUntil:'domcontentloaded',timeout:20000})
if(r.ok() && (await p.title()).includes('Crowdfunding')){await delay(1800);await p.screenshot({path:'ui/sec.png'})}
}finally{await b.close()}
})()
