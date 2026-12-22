// End-to-end payment, Pay-First BNO pass claim, 5-seat Team, PC transfer & refund test suite.
// Run: node --test tests/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { webcrypto, generateKeyPairSync, createVerify, createHmac, createHash } from 'node:crypto';
import { onRequestPost as webhook } from '../functions/api/creem/webhook.js';
import { onRequestPost as order } from '../functions/api/order.js';
import { onRequestPost as claim } from '../functions/api/license/claim.js';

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
  id: `evt_${ck}`, eventType: 'checkout.completed',
  object: {
    id: ck,
    request_id: mid ? `BN-${plan}-${mid}-x` : `BN-${plan}-DIRECT-x`,
    order: { id: 'ord_1', status: 'paid', amount_paid: 19900, currency: 'USD' },
    customer: { email: 'buyer@example.com' },
    metadata: mid ? { mid, plan } : { plan },
  },
});

const postWebhook = (e, body, sig) => webhook({
  env: e,
  request: new Request('https://x/api/creem/webhook', {
    method: 'POST',
    headers: { 'creem-signature': sig ?? createHmac('sha256', WH_SECRET).update(body).digest('hex') },
    body,
  }),
});

function redirectQuery(ck, key = API_KEY) {
  const p = [['request_id', 'BN-pro-x'], ['checkout_id', ck], ['order_id', 'ord_1'], ['customer_id', 'cust_1'], ['subscription_id', ''], ['product_id', 'prod_1']];
  const sig = createHash('sha256').update(p.filter(([, v]) => v).map(([a, b]) => `${a}=${b}`).concat(`salt=${key}`).join('|')).digest('hex');
  return '?' + p.map(([a, b]) => `${a}=${b}`).join('&') + `&signature=${sig}`;
}

const postOrder = (e, query) => order({ env: e, request: new Request('https://x/api/order', { method: 'POST', body: JSON.stringify({ query }) }) });
const postClaim = (e, payload) => claim({ env: e, request: new Request('https://x/api/license/claim', { method: 'POST', body: JSON.stringify(payload) }) });

function verifyBrk1(code) {
  const [prefix, p64, s64] = code.split('.');
  assert.equal(prefix, 'BRK1');
  const dec = (s) => Buffer.from(s.replace(/-/g, '+').replace(/_/g, '/'), 'base64');
  const v = createVerify('SHA256');
  v.update(dec(p64));
  assert.ok(v.verify(publicKey, dec(s64)), 'BRK1 signature must verify against public key');
  return JSON.parse(dec(p64));
}

test('pay-first checkout WITHOUT machine code → issues BNO pass → in-app claim signs hardware BRK1 + supports PC transfer', async () => {
  const e = env();
  const r1 = await postWebhook(e, event('', 'pro', 'ch_direct'));
  assert.equal(r1.status, 200);
  const wData = await r1.json();
  assert.equal(wData.status, 'ready');
  assert.match(wData.pass_code, /^BNO-[0-9A-Z]{4}-[0-9A-Z]{4}-[0-9A-Z]{4}$/);

  // Success page reveals BNO pass immediately
  const ordRes = await (await postOrder(e, redirectQuery('ch_direct'))).json();
  assert.equal(ordRes.status, 'ready');
  assert.equal(ordRes.pass_code, wData.pass_code);

  // 1st machine claims the pass in-app
  const mid1 = 'BRM-1111-2222-3333';
  const c1 = await postClaim(e, { pass_code: wData.pass_code.toLowerCase(), mid: mid1 });
  assert.equal(c1.status, 200);
  const d1 = await c1.json();
  const p1 = verifyBrk1(d1.code);
  assert.equal(p1.mid, mid1);
  assert.equal(p1.tier, 'pro');

  // Re-claiming on the exact same machine is idempotent (new sn, identical exp, seats_used still 1)
  const cSame = await (await postClaim(e, { pass_code: wData.pass_code, mid: mid1 })).json();
  assert.equal(cSame.ok, true);
  assert.equal(cSame.exp, d1.exp);
  assert.equal(cSame.seats_used, 1);

  // 2nd machine without transfer flag is blocked with SEAT_FULL and transfers_left=2
  const mid2 = 'BRM-4444-5555-6666';
  const cBlock = await postClaim(e, { pass_code: wData.pass_code, mid: mid2 });
  assert.equal(cBlock.status, 409);
  const dBlock = await cBlock.json();
  assert.equal(dBlock.error_code, 'SEAT_FULL');
  assert.equal(dBlock.transfers_left, 2);

  // Self-service PC transfer (transfer: true) revokes Machine 1's serial and binds Machine 2!
  const cTrans = await postClaim(e, { pass_code: wData.pass_code, mid: mid2, transfer: true });
  assert.equal(cTrans.status, 200);
  const dTrans = await cTrans.json();
  const p2 = verifyBrk1(dTrans.code);
  assert.equal(p2.mid, mid2);
  assert.equal(dTrans.transfers_left, 1);
  const revoked = (await e.BUYERNOVA_LEADS.get('revoked:list', 'json')) || [];
  assert.ok(revoked.includes(cSame.sn), 'replaced machine serial must be added to revoked:list');
});

test('5-seat Team pass unlocks 5 distinct machines, blocks 6th, and full refund revokes all 5 serials', async () => {
  const e = env();
  const wData = await (await postWebhook(e, event('', 'team', 'ch_team'))).json();
  const mids = [
    'BRM-AAAA-0001-0001',
    'BRM-AAAA-0002-0002',
    'BRM-AAAA-0003-0003',
    'BRM-AAAA-0004-0004',
    'BRM-AAAA-0005-0005',
  ];
  const issuedSerials = [];
  for (const m of mids) {
    const r = await postClaim(e, { pass_code: wData.pass_code, mid: m });
    assert.equal(r.status, 200);
    const d = await r.json();
    issuedSerials.push(d.sn);
  }
  const r6 = await postClaim(e, { pass_code: wData.pass_code, mid: 'BRM-AAAA-0006-0006' });
  assert.equal(r6.status, 409);

  // Full refund revokes all 5 serials and disables future claims
  const refBody = JSON.stringify({
    id: 'evt_ref_team',
    eventType: 'refund.created',
    object: {
      id: 'ref_team_1',
      status: 'succeeded',
      refund_amount: 49900,
      transaction: { id: 'tr_t', amount_paid: 49900, status: 'refunded', refunded_amount: 49900 },
      checkout: { id: 'ch_team' },
    },
  });
  const refRes = await postWebhook(e, refBody);
  assert.equal(refRes.status, 200);
  const revoked = (await e.BUYERNOVA_LEADS.get('revoked:list', 'json')) || [];
  for (const sn of issuedSerials) {
    assert.ok(revoked.includes(sn), `serial ${sn} must be revoked on full refund`);
  }
  const afterRef = await postClaim(e, { pass_code: wData.pass_code, mid: mids[0] });
  assert.equal(afterRef.status, 403);
});

test('pre-bound checkout WITH machine code still issues BRK1 immediately and reveals it on success page', async () => {
  const e = env();
  const mid = 'BRM-1A2B-3C4D-5E6F';
  let r = await postWebhook(e, event(mid, 'pro'));
  assert.equal(r.status, 200);
  const w = await r.json();
  assert.match(w.sn, /^SN\d{6}-[0-9A-F]{8}$/);
  assert.match(w.pass_code, /^BNO-/);

  r = await postWebhook(e, event(mid, 'pro'));
  assert.deepEqual(await r.json(), { ok: true, duplicate: true });

  r = await postOrder(e, redirectQuery('ch_1'));
  const d = await r.json();
  assert.equal(d.status, 'issued');
  assert.equal(d.mid, mid);
  assert.equal(verifyBrk1(d.code).tier, 'pro');
});

test('success page before webhook arrives says processing; forged webhook & redirect rejected', async () => {
  assert.equal((await (await postOrder(env(), redirectQuery('ch_late'))).json()).status, 'processing');
  const e = env();
  const body = event('BRM-1A2B-3C4D-5E6F', 'pro');
  assert.equal((await postWebhook(e, body, 'deadbeef')).status, 401);
  assert.equal(e.BUYERNOVA_LEADS.m.size, 0);
  await postWebhook(e, body);
  assert.equal((await postOrder(e, redirectQuery('ch_1', 'wrong_key'))).status, 401);
});

test('paid order with unknown plan is kept for manual license', async () => {
  const e = env();
  const r = await postWebhook(e, event('', '', 'ch_m'));
  assert.deepEqual(await r.json(), { ok: true, manual: true });
  assert.equal((await (await postOrder(e, redirectQuery('ch_m'))).json()).status, 'manual');
});

test('trial: one per machine enforced across both pre-bound and pay-first claims', async () => {
  const e = env();
  const mid = 'BRM-AAAA-BBBB-CCCC';
  const w1 = await (await postWebhook(e, event('', 'trial', 'ch_t1'))).json();
  assert.equal((await postClaim(e, { pass_code: w1.pass_code, mid })).status, 200);
  assert.ok(await e.BUYERNOVA_LEADS.get(`trial:${mid}`));

  const w2 = await (await postWebhook(e, event('', 'trial', 'ch_t2'))).json();
  const r2 = await postClaim(e, { pass_code: w2.pass_code, mid });
  assert.equal(r2.status, 409);
  assert.equal((await r2.json()).error_code, 'TRIAL_USED');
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
  const rJson = await r.json();
  assert.equal(rJson.ok, true);
  assert.equal(rJson.revoked, sn);
  assert.deepEqual(await revokedList(e), [sn]);
  assert.ok(!(await revokedList(e)).includes(mid));
  const d = await (await postOrder(e, redirectQuery('ch_1'))).json();
  assert.equal(d.status, 'refunded');
  assert.equal(d.code, undefined);
  assert.deepEqual(await (await postWebhook(e, refundEvent())).json(), { ok: true, duplicate: true });
});

test('partial refund does not revoke and unknown checkout refund is flagged manually', async () => {
  const e = env();
  await postWebhook(e, event('BRM-1A2B-3C4D-5E6F', 'pro'));
  const r = await postWebhook(e, refundEvent({ status: 'partially_refunded', refunded: 300, paid: 900 }));
  assert.deepEqual(await r.json(), { ok: true, partial: true });
  assert.deepEqual(await revokedList(e), []);

  const rUnk = await postWebhook(e, refundEvent({ id: 'ref_unk', checkout: 'ch_unknown' }));
  assert.deepEqual(await rUnk.json(), { ok: true, manual: true });
  assert.equal((await postWebhook(e, refundEvent(), 'deadbeef')).status, 401);
});

test('a Team transfer shows which seat is next and never treats other inputs as consent', async () => {
  const e = env();
  const w = await (await postWebhook(e, event('', 'team', 'ch_team_move'))).json();
  const mids = Array.from({length:7}, (_,i)=>`BRM-1200-8100-000${i + 1}`);
  const assigned = [];
  const claimFor = (mid, args = {}) => postClaim(e, {pass_code:w.pass_code, mid, ...args});
  for (const mid of mids.slice(0,5)) {
    const r = await claimFor(mid);
    assert.equal(r.status,200);
    assigned.push((await r.json()).sn);
  }
  const before = [...e.BUYERNOVA_LEADS.m.entries()];
  for (const transfer of ['false', 'true', false, undefined, 0, null, {}, 1]) {
    const r = await claimFor(mids[5],{transfer});
    assert.equal(r.status,409);
    const out = await r.json();
    assert.equal(out.error_code,'SEAT_FULL');
    assert.equal(out.transfers_left,5);
    assert.ok(out.error.includes('BRM-1200****0001'));
    assert.ok(!out.error.includes('0002'));
    assert.ok(!out.error.includes(w.pass_code));
    assert.equal(out.bound_machines.split(', ').length,5);
    assert.deepEqual([...e.BUYERNOVA_LEADS.m.entries()],before);
  }
  const moved=await claimFor(mids[5],{transfer:true});
  assert.equal(moved.status,200);
  assert.equal((await moved.json()).transfers_left,4);
  const next=await claimFor(mids[6]);
  assert.equal(next.status,409);
  const warn=await next.json();
  assert.equal(warn.transfers_left,4);
  assert.ok(warn.error.includes('BRM-1200****0002'));
  assert.ok(!warn.error.includes('0001'));
  assert.deepEqual(await e.BUYERNOVA_LEADS.get('revoked:list','json'),[assigned[0]]);
});
