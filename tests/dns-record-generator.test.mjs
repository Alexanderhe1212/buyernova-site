import test from 'node:test';
import assert from 'node:assert/strict';
import {
  MAIL_PROVIDERS,
  SPF_LOOKUP_LIMIT,
  normalizeDomain,
  isValidDomain,
  isValidIpv4OrCidr,
  generateDnsRecords,
} from '../lib/dns-record-generator.js';

test('normalizeDomain strips protocol, email prefix, path, and uppercase', () => {
  assert.equal(normalizeDomain('https://Sales.BuyerNova.com/tools?a=1'), 'sales.buyernova.com');
  assert.equal(normalizeDomain('export@FactoryCo.de'), 'factoryco.de');
  assert.equal(normalizeDomain('  buyernova.com.  '), 'buyernova.com');
  assert.equal(isValidDomain('buyernova.com'), true);
  assert.equal(isValidDomain('not a domain'), false);
});

test('generates standard Tencent Exmail SPF and p=none DMARC records', () => {
  const res = generateDnsRecords({
    domain: 'exportco.com',
    providers: ['tencent'],
    spfPolicy: '~all',
    dmarcPolicy: 'none',
    pct: 100,
  });

  assert.equal(res.validDomain, true);
  assert.equal(res.spf.host, '@');
  assert.equal(res.spf.type, 'TXT');
  assert.equal(res.spf.value, 'v=spf1 include:spf.mail.qq.com ~all');
  assert.equal(res.spf.directLookups, 1);
  assert.equal(res.spf.estimatedTotalLookups, 3);
  assert.equal(res.spf.lookupStatus, 'pass');
  assert.deepEqual(res.spf.warnings, []);

  assert.equal(res.dmarc.host, '_dmarc');
  assert.equal(res.dmarc.fqdn, '_dmarc.exportco.com');
  assert.equal(res.dmarc.ruaEmail, 'dmarc@exportco.com');
  assert.equal(
    res.dmarc.value,
    'v=DMARC1; p=none; pct=100; rua=mailto:dmarc@exportco.com; adkim=r; aspf=r'
  );
  assert.deepEqual(res.dmarc.warnings, []);
});

test('merges multiple mail providers cleanly and deduplicates', () => {
  const res = generateDnsRecords({
    domain: 'nordwerk.de',
    providers: ['tencent', 'alibaba', 'google', 'tencent'],
    spfPolicy: '-all',
    dmarcPolicy: 'quarantine',
    ruaEmail: 'security@nordwerk.de',
    pct: 50,
  });

  assert.equal(
    res.spf.value,
    'v=spf1 include:spf.mail.qq.com include:spf.mxhichina.com include:_spf.google.com -all'
  );
  assert.equal(res.spf.directLookups, 3);
  assert.equal(res.spf.estimatedTotalLookups, 9);
  assert.equal(res.spf.lookupStatus, 'warn');
  assert.ok(res.spf.warnings.includes('lookup_limit_near'));
  assert.equal(
    res.dmarc.value,
    'v=DMARC1; p=quarantine; pct=50; rua=mailto:security@nordwerk.de; adkim=r; aspf=r'
  );
});

test('flags RFC 7208 10-lookup limit when too many providers or includes are selected', () => {
  const allIds = MAIL_PROVIDERS.map((p) => p.id);
  const res = generateDnsRecords({
    domain: 'example.com',
    providers: allIds,
  });

  assert.ok(res.spf.estimatedTotalLookups > SPF_LOOKUP_LIMIT);
  assert.equal(res.spf.lookupStatus, 'fail');
  assert.ok(res.spf.warnings.includes('lookup_limit_exceeded'));
});

test('handles custom includes and IPv4/CIDR blocks (0 DNS lookups for ip4)', () => {
  assert.equal(isValidIpv4OrCidr('203.0.113.10'), true);
  assert.equal(isValidIpv4OrCidr('198.51.100.0/24'), true);
  assert.equal(isValidIpv4OrCidr('999.1.1.1'), false);
  assert.equal(isValidIpv4OrCidr('10.0.0.1/33'), false);

  const res = generateDnsRecords({
    domain: 'machinery.cn',
    providers: ['feishu'],
    customIncludes: 'include:mailgun.org, sendgrid.net, bad_domain!!',
    customIp4s: 'ip4:203.0.113.10, 198.51.100.0/24, 300.1.1.1',
  });

  assert.equal(
    res.spf.value,
    'v=spf1 include:_spf.larksuite.com include:mailgun.org include:sendgrid.net ip4:203.0.113.10 ip4:198.51.100.0/24 ~all'
  );
  // feishu (2) + mailgun (1) + sendgrid (1) + ip4 (0) = 4
  assert.equal(res.spf.estimatedTotalLookups, 4);
  assert.deepEqual(res.invalidIncludes, ['bad_domain!!']);
  assert.deepEqual(res.invalidIp4s, ['300.1.1.1']);
  assert.ok(res.spf.warnings.includes('invalid_custom_include'));
  assert.ok(res.spf.warnings.includes('invalid_custom_ip4'));
});

test('clamps DMARC pct, flags external rua domain and strict reject caution', () => {
  const res = generateDnsRecords({
    domain: 'brand-export.com',
    providers: ['microsoft'],
    dmarcPolicy: 'reject',
    pct: 250,
    ruaEmail: 'dmarc@other-domain.net',
  });

  assert.equal(res.dmarc.pct, 100);
  assert.equal(res.dmarc.externalRua, true);
  assert.ok(res.dmarc.warnings.includes('external_rua_domain'));
  assert.ok(res.dmarc.warnings.includes('strict_reject_caution'));
});

test('warns when no senders are selected and handles invalid rua gracefully', () => {
  const res = generateDnsRecords({
    domain: 'clean.io',
    providers: [],
    ruaEmail: 'not-an-email',
  });

  assert.equal(res.spf.value, 'v=spf1 ~all');
  assert.ok(res.spf.warnings.includes('no_senders'));
  assert.equal(res.dmarc.ruaValid, false);
  assert.ok(res.dmarc.warnings.includes('invalid_rua_email'));
  assert.equal(res.dmarc.value, 'v=DMARC1; p=none; pct=100; adkim=r; aspf=r');
});
