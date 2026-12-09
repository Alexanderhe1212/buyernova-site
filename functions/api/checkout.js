/**
 * Cloudflare Pages Function: /api/checkout
 * - GET:  { enabled, plans } — which plans can be paid online (Creem configured).
 * - POST: { plan, mid?, email?, company?, lang? } → creates a 1-click Creem checkout session.
 *         `mid` is completely OPTIONAL: buyers can pay first on the website without installing the app,
 *         receive an instant `BNO-XXXX-XXXX-XXXX` activation pass, and activate inside BuyerNova in 1 click.
 */
import { PLANS, MID_RE, json, creemApiBase, productFor } from '../../lib/license.js';

const SITE = 'https://buyernova.com';

function enabledPlans(env) {
  if (!env.CREEM_API_KEY) return [];
  return Object.keys(PLANS).filter((p) => productFor(env, p));
}

export async function onRequestGet({ env }) {
  const plans = enabledPlans(env);
  return json({ enabled: plans.length > 0, plans });
}

export async function onRequestPost({ request, env }) {
  let data = {};
  try {
    data = await request.json();
  } catch {
    return json({ ok: false, error: 'Invalid JSON' }, 400);
  }
  const plan = String(data.plan || '').trim();
  const mid = String(data.mid || '').trim().toUpperCase();
  const lang = data.lang === 'zh' ? 'zh' : 'en';
  if (!PLANS[plan]) return json({ ok: false, error: 'Unknown plan' }, 400);
  if (mid && !MID_RE.test(mid)) {
    return json({ ok: false, error: lang === 'zh' ? '设备号格式应为 BRM-XXXX-XXXX-XXXX（或留空直接购买）' : 'Invalid machine code format (or leave blank to buy directly)' }, 400);
  }
  const product = productFor(env, plan);
  if (!env.CREEM_API_KEY || !product) return json({ ok: false, error: 'Online payment is not enabled for this plan yet' }, 503);

  if (plan === 'trial' && mid && env.BUYERNOVA_LEADS && (await env.BUYERNOVA_LEADS.get(`trial:${mid}`))) {
    return json({
      ok: false,
      error: lang === 'zh' ? '这台电脑已使用过 24 小时体验卡，请选择月卡或年卡' : 'This machine already used its 24-hour pass. Please choose a monthly or annual plan.',
    }, 409);
  }

  const rnd = [...crypto.getRandomValues(new Uint8Array(6))].map((b) => b.toString(16).padStart(2, '0')).join('');
  const requestId = mid ? `BN-${plan}-${mid}-${rnd}` : `BN-${plan}-DIRECT-${rnd}`;
  const metadata = {
    plan,
    company: String(data.company || '').slice(0, 80),
  };
  if (mid) metadata.mid = mid;

  const body = {
    product_id: product,
    request_id: requestId,
    success_url: `${SITE}${lang === 'zh' ? '/zh' : ''}/activate/success`,
    metadata,
  };
  const email = String(data.email || '').trim();
  if (/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) body.customer = { email };

  const res = await fetch(`${creemApiBase(env)}/v1/checkouts`, {
    method: 'POST',
    headers: { 'x-api-key': env.CREEM_API_KEY, 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  let out = {};
  try {
    out = await res.json();
  } catch {}
  if (!res.ok || !out.checkout_url) {
    console.log('[CREEM_CHECKOUT_ERROR]', res.status, JSON.stringify(out).slice(0, 500));
    return json({ ok: false, error: 'Payment provider error, please try again or contact support' }, 502);
  }
  if (env.BUYERNOVA_LEADS) {
    await env.BUYERNOVA_LEADS.put(
      `pending:${requestId}`,
      JSON.stringify({ mid, plan, checkout_id: out.id, created_at: new Date().toISOString() }),
      { expirationTtl: 60 * 60 * 24 * 7 }
    );
  }
  return json({ ok: true, checkout_url: out.checkout_url });
}
