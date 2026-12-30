// Export C's original vectors as independent UMG layers. Run from the project
// root with a new scratch HTML filename and an empty output directory.
const fs=require('fs'),cp=require('child_process'),url=require('url'),path=require('path')
const source=fs.readFileSync('production/ui/vardiya-konseptleri/index.html','utf8').split('<script>')[1]
const tmp=process.argv[2]
const frameOnly=process.argv.includes('--tab-frame')
const script=source.slice(0,source.indexOf('function slip()'))
 .replace(/\[\['↑ ↓','Seç'.*?\]\]/,"[['E','Aç',83],['Sol tık','Seç',145],['Sağ tık','Geri',150],['Tab','Kapat',146],['F','Fener',99]]")
const frame=source.slice(source.indexOf('function night()'),source.indexOf('const menu='))
 .replace("+T(302,160,'01',53,bronze,serif,400)","")
 .replace("+E(568,205,'5 P',28,ivory,serif,700)","")
 .replace('let list=rows()','let list=[]')
if(!frame.includes('let list=[]')||frame.includes("'5 P'")||frame.includes("'01'"))throw Error('Review updated concept')
const exporter=`
const images={}
async function paint(key,box,s,k=1.5){
 const c=document.createElement('canvas'),a=new Image()
 c.width=Math.round(box[2]*k);c.height=Math.round(box[3]*k)
 a.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="'+c.width+'" height="'+c.height+'" viewBox="'+box.join(' ')+'">'+defs+defs2+'<style>.hover{display:none}</style>'+s+'</svg>')
 await a.decode();c.getContext('2d').drawImage(a,0,0)
 images[key]=c.toDataURL().split(',')[1]
}
async function run(){

 await paint('FrameTab',[0,0,650,900],night())
 if(${frameOnly}){document.body.textContent=JSON.stringify(images);return}
 let shade=lg('shadow',[[0,'#041718',.97],[20,'#051417',.94],[32,'#051217',.86],[43,'#051317',.48],[61,'#080d10',.063],[100,'#000',.133]])
 await paint('Shade',[0,0,1600,4],'<defs>'+shade+'</defs>'+R(0,0,1600,4,fill('shadow')),1)
 await paint('Edge',[0,0,4,4],R(0,0,4,4,'#000',0,.133))
 await paint('Active',[0,0,548,58],R(0,0,548,58,fill('lit'))+R(0,0,3,58,bronze))
 await paint('Hover',[0,0,510,58],R(0,0,510,58,'#e5ac49',0,.16)+outline(1,1,508,56,'#ab905d',1.25))
 await paint('Line',[0,0,488,2],R(0,0,488,2,fill('line'),0,.24))
 await paint('Lamp',[59,-25,499,50],O(84,0,10,'none',0,'#ff9e25',1).replace('<circle','<circle filter="url(#bloom)"')+O(84,0,4.6,'#f8c372',1,'#fff9d2')+P('M537 -8L545 0L537 8',bronze,2.2))
 await paint('Badge',[-17,-17,34,34],outline(-15,-14,30,29,'#b9a687',1,4)+M(0,7,'K',18,ivory,mono,600))
 for(let [i,key] of ['book','sort','orders','depot','plant','floor','story','album','','','key'].entries()){
  if(key)await paint(key,[-22,-22,44,44],icon(i,0,0,'white',1),2)
 }
 document.body.textContent=JSON.stringify(images)
}
run().catch(e=>document.body.textContent='ERROR '+String(e))
`
fs.writeFileSync(tmp,'<body><script>'+script+frame+exporter+'</script>',{flag:'wx'})
const r=cp.spawnSync('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless','--disable-gpu','--disable-background-networking','--no-first-run','--user-data-dir='+path.resolve('.codex-tmp/tmp/postoffice-tab-hint-profile'),'--virtual-time-budget=20000','--dump-dom',url.pathToFileURL(tmp).href],{windowsHide:true,encoding:'utf8',maxBuffer:50*1024*1024,timeout:90000})
if(!r.stdout.includes('<body>{'))throw Error(r.stdout.slice(0,220))
const results=JSON.parse(r.stdout.split('<body>')[1].split('</body>')[0])
for(const [key,val] of Object.entries(results)){
 fs.writeFileSync(path.join(__dirname,key+'.png'),Buffer.from(val,'base64'),{flag:'wx'})
}
console.log(Object.keys(results).join(' '))
