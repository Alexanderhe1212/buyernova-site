import test from 'node:test';
import assert from 'node:assert/strict';
import {
  SAMPLE_PRESETS,
  countWords,
  extractUrls,
  findSpamMatches,
  analyzeEmail,
} from '../lib/email-checker.js';

test('countWords handles English, empty strings, and mixed CJK text', () => {
  assert.equal(countWords(''), 0);
  assert.equal(countWords('   '), 0);
  assert.equal(countWords('CNC aluminum housings for Q3 line'), 6);
  assert.ok(countWords('您好，我们是专业精密加工工厂') > 0);
});

test('extractUrls detects standard links, URL shorteners, and raw IP links', () => {
  const urls = extractUrls(
    'See https://buyernova.com/specs, http://bit.ly/promo, and http://45.33.32.156/file.zip.',
  );
  assert.equal(urls.length, 3);
  assert.equal(urls[0].isShortener, false);
  assert.equal(urls[0].isIp, false);
  assert.equal(urls[1].isShortener, true);
  assert.equal(urls[1].host, 'bit.ly');
  assert.equal(urls[2].isIp, true);
  assert.equal(urls[2].host, '45.33.32.156');
});

test('findSpamMatches detects promotional trigger phrases case-insensitively', () => {
  const matches = findSpamMatches('ACT NOW for a 100% GUARANTEED limited time offer with NO RISK!');
  const phrases = matches.map((m) => m.phrase);
  assert.ok(phrases.includes('act now'));
  assert.ok(phrases.includes('100% guaranteed'));
  assert.ok(phrases.includes('limited time offer'));
  assert.ok(phrases.includes('no risk'));
});

test('clean B2B export preset scores ready (>= 85) with zero spam triggers', () => {
  const res = analyzeEmail(SAMPLE_PRESETS.clean);
  assert.ok(res.score >= 85, `Expected clean preset >= 85, got ${res.score}`);
  assert.equal(res.grade, 'ready');
  assert.equal(res.matchedTriggers.length, 0);
  assert.equal(res.checks.subject.status, 'pass');
  assert.equal(res.checks.length.status, 'pass');
  assert.equal(res.checks.spam.status, 'pass');
  assert.equal(res.checks.links.status, 'pass');
  assert.equal(res.checks.cta.status, 'pass');
});

test('risky salesy preset scores at_risk (< 55) and flags all 5 categories', () => {
  const res = analyzeEmail(SAMPLE_PRESETS.risky);
  assert.ok(res.score < 55, `Expected risky preset < 55, got ${res.score}`);
  assert.equal(res.grade, 'at_risk');
  assert.ok(res.matchedTriggers.length >= 6);
  assert.equal(res.checks.subject.status, 'fail');
  assert.equal(res.checks.spam.status, 'fail');
  assert.equal(res.checks.links.status, 'fail');
  assert.equal(res.checks.cta.status, 'fail');
  assert.ok(res.checks.subject.issues.some((i) => i.code === 'subject_deceptive_prefix'));
  assert.ok(res.checks.subject.issues.some((i) => i.code === 'subject_punctuation'));
  assert.ok(res.checks.links.issues.some((i) => i.code === 'url_shortener'));
  assert.ok(res.checks.links.issues.some((i) => i.code === 'raw_ip_link'));
});

test('subject line rule flags deceptive Re:/Fwd:, ALL CAPS, and excessive length', () => {
  const res = analyzeEmail({
    subject: 'Fwd: SPECIAL FACTORY PROPOSAL FOR YOUR ENTIRE PROCUREMENT DEPARTMENT IN 2026!!!',
    body: SAMPLE_PRESETS.clean.body,
  });
  assert.equal(res.checks.subject.status, 'fail');
  const codes = res.checks.subject.issues.map((i) => i.code);
  assert.ok(codes.includes('subject_deceptive_prefix'));
  assert.ok(codes.includes('subject_all_caps'));
  assert.ok(codes.includes('subject_punctuation'));
  assert.ok(codes.includes('subject_too_long'));
});

test('word count rule flags walls of text (> 180 words)', () => {
  const longBody = 'Hi Lukas, we manufacture precision parts for your catalog. '.repeat(25) + 'Would you like a spec sheet?';
  const res = analyzeEmail({
    subject: 'CNC housings for NordWerk',
    body: longBody,
  });
  assert.ok(res.stats.bodyWords > 180);
  assert.equal(res.checks.length.status, 'fail');
  assert.ok(res.checks.length.issues.some((i) => i.code === 'body_wall_of_text'));
});

test('links rule allows 1 clean link but flags 2+ links or shorteners', () => {
  const resOne = analyzeEmail({
    subject: 'CNC housings for NordWerk',
    body: SAMPLE_PRESETS.clean.body,
  });
  assert.equal(resOne.stats.linkCount, 1);
  assert.equal(resOne.checks.links.status, 'pass');

  const resShort = analyzeEmail({
    subject: 'CNC housings for NordWerk',
    body: 'Hi Lukas, noticed your catalog. See https://tinyurl.com/abc123 and https://example.com/a and https://example.com/b. Worth a look?',
  });
  assert.equal(resShort.checks.links.status, 'fail');
  assert.ok(resShort.checks.links.issues.some((i) => i.code === 'url_shortener'));
  assert.ok(resShort.checks.links.issues.some((i) => i.code === 'too_many_links'));
});

test('empty input returns score 0 without throwing', () => {
  const res = analyzeEmail({ subject: '', body: '' });
  assert.equal(res.score, 0);
  assert.equal(res.grade, 'at_risk');
  assert.equal(res.stats.bodyWords, 0);
});
