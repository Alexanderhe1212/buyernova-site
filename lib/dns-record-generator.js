/**
 * Pure SPF & DMARC DNS Record Generator for B2B Export Mailboxes.
 * Zero external dependencies. Runs identically in Node tests and browser UI.
 */

export const SPF_LOOKUP_LIMIT = 10;

// Official examples reviewed 2026-12-22. A tenant may use different endpoints.
export const MAIL_PROVIDERS = [
  {
    "id": "tencent",
    "nameEn": "Tencent Exmail",
    "nameZh": "腾讯企业邮",
    "include": "spf.mail.qq.com",
    "guide": "https://intl.cloud.tencent.com/document/product/1097/44886"
  },
  {
    "id": "alibaba",
    "nameEn": "Alibaba Mail",
    "nameZh": "阿里企业邮",
    "include": "spf.qiye.aliyun.com",
    "guide": "https://help.aliyun.com/zh/document_detail/36723.html"
  },
  {
    "id": "google",
    "nameEn": "Google Workspace",
    "nameZh": "Google Workspace",
    "include": "_spf.google.com",
    "guide": "https://knowledge.workspace.google.com/admin/security/set-up-spf?hl=en"
  },
  {
    "id": "microsoft",
    "nameEn": "Microsoft 365 · commercial",
    "nameZh": "Microsoft 365 商业版",
    "include": "spf.protection.outlook.com",
    "guide": "https://learn.microsoft.com/en-us/defender-office-365/email-authentication-spf-configure"
  },
  {
    "id": "microsoftcn",
    "nameEn": "Microsoft 365 · 21Vianet",
    "nameZh": "Microsoft 365 世纪互联",
    "include": "spf.protection.partner.outlook.cn",
    "guide": "https://learn.microsoft.com/en-us/defender-office-365/email-authentication-spf-configure"
  },
  {
    "id": "zoho",
    "nameEn": "Zoho Mail · check region",
    "nameZh": "Zoho Mail · 核对数据区",
    "include": "zohomail.com",
    "guide": "https://www.zoho.com/mail/help/adminconsole/spf-configuration.html"
  },
  {
    "id": "feishu",
    "nameEn": "Feishu · China",
    "nameZh": "飞书邮箱",
    "include": "_netblocks.m.feishu.cn",
    "guide": "https://www.feishu.cn/hc/zh-CN/articles/786646942518-%E7%AE%A1%E7%90%86%E5%91%98%E9%85%8D%E7%BD%AE%E5%8C%85%E5%90%AB%E5%A4%9A%E4%B8%AA%E6%9C%8D%E5%8A%A1%E5%99%A8%E5%9C%B0%E5%9D%80%E7%9A%84-spf-%E8%AE%B0%E5%BD%95"
  },
  {
    "id": "lark",
    "nameEn": "Lark Mail",
    "nameZh": "Lark 国际版",
    "include": "spf.onlarksuite.com",
    "guide": "https://www.larksuite.com/hc/en-US/articles/061274427780-admin-configure-an-spf-record-containing-multiple-server-addresses"
  }
];
const PROVIDER_MAP = new Map(MAIL_PROVIDERS.map((p) => [p.id, p]));

const DOMAIN_RE = /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/i;
const SPF_INCLUDE_RE = /^(?:_?[a-z0-9](?:[a-z0-9_-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/i;
const EMAIL_RE = /^[a-z0-9._%+-]+@(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/i;

/**
 * Normalize a user-entered domain (strips protocols, email local-parts, paths, ports).
 */
export function normalizeDomain(raw) {
  let s = String(raw || '').trim().toLowerCase();
  if (!s) return '';
  if (s.includes('@')) s = s.split('@').pop();
  s = s.replace(/^https?:\/\//i, '');
  s = s.split(/[/?#]/)[0];
  s = s.split(':')[0];
  s = s.replace(/^\.+|\.+$/g, '');
  return s;
}

export function isValidDomain(domain) {
  return Boolean(domain && domain.length <= 253 && DOMAIN_RE.test(domain));
}

export function isValidSpfInclude(host) {
  return Boolean(host && host.length <= 253 && host.split('.').every(label => label.length <= 63) && SPF_INCLUDE_RE.test(host));
}

export function isValidIpv4OrCidr(raw) {
  const s = String(raw || '').trim();
  const parts = s.split('/');
  if (parts.length > 2) return false;
  const octets = parts[0].split('.');
  if (octets.length !== 4) return false;
  for (const o of octets) {
    if (!/^(?:0|[1-9]\d{0,2})$/.test(o)) return false;
    const n = Number(o);
    if (n < 0 || n > 255) return false;
  }
  if (parts.length === 2) {
    if (!/^(?:0|[1-9]\d?)$/.test(parts[1])) return false;
    const prefix = Number(parts[1]);
    if (prefix < 0 || prefix > 32) return false;
  }
  return true;
}

export function isValidEmail(raw) {
  const s = String(raw || '').trim().toLowerCase();
  const local = s.split('@')[0];
  // Keep mailto URIs conservative. Do not try to interpret free-form display names.
  return Boolean(s && s.length <= 254 && EMAIL_RE.test(s) && local.length <= 64 &&
    !local.startsWith('.') && !local.endsWith('.') && !local.includes('..') && !local.includes('%'));
}

function splitTokens(input) {
  if (Array.isArray(input)) {
    return input.flatMap((item) => splitTokens(item));
  }
  return String(input || '')
    .split(/[\s,;]+/)
    .map((t) => t.trim())
    .filter(Boolean);
}

/**
 * Draft DNS records. Counts direct includes only, without evaluating the live SPF tree.
 *
 * @param {object} options
 * @param {string} [options.domain]
 * @param {string[]} [options.providers] - Array of MAIL_PROVIDERS ids
 * @param {string|string[]} [options.customIncludes] - Extra SPF include domains
 * @param {string|string[]} [options.customIp4s] - Extra IPv4 / CIDR blocks (0 DNS lookups)
 * @param {'~all'|'-all'} [options.spfPolicy='~all']
 * @param {'none'|'quarantine'|'reject'} [options.dmarcPolicy='none']
 * @param {string} [options.ruaEmail]
 * @param {number|string} [options.pct] - legacy input only, never emitted (RFC 9989 A.6).
 */
export function generateDnsRecords(options = {}) {
  const domain = String(options.domain ?? '').trim().toLowerCase().replace(/\.$/, '');
  const validDomain = isValidDomain(domain);
  const spfPolicy = options.spfPolicy ?? '~all';
  const dmarcPolicy = options.dmarcPolicy ?? 'none';
  const ids = Array.isArray(options.providers) ? options.providers : [];
  const requested = [...new Set(ids.map(id => String(id).toLowerCase().trim()))];
  const providers = requested.filter(id => PROVIDER_MAP.has(id));
  const includes = new Set(providers.map(id => PROVIDER_MAP.get(id).include));
  const ip4s = new Set();
  const invalidIncludes = [];
  const invalidIp4s = [];
  for (const token of splitTokens(options.customIncludes)) {
    const host = token.toLowerCase().replace(/^include:/, '').replace(/\.$/, '');
    if (!isValidSpfInclude(host)) invalidIncludes.push(token);
    else includes.add(host);
  }
  for (const token of splitTokens(options.customIp4s)) {
    const ip = token.replace(/^ip4:/i, '');
    if (!isValidIpv4OrCidr(ip) || ip.endsWith('/0')) invalidIp4s.push(token);
    else ip4s.add(ip);
  }
  const directLookups = includes.size;
  const lookupStatus = directLookups > SPF_LOOKUP_LIMIT ? 'fail' : directLookups >= 8 ? 'warn' : 'unverified';
  const terms = [...Array.from(includes, h => 'include:'+h), ...Array.from(ip4s, v => 'ip4:'+v)];
  const blockers = [];
  if (!validDomain) blockers.push('invalid_domain');
  if (!terms.length) blockers.push('no_senders');
  if (requested.length !== providers.length || (options.providers != null && !Array.isArray(options.providers))) {
    blockers.push('unknown_provider');
  }
  if (!['~all','-all'].includes(spfPolicy)) blockers.push('invalid_policy');
  if (includes.has(domain)) blockers.push('include_self');
  if (invalidIncludes.length) blockers.push('invalid_custom_include');
  if (invalidIp4s.length) blockers.push('invalid_custom_ip4');
  if (lookupStatus === 'fail') blockers.push('lookup_limit_exceeded');

  const spfWarnings = [...blockers];
  const spfValue = terms.length && validDomain && ['~all','-all'].includes(spfPolicy)
    ? ['v=spf1',...terms,spfPolicy].join(' ') : '';
  if (lookupStatus === 'warn') spfWarnings.push('lookup_limit_near');
  if (spfValue.length > 255) spfWarnings.push('txt_length_over_255');

  const rawRua = String(options.ruaEmail ?? '').trim().replace(/^mailto:/i, '');
  const ruaValid = !rawRua || isValidEmail(rawRua);
  const [local, ruaDomain] = ruaValid && rawRua ? rawRua.split('@') : ['', ''];
  const effectiveRua = ruaDomain ? local+'@'+ruaDomain.toLowerCase() : '';
  const externalRua = Boolean(effectiveRua && validDomain && ruaDomain.toLowerCase() !== domain);
  const dmarcBlockers = [];
  if (!validDomain || ('_dmarc.'+domain).length > 253) dmarcBlockers.push('invalid_domain');
  if (!['none','quarantine','reject'].includes(dmarcPolicy)) dmarcBlockers.push('invalid_policy');
  if (options.pct !== undefined && options.pct !== 100 && options.pct !== '100') {
    dmarcBlockers.push('historical_pct');
  }
  if (!ruaValid) dmarcBlockers.push('invalid_rua_email');
  const dmarcWarnings = [...dmarcBlockers];
  if (externalRua) dmarcWarnings.push('external_rua_domain');
  if (dmarcPolicy === 'reject') dmarcWarnings.push('strict_reject_caution');
  if (dmarcPolicy === 'quarantine') dmarcWarnings.push('quarantine_caution');
  const parts = ['v=DMARC1','p='+dmarcPolicy];
  if (effectiveRua) parts.push('rua=mailto:'+effectiveRua);
  parts.push('adkim=r','aspf=r');
  const dmarcValue = dmarcBlockers.length ? '' : parts.join('; ');
  if (dmarcValue.length > 255) dmarcWarnings.push('txt_length_over_255');

  return {
    domain: validDomain ? domain : '', rawDomain: domain, validDomain, providers,
    invalidIncludes, invalidIp4s,
    spf: {
      host:'@', fqdn:validDomain ? domain : '', type:'TXT', value:spfValue,
      includes:[...includes], ip4s:[...ip4s], policy:spfPolicy, directLookups,
      lookupLimit:SPF_LOOKUP_LIMIT, lookupStatus, nestedLookupsChecked:false,
      charLength:spfValue.length, warnings:spfWarnings, blockers, canCopy:!blockers.length,
    },
    dmarc: {
      host:'_dmarc', fqdn:validDomain ? '_dmarc.'+domain : '', type:'TXT', value:dmarcValue,
      policy:dmarcPolicy, ruaEmail:effectiveRua, ruaValid, externalRua, warnings:dmarcWarnings,
      blockers:dmarcBlockers, canCopy:!dmarcBlockers.length,
    },
  };
}
