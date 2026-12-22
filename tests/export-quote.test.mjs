import {test} from 'node:test';
import assert from 'node:assert/strict';
import {examples, calculate, preview, amount, percent} from '../public/assets/export-quote.mjs';

const run = patch => calculate({...examples.fcl,...patch});
const ext = row => [row.unit, row.total];
test('reproducible example values in USD ten-thousandths and cents',()=>{
  const fixtures = {
    fcl: [[64103n,1282060n],[66952n,1339040n],[74448n,1488960n],4914n],
    lcl: [[107408n,537040n],[113519n,567595n],[123527n,617635n],2038n],
    oem: [[31335n,3133500n],[32148n,3214800n],[34844n,3484400n],9582n]
  };
  for (const [key,want] of Object.entries(fixtures)){
    const r=calculate(examples[key]);
    assert.deepEqual(r.errors,[]);
    assert.deepEqual([ext(r.EXW),ext(r.FOB),ext(r.CIF),r.CIF.cover],want);
    assert.equal(r.AIR,undefined);
    assert.equal(r.CIF.profit,r.CIF.total-r.CIF.cover-r.costs.freight-r.costs.origin);
  }
  const r=run();
  assert.equal(amount(r.FOB.unit,4),'6.6952');
  assert.equal(amount(r.FOB.total),'13,390.40');
  assert.equal(percent(r.FOB.profit,r.FOB.total),'22.00%');
  assert.equal(percent(2n,3n),'66.67%');
  assert.equal(percent(-99n,100n),'-99.00%');
  assert.equal(percent(0n,0n),'—');
});
test('air uses a flat premium and never emits a maritime term',()=>{
  const r=calculate({...examples.air,ins:'non-applicable'});
  assert.deepEqual(r.errors,[]);
  assert.equal(r.FOB,undefined);
  assert.equal(r.CIF,undefined);
  assert.equal(r.AIR.cover,0n);
  assert.deepEqual(ext(r.AIR),[289612n,868836n]);
  assert.equal(preview(r,'CIF',false),'');
  assert.match(preview(r,'AIR',true),/空运/);
  assert.doesNotMatch(preview(r,'AIR',false),/\b(?:CIF|FOB|Incoterms)\b/i);
  const extra=calculate({...examples.air,airFee:'100.00'});
  assert.equal(extra.AIR.cover,10000n);
  assert.equal(extra.AIR.total,878835n);
});
test('incomplete rates and ports only block dependent alternatives',()=>{
  const noPort=run({port:''});
  assert.deepEqual(noPort.errors,['port']);
  assert(noPort.EXW && !noPort.FOB && !noPort.CIF);
  assert.equal(preview(noPort,'FOB',true),'');
  for (const f of ['freight','ins']){
    const r=run({[f]:''});
    assert.deepEqual(r.errors,[f]);
    assert(r.EXW&&r.FOB&&!r.CIF);
    assert.equal(preview(r,'CIF',false),'');
  }
  for (const f of ['cost','qty','fx','margin']){
    const r=run({[f]:''});
    assert(!r.EXW&&!r.FOB&&!r.CIF);
    assert.equal(preview(r,'EXW',false),'');
  }
  assert.equal(calculate({...examples.air,airFee:''}).AIR,undefined);
  assert.deepEqual(run({mode:'AIRBORNE'}).errors,['mode']);
});
test('blank, negative, unbounded or partial numbers are never guessed',()=>{
  const zeros=new Set(['qty','cost','fx','ins']);
  for(const k of ['qty','cost','fx','port','freight','margin','ins','airFee']){
    const f=k==='airFee'?examples.air:examples.fcl;
    for(const value of ['',' ',undefined,null,'-1.5',NaN,false,'1e4','1abc','1,310','3.','0.00001','1/2','+4','003','<img>','9'.repeat(200)]){
      assert.deepEqual(calculate({...f,[k]:value}).errors,[k]);
    }
    if (zeros.has(k)) assert.deepEqual(calculate({...f,[k]:'0'}).errors,[k]);
  }
  for(const [k,x] of Object.entries({qty:'2.1',cost:'10000000.01',fx:'101',margin:'85.01',ins:'10.0001',port:'0.001',freight:'10000001'})) {
    assert.deepEqual(run({[k]:x}).errors,[k]);
  }
  assert.deepEqual(run({fx:'.0999'}).errors,['fx']);
  assert.deepEqual(run({qty:'100000001'}).errors,['qty']);
});
test('copy is a fixed list of public fields. No input echoes, hidden charges or internal fallback',()=>{
  const r=run({other:'sensitive',customer:'someone'});
  for (const zh of [true,false]) for (const kind of ['EXW','FOB','CIF']){
    const txt=preview(r,kind,zh);
    assert(txt.includes(kind) && txt.includes(amount(r[kind].unit,4)) && txt.includes(amount(r[kind].total)));
    assert(!txt.match(/margin|profit|exchange|内部|毛利|成本|人民币|汇率|CNY|brand|@|%|sensitive|someone|https?:|1,450|3,200|7\.20/i),txt);
    for (const other of ['EXW','FOB','CIF'].filter(k=>k!==kind)) assert(!txt.includes(other));
    assert.match(txt,zh?/试算/:/estimate/i);
  }
  for(const k of ['constructor','__proto__','costs','all',null,false,'']) assert.equal(preview(r,k,false),'');
});
test('the displayed unit extends to the total even for odd quantities and large totals',()=>{
  for (const qty of ['1','2','3','7','127','1001','99991','100000000']){
    for (const cost of ['0.0100','1.2539','3.005','10000000']){
      const r=run({qty,cost,fx:'7.2086',margin:'85'});
      assert.deepEqual(r.errors,[]);
      for (const k of ['EXW','FOB','CIF']){
        const q=r[k];
        assert.equal(q.total, (q.unit*BigInt(qty)+50n)/100n);
        assert(q.unit>0n&&q.total>0n);
        assert(!amount(q.total).includes('e'));
      }
    }
  }
  const r=run({cost:'1.2539',port:'0',freight:'0',fx:'1',margin:'0'});
  assert.deepEqual(ext(r.EXW),[12539n,250780n]);
  assert.equal(run({cost:'1.005',qty:'1',fx:'1',margin:'0'}).EXW.total,101n);
});
test('sub-cent orders are rejected instead of returning a zero-dollar proposal',()=>{
  const r=run({qty:'1',cost:'.01',fx:'100',margin:'0',port:'0',freight:'0'});
  assert(!r.EXW&&!r.FOB&&!r.CIF);
  assert(r.errors.includes('precision'));
  assert.equal(preview(r,'EXW',true),'');
});
