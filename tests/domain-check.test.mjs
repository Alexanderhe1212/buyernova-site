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
