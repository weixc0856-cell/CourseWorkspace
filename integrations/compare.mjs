// Only the synthetic 960x540 fixture. No lesson or generated scene index.
import {createRequire} from 'node:module';
import {readFileSync,writeFileSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {execFileSync} from 'node:child_process';
const root=resolve(import.meta.dirname,'..');
const studio=join(root,'RemotionStudio');
const req=createRequire(join(studio,'package.json'));
const read=p=>readFileSync(join(root,p),'utf8');
const [mode,out]=process.argv.slice(2);
const positions=JSON.parse(readFileSync(join(out,'positions.json'),'utf8'));
function replaceOnce(text,from,to){
  if(text.split(from).length!==2)throw Error('Upstream interface changed: '+from);
  return text.replace(from,()=>to);
}
if(mode==='code_video'){
  // Same HTML as Explainer. Only translate the seek contract and browser launcher.
  const html=readFileSync(join(out,'fixture.html'),'utf8');
  writeFileSync(join(out,'index.html'),replaceOnce(html,'transform:scale(2)','transform:scale(1)').replace('<body','<link rel="icon" href="data:,"><body')+'<script>window.seek=t=>window.seekTo(t)</script>');
  let src=read('CodeVideoStudio/skills/code-video/scripts/capture.mjs');
  src=replaceOnce(src,"createRequire(path.join(dir, 'package.json'))",
      'createRequire('+JSON.stringify(join(studio,'package.json'))+')');
  src=replaceOnce(src,"import {browserOptions} from '../../../../scripts/shared-browser.mjs';",'');
  src=replaceOnce(src,'lib.chromium.launch({ ...browserOptions(), args: glArgs })',
    "lib.chromium.launch({channel:'chrome',chromiumSandbox:true,args:glArgs})");
  const script=join(out,'capture.mjs');
  writeFileSync(script,src);
  execFileSync(process.execPath,[script,out,'--fps','12','--dur','1','--size','960x540','--out','code_video.mp4'],
    {stdio:'inherit',timeout:60000});
}else if(mode==='motion_canvas'){
  const input=replaceOnce(read('MotionStudio/src/headless.js'),"import {scenes} from './scenes.generated';",`
    import {Rect,makeScene2D} from '@motion-canvas/2d';
    import {ValueDispatcher} from '@motion-canvas/core';
    const spec=makeScene2D(function* (view){
      const marker=new Rect({width:40,height:40,fill:'#ffbe52'});
      view.add(new Rect({width:960,height:540,fill:'#163248'}));
      view.add(new Rect({width:760,height:4,fill:'#8296aa'}));
      view.add(marker);
      const xs=${JSON.stringify(positions)};
      for(let i=0;i<xs.length;i++){marker.x(xs[i]-480);if(i+1<xs.length)yield;}
    });
    spec.name='grid';
    spec.onReplaced=new ValueDispatcher(spec);
    const scenes={grid:spec};
  `);
  const js=req('esbuild').buildSync({stdin:{contents:input,resolveDir:join(root,'MotionStudio')},
    bundle:true,write:false,platform:'browser',define:{'import.meta.hot':'false'},logLimit:3}).outputFiles[0].text;
  const browser=await req('playwright').chromium.launch({channel:'chrome',chromiumSandbox:true});
  try{
    const page=await browser.newPage();
    page.on('pageerror',e=>console.error(e.message));
    const frames=[];
    await page.route('**/*',async route=>{
      const request=route.request(),u=new URL(request.url());
      if(u.hostname!=='127.0.0.1')return route.abort();
      if(u.pathname==='/frame')frames.push(request.postDataBuffer());
      await route.fulfill({contentType:'text/html',body:'<div id="status"></div>'});
    });
    await page.goto('http://127.0.0.1:4174/?scene=grid&fps=12&width=960&height=540');
    await page.addScriptTag({content:js});
    await page.waitForFunction(()=>window.__RENDER_DONE__,null,{timeout:15000});
    const state=await page.evaluate(()=>[window.__RENDER_RESULT__,window.__RENDER_ERRORS__]);
    if(state[0]!=='success'||state[1].length)throw Error(JSON.stringify(state).slice(0,600));
    console.log('frames',frames.length);
    execFileSync('ffmpeg',['-v','error','-f','image2pipe','-framerate','12','-i','-','-c:v','libx264','-pix_fmt','yuv420p',join(out,'motion_canvas.mp4')],{input:Buffer.concat(frames)});
  }finally{await browser.close()}
}else throw Error('Unknown engine');
