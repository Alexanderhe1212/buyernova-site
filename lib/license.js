/**
 * BRK1 license signing & BNO short activation pass helpers for Cloudflare Pages Functions (WebCrypto, zero deps).
 *
 * Supports two seamless flows:
 *   1. Pay-First (no machine code required at checkout):
 *      Issues a short activation pass `BNO-XXXX-XXXX-XXXX` on payment; desktop app exchanges it for a
 *      hardware-bound `BRK1.<payload>.<sig>` certificate via `/api/license/claim`.
 *   2. Pre-bound (optional `mid` present at checkout):
 *      Signs `BRK1` immediately AND issues `BNO-XXXX-XXXX-XXXX` for future PC transfers / re-installs.
 */

export const PLANS = {
  trial: { tier: 'trial', hours: 24, days: 1, cap: 25, seats: 1, transfers: 0 },
  monthly: { tier: 'pro', hours: 0, days: 30, cap: 220, seats: 1, transfers: 1 },
  pro: { tier: 'pro', hours: 0, days: 365, cap: 220, seats: 1, transfers: 2 },
  team: { tier: 'team', hours: 0, days: 365, cap: 500, seats: 5, transfers: 5 },
};

export const MID_RE = /^BRM-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}$/;
export const PASS_RE = /^BNO-[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{4}-[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{4}-[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{4}$/;

const PASS_ALPHABET = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ';
const enc = new TextEncoder();

export function b64url(bytes) {
  let bin = '';
  const arr = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  for (let i = 0; i < arr.length; i++) bin += String.fromCharCode(arr[i]);
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function pemToDer(pem) {
  const body = String(pem || '')
    .replace(/-----BEGIN [^-]+-----/g, '')
    .replace(/-----END [^-]+-----/g, '')
    .replace(/\s+/g, '');
  const bin = atob(body);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

/** WebCrypto returns IEEE-P1363 (r||s); the desktop verifier expects ASN.1 DER. */
export function p1363ToDer(sig) {
  const raw = new Uint8Array(sig);
  const half = raw.length / 2;
  const intDer = (bytes) => {
    let i = 0;
    while (i < bytes.length - 1 && bytes[i] === 0) i++;
    let v = bytes.slice(i);
    if (v[0] & 0x80) v = Uint8Array.from([0, ...v]);
    return Uint8Array.from([0x02, v.length, ...v]);
  };
  const r = intDer(raw.slice(0, half));
  const s = intDer(raw.slice(half));
  return Uint8Array.from([0x30, r.length + s.length, ...r, ...s]);
}

export async function importSigningKey(pem) {
  if (!pem || !String(pem).includes('PRIVATE KEY')) throw new Error('LICENSE_SIGNING_KEY not configured');
  if (String(pem).includes('BEGIN EC PRIVATE KEY')) {
    throw new Error('LICENSE_SIGNING_KEY must be PKCS#8 ("BEGIN PRIVATE KEY"); convert with: openssl pkcs8 -topk8 -nocrypt');
  }
  return crypto.subtle.importKey('pkcs8', pemToDer(pem), { name: 'ECDSA', namedCurve: 'P-256' }, false, ['sign']);
}

function hex(bytes) {
  return [...new Uint8Array(bytes)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

export function newSerial(now = new Date()) {
  const yy = String(now.getUTCFullYear()).slice(2);
  const mm = String(now.getUTCMonth() + 1).padStart(2, '0');
  const dd = String(now.getUTCDate()).padStart(2, '0');
  const rnd = hex(crypto.getRandomValues(new Uint8Array(4))).toUpperCase();
  return `SN${yy}${mm}${dd}-${rnd}`;
}

/** Generate a 60-bit entropy human-friendly activation pass: BNO-XXXX-XXXX-XXXX. */
export function newPassCode() {
  const bytes = crypto.getRandomValues(new Uint8Array(12));
  const chars = [...bytes].map((b) => PASS_ALPHABET[b % PASS_ALPHABET.length]).join('');
  return `BNO-${chars.slice(0, 4)}-${chars.slice(4, 8)}-${chars.slice(8, 12)}`;
}

export function normalizePassCode(raw) {
  const m = String(raw || '').toUpperCase().match(/BNO[\s-]*([0-9A-Z]{4})[\s-]*([0-9A-Z]{4})[\s-]*([0-9A-Z]{4})/);
  if (!m) return String(raw || '').trim().toUpperCase();
  return `BNO-${m[1]}-${m[2]}-${m[3]}`;
}

/** Build + sign a BRK1 code. Optional fixedExpIso keeps seat/transfer expiry aligned with order expiry. */
export async function issueLicense(key, { mid, plan, customer, now = new Date(), fixedExpIso = '' }) {
  const p = PLANS[plan];
  if (!p) throw new Error(`unknown plan ${plan}`);
  if (!MID_RE.test(mid)) throw new Error('invalid machine code');
  const ms = p.hours ? p.hours * 3600e3 : p.days * 86400e3;
  const exp = fixedExpIso || new Date(now.getTime() + ms).toISOString().replace(/\.\d{3}Z$/, 'Z');
  const payload = {
    sn: newSerial(now),
    mid,
    cust: String(customer || '商用授权客户').slice(0, 80),
    tier: p.tier,
    days: p.days,
    exp,
    cap: p.cap,
    iat: Math.floor(now.getTime() / 1000),
  };
  if (p.hours) payload.hrs = p.hours;
  const payloadBytes = enc.encode(JSON.stringify(payload));
  const sig = await crypto.subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, key, payloadBytes);
  return { code: `BRK1.${b64url(payloadBytes)}.${b64url(p1363ToDer(sig))}`, payload };
}

export async function hmacSha256Hex(secret, message) {
  const k = await crypto.subtle.importKey('raw', enc.encode(secret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return hex(await crypto.subtle.sign('HMAC', k, enc.encode(message)));
}

export async function sha256Hex(message) {
  return hex(await crypto.subtle.digest('SHA-256', enc.encode(message)));
}

export function safeEqual(a, b) {
  a = String(a || '');
  b = String(b || '');
  if (a.length !== b.length || !a.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

export function json(data, status = 200, extra = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', ...extra },
  });
}

export function creemApiBase(env) {
  return String(env.CREEM_TEST_MODE || '') === '1' ? 'https://test-api.creem.io' : 'https://api.creem.io';
}

export function productFor(env, plan) {
  return String(env[`CREEM_PRODUCT_${String(plan).toUpperCase()}`] || '').trim();
}
