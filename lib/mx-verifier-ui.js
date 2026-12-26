import {
  parseMailboxInput,
  evaluateMxAndMailbox,
  queryDoHWithFallback,
} from './mx-verifier.js';
import { renderResultCta } from './result-cta.js';

const root = typeof document !== 'undefined' ? document.getElementById('bnMxVerifier') : null;

if (root) {
  const zh = root.dataset.zh === '1';
  const t = (cn, en) => (zh ? cn : en);

  const form = document.getElementById('mxvForm');
  const domainInput = document.getElementById('mxvDomainInput');
  const localInput = document.getElementById('mxvLocalInput');
  const submitBtn = document.getElementById('mxvSubmitBtn');
  const statusEl = document.getElementById('mxvStatus');
  const resultsEl = document.getElementById('mxvResults');
  const badgeEl = document.getElementById('mxvVerdictBadge');
  const titleEl = document.getElementById('mxvVerdictTitle');
  const subEl = document.getElementById('mxvVerdictSub');
  const cardsEl = document.getElementById('mxvCards');
  const copyBtn = document.getElementById('mxvCopyBtn');
  const copyDefaultLabel = copyBtn ? copyBtn.textContent : '';

  let activeRun = 0;
  let lastSummaryText = '';
  let copyTimer = null;

  const makeEl = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = text;
    return node;
  };

  function pillText(status) {
    if (status === 'pass') return t('通过', 'Pass');
    if (status === 'warn') return t('需复核', 'Review');
    if (status === 'fail') return t('拦截 / 异常', 'Blocked / Fail');
    if (status === 'info') return t('仅查域名', 'Domain Only');
    return t('未知', 'Unknown');
  }

  function pillClass(status) {
    if (status === 'pass') return 'pass';
    if (status === 'warn' || status === 'info') return 'warn';
    if (status === 'fail') return 'fail';
    return 'unknown';
  }

  function describeVerdict(report) {
    const code = report.verdictCode;
    if (code === 'null_mx') {
      return {
        ring: 'at_risk',
        badge: 'NULL-MX',
        title: t(
          `${report.target} · 命中 RFC 7505 Null-MX（域名声明不收邮件）`,
          `${report.target} · RFC 7505 Null-MX (Domain Rejects All Inbound Mail)`,
        ),
        sub: t(
          `查询耗时 ${report.elapsedMs} ms（${report.resolver}）。该域名发布了 "0 ." 空 MX 记录，向任何前缀发信都会产生 5xx 硬退信，请立即从待发列表中剔除。`,
          `Resolved in ${report.elapsedMs} ms via ${report.resolver}. This domain publishes an explicit "0 ." Null-MX record. Sending to any mailbox here causes an immediate 5xx hard bounce.`,
        ),
      };
    }
    if (code === 'nxdomain') {
      return {
        ring: 'at_risk',
        badge: 'NXDOMAIN',
        title: t(
          `${report.target} · 域名不存在（NXDOMAIN）`,
          `${report.target} · Non-Existent Domain (NXDOMAIN)`,
        ),
        sub: t(
          `公开 DNS 返回 NXDOMAIN（耗时 ${report.elapsedMs} ms）。请核对域名拼写或企业官网是否已更换新域名。`,
          `Public DNS returned NXDOMAIN in ${report.elapsedMs} ms. Check for typos or verify whether the company migrated to a new domain.`,
        ),
      };
    }
    if (code === 'no_mx') {
      return {
        ring: 'at_risk',
        badge: 'NO MX',
        title: t(
          `${report.target} · 未发布 MX 邮件交换记录`,
          `${report.target} · No Published MX Mail Exchanger`,
        ),
        sub: t(
          `耗时 ${report.elapsedMs} ms。未检测到 MX 记录；虽然 RFC 5321 §5.1 定义了 A/AAAA 回退，现代企业收信域几乎均显式配置 MX，建议先人工核实官网其他联系渠道。`,
          `Checked in ${report.elapsedMs} ms. No MX record was returned. While RFC 5321 Section 5.1 permits implicit A/AAAA fallback, legitimate corporate mail domains normally publish explicit MX hosts.`,
        ),
      };
    }
    if (code === 'automated_trap_prefix') {
      return {
        ring: 'at_risk',
        badge: 'TRAP',
        title: t(
          `${report.target} · 域名可收信，但前缀属于禁发/系统退信通道`,
          `${report.target} · Domain Has MX, But Prefix Is a Do-Not-Send Trap`,
        ),
        sub: t(
          `域名存在有效 MX（${report.checks.mx.primaryProvider}），但 "${report.localPart}@" 属于无人值守或合规法务前缀，严禁用于外贸业务开发。`,
          `Active MX found (${report.checks.mx.primaryProvider}), but "${report.localPart}@" is an automated no-reply, postmaster, or privacy address. Do not send outreach here.`,
        ),
      };
    }
    if (code === 'support_ticket_trap') {
      return {
        ring: 'needs_attention',
        badge: 'TICKET',
        title: t(
          `${report.target} · 域名 MX 正常，但前缀为售后客服工单队列`,
          `${report.target} · Active MX, But Prefix Routes to Support Ticket Queue`,
        ),
        sub: t(
          `耗时 ${report.elapsedMs} ms（${report.checks.mx.primaryProvider}）。"${report.localPart}@" 通常接入 Zendesk/Freshdesk 零售售后系统，建议改查采购（purchasing@/einkauf@）或核实负责人。`,
          `Resolved in ${report.elapsedMs} ms (${report.checks.mx.primaryProvider}). "${report.localPart}@" typically feeds retail helpdesk software rather than B2B sourcing buyers.`,
        ),
      };
    }
    if (code === 'mx_lookup_incomplete') {
      return {
        ring: 'needs_attention',
        badge: 'RETRY',
        title: t(
          `${report.target} · 公开 DoH 解析超时或未完成`,
          `${report.target} · Public DoH Lookup Incomplete`,
        ),
        sub: t(
          '本次浏览器 DNS-over-HTTPS 查询未获得完整 MX 响应。超时不等于空 MX，请稍后重试。',
          'The browser DNS-over-HTTPS query did not return a complete MX answer. A timeout is not evidence of a Null-MX record; retry shortly.',
        ),
      };
    }
    if (report.overall === 'warn') {
      return {
        ring: 'needs_attention',
        badge: 'REVIEW',
        title: t(
          `${report.target} · MX 正常（${report.checks.mx.primaryProvider}），部分策略或角色待复核`,
          `${report.target} · Active MX (${report.checks.mx.primaryProvider}), Policy or Role Needs Review`,
        ),
        sub: t(
          `耗时 ${report.elapsedMs} ms（${report.resolver}）。域名可接收邮件，请结合下方 SPF 查询预算、DMARC 策略和收件角色提示逐项复核。`,
          `Checked in ${report.elapsedMs} ms via ${report.resolver}. Inbound MX routing is active; review the SPF lookup estimate, DMARC policy, and role notes below.`,
        ),
      };
    }
    return {
      ring: 'ready',
      badge: 'PASS',
      title: t(
        `${report.target} · MX 收信路由有效（${report.checks.mx.primaryProvider}）`,
        `${report.target} · Active MX Mail Routing (${report.checks.mx.primaryProvider})`,
      ),
      sub: t(
        `耗时 ${report.elapsedMs} ms（${report.resolver}）。公开 DNS 层通过；注意浏览器无法发起 TCP 25 端口探测，具体邮箱是否存在及全收域（Catch-All）需在桌面端复核。`,
        `Checked in ${report.elapsedMs} ms via ${report.resolver}. Public DNS checks passed. Browser tabs cannot open TCP port 25, so verify individual mailbox existence and catch-all status separately.`,
      ),
    };
  }

  function describeMxCard(mx) {
    if (mx.code === 'null_mx') {
      return {
        summary: t(
          '检测到 RFC 7505 空 MX（0 .），域名显式声明不提供收件服务。',
          'RFC 7505 Null-MX ("0 .") detected. Domain explicitly declares Service-Not-Offered for email.',
        ),
        raw: mx.records.map((r) => `Priority ${r.priority}  ${r.exchange}`).join('\n'),
        note: t('请停止向该域名发信，回企业官网查找母公司域名或在线供应商入口。', 'Do not email this domain. Check the company website for a parent corporate domain or vendor portal.'),
      };
    }
    if (mx.code === 'nxdomain') {
      return {
        summary: t('DNS 返回 NXDOMAIN（域名未注册或已失效）。', 'DNS returned NXDOMAIN (domain is unregistered or inactive).'),
        raw: t('（NXDOMAIN · 无记录）', '(NXDOMAIN · No records)'),
        note: t('核对客户官网网址是否拼写错误。', 'Verify the prospect website URL for spelling errors.'),
      };
    }
    if (mx.code === 'no_mx') {
      return {
        summary: t('未查询到显式 MX 记录。', 'No explicit MX record published at this zone apex.'),
        raw: t('（0 条 MX 记录）', '(0 MX records returned)'),
        note: t('缺少 MX 的域名硬退信风险极高，发信前请用其他公开渠道核实。', 'Domains without explicit MX records frequently bounce; verify alternate contact channels first.'),
      };
    }
    if (mx.code === 'dns_incomplete') {
      return {
        summary: t('公开 DoH 解析未返回完整结果。', 'Public DoH resolver did not return a complete MX answer.'),
        raw: t('（查询未完成）', '(Incomplete lookup)'),
        note: t('请点击按钮重新检测，勿将超时误判为无效域名。', 'Retry the check; never treat a transient DNS timeout as a dead domain.'),
      };
    }
    return {
      summary: t(
        `共发现 ${mx.records.length} 条 MX 记录，主网关识别为 ${mx.primaryProvider}。`,
        `Found ${mx.records.length} MX record${mx.records.length > 1 ? 's' : ''}; primary gateway: ${mx.primaryProvider}.`,
      ),
      raw: mx.records.map((r) => `Priority ${r.priority}  ${r.exchange}  [${r.provider}]`).join('\n'),
      note: t('MX 证明域名层面可收信，但不能单独证明某个具体员工前缀存在。', 'Valid MX confirms domain-level mail routing, not whether a specific user mailbox exists.'),
    };
  }

  function describeSpfCard(spf) {
    if (spf.code === 'dns_incomplete') {
      return {
        summary: t('TXT 查询未完成。', 'TXT lookup incomplete.'),
        raw: t('（查询未完成）', '(Incomplete response)'),
        note: t('请稍后重试。', 'Retry the DNS lookup.'),
      };
    }
    if (spf.code === 'missing_spf') {
      return {
        summary: t('未检测到 v=spf1 记录（0 / 10 直接查询项）。', 'No v=spf1 TXT record published (0 / 10 direct DNS-querying terms).'),
        raw: t('（无 v=spf1 TXT 记录）', '(No v=spf1 TXT record)'),
        note: t('若这是买家域名，说明其发信配置较旧；若这是您自己的发件域，请先补齐 SPF。', 'Common on older buyer domains; if this is your own sending domain, publish SPF before sending.'),
      };
    }
    if (spf.code === 'multiple_spf') {
      return {
        summary: t('检测到多条 v=spf1 记录，违反 RFC 7208 §3.2（触发 PermError）。', 'Multiple v=spf1 records detected, causing RFC 7208 Section 3.2 PermError.'),
        raw: spf.records.join('\n'),
        note: t('同一主机名必须合并为唯一一条 v=spf1 TXT 记录。', 'Merge authorized mechanisms into a single v=spf1 TXT record.'),
      };
    }
    const countLabel = `${spf.directLookups} / ${spf.lookupLimit}`;
    let summary;
    if (spf.code === 'spf_over_10') {
      summary = t(
        `直接 DNS 查询项已达 ${countLabel}，超过 RFC 7208 §4.6.4 十次上限（PermError）。`,
        `Direct DNS-querying mechanisms (${countLabel}) exceed RFC 7208 Section 4.6.4 limit (PermError).`,
      );
    } else if (spf.code === 'spf_boundary_10') {
      summary = t(
        `直接 DNS 查询项正好 ${countLabel}，任何嵌套 include 都会超限触发 PermError。`,
        `Direct DNS-querying terms sit at boundary (${countLabel}); any nested include lookup can trigger PermError.`,
      );
    } else if (spf.code === 'spf_open_all') {
      summary = t(
        `检测到过宽授权（如 +all），直接查询项 ${countLabel}。`,
        `Overly permissive SPF (+all / wide prefix) detected; direct DNS terms: ${countLabel}.`,
      );
    } else {
      summary = t(
        `单条 SPF 记录（结尾 ${spf.allQualifier || '未声明'}），顶层直接 DNS 查询项估算：${countLabel}。`,
        `Single SPF record (${spf.allQualifier || 'no all'}), direct DNS-querying terms estimate: ${countLabel}.`,
      );
    }
    return {
      summary,
      raw: spf.records.join('\n'),
      note: spf.hasNestedIncludes
        ? t('含嵌套 include:，完整递归次数需展开子记录按 RFC 7208 §4.6.4 核算。', 'Contains nested include: mechanisms; expand child records to verify total recursive lookups <= 10.')
        : t('不含嵌套 include:，无额外子域递归开销。', 'No nested include: terms detected on the top-level record.'),
    };
  }

  function describeDmarcCard(dm, domain) {
    if (dm.code === 'dns_incomplete') {
      return {
        summary: t('DMARC 查询未完成。', 'DMARC lookup incomplete.'),
        raw: t('（查询未完成）', '(Incomplete response)'),
        note: t('请稍后重试。', 'Retry the check.'),
      };
    }
    if (dm.code === 'missing_dmarc') {
      return {
        summary: t(`_dmarc.${domain} 未发布直接策略记录。`, `No direct DMARC record at _dmarc.${domain}.`),
        raw: t('（无 _dmarc TXT 记录）', '(No _dmarc TXT record)'),
        note: t('若为自有发件域，Gmail 与 Yahoo 要求至少发布 v=DMARC1; p=none 并对齐 SPF 或 DKIM。', 'If checking your own sending domain, Gmail and Yahoo require at least v=DMARC1; p=none with aligned SPF or DKIM.'),
      };
    }
    if (dm.code === 'multiple_dmarc' || dm.code === 'invalid_dmarc') {
      return {
        summary: t('DMARC 记录重复或 p= 标签格式异常。', 'Multiple DMARC records or malformed p= policy tag.'),
        raw: dm.records.join('\n'),
        note: t('请按 RFC 9989 保留唯一一条合法的 _dmarc TXT 记录。', 'Keep exactly one valid _dmarc TXT record under RFC 9989.'),
      };
    }
    return {
      summary: t(
        `已发布 DMARC 策略 p=${dm.policy}${dm.hasRua ? '（含 rua 聚合报告地址）' : '（未配置 rua）'}。`,
        `Published DMARC policy p=${dm.policy}${dm.hasRua ? ' (with rua reporting URI)' : ' (no rua URI)'}.`,
      ),
      raw: dm.records.join('\n'),
      note: t('买家域配置 p=quarantine/reject 代表其企业邮网关安全策略严格，发信方自身必须确保 SPF/DKIM 对齐。', 'Strict p=quarantine/reject on a buyer domain signals mature mail security; ensure your own sender domain passes DMARC alignment.'),
    };
  }

  function describeRoleCard(role, domain) {
    if (role.category === 'domain_only') {
      return {
        summary: t('本次仅输入了域名，未填写邮箱前缀（如 purchasing 或 support）。', 'Domain-only lookup; no local-part prefix (such as purchasing or support) was entered.'),
        raw: `@${domain}`,
        note: t('可在可选前缀框填入 info、purchasing、einkauf、support 等测试角色分流规则。', 'Enter an optional prefix such as purchasing, einkauf, info, or support to check role-inbox routing risk.'),
      };
    }
    if (role.category === 'automated_trap') {
      return {
        summary: t(
          `"${role.prefix}@" 属于系统自动通知、退信或隐私合规专用信箱，严禁发送开发信。`,
          `"${role.prefix}@" is an automated system, bounce, or legal/privacy mailbox. Never send sales outreach here.`,
        ),
        raw: `${role.prefix}@${domain}  [BLOCK · RFC 2142 / Automated or Compliance Role]`,
        note: t('联系该前缀极易触发垃圾投诉或硬退信，应直接加入本地 CRM 抑制名单。', 'Emailing automated or privacy addresses triggers bounces or complaints; exclude in your local CRM.'),
      };
    }
    if (role.category === 'support_queue') {
      return {
        summary: t(
          `"${role.prefix}@" 属于零售售后或客服工单入口，通常由工单机器人接管而非采购部门。`,
          `"${role.prefix}@" is a customer-support or helpdesk ticket inbox rather than a B2B purchasing contact.`,
        ),
        raw: `${role.prefix}@${domain}  [WARN · Support / Helpdesk Ticket Trap]`,
        note: t('在 BuyerNova 桌面端检索买家官网时会自动标记并跳过此类售后工单邮箱。', 'BuyerNova Desktop automatically flags support and ticket queues so export reps research sourcing contacts instead.'),
      };
    }
    if (role.category === 'sourcing_role') {
      return {
        summary: t(
          `"${role.prefix}@" 匹配多语种采购/供应链职能词（仍需在官网核实公开用途与真实采购范围）。`,
          `"${role.prefix}@" matches a B2B purchasing or sourcing role term (verify published purpose on the company website).`,
        ),
        raw: `${role.prefix}@${domain}  [PASS · B2B Sourcing / Procurement Role Prefix]`,
        note: t('前缀匹配采购词汇不等于已确认收件箱存在，全收域（Catch-All）仍需桌面端核验。', 'A matching role prefix does not confirm mailbox existence on catch-all servers; verify source page and SMTP status.'),
      };
    }
    if (role.category === 'general_role') {
      return {
        summary: t(
          `"${role.prefix}@" 为企业前台/通用公开信箱，中小型进口商常由负责人兼看，大型企业则可能由前台分拣。`,
          `"${role.prefix}@" is a general company gatekeeper inbox; often read at small distributors, triaged at large enterprises.`,
        ),
        raw: `${role.prefix}@${domain}  [REVIEW · General Company Gatekeeper Prefix]`,
        note: t('发信前先查官网是否有专门的供应商登记页或具名品类买手，未核实人名时使用 "Hello <Company> team"。', 'Check for a dedicated vendor intake page first; use "Hello <Company> team" when no individual buyer name is verified.'),
      };
    }
    return {
      summary: t(
        `"${role.prefix}@" 非典型工单陷阱前缀。请确认该地址来自企业官网公开披露而非猜测拼接。`,
        `"${role.prefix}@" is not a known support-ticket trap. Confirm the address came from an official public source rather than pattern guessing.`,
      ),
      raw: `${role.prefix}@${domain}  [PASS · Custom / Named Prefix — Verify Source & Catch-All]`,
      note: t('切勿凭姓名盲猜邮箱组合并直接群发，未核实全收域会导致超过 5% 硬退信红线。', 'Never send to unverified guessed name patterns; unverified addresses drive hard-bounce spikes.'),
    };
  }

  function buildCardNode(title, status, detail) {
    const card = makeEl('div', 'dhc-check-card');
    const head = makeEl('div', 'dhc-check-head');
    head.append(
      makeEl('h3', 'dhc-check-title', title),
      makeEl('span', `dhc-pill ${pillClass(status)}`, pillText(status)),
    );
    const pSummary = makeEl('p', '', detail.summary);
    pSummary.style.margin = '0';
    pSummary.style.fontSize = '13.5px';
    pSummary.style.color = 'var(--ink-2)';
    const pre = makeEl('pre', 'dhc-raw', detail.raw);
    const pNote = makeEl('p', 'dt-small', detail.note);
    card.append(head, pSummary, pre, pNote);
    return card;
  }

  function resetUi() {
    activeRun += 1;
    submitBtn.disabled = false;
    lastSummaryText = '';
    clearTimeout(copyTimer);
    if (copyBtn) copyBtn.textContent = copyDefaultLabel;
    statusEl.className = 'dhc-status';
    statusEl.textContent = '';
    resultsEl.classList.remove('show');
    cardsEl.replaceChildren();
    renderResultCta(resultsEl, { toolName: 'mx_mailbox_verifier', state: null, zh });
  }

  async function runVerification(rawMain, rawLocal) {
    resetUi();
    const runId = activeRun;
    const parsed = parseMailboxInput(rawMain, rawLocal);
    if (!parsed.ok) {
      statusEl.className = 'dhc-status show error';
      statusEl.textContent = zh
        ? ({
            empty: '请输入公开买家域名（如 buyernova.com）或完整商务邮箱（如 purchasing@buyernova.com）。',
            bad_email: '邮箱格式无效，请输入形如 purchasing@example.com 的地址或仅填域名。',
            bad_local: '邮箱前缀格式不符合 RFC 5321 规范，可选前缀框请勿包含 @ 符号。',
            private_domain: '不支持 localhost 或内网保留后缀，请输入公网注册域名。',
            ip_literal: '不支持直接输入 IP 地址，请输入企业域名。',
            bad_domain: '域名语法无效，请输入有效公网域名（例如 buyernova.com）。',
          }[parsed.code] || parsed.error)
        : parsed.error;
      return;
    }

    domainInput.value = parsed.domain;
    if (localInput) localInput.value = parsed.localPart;

    statusEl.className = 'dhc-status show loading';
    statusEl.textContent = t(
      `正在通过公开 DNS-over-HTTPS 实时查询 ${parsed.normalizedAddress} 的 MX / Null-MX / SPF / DMARC…`,
      `Querying live MX, RFC 7505 Null-MX, SPF, and DMARC via DNS-over-HTTPS for ${parsed.normalizedAddress}...`,
    );
    submitBtn.disabled = true;

    const t0 = performance.now();
    try {
      const [mxRes, txtRes, dmarcRes] = await Promise.all([
        queryDoHWithFallback(parsed.domain, 'MX'),
        queryDoHWithFallback(parsed.domain, 'TXT'),
        queryDoHWithFallback(`_dmarc.${parsed.domain}`, 'TXT'),
      ]);
      if (runId !== activeRun) return;
      const elapsedMs = Math.max(1, Math.round(performance.now() - t0));

      const report = evaluateMxAndMailbox({
        domain: parsed.domain,
        localPart: parsed.localPart,
        mxJson: mxRes.json,
        txtJson: txtRes.json,
        dmarcJson: dmarcRes.json,
        elapsedMs,
        resolver: mxRes.resolver,
      });

      statusEl.className = 'dhc-status';
      statusEl.textContent = '';

      const v = describeVerdict(report);
      badgeEl.className = `dhc-score-ring ${v.ring}`;
      badgeEl.style.fontSize = '13px';
      badgeEl.textContent = v.badge;
      titleEl.textContent = v.title;
      subEl.textContent = v.sub;

      const mxDetail = describeMxCard(report.checks.mx);
      const spfDetail = describeSpfCard(report.checks.spf);
      const dmarcDetail = describeDmarcCard(report.checks.dmarc, report.domain);
      const roleDetail = describeRoleCard(report.checks.role, report.domain);

      cardsEl.replaceChildren(
        buildCardNode(t('1. MX 路由与 RFC 7505 Null-MX', '1. MX Routing & RFC 7505 Null-MX'), report.checks.mx.status, mxDetail),
        buildCardNode(t('2. SPF 策略与 10 次查询预算', '2. SPF Policy & 10-Lookup Budget'), report.checks.spf.status, spfDetail),
        buildCardNode(t('3. DMARC 策略 (_dmarc)', '3. DMARC Policy (_dmarc)'), report.checks.dmarc.status, dmarcDetail),
        buildCardNode(t('4. 邮箱前缀与工单陷阱分流', '4. Prefix & Support-Trap Triage'), report.checks.role.status, roleDetail),
      );

      lastSummaryText = [
        v.title,
        v.sub,
        `MX: ${pillText(report.checks.mx.status)} - ${mxDetail.summary}`,
        `SPF: ${pillText(report.checks.spf.status)} - ${spfDetail.summary}`,
        `DMARC: ${pillText(report.checks.dmarc.status)} - ${dmarcDetail.summary}`,
        `ROLE: ${pillText(report.checks.role.status)} - ${roleDetail.summary}`,
      ].join('\n');

      resultsEl.classList.add('show');
      renderResultCta(resultsEl, {
        toolName: 'mx_mailbox_verifier',
        state: report.overall === 'pass' ? 'green' : 'red',
        zh,
      });
      try {
        if (typeof window.gtag === 'function') {
          window.gtag('event', 'mx_mailbox_verify', {
            verdict: report.overall,
            verdict_code: report.verdictCode,
            page_lang: zh ? 'zh' : 'en',
          });
        }
      } catch {}
    } catch {
      if (runId !== activeRun) return;
      statusEl.className = 'dhc-status show error';
      statusEl.textContent = t('DNS-over-HTTPS 网络请求失败，请检查网络后重试。', 'DNS-over-HTTPS network request failed. Check your connection and retry.');
    } finally {
      if (runId === activeRun) submitBtn.disabled = false;
    }
  }

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    runVerification(domainInput.value, localInput ? localInput.value : '');
  });

  domainInput.addEventListener('input', resetUi);
  if (localInput) localInput.addEventListener('input', resetUi);

  root.querySelectorAll('[data-mxv-preset]').forEach((chip) => {
    chip.addEventListener('click', () => {
      const val = chip.getAttribute('data-mxv-preset') || '';
      const parsed = parseMailboxInput(val);
      if (parsed.ok) {
        domainInput.value = parsed.domain;
        if (localInput) localInput.value = parsed.localPart;
        runVerification(parsed.domain, parsed.localPart);
      }
    });
  });

  if (copyBtn) {
    copyBtn.addEventListener('click', async () => {
      if (!lastSummaryText) return;
      const runId = activeRun;
      let copied = false;
      try {
        await navigator.clipboard.writeText(lastSummaryText);
        copied = true;
      } catch {}
      if (runId !== activeRun) return;
      copyBtn.textContent = copied ? t('✓ 已复制诊断摘要', '✓ Summary Copied') : t('未能复制', 'Copy Failed');
      clearTimeout(copyTimer);
      copyTimer = setTimeout(() => {
        copyBtn.textContent = copyDefaultLabel;
      }, 1800);
    });
  }
}
