"""Render both languages from one inventory. The examples use no customer data."""
from html import escape

# The URL, the buyer's decision and the limit of each result stay together in search and in the page.
TOOLS = [
    ("domain-health-checker", "域名邮箱体检", "Domain health checker",
     "查看域名的邮件记录和未完成的检测。查询超时的项目保留为未知。",
     "See which mail records responded and which checks are incomplete. A timeout leaves the result open."),
    ("mx-smtp-mailbox-verifier", "买家域名 MX 与 Null-MX 核验", "MX and Null-MX mailbox verifier",
     "通过公开 DoH 实时检查买家域名 MX、RFC 7505 空 MX、SPF 查询项与客服工单前缀。",
     "Inspect live MX exchangers, RFC 7505 Null-MX dead-mail records, SPF lookup counts and support-ticket prefixes."),
    ("spf-dmarc-record-generator", "SPF 与 DMARC 草稿", "SPF and DMARC drafts",
     "对照正在使用的发件服务整理记录草稿。请域名管理员核对已有记录。",
     "Prepare a draft for the services you use. Ask your domain administrator to compare it with the current records."),
    ("cold-email-deliverability-checker", "开发信检查", "Email copy review",
     "检查措辞、链接和篇幅。使用匿名文本，分数只反映所列文案规则。",
     "Check wording, links and length on redacted text. The score describes the text rules only."),
    ("ramp-up-calculator", "发信排期试算", "Sending schedule",
     "按当前设置查看计划。实际可用额度以邮箱限制、退订及停发状态为准。",
     "Compare a schedule with your mailbox limits. Keep opt-outs and pauses in force."),
    ("send-time-window-planner", "跨时区时间对照", "Local time planner",
     "核对双方当地时间和日期。需要对方确认的时间请单独核实。",
     "Check the date and local time on each side before agreeing on a meeting or follow-up."),
    ("container-cbm-load-calculator", "装柜与外箱体积", "Carton volume and loading",
     "输入外箱外尺寸和毛重，比较体积、载重与排布。订舱前核实实际箱门和托盘尺寸。",
     "Use outer carton dimensions and gross weight. Compare volume, payload and layout, then check doors and pallets with the carrier."),
    ("export-quote-fob-cif-calculator", "出口报价试算", "Export quote calculator",
     "比较不同成本输入下的估算。以双方确认的费用、保险和运价为准。",
     "Compare the estimate as cost inputs change. Confirm charges, cover and freight with the people quoting them."),
    ("export-crm-tco-calculator", "外贸 CRM 三年总成本计算器", "Export CRM 3-year TCO calculator",
     "按席位、积分包与业务员流动率对比云端按席位订阅与 BuyerNova 一次性本机授权。",
     "Compare 1-year and 3-year per-seat cloud subscriptions and rep turnover against one-time BuyerNova passes."),
    ("b2b-email-subject-line-deliverability-checker", "开发信主题行与长度检测", "B2B subject line deliverability checker",
     "在浏览器内检测 32-52 字符移动端宽度、伪造 Re:/Fwd: 前缀与促销敏感词。",
     "Evaluate 32-52 character mobile width, deceptive Re:/Fwd: prefixes, ALL-CAPS words, and inbox preview truncation."),
    ("spf-lookup-flattening-inspector", "企业邮箱 SPF 十次查询树检测", "SPF 10 DNS lookup tree inspector",
     "支持公开 DoH 递归展开或离线粘贴 TXT，按 RFC 7208 核查 10 次查询上限与双记录冲突。",
     "Inspect RFC 7208 lookup-generating SPF mechanisms via live DoH or offline TXT paste to avoid PermError."),
    ("dmarc-rua-aggregate-xml-reader", "本地浏览器 DMARC XML 报告解析", "Local DMARC RUA XML report viewer",
     "在浏览器本地内存中将 RUA .xml 报告解析为可排序的源 IP 与 SPF/DKIM 对齐表格。",
     "Parse DMARC RUA aggregate .xml files in local browser memory with zero server upload and sort alignment rows."),
    ("icp-incoterms-landed-margin-calculator", "出口 EXW-DDP 到岸毛利与提成计算器", "B2B export EXW-DDP margin calculator",
     "核算 EXW、FOB、CIF、DDP 四档报价、目的国预估关税、业务提成与工厂净利。",
     "Model EXW, FOB, CIF, and DDP quotes, destination customs duty, sales commission, and net factory profit."),
]

QA = [
    ("官网有礼盒，能认定这家公司在采购包装吗？", "Does a gift set on a website prove a brand is buying boxes?",
     "只能据此记录产品匹配。找到负责采购的人，并取得带规格或数量的项目沟通后，再分别记录角色与需求。",
     "It shows product fit. Record a buying role only when verified. A brief with quantities or specifications is a separate signal."),
    ("域名体检通过，能判断邮件进入收件箱吗？", "Does a domain check tell me where a message landed?",
     "体检显示的是查询时能看到的设置。发送、服务器接受、退信和真人回复各自需要记录。",
     "The check shows settings visible at the time of the query. Track attempts, server acceptance, bounces and human replies separately."),
    ("什么时候值得把线索转到 CRM？", "When is a lead ready for a project in the CRM?",
     "先核实公司和联系人。对方明确询问具体产品后，保留原始来源、已知数量和待补规格。下方练习只改动虚构记录。",
     "Verify the company and the contact. For a direct product enquiry, keep the source, requested quantity and missing specifications. The exercise here changes fictional records only."),
]


def build_tools(zh, site, version, date_token, copy_checker):
    prefix = "/zh" if zh else ""
    root = site + prefix
    url = root + "/tools"
    lang = "zh" if zh else "en"

    def t(cn, en):
        return cn if zh else en

    def asset(name):
        return "/assets/" + name + "?v=" + version[name]

    title = t("免费外贸邮箱工具箱：DNS体检与开发信检测", "Free B2B Email Deliverability Tools (DNS & Copy)")
    heading = t("免费外贸邮箱工具箱：DNS 体检、开发信检测与 SEO/GEO 插件", "Free B2B Email Deliverability Tools (DNS & Copy) & SEO/GEO Extension")
    description = t(
        "用虚构线索练习筛选买家，区分客服、媒体和真实项目。免费检查域名邮件记录、复核开发信，按外箱尺寸和毛重对照装柜方案，也能下载工作清单。",
        "Practise qualifying buyer enquiries, review domain records and email copy, or estimate carton loads. Use free export tools and download the checklist.")
    cards, items = [], []
    for i, (slug, cn, en, note_cn, note_en) in enumerate(TOOLS):
        name = t(cn, en)
        path = prefix + "/tools/" + slug
        items.append({"@type": "ListItem", "position": i+1, "name": name, "url": site + path})
        cards.append(f"""<tr>
          <th scope="row"><a href="{path}">{escape(name)} <span aria-hidden="true">↗</span></a></th>
          <td>{escape(t(note_cn, note_en))}</td></tr>""")
    questions = [{"@type": "Question", "name": t(cn, en),
                  "acceptedAnswer": {"@type": "Answer", "text": t(a, b)}} for cn, en, a, b in QA]
    faq = "".join(f'<details><summary>{escape(q["name"])}</summary><p>{escape(q["acceptedAnswer"]["text"])}</p></details>' for q in questions)
    graph = [
        {"@type": "CollectionPage", "@id": url + "#page", "name": heading, "url": url,
         "inLanguage": t("zh-Hans", "en"), "description": description, "isPartOf": {"@id": site + "#org"}},
        {"@type": "ItemList", "name": heading, "itemListElement": items},
        {"@type": "FAQPage", "mainEntity": questions},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type":"ListItem","position":1,"name":t("首页","Home"),"item":root or site},
            {"@type":"ListItem","position":2,"name":t("免费工具","Free Tools"),"item":url}]},
    ]
    file = "buyernova-5-day-export-outreach-playbook" + ("-zh" if zh else "") + ".md"
    body = f"""
    <section class="section bn-hub" id="export-tools">
    <div class="container">
      <div class="bh-lead">
        <p class="bh-caption">{t('BuyerNova 工具与练习','BuyerNova field tools')}</p>
        <h1>{heading}</h1>
        <p>{t('免费外贸邮箱工具箱可检查域名记录、整理 DNS 草稿、复核邮件措辞。若你还没确认对方是否负责采购，先用虚构项目练习判断。需要核价时，可以在下方按外箱尺寸估算装柜量。','Use these free B2B email deliverability tools to check DNS records and review a message draft. If you are still identifying the buyer, try the sample enquiry below. When a real request arrives, the shipping tools can help you check the outer carton size before you quote.')}</p>
        <div class="card" style="margin:16px 0 18px;padding:14px 18px;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;border:1px solid var(--border)">
          <div style="font-size:13.5px;line-height:1.55">
            <strong>{t('网页一次只能查一个域名：','Single web checks stop at one domain:')}</strong>
            {t('用 BuyerNova 本地优先桌面端批量核验 MX/SPF/DMARC，并把已确认买家直接沉淀到本机 SQLite 客户库与 WhatsApp 跟进台账。','Run batch MX/SPF/DMARC verification inside the BuyerNova local-first desktop app and keep verified accounts in your local SQLite CRM.')}
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap">
            <a class="btn btn-primary btn-sm" href="{prefix}/download">{t('下载桌面端 (macOS / Windows) →','Download Desktop App →')}</a>
            <a class="btn btn-secondary btn-sm" href="{prefix}/products/buyer-radar">{t('了解本地 CRM 流程','See Local CRM Workflow')}</a>
          </div>
        </div>
        <nav aria-label="{t('页面目录','On this page')}">
          <a href="#bn-practice">{t('练习判断买家','Review a buyer')}</a>
          <a href="#tool-index">{t('全部工具','All tools')}</a>
          <a href="#dns-evidence">{t('读懂 DNS','DNS results')}</a>
          <a href="#orientation-comparison">{t('装柜对照','Compare loads')}</a>
          <a href="#email-copy-checker">{t('检查文案','Check copy')}</a>
          <a href="#free-to-pro-ecosystem-bridge">{t('网站体检','Website audit')}</a>
          <a href="#export-outreach-playbook">{t('下载清单','Get the checklist')}</a>
        </nav>
      </div>
      <section aria-label="{t('虚构买家项目练习','Fictional buyer exercise')}">
        <h2 class="bh-sr">{t('判断采购角色和项目需求','Buyer roles and project evidence')}</h2>
        <div id="bn-practice" data-lang="{lang}">
          <p>{t('练习需要启用 JavaScript。下方的对照表和手册可直接阅读。','Enable JavaScript to practise. The comparison and checklist are available below.')}</p>
        </div>
      </section>
      <section id="tool-index" class="bh-part">
        <h2>{t('按要解决的问题选择工具','Choose the check you need')}</h2>
        <table>
          <caption>{t('打开工具前，先明确要核实的事。','What each check can tell you')}</caption>
          <thead><tr><th scope="col">{t('打开工具','Open a tool')}</th><th scope="col">{t('输入与判断范围','Inputs and limits')}</th></tr></thead>
          <tbody>{''.join(cards)}</tbody>
        </table>
        <section class="bh-example">
          <figure>
            <svg viewBox="0 0 370 254" width="370" height="254" role="img" aria-label="{t('外箱最长边五十厘米，进深四十厘米，箱高三十厘米。','Carton with length, depth and height measured at the outer faces.')}">
              <g stroke="#194a43" stroke-width="1.8" stroke-linejoin="round">
                <path fill="#fafaf3" d="M42 69 203 69 297 20 136 20Z"/>
                <path fill="#d7ece1" d="M42 69 203 69 203 197 42 197Z"/>
                <path fill="#acd2c2" d="M203 69 297 20 297 148 203 197Z"/>
                <path fill="#e3c699" d="M108 69 202 20 229 20 135 69V98L122 92 108 98Z"/>
              </g>
              <g fill="none" stroke="#194a43" stroke-width="1.4" stroke-linecap="round">
                <path d="M42 205v14m161-14v14M42 212h161M311 20h16m-16 128h16m-8-128v128M210 208l6 12m89-60 6 12m-98 42 95-48"/>
              </g>
              <g fill="#12392f" font-size="18" font-family="system-ui,sans-serif" font-weight="600" text-anchor="middle">
                <text x="123" y="239">50 cm</text>
                <text transform="translate(342 83)rotate(-90)">30 cm</text>
                <text transform="translate(275 214)rotate(-27)">40 cm</text>
              </g>
            </svg>
            <figcaption>{t('外箱模型 · 测量合箱后最外侧的长、宽、高。','Outer carton · Measure the closed box at its widest points.')}</figcaption>
          </figure>
          <div>
          <h3>{t('算例 · 外箱和内盒不能混用','Worked example · Use the shipping carton')}</h3>
          <p>{t('假设 20 个相同的外箱，每个 50 × 40 × 30 cm。先把每条边从厘米换成米，再乘箱数。','Assume 20 identical cartons measuring 50 × 40 × 30 cm. Divide each length in centimetres by 100 to convert it to metres, then multiply by the carton count.')}</p>
          <p>{t('按','Using the')} <a href="https://www.nist.gov/pml/owm/si-units-volume">{t('NIST 体积单位说明','SI volume unit described by NIST')}</a>{t('，本例总体积为',' the total in this example is')} <strong>0.50 × 0.40 × 0.30 × 20 = 1.20 m³</strong>{t('。','.')}</p>
          <p>{t('箱门、可否翻转、托盘和毛重仍可能限制装载。','Door clearance, orientation, pallets and gross weight can still limit a load.')}</p>
          <a href="{prefix}/tools/container-cbm-load-calculator">{t('用装柜计算器核对','Check the example in the calculator')}</a>
          </div>\n        </section>
      </section>
      {copy_checker}
      <section class="bh-part" id="project-review">
        <h2>{t('收到买家线索后，先核实哪几件事？','What should you check before opening a project?')}</h2>
        <p>{t('一家公司可以来自多个页面。先把公开资料放回同一家公司，再评估角色和项目。上方练习中的三家公司各有不同的下一步。','Several sources can point to the same business. Compare the website and organisation first, then review the role and the request. The three fictional companies in the exercise have different next steps.')}</p>
        <ol>
          <li><strong>{t('保留来源。','Keep both sources.')}</strong> {t('Field No. 8 的礼盒页能证明产品匹配。Studio 的退换货页属于同一网站，两条资料归到同一家公司，保留各自的原始用途。','Field No. 8 lists gift sets. The Studio listing points to the same website for returns. Keep the two sources together and preserve the purpose of each channel.')}</li>
          <li><strong>{t('确认联系角色。','Identify the role.')}</strong> {t('Byline Journal 接收媒体投稿。将它留在媒体记录里。只有售后渠道的企业还需要补查采购角色。','Byline Journal invites press releases. Keep it with media contacts. If a brand offers only customer support, look for who actually reviews packaging proposals.')}</li>
          <li><strong>{t('保存明确需求。','Keep the actual request.')}</strong> {t('上方虚构练习的第四条线索 [1] 中，Estuary House 询问两款礼盒，每款 1,200 件。逐款询问产品的长、宽、高和固定方式。不要把总数当成单一款式的数量。','In the fourth fictional brief [1], Estuary House asks about two gift box designs at 1,200 pieces each. Record separate quantities and check the product dimensions and insert requirements for each design.')}</li>
        </ol>
        <p><a href="#bn-practice">{t('[1] 回到买家练习','[1] Review the fictional lead cards')}</a> · {t('演练结束时留下的是一个待补规格的模拟项目。没有得到实物尺寸前，不宜从外盒图片反推内托或报价。','The exercise leaves one fictional project open for missing specifications. A photograph alone cannot establish the insert dimensions for a quote.')}</p>
      </section>
      <section class="bh-part" id="dns-evidence">
        <h2>{t('域名检查没有完整结果时怎么办？','What if a domain check returns only part of the answer?')}</h2>
        <p>{t('先看缺的是记录还是查询结果。DNS 记录说明域名公开声明了什么。特定邮件是否签名要查看那封邮件的原始头信息。查询失败时，请保留检查时间和失败项，在没有新证据前维持未知。','Start by separating a missing record from a failed lookup. DNS describes what a domain publishes. To check whether a particular message was signed, examine that message’s headers. Keep the timestamp and list of incomplete checks so a second review can distinguish a change from a timeout.')}</p>
        <table>
          <caption>{t('检查结果与下一步核实依据','What to check next, by evidence type')}</caption>
          <thead><tr><th scope="col">{t('看到的结果','Observation')}</th><th scope="col">{t('可得出的判断','Interpretation')}</th><th scope="col">{t('复核方法','Follow-up')}</th></tr></thead>
          <tbody>
            <tr><th scope="row"><a href="https://www.rfc-editor.org/rfc/rfc7505.html">Null MX</a></th>
              <td>{t('明确发布的 Null MX 表示该域名不接收邮件。','An explicit Null MX declares that the domain accepts no email.')}</td>
              <td>{t('先确认查的是正确域名。查询超时不能证明存在 Null MX。','Check the exact domain first. A timeout gives no evidence of a Null MX.')}</td></tr>
            <tr><th scope="row"><a href="https://www.rfc-editor.org/rfc/rfc7208.html">SPF</a></th>
              <td>{t('域名发布的策略涉及允许代表它发信的主机。','A published policy describes hosts authorised to send for a domain.')}</td>
              <td>{t('对照当前发件服务查证。记录存在不能证明某封邮件检查通过。','Compare the sending service with the policy. A published string alone cannot establish a message-level pass.')}</td></tr>
            <tr><th scope="row"><a href="https://www.rfc-editor.org/rfc/rfc6376.html">DKIM</a></th>
              <td>{t('常用选择器没有结果，仍有可能使用其他名称。','An empty result for common selectors leaves other selector names open.')}</td>
              <td>{t('核对签名里的域名和选择器，再查询对应位置。','Look up the signing domain and selector from the actual signature before drawing a conclusion.')}</td></tr>
          </tbody>
        </table>
        <h3>{t('离线测试如何复查？','How can you reproduce the classification?')}</h3>
        <p>{t('我们用模拟响应检查了 10 个查询位 [2]。核心三项是 MX、根域 TXT 和 DMARC 策略 TXT，另外七项用于抽查选择器。依次模拟不可用、响应截断和拒绝，其他查询都返回成功但无记录。每类都覆盖全部组合。','We tested ten lookup positions [2]. The core set covers MX, root TXT and DMARC policy TXT. Seven other positions test common selectors. We separately modelled unavailability, a truncated reply and a refusal. For every remaining position the simulated response succeeded with no records.')}</p>
        <p><a href="/assets/dns-synthetic-20261221.csv" download>{t('[2] 下载 3,072 行模拟结果 CSV','[2] Download 3,072 simulated results as CSV')}</a> · {t('2026 年 12 月 21 日离线复核，无真实域名。','Offline review on 21 December 2026. No real domains were queried.')}</p>
        <table>
          <caption>{t('模拟对照 [2] 中，每种故障都有 1,024 个组合。计数为离线模拟，不能推算线上故障率。','Each failure family covers 1,024 combinations in the simulation [2]. Counts describe simulation coverage only.')}</caption>
          <thead><tr><th scope="col">{t('模拟输入','Simulated input')}</th><th scope="col">{t('每类组合数','Cases per family')}</th><th scope="col">{t('工具输出','Tool response')}</th></tr></thead>
          <tbody>
            <tr><th scope="row">{t('全部查询成功','All queries complete')}</th><td>1</td><td>{t('允许计算该样例的分值。结果完整不表示配置正确。','A score is available. A complete result can still describe poor settings.')}</td></tr>
            <tr><th scope="row">{t('缺少部分结果','Partial results')}</th><td>895</td><td>{t('显示未完成的部分，隐藏总分。','Show the incomplete checks and withhold the total score.')}</td></tr>
            <tr><th scope="row">{t('核心项都无响应','No usable core replies')}</th><td>128</td><td>{t('工具提示查询未完成，无总分。','Report that the check could not finish and return no score.')}</td></tr>
          </tbody>
        </table>
        <details><summary>{t('如何读 CSV 里的 mask？','Reading the mask column in the CSV')}</summary>
          <p>{t('从右到左依次为','From right to left the positions represent')} MX, TXT, _dmarc, default, google, selector1, selector2, qq, k1, s1. {t('位值 1 表示模拟该类故障。每组的全成功对照重复一次。一个核心项有答复，也不能替其他项做判断。','A set bit marks that simulated failure. The same complete control appears once per family. One core reply cannot resolve the other checks.')}</p>
        </details>
      </section>
      <section class="bh-part" id="orientation-comparison">
        <h2>{t('允许转向，是否会改变装柜方案？','Can rotating a carton change the container count?')}</h2>
        <p>{t('用相同货物做两次计算。假设有 240 个外箱，每箱 55 × 42 × 230 cm，毛重 39 kg。下表采用','Run the same shipment twice. Assume 240 cartons of 55 × 42 × 230 cm at 39 kg each. The model uses example dimensions from')} <a href="https://www.hapag-lloyd.com/en/services-information/cargo-fleet/container/40-standard-high-cube.html">{t('赫伯罗特 40HQ 参考设备','Hapag-Lloyd’s high-cube specification')}</a>{t('。','.')}</p>
        <p>{t('总体积为 127.512 m³，毛重为 9,360 kg。转向不改变这两项。变化的是能排进每一层的件数以及层数。','The total volume is 127.512 m³ and gross weight is 9,360 kg in both runs. Turning the carton changes how many fit per layer and how many layers the geometry allows.')} <a href="/assets/carton-model-20261221.csv" download>{t('[3] 下载算例和两组排布 CSV','[3] Download both layouts and their inputs (CSV)')}</a></p>
        <table>
          <caption>{t('直立与转向对照 [3]。每柜按同向排列整箱。只计算几何空间和载重。','Uniform carton grids per container [3]. The model checks geometry and payload only.')}</caption>
          <thead><tr><th scope="col">{t('摆放方式','Orientation')}</th><th scope="col">{t('沿长 × 沿宽 × 层','Length × width × layers')}</th><th scope="col">{t('每柜箱数','Cartons per unit')}</th><th scope="col">{t('总柜数','Units needed')}</th></tr></thead>
          <tbody>
            <tr><th scope="row">{t('保持直立','Keep upright')}</th><td>28 × 4 × 1</td><td>112</td><td>3</td></tr>
            <tr><th scope="row">{t('允许转向','Rotation allowed')}</th><td>21 × 1 × 6</td><td>126</td><td>2</td></tr>
          </tbody>
        </table>
        <h3>{t('不同设备的内宽与门高有哪些差异？','How do container widths and doors compare?')}</h3>
        <p>{t('按下方船公司示例，标准柜门高低于此例中直立的外箱高度。即使内部高度足够，这种同向直立装法也不能通过模型的门洞检查。实际设备以承运人确认为准。','In the carrier examples below, the standard door is lower than this upright carton. An internal height check alone would miss that obstruction. Verify the equipment assigned to your booking.')}</p>
        <table>
          <caption>{t('设备对照 [4] · 点击型号核对赫伯罗特设备示例，实际尺寸可能有差异。','Equipment comparison [4] · Open each Hapag-Lloyd example to check the listed dimensions. Actual equipment varies.')}</caption>
          <thead><tr><th scope="col">{t('型号','Type')}</th><th scope="col">{t('内宽','Inside width')}</th><th scope="col">{t('门宽','Door width')}</th><th scope="col">{t('门高','Door height')}</th></tr></thead>
          <tbody>
            <tr><th scope="row"><a href="https://www.hapag-lloyd.com/en/services-information/cargo-fleet/container/20-standard.html">20GP</a></th><td>2,352 mm</td><td>2,340 mm</td><td>2,292 mm</td></tr>
            <tr><th scope="row"><a href="https://www.hapag-lloyd.com/en/services-information/cargo-fleet/container/40-standard.html">40GP</a></th><td>2,352 mm</td><td>2,340 mm</td><td>2,292 mm</td></tr>
            <tr><th scope="row"><a href="https://www.hapag-lloyd.com/en/services-information/cargo-fleet/container/40-standard-high-cube.html">40HQ</a></th><td>2,350 mm</td><td>2,340 mm</td><td>2,597 mm</td></tr>
          </tbody>
        </table>
        <p>{t('单箱宽 588 mm 时，并排四箱需要 2,352 mm [4]。参考 40HQ 的内宽仅为 2,350 mm [4]，即使先不留缝也放不下这一排。请按合箱后最宽处实测，另留作业余量。','For a width check using the examples [4], four cartons at 588 mm each need 2,352 mm side by side. The 40HQ example has just 2,350 mm inside [4]. That row cannot fit, even before allowing clearance. Use the widest measured point of each closed carton and check handling space separately.')}</p>
        <p>{t('用 CSV 中的 tight 行复查，箱长 120 cm、箱高 110 cm，保持直立，单箱毛重 5 kg [3]。宽度从 58.75 cm 增加到 58.76 cm 后，每排少一箱 [3]。零余量的理论排布不能直接作为装载指令。','Review the rows labelled tight in the CSV [3]. Keep the length at 120 cm, height at 110 cm and gross weight at 5 kg [3]. With the cartons upright, increasing the width from 58.75 cm to 58.76 cm costs one position per row [3]. A theoretical fit with zero clearance is not a loading instruction.')}</p>
        <h3>{t('什么时候不能采纳较少的柜数？','When should you reject the smaller count?')}</h3>
        <ul>
          <li>{t('先确认内容物允许侧放。需要始终直立的液体、朝向标记和防护结构可能排除转向。','Check the permitted orientation first. A liquid product, handling mark or support insert may rule out laying the carton on its side.')}</li>
          <li>{t('核实堆码强度和装卸余量。几何排得下六层不能证明底箱承受得住。','Confirm stacking strength and handling clearance. Space for six layers gives no evidence that a bottom carton can carry that load.')}</li>
          <li>{t('向承运人核实实柜内尺寸、门洞和可用载重，另算托盘和加固空间。','Confirm the assigned equipment’s actual internal dimensions, door opening and payload. Allow separately for pallets and securing materials.')}</li>
        </ul>
        <p>{t('如果其中任何条件尚未核实，保留两组估算并列出待确认项。预约订舱前请提供实际排柜图和设备参数。','If any condition is unknown, keep both estimates and list the open questions. Ask for the actual equipment specifications and a loading plan before booking.')}</p>
      </section>

      <section id="free-to-pro-ecosystem-bridge" class="bh-part">
        <h2 id="ecosystemBridgeTitle">{t('核对买家将看到的页面','Check the page a buyer will see')}</h2>
        <p>{t('打开公开产品页，核对规范网址、标题与可见内容，再用实际询问检查产品规格是否容易找到。SEO 与 GEO 检查结果只描述所检查的页面。收录和引用另行核实。','Open a public product page and check the canonical URL, title and visible content. Then look for the specification the buyer asked about. An SEO or GEO check describes the page. Indexing and actual citations need separate evidence.')}</p>
        <div class="bh-links">
          <a href="{prefix}/products/seo-geo-auditor">{t('SEO & GEO 审计工具页','SEO & GEO Auditor page')}</a>
          <a href="https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo">{t('Chrome 商店','Chrome Web Store')}</a>
          <a href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn">{t('Edge 商店','Edge Add-ons')}</a>
          <a href="https://github.com/Alexanderhe1212/open-backlink-kit">{t('源码与 CLI 文档','Source and CLI guide')}</a>
          <a href="https://github.com/Alexanderhe1212/open-backlink-kit/blob/main/SKILL.md">SKILL.md</a>
          <a href="{prefix}/integrations#mcp-server">{t('MCP 用法','MCP setup')}</a>
        </div>
      </section>
      <section class="bh-part"><h2>{t('结果能说明什么？','How to read the results')}</h2>{faq}</section>
      <section id="export-outreach-playbook" class="bh-part">
        <h2 id="eecPlaybookTitle">{t('五天外贸工作清单','Five-day export checklist')}</h2>
        <p>{t('从核对发件域名到记录真实询盘。手册可直接下载，不必填写邮箱。','From checking the sending domain to recording an enquiry. Download the checklist without giving an email address.')}</p>
        <a id="bnPlaybookDownloadBtn" class="btn btn-primary" href="/assets/{file}" download="{file}">{t('下载工作清单 (.md)','Download checklist (.md)')}</a>
        <form id="bnPlaybookEmailForm" action="/api/contact" method="post" hidden data-lang="{lang}">
          <label for="bnPlaybookEmail">{t('也可申请邮件副本','Or request a copy by email')}</label>
          <input type="text" name="_gotcha" hidden tabindex="-1" autocomplete="off">
          <div><input id="bnPlaybookEmail" name="email" type="email" required maxlength="200" autocomplete="email" placeholder="name@example.com">
          <button type="submit" class="btn btn-secondary" id="bnPlaybookEmailSubmit">{t('登记申请','Request a copy')}</button></div>
          <small>{t('仅在提交时将工作邮箱发给 BuyerNova 处理此请求。','Submitting shares the address with BuyerNova to process this request.')} <a href="{prefix}/privacy">{t('隐私说明','Privacy')}</a></small>
        </form>
        <p id="bnPlaybookStatus" role="status"></p>
      </section>
      <section id="next-step-crm-strip" class="bh-part">
        <h2>{t('准备好处理真实项目了吗？','Ready to review your own projects?')}</h2>
        <p>{t('练习记录留在当前页面。使用桌面端前，请先查看版本、系统要求和本地数据说明。','Practice records stay on this page. Before using the desktop app, check the version, system requirements and local data guidance.')}</p>
        <div class="bh-links">
          <a href="{prefix}/download">{t('下载安装包','Desktop downloads')}</a>
          <a href="{prefix}/products/buyer-radar">{t('桌面版功能','Desktop features')}</a>
          <a href="{prefix}/activate?plan=trial">{t('试用与激活','Trial and activation')}</a>
          <a href="{prefix}/pricing">{t('价格','Plans')}</a>
          <a href="{prefix}/docs">{t('操作文档','Guides')}</a>
          <a href="{prefix}/glossary">{t('术语表','Glossary')}</a>
        </div>
        <p class="bh-date">{t("作者 ","By ")}<a rel="author" href="{prefix}/about">Hugo He</a> · {t("更新于","Updated")} {date_token}</p>
      </section>
    </div>
    </section>
    <script defer src="{asset('lead-practice.js')}"></script>
    <script defer src="{asset('tools-hub.js')}"></script>
    """
    return title, description, body, graph
