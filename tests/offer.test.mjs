import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { PLANS } from '../lib/license.js';
import { onRequestPost } from '../functions/api/checkout.js';

const read = p => fs.readFileSync(new URL('../'+p, import.meta.url), 'utf8');
const offers = JSON.parse(read('data/pricing.json'));
const product = read('scripts/creem-provision.mjs');
const rates = {trial:[9,39], monthly:[29,199], pro:[199,1280], team:[499,2980]};
test('A card always represents one real licence, amount, term and transfer budget', () => {
  assert.deepEqual(offers.map(o=>o.id), Object.keys(PLANS));
  assert.deepEqual(Object.keys(PLANS), Object.keys(rates));
  assert.match(product,/currency: 'USD'/);
  for(const {id,days,hours,seats,transfers,dailyCap,...row} of offers) {
    assert.deepEqual({days,hours,seats,transfers,cap:dailyCap}, (({tier,...terms})=>terms)(PLANS[id]));
    const suffix = days===365 ? 'Annual' : id==='monthly' ? 'Monthly' : 'Pass';
    assert.deepEqual(['Usd','Cny'].map(cc=>row['price'+cc+suffix]),rates[id]);
    assert.equal(Object.keys(row).filter(x=>/^price/.test(x)).length,2);
    const line=product.split('\n').find(x=>x.includes("plan: '"+id+"'"));
    assert.equal(Number(line.match(/price: (\d+)/)[1]),rates[id][0]*100);
  }
});
test('Pricing and home can be used without JS. Every visible offer has its own working deep link', () => {
  for(const pfx of ['', '/zh']) for(const sub of ['', '/pricing']){
    const html = read('dist'+pfx+sub+'/index.html');
    assert.doesNotMatch(html,/data-cycle=|(?:¥450|\$69)\s*(?:\/|<small)|(?:省\s*46%|Save 43%)/);
    assert.match(html,/id="priceBasis"/);
    const schemas = [...html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)].map(m=>JSON.parse(m[1]));
    const apps = schemas.flatMap(s=>s['@graph']||[s]).filter(s=>s.offers?.['@type']==='AggregateOffer');
    assert(apps.length);
    for(const {offers:summary} of apps){
      assert.equal(Number(summary.offerCount), offers.length);
      assert.equal(Number(summary.lowPrice),9);
      assert.equal(Number(summary.highPrice),499);
      assert.equal(summary.priceCurrency,'USD');
    }
    if(sub) assert.match(html,/<figure id="tier-cost-comparison" class="offer-table">/);
    for(const [id,[usd,cny]] of Object.entries(rates)) {
      const start=html.indexOf('id="'+id+'" data-offer="'+id+'"');
      assert(start>0,sub+id);
      const card=html.slice(start,html.indexOf('</a>',start));
      assert(card.includes('href="'+pfx+'/activate?plan='+id+'"'));
      assert(card.includes('data-direct-checkout="'+id+'"'));
      assert(card.includes('data-usd="$'+usd.toLocaleString('en-US')+'"'));
      assert(card.includes('data-cny="¥'+cny.toLocaleString('en-US')+'"'));
      assert(card.includes('aria-describedby="priceBasis '));
    }
  }
  assert.doesNotMatch(read('public/assets/app.js'),/\bcurCycle\b|\[data-cycle\]/);
});
test('Checkout uses the corresponding product even if a different display currency is preferred',async t=>{
  const products=Object.fromEntries(Object.keys(rates).map(id=>['CREEM_PRODUCT_'+id.toUpperCase(),'sample-'+id]));
  const seen=[];
  t.mock.method(globalThis,'fetch',async(_,init)=>{
    const d=JSON.parse(init.body); seen.push([d.product_id,d.metadata.plan]);
    return Response.json({id:'sample',checkout_url:'https://www.creem.io/checkout/example'});
  });
  for (const plan of Object.keys(rates)) {
    const res=await onRequestPost({request:{json:async()=>({plan,lang:'zh'})},env:{...products,CREEM_API_KEY:'fixture'}});
    assert.equal(res.status,200);
  }
  assert.deepEqual(seen,Object.keys(rates).map(id=>['sample-'+id,id]));
});
test('Provider failure logs only status. No provider body or personal details in logs or replies',async t=>{
  const seen=[];
  t.mock.method(console,'log',(...args)=>seen.push(args.join(' ')));
  t.mock.method(globalThis,'fetch',async()=>Response.json({error:'private-fixture@example.invalid'},{status:409}));
  const r=await onRequestPost({request:{json:async()=>({plan:'team'})},env:{CREEM_PRODUCT_TEAM:'fixture',CREEM_API_KEY:'fixture'}});
  assert.equal(r.status,502);
  assert.doesNotMatch(await r.text()+JSON.stringify(seen),/private-fixture/);
});
