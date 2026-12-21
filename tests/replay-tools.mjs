/** Offline classification test. No resolvers or real domains are contacted. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {estimate} from '../public/assets/load-estimate.mjs';
const originalFetch=globalThis.fetch;
const inputs=['MX','TXT','_dmarc','default','google','selector1','selector2','qq','k1','s1'];
const labels=['mx','spf','dmarc','dkim'];
const replies={unavailable:{Status:2},truncated:{Status:0,TC:true},refused:{Status:5}};
const request=new Request('https://offline.example/api/domain-check?domain=mail.example');
let trace,pattern,bad;
globalThis.fetch=async raw=>{
 const u=new URL(raw);
 const domain=u.searchParams.get('name');
 const key=domain==='mail.example'?u.searchParams.get('type'):domain.split('.')[0];
 trace.push(key);
 if (u.hostname!=='cloudflare-dns.com'||!domain.endsWith('mail.example')||!inputs.includes(key)) throw Error('unexpected mock input');
 return Response.json((pattern>>inputs.indexOf(key))&1?bad:{Status:0,Answer:[]});
};
const {onRequestGet}=await import('../functions/api/domain-check.js');
const counts={},rows=[['failure_family','mask','core_answers','selector_answers','http','classification','mx','spf','dmarc','dkim','score_supplied']];
for(const [test,failed] of Object.entries(replies)){
 counts[test]={all_complete:0,incomplete:0,no_core:0};
 bad=failed;
 for(pattern=0;pattern<1024;pattern++){
  trace=[];
  const response=await onRequestGet({request});
  const data=await response.json();
  assert.deepEqual([...trace].sort(),[...inputs].sort());
  const missing=inputs.filter((_,i)=>pattern&(2**i));
  const core=['MX','TXT','_dmarc'].filter(s=>!missing.includes(s)).length;
  const selectors=inputs.slice(3).filter(k=>!missing.includes(k)).length;
  const state=core===0?'no_core':!missing.length?'all_complete':'incomplete';
  const statuses=labels.map(k=>data.checks?.[k]?.status||'unscored');
  const numeric=typeof data.score==='number';
  assert.equal(numeric,state==='all_complete');
  if (core===0){
   assert.equal(response.status,502);assert.equal(data.ok,false);
  }else{
   assert.equal(response.status,200);
   assert.equal(data.ok,true);
   let expected=inputs.slice(0,3).map(k=>missing.includes(k)?'unknown':'fail');
   expected.push(selectors===7?'warn':'unknown');
   assert.deepEqual(statuses,expected);
   if(missing.length){assert.equal(data.grade,'incomplete');assert.equal(data.score,null)}
   for(const check of Object.values(data.checks))assert.equal(check.recommendation,null);
  }
  counts[test][state]++;
  rows.push([test,'mask-'+pattern.toString(2).padStart(10,'0'),core,selectors,response.status,state,...statuses,numeric]);
 }
}

globalThis.fetch=originalFetch;
const csv=table=>table.map(row=>row.join(',')).join('\n')+'\n';
function compare(name,data) {
  const url=new URL('../public/assets/'+name,import.meta.url);
  const text=csv(data);
  assert(!/^[+=@-]/m.test(text));
  if(process.argv.includes('--write'))fs.writeFileSync(url,text);
  const actual=fs.readFileSync(url,'utf8');
  assert(actual===text,'Regenerate and review the evidence for '+name);
}
for (const entry of Object.values(counts)) {
  assert.deepEqual(entry,{all_complete:1,incomplete:895,no_core:128});
}
compare('dns-synthetic-20261221.csv',rows);
const cartonRows=[['example','upright','length_cm','width_cm','height_cm','cartons','gross_kg_per_carton','equipment',
  'total_m3','total_kg','grid_length','grid_width','layers','limit','capacity_per_container','containers','constraint']];
for (const [example,l,w,h,kg,n] of [['carton',50,40,30,10,20],['tall',55,42,230,39,240],['tight',120,58.75,110,5,61],['tight',120,58.76,110,5,61],['tight',120,58.8,110,5,61]]){
 for (const upright of [true,false]){
  const run=estimate({l,w,h,kg,n,upright});
  if(example==='carton')assert.equal(Number(run.cbm.toFixed(3)),1.2);
  else if (example==='tall'){
    assert.deepEqual([run.gross,Number(run.cbm.toFixed(3))],[9360,127.512]);
    assert.deepEqual(run.containers.map(c=>c.capacity),upright?[0,0,112]:[56,112,126]);
    assert.deepEqual(run.containers.map(c=>c.count),upright?[null,null,3]:[5,3,2]);
  }
  if (example==='tight'&&upright)assert.equal(run.containers[2].count,w===58.75?1:2);
  for(const c of run.containers){
    const grid=c.grid.length ? c.grid : ['', '', ''];
    cartonRows.push([example,upright,l,w,h,n,kg,c.name,run.cbm.toFixed(3),run.gross,...grid,c.weightLimit,c.capacity,c.count??'',c.binding]);
  }
 }
}
compare('carton-model-20261221.csv',cartonRows);
for(const p of ['tools','zh/tools']){
 const html=fs.readFileSync(new URL('../dist/'+p+'/index.html',import.meta.url),'utf8');
 for(const fact of ['127.512','9,360','112','126','895','128','3,072','dns-synthetic-20261221.csv','carton-model-20261221.csv']){
   assert(html.includes(fact),p+' does not explain '+fact);
 }
}
console.log('Recomputed both downloadable tables. All requests used synthetic responses.');
