import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import { reviewState,reviewCard,SAMPLE_PRESETS } from '../lib/email-checker.js';
import { renderResultCta } from '../lib/result-cta.js';

class Element {
  constructor(tag){ this.tag=tag; this.kids=[]; this.dataset={}; this.events={}; this.attrs={}; this.text=''; }
  set textContent(x){this.text=String(x);this.kids=[];}
  get textContent(){return this.text+this.kids.map(k=>k.textContent).join(' ');}
  append(...nodes){this.kids.push(...nodes);}
  replaceChildren(...nodes){this.kids=nodes;}
  setAttribute(k,v){this.attrs[k]=v;}
  addEventListener(k,v){this.events[k]=v;}
  focus(){}
  all(){return [this,...this.kids.flatMap(k=>k.all())];}
}
const js=readFileSync(new URL('../public/assets/lead-practice.js',import.meta.url),'utf8');
for(const lang of ['zh','en']) test('sandbox lead review '+lang,()=>{
  const root=new Element('div');
  root.dataset.lang=lang;
  const document={getElementById:id=>id==='bn-practice'?root:null,createElement:t=>new Element(t)};
  vm.runInNewContext(js,{document},{timeout:1000});
  const click=id=>{
    const buttons=root.all().filter(node=>node.tag==='button'&&node.dataset.choice===id);
    assert.equal(buttons.length,1,id);buttons[0].events.click();
  };
  const zh=lang==='zh';
  assert.match(root.textContent,zh?/虚构/:/fictional/i);
  click('begin');click('project');
  assert.match(root.textContent,/Field No. 8/);
  click('research');
  assert.match(root.textContent,zh?/同一官网/:/same site/i);
  click('research');click('skip');click('project');
  assert.match(root.textContent,/1,200/);
  assert.match(root.textContent,zh?/3 家/:/3 companies/);
  assert(!root.all().some(x=>x.dataset.choice==='transfer'));
  click('budget');
  assert.match(root.textContent,zh?/再选一次/:/try again/i);
  click('specs');click('transfer');
  assert.match(root.textContent,zh?/1 个项目/:/1 project/);
  assert.match(root.textContent,zh?/内托/:/insert/i);
  assert.match(root.textContent,zh?/重试 2 次/:/2 retries/i);
  assert.match(root.textContent,zh?/用时/:/seconds/i);
  assert(!root.all().some(x=>x.dataset.choice==='transfer'));
  click('reset');
  assert(!root.textContent.includes('Estuary House'));
  click('begin');click('research');click('research');click('skip');click('project');click('specs');click('transfer');
  assert.match(root.textContent,zh?/重试 0 次/:/0 retries/i);
  assert.doesNotMatch(js,/\b(?:fetch|XMLHttpRequest|localStorage|sessionStorage|sendBeacon|gtag|innerHTML|location)\b/);
});
test('practice is present exactly once per tools page with the right language',()=>{
  for (const [prefix,lang] of [['','en'],['zh/','zh']]) {
    const html=readFileSync(new URL('../dist/'+prefix+'tools/index.html',import.meta.url),'utf8');
    assert.equal(html.split('id="bn-practice"').length,2);
    assert(html.includes('data-lang="'+lang+'"'));
    assert(html.includes('/assets/lead-practice.js?v='));
    assert(html.includes('/assets/lead-practice.css?v='));
    const locked=readFileSync(new URL('../dist/'+prefix+'download/index.html',import.meta.url),'utf8');
    assert(!locked.includes('bn-practice'));
    assert(locked.includes('id="bnDlWinBtn"') && locked.includes('id="bnDlMacBtn"'));
    assert(locked.includes('href="/'+prefix+'tools"'));
    assert(html.includes('id="email-copy-checker"') && html.includes('id="bnPlaybookEmailForm"'));
    assert(!html.includes('110%') && !html.includes('v3.2.0'));
    for(const link of ['domain-health-checker','spf-dmarc-record-generator','cold-email-deliverability-checker',
      'ramp-up-calculator','export-quote-fob-cif-calculator','container-cbm-load-calculator','send-time-window-planner']){
      assert(html.includes('href="/'+prefix+'tools/'+link+'"'),link);
    }
  }
});

const runtime=readFileSync(new URL('../public/assets/tools-hub.js',import.meta.url),'utf8');
for(const [code,saved,id,ok] of [
  [503,true,'BN-20261221-000000000000',false],
  [200,false,'BN-20261221-000000000000',false],
  [200,true,'BN-20261221-000000000000',true],
  [200,true,'unsafe',false],
  [200,true,undefined,false]
])test('playbook requires durable receipt '+code+' '+saved+' '+id,async()=>{
  const status={}, button={},input={value:'reader@example.test'}, events=[];
  const form={dataset:{lang:'en'},action:'https://buyernova.com/api/contact',reportValidity:()=>true,
    addEventListener:(k,fn)=>form[k]=fn,
    reset(){input.value=''},elements:{email:input,_gotcha:{value:''}}};
  const document={getElementById:key=>({bnPlaybookEmailForm:form,bnPlaybookStatus:status,
    bnPlaybookEmailSubmit:button})[key]||null};
  let n=0;
  const fetch=async()=>{n++;return {ok:code===200,json:async()=>({ok:true,saved,id})}};
  vm.runInNewContext(runtime,{document,fetch,window:{gtag:(...v)=>events.push(v)}});
  await Promise.all([0,1].map(()=>form.submit({preventDefault(){}})));
  assert.equal(n,1);assert.equal(input.value==='',ok);assert.equal(events.length,Number(ok));
  assert.equal(button.disabled,false);
  assert(!JSON.stringify(events).includes('example.test'));
  if(ok)assert.match(status.textContent,/BN-/);
  else assert(!status.textContent.includes('BN-'));
});

// Regression: a missing status argument used to make classList.add receive a phrase with spaces.
for (const lang of ['zh','en']) test('copy checker renders length and links, '+lang,()=>{
  const app=readFileSync(new URL('../lib/email-quick.js',import.meta.url),'utf8');
  const script=app.slice(app.indexOf('const qecRoot ='));
  function element(){
    const classes=new Set(), elements=new Map(), events=new Map();
    return {
      value:'',textContent:'',classes,events,style:{},
      getAttribute(){return lang==='zh'?'1':'0'},
      querySelector(key){if(!elements.has(key))elements.set(key,element());return elements.get(key);},
      addEventListener(key,fn){events.set(key,fn);},
      classList:{
        add(token){assert(!/\s/.test(token),'bad CSS status token');classes.add(token);},
        remove(...tokens){for (const v of tokens)classes.delete(v);}
      }
    }
  }
  const nodes=element(),get=id=>nodes.querySelector(id);
  const document={getElementById:get};
  vm.runInNewContext(script,{document, window:{addEventListener(){}}, reviewState,reviewCard,SAMPLE_PRESETS,renderResultCta,clearTimeout},{timeout:1000});
  const badge=id=>get('qecMetric'+id),value=id=>badge(id).querySelector('.qec-metric-val').textContent;
  for(const n of [80,40,158]){
    get('qecSubject').value='Mock';
    get('qecBody').value=('item '.repeat(n)).trim();
    get('qecAnalyzeBtn').events.get('click')();
    assert.match(value('Words'),new RegExp(String(n)));
    assert(badge('Words').classes.has(n===80?'is-pass':n===40?'is-warn':'is-fail'));
    assert(badge('Links').classes.has('is-warn'));
    assert.equal(badge('Words').classes.size,1);
    const state=reviewState({subject:'Mock',body:get('qecBody').value},lang==='zh');
    assert.equal(get('qecGradePill').textContent,state.label);
    assert.equal(get('qecScoreNum').textContent,String(state.res.score));
  }
  get('qecSampleBtn').events.get('click')();
  assert(value('Words')&&value('Links'));
  get('qecCleanBtn').events.get('click')();
  assert(badge('Words').querySelector('.qec-metric-sub').textContent);
});
