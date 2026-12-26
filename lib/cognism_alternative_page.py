"""Bilingual competitor comparison page: /alternatives/cognism (+ /zh/alternatives/cognism)."""

from __future__ import annotations

from html import escape


def build_cognism_alternative_page(
    zh: bool, site_url: str, share_image: str, lastmod_token: str, bname: str
) -> tuple[str, str, str, list[dict]]:
    pfx = "/zh" if zh else ""
    page_url = f"{site_url}{pfx}/alternatives/cognism"

    title = (
        f"Cognism 替代方案：外贸制造企业本地优先 CRM 对比 | {bname}"
        if zh
        else f"Cognism Alternative for Export Manufacturers CRM | {bname}"
    )
    description = (
        "面向外贸工厂与出口团队的 Cognism 替代方案客观对比：详解 Cognism 企业级席位合同优势，以及 BuyerNova 24 语种进口商官网研究、本机 SQLite 与一次性年卡边界。"
        if zh
        else "Objective Cognism alternative guide for export manufacturers: compare $15k-$25k+ enterprise SDR seats with BuyerNova 24-language research and local SQLite CRM."
    )
    h1 = (
        "Cognism 替代方案：面向外贸制造企业的本地优先 CRM 与 24 语种买家研究对比"
        if zh
        else "Cognism Alternative for Export Manufacturers: Local-First CRM vs Enterprise SDR Data"
    )

    faqs = (
        [
            (
                "什么时候团队应该直接选择 Cognism 而不是 BuyerNova？",
                "如果您的销售团队是面向英国、西欧或北美软件与服务市场的大型 SDR 电销团队，核心动作是高频外呼经过人工核验的直线手机库（Diamond Data），并且具备每年 $15,000 至 $25,000 以上的企业级年度平台预算与 Salesforce/HubSpot 双向同步需求，Cognism 是更对口的成熟方案。",
            ),
            (
                "为什么 1 至 15 人的制造业外贸团队往往用不好高价云端联系人订阅库？",
                "工业品与消费品出口工厂的目标客户通常是各国本土中小型进口商、区域批发商和工程承包商。这类买家的最新产品目录和供应商申请入口往往只用当地小语种写在自家官网上，很少出现在英文 SaaS 职位名录里；按席位签上万美元年约容易造成预算闲置。",
            ),
            (
                "BuyerNova 与 Cognism 在客户数据所有权和授权计费上有什么本质区别？",
                "Cognism 采用定制企业年约（平台准入费加按席位订阅，需联系销售报价）；BuyerNova 不出售托管联系人数据库，而是提供运行在 macOS 与 Windows 本机的研究与出口 CRM 工具，客户与报价记录保存在本机 SQLite 工作区，采用 $9（24 小时体验卡）、$199（单机专业年卡）和 $499（5 席团队年卡）的一次性非自动续费授权。",
            ),
            (
                "从云端 B2B 数据平台切换到 BuyerNova 本机工作区前需要核对什么？",
                "先核对原平台合同允许导出的自有跟进记录范围，优先导出历史退订（Opt-Out）与硬退信名单并在新工作区先行导入抑制列表；同时在单台电脑上用 3 次免费试搜验证您的具体工业品类在目标语种下的官网匹配度。",
            ),
        ]
        if zh
        else [
            (
                "When should a B2B sales organization choose Cognism instead of BuyerNova?",
                "Choose Cognism when you operate a mid-market or enterprise outbound SDR team in the UK, EMEA, or North America that relies on centrally managed, human-verified mobile contact directories, Bombora intent signals, and native two-way Salesforce or HubSpot synchronization under an annual $15,000 to $25,000+ contract.",
            ),
            (
                "Why do 1 to 15 person export manufacturing teams look for a Cognism alternative?",
                "Export factories selling CNC components, commercial lighting, solar hardware, or OEM goods usually target regional non-English importers, wholesalers, and technical distributors. Many regional importers publish vendor intake routes only on local-language websites rather than English LinkedIn profiles, making $15k+ enterprise SDR contracts hard to justify.",
            ),
            (
                "How do BuyerNova and Cognism differ on data custody and annual licensing?",
                "Cognism licenses access to a hosted cloud B2B intelligence platform under custom annual contracts (platform access fee plus per-user seats). BuyerNova sells zero contact lists; it is a desktop software application for macOS and Windows (v5.1.0) that stores your researched accounts and quotes in local SQLite under transparent $9 (24h Pass), $199/yr (1-device Pro), or $499/yr (5-seat Team) non-auto-renewing passes.",
            ),
            (
                "How can an export desk test BuyerNova alongside an existing cloud workflow without risk?",
                "Install BuyerNova on one macOS or Windows computer and run the 3 free sandbox searches on a single target country and product line. Compare how many distinct regional distributors with active product catalogs and supplier intake routes you uncover before purchasing an annual pass.",
            ),
        ]
    )

    faq_html = "".join(
        f'<details class="faq-item" {"open" if i == 0 else ""}><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for i, (q, a) in enumerate(faqs)
    )

    matrix_rows = (
        [
            ("核心适用团队", "英国/欧洲/北美大中型企业 SDR 外呼与软件销售团队", "1-15 人外贸制造工厂、工贸一体企业与独立出口团队"),
            ("公开定价与合同模式", "年度企业合同（平台费 + 按席位年约，公开评测常见区间 $15,000-$25,000+/年）", "透明一次性设备授权：$9（24h 体验卡）、$199/年（单机）、$499/年（5 席），无自动续费"),
            ("买家发现机制", "托管云端联系人与企业情报库检索 + 采购意向信号（Bombora）", "自备 API（BYOK）24 语种母语网页检索 + 官网产品目录与供应商入口核查"),
            ("非英语小语种覆盖", "强于欧美大型企业与英语/西欧核心管理层名录", "直接按德、法、意、西、波、捷、日、阿等 24 种本土语言检索区域批发商官网"),
            ("数据存储与所有权", "云端托管账户与 CRM 同步，权限随年度订阅合同存续", "本机 SQLite 工作区存储客户、跟进与报价文件（macOS / Windows v5.1.0）"),
            ("邮箱凭据安全边界", "云端 OAuth / 托管工作流连接", "本机直连自有企业邮（Windows DPAPI / macOS Keychain 优先，详见安全说明）"),
            ("发信节奏与退信止损", "配合外部销售编排平台（Outreach / Salesloft 等）管理外联", "内置默认 30 封/天起步（每周 +10 至 150 封）爬坡及近 7 天硬退信 >3% 恢复 / >6% 暂停"),
            ("外贸报价与交接能力", "专注线索数据与电销触达，不含工厂报价单管理", "内置 10 步外贸跟进阶段、WhatsApp 聊天归档、EXW/FOB/CIF/DDP 核价与 CSV/Excel 导出"),
        ]
        if zh
        else [
            ("Primary Team Fit", "Mid-market & enterprise UK/EU/US SDR teams running high-volume outbound calling", "Export manufacturers & 1-15 person international trade desks selling physical B2B goods"),
            ("Pricing & Contract Model", "Custom annual enterprise contracts (platform access fee + per-seat tiers, commonly $15k-$25k+/yr) [1]", "Transparent one-time non-auto-renewing passes: $9 (24h), $199/yr (1 PC), $499/yr (5 PCs)"),
            ("Buyer Discovery Method", "Hosted B2B contact & mobile directory + Bombora third-party intent feeds [1]", "24-language native importer website discovery (BYOK Serper) + supplier portal verification"),
            ("Non-English Trade Coverage", "Strongest on UK, Benelux, DACH, and US corporate org charts", "Reads regional importer catalogs across 24 languages (IT, ES, PL, CS, DE, FR, JA, AR, etc.)"),
            ("CRM Data Custody", "Cloud-hosted workspace synced with Salesforce / HubSpot under active contract", "Local SQLite workspace on your own macOS / Windows disk (v5.1.0) with separate attachment store"),
            ("Credential Protection", "Hosted cloud integrations & enterprise SSO controls", "Direct corporate SMTP/IMAP; credentials stored via Windows DPAPI or macOS Keychain (see security notes)"),
            ("Outreach Pacing & Guardrails", "Pairs with external sales engagement sequencers", "Built-in 30/day (+10/week up to 150) mailbox ramp + 7-day rolling bounce gate (>3% recovery, >6% pause)"),
            ("Export Quoting & Handover", "Focused on B2B data enrichment, browser extension, and dialer workflows", "10-stage export deal pipeline, WhatsApp Web record filing, FOB/CIF/DDP logs, and CSV/Excel export"),
        ]
    )

    rows_html = "".join(
        f'<tr><th scope="row">{escape(dim)}</th><td>{escape(cog)}</td><td>{escape(bn)}</td></tr>'
        for dim, cog, bn in matrix_rows
    )

    body = f"""
    <!-- kb:BN-F-0001 BN-F-0005 BN-F-0014 BN-F-0017 BN-F-0019 BN-F-0021 BN-F-0028 BN-F-0040 BN-F-0048 BN-F-0123 BN-F-0217 -->
    <section class="section bn-compare">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/alternatives">{'产品对比' if zh else 'Alternatives'}</a> / {'Cognism 替代方案' if zh else 'Cognism Alternative'}</p>
        <div class="section-head" style="text-align:left;max-width:900px;margin:0 0 24px">
          <div class="eyebrow">{'客观工程选型对比 · 公开方案核查于 2026-12-26 · 作者：Hugo He' if zh else 'Objective Engineering Comparison · Public terms reviewed 2026-12-26 · By Hugo He'}</div>
          <h1 style="font-size:clamp(28px,4.2vw,44px);line-height:1.14;margin:0 0 14px">{escape(h1)}</h1>
          <div class="quick-answer" style="margin-top:12px">
            <strong>{'快速结论 (Quick Answer)' if zh else 'Quick Answer'}</strong>
            <p style="margin:4px 0 0">{'Cognism 是面向欧美大中型企业 SDR 电销团队的顶级托管销售情报平台（擅长人工核验直线手机库与 CRM 双向同步，年度合同常见区间为 $15,000-$25,000+ [1]）。而对于 1-15 人的制造业外贸工厂与出口团队，如果核心需求是用 24 种当地母语挖掘海外区域进口商官网、把客户档案与历史报价留在自己电脑的本机 SQLite 数据库中，并以 $199/$499 一次性非自动续费年卡控制固定开支，BuyerNova 是更务实的本地优先替代方案。' if zh else 'As a Cognism alternative for export manufacturers needing a local-first CRM, BuyerNova serves a fundamentally different workflow than enterprise SDR data suites. Cognism excels for large UK/EU outbound calling teams with $15,000-$25,000+ annual budgets needing managed phone-verified directories [1], whereas BuyerNova equips 1-15 person export desks with 24-language importer website discovery, local SQLite ownership on macOS/Windows, and $199/$499 non-auto-renewing annual passes.'}</p>
          </div>
          <p style="margin:12px 0 0;font-size:13px;color:var(--muted)"><a href="{pfx}/about">Hugo He</a> · <a href="#comparison-matrix-8d">{'8 维对比矩阵' if zh else '8-Dimension Matrix'}</a> · <a href="#worked-example">{'三年预算算例' if zh else '3-Year TCO Scenario'}</a> · <a href="#migration-workflow">{'评估与迁移清单' if zh else 'Evaluation & Migration'}</a> · <a href="#how-we-compared">{'比较方法与来源' if zh else 'Method & Sources'}</a></p>
        </div>

        <div class="bento-grid" style="margin-bottom:26px">
          <div class="card">
            <span class="card-badge">{'何时优先选择 COGNISM' if zh else 'WHEN COGNISM EXCELS'}</span>
            <h2 style="margin:8px 0 8px;font-size:20px">{'大型欧美 SDR 电销团队与托管合规名录' if zh else 'Enterprise UK/EU SDR Calling & Managed Cloud Data'}</h2>
            <p style="margin:0;font-size:14.5px;color:var(--ink-2)">{'如果您的业务是高客单价企业级 SaaS 或跨国商业服务，拥有专职外呼 SDR 团队，需要覆盖欧美勿扰名单（DNC）核查的托管直线联系人库、Bombora 意向数据以及与 Salesforce/HubSpot 的实时同步，Cognism 的 Platinum 与 Diamond 企业级包能显著缩短电销触达链路 [1]。' if zh else 'If you run a dedicated UK, European, or US SDR floor selling high-ACV software or business services, need human-verified mobile contact directories screened against regional Do-Not-Call registries, and rely on live Salesforce/HubSpot enrichment, Cognism Platinum and Diamond packages are purpose-built for that scale [1].'}</p>
          </div>
          <div class="card" style="border-color:rgba(10,123,104,0.35)">
            <span class="card-badge">{'何时优先选择 BUYERNOVA' if zh else 'WHEN BUYERNOVA FITS BETTER'}</span>
            <h2 style="margin:8px 0 8px;font-size:20px">{'外贸制造工厂、24 语种进口商研究与本机 SQLite 资产' if zh else 'Export Manufacturers, 24-Language Web Research & Local SQLite'}</h2>
            <p style="margin:0;font-size:14.5px;color:var(--ink-2)">{'如果您的工厂出口汽车配件、CNC 机加工件、光伏储能、商业照明或五金机电，目标买家是遍布南欧、东欧、拉美、中东和日韩的区域批发商，您需要先阅读对方母语产品目录并跳过零售客服信箱，同时希望把数年积累的客户与报价锁在自己电脑上而非昂贵租用席位里，BuyerNova 更贴合工厂实务。' if zh else 'If your factory exports CNC parts, aftermarket auto components, commercial LED lighting, solar hardware, or industrial equipment to regional distributors across 24 languages, BuyerNova helps you verify local-language catalogs and supplier portals while keeping all CRM records and quotes in local SQLite on your own computers.'}</p>
          </div>
        </div>

        <figure style="margin:26px 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 780 132" width="780" height="132" style="display:block;width:100%;height:auto" role="img" aria-label="{'Cognism 企业级托管名录与 BuyerNova 本地优先外贸工作区选型分流图' if zh else 'Decision split between Cognism enterprise SDR cloud data and BuyerNova local-first export CRM'}">
            <rect x="12" y="16" width="236" height="98" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="130" y="44" text-anchor="middle" font-size="12" font-weight="700" fill="#1d4ed8">Cognism Enterprise Cloud</text>
            <text x="130" y="66" text-anchor="middle" font-size="11" fill="#0f172a">UK/EU SDR Calling Teams</text>
            <text x="130" y="86" text-anchor="middle" font-size="11" fill="#475569">$15k-$25k+/yr Annual Contract</text>
            <rect x="272" y="16" width="236" height="98" rx="10" fill="#f8fafc" stroke="#64748b" stroke-width="1.5"/>
            <text x="390" y="44" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">Key Decision Split</text>
            <text x="390" y="66" text-anchor="middle" font-size="11" fill="#475569">Hosted Phone Directory vs</text>
            <text x="390" y="86" text-anchor="middle" font-size="11" fill="#475569">24-Lang Catalog + Local SQLite</text>
            <rect x="532" y="16" width="236" height="98" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="650" y="44" text-anchor="middle" font-size="12" font-weight="700" fill="#047857">BuyerNova Desktop v5.1.0</text>
            <text x="650" y="66" text-anchor="middle" font-size="11" fill="#0f172a">1-15 Person Export Factories</text>
            <text x="650" y="86" text-anchor="middle" font-size="11" fill="#475569">$199 Pro / $499 5-Seat Pass</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1：按销售动作（高频欧美直拨外呼 vs 24 语种进口商官网目录核查与本机报价留存）划分的客观选型边界。' if zh else 'Figure 1: Matching tool architecture to your primary motion: enterprise UK/EU phone-led SDR teams versus 24-language importer website research and local SQLite CRM custody.'}</figcaption>
        </figure>

        <div class="card" id="comparison-matrix-8d" style="margin-bottom:24px">
          <h2>{'8 维工程与商业参数对比矩阵：Cognism vs BuyerNova' if zh else '8-Dimension Engineering & Commercial Matrix: Cognism vs BuyerNova'}</h2>
          <div class="table-scroll" role="region" tabindex="0" aria-label="{'Cognism 与 BuyerNova 八维对比表' if zh else '8-dimension comparison matrix between Cognism and BuyerNova'}">
            <table>
              <caption>{'基于公开产品文档与定价结构的八维对比 [1][2]' if zh else 'Eight-Dimension Comparison Based on Published Product & Pricing Documentation [1][2]'}</caption>
              <thead>
                <tr>
                  <th scope="col">{'评估维度' if zh else 'Evaluation Dimension'}</th>
                  <th scope="col">Cognism</th>
                  <th scope="col">BuyerNova (v5.1.0)</th>
                </tr>
              </thead>
              <tbody>{rows_html}</tbody>
            </table>
          </div>
        </div>

        <div class="card" id="worked-example" style="margin-bottom:24px">
          <h2>{'算例：5 人出口业务团队的三年软件总支出对比' if zh else 'Worked example: 5-Person Export Manufacturing Sales Desk Over 3 Years'}</h2>
          <p>{'以下为透明假设算例：假设一家 5 人规模的工业制造出口团队向企业级情报平台询价，若基础平台准入费加 5 个业务席位的年度合同报价为 $18,000/年，则三年累计固定订阅投入为 3 × $18,000 = $54,000。若同一支 5 人团队每台电脑安装 BuyerNova 桌面端并采购 1 份 5 席团队年卡（$499/年，一次性付款无自动续费），另加每年约 $150 的自备 BYOK 搜索 API 按量消耗，单年总成本为 $649，三年合计 3 × $649 = $1,947，三年软件预算差额达 $52,053。您也可以在 ' if zh else 'Consider an illustrative 5-rep export factory desk comparing a quoted $18,000/year enterprise data contract against BuyerNova Desktop. Over 36 months, the enterprise contract totals 3 x $18,000 = $54,000. Equipping the same 5 computers with one BuyerNova 5-Seat Team annual pass ($499/year, one-time non-auto-renewing) plus $150/year in BYOK search API queries costs $649/year, or 3 x $649 = $1,947 over three years - a $52,053 3-year cost difference. Model your own seat count in our '}<a href="{pfx}/tools/export-crm-tco-calculator">{'外贸 CRM 三年 TCO 计算器' if zh else 'Export CRM 3-Year TCO Calculator'}</a>{' 中输入实际报价复算。' if zh else '.'}</p>
        </div>

        <div class="card" id="migration-workflow" style="margin-bottom:24px">
          <h2>{'可逆试用与数据交接四步检查清单' if zh else '4-Step Reversible Pilot & Local SQLite Migration Workflow'}</h2>
          <ol style="line-height:1.75;padding-left:20px">
            <li><strong>{'第 1 步（固定 20 家非英语目标买家样本）：' if zh else 'Step 1 (Fix a 20-company non-English benchmark sample): '}</strong>{'挑选一个具体出口市场（如意大利工业照明批发商或波兰汽配经销商），对比职位库查询与母语官网目录检索各自找到的有效采购入口数量。' if zh else 'Pick one target vertical (such as Italian electrical wholesalers or Polish auto-parts distributors) and compare directory role coverage against native-language catalog research.'}</li>
            <li><strong>{'第 2 步（先行导入退订与硬退信抑制列表）：' if zh else 'Step 2 (Import opt-out and hard-bounce suppressions first): '}</strong>{'迁移自有跟进档案前，先将历史退订（Opt-Out）与 5xx 硬退信域名导入 BuyerNova 本机抑制列表，防止重复触达。' if zh else 'Before importing active prospects, load historical opt-outs and 5xx hard-bounce domains into the local BuyerNova suppression table.'}</li>
            <li><strong>{'第 3 步（核对本机存储与备份路径）：' if zh else 'Step 3 (Verify local storage, Keychain/DPAPI, and backups): '}</strong>{'BuyerNova v5.1.0 将记录存于本机 SQLite，附件另存；启用云盘同步目录或录入邮箱凭据前，请查阅 ' if zh else 'BuyerNova v5.1.0 stores records in local SQLite with separate attachment files; review backup sync folders and macOS Keychain / Windows DPAPI behavior on our '}<a href="{pfx}/security">{'本机安全架构说明' if zh else 'Security Architecture page'}</a>{'。' if zh else '.'}</li>
            <li><strong>{'第 4 步（按单邮箱安全上限平稳发信）：' if zh else 'Step 4 (Enforce conservative per-mailbox pacing): '}</strong>{'连接自有企业邮箱后，保持每日 30 封起步（每周 +10 封，上限 150 封）与收件域名 MX / Null-MX 预检。' if zh else 'Connect your corporate mailbox and keep the default 30/day (+10/week up to 150) ramp-up and pre-send MX / Null-MX verification active.'}</li>
          </ol>
        </div>

        <div class="card" id="how-we-compared" style="margin-bottom:24px">
          <h2>{'比较方法、公开参考来源与适用声明' if zh else 'How We Compared: Methodology & Public Sources'}</h2>
          <p style="font-size:14px;color:var(--ink-2)">{'本页由 BuyerNova 维护者 Hugo He 依据截至 2026 年 12 月各厂商公开发布的产品说明与定价指南整理，旨在帮助不同规模与业务形态的 B2B 团队明确选型边界，不构成对第三方非公开合同条款的承诺。正式采购前请向对应厂商索取书面报价单并核对当地数据合规义务。' if zh else 'Compiled by BuyerNova maintainer Hugo He using publicly available vendor documentation reviewed in December 2026. Custom enterprise quotes vary by region, seat count, and data modules; always confirm current contract terms directly with each vendor and verify your lawful basis before contacting prospects.'}</p>
          <ul style="font-size:13.5px;line-height:1.7">
            <li>[1] <a href="https://www.cognism.com/pricing" target="_blank" rel="noopener">Cognism Official Pricing &amp; Packages Overview (Platinum &amp; Diamond)</a> · <a href="https://www.cognism.com/blog/cognism-pricing" target="_blank" rel="noopener">Cognism Public Pricing Breakdown Guide</a></li>
            <li>[2] <a href="{pfx}/pricing">{'BuyerNova 公开一次性设备授权价目表' if zh else 'BuyerNova Published One-Time Device License Pricing'}</a> · <a href="{pfx}/security">{'BuyerNova v5.1.0 本机存储与凭据安全说明' if zh else 'BuyerNova v5.1.0 Local Storage & Credential Disclosure'}</a></li>
          </ul>
          <p style="margin:12px 0 0;font-size:13.5px;color:var(--muted)">{'更多对比与工具：' if zh else 'Related comparisons & tools: '}<a href="{pfx}/alternatives/apollo">{'Apollo.io 替代对比' if zh else 'Apollo.io Alternative'}</a> · <a href="{pfx}/alternatives/zoominfo">{'ZoomInfo 替代对比' if zh else 'ZoomInfo Alternative'}</a> · <a href="{pfx}/alternatives/lusha">{'Lusha 替代对比' if zh else 'Lusha Alternative'}</a> · <a href="{pfx}/tools/export-crm-tco-calculator">{'外贸 CRM 三年 TCO 计算器' if zh else 'Export CRM 3-Year TCO Calculator'}</a> · <a href="{pfx}/solutions/europe-b2b-importer-discovery">{'欧洲小语种进口商开发方案' if zh else 'Europe B2B Importer Discovery'}</a>。</p>
        </div>

        <div class="dhc-cta-box">
          <span class="card-badge">{'⚡ 零自动续费 · 先在自己电脑上免码试搜 3 次' if zh else '⚡ ZERO AUTO-RENEWAL · TEST 3 FREE SANDBOX SEARCHES FIRST'}</span>
          <h2 style="margin:10px 0 8px;font-size:23px">{'用您工厂的真实出口品类验证 24 语种进口商检索质量' if zh else 'Test Your Own Industrial Product Keywords on macOS or Windows'}</h2>
          <p style="margin:0 0 16px;color:var(--ink-2);max-width:820px">{'无需预约销售电话或绑定信用卡。下载官方安装包即可在自己的电脑上免费试搜 3 次；如需完整实测 24 小时可选择 $9（¥39）体验卡，48 小时内升级年卡可联系支持全额抵扣。' if zh else 'No sales call or annual lock-in required to evaluate. Run 3 free sandbox searches on a new computer, or test a full day with the $9 24-hour Sprint Pass (creditable toward an annual plan within 48 hours via support).'}</p>
          <div style="display:flex;gap:12px;flex-wrap:wrap">
            <a class="btn btn-primary" href="{pfx}/download">⬇️ {'免费下载 BuyerNova v5.1.0 →' if zh else 'Download BuyerNova v5.1.0 Free →'}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">{'查看 $9 / $199 / $499 授权方案 →' if zh else 'Compare $9 / $199 / $499 Plans →'}</a>
            <a class="btn btn-secondary" href="{pfx}/alternatives">{'返回全部竞品对比枢纽 →' if zh else 'Back to Alternatives Hub →'}</a>
          </div>
        </div>

        <section style="margin-top:38px;max-width:880px">
          <h2 style="margin:0 0 16px;font-size:24px">{'常见问题（FAQ）' if zh else 'Frequently Asked Questions'}</h2>
          <div class="faq-list">{faq_html}</div>
        </section>
      </div>
    </section>"""

    schemas = [
        {
            "@type": "Article",
            "headline": h1,
            "description": description,
            "author": {"@type": "Person", "name": "Hugo He", "url": f"{site_url}{pfx}/about"},
            "publisher": {"@id": f"{site_url}/#organization"},
            "datePublished": "2026-12-26T00:00:00+08:00",
            "dateModified": f"{lastmod_token}T00:00:00+08:00",
            "image": f"{site_url}{share_image}",
            "mainEntityOfPage": page_url,
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                {"@type": "ListItem", "position": 2, "name": "产品对比" if zh else "Alternatives", "item": f"{site_url}{pfx}/alternatives"},
                {"@type": "ListItem", "position": 3, "name": "Cognism 替代方案" if zh else "Cognism Alternative", "item": page_url},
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
