/**
 * Domain Email Health & SPF/DKIM/DMARC Checker core logic.
 * Pure, dependency-free helpers shared by functions/api/domain-check.js and unit tests.
 */

import {inspectRecord} from '../public/assets/spf-review.mjs';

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

  // 2. SPF (30 pts). This checks observable syntax and risk signs only.
  // An SPF result needs a sender IP and a full RFC 7208 evaluation.
  const spfRecords = rootTxt.filter(t => /^v=spf1(\s|$)/i.test(t));
  const spfResult = (status, score, qualifier, summary, extra = {}) => ({
    status, score, qualifier, summary, maxScore:30, records:spfRecords,
    recommendation:null, nestedLookupsChecked:false, lookupLimit:10, ...extra,
  });
  let spf;
  if (spfRecords.length === 0) {
    spf = spfResult('fail',0,'missing','No direct SPF record returned. Confirm the return-path domain and sending providers.', { directLookups: 0, hasNestedIncludes: false });
  } else if (spfRecords.length > 1) {
    spf = spfResult('fail',10,'multiple','Multiple SPF records at this name. Review all existing sources before merging.', { directLookups: null, hasNestedIncludes: false });
  } else {
    const {all:first, flags, direct, nested} = inspectRecord(spfRecords[0], domain);
    const meta = { directLookups: direct, hasNestedIncludes: nested, spfFlags: flags };
    if (flags.includes('open')) {
      spf = spfResult('warn',10,first==='+all'?'+all':'wide_network','An unrestricted source may be present. Review the complete path with your administrator.', meta);
    } else if (flags.length && !(flags.length===1 && flags[0]==='neutral')) {
      spf = spfResult('warn',10,'review','Multiple policies, an unsupported term, or a lookup risk needs review. Check the complete SPF path.', meta);
    } else if (first==='-all' || first==='~all') {
      spf = spfResult('pass',30,first,'Single SPF record with '+first+'. Verify actual authorization and nested lookups separately.', meta);
    } else {
      const redirected = /(?:^|\s)redirect=/i.test(spfRecords[0]);
      spf = spfResult('warn',18,redirected?'redirect':first||'none',
        redirected ? 'A redirected SPF policy requires separate evaluation.' : 'Review the effective SPF policy with your sending provider.', meta);
    }
  }

  // 3. DMARC (30 pts). An exact-name result is not an inherited policy
  // determination, a delivery prediction, or an alignment test.
  const dmarcRecords = dmarcTxt.filter(t=>/^v=DMARC1(\s*;|$)/i.test(t));
  const dmResult = (status, score, policy, summary, other={})=>({
    status, score, maxScore:30, policy, hasRua:false, summary, records:dmarcRecords,
    recommendation:null, inheritedPolicyChecked:false, ...other,
  });
  let dmarc;
  if (dmarcRecords.length > 1) {
    dmarc = dmResult('fail',0,'multiple','Multiple DMARC records at this name. Check the authoritative zone.');
  } else if (!dmarcRecords.length) {
    dmarc = dmResult('fail',0,'missing','No direct DMARC record at _dmarc.'+domain+'. A parent policy may apply.',
      {recommendation:{host:'_dmarc.'+domain,type:'TXT',value:'v=DMARC1; p=none',
        note:'Syntax example only. Do not override a parent policy. Check effective policy and alignment first.'}});
  } else {
    const record = dmarcRecords[0];
    const tags = new Map();
    let invalid = !/^v=DMARC1(?:\s*;|$)/.test(record);
    for(const entry of record.split(';')){
      if(!entry.trim())continue;
      const pair = entry.match(/^\s*([a-z][a-z\d_-]*)\s*=\s*(\S(?:.*\S)?)\s*$/i);
      if (!pair) {invalid=true;continue;}
      const tag=pair[1].toLowerCase();
      if(tags.has(tag))invalid=true;
      tags.set(tag,pair[2].toLowerCase());
    }
    const policies = ['reject','quarantine','none'];
    const p = tags.get('p');
    if (!policies.includes(p) || ['sp','np'].some(k=>tags.has(k)&&!policies.includes(tags.get(k)))) invalid=true;
    if (tags.has('t') && !['y','n'].includes(tags.get('t'))) invalid=true;
    const hasRua = /^mailto:[^@\s,]+@[^@\s,]+/i.test(tags.get('rua')||'');
    const testing = tags.get('t')==='y';
    const historicalPct = tags.has('pct');
    const review = {hasRua,testing,historicalPct};
    if(invalid){
      dmarc=dmResult('warn',12,'unknown','Review missing, repeated or unrecognized policy values before any change.',review);
    }else if(testing || historicalPct){
      dmarc=dmResult('warn',15,p,testing?
        'Test mode requested. Do not infer full enforcement from the published p value.':
        'Legacy pct tag present. RFC 9989 removed it. Check the intended scope and receiver behavior.',review);
    }else if(p==='none'){
      dmarc=dmResult('warn',hasRua?22:15,p,'No enforcement requested. Check reporting authorization and alignment.',review);
    }else{
      dmarc=dmResult('pass',hasRua?30:26,p,'Requested policy p='+p+'. Check alignment and report receipt separately.',review);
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
  const grade = score >= 85 && [mx,spf,dmarc,dkim].every(check=>check.status==='pass') ? 'ready' : score >= 60 ? 'needs_attention' : 'at_risk';

  return {
    domain,
    score,
    maxScore: 100,
    grade,
    checks: { mx, spf, dmarc, dkim },
    checkedAt: new Date().toISOString(),
  };
}
