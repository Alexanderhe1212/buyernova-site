"""BuyerNova guide finder. Keep guide excerpts independent of sales claims."""
from html import escape

GUIDES = {
    'minor-language-b2b-buyer-discovery': ('research', 'Use local product names and check the company behind each result.', '用当地产品名搜索，核实结果背后的经营主体。'),
    'safe-cold-email-warmup-5-gate-verification': ('sending', 'Check the sender, daily budget and exclusion list before starting.', '发送前核对发件身份、每日额度和排除名单。'),
    'quickstart-installation-and-machine-code-activation': ('setup', 'Install the desktop app, run a sample search and check activation.', '安装桌面版，试搜并核对激活状态。'),
    'multi-brand-sender-relay-and-sent-mail-ledger-crm': ('sending', 'Keep signatures and sender history with the right business.', '按品牌核对签名、首封和已发记录。'),
    'local-first-export-crm-whatsapp-imap-anti-loss-guide': ('records', 'Match imported chats to the right email thread and customer file.', '将导入的聊天与正确的邮件会话和客户档案匹配。'),
    'buyernova-vs-apollo-hunter-snov-comparison': ('choices', 'Compare a contact search with a research and follow-up workflow.', '按查找联系人、核实公司和日常跟进需求选择工具。'),
    'local-desktop-outreach-vs-cloud-email-blasters': ('choices', 'Compare team access, sending control and local data storage.', '比较团队访问、发件控制和本机存储的选择。'),
    'find-indie-dtc-shopify-buyers-for-export-factories': ('research', 'Use a store’s own catalogue to check brand and channel fit.', '利用店铺自己的产品目录判断品牌与渠道匹配程度。'),
    'packaging-printing-export-buyer-discovery-guide': ('research', 'Distinguish potential packaging buyers from printers and suppliers.', '区分潜在采购方、印刷同行和供应商。'),
    'cosmetics-skincare-export-buyer-discovery-guide': ('research', 'Check whether a cosmetics site operates a brand or distributes one.', '查清美妆网站经营自有品牌还是代理分销。'),
    'hardware-tools-b2b-distributor-outreach-guide': ('research', 'Read a distributor catalogue for relevant tool categories and territories.', '从经销商目录核对工具品类和覆盖区域。'),
    'export-soho-1-person-crm-and-outreach-system': ('records', 'Run a solo desk from company research through quotation review.', '一个人管理客户研究、邮件和报价复核。'),
    'email-whatsapp-unified-b2b-export-crm-guide': ('records', 'Tie email and exported messages to a company without merging unrelated buyers.', '归并邮件和导出的消息，避免把同名公司混在一起。'),
    'b2b-cold-email-verification-zero-bounce-mx-smtp-guide': ('sending', 'Separate DNS evidence, address uncertainty and permission to contact.', '区分域名证据、地址不确定性和联系许可。'),
    'best-apollo-io-alternatives-for-export-factories-local-crm': ('choices', 'Choose a sales research workflow for a small factory serving Europe.', '为开拓欧洲市场的小工厂选择客户研究方式。'),
    'hunter-io-vs-snov-io-vs-buyernova-b2b-buyer-research-comparison': ('choices', 'Compare email discovery, contact evidence and local record keeping.', '比较邮箱发现、联系人证据和客户档案管理。'),
    'best-7-local-first-b2b-crm-tools-for-export-sales-teams-2026': ('choices', 'Decide who will manage access, backups, upgrades and customer data.', '从权限、备份、升级和客户资料归属判断 CRM 的适用性。'),
    'best-lusha-alternatives-for-small-export-sales-teams-2026': ('choices', 'Compare direct-contact tools with research from company websites.', '比较直接联系人查询与企业官网研究。'),
    'apollo-vs-zoominfo-vs-buyernova-for-small-export-teams-2026': ('choices', 'Assess data coverage, seat requirements and rollout work for a sales team.', '比较数据覆盖、席位需求和团队实施工作。'),
    'tencent-exmail-alibaba-mail-spf-dkim-dmarc-setup-guide': ('sending', 'Check sender authentication before editing DNS records.', '修改域名解析前核对发件验证配置。'),
    'hard-bounce-vs-soft-bounce-cold-email-5-percent-rule': ('sending', 'Read a bounce notice and distinguish temporary delays from permanent rejection.', '读懂退信通知，区分暂时延迟和永久拒收。'),
    'buyernova-payment-methods-and-activation': ('setup', 'Find the right checkout and confirm that the license was activated.', '核对付款入口和许可证激活结果。'),
    'b2b-export-ideal-customer-profile': ('research', 'Define a company profile with product fit, evidence and exclusions.', '用产品匹配、证据和排除条件定义目标公司。'),
    'cold-email-out-of-office-reply-handling': ('sending', 'Distinguish automatic absence notices from buyer replies and opt-outs.', '区分休假通知、买家本人回复和退订。'),
    'buyernova-local-diagnostics-and-privacy': ('setup', 'Review a diagnostic report before sharing it with support.', '向支持团队提供诊断信息前，先检查内容与范围。'),
    'buyernova-team-edition-features-and-pricing': ('setup', 'Check which users need access and how devices will be assigned.', '核对使用人员、设备分配和团队协作边界。'),
    'b2b-cold-email-time-zone-send-window': ('sending', 'Plan cross-border work hours and check how unknown time zones are handled.', '换算买家工作时间，核实时区未知时如何处理。'),
    'b2b-cold-email-domain-authentication-benchmark-2026': ('sending', 'Read the authentication benchmark with its sample and limits in view.', '结合样本范围和局限解读域名验证基准。'),
    'win-back-dormant-b2b-export-buyers-follow-up-guide': ('records', 'Reopen a past deal only when there is a concrete reason to write.', '有明确的业务理由时再跟进沉默客户。'),
    'null-mx-catch-all-smtp-email-verification-guide': ('sending', 'Tell a disabled mail domain from an address with an uncertain result.', '识别停用收信的域名和结果未知的地址。'),
    'corporate-mailbox-vs-cloud-email-blaster-b2b-export-guide': ('choices', 'Decide when to use a corporate mailbox for individual business conversations.', '判断企业邮箱适用的业务沟通场景。'),
    'filter-generic-role-inboxes-find-b2b-decision-makers-guide': ('research', 'Check whether a public address leads to the relevant buying team.', '核实公开邮箱能否转到对应采购团队。'),
    'handle-b2b-export-price-objections-without-discounting-guide': ('records', 'Compare like-for-like specifications before considering a price change.', '调整价格前对齐规格、数量与交付条件。'),
    'multi-brand-sender-isolation-export-crm-letterhead-guide': ('records', 'Keep company identity, quotation details and invoice headers consistent.', '核对业务主体、报价资料和单据抬头。'),
    'local-b2b-crm-install-security-and-sqlite-excel-export-guide': ('setup', 'Verify an installer and plan who can access the database on a shared device.', '检查安装包，并安排共用设备上的数据访问权限。'),
    'export-crm-3-year-tco-local-vs-cloud': ('choices', 'Compare licenses, hosting, support and migration over the same time period.', '在同一期间比较授权、托管、维护与迁移支出。'),
    'b2b-cold-email-real-world-deliverability-reply-benchmark-2026': ('sending', 'Read the sample behind bounce and reply rates before applying them elsewhere.', '先看退信与回复的样本定义，再判断是否可比。'),
    'byok-serper-api-setup-for-24-language-buyer-research': ('setup', 'Review provider access and cost before using a search API key.', '使用搜索接口前核实服务商权限与费用。'),
    'seo-geo-auditor-chrome-edge-extension-audit-guide': ('setup', 'Inspect one page in the browser and decide what needs a site-wide check.', '在浏览器核对单页，分清哪些问题需要整站再查。'),
    'gdpr-compliant-b2b-buyer-research-europe-guide': ('research', 'Check the purpose and source of business contact information in Europe.', '核对欧洲市场企业联系人资料的来源和使用目的。'),
    'local-sqlite-crm-backup-migration-team-sync-guide': ('records', 'Plan a restore test before moving customer data to a different computer.', '换机前先验证客户资料能否从备份恢复。'),
    'verify-buyernova-local-first-privacy-network-audit': ('setup', 'Inspect local files and network activity while using connected features.', '使用联网功能时检查本机文件和网络活动。'),
    'secondary-sending-domain-setup-b2b-export-outreach-guide': ('sending', 'Review domain separation and authentication before changing a sending setup.', '调整发件方式前核对域名用途和验证情况。'),
    'mta-sts-tls-rpt-rfc-8461-corporate-email-setup-guide': ('sending', 'Publish strict MX TLS transport policies and aggregate failure reports under RFC 8461.', '按 RFC 8461 配置企业邮箱强制 TLS 传输加密策略与异常聚合报表。'),
    'bimi-vmc-brand-logo-in-gmail-b2b-cost-benefit-guide': ('sending', 'Weigh DMARC prerequisites, trademark certificates and sending volume before buying BIMI.', '在采购 BIMI 商标证书前先评估 DMARC 前置门槛与实际日发信规模。'),
    'microsoft-365-outlook-high-volume-b2b-sender-rules-guide': ('sending', 'Align SPF, DKIM, DMARC and plain-text pacing for Microsoft 365 corporate recipients.', '针对微软 Microsoft 365 与 Outlook 企业收件网关核对认证对齐与发信节奏。'),
    'custom-tracking-links-hurt-b2b-deliverability-plain-text-test': ('sending', 'Compare wrapped click trackers and open pixels against plain-text corporate threads.', '对比追踪像素和包裹跳转链接与纯文本直连商务邮件的网关信任差异。'),
    'smtp-550-5-7-1-5-7-26-bounce-error-codes-troubleshooting': ('sending', 'Read RFC 3463 enhanced status codes to isolate DNS authentication vs policy rejections.', '解析 RFC 3463 增强退信代码，区分认证缺失拦截与内容策略拒收。'),
    'southern-europe-italy-spain-b2b-distributor-research-guide': ('research', 'Use Italian and Spanish wholesale modifiers alongside P.IVA and NIF tax-footer checks.', '用意语和西语批发词检索南欧分销商，并结合 P.IVA 与 NIF 税号核实主体。'),
    'central-eastern-europe-poland-czech-b2b-buyer-research': ('research', 'Find Polish and Czech industrial wholesalers and verify NIP, KRS and ICO registrations.', '用波兰语和捷克语检索中东欧工业批发商，核对 NIP/KRS 与 ICO 工商登记。'),
    'australia-new-zealand-spam-act-b2b-inferred-consent-guide': ('sending', 'Verify conspicuous publication, role relevance and five-day opt-outs for AU and NZ.', '核对澳新市场公开商务邮箱的岗位相关性、真实发件身份与 5 个工作日退订规则。'),
    'canada-casl-b2b-business-relationship-compliance-guide': ('sending', 'Check CASL Section 10(9) conspicuous publication and inquiry consent windows in Canada.', '核对加拿大 CASL 第 10(9) 条显著公开默示同意条件与询盘有效跟进窗口。'),
    'prevent-sales-rep-lead-collision-duplicate-domain-crm': ('records', 'Normalize registrable root domains and exclude public webmail to stop rep overlap.', '按 eTLD+1 可注册根域名归一化锁定客户归属，排除公共邮箱防止团队撞单。'),
    'trade-show-business-card-ocr-to-local-crm-follow-up-workflow': ('records', 'Triage booth cards by RFQ readiness, check MX records and follow up within 48 hours.', '将展会名片按询价明确度分三级，核对域名 MX 并在 48 小时内完成针对性跟进。'),
    'auto-parts-aftermarket-b2b-distributor-discovery-guide': ('research', 'Separate multi-branch IAM aftermarket wholesalers from retail auto-repair workshops.', '利用 OE 原厂号交叉查询与 UNECE R90 准入特征区分汽配进口批发商与终端修理厂。'),
    'solar-energy-storage-epc-installer-b2b-buyer-research': ('research', 'Focus on regional European C&I solar EPCs and electrical PV stockists.', '锁定欧洲工商业光伏储能 EPC 总包商与区域光伏机电批发商，核对 IEC 认证要求。'),
    'led-commercial-lighting-project-contractor-buyer-guide': ('research', 'Qualify commercial lighting importers by photometric IES/LDT files and project specs.', '通过 DIALux 配光曲线文件（IES/LDT）与工程安规特征识别商业照明进口批发商。'),
    'furniture-home-decor-hospitality-procurement-buyer-guide': ('research', 'Target contract furniture dealers and hotel FF&E buyers while modeling 40HQ KD loads.', '定位欧美商用工程家具（Contract / CHR）与酒店 FF&E 采购商并核算高柜拆装体积。'),
    'pet-supplies-private-label-wholesaler-research-guide': ('research', 'Identify stock-holding pet hardgoods wholesalers and private-label specialty chains.', '用多语种区分备货型宠物用品区域批发商、自有品牌商与一件代发零售网店。'),
    'textile-apparel-sustainable-fabric-brand-buyer-discovery': ('research', 'Match mill GSM and fiber blends against brand product pages ahead of seasonal drops.', '从服饰品牌详情页提取克重与纤维成分参数，卡准欧美换季选料周期精准寄样。'),
    'cnc-machining-sheet-metal-oem-procurement-research-guide': ('research', 'Pitch equipment-building OEMs rather than rival subcontracting machine shops.', '避开海外同行外协机加工店，直接检索组装自有品牌硬件设备的整机 OEM 制造商。'),
    'os-keychain-dpapi-credential-storage-vs-plaintext-env': ('setup', 'Compare OS-bound Keychain and DPAPI secret storage against plaintext or Base64 files.', '对比 macOS 钥匙串与 Windows DPAPI 系统级凭据托管与明文或 Base64 文件的安全性。'),
    'sqlite-wal-mode-integrity-check-local-crm-reliability': ('setup', 'Keep large local SQLite workspaces consistent with WAL checkpoints and online backups.', '通过 WAL 并发日志、一致性快照备份与 PRAGMA 巡检保障五万客户级本机库稳定运行。'),
    'shared-inbox-reply-triage-ooo-unsubscribe-human-intent': ('sending', 'Separate human buying replies from RFC 3834 vacation notices, ticket bots and opt-outs.', '结合 RFC 3834 协议头与多语种规则精准分流真人采购回复、休假顺延与退订停联。'),
    'domain-aging-30-day-new-workspace-mailbox-protection': ('sending', 'Set up DNS authentication on day one and age new corporate domains before outreach.', '新注册域名首日配齐认证与 HTTPS 跳转，度过 30 天观察期后再温和启动外联。'),
}


SECTIONS = (
    ("research", "找买家", "Research buyers"),
    ("sending", "核对发件条件", "Check sending"),
    ("records", "客户与报价", "Manage deals"),
    ("setup", "安装与维护", "Set up the app"),
    ("choices", "选工具", "Compare tools"),
)


def guide_index(articles, zh, pfx, lastmod):
    def t(cn, en):
        return cn if zh else en
    lang = "Zh" if zh else "En"
    jump = []
    groups = []
    for group, cn, en in SECTIONS:
        label = t(cn, en)
        jump.append(f'<a href="#guide-{group}">{label}</a>')
        cards = []
        for row in articles:
            key, en_hint, cn_hint = GUIDES.get(row["slug"], ("setup", row["summaryEn"], row["summaryZh"]))
            if key != group:
                continue
            hint = escape(t(cn_hint, en_hint))
            date = escape(row["dateModified"])
            cards.append(f"""
              <li><h3><a href="{pfx}/docs/{escape(row['slug'])}">{escape(row['title'+lang])}</a></h3>
              <p>{hint}</p><time datetime="{date}">{date}</time></li>""")
        groups.append(f"""
          <section id="guide-{group}"><div class="guide-top"><h2>{label}</h2><a href="#guide-index">{t('返回目录','Back to index')}</a></div>
            <ul>{''.join(cards)}</ul>
          </section>""")
    return f"""
    <section class="section" id="guide-index">
      <div class="container">
        <p class="guide-meta">BuyerNova · {t('使用指南','Documentation')} · <time datetime="{lastmod}">{t('更新于','Updated')} {lastmod}</time></p>
        <h1>{t('外贸获客与客户管理指南','Buyer research and CRM guides')}</h1>
        <p class="guide-lead">{t('从手头的工作开始。找到一家公司后，先核对它经营什么、联系人负责什么。准备发信前核对域名和收件人当地时间。买家回复后，再把会话、规格和报价版本放到同一份客户档案里。',
        'Start with the task in front of you. Check what a company sells and who handles purchasing. Before reaching out, confirm your sending domain and the buyer’s working hours. Once a buyer replies, keep the conversation, specifications and quotation history on the same company record.')}</p>
        <nav aria-label="{t('按工作查指南','Guides by task')}" class="guide-jump">{' '.join(jump)}</nav>
        <div class="guide-shortcuts"><strong>{t('直接使用','Quick tools')}</strong>
        <a href="{pfx}/tools/domain-health-checker">{t('域名检查','Domain check')}</a>
        <a href="{pfx}/tools/cold-email-deliverability-checker">{t('检查邮件文案','Review a draft')}</a>
        <a href="{pfx}/tools/send-time-window-planner">{t('跨时区排期','Time zone planner')}</a>
        <a href="{pfx}/tools/spf-dmarc-record-generator">{t('发件验证记录','Sender records')}</a>
        <a href="{pfx}/tools">{t('全部工具','All tools')}</a></div>
        <p class="guide-reference">{t('邮箱服务商规则','Mailbox provider guidance')} · <a href="https://support.google.com/a/answer/81126">{t('Gmail 发件人指南','Gmail sender guidelines')}</a></p>
        {''.join(groups)}
        <div class="guide-shortcuts"><strong>{t('继续了解','Explore')}</strong>
          <a href="{pfx}/solutions">{t('行业方案','Industry guides')}</a>
          <a href="{pfx}/alternatives">{t('软件选型','Product comparisons')}</a>
          <a href="{pfx}/download">{t('桌面版下载','Desktop download')}</a>
          <a href="{pfx}/pricing">{t('价格与授权','Pricing')}</a>
        </div>
      </div>
    </section>"""



def reviewed_guide_links(zh, pfx):
    def t(cn, en):
        return cn if zh else en
    return f"""
        <section class="card guide-cta" style="margin-top:26px;padding:22px">
          <h2 style="margin-top:0;font-size:21px">{t('核对桌面跟进设置','Check your desktop follow-up settings')}</h2>
          <p>{t('新工作区的跟进检查默认在加入序列后 4 天和 10 天 [1]到期，已有工作区请查看自己的设置。','For new workspaces follow-up checks default to 4 days and 10 days after enrollment [1]. Check your own settings for existing accounts.')}<!-- kb:BN-F-0060 --></p>
          <p>{t('收到一般的休假自动回复时，系统会把过早的跟进推迟到处理通知的 4 天后 [1]。排期原本更晚时保持不变。','An ordinary out-of-office notice sets a minimum wait of 4 days from processing [1]. A later scheduled date stays in place.')}<!-- kb:BN-F-0057 --> <a class="bn-cite" href="/assets/desktop-defaults-5.1.0.txt">{t('[1] 核对 5.1.0 的 C 节设置', '[1] See section C of the 5.1.0 settings')}</a></p>
          <p>{t('发件前还要核对买家回复、退订、已暂停账户、邮箱额度和工作时间。客户档案默认保存在本机，邮箱与选配的 AI 服务会处理你交给它们的数据。',
          'Check replies, opt-outs, account pauses, mailbox limits and working hours before sending. CRM records live on your device. Your mail provider and optional AI services process data you choose to send through them.')}<!-- kb:BN-F-0064 BN-F-0065 BN-F-0138 --></p>
          <p style="display:flex;gap:12px 22px;flex-wrap:wrap;margin-bottom:0">
            <a href="{pfx}/tools/send-time-window-planner">{t('对照工作时间','Compare working hours')}</a>
            <a href="{pfx}/download">{t('核对公开版本','Check the public release')}</a>
            <a href="{pfx}/pricing">{t('核对套餐','Check plans')}</a>
          </p>
        </section>"""


def guide_outline(body, zh):
    """Add in-page navigation and keyboard access to wide legacy illustrations."""
    import re
    from html import escape, unescape

    contents = []

    def add_heading(match):
        k = len(contents) + 1
        title = escape(unescape(re.sub(r"<[^>]+>", "", match[1])))
        contents.append(f'<li><a href="#guide-part-{k}">{title}</a></li>')
        return f'<h2 id="guide-part-{k}">{match[1]}</h2>'

    if 'class="guide-scroll"' not in body:
        table_name = "对照表" if zh else "Comparison table"
        figure_name = "步骤图" if zh else "Workflow diagram"
        wrap = '<div class="guide-scroll" role="region" tabindex="0" aria-label="{}">'
        body = body.replace("<table>", wrap.format(table_name) + "<table>").replace("</table>", "</table></div>")
        body = body.replace("<th>", '<th scope="col">')
        body = body.replace("<svg ", wrap.format(figure_name) + "<svg ").replace("</svg>", "</svg></div>")
    body = re.sub(r"<h2>(.*?)</h2>", add_heading, body, flags=re.S)
    if len(contents) < 2:
        return body
    label = "本篇目录" if zh else "On this page"
    return (f'<details class="guide-links"><summary>{label}</summary>'
            f'<ol>{"".join(contents)}</ol></details>\n' + body)


def copy_summary(zh, takeaway, summary, version, slug):
    summary_sources = {
        "safe-cold-email-warmup-5-gate-verification": "#guide-part-1",
        "hunter-io-vs-snov-io-vs-buyernova-b2b-buyer-research-comparison": "#guide-part-1",
        "apollo-vs-zoominfo-vs-buyernova-for-small-export-teams-2026": "#guide-part-3",
        "hard-bounce-vs-soft-bounce-cold-email-5-percent-rule": "#guide-part-3",
        "handle-b2b-export-price-objections-without-discounting-guide": "#guide-part-2",
        "b2b-cold-email-real-world-deliverability-reply-benchmark-2026": "#study-files"
    }
    anchor = summary_sources.get(slug)
    caption = "核对数据与算例" if zh else "Check figures and assumptions"
    source = f' <a class="bn-cite" href="{anchor}">[1] {caption}</a>' if anchor else ""
    from html import escape

    def t(cn, en):
        return cn if zh else en
    return f"""        <section class="card guide-share" aria-labelledby="guide-copy-title">
          <strong id="guide-copy-title">{t("分享给同事", "Share with your team")}</strong>
          <p>{escape(summary)}{source}</p>
          <button class="btn btn-secondary btn-sm" type="button" data-guide-copy
            data-done="{t("已复制", "Copied")}" data-manual="{t("请手动复制下方已选文字", "Copy the selected text below.")}">{t("复制摘要和链接", "Copy summary and link")}</button>
          <span role="status" id="guide-copy-status"></span>
          <textarea readonly hidden id="guide-copy-text" aria-label="{t("摘要和链接", "Summary and link")}">{escape(takeaway)}</textarea>
        </section>
        <script defer src="/assets/guide-copy.js?v={version}"></script>"""
