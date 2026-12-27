import {createRequire} from 'node:module';
import {join} from 'node:path';
import {writeFileSync} from 'node:fs';
import {renderExplainer} from '../runtime/vendor/explainer-video/core/render/render-video.mjs';
import {easeTrap} from '../runtime/vendor/travel-animation/src/timeline.js';

const require=createRequire(new URL('../runtime/vendor/explainer-video/package.json',import.meta.url));
const studio=createRequire(new URL('../RemotionStudio/package.json',import.meta.url));
const out=process.argv[2];
const template=process.argv[3];
if(template && !/^[a-z0-9-]+$/.test(template))throw Error('Invalid template');
const target=template||join(out,'fixture.html');
if(!template){
const positions=Array.from({length:12},(_,i)=>Math.round(100+760*easeTrap(i/11)));
writeFileSync(join(out,'positions.json'),JSON.stringify(positions));
const bundle=studio('esbuild').buildSync({
  stdin:{resolveDir:join(import.meta.dirname,'../RemotionStudio'),loader:'jsx',contents:`
    import React from 'react';
    import {createRoot} from 'react-dom/client';
    import {Img} from 'remotion';
    import {Player} from '@remotion/player';
    const grid='<svg xmlns="http://www.w3.org/2000/svg" width="960" height="540"><rect width="960" height="540" fill="#163248"/><path stroke="#8296aa" stroke-width="4" d="M100 270H860"/></svg>';
    const src='data:image/svg+xml,'+encodeURIComponent(grid);
    function ready(){
      const marker=document.getElementById('marker');
      window.seekTo=t=>{marker.style.left=${JSON.stringify(positions)}[Math.max(0,Math.min(11,Math.round(t*12)))]+'px'};
      window.seekTo(0);
      window.READY=true;
    }
    const Grid=()=> <><Img src={src} onLoad={ready} style={{width:'100%'}}/>
      <div id="marker" style={{position:'absolute',top:250,width:40,height:40,marginLeft:-20,background:'#ffbe52'}}/></>;
    createRoot(document.getElementById('root')).render(<Player component={Grid} durationInFrames={12} fps={12} compositionWidth={960} compositionHeight={540} style={{width:960,height:540}}/>);
  `},bundle:true,minify:true,write:false,define:{'process.env.NODE_ENV':'"production"'}
}).outputFiles[0].text;
writeFileSync(target,'<!doctype html><body style="margin:0"><div id="root" style="width:960px;transform:scale(2);transform-origin:0 0"></div><script>'+bundle.replaceAll('</script','<\\/script')+'</script>');
}
const browser=await require('playwright-core').chromium.launch({channel:'chrome',chromiumSandbox:true,headless:true});
const blocked=[];
try{
  const guarded={async newContext(options){
    const context=await browser.newContext({...options,serviceWorkers:'block'});
    context.on('page',page=>page.on('pageerror',e=>console.error(e.message)));
    let origin;
    await context.route('**/*',route=>{
      const u=new URL(route.request().url());
      const entry=template?'/styles/'+template+'/demo/index.html':'/external/fixture.html';
      if(!origin && u.protocol==='http:' && u.hostname==='127.0.0.1' && u.pathname===entry)origin=u.origin;
      if(origin===u.origin && (u.pathname===entry || (template && (
        u.pathname.startsWith('/core/runtime/') || u.pathname.startsWith('/node_modules/three/') ||
        u.pathname.startsWith('/styles/'+template+'/demo/')))))return route.continue();
      blocked.push(u.pathname);return route.abort();
    });
    return context;
  }};
  await renderExplainer({target,browserInstance:guarded,scale:0.5,fps:12,duration:1,outMp4:join(out,'check.mp4')});
  if(blocked.length)throw Error('Unexpected requests: '+blocked);
}finally{await browser.close()}
