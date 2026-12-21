import test from 'node:test';
import assert from 'node:assert/strict';
import * as api from '../functions/api/contact.js';

const token = 'synthetic-local-test-token';
const input = { name: 'Example Team', email: 'desk@buyer.example', message: 'Testing a local demo request.' };

function memory() {
  const data = new Map();
  return {
    data,
    get: async key => data.get(key)?.data ?? null,
    list: async ({prefix, cursor}) => {
      const keys = [...data].filter(([key])=>key.startsWith(prefix)).sort();
      const i = Number(cursor) || 0;
      const part = keys.slice(i,i+25);
      return {keys:part.map(([name,v])=>({name,metadata:v.options.metadata})), list_complete:i+25>=keys.length,cursor:String(i+25)};
    },
    put: async (key,value,options={}) => { data.set(key,{data: JSON.parse(value),options}); },
    delete: async () => assert.fail('sync cannot delete inquiries'),
  };
}

function make(kv, method='GET', body, isPrivate=true, extra='') {
  const headers = {'Content-Type':'application/json'};
  if(isPrivate) headers['X-BuyerNova-Sync-Token']=token;
  return {request:new Request('https://buyernova.com/api/contact'+extra,{method,headers,body:body?JSON.stringify(body):undefined}),env:{SYNC_TOKEN:token,BUYERNOVA_LEADS:kv}};
}

test('no false success on unbound or unavailable storage',async()=>{
  for (const kv of [undefined,{put:async()=>{throw new Error('fixture unavailable');}}]) {
    const res=await api.onRequestPost(make(kv,'POST',input,false));
    assert.equal(res.status,503);
    const out=await res.json();
    assert.equal(out.ok,false);
    assert(!out.id && !out.mailto_url);
  }
});

test('reject malformed bodies and honeypots before storage',async()=>{
  const kv=memory();
  for (const body of [{},[],{...input,email:''},{...input,_gotcha:'trap'},{...input,email:'not-an-email'},{...input,message:'a'.repeat(2100)}]) {
    const res=await api.onRequestPost(make(kv,'POST',body,false));
    assert.equal((await res.json()).ok,false);
  }
  assert.equal(kv.data.size,0);
});

test('successful save returns minimal receipt, sanitizes attribution and omits raw request logs',async t=>{
  const kv=memory();
  const log=t.mock.method(console,'log',()=>{});
  const req={...input,first_touch_attribution:JSON.stringify({cat:'ai_search',entry:'/tools/domain-health-checker',ref:'https://example.com/a?email=fixture-private',utm_source:'desk@buyer.example'})};
  const res=await api.onRequestPost(make(kv,'POST',req,false));
  const data=await res.json();
  assert(res.ok && data.ok && data.saved);
  assert.match(data.id,/^BN-\d{8}-[A-Z0-9]{12,32}$/);
  assert.equal(kv.data.size,1);
  assert(!JSON.stringify(data).includes(input.email));
  assert.equal(log.mock.callCount(),0);
  const stored=[...kv.data.values()][0];
  assert.equal(stored.data.ticket_id,data.id);
  assert.equal(stored.options.expirationTtl,90*86400);
  assert(!stored.data.first_touch_attribution.includes('fixture-private'));
  assert(!stored.data.first_touch_attribution.includes('@'));
  assert.equal(JSON.parse(stored.data.first_touch_attribution).cat,'ai_search');
});

test('no shared mutable index to lose records during parallel inserts; no delete-on-GET',async()=>{
  const kv=memory();
  await Promise.all(Array.from({length:62},()=>api.onRequestPost(make(kv,'POST',input,false))));
  const get=async()=> (await api.onRequestGet(make(kv))).json();
  assert.equal(kv.data.size,62);
  assert(!kv.data.has('leads:index'));
  const page=await get();
  assert.equal(page.receipt_v,2);
  assert.equal(page.items.length,50);
  const keys=page.items.map(i=>i.kv_key);
  const obsolete=await api.onRequestGet(make(kv,'GET',null,true,'?ack='+encodeURIComponent(keys.join(','))));
  assert.equal(obsolete.status,405);
  assert.equal((await get()).items.length,50);
  for(let i=0;i<2;i++) {
    const res=await api.onRequestPut(make(kv,'PUT',{received:keys}));
    assert.deepEqual(await res.json(),{ok:true,acked:true,count:50});
    assert.equal((await get()).items.length,12);
    assert.equal(kv.data.size,62);
    assert.equal(kv.data.get(keys[0]).data.message,input.message);
    assert(kv.data.get(keys[0]).options.expiration<=Math.floor(Date.now()/1000)+90*86400);
  }
});

test('private response is not cached; stale index never hides older leads',async()=>{
  const kv=memory();
  await kv.put('leads:index','["lead:missing"]');
  await api.onRequestPost(make(kv,'POST',input,false));
  const saved=await api.onRequestGet(make(kv));
  assert.match(saved.headers.get('Cache-Control'),/no-store/);
  assert.equal((await saved.json()).items.length,1);
  assert.equal((await api.onRequestGet(make(kv,'GET',null,false))).status,401);
  assert.equal((await api.onRequestPut(make(kv,'PUT',{received:[]},false))).status,401);
  assert.equal((await api.onRequestPut(make(kv,'PUT',{received:['unrelated:key']}))).status,400);
  assert.equal((await api.onRequestPut(make(kv,'PUT',{received:['lead:2026-12-01T00:00:00.000Z:BN-20261201-DEMO']}))).status,409);
});

test('health probe uses no customer keys and returns only service indicators',async()=>{
  const kv = {
    get: async key=>{assert.equal(key,'health:connection');return null;},
    list:async()=>assert.fail('probe must not list real inquiries')
  };
  const response = await api.onRequestGet(make(kv,'GET',null,true,'?health=1'));
  assert.deepEqual(await response.json(),{ok:true,kv_bound:true,receipt_v:2});
  assert.equal((await api.onRequestGet(make(kv,'GET',null,false,'?health=1'))).status,401);
});
