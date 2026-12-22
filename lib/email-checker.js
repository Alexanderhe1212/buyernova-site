/**
 * Pure client-side & Node-testable B2B Cold Email Deliverability & Spam-Trigger Analyzer.
 * Evaluates a first-touch B2B export email across 5 transparent rules (total 100 pts):
 *  1. Subject Line Health (20 pts)
 *  2. Word Count & Scannability (20 pts)
 *  3. Spam-Trigger & Promotional Risk (25 pts)
 *  4. Links, Attachments & Tracking Hygiene (20 pts)
 *  5. Personalization & Low-Friction CTA (15 pts)
 */

export const SPAM_TRIGGERS = [
  'free money',
  '100% guaranteed',
  '100% free',
  'act now',
  'buy now',
  'urgent',
  'click here',
  'limited time offer',
  'limited time',
  'no risk',
  'risk free',
  'risk-free',
  'guaranteed results',
  'make money fast',
  'double your',
  'congratulations',
  'order now',
  'special promotion',
  'exclusive deal',
  'lowest price',
  'cash bonus',
  'earn extra',
  'no obligation',
  'apply now',
  'once in a lifetime',
  'unbelievable',
  'miracle',
  'instant access',
  'best price guaranteed',
  'free gift',
  'call now',
  'wire transfer',
  'act immediately',
  'winner',
  'huge discount',
  'discount code',
];

export const SHORTENER_DOMAINS = [
  'short.example', // reserved example host used in the training draft
  'bit.ly',
  'tinyurl.com',
  't.co',
  'goo.gl',
  'ow.ly',
  'is.gd',
  'buff.ly',
  'cutt.ly',
  'rb.gy',
  'shorturl.at',
  'rebrand.ly',
];

export const SAMPLE_PRESETS = {
  risky: {
    subject: 'Re: URGENT!! GUARANTEED PRICE OFFER $$$',
    body: `Dear Sir/Madam,

ACT NOW for a LIMITED TIME OFFER! BUY NOW and claim a HUGE DISCOUNT with NO RISK!

Click here: https://short.example/offer
Find attached catalog.zip or visit http://192.0.2.15/catalog.zip for this EXCLUSIVE DEAL.

ORDER NOW!!! Reply immediately and place an order today!

Sales Team`,
  },
  clean: {
    subject: 'Insert for the travel set',
    body: `Hello Example Studio team,

I noticed your catalog at https://studio.example/travel pairs a candle with a travel tin in a gift set. If the tin moves under the lid, its label could rub against the insert.

Our packaging team can sketch a folded paperboard support to keep the two pieces apart.

Would it be useful to see the insert layout?

If this falls outside your remit, let me know and I will close the inquiry.`,
  },
};

// Match common unresolved mail-merge fields, without inferring a person's
// identity from an address or treating package dimensions as names.
const NAME_FIELD = /(?:\[|\{|<|%|【)\s*(?:first[ _-]?name|last[ _-]?name|full[ _-]?name|name|company(?:[ _-]?name)?|brand|contact(?:[ _-]?name)?|recipient|customer|公司名?|企业名?|客户名?|姓名|联系人|收件人)\s*(?:\]|\}|>|%|】)/i;
const MERGE_FIELD = /\{\{[^{}\n]{1,180}\}\}|\$\{[^{}\n]{1,180}\}|<<[^<>\n]{1,100}>>|\*\|[A-Z_0-9-]+\|\*/i;

function escapeRegExp(str) {
  return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

export function countWords(text) {
  const s = String(text || '').trim();
  if (!s) return 0;
  // Count Latin/alphanumeric words plus CJK characters (approx 2 CJK chars = 1 word for length parity)
  const cjkMatches = s.match(/[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]/g) || [];
  const nonCjk = s.replace(/[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]/g, ' ');
  const latinWords = nonCjk.trim() ? nonCjk.trim().split(/\s+/).filter(Boolean).length : 0;
  return latinWords + Math.ceil(cjkMatches.length / 2);
}

export function extractUrls(text) {
  const s = String(text || '');
  const regex = /\b(?:https?:\/\/|www\.)[^\s<>"')]+/gi;
  const matches = s.match(regex) || [];
  return matches.map((raw) => {
    const cleaned = raw.replace(/[.,;:!?]+$/, '');
    const normalized = /^https?:\/\//i.test(cleaned) ? cleaned : `https://${cleaned}`;
    let host = '';
    try {
      host = new URL(normalized).hostname.toLowerCase();
    } catch {
      host = '';
    }
    const isIp = /^\d{1,3}(?:\.\d{1,3}){3}$/.test(host) || /^\[?[0-9a-f:]+\]?$/i.test(host) && host.includes(':');
    const isShortener = SHORTENER_DOMAINS.some((d) => host === d || host.endsWith(`.${d}`));
    return { raw: cleaned, host, isIp, isShortener };
  });
}

export function findSpamMatches(text) {
  const s = String(text || '');
  if (!s.trim()) return [];
  const results = [];
  for (const phrase of SPAM_TRIGGERS) {
    const pattern = new RegExp(`(?<![a-z0-9])${escapeRegExp(phrase)}(?![a-z0-9])`, 'gi');
    const found = s.match(pattern);
    if (found && found.length > 0) {
      results.push({ phrase, count: found.length, sample: found[0] });
    }
  }
  return results;
}

function findAllCapsWords(text) {
  const s = String(text || '');
  const tokens = s.match(/\b[A-Z]{4,}\b/g) || [];
  // Exclude common legitimate B2B acronyms
  const safeAcronyms = new Set([
    'HTTP', 'HTTPS', 'HTML', 'SMTP', 'DMARC', 'DKIM', 'GDPR', 'PECR', 'CASL',
    'MOQ', 'OEM', 'ODM', 'ISO', 'ROHS', 'REACH', 'ASTM', 'ANSI', 'NEMA', 'IP67',
    'IP68', 'EXW', 'FOB', 'CIF', 'DDP', 'DAP', 'USD', 'EUR', 'GBP', 'RMB',
    'HVAC', 'PTFE', 'EPDM', 'HDPE', 'LDPE', 'PP', 'ABS', 'CNC', 'PCB', 'PCBA',
    'LED', 'OLED', 'RFID', 'ERP', 'CRM', 'SaaS', 'API', 'SDK', 'B2B', 'RFQ',
    'ASAP', 'CE', 'UL', 'FCC', 'FDA', 'SGS', 'BSCI', 'SEDEX', 'TUV',
  ]);
  return tokens.filter((w) => !safeAcronyms.has(w));
}

export function analyzeEmail({ subject = '', body = '' } = {}) {
  const subj = String(subject || '').trim();
  const content = String(body || '').trim();
  const fullText = `${subj}\n${content}`.trim();

  const subjectChars = subj.length;
  const subjectWords = countWords(subj);
  const bodyWords = countWords(content);
  const paragraphs = content
    ? content.split(/\n\s*\n+/).map((p) => p.trim()).filter(Boolean)
    : [];
  const longestParagraphWords = paragraphs.reduce((max, p) => Math.max(max, countWords(p)), 0);

  // 1. Subject Line Health (20 pts)
  let subjectScore = 20;
  const subjectIssues = [];
  if (!subj) {
    subjectScore = 0;
    subjectIssues.push({ code: 'subject_empty', severity: 'fail' });
  } else {
    if (subjectWords < 3 || subjectWords > 8 || subjectChars > 50) {
      subjectScore -= subjectChars > 65 || subjectWords > 10 ? 7 : 4;
      subjectIssues.push({
        code: subjectWords < 3 ? 'subject_too_short' : 'subject_too_long',
        severity: subjectChars > 65 ? 'fail' : 'warn',
      });
    }
    const subjCaps = findAllCapsWords(subj);
    const lettersOnly = subj.replace(/[^a-zA-Z]/g, '');
    const upperRatio = lettersOnly.length >= 6
      ? (lettersOnly.replace(/[^A-Z]/g, '').length / lettersOnly.length)
      : 0;
    if (subjCaps.length >= 2 || upperRatio > 0.55) {
      subjectScore -= 6;
      subjectIssues.push({ code: 'subject_all_caps', severity: 'fail' });
    }
    if (/[!?]{2,}|\${2,}|!!|\$\$/.test(subj)) {
      subjectScore -= 5;
      subjectIssues.push({ code: 'subject_punctuation', severity: 'fail' });
    }
    if (/^(?:re|fwd|fw)\s*:/i.test(subj)) {
      subjectScore -= 6;
      subjectIssues.push({ code: 'subject_deceptive_prefix', severity: 'fail' });
    }
  }
  subjectScore = Math.max(0, Math.min(20, subjectScore));
  const subjectStatus = subjectScore >= 16 ? 'pass' : subjectScore >= 10 ? 'warn' : 'fail';

  // 2. Word Count & Scannability (20 pts)
  let lengthScore = 20;
  const lengthIssues = [];
  if (!content) {
    lengthScore = 0;
    lengthIssues.push({ code: 'body_empty', severity: 'fail' });
  } else {
    if (bodyWords < 25) {
      lengthScore -= 10;
      lengthIssues.push({ code: 'body_too_short', severity: 'warn' });
    } else if (bodyWords < 50) {
      lengthScore -= 4;
      lengthIssues.push({ code: 'body_slightly_short', severity: 'warn' });
    } else if (bodyWords > 180) {
      lengthScore -= 12;
      lengthIssues.push({ code: 'body_wall_of_text', severity: 'fail' });
    } else if (bodyWords > 125) {
      lengthScore -= 5;
      lengthIssues.push({ code: 'body_slightly_long', severity: 'warn' });
    }

    if (longestParagraphWords > 85) {
      lengthScore -= 5;
      lengthIssues.push({ code: 'paragraph_too_dense', severity: 'warn' });
    }
  }
  lengthScore = Math.max(0, Math.min(20, lengthScore));
  const lengthStatus = lengthScore >= 16 ? 'pass' : lengthScore >= 10 ? 'warn' : 'fail';

  // 3. Spam-Trigger & Promotional Risk (25 pts)
  let spamScore = 25;
  const spamIssues = [];
  const matchedTriggers = findSpamMatches(fullText);
  const bodyCaps = findAllCapsWords(content);
  const exclCount = (content.match(/!/g) || []).length;

  if (!fullText) {
    spamScore = 0;
    spamIssues.push({ code: 'spam_no_content', severity: 'fail' });
  } else {
    if (matchedTriggers.length > 0) {
      spamScore -= Math.min(22, matchedTriggers.length * 6);
      spamIssues.push({
        code: 'spam_triggers_found',
        severity: matchedTriggers.length >= 2 ? 'fail' : 'warn',
        count: matchedTriggers.length,
      });
    }
    if (bodyCaps.length >= 3) {
      spamScore -= 5;
      spamIssues.push({ code: 'body_all_caps', severity: 'warn', words: bodyCaps.slice(0, 6) });
    }
    if (exclCount >= 3) {
      spamScore -= 4;
      spamIssues.push({ code: 'excessive_exclamations', severity: 'warn', count: exclCount });
    }
  }
  spamScore = Math.max(0, Math.min(25, spamScore));
  const spamStatus = spamScore >= 20 ? 'pass' : spamScore >= 12 ? 'warn' : 'fail';

  // 4. Links, Attachments & Tracking Hygiene (20 pts)
  let linksScore = 20;
  const linkIssues = [];
  const urls = extractUrls(fullText);
  const shortenerUrls = urls.filter((u) => u.isShortener);
  const ipUrls = urls.filter((u) => u.isIp);
  const attachmentMention = /\b(?:attached|attachment|see attached|find attached)\b.*\b(?:\.pdf|\.zip|\.rar|\.exe|\.docx?|catalog|price\s*list|brochure)\b|\b(?:\.zip|\.rar|\.exe)\b/i.test(content);

  if (!fullText) {
    linksScore = 0;
    linkIssues.push({ code: 'links_no_content', severity: 'fail' });
  } else {
    if (urls.length > 2) {
      linksScore -= 10;
      linkIssues.push({ code: 'too_many_links', severity: 'fail', count: urls.length });
    } else if (urls.length === 2) {
      linksScore -= 5;
      linkIssues.push({ code: 'multiple_links', severity: 'warn', count: urls.length });
    }
    if (shortenerUrls.length > 0) {
      linksScore -= 10;
      linkIssues.push({
        code: 'url_shortener',
        severity: 'fail',
        hosts: shortenerUrls.map((u) => u.host),
      });
    }
    if (ipUrls.length > 0) {
      linksScore -= 12;
      linkIssues.push({
        code: 'raw_ip_link',
        severity: 'fail',
        urls: ipUrls.map((u) => u.raw),
      });
    }
    if (attachmentMention) {
      linksScore -= 5;
      linkIssues.push({ code: 'cold_attachment', severity: 'warn' });
    }
  }
  linksScore = Math.max(0, Math.min(20, linksScore));
  const linksStatus = linksScore >= 16 ? 'pass' : linksScore >= 10 ? 'warn' : 'fail';

  // 5. Personalization & Low-Friction CTA (15 pts)
  let ctaScore = 0;
  const ctaIssues = [];
  const hasGenericGreeting = /(?:^|\n)\s*(?:(?:dear|hello|hi)\s+(?:sir(?:\s*(?:\/|or)\s*madam)?|madam|friend|(?:valued\s+)?customer|purchaser|buyer)|to whom it may concern)\b/i.test(content);
  const hasUnresolvedField=NAME_FIELD.test(fullText) || MERGE_FIELD.test(fullText);
  const hasPersonalGreeting = !hasUnresolvedField && !hasGenericGreeting &&
    /(?:^|\n)\s*(?:hi|hello|dear|good morning|good afternoon)\s+(?!(?:team|all|everyone)\b)[\p{L}][\p{L}'’-]{1,40}\b/iu.test(content);
  const hasBuyerContext = /\b(?:noticed|saw your|your website|your catalog|your store|your line|your team|your product|your range|on\s+[a-z0-9-]+\.[a-z]{2,})\b/i.test(content);
  const questionText=content.replace(/\b(?:https?:\/\/|www\.)[^\s<>"')？]+/gi,' ');
  const questions=(questionText.match(/[?？]+/g)||[]).length;
  const hasQuestion = questions>0;
  const hasLowFrictionCta = /\b(?:would it be useful|worth a quick|open to|can i send|happy to share|should i send|mind if i send|interested in seeing|would you like me to send|make sense to)\b/i.test(content);
  const hasHardSell = /\b(?:buy now|order now|place an order|wire transfer|reply immediately|act now|pay today)\b/i.test(content);

  if (!content) {
    ctaScore = 0;
    ctaIssues.push({ code: 'cta_no_content', severity: 'fail' });
  } else {
    // Personalization / context (up to 8 pts)
    if (hasGenericGreeting) {
      ctaIssues.push({ code: 'generic_greeting', severity: 'fail' });
    } else if (hasPersonalGreeting || hasBuyerContext) {
      ctaScore += hasPersonalGreeting && hasBuyerContext ? 8 : 6;
    } else {
      ctaScore += 2;
      ctaIssues.push({ code: 'missing_personalization', severity: 'warn' });
    }

    // Low-friction CTA (up to 7 pts)
    if (hasHardSell) {
      ctaIssues.push({ code: 'hard_sell_cta', severity: 'fail' });
    } else if (questions>1) {
      ctaScore += 2;
      ctaIssues.push({code:'multiple_questions',severity:'warn'});
    } else if (hasQuestion && hasLowFrictionCta) {
      ctaScore += 7;
    } else if (hasQuestion) {
      ctaScore += 5;
    } else {
      ctaScore += 1;
      ctaIssues.push({ code: 'missing_clear_question', severity: 'warn' });
    }
  }
  if(hasUnresolvedField){
    ctaScore=0;
    ctaIssues.unshift({code:'unfinished_template',severity:'fail'});
  }
  ctaScore = Math.max(0, Math.min(15, ctaScore));
  const ctaStatus = ctaScore >= 12 ? 'pass' : ctaScore >= 7 ? 'warn' : 'fail';

  const score = subjectScore + lengthScore + spamScore + linksScore + ctaScore;
  const blockers=[subjectIssues,lengthIssues,spamIssues,linkIssues,ctaIssues]
    .flat().filter(issue=>issue.severity==='fail').map(issue=>issue.code);
  // The score is editorial. A total cannot override a missing field or a
  // hard warning, and this label makes no claim about delivery.
  const grade = score >= 80 && !blockers.length && questions===1 ? 'ready' :
    score >= 55 ? 'needs_attention' : 'at_risk';
  const status=(level,issues)=>issues.some(i=>i.severity==='fail')?'fail':level;

  return {
    score,
    grade,
    blockers,
    stats: {
      subjectChars,
      subjectWords,
      bodyWords,
      paragraphCount: paragraphs.length,
      longestParagraphWords,
      linkCount: urls.length,
      spamMatchCount: matchedTriggers.length,
      hasQuestion,
      questions,
    },
    matchedTriggers,
    urls,
    bodyCaps,
    checks: {
      subject: { score: subjectScore, max: 20, status: status(subjectStatus,subjectIssues), issues: subjectIssues },
      length: { score: lengthScore, max: 20, status: status(lengthStatus,lengthIssues), issues: lengthIssues },
      spam: { score: spamScore, max: 25, status: status(spamStatus,spamIssues), issues: spamIssues },
      links: { score: linksScore, max: 20, status: status(linksStatus,linkIssues), issues: linkIssues },
      cta: { score: ctaScore, max: 15, status: status(ctaStatus,ctaIssues), issues: ctaIssues },
    },
  };
}

// Include diagnostic context in the editor, never in the downloadable image.
export function reviewState({subject='',body=''}={},zh=false) {
  const res=analyzeEmail({subject,body});
  const text=(cn,en)=>zh?cn:en;
  const incomplete=!subject.trim() || !body.trim();
  const practice=Object.values(SAMPLE_PRESETS).some(d=>d.subject===subject && d.body===body);
  const blocked=res.blockers.length>0;
  const attention=Object.values(res.checks).some(ch=>ch.status!=='pass'||ch.issues.length);
  const tone=incomplete?'':blocked?'at_risk':attention?'needs_attention':res.grade;
  const label=incomplete?text('请补全主题和正文','Complete the subject and body'):
    blocked?text('有内容需要修改','Corrections needed'):
    tone==='ready'?text('主要文案检查通过','Main copy checks passed'):text('建议继续核对','Review suggested');
  return {res,practice,incomplete,blocked,attention,label,tone};
}

export function reviewCard({res,incomplete,label,tone,practice}) {
  if(incomplete)return null;
  const rules=['subject','length','spam','links','cta'].map(key=>{
    const {score,max}=res.checks[key];
    return {key,score,max};
  });
  return {score:res.score,label,tone,practice,rules};
}
