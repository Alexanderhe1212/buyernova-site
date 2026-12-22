import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { plan, report, points, PRESETS } from '../public/assets/review-plan.mjs';

const defaults={boxes:2,start:30,increment:10,ceiling:100,weeks:6};
test('default weekly example represents one mailbox separately from team reviews',()=>{
  const rows=plan(defaults);
  assert.deepEqual(rows.map(r=>[r.day,r.teamDay,r.week,r.total,r.recovery,r.pause]),[
    [30,60,300,300,5,10],[40,80,400,700,7,13],[50,100,500,1200,8,16],
    [60,120,600,1800,10,19],[70,140,700,2500,11,22],[80,160,800,3300,13,25]
  ]);
});
test('the demo uses strictly above and a rounded single-mailbox percentage',()=>{
  assert.deepEqual(points(100),{recovery:4,pause:7});
  assert.deepEqual(points(150),{recovery:5,pause:10});
  assert.deepEqual(points(15),{recovery:null,pause:null});
  assert.deepEqual(points(730),{recovery:23,pause:45});
  for(const n of [0,1.5,'20',-1,751,NaN])assert.throws(()=>points(n),RangeError);
});
test('input limits are checked, including blanks, fractions, negatives and unsupported horizons',()=>{
  for(const [key,values] of Object.entries({
    boxes:[0,21,'1','',null],start:[0,101,30.5,Infinity],increment:[-1,31,NaN],
    weeks:[7,0,10],ceiling:[49,151]
  })) for(const val of values)assert.throws(()=>plan({...defaults,[key]:val}),RangeError);
  assert.throws(()=>plan({...defaults,start:75,ceiling:65}),RangeError);
  assert.ok(plan({...defaults,increment:0}).every(r=>r.day===30));
});
test('adding mailboxes changes team totals only, and a ceiling caps the day',()=>{
  for (const boxes of [1,2,5,10,20]) for(const weeks of [4,6,8]){
    const rows=plan({boxes,weeks,start:50,increment:30,ceiling:100});
    assert.equal(rows.length,weeks);
    assert.equal(rows[2].day,100); assert.equal(rows.at(-1).day,100);
    assert.equal(rows[2].pause,31); assert.equal(rows[2].recovery,16);
    assert.equal(rows[2].week,500*boxes);
  }
});
test('the Markdown table uses the displayed cells and identifies its illustrative scope',()=>{
  for(const zh of [true,false])for(const preset of Object.values(PRESETS)){
    const rows=plan({...preset,weeks:6});
    const text=report(rows,zh);
    assert.match(text,/5\.1\.0/);
    assert.match(text,zh?/示例/:/example/i);
    for(const [i,row] of rows.entries()){
      const line=text.split('\n').filter(line=>line.startsWith('|'))[i+2];
      const cells=line.split('|').slice(2,-1).map(v=>Number(v.trim()));
      assert.deepEqual(cells,[row.day,row.teamDay,row.week,row.total,row.recovery,row.pause]);
    }
  }
});
test('the two page types have independent entry points and a common versioned module',()=>{
  for(const prefix of ['','zh/'])for(const [name,id,other]of [
    ['domain-health-checker','bnReviewPreview','bnRampCalc'],['ramp-up-calculator','bnRampCalc','bnReviewPreview']
  ]){
    const s=readFileSync(new URL('../dist/'+prefix+'tools/'+name+'.html',import.meta.url),'utf8');
    assert.equal(s.split('id="'+id+'"').length,2);
    assert.equal(s.includes('id="'+other+'"'),false);
    assert.equal(s.match(/src="\/assets\/review-plan\.mjs\?v=[a-f\d]{10}"/g)?.length,1);
  }
});
