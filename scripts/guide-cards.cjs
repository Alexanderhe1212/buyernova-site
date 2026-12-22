// Run only after changing data/guide_examples.json or this layout.
// With Playwright + Chromium and CJK fonts installed: node scripts/guide-cards.cjs
// No page visits, user files, customer records, network fonts or runtime data.
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const root=path.join(__dirname,'..');
const data=require('../data/guide_examples.json');
const directory=path.join(root,'public','assets','guides');
const brand=fs.readFileSync(path.join(root,'public/assets/favicon.svg'),'utf8');
const style=`
* { box-sizing: border-box; margin: 0; }
html { background:#f1f6f5; }
body {
 width:1200px; height:630px; padding:52px 58px 58px; color:#092f30;
 font: 500 28px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Noto Sans CJK SC",sans-serif;
 background:linear-gradient(116deg,#f6faf8 0%,#f1faf8 47%,#daefea 100%);
 font-variant-numeric: tabular-nums; -webkit-font-smoothing: antialiased;
}
header,main,.brand,.entry,.track,.credits { display:flex; align-items:center; }
header,main { justify-content:space-between; }
header { height:48px; }
.brand { color:#0a2930; gap:14px; font-size:32px; font-weight:800; letter-spacing:-1px; }
.brand svg { width:44px;height:44px; border-radius:12px; }
.topic { text-align:right; font-size:23px;font-weight:590; color:#39615e; }
main { height:430px; margin-top:36px; gap:54px; }
section { width:450px; }
h1 { padding-bottom:6px;font-size:61px;line-height:1.13;letter-spacing:-2.1px;text-wrap:balance;font-weight:780; }
[lang="zh"] h1 { line-height:1.24;white-space:pre;letter-spacing:-1.2px;font-size:63px; }
h1::before { content:"";display:block;width:72px;height:7px;border-radius:30px;background:#098475;margin-bottom:28px; }
p { padding-bottom:4px;font-size:26px;color:#355a5a;line-height:1.36;margin-top:26px; text-wrap:pretty; }
[lang="zh"] p { line-height:1.58; }
aside { width:580px; height:412px; color:#f9fffe; background:#062e31; border-radius:29px;
 box-shadow:0 15px 29px #082e2b1b; display:grid;grid-template-rows:repeat(3,1fr); padding:9px 36px; }
.pair { display:flex;flex-direction:column;justify-content:center; gap:9px; }
.pair+.pair { border-top:1.5px solid #2c5152; }
.entry { justify-content:space-between;gap:20px; }
.pair span { color:#a3d5cd;font-size:24px;font-weight:580;line-height:1.25; }
.pair strong { color:#fff; font-weight:660; font-size:32px;line-height:1.18; }
.pair div { overflow-wrap:normal; }
body.calc { background:linear-gradient(116deg,#f9faf5,#f1f4ed 68%,#e7ebdf); }
body.calc aside { background:#fff; border:2px solid #d2dfdc; }
body.calc .pair+.pair {border-color:#d3e4df;}
body.calc .pair:last-child {border-top:2.5px dashed #bdd2cb;}
body.calc span {color:#436561;}
body.calc strong {color:#163136;font-weight:740;letter-spacing:-.5px;}
body.calc .pair:last-child strong { color:#046c59;font-size:40px; }
body.bar aside { padding-block:18px;grid-template-rows:1fr 1fr .75fr; }
body.bar .pair {gap:20px;}
.track { width:100%;height:19px;background:#31565a;border-radius:7px; }
.track i { display:block; height:100%;background:#5ad8c0; border-radius:7px; }
.pair:nth-child(2) .track i {background:#ffce8d;}
body.bar .pair:nth-child(3) strong { font-size:27px; }
body.study { background:#ecf0fb; }
body.study aside {background:#112844;}
body.study .track {background:#355169;}
body.study h1::before {background:#3c588c;}
`;
async function run(){
 fs.mkdirSync(directory,{recursive:true});
 const browser=await chromium.launch({...(process.env.CHROMIUM_BIN?{executablePath:process.env.CHROMIUM_BIN}:{})});
 let count=0; const errors=[];
 const selected=process.env.ONLY_SLUG;
 try {
 const p=await browser.newPage({viewport:{width:1200,height:630},deviceScaleFactor:1,reducedMotion:'reduce'});
 const requests=[];await p.route('**/*',route=>{requests.push(new URL(route.request().url()).hostname);return route.abort()});
 await p.setContent('<!doctype html><meta charset="utf-8"><style>'+style+'</style><header><div class="brand">'+brand+'BuyerNova</div><div class="topic"></div></header><main><section><h1></h1><p></p></section><aside></aside></main>');
 for (const [slug,item] of Object.entries(data)) {
  if(selected&&slug!==selected)continue;
  assert.match(slug,/^[a-z0-9-]+$/);
  for(const lang of ['en','zh']) {
   const layout=await p.evaluate(async({lang,item})=>{
    const {headline,rows,note}=item[lang],zh=lang==='zh';
    document.documentElement.lang=lang;
    document.body.className=item.kind+' '+item.context;
    const title=document.querySelector('h1'),text=document.querySelector('p'),box=document.querySelector('aside'),section=document.querySelector('section');
    document.querySelector('.topic').textContent=({
     example:zh?'假设算例':'Worked example',
     study:zh?'历史观察':'Field observations',
     check:zh?'实务核对':'Field guide'
    })[item.context];
    for(const [el,value] of [[title,headline],[text,note]]){el.style.fontSize='';el.textContent=value;}
    box.replaceChildren();
    const make=(el,tag,cn,value)=>{const v=document.createElement(tag);v.className=cn;v.textContent=value||'';el.append(v);return v};
    rows.forEach(([key,value],i)=>{
      const group=make(box,'div','pair');
      const line=item.kind==='bar'?make(group,'div','entry'):group;
      make(line,'span','label',key);make(line,'strong','value',value);
      if(item.bars&&i<2){
        const track=make(group,'div','track'),bar=make(track,'i','');
        bar.style.width=(100*item.bars[i]/Math.max(...item.bars))+'%';
      }
    });
    await document.fonts.ready;
    if (zh && title.innerText.split('\n').length !== 2) throw Error(headline);
    const px=el=>parseFloat(getComputedStyle(el).fontSize);
    const reduce=(el,min,over)=>{while(over()&&px(el)>min)el.style.fontSize=px(el)-1+'px'};
    reduce(title,48,()=>section.offsetHeight>416||title.scrollWidth>title.offsetWidth);
    reduce(text,24,()=>section.offsetHeight>416);
    for(const el of box.querySelectorAll('strong'))reduce(el,24,()=>el.scrollWidth>el.clientWidth+1||el.getBoundingClientRect().height>parseFloat(getComputedStyle(el).lineHeight)*1.2);
    const bad=[...document.querySelectorAll('body, main, header, section, h1, p, aside,.pair, .entry, .value,.label')].filter(el=>{
      const r=el.getBoundingClientRect();
      return r.left<0||r.right>1200||r.top<0||r.bottom>630||el.scrollWidth>el.clientWidth+1||el.scrollHeight>el.clientHeight+1;
    }).map(el=>[el.nodeName,el.className,el.scrollWidth-el.clientWidth,el.scrollHeight-el.clientHeight]);
    if(section.offsetHeight>427)bad.push('title and note exceed the panel');
    return bad;
   },{lang,item});
   if (layout.length)errors.push([slug,lang,layout]);
   await p.screenshot({type:'jpeg',quality:93,path:path.join(directory,slug+'-'+lang+'.jpg')});
   count++;
  }
 }
 assert.deepEqual(requests,[]);
 if(errors.length)throw Error(JSON.stringify(errors));
 console.log(count,'localized guide cards rendered, 1200 × 630');
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1});
