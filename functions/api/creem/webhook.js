/**
 * Cloudflare Pages Function: /api/creem/webhook
 * Verifies the Creem `creem-signature` (HMAC-SHA256 of the raw body with CREEM_WEBHOOK_SECRET) and,
 * on a paid `checkout.completed`, signs a BRK1 license for the machine code stored in the checkout metadata.
 * Idempotent per checkout id. The code is stored in KV and shown on /activate/success.
 *
 * Secrets: CREEM_WEBHOOK_SECRET, LICENSE_SIGNING_KEY (PKCS#8 PEM). KV: BUYERNOVA_LEADS.
 */
import { PLANS, MID_RE, json, hmacSha256Hex, safeEqual, importSigningKey, issueLicense } from '../../../lib/license.js';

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
  if (evt.eventType !== 'checkout.completed') return json({ ok: true, ignored: evt.eventType || '' });

  const ck = evt.object || {};
  const order = ck.order || {};
  if (order.status && order.status !== 'paid') return json({ ok: true, ignored: `order ${order.status}` });
  const kv = env.BUYERNOVA_LEADS;
  if (!kv) return json({ ok: false, error: 'KV not bound' }, 500);

  const doneKey = `license:${ck.id}`;
  if (await kv.get(doneKey)) return json({ ok: true, duplicate: true });

  const meta = ck.metadata || {};
  let mid = String(meta.mid || '').toUpperCase();
  let plan = String(meta.plan || '');
  if ((!mid || !plan) && ck.request_id) {
    const pending = await kv.get(`pending:${ck.request_id}`, 'json');
    if (pending) {
      mid = mid || pending.mid;
      plan = plan || pending.plan;
    }
  }
  const customer = ck.customer || {};
  const record = {
    checkout_id: ck.id,
    order_id: order.id || '',
    request_id: ck.request_id || '',
    plan,
    mid,
    email: customer.email || '',
    name: customer.name || meta.company || '',
    country: customer.country || '',
    amount_paid: order.amount_paid ?? order.amount ?? null,
    currency: order.currency || '',
    paid_at: new Date().toISOString(),
  };

  if (!PLANS[plan] || !MID_RE.test(mid)) {
    // Paid but cannot auto-issue: keep for manual handling in the CRM sync (lead:*) instead of losing it.
    await kv.put(`lead:${record.paid_at}:${ck.id}`, JSON.stringify({ ...record, ticket_id: ck.id, message: 'Creem paid order needs manual license (missing machine code/plan)' }));
    await kv.put(doneKey, JSON.stringify({ ...record, status: 'manual' }));
    return json({ ok: true, manual: true });
  }

  let issued;
  try {
    const key = await importSigningKey(env.LICENSE_SIGNING_KEY);
    issued = await issueLicense(key, { mid, plan, customer: record.name || record.email });
  } catch (e) {
    console.log('[LICENSE_SIGN_ERROR]', String(e));
    return json({ ok: false, error: 'signing failed' }, 500); // Creem retries the webhook
  }
  const stored = { ...record, status: 'issued', code: issued.code, sn: issued.payload.sn, exp: issued.payload.exp, tier: issued.payload.tier };
  await kv.put(doneKey, JSON.stringify(stored));
  await kv.put(`issued:${issued.payload.sn}`, JSON.stringify(stored));
  if (plan === 'trial') await kv.put(`trial:${mid}`, issued.payload.sn);
  // Also surfaces in the owner's local CRM via /api/contact sync (lead:* keys).
  await kv.put(
    `lead:${record.paid_at}:${ck.id}`,
    JSON.stringify({ ticket_id: ck.id, submitted_at: record.paid_at, name: record.name, email: record.email, plan, machine_code: mid,
      payment_ref: `Creem ${record.order_id} ${record.amount_paid ?? ''} ${record.currency}`.trim(), message: `Auto-issued ${issued.payload.sn}`, cf_country: record.country }),
    { expirationTtl: 60 * 60 * 24 * 90 }
  );
  return json({ ok: true, sn: issued.payload.sn });
}
