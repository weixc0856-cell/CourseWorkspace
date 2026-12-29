// Run with node tests/style-trial.cjs [previous-report.json] from RemotionStudio.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const hash=data=>require('node:crypto').createHash('sha256').update(data).digest('hex');
const {chromium}=require('playwright');
const root=path.resolve(process.env.TRIAL_ROOT || path.join(__dirname,'../../runtime/integration-checks/style-trial'));
const src=fs.readFileSync(path.join(__dirname,'style-trial.html'),'utf8');
const id=hash(src).slice(0,12);
const html=src.replace('</title>',' · '+id+'</title>');
const report={source:hash(src),runner:hash(fs.readFileSync(__filename)),node:process.version,
  date:new Date(),shots:{},status:'pending',passes:0};
const batch=path.join(root,report.date.toISOString().replace(/:/g,'-'));
const previous=process.argv[2]?JSON.parse(fs.readFileSync(process.argv[2],'utf8')):null;
async function check(pass){
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
   report.chrome=browser.version();
   const page=await browser.newPage({viewport:{width:1920,height:1080},offline:true});
   const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.setContent(html);
   await page.click('#play');
   await page.waitForFunction(()=>Number(document.getElementById('time').value)>1,null,{timeout:3000});
   await page.click('#swap');
   await page.click('#mark');
   assert.match(await page.inputValue('#notes'),/双港 B · frame [1-9]/);
   const download=page.waitForEvent('download');
   await page.click('#save');
   const record=JSON.parse(fs.readFileSync(await (await download).path(),'utf8'));
   assert.equal(record.notes,await page.inputValue('#notes'));
   assert.equal(record.marks[0].variant,'B');
   assert.ok(record.marks[0].frame>0);
   assert.ok(record.trial.includes(id));
   await page.selectOption('#task',{index:1});
   await page.click('#swap');
   await page.selectOption('#category',{index:2});
   await page.click('#mark');
   assert.match(await page.inputValue('#notes'),/双港 D · frame 0/);
   const second=page.waitForEvent('download');
   await page.click('#save');
   const exported=JSON.parse(fs.readFileSync(await (await second).path(),'utf8'));
   assert.deepEqual(exported.marks[1],{sample:'双港',variant:'D',frame:0,fps:30,category:'事实或证据'});
   await page.addStyleTag({content:'body{margin:0;padding:0;max-width:none}body>*:not(svg){display:none}svg{margin:0}'});
   const keys=[0,19,60,149,150,190,259,260,359];
   // A fully paid invoice is a boundary case for the balance view only.
   report.inputs=await page.evaluate(()=>{
     cases.push({...cases[0],title:'结清',paid:cases[0].total});
     return cases;
   });
   for(let i=0;i<report.inputs.length;i++)for(let v=0;v<(i===3?2:4);v++){
     for(const frame of pass?[359,60,260,149,190,0,259,19,150]:keys){
       const key=[i,v,frame].join('-');
       await page.evaluate(([i,v,frame])=>draw(cases[i],v,frame),[i,v,frame]);
       const image=await page.screenshot();
       if(pass)assert.equal(hash(image),report.shots[key],key);
       else{
         report.shots[key]=hash(image);
         if(frame===359)fs.writeFileSync(path.join(batch,key+'.png'),image);
       }
     }
   }
   const defects=await page.evaluate(()=>{
     const issues=[];
     for(const c of cases)for(const b of c.paid===c.total?[0,1]:[0,1,2,3]){
       for(const f of [0,149,150,259,260,359]){
         draw(c,b,f);
         const texts=Array.from(svg.querySelectorAll('text'));
         const values=texts.map(t=>t.textContent);
         if(b>=2){
           if(!values.includes(money(c.total))||values.includes(money(c.paid))!==(f>=150))issues.push('receipt timing');
           if(values.includes('Unverified amount   '+money(c.total-c.paid))!==(f>=260))issues.push('unverified');
           if(values.some(t=>t.includes('No proof of further payment'))!==(f>=260))issues.push('claim');
         }else{
         if(values.at(-1)!==(f>=260?money(c.total-c.paid):'—'))issues.push('balance');
         if(values.includes('PAYMENT   '+money(c.paid))!==(f>=150))issues.push('payment timing');
         const arrows=Array.from(svg.querySelectorAll('path[transform]'));
         if(arrows.length!==(f>=150?2:1)||arrows.some((p,j)=>Math.sign(p.getCTM().a)!==((c.reverse?-1:1)*(j?-1:1))))issues.push('direction');
         }
         const boxes=texts.map(t=>t.getBBox());
         boxes.forEach((a,i)=>boxes.slice(i+1).forEach(d=>{
           if(a.x<d.x+d.width&&d.x<a.x+a.width&&a.y<d.y+d.height&&d.y<a.y+a.height)issues.push('overlap');
         }));
       }
     }
     for(const patch of [{source:''},{paid:101},{left:'X'.repeat(80)}]){
       try{draw({...cases[0],...patch},1,0);issues.push('accepted invalid input')}catch(e){
         if(!/Invalid trial|Unsafe label/.test(e.message))throw e;
       }
     }
     return issues;
   });
   assert.deepEqual([...errors,...defects],[]);
   report.passes++;
 }finally{await browser.close()}
}
(async()=>{
 fs.mkdirSync(batch,{recursive:true});
 try{
   fs.writeFileSync(path.join(batch,'index.html'),html);
   await check(0);await check(1);await check(2);
   if(previous){
     report.comparedWith=previous.date;
     assert.equal(previous.status,'technical-pass');
     const old=Object.keys(previous.shots);
     assert.equal(previous.source,report.source,'Different trial source');
     assert.equal(old.length,Object.keys(report.shots).length,'Different sampling matrix');
     report.added=Object.keys(report.shots).filter(k=>!Object.hasOwn(previous.shots,k));
     report.changed=old.filter(k=>report.shots[k]!==previous.shots[k]);
     assert.deepEqual(report.changed,[],'Frame drift. Inspect report.changed.');
   }
   report.status='technical-pass';
   fs.writeFileSync(path.join(root,'index.html'),html);
 }catch(e){report.status='failed';report.error=e.message;throw e}
 finally{
   fs.writeFileSync(path.join(batch,'report.json'),JSON.stringify(report,null,2));
   console.log(batch,report.status,Object.keys(report.shots).length);
 }
})().catch(e=>{console.error(e);process.exitCode=1});
