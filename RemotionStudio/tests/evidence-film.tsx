import React from 'react';
import {createRoot} from 'react-dom/client';
import {Player,PlayerRef} from '@remotion/player';
import {AbsoluteFill,Video,Sequence,useCurrentFrame} from 'remotion';

declare const footage:string, scan:string, book:string, catalogue:string;
declare const anchors:number[][];
const cues:[number,number,string][]=[
  [4,67,'What does a tulip cost?'],
  [72,144,'In 1949, buyers could watch the clock.'],
  [149,203,'Go back three centuries.'],
  [209,268,'Two prices for the Viceroy tulip.'],
  [276,325,'The lighter bulb: 3,000 guilders.'],
  [328,370,'The heavier one: 4,200.'],
  [375,423,'So did anyone pay that much?'],
  [430,489,'The library catalogue says “was sold.”'],
  [495,562,'But the weights and prices were added later.'],
  [568,642,'Can we trace the money to the seller?']
];
const ease=(v:number)=>{const t=Math.min(1,Math.max(0,v));return t*t*(3-2*t)};
const Film=()=>{
  const f=useCurrentFrame();
  const cue=cues.find(([s,e])=>f>=s&&f<e);
  const plate=f>=204&&f<270, detail=f>=270&&f<372, pdf=f>=426&&f<564;
  const first=f<492, start=first?426:492;
  const [x,y,right,bottom]=anchors[first?0:1];
  const label=f<68?'ECONOMIC STORIES   /   02':f<204?'POLYGOON   /   1949':
    plate?'VICEROY   /   P. COS   /   1637':detail?'P. COS   /   HAARLEM   /   1637':pdf?'WAGENINGEN UNIVERSITY LIBRARY   /   04':'';
  return <AbsoluteFill style={{background:'#20292e',fontFamily:'Segoe UI,Arial,sans-serif',color:'white'}}>
    <Sequence durationInFrames={204}><Video muted src={footage} style={{width:'100%',height:'100%'}}/></Sequence>
    {plate&&<svg width="1280" height="720" data-plate="">
      <image href={scan} width="854" height="720" preserveAspectRatio="xMidYMin slice"/>
      <image href={scan} x="898" y="4" width="338" height="570"/>
      {f>233&&<g fill="none" stroke="#005cbe" strokeWidth="2" opacity={ease((f-233)/9)}>
        <rect x="901" y="458" width="330" height="61" rx="3"/>
      </g>}
    </svg>}
    {detail&&<svg data-ink="" width="1280" height="720" viewBox="0 837 729 410.0625">
      <image href={scan} width="729" height="1232"/>
      {[{x:27,end:159,y:1056,r:549,to:638,ry:1064,start:275},
        {x:27,end:85,y:1089,r:549,to:644,ry:1106,start:326}].map((a,i)=>{
        const t=ease((f-a.start)/12);
        const k=a.end+10+(a.r-a.end-20)*t;
        return f<a.start?null:<g key={i} data-row={i} opacity={i===0?1-.66*ease((f-323)/8):1}
          fill="none" stroke="#005da9" strokeWidth="2.3" strokeLinecap="round">
          <path d={`M${a.x} ${a.y}H${a.end}`}/>
          <path strokeWidth="1.6" strokeDasharray="3 4" d={`M${a.end+10} ${a.y-10}L${k} ${a.y-10+(a.ry-a.y)*t}`}/>
          {t===1&&<path d={`M${k-6} ${a.ry-15}l6 5 -6 5 M${a.r} ${a.ry}H${a.to}`}/>}
        </g>;
      })}
    </svg>}
    <Sequence from={372} durationInFrames={54}><Video muted src={book} style={{width:'100%',height:'100%'}}/></Sequence>
    <Sequence from={564} durationInFrames={84}><Video muted src={book} startFrom={71} style={{width:'100%',height:'100%'}}/></Sequence>
    {pdf&&<svg data-catalogue="" width="1280" height="720" viewBox={first?'15 259 242 136.125':'338 301 242 136.125'}>
      <image href={catalogue} x="0" y="250" width="595.32" height="200" preserveAspectRatio="none"/>
      <rect x="0" y="250" width="596" height="200" fill="#d9e8f5" opacity=".32"/>
      <g data-phrase={first?'sale':'annotation'}>
        <rect x={x} y={y} width={(right-x)*ease((f-start)/13)} height={bottom-y} fill="#ffcf37" opacity=".60" style={{mixBlendMode:'multiply'}}/>
        <path d={`M${x} ${bottom}H${right}`} stroke="#006bb9" strokeWidth=".72"/>
      </g>
    </svg>}
    <AbsoluteFill style={{background:pdf?'linear-gradient(180deg,#071827 0%,#071827ed 11%,transparent 31%,transparent 61%,#071827f5 77%,#071827 100%)':'linear-gradient(180deg,rgba(5,18,32,.66),transparent 20%,transparent 63%,rgba(5,16,25,.78))'}}/>
    {label&&<div style={{position:'absolute',top:34,left:40,display:'flex',gap:13,alignItems:'center',
      fontSize:18,fontWeight:600,letterSpacing:2,textShadow:'0 1px 5px #142336'}}>
      <span style={{width:4,height:22,background:'#69c4ff'}}/>{label}</div>}
    {cue&&<div style={{position:'absolute',bottom:112,textAlign:'center',width:'100%',fontSize:33,fontWeight:500,
      textShadow:'0 1px 5px #0c1820,0 1px 12px #0c1820'}}>{cue[2]}</div>}
  </AbsoluteFill>;
};
const player=React.createRef<PlayerRef>();
Object.assign(window,{player});
createRoot(document.getElementById('film')!).render(<Player ref={player} component={Film} durationInFrames={648} fps={24}
 compositionWidth={1280} compositionHeight={720} controls autoPlay initiallyMuted loop
 style={{width:'100%'}}/>);
