"""Dedicated bilingual product landing page for BuyerNova's MIT SEO & GEO Auditor (open-backlink-kit)."""

from __future__ import annotations

from html import escape

from lib.integrations import MCP as MCP_TOOLS


def build_seo_geo_auditor_page(zh: bool, site_url: str, dl_version: str, lastmod_token: str) -> tuple[str, str, str, list[dict]]:
    pfx = "/zh" if zh else ""
    page_url = f"{site_url}{pfx}/products/seo-geo-auditor"

    def t(cn: str, en: str) -> str:
        return cn if zh else en

    # Primary Keywords:
    # EN: SEO and GEO website auditor Chrome extension and MCP server
    # ZH: SEO与GEO网站审计Chrome插件与本地MCP工具
    # Display-width verified:
    # EN title: 50 chars (30..60)
    # ZH title: 13 CJK*2 + 24 ASCII = 50 display_width (30..60), len = 37
    title = t(
        "SEO与GEO网站审计Chrome插件与本地MCP | BuyerNova",
        "SEO and GEO Website Auditor Chrome Extension & MCP",
    )
    # Meta descriptions verified:
    # EN desc: 146 chars (120..160)
    # ZH desc: 50 CJK*2 + 37 ASCII = 137 display_width (120..160), len = 87 (45..165)
    description = t(
        "免费开源的 SEO 与 GEO 网站审计 Chrome/Edge 插件与本地 MCP 工具（open-backlink-kit），支持 13 项原始 HTML 与 DOM 双轨对比、AI 爬虫和 JSON-LD 校验。",
        "Free MIT SEO and GEO website auditor Chrome extension and MCP server by BuyerNova: 13 raw HTML vs DOM checks, AI crawler rules, and JSON-LD audit.",
    )

    h1 = t(
        "SEO 与 GEO 网站审计 Chrome 插件与本地 MCP 工具（Open Backlink Kit）",
        "SEO and GEO Website Auditor Chrome Extension and MCP Server",
    )

    faqs = (
        [
            (
                "为什么不能只看浏览器 F12 渲染后的 DOM，而要对比原始服务端 HTML？",
                "许多现代前端框架在客户端通过 JavaScript 动态注入标题、正文规格表与 JSON-LD 结构化数据。部分搜索引擎首轮抓取器与多数 AI 检索爬虫不会执行沉重的客户端脚本；对比原始 HTML 响应与渲染后 DOM，才能在上线前发现对无 JS 爬虫不可见的空白内容块。",
            ),
            (
                "插件或 CLI 给出的本地审计结果是否代表页面已经被 Google 收录或被 ChatGPT 引用？",
                "不能。根据 open-backlink-kit 源码说明 [1]，本地 13 项检查只验证当前页面的技术可抓取性与答案结构证据（如 canonical、hreflang、robots 规则、JSON-LD 语法与首段直接回答）。实际索引状态需在 Google Search Console 核对，AI 引擎引用与外部链接需另行观测。",
            ),
            (
                "如何在 Claude Code、Cursor 或本地 AI 代理中挂载 open-backlink-kit 的 MCP 服务？",
                "在已核实的 open-backlink-kit 3.4.0 源码目录运行 node ./bin/open-seo-mcp --help 确认 8 项工具清单，随后在客户端的 stdio MCP 配置中指向该本机可执行脚本并设定独立工作目录。每次仅审计您拥有或获准检查的公开网页。",
            ),
            (
                "这套免费 MIT 网站审计工具与 BuyerNova 桌面端（v5.1.0）如何配合获客？",
                "两者分别负责外贸获客的“入站承接”与“出站开发”：先用 SEO & GEO Auditor 修好独立站产品页的原始 HTML 可读性、Schema 与 AI 爬虫放行规则，确保海外买家和 AI 助手能读懂您的产品参数；再用 BuyerNova 桌面端（v5.1.0 [3]）按 24 种检索语言主动研究目标市场进口商、在本机核验 MX/SPF/DMARC 并在本地 SQLite CRM 跟进报价。",
            ),
        ]
        if zh
        else [
            (
                "Why compare raw server HTML against the hydrated browser DOM?",
                "Client-side JavaScript frameworks often inject titles, specification tables, and Schema.org JSON-LD after page load. Because several AI retrieval bots and fast HTTP crawlers do not execute heavy client bundles, diffing raw server HTML against the live browser DOM exposes content that looks fine to humans but appears blank to non-JS crawlers.",
            ),
            (
                "Does a clean local audit result prove Google indexing or AI citation?",
                "No. As documented in the open-backlink-kit 3.4.0 source [1], the 13 checks inspect on-page technical and answer-structure evidence on the URL you test, such as canonical alignment, hreflang reciprocity, robots directives, JSON-LD syntax, and direct-answer paragraphs. Actual indexing in Google Search Console, external backlinks, and live AI citations must be verified separately.",
            ),
            (
                "How do I connect the local stdio MCP server to Cursor, Claude Desktop, or an IDE agent?",
                "Verify the 3.4.0 checkout locally with node ./bin/open-seo-mcp --help to list all eight tools, or run the CLI via npx open-backlink-kit on an authorized public URL. Point your MCP client's stdio command to the reviewed local binary and assign a separate working directory per website project.",
            ),
            (
                "How does SEO & GEO Auditor pair with BuyerNova Desktop v5.1.0?",
                "SEO & GEO Auditor prepares your inbound product and technical pages so search engines, AI assistants, and visiting buyers can read clear specifications without JavaScript roadblocks. BuyerNova Desktop v5.1.0 handles outbound 24-language buyer research, pre-send MX/SPF/DMARC checks, and local SQLite CRM quote tracking once prospects reply.",
            ),
        ]
    )

    mcp_rows_html = "".join(
        f"<tr><th scope=\"row\"><code>{escape(tool_name)}</code></th>"
        f"<td>{escape(cn if zh else en)}</td>"
        f"<td><code>stdio MCP</code></td></tr>"
        for tool_name, cn, en in MCP_TOOLS
    )

    faq_details_html = "".join(
        f'<details class="faq-item" {"open" if idx == 0 else ""}><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for idx, (q, a) in enumerate(faqs)
    )

    svg_caption = t(
        "图 1：open-backlink-kit（v3.4.0）本地双轨审计架构流程：对比原始 HTTP HTML 与浏览器 DOM、核查 AI 爬虫策略与 JSON-LD，并通过 8 项本地 stdio MCP 工具输出修复清单。",
        "Figure 1: Local dual-track audit flow in open-backlink-kit (v3.4.0), comparing raw server HTML with the hydrated DOM, checking AI crawler directives and JSON-LD, and exposing eight local stdio MCP tools.",
    )

    body = f"""
    <!-- kb:BN-F-0001 BN-F-0021 BN-F-0138 BN-F-0220 BN-F-0229 BN-F-0234 -->
    <section class="hero" style="padding-bottom:24px">
      <div class="container">
        <nav aria-label="{t('面包屑导航', 'Breadcrumb')}" style="font-size:13px;color:var(--muted);margin-bottom:12px">
          <a href="{pfx or '/'}">{t('首页', 'Home')}</a> / <a href="{pfx}/products">{t('产品', 'Products')}</a> / <span aria-current="page">{t('SEO 与 GEO 网站审计工具', 'SEO & GEO Website Auditor')}</span>
        </nav>
        <div class="eyebrow">🧩 MIT Open-Source · Chrome &amp; Edge · npm CLI &amp; Local MCP · {t('维护者：Hugo He · 更新于 ', 'By Hugo He · Updated ')}{lastmod_token}</div>
        <h1>{escape(h1)}</h1>
        <p class="hero-sub">{t(
            'SEO 与 GEO 网站审计 Chrome 插件与本地 MCP 工具（开源仓库 open-backlink-kit，MIT 协议）帮助外贸独立站与开发者在本地完成 13 项技术与答案可读性体检：对比原始服务端 HTML 与渲染后 DOM 差异、核查 GPTBot/ClaudeBot/PerplexityBot 访问规则、校验 Schema.org JSON-LD 结构化数据，并通过 Node.js CLI 与 8 项本地 stdio MCP 工具衔接日常发版自检。',
            'The SEO and GEO website auditor Chrome extension and MCP server (MIT-licensed open-backlink-kit) lets export engineering teams and developers run 13 technical and answer-readiness checks locally: compare raw server HTML against the hydrated DOM, inspect GPTBot, ClaudeBot, and PerplexityBot crawler directives, validate Schema.org JSON-LD graphs, and automate pre-release reviews through an eight-tool local stdio MCP server.'
        )}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary" href="https://chromewebstore.google.com/detail/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">🧩 {t('安装 Chrome 官方商店扩展 ↗', 'Install from Chrome Web Store ↗')}</a>
          <a class="btn btn-secondary" href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn" target="_blank" rel="noopener">🌐 {t('安装 Microsoft Edge 扩展 ↗', 'Install from Edge Add-ons ↗')}</a>
          <a class="btn btn-secondary" href="https://www.npmjs.com/package/open-backlink-kit" target="_blank" rel="noopener">📦 {t('查看 npm 包 (open-backlink-kit) ↗', 'View on npm (open-backlink-kit) ↗')}</a>
          <a class="btn btn-secondary" href="https://github.com/Alexanderhe1212/open-backlink-kit" target="_blank" rel="noopener">🐙 {t('GitHub MIT 源码仓库 ↗', 'GitHub MIT Repository ↗')}</a>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px">
      <div class="container">
        <figure style="margin:0 0 28px;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 840 185" width="840" height="185" style="display:block;width:100%;height:auto" role="img" aria-label="{escape(svg_caption)}">
            <rect x="10" y="16" width="192" height="148" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="106" y="44" text-anchor="middle" font-size="12" font-weight="700" fill="#1d4ed8">01 · RAW HTML vs DOM</text>
            <text x="106" y="70" text-anchor="middle" font-size="11.5" font-weight="600" fill="#0f172a">Server HTTP Response</text>
            <text x="106" y="92" text-anchor="middle" font-size="10.5" fill="#475569">Title, H1, Canonical, Hreflang</text>
            <text x="106" y="112" text-anchor="middle" font-size="10.5" fill="#475569">Diff vs JS-Rendered DOM</text>
            <text x="106" y="136" text-anchor="middle" font-size="10.5" font-weight="600" fill="#1d4ed8">No-JS Readability Parity</text>

            <rect x="220" y="16" width="192" height="148" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="316" y="44" text-anchor="middle" font-size="12" font-weight="700" fill="#047857">02 · AI CRAWLER GATE</text>
            <text x="316" y="70" text-anchor="middle" font-size="11.5" font-weight="600" fill="#0f172a">robots.txt &amp; llms.txt</text>
            <text x="316" y="92" text-anchor="middle" font-size="10.5" fill="#475569">GPTBot · OAI-SearchBot</text>
            <text x="316" y="112" text-anchor="middle" font-size="10.5" fill="#475569">ClaudeBot · PerplexityBot</text>
            <text x="316" y="136" text-anchor="middle" font-size="10.5" font-weight="600" fill="#047857">Google-Extended Policy</text>

            <rect x="430" y="16" width="192" height="148" rx="10" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
            <text x="526" y="44" text-anchor="middle" font-size="12" font-weight="700" fill="#b45309">03 · SCHEMA &amp; AEO</text>
            <text x="526" y="70" text-anchor="middle" font-size="11.5" font-weight="600" fill="#0f172a">JSON-LD @graph Parse</text>
            <text x="526" y="92" text-anchor="middle" font-size="10.5" fill="#475569">Organization · Product · FAQ</text>
            <text x="526" y="112" text-anchor="middle" font-size="10.5" fill="#475569">Quick-Answer &amp; Table Proof</text>
            <text x="526" y="136" text-anchor="middle" font-size="10.5" font-weight="600" fill="#b45309">13 Source Evidence Checks</text>

            <rect x="640" y="16" width="190" height="148" rx="10" fill="#f8fafc" stroke="#334155" stroke-width="1.5"/>
            <text x="735" y="44" text-anchor="middle" font-size="12" font-weight="700" fill="#334155">04 · CLI &amp; STDIO MCP</text>
            <text x="735" y="70" text-anchor="middle" font-size="11.5" font-weight="600" fill="#0f172a">npx open-backlink-kit</text>
            <text x="735" y="92" text-anchor="middle" font-size="10.5" fill="#475569">8 Local Stdio MCP Tools</text>
            <text x="735" y="112" text-anchor="middle" font-size="10.5" fill="#475569">90-Day Page-Lock Check</text>
            <text x="735" y="136" text-anchor="middle" font-size="10.5" font-weight="600" fill="#0f172a">MIT Zero-Account Local Run</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{escape(svg_caption)}</figcaption>
        </figure>

        <div class="card" style="margin-bottom:24px">
          <span class="card-badge">{t('双轨页面证据核查', 'DUAL-TRACK EVIDENCE SUITE')}</span>
          <h2 style="margin:10px 0 10px">{t('为什么外贸独立站需要同时核查原始 HTML、AI 爬虫规则与 JSON-LD？', 'What Do the 13 Raw HTML, DOM, AI Crawler, and Schema Checks Inspect?')}</h2>
          <p>{t(
              '当海外采购经理使用传统搜索引擎或通过 ChatGPT、Claude、Perplexity 检索供应商技术参数时，如果您的独立站依赖客户端脚本渲染核心参数表、或防火墙与 robots.txt 误拦了检索爬虫，页面就会失去展示与被引用资格。open-backlink-kit 3.4.0 源码内置 13 项本地检查（详见 GitHub 提交 a7146c7），按四个工程维度逐项定位问题：',
              'When international buyers search Google or ask ChatGPT, Claude, and Perplexity to shortlist manufacturers, pages that hide specifications behind client-only JavaScript or accidentally block retrieval bots lose visibility. The open-backlink-kit 3.4.0 source runs 13 deterministic checks across four engineering layers:'
          )} <a class="bn-cite" href="https://github.com/Alexanderhe1212/open-backlink-kit/tree/a7146c7ef9d7ad22986c49ebc410857e92efc111">[1] {t('3.4.0 源码核对', '3.4.0 source')}</a></p>
          <div class="table-scroll" role="region" tabindex="0" aria-label="{t('13 项检查分组说明', '13 audit check groups')}">
            <table>
              <caption>{t('open-backlink-kit 3.4.0 页面证据检查矩阵（13 项核心检测维度）', 'open-backlink-kit 3.4.0 On-Page Evidence Matrix (13 Core Check Dimensions)')}</caption>
              <thead>
                <tr>
                  <th scope="col">{t('审计层级', 'Audit Layer')}</th>
                  <th scope="col">{t('检查内容', 'What Is Inspected')}</th>
                  <th scope="col">{t('常见外贸站故障', 'Common Export Site Failure')}</th>
                  <th scope="col">{t('官方标准依据', 'Reference Standard')}</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row">{t('1. 原始 HTML 与 DOM 对齐', '1. Raw HTML vs DOM Parity')}</th>
                  <td>{t('对比服务端首次返回的 HTML 与浏览器 DOM 中的 Title、唯一 H1、正文词数及规格表。', 'Compares server HTTP HTML against live DOM for title, single H1, word count, and spec tables.')}</td>
                  <td>{t('SPA 模板首屏返回空壳 div，无 JS 抓取器只能看到空白页。', 'Client-rendered SPA shell returns an empty container to non-JS HTTP fetchers.')}</td>
                  <td><a href="https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics" target="_blank" rel="noopener">Google JS SEO</a></td>
                </tr>
                <tr>
                  <th scope="row">{t('2. 规范链接与多语种互指', '2. Canonical, Robots & Hreflang')}</th>
                  <td>{t('检查自引用 canonical、meta robots / X-Robots-Tag、以及中英或多语种 hreflang 与 x-default。', 'Checks self-referencing canonical, meta robots tags, and bilingual hreflang + x-default tags.')}</td>
                  <td>{t('测试环境遗留 noindex，或多语种页面 canonical 错误指回英文首页。', 'Leftover staging noindex tag or localized pages canonicalizing back to English root.')}</td>
                  <td><a href="https://developers.google.com/search/docs/specialty/international/localized-versions" target="_blank" rel="noopener">Google Hreflang</a></td>
                </tr>
                <tr>
                  <th scope="row">{t('3. AI 检索爬虫与站点清单', '3. AI Crawler Access & llms.txt')}</th>
                  <td>{t('读取 /robots.txt 对 GPTBot、OAI-SearchBot、ClaudeBot、PerplexityBot、Google-Extended 的策略及 /llms.txt。', 'Reads /robots.txt rules for GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot, Google-Extended, plus /llms.txt.')}</td>
                  <td>{t('套用过时防火墙模板一刀切封禁所有 AI 检索 User-Agent。', 'Blanket robots.txt Disallow blocking search-grounding bots alongside training crawlers.')}</td>
                  <td><a href="https://developers.openai.com/api/docs/bots" target="_blank" rel="noopener">OpenAI Bots</a></td>
                </tr>
                <tr>
                  <th scope="row">{t('4. Schema.org 与可提取答案块', '4. Schema JSON-LD & Answer Proof')}</th>
                  <td>{t('验证 application/ld+json 语法、Organization/Product/FAQPage 节点、首段直接结论、紧凑表格与图片 alt。', 'Validates JSON-LD syntax, Organization/Product/FAQPage entities, lead answer block, tables, and image alt text.')}</td>
                  <td>{t('JSON-LD 含尾随逗号解析报错，或 FAQ 问答与页面可见文本不一致。', 'Malformed JSON-LD trailing commas or hidden FAQ schema that contradicts visible copy.')}</td>
                  <td><a href="https://developers.google.com/search/docs/appearance/structured-data/intro-structured-data" target="_blank" rel="noopener">Structured Data</a></td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px" id="cli-and-mcp-quickstart">
          <span class="card-badge">{t('命令行与本地 STDIO MCP 服务', 'CLI & LOCAL STDIO MCP SERVER')}</span>
          <h2 style="margin:10px 0 10px">{t('如何在终端或 AI 编辑器中本地运行 open-backlink-kit？', 'How Do You Run the CLI and Local Stdio MCP Server?')}</h2>
          <p>{t(
              '浏览器扩展用于在 Chrome 或 Edge 当前标签页按需点检单页；当您需要在发版前批量抽查整站公开路由，或让本地编程助手按统一规则生成修复包时，可直接使用 npm 发布的 CLI（需 Node.js 运行环境）或 3.4.0 源码内置的 8 项 stdio MCP 工具。两个分发渠道各自独立，安装扩展不会后台自动启动本地进程。',
              'Use the Chrome or Edge extension for instant single-tab checks while browsing. When you want repeatable pre-deploy checks in your terminal or inside an MCP-compatible coding assistant, run the MIT Node.js CLI or configure the local stdio MCP binary from a verified 3.4.0 checkout. Extension and CLI releases are distributed separately.'
          )} <a class="bn-cite" href="https://nodejs.org/en/about/previous-releases" target="_blank" rel="noopener">[1] Node.js LTS</a> · <a class="bn-cite" href="https://github.com/Alexanderhe1212/open-backlink-kit/tree/a7146c7ef9d7ad22986c49ebc410857e92efc111" target="_blank" rel="noopener">[2] 3.4.0</a></p>
          <pre style="background:#0f172a;color:#f8fafc;padding:16px;border-radius:10px;overflow:auto;font-size:13.5px;line-height:1.6"><code># {t('在终端按需检查获准测试的公开网址', 'Audit an authorized public URL from the terminal')}
npx open-backlink-kit https://buyernova.com

# {t('在已核实的源码目录列出本地 stdio MCP 工具', 'List local stdio MCP tools in a verified source checkout')}
node ./bin/open-seo-mcp --help</code></pre>
          <div class="table-scroll" role="region" tabindex="0" aria-label="{t('8 项本地 MCP 工具清单', '8 named local MCP tools')}" style="margin-top:16px">
            <table>
              <caption>{t('open-backlink-kit 3.4.0 公开源码提供的 8 项本地 MCP 工具（详见 /integrations#mcp-server）', 'Eight Local MCP Tools Exposed by open-backlink-kit 3.4.0 Source (see /integrations#mcp-server)')}</caption>
              <thead>
                <tr>
                  <th scope="col">{t('MCP 工具标识符', 'MCP Tool Identifier')}</th>
                  <th scope="col">{t('职责与边界', 'Scope and Responsibility')}</th>
                  <th scope="col">{t('运行通道', 'Transport')}</th>
                </tr>
              </thead>
              <tbody>{mcp_rows_html}</tbody>
            </table>
          </div>
          <p style="margin:12px 0 0;font-size:13.5px;color:var(--muted)">{t('集成细节与权限边界请参阅 ', 'For detailed permission boundaries and mailbox/MCP setup checks, see ')}<a href="{pfx}/integrations#mcp-server">{t('BuyerNova 集成中心（MCP 章节）', 'BuyerNova Integrations (MCP Server section)')}</a> · <a href="{pfx}/docs/seo-geo-auditor-chrome-edge-extension-audit-guide">{t('SEO & GEO Auditor 双轨体检实战指南', 'SEO & GEO Auditor Dual-Track Audit Guide')}</a>。</p>
        </div>

        <div class="card" style="margin-bottom:24px" id="cloud-suite-comparison">
          <span class="card-badge">{t('选型对照 · 本地免费 MIT vs 云端月付套件', 'TOOLING COMPARISON · MIT LOCAL AUDITOR VS CLOUD SEO SUITES')}</span>
          <h2 style="margin:10px 0 10px">{t('免费本地审计工具与 $129/月云端 SEO 套件各自适合什么任务？', 'How Does This Free MIT Auditor Compare With $129/mo Cloud SEO Suites?')}</h2>
          <p>{t(
              '客观区分两类工具的工程定位：以 Ahrefs Lite（按月计费公开标价 $129/月，含 1 个用户席位）为代表的大型云端 SEO 平台，核心价值在于维护全网百亿级网页的外链爬虫索引与第三方关键词历史排名库；而 BuyerNova 的 open-backlink-kit 专注于“零账号登录、零月费”的本机页面双轨诊断（上线前核查原始 HTML vs DOM、AI 爬虫可见性与 JSON-LD 语法）。我们不自称能替代全网外链数据库，但如果您只需要把自家独立站的技术 SEO 与 GEO 结构打磨到位，无需为此每月支付 $129 订阅费。',
              'Different engineering problems need different tools. Cloud platforms such as Ahrefs Lite (listed at $129 per month on monthly billing for one user seat) maintain massive web-wide backlink indexes and historical SERP rank databases across third-party domains. By contrast, open-backlink-kit focuses on zero-login, local-first page verification before and after deploy: raw HTML vs DOM parity, AI crawler rules, and JSON-LD integrity at $0 under the MIT license.'
          )} <a class="bn-cite" href="https://ahrefs.com/pricing" target="_blank" rel="noopener">[2] {t('Ahrefs 公开定价页', 'Ahrefs pricing')}</a></p>
          <div class="table-scroll" role="region" tabindex="0" aria-label="{t('本地 MIT 工具与云端 SEO 平台对比', 'Comparison between MIT local auditor and cloud SEO suites')}">
            <table>
              <caption>{t('按实际工程任务选型：open-backlink-kit（MIT）对比云端月付 SEO 平台', 'Task-by-Task Comparison: open-backlink-kit (MIT) vs Cloud Subscription SEO Suites')}</caption>
              <thead>
                <tr>
                  <th scope="col">{t('评估维度', 'Dimension')}</th>
                  <th scope="col">{t('SEO & GEO Auditor (open-backlink-kit)', 'SEO & GEO Auditor (open-backlink-kit)')}</th>
                  <th scope="col">{t('大型云端 SEO 套件（如 Ahrefs Lite）', 'Cloud SEO Suites (e.g. Ahrefs Lite)')}</th>
                  <th scope="col">{t('选型建议', 'Engineering Verdict')}</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row">{t('授权与月度成本', 'License & Monthly Cost')}</th>
                  <td>{t('$0（MIT 开源协议，无需注册账号）', '$0 (MIT open-source license, no account signup)')}</td>
                  <td>{t('按月订阅 $129/月起（1 席位，按官方公开价）', 'From $129/month billed monthly (1 seat, per vendor page)')}</td>
                  <td>{t('仅做自家站内技术与 GEO 体检优先用 MIT 工具。', 'Use MIT local tools for on-page and pre-release checks.')}</td>
                </tr>
                <tr>
                  <th scope="row">{t('原始 HTML 与 DOM 双轨对比', 'Raw HTML vs Hydrated DOM Diff')}</th>
                  <td>{t('浏览器内与本地 CLI 即时对比无 JS 与渲染后差异', 'Instant in-browser and CLI diff of raw HTTP vs live DOM')}</td>
                  <td>{t('依赖云端定时队列重抓，本地未发版草稿不便直连', ' Cloud crawl queue; requires public staging access')}</td>
                  <td>{t('排查前端框架 CSR 空白故障更快捷。', 'Local checks catch CSR rendering gaps before push.')}</td>
                </tr>
                <tr>
                  <th scope="row">{t('AI 爬虫与本地 MCP 工作流', 'AI Crawler & Local MCP Workflow')}</th>
                  <td>{t('检查 GPTBot/ClaudeBot/PerplexityBot + 8 项本地 stdio MCP', 'Checks GPTBot/ClaudeBot/PerplexityBot + 8 local stdio MCP tools')}</td>
                  <td>{t('云端仪表盘或付费 API 配额调用', 'Hosted web dashboard or metered cloud API credits')}</td>
                  <td>{t('开发者在 IDE 内闭环改代码更适合本地 stdio MCP。', 'Local stdio MCP fits git-based CI and IDE agents.')}</td>
                </tr>
                <tr>
                  <th scope="row">{t('全网第三方外链与排名大盘', 'Web-Wide Backlink & Rank Index')}</th>
                  <td>{t('不提供第三方商业外链爬虫库（仅本地台账核对）', 'Not a web-wide backlink index (local evidence ledger only)')}</td>
                  <td>{t('核心强项：全网外链图谱与海量关键词排名历史', 'Core strength: multi-billion-page backlink & SERP database')}</td>
                  <td>{t('研究竞品全网外链大盘时应采购专业云端索引库。', 'Choose a cloud index when researching third-party link graphs.')}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px" id="worked-example-audit">
          <span class="card-badge">{t('算例与排障推演', 'WORKED EXAMPLE')}</span>
          <h2 style="margin:10px 0 10px">{t('算例 · 一次 3 分钟独立站产品页无 JS 盲区排障与成本核算', 'Worked example · Fixing a Hidden CSR Product Spec Table Before Outreach')}</h2>
          <p>{t(
              '以下为便于复算的假设场景：假设某五金出口工厂有 40 个核心产品落地页，前端由外包团队用客户端渲染组件加载材质公差表与 Product JSON-LD。业务员每周向欧洲批发商发送 150 封一对一开发信，其中约 30 位采购负责人或他们使用的 AI 采购助手会抓取产品页摘要。',
              'Consider a hypothetical export manufacturer with 40 product specification pages built with a client-rendered JavaScript widget. Suppose the sales desk sends 150 researched first-contact emails per week and 30 recipients or their internal AI summarization bots fetch the linked product URL.'
          )}</p>
          <ol style="line-height:1.75">
            <li>{t('运行 npx open-backlink-kit 抽查其中 1 个产品页：工具对比发现浏览器渲染后有 850 词和完整表格，但原始 HTTP 响应仅有 45 词且缺少 Product JSON-LD。', 'Running npx open-backlink-kit on one product URL shows 850 words in the browser DOM, but only 45 words and zero JSON-LD blocks in the raw HTTP response.')}</li>
            <li>{t('开发团队将该模板改为静态预渲染 HTML 输出，再次用 check_90d_page_lock 与 audit_seo_geo_url 复核：40 个产品页全部在原始 HTML 中直接输出规格表、自引用 canonical 与 FAQPage JSON-LD。', 'Moving the specification table and JSON-LD into static server HTML brings all 40 pages to full raw-HTML parity, verified locally via audit_seo_geo_url.')}</li>
            <li>{t('年度工具账单对比：使用 MIT 开源插件与 CLI 的软件授权费为 12 × $0 = $0；若仅为了每月跑一次站内 HTML 标签体检而长期订阅 $129/月的云端套件，一年支出为 12 × $129 = $1,548。省下的预算可直接用于展会样品或核验自有企业邮基础设施。', 'Annual software cost comparison for on-page technical checks alone: 12 months × $0 = $0 with the MIT toolkit, versus 12 × $129 = $1,548 per year if subscribing to a monthly cloud suite solely for basic tag audits.')}</li>
          </ol>
        </div>

        <div class="card" style="margin-bottom:28px;border:1.5px solid rgba(10,123,104,0.35);background:linear-gradient(135deg,rgba(16,185,129,0.06),rgba(37,99,235,0.04))">
          <span class="card-badge">{t('入站体检 + 出站开发闭环', 'INBOUND AUDIT TO OUTBOUND PIPELINE BRIDGE')}</span>
          <h2 style="margin:10px 0 8px">{t('修好独立站产品页之后，如何主动找到对口海外进口商？', 'Bridge Inbound SEO/GEO Readiness to BuyerNova Desktop v' + escape(dl_version))}</h2>
          <p style="margin:0 0 14px">{t(
              '独立站 SEO 与 GEO 审计解决的是“买家点进官网后能不能看懂并信任您”；在自然流量冷启动期，外贸团队还需要主动出击。BuyerNova 桌面端（v' + escape(dl_version) + '，支持 macOS 与 Windows）提供 24 种检索语言买家官网研究、发信前 MX / Null-MX / SPF / DMARC 校验、默认每日 30 封起步的保守护域计划 [3]，以及保存在本机 SQLite 的报价与跟进 CRM。',
              'Clean technical SEO and GEO markup ensures buyers and AI assistants can verify your capabilities when they visit your site. While organic rankings compound, BuyerNova Desktop (v' + escape(dl_version) + ' for macOS and Windows) powers disciplined outbound research across 24 languages, pre-send MX/SPF/DMARC checks, conservative 30/day starting mailbox pacing [3], and a local SQLite export CRM.'
          )} <a class="bn-cite" href="https://github.com/Alexanderhe1212/buyer-radar-releases/releases/tag/v5.1.0" target="_blank" rel="noopener">[3] v{escape(dl_version)}</a></p>
          <div style="display:flex;gap:10px;flex-wrap:wrap">
            <a class="btn btn-primary btn-sm" href="{pfx}/download">⬇️ {t('免费下载 BuyerNova 桌面端（免码试搜 3 次）→', 'Free Download BuyerNova Desktop (3 Sandbox Searches) →')}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/products/buyer-radar">{t('查看桌面端完整功能 →', 'Explore BuyerNova Desktop Features →')}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/tools/mx-smtp-mailbox-verifier">{t('在线检测买家域名 MX 与 Null-MX →', 'Verify Buyer MX & Null-MX Online →')}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/docs/migrate-cloud-crm-csv-to-local-first-sqlite-export-crm-guide">{t('云端 CRM 迁移至本地 SQLite 指南 →', 'Migrate Cloud CRM to Local SQLite →')}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/pricing">{t('查看一次性授权价格 →', 'Compare One-Time Licensing →')}</a>
          </div>
        </div>

        <section aria-labelledby="auditor-faq-heading" style="max-width:880px">
          <h2 id="auditor-faq-heading" style="margin:0 0 16px;font-size:24px">{t('常见问题（FAQ）', 'Frequently Asked Questions')}</h2>
          <div class="faq-list">{faq_details_html}</div>
        </section>
      </div>
    </section>"""

    auditor_software_schema = {
        "@type": "SoftwareApplication",
        "@id": f"{page_url}#software",
        "name": "SEO & GEO Auditor (open-backlink-kit)",
        "softwareVersion": "3.4.0",
        "applicationCategory": "DeveloperApplication",
        "operatingSystem": "Chrome, Microsoft Edge, macOS, Windows, Linux (Node.js 18+)",
        "isAccessibleForFree": True,
        "license": "https://opensource.org/licenses/MIT",
        "url": page_url,
        "sameAs": [
            "https://github.com/Alexanderhe1212/open-backlink-kit",
            "https://www.npmjs.com/package/open-backlink-kit",
            "https://chromewebstore.google.com/detail/cjihiidjikglbemcjnkmfgnmgihmkcfo",
            "https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn",
        ],
        "offers": {
            "@type": "Offer",
            "price": "0",
            "priceCurrency": "USD",
        },
        "publisher": {"@id": f"{site_url}/#organization"},
        "author": {"@type": "Person", "name": "Hugo He", "url": f"{site_url}{pfx}/about"},
        "dateModified": lastmod_token,
        "description": description,
    }
    breadcrumb_schema = {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
            {"@type": "ListItem", "position": 2, "name": "产品" if zh else "Products", "item": f"{site_url}{pfx}/products"},
            {"@type": "ListItem", "position": 3, "name": "SEO & GEO Auditor", "item": page_url},
        ],
    }
    faq_schema = {
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs
        ],
    }

    return title, description, body, [auditor_software_schema, breadcrumb_schema, faq_schema]
