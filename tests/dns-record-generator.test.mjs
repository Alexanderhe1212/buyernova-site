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
    ruaEmail: 'dmarc@exportco.com',
  });

  assert.equal(res.validDomain, true);
  assert.equal(res.spf.host, '@');
  assert.equal(res.spf.type, 'TXT');
  assert.equal(res.spf.value, 'v=spf1 include:spf.mail.qq.com ~all');
  assert.equal(res.spf.directLookups, 1);
  assert.equal(res.spf.nestedLookupsChecked, false);
  assert.equal(res.spf.lookupStatus, 'unverified');
  assert.deepEqual(res.spf.warnings, []);

  assert.equal(res.dmarc.host, '_dmarc');
  assert.equal(res.dmarc.fqdn, '_dmarc.exportco.com');
  assert.equal(res.dmarc.ruaEmail, 'dmarc@exportco.com');
  assert.equal(
    res.dmarc.value,
    'v=DMARC1; p=none; rua=mailto:dmarc@exportco.com; adkim=r; aspf=r'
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
    pct: 100,
  });

  assert.equal(
    res.spf.value,
    'v=spf1 include:spf.mail.qq.com include:spf.qiye.aliyun.com include:_spf.google.com -all'
  );
  assert.equal(res.spf.directLookups, 3);
  assert.equal(res.spf.nestedLookupsChecked, false);
  assert.equal(res.spf.lookupStatus, 'unverified');
  assert.equal(res.dmarc.canCopy, true);
  assert.equal(
    res.dmarc.value,
    'v=DMARC1; p=quarantine; rua=mailto:security@nordwerk.de; adkim=r; aspf=r'
  );
});

test('flags RFC 7208 10-lookup limit when too many providers or includes are selected', () => {
  const allIds = MAIL_PROVIDERS.map((p) => p.id);
  const res = generateDnsRecords({
    domain: 'example.com',
    providers: allIds,
    customIncludes: Array.from({length:11}, (_,i) => 'src'+i+'.example.test'),
  });

  assert.ok(res.spf.directLookups > SPF_LOOKUP_LIMIT);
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
    'v=spf1 include:_netblocks.m.feishu.cn include:mailgun.org include:sendgrid.net ip4:203.0.113.10 ip4:198.51.100.0/24 ~all'
  );
  assert.equal(res.spf.directLookups, 3);
  assert.equal(res.spf.canCopy, false);
  assert.deepEqual(res.invalidIncludes, ['bad_domain!!']);
  assert.deepEqual(res.invalidIp4s, ['300.1.1.1']);
  assert.ok(res.spf.warnings.includes('invalid_custom_include'));
  assert.ok(res.spf.warnings.includes('invalid_custom_ip4'));
});

test('blocks outdated DMARC sampling, flags external rua domain and strict reject caution', () => {
  const res = generateDnsRecords({
    domain: 'brand-export.com',
    providers: ['microsoft'],
    dmarcPolicy: 'reject',
    pct: 250,
    ruaEmail: 'dmarc@other-domain.net',
  });

  assert.equal(res.dmarc.value, '');
  assert.equal(res.dmarc.canCopy, false);
  assert.ok(res.dmarc.warnings.includes('historical_pct'));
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

  assert.equal(res.spf.value, '');
  assert.ok(res.spf.warnings.includes('no_senders'));
  assert.equal(res.dmarc.ruaValid, false);
  assert.ok(res.dmarc.warnings.includes('invalid_rua_email'));
  assert.equal(res.dmarc.canCopy, false);
});

test('RFC 9989 A.6 does not silently apply an obsolete partial policy to all messages', () => {
  for (const dmarcPolicy of ['none', 'quarantine', 'reject']) {
    const query = {domain:'example.org', dmarcPolicy};
    for (const pct of [0, 1, 10, '50', 99, -3, true, 100.5, 'oops', '100abc']) {
      const res = generateDnsRecords({...query, pct});
      assert.equal(res.dmarc.canCopy, false);
      assert.equal(res.dmarc.value, '');
      assert.ok(res.dmarc.warnings.includes('historical_pct'));
    }
    for (const pct of [100, '100', undefined]) {
      const r = generateDnsRecords({...query, pct});
      assert.equal(r.dmarc.value, `v=DMARC1; p=${dmarcPolicy}; adkim=r; aspf=r`);
      assert.equal(r.dmarc.canCopy, true);
      assert.ok(!Object.hasOwn(r.dmarc, 'pct'));
      assert.equal(r.dmarc.ruaEmail, '');
    }
  }
});

test('different regional systems use distinct SPF include hosts', () => {
  const names = {
    tencent:'spf.mail.qq.com', alibaba:'spf.qiye.aliyun.com', google:'_spf.google.com',
    microsoft:'spf.protection.outlook.com', microsoftcn:'spf.protection.partner.outlook.cn',
    zoho:'zohomail.com', feishu:'_netblocks.m.feishu.cn', lark:'spf.onlarksuite.com',
  };
  assert.equal(MAIL_PROVIDERS.length, Object.keys(names).length);
  for (const [id,host] of Object.entries(names)) {
    const group = generateDnsRecords({domain:'example.test', providers:[id]});
    assert.equal(group.spf.value, 'v=spf1 include:'+host+' ~all');
    assert.equal(group.spf.canCopy, true);
    assert.equal(group.spf.directLookups, 1);
  }
});

test('no invented recipient or fictitious output for invalid input', () => {
  for (const domain of ['', 'bad', 'demo .example.com','person@example.org', 'https://a.example.com/?x=1', '127.0.0.1', 'a..org']) {
    const r = generateDnsRecords({domain, providers:['google']});
    assert.equal(r.validDomain, false);
    assert.equal(r.spf.canCopy, false);
    assert.equal(r.dmarc.canCopy, false);
    assert.equal(r.dmarc.value, '');
  }
  const q = {domain:'mail.example.org'};
  const empty = generateDnsRecords(q);
  assert.equal(empty.spf.canCopy, false);
  assert.equal(empty.dmarc.fqdn, '_dmarc.mail.example.org');
  assert.equal(empty.dmarc.ruaEmail, '');
  for (const ruaEmail of ['ab..cd@example.org', 'me@bad', 'me+test@domain.net; p=none','me@host.test,foo@host.test']) {
    assert.equal(generateDnsRecords({...q,ruaEmail}).dmarc.canCopy,false);
  }
  const actual = generateDnsRecords({...q,ruaEmail:'mailto:Reports@Mail.Example.org'});
  assert.equal(actual.dmarc.ruaEmail, 'Reports@mail.example.org');
  assert.equal(actual.dmarc.externalRua, false);
});

test('explicit drafts stay editable when lookup depth is unknown', () => {
  const build = n => generateDnsRecords({domain:'example.org',customIncludes:
    Array.from({length:n}, (_,i)=>'mail'+i+'.example.com')});
  for (const n of [1,7,8,9,10,11,17]) {
    const {spf} = build(n);
    assert.equal(spf.canCopy, n<=10);
    assert.equal(spf.directLookups,n);
    assert.equal(spf.lookupStatus,n>10?'fail':n>=8?'warn':'unverified');
    assert.equal(spf.nestedLookupsChecked,false);
  }
});

test('the generator does not authorize all IPv4 addresses or silently discard unrecognized terms', () => {
  for(const item of [{customIp4s:'0.0.0.0/0'},{customIp4s:'1.2.3.4/00'},{customIp4s:'001.2.3.4'}, {customIncludes:'include:'},
     {providers:['unknown']},{customIncludes:'include:demo.example.org'},{spfPolicy:'+all'}]) {
    const {spf}=generateDnsRecords({domain:'demo.example.org',providers:['google'],...item});
    assert.equal(spf.canCopy,false,JSON.stringify(item));
  }
  assert.equal(generateDnsRecords({domain:'example.org',dmarcPolicy:'other'}).dmarc.canCopy,false);
});
