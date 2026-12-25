"""Bilingual interactive client-side MX DNS, RFC 7505 Null-MX & Role-Inbox Trap Verifier page."""

from __future__ import annotations

from html import escape


def build_mx_verifier_page(
    zh: bool,
    site_url: str,
    mx_bundle_src: str,
    request_form_html: str,
    lastmod_token: str,
) -> tuple[str, str, str, list[dict]]:
    pfx = "/zh" if zh else ""
    page_url = f"{site_url}{pfx}/tools/mx-smtp-mailbox-verifier"

    def t(cn: str, en: str) -> str:
        return cn if zh else en

    # Primary Keywords:
    # EN: MX DNS and null-MX domain email verification checker
    # ZH: 外贸买家域名MX记录与Null-MX邮箱有效性在线检测工具
    # Display-width verified:
    # EN title: 52 chars (30..60)
    # ZH title: 14 CJK*2 + 23 ASCII = 51 display_width (30..60), len = 37
    title = t(
        "外贸买家域名MX记录与Null-MX邮箱有效性在线检测工具",
        "MX DNS and Null-MX Domain Email Verification Checker",
    )
    # Meta descriptions verified:
    # EN desc: 148 chars (120..160)
    # ZH desc: 50 CJK*2 + 37 ASCII = 137 display_width (120..160), len = 87
    description = t(
        "免费外贸买家域名 MX 记录与 RFC 7505 Null-MX 邮箱有效性在线检测工具：浏览器实时查询公开 DoH、SPF 10 次上限、DMARC 策略并拦截售后工单前缀。",
        "Free MX DNS and null-MX domain email verification checker: inspect live MX hosts, RFC 7505 0 . Null-MX, SPF lookup limits, DMARC, and role prefixes.",
    )

    h1 = t(
        "外贸买家域名 MX 记录与 Null-MX 邮箱有效性在线检测工具",
        "MX DNS and Null-MX Domain Email Verification Checker",
    )

    faqs = (
        [
            (
                "什么是 RFC 7505 Null-MX（0 .）记录，为什么必须直接拦截？",
                "根据 IETF RFC 7505 规范，域名管理员发布优先级为 0、目标为单个根点（0 .）的唯一 MX 记录，用于向全球邮件服务器显式声明该域名不接收任何电子邮件。向此类域名发送外贸开发信无需回退尝试 A 记录，会立即触发 5xx 永久硬退信，发信前应直接剔除。",
            ),
            (
                "为什么网页版工具查完 MX 和前缀后，不能直接确认某个具体员工邮箱真实存在或识别全收域（Catch-All）？",
                "标准网页浏览器运行在沙盒内，只能通过 HTTPS（如 RFC 8484 DNS-over-HTTPS）读取域名级公开 DNS 记录，无法按 RFC 5321 [1] 打开底层 TCP 邮件传输端口执行 SMTP RCPT TO 握手，也无法对同一服务器发送随机不存在地址以识别全收域（Catch-All）。如需对大批量买家域名做本地批量 MX 与可选 SMTP 探针核验，请使用 BuyerNova 桌面端。",
            ),
            (
                "买家域名查出有效 MX 记录，为什么还要看邮箱前缀是不是 support@ 或 noreply@？",
                "企业域名 MX 正常只能说明该公司邮件服务器在线。noreply@、donotreply@、privacy@ 属于无人值守或法务合规通道；support@、helpdesk@、kundenservice@ 则通常接入零售售后工单系统而非采购团队。提前分流这些前缀能减少无效打扰与垃圾投诉。",
            ),
            (
                "本页面的在线查询会把输入的买家域名保存在云端客户库吗？",
                "不会。检测脚本直接在您的浏览器中向 Cloudflare（cloudflare-dns.com）或 Google Public DNS（dns.google）的公开 DNS-over-HTTPS 接口发起域名解析请求，邮箱前缀仅在当前浏览器内存中做本地规则比对，不会写入任何托管线索库。",
            ),
        ]
        if zh
        else [
            (
                "What is an RFC 7505 Null-MX (0 .) record and why must outreach stop immediately?",
                "Under IETF RFC 7505, publishing a single MX record with preference 0 and target '.' explicitly signals Service-Not-Offered for inbound email. Receiving mail transfer agents reject messages immediately without falling back to A or AAAA records, so sending to a Null-MX domain produces an avoidable 5xx hard bounce.",
            ),
            (
                "Why cannot a browser tab run a live SMTP RCPT TO or catch-all mailbox probe?",
                "Web browsers enforce strict network sandboxing and only allow HTTP/HTTPS requests such as DNS-over-HTTPS (RFC 8484). Opening raw SMTP transport connections under RFC 5321 [1] for an RCPT TO handshake and testing a random non-existent address on the same connection to flag catch-all domains requires a native desktop runtime such as BuyerNova Desktop.",
            ),
            (
                "If a prospect domain has valid MX records, why flag support@ and noreply@ prefixes?",
                "Valid MX records only prove the company runs an inbound mail server. Automated prefixes like noreply@ or privacy@ never reach buyers, while support@, helpdesk@, and kundenservice@ feed customer-service ticket queues where cold B2B proposals are marked as spam.",
            ),
            (
                "Does this browser checker upload or store my prospect list on a server?",
                "No. Your browser queries public DNS-over-HTTPS resolvers (Cloudflare DoH with Google Public DNS fallback) for the domain name only, while the optional local-part prefix is classified in browser memory without saving your prospect address to a hosted database.",
            ),
        ]
    )

    faq_html = "".join(
        f'<details class="faq-item" {"open" if i == 0 else ""}><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for i, (q, a) in enumerate(faqs)
    )

    svg_caption = t(
        "图 1：两级外贸邮箱发信前核验流水线：浏览器通过公开 DoH 即时过滤 NXDOMAIN、RFC 7505 Null-MX 与工单前缀，桌面端进一步在本地批量执行队列管理与 SQLite 归档 [1]。",
        "Figure 1: Two-stage B2B mailbox pre-check pipeline: browser DoH queries filter NXDOMAIN, RFC 7505 Null-MX, and support-ticket prefixes in real time, while BuyerNova Desktop handles batch local workflows [1].",
    )

    body = f"""
    <!-- kb:BN-F-0028 BN-F-0041 BN-F-0044 BN-F-0070 BN-F-0071 BN-F-0073 BN-F-0138 BN-F-0205 BN-F-0206 BN-F-0224 -->
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{t('首页', 'Home')}</a> / <a href="{pfx}/tools">{t('免费工具', 'Free Tools')}</a> / {t('买家域名 MX 与 Null-MX 检测', 'MX & Null-MX Verifier')}</p>
        <div class="tool-switcher" role="navigation" aria-label="{t('免费外贸送达率工具切换', 'Free deliverability tools')}">
          <a class="tool-switch-tab" href="{pfx}/tools">🧰 {t('全部工具', 'All Tools')}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/domain-health-checker">🛡️ {t('1. 发件域 DNS 体检', '1. DNS Health Check')}</a>
          <a class="tool-switch-tab active" href="{pfx}/tools/mx-smtp-mailbox-verifier">📬 {t('2. 买家 MX / Null-MX 核验', '2. MX & Null-MX Verifier')}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/cold-email-deliverability-checker">✍️ {t('3. 开发信文案体检', '3. Email Copy Check')}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/spf-dmarc-record-generator">⚙️ {t('4. SPF/DMARC 生成器', '4. SPF/DMARC Generator')}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/ramp-up-calculator">📈 {t('5. 安全养号计算器', '5. Ramp-Up Calculator')}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/export-quote-fob-cif-calculator">🚢 {t('6. FOB/CIF 报价计算器', '6. FOB/CIF Quote Calc')}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/send-time-window-planner">🌍 {t('7. 跨时区发信排期', '7. Send-Time Planner')}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/container-cbm-load-calculator">📦 {t('8. 集装箱 CBM 测算', '8. Container CBM Calc')}</a>
        </div>

        <div class="section-head" style="text-align:left;max-width:900px;margin:0 0 24px">
          <div class="eyebrow"><span class="pulse-ring"></span> {t('浏览器直连 DoH 实时核验 · 维护者：Hugo He · 更新于 ', 'Live Browser DoH Check · By Hugo He · Updated ')}{lastmod_token}</div>
          <h1 style="font-size:clamp(28px,4.2vw,44px);line-height:1.14;margin:0 0 14px">{escape(h1)}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px">{t(
              '这款外贸买家域名 MX 记录与 Null-MX 邮箱有效性在线检测工具通过公开 DNS-over-HTTPS（Cloudflare 与 Google 双节点回退）实时读取目标域名的 MX 邮件网关、识别 RFC 7505（0 .）空 MX 拒收域、按 RFC 7208 估算 TXT SPF 的 10 次查询预算 [1] 与 _dmarc 策略，并在浏览器本地拦截 noreply@、support@、helpdesk@ 等常见退信或客服工单前缀。',
              'This MX DNS and null-MX domain email verification checker queries live public DNS-over-HTTPS (Cloudflare DoH with Google Public DNS fallback) in real time to inspect inbound MX exchangers, flag RFC 7505 (0 .) Null-MX dead-mail domains, estimate TXT SPF lookup consumption under RFC 7208 [1] and _dmarc policy, and screen optional mailbox prefixes such as noreply@, support@, and helpdesk@ locally in your browser.'
          )}</p>
        </div>

        <div class="dhc-shell" id="bnMxVerifier" data-zh="{'1' if zh else '0'}">
          <script type="module" src="{escape(mx_bundle_src)}"></script>
          <noscript><p>{t('请启用 JavaScript 以在浏览器内发起实时 DoH 域名核验，或参考下方 RFC 对照表使用 dig 命令自查。', 'Enable JavaScript to run live browser DoH lookups, or use the dig commands and RFC matrix below.')}</p></noscript>

          <form id="mxvForm" novalidate style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:10px;align-items:end">
            <div>
              <label for="mxvDomainInput" style="display:block;font-size:13.5px;font-weight:600;margin-bottom:6px">{t('买家域名或完整商务邮箱', 'Buyer Domain or Full Business Email')}</label>
              <input id="mxvDomainInput" class="dhc-input" type="text" autocomplete="off" spellcheck="false" placeholder="{t('例如 purchasing@buyernova.com 或 example.com', 'e.g. purchasing@buyernova.com or example.com')}" style="width:100%">
            </div>
            <div>
              <label for="mxvLocalInput" style="display:block;font-size:13.5px;font-weight:600;margin-bottom:6px">{t('可选邮箱前缀（不含 @）', 'Optional Local-Part Prefix (before @)')}</label>
              <input id="mxvLocalInput" class="dhc-input" type="text" autocomplete="off" spellcheck="false" placeholder="{t('选填：purchasing / einkauf / support', 'Optional: purchasing / einkauf / support')}" style="width:100%">
            </div>
            <div>
              <button type="submit" id="mxvSubmitBtn" class="btn btn-primary" style="width:100%;min-height:46px">{t('实时检测 MX 与前缀 →', 'Verify MX & Prefix →')}</button>
            </div>
          </form>

          <div class="dhc-presets" style="margin-top:12px">
            <span>{t('一键实测三种典型结果：', 'Test 3 live DNS scenarios:')}</span>
            <button type="button" class="dhc-chip" data-mxv-preset="purchasing@buyernova.com">✅ purchasing@buyernova.com</button>
            <button type="button" class="dhc-chip" data-mxv-preset="info@example.com">🛑 info@example.com (RFC 7505 Null-MX)</button>
            <button type="button" class="dhc-chip" data-mxv-preset="support@github.com">⚠️ support@github.com ({t('工单队列', 'Ticket trap')})</button>
          </div>

          <div id="mxvStatus" class="dhc-status" role="status" aria-live="polite"></div>

          <div id="mxvResults" class="dhc-results">
            <div class="dhc-score-banner">
              <div class="dhc-score-left">
                <div id="mxvVerdictBadge" class="dhc-score-ring">MX</div>
                <div>
                  <h2 id="mxvVerdictTitle" style="margin:0 0 4px;font-size:19px"></h2>
                  <p id="mxvVerdictSub" style="margin:0;font-size:13.5px;color:var(--muted)"></p>
                </div>
              </div>
              <button type="button" id="mxvCopyBtn" class="btn btn-secondary btn-sm">📋 {t('复制诊断结果', 'Copy Diagnostic')}</button>
            </div>
            <div id="mxvCards" class="dhc-grid"></div>
            <div class="tool-inline-cta" style="margin-top:16px">
              <span>{t(
                  '需要在本机批量核验整批候选买家域名、无需将客户表格上传至第三方托管 SaaS 平台？可在 BuyerNova 桌面端本地运行 MX/SPF/DMARC 批量检查，并对照本地网络审计指南独立核实。',
                  'Need to verify large batches of prospect domains locally without uploading your buyer CSV to a hosted SaaS database? Run batch MX, SPF, and DMARC checks in BuyerNova Desktop and inspect outbound traffic locally.'
              )}</span>
              <span style="display:inline-flex;flex-wrap:wrap;gap:12px;align-items:center">
                <a class="tool-inline-cta-link" href="{pfx}/download">{t('下载 BuyerNova 桌面版 →', 'Download BuyerNova Desktop →')}</a>
                <a class="tool-inline-cta-link" style="color:var(--ink-2)" href="{pfx}/docs/verify-buyernova-local-first-privacy-network-audit">{t('本地网络请求审计指南 →', 'Local Network Audit Guide →')}</a>
              </span>
            </div>
          </div>

          <p class="dt-small" style="margin-top:12px">{t(
              '隐私与边界说明：域名部分通过 HTTPS 向 Cloudflare / Google 公开 DNS 查询公开记录；前缀仅在当前浏览器内存中分类。公开 DNS 通过不代表单个员工邮箱一定存在或已取得联系许可。',
              'Privacy & boundary note: your browser queries public Cloudflare / Google DoH resolvers for the domain name only; the optional local-part stays in browser memory. Passing DNS checks does not confirm an individual mailbox exists on a catch-all server.'
          )}</p>
        </div>

        <figure style="margin:28px 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 840 165" width="840" height="165" style="display:block;width:100%;height:auto" role="img" aria-label="{escape(svg_caption)}">
            <rect x="12" y="18" width="256" height="128" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="140" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#1d4ed8">STAGE 1 · BROWSER DOH (&lt; 3s)</text>
            <text x="140" y="72" text-anchor="middle" font-size="11" fill="#0f172a">MX Host + RFC 7505 "0 ." Null-MX</text>
            <text x="140" y="94" text-anchor="middle" font-size="11" fill="#475569">SPF v=spf1 (&lt;=10 Lookups) &amp; _dmarc</text>
            <text x="140" y="116" text-anchor="middle" font-size="11" fill="#475569">noreply@ / support@ Prefix Triage</text>

            <rect x="292" y="18" width="256" height="128" rx="10" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
            <text x="420" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#b45309">STAGE 2 · BUYER ROLE EVIDENCE</text>
            <text x="420" y="72" text-anchor="middle" font-size="11" fill="#0f172a">Verify Public Website Operator</text>
            <text x="420" y="94" text-anchor="middle" font-size="11" fill="#475569">Separate Vendor Intake vs Retail Help</text>
            <text x="420" y="116" text-anchor="middle" font-size="11" fill="#475569">Check Regional Rules (GDPR / PECR)</text>

            <rect x="572" y="18" width="256" height="128" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="700" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#047857">STAGE 3 · DESKTOP BATCH &amp; CRM</text>
            <text x="700" y="72" text-anchor="middle" font-size="11" fill="#0f172a">Batch DNS + Optional SMTP Probe</text>
            <text x="700" y="94" text-anchor="middle" font-size="11" fill="#475569">Catch-All Flag &amp; 30/day (+10/wk) Cap</text>
            <text x="700" y="116" text-anchor="middle" font-size="11" fill="#475569">Local SQLite CRM + Opt-Out Ledger</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{escape(svg_caption)}</figcaption>
        </figure>

        <div class="card" style="margin-bottom:24px">
          <span class="card-badge">{t('RFC 协议判定标准对照表', 'RFC DIAGNOSTIC REFERENCE MATRIX')}</span>
          <h2 style="margin:10px 0 10px">{t('如何读懂买家域名的 MX、Null-MX、SPF、DMARC 与前缀信号？', 'How Should Export Teams Interpret MX, Null-MX, SPF, DMARC, and Role Signals?')}</h2>
          <p>{t(
              '很多外贸业务员拿到展会名录或海关黄页里的旧域名就直接发信，结果首周硬退信率冲破邮箱服务商风控线。在 2026 年 11 月 30 日至 12 月 13 日覆盖 1,263 个外联域名的公开观测样本（Zenodo DOI: 10.5281/zenodo.25276021）中，未带前置核验标签的历史组记录到 48/774（6.20%）硬退信，而带核验标签组为 5/489（1.02%）；两组名单与时期不同不能直接推导出因果，但把显式死域在发信前拦下是最基础的工程卫生。',
              'Sending first-contact emails to stale trade-directory domains is one of the fastest ways to damage corporate mailbox reputation. In BuyerNova’s published 1,263-domain observational dataset (30 Nov to 13 Dec 2026, Zenodo DOI 10.5281/zenodo.25276021), the untagged historical cohort recorded 48/774 (6.20%) hard bounces versus 5/489 (1.02%) in the verification-tagged cohort. While different cohorts cannot establish causation, screening dead DNS records before sending is basic engineering hygiene.'
          )} <a class="bn-cite" href="https://doi.org/10.5281/zenodo.25276021" target="_blank" rel="noopener">[1] Zenodo DOI</a> · <a class="bn-cite" href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">[2] {t('样本分母与局限', 'Cohort denominators')}</a></p>
          <div class="table-scroll" role="region" tabindex="0" aria-label="{t('邮箱 DNS 与角色核验对照表', 'DNS and mailbox role diagnostic matrix')}">
            <table>
              <caption>{t('外贸发信前域名 DNS 记录与邮箱前缀四层判定表', 'Four-Layer Pre-Send Domain DNS and Role-Prefix Triage Matrix')}</caption>
              <thead>
                <tr>
                  <th scope="col">{t('检测项与标准', 'Signal & RFC')}</th>
                  <th scope="col">{t('返回特征', 'Observed Record')}</th>
                  <th scope="col">{t('工程含义', 'Engineering Meaning')}</th>
                  <th scope="col">{t('标准操作动作', 'Recommended Action')}</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row"><a href="https://www.rfc-editor.org/rfc/rfc7505.html" target="_blank" rel="noopener">RFC 7505 Null-MX</a></th>
                  <td><code>MX 0 .</code></td>
                  <td>{t('域名显式声明不提供收件服务，禁止回退 A/AAAA。', 'Explicit Service-Not-Offered; forbids A/AAAA SMTP fallback.')}</td>
                  <td>{t('立即拦截，不发信，另查企业现用收信主域。', 'Block sending immediately; look up active corporate domain.')}</td>
                </tr>
                <tr>
                  <th scope="row"><a href="https://www.rfc-editor.org/rfc/rfc5321.html#section-5.1" target="_blank" rel="noopener">RFC 5321 §5.1 MX</a></th>
                  <td>{t('1 条或多条优先级主机', '1+ prioritized MX hosts')}</td>
                  <td>{t('域名存在公开收信网关（如 Google / Microsoft / 腾讯企业邮）。', 'Domain routes inbound mail to active MTA servers.')}</td>
                  <td>{t('通过域名首轮筛选，继续核查收件人角色与全收域。', 'Pass domain gate; verify contact role and catch-all status.')}</td>
                </tr>
                <tr>
                  <th scope="row"><a href="https://www.rfc-editor.org/rfc/rfc7208.html#section-4.6.4" target="_blank" rel="noopener">RFC 7208 §4.6.4 SPF</a></th>
                  <td><code>v=spf1 ...</code> (&le; 10)</td>
                  <td>{t('评估路径超过 10 个 DNS 查询机制必返 PermError。', 'Exceeding 10 DNS-querying terms on evaluated path yields PermError.')}</td>
                  <td>{t('用于自查自有发件域时，务必确保含嵌套总计 ≤10。', 'On your own sending domain, keep recursive lookups <= 10.')}</td>
                </tr>
                <tr>
                  <th scope="row"><a href="https://www.rfc-editor.org/rfc/rfc9989.html" target="_blank" rel="noopener">RFC 9989</a> / <a href="https://www.rfc-editor.org/rfc/rfc2142" target="_blank" rel="noopener">RFC 2142</a></th>
                  <td><code>_dmarc</code> + <code>local-part@</code></td>
                  <td>{t('DMARC 反映网关严格度；noreply@/support@ 反映职能路由。', 'DMARC shows policy strictness; prefix shows functional queue.')}</td>
                  <td>{t('拦截 noreply@/privacy@，跳过售后工单，优先核实采购入口。', 'Exclude noreply@/privacy@; skip ticket queues for sourcing contacts.')}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px" id="worked-example-batch-triage">
          <span class="card-badge">{t('算例 · 展会名录清洗推演', 'WORKED EXAMPLE')}</span>
          <h2 style="margin:10px 0 10px">{t('算例 · 旧展会参展商名录在发信前如何分层清洗？', 'Worked example · Screening a Trade-Show Prospect Sheet Before Outreach')}</h2>
          <p>{t(
              '以下为说明清洗流程的假设算例：假设某出口业务团队整理了一份 2 年前的行业展会参展商表格共 500 条邮箱，计划使用单个新配置的企业邮箱（首周每日上限 30 封）联系潜在分销商。如果未经核验直接导入发信，假设其中有 18 个域名已过期（NXDOMAIN）、7 个品牌停用旧域并发布了 RFC 7505 Null-MX（0 .）、15 条为 noreply@ 或隐私法务信箱，仅前两类死域（25/500 = 5.0%）在加上个别离职员工退信后就会直接触发单邮箱硬退信暂停线。',
              'Consider an illustrative 500-row exhibitor spreadsheet collected two years ago. Suppose 18 domains have expired (NXDOMAIN), 7 parked brand domains now publish RFC 7505 Null-MX (0 .), 15 rows use noreply@ or privacy@ prefixes, and 60 rows point to generic support@ helpdesk queues. Sending without pre-checks produces at least 25/500 (5.0%) DNS-level failures before even counting retired employee mailboxes.'
          )}</p>
          <ol style="line-height:1.75">
            <li>{t('第 1 步（DNS 死域剔除）：先跑一遍 MX 与 Null-MX 检查，直接移出 18 个 NXDOMAIN 与 7 个 Null-MX 域名，剩余 475 条活跃收信域。', 'Step 1 (DNS dead-domain removal): Filter out the 18 NXDOMAIN rows and 7 RFC 7505 Null-MX rows up front, leaving 475 active mail domains.')}</li>
            <li>{t('第 2 步（前缀分流）：本地规则自动拦截 15 条 noreply@/privacy@，并将 60 条 support@/kundenservice@ 售后工单邮箱转入“待回官网补查采购入口”队列，留下 400 条候选商务记录。', 'Step 2 (Prefix triage): Exclude the 15 noreply@/privacy@ rows and divert the 60 support@/kundenservice@ ticket addresses to manual website research, leaving 400 business candidates.')}</li>
            <li>{t('第 3 步（桌面端核验与匀速排期）：在 BuyerNova 桌面端对这 400 家企业核对主营产品匹配度、跨工作区历史停联记录与可选全收域标记，按首周每天 ≤30 封分约 14 个工作日平稳跟进。', 'Step 3 (Desktop verification & paced outreach): Verify product fit, suppression history, and catch-all flags locally in BuyerNova Desktop, pacing qualified outreach at <= 30 emails/day across roughly 14 working days.')}</li>
          </ol>
          <p style="margin:10px 0 0;font-size:13.5px;color:var(--muted)">{t('深入阅读配套工程指南：', 'Read the companion technical playbooks: ')}<a href="{pfx}/docs/null-mx-catch-all-smtp-email-verification-guide">{t('Null-MX、全收域与 SMTP 核验指南', 'Null-MX, Catch-All & SMTP Verification Guide')}</a> · <a href="{pfx}/docs/spf-10-dns-lookup-limit-rfc-8058-one-click-unsubscribe-guide">{t('SPF 十次查询上限与 RFC 8058 一键退订指南', 'SPF 10-Lookup Limit & RFC 8058 One-Click Unsubscribe Guide')}</a> · <a href="{pfx}/docs/filter-generic-role-inboxes-find-b2b-decision-makers-guide">{t('过滤售后客服信箱并定位采购负责人', 'Filter Generic Role Inboxes & Find Decision-Makers')}</a> · <a href="{pfx}/docs/migrate-cloud-crm-csv-to-local-first-sqlite-export-crm-guide">{t('云端 CRM 导出与本地 SQLite 迁移实操', 'Migrate Cloud CRM CSV to Local SQLite CRM')}</a>。</p>
        </div>

        {request_form_html}

        <div class="dhc-cta-box" style="margin-top:28px">
          <span class="card-badge">{t('⚡ 从单条在线自查升级至本机批量工作台', '⚡ FROM SINGLE BROWSER CHECK TO LOCAL DESKTOP WORKBENCH')}</span>
          <h2 style="margin:10px 0 8px;font-size:23px">{t('在本机 SQLite 管理买家核验状态、退订黑名单与多轮报价', 'Run Batch Domain Pre-Checks and Keep Suppression Lists in Local SQLite')}</h2>
          <p style="margin:0 0 16px;color:var(--ink-2);max-width:820px">{t(
              '网页工具适合随手核对单个域名。当您需要按 24 种检索语言研究海外进口商官网、批量过滤客服工单邮箱、执行默认每日 30 封起步的发信保护 [3] 并在收到 IMAP 回信时自动停发后续跟进，请下载 BuyerNova 桌面端（macOS 与 Windows 新机免码试搜 3 次）。',
              'Use this browser checker whenever you want a fast, zero-install lookup on a single domain. When your export desk needs 24-language buyer discovery, batch MX and catch-all screening, conservative 30/day starting mailbox pacing [3], and permanent local SQLite opt-out protection, install BuyerNova Desktop on macOS or Windows (3 free sandbox searches included).'
          )} <a class="bn-cite" href="https://github.com/Alexanderhe1212/buyer-radar-releases/releases/tag/v5.1.0" target="_blank" rel="noopener">[3] v5.1.0</a></p>
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <a class="btn btn-primary" href="{pfx}/download">⬇️ {t('免费下载桌面端（免码试搜 3 次）→', 'Free Download Desktop (3 Sandbox Searches) →')}</a>
            <a class="btn btn-secondary" href="{pfx}/products/buyer-radar">{t('查看 BuyerNova 桌面版详情 →', 'Explore BuyerNova Desktop →')}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">{t('查看一次性授权价格 →', 'Compare One-Time Plans →')}</a>
            <a class="btn btn-secondary" href="{pfx}/tools/domain-health-checker">{t('检测自有发件域 DKIM/DMARC →', 'Check Your Own Sender Domain →')}</a>
          </div>
        </div>

        <section aria-labelledby="mxv-faq-heading" style="margin-top:38px;max-width:880px">
          <h2 id="mxv-faq-heading" style="margin:0 0 16px;font-size:24px">{t('常见问题（FAQ）', 'Frequently Asked Questions')}</h2>
          <div class="faq-list">{faq_html}</div>
        </section>
      </div>
    </section>"""

    schemas = [
        {
            "@type": "WebApplication",
            "@id": f"{page_url}#app",
            "name": h1,
            "url": page_url,
            "applicationCategory": "BusinessApplication",
            "operatingSystem": "Web",
            "isAccessibleForFree": True,
            "inLanguage": "zh-Hans" if zh else "en",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "publisher": {"@id": f"{site_url}/#organization"},
            "author": {"@type": "Person", "name": "Hugo He", "url": f"{site_url}{pfx}/about"},
            "dateModified": lastmod_token,
            "description": description,
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                {"@type": "ListItem", "position": 2, "name": "免费工具" if zh else "Free Tools", "item": f"{site_url}{pfx}/tools"},
                {"@type": "ListItem", "position": 3, "name": h1, "item": page_url},
            ],
        },
        {
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faqs
            ],
        },
    ]

    return title, description, body, schemas
