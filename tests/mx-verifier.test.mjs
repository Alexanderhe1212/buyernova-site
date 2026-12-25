import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import {
  parseMailboxInput,
  classifyLocalPart,
  parseDoHMx,
  evaluateMxAndMailbox,
  queryDoHWithFallback,
} from '../lib/mx-verifier.js';

test('parseMailboxInput handles combined email, separate local-part, and URL cleanup', () => {
  assert.deepEqual(parseMailboxInput('  Purchasing@BuyerNova.COM  '), {
    ok: true,
    domain: 'buyernova.com',
    localPart: 'purchasing',
    normalizedAddress: 'purchasing@buyernova.com',
  });
  assert.deepEqual(parseMailboxInput('https://sub.example.co.uk/contact', 'Einkauf@'), {
    ok: true,
    domain: 'sub.example.co.uk',
    localPart: 'einkauf',
    normalizedAddress: 'einkauf@sub.example.co.uk',
  });
  assert.deepEqual(parseMailboxInput('buyernova.com', ''), {
    ok: true,
    domain: 'buyernova.com',
    localPart: '',
    normalizedAddress: 'buyernova.com',
  });
});

test('parseMailboxInput rejects malformed emails, localhost, private suffixes, and IP literals', () => {
  for (const [d, lp] of [
    ['', ''],
    ['   ', 'info'],
    ['a@b@example.com', ''],
    ['localhost', 'info'],
    ['mail.internal', 'sales'],
    ['127.0.0.1', 'admin'],
    ['[2001:db8::1]', 'info'],
    ['example.com', 'bad..prefix'],
    ['example.com', 'two@signs'],
  ]) {
    const res = parseMailboxInput(d, lp);
    assert.equal(res.ok, false, `Expected rejection for (${d}, ${lp})`);
  }
});

test('classifyLocalPart flags automated traps, support queues, and sourcing roles accurately', () => {
  assert.equal(classifyLocalPart('').category, 'domain_only');
  for (const trap of ['noreply', 'no-reply', 'donotreply', 'mailer-daemon', 'privacy', 'datenschutz']) {
    const r = classifyLocalPart(trap);
    assert.equal(r.status, 'fail', trap);
    assert.equal(r.category, 'automated_trap', trap);
  }
  for (const sup of ['support', 'helpdesk', 'kundenservice', 'sav', 'customercare', 'tickets']) {
    const r = classifyLocalPart(sup);
    assert.equal(r.status, 'warn', sup);
    assert.equal(r.category, 'support_queue', sup);
  }
  for (const buyer of ['purchasing', 'procurement', 'sourcing', 'einkauf', 'achats', 'inkoop', 'compras']) {
    const r = classifyLocalPart(buyer);
    assert.equal(r.status, 'pass', buyer);
    assert.equal(r.category, 'sourcing_role', buyer);
  }
  assert.equal(classifyLocalPart('info').category, 'general_role');
  assert.equal(classifyLocalPart('lukas.meyer').category, 'named_or_custom');
});

test('evaluateMxAndMailbox detects RFC 7505 0 . Null-MX dead-mail domains immediately', () => {
  const mxJson = { Status: 0, TC: false, Answer: [{ type: 15, data: '0 .' }] };
  const txtJson = { Status: 0, TC: false, Answer: [{ type: 16, data: '"v=spf1 -all"' }] };
  const dmarcJson = { Status: 0, TC: false, Answer: [{ type: 16, data: '"v=DMARC1; p=reject;"' }] };

  const parsedMx = parseDoHMx(mxJson);
  assert.equal(parsedMx.length, 1);
  assert.equal(parsedMx[0].isNullMx, true);

  const report = evaluateMxAndMailbox({
    domain: 'example.com',
    localPart: 'purchasing',
    mxJson,
    txtJson,
    dmarcJson,
    elapsedMs: 112,
  });
  assert.equal(report.overall, 'fail');
  assert.equal(report.verdictCode, 'null_mx');
  assert.equal(report.checks.mx.code, 'null_mx');
  assert.equal(report.checks.dmarc.policy, 'reject');
});

test('evaluateMxAndMailbox flags SPF >10 lookup PermError risk and support-ticket traps', () => {
  const mxJson = { Status: 0, TC: false, Answer: [{ type: 15, data: '10 aspmx.l.google.com.' }] };
  const over10Spf = 'v=spf1 ' + Array.from({ length: 11 }, (_, i) => `include:esp${i}.example.net`).join(' ') + ' ~all';
  const txtJson = { Status: 0, TC: false, Answer: [{ type: 16, data: `"${over10Spf}"` }] };
  const dmarcJson = { Status: 0, TC: false, Answer: [{ type: 16, data: '"v=DMARC1; p=quarantine; rua=mailto:dmarc@example.org"' }] };

  const report = evaluateMxAndMailbox({
    domain: 'brand.example.org',
    localPart: 'support',
    mxJson,
    txtJson,
    dmarcJson,
    elapsedMs: 95,
  });
  assert.equal(report.overall, 'warn');
  assert.equal(report.verdictCode, 'support_ticket_trap');
  assert.equal(report.checks.mx.primaryProvider, 'Google Workspace');
  assert.equal(report.checks.spf.status, 'fail');
  assert.equal(report.checks.spf.code, 'spf_over_10');
  assert.equal(report.checks.spf.directLookups, 11);
  assert.equal(report.checks.dmarc.policy, 'quarantine');
  assert.equal(report.checks.dmarc.hasRua, true);
});

test('queryDoHWithFallback falls back from primary to secondary DoH endpoint cleanly', async () => {
  const seen = [];
  const fakeFetch = async (url) => {
    seen.push(new URL(url).hostname);
    if (url.includes('cloudflare-dns.com')) {
      throw new Error('simulated primary timeout');
    }
    return Response.json({ Status: 0, TC: false, Answer: [{ type: 15, data: '10 mx.zoho.com.' }] });
  };
  const res = await queryDoHWithFallback('buyer.example.org', 'MX', fakeFetch, 500);
  assert.deepEqual(seen, ['cloudflare-dns.com', 'dns.google']);
  assert.equal(res.resolver, 'dns.google');
  assert.equal(res.json.Status, 0);
});

test('UI controller avoids unsafe innerHTML injection', () => {
  const uiSource = readFileSync(new URL('../lib/mx-verifier-ui.js', import.meta.url), 'utf8');
  assert.doesNotMatch(uiSource, /\binnerHTML\b/);
});
