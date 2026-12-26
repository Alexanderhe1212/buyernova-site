/**
 * Pure client-side calculation and parsing engines for BuyerNova's 5 Wave-5 B2B tools.
 * Runs entirely in local browser memory (or Node.js test runner) with zero server uploads.
 */

// ---------------------------------------------------------------------------
// 1. Export CRM 3-Year TCO Calculator (/tools/export-crm-tco-calculator)
// ---------------------------------------------------------------------------
export const BUYERNOVA_PRO_ANNUAL_USD = 199;
export const BUYERNOVA_TEAM5_ANNUAL_USD = 499;

export function optimalBuyerNovaLicense(seatsInput) {
  const seats = Math.max(1, Math.min(25, Math.round(Number(seatsInput) || 1)));
  const fullTeamPacks = Math.floor(seats / 5);
  const rem = seats % 5;
  const comboCost = fullTeamPacks * BUYERNOVA_TEAM5_ANNUAL_USD + rem * BUYERNOVA_PRO_ANNUAL_USD;
  const allTeamPacks = Math.ceil(seats / 5);
  const allTeamCost = allTeamPacks * BUYERNOVA_TEAM5_ANNUAL_USD;

  if (allTeamCost <= comboCost) {
    return {
      seats,
      annualLicenseUsd: allTeamCost,
      teamPacks: allTeamPacks,
      proLicenses: 0,
      capacitySeats: allTeamPacks * 5,
      annualTransfers: allTeamPacks * 5,
    };
  }
  return {
    seats,
    annualLicenseUsd: comboCost,
    teamPacks: fullTeamPacks,
    proLicenses: rem,
    capacitySeats: fullTeamPacks * 5 + rem,
    annualTransfers: fullTeamPacks * 5 + rem * 2,
  };
}

export function calculateCrmTco(raw = {}) {
  const seats = Math.max(1, Math.min(25, Math.round(Number(raw.seats) || 5)));
  const cloudPerSeatAnnualUsd = Math.max(100, Math.min(10000, Number(raw.cloudPerSeatAnnualUsd) || 1200));
  const cloudAddonAnnualUsd = Math.max(0, Math.min(100000, Number(raw.cloudAddonAnnualUsd) || 0));
  const turnoverPct = Math.max(0, Math.min(100, Number(raw.turnoverPct) || 0));
  const byokAnnualUsd = Math.max(0, Math.min(25000, Number(raw.byokAnnualUsd) || 0));

  const bnPlan = optimalBuyerNovaLicense(seats);
  const annualTurnovers = Number(((seats * turnoverPct) / 100).toFixed(2));
  // Cloud seat handover friction: typical overlapping seat or re-onboarding admin cost (15% of 1 seat per turnover event)
  const cloudTurnoverOverheadAnnualUsd = Math.round(annualTurnovers * cloudPerSeatAnnualUsd * 0.15);

  const cloudYear1Usd = Math.round(seats * cloudPerSeatAnnualUsd + cloudAddonAnnualUsd + cloudTurnoverOverheadAnnualUsd);
  const cloudYear3Usd = cloudYear1Usd * 3;

  const bnYear1Usd = Math.round(bnPlan.annualLicenseUsd + byokAnnualUsd);
  const bnYear3Usd = bnYear1Usd * 3;

  const netSavingsYear1Usd = cloudYear1Usd - bnYear1Usd;
  const netSavingsYear3Usd = cloudYear3Usd - bnYear3Usd;
  const savingsSharePct = cloudYear3Usd > 0 ? Number(((netSavingsYear3Usd / cloudYear3Usd) * 100).toFixed(1)) : 0;

  return {
    inputs: {
      seats,
      cloudPerSeatAnnualUsd,
      cloudAddonAnnualUsd,
      turnoverPct,
      byokAnnualUsd,
    },
    buyerNovaPlan: bnPlan,
    annualTurnovers,
    cloudTurnoverOverheadAnnualUsd,
    cloudYear1Usd,
    cloudYear3Usd,
    bnYear1Usd,
    bnYear3Usd,
    netSavingsYear1Usd,
    netSavingsYear3Usd,
    savingsSharePct,
    transfersCoverTurnover: bnPlan.annualTransfers >= Math.ceil(annualTurnovers),
  };
}

// ---------------------------------------------------------------------------
// 2. B2B Outreach Subject Line Deliverability Checker
//    (/tools/b2b-email-subject-line-deliverability-checker)
// ---------------------------------------------------------------------------
const PROMO_TRIGGERS = [
  'act now',
  'urgent',
  'limited time',
  'limited offer',
  'lowest price',
  'best price',
  'cheapest',
  'free gift',
  'free money',
  'click here',
  'buy now',
  'order now',
  'special promotion',
  'exclusive deal',
  'risk-free',
  'no obligation',
  'winner',
  'congratulations',
  'dear friend',
  'dear sir',
];

const FAKE_THREAD_RE = /^\s*(re|fwd?|aw|wg|sv|antw)\s*:\s*/i;
const PLACEHOLDER_RE = /(\{\{[^}]*\}\}|\{[a-z0-9_]+\}|\[[a-z0-9_ -]{2,24}\]|<[a-z0-9_ -]{2,24}>)/gi;
const SPEC_TOKEN_RE = /\b([A-Z]{2,5}[- ]?\d{2,5}|DIN|ISO|IEC|ASTM|EN\s?\d{2,5}|OEM|RFQ|MOQ|FOB|CIF|DDP|\d+\s?(?:mm|kW|V|lm|kg|pcs|units))\b/;

export function estimateMobilePixelWidth(text) {
  const s = String(text || '');
  let px = 0;
  for (const ch of s) {
    const code = ch.codePointAt(0) || 0;
    if (code > 0x2e80) px += 15;
    else if ('MW@%#&QOGD'.includes(ch)) px += 10.5;
    else if (/[A-Z]/.test(ch)) px += 8.8;
    else if ('il1.,:;|!()[]\'"'.includes(ch)) px += 4.2;
    else if (ch === ' ') px += 4.5;
    else px += 7.4;
  }
  return Math.round(px);
}

export function evaluateSubjectLine(raw = {}) {
  const subject = String(raw.subject || '').trim();
  const preheader = String(raw.preheader || '').trim();

  if (!subject) {
    return {
      empty: true,
      score: 0,
      grade: 'empty',
      charCount: 0,
      wordCount: 0,
      pixelWidth: 0,
      preheaderChars: preheader.length,
      flags: [],
      mobileSubjectPreview: '',
      mobilePreheaderPreview: '',
    };
  }

  const charCount = subject.length;
  const words = subject.split(/\s+/).filter(Boolean);
  const wordCount = words.length;
  const pixelWidth = estimateMobilePixelWidth(subject);
  const preheaderChars = preheader.length;

  let score = 100;
  const flags = [];

  // 1. Character length & mobile width sweet spot (32-52 chars)
  if (charCount >= 32 && charCount <= 52) {
    flags.push({
      id: 'length_optimal',
      level: 'pass',
      en: `Character count (${charCount} chars, ~${pixelWidth}px) sits inside the 32-52 char mobile inbox window.`,
      zh: `字符长度（${charCount} 字符，约 ${pixelWidth}px）处于 32-52 字符的移动端收件箱黄金显示区间。`,
    });
  } else if (charCount < 16) {
    score -= 18;
    flags.push({
      id: 'length_too_short',
      level: 'warn',
      en: `Subject is very short (${charCount} chars). Vague 1-2 word subjects resemble consumer spam or internal phishing.`,
      zh: `主题过短（仅 ${charCount} 字符），过于笼统的短词容易被误判为垃圾邮件或缺乏采购上下文。`,
    });
  } else if (charCount < 32) {
    score -= 6;
    flags.push({
      id: 'length_compact',
      level: 'pass',
      en: `Compact length (${charCount} chars, ~${pixelWidth}px) renders without mobile truncation; verify product specificity.`,
      zh: `紧凑长度（${charCount} 字符，约 ${pixelWidth}px）可在手机端完整显示，建议确认是否包含具体产品规格词。`,
    });
  } else if (charCount <= 68) {
    score -= 10;
    flags.push({
      id: 'length_slightly_long',
      level: 'warn',
      en: `Length (${charCount} chars, ~${pixelWidth}px) exceeds the 52-char mobile sweet spot and truncates on narrow phones.`,
      zh: `长度（${charCount} 字符，约 ${pixelWidth}px）超出 52 字符移动端最佳区间，窄屏手机末尾会被截断。`,
    });
  } else {
    score -= 22;
    flags.push({
      id: 'length_overlong',
      level: 'fix',
      en: `Overlong subject (${charCount} chars, ~${pixelWidth}px) truncates heavily on mobile and desktop list views.`,
      zh: `主题过长（${charCount} 字符，约 ${pixelWidth}px），在手机和桌面收件箱列表中均会被大幅截断。`,
    });
  }

  // 2. Deceptive Re: / Fwd: prefixes
  if (FAKE_THREAD_RE.test(subject)) {
    score -= 28;
    flags.push({
      id: 'fake_thread_prefix',
      level: 'fix',
      en: 'Starts with Re: or Fwd:. Fake reply prefixes on first-contact B2B outreach trigger high user-reported spam rates.',
      zh: '包含 Re: 或 Fwd: 伪造回复前缀。首次联系使用伪造会话前缀极易引发海外采购商点击举报垃圾邮件。',
    });
  }

  // 3. ALL-CAPS words (excluding known 2-4 char B2B acronyms like OEM, CNC, RFQ, LED, DIN, ISO, FOB, CIF, DDP)
  const ALLOWED_ACRONYMS = new Set(['OEM', 'ODM', 'CNC', 'RFQ', 'MOQ', 'FOB', 'CIF', 'DDP', 'EXW', 'LED', 'EPC', 'DIN', 'ISO', 'IEC', 'UL', 'CE', 'TUV', 'B2B', 'PV', 'AC', 'DC', 'SKU', 'BOM']);
  const capsWords = words
    .map((w) => w.replace(/[^A-Za-z]/g, ''))
    .filter((w) => w.length >= 3 && w === w.toUpperCase() && !ALLOWED_ACRONYMS.has(w));
  if (capsWords.length > 0) {
    score -= Math.min(25, capsWords.length * 12);
    flags.push({
      id: 'all_caps_words',
      level: 'fix',
      en: `Contains ${capsWords.length} non-acronym ALL-CAPS word(s) (${capsWords.slice(0, 3).join(', ')}). Use standard sentence case.`,
      zh: `检测到 ${capsWords.length} 个非行业缩写的全大写单词（${capsWords.slice(0, 3).join(', ')}），请改用常规大小写。`,
    });
  }

  // 4. Exclamation / excessive punctuation
  const exclamations = (subject.match(/!/g) || []).length;
  const multiPunct = /[!?]{2,}|\$\$\$/.test(subject);
  if (multiPunct || exclamations >= 2) {
    score -= 22;
    flags.push({
      id: 'excessive_punctuation',
      level: 'fix',
      en: 'Repeated exclamation marks or currency symbols trigger promotional spam filters.',
      zh: '连续感叹号、问号或货币符号会显著触发企业邮件网关的促销与垃圾评分。',
    });
  } else if (exclamations === 1) {
    score -= 8;
    flags.push({
      id: 'single_exclamation',
      level: 'warn',
      en: 'Contains an exclamation mark. B2B procurement threads perform cleaner with neutral declarative phrasing.',
      zh: '包含感叹号。外贸 B2B 工程与采购沟通建议使用克制的陈述句主题。',
    });
  }

  // 5. Promotional trigger words
  const lower = subject.toLowerCase();
  const hitTriggers = PROMO_TRIGGERS.filter((p) => lower.includes(p));
  if (hitTriggers.length > 0) {
    score -= Math.min(35, hitTriggers.length * 16);
    flags.push({
      id: 'promo_triggers',
      level: 'fix',
      en: `Promotional phrase(s) found: ${hitTriggers.join(', ')}. Replace hype wording with concrete part or catalog context.`,
      zh: `检出高风险促销短语：${hitTriggers.join(', ')}。请替换为具体的产品品类、标准号或目录名称。`,
    });
  }

  // 6. Unresolved merge placeholders
  const placeholders = subject.match(PLACEHOLDER_RE) || [];
  if (placeholders.length > 0) {
    score -= 30;
    flags.push({
      id: 'unresolved_placeholder',
      level: 'fix',
      en: `Unresolved merge token(s) detected: ${placeholders.join(', ')}. Verify template variables before sending.`,
      zh: `存在未替换的模板占位符：${placeholders.join(', ')}。发信前请核实变量填充。`,
    });
  }

  // 7. Engineering / category specificity check
  if (SPEC_TOKEN_RE.test(subject)) {
    flags.push({
      id: 'has_spec_context',
      level: 'pass',
      en: 'Includes concrete B2B specification, standard, or commercial trade context.',
      zh: '包含明确的 B2B 工业规格、技术标准或贸易场景锚点。',
    });
  } else if (flags.every((f) => f.level === 'pass')) {
    flags.push({
      id: 'add_category_noun',
      level: 'warn',
      en: 'Clean syntax, though adding a specific product line or standard code helps buyers route the message.',
      zh: '语法干净无垃圾词，建议补充具体产品线名称或标准编号以便采购对口分流。',
    });
  }

  // 8. Preheader check
  if (!preheader) {
    flags.push({
      id: 'preheader_empty',
      level: 'warn',
      en: 'Preview text is empty; mail clients will pull the opening sentence of your email body into the inbox snippet.',
      zh: '未填写摘要预览文本，收件箱将自动抓取正文首句作为列表预览。',
    });
  } else if (preheaderChars >= 40 && preheaderChars <= 110) {
    flags.push({
      id: 'preheader_optimal',
      level: 'pass',
      en: `Preview text (${preheaderChars} chars) complements the subject cleanly on mobile and desktop clients.`,
      zh: `预览摘要长度（${preheaderChars} 字符）适中，可在移动端与桌面端有效补充主题信息。`,
    });
  }

  const finalScore = Math.max(0, Math.min(100, score));
  const grade = finalScore >= 82 ? 'ready' : finalScore >= 58 ? 'review' : 'rewrite';

  const mobileSubjectPreview = charCount > 46 ? subject.slice(0, 45).trimEnd() + '...' : subject;
  const fallbackPreheader = preheader || 'Opening line of your plain-text B2B email body previews here...';
  const mobilePreheaderPreview = fallbackPreheader.length > 76 ? fallbackPreheader.slice(0, 75).trimEnd() + '...' : fallbackPreheader;

  return {
    empty: false,
    score: finalScore,
    grade,
    charCount,
    wordCount,
    pixelWidth,
    preheaderChars,
    flags,
    mobileSubjectPreview,
    mobilePreheaderPreview,
  };
}

// ---------------------------------------------------------------------------
// 3. SPF 10 DNS Lookup Tree Inspector (/tools/spf-lookup-flattening-inspector)
// ---------------------------------------------------------------------------
const DOH_ENDPOINTS = [
  (name) => `https://cloudflare-dns.com/dns-query?name=${encodeURIComponent(name)}&type=TXT`,
  (name) => `https://dns.google/resolve?name=${encodeURIComponent(name)}&type=TXT`,
];

export function parseSpfRecordMechanisms(rawInput, domain = '') {
  const lines = String(rawInput || '')
    .split(/\r?\n/)
    .map((l) => l.trim().replace(/^"|"$/g, '').replace(/"\s+"/g, ''))
    .filter(Boolean);

  const spfLines = lines.filter((l) => /^v=spf1(?:\s|$)/i.test(l));
  const flags = [];

  if (spfLines.length === 0) {
    return {
      valid: false,
      spfCount: 0,
      directLookups: 0,
      zeroLookupTerms: 0,
      allQualifier: '',
      mechanisms: [],
      includes: [],
      flags: ['missing_spf'],
    };
  }

  if (spfLines.length > 1) {
    flags.push('multiple_spf_collision');
  }

  const primary = spfLines[0];
  const tokens = primary.split(/\s+/).slice(1);
  let directLookups = 0;
  let zeroLookupTerms = 0;
  let allQualifier = '';
  let seenAll = false;
  let redirectCount = 0;
  const mechanisms = [];
  const includes = [];
  const normDomain = String(domain || '').toLowerCase().replace(/\.$/, '');

  for (const token of tokens) {
    if (/^redirect=/i.test(token)) {
      redirectCount += 1;
      const target = token.slice(9).toLowerCase().replace(/\.$/, '');
      if (seenAll) {
        flags.push('ignored_after_all');
        mechanisms.push({ token, type: 'redirect', target, countsLookup: false, note: 'ignored_when_all_present' });
      } else {
        directLookups += 1;
        includes.push({ type: 'redirect', target });
        mechanisms.push({ token, type: 'redirect', target, countsLookup: true, note: 'rfc7208_lookup' });
      }
      if (normDomain && target === normDomain) flags.push('self_loop');
      if (redirectCount > 1) flags.push('duplicate_redirect');
      continue;
    }

    if (/^exp=/i.test(token)) {
      mechanisms.push({ token, type: 'exp', target: token.slice(4), countsLookup: false, note: 'modifier_exp' });
      continue;
    }

    const qual = /^[+?~-]/.test(token) ? token[0] : '+';
    const body = token.replace(/^[+?~-]/, '');
    const lowerBody = body.toLowerCase();

    if (seenAll) {
      flags.push('ignored_after_all');
    }

    if (lowerBody === 'all') {
      if (!allQualifier) {
        allQualifier = qual + 'all';
        seenAll = true;
      } else {
        flags.push('duplicate_all');
      }
      if (qual === '+') flags.push('open_relay_plus_all');
      if (qual === '?') flags.push('neutral_question_all');
      zeroLookupTerms += 1;
      mechanisms.push({ token, type: 'all', target: '', countsLookup: false, note: 'terminal' });
      continue;
    }

    if (/^ip[46]:/i.test(body)) {
      zeroLookupTerms += 1;
      if (qual === '+' && /\/0$/.test(body)) flags.push('open_relay_plus_all');
      mechanisms.push({ token, type: lowerBody.slice(0, 3), target: body.slice(4), countsLookup: false, note: 'zero_lookup_ip' });
      continue;
    }

    const m = body.match(/^(include|a|mx|ptr|exists)(?::([^/]+))?(.*)$/i);
    if (m) {
      const mType = m[1].toLowerCase();
      const target = (m[2] || normDomain || '(self)').toLowerCase().replace(/\.$/, '');
      const counts = !seenAll;
      if (counts) directLookups += 1;
      if (mType === 'ptr') flags.push('deprecated_ptr');
      if (mType === 'include' && counts) {
        includes.push({ type: 'include', target });
        if (normDomain && target === normDomain) flags.push('self_loop');
      }
      mechanisms.push({ token, type: mType, target, countsLookup: counts, note: counts ? 'rfc7208_lookup' : 'ignored_after_all' });
      continue;
    }

    flags.push('unrecognized_term');
    mechanisms.push({ token, type: 'unknown', target: body, countsLookup: false, note: 'syntax_check' });
  }

  if (!allQualifier && redirectCount === 0) {
    flags.push('missing_terminal_all');
  }
  if (directLookups > 10) {
    flags.push('over_10_permerror');
  } else if (directLookups >= 8) {
    flags.push('near_10_budget');
  }

  return {
    valid: true,
    rawRecord: primary,
    spfCount: spfLines.length,
    directLookups,
    zeroLookupTerms,
    allQualifier,
    mechanisms,
    includes,
    flags: [...new Set(flags)],
  };
}

export async function fetchSpfTxtViaDoH(domain, fetchImpl = globalThis.fetch) {
  const cleanDomain = String(domain || '').trim().toLowerCase().replace(/^https?:\/\//, '').split('/')[0].replace(/\.$/, '');
  if (!cleanDomain || !cleanDomain.includes('.')) {
    throw new Error('Invalid domain name');
  }
  let lastErr = null;
  for (const buildUrl of DOH_ENDPOINTS) {
    try {
      const res = await fetchImpl(buildUrl(cleanDomain), {
        headers: { accept: 'application/dns-json' },
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      const answers = Array.isArray(data.Answer) ? data.Answer : [];
      const txts = answers
        .filter((a) => a.type === 16 && typeof a.data === 'string')
        .map((a) => a.data.trim().replace(/^"|"$/g, '').replace(/"\s+"/g, ''));
      return { domain: cleanDomain, status: data.Status, txts };
    } catch (err) {
      lastErr = err;
    }
  }
  throw lastErr || new Error('DoH lookup failed');
}

export async function inspectSpfTreeLive(domain, fetchImpl = globalThis.fetch, maxNodes = 14) {
  const rootDomain = String(domain || '').trim().toLowerCase().replace(/\.$/, '');
  const visited = new Set();
  const nodes = [];
  let totalLookups = 0;
  let voidLookups = 0;
  const globalFlags = new Set();

  async function walk(targetDomain, depth) {
    if (depth > 5 || nodes.length >= maxNodes) {
      globalFlags.add('max_depth_truncated');
      return;
    }
    if (visited.has(targetDomain)) {
      globalFlags.add('recursive_loop_detected');
      return;
    }
    visited.add(targetDomain);

    const dnsRes = await fetchSpfTxtViaDoH(targetDomain, fetchImpl);
    if (dnsRes.status === 3 || dnsRes.txts.length === 0) {
      voidLookups += 1;
    }
    const spfCandidates = dnsRes.txts.filter((t) => /^v=spf1(?:\s|$)/i.test(t));
    const parsed = parseSpfRecordMechanisms(spfCandidates.join('\n'), targetDomain);
    for (const f of parsed.flags) globalFlags.add(f);
    totalLookups += parsed.directLookups;

    nodes.push({
      domain: targetDomain,
      depth,
      rawRecord: parsed.rawRecord || '(no v=spf1 TXT found)',
      directLookups: parsed.directLookups,
      zeroLookupTerms: parsed.zeroLookupTerms,
      allQualifier: parsed.allQualifier,
      flags: parsed.flags,
    });

    for (const child of parsed.includes) {
      if (child.target && child.target !== '(self)') {
        await walk(child.target, depth + 1);
      }
    }
  }

  await walk(rootDomain, 0);
  if (totalLookups > 10) globalFlags.add('over_10_permerror');
  else if (totalLookups >= 8) globalFlags.add('near_10_budget');
  if (voidLookups > 2) globalFlags.add('void_lookups_over_2');

  return {
    domain: rootDomain,
    totalLookups,
    voidLookups,
    headroom: 10 - totalLookups,
    nodes,
    flags: [...globalFlags],
    status:
      globalFlags.has('over_10_permerror') ||
      globalFlags.has('multiple_spf_collision') ||
      globalFlags.has('open_relay_plus_all') ||
      globalFlags.has('missing_spf')
        ? 'fail'
        : globalFlags.has('near_10_budget') ||
          globalFlags.has('deprecated_ptr') ||
          globalFlags.has('void_lookups_over_2') ||
          globalFlags.has('neutral_question_all')
        ? 'warn'
        : 'pass',
  };
}

// ---------------------------------------------------------------------------
// 4. Local Browser DMARC RUA Aggregate XML Reader
//    (/tools/dmarc-rua-aggregate-xml-reader)
// ---------------------------------------------------------------------------
export const SAMPLE_RUA_XML_CLEAN = `<?xml version="1.0" encoding="UTF-8"?>
<feedback>
  <report_metadata>
    <org_name>google.com</org_name>
    <email>noreply-dmarc-support@google.com</email>
    <report_id>17351712009841205</report_id>
    <date_range>
      <begin>1735084800</begin>
      <end>1735171199</end>
    </date_range>
  </report_metadata>
  <policy_published>
    <domain>industrial-exporter.example</domain>
    <adkim>r</adkim>
    <aspf>r</aspf>
    <p>quarantine</p>
    <sp>quarantine</sp>
    <pct>100</pct>
  </policy_published>
  <record>
    <row>
      <source_ip>192.0.2.44</source_ip>
      <count>142</count>
      <policy_evaluated>
        <disposition>none</disposition>
        <dkim>pass</dkim>
        <spf>pass</spf>
      </policy_evaluated>
    </row>
    <identifiers>
      <header_from>industrial-exporter.example</header_from>
      <envelope_from>industrial-exporter.example</envelope_from>
    </identifiers>
    <auth_results>
      <dkim>
        <domain>industrial-exporter.example</domain>
        <selector>s2026</selector>
        <result>pass</result>
      </dkim>
      <spf>
        <domain>industrial-exporter.example</domain>
        <result>pass</result>
      </spf>
    </auth_results>
  </record>
  <record>
    <row>
      <source_ip>198.51.100.89</source_ip>
      <count>19</count>
      <policy_evaluated>
        <disposition>quarantine</disposition>
        <dkim>fail</dkim>
        <spf>fail</spf>
      </policy_evaluated>
    </row>
    <identifiers>
      <header_from>industrial-exporter.example</header_from>
      <envelope_from>bounce.legacy-mailer.example</envelope_from>
    </identifiers>
    <auth_results>
      <dkim>
        <domain>legacy-mailer.example</domain>
        <selector>k1</selector>
        <result>pass</result>
      </dkim>
      <spf>
        <domain>bounce.legacy-mailer.example</domain>
        <result>pass</result>
      </spf>
    </auth_results>
  </record>
  <record>
    <row>
      <source_ip>203.0.113.17</source_ip>
      <count>7</count>
      <policy_evaluated>
        <disposition>quarantine</disposition>
        <dkim>fail</dkim>
        <spf>fail</spf>
      </policy_evaluated>
    </row>
    <identifiers>
      <header_from>industrial-exporter.example</header_from>
      <envelope_from>industrial-exporter.example</envelope_from>
    </identifiers>
    <auth_results>
      <spf>
        <domain>industrial-exporter.example</domain>
        <result>softfail</result>
      </spf>
    </auth_results>
  </record>
</feedback>`;

function extractTagText(xmlBlock, tagName) {
  const re = new RegExp(`<${tagName}(?:\\s[^>]*)?>([\\s\\S]*?)<\\/${tagName}>`, 'i');
  const m = String(xmlBlock || '').match(re);
  return m ? m[1].trim() : '';
}

function extractAllBlocks(xmlBlock, tagName) {
  const re = new RegExp(`<${tagName}(?:\\s[^>]*)?>([\\s\\S]*?)<\\/${tagName}>`, 'gi');
  const out = [];
  let m;
  while ((m = re.exec(String(xmlBlock || ''))) !== null) {
    out.push(m[1]);
  }
  return out;
}

function formatEpochUtc(secStr) {
  const n = Number(secStr);
  if (!Number.isFinite(n) || n <= 0) return '';
  return new Date(n * 1000).toISOString().slice(0, 10);
}

export function parseDmarcRuaXml(xmlString, domParserCtor = globalThis.DOMParser) {
  const raw = String(xmlString || '').trim();
  if (!raw || !raw.includes('<feedback') || !raw.includes('</feedback>')) {
    return { ok: false, error: 'Invalid DMARC RUA XML: missing <feedback> root element.' };
  }

  let metadata = { orgName: '', reportId: '', beginDate: '', endDate: '' };
  let policy = { domain: '', adkim: 'r', aspf: 'r', p: 'none', sp: '' };
  const records = [];

  if (typeof domParserCtor === 'function') {
    const parser = new domParserCtor();
    const doc = parser.parseFromString(raw, 'application/xml');
    if (doc.getElementsByTagName('parsererror').length > 0) {
      return { ok: false, error: 'XML syntax error detected by browser DOMParser.' };
    }
    const textOf = (parent, tag) => {
      if (!parent) return '';
      const el = parent.getElementsByTagName(tag)[0];
      return el && el.textContent ? el.textContent.trim() : '';
    };
    const metaEl = doc.getElementsByTagName('report_metadata')[0];
    const rangeEl = metaEl ? metaEl.getElementsByTagName('date_range')[0] : null;
    metadata = {
      orgName: textOf(metaEl, 'org_name'),
      reportId: textOf(metaEl, 'report_id'),
      beginDate: formatEpochUtc(textOf(rangeEl, 'begin')),
      endDate: formatEpochUtc(textOf(rangeEl, 'end')),
    };

    const polEl = doc.getElementsByTagName('policy_published')[0];
    policy = {
      domain: textOf(polEl, 'domain'),
      adkim: textOf(polEl, 'adkim') || 'r',
      aspf: textOf(polEl, 'aspf') || 'r',
      p: textOf(polEl, 'p') || 'none',
      sp: textOf(polEl, 'sp') || textOf(polEl, 'p') || 'none',
    };

    const recNodes = doc.getElementsByTagName('record');
    for (let i = 0; i < recNodes.length; i += 1) {
      const rec = recNodes[i];
      const rowEl = rec.getElementsByTagName('row')[0];
      const evalEl = rowEl ? rowEl.getElementsByTagName('policy_evaluated')[0] : null;
      const idEl = rec.getElementsByTagName('identifiers')[0];
      const authEl = rec.getElementsByTagName('auth_results')[0];
      const dkimAuth = authEl ? authEl.getElementsByTagName('dkim')[0] : null;
      const spfAuth = authEl ? authEl.getElementsByTagName('spf')[0] : null;

      const sourceIp = textOf(rowEl, 'source_ip');
      const count = Math.max(0, parseInt(textOf(rowEl, 'count') || '0', 10) || 0);
      const disposition = (textOf(evalEl, 'disposition') || 'none').toLowerCase();
      const dkimAligned = (textOf(evalEl, 'dkim') || 'fail').toLowerCase();
      const spfAligned = (textOf(evalEl, 'spf') || 'fail').toLowerCase();
      const dmarcPass = dkimAligned === 'pass' || spfAligned === 'pass';

      records.push({
        sourceIp,
        count,
        disposition,
        dkimAligned,
        spfAligned,
        dmarcPass,
        headerFrom: textOf(idEl, 'header_from'),
        envelopeFrom: textOf(idEl, 'envelope_from'),
        dkimDomain: textOf(dkimAuth, 'domain'),
        dkimSelector: textOf(dkimAuth, 'selector'),
        dkimRawResult: textOf(dkimAuth, 'result'),
        spfDomain: textOf(spfAuth, 'domain'),
        spfRawResult: textOf(spfAuth, 'result'),
      });
    }
  } else {
    // Pure deterministic XML fallback for headless Node.js unit tests without browser DOMParser
    const metaBlock = extractTagText(raw, 'report_metadata');
    const rangeBlock = extractTagText(metaBlock, 'date_range');
    metadata = {
      orgName: extractTagText(metaBlock, 'org_name'),
      reportId: extractTagText(metaBlock, 'report_id'),
      beginDate: formatEpochUtc(extractTagText(rangeBlock, 'begin')),
      endDate: formatEpochUtc(extractTagText(rangeBlock, 'end')),
    };

    const polBlock = extractTagText(raw, 'policy_published');
    const pVal = extractTagText(polBlock, 'p') || 'none';
    policy = {
      domain: extractTagText(polBlock, 'domain'),
      adkim: extractTagText(polBlock, 'adkim') || 'r',
      aspf: extractTagText(polBlock, 'aspf') || 'r',
      p: pVal,
      sp: extractTagText(polBlock, 'sp') || pVal,
    };

    for (const recBlock of extractAllBlocks(raw, 'record')) {
      const rowBlock = extractTagText(recBlock, 'row');
      const evalBlock = extractTagText(rowBlock, 'policy_evaluated');
      const idBlock = extractTagText(recBlock, 'identifiers');
      const authBlock = extractTagText(recBlock, 'auth_results');
      const dkimBlock = extractTagText(authBlock, 'dkim');
      const spfBlock = extractTagText(authBlock, 'spf');

      const sourceIp = extractTagText(rowBlock, 'source_ip');
      const count = Math.max(0, parseInt(extractTagText(rowBlock, 'count') || '0', 10) || 0);
      const disposition = (extractTagText(evalBlock, 'disposition') || 'none').toLowerCase();
      const dkimAligned = (extractTagText(evalBlock, 'dkim') || 'fail').toLowerCase();
      const spfAligned = (extractTagText(evalBlock, 'spf') || 'fail').toLowerCase();
      const dmarcPass = dkimAligned === 'pass' || spfAligned === 'pass';

      records.push({
        sourceIp,
        count,
        disposition,
        dkimAligned,
        spfAligned,
        dmarcPass,
        headerFrom: extractTagText(idBlock, 'header_from'),
        envelopeFrom: extractTagText(idBlock, 'envelope_from'),
        dkimDomain: extractTagText(dkimBlock, 'domain'),
        dkimSelector: extractTagText(dkimBlock, 'selector'),
        dkimRawResult: extractTagText(dkimBlock, 'result'),
        spfDomain: extractTagText(spfBlock, 'domain'),
        spfRawResult: extractTagText(spfBlock, 'result'),
      });
    }
  }

  if (records.length === 0) {
    return { ok: false, error: 'No <record> rows found inside the DMARC RUA XML report.' };
  }

  let totalMessages = 0;
  let alignedPassMessages = 0;
  let blockedOrQuarantinedMessages = 0;

  const enriched = records.map((r) => {
    totalMessages += r.count;
    if (r.dmarcPass) alignedPassMessages += r.count;
    if (r.disposition === 'quarantine' || r.disposition === 'reject') {
      blockedOrQuarantinedMessages += r.count;
    }

    let diagnosisEn = 'Aligned DMARC pass. Authorized corporate mail stream.';
    let diagnosisZh = 'DMARC 对齐通过，属于已授权的正常企业发件流。';
    if (!r.dmarcPass) {
      if (r.dkimRawResult === 'pass' || r.spfRawResult === 'pass') {
        diagnosisEn = `Identifier misalignment: raw auth passed on ${r.dkimDomain || r.spfDomain || 'third-party host'}, not ${r.headerFrom || policy.domain}. Configure custom DKIM/Return-Path domain.`;
        diagnosisZh = `标识符未对齐：底层认证通过域名为 ${r.dkimDomain || r.spfDomain || '第三方发件域'}，与发件头 ${r.headerFrom || policy.domain} 不一致。请配置自定义 DKIM 或退信子域名。`;
      } else {
        diagnosisEn = 'Both SPF and DKIM failed. Verify if this IP is an unauthorized spoofing source or an unconfigured server.';
        diagnosisZh = 'SPF 与 DKIM 均失败。请核查该 IP 是外部伪造源，还是漏配密钥与 SPF 的自有服务器。';
      }
    }
    return { ...r, diagnosisEn, diagnosisZh };
  });

  const alignedSharePct = totalMessages > 0 ? Number(((alignedPassMessages / totalMessages) * 100).toFixed(1)) : 0;

  return {
    ok: true,
    metadata,
    policy,
    totalMessages,
    alignedPassMessages,
    blockedOrQuarantinedMessages,
    distinctSources: enriched.length,
    alignedSharePct,
    records: enriched,
  };
}

export function sortRuaRecords(records, sortKey = 'count', desc = true) {
  const copy = [...(records || [])];
  const dir = desc ? -1 : 1;
  copy.sort((a, b) => {
    if (sortKey === 'count') return (a.count - b.count) * dir;
    if (sortKey === 'sourceIp') return a.sourceIp.localeCompare(b.sourceIp) * dir;
    if (sortKey === 'disposition') return a.disposition.localeCompare(b.disposition) * dir;
    if (sortKey === 'alignment') return (Number(a.dmarcPass) - Number(b.dmarcPass)) * dir;
    return 0;
  });
  return copy;
}

// ---------------------------------------------------------------------------
// 5. B2B Export EXW / FOB / CIF / DDP Margin & Commission Calculator
//    (/tools/icp-incoterms-landed-margin-calculator)
// ---------------------------------------------------------------------------
function round2(n) {
  return Math.round((Number(n) + Number.EPSILON) * 100) / 100;
}

function round4(n) {
  return Math.round((Number(n) + Number.EPSILON) * 10000) / 10000;
}

export function calculateIncotermsMargin(raw = {}) {
  const unitFactoryCostUsd = Math.max(0.01, Math.min(1000000, Number(raw.unitFactoryCostUsd) || 12.5));
  const quantity = Math.max(1, Math.min(10000000, Math.round(Number(raw.quantity) || 1000)));
  const originHandlingUsd = Math.max(0, Math.min(1000000, Number(raw.originHandlingUsd) || 450));
  const mainFreightUsd = Math.max(0, Math.min(2000000, Number(raw.mainFreightUsd) || 1350));
  const cargoInsuranceUsd = Math.max(0, Math.min(500000, Number(raw.cargoInsuranceUsd) || 65));
  const dutyRatePct = Math.max(0, Math.min(80, Number(raw.dutyRatePct) || 4.5));
  const destDrayageUsd = Math.max(0, Math.min(1000000, Number(raw.destDrayageUsd) || 520));
  const targetGrossMarginPct = Math.max(0, Math.min(85, Number(raw.targetGrossMarginPct) || 25));
  const salesCommissionPct = Math.max(0, Math.min(40, Number(raw.salesCommissionPct) || 3));

  const factoryCostTotalUsd = round2(unitFactoryCostUsd * quantity);
  const marginDivisor = 1 - targetGrossMarginPct / 100;

  // EXW applies target gross margin on factory production cost
  const exwUnitUsd = round4(unitFactoryCostUsd / marginDivisor);
  const exwTotalUsd = round2(exwUnitUsd * quantity);

  // FOB adds origin port drayage, export customs declaration, and terminal handling
  const fobTotalUsd = round2(exwTotalUsd + originHandlingUsd);
  const fobUnitUsd = round4(fobTotalUsd / quantity);

  // CIF adds main ocean/air carriage + cargo insurance
  const cifTotalUsd = round2(fobTotalUsd + mainFreightUsd + cargoInsuranceUsd);
  const cifUnitUsd = round4(cifTotalUsd / quantity);

  // DDP adds destination customs duty on CIF customs value + destination brokerage & local drayage
  const customsDutyUsd = round2(cifTotalUsd * (dutyRatePct / 100));
  const ddpTotalUsd = round2(cifTotalUsd + customsDutyUsd + destDrayageUsd);
  const ddpUnitUsd = round4(ddpTotalUsd / quantity);

  // Sales commission calculated on FOB goods+origin value (excludes pass-through freight/customs tax)
  const grossProfitBeforeCommissionUsd = round2(exwTotalUsd - factoryCostTotalUsd);
  const salesCommissionUsd = round2(fobTotalUsd * (salesCommissionPct / 100));
  const netFactoryProfitUsd = round2(grossProfitBeforeCommissionUsd - salesCommissionUsd);
  const netMarginOnFobPct = fobTotalUsd > 0 ? Number(((netFactoryProfitUsd / fobTotalUsd) * 100).toFixed(2)) : 0;
  const netMarginOnDdpPct = ddpTotalUsd > 0 ? Number(((netFactoryProfitUsd / ddpTotalUsd) * 100).toFixed(2)) : 0;

  return {
    inputs: {
      unitFactoryCostUsd,
      quantity,
      originHandlingUsd,
      mainFreightUsd,
      cargoInsuranceUsd,
      dutyRatePct,
      destDrayageUsd,
      targetGrossMarginPct,
      salesCommissionPct,
    },
    factoryCostTotalUsd,
    quotes: {
      EXW: { unitUsd: exwUnitUsd, totalUsd: exwTotalUsd },
      FOB: { unitUsd: fobUnitUsd, totalUsd: fobTotalUsd },
      CIF: { unitUsd: cifUnitUsd, totalUsd: cifTotalUsd },
      DDP: { unitUsd: ddpUnitUsd, totalUsd: ddpTotalUsd },
    },
    customsDutyUsd,
    grossProfitBeforeCommissionUsd,
    salesCommissionUsd,
    netFactoryProfitUsd,
    netMarginOnFobPct,
    netMarginOnDdpPct,
  };
}
