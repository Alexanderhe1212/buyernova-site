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

  // A completed negative answer and a failed lookup carry different evidence.
  const complete = reply => !!reply && !reply.TC && (reply.Status === 0 || reply.Status === 3) &&
    (reply.Answer == null || Array.isArray(reply.Answer));
  if (![mxJson, rootTxtJson, dmarcTxtJson].some(complete)) {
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
    if (!complete(dkimJsons[idx])) return;
    const txts = parseTxtRecords(dkimJsons[idx]);
    const match = txts.find((t) => /(?:^|;)\s*p\s*=\s*[A-Za-z0-9+/]{16,}={0,2}\s*(?:;|$)/i.test(t));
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

  const known = {
    mx: complete(mxJson), spf: complete(rootTxtJson), dmarc: complete(dmarcTxtJson),
    dkim: dkimHits.length > 0 || dkimJsons.every(complete),
  };
  for (const [key, ok] of Object.entries(known)) {
    if (!ok) {
      result.checks[key] = {
        status: 'unknown', score: null, maxScore: result.checks[key].maxScore,
        summary: 'The resolver did not return a complete answer. Retry before making changes.',
        records: [], recommendation: null,
      };
      result.score = null;
      result.grade = 'incomplete';
    } else {
      // Public DNS does not identify every authorized sender. No copy-paste replacements.
      result.checks[key].recommendation = null;
    }
  }
  return jsonResponse({ ok: true, ...result }, 200);
}
