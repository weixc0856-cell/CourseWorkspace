// Capture both versions from the same SVG and the same shot record.
const fs = require('node:fs'), path = require('node:path')
const {pathToFileURL} = require('node:url')
const {chromium} = require('../RemotionStudio/node_modules/playwright')
const dir = path.resolve(process.argv[2])
const shots = JSON.parse(fs.readFileSync(path.join(dir,'voice-plan.json'),'utf8')).shots
async function capture(){
  const browser = await chromium.launch({channel:'msedge',headless:true})
  try {
    const p = await browser.newPage({viewport:{width:1920,height:1080}})
    await p.goto(pathToFileURL(path.join(dir,'review.html')).href)
    await p.evaluate(async()=>{
      window.frameset = [...document.querySelectorAll('article svg')]
      await document.fonts.ready
      document.body.style='margin:0;max-width:none;background:white;overflow:hidden'
    })
    for (const [i,s] of shots.entries()){
      await p.evaluate(({s,i})=>{
        const svg = window.frameset[s.page-1].cloneNode(true)
        document.body.replaceChildren(svg)
        const footer = [...svg.querySelectorAll('text')].find(t=>t.getAttribute('y')==='887')
        footer.textContent=s.formula
        footer.setAttribute('fill','#0059ad')
        footer.setAttribute('font-size','32')
        if(footer.getBBox().width>1210 || footer.getBBox().y+footer.getBBox().height>920) throw Error(s.id)
        const captions = document.createElement('div')
        captions.id='captions'
        captions.style='position:absolute;inset:920px 0 0;background:#142e49;color:white;text-align:center;padding:0 75px;display:flex;flex-direction:column;justify-content:center;visibility:hidden'
        for(const [text,size] of [[s.en,40],[s.zh,35]]){
          const row=document.createElement('div')
          row.style='line-height:1.18;font-size:'+size+'px'
          row.textContent=text
          captions.append(row)
        }
        document.body.append(captions)
        let size=40
        while(captions.scrollHeight>160 && size>30){
          size--
          captions.firstChild.style.fontSize=size+'px'
          captions.lastChild.style.fontSize=(size-2)+'px'
        }
        if(captions.scrollHeight>160 || captions.scrollWidth>1920) throw Error('subtitle overflow '+s.id)
      },{s,i})
      for(const mode of ['clean','both']){
        if(mode==='both') await p.locator('#captions').evaluate(e=>e.style.visibility='visible')
        await p.screenshot({path:path.join(dir,mode+i+'.png')})
      }
    }
  } finally {await browser.close()}
}
capture().catch(e=>{console.error(e);process.exitCode=1})
