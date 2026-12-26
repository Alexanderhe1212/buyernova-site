import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { TOOL_COPY, getResultCtaSpec, trackToolCtaClick } from '../lib/result-cta.js';

test('Result-Aware CTA specs cover all 9 tools in EN and ZH with clean copy and zero em-dashes', () => {
  const expectedTools = [
    'export_crm_tco_calculator',
    'b2b_subject_line_checker',
    'spf_lookup_inspector',
    'dmarc_rua_xml_reader',
    'incoterms_ddp_margin_calculator',
    'mx_mailbox_verifier',
    'cold_email_deliverability_checker',
    'tools_hub_email_checker',
    'domain_health_checker',
  ];

  for (const tool of expectedTools) {
    assert.ok(TOOL_COPY[tool], `Missing TOOL_COPY entry for ${tool}`);
    for (const state of ['red', 'green']) {
      for (const zh of [false, true]) {
        const spec = getResultCtaSpec(tool, state, zh, '$12,000');
        assert.equal(spec.toolName, tool);
        assert.equal(spec.state, state);
        assert.equal(spec.href, zh ? '/zh/download' : '/download');
        assert.ok(spec.title.length > 4);
        assert.ok(spec.body.length > 15);
        assert.ok(spec.ctaLabel.length > 2);
        const combined = `${spec.badge} ${spec.title} ${spec.body} ${spec.ctaLabel}`;
        assert.ok(!combined.includes('\u2014'), `Em-dash found in ${tool}/${state}/${zh ? 'zh' : 'en'}`);
        assert.doesNotMatch(combined, /\+?\d{2,3}[-\s]?\d{3,4}[-\s]?\d{4}/, `Phone-like digits in ${tool}`);
      }
    }
  }
});

test('trackToolCtaClick fires GA4 tool_cta_click with tool_name and result_state when window.gtag exists', () => {
  const calls = [];
  const fakeWin = {
    gtag: (cmd, eventName, params) => calls.push({ cmd, eventName, params }),
  };
  trackToolCtaClick('spf_lookup_inspector', 'red', fakeWin);
  trackToolCtaClick('mx_mailbox_verifier', 'green', fakeWin);
  assert.deepEqual(calls, [
    { cmd: 'event', eventName: 'tool_cta_click', params: { tool_name: 'spf_lookup_inspector', result_state: 'red' } },
    { cmd: 'event', eventName: 'tool_cta_click', params: { tool_name: 'mx_mailbox_verifier', result_state: 'green' } },
  ]);
  assert.doesNotThrow(() => trackToolCtaClick('domain_health_checker', 'green', {}));
});

test('Result-Aware CTA helper avoids innerHTML and responsive CSS defines desktop card + <768px mobile bar', () => {
  const helperSrc = readFileSync(new URL('../lib/result-cta.js', import.meta.url), 'utf8');
  assert.doesNotMatch(helperSrc, /\binnerHTML\b/);

  const cssSrc = readFileSync(new URL('../public/assets/styles.css', import.meta.url), 'utf8');
  assert.ok(cssSrc.includes('.bn-result-cta'), 'Missing .bn-result-cta styles');
  assert.ok(cssSrc.includes('.bn-result-cta.is-red'), 'Missing .bn-result-cta.is-red styles');
  assert.ok(cssSrc.includes('@media (max-width: 767px)'), 'Missing mobile <768px responsive media query');
});
