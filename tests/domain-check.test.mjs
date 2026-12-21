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
