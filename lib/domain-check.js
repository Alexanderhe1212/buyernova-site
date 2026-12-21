/**
 * Domain Email Health & SPF/DKIM/DMARC Checker core logic.
 * Pure, dependency-free helpers shared by functions/api/domain-check.js and unit tests.
 */

export const DKIM_SELECTORS = ['default', 'google', 'selector1', 'selector2', 'qq', 'k1', 's1'];

const IPV4_RE = /^(?:\d{1,3}\.){3}\d{1,3}$/;
const IPV6_RE = /^[0-9a-f:]+$/i;
const DOMAIN_RE = /^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9]{2,59})$/;
const BLOCKED_SUFFIXES = ['.localhost', '.local', '.internal', '.lan', '.home.arpa', '.invalid', '.test'];

/**
 * Normalize and strictly validate a domain string.
 * Strips protocol, whitespace, path/query/hash, port, and trailing dot.
 * Rejects emails, IP addresses, localhost, internal TLDs, and malformed hosts.
 */
export function normalizeDomain(raw) {
  if (typeof raw !== 'string') return { ok: false, error: 'Missing domain parameter.' };
  let s = raw.trim().toLowerCase();
  if (!s) return { ok: false, error: 'Please enter a domain name (e.g. buyernova.com).' };
  if (s.includes('@')) return { ok: false, error: 'Enter a domain name only (without @), e.g. buyernova.com.' };
  s = s.replace(/^https?:\/\//, '');
  s = s.split(/[/?#]/)[0];
  s = s.replace(/:\d+$/, '');
  s = s.replace(/^\.+|\.+$/g, '');
  if (!s || s === 'localhost' || BLOCKED_SUFFIXES.some((suf) => s.endsWith(suf))) {
    return { ok: false, error: 'Localhost and private network domains cannot be checked.' };
  }
  if (IPV4_RE.test(s) || (s.includes(':') && IPV6_RE.test(s)) || s.startsWith('[')) {
    return { ok: false, error: 'IP addresses are not supported. Enter a public domain name.' };
  }
  if (!DOMAIN_RE.test(s)) {
    return { ok: false, error: 'Invalid domain format. Use a public domain like buyernova.com.' };
  }
  return { ok: true, domain: s };
}

/**
 * Clean a DNS-over-HTTPS TXT data string (joins multi-chunk quoted strings).
 */
export function cleanTxtData(raw) {
  if (typeof raw !== 'string') return '';
  const trimmed = raw.trim();
  if (trimmed.startsWith('"') && trimmed.endsWith('"')) {
    return trimmed.slice(1, -1).replace(/"\s+"/g, '');
  }
  return trimmed;
}

/**
 * Parse MX answers from a DoH JSON response.
 */
export function parseMxRecords(dohJson) {
  if (!dohJson || dohJson.Status !== 0 || !Array.isArray(dohJson.Answer)) return [];
  return dohJson.Answer
    .filter((a) => a && a.type === 15 && typeof a.data === 'string')
    .map((a) => {
      const parts = a.data.trim().split(/\s+/);
      const priority = Number.parseInt(parts[0], 10);
      const exchange = (parts[1] || a.data).replace(/\.$/, '').toLowerCase();
      return {
        priority: Number.isFinite(priority) ? priority : 0,
        exchange,
        raw: a.data.trim(),
      };
    })
    .sort((a, b) => a.priority - b.priority);
}

/**
 * Parse TXT answers from a DoH JSON response.
 */
export function parseTxtRecords(dohJson) {
  if (!dohJson || dohJson.Status !== 0 || !Array.isArray(dohJson.Answer)) return [];
  return dohJson.Answer
    .filter((a) => a && a.type === 16 && typeof a.data === 'string')
    .map((a) => cleanTxtData(a.data))
    .filter(Boolean);
}

/**
 * Evaluate MX, SPF, DMARC, and DKIM results into a transparent 0-100 score + fix guidance.
 */
export function evaluateDomainHealth({ domain, mxRecords, rootTxt, dmarcTxt, dkimHits }) {
  // 1. MX (25 pts)
  let mx;
  if (mxRecords.some(r=>r.priority === 0 && !r.exchange)) {
    mx = { status:'fail', score:0, maxScore:25, qualifier:'null_mx',
      summary:'A null MX signals that this domain does not accept mail. Confirm the intended receiving domain.',
      records:mxRecords, recommendation:null };
  } else if (mxRecords.length > 0) {
    mx = {
      status: 'pass',
      score: 25,
      maxScore: 25,
      summary: `Found ${mxRecords.length} MX record${mxRecords.length > 1 ? 's' : ''} (primary: ${mxRecords[0].exchange}).`,
      records: mxRecords,
      recommendation: null,
    };
  } else {
    mx = {
      status: 'fail',
      score: 0,
      maxScore: 25,
      summary: 'No explicit MX record was returned. Verify inbound routing with your mail provider.',
      records: [],
      recommendation: {
        host: '@',
        type: 'MX',
        value: 'Set MX records provided by your corporate email host (e.g. Google Workspace, Microsoft 365, Tencent Exmail, or Alibaba Mail).',
      },
    };
  }

  // 2. SPF (30 pts)
  const spfRecords = rootTxt.filter((t) => /^v=spf1(\s|$)/i.test(t));
  let spf;
  if (spfRecords.length === 0) {
    spf = {
      status: 'fail',
      score: 0,
      maxScore: 30,
      qualifier: 'missing',
      summary: 'No SPF record found. Mailboxes without SPF are frequently flagged or rejected by B2B mail gateways.',
      records: [],
      recommendation: {
        host: '@',
        type: 'TXT',
        value: 'v=spf1 include:_spf.google.com ~all',
        note: 'Replace include:_spf.google.com with your actual mailbox provider include (e.g. spf.mail.qq.com for Tencent Exmail or spf.mxhichina.com for Alibaba Mail).',
      },
    };
  } else if (spfRecords.length > 1) {
    spf = {
      status: 'fail',
      score: 10,
      maxScore: 30,
      qualifier: 'multiple',
      summary: `Found ${spfRecords.length} SPF records. RFC 7208 allows only one v=spf1 TXT record per domain; multiple records cause SPF PermError.`,
      records: spfRecords,
      recommendation: {
        host: '@',
        type: 'TXT',
        value: 'Merge all include: mechanisms into a single v=spf1 ... ~all TXT record and delete duplicates.',
      },
    };
  } else {
    const rec = spfRecords[0];
    const hasHardFail = /(?:^|\s)-all(?:\s|$)/i.test(rec);
    const hasSoftFail = /(?:^|\s)~all(?:\s|$)/i.test(rec);
    const hasPassAll = /(?:^|\s)\+all(?:\s|$)/i.test(rec);
    const hasNeutral = /(?:^|\s)\?all(?:\s|$)/i.test(rec);

    if (hasHardFail || hasSoftFail) {
      spf = {
        status: 'pass',
        score: 30,
        maxScore: 30,
        qualifier: hasHardFail ? '-all' : '~all',
        summary: hasHardFail
          ? 'Valid single SPF record with strict hard-fail (-all) enforcement.'
          : 'Valid single SPF record with recommended soft-fail (~all) policy.',
        records: spfRecords,
        recommendation: null,
      };
    } else if (hasPassAll) {
      spf = {
        status: 'warn',
        score: 10,
        maxScore: 30,
        qualifier: '+all',
        summary: 'SPF record uses +all, which authorizes any IP on the internet to send as your domain.',
        records: spfRecords,
        recommendation: {
          host: '@',
          type: 'TXT',
          value: rec.replace(/\+all/i, '~all'),
          note: 'Replace +all with ~all (soft fail) or -all (hard fail) immediately.',
        },
      };
    } else {
      spf = {
        status: 'warn',
        score: 18,
        maxScore: 30,
        qualifier: hasNeutral ? '?all' : 'none',
        summary: 'SPF record exists but lacks a strict ~all or -all ending qualifier.',
        records: spfRecords,
        recommendation: {
          host: '@',
          type: 'TXT',
          value: `${rec.replace(/\s+\?all/i, '').trim()} ~all`,
          note: 'End your SPF record with ~all or -all so unauthorized senders are flagged.',
        },
      };
    }
  }

  // 3. DMARC (30 pts)
  const dmarcRecords = dmarcTxt.filter((t) => /^v=DMARC1(\s*;|$)/i.test(t));
  let dmarc;
  if (dmarcRecords.length > 1) {
    dmarc = { status:'fail', score:0, maxScore:30, policy:'multiple', hasRua:false,
      summary:'Multiple DMARC policies were returned. Check the authoritative DNS zone with your administrator.',
      records:dmarcRecords, recommendation:null };
  } else if (dmarcRecords.length === 0) {
    dmarc = {
      status: 'fail',
      score: 0,
      maxScore: 30,
      policy: 'missing',
      hasRua: false,
      summary: 'No DMARC record found at _dmarc.' + domain + '. Major providers require DMARC for reliable inbox placement.',
      records: [],
      recommendation: {
        host: '_dmarc',
        type: 'TXT',
        value: `v=DMARC1; p=none; rua=mailto:dmarc@${domain}; pct=100; adkim=r; aspf=r`,
        note: 'Start with p=none and a rua report mailbox for 2 weeks, then step up to p=quarantine once reports are clean.',
      },
    };
  } else {
    const rec = dmarcRecords[0];
    const pMatch = rec.match(/(?:^|;\s*)p=(none|quarantine|reject)\b/i);
    const policy = pMatch ? pMatch[1].toLowerCase() : 'unknown';
    const hasRua = /(?:^|;\s*)rua=mailto:/i.test(rec);

    if (policy === 'reject' || policy === 'quarantine') {
      dmarc = {
        status: 'pass',
        score: hasRua ? 30 : 26,
        maxScore: 30,
        policy,
        hasRua,
        summary: hasRua
          ? `Strong DMARC enforcement (p=${policy}) with aggregate reporting (rua) enabled.`
          : `Strong DMARC enforcement (p=${policy}), but no rua= aggregate report address detected.`,
        records: dmarcRecords,
        recommendation: hasRua
          ? null
          : {
              host: '_dmarc',
              type: 'TXT',
              value: `${rec.replace(/;\s*$/, '')}; rua=mailto:dmarc@${domain}`,
              note: 'Add a rua=mailto: address so you receive daily authentication reports.',
            },
      };
    } else if (policy === 'none') {
      dmarc = {
        status: 'warn',
        score: hasRua ? 22 : 15,
        maxScore: 30,
        policy: 'none',
        hasRua,
        summary: hasRua
          ? 'DMARC is in monitoring mode (p=none) with rua reporting. Good for initial setup; upgrade to p=quarantine once reports are clean.'
          : 'DMARC is set to p=none without a rua= reporting mailbox, so you have neither enforcement nor visibility.',
        records: dmarcRecords,
        recommendation: {
          host: '_dmarc',
          type: 'TXT',
          value: `v=DMARC1; p=quarantine; rua=mailto:dmarc@${domain}; pct=100`,
          note: hasRua
            ? 'After confirming legitimate mail passes SPF/DKIM in your reports, step up from p=none to p=quarantine.'
            : 'Add rua=mailto: now, monitor for 2 weeks, then move to p=quarantine.',
        },
      };
    } else {
      dmarc = {
        status: 'warn',
        score: 12,
        maxScore: 30,
        policy: 'unknown',
        hasRua,
        summary: 'DMARC record found but missing a valid p=none|quarantine|reject policy tag.',
        records: dmarcRecords,
        recommendation: {
          host: '_dmarc',
          type: 'TXT',
          value: `v=DMARC1; p=none; rua=mailto:dmarc@${domain}; pct=100`,
        },
      };
    }
  }

  // 4. DKIM (15 pts)
  let dkim;
  if (dkimHits.length > 0) {
    const names = dkimHits.map((h) => h.selector).join(', ');
    dkim = {
      status: 'pass',
      score: 15,
      maxScore: 15,
      selectorsChecked: DKIM_SELECTORS,
      selectorsFound: dkimHits.map((h) => h.selector),
      summary: `DKIM public key detected on selector${dkimHits.length > 1 ? 's' : ''}: ${names}.`,
      records: dkimHits,
      recommendation: null,
    };
  } else {
    dkim = {
      status: 'warn',
      score: 0,
      maxScore: 15,
      selectorsChecked: DKIM_SELECTORS,
      selectorsFound: [],
      summary: `No DKIM key found on common selectors (${DKIM_SELECTORS.join(', ')}). If your host uses a custom selector, verify it inside your mail admin console.`,
      records: [],
      recommendation: {
        host: '<selector>._domainkey',
        type: 'TXT',
        value: 'Enable DKIM signing in your mail provider admin console (Google Workspace, Microsoft 365, Tencent Exmail, or Alibaba Mail) and publish the generated TXT/CNAME record.',
      },
    };
  }

  const score = mx.score + spf.score + dmarc.score + dkim.score;
  const grade = score >= 85 ? 'ready' : score >= 60 ? 'needs_attention' : 'at_risk';

  return {
    domain,
    score,
    maxScore: 100,
    grade,
    checks: { mx, spf, dmarc, dkim },
    checkedAt: new Date().toISOString(),
  };
}
