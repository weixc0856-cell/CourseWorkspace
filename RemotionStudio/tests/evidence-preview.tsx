import React from 'react';
import {createRoot} from 'react-dom/client';
import {Player} from '@remotion/player';
import {DocumentFocus,layout} from '../src/evidence/DocumentFocus';

const cases=[[1920,1080,1440,860],[1920,1080,900,1200],[1080,1920,1440,860],[1080,1920,900,1200],[1280,720,1120,840]];
const n=Number(new URLSearchParams(location.search).get('case')||0);
const [width,height,w,h]=cases[n];
const font=w*.038;
const rows=[['Lot A','120'],['Lot B','280'],['Lot C','460']];
const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">
<rect width="100%" height="100%" fill="#fffdf6"/>
<g font-family="Georgia" fill="#21384a">
<text x="8%" y="18%" font-size="${font*1.5}">Inventory</text>
<text x="92%" y="18%" text-anchor="end" font-family="Arial" font-size="${font*.56}">SAMPLE / 01</text>
<path d="M${.08*w} ${h*.24}H${.92*w}" stroke="#24405a" stroke-width="3"/>
${rows.map(([name,value],i)=>`<g font-size="${font}">
<text x="10%" y="${40+i*20}%">${name}</text><text x="80%" y="${40+i*20}%">${value}</text>
<path d="M${w*.08} ${h*(.46+i*.2)}H${w*.92}" stroke="#cec8b4"/></g>`).join('')}</g></svg>`;
const anchor=(x:number,i:number)=>({x:x*w,y:h*(.4+i*.2)-font,w:w*(x<.5?.12:.086),h:font*1.37});
const props={image:'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg),imageWidth:w,imageHeight:h,
  source:'SYNTHETIC SAMPLE   /   LAYOUT TEST',
  cues:[{start:12,end:48,anchor:anchor(.095,0)},{start:48,end:96,anchor:anchor(.095,1),pair:anchor(.795,1)}]};
const player=React.createRef<import('@remotion/player').PlayerRef>();
Object.assign(window,{player,layout,props});
createRoot(document.getElementById('app')!).render(<Player ref={player} component={DocumentFocus}
  compositionWidth={width} compositionHeight={height} durationInFrames={108} fps={24} inputProps={props}
  controls loop style={{width:'100%'}}/>);
