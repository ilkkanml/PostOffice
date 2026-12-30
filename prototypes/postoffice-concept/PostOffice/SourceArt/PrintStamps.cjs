// PROTOTYPE - NOT FOR PRODUCTION
// Question: Can the approved album print directly onto the moving stamp?
// Date: 2026-12-28
const {chromium} = require('playwright')
const assert = require('node:assert/strict')
const path = require('node:path')
const {pathToFileURL} = require('node:url')
const fs = require('node:fs')

async function printAlbum() {
  const output = path.join(__dirname, 'Stamps')
  const source = process.argv[2] || path.resolve(__dirname,'../../../../../../../design/concepts/pullar')
  const url = pathToFileURL(path.join(source,'index.html')).href
  const browser = await chromium.launch({headless:true,channel:'chrome'})
  try {
    const page = await browser.newPage({viewport:{width:2048,height:2048},deviceScaleFactor:1})
    const errors = []
    page.on('pageerror', e=>errors.push(e.message))
    page.on('requestfailed', r=>errors.push(r.url()))
    await page.goto(url)
    await page.addStyleTag({content:
      'body{display:grid;grid-template-columns:repeat(8,256px);grid-auto-rows:256px;margin:0;gap:0;background:#eadbbd;overflow:hidden}'+
      '.paper{width:256px;height:256px;mask:none!important;aspect-ratio:auto}'})
    const labels = await page.evaluate(async()=>{
      const catalogue = []
      function printSeries(set) {
        series = set
        render()
        catalogue.push(...items)
      }
      printSeries('posta')
      for (let i=0;i<81;++i) {
        city.value=String(i)
        printSeries('iller')
      }
      printSeries('antik')
      // Only the ink is baked. The game supplies moving foil and physical edges.
      document.body.className = 'matte'
      window.plates = catalogue.map(stamp)
      document.body.replaceChildren()
      await Promise.all([...new Set(catalogue.map(i=>i.sheet))].map(sheet=>{
        const image = new Image()
        image.src = sheet+'.png'
        return image.decode()
      }))
      return catalogue.map(i=>i.head+' '+i.no+' '+i.name)
    })
    assert.equal(new Set(labels).size,416)
    assert.equal(labels.length,416)
    assert.match(labels[4],/Adana/)
    assert.match(labels[408],/Düzce/)
    assert.match(labels[409],/Keops/)
    assert.match(labels[415],/İskenderiye/)
    fs.mkdirSync(output,{recursive:true})
    for (let i=0;i<7;i++) {
      const ok = await page.evaluate(async n=>{
        document.body.replaceChildren(...window.plates.slice(n*64,n*64+64))
        await document.fonts.ready
        await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
        return [...document.querySelectorAll('.paper')].every((el,j)=>{
          const r=el.getBoundingClientRect()
          const glyph = getComputedStyle(el.querySelector('.art')).backgroundImage
          return r.left===j%8*256 && r.top===Math.floor(j/8)*256 &&
            r.width===256 && r.height===256 && glyph!=='none' &&
            el.classList.contains('foil')===(n*64+j>=409)
        })
      }, i)
      assert.ok(ok)
      await page.screenshot({path:path.join(output,'Page'+i+'.png'),animations:'disabled'})
    }
    assert.deepEqual(errors,[])
    console.log('416 stamps, 7 pages. First / last:',labels[0],labels[415])
  } finally {await browser.close()}
}
printAlbum().catch(e=>{console.error(e);process.exitCode=1})
