import test from 'node:test';
import assert from 'node:assert/strict';
import { canonicalRedirect } from '../lib/canonical-host.js';

test('www and pages.dev alias redirect to apex with path and query', () => {
  assert.equal(canonicalRedirect('https://www.buyernova.com/pricing?plan=pro'), 'https://buyernova.com/pricing?plan=pro');
  assert.equal(canonicalRedirect('http://WWW.buyernova.com/'), 'https://buyernova.com/');
  assert.equal(canonicalRedirect('https://buyernova.pages.dev/zh/docs'), 'https://buyernova.com/zh/docs');
});

test('apex, preview deployments and API calls on apex are untouched', () => {
  assert.equal(canonicalRedirect('https://buyernova.com/api/checkout'), null);
  assert.equal(canonicalRedirect('https://4c90b26a.buyernova.pages.dev/'), null);
});
