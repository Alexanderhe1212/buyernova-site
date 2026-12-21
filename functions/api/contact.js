/**
 * A public submission is an inquiry only. The private bridge acknowledges a
 * committed local copy without deleting the source or extending its retention.
 */
const KEEP_SECONDS = 90 * 86400;
const PAGE = 50;
const KEY = /^lead:(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z):(BN-\d{8}-[A-Z0-9]{4,32})$/;

function json(data, status = 200) {
  return Response.json(data, {
    status,
    headers: {
      'Cache-Control': 'private, no-store',
      'X-Content-Type-Options': 'nosniff',
      'Access-Control-Allow-Origin': 'https://buyernova.com',
      'Access-Control-Allow-Methods': 'GET, POST, PUT, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type, Accept, X-BuyerNova-Sync-Token',
    },
  });
}

export function onRequestOptions() {
  return new Response(null, { status: 204, headers: json({}).headers });
}

function privateGuard({ request, env }) {
  const token = (env?.SYNC_TOKEN || '').trim();
  if (token.length < 16 || request.headers.get('X-BuyerNova-Sync-Token') !== token) {
    return json({ ok: false, error: 'Unauthorized' }, 401);
  }
  if (!env.BUYERNOVA_LEADS) return unavailable();
  return null;
}

function unavailable() {
  return json({ ok: false, error: 'Receipt unavailable. Keep your copy and contact support.' }, 503);
}

export async function onRequestGet(context) {
  const failure = privateGuard(context);
  if (failure) return failure;
  const url = new URL(context.request.url);
  if (url.searchParams.has('ack')) return json({ ok: false, error: 'Use receipt v2' }, 405);
  if (url.searchParams.get('health') === '1') {
    // Authenticate and read only a dedicated, non-inquiry key.
    try {
      await context.env.BUYERNOVA_LEADS.get('health:connection');
      return json({ ok: true, kv_bound: true, receipt_v: 2 });
    } catch { return unavailable(); }
  }
  const kv = context.env.BUYERNOVA_LEADS;
  const items = [];
  // Each immutable ticket has a unique key. A read-modify-write on one shared
  // index can drop simultaneous submissions or hide older (>50) tickets.
  let cursor;
  let held = 0;
  try {
    do {
      const page = await kv.list({ prefix: 'lead:', limit: 1000, cursor });
      for (const { name, metadata } of page.keys) {
        if (metadata?.received === true) continue;
        const m = KEY.exec(name);
        if (!m) { held++; continue; }
        const item = await kv.get(name, 'json');
        if (!item || item.crm_received_at) continue;
        if (item.ticket_id !== m[2] || item.submitted_at !== m[1]) { held++; continue; }
        items.push({ ...item, kv_key: name });
        if (items.length === PAGE) break;
      }
      if (page.list_complete || items.length === PAGE) break;
      if (!page.cursor || cursor === page.cursor) return unavailable();
      cursor = page.cursor;
    } while (cursor);
    return json({ ok: true, receipt_v: 2, kv_bound: true, items, held });
  } catch {
    return unavailable();
  }
}

export async function onRequestPut(context) {
  const failure = privateGuard(context);
  if (failure) return failure;
  const { received } = await context.request.json().catch(() => null) || {};
  if (!Array.isArray(received) || !received.length || received.length > PAGE ||
      received.some(k => typeof k !== 'string' || !KEY.test(k)) || new Set(received).size !== received.length) {
    return json({ ok: false, error: 'Invalid receipts' }, 400);
  }
  const kv = context.env.BUYERNOVA_LEADS;
  const now = new Date();
  try {
    for (const key of received) {
      const [, stamp, ticket] = KEY.exec(key);
      const item = await kv.get(key, 'json');
      if (!item || item.ticket_id !== ticket || item.submitted_at !== stamp) {
        return json({ ok: false, error: 'Receipt unavailable or mismatched' }, 409);
      }
      if (item.crm_received_at) continue;
      const expiration = Math.floor(Date.parse(stamp) / 1000) + KEEP_SECONDS;
      if (!Number.isFinite(expiration) || expiration <= now.getTime() / 1000 + 60) {
        return json({ ok: false, error: 'Ticket expiring' }, 409);
      }
      await kv.put(key, JSON.stringify({ ...item, crm_received_at: now.toISOString() }),
        { expiration, metadata: { received: true } });
    }
    return json({ ok: true, acked: true, count: received.length });
  } catch {
    // Whole-batch replay is safe even if the first records were already saved.
    return unavailable();
  }
}

function attribution(raw) {
  try {
    const source = JSON.parse(raw);
    const cat = ['ai_search', 'campaign', 'referral', 'direct'].includes(source.cat) ? source.cat : 'unknown';
    const entry = /^\/(?:zh\/)?(?:tools|guides|compare|products|pricing|download|contact)(?:\/[a-z0-9-]{1,90})?$/.test(source.entry) ? source.entry : '';
    return JSON.stringify({ cat, entry });
  } catch { return ''; }
}

function validate(input) {
  if (!input || typeof input !== 'object' || Array.isArray(input) || input._gotcha) return null;
  const fields = {};
  for (const [key, max] of Object.entries({ name: 200, company: 200, email: 200, plan: 120, machine_code: 120,
    payment_ref: 200, message: 2000, page_lang: 16, first_touch_attribution: 2000 })) {
    const value = input[key] ?? '';
    if (typeof value !== 'string' || value.length > max) return null;
    fields[key] = value.trim();
  }
  const mail = fields.email;
  if (!/^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,24}$/i.test(mail) || mail.includes('..')) return null;
  if (!(fields.message || fields.plan || fields.machine_code)) return null;
  fields.name ||= fields.company;
  delete fields.company;
  fields.first_touch_attribution = attribution(fields.first_touch_attribution);
  return fields;
}

export async function onRequestPost(context) {
  const { request, env } = context;
  if (Number(request.headers.get('Content-Length')) > 32768) return json({ ok: false }, 413);
  let data = null;
  try {
    const ct = (request.headers.get('content-type') || '').toLowerCase();
    const body = ct.includes('application/json') ? await request.json() : Object.fromEntries(await request.formData());
    data = validate(body);
  } catch { /* explicit validation response below */ }
  if (!data) return json({ ok: false, error: 'Check the email and required fields.' }, 400);
  const kv = env?.BUYERNOVA_LEADS;
  if (!kv) return unavailable();
  const stamp = new Date().toISOString();
  const suffix = crypto.randomUUID().replaceAll('-', '').slice(0, 16).toUpperCase();
  const id = 'BN-' + stamp.slice(0, 10).replaceAll('-', '') + '-' + suffix;
  const record = { ticket_id: id, submitted_at: stamp, ...data, cf_country: request.cf?.country || '' };
  try {
    await kv.put('lead:' + stamp + ':' + id, JSON.stringify(record), { expirationTtl: KEEP_SECONDS });
  } catch { return unavailable(); }

  const relay = env.INQUIRY_WEBHOOK_URL || env.FORMSPREE_URL || '';
  if (relay && context.waitUntil) {
    context.waitUntil(fetch(relay, {
      method: 'POST', redirect: 'error', headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(record),
    }).catch(() => {}));
  }
  return json({ ok: true, saved: true, id });
}
