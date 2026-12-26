import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import {
  optimalBuyerNovaLicense,
  calculateCrmTco,
  evaluateSubjectLine,
  parseSpfRecordMechanisms,
  inspectSpfTreeLive,
  SAMPLE_RUA_XML_CLEAN,
  parseDmarcRuaXml,
  sortRuaRecords,
  calculateIncotermsMargin,
} from '../lib/wave5-tools-core.js';

test('Export CRM TCO calculator picks optimal Pro vs 5-seat Team packs and computes 3-year savings', () => {
  assert.equal(optimalBuyerNovaLicense(1).annualLicenseUsd, 199);
  assert.equal(optimalBuyerNovaLicense(2).annualLicenseUsd, 398);
  assert.equal(optimalBuyerNovaLicense(3).annualLicenseUsd, 499);
  assert.equal(optimalBuyerNovaLicense(5).annualLicenseUsd, 499);
  assert.equal(optimalBuyerNovaLicense(6).annualLicenseUsd, 698);

  const tco = calculateCrmTco({
    seats: 5,
    cloudPerSeatAnnualUsd: 1200,
    cloudAddonAnnualUsd: 900,
    turnoverPct: 20,
    byokAnnualUsd: 120,
  });
  assert.equal(tco.buyerNovaPlan.annualLicenseUsd, 499);
  assert.equal(tco.bnYear1Usd, 619);
  assert.equal(tco.bnYear3Usd, 1857);
  assert.equal(tco.cloudYear1Usd, 7080);
  assert.equal(tco.cloudYear3Usd, 21240);
  assert.equal(tco.netSavingsYear3Usd, 19383);
  assert.equal(tco.transfersCoverTurnover, true);
});

test('B2B subject line checker flags fake Re:/Fwd:, ALL-CAPS, promo words, and rewards 32-52 char engineering specificity', () => {
  const clean = evaluateSubjectLine({
    subject: 'DIN 933 stainless fasteners RFQ check for NordWerk',
    preheader: 'Quick question on your M8-M16 wholesale catalog tolerances and Q2 replenishment.',
  });
  assert.equal(clean.charCount, 50);
  assert.equal(clean.grade, 'ready');
  assert.ok(clean.score >= 90);

  const spammy = evaluateSubjectLine({
    subject: 'Fwd: URGENT!! ACT NOW for LOWEST PRICE LED!! {{first_name}}',
    preheader: '',
  });
  assert.equal(spammy.grade, 'rewrite');
  assert.ok(spammy.score < 35);
  const flagIds = new Set(spammy.flags.map((f) => f.id));
  assert.ok(flagIds.has('fake_thread_prefix'));
  assert.ok(flagIds.has('all_caps_words'));
  assert.ok(flagIds.has('promo_triggers'));
  assert.ok(flagIds.has('unresolved_placeholder'));
});

test('SPF lookup inspector counts RFC 7208 lookup mechanisms, flags ptr/+all/collisions, and walks DoH trees', async () => {
  const clean = parseSpfRecordMechanisms('v=spf1 ip4:192.0.2.0/24 include:_spf.google.com ~all');
  assert.equal(clean.valid, true);
  assert.equal(clean.directLookups, 1);
  assert.equal(clean.zeroLookupTerms, 2);
  assert.deepEqual(clean.flags, []);

  const collision = parseSpfRecordMechanisms('v=spf1 ptr +all\nv=spf1 include:other.example ~all');
  assert.ok(collision.flags.includes('multiple_spf_collision'));
  assert.ok(collision.flags.includes('deprecated_ptr'));
  assert.ok(collision.flags.includes('open_relay_plus_all'));

  const mockDns = {
    'corp.example': ['v=spf1 a mx include:esp1.example include:esp2.example ~all'],
    'esp1.example': ['v=spf1 include:sub1.example include:sub2.example include:sub3.example ~all'],
    'sub1.example': ['v=spf1 a mx ~all'],
    'sub2.example': ['v=spf1 a mx ~all'],
    'sub3.example': ['v=spf1 ip4:198.51.100.0/24 ~all'],
    'esp2.example': ['v=spf1 a mx ~all'],
  };
  const fakeFetch = async (url) => {
    const name = new URL(url).searchParams.get('name');
    const rows = mockDns[name] || [];
    return Response.json({
      Status: rows.length ? 0 : 3,
      Answer: rows.map((d) => ({ type: 16, data: `"${d}"` })),
    });
  };

  const tree = await inspectSpfTreeLive('corp.example', fakeFetch);
  // corp (4) + esp1 (3) + sub1 (2) + sub2 (2) + sub3 (0) + esp2 (2) = 13 > 10
  assert.equal(tree.totalLookups, 13);
  assert.equal(tree.status, 'fail');
  assert.ok(tree.flags.includes('over_10_permerror'));
});

test('DMARC RUA XML reader parses sample report metadata, policy, and sortable alignment rows in memory', () => {
  const parsed = parseDmarcRuaXml(SAMPLE_RUA_XML_CLEAN, null);
  assert.equal(parsed.ok, true);
  assert.equal(parsed.metadata.orgName, 'google.com');
  assert.equal(parsed.policy.domain, 'industrial-exporter.example');
  assert.equal(parsed.policy.p, 'quarantine');
  assert.equal(parsed.totalMessages, 168);
  assert.equal(parsed.alignedPassMessages, 142);
  assert.equal(parsed.blockedOrQuarantinedMessages, 26);
  assert.equal(parsed.distinctSources, 3);

  const byIpAsc = sortRuaRecords(parsed.records, 'sourceIp', false);
  assert.equal(byIpAsc[0].sourceIp, '192.0.2.44');
});

test('Incoterms EXW / FOB / CIF / DDP calculator reconciles unit prices, duty, commission, and net factory profit', () => {
  const res = calculateIncotermsMargin({
    unitFactoryCostUsd: 15,
    quantity: 1000,
    originHandlingUsd: 500,
    mainFreightUsd: 1200,
    cargoInsuranceUsd: 80,
    dutyRatePct: 5,
    destDrayageUsd: 420,
    targetGrossMarginPct: 25,
    salesCommissionPct: 3,
  });
  // EXW unit = 15 / 0.75 = 20.00 -> total 20,000
  assert.equal(res.quotes.EXW.unitUsd, 20);
  assert.equal(res.quotes.EXW.totalUsd, 20000);
  // FOB = 20,500
  assert.equal(res.quotes.FOB.totalUsd, 20500);
  // CIF = 20,500 + 1,200 + 80 = 21,780
  assert.equal(res.quotes.CIF.totalUsd, 21780);
  // Duty = 5% of 21,780 = 1,089; DDP = 21,780 + 1,089 + 420 = 23,289
  assert.equal(res.customsDutyUsd, 1089);
  assert.equal(res.quotes.DDP.totalUsd, 23289);
  // Gross profit = 5,000; commission = 3% of 20,500 = 615; net profit = 4,385
  assert.equal(res.grossProfitBeforeCommissionUsd, 5000);
  assert.equal(res.salesCommissionUsd, 615);
  assert.equal(res.netFactoryProfitUsd, 4385);
});

test('Wave-5 UI controller avoids unsafe innerHTML injection', () => {
  const uiSource = readFileSync(new URL('../lib/wave5-tools-ui.js', import.meta.url), 'utf8');
  assert.doesNotMatch(uiSource, /\binnerHTML\b/);
});

test('Built EN and ZH pages for all 5 Wave-5 tools and /alternatives/cognism render Quick Answer, schema, hreflang, and interactive hooks', () => {
  const distDir = new URL('../dist/', import.meta.url);
  const routes = [
    ['tools/export-crm-tco-calculator/index.html', 'id="bnTcoCalc"'],
    ['zh/tools/export-crm-tco-calculator/index.html', 'id="bnTcoCalc"'],
    ['tools/b2b-email-subject-line-deliverability-checker/index.html', 'id="bnSubjectChecker"'],
    ['zh/tools/b2b-email-subject-line-deliverability-checker/index.html', 'id="bnSubjectChecker"'],
    ['tools/spf-lookup-flattening-inspector/index.html', 'id="bnSpfInspector"'],
    ['zh/tools/spf-lookup-flattening-inspector/index.html', 'id="bnSpfInspector"'],
    ['tools/dmarc-rua-aggregate-xml-reader/index.html', 'id="bnDmarcRuaReader"'],
    ['zh/tools/dmarc-rua-aggregate-xml-reader/index.html', 'id="bnDmarcRuaReader"'],
    ['tools/icp-incoterms-landed-margin-calculator/index.html', 'id="bnIncotermsDdpCalc"'],
    ['zh/tools/icp-incoterms-landed-margin-calculator/index.html', 'id="bnIncotermsDdpCalc"'],
    ['alternatives/cognism/index.html', 'id="how-we-compared"'],
    ['zh/alternatives/cognism/index.html', 'id="how-we-compared"'],
  ];
  for (const [relPath, expectedMarker] of routes) {
    const html = readFileSync(new URL(relPath, distDir), 'utf8');
    assert.ok(html.includes(expectedMarker), `${relPath} missing ${expectedMarker}`);
    assert.ok(html.includes('hreflang="en"'), `${relPath} missing hreflang="en"`);
    assert.ok(html.includes('hreflang="zh-Hans"'), `${relPath} missing hreflang="zh-Hans"`);
    assert.ok(html.includes('"@type": "FAQPage"') || html.includes('"@type":"FAQPage"'), `${relPath} missing FAQPage JSON-LD`);
    assert.ok(html.includes('/download'), `${relPath} missing /download CTA`);
    assert.ok(!html.includes('\u2014'), `${relPath} contains forbidden em-dash`);
  }
});
