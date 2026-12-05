/**
 * Cloudflare Pages Function: GET /api/domain-check?domain=<domain>
 * Queries Cloudflare DNS-over-HTTPS in parallel for MX, SPF (TXT), DMARC (TXT),
 * and common DKIM selectors, returning a transparent 0-100 deliverability readiness score.
 */
import {
  DKIM_SELECTORS,
  normalizeDomain,
  parseMxRecords,
  parseTxtRecords,
  evaluateDomainHealth,
} from '../../lib/domain-check.js';

const DOH_BASE = 'https://cloudflare-dns.com/dns-query';

function jsonResponse(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
    },
  });
}

async function queryDoH(name, type) {
  const url = `${DOH_BASE}?name=${encodeURIComponent(name)}&type=${encodeURIComponent(type)}`;
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 6000);
  try {
    const resp = await fetch(url, {
      headers: { Accept: 'application/dns-json' },
      signal: ctrl.signal,
    });
    if (!resp.ok) return null;
    return await resp.json();
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export async function onRequestGet({ request }) {
  const url = new URL(request.url);
  const rawDomain = url.searchParams.get('domain') || '';
  const norm = normalizeDomain(rawDomain);
  if (!norm.ok) {
    return jsonResponse({ ok: false, error: norm.error }, 400);
  }

  const domain = norm.domain;

  // Query MX, root TXT, _dmarc TXT, and common DKIM selectors in parallel
  const [mxJson, rootTxtJson, dmarcTxtJson, ...dkimJsons] = await Promise.all([
    queryDoH(domain, 'MX'),
    queryDoH(domain, 'TXT'),
    queryDoH(`_dmarc.${domain}`, 'TXT'),
    ...DKIM_SELECTORS.map((sel) => queryDoH(`${sel}._domainkey.${domain}`, 'TXT')),
  ]);

  if (!mxJson && !rootTxtJson && !dmarcTxtJson) {
    return jsonResponse(
      { ok: false, error: 'DNS lookup service is temporarily unavailable. Please try again in a moment.' },
      502,
    );
  }

  const mxRecords = parseMxRecords(mxJson);
  const rootTxt = parseTxtRecords(rootTxtJson);
  const dmarcTxt = parseTxtRecords(dmarcTxtJson);

  const dkimHits = [];
  DKIM_SELECTORS.forEach((selector, idx) => {
    const txts = parseTxtRecords(dkimJsons[idx]);
    const match = txts.find((t) => /v=DKIM1/i.test(t) || /(?:^|;\s*)p=[A-Za-z0-9+/=]{16,}/i.test(t));
    if (match) {
      dkimHits.push({
        selector,
        host: `${selector}._domainkey.${domain}`,
        record: match,
      });
    }
  });

  const result = evaluateDomainHealth({
    domain,
    mxRecords,
    rootTxt,
    dmarcTxt,
    dkimHits,
  });

  return jsonResponse({ ok: true, ...result }, 200);
}
