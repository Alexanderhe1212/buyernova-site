/**
 * Cloudflare Pages Function: /api/order
 * POST { query: "<the success page query string>" } →
 *   { status: 'ready' | 'issued' | 'processing' | 'manual' | 'refunded', pass_code?, code?, seats?, ... }
 *
 * Verifies Creem's redirect `signature` before revealing the activation pass or license key.
 */
import { json, sha256Hex, safeEqual } from '../../lib/license.js';

export async function onRequestPost({ request, env }) {
  let data = {};
  try {
    data = await request.json();
  } catch {
    return json({ ok: false, error: 'Invalid JSON' }, 400);
  }
  const qs = new URLSearchParams(String(data.query || '').replace(/^\?/, ''));
  const signature = qs.get('signature') || '';
  const checkoutId = qs.get('checkout_id') || '';
  if (!checkoutId || !signature) return json({ ok: false, error: 'Missing checkout parameters' }, 400);
  if (!env.CREEM_API_KEY) return json({ ok: false, error: 'not configured' }, 503);

  const parts = [];
  for (const [k, v] of qs.entries()) {
    if (k === 'signature' || v === '' || v === 'null') continue;
    parts.push(`${k}=${v}`);
  }
  parts.push(`salt=${env.CREEM_API_KEY}`);
  const expected = await sha256Hex(parts.join('|'));
  if (!safeEqual(expected, signature)) return json({ ok: false, error: 'Invalid signature' }, 401);

  let rec = env.BUYERNOVA_LEADS ? await env.BUYERNOVA_LEADS.get(`license:${checkoutId}`, 'json') : null;
  if (!rec) return json({ ok: true, status: 'processing' });
  if (rec.pass_code && env.BUYERNOVA_LEADS) {
    const latest = await env.BUYERNOVA_LEADS.get(`pass:${rec.pass_code}`, 'json');
    if (latest) rec = latest;
  }
  if (rec.status !== 'issued' && rec.status !== 'ready') {
    return json({ ok: true, status: rec.status || 'manual' });
  }
  return json({
    ok: true,
    status: rec.status,
    pass_code: rec.pass_code || '',
    code: rec.code || '',
    plan: rec.plan,
    mid: rec.mid || '',
    email: rec.email || '',
    seats: rec.seats || 1,
    exp: rec.exp || '',
    sn: rec.sn || '',
  });
}
