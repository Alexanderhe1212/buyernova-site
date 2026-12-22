import assert from 'node:assert/strict';
import { test } from 'node:test';
import { compare, usd } from '../public/assets/quote-compare.mjs';

const sample = {
  units: '2000',
  priceA: '1.25', extraA: '.15', feeA: '150', waiveA: true,
  priceB: '1.36', extraB: '0', feeB: '230', waiveB: true
};
const run = overrides => compare({...sample, ...overrides});
test('published example, first and repeat order in cents, delta A minus B', () => {
  assert.deepEqual(run(), {first: [295000n,295000n,0n], repeat: [280000n,272000n,8000n]});
  assert.equal(usd(295000n),'$2,950.00');
  assert.equal(usd(-1n),'-$0.01');
  assert.equal(usd(0n),'$0.00');
});
test('each bidder may confirm a waiver independently', () => {
  assert.deepEqual(run({waiveB:false}).repeat,[280000n,295000n,-15000n]);
  assert.deepEqual(run({waiveA:false}).repeat,[295000n,272000n,23000n]);
  const both = run({waiveA:false,waiveB:false});
  assert.deepEqual(both.first,both.repeat);
  for (const x of ['false',false+0,null,undefined]) assert.deepEqual(run({waiveA:x}),{error:'waiveA'});
});
test('no missing, abbreviated, invalid, formatted or over-limit inputs become zero', () => {
  for (const v of [null,'',2,'+3','0','0002','1.1','1e4','2,000','1000001','1 2','１']) assert.deepEqual(run({units:v}),{error:'units'});
  for (const k of ['priceA','extraA','feeA','priceB','extraB','feeB']) {
    for (const v of ['','  ',null,undefined,1,NaN,'.','x','-1','5%','3,00','2e4','01.25','3.','2.00001','1000000','Infinity']) {
      assert.deepEqual(run({[k]:v}),{error:k});
    }
    if (k.startsWith('fee')) assert.deepEqual(run({[k]:'1.255'}),{error:k});
    else assert.deepEqual(run({[k]:'100000.01'}),{error:k});
    if (k.startsWith('price')) assert.deepEqual(run({[k]:'0.000'}),{error:k});
  }
});
test('extend combined price before rounding once, half up to cents', () => {
  for (const [priceA,extraA,expected] of [['.0001','.0048',0n],['.0001','.0049',1n],['.0049','.0049',1n],['1.005','0',101n]]) {
    assert.equal(run({units:'1',priceA,extraA,feeA:'0'}).first[0],expected);
  }
  assert.equal(usd(run({priceA:'1.2539',extraA:'0',feeA:'0'}).first[0]),'$2,507.80');
});
test('limits, swapped offers, every quantity on either side of a tie', () => {
  const h = run({units:'1000000',priceA:'99999.9999',extraA:'99999.9999',feeA:'999999.99'});
  assert.equal(usd(h.first[0]),'$200,000,999,799.99');
  const swap={priceB:sample.priceA,priceA:sample.priceB,extraB:sample.extraA,extraA:sample.extraB,feeA:sample.feeB,feeB:sample.feeA};
  for (let n=1;n<=5000;n++){
    const units=String(n), a=run({units}), b=run({...swap,units});
    assert.equal(a.first[2],BigInt(n*4-8000));
    assert.equal(b.first[2],-a.first[2]);
    assert.equal(b.repeat[2],-a.repeat[2]);
  }
});
