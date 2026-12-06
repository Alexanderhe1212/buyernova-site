/**
 * Pure SPF & DMARC DNS Record Generator for B2B Export Mailboxes.
 * Zero external dependencies. Runs identically in Node tests and browser UI.
 */

export const SPF_LOOKUP_LIMIT = 10;

export const MAIL_PROVIDERS = [
  {
    id: 'tencent',
    nameEn: 'Tencent Exmail',
    nameZh: '腾讯企业邮',
    include: 'spf.mail.qq.com',
    estimatedLookups: 3,
    dkimHintEn: 'Enable DKIM in Tencent Exmail Admin -> Domain Management -> DKIM.',
    dkimHintZh: '在腾讯企业邮管理后台「我的企业 -> 域名管理 -> DKIM」开启并添加 TXT 记录。',
  },
  {
    id: 'alibaba',
    nameEn: 'Alibaba Mail',
    nameZh: '阿里企业邮',
    include: 'spf.mxhichina.com',
    estimatedLookups: 2,
    dkimHintEn: 'Enable DKIM in Alibaba Mail Admin -> Security -> DKIM Settings.',
    dkimHintZh: '在阿里企业邮管理后台「安全管理 -> DKIM 设置」生成并发布 TXT 公钥。',
  },
  {
    id: 'google',
    nameEn: 'Google Workspace',
    nameZh: 'Google Workspace',
    include: '_spf.google.com',
    estimatedLookups: 4,
    dkimHintEn: 'Generate a 2048-bit key in Google Admin -> Apps -> Gmail -> Authenticate email.',
    dkimHintZh: '在 Google Admin「应用 -> Gmail -> 验证电子邮件」生成 2048 位 DKIM 密钥。',
  },
  {
    id: 'microsoft',
    nameEn: 'Microsoft 365',
    nameZh: 'Microsoft 365',
    include: 'spf.protection.outlook.com',
    estimatedLookups: 2,
    dkimHintEn: 'Publish selector1 & selector2 CNAME records in Microsoft Defender -> DKIM.',
    dkimHintZh: '在 Microsoft Defender「DKIM」中发布 selector1 与 selector2 两条 CNAME 记录。',
  },
  {
    id: 'zoho',
    nameEn: 'Zoho Mail',
    nameZh: 'Zoho Mail',
    include: 'zoho.com',
    estimatedLookups: 2,
    dkimHintEn: 'Add a selector in Zoho Mail Admin -> Domains -> Email Configuration -> DKIM.',
    dkimHintZh: '在 Zoho Mail 管理后台「Domains -> Email Configuration -> DKIM」添加选择器。',
  },
  {
    id: 'feishu',
    nameEn: 'Feishu / Lark Mail',
    nameZh: '飞书邮箱 (Lark)',
    include: '_spf.larksuite.com',
    estimatedLookups: 2,
    dkimHintEn: 'Enable DKIM signing in Feishu Admin -> Workplace -> Mail -> Domain Management.',
    dkimHintZh: '在飞书管理后台「工作台 -> 邮箱 -> 域名管理」开启 DKIM 签名。',
  },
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
  return Boolean(host && host.length <= 253 && SPF_INCLUDE_RE.test(host));
}

export function isValidIpv4OrCidr(raw) {
  const s = String(raw || '').trim();
  const parts = s.split('/');
  if (parts.length > 2) return false;
  const octets = parts[0].split('.');
  if (octets.length !== 4) return false;
  for (const o of octets) {
    if (!/^\d{1,3}$/.test(o)) return false;
    const n = Number(o);
    if (n < 0 || n > 255) return false;
  }
  if (parts.length === 2) {
    if (!/^\d{1,2}$/.test(parts[1])) return false;
    const prefix = Number(parts[1]);
    if (prefix < 0 || prefix > 32) return false;
  }
  return true;
}

export function isValidEmail(raw) {
  const s = String(raw || '').trim().toLowerCase();
  return Boolean(s && s.length <= 254 && EMAIL_RE.test(s));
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
 * Generate copy-paste-ready SPF and DMARC TXT records with RFC 7208 lookup checks.
 *
 * @param {object} options
 * @param {string} [options.domain]
 * @param {string[]} [options.providers] - Array of MAIL_PROVIDERS ids
 * @param {string|string[]} [options.customIncludes] - Extra SPF include domains
 * @param {string|string[]} [options.customIp4s] - Extra IPv4 / CIDR blocks (0 DNS lookups)
 * @param {'~all'|'-all'} [options.spfPolicy='~all']
 * @param {'none'|'quarantine'|'reject'} [options.dmarcPolicy='none']
 * @param {string} [options.ruaEmail]
 * @param {number|string} [options.pct=100]
 */
export function generateDnsRecords(options = {}) {
  const domain = normalizeDomain(options.domain);
  const validDomain = isValidDomain(domain);
  const displayDomain = validDomain ? domain : 'yourdomain.com';

  const spfPolicy = options.spfPolicy === '-all' ? '-all' : '~all';
  const dmarcPolicy = ['none', 'quarantine', 'reject'].includes(options.dmarcPolicy)
    ? options.dmarcPolicy
    : 'none';

  const parsedPct = Number.parseInt(String(options.pct ?? 100), 10);
  const pct = Number.isFinite(parsedPct) ? Math.max(1, Math.min(100, parsedPct)) : 100;

  // Selected built-in providers
  const selectedProviders = [];
  const seenProviderIds = new Set();
  for (const id of Array.isArray(options.providers) ? options.providers : []) {
    const key = String(id || '').trim().toLowerCase();
    if (PROVIDER_MAP.has(key) && !seenProviderIds.has(key)) {
      seenProviderIds.add(key);
      selectedProviders.push(PROVIDER_MAP.get(key));
    }
  }

  // Build deduplicated includes & lookup count
  const includes = [];
  const seenIncludes = new Set();
  let estimatedTotalLookups = 0;

  for (const prov of selectedProviders) {
    if (!seenIncludes.has(prov.include)) {
      seenIncludes.add(prov.include);
      includes.push(prov.include);
      estimatedTotalLookups += prov.estimatedLookups;
    }
  }

  const invalidIncludes = [];
  for (const rawTok of splitTokens(options.customIncludes)) {
    const cleaned = rawTok.toLowerCase().replace(/^include:/i, '').replace(/^\.+|\.+$/g, '');
    if (!cleaned) continue;
    if (!isValidSpfInclude(cleaned)) {
      invalidIncludes.push(rawTok);
      continue;
    }
    if (!seenIncludes.has(cleaned)) {
      seenIncludes.add(cleaned);
      includes.push(cleaned);
      // Custom include uses at least 1 DNS lookup (and possibly nested lookups)
      estimatedTotalLookups += 1;
    }
  }

  const ip4s = [];
  const seenIp4s = new Set();
  const invalidIp4s = [];
  for (const rawTok of splitTokens(options.customIp4s)) {
    const cleaned = rawTok.replace(/^ip4:/i, '').trim();
    if (!cleaned) continue;
    if (!isValidIpv4OrCidr(cleaned)) {
      invalidIp4s.push(rawTok);
      continue;
    }
    if (!seenIp4s.has(cleaned)) {
      seenIp4s.add(cleaned);
      ip4s.push(cleaned);
    }
  }

  const directLookups = includes.length;
  const mechanisms = [
    ...includes.map((inc) => `include:${inc}`),
    ...ip4s.map((ip) => `ip4:${ip}`),
  ];
  const spfValue = ['v=spf1', ...mechanisms, spfPolicy].join(' ');
  const charLength = spfValue.length;

  let lookupStatus = 'pass';
  if (directLookups > SPF_LOOKUP_LIMIT || estimatedTotalLookups > SPF_LOOKUP_LIMIT) {
    lookupStatus = 'fail';
  } else if (estimatedTotalLookups >= 8) {
    lookupStatus = 'warn';
  }

  const spfWarnings = [];
  if (mechanisms.length === 0) {
    spfWarnings.push('no_senders');
  }
  if (lookupStatus === 'fail') {
    spfWarnings.push('lookup_limit_exceeded');
  } else if (lookupStatus === 'warn') {
    spfWarnings.push('lookup_limit_near');
  }
  if (charLength > 255) {
    spfWarnings.push('txt_length_over_255');
  }
  if (invalidIncludes.length > 0) {
    spfWarnings.push('invalid_custom_include');
  }
  if (invalidIp4s.length > 0) {
    spfWarnings.push('invalid_custom_ip4');
  }

  // DMARC record
  const rawRua = String(options.ruaEmail || '').trim().toLowerCase().replace(/^mailto:/i, '');
  const effectiveRua = rawRua || `dmarc@${displayDomain}`;
  const ruaValid = isValidEmail(effectiveRua);
  const ruaDomain = ruaValid ? effectiveRua.split('@')[1] : '';
  const externalRua = Boolean(validDomain && ruaValid && ruaDomain !== domain);

  const dmarcParts = ['v=DMARC1', `p=${dmarcPolicy}`, `pct=${pct}`];
  if (ruaValid) {
    dmarcParts.push(`rua=mailto:${effectiveRua}`);
  }
  dmarcParts.push('adkim=r', 'aspf=r');
  const dmarcValue = dmarcParts.join('; ');

  const dmarcWarnings = [];
  if (!ruaValid) {
    dmarcWarnings.push('invalid_rua_email');
  }
  if (externalRua) {
    dmarcWarnings.push('external_rua_domain');
  }
  if (dmarcPolicy === 'reject' && pct === 100) {
    dmarcWarnings.push('strict_reject_caution');
  }

  return {
    domain: displayDomain,
    rawDomain: domain,
    validDomain,
    providers: selectedProviders.map((p) => p.id),
    invalidIncludes,
    invalidIp4s,
    spf: {
      host: '@',
      fqdn: displayDomain,
      type: 'TXT',
      value: spfValue,
      includes,
      ip4s,
      policy: spfPolicy,
      directLookups,
      estimatedTotalLookups,
      lookupLimit: SPF_LOOKUP_LIMIT,
      lookupStatus,
      charLength,
      warnings: spfWarnings,
    },
    dmarc: {
      host: '_dmarc',
      fqdn: `_dmarc.${displayDomain}`,
      type: 'TXT',
      value: dmarcValue,
      policy: dmarcPolicy,
      pct,
      ruaEmail: effectiveRua,
      ruaValid,
      externalRua,
      warnings: dmarcWarnings,
    },
  };
}
