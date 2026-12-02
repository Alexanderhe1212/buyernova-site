/**
 * Cloudflare Pages Function: /api/order
 * POST { query: "<the success page query string>" } → { status: 'issued' | 'processing' | 'manual', code? }
 *
 * The success redirect from Creem carries a `signature` (SHA-256 of "k=v|...|salt=<API key>", params in
 * arrival order, empty values skipped). We verify it before revealing the license code.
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

  const rec = env.BUYERNOVA_LEADS ? await env.BUYERNOVA_LEADS.get(`license:${checkoutId}`, 'json') : null;
  if (!rec) return json({ ok: true, status: 'processing' });
  if (rec.status !== 'issued') return json({ ok: true, status: rec.status || 'manual' });
  return json({ ok: true, status: 'issued', code: rec.code, plan: rec.plan, mid: rec.mid, exp: rec.exp, sn: rec.sn });
}
