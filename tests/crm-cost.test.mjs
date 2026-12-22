import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { estimate, report, amount } from '../public/assets/crm-cost.mjs';

const plans = JSON.parse(fs.readFileSync(new URL('../data/pricing.json', import.meta.url), 'utf8'));
const prices = Object.fromEntries(['USD', 'CNY'].map(currency => [
  currency, Object.fromEntries(['team', 'pro'].map(id => {
    const row = plans.find(p => p.id === id);
    return [id, {seats: row.seats, price: String(row[currency === 'USD' ? 'priceUsdAnnual' : 'priceCnyAnnual'])}];
  })),
]));
const base = {currency:'USD', plan:'team', seats:'5', monthly:'25',
  desktopOnce:'0', cloudOnce:'0', desktopAnnual:'0', cloudAnnual:'0'};
const calc = (change, rates=prices) => estimate({...base, ...change}, rates);

test('integer cents and strict decimal input', () => {
  for (const [raw, cents] of [['0', 0], ['1', 100], ['1.2', 120], ['0.29', 29], [' 0.07 ', 7], ['9999999.99', 999999999]]) {
    assert.equal(amount(raw), cents);
  }
  for (const raw of [null, undefined, 0, '', '000.10', '0.', '-1', '+5', '.2', '2.123', '1,000', '0x10', '1e4', '10000000', 'Infinity', 'NaN', '1 2', 'abc', '1\nx']) {
    assert.equal(amount(raw), null);
  }
});
test('same-currency comparison does not convert between rate sheets', () => {
  const us=calc({}), cn=calc({currency:'CNY',monthly:'180'});
  assert.deepEqual([us.desktop,us.cloud,us.cloudMinusDesktop],[149700,450000,300300]);
  assert.deepEqual([cn.desktop,cn.cloud,cn.cloudMinusDesktop],[894000,3240000,2346000]);
  assert.equal(calc({plan:'pro',seats:'1'}).desktop,59700);
  assert.equal(calc({plan:'pro',currency:'CNY',seats:'1'}).desktop,384000);
});
test('spare seats and multiple packs are priced as full packs', () => {
  for (const [n,q] of [[1,1],[3,1],[5,1],[6,2],[10,2],[11,3],[100,20]]) {
    const r=calc({seats:String(n)});
    assert.equal(r.packs,q);
    assert.equal(r.capacity,q*5);
    assert.equal(r.desktop,q*49900*3);
    assert.equal(r.cloud,2500*n*36);
  }
});
test('one-time, recurring costs and a cheaper alternative', () => {
  const r=calc({desktopOnce:'1.01',desktopAnnual:'5.10',cloudOnce:'2.08',cloudAnnual:'1.01',monthly:'1'});
  assert.equal(r.desktop,149700+101+3*510);
  assert.equal(r.cloud,18000+208+3*101);
  assert(r.cloudMinusDesktop < 0);
});
test('an exact tie is not a savings claim', () => {
  const r=calc({monthly:'8.31',cloudOnce:'1.20'});
  assert.equal(r.cloudMinusDesktop,0);
  assert.equal(r.firstHigher,832);
  assert.equal(calc({cloudOnce:'1497',monthly:'0'}).firstHigher,1);
  assert.equal(calc({cloudOnce:'1497.01',monthly:'0'}).firstHigher,0);
});
test('no amount, bad rates and invalid headcounts cannot yield a total', () => {
  for (const [key, value] of Object.entries(base)) {
    assert.equal(calc({[key]:''}).error,key,value);
  }
  for (const n of ['0','-2','1.1','8e1','101','  ','00','<script>']) assert.equal(calc({seats:n}).error,'seats');
  assert.equal(calc({currency:'EUR'}).error,'currency');
  assert.equal(calc({plan:'toString'}).error,'plan');
  for(const price of ['0','-2',null,'1e8','', '99999999.99'])assert.equal(calc({}, {USD:{team:{price,seats:5}}}).error,'rates');
  for(const seats of [0,2.5,NaN, -3,'5'])assert.equal(calc({}, {USD:{team:{price:'500',seats}}}).error,'rates');
});
test('boundary proof for all allowed headcounts and both plans in both currencies', () => {
  for (let i=1;i<=100;i++) for(const currency of ['USD','CNY']) for(const plan of ['team','pro']) {
    const selected={currency, plan, seats:String(i), desktopAnnual:'105.97',cloudAnnual:'54.11',desktopOnce:'1999',cloudOnce:'59.80'};
    const point=calc(selected).firstHigher;
    assert(calc({...selected,monthly:(point/100).toFixed(2)}).cloudMinusDesktop>0);
    assert(calc({...selected,monthly:((point-1)/100).toFixed(2)}).cloudMinusDesktop<=0);
  }
});
test('localized export is self-contained with no input or sender identifiers', () => {
  for(const zh of [true,false])for(const currency of ['USD','CNY']) {
    const r=calc({currency,desktopOnce:'127.18',cloudAnnual:'73.52'});
    const text=report(r,zh);
    assert(text.includes('127.18') && text.includes('73.52'));
    assert(text.includes('36') && text.includes(currency));
    assert(!/undefined|null|NaN|Infinity|@|https?:/i.test(text));
    assert(!text.includes(currency==='USD'?'CNY':'USD'));
    assert.match(text,zh?/估算/:/estimate/i);
  }
});

test('annual desktop comparison tries complete orders and counts unused devices', async()=>{
  const {annualOptions}=await import('../public/assets/crm-cost.mjs');
  for(const [currency,solo,team] of [['USD',199,499],['CNY',1280,2980]]){
    for(let n=1;n<=10;n++){
      const expected=[];
      for(let t=0;t<=2;t++)for(let s=0;s<=10;s++){
        if(s+t*5>=n)expected.push([(s*solo+t*team)*100,s+t*5-n,t,s]);
      }
      expected.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
      const row=annualOptions(String(n),currency,'',prices);
      assert.equal(row.difference,null);
      assert.deepEqual([row.total,row.unused,row.team,row.pro],expected[0]);
      assert.equal(row.allPro,n*solo*100);
      assert.equal(row.allTeam,Math.ceil(n/5)*team*100);
    }
  }
  assert.equal(annualOptions('6','USD','',prices).total,69800);
  assert.equal(annualOptions('7','CNY','',prices).total,554000);
});
test('optional annual comparison does not manufacture savings or reuse invalid inputs',async()=>{
  const {annualOptions:f}=await import('../public/assets/crm-cost.mjs');
  for(const [seats,unit,value] of [['0','USD',''],['11','USD',''],['1.5','USD',''],['1','CAD',''],['1','CNY','1,000'],['5','USD','1.001'],['7','USD','+1'],['7','USD','NaN']]){
    assert(f(seats,unit,value,prices).error);
  }
  assert.equal(f('1','USD','199.01',prices).difference,1);
  assert.equal(f('1','USD','199',prices).difference,0);
  assert.equal(f('1','USD','198.99',prices).difference,-1);
  assert.equal(f('3','USD','0',prices).difference,-49900);
  assert.equal(f('5','CNY','596',prices).difference,0);
  assert.equal(f('5','CNY','  ',prices).difference,null);
  assert(f('5','CNY','19',{}).error);
});
