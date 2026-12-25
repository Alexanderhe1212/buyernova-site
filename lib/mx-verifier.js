/**
 * MX DNS, RFC 7505 Null-MX, SPF Lookup Estimate, DMARC & Role-Inbox Trap Verifier.
 * Pure, dependency-free logic shared by the browser tool (/tools/mx-smtp-mailbox-verifier)
 * and Node unit tests (tests/mx-verifier.test.mjs).
 */

import { inspectRecord } from '../public/assets/spf-review.mjs';

export const DOH_ENDPOINTS = [
  'https://cloudflare-dns.com/dns-query',
  'https://dns.google/resolve',
];

const IPV4_RE = /^(?:\d{1,3}\.){3}\d{1,3}$/;
const IPV6_RE = /^[0-9a-f:]+$/i;
const DOMAIN_RE = /^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9]{2,59})$/;
const LOCAL_PART_RE = /^[a-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}$/i;
const BLOCKED_SUFFIXES = ['.localhost', '.local', '.internal', '.lan', '.home.arpa', '.invalid', '.test'];

const AUTOMATED_TRAP_PREFIXES = new Set([
  'noreply', 'no-reply', 'no_reply', 'donotreply', 'do-not-reply',
  'mailer-daemon', 'postmaster', 'bounce', 'bounces', 'abuse',
  'privacy', 'datenschutz', 'dpo', 'legal', 'compliance', 'security',
  'unsubscribe', 'optout', 'opt-out', 'webmaster', 'hostmaster',
]);

const SUPPORT_TICKET_PREFIXES = new Set([
  'support', 'helpdesk', 'help', 'service', 'customerservice', 'customer-service',
  'customercare', 'customer-care', 'kundenservice', 'sav', 'tickets', 'ticket',
  'returns', 'rma', 'aftersales', 'billing', 'accounts-payable', 'ap', 'claims',
]);

const SOURCING_ROLE_PREFIXES = new Set([
  'purchasing', 'procurement', 'sourcing', 'buyer', 'buyers', 'buying',
  'supplychain', 'supply-chain', 'import', 'imports', 'vendor', 'vendors',
  'supplier', 'suppliers', 'merchandising', 'einkauf', 'achats', 'achat',
  'inkoop', 'compras', 'acquisti', 'zakupy', 'inkop', 'innkjop', 'hankinta',
]);

const GENERAL_GATEKEEPER_PREFIXES = new Set([
  'info', 'contact', 'hello', 'office', 'admin', 'sales',
  'enquiry', 'enquiries', 'inquiry', 'inquiries', 'export',
  'kontakt', 'algemeen', 'reception', 'mail', 'team',
]);

/**
 * Parse a combined email address or domain + optional local-part into validated components.
 */
export function parseMailboxInput(rawDomainOrEmail, rawLocalPart = '') {
  if (typeof rawDomainOrEmail !== 'string') {
    return { ok: false, code: 'empty', error: 'Enter a public domain or business email address.' };
  }
  let input = rawDomainOrEmail.trim();
  let extraLocal = typeof rawLocalPart === 'string' ? rawLocalPart.trim().replace(/@+$/, '') : '';
  if (!input) {
    return { ok: false, code: 'empty', error: 'Enter a public domain (e.g. buyernova.com) or address (e.g. purchasing@buyernova.com).' };
  }

  let localPart = '';
  let domainRaw = input;

  if (input.includes('@')) {
    const parts = input.split('@');
    if (parts.length !== 2 || !parts[0] || !parts[1]) {
      return { ok: false, code: 'bad_email', error: 'Invalid email format. Use local-part@domain.com or enter a domain only.' };
    }
    localPart = parts[0].trim();
    domainRaw = parts[1].trim();
  } else if (extraLocal) {
    if (extraLocal.includes('@')) {
      return { ok: false, code: 'bad_local', error: 'Enter only the prefix before @ in the optional local-part box (e.g. purchasing).' };
    }
    localPart = extraLocal;
  }

  if (localPart) {
    if (!LOCAL_PART_RE.test(localPart) || localPart.startsWith('.') || localPart.endsWith('.') || localPart.includes('..')) {
      return { ok: false, code: 'bad_local', error: 'Invalid mailbox local-part syntax under RFC 5321.' };
    }
  }

  let d = domainRaw.toLowerCase();
  d = d.replace(/^https?:\/\//, '');
  d = d.split(/[/?#]/)[0];
  d = d.replace(/:\d+$/, '');
  d = d.replace(/^\.+|\.+$/g, '');

  if (!d || d === 'localhost' || BLOCKED_SUFFIXES.some((suf) => d.endsWith(suf))) {
    return { ok: false, code: 'private_domain', error: 'Localhost and private/reserved test suffixes cannot be queried on public DNS.' };
  }
  if (IPV4_RE.test(d) || (d.includes(':') && IPV6_RE.test(d)) || d.startsWith('[')) {
    return { ok: false, code: 'ip_literal', error: 'IP address literals are not supported. Enter a registered domain name.' };
  }
  if (!DOMAIN_RE.test(d)) {
    return { ok: false, code: 'bad_domain', error: 'Invalid domain syntax. Enter a public domain such as buyernova.com.' };
  }

  return {
    ok: true,
    domain: d,
    localPart: localPart.toLowerCase(),
    normalizedAddress: localPart ? `${localPart.toLowerCase()}@${d}` : d,
  };
}

/**
 * Classify an optional mailbox local-part for B2B export outreach suitability.
 */
export function classifyLocalPart(rawLocal) {
  const clean = typeof rawLocal === 'string' ? rawLocal.trim().toLowerCase() : '';
  if (!clean) {
    return {
      status: 'info',
      category: 'domain_only',
      prefix: '',
      baseToken: '',
    };
  }
  const baseToken = clean.split('+')[0];
  if (AUTOMATED_TRAP_PREFIXES.has(baseToken) || /^(?:no[-_.]?reply|do[-_.]?not[-_.]?reply)/i.test(baseToken)) {
    return {
      status: 'fail',
      category: 'automated_trap',
      prefix: clean,
      baseToken,
    };
  }
  if (SUPPORT_TICKET_PREFIXES.has(baseToken)) {
    return {
      status: 'warn',
      category: 'support_queue',
      prefix: clean,
      baseToken,
    };
  }
  if (SOURCING_ROLE_PREFIXES.has(baseToken)) {
    return {
      status: 'pass',
      category: 'sourcing_role',
      prefix: clean,
      baseToken,
    };
  }
  if (GENERAL_GATEKEEPER_PREFIXES.has(baseToken)) {
    return {
      status: 'warn',
      category: 'general_role',
      prefix: clean,
      baseToken,
    };
  }
  return {
    status: 'pass',
    category: 'named_or_custom',
    prefix: clean,
    baseToken,
  };
}

export function cleanTxtString(raw) {
  if (typeof raw !== 'string') return '';
  const trimmed = raw.trim();
  if (trimmed.startsWith('"') && trimmed.endsWith('"')) {
    return trimmed.slice(1, -1).replace(/"\s+"/g, '');
  }
  return trimmed;
}

export function detectMailGateway(exchange) {
  const h = String(exchange || '').toLowerCase();
  if (!h || h === '.') return 'Null MX (RFC 7505)';
  if (h.endsWith('.google.com') || h.endsWith('.googlemail.com') || h.includes('aspmx.l.google.com')) return 'Google Workspace';
  if (h.endsWith('.protection.outlook.com') || h.endsWith('.mail.eo.outlook.com')) return 'Microsoft 365';
  if (h.endsWith('.qq.com') || h.includes('exmail.qq.com')) return 'Tencent Exmail';
  if (h.includes('mxhichina.com') || h.includes('aliyun.com') || h.includes('alimail.com')) return 'Alibaba Mail';
  if (h.endsWith('.zoho.com') || h.endsWith('.zoho.eu') || h.endsWith('.zoho.in')) return 'Zoho Mail';
  if (h.endsWith('.cloudflare.net')) return 'Cloudflare Email Routing';
  if (h.includes('pphosted.com')) return 'Proofpoint Gateway';
  if (h.includes('mimecast.com')) return 'Mimecast Gateway';
  if (h.includes('protonmail.ch')) return 'Proton Mail';
  if (h.includes('163.com') || h.includes('netease.com') || h.includes('ym.163.com')) return 'NetEase Mail';
  if (h.includes('feishu.cn') || h.includes('larksuite.com')) return 'Feishu / Lark Mail';
  return 'Custom / Independent MX';
}

export function parseDoHMx(dohJson) {
  if (!dohJson || dohJson.Status !== 0 || !Array.isArray(dohJson.Answer)) return [];
  return dohJson.Answer
    .filter((a) => a && a.type === 15 && typeof a.data === 'string')
    .map((a) => {
      const parts = a.data.trim().split(/\s+/);
      const priority = Number.parseInt(parts[0], 10);
      const rawTarget = (parts[1] || '').trim();
      const isRootDot = rawTarget === '.';
      const exchange = isRootDot ? '.' : rawTarget.replace(/\.$/, '').toLowerCase();
      return {
        priority: Number.isFinite(priority) ? priority : 0,
        exchange,
        isNullMx: (Number.isFinite(priority) ? priority : 0) === 0 && (isRootDot || exchange === ''),
        provider: detectMailGateway(exchange),
        raw: a.data.trim(),
      };
    })
    .sort((a, b) => a.priority - b.priority);
}

export function parseDoHTxt(dohJson) {
  if (!dohJson || dohJson.Status !== 0 || !Array.isArray(dohJson.Answer)) return [];
  return dohJson.Answer
    .filter((a) => a && a.type === 16 && typeof a.data === 'string')
    .map((a) => cleanTxtString(a.data))
    .filter(Boolean);
}

function isCompleteDnsReply(reply) {
  return Boolean(
    reply &&
    !reply.TC &&
    (reply.Status === 0 || reply.Status === 3) &&
    (reply.Answer == null || Array.isArray(reply.Answer))
  );
}

/**
 * Evaluate live MX, SPF TXT, DMARC TXT, and optional local-part role risk.
 */
export function evaluateMxAndMailbox({
  domain,
  localPart = '',
  mxJson,
  txtJson,
  dmarcJson,
  elapsedMs = 0,
  resolver = 'cloudflare-dns.com',
}) {
  const mxComplete = isCompleteDnsReply(mxJson);
  const txtComplete = isCompleteDnsReply(txtJson);
  const dmarcComplete = isCompleteDnsReply(dmarcJson);

  // 1. MX & RFC 7505 Null-MX Assessment
  let mxCheck;
  if (!mxComplete) {
    mxCheck = {
      status: 'unknown',
      code: 'dns_incomplete',
      records: [],
      primaryProvider: '',
    };
  } else if (mxJson.Status === 3) {
    mxCheck = {
      status: 'fail',
      code: 'nxdomain',
      records: [],
      primaryProvider: '',
    };
  } else {
    const records = parseDoHMx(mxJson);
    const hasNullMx = records.some((r) => r.isNullMx);
    if (hasNullMx) {
      mxCheck = {
        status: 'fail',
        code: 'null_mx',
        records,
        primaryProvider: 'Null MX (RFC 7505)',
      };
    } else if (records.length === 0) {
      mxCheck = {
        status: 'fail',
        code: 'no_mx',
        records: [],
        primaryProvider: '',
      };
    } else {
      mxCheck = {
        status: 'pass',
        code: 'active_mx',
        records,
        primaryProvider: records[0].provider,
      };
    }
  }

  // 2. TXT SPF & RFC 7208 §4.6.4 10-Lookup Estimate
  let spfCheck;
  if (!txtComplete) {
    spfCheck = {
      status: 'unknown',
      code: 'dns_incomplete',
      records: [],
      directLookups: null,
      lookupLimit: 10,
      hasNestedIncludes: false,
      allQualifier: '',
    };
  } else {
    const spfRecords = parseDoHTxt(txtJson).filter((t) => /^v=spf1(?:\s|$)/i.test(t));
    if (spfRecords.length === 0) {
      spfCheck = {
        status: 'warn',
        code: 'missing_spf',
        records: [],
        directLookups: 0,
        lookupLimit: 10,
        hasNestedIncludes: false,
        allQualifier: '',
      };
    } else if (spfRecords.length > 1) {
      spfCheck = {
        status: 'fail',
        code: 'multiple_spf',
        records: spfRecords,
        directLookups: null,
        lookupLimit: 10,
        hasNestedIncludes: false,
        allQualifier: '',
      };
    } else {
      const parsed = inspectRecord(spfRecords[0], domain);
      let status = 'pass';
      let code = 'spf_ok';
      if (parsed.flags.includes('over')) {
        status = 'fail';
        code = 'spf_over_10';
      } else if (parsed.flags.includes('open')) {
        status = 'warn';
        code = 'spf_open_all';
      } else if (parsed.flags.includes('boundary')) {
        status = 'warn';
        code = 'spf_boundary_10';
      } else if (parsed.flags.length > 0 && !(parsed.flags.length === 1 && parsed.flags[0] === 'neutral')) {
        status = 'warn';
        code = 'spf_needs_review';
      }
      spfCheck = {
        status,
        code,
        records: spfRecords,
        directLookups: parsed.direct,
        lookupLimit: 10,
        hasNestedIncludes: parsed.nested,
        allQualifier: parsed.all || '',
      };
    }
  }

  // 3. DMARC (_dmarc.<domain>) Policy Check
  let dmarcCheck;
  if (!dmarcComplete) {
    dmarcCheck = {
      status: 'unknown',
      code: 'dns_incomplete',
      policy: '',
      hasRua: false,
      records: [],
    };
  } else {
    const dmarcRecords = parseDoHTxt(dmarcJson).filter((t) => /^v=DMARC1(?:\s*;|$)/i.test(t));
    if (dmarcRecords.length === 0) {
      dmarcCheck = {
        status: 'warn',
        code: 'missing_dmarc',
        policy: 'missing',
        hasRua: false,
        records: [],
      };
    } else if (dmarcRecords.length > 1) {
      dmarcCheck = {
        status: 'fail',
        code: 'multiple_dmarc',
        policy: 'multiple',
        hasRua: false,
        records: dmarcRecords,
      };
    } else {
      const rec = dmarcRecords[0];
      const pMatch = rec.match(/(?:^|;)\s*p\s*=\s*([a-z0-9_-]+)/i);
      const policy = pMatch ? pMatch[1].toLowerCase() : 'invalid';
      const hasRua = /(?:^|;)\s*rua\s*=\s*mailto:/i.test(rec);
      const validPolicy = ['none', 'quarantine', 'reject'].includes(policy);
      dmarcCheck = {
        status: !validPolicy ? 'fail' : policy === 'none' ? 'warn' : 'pass',
        code: !validPolicy ? 'invalid_dmarc' : policy === 'none' ? 'dmarc_none' : `dmarc_${policy}`,
        policy,
        hasRua,
        records: dmarcRecords,
      };
    }
  }

  // 4. Optional Mailbox Prefix / Support-Ticket Trap Check
  const roleCheck = classifyLocalPart(localPart);

  // Overall Verdict
  let overall = 'pass';
  let verdictCode = 'deliverable_dns_ready';
  if (!mxComplete) {
    overall = 'incomplete';
    verdictCode = 'mx_lookup_incomplete';
  } else if (mxCheck.status === 'fail') {
    overall = 'fail';
    verdictCode = mxCheck.code; // null_mx | nxdomain | no_mx
  } else if (roleCheck.status === 'fail') {
    overall = 'fail';
    verdictCode = 'automated_trap_prefix';
  } else if (
    roleCheck.status === 'warn' ||
    spfCheck.status === 'fail' ||
    spfCheck.status === 'warn' ||
    dmarcCheck.status === 'fail' ||
    !txtComplete ||
    !dmarcComplete
  ) {
    overall = 'warn';
    verdictCode = roleCheck.category === 'support_queue' ? 'support_ticket_trap' : 'review_warnings';
  }

  return {
    domain,
    localPart,
    target: localPart ? `${localPart}@${domain}` : domain,
    overall,
    verdictCode,
    elapsedMs,
    resolver,
    checks: {
      mx: mxCheck,
      spf: spfCheck,
      dmarc: dmarcCheck,
      role: roleCheck,
    },
  };
}

/**
 * Query DNS-over-HTTPS JSON endpoint with automatic fallback from Cloudflare to Google Public DNS.
 */
export async function queryDoHWithFallback(name, type, fetchImpl = globalThis.fetch, timeoutMs = 2800) {
  let lastResolver = 'cloudflare-dns.com';
  for (const endpoint of DOH_ENDPOINTS) {
    lastResolver = new URL(endpoint).hostname;
    const url = `${endpoint}?name=${encodeURIComponent(name)}&type=${encodeURIComponent(type)}`;
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), timeoutMs);
    try {
      const resp = await fetchImpl(url, {
        headers: { Accept: 'application/dns-json' },
        signal: ctrl.signal,
        referrerPolicy: 'no-referrer',
      });
      if (resp && resp.ok) {
        const json = await resp.json();
        if (json && typeof json.Status === 'number') {
          return { json, resolver: lastResolver };
        }
      }
    } catch {
      // Fall through to secondary public DoH resolver
    } finally {
      clearTimeout(timer);
    }
  }
  return { json: null, resolver: lastResolver };
}
