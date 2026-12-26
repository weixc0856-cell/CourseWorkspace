const {chromium}=require('playwright');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const dir=path.resolve(process.argv[2] || 'runtime/evidence-review');
const html=path.join(dir,'layout.html');
const names=['横屏 · 横页','横屏 · 竖页','竖屏 · 横页','竖屏 · 竖页','720p · 4:3'];
(async()=>{
 const js=(await require('esbuild').build({entryPoints:['tests/evidence-preview.tsx'],bundle:true,
   define:{'process.env.NODE_ENV':'"production"'},minify:true,write:false})).outputFiles[0].contents;
 fs.mkdirSync(dir,{recursive:true});
 fs.writeFileSync(path.join(dir,'viewer.js'),js);
 fs.writeFileSync(html,`<!doctype html><meta charset="utf-8"><title>P3 · 文献标注预检</title>
 <style>body{font:16px system-ui;background:#f9fbfc;color:#183852;text-align:center}a{display:inline-block;margin:6px;color:#1266ac;padding:6px}#app{width:min(96vw,124vh);margin:20px auto}body.vertical #app{width:min(94vw,40vh)}a[aria-current]{background:#dcedfb;border-radius:6px}</style>
 <h2>文献标注预检</h2>${names.map((s,i)=>'<a href="?case='+i+'">'+s+'</a>').join('')}
 <div id="app"></div><p>布局测试用虚构清单 · 24 fps · 4.5 秒 · 预留底部 18% 字幕区</p>
 <script>const n=Number(new URLSearchParams(location.search).get('case')||0);if(n===2||n===3)document.body.className='vertical';document.links[n]?.setAttribute('aria-current','page')</script>
 <script src="./viewer.js"></script>`);
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const page=await browser.newPage({viewport:{width:1440,height:960}});
 const errors=[];
 page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
 await page.route(/^https?:/,r=>r.abort());
 for(let i=0;i<names.length;i++){
  await page.goto(pathToFileURL(html).href+'?case='+i);
  await page.waitForFunction(()=>window.player?.current && document.querySelector('[data-document] img')?.naturalWidth,null,{timeout:8000});
  if(i===0){
   const rejected=await page.evaluate(()=>{
    const p=window.props, [a,b]=p.cues;
    return [{imageWidth:0},{source:''},{source:'x'.repeat(49)},
     {cues:[a,{...b,start:42}]},{cues:[{...a,end:111}]},
     {cues:[{...a,anchor:{...a.anchor,x:-1}}]},
     {cues:[{...a,anchor:{...a.anchor,w:99999}}]},
     {cues:[{...b,pair:b.anchor}]},{cues:[{...b,pair:{...b.pair,y:0}}]}]
     .filter(change=>{try{window.layout({...p,...change},1920,1080,108);return false}catch{return true}}).length;
   });
   assert.equal(rejected,9);
   console.log('9 invalid layouts rejected');
  }
  let initial;
  for (const frame of [0,11,12,47,48,70,95,96,107]){
   const data=await page.evaluate(async frame=>{
    window.player.current.seekTo(frame);
    for(let i=0;i<4;i++)await new Promise(requestAnimationFrame);
    const el=document.querySelector('[data-document]'), img=el.querySelector('img');
    const rect=e=>e.getBoundingClientRect();
    const r=rect(img), panel=rect(el.parentElement), credit=rect(document.querySelector('[data-credit]'));
    const cue=window.props.cues.find(c=>frame>=c.start&&frame<c.end);
    const marks=Array.from(el.querySelectorAll('[data-anchor]'));
    const diffs=marks.map((m,i)=>{
     const a=i?cue.pair:cue.anchor,b=rect(m),s=r.width/img.naturalWidth;
     return Math.max(Math.abs(b.left-r.left-a.x*s),Math.abs(b.top-r.top-a.y*s),
       Math.abs(b.width-a.w*s),Math.abs(b.height-a.h*s));
    });
    const link=el.querySelector('[data-link]');
    const arrowOk=!link || (rect(link).left>rect(marks[0]).right && rect(link).right<rect(marks[1]).left);
    const crops=Array.from(document.querySelectorAll('[data-detail]'));
    const zoomOK=crops.every((el,i)=>{
      const box=rect(el),img2=rect(el.querySelector('img')),a=i?cue.pair:cue.anchor,s=img2.width/img.naturalWidth;
      return s>r.width/img.naturalWidth && box.top>=r.bottom && box.bottom<=panel.top+.82*panel.height &&
        Math.abs((box.left+box.right)/2-img2.left-(a.x+a.w/2)*s)<1 &&
        Math.abs((box.top+box.bottom)/2-img2.top-(a.y+a.h/2)*s)<2;
    });
    return {zoomOK,crops:crops.length,frame:window.player.current.getCurrentFrame(),marks:marks.length,link:!!link,arrowOk,
     fit:Math.abs(r.height-r.width*img.naturalHeight/img.naturalWidth),
     safe:r.bottom<=panel.top+panel.height*.82 && credit.bottom<=r.top && credit.right<=panel.right,
     box:[r.x,r.y,r.width,r.height],offset:Math.max(0,...diffs)};
   },frame);
   assert.equal(data.frame,frame);
   assert.equal(data.marks,frame<12||frame>=96?0:frame<48?1:2);
   assert.ok(data.zoomOK);
   assert.equal(data.crops,i===2?data.marks:0);
   assert.equal(data.link,data.marks===2);
   assert.ok(data.safe&&data.arrowOk&&data.fit<1&&data.offset<1,JSON.stringify(data));
   initial??=data.box;
   assert.deepEqual(data.box,initial);
   if(frame===70)await page.locator('[data-document] img').evaluate(el=>el.decode());
   if(frame===70)await page.locator('#app').screenshot({path:path.join(dir,'case-'+i+'.png')});
  }
  console.log(names[i],'9 frames passed');
 }
 assert.deepEqual(errors,[]);
 } finally {await browser.close()}
 console.log(html);
})().catch(e=>{console.error(e);process.exitCode=1});
