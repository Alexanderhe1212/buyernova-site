"""Bilingual SEO/GEO/AEO page builders for BuyerNova's 5 Wave-5 interactive local-browser B2B tools."""

from __future__ import annotations

from html import escape


def _tool_schemas(
    site_url: str,
    pfx: str,
    slug: str,
    h1: str,
    description: str,
    faqs: list[tuple[str, str]],
    zh: bool,
    lastmod_token: str,
) -> list[dict]:
    page_url = f"{site_url}{pfx}/tools/{slug}"
    return [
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


def _faq_section(faqs: list[tuple[str, str]], zh: bool) -> str:
    items = "".join(
        f'<details class="faq-item" {"open" if i == 0 else ""}><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for i, (q, a) in enumerate(faqs)
    )
    return f"""
        <section style="margin-top:38px;max-width:880px">
          <h2 style="margin:0 0 16px;font-size:24px">{'常见问题（FAQ）' if zh else 'Frequently Asked Questions'}</h2>
          <div class="faq-list">{items}</div>
        </section>"""


def _cta_card(pfx: str, zh: bool) -> str:
    return f"""
        <div class="dhc-cta-box" style="margin-top:28px">
          <span class="card-badge">{'⚡ 本地优先 B2B 买家研究与外贸出口 CRM' if zh else '⚡ LOCAL-FIRST B2B BUYER RESEARCH & EXPORT CRM'}</span>
          <h2 style="margin:10px 0 8px;font-size:23px">{'将单次浏览器测算升级为 macOS 与 Windows 本机外贸工作区' if zh else 'Move From Browser Checks to a Local SQLite Export Workspace'}</h2>
          <p style="margin:0 0 16px;color:var(--ink-2);max-width:820px">{'BuyerNova v5.1.0 桌面端支持 24 种语言检索海外进口商官网、按邮箱执行每日 30 封起步（每周 +10 至 150 封）的发信保护，并将客户档案与历史报价保存在本机 SQLite 工作区。每台新电脑可免费试搜 3 次。' if zh else 'BuyerNova v5.1.0 Desktop combines 24-language importer website discovery, conservative 30/day (+10/week up to 150) corporate mailbox pacing, and local SQLite buyer and quote records on macOS and Windows. Every new computer includes 3 free sandbox searches.'}<!-- kb:BN-F-0001 BN-F-0005 BN-F-0014 BN-F-0028 --></p>
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <a class="btn btn-primary" href="{pfx}/download">⬇️ {'免费下载桌面版（试搜 3 次）→' if zh else 'Free Download Desktop (3 Sandbox Searches) →'}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">{'查看 $9 / $199 / $499 一次性方案 →' if zh else 'View $9 / $199 / $499 One-Time Plans →'}</a>
            <a class="btn btn-secondary" href="{pfx}/products/buyer-radar">{'查看桌面端核心功能 →' if zh else 'Explore Desktop Features →'}</a>
          </div>
        </div>"""


def _switcher(pfx: str, active_slug: str, zh: bool) -> str:
    tabs = [
        ("/tools", "🧰 " + ("全部工具" if zh else "All Tools"), ""),
        ("/tools/export-crm-tco-calculator", "💰 " + ("CRM 三年 TCO" if zh else "CRM 3-Yr TCO"), "export-crm-tco-calculator"),
        ("/tools/b2b-email-subject-line-deliverability-checker", "✉️ " + ("主题行检测" if zh else "Subject Checker"), "b2b-email-subject-line-deliverability-checker"),
        ("/tools/spf-lookup-flattening-inspector", "🌲 " + ("SPF 查询树" if zh else "SPF Tree Inspector"), "spf-lookup-flattening-inspector"),
        ("/tools/dmarc-rua-aggregate-xml-reader", "📊 " + ("DMARC XML 解析" if zh else "DMARC XML Viewer"), "dmarc-rua-aggregate-xml-reader"),
        ("/tools/icp-incoterms-landed-margin-calculator", "🚢 " + ("EXW-DDP 毛利" if zh else "EXW-DDP Margin"), "icp-incoterms-landed-margin-calculator"),
        ("/tools/domain-health-checker", "🛡️ " + ("域名 DNS 体检" if zh else "Domain DNS Check"), "domain-health-checker"),
        ("/tools/mx-smtp-mailbox-verifier", "📬 " + ("MX / Null-MX" if zh else "MX & Null-MX"), "mx-smtp-mailbox-verifier"),
    ]
    links = "".join(
        f'<a class="tool-switch-tab{" active" if key == active_slug else ""}" href="{pfx}{href}">{escape(lbl)}</a>'
        for href, lbl, key in tabs
    )
    return f'<div class="tool-switcher" role="navigation" aria-label="{"外贸免费工具切换" if zh else "Free B2B export tools"}">{links}</div>'


# ---------------------------------------------------------------------------
# Tool 1: /tools/export-crm-tco-calculator
# ---------------------------------------------------------------------------
def build_tco_calculator_page(
    zh: bool, site_url: str, bundle_href: str, req_form: str, lastmod_token: str, bname: str
) -> tuple[str, str, str, list[dict]]:
    pfx = "/zh" if zh else ""
    slug = "export-crm-tco-calculator"
    title = (
        f"外贸 CRM 三年总成本计算器：本地授权对比云端席位 | {bname}"
        if zh
        else f"Export CRM 3-Year TCO Calculator: Local vs Cloud | {bname}"
    )
    desc = (
        "免费外贸 CRM 三年总持有成本（TCO）计算器：输入业务团队席位、云端年费、积分附加包与离职率，实时对比 BuyerNova 一次性本机授权的三年净省金额。"
        if zh
        else "Calculate 1-year and 3-year export CRM TCO comparing per-seat cloud subscriptions, credit add-ons, and rep turnover against BuyerNova one-time passes."
    )
    h1 = (
        "外贸 CRM 三年总持有成本（TCO）计算器：本机授权 vs 云端按席位订阅"
        if zh
        else "Export CRM 3-Year TCO Calculator: Local License vs Per-Seat Cloud"
    )
    faqs = (
        [
            (
                "计算器如何组合 BuyerNova 的单机专业版与 5 席团队版价格？",
                "工具会自动比较单机专业年卡（$199/年，含 2 次免费换机）与 5 席团队年卡（$499/年，含 5 次共享换机）的组合总价，并取覆盖当前人数的最低年度授权费。例如 3 至 5 人团队直接采用 1 份 $499 团队年卡，6 人团队采用 $499 + $199 = $698/年。",
            ),
            (
                "业务员离职率为什么会影响云端按席位订阅的 3 年成本？",
                "外贸销售流动时，云端 SaaS 通常需要保留过渡期重叠席位或花工时导出交接权限；而在本机 SQLite 架构下，历史客户库与报价文件保存在公司电脑工作区内，仅需利用年度免费换机额度重新绑定新设备即可完成交接。",
            ),
            (
                "BuyerNova 的 BYOK 检索预算包含哪些外部费用？",
                "BuyerNova 软件授权为一次性非自动续费付款，不含第三方搜索引擎 API（如 Serper）或企业自有邮箱、可选远程 AI 模型的按量账单。把预计的 BYOK 年度检索花费填入输入框即可按同口径对比三年总支出。",
            ),
            (
                "如果一年后不续费，本机保存的海外客户档案还能打开吗？",
                "客户资料、沟通记录与历史报价保存在您自己电脑的本机 SQLite 工作区文件中，不依赖云端订阅席位维持读取。换机或重装系统前请先按安全说明完成备份。",
            ),
        ]
        if zh
        else [
            (
                "How does the calculator pick between BuyerNova Pro ($199) and Team 5-Seat ($499) passes?",
                "The model evaluates every combination of $499/year 5-seat Team packs (up to 5 computers, 5 shared annual transfers) and $199/year 1-device Pro passes (2 annual transfers) and selects the lowest annual total covering your headcount. For example, 3 to 5 seats cost $499/year, and 6 seats cost $698/year.",
            ),
            (
                "Why does sales rep turnover change a 3-year export CRM TCO comparison?",
                "When export reps rotate, per-seat cloud CRMs often require overlapping seat billing during handovers or paid seat retention to keep historical email threads accessible. With a local SQLite workspace on company-managed computers, buyer history stays on disk and device re-binding uses included annual transfers.",
            ),
            (
                "What should I enter in the optional BYOK search budget field?",
                "BuyerNova device passes are one-time non-auto-renewing software licenses. Enter your team's estimated annual Bring-Your-Own-Key (BYOK) web search API spend (such as Serper queries) so both columns reflect complete operating costs.",
            ),
            (
                "Are my inputs uploaded when I run this 3-year TCO calculation?",
                "No. All arithmetic runs inside your local browser tab via JavaScript. Nothing you type into the seat or cost fields is transmitted to a server.",
            ),
        ]
    )

    body = f"""
    <!-- kb:BN-F-0001 BN-F-0017 BN-F-0019 BN-F-0020 BN-F-0021 BN-F-0022 BN-F-0040 -->
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/tools">{'免费工具' if zh else 'Free Tools'}</a> / {'外贸 CRM 三年 TCO 计算器' if zh else 'Export CRM 3-Year TCO Calculator'}</p>
        {_switcher(pfx, slug, zh)}
        <div class="section-head" style="text-align:left;max-width:900px;margin:0 0 24px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'浏览器本地财务测算 · 作者：Hugo He · 更新于 ' if zh else 'In-Browser Financial Model · By Hugo He · Updated '}{lastmod_token}</div>
          <h1 style="font-size:clamp(28px,4.2vw,44px);line-height:1.14;margin:0 0 14px">{escape(h1)}</h1>
          <div class="quick-answer" style="margin-top:12px">
            <strong>{'快速结论 (Quick Answer)' if zh else 'Quick Answer'}</strong>
            <p style="margin:4px 0 0">{'评估外贸 CRM 三年总持有成本（TCO）时，需将按席位累加的云端年费、联系人积分包与业务员离职交接损耗合并核算。对比每月 $100/席的云端订阅，5 人外贸团队采用 BuyerNova 一次性非自动续费 5 席年卡（$499/年）加自备检索预算，三年可减少逾 85% 的固定席位支出，且本机 SQLite 档案不受停订锁库影响。' if zh else 'An export CRM 3-year TCO calculator compares compounding per-seat cloud subscriptions, credit add-ons, and rep turnover overhead against one-time device licenses. For a 5-rep trade desk paying $1,200/seat/year in the cloud, switching to a non-auto-renewing $499/year BuyerNova 5-seat Team pass plus BYOK search spend cuts 3-year software TCO by over 85% while keeping SQLite records on local disk.'}</p>
          </div>
        </div>

        <div class="dhc-shell" id="bnTcoCalc" data-zh="{'1' if zh else '0'}">
          <script type="module" src="{escape(bundle_href)}"></script>
          <div class="dhc-presets" style="margin-bottom:14px">
            <span>{'一键载入团队规模：' if zh else 'Load team preset:'}</span>
            <button type="button" class="dhc-chip" data-tco-preset="solo">{'1 人外贸 SOHO' if zh else '1-Seat Solo Exporter'}</button>
            <button type="button" class="dhc-chip" data-tco-preset="factory5">{'5 人制造业外贸部' if zh else '5-Seat Factory Desk'}</button>
            <button type="button" class="dhc-chip" data-tco-preset="team12">{'12 人多产品线事业部' if zh else '12-Seat Export Division'}</button>
          </div>

          <div class="dhc-calc-controls">
            <div class="dhc-field">
              <label for="tcoSeats">{'外贸业务席位数 (1-25 人)' if zh else 'Sales Team Seats (1-25)'}</label>
              <input id="tcoSeats" type="number" min="1" max="25" step="1" value="5">
            </div>
            <div class="dhc-field">
              <label for="tcoCloudSeatPrice">{'云端 CRM 单席年费 (USD/席/年)' if zh else 'Cloud CRM Annual Per-Seat (USD)'}</label>
              <input id="tcoCloudSeatPrice" type="number" min="100" max="10000" step="50" value="1200">
            </div>
            <div class="dhc-field">
              <label for="tcoCloudAddon">{'云端年度积分/附加包 (USD/年)' if zh else 'Annual Cloud Credits/Add-Ons (USD)'}</label>
              <input id="tcoCloudAddon" type="number" min="0" max="100000" step="100" value="900">
            </div>
            <div class="dhc-field">
              <label for="tcoTurnover">{'业务员年流动率 (%)' if zh else 'Annual Rep Turnover Rate (%)'}</label>
              <input id="tcoTurnover" type="number" min="0" max="100" step="5" value="20">
            </div>
            <div class="dhc-field">
              <label for="tcoByok">{'BuyerNova 年度 BYOK 检索预算 (USD)' if zh else 'Optional Annual BYOK Search Spend (USD)'}</label>
              <input id="tcoByok" type="number" min="0" max="25000" step="20" value="120">
            </div>
          </div>

          <div class="card" style="margin:16px 0;padding:16px;border:1.5px solid rgba(10,123,104,0.35);background:rgba(16,185,129,0.05)">
            <strong id="tcoSummaryBanner" style="display:block;font-size:18px;color:var(--ink)"></strong>
            <p id="tcoRetentionNote" style="margin:8px 0 0;font-size:13.5px;color:var(--ink-2)"></p>
          </div>

          <div class="dhc-table-wrap" tabindex="0" role="region" aria-label="{'1年与3年 CRM 成本对比表' if zh else '1-Year and 3-Year CRM TCO Comparison'}">
            <table class="dhc-table">
              <caption>{'云端按席位订阅 vs BuyerNova 一次性非自动续费授权 1 年与 3 年成本拆解' if zh else '1-Year and 3-Year Cost Breakdown: Per-Seat Cloud SaaS vs BuyerNova Local-First Passes'}</caption>
              <thead>
                <tr>
                  <th scope="col">{'成本科目' if zh else 'Cost Component'}</th>
                  <th scope="col">{'云端按席位 SaaS CRM' if zh else 'Per-Seat Cloud CRM'}</th>
                  <th scope="col">{'BuyerNova 本地优先桌面版' if zh else 'BuyerNova Local-First Desktop'}</th>
                </tr>
              </thead>
              <tbody id="tcoTableBody"></tbody>
            </table>
          </div>

          <div style="margin-top:14px;display:flex;gap:10px;flex-wrap:wrap;align-items:center">
            <button type="button" id="tcoCopyBtn" class="btn btn-secondary btn-sm">📋 {'复制三年 TCO 测算摘要' if zh else 'Copy 3-Year TCO Summary'}</button>
            <a class="btn btn-primary btn-sm" href="{pfx}/download">⬇️ {'免费下载试搜 3 次 →' if zh else 'Download Free (3 Sandbox Searches) →'}</a>
            <span id="tcoCopyStatus" role="status" style="font-size:13px;color:var(--accent)"></span>
          </div>
        </div>

        <figure style="margin:28px 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 780 132" width="780" height="132" style="display:block;width:100%;height:auto" role="img" aria-label="{'三年 CRM 成本与本机 SQLite 数据留存对比流程图' if zh else 'Three-year CRM TCO and local SQLite data custody workflow diagram'}">
            <rect x="12" y="16" width="236" height="98" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="130" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#1d4ed8">1. Seat &amp; Credit Inputs</text>
            <text x="130" y="70" text-anchor="middle" font-size="11" fill="#0f172a">1-25 Reps + Annual Add-Ons</text>
            <text x="130" y="90" text-anchor="middle" font-size="11" fill="#475569">Model Rep Turnover Friction</text>
            <rect x="272" y="16" width="236" height="98" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="390" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#047857">2. Optimal Device Pass</text>
            <text x="390" y="70" text-anchor="middle" font-size="11" fill="#0f172a">$199 Pro (1 PC) / $499 Team (5)</text>
            <text x="390" y="90" text-anchor="middle" font-size="11" fill="#475569">Zero Recurring Auto-Renewal</text>
            <rect x="532" y="16" width="236" height="98" rx="10" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
            <text x="650" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#b45309">3. Local SQLite Custody</text>
            <text x="650" y="70" text-anchor="middle" font-size="11" fill="#0f172a">Buyer &amp; Quote Files on Disk</text>
            <text x="650" y="90" text-anchor="middle" font-size="11" fill="#475569">2-5 Free Machine Transfers/Yr</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1：外贸 CRM 三年总成本核算结构：将固定席位年费、按量检索预算与人员交接换机成本分开对比。' if zh else 'Figure 1: Three-year export CRM cost workflow separating recurring seat fees, BYOK search spend, and local SQLite handover transfers.'}</figcaption>
        </figure>

        <div class="card" style="margin-bottom:24px">
          <h2>{'算例：5 人工业制造外贸团队的 3 年软件账单对比' if zh else 'Worked example: 5-Seat Industrial Export Desk Over 36 Months'}</h2>
          <p>{'以下为透明可复算的假设算例：假设一家精密机械出口工厂配置 5 名业务员，云端获客 CRM 按 $1,200/席/年收费，另购每年 $900 的导出积分包，团队年流动率 20%（平均每年交接 1 个席位，按 15% 重叠管理损耗估算为 $180/年）。云端首年支出为 5 × $1,200 + $900 + $180 = $7,080，三年合计 $21,240。若改用 BuyerNova 5 席团队年卡（$499/年，一次性付款不自动续费）加每年 $120 的自备 BYOK 搜索 API 预算，首年总计 $619，三年总计 $1,857，三年净省 $19,383。' if zh else 'Consider an illustrative 5-rep industrial machinery export team comparing a cloud CRM billed at $1,200/seat/year plus $900/year in contact credits and 20% annual turnover (1 seat handover/year = $180 transition overhead). Year-1 cloud spend is 5 x $1,200 + $900 + $180 = $7,080, or $21,240 across 3 years. Using one BuyerNova 5-seat Team annual pass ($499/year, non-auto-renewing) plus $120/year in BYOK search API queries costs $619/year ($1,857 over 3 years), saving $19,383.'}</p>
          <p style="margin:10px 0 0;font-size:13.5px;color:var(--muted)">{'延伸阅读：' if zh else 'Related guides: '}<a href="{pfx}/docs/export-crm-3-year-tco-local-vs-cloud">{'本机与云端外贸 CRM 三年成本深度拆解' if zh else '3-Year Local vs Cloud Export CRM Cost Guide'}</a> · <a href="{pfx}/docs/migrate-cloud-crm-csv-to-local-first-sqlite-export-crm-guide">{'云端 CRM 导出 CSV 迁移至本机 SQLite 指南' if zh else 'Migrate Cloud CRM CSV to Local SQLite'}</a> · <a href="{pfx}/alternatives/cognism">{'Cognism 企业级方案与本地 CRM 对比' if zh else 'Cognism vs BuyerNova Comparison'}</a> · <a href="{pfx}/security">{'本机数据与备份安全架构' if zh else 'Local-First Security Architecture'}</a>。</p>
        </div>

        {req_form}
        {_cta_card(pfx, zh)}
        {_faq_section(faqs, zh)}
      </div>
    </section>"""
    return title, desc, body, _tool_schemas(site_url, pfx, slug, h1, desc, faqs, zh, lastmod_token)


# ---------------------------------------------------------------------------
# Tool 2: /tools/b2b-email-subject-line-deliverability-checker
# ---------------------------------------------------------------------------
def build_subject_checker_page(
    zh: bool, site_url: str, bundle_href: str, req_form: str, lastmod_token: str, bname: str
) -> tuple[str, str, str, list[dict]]:
    pfx = "/zh" if zh else ""
    slug = "b2b-email-subject-line-deliverability-checker"
    title = (
        f"外贸开发信主题行垃圾词与移动端长度检测工具 | {bname}"
        if zh
        else f"B2B Subject Line Spam-Trigger and Length Checker | {bname}"
    )
    desc = (
        "免费 B2B 外贸开发信主题行与预览摘要检测工具：浏览器本地评估 32-52 字符移动端像素宽度、全大写与感叹号扣分、伪造 Re:/Fwd: 前缀及促销垃圾词。"
        if zh
        else "Test B2B outreach subject lines and preview text in your browser for 32-52 char mobile pixel width, ALL-CAPS, fake Re:/Fwd: prefixes, and spam phrases."
    )
    h1 = (
        "B2B 外贸开发信主题行垃圾词与移动端长度在线检测工具"
        if zh
        else "B2B Outreach Subject Line Spam-Trigger and Length Checker"
    )
    faqs = (
        [
            (
                "为什么外贸开发信主题行建议控制在 32 到 52 个英文字符之间？",
                "主流手机邮件客户端（iOS Mail、Gmail 移动端与 Outlook 手机版）在竖屏列表视图下通常只完整展示约 320 至 380 像素（约 36 至 50 个拉丁字符）。控制在 32-52 字符能把核心产品词或标准号完整露在截断省略号之前。",
            ),
            (
                "首次发开发信加 Re: 或 Fwd: 真的会损害域名信誉吗？",
                "是的。对从未沟通过的海外采购商使用伪造的 Re: 或 Fwd: 前缀，虽然可能骗取一次性点击，但买家打开发现是陌生推销后点击“举报垃圾邮件”的比例极高，会迅速推高 Google Postmaster 投诉率。",
            ),
            (
                "主题行里写 OEM、CNC、DIN、RFQ 等大写缩写会被误判扣分吗？",
                "不会。本工具内置了外贸与制造业常见标准缩写白名单（如 OEM、CNC、RFQ、MOQ、DIN、ISO、FOB、CIF、DDP、LED 等），仅对 URGENT、FREE、LOWEST 等非缩写全大写促销词扣分。",
            ),
            (
                "主题检测高分代表邮件一定能进海外买家主收件箱吗？",
                "不能。主题文案检测只评估文本语法与移动显示体验。实际进箱还取决于发件域名的 SPF、DKIM、DMARC 对齐状态、每日发信爬坡节奏以及收件人邮箱网关策略。",
            ),
        ]
        if zh
        else [
            (
                "Why is 32 to 52 characters the target window for B2B outreach subject lines?",
                "Mobile inbox list views on iOS Mail, Gmail mobile, and Outlook mobile typically render 320 to 380 pixels of subject width before appending an ellipsis. Staying within 32-52 ASCII characters keeps your part number, standard code, or buyer context visible without truncation.",
            ),
            (
                "Why does this checker penalize Re: and Fwd: prefixes on first-contact emails?",
                "Adding deceptive Re: or Fwd: prefixes to cold first-touch emails misleads procurement readers into opening a fake thread. In B2B mailboxes, deceptive prefixes drive manual Report Spam clicks, which directly degrades domain reputation.",
            ),
            (
                "Are engineering acronyms like CNC, OEM, DIN, ISO, or RFQ penalized as ALL-CAPS?",
                "No. Recognized industrial, trade, and standards acronyms (such as CNC, OEM, RFQ, MOQ, DIN, ISO, IEC, LED, FOB, CIF, and DDP) are allowlisted, while shouting promotional words like URGENT or LOWEST are flagged.",
            ),
            (
                "Does this browser checker upload my draft subject lines to any external API?",
                "No. Character width, regex phrase screening, and the mobile inbox preview run strictly inside your browser tab with zero server transmission.",
            ),
        ]
    )

    body = f"""
    <!-- kb:BN-F-0001 BN-F-0028 BN-F-0041 -->
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/tools">{'免费工具' if zh else 'Free Tools'}</a> / {'开发信主题行检测' if zh else 'B2B Subject Line Checker'}</p>
        {_switcher(pfx, slug, zh)}
        <div class="section-head" style="text-align:left;max-width:900px;margin:0 0 24px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'纯浏览器本地实时评估 · 作者：Hugo He · 更新于 ' if zh else 'In-Browser Subject & Preheader Audit · By Hugo He · Updated '}{lastmod_token}</div>
          <h1 style="font-size:clamp(28px,4.2vw,44px);line-height:1.14;margin:0 0 14px">{escape(h1)}</h1>
          <div class="quick-answer" style="margin-top:12px">
            <strong>{'快速结论 (Quick Answer)' if zh else 'Quick Answer'}</strong>
            <p style="margin:4px 0 0">{'高送达率的 B2B 外贸开发信主题行应控制在 32-52 个英文字符（移动端约 240-370px 宽度），直接点明具体品类、工业标准号（如 DIN/ISO）或买方目录上下文，并严禁伪造 Re:/Fwd: 回复前缀、全大写促销词及连续感叹号。本工具在浏览器本地同步生成移动端收件箱截断预览。' if zh else 'A B2B outreach subject line spam-trigger and length checker audits character count (32-52 char sweet spot), mobile pixel width (~240-370px), deceptive Re:/Fwd: thread prefixes, non-acronym ALL-CAPS words, and unresolved merge placeholders locally in your browser before first-contact emails are sent.'}</p>
          </div>
        </div>

        <div class="dhc-shell" id="bnSubjectChecker" data-zh="{'1' if zh else '0'}">
          <script type="module" src="{escape(bundle_href)}"></script>
          <div class="dhc-presets" style="margin-bottom:14px">
            <span>{'一键对比三种主题范例：' if zh else 'Test 3 subject examples:'}</span>
            <button type="button" class="dhc-chip" data-slc-preset="clean">✅ {'工程规格主题（推荐）' if zh else 'Clean Engineering Subject'}</button>
            <button type="button" class="dhc-chip" data-slc-preset="spammy">🛑 {'伪造 Fwd + 全大写促销' if zh else 'Deceptive Fwd + ALL-CAPS'}</button>
            <button type="button" class="dhc-chip" data-slc-preset="long">⚠️ {'超长截断 + 漏填变量' if zh else 'Overlong + Unresolved Token'}</button>
          </div>

          <div style="display:grid;gap:12px">
            <div>
              <label for="slcSubject" style="display:block;font-size:13.5px;font-weight:600;margin-bottom:6px">{'外贸开发信主题行 (Subject Line)' if zh else 'B2B Email Subject Line'}</label>
              <input id="slcSubject" class="dhc-input" type="text" autocomplete="off" spellcheck="false" value="DIN 933 stainless fasteners RFQ check for NordWerk" style="width:100%">
            </div>
            <div>
              <label for="slcPreheader" style="display:block;font-size:13.5px;font-weight:600;margin-bottom:6px">{'预览摘要文本 (Preview / Preheader Text)' if zh else 'Inbox Preview Text (Preheader / First Sentence)'}</label>
              <input id="slcPreheader" class="dhc-input" type="text" autocomplete="off" spellcheck="false" value="Quick question on your M8-M16 wholesale catalog tolerances and Q2 replenishment lead times." style="width:100%">
            </div>
          </div>

          <div class="dhc-score-banner" style="margin-top:16px">
            <div class="dhc-score-left">
              <div id="slcScoreNum" class="dhc-score-ring">100</div>
              <div>
                <h2 id="slcGradeBadge" style="margin:0 0 4px;font-size:19px"></h2>
                <p id="slcMetricsLine" style="margin:0;font-size:13.5px;color:var(--muted)"></p>
              </div>
            </div>
          </div>

          <div class="card" style="margin-top:14px;padding:16px;background:var(--bg);border:1px solid var(--border)">
            <span class="card-badge">{'📱 移动端收件箱列表预览 (iOS Mail / Gmail Mobile ~360px)' if zh else '📱 LIVE MOBILE INBOX ROW PREVIEW (~360px VIEWPORT)'}</span>
            <div style="margin-top:8px;padding:12px 14px;border-radius:10px;background:var(--surface);border:1px solid var(--border)">
              <div style="display:flex;justify-content:space-between;font-size:13px;font-weight:700;color:var(--ink)">
                <span>Export Engineering Desk</span>
                <span style="color:var(--muted);font-weight:400">09:42</span>
              </div>
              <div id="slcMockSubject" style="font-size:14px;font-weight:700;color:var(--ink);margin-top:3px"></div>
              <div id="slcMockPreheader" style="font-size:13px;color:var(--muted);margin-top:2px"></div>
            </div>
          </div>

          <div class="card" style="margin-top:14px;padding:16px">
            <h3 style="margin:0 0 10px;font-size:16px">{'逐项诊断与改写建议' if zh else 'Rule-by-Rule Subject Line Diagnostics'}</h3>
            <ul id="slcFlagsList" style="margin:0;padding-left:18px;font-size:14px"></ul>
          </div>
        </div>

        <figure style="margin:28px 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 780 128" width="780" height="128" style="display:block;width:100%;height:auto" role="img" aria-label="{'B2B 开发信主题行四步过滤与采购分流示意图' if zh else 'Four-stage B2B subject line filtering and buyer triage diagram'}">
            <rect x="12" y="16" width="176" height="94" rx="8" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="100" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#1d4ed8">1. RFC 5322 Header</text>
            <text x="100" y="68" text-anchor="middle" font-size="11" fill="#475569">No fake Re:/Fwd: tag</text>
            <text x="100" y="88" text-anchor="middle" font-size="11" fill="#475569">Zero broken {{tokens}}</text>
            <rect x="206" y="16" width="176" height="94" rx="8" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="294" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#047857">2. Content Filter</text>
            <text x="294" y="68" text-anchor="middle" font-size="11" fill="#475569">Zero ALL-CAPS hype</text>
            <text x="294" y="88" text-anchor="middle" font-size="11" fill="#475569">Allow ISO / DIN / CNC</text>
            <rect x="400" y="16" width="176" height="94" rx="8" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
            <text x="488" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#b45309">3. Mobile Viewport</text>
            <text x="488" y="68" text-anchor="middle" font-size="11" fill="#475569">32-52 ASCII chars</text>
            <text x="488" y="88" text-anchor="middle" font-size="11" fill="#475569">~240-370px width</text>
            <rect x="594" y="16" width="174" height="94" rx="8" fill="#f8fafc" stroke="#475569" stroke-width="1.5"/>
            <text x="681" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">4. Buyer Routing</text>
            <text x="681" y="68" text-anchor="middle" font-size="11" fill="#475569">Part / catalog noun</text>
            <text x="681" y="88" text-anchor="middle" font-size="11" fill="#475569">40-100 char preheader</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1：从 RFC 5322 邮件头规范、网关促销词评分到手机屏幕截断宽度的四层核对清单。' if zh else 'Figure 1: Four-stage subject line evaluation covering RFC 5322 header hygiene, spam-phrase rules, mobile pixel truncation, and buyer routing.'}</figcaption>
        </figure>

        <div class="card" style="margin-bottom:24px">
          <h2>{'B2B 邮件客户端主题显示长度与工程基准表' if zh else 'B2B Mail Client Subject Truncation & Deliverability Benchmarks'}</h2>
          <div class="table-scroll" role="region" tabindex="0" aria-label="{'邮件客户端主题截断基准表' if zh else 'Email client subject length benchmark table'}">
            <table>
              <caption>{'主流企业收件端可见字符区间与首封外联主题风险对照 [1]' if zh else 'Typical Visible Subject Ranges and First-Contact Risk Signals Across B2B Clients [1]'}</caption>
              <thead>
                <tr>
                  <th scope="col">{'检查维度' if zh else 'Dimension'}</th>
                  <th scope="col">{'推荐工程区间' if zh else 'Recommended Target'}</th>
                  <th scope="col">{'高风险写法' if zh else 'High-Friction Pattern'}</th>
                  <th scope="col">{'收件端实际影响' if zh else 'Operational Impact'}</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row">{'移动端可见长度' if zh else 'Mobile Visible Length'}</th>
                  <td>32-52 chars (~240-370px)</td>
                  <td>&gt; 68 chars</td>
                  <td>{'窄屏手机截断末尾关键规格词' if zh else 'Cuts off trailing product specs on iOS/Gmail mobile'}</td>
                </tr>
                <tr>
                  <th scope="row"><a href="https://www.rfc-editor.org/rfc/rfc5322#section-3.6.5" target="_blank" rel="noopener">RFC 5322 §3.6.5 Re:/Fwd:</a></th>
                  <td>{'仅真实回复会话使用 Re:' if zh else 'Use Re: on genuine replies only'}</td>
                  <td>{'首封伪造 Re: / Fwd:' if zh else 'Fake Re:/Fwd: on cold first touch'}</td>
                  <td>{'显著推高人工垃圾举报率' if zh else 'Spikes manual Report Spam complaints'}</td>
                </tr>
                <tr>
                  <th scope="row">{'大写与标点密度' if zh else 'Capitalization & Punctuation'}</th>
                  <td>{'常规句首大写 + 标准缩写' if zh else 'Sentence case + ISO/DIN/CNC'}</td>
                  <td><code>URGENT!! LOWEST PRICE!!</code></td>
                  <td>{'触发网关促销或垃圾评分规则' if zh else 'Triggers gateway promotional/spam rules'}</td>
                </tr>
                <tr>
                  <th scope="row">{'模板变量完整性' if zh else 'Template Token Hygiene'}</th>
                  <td>{'预检全部占位符已替换' if zh else 'Pre-flight check resolved fields'}</td>
                  <td><code>{{first_name}}</code> / <code>[Company]</code></td>
                  <td>{'暴露批量模板痕迹，丧失专业信任' if zh else 'Exposes unreviewed template automation'}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p style="margin:12px 0 0;font-size:13.5px;color:var(--muted)">{'配套工具与指南：[1] ' if zh else 'References & companion checks: [1] '}<a href="https://www.rfc-editor.org/rfc/rfc5322" target="_blank" rel="noopener">IETF RFC 5322</a> · <a href="{pfx}/tools/cold-email-deliverability-checker">{'完整开发信正文检测工具' if zh else 'Full Cold Email Body Checker'}</a> · <a href="{pfx}/docs/custom-tracking-links-hurt-b2b-deliverability-plain-text-test">{'为什么追踪像素与包装链接伤害送达率' if zh else 'Why Tracking Pixels & Wrapped Links Hurt Deliverability'}</a> · <a href="{pfx}/tools/domain-health-checker">{'发件域名 SPF/DKIM/DMARC 体检' if zh else 'Domain SPF/DKIM/DMARC Health Check'}</a>。</p>
        </div>

        {req_form}
        {_cta_card(pfx, zh)}
        {_faq_section(faqs, zh)}
      </div>
    </section>"""
    return title, desc, body, _tool_schemas(site_url, pfx, slug, h1, desc, faqs, zh, lastmod_token)


# ---------------------------------------------------------------------------
# Tool 3: /tools/spf-lookup-flattening-inspector
# ---------------------------------------------------------------------------
def build_spf_inspector_page(
    zh: bool, site_url: str, bundle_href: str, req_form: str, lastmod_token: str, bname: str
) -> tuple[str, str, str, list[dict]]:
    pfx = "/zh" if zh else ""
    slug = "spf-lookup-flattening-inspector"
    title = (
        f"企业邮箱 SPF 十次 DNS 查询树与语法检测工具 | {bname}"
        if zh
        else f"SPF 10 DNS Lookup Tree Inspector for Mailboxes | {bname}"
    )
    desc = (
        "免费企业邮箱 SPF 十次 DNS 查询树检测工具：支持公开 DoH 实时递归展开与离线 TXT 粘贴，按 RFC 7208 排查超限 PermError、ptr 与双记录冲突。"
        if zh
        else "Inspect your corporate mailbox SPF 10 DNS lookup tree via live DoH or offline TXT paste to prevent RFC 7208 PermError, +all open relays, and collisions."
    )
    h1 = (
        "企业邮箱 SPF 十次 DNS 查询树与语法冲突检测工具"
        if zh
        else "SPF 10 DNS Lookup Tree Inspector for Corporate Mailboxes"
    )
    faqs = (
        [
            (
                "哪些 SPF 机制会占用 RFC 7208 规定的 10 次 DNS 查询额度？",
                "根据 IETF RFC 7208 第 4.6.4 节，include、a、mx、ptr、exists 五种机制以及 redirect 修饰符在求值过程中均会触发 DNS 查询，且嵌套在第三方 include 内部的上述机制也会累加进同一个 10 次总预算；ip4、ip6 和 all 则完全不消耗 DNS 查询额度。",
            ),
            (
                "为什么不建议对第三方邮件服务商直接做手工静态 IP 扁平化（SPF Flattening）？",
                "Google Workspace、Microsoft 365 等云邮服务商会不定期轮换底层出站网段。如果把 include 手工拆成写死的 ip4 列表却忘记同步更新，新网段发出的邮件会立即判定 SPF 失败。更稳妥的工程方案是删除已停用服务，并将通知/营销流拆分到独立子域名。",
            ),
            (
                "同一个主域名下同时配置两条 v=spf1 TXT 记录会发生什么？",
                "根据 RFC 7208 第 3.2 节与第 4.5 节，同一主机名必须且只能发布一条 v=spf1 TXT 记录。若同时存在两条 v=spf1 记录，收件方邮件网关不会合并它们，而是直接返回 SPF PermError。",
            ),
            (
                "离线粘贴 TXT 模式与实时 DoH 递归查询有什么区别？",
                "离线模式完全在浏览器内存中解析您粘贴的 TXT 文本，不发起任何网络请求，适合上线前审阅草稿；实时 DoH 模式会通过 Cloudflare 或 Google 公开 DNS-over-HTTPS 接口递归读取目标域名及其嵌套 include 节点，计算完整查询树总数。",
            ),
        ]
        if zh
        else [
            (
                "Which SPF mechanisms count toward the RFC 7208 10-DNS-lookup limit?",
                "Under IETF RFC 7208 Section 4.6.4, the mechanisms include, a, mx, ptr, and exists plus the redirect modifier each trigger DNS queries during evaluation. Any nested lookup mechanisms inside included third-party policies share the same 10-query ceiling, whereas ip4, ip6, and all require zero additional DNS lookups.",
            ),
            (
                "Why is subdomain stream isolation safer than manual static IP SPF flattening?",
                "Cloud mailbox providers rotate outbound netblocks without notice. Replacing an active provider include with hardcoded ip4 addresses breaks authentication whenever netblocks change. Removing retired ESP includes and isolating marketing or notification streams on dedicated subdomains gives each subdomain its own independent 10-lookup budget.",
            ),
            (
                "What happens if a domain publishes two v=spf1 TXT records at the same hostname?",
                "RFC 7208 Section 3.2 states that a domain name must not have multiple records that cause an authorization check to select more than one SPF record. Publishing two v=spf1 strings returns immediate SPF PermError.",
            ),
            (
                "Can I inspect a draft SPF record offline before publishing it to DNS?",
                "Yes. Paste one or more TXT lines into the offline analyzer below to count direct lookup mechanisms and catch +all, deprecated ptr, or multi-record collisions locally without making any DNS query.",
            ),
        ]
    )

    body = f"""
    <!-- kb:BN-F-0041 BN-F-0044 BN-F-0045 BN-F-0224 -->
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/tools">{'免费工具' if zh else 'Free Tools'}</a> / {'SPF 10 次查询树检测' if zh else 'SPF 10-Lookup Inspector'}</p>
        {_switcher(pfx, slug, zh)}
        <div class="section-head" style="text-align:left;max-width:900px;margin:0 0 24px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'RFC 7208 §4.6.4 递归与离线双模核验 · 作者：Hugo He · 更新于 ' if zh else 'RFC 7208 Section 4.6.4 DoH & Offline Inspector · By Hugo He · Updated '}{lastmod_token}</div>
          <h1 style="font-size:clamp(28px,4.2vw,44px);line-height:1.14;margin:0 0 14px">{escape(h1)}</h1>
          <div class="quick-answer" style="margin-top:12px">
            <strong>{'快速结论 (Quick Answer)' if zh else 'Quick Answer'}</strong>
            <p style="margin:4px 0 0">{'根据 IETF RFC 7208 第 4.6.4 节，企业邮箱一次 SPF 验证路径中触发 DNS 查询的机制（include、a、mx、ptr、exists、redirect，含所有嵌套记录）总计不得超过 10 次，超限直接返回 SPF PermError [1]。本工具支持公开 DoH 实时递归展开完整查询树，也支持离线粘贴 TXT 草稿排查双记录冲突、废弃 ptr 与 +all 开放转发风险。' if zh else 'An SPF 10 DNS lookup tree inspector for corporate mailboxes counts every RFC 7208 Section 4.6.4 DNS-querying mechanism (include, a, mx, ptr, exists, and redirect) across nested records [1]. Crossing 10 lookups triggers SPF PermError; use live DoH lookup or offline TXT paste below to audit lookup headroom and subdomain isolation.'}</p>
          </div>
        </div>

        <div class="dhc-shell" id="bnSpfInspector" data-zh="{'1' if zh else '0'}">
          <script type="module" src="{escape(bundle_href)}"></script>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:10px;align-items:end;margin-bottom:14px">
            <div>
              <label for="spfiDomain" style="display:block;font-size:13.5px;font-weight:600;margin-bottom:6px">{'可选：输入企业域名实时 DoH 递归展开' if zh else 'Optional: Live DoH Recursive Domain Lookup'}</label>
              <input id="spfiDomain" class="dhc-input" type="text" autocomplete="off" spellcheck="false" placeholder="e.g. buyernova.com" style="width:100%">
            </div>
            <div>
              <button type="button" id="spfiLiveBtn" class="btn btn-primary" style="width:100%;min-height:44px">🌐 {'实时 DoH 递归展开 →' if zh else 'Run Live DoH Tree Lookup →'}</button>
            </div>
          </div>

          <div class="dhc-presets" style="margin-bottom:12px">
            <span>{'离线 TXT 示例：' if zh else 'Offline TXT samples:'}</span>
            <button type="button" class="dhc-chip" data-spfi-sample="clean">✅ {'精简企业邮 SPF (1/10)' if zh else 'Clean Workspace SPF (1/10)'}</button>
            <button type="button" class="dhc-chip" data-spfi-sample="over10">🛑 {'11 项超限 PermError 示例' if zh else '11-Lookup PermError Sample'}</button>
            <button type="button" class="dhc-chip" data-spfi-sample="risky">⚠️ {'双记录冲突 + ptr + +all' if zh else 'Dual v=spf1 + ptr + +all'}</button>
          </div>

          <div>
            <label for="spfiTxtInput" style="display:block;font-size:13.5px;font-weight:600;margin-bottom:6px">{'离线模式：粘贴 SPF TXT 记录（支持多行检测双 v=spf1 冲突）' if zh else 'Offline Mode: Paste SPF TXT Record (multi-line supported to test collisions)'}</label>
            <textarea id="spfiTxtInput" class="dhc-input" rows="3" spellcheck="false" style="width:100%;font-family:monospace;font-size:13.5px">v=spf1 ip4:192.0.2.10/29 include:_spf.google.com ~all</textarea>
            <div style="margin-top:10px;display:flex;gap:10px;align-items:center;flex-wrap:wrap">
              <button type="button" id="spfiOfflineBtn" class="btn btn-secondary btn-sm">🔍 {'离线解析当前 TXT' if zh else 'Analyze Pasted TXT Offline'}</button>
              <span id="spfiStatus" role="status" style="font-size:13px;color:var(--accent)"></span>
            </div>
          </div>

          <p id="spfiSummary" style="margin:16px 0 10px;font-weight:700;font-size:14.5px;color:var(--ink)"></p>

          <div class="dhc-table-wrap" tabindex="0" role="region" aria-label="{'SPF 机制与查询次数拆解表' if zh else 'SPF mechanisms and lookup breakdown'}">
            <table class="dhc-table">
              <thead>
                <tr>
                  <th scope="col">{'机制 / 域名节点' if zh else 'Mechanism / Node'}</th>
                  <th scope="col">{'类型' if zh else 'Type'}</th>
                  <th scope="col">{'目标 / TXT 值' if zh else 'Target / TXT Value'}</th>
                  <th scope="col">{'DNS 查询占用' if zh else 'Lookup Cost'}</th>
                </tr>
              </thead>
              <tbody id="spfiTableBody"></tbody>
            </table>
          </div>

          <div class="card" style="margin-top:14px;padding:16px">
            <h3 style="margin:0 0 8px;font-size:16px">{'RFC 7208 合规与修复建议' if zh else 'RFC 7208 Remediation & Flattening Guidance'}</h3>
            <ul id="spfiAdviceList" style="margin:0;padding-left:18px;font-size:14px"></ul>
          </div>
        </div>

        <figure style="margin:28px 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 780 132" width="780" height="132" style="display:block;width:100%;height:auto" role="img" aria-label="{'企业主域名与子域名分离避免 SPF 10 次查询超限架构图' if zh else 'Root domain vs subdomain stream isolation architecture avoiding SPF 10-lookup PermError'}">
            <rect x="12" y="16" width="236" height="98" rx="10" fill="#fef2f2" stroke="#dc2626" stroke-width="1.5"/>
            <text x="130" y="44" text-anchor="middle" font-size="12" font-weight="700" fill="#b91c1c">Bloated Root SPF (&gt;10)</text>
            <text x="130" y="68" text-anchor="middle" font-size="11" fill="#0f172a">6 SaaS includes stacked</text>
            <text x="130" y="88" text-anchor="middle" font-size="11" fill="#b91c1c">Result: RFC 7208 PermError</text>
            <rect x="272" y="16" width="236" height="98" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="390" y="44" text-anchor="middle" font-size="12" font-weight="700" fill="#047857">Root: company.com (2-4/10)</text>
            <text x="390" y="68" text-anchor="middle" font-size="11" fill="#0f172a">Primary corporate MX/SMTP</text>
            <text x="390" y="88" text-anchor="middle" font-size="11" fill="#475569">ip4/ip6 = 0 extra lookups</text>
            <rect x="532" y="16" width="236" height="98" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="650" y="44" text-anchor="middle" font-size="12" font-weight="700" fill="#1d4ed8">Sub: notify.company.com</text>
            <text x="650" y="68" text-anchor="middle" font-size="11" fill="#0f172a">Dedicated 10-lookup budget</text>
            <text x="650" y="88" text-anchor="middle" font-size="11" fill="#475569">Protects root domain mail</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1：在根域名上只保留主力企业邮箱，将第三方通知/CRM 发件流隔离至独立子域名，每条路径各自拥有独立的 10 次查询预算 [1]。' if zh else 'Figure 1: Keeping root SPF lean for primary corporate mailboxes while moving secondary mail streams to dedicated subdomains with independent 10-lookup budgets [1].'}</figcaption>
        </figure>

        <div class="card" style="margin-bottom:24px">
          <h2>{'RFC 7208 SPF 机制查询计费与风险对照表' if zh else 'RFC 7208 SPF Mechanism Lookup Accounting Matrix'}</h2>
          <div class="table-scroll" role="region" tabindex="0" aria-label="{'SPF 机制查询消耗对照表' if zh else 'SPF mechanism lookup cost matrix'}">
            <table>
              <caption>{'各 SPF 语法项对 10 次上限的消耗及工程替换方案 [1]' if zh else 'DNS Query Consumption and Safe Alternatives Under RFC 7208 Section 4.6.4 [1]'}</caption>
              <thead>
                <tr>
                  <th scope="col">{'语法项' if zh else 'Mechanism / Modifier'}</th>
                  <th scope="col">{'计入 10 次上限' if zh else 'Counts Toward 10 Cap'}</th>
                  <th scope="col">{'主要隐患' if zh else 'Common Pitfall'}</th>
                  <th scope="col">{'推荐处理动作' if zh else 'Recommended Action'}</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row"><code>include:</code> / <code>redirect=</code></th>
                  <td>{'是（+1 加全部嵌套）' if zh else 'Yes (+1 plus nested tree)'}</td>
                  <td>{'单个第三方服务可暗含 3-4 层查询' if zh else 'One ESP include may trigger 3-4 nested lookups'}</td>
                  <td>{'清理已停用平台，按子域名分流' if zh else 'Prune retired ESPs; isolate streams on subdomains'}</td>
                </tr>
                <tr>
                  <th scope="row"><code>a</code> / <code>mx</code> / <code>exists</code></th>
                  <td>{'是（每项 +1）' if zh else 'Yes (+1 each)'}</td>
                  <td>{'冗余写出已被 include 覆盖的主机' if zh else 'Redundant when MX IPs are already in ESP include'}</td>
                  <td>{'固定网关优先改写为 ip4/ip6' if zh else 'Replace static gateway hosts with ip4/ip6'}</td>
                </tr>
                <tr>
                  <th scope="row"><code>ptr</code> (<a href="https://www.rfc-editor.org/rfc/rfc7208#section-5.5" target="_blank" rel="noopener">RFC 7208 §5.5</a>)</th>
                  <td>{'是（已废弃）' if zh else 'Yes (Deprecated)'}</td>
                  <td>{'反向解析慢且易触发超时 TempError' if zh else 'Slow reverse DNS lookups cause TempError'}</td>
                  <td>{'从 TXT 记录中彻底移除 ptr' if zh else 'Remove ptr and authorize explicit IP blocks'}</td>
                </tr>
                <tr>
                  <th scope="row"><code>ip4:</code> / <code>ip6:</code> / <code>-all</code> / <code>~all</code></th>
                  <td>{'否（0 次查询）' if zh else 'No (0 DNS lookups)'}</td>
                  <td>{'误写 +all 导致全网伪造放行' if zh else 'Accidental +all authorizes global spoofing'}</td>
                  <td>{'自有固定出口用 ip4/ip6，末尾用 ~all 或 -all' if zh else 'Use ip4/ip6 for owned static IPs; end with ~all or -all'}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p style="margin:12px 0 0;font-size:13.5px;color:var(--muted)">{'参考规范与延伸工具：[1] ' if zh else 'Standards & related tools: [1] '}<a href="https://www.rfc-editor.org/rfc/rfc7208#section-4.6.4" target="_blank" rel="noopener">IETF RFC 7208 §4.6.4</a> · <a href="{pfx}/docs/spf-10-dns-lookup-limit-rfc-8058-one-click-unsubscribe-guide">{'SPF 10 次上限与一键退订实操手册' if zh else 'SPF 10-Lookup & RFC 8058 Setup Guide'}</a> · <a href="{pfx}/tools/spf-dmarc-record-generator">{'SPF & DMARC 记录生成器' if zh else 'SPF & DMARC Record Generator'}</a> · <a href="{pfx}/tools/dmarc-rua-aggregate-xml-reader">{'本地浏览器 DMARC XML 报告解析器' if zh else 'Local DMARC RUA XML Reader'}</a>。</p>
        </div>

        {req_form}
        {_cta_card(pfx, zh)}
        {_faq_section(faqs, zh)}
      </div>
    </section>"""
    return title, desc, body, _tool_schemas(site_url, pfx, slug, h1, desc, faqs, zh, lastmod_token)


# ---------------------------------------------------------------------------
# Tool 4: /tools/dmarc-rua-aggregate-xml-reader
# ---------------------------------------------------------------------------
def build_dmarc_rua_reader_page(
    zh: bool, site_url: str, bundle_href: str, req_form: str, lastmod_token: str, bname: str
) -> tuple[str, str, str, list[dict]]:
    pfx = "/zh" if zh else ""
    slug = "dmarc-rua-aggregate-xml-reader"
    title = (
        f"本地浏览器 DMARC RUA 聚合 XML 报告解析器 | {bname}"
        if zh
        else f"Local Browser DMARC XML Aggregate Report Viewer | {bname}"
    )
    desc = (
        "免费本地浏览器 DMARC RUA 聚合 XML 报告查看器：使用 DOMParser 在本地内存解析发件 IP、邮件量、SPF/DKIM 对齐状态与隔离策略，无需上传文件至服务器。"
        if zh
        else "Open and inspect DMARC RUA aggregate XML reports in local browser memory with zero server upload. Sort source IPs, DKIM/SPF alignment, and dispositions."
    )
    h1 = (
        "本地浏览器 DMARC RUA 聚合 XML 报告解析与对齐查看器"
        if zh
        else "Local Browser DMARC XML Aggregate Report Viewer (Zero Server Upload)"
    )
    faqs = (
        [
            (
                "上传或粘贴的 DMARC RUA .xml 文件会发送到远程服务器吗？",
                "不会。本页面仅通过浏览器原生的 FileReader 与 DOMParser 接口在您当前标签页的本地内存中解析 XML 节点，不会向任何后台服务器发起文件上传请求。",
            ),
            (
                "为什么 auth_results 里显示 SPF 或 DKIM 为 pass，但上方 policy_evaluated 却是 fail？",
                "这是外贸企业最常见的“标识符未对齐（Identifier Misalignment）”。底层 SPF 或 DKIM 虽然通过了第三方代发平台的域名验证，但该域名与收件人看到的 From 发件人主域名不一致，因此无法通过 DMARC 对齐检查。",
            ),
            (
                "什么时候可以把 DMARC 策略从 p=none 升级到 p=quarantine 或 p=reject？",
                "建议先在 p=none 监控模式下连续复核至少 2 至 4 周的 RUA 聚合报告，确认企业主力邮箱、CRM、ERP 账单和官网表单的所有合法发件 IP 均已稳定通过 DKIM 或 SPF 对齐后，再逐步收紧策略。",
            ),
            (
                "收到 gzip (.xml.gz) 或 .zip 压缩的邮件附件该怎么打开？",
                "收件服务器发送的 RUA 附件通常为 .gz 或 .zip 压缩包。请先在本机双击解压得到原始 .xml 文件，再在本页点击选择文件或粘贴 XML 文本即可即时读取表格。",
            ),
        ]
        if zh
        else [
            (
                "Does this DMARC XML viewer upload my RUA report file to an external server?",
                "No. The file input uses the browser FileReader API and window.DOMParser strictly inside local tab memory. Zero XML bytes are uploaded over the network.",
            ),
            (
                "Why can auth_results show pass while policy_evaluated shows fail in a DMARC record?",
                "DMARC requires identifier alignment (RFC 7489 / RFC 9989). Even if raw SPF or DKIM passes for a third-party mail service domain, policy_evaluated fails whenever that authenticated domain does not match the visible Header-From organizational domain.",
            ),
            (
                "When is it safe to move a B2B domain from p=none to p=quarantine or p=reject?",
                "Audit RUA XML reports under p=none for at least two to four weeks first. Only tighten policy after confirming every legitimate corporate mailbox, transactional billing service, and web form passes aligned DKIM or aligned SPF.",
            ),
            (
                "How do I inspect a .xml.gz or .zip DMARC attachment from Google or Microsoft?",
                "Extract the .gz or .zip archive locally on macOS or Windows to reveal the plain .xml file, then select it in the file picker below or click Load Sample RUA XML Report to test immediately.",
            ),
        ]
    )

    body = f"""
    <!-- kb:BN-F-0041 BN-F-0046 -->
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/tools">{'免费工具' if zh else 'Free Tools'}</a> / {'DMARC RUA XML 本地解析' if zh else 'DMARC RUA XML Reader'}</p>
        {_switcher(pfx, slug, zh)}
        <div class="section-head" style="text-align:left;max-width:900px;margin:0 0 24px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'本地浏览器内存 DOMParser 解析 · 作者：Hugo He · 更新于 ' if zh else 'In-Memory Browser DOMParser · By Hugo He · Updated '}{lastmod_token}</div>
          <h1 style="font-size:clamp(28px,4.2vw,44px);line-height:1.14;margin:0 0 14px">{escape(h1)}</h1>
          <div class="quick-answer" style="margin-top:12px">
            <strong>{'快速结论 (Quick Answer)' if zh else 'Quick Answer'}</strong>
            <p style="margin:4px 0 0">{'Google、Microsoft 与 Yahoo 每天发回的 DMARC RUA 聚合 XML 报告记录了所有以您企业域名名义发信的源 IP、封数及 SPF/DKIM 对齐结果 [1]。本工具利用浏览器原生 DOMParser 在本地内存中将冗长的 XML 标签转换为可排序合规表格，无需将包含企业邮件基础设施 IP 的报告上传至外部服务器。' if zh else 'A local browser DMARC XML aggregate report viewer parses RFC 7489 and RFC 9989 RUA .xml files directly inside browser memory using DOMParser with zero server upload [1]. Inspect report_metadata, policy_published, source IPs, message counts, dispositions, and aligned DKIM/SPF results in a sortable table.'}</p>
          </div>
        </div>

        <div class="dhc-shell" id="bnDmarcRuaReader" data-zh="{'1' if zh else '0'}">
          <script type="module" src="{escape(bundle_href)}"></script>
          <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:12px">
            <button type="button" id="ruaSampleBtn" class="btn btn-primary btn-sm">🧪 {'一键加载示例 RUA XML 报告' if zh else 'Load Sample RUA XML Report'}</button>
            <label for="ruaFileInput" class="btn btn-secondary btn-sm" style="cursor:pointer;margin:0">📂 {'打开本地 .xml 文件' if zh else 'Open Local .xml File'}
              <input id="ruaFileInput" type="file" accept=".xml,text/xml,application/xml" style="display:none">
            </label>
            <button type="button" id="ruaParseBtn" class="btn btn-secondary btn-sm">⚡ {'解析下方 XML' if zh else 'Parse XML Text'}</button>
            <button type="button" id="ruaClearBtn" class="btn btn-secondary btn-sm">🧹 {'清空内存' if zh else 'Clear Memory'}</button>
            <label for="ruaSortSelect" style="font-size:13px;font-weight:600;margin-left:auto">{'排序方式：' if zh else 'Sort rows by: '}
              <select id="ruaSortSelect" style="padding:6px 10px;border-radius:8px;border:1px solid var(--border)">
                <option value="count">{'按发信封数（降序）' if zh else 'Message Count (High to Low)'}</option>
                <option value="alignment">{'按对齐状态' if zh else 'DMARC Alignment Status'}</option>
                <option value="disposition">{'按处置结果 (Disposition)' if zh else 'Policy Disposition'}</option>
                <option value="sourceIp">{'按发件源 IP' if zh else 'Source IP Address'}</option>
              </select>
            </label>
          </div>

          <label for="ruaXmlInput" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'DMARC RUA XML 原文（仅在当前浏览器标签页内存中读取）' if zh else 'DMARC RUA XML Content (processed strictly in local browser memory)'}</label>
          <textarea id="ruaXmlInput" class="dhc-input" rows="5" spellcheck="false" style="width:100%;font-family:monospace;font-size:12.5px"></textarea>

          <p id="ruaStatus" role="status" style="margin:10px 0 0;font-size:13.5px;color:#b91c1c"></p>
          <div id="ruaMetaSummary" style="margin:14px 0;padding:12px 14px;border-radius:10px;background:rgba(14,165,233,0.08);border:1px solid rgba(14,165,233,0.25);font-size:13.5px;font-weight:600;color:var(--ink)"></div>

          <div class="dhc-table-wrap" tabindex="0" role="region" aria-label="{'DMARC RUA 源 IP 对齐明细表' if zh else 'DMARC RUA source IP compliance table'}">
            <table class="dhc-table">
              <thead>
                <tr>
                  <th scope="col">{'发件源 IP' if zh else 'Source IP'}</th>
                  <th scope="col">{'邮件数' if zh else 'Count'}</th>
                  <th scope="col">{'网关处置' if zh else 'Disposition'}</th>
                  <th scope="col">{'DKIM 对齐' if zh else 'DKIM Aligned'}</th>
                  <th scope="col">{'SPF 对齐' if zh else 'SPF Aligned'}</th>
                  <th scope="col">{'合规诊断与修复动作' if zh else 'Compliance Diagnosis & Remediation'}</th>
                </tr>
              </thead>
              <tbody id="ruaTableBody"></tbody>
            </table>
          </div>
        </div>

        <figure style="margin:28px 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 780 128" width="780" height="128" style="display:block;width:100%;height:auto" role="img" aria-label="{'浏览器本地解析 DMARC RUA XML 报告流程图' if zh else 'Local browser DOMParser DMARC RUA XML inspection pipeline'}">
            <rect x="12" y="16" width="236" height="94" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="130" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#1d4ed8">1. Local FileReader</text>
            <text x="130" y="68" text-anchor="middle" font-size="11" fill="#0f172a">Read .xml in tab RAM</text>
            <text x="130" y="88" text-anchor="middle" font-size="11" fill="#475569">Zero server file transfer</text>
            <rect x="272" y="16" width="236" height="94" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="390" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#047857">2. Alignment Audit</text>
            <text x="390" y="68" text-anchor="middle" font-size="11" fill="#0f172a">Header-From vs d= / MailFrom</text>
            <text x="390" y="88" text-anchor="middle" font-size="11" fill="#475569">Spot shadow third-party IPs</text>
            <rect x="532" y="16" width="236" height="94" rx="10" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
            <text x="650" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#b45309">3. Safe Policy Upgrade</text>
            <text x="650" y="68" text-anchor="middle" font-size="11" fill="#0f172a">p=none -&gt; quarantine -&gt; reject</text>
            <text x="650" y="88" text-anchor="middle" font-size="11" fill="#475569">Protect corporate brand domain</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1：在浏览器本地内存中读取 RUA XML 报告，分离已对齐的自有企业邮流量与未对齐的第三方影子发件源 [1]。' if zh else 'Figure 1: Parsing RUA XML reports in browser RAM to separate aligned corporate mail from misaligned third-party senders before enforcing p=reject [1].'}</figcaption>
        </figure>

        <div class="card" style="margin-bottom:24px">
          <h2>{'DMARC RUA XML 核心节点与修复动作速查表' if zh else 'DMARC RUA XML Schema Fields & Alignment Matrix'}</h2>
          <div class="table-scroll" role="region" tabindex="0" aria-label="{'DMARC XML 字段解读表' if zh else 'DMARC RUA XML tag interpretation table'}">
            <table>
              <caption>{'RFC 7489 / RFC 9989 聚合报告核心标签解读 [1]' if zh else 'Interpreting Key Tags in RFC 7489 and RFC 9989 Aggregate Reports [1]'}</caption>
              <thead>
                <tr>
                  <th scope="col">{'XML 节点路径' if zh else 'XML Element'}</th>
                  <th scope="col">{'典型返回值' if zh else 'Example Values'}</th>
                  <th scope="col">{'工程含义' if zh else 'Technical Meaning'}</th>
                  <th scope="col">{'异常时的修复动作' if zh else 'Remediation Step'}</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row"><code>policy_evaluated/disposition</code></th>
                  <td><code>none</code> / <code>quarantine</code> / <code>reject</code></td>
                  <td>{'收件方按您发布的 DMARC 策略执行的处置' if zh else 'Action applied by receiver under your published policy'}</td>
                  <td>{'排查被 quarantine/reject 的合法业务 IP' if zh else 'Fix DKIM/SPF on legitimate IPs hitting quarantine'}</td>
                </tr>
                <tr>
                  <th scope="row"><code>policy_evaluated/dkim</code></th>
                  <td><code>pass</code> / <code>fail</code></td>
                  <td>{'DKIM 签名有效且 d= 域名与 From 对齐' if zh else 'Valid DKIM signature AND d= aligns with Header-From'}</td>
                  <td>{'在代发平台绑定自有域名自定义 DKIM 选择器' if zh else 'Configure custom DKIM domain on your mail platform'}</td>
                </tr>
                <tr>
                  <th scope="row"><code>policy_evaluated/spf</code></th>
                  <td><code>pass</code> / <code>fail</code></td>
                  <td>{'SPF 通过且信封退信域与 From 对齐' if zh else 'SPF passes AND Return-Path aligns with Header-From'}</td>
                  <td>{'配置自定义 Return-Path 子域名并通过 CNAME 验证' if zh else 'Set a custom Return-Path bounce subdomain'}</td>
                </tr>
                <tr>
                  <th scope="row"><code>policy_published/adkim, aspf</code></th>
                  <td><code>r</code> (relaxed) / <code>s</code> (strict)</td>
                  <td>{'r 允许子域名对齐，s 要求完全同名匹配' if zh else 'r allows organizational subdomains; s requires exact match'}</td>
                  <td>{'有子域名发信流时优先使用默认 r 宽松对齐' if zh else 'Keep relaxed (r) alignment when subdomains send mail'}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p style="margin:12px 0 0;font-size:13.5px;color:var(--muted)">{'协议标准与延伸工具：[1] ' if zh else 'Protocol standards & tools: [1] '}<a href="https://www.rfc-editor.org/rfc/rfc7489" target="_blank" rel="noopener">IETF RFC 7489</a> · <a href="https://www.rfc-editor.org/rfc/rfc9989.html" target="_blank" rel="noopener">IETF RFC 9989</a> · <a href="{pfx}/tools/spf-lookup-flattening-inspector">{'SPF 10 次 DNS 查询树检测器' if zh else 'SPF 10-Lookup Tree Inspector'}</a> · <a href="{pfx}/tools/domain-health-checker">{'发件域 DNS 实时体检' if zh else 'Domain DNS Health Checker'}</a> · <a href="{pfx}/docs/google-postmaster-tools-v2-compliance-dashboard-guide">{'Google Postmaster Tools v2 合规看板解读' if zh else 'Google Postmaster Tools v2 Compliance Guide'}</a>。</p>
        </div>

        {req_form}
        {_cta_card(pfx, zh)}
        {_faq_section(faqs, zh)}
      </div>
    </section>"""
    return title, desc, body, _tool_schemas(site_url, pfx, slug, h1, desc, faqs, zh, lastmod_token)


# ---------------------------------------------------------------------------
# Tool 5: /tools/icp-incoterms-landed-margin-calculator
# ---------------------------------------------------------------------------
def build_incoterms_ddp_page(
    zh: bool, site_url: str, bundle_href: str, req_form: str, lastmod_token: str, bname: str
) -> tuple[str, str, str, list[dict]]:
    pfx = "/zh" if zh else ""
    slug = "icp-incoterms-landed-margin-calculator"
    title = (
        f"外贸出口 EXW FOB CIF DDP 毛利与业务提成计算器 | {bname}"
        if zh
        else f"B2B Export EXW FOB CIF DDP Margin Calculator | {bname}"
    )
    desc = (
        "免费外贸出口 EXW、FOB、CIF 与 DDP 到岸报价毛利计算器：输入出厂成本、起运港杂、海空运费、目的国关税与业务提成比例，在浏览器本地核算单价与工厂净利。"
        if zh
        else "Calculate B2B export EXW, FOB, CIF, and DDP unit quotes, customs duties, sales rep commissions, and net factory profit in your browser before quoting."
    )
    h1 = (
        "B2B 外贸出口 EXW / FOB / CIF / DDP 到岸毛利与业务提成计算器"
        if zh
        else "B2B Export EXW, FOB, CIF & DDP Landed Margin and Commission Calculator"
    )
    faqs = (
        [
            (
                "为什么业务员销售提成应按 FOB（或 EXW）金额计提，而不按 DDP 总额计提？",
                "CIF 与 DDP 报价中包含大量代收代付的国际海空运费、海运保费、目的国进口关税与清关拖车费。如果直接按 DDP 发票总额计提业务佣金，工厂会把代垫的运费和税款也算进佣金基数，导致真实净利率被严重侵蚀。",
            ),
            (
                "DDP 报价中的目的国进口关税在实务中按什么基数估算？",
                "欧盟及多数采用 CIF 完税价格（Customs Value）的国家通常按“货值 + 国际主运费 + 保险费（即 CIF 价）”乘以对应 HS 编码关税税率核征关税，进口增值税（VAT/GST）与清关代理费还需按目的国税法单独核实。",
            ),
            (
                "对外复制报价阶梯时，会把工厂出厂成本和业务员提成发给客户吗？",
                "不会。点击“复制客户报价阶梯摘要”仅导出订单数量以及 EXW、FOB、CIF、DDP 四档单价与总价，工厂底价、目标毛利率与内部提成仅留在您当前浏览器界面供内部核价。",
            ),
            (
                "什么时候外贸工厂不应盲目承诺 DDP 条款？",
                "在 Incoterms 2020 下，DDP 要求卖方承担目的国进口清关主体资格、关税波动与内陆派送风险。若卖方在目的国没有合规进口商登记（IOR）或货代无法提供包清关书面确认，优先改报 DAP 或 CIF 以锁定风险边界。",
            ),
        ]
        if zh
        else [
            (
                "Why does this calculator base sales rep commission on FOB value rather than DDP invoice total?",
                "CIF and DDP totals include pass-through ocean or air freight, marine cargo insurance, destination import duties, and local drayage. Paying sales commission on pass-through freight and customs taxes erodes net factory profit, so export desks benchmark commission on FOB or EXW revenue.",
            ),
            (
                "How is destination customs duty estimated in the CIF to DDP step?",
                "Many customs authorities assess ad-valorem import duty against the CIF landed customs value (goods + origin handling + main carriage + insurance). Always verify the exact HS tariff schedule, anti-dumping duties, and import VAT/GST handling with a licensed customs broker before issuing a binding DDP offer.",
            ),
            (
                "Does copying the buyer quote ladder expose my internal factory cost or commission rate?",
                "No. The buyer summary copies only the quantity and the EXW, FOB, CIF, and DDP unit and total quotes. Internal factory cost, target gross margin, and rep commission remain private inside your browser tab.",
            ),
            (
                "When should an export manufacturer decline DDP and offer CIF or DAP instead?",
                "Under Incoterms 2020, DDP places import customs clearance, tariff changes, and importer-of-record obligations on the seller. If your forwarder or entity cannot legally clear customs in the buyer's jurisdiction, quote CIF or DAP and state the named destination point clearly.",
            ),
        ]
    )

    body = f"""
    <!-- kb:BN-F-0001 BN-F-0253 BN-F-0254 -->
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/tools">{'免费工具' if zh else 'Free Tools'}</a> / {'EXW-DDP 到岸毛利与提成计算器' if zh else 'EXW-DDP Margin & Commission Calculator'}</p>
        {_switcher(pfx, slug, zh)}
        <div class="section-head" style="text-align:left;max-width:900px;margin:0 0 24px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'Incoterms 2020 全阶梯本地核价 · 作者：Hugo He · 更新于 ' if zh else 'Incoterms 2020 Landed Margin Model · By Hugo He · Updated '}{lastmod_token}</div>
          <h1 style="font-size:clamp(28px,4.2vw,44px);line-height:1.14;margin:0 0 14px">{escape(h1)}</h1>
          <div class="quick-answer" style="margin-top:12px">
            <strong>{'快速结论 (Quick Answer)' if zh else 'Quick Answer'}</strong>
            <p style="margin:4px 0 0">{'核算外贸出口 EXW、FOB、CIF 与 DDP 四档阶梯报价时，应在出厂成本上按目标毛利率确立 EXW 基价，依次叠加起运港报关港杂（FOB）、国际主运费与海运保费（CIF）、目的国关税与清关派送费（DDP），并将业务员佣金锁定在不含代垫运税的 FOB 货值上以保护工厂真实净利 [1]。' if zh else 'A B2B export EXW FOB CIF DDP margin and commission calculator builds a four-tier Incoterms 2020 quote ladder from unit factory cost and target gross margin, adds origin port handling, main freight, insurance, customs duty, and destination drayage, and deducts sales commission on FOB value to reveal net factory profit [1].'}</p>
          </div>
        </div>

        <div class="dhc-shell" id="bnIncotermsDdpCalc" data-zh="{'1' if zh else '0'}">
          <script type="module" src="{escape(bundle_href)}"></script>
          <div class="dhc-presets" style="margin-bottom:14px">
            <span>{'一键载入工业出口品类示例：' if zh else 'Load industrial RFQ preset:'}</span>
            <button type="button" class="dhc-chip" data-ddp-preset="cnc">{'CNC 铝合金壳体 (1,000 件)' if zh else 'CNC Machined Housing (1,000 pcs)'}</button>
            <button type="button" class="dhc-chip" data-ddp-preset="led">{'商业工程 LED 灯具 (500 件)' if zh else 'Commercial LED Luminaire (500 pcs)'}</button>
            <button type="button" class="dhc-chip" data-ddp-preset="solar">{'光伏支架五金件 (5,000 件)' if zh else 'Solar Mounting Brackets (5,000 pcs)'}</button>
          </div>

          <div class="dhc-calc-controls">
            <div class="dhc-field">
              <label for="ddpUnitCost">{'单件出厂成本 (USD/件)' if zh else 'Unit Factory Cost (USD)'}</label>
              <input id="ddpUnitCost" type="number" min="0.01" max="1000000" step="0.1" value="18.5">
            </div>
            <div class="dhc-field">
              <label for="ddpQty">{'订单数量 (件)' if zh else 'Order Quantity (pcs)'}</label>
              <input id="ddpQty" type="number" min="1" max="10000000" step="50" value="1000">
            </div>
            <div class="dhc-field">
              <label for="ddpTargetMargin">{'目标毛利率 (%)' if zh else 'Target Gross Margin (%)'}</label>
              <input id="ddpTargetMargin" type="number" min="0" max="85" step="0.5" value="26">
            </div>
            <div class="dhc-field">
              <label for="ddpOrigin">{'起运港拖车报关港杂整单 (USD)' if zh else 'Origin Port & Clearance (USD)'}</label>
              <input id="ddpOrigin" type="number" min="0" max="1000000" step="10" value="420">
            </div>
            <div class="dhc-field">
              <label for="ddpFreight">{'国际海运/空运主运费 (USD)' if zh else 'Main Ocean/Air Freight (USD)'}</label>
              <input id="ddpFreight" type="number" min="0" max="2000000" step="25" value="1180">
            </div>
            <div class="dhc-field">
              <label for="ddpInsurance">{'货运保险费整单 (USD)' if zh else 'Cargo Insurance (USD)'}</label>
              <input id="ddpInsurance" type="number" min="0" max="500000" step="5" value="65">
            </div>
            <div class="dhc-field">
              <label for="ddpDutyPct">{'目的国预估关税税率 (%)' if zh else 'Destination Customs Duty (%)'}</label>
              <input id="ddpDutyPct" type="number" min="0" max="80" step="0.1" value="3.7">
            </div>
            <div class="dhc-field">
              <label for="ddpDestDrayage">{'目的港清关与内陆派送 (USD)' if zh else 'Dest. Brokerage & Drayage (USD)'}</label>
              <input id="ddpDestDrayage" type="number" min="0" max="1000000" step="20" value="480">
            </div>
            <div class="dhc-field">
              <label for="ddpCommissionPct">{'业务员提成比例 (按 FOB %)' if zh else 'Sales Rep Commission (% of FOB)'}</label>
              <input id="ddpCommissionPct" type="number" min="0" max="40" step="0.5" value="3">
            </div>
          </div>

          <div class="card" style="margin:16px 0;padding:14px 16px;border:1.5px solid rgba(10,123,104,0.35);background:rgba(16,185,129,0.05)">
            <strong id="ddpProfitBanner" style="display:block;font-size:15px;color:var(--ink)"></strong>
          </div>

          <div class="dhc-table-wrap" tabindex="0" role="region" aria-label="{'EXW FOB CIF DDP 四档报价明细表' if zh else 'EXW FOB CIF DDP quote ladder table'}">
            <table class="dhc-table">
              <thead>
                <tr>
                  <th scope="col">{'贸易术语' if zh else 'Incoterm'}</th>
                  <th scope="col">{'单价 (USD/pc)' if zh else 'Unit Quote (USD)'}</th>
                  <th scope="col">{'整单总价 (USD)' if zh else 'Order Total (USD)'}</th>
                  <th scope="col">{'费用覆盖边界' if zh else 'Included Cost Scope'}</th>
                </tr>
              </thead>
              <tbody id="ddpTableBody"></tbody>
            </table>
          </div>

          <div style="margin-top:14px;display:flex;gap:10px;flex-wrap:wrap;align-items:center">
            <button type="button" id="ddpCopyBtn" class="btn btn-primary btn-sm">📋 {'复制客户报价阶梯摘要（隐藏底价）' if zh else 'Copy Buyer Quote Ladder (Hides Cost)'}</button>
            <a class="btn btn-secondary btn-sm" href="{pfx}/tools/container-cbm-load-calculator">📦 {'核算集装箱 CBM 与拼整柜 →' if zh else 'Check Container CBM & LCL/FCL →'}</a>
            <span id="ddpCopyStatus" role="status" style="font-size:13px;color:var(--accent)"></span>
          </div>
        </div>

        <figure style="margin:28px 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 780 128" width="780" height="128" style="display:block;width:100%;height:auto" role="img" aria-label="{'EXW 到 DDP 四级成本累加与利润提成拆解流程图' if zh else 'EXW to DDP four-stage landed cost waterfall and factory profit diagram'}">
            <rect x="12" y="16" width="176" height="94" rx="8" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="100" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#047857">1. EXW Factory Gate</text>
            <text x="100" y="68" text-anchor="middle" font-size="11" fill="#0f172a">Unit Cost / (1 - Margin)</text>
            <text x="100" y="88" text-anchor="middle" font-size="11" fill="#475569">Locks target gross profit</text>
            <rect x="206" y="16" width="176" height="94" rx="8" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="294" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#1d4ed8">2. FOB Shipment Port</text>
            <text x="294" y="68" text-anchor="middle" font-size="11" fill="#0f172a">EXW + Origin Handling</text>
            <text x="294" y="88" text-anchor="middle" font-size="11" fill="#475569">Commission benchmark</text>
            <rect x="400" y="16" width="176" height="94" rx="8" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
            <text x="488" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#b45309">3. CIF Named Port</text>
            <text x="488" y="68" text-anchor="middle" font-size="11" fill="#0f172a">FOB + Freight + Cover</text>
            <text x="488" y="88" text-anchor="middle" font-size="11" fill="#475569">Customs valuation base</text>
            <rect x="594" y="16" width="174" height="94" rx="8" fill="#f8fafc" stroke="#475569" stroke-width="1.5"/>
            <text x="681" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">4. DDP Buyer Door</text>
            <text x="681" y="68" text-anchor="middle" font-size="11" fill="#0f172a">CIF + Duty + Drayage</text>
            <text x="681" y="88" text-anchor="middle" font-size="11" fill="#475569">Verify IOR &amp; VAT rules</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1：从 EXW 出厂价到 DDP 完税交货价的四阶成本瀑布流，确保运费与关税代垫不稀释工厂净利 [1]。' if zh else 'Figure 1: Four-stage cost waterfall from EXW factory gate to DDP buyer door, keeping pass-through freight and tariffs separate from factory margin [1].'}</figcaption>
        </figure>

        <div class="card" style="margin-bottom:24px">
          <h2>{'算例：1,000 件工业组件从 EXW 到 DDP 的净利复算' if zh else 'Worked example: Reconciling Net Factory Profit on a 1,000-Unit DDP Quote'}</h2>
          <p>{'以下为说明计算顺序的固定算例：假设单件出厂成本 $15.00，数量 1,000 件（总成本 $15,000），目标毛利率 25%，则 EXW 单价为 $15.00 / (1 - 0.25) = $20.00，EXW 总额 $20,000（提成前毛利 $5,000）。加上起运港报关港杂 $500 得 FOB 总额 $20,500（单价 $20.50）；加上主运费 $1,200 与保费 $80 得 CIF 总额 $21,780（单价 $21.78）；按 CIF 价计 5% 目的国关税（$1,089）并加目的港清关派送 $420 得 DDP 总额 $23,289（单价 $23.2890）。若业务提成按 FOB 的 3% 计提（$20,500 × 3% = $615），工厂最终净利为 $5,000 - $615 = $4,385。' if zh else 'Consider an illustrative 1,000-unit order with $15.00 unit factory cost ($15,000 total cost) and a 25% target gross margin. EXW unit price is $15.00 / 0.75 = $20.00 ($20,000 total, $5,000 gross profit). Adding $500 origin handling yields FOB $20,500 ($20.50/unit). Adding $1,200 freight and $80 insurance yields CIF $21,780 ($21.78/unit). Applying 5% customs duty on CIF ($1,089) plus $420 local drayage yields DDP $23,289 ($23.2890/unit). Deducting a 3% sales commission on FOB ($615) leaves $4,385 in net factory profit.'}</p>
          <p style="margin:10px 0 0;font-size:13.5px;color:var(--muted)">{'参考标准与延伸指南：[1] ' if zh else 'References & companion playbooks: [1] '}<a href="https://iccwbo.org/business-solutions/incoterms-rules/incoterms-2020/" target="_blank" rel="noopener">ICC Incoterms 2020</a> · <a href="{pfx}/tools/export-quote-fob-cif-calculator">{'人民币汇率换算版 FOB/CIF 报价器' if zh else 'CNY-to-USD FOB/CIF Quote Calculator'}</a> · <a href="{pfx}/docs/handle-b2b-export-price-objections-without-discounting-guide">{'外贸客户嫌贵不降价谈判指南' if zh else 'Handle Export Price Objections Without Discounting'}</a> · <a href="{pfx}/solutions/industrial-machinery-oem-buyer-discovery">{'工业机械与 OEM 买家开发方案' if zh else 'Industrial Machinery OEM Buyer Discovery'}</a>。</p>
        </div>

        {req_form}
        {_cta_card(pfx, zh)}
        {_faq_section(faqs, zh)}
      </div>
    </section>"""
    return title, desc, body, _tool_schemas(site_url, pfx, slug, h1, desc, faqs, zh, lastmod_token)
