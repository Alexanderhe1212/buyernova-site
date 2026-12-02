/**
 * Cloudflare Pages Function: /api/license/revoked
 * - GET:  public JSON list of revoked license serials / machine codes, read by the desktop app every 30 min.
 * - POST: { serials: [...] } with header X-Admin-Token = ADMIN_TOKEN → replaces the list.
 */
import { json, safeEqual } from '../../../lib/license.js';

const KEY = 'revoked:list';

export async function onRequestGet({ env }) {
  const list = env.BUYERNOVA_LEADS ? (await env.BUYERNOVA_LEADS.get(KEY, 'json')) || [] : [];
  return json({ revoked: list }, 200, { 'Cache-Control': 'public, max-age=300' });
}

export async function onRequestPost({ request, env }) {
  const token = env.ADMIN_TOKEN || '';
  if (token.length < 16 || !safeEqual(token, request.headers.get('X-Admin-Token'))) return json({ ok: false }, 401);
  let data = {};
  try {
    data = await request.json();
  } catch {
    return json({ ok: false, error: 'Invalid JSON' }, 400);
  }
  const list = [...new Set((data.serials || []).map((s) => String(s).trim()).filter((s) => /^(SN\d{6}-[0-9A-F]{8}|BRM-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4})$/.test(s)))];
  await env.BUYERNOVA_LEADS.put(KEY, JSON.stringify(list));
  return json({ ok: true, count: list.length });
}
