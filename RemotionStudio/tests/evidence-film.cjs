const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {execFileSync}=require('node:child_process');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
const root=process.argv[2], dir=path.join(root,'build/_experiments/p3-evidence');
const lesson=path.join(root,'lessons/tulip-mania-v2'),cache=path.join(root,'build/economic-stories/tulip-mania-v2/distribution-v6');
function verify(file,sha){
 if(crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')!==sha)throw Error('Input mismatch '+file);
 return file;
}
const cos=verify(path.join(lesson,'assets/cos.jpg'),'dde5334ddb72196a6b64ad3feac43b843f3774cd8d016439f73f4b85d41f1bbe');
const live=verify(path.join(cache,'174.mp4'),'2ea280efd595796bb89fdecc13b5d3a36ede4731d73c4e65c55368ff251a5738');
const archive=verify(path.join(lesson,'research/archive/winter.webm'),'84d123bd0891eb6865d3907ed2ae74bf6b4972ee762b0c033fb76b1e2462aecb');
const pdf=verify(path.join(lesson,'research/raw/v1/wur.pdf'),'c761b6823100610c5e433e046f487f9686d33ca7d3d57d130c3e92af988d42d3');
const book=verify(path.join(cache,'4723.mp4'),'e65756f251b5fb5d803775ced197e5ac74e01993c88a337e85cb826deb98475a');
const page=path.join(dir,'catalogue.png');
const boxes=execFileSync('python',['-B','-c',`
import sys,json,pymupdf
doc=pymupdf.open(sys.argv[1])
p=doc[3]
boxes=[]
for phrase in ('was sold for f 4200','added later on'):
    rect,=p.search_for(phrase)
    boxes.append(list(rect))
p.get_pixmap(matrix=pymupdf.Matrix(6,6),clip=pymupdf.Rect(0,250,595.32,450)).save(sys.argv[2])
print(json.dumps(boxes))
`,pdf,page]).toString().trim();
const film=path.join(dir,'source-cut.mp4');
const clips=[[live,1,68],[archive,56,41],[archive,68,32],[archive,62.8,63]];
const filter=clips.map(([,start,n],i)=>'['+i+':v]fps=24,trim=end_frame='+n+',setpts=PTS-STARTPTS,scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=0x20292e,setsar=1[v'+i+']').join(';');
execFileSync('ffmpeg',['-v','error','-y',...clips.flatMap(([file,t,n])=>['-ss',String(t),'-t',String(n/24+.25),'-i',file]),'-filter_complex',filter+';[v0][v1][v2][v3]concat=n=4:v=1:a=0[out]','-map','[out]','-an','-pix_fmt','yuv420p','-c:v','libx264','-crf','16',film]);
const frames=Number(execFileSync('ffprobe',['-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',film]));
if(frames!==204)throw Error('frame count '+frames);
const uri=(p,m)=>JSON.stringify('data:'+m+';base64,'+fs.readFileSync(p).toString('base64'));
require('esbuild').buildSync({entryPoints:['tests/evidence-film.tsx'],bundle:true,minify:true,outfile:path.join(dir,'film.js'),define:{
 'process.env.NODE_ENV':'"production"',footage:uri(film,'video/mp4'),anchors:boxes,catalogue:uri(page,'image/png'),book:uri(book,'video/mp4'),scan:uri(cos,'image/jpeg')}});
const file=path.join(dir,'index.html');
fs.writeFileSync(file,`<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>郁金香狂热 · 物证镜头</title>
<style>body{font:15px/1.6 system-ui;background:#f4f7fa;color:#1a3548;margin:2vh auto;width:min(96vw,142vh,1360px)}header,footer{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin:14px 0}a{color:#1266a9}small,footer{font-size:13px;color:#516578}#film{aspect-ratio:16/9;background:#e5edf2;overflow:hidden}</style>
<header><b>经济史　/　郁金香狂热</b><small>独立镜头预览　·　27 秒　·　无声</small></header>
<div id="film"></div>
<footer><span>Mixkit 174　 /　Polygoon 1949　 /　P. Cos 花谱 · Wageningen 馆藏目录第 4 页 · Mixkit 4723 翻书示意</span><a href="layout.html">查看 5 组布局测试 →</a></footer>
<script src="film.js"></script></html>`);
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const p=await browser.newPage({viewport:{width:1080,height:720}});
 const errors=[];p.on('pageerror',e=>errors.push(e.message));await p.route(/^https?:/,r=>r.abort());
 await p.goto(pathToFileURL(file).href);
 await p.waitForFunction(()=>document.querySelector('video')?.currentTime>0.2,null,{timeout:6000});
 for(const [j,frame,selector] of [[0,248,'[data-plate]'],[1,355,'[data-row="1"]'],[2,470,'[data-phrase="sale"]'],[3,540,'[data-phrase="annotation"]'],[4,608,'video']]){
  await p.waitForFunction(n=>window.player.current.getCurrentFrame()>=n,frame,{timeout:18000});
  await p.locator(selector).first().waitFor({timeout:1500});
  await p.locator('#film').screenshot({path:path.join(dir,'shot-'+j+'.jpg'),quality:88});
 }
 if(errors.length)throw Error('playback '+errors.join(' '));
 console.log('Playback verified',file);
 } finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
