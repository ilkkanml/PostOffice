// Export the approved A illustration layers from the repository root. No prices or
// state baked in. Use a fresh scratch path for each run and an empty destination.
// node render.cjs --mastery uses sharp to export only the new skill in memory.
const fs=require('fs'),cp=require('child_process'),url=require('url'),path=require('path')
const source=fs.readFileSync('production/ui/defter-konseptleri/index.html','utf8').split('<script>')[1]
const tmp=process.argv[2]
const onlyLine=process.argv.includes('--line')
const items=JSON.parse(fs.readFileSync(path.join(__dirname,'../../Content/Python/CampaignData.json'),'utf8')).tiers
const chapters=[0,items.findIndex(([id])=>id==='bag'),items.findIndex(([id])=>id==='press'),items.length]
if(chapters.some((v,i)=>i && v<=chapters[i-1]))throw Error('Check the notebook chapter boundaries')
const lineArt=`
 if(id==='autoPrint'){
   p+=r(-82,-51,164,106,6,shade)+r(-74,-43,148,90,3,h)
   p+=r(-62,-32,124,35,2,shade)+r(-63,13,126,25,2,shade)
   p+=times(4,i=>o(-50+33*i,-15,5,1.2,i===0?rust:h))
   p+=r(-28,20,56,9,1,h)+r(-72,55,18,10,2,h)+r(54,55,18,10,2,h)
   const card=r(-34,-35,68,70,1,shade)+r(-27,-28,54,56,0,h)
      +horn(0,-5,.48,c)+times(3,i=>L(-19,13+i*4,19,13+i*4,c,1.2))
      +times(2,i=>times(7,j=>o(-30+j*10,i?35:-35,2,1,shade)))
   p+=G(-36,-57,card,.84,-11)+G(19,-65,card,.84,6)
   p+=G(72,32,card,.78,15)+G(82,54,postmark(0,0,.45,rust))
 }else if(id==='mastery'){
   const coin=(x,y)=>G(x,y,d('M-33 0V9C-33 24 33 24 33 9V0Z',1.9,shade)
     +times(12,j=>{const u=-30+j*5.5,v=11*Math.sqrt(1-(u/33)**2);return L(u,v,u,v+8,c,1,.7)})
     +d('M-33 0a33 11 0 1 0 66 0a33 11 0 1 0 -66 0Z',1.8,shade)
     +d('M-26 0a26 7 0 1 0 52 0a26 7 0 1 0 -52 0Z',1.1)+horn(0,0,.23,c))
   const slip=d('M-58 -83H58V78'+times(10,()=> 'l-5.8 -6 -5.8 6')+'Z',2.4,shade)
     +horn(0,-60,.55,c)+d('M-47 -41H47M-47 -37H47M-47 15H47M-47 19H47',1.3)
     +times(4,j=>L(-45,-26+j*10,-10+j%2*18,-26+j*10,c,2)+L(21,-26+j*10,44,-26+j*10,c,2))
     +postmark(-11,43,.38,rust)
   p+=G(-16,-13,slip,1,10)
   let print=d('M-40 -50H40V50H-40Z',2,shade)+r(-33,-43,66,86,0,h,1.6)
     +r(-28,-38,56,76,0,shade,1.2)+o(0,0,22,1.8)+horn(0,0,.5,c)
     +times(3,j=>L(-19,27+3*j,19,27+3*j,c,1)+L(-19,-27-3*j,19,-27-3*j,c,1))
   print+=times(2,i=>times(8,j=>o(-35+10*j,i?50:-50,2.6,1.1,shade))+times(10,j=>o(i?40:-40,-45+10*j,2.6,1.1,shade)))
   p+=G(-83,10,print,.95,-14)
   p+=times(9,j=>coin(79+j%3-1,49-j*10))+times(4,j=>coin(22-j%2,62-j*10))
   p+=G(92,49,o(0,0,32,2.4,h)+o(0,0,28,1.8,shade)+o(0,0,24,1.2)+M(0,12,'P',36,c,serif,700),1,14)
 }else if(id==='heater'){
   p+=r(-62,-71,124,125,5,shade)+r(-57,-67,114,36,3,h)
   p+=r(-51,-15,102,28,3,h)+r(-53,-12,106,17,1,shade)
   p+=env(-8,-5,.42,0)+r(-72,7,144,9,1,shade)
   p+=o(32,-49,10,2,shade)+d('M32 -49l5 -5')+o(-44,-49,5,1,rust)
   p+=times(4,i=>L(-46,27+i*5,17,27+i*5,c,1.8))
   p+=times(2,i=>r(-53+91*i,54,16,24,1,h))
   p+=times(3,i=>G(-22+i*22,-80,P('M0 0C12 -11 -11 -16 1 -28',rust,2)))
 }else if(id==='basket'){
   p+=d('M-103 -14L-78 -54H78L103 -14Z',2,h)
   p+=env(-12,-39,.75,-23)+env(15,-35,.72,18)+env(-8,-20,.8,-5)
   p+=d('M-101 -13H101L82 71H-82Z',2,shade)
   p+=times(11,i=>L(-90+i*18,-10,-74+i*14.8,70,c,1.4))+times(5,i=>L(-98+3*i,2+14*i,98-3*i,2+14*i,c,1.5))
   p+=r(-106,-20,212,10,3,h)+r(-85,69,170,8,1,h)+r(-36,9,72,39,2,shade)+env(0,29,.28)
 }else `
const script=source.slice(0,source.indexOf('function openBook'))
 .replace("if(id==='bag'){",lineArt+"if(id==='bag'){")
 .replace(/const data=.*\n/,'const data='+JSON.stringify(items)+'\n')
 .replace('bounds=[0,5,9,22]','bounds='+JSON.stringify(chapters))
const binding=source.slice(source.indexOf('function openBook'),source.indexOf(' left+=tabs.map'))
const article=source.slice(source.indexOf(' let right=M(810'),source.indexOf(' if(!home){',source.indexOf(' let right=M(810')))
if(!binding.includes('pagePath') || !article.includes('picture('))throw Error('Review updated SVG')
const exportLayers=`
 left+=tabs.map((t,i)=>M(117+i*153,164,t,20,ink,sans,600)).join('')
 left+=times(5,j=>L(87,279+j*59,485,279+j*59,ink,.75,.42))
 left+=stamp(114,563,.58)+postmark(179,564,.56,green)+G(0,0,T(370,566,'G. Kaya',29,'#493a27',hand,400),1,-2)
 const right=L(594,451,1026,451,green,1.1,.7)+L(594,520,1026,520,green,1.1,.7)
 return G(260,117,depth(sheets)+left+right)
}
function art(){
 const a=selected(),home=page==='home'
 ${article}
 return right
}
const images={}
async function paint(key,box,s,k=1.5){
 const c=document.createElement('canvas'),a=new Image()
 c.width=Math.round(box[2]*k);c.height=Math.round(box[3]*k)
 a.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="'+c.width+'" height="'+c.height+'" viewBox="'+box.join(' ')+'">'+defs+s+'</svg>')
 await a.decode();c.getContext('2d').drawImage(a,0,0)
 images[key]=c.toDataURL().split(',')[1]
}
async function run(){
 if(${onlyLine}){
   category=2;page='list'
   for(index=0;index<data.length;index++)if(['heater','basket'].includes(data[index][0]))
     await paint(data[index][0],[555,10,510,440],art())
   document.body.textContent=JSON.stringify(images)
   return
 }
 await paint('Binding',[0,0,1600,900],openBook(),1.2)
 await paint('Marker',[10,-30,490,60],P('M40 -18Q211 -29 461 -21L454 10Q260 15 39 19Z','none',0,'#bf8c3a',.3)+P('M22 -9L35 0L22 8L26 0Z',rust,1,rust)+P('M419 12Q445 16 488 11',rust,1.7))
 await paint('hover',[0,0,150,48],R(2,1,146,46,'#a6712f',4,.17)+L(8,45,142,45,rust,1.7))
 await paint('Seal',[0,0,244,104],postmark(122,52,.86))
 await paint('Button',[-82,-30,164,60],R(-80,-28,160,56,'none',2,1,'stroke="'+rust+'" stroke-width="2.5"')+R(-75,-23,150,46,'none',1,1,'stroke="'+rust+'"'))
 await paint('Paper',[0,0,2,2],R(0,0,2,2,'white'))
 for(category=0;category<3;category++){
   index=bounds[category];page='home'
   await paint(roman[category],[555,10,510,440],art())
   page='list'
   for(;index<bounds[category+1];index++)await paint(data[index][0],[555,10,510,440],art())
 }
 document.body.textContent=JSON.stringify(images)
}
run().catch(e=>document.body.textContent='ERROR '+String(e))
`
if(tmp==='--mastery'||tmp==='--autoPrint'){
 const key=tmp.slice(2)
 const index=items.findIndex(([id])=>id===key)
 const category=key==='autoPrint'?2:0
 if(index<chapters[category] || index>=chapters[category+1])throw Error('Incorrect chapter for '+key)
 const sourceArt=script+binding+exportLayers.split('const images={}')[0]
 const svg=require('node:vm').runInNewContext(sourceArt+
   '\ncategory='+category+';index='+index+';page="list";defs+art()',{URLSearchParams,location:{search:''}})
 const doc='<svg xmlns="http://www.w3.org/2000/svg" width="765" height="660" viewBox="555 10 510 440">'+svg+'</svg>'
 require('sharp')(Buffer.from(doc)).png().toBuffer().then(png=>{
   fs.writeFileSync(path.join(__dirname,key+'.png'),png,{flag:'wx'})
   console.log(key)
 })
 return
}
fs.writeFileSync(tmp,'<body><script>'+script+binding+exportLayers+'</script>',{flag:'wx'})
const r=cp.spawnSync('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless','--disable-gpu','--disable-background-networking','--no-first-run','--user-data-dir='+path.resolve('.codex-tmp/tmp/book-a-profile'),'--virtual-time-budget=20000','--dump-dom',url.pathToFileURL(tmp).href],{windowsHide:true,encoding:'utf8',maxBuffer:50*1024*1024,timeout:90000})
if(!r.stdout.includes('<body>{'))throw Error(r.stdout.slice(0,220))
const results=JSON.parse(r.stdout.split('<body>')[1].split('</body>')[0])
for(const [key,val] of Object.entries(results)){
 fs.writeFileSync(path.join(__dirname,key+'.png'),Buffer.from(val,'base64'),{flag:'wx'})
}
console.log(Object.keys(results).join(' '))
