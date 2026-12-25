"""Public documentation. All checks are reader instructions, never account probes."""

from html import escape


MCP = (
    ('audit_seo_geo_url', '检查一个公开页面的抓取与内容证据。', 'Inspect crawl and content evidence on a public page.'),
    ('audit_full_site', '抽查同站公开页面，先设定范围。', 'Sample public pages on one site within a defined scope.'),
    ('generate_seo_geo_fix_pack', '为发现的问题准备修复建议。', 'Prepare proposed fixes for the findings.'),
    ('generate_seo_geo_growth_plan', '生成可复核的页面工作计划。', 'Prepare a reviewable page improvement plan.'),
    ('sync_official_seo_standards', '联网更新参考材料，核对来源和日期。', 'Refresh reference materials online. Check the source and date.'),
    ('find_whitehat_backlinks', '研究相关的引用机会，保留审核步骤。', 'Research relevant citation opportunities for review.'),
    ('read_backlink_evidence', '离线读取本机外链登记记录。', 'Read the local backlink register offline.'),
    ('check_90d_page_lock', '查看页面保护状态。明示的变更操作会写入记录。', 'Inspect page protection. Explicit changes can write to the register.'),
)


def integrations(zh, prefix, modified):
    def t(cn, en):
        return cn if zh else en

    def ref(url, label):
        return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'

    title = t('BuyerNova 集成中心：企业邮箱直连、WhatsApp 云 API 与开源 MCP',
              'BuyerNova Integrations: Mailboxes, WhatsApp Cloud API & MCP')
    summary = t(
        '核对 BuyerNova 的 Gmail 草稿权限、IMAP 收件、SMTP 发件、WhatsApp 云端服务和外链 MCP。按任务查看数据去向，以及如何确认每项操作的结果。',
        'Check Gmail drafts, IMAP, SMTP, WhatsApp Cloud API and the backlink MCP separately. See what each connection needs and how to verify it.',
    )
    mail = '/docs/' + 'tencent-exmail-alibaba-mail-spf-dkim-dmarc-setup-guide'
    site = '/docs/' + 'seo-geo-auditor-chrome-edge-extension-audit-guide'
    backup = '/docs/' + 'local-sqlite-crm-backup-migration-team-sync-guide'
    links = {
        'scope': ref('https://developers.google.com/workspace/gmail/api/auth/scopes', t('Google 授权范围', 'Google scopes')),
        'drafts': ref('https://developers.google.com/workspace/gmail/api/guides/drafts', t('Gmail 草稿接口', 'Gmail drafts API')),
        'oauth': ref('https://developers.google.com/workspace/gmail/imap/xoauth2-protocol', t('Google 邮件协议认证', 'Google protocol authentication')),
        'exchange': ref('https://learn.microsoft.com/en-us/exchange/clients-and-mobile-in-exchange-online/authenticated-client-smtp-submission', t('Microsoft 租户设置', 'Microsoft tenant settings')),
        'app': ref('https://support.google.com/accounts/answer/185833?hl=en', t('应用专用密码条件', 'App password requirements')),
        'kit': ref('https://github.com/Alexanderhe1212/open-backlink-kit/tree/a7146c7ef9d7ad22986c49ebc410857e92efc111', t('核对 3.4.0 源码', 'Review the 3.4.0 source')),
        'release': ref('https://github.com/Alexanderhe1212/buyer-radar-releases/releases/tag/v5.1.0', t('对照桌面版 v5.1.0', 'Desktop release v5.1.0')),
        'plugin': ref(prefix+site, t('核对浏览器插件版本', 'Check the browser extension')),
        'auditor': ref(prefix+'/products/seo-geo-auditor', t('SEO & GEO 审计工具概览', 'SEO & GEO Auditor overview')),
        'backup': ref(prefix+backup, t('核对数据同步和备份', 'Review sync and backup')),
    }
    checkpoints = (
        ('int-gmail', 'Gmail', t('草稿', 'Drafts'), t('核对 Gmail 草稿编号和保存位置。', 'Verify a draft ID and its location in Gmail.')),
        ('mailbox-compatibility-strip', 'IMAP / SMTP', t('邮箱', 'Mailbox'), t('收件和发件各看一份结果。', 'Check receiving and sending independently.')),
        ('int-whatsapp', 'WhatsApp', t('云服务', 'Cloud service'), t('查业务号码、授权和退订。', 'Review the business number, consent and opt-outs.')),
        ('mcp-server', 'MCP', t('本机扩展', 'Local tools'), t('查看当前版本列出的工具。', 'List the tools in the installed version.')),
    )
    nav = ''.join(
        f'<a href="#{anchor}"><span>{index:02} / {step}</span><strong>{service}</strong><small>{note}</small></a>'
        for index, (anchor, service, step, note) in enumerate(checkpoints, 1)
    )

    accounts = [
        ('int-tencent', t('腾讯企业邮', 'Tencent Exmail'), t('选择与账号匹配的标准或海外预设。', 'Choose the standard or overseas preset for the account.'),
         t('先在企业后台确认客户端权限与地址。', 'Confirm the host and client permission in the admin console.')),
        ('int-netease', t('网易 163 与企业邮', 'NetEase 163 and enterprise mail'),
         t('个人邮箱预设不一定适用于企业邮箱。', 'Personal mail settings may differ from business settings.'),
         t('向管理员核对实际接入地址和认证方式。', 'Ask the administrator for the actual host and authentication method.')),
        ('int-workspace', 'Gmail / Google Workspace',
         t('邮箱预设和 Google 草稿登录各自配置。', 'Configure the mailbox preset separately from Google drafts.'),
         t('核实组织政策与账号资格。不要把普通登录密码填入第三方客户端。', 'Check account eligibility and organization policy. Keep the normal Google sign-in password out of third-party clients.')),
        ('int-outlook', 'Outlook / Microsoft 365',
         t('先区分个人邮箱与组织租户。', 'Identify whether this is a personal account or an organization tenant.'),
         t('组织可能停用 SMTP AUTH 或限制认证方式。保留现有保护，仅在管理员确认兼容时继续。', 'SMTP AUTH or the required authentication method may be restricted. Keep existing controls and proceed only with an approved, compatible method.')),
        ('int-other', t('Zoho、阿里及其他邮箱', 'Zoho, Alibaba and other providers'),
         t('对照账号所在区域、套餐和管理员提供的主机。', 'Use the region, plan and server for the specific account.'),
         t('核对收发地址、端口和加密方式。只收件时选择仅同步。', 'Check both servers, ports and encryption. Choose sync-only when you only need incoming records.')),
    ]
    matrix = ''.join(
        f'<tr id="{anchor}"><th scope="row">{name}</th><td>{how}</td><td>{check}</td></tr>'
        for anchor, name, how, check in accounts
    )
    functions = ''.join(
        f'<li><code class="mcp-name">{tool}</code><span>{t(cn, en)}</span></li>' for tool, cn, en in MCP
    )
    faq = [
        (t('Google 登录成功就能从 CRM 发信吗？', 'Does Google sign-in establish CRM sending access?'),
         t('先看授权的用途。成功保存 Gmail 草稿，只能验证这一次草稿操作。收件与发件路径需要分别核对。', 'Check the scope. Saving a Gmail draft verifies that draft action. Check incoming and outgoing mail separately.')),
        (t('本机保存的凭据一定经过系统加密吗？', 'Are credentials always protected by the operating system?'),
         t('取决于版本和系统服务是否可用。先确认凭据实际存储位置及系统服务状态。不能确认时先暂停添加账号，并检查备份和同步范围。', 'Storage depends on the version and availability of system services. Verify where credentials are kept and whether the service is active. If uncertain, pause account setup and check backup and sync settings.')),
        (t('安装桌面版后，云任务和浏览器插件会自动启用吗？', 'Does the desktop installer activate cloud jobs or the extension?'),
         t('云端服务与浏览器扩展需要分别部署或安装。使用前核对账号、授权范围、版本及日志。', 'The cloud service and browser extension each require setup. Review the account, permissions, version and logs before use.')),
    ]
    questions = ''.join(f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>' for q, a in faq)
    body = f"""
    <!-- kb:BN-F-0209 BN-F-0210 BN-F-0217 BN-F-0220 BN-F-0232 BN-F-0233 BN-F-0234 -->
    <section class="section ix-page">
      <div class="container">
        <nav class="ix-crumb" aria-label="{t('页面路径','Breadcrumb')}"><a href="{prefix or '/'}">{t('首页','Home')}</a> / {t('集成中心','Integrations')}</nav>
        <header>
          <div class="ix-overline">{t('连接核对指南','Connection checklist')}</div>
          <h1>{title}</h1>
          <p class="lead">{summary}</p>
          <p class="ix-meta">Hugo He · {t('更新于','Updated')} {modified} · {links['release']}</p>
        </header>
        <nav class="ix-index" aria-label="{t('按任务查看','Find your task')}">{nav}</nav>
        <div class="ix-section" id="int-gmail">
          <div class="ix-overline">01 / Gmail API</div>
          <h2>{t('先确认草稿保存在哪个账号','Check which account owns the draft')}</h2>
          <p>{t('v5.1.0 的 Google 登录需要配置桌面 OAuth 客户端。应用请求的 <code>gmail.compose</code> 范围可管理草稿和发送邮件。授权前确认账号及权限，避免把它当作只读访问。','Google sign-in in v5.1.0 requires a desktop OAuth client. The requested <code>gmail.compose</code> scope can manage drafts and send email. Check the selected account and grant before proceeding. This scope allows more than read access.')}</p>
          <p>{t('已获授权的团队可用无客户资料的示例，在 Gmail 草稿箱对照账号、主题和草稿编号。检查完就在草稿阶段停下。IMAP 与 SMTP 采用的 XOAUTH2 另有范围，草稿结果不能用于判断两条邮箱通道。','With authorization, use a fictional example and compare the account, subject and draft ID in Gmail. Stop at the draft. IMAP and SMTP use a separate scope for XOAUTH2. A draft result cannot establish either mailbox connection.')}</p>
          <p class="ix-refs">{links['scope']} · {links['drafts']} · {links['oauth']}</p>
        </div>
        <div class="ix-section" id="mailbox-compatibility-strip">
          <div class="ix-overline">02 / IMAP + SMTP</div>
          <h2>{t('收件与发件，分开验证','Verify incoming and outgoing mail separately')}</h2>
          <p>{t('快捷项只填写常用参数。v5.1.0 的普通邮箱连接需核对服务商允许的认证方式。若组织只接受当前客户端不支持的认证，请停止接入，保留组织的安全设置。','A preset fills common settings. The standard v5.1.0 mailbox connection depends on authentication allowed by the provider. If your organization requires a method the client lacks, stop setup and preserve the organization’s controls.')}</p>
          <div class="ix-table" tabindex="0" role="region" aria-label="{t('邮箱配置对照表','Account setup checks')}">
            <table><caption>{t('按邮箱类型核实配置','What to check for each mailbox')}</caption>
              <thead><tr><th scope="col">{t('账号类型','Account')}</th><th scope="col">{t('配置来源','Starting point')}</th><th scope="col">{t('继续前核对','Before proceeding')}</th></tr></thead>
              <tbody>{matrix}</tbody>
            </table>
          </div>
          <p>{t('收件用已知测试消息核对文件夹和时间。发件只查获准的发送记录，将服务器接受、实际收件、自动回复、真人回复分别登记。无法确认是否发出时，先查原邮箱和服务商记录。','For incoming mail, match a known test message to the folder and timestamp. For outbound mail, inspect authorized records. Separate server acceptance, receipt, automatic replies and human replies. Resolve uncertain sends in the original mailbox and provider logs first.')}</p>
          <p class="ix-refs">{links['app']} · {links['exchange']} · {ref(prefix+mail, t('域名认证配置','Domain authentication'))}</p>
        </div>
        <div class="ix-section" id="int-whatsapp">
          <div class="ix-overline">03 / WhatsApp Business</div>
          <h2>{t('单独核对云端服务和退订记录','Check the cloud service and opt-outs')}</h2>
          <p>{t('桌面端可连接用户自己部署的 Cloudflare Worker 和 D1。v5.1.0 会核对 WhatsApp Business 账号及号码。管理员凭据用于桌面与服务端之间的连接，任务所需的号码、内容和状态会进入服务端。','The desktop client can connect to a Cloudflare Worker and D1 deployed by the operator. Version 5.1.0 checks the WhatsApp Business account and phone number. An administrator credential connects the client to the service. Job numbers, content and status travel to that service.')}</p>
          <p>{t('先用虚构数据在隔离环境测试。检查 START 登记、STOP 或退订、消息时效和平台回执。分别核对服务端权限、桌面凭据、访问者和数据保留期限。启用前还需核对现行平台规则与使用许可。','Start with fictional data in an isolated environment. Check START, STOP and opt-out handling, message timing and platform receipts. Review service permissions, desktop credentials, operators and retention. Confirm current platform requirements and permission for the intended use before activation.')}</p>
          <p class="ix-refs">{links['backup']}</p>
        </div>
        <div class="ix-section" id="mcp-server">
          <div class="ix-overline">04 / open-backlink-kit</div>
          <h2>{t('先核对本地 MCP 工具清单','Check the local MCP tool list')}</h2>
          <p>{t('在已核实的 3.4.0 源码目录中运行下方只读命令，核对版本及八项工具。MCP 服务与浏览器插件分开发行，安装其中一项不会配置另一项。','In a verified 3.4.0 checkout, use this read-only command to list the version and eight tools. The MCP server and browser extension ship separately. Installing one does not set up the other.')}</p>
          <pre><code>node ./bin/open-seo-mcp --help</code></pre>
          <p>{t('在客户端配置本地 stdio 服务时，用本机已审核的可执行文件路径并指定私有工作目录。不同品牌分别保管记录。页面检查可能访问网址或保存结果，只使用获准检查的公开页面。','For a local stdio client, point to the reviewed executable and set a private working directory. Keep brand records separate. Page checks can fetch URLs and save results. Use only public pages you are authorized to review.')}</p>
          <ul class="ix-list">{functions}</ul>
          <p class="ix-refs">{links['kit']} · {links['auditor']} · {links['plugin']}</p>
        </div>
        <div class="ix-section ix-faq">
          <h2>{t('常见问题','Frequently asked questions')}</h2>
          {questions}
        </div>
        <div class="ix-footer">
          <a class="btn btn-primary" href="{prefix}/download">{t('查看桌面版与校验方法','Check the desktop release')}</a>
          <a class="btn btn-secondary" href="{prefix}/tools/domain-health-checker">{t('核对域名认证','Check domain authentication')}</a>
        </div>
      </div>
    </section>"""
    return title, summary, body
