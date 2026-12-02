// Run: node --test tests/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { webcrypto, generateKeyPairSync, createVerify, createHmac, createHash } from 'node:crypto';
import { issueLicense, importSigningKey, hmacSha256Hex, sha256Hex, safeEqual, MID_RE } from '../lib/license.js';

if (!globalThis.crypto) globalThis.crypto = webcrypto;

const { privateKey, publicKey } = generateKeyPairSync('ec', { namedCurve: 'prime256v1' });
const pkcs8 = privateKey.export({ type: 'pkcs8', format: 'pem' });
const spki = publicKey.export({ type: 'spki', format: 'pem' });

const b64urlDecode = (s) => Buffer.from(s.replace(/-/g, '+').replace(/_/g, '/'), 'base64');

test('issues a DER-signed BRK1 code that OpenSSL-style verifiers accept', async () => {
  const key = await importSigningKey(pkcs8);
  const now = new Date('2026-12-02T10:00:00Z');
  const { code, payload } = await issueLicense(key, { mid: 'BRM-1A2B-3C4D-5E6F', plan: 'pro', customer: 'Acme', now });
  const [prefix, p64, s64] = code.split('.');
  assert.equal(prefix, 'BRK1');
  const body = b64urlDecode(p64);
  assert.deepEqual(JSON.parse(body), payload);
  assert.equal(payload.exp, '2027-12-02T10:00:00Z');
  assert.equal(payload.tier, 'pro');
  assert.match(payload.sn, /^SN261202-[0-9A-F]{8}$/);
  const v = createVerify('SHA256');
  v.update(body);
  assert.ok(v.verify(spki, b64urlDecode(s64)), 'DER signature must verify');
});

test('trial passes carry hrs=24 and the trial tier', async () => {
  const key = await importSigningKey(pkcs8);
  const { payload } = await issueLicense(key, { mid: 'BRM-AAAA-BBBB-CCCC', plan: 'trial', customer: 'x' });
  assert.equal(payload.hrs, 24);
  assert.equal(payload.tier, 'trial');
  assert.equal(payload.cap, 25);
});

test('rejects SEC1 keys and bad machine codes', async () => {
  await assert.rejects(() => importSigningKey('-----BEGIN EC PRIVATE KEY-----\nAAAA\n-----END EC PRIVATE KEY-----'), /PKCS#8/);
  const key = await importSigningKey(pkcs8);
  await assert.rejects(() => issueLicense(key, { mid: 'BRM-XYZ', plan: 'pro' }), /machine code/);
  assert.ok(!MID_RE.test('brm-1a2b-3c4d-5e6f'));
});

test('webhook HMAC and redirect SHA-256 match Node crypto', async () => {
  const body = '{"eventType":"checkout.completed"}';
  assert.equal(await hmacSha256Hex('whsec', body), createHmac('sha256', 'whsec').update(body).digest('hex'));
  const s = 'checkout_id=ch_1|order_id=ord_1|salt=key';
  assert.equal(await sha256Hex(s), createHash('sha256').update(s).digest('hex'));
  assert.ok(safeEqual('abc', 'abc'));
  assert.ok(!safeEqual('abc', 'abd'));
  assert.ok(!safeEqual('', ''));
});
