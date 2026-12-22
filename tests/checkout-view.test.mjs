// Exercise the browser's request and receipt presentation. No live payments.
import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';

const script=readFileSync(new URL('../public/assets/app.js',import.meta.url),'utf8');
function part(start, end) {
  const a=script.indexOf(start);
  const b=script.indexOf(end,a+1);
  assert(a>0 && b>a);
  return script.slice(a,b);
}
test('previous link is never an implicit binding when an ID is cleared or absent',async()=>{
  const original='BRM-1111-1111-1111', sent=[];
  const run=vm.runInNewContext(part('const MID_RE =','function checkMid(')+
    part('async function launchDirectCheckout(', "document.querySelectorAll('[data-direct-checkout]")+';launchDirectCheckout',{
      midParam:original,isZh:false,window:{location:{}},
      fetch:async (url,opt)=>{
        assert.equal(url,'/api/checkout');
        sent.push(JSON.parse(opt.body).mid);
        return {ok:false,json:async()=>({error:'simulation'})};
      }
    });
  for(const opt of [{mid:''},{},{mid:'brm222233334444'},{mid:original}])await run('trial',null,opt);
  assert.deepEqual(sent,['','','BRM-2222-3333-4444',original]);
});

async function display(response,zh=false,ok=true){
  const nodes={};
  let polls=0;
  const pending=[];
  const context={
    isZh:zh,
    window:{location:{search:'?fixture'}},
    document:{getElementById(id){
       const hidden=['orderCodeBox','orderLegacyCodeWrap'].includes(id);
       return nodes[id]??={style:{display:hidden?'none':''},value:'',open:false,textContent:'',addEventListener(){}};
    }},
    fetch:async url=>{assert.equal(url,'/api/order');polls++;return {ok,status:ok?200:400,json:async()=>response}},
    setTimeout:fn=>pending.push(fn)
  };
  vm.runInNewContext(part('const successBox =','/* 8.'),context);
  await new Promise(resolve=>setImmediate(resolve));
  return {nodes,polls,pending};
}
test('offline-only receipt is visible, opened, and has the correct instructions',async()=>{
  for(const zh of [true,false]){
    const {nodes:x,pending}=await display({status:'issued',ok:true,code:'offline fixture'},zh);
    assert.equal(pending.length,0);
    assert.equal(x.orderLegacyCodeWrap.style.display,'block');
    assert.equal(x.orderLegacyCodeWrap.open,true);
    assert.equal(x.orderPassWrap.style.display,'none');
    assert.equal(x.orderPassSteps.hidden,true);
    assert.equal(x.orderCode.value,'offline fixture');
    assert.match(x.orderStatusText.textContent,/BRK1/);
  }
});
test('ready with online activation pass, optional offline code collapsed',async()=>{
  for (const code of ['', 'sample']){
    const {nodes:x,pending}=await display({status:'ready',ok:true,pass_code:'sample pass',code});
    assert.equal(pending.length,0);
    assert.equal(x.orderCodeBox.style.display,'block');
    assert.equal(x.orderPassWrap.style.display,'block');
    assert.equal(x.orderPassSteps.hidden,false);
    assert.equal(x.orderPassCode.value,'sample pass');
    assert.equal(x.orderLegacyCodeWrap.style.display,code?'block':'none');
    assert.equal(x.orderLegacyCodeWrap.open,false);
  }
});
test('missing or negative confirmation never displays a code or asserts payment',async()=>{
  for(const body of [
    {ok:true,status:'processing'}, {ok:true,status:'refunded'}, {ok:true,status:'manual'},
    {ok:false,status:'issued',code:'fixture'}, {ok:true,status:'ready',pass_code:['wrong shape']},
    {ok:true,status:'issued',pass_code:'   '},{status:'issued',code:'fixture'}
  ]){
    const {nodes:x}=await display(body);
    assert.equal(x.orderCodeBox.style.display,'none');
    assert.doesNotMatch(x.orderStatusText.textContent,/payment received|payment success|pass is ready/i);
  }
  const {nodes:x}=await display({ok:true,status:'issued',code:'fixture'},false,false);
  assert.equal(x.orderCodeBox.style.display,'none');
});
