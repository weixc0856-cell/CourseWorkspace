import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {AnnotatedFigure} from '../components/AnnotatedFigure';

export type Anchor = {x:number; y:number; w:number; h:number};
export type EvidenceCue = {
  start:number; end:number; anchor:Anchor; pair?:Anchor;
};
export type DocumentFocusProps = {
  image:string; imageWidth:number; imageHeight:number;
  source:string; cues:EvidenceCue[];
};

const uStroke=(w:number,h:number,ratio:number)=>Math.min(w,h)*.0045/ratio;

export function layout(p:DocumentFocusProps, width:number, height:number, duration:number) {
  const {imageWidth:iw, imageHeight:ih} = p;
  if (![iw,ih,width,height,duration].every(v=>Number.isSafeInteger(v) && v>0) ||
      !p.source.trim() || !p.image.trim()) throw Error('Missing document dimensions or credit');
  const ratio=Math.min(width*.90/iw,height*.70/ih);
  const w=iw*ratio, h=ih*ratio;
  const detail=height>width && h<height*.46;
  const line=uStroke(width,height,ratio);
  if (p.source.length>48) throw Error('Use a short source credit');
  let last=0;
  for (const c of p.cues) {
    if (!Number.isInteger(c.start) || !Number.isInteger(c.end) || c.start<last ||
        c.end>duration || c.end-c.start<2) throw Error('Invalid or overlapping cue');
    last=c.end;
    for (const a of c.pair?[c.anchor,c.pair]:[c.anchor]) {
      if (![a.x,a.y,a.w,a.h].every(Number.isFinite) || a.x<0 || a.y<0 ||
          a.w<=0 || a.h<=line || a.x+a.w>iw || a.y+a.h>ih) throw Error('Anchor outside document');
    }
    if (c.pair && (c.pair.x-c.anchor.x-c.anchor.w<Math.max(Math.min(iw,ih)*.045,line*6) ||
        Math.abs(c.pair.y+c.pair.h-c.anchor.y-c.anchor.h)>Math.min(c.pair.h,c.anchor.h)*.25))
      throw Error('Pair requires separated anchors on the same row');
  }
  return {w,h,detail,left:(width-w)/2,top:(detail?height*.335:height*.46)-h/2};
}

export const DocumentFocus:React.FC<DocumentFocusProps> = p => {
  const frame=useCurrentFrame();
  const {width,height,durationInFrames,fps}=useVideoConfig();
  const box=layout(p,width,height,durationInFrames);
  const cue=p.cues.find(c=>frame>=c.start && frame<c.end);
  const u=Math.min(width,height);
  const stroke=uStroke(width,height,box.w/p.imageWidth);
  const progress=cue ? Math.min(1,(frame-cue.start+1)/Math.min(cue.end-cue.start,Math.max(1,Math.round(fps*.42)))) : 0;
  const mark=(a:Anchor,key:string)=><g key={key}>
    <rect data-anchor={key} x={a.x} y={a.y} width={a.w} height={a.h}
      fill="#f7ca44" fillOpacity={.29*progress}/>
    <path d={`M${a.x} ${a.y+a.h-stroke/2}h${a.w}`} stroke="#0767be" strokeWidth={stroke}/>
  </g>;
  const a=cue?.anchor, b=cue?.pair;
  const y=a ? a.y+a.h*.54 : 0;
  const x=b ? b.x-stroke*1.6 : 0;
  const zoomable=(anchor:Anchor)=> Math.min((b?width*.39:width*.8)/(anchor.w*1.23),height*.135/(anchor.h*1.45))>box.w/p.imageWidth;
  const crop=(anchor:Anchor, key:string)=>{
    const area=b?width*.39:width*.8;
    const pane=height*.135;
    const z=Math.min(area/(anchor.w*1.23),pane/(anchor.h*1.45));

    return <div key={key} data-detail={key} style={{position:'relative',width:area,height:pane,
      overflow:'hidden',background:'#fffdf6',boxShadow:'0 6px 24px #153b5017',borderBottom:`${u*.005}px solid #0767be`}}>
      <div style={{position:'absolute',left:area/2-(anchor.x+anchor.w/2)*z,
        top:pane/2-(anchor.y+anchor.h/2)*z}}>
        <AnnotatedFigure image={p.image} imageWidth={p.imageWidth} imageHeight={p.imageHeight}
          inlineSize={{width:p.imageWidth*z,height:p.imageHeight*z}}/>
      </div>
    </div>;
  };
  return <AbsoluteFill style={{background:'#edf3f6',color:'#16364d',fontFamily:'Segoe UI, sans-serif'}}>
    <div data-credit="" style={{position:'absolute',left:width*.05,top:height*.04,
      fontSize:u*(height>width?.030:.024),lineHeight:1.2,fontWeight:600,letterSpacing:'.07em',whiteSpace:'nowrap',maxWidth:width*.9}}>
      {p.source}
    </div>
    <div data-document="" style={{position:'absolute',left:box.left,top:box.top,
      width:box.w,height:box.h,boxShadow:`0 ${u*.009}px ${u*.027}px #183b5326`}}>
      <AnnotatedFigure image={p.image} imageWidth={p.imageWidth} imageHeight={p.imageHeight}
        inlineSize={{width:box.w,height:box.h}}/>
      <svg viewBox={`0 0 ${p.imageWidth} ${p.imageHeight}`} style={{position:'absolute',inset:0,width:'100%',height:'100%'}}>
        {a && mark(a,'from')}{b && mark(b,'to')}
        {a && b && <g stroke="#0767be" fill="none" strokeWidth={stroke*.68}>
          <path data-link="" d={`M${a.x+a.w+stroke*1.6} ${y}H${x}`}
            strokeDasharray={`${stroke*2.2} ${stroke*1.6}`} opacity={progress}/>
          <path d={`M${x-stroke*2.5} ${y-stroke*1.6}L${x} ${y}l${-stroke*2.5} ${stroke*1.6}`} opacity={progress}/>
        </g>}
      </svg>
    </div>
    {box.detail && a && zoomable(a) && (!b || zoomable(b)) && <div data-zoom="" style={{position:'absolute',top:height*.606,
        left:width*.05,width:width*.9,display:'flex',alignItems:'center',justifyContent:'center',opacity:progress}}>
      {crop(a,'from')}
      {b && <><svg width={width*.12} height={width*.06} viewBox="0 0 100 50">
        <path d="M12 25H86M66 8L86 25 66 42" stroke="#0767be" strokeWidth={5} fill="none"/>
      </svg>{crop(b,'to')}</>}
    </div>}
  </AbsoluteFill>;
};
