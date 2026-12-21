import test from 'node:test';
import assert from 'node:assert/strict';
import {estimate, exportRows, equipment} from '../public/assets/load-estimate.mjs';

const demo={l:50,w:40,h:35,kg:18,n:260,lcl:85,gp:1450,hq:2350,upright:true};
test('reproducible sample with correct W/M crossover',()=>{
  const r=estimate(demo);
  assert.equal(r.cbm,18.2);
  assert.equal(r.unit,0.07);
  assert.equal(r.gross,4680);
  assert.equal(r.wm,18.2);
  assert.equal(r.lclCost,1547);
  assert.equal(r.containers[0].count,1);
  assert.equal(r.containers[0].cost,1450);
  assert.equal(r.containers[0].breakEven.toFixed(2),'17.06');
  assert.equal(r.containers[1].cost,null);
  assert.equal(r.containers[2].cost,2350);
});
test('cartons are indivisible, payload and a narrow door can govern even with spare CBM',()=>{
  const heavy=estimate({...demo,l:10,w:10,h:10,kg:1000,n:57});
  assert.equal(heavy.wm,57);
  assert.equal(heavy.containers[0].count,3);
  assert.equal(heavy.containers[0].capacity,28);
  assert.equal(heavy.containers[0].breakEven,null);
  const tall=estimate({...demo,h:230});
  assert.equal(tall.containers[0].capacity,0);
  assert.equal(tall.containers[0].cost,null);
  assert(tall.containers[2].capacity>0);
  assert(estimate({...demo,h:230,upright:false}).containers[0].capacity>0);
});
test('unknown rates do not become zero or a recommendation',()=>{
  const r=estimate({...demo,lcl:'',gp:'',hq:''});
  assert.equal(r.lclCost,null);
  assert(r.containers.every(c=>c.cost===null && c.breakEven===null));
  assert(!exportRows(r).flat().includes('NaN'));
});
test('invalid inputs are rejected without falling back silently',()=>{
  for (const row of [{kg:0},{n:1.5},{n:''},{w:-1},{l:'40 cm'},{l:'Infinity'},{h:1.234},{gp:-2},{lcl:0},{kg:'nan'}]) {
    assert.throws(()=>estimate({...demo,...row}),RangeError);
  }
});
test('decimal boundaries, orientation, freight sheets and raw values remain consistent',()=>{
  assert.equal(equipment.length,3);
  const r=estimate({...demo,l:59,w:23.4,h:22.92,kg:0.75,n:1000});
  assert.equal(r.containers[0].capacity,1000);
  assert.equal(r.containers[0].count,1);
  assert.equal(r.gross,750);
  const csv=exportRows(r).map(row=>row.join(',')).join('\n');
  assert.match(csv,/20GP/);
  assert.match(csv,/59/);
  assert.match(csv,/USD/);
  assert.match(csv,/hapag-lloyd/);
});
