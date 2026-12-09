/**
 * Cloudflare Pages Function: /api/creem/webhook
 * Verifies Creem `creem-signature` (HMAC-SHA256) and handles:
 *   1. `checkout.completed` (paid):
 *      - Always issues a short activation pass `BNO-XXXX-XXXX-XXXX` (`pass:<pass_code>`) supporting
 *        pay-first checkout (zero machine code needed before payment!), multi-seat Team activation (5 seats),
 *        and self-service PC transfers.
 *      - If `mid` was pre-supplied at checkout, also pre-binds & signs `BRK1` immediately (`status: 'issued'`).
 *      - If `mid` was omitted (direct pay-first checkout), stores `status: 'ready'` ready for 1-click claim in-app.
 *   2. `refund.created`:
 *      - Marks both `license:<checkout_id>` and `pass:<pass_code>` as `refunded` and revokes all bound serials (`sn`)
 *        in `revoked:list` so desktop apps deactivate automatically.
 */
import { PLANS, MID_RE, json, hmacSha256Hex, safeEqual, importSigningKey, issueLicense, newPassCode } from '../../../lib/license.js';

const REVOKED_KEY = 'revoked:list';

export async function onRequestPost({ request, env }) {
  const raw = await request.text();
  const secret = env.CREEM_WEBHOOK_SECRET || '';
  if (!secret) return json({ ok: false, error: 'not configured' }, 503);
  const expected = await hmacSha256Hex(secret, raw);
  if (!safeEqual(expected, request.headers.get('creem-signature'))) {
    return json({ ok: false, error: 'bad signature' }, 401);
  }
  let evt;
  try {
    evt = JSON.parse(raw);
  } catch {
    return json({ ok: false, error: 'bad json' }, 400);
  }
  if (evt.eventType === 'refund.created') return handleRefund(evt, env);
  if (evt.eventType !== 'checkout.completed') return json({ ok: true, ignored: evt.eventType || '' });

  const ck = evt.object || {};
  const order = ck.order || {};
  if (order.status && order.status !== 'paid') return json({ ok: true, ignored: `order ${order.status}` });
  const kv = env.BUYERNOVA_LEADS;
  if (!kv) return json({ ok: false, error: 'KV not bound' }, 500);

  const doneKey = `license:${ck.id}`;
  if (await kv.get(doneKey)) return json({ ok: true, duplicate: true });

  const meta = ck.metadata || {};
  let mid = String(meta.mid || '').trim().toUpperCase();
  let plan = String(meta.plan || '').trim();
  if ((!mid || !plan) && ck.request_id) {
    const pending = await kv.get(`pending:${ck.request_id}`, 'json');
    if (pending) {
      mid = mid || String(pending.mid || '').trim().toUpperCase();
      plan = plan || String(pending.plan || '').trim();
    }
  }
  const customer = ck.customer || {};
  const record = {
    checkout_id: ck.id,
    order_id: order.id || '',
    request_id: ck.request_id || '',
    plan,
    mid: MID_RE.test(mid) ? mid : '',
    email: customer.email || '',
    name: customer.name || meta.company || '',
    country: customer.country || '',
    amount_paid: order.amount_paid ?? order.amount ?? null,
    currency: order.currency || '',
    paid_at: new Date().toISOString(),
  };

  const planSpec = PLANS[plan];
  if (!planSpec) {
    await kv.put(`lead:${record.paid_at}:${ck.id}`, JSON.stringify({ ...record, ticket_id: ck.id, message: 'Creem paid order needs manual license (unknown plan)' }));
    await kv.put(doneKey, JSON.stringify({ ...record, status: 'manual' }));
    return json({ ok: true, manual: true });
  }

  // Generate unique short activation pass BNO-XXXX-XXXX-XXXX
  let passCode = newPassCode();
  for (let i = 0; i < 4; i++) {
    if (!(await kv.get(`pass:${passCode}`))) break;
    passCode = newPassCode();
  }

  // Case 1: Optional `mid` was pre-supplied (e.g. opened from older app) -> pre-sign BRK1 + activate 1st seat
  if (record.mid) {
    let issued;
    try {
      const key = await importSigningKey(env.LICENSE_SIGNING_KEY);
      issued = await issueLicense(key, { mid: record.mid, plan, customer: record.name || record.email });
    } catch (e) {
      console.log('[LICENSE_SIGN_ERROR]', String(e));
      return json({ ok: false, error: 'signing failed' }, 500);
    }
    const stored = {
      ...record,
      status: 'issued',
      pass_code: passCode,
      code: issued.code,
      sn: issued.payload.sn,
      exp: issued.payload.exp,
      tier: issued.payload.tier,
      seats: planSpec.seats,
      transfers: planSpec.transfers,
      transfers_used: 0,
      bindings: [{ mid: record.mid, sn: issued.payload.sn, code: issued.code, activated_at: record.paid_at }],
    };
    await kv.put(doneKey, JSON.stringify(stored));
    await kv.put(`pass:${passCode}`, JSON.stringify(stored));
    await kv.put(`issued:${issued.payload.sn}`, JSON.stringify(stored));
    if (plan === 'trial') await kv.put(`trial:${record.mid}`, issued.payload.sn);
    await indexEmailPass(kv, record.email, passCode);
    await kv.put(
      `lead:${record.paid_at}:${ck.id}`,
      JSON.stringify({
        ticket_id: ck.id,
        submitted_at: record.paid_at,
        name: record.name,
        email: record.email,
        plan,
        machine_code: record.mid,
        payment_ref: `Creem ${record.order_id} ${record.amount_paid ?? ''} ${record.currency}`.trim(),
        message: `Auto-issued ${issued.payload.sn} (pass ${passCode})`,
        cf_country: record.country,
      }),
      { expirationTtl: 60 * 60 * 24 * 90 }
    );
    return json({ ok: true, sn: issued.payload.sn, pass_code: passCode });
  }

  // Case 2: Pay-First direct website purchase (no machine code required before payment!)
  // Verify signing key is valid before marking ready so config errors retry cleanly
  try {
    await importSigningKey(env.LICENSE_SIGNING_KEY);
  } catch (e) {
    console.log('[LICENSE_SIGN_ERROR]', String(e));
    return json({ ok: false, error: 'signing failed' }, 500);
  }

  const stored = {
    ...record,
    status: 'ready',
    pass_code: passCode,
    tier: planSpec.tier,
    seats: planSpec.seats,
    transfers: planSpec.transfers,
    transfers_used: 0,
    bindings: [],
  };
  await kv.put(doneKey, JSON.stringify(stored));
  await kv.put(`pass:${passCode}`, JSON.stringify(stored));
  await indexEmailPass(kv, record.email, passCode);
  await kv.put(
    `lead:${record.paid_at}:${ck.id}`,
    JSON.stringify({
      ticket_id: ck.id,
      submitted_at: record.paid_at,
      name: record.name,
      email: record.email,
      plan,
      machine_code: 'PAY-FIRST',
      payment_ref: `Creem ${record.order_id} ${record.amount_paid ?? ''} ${record.currency}`.trim(),
      message: `Auto-issued Activation Pass ${passCode} (${planSpec.seats} seat)`,
      cf_country: record.country,
    }),
    { expirationTtl: 60 * 60 * 24 * 90 }
  );
  return json({ ok: true, status: 'ready', pass_code: passCode });
}

async function indexEmailPass(kv, email, passCode) {
  const clean = String(email || '').trim().toLowerCase();
  if (!clean || !clean.includes('@')) return;
  const key = `email_passes:${clean}`;
  const prev = (await kv.get(key, 'json')) || [];
  if (!prev.includes(passCode)) {
    prev.unshift(passCode);
    await kv.put(key, JSON.stringify(prev.slice(0, 25)));
  }
}

async function handleRefund(evt, env) {
  const kv = env.BUYERNOVA_LEADS;
  if (!kv) return json({ ok: false, error: 'KV not bound' }, 500);
  const ref = evt.object || {};
  const refundId = ref.id || evt.id || '';
  if (!refundId) return json({ ok: true, ignored: 'refund without id' });
  const doneKey = `refund:${refundId}`;
  if (await kv.get(doneKey)) return json({ ok: true, duplicate: true });

  const checkoutId = (ref.checkout && ref.checkout.id) || '';
  let rec = checkoutId ? await kv.get(`license:${checkoutId}`, 'json') : null;
  if (rec && rec.pass_code) {
    const latestPass = await kv.get(`pass:${rec.pass_code}`, 'json');
    if (latestPass) rec = latestPass;
  }
  const tx = ref.transaction || {};
  const refunded = Number(tx.refunded_amount ?? ref.refund_amount);
  const paid = Number(tx.amount_paid);
  const full = tx.status === 'refunded' || (Number.isFinite(refunded) && Number.isFinite(paid) && paid > 0 && refunded >= paid);
  const now = new Date().toISOString();
  const note = (message) =>
    kv.put(
      `lead:${now}:${refundId}`,
      JSON.stringify({
        ticket_id: refundId,
        submitted_at: now,
        name: (ref.customer && ref.customer.name) || '',
        email: (ref.customer && ref.customer.email) || '',
        plan: rec ? rec.plan : '',
        machine_code: rec ? rec.mid || 'PAY-FIRST' : '',
        payment_ref: `Creem refund ${refundId} checkout ${checkoutId}`,
        message,
      }),
      { expirationTtl: 60 * 60 * 24 * 90 }
    );

  if (!rec || (rec.status !== 'issued' && rec.status !== 'ready')) {
    await note('Creem refund received but no auto-issued license/pass was found for this checkout: check manually.');
    await kv.put(doneKey, JSON.stringify({ at: now, result: 'manual' }));
    return json({ ok: true, manual: true });
  }

  const serials = [];
  if (rec.sn) serials.push(rec.sn);
  for (const b of rec.bindings || []) {
    if (b && b.sn && !serials.includes(b.sn)) serials.push(b.sn);
  }

  if (!full) {
    await note(`Partial refund (${refunded}/${paid}) for ${rec.pass_code || rec.sn}: license NOT revoked, decide manually.`);
    await kv.put(doneKey, JSON.stringify({ at: now, result: 'partial', sn: rec.sn || rec.pass_code }));
    return json({ ok: true, partial: true });
  }

  if (serials.length) {
    const list = (await kv.get(REVOKED_KEY, 'json')) || [];
    for (const s of serials) {
      if (!list.includes(s)) list.push(s);
    }
    await kv.put(REVOKED_KEY, JSON.stringify(list));
  }
  const refundedRec = { ...rec, status: 'refunded', refunded_at: now, refund_id: refundId };
  await kv.put(`license:${checkoutId}`, JSON.stringify(refundedRec));
  if (rec.pass_code) {
    await kv.put(`pass:${rec.pass_code}`, JSON.stringify(refundedRec));
  }
  const label = serials.length ? serials.join(', ') : rec.pass_code;
  await note(`Full refund: license ${label} revoked automatically.`);
  await kv.put(doneKey, JSON.stringify({ at: now, result: 'revoked', sn: serials[0] || rec.pass_code, revoked_serials: serials }));
  return json({ ok: true, revoked: serials.length === 1 ? serials[0] : (serials[0] || rec.pass_code), revoked_serials: serials });
}
