const {chromium}=require('playwright'), fs=require('fs'),path=require('path'),url=require('url')
;(async()=>{const b=await chromium.launch({channel:'chrome',headless:true,args:['--mute-audio','--autoplay-policy=no-user-gesture-required']});try{
const page=await b.newPage()
await page.goto(url.pathToFileURL(path.resolve('../VentureLens_Video_Abstract.mp4')).href,{waitUntil:'domcontentloaded'})
let report=await page.evaluate(async()=>{
const v=document.querySelector('video');v.pause();v.currentTime=0;v.playbackRate=3
let samples=[],next=0
v.ontimeupdate=()=>{if(v.currentTime>=next){samples.push(+v.currentTime.toFixed(2));next+=5}}
return await new Promise((resolve,reject)=>{v.onended=()=>resolve({ended:v.ended,width:v.videoWidth,height:v.videoHeight,time:v.currentTime,rate:v.playbackRate,samples});v.onerror=()=>reject(v.error.message);v.play().catch(reject)})
});fs.writeFileSync('playback.json',JSON.stringify(report));console.log(report.ended,report.time)
}finally{await b.close()}})()
