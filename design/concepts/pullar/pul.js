'use strict'
// Engravings are sampled directly from the original print sheets.
const atlas=['mimari','doga','bitki','zanaat','canli']
const motifs=[
 'Taş köprü|Kale|Saat kulesi|Cumbalı sokak|Taş konaklar|Taç kapı|Antik sütunlar|Kubbe|Kıyı feneri|Ahşap konak|Viyadük|Kümbet|Dağ manastırı|Tren garı|Kaya mezarları|Yel değirmeni',
 'Karlı dağ|Bozkır|Koy|Yayla|Traverten|Şelale|Peri bacaları|Kanyon|Yelken|Göl|Orman|Kızıl tepeler|Adacık|Meyve bahçesi|Kayalık|Sazlık',
 'Pamuk|Zeytin|Buğday|Üzüm|Fındık|Çay çiçeği|Gül|Portakal|Elma|Nar|Kiraz|Kayısı|Ayçiçeği|Lavanta|Fıstık|Gelincik',
 'Kilim|Bakır ibrik|Çini|Ahşap kaşık|Oya|Telkâri|Dokuma tezgâhı|Çömlek|Bağlama|Pirinç fener|Nazar boncuğu|Ahşap tekne|Sepet|Cezve|Eyer|İpek',
 'Leylek|Kartal|Kırlangıç|Flamingo|Martı|Saka|Tiftik keçisi|Beyaz kedi|Manda|At|Tilki|Dağ keçisi|Geyik|Kelebek|Arı|Alabalık'
].map(row=>row.split('|'))
const wonders=['Keops Piramidi','Babil’in Asma Bahçeleri','Zeus Heykeli','Artemis Tapınağı',
               'Halikarnas Mozolesi','Rodos Heykeli','İskenderiye Feneri']
const post=['Posta treni','Posta borusu','Hava postası','Postacı çantası',
            'Kız Kulesi','Galata Kulesi','Boğaz vapuru','Haydarpaşa Garı','Erguvan']
const roman=['I','II','III','IV','V','VI','VII']
const inks=['#184843','#703525','#244063','#693551','#54402b','#214059','#734329']
const get=id=>document.getElementById(id)
const sheet=get('sheet'),city=get('city'),viewer=get('viewer')
const switches=document.querySelectorAll('.switch')
const sliders=document.querySelectorAll('input[type=range]')
const two=n=>String(n).padStart(2,'0')
let series='antik',selected=0,items=[],foil=!matchMedia('(prefers-reduced-motion: reduce)').matches
window.iller.forEach(([name],i)=>city.add(new Option(two(i+1)+'  ·  '+name,i)))
city.value='33'

function node(tag,css,text){
  const e=document.createElement(tag)
  e.className=css
  if(text!==undefined)e.textContent=text
  return e
}
function stamp(item){
  const paper=node('span','paper'+(item.foil?' foil':''))
  const frame=node('span','print')
  frame.style.setProperty('--ink',item.ink)
  const legend=node('span','legend')
  legend.append(node('span','',item.head.toLocaleUpperCase('tr-TR')),node('b','',item.no))
  const img=node('span','engraving')
  const art=node('span','art')
  const n=item.grid,step=100/(n-1)
  art.style.backgroundImage='url("'+item.sheet+'.png")'
  art.style.setProperty('--size',100*n+'%')
  art.style.setProperty('--coord',step*(item.at%n)+'% '+step*Math.floor(item.at/n)+'%')
  img.append(art)
  const title=node('span','title',item.name.toLocaleUpperCase('tr-TR'))
  title.style.setProperty('--letters',Math.min(5.2,110/(item.name.length+1))+'cqw')
  frame.append(legend,img,title)
  paper.append(frame)
  return paper
}
function render(){
  const special=series==='antik',province=series==='iller',code=Number(city.value)
  const [name,...indices]=window.iller[code]
  if(special){
    items=wonders.map((name,i)=>({name,head:'Türkiye postaları',no:roman[i],ink:'#13293e',
      foil:true,sheet:'antik-'+(i<4?1:2),at:i%4,grid:2}))
  }else if(province){
    items=indices.map((id,i)=>({name:code===33?post[id]:motifs[i][id],head:'TR · '+name,
      no:two(code+1)+' / '+(i+1),ink:inks[(code*3+i)%inks.length],
      sheet:code===33?'posta':atlas[i],at:id,grid:code===33?3:4}))
  }else{
    items=post.slice(0,4).map((name,i)=>({name,head:'Türkiye postaları',no:two(i+1),
      ink:inks[(i+2)%inks.length],sheet:'posta',at:i,grid:3}))
  }
  for(const b of document.querySelectorAll('[data-set]'))b.setAttribute('aria-pressed',String(b.dataset.set===series))
  document.querySelectorAll('.light-controls').forEach(e=>e.hidden=!special)
  get('province').hidden=!province
  get('edition').textContent=special?'KORUMALI SERİ  ·  HOLOGRAFİK BASKI':province?'İL ALBÜMÜ  ·  SAYFA '+two(code+1)+' / 81':'GÜNLÜK POSTA  ·  MAT BASKI'
  get('series').textContent=special?'Antik Dünya’nın Yedi Harikası':province?name:'Postanın yolculuğu'
  get('count').textContent=special?'07 PUL':province?'81 İL  ·  405 PUL':'04 PUL'
  get('hint').textContent=special?'Işığı değiştirmek için pulun üzerinde gezin veya kaydırın. Büyütmek için bir pula dokunun.':
    province?'Her il için beş baskı. Başka bir il seçebilir veya bir pula dokunarak ayrıntılarını görebilirsiniz.':
    'Dört farklı posta motifi. Bir pula dokunarak gravürü büyütebilirsiniz.'
  sheet.className=province?'cities':''
  sheet.replaceChildren(...items.map((item,i)=>{
    const button=node('button','tile')
    button.setAttribute('aria-label',item.name+' pulunu büyüt')
    button.append(stamp(item))
    button.onclick=()=>{detail(i);viewer.showModal()}
    return button
  }))
}
function detail(i){
  selected=(i+items.length)%items.length
  const item=items[selected]
  get('large').replaceChildren(stamp(item))
  get('caption').textContent=item.name
  get('index').textContent=two(selected+1)+' / '+two(items.length)
}
function light(value){
  const angle=Math.max(-100,Math.min(100,Math.round(value)))
  for(const input of sliders)input.value=angle
  document.documentElement.style.setProperty('--glint',50+angle*.62+'%')
  document.documentElement.style.setProperty('--angle',115+angle*.24+'deg')
}
function setFoil(active){
  foil=active
  document.body.classList.toggle('matte',!active)
  switches.forEach(b=>b.setAttribute('aria-pressed',String(active)))
  sliders.forEach(input=>input.disabled=!active)
}
// The control only shifts the optical layer. The engraving and perforations remain still.
let touch=null
for(const area of [sheet,get('large')]){
  area.addEventListener('pointerdown',e=>{
    if(e.pointerType!=='mouse'&&foil&&series==='antik'){
      touch={x:e.clientX,target:e.target.closest('.paper'),dragging:false}
    }
  })
  area.addEventListener('pointermove',e=>{
    if(!foil||series!=='antik')return
    const paper=e.target.closest('.paper')
    if(!paper)return
    if(e.pointerType!=='mouse'){
      if(!touch||touch.target!==paper||Math.abs(touch.x-e.clientX)<5)return
      touch.dragging=true
    }
    const rect=paper.getBoundingClientRect()
    light((e.clientX-rect.left)/rect.width*200-100)
  })
  area.addEventListener('click',e=>{
    if(touch?.dragging&&e.detail>0&&e.target.closest('.paper')===touch.target)e.stopPropagation()
    touch=null
  },true)
  area.addEventListener('pointercancel',()=>{touch=null})
}
for(const b of switches)b.onclick=()=>setFoil(!foil)
for(const input of sliders)input.oninput=()=>light(+input.value)
for(const b of document.querySelectorAll('[data-set]'))b.onclick=()=>{series=b.dataset.set;render()}
city.onchange=render
function turn(delta){city.selectedIndex=(city.selectedIndex+delta+city.length)%city.length;render()}
get('prev').onclick=()=>turn(-1)
get('next').onclick=()=>turn(1)
get('back').onclick=()=>detail(selected-1)
get('forward').onclick=()=>detail(selected+1)
get('close').onclick=()=>viewer.close()
viewer.onkeydown=e=>{
  if(e.target.tagName==='INPUT')return
  if(e.key==='ArrowLeft')detail(selected-1)
  if(e.key==='ArrowRight')detail(selected+1)
}
setFoil(foil)
light(-12)
render()
