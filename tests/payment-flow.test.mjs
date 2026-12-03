// End-to-end payment flow with the real Pages Function handlers, a fake API key and in-memory KV:
// Creem webhook (HMAC) → BRK1 issued → success-page redirect (SHA-256 per Creem docs) → code returned.
// Run: node --test tests/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { webcrypto, generateKeyPairSync, createVerify, createHmac, createHash } from 'node:crypto';
import { onRequestPost as webhook } from '../functions/api/creem/webhook.js';
import { onRequestPost as order } from '../functions/api/order.js';

if (!globalThis.crypto) globalThis.crypto = webcrypto;

const { privateKey, publicKey } = generateKeyPairSync('ec', { namedCurve: 'prime256v1' });

function memKV() {
  const m = new Map();
  return {
    m,
    async get(k, type) {
      const v = m.get(k);
      if (v === undefined) return null;
      return type === 'json' ? JSON.parse(v) : v;
    },
    async put(k, v) { m.set(k, v); },
  };
}

const API_KEY = 'creem_fake_test_key';
const WH_SECRET = 'whsec_fake';
const env = () => ({
  CREEM_API_KEY: API_KEY,
  CREEM_WEBHOOK_SECRET: WH_SECRET,
  LICENSE_SIGNING_KEY: privateKey.export({ type: 'pkcs8', format: 'pem' }),
  BUYERNOVA_LEADS: memKV(),
});

const event = (mid, plan, ck = 'ch_1') => JSON.stringify({
  id: 'evt_1', eventType: 'checkout.completed',
  object: { id: ck, request_id: `BN-${plan}-${mid}-x`, order: { id: 'ord_1', status: 'paid', amount_paid: 19900, currency: 'USD' },
    customer: { email: 'a@b.co' }, metadata: { mid, plan } },
});
const postWebhook = (e, body, sig) => webhook({ env: e, request: new Request('https://x/api/creem/webhook', {
  method: 'POST', headers: { 'creem-signature': sig ?? createHmac('sha256', WH_SECRET).update(body).digest('hex') }, body }) });

// Redirect query exactly as Creem documents it: params in arrival order, empty skipped, salt=<API key>.
function redirectQuery(ck, key = API_KEY) {
  const p = [['request_id', 'BN-pro-x'], ['checkout_id', ck], ['order_id', 'ord_1'], ['customer_id', 'cust_1'], ['subscription_id', ''], ['product_id', 'prod_1']];
  const sig = createHash('sha256').update(p.filter(([, v]) => v).map(([a, b]) => `${a}=${b}`).concat(`salt=${key}`).join('|')).digest('hex');
  return '?' + p.map(([a, b]) => `${a}=${b}`).join('&') + `&signature=${sig}`;
}
const postOrder = (e, query) => order({ env: e, request: new Request('https://x/api/order', { method: 'POST', body: JSON.stringify({ query }) }) });

test('paid checkout → webhook issues BRK1 → success page reveals it', async () => {
  const e = env();
  const mid = 'BRM-1A2B-3C4D-5E6F';
  let r = await postWebhook(e, event(mid, 'pro'));
  assert.equal(r.status, 200);
  const sn = (await r.json()).sn;
  assert.match(sn, /^SN\d{6}-[0-9A-F]{8}$/);

  r = await postWebhook(e, event(mid, 'pro'));
  assert.deepEqual(await r.json(), { ok: true, duplicate: true }, 'Creem retries must not issue a second code');

  r = await postOrder(e, redirectQuery('ch_1'));
  const d = await r.json();
  assert.equal(d.status, 'issued');
  assert.equal(d.mid, mid);
  const [, p64, s64] = d.code.split('.');
  const dec = (s) => Buffer.from(s.replace(/-/g, '+').replace(/_/g, '/'), 'base64');
  const v = createVerify('SHA256');
  v.update(dec(p64));
  assert.ok(v.verify(publicKey, dec(s64)), 'code must verify with the public key');
  assert.equal(JSON.parse(dec(p64)).tier, 'pro');
});

test('success page before the webhook arrives says processing', async () => {
  const r = await postOrder(env(), redirectQuery('ch_late'));
  assert.equal((await r.json()).status, 'processing');
});

test('forged webhook and forged redirect are rejected', async () => {
  const e = env();
  const body = event('BRM-1A2B-3C4D-5E6F', 'pro');
  assert.equal((await postWebhook(e, body, 'deadbeef')).status, 401);
  assert.equal(e.BUYERNOVA_LEADS.m.size, 0);
  await postWebhook(e, body);
  assert.equal((await postOrder(e, redirectQuery('ch_1', 'wrong_key'))).status, 401);
});

test('paid order without machine code is kept for manual license', async () => {
  const e = env();
  const r = await postWebhook(e, event('', 'pro', 'ch_m'));
  assert.deepEqual(await r.json(), { ok: true, manual: true });
  assert.equal((await (await postOrder(e, redirectQuery('ch_m'))).json()).status, 'manual');
});

test('trial: one per machine is recorded', async () => {
  const e = env();
  await postWebhook(e, event('BRM-AAAA-BBBB-CCCC', 'trial', 'ch_t'));
  assert.ok(await e.BUYERNOVA_LEADS.get('trial:BRM-AAAA-BBBB-CCCC'));
});

// ---- Refunds ----
const refundEvent = ({ id = 'ref_1', checkout = 'ch_1', status = 'refunded', refunded = 900, paid = 900 } = {}) => JSON.stringify({
  id: 'evt_r', eventType: 'refund.created',
  object: { id, object: 'refund', status: 'succeeded', refund_amount: refunded, refund_currency: 'USD',
    transaction: { id: 'tran_1', amount_paid: paid, status, refunded_amount: refunded, order: 'ord_1' },
    checkout: { id: checkout }, order: { id: 'ord_1' }, customer: { email: 'a@b.co' } },
});
const revokedList = async (e) => (await e.BUYERNOVA_LEADS.get('revoked:list', 'json')) || [];

test('full refund revokes the issued serial (not the machine) and success page stops revealing the code', async () => {
  const e = env();
  const mid = 'BRM-1A2B-3C4D-5E6F';
  const sn = (await (await postWebhook(e, event(mid, 'trial'))).json()).sn;
  const r = await postWebhook(e, refundEvent());
  assert.deepEqual(await r.json(), { ok: true, revoked: sn });
  assert.deepEqual(await revokedList(e), [sn]);
  assert.ok(!(await revokedList(e)).includes(mid), 'machine code must not be revoked');
  const d = await (await postOrder(e, redirectQuery('ch_1'))).json();
  assert.equal(d.status, 'refunded');
  assert.equal(d.code, undefined);
  assert.deepEqual(await (await postWebhook(e, refundEvent())).json(), { ok: true, duplicate: true });
});

test('refund keeps earlier revocations and does not add duplicates', async () => {
  const e = env();
  await e.BUYERNOVA_LEADS.put('revoked:list', JSON.stringify(['SN261201-AAAAAAAA']));
  const sn = (await (await postWebhook(e, event('BRM-1A2B-3C4D-5E6F', 'pro'))).json()).sn;
  await postWebhook(e, refundEvent({ id: 'ref_a' }));
  await postWebhook(e, refundEvent({ id: 'ref_b' }));
  assert.deepEqual(await revokedList(e), ['SN261201-AAAAAAAA', sn]);
});

test('partial refund does not revoke and is flagged for manual review', async () => {
  const e = env();
  await postWebhook(e, event('BRM-1A2B-3C4D-5E6F', 'pro'));
  const r = await postWebhook(e, refundEvent({ status: 'partially_refunded', refunded: 300, paid: 900 }));
  assert.deepEqual(await r.json(), { ok: true, partial: true });
  assert.deepEqual(await revokedList(e), []);
  assert.ok([...e.BUYERNOVA_LEADS.m.keys()].some((k) => k.startsWith('lead:') && e.BUYERNOVA_LEADS.m.get(k).includes('Partial refund')));
});

test('refund for an unknown checkout is flagged, nothing revoked; forged refund is rejected', async () => {
  const e = env();
  const r = await postWebhook(e, refundEvent({ checkout: 'ch_unknown' }));
  assert.deepEqual(await r.json(), { ok: true, manual: true });
  assert.deepEqual(await revokedList(e), []);
  assert.equal((await postWebhook(e, refundEvent(), 'deadbeef')).status, 401);
});
