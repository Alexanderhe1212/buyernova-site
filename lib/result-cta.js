/**
 * Result-Aware Dynamic CTA helper for BuyerNova's free browser tools.
 * Pure DOM node construction (createElement + textContent only).
 * Fires GA4 `tool_cta_click` with `{ tool_name, result_state: 'red'|'green' }`.
 */

const TOOL_COPY = {
  export_crm_tco_calculator: {
    red: {
      badgeEn: 'HIGH SAAS RENT',
      badgeZh: '高额云端租金',
      titleEn: 'High 3-year per-seat SaaS rent detected',
      titleZh: '检测到高额三年云端席位租金支出',
      bodyEn:
        'Your team is projected to spend {metric} extra on per-seat SaaS rent over 3 years. Run local buyer research and export CRM on macOS/Windows with one-time BuyerNova passes.',
      bodyZh:
        '按当前席位测算，三年预计多支出 {metric} 云端按席位租金。切换至 macOS/Windows 本机 SQLite 外贸工作区，一次性买断无自动续费。',
      ctaEn: 'Download Free',
      ctaZh: '免费下载桌面版',
    },
    green: {
      badgeEn: 'BUDGET CHECKED',
      badgeZh: '测算完成',
      titleEn: 'Team budget checked. Ready to scale locally?',
      titleZh: '成本测算完成，准备本机批量开发？',
      bodyEn:
        'Need to verify 1,000+ overseas buyer domains without per-seat SaaS rent? Run local batch verification and SQLite export CRM in BuyerNova on macOS/Windows.',
      bodyZh:
        '需要批量核验 1,000+ 海外买家域名且告别按席位云端租金？在 BuyerNova 本机运行批量核验与 SQLite 客户管理。',
      ctaEn: 'Run Locally Free',
      ctaZh: '本机免费试搜',
    },
  },
  b2b_subject_line_checker: {
    red: {
      badgeEn: 'DELIVERABILITY RISK',
      badgeZh: '拦截风险',
      titleEn: 'Detected spam-filter or truncation risk',
      titleZh: '检测到主题行拦截或截断风险',
      bodyEn:
        'Detected deliverability/bounce risk on this outreach copy. Verify 1,000+ buyer domains locally on macOS/Windows before sending.',
      bodyZh:
        '检测到当前主题行存在拦截或退信风险。优化文案并在发信前于 macOS/Windows 本机批量核验 1,000+ 买家域名。',
      ctaEn: 'Verify Domains',
      ctaZh: '本机批量核验',
    },
    green: {
      badgeEn: 'CHECK PASSED',
      badgeZh: '检测通过',
      titleEn: 'Subject line check passed',
      titleZh: '主题行检测通过',
      bodyEn:
        'Subject line check passed. Need to verify 1,000+ overseas buyer domains without per-seat SaaS rent? Run local batch verification in BuyerNova.',
      bodyZh:
        '主题行检测通过。需要批量核验 1,000+ 海外买家域名且不付云端席位租金？在 BuyerNova 本机运行批量核验。',
      ctaEn: 'Batch Verify Free',
      ctaZh: '本机批量核验',
    },
  },
  spf_lookup_inspector: {
    red: {
      badgeEn: 'SPF RISK',
      badgeZh: 'SPF 风险',
      titleEn: 'Detected SPF deliverability or bounce risk',
      titleZh: '检测到 SPF 投递或退信风险',
      bodyEn:
        'Detected deliverability/bounce risk on this domain. Verify 1,000+ buyer domains locally on macOS/Windows before sending.',
      bodyZh:
        '检测到该域名存在投递或退信风险（如超 10 次查询或策略冲突）。发信前在 macOS/Windows 本机批量核验 1,000+ 买家域名。',
      ctaEn: 'Verify Domains',
      ctaZh: '本机批量核验',
    },
    green: {
      badgeEn: 'DOMAIN PASSED',
      badgeZh: '检测通过',
      titleEn: 'Domain check passed',
      titleZh: '域名 SPF 检测通过',
      bodyEn:
        'Domain check passed. Need to verify 1,000+ overseas buyer domains without per-seat SaaS rent? Run local batch verification in BuyerNova.',
      bodyZh:
        '域名检测通过。需要批量核验 1,000+ 海外买家域名且不付云端席位租金？在 BuyerNova 本机运行批量核验。',
      ctaEn: 'Batch Verify Free',
      ctaZh: '本机批量核验',
    },
  },
  dmarc_rua_xml_reader: {
    red: {
      badgeEn: 'ALIGNMENT RISK',
      badgeZh: '对齐异常',
      titleEn: 'Detected DMARC alignment or bounce risk',
      titleZh: '检测到 DMARC 未对齐或拦截风险',
      bodyEn:
        'Detected deliverability/bounce risk in this report ({metric}). Verify 1,000+ buyer domains locally on macOS/Windows before sending.',
      bodyZh:
        '检测到该聚合报告存在投递或退信风险（{metric}）。发信前在 macOS/Windows 本机批量核验 1,000+ 买家域名。',
      ctaEn: 'Verify Domains',
      ctaZh: '本机批量核验',
    },
    green: {
      badgeEn: 'ALIGNED PASS',
      badgeZh: '对齐通过',
      titleEn: 'Domain check passed',
      titleZh: 'DMARC 对齐检测通过',
      bodyEn:
        'Domain check passed. Need to verify 1,000+ overseas buyer domains without per-seat SaaS rent? Run local batch verification in BuyerNova.',
      bodyZh:
        '域名检测通过。需要批量核验 1,000+ 海外买家域名且不付云端席位租金？在 BuyerNova 本机运行批量核验。',
      ctaEn: 'Batch Verify Free',
      ctaZh: '本机批量核验',
    },
  },
  incoterms_ddp_margin_calculator: {
    red: {
      badgeEn: 'MARGIN ALERT',
      badgeZh: '利润预警',
      titleEn: 'Thin landed margin detected on this quote',
      titleZh: '检测到该报价净利率偏低风险',
      bodyEn:
        'Net margin on FOB is {metric} after duty and commission. Research direct overseas importers and verify 1,000+ buyer domains locally on macOS/Windows in BuyerNova.',
      bodyZh:
        '扣除关税与提成后 FOB 净利率为 {metric}。在 macOS/Windows 本机使用 BuyerNova 直连海外一手进口商并批量核验 1,000+ 买家域名。',
      ctaEn: 'Find Direct Buyers',
      ctaZh: '本机直连买家',
    },
    green: {
      badgeEn: 'MARGIN HEALTHY',
      badgeZh: '毛利健康',
      titleEn: 'Quote margin ladder passed',
      titleZh: '外贸报价毛利结构健康',
      bodyEn:
        'Ready to pitch 1,000+ overseas buyer domains without per-seat SaaS rent? Run local batch verification and buyer research in BuyerNova.',
      bodyZh:
        '准备面向 1,000+ 海外买家域名批量核验开发且不付云端席位租金？在 BuyerNova 本机运行批量核验与买家研究。',
      ctaEn: 'Run Batch Research',
      ctaZh: '本机批量核验',
    },
  },
  mx_mailbox_verifier: {
    red: {
      badgeEn: 'BOUNCE RISK',
      badgeZh: '退信风险',
      titleEn: 'Detected deliverability or bounce risk on this domain',
      titleZh: '检测到该域名存在投递或退信风险',
      bodyEn:
        'Detected deliverability/bounce risk on this domain. Verify 1,000+ buyer domains locally on macOS/Windows before sending.',
      bodyZh:
        '检测到该域名存在投递或退信风险（Null-MX、缺失记录或工单前缀）。发信前在 macOS/Windows 本机批量核验 1,000+ 买家域名。',
      ctaEn: 'Verify Domains',
      ctaZh: '本机批量核验',
    },
    green: {
      badgeEn: 'DOMAIN PASSED',
      badgeZh: '检测通过',
      titleEn: 'Domain check passed',
      titleZh: '域名 MX 检测通过',
      bodyEn:
        'Domain check passed. Need to verify 1,000+ overseas buyer domains without per-seat SaaS rent? Run local batch verification in BuyerNova.',
      bodyZh:
        '域名检测通过。需要批量核验 1,000+ 海外买家域名且不付云端席位租金？在 BuyerNova 本机运行批量核验。',
      ctaEn: 'Batch Verify Free',
      ctaZh: '本机批量核验',
    },
  },
  cold_email_deliverability_checker: {
    red: {
      badgeEn: 'DELIVERABILITY RISK',
      badgeZh: '投递风险',
      titleEn: 'Detected spam or bounce risk in this draft',
      titleZh: '检测到开发信存在拦截或退信风险',
      bodyEn:
        'Detected deliverability/bounce risk on this outreach draft. Verify 1,000+ buyer domains locally on macOS/Windows before sending.',
      bodyZh:
        '检测到当前开发信存在拦截或退信风险。优化文案并在发信前于 macOS/Windows 本机批量核验 1,000+ 买家域名。',
      ctaEn: 'Verify Domains',
      ctaZh: '本机批量核验',
    },
    green: {
      badgeEn: 'COPY PASSED',
      badgeZh: '检测通过',
      titleEn: 'Cold email check passed',
      titleZh: '开发信检测通过',
      bodyEn:
        'Copy check passed. Need to verify 1,000+ overseas buyer domains without per-seat SaaS rent? Run local batch verification in BuyerNova.',
      bodyZh:
        '开发信检测通过。需要批量核验 1,000+ 海外买家域名且不付云端席位租金？在 BuyerNova 本机运行批量核验。',
      ctaEn: 'Batch Verify Free',
      ctaZh: '本机批量核验',
    },
  },
  tools_hub_email_checker: {
    red: {
      badgeEn: 'DELIVERABILITY RISK',
      badgeZh: '投递风险',
      titleEn: 'Detected spam or bounce risk in this draft',
      titleZh: '检测到开发信存在拦截或退信风险',
      bodyEn:
        'Detected deliverability/bounce risk on this draft. Verify 1,000+ buyer domains locally on macOS/Windows before sending.',
      bodyZh:
        '检测到当前开发信存在拦截或退信风险。发信前在 macOS/Windows 本机批量核验 1,000+ 买家域名。',
      ctaEn: 'Verify Domains',
      ctaZh: '本机批量核验',
    },
    green: {
      badgeEn: 'COPY PASSED',
      badgeZh: '检测通过',
      titleEn: 'Cold email check passed',
      titleZh: '开发信检测通过',
      bodyEn:
        'Copy check passed. Need to verify 1,000+ overseas buyer domains without per-seat SaaS rent? Run local batch verification in BuyerNova.',
      bodyZh:
        '开发信检测通过。需要批量核验 1,000+ 海外买家域名且不付云端席位租金？在 BuyerNova 本机运行批量核验。',
      ctaEn: 'Batch Verify Free',
      ctaZh: '本机批量核验',
    },
  },
  domain_health_checker: {
    red: {
      badgeEn: 'DOMAIN RISK',
      badgeZh: '域名风险',
      titleEn: 'Detected deliverability or bounce risk on this domain',
      titleZh: '检测到该域名存在投递或退信风险',
      bodyEn:
        'Detected deliverability/bounce risk on this domain. Verify 1,000+ buyer domains locally on macOS/Windows before sending.',
      bodyZh:
        '检测到该域名存在投递或退信风险。发信前在 macOS/Windows 本机批量核验 1,000+ 买家域名。',
      ctaEn: 'Verify Domains',
      ctaZh: '本机批量核验',
    },
    green: {
      badgeEn: 'DOMAIN PASSED',
      badgeZh: '检测通过',
      titleEn: 'Domain check passed',
      titleZh: '域名体检通过',
      bodyEn:
        'Domain check passed. Need to verify 1,000+ overseas buyer domains without per-seat SaaS rent? Run local batch verification in BuyerNova.',
      bodyZh:
        '域名检测通过。需要批量核验 1,000+ 海外买家域名且不付云端席位租金？在 BuyerNova 本机运行批量核验。',
      ctaEn: 'Batch Verify Free',
      ctaZh: '本机批量核验',
    },
  },
};

export function getResultCtaSpec(toolName, state, zh, metric = '') {
  const safeState = state === 'red' ? 'red' : 'green';
  const entry = (TOOL_COPY[toolName] || TOOL_COPY.domain_health_checker)[safeState];
  const fill = (str) => String(str).replace('{metric}', String(metric || ''));
  return {
    toolName,
    state: safeState,
    badge: zh ? entry.badgeZh : entry.badgeEn,
    title: fill(zh ? entry.titleZh : entry.titleEn),
    body: fill(zh ? entry.bodyZh : entry.bodyEn),
    ctaLabel: zh ? entry.ctaZh : entry.ctaEn,
    href: zh ? '/zh/download' : '/download',
  };
}

export function trackToolCtaClick(toolName, resultState, win = typeof window !== 'undefined' ? window : null) {
  try {
    if (win && typeof win.gtag === 'function') {
      win.gtag('event', 'tool_cta_click', {
        tool_name: String(toolName),
        result_state: resultState === 'red' ? 'red' : 'green',
      });
    }
  } catch {
    // Analytics is strictly optional and never blocks navigation.
  }
}

/**
 * Mount or update a responsive Result-Aware Dynamic CTA inside `container`.
 * Passing `state = null` clears/hides the CTA (e.g., when inputs are empty).
 */
export function renderResultCta(container, { toolName, state, zh, metric = '' }) {
  if (!container || typeof document === 'undefined' || typeof document.createElement !== 'function') return null;

  let slot = container.querySelector('[data-bn-result-cta]');
  if (!state) {
    if (slot) slot.remove();
    return null;
  }

  const spec = getResultCtaSpec(toolName, state, Boolean(zh), metric);
  if (!slot) {
    slot = document.createElement('aside');
    slot.setAttribute('data-bn-result-cta', toolName);
    slot.setAttribute('aria-live', 'polite');
    container.appendChild(slot);
  }

  slot.className = `bn-result-cta is-${spec.state}`;
  slot.setAttribute('data-result-state', spec.state);
  while (slot.firstChild) slot.removeChild(slot.firstChild);

  const main = document.createElement('div');
  main.className = 'bn-result-cta-main';

  const head = document.createElement('div');
  head.className = 'bn-result-cta-head';

  const dot = document.createElement('span');
  dot.className = 'bn-result-cta-dot';
  dot.setAttribute('aria-hidden', 'true');

  const badge = document.createElement('span');
  badge.className = 'bn-result-cta-badge';
  badge.textContent = spec.badge;

  const title = document.createElement('strong');
  title.className = 'bn-result-cta-title';
  title.textContent = spec.title;

  head.appendChild(dot);
  head.appendChild(badge);
  head.appendChild(title);

  const body = document.createElement('p');
  body.className = 'bn-result-cta-body';
  body.textContent = spec.body;

  main.appendChild(head);
  main.appendChild(body);

  const actions = document.createElement('div');
  actions.className = 'bn-result-cta-actions';

  const link = document.createElement('a');
  link.className = `btn btn-sm bn-result-cta-btn ${spec.state === 'red' ? 'btn-primary' : 'btn-primary'}`;
  link.href = spec.href;
  link.textContent = spec.ctaLabel;
  link.addEventListener('click', () => {
    trackToolCtaClick(spec.toolName, spec.state);
  });

  actions.appendChild(link);
  slot.appendChild(main);
  slot.appendChild(actions);
  return slot;
}

export { TOOL_COPY };
