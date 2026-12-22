import test from 'node:test';
import assert from 'node:assert/strict';
import {
  normalizeDomain,
  cleanTxtData,
  parseMxRecords,
  parseTxtRecords,
  evaluateDomainHealth,
} from '../lib/domain-check.js';

test('normalizeDomain accepts and cleans valid domains', () => {
  assert.deepEqual(normalizeDomain('  HTTPS://BuyerNova.COM/pricing?x=1#top  '), {
    ok: true,
    domain: 'buyernova.com',
  });
  assert.deepEqual(normalizeDomain('sub.example.co.uk.'), {
    ok: true,
    domain: 'sub.example.co.uk',
  });
});

test('normalizeDomain rejects invalid, IP, email, and localhost inputs', () => {
  for (const bad of [
    '',
    '   ',
    'localhost',
    'test.localhost',
    'printer.local',
    '127.0.0.1',
    '8.8.8.8',
    '[::1]',
    'sales@buyernova.com',
    'not_a_domain',
    '-bad.com',
    'bad-.com',
    'singlelabel',
  ]) {
    const res = normalizeDomain(bad);
    assert.equal(res.ok, false, `Expected rejection for ${bad}`);
  }
});

test('cleanTxtData joins multi-chunk quoted TXT strings', () => {
  assert.equal(
    cleanTxtData('"v=spf1 include:_spf.google.com " "include:spf.mail.qq.com ~all"'),
    'v=spf1 include:_spf.google.com include:spf.mail.qq.com ~all',
  );
});

test('parseMxRecords and parseTxtRecords filter by DNS record type', () => {
  const mx = parseMxRecords({
    Status: 0,
    Answer: [
      { type: 15, data: '20 alt1.aspmx.l.google.com.' },
      { type: 5, data: 'cname.ignored.' },
      { type: 15, data: '10 aspmx.l.google.com.' },
    ],
  });
  assert.equal(mx.length, 2);
  assert.equal(mx[0].priority, 10);
  assert.equal(mx[0].exchange, 'aspmx.l.google.com');

  const txt = parseTxtRecords({
    Status: 0,
    Answer: [
      { type: 5, data: 'cname.ignored.' },
      { type: 16, data: '"v=spf1 include:_spf.google.com ~all"' },
    ],
  });
  assert.deepEqual(txt, ['v=spf1 include:_spf.google.com ~all']);
});

test('evaluateDomainHealth computes 100/100 for fully configured domain', () => {
  const res = evaluateDomainHealth({
    domain: 'buyernova.com',
    mxRecords: [{ priority: 10, exchange: 'mx1.example.com', raw: '10 mx1.example.com.' }],
    rootTxt: ['v=spf1 include:_spf.google.com -all'],
    dmarcTxt: ['v=DMARC1; p=reject; rua=mailto:dmarc@buyernova.com'],
    dkimHits: [{ selector: 'google', host: 'google._domainkey.buyernova.com', record: 'v=DKIM1; k=rsa; p=MIGfMA0GCSqGSIb3DQEB' }],
  });
  assert.equal(res.score, 100);
  assert.equal(res.grade, 'ready');
  assert.equal(res.checks.mx.status, 'pass');
  assert.equal(res.checks.spf.status, 'pass');
  assert.equal(res.checks.dmarc.status, 'pass');
  assert.equal(res.checks.dkim.status, 'pass');
});

test('evaluateDomainHealth flags missing DMARC, +all SPF, and missing DKIM properly', () => {
  const res = evaluateDomainHealth({
    domain: 'example.com',
    mxRecords: [{ priority: 10, exchange: 'mx.example.com', raw: '10 mx.example.com.' }],
    rootTxt: ['v=spf1 include:spf.mail.qq.com +all'],
    dmarcTxt: [],
    dkimHits: [],
  });
  assert.equal(res.score, 35); // 25 MX + 10 SPF(+all) + 0 DMARC + 0 DKIM
  assert.equal(res.grade, 'at_risk');
  assert.equal(res.checks.spf.status, 'warn');
  assert.equal(res.checks.dmarc.status, 'fail');
  assert.ok(res.checks.dmarc.recommendation.value.includes('v=DMARC1'));
  assert.equal(res.checks.dkim.status, 'warn');
});

import { onRequestGet as domainApi } from '../functions/api/domain-check.js';

async function simulate(t,answer) {
  t.mock.method(globalThis,'fetch',async url=>{
    const params=new URL(url).searchParams;
    const result=answer(params.get('name'),params.get('type'));
    return Response.json(result??{Status:0,Answer:[]});
  });
  const request=new Request('https://buyernova.com/api/domain-check?domain=mail.example');
  return domainApi({request});
}

test('incomplete DNS lookup never becomes a missing record or numeric score', async t=>{
  const res=await simulate(t,(name,type)=>type==='MX'?{Status:2}:name.startsWith('_dmarc.')?{Status:0,TC:true}:undefined);
  const result=await res.json();
  assert.equal(result.score,null);
  assert.equal(result.grade,'incomplete');
  for(const check of ['mx','dmarc']){
    assert.equal(result.checks[check].status,'unknown');
    assert.equal(result.checks[check].recommendation,null);
  }
  assert.equal(result.checks.spf.status,'fail');
});

test('unusable DNS responses keep all status unknown', async t=>{
  const res=await simulate(t,()=>({Status:2}));
  assert.equal(res.status,502);
  assert.equal((await res.json()).ok,false);
});

test('explicit null MX, revoked DKIM key and conflicting policies never pass',async t=>{
  const res=await simulate(t,(name,type)=>{
    if(type==='MX')return {Status:0,Answer:[{type:15,data:'0 .'}]};
    if(name.startsWith('_dmarc.'))return {Status:0,Answer:['none','reject'].map(x=>({type:16,data:'v=DMARC1; p='+x}))};
    if(name.includes('._domainkey.'))return {Status:0,Answer:[{type:16,data:'v=DKIM1; p='}]};
  });
  const result=await res.json();
  assert.equal(result.checks.mx.status,'fail');
  assert.equal(result.checks.mx.qualifier,'null_mx');
  assert.equal(result.checks.dmarc.status,'fail');
  assert.equal(result.checks.dmarc.policy,'multiple');
  assert.notEqual(result.checks.dkim.status,'pass');
  assert(!Object.values(result.checks).some(c=>c.recommendation?.value?.startsWith('v=')));
});

test('a missing selector and a failed query are different states',async t=>{
  const res=await simulate(t,(name)=>name.startsWith('default.')?{Status:5}:{Status:3});
  const data=await res.json();
  assert.equal(data.checks.dkim.status,'unknown');
  assert.equal(data.checks.mx.status,'fail');
  assert.equal(data.grade,'incomplete');
});

function assess(spf, dmarc){
  return evaluateDomainHealth({domain:'mail.example.org',mxRecords:[{priority:10,exchange:'mx.example.org'}],
    rootTxt:spf?[spf]:[],dmarcTxt:dmarc?[dmarc]:[],dkimHits:[{selector:'default',record:'v=DKIM1; p=public'}]});
}
test('no newly suggested provider, invented report inbox, or automatic tightening',()=>{
  const empty=assess('', '');
  assert.equal(empty.checks.spf.recommendation,null);
  assert.equal(empty.checks.dmarc.recommendation.value,'v=DMARC1; p=none');
  assert.match(empty.checks.dmarc.summary,/parent/i);
  for(const record of ['p=none','p=reject','p=quarantine; rua=mailto:reports@example.org','p=odd']){
    const r=assess('v=spf1 redirect=_spf.example.org','v=DMARC1; '+record);
    assert.equal(r.checks.spf.recommendation,null);
    assert.equal(r.checks.dmarc.recommendation,null);
  }
});
test('DMARC testing and historical partial policies are labelled for review',()=>{
  for(const suffix of ['pct=0','pct=10','pct=95','pct=100','t=y','t=Y','t=invalid']){
    const r=assess('v=spf1 -all','v=DMARC1; p=reject; '+suffix);
    assert.equal(r.checks.dmarc.status,'warn',suffix);
    assert.notEqual(r.grade,'ready');
  }
  assert.equal(assess('v=spf1 -all','v=DMARC1; p=reject; t=n').checks.dmarc.status,'pass');
});
test('malformed, ambiguous or repeated DMARC policy values never earn an enforcement pass',()=>{
  for(const suffix of ['p=reject-not-real','p=reject; p=none','p=reject; sp=invalid','p=reject; np=garbage','p=none;p=reject','p=reject; t=n;t=y']){
    const r=assess('v=spf1 -all','v=DMARC1; '+suffix);
    assert.notEqual(r.checks.dmarc.status,'pass',suffix);assert.notEqual(r.grade,'ready');
  }
});
test('unsafe or ambiguous SPF sequences, overlong direct paths and redirects require review',()=>{
  for(const rule of ['+all -all','all ~all','ip4:0.0.0.0/0 -all','ip6:::/0 ~all','-all +all','?all -all','redirect=_spf.example.net','include:mail.example.org -all',
    Array.from({length:11},(_,i)=>'include:s'+i+'.example.org').join(' ')+' -all']){
    const r=assess('v=spf1 '+rule,'v=DMARC1; p=reject; rua=mailto:reports@example.org');
    assert.notEqual(r.checks.spf.status,'pass',rule);assert.notEqual(r.grade,'ready');
    assert.equal(r.checks.spf.recommendation,null);
  }
});

test('an invalid SPF address or mechanism does not earn a configuration pass',()=>{
  for(const term of ['ip4:300.2.2.2','ip4:203.0.113.5/35','ip6:badbadbad','ip6:2001:db8::1/135','include:a..example.org']){
    assert.notEqual(assess('v=spf1 '+term+' -all','v=DMARC1; p=reject').checks.spf.status,'pass',term);
  }
  for(const term of ['ip4:203.0.113.5','ip4:198.51.100.0/24','ip6:2001:db8::5/64','include:_spf.example.org']){
    assert.equal(assess('v=spf1 '+term+' -all','v=DMARC1; p=reject').checks.spf.status,'pass',term);
  }
});

test('API keeps replacements private and reports the scope of the observation',async t=>{
  const r=await simulate(t,()=>({Status:3}));
  const payload=await r.json();
  assert(Object.values(payload.checks).every(c=>c.recommendation===null));
  assert.equal(payload.checks.dmarc.inheritedPolicyChecked,false);
  assert.equal(payload.checks.spf.nestedLookupsChecked,false);
});
