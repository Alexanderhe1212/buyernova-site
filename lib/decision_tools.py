"""Static content and accessible input markup for the two bilingual decision tools."""
import hashlib
from html import escape
from pathlib import Path


def faq_block(pairs, zh):
    title = "常见问题" if zh else "Frequently asked questions"
    return ('<section class="dt-guide"><h2>' + title + '</h2><div class="faq-list">' +
            ''.join(f'<details class="faq-item"><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
                    for q, a in pairs) + '</div></section>')


def faq_schema(pairs):
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
        for q, a in pairs]}


def cbm_content(zh, pfx, lastmod):
    def t(cn, en):
        return cn if zh else en

    title = t("免费集装箱 CBM 计算器与 LCL 拼箱、FCL 整柜对比", "Free Container CBM Calculator for LCL and FCL")
    description = t(
        "使用集装箱 CBM 计算器，根据实测外箱尺寸、毛重和箱数估算总体积、计费吨、柜门净空与单柜箱数。可填入同航线拼箱和整柜报价做对比，在浏览器本地下载 CSV。",
        "Use this container CBM calculator to check carton volume, weight, door fit and LCL versus FCL rates. Export your assumptions and results as a CSV.")
    faq = [
        (t("外箱尺寸应该怎么量？", "Which dimensions go into the CBM calculator?"),
         t("量封箱后外箱最外侧的长、宽、高，包含鼓包和突出部位。毛重包含产品、内托和箱材。若货代按托盘计费，请另外取得整托尺寸和毛重。",
           "Measure the widest outside points of the closed carton, including any bulge. Weigh the packed carton with its inserts. Ask for the packed pallet dimensions and gross weight separately when the forwarder rates pallets.")),
        (t("体积能放下，为什么结果却提示放不进？", "Why can a carton fail even if there is spare volume?"),
         t("直立运输时，单箱可能高于柜门。即使能进门，也只能按整箱计数。请先核实允许的摆放方向，不能侧放的产品应勾选保持直立。",
           "An upright carton may be taller than the door. Even when it clears the opening, only whole cartons fit along each axis. Keep upright selected for products that cannot safely travel on their side.")),
        (t("怎样比较拼箱和整柜的费用？", "When should I compare LCL with FCL?"),
         t("让货代按同一航线、日期、币种和交接范围列出两种方案，再补齐两端操作、提送、最低计费和附加费。工具只对比输入的主运费。",
           "Request both prices for the same lane, date, currency and handover points. Compare local handling, collection, delivery, minimums and surcharges separately. This tool compares the entered main freight charges only.")),
        (t("下载表格后会同步给业务员吗？", "Who receives my calculation?"),
         t("箱规、运价和计算结果留在当前浏览器。点击下载后，您可以自行选择是否把表格附到客户档案。修改输入后请重新导出。",
           "Carton dimensions, rates and results stay in this browser. Download a CSV and choose whether to attach it to a customer record. Export again after changing the inputs.")),
    ]
    specs = [
        ("l", "cbmLen", t("外箱长 · cm", "Length · cm"), 50, 2500),
        ("w", "cbmWid", t("宽 · cm", "Width · cm"), 40, 2500),
        ("h", "cbmHei", t("高 · cm", "Height · cm"), 35, 2500),
        ("kg", "cbmWeight", t("单箱毛重 · kg", "Gross kg per carton"), 18, 100000),
        ("n", "cbmQty", t("总箱数", "Cartons"), 260, 1000000),
        ("lcl", "cbmLclRate", "LCL · USD / W/M", "", 1000000),
        ("gp", "cbm20Quote", t("20GP · 美元 / 柜", "20GP · USD / unit"), "", 10000000),
        ("std", "cbm40Quote", t("40GP · 美元 / 柜", "40GP · USD / unit"), "", 10000000),
        ("hq", "cbm40HqQuote", t("40HQ · 美元 / 柜", "40HQ · USD / unit"), "", 10000000),
    ]

    def field(item):
        key, ident, label, default, cap = item
        step = "1" if key == "n" else "0.01"
        extra = 'required' if default != '' else 'placeholder="—"'
        return (f'<div><label for="{ident}">{label}</label>'
                f'<input id="{ident}" type="number" value="{default}" min="{step}" max="{cap}" '
                f'step="{step}" inputmode="{"numeric" if key == "n" else "decimal"}" '
                f'data-input="{key}" aria-describedby="cbmStatus" {extra}></div>')

    markup = [field(item) for item in specs]
    buttons = ''.join(
        f'<button type="button" data-cbm-preset="{key}">{name}</button>'
        for key, name in [
            ("consumer", t("日用品", "Homeware")), ("hardware", t("五金", "Hardware")),
            ("textiles", t("纺织品", "Textiles")), ("electronics", t("电子配件", "Electronics"))])
    numbers = ''.join(
        f'<div><dt>{lbl}</dt><dd id="cbmOut{key}"></dd></div>' for key, lbl in [
            ("Single", t("单箱体积", "Per carton")), ("Total", t("总体积", "Total volume")),
            ("Weight", t("总毛重", "Gross weight")), ("Wm", t("拼箱计费吨", "LCL units"))])
    sources = 'https://www.hapag-lloyd.com/en/services-information/cargo-fleet/container/'
    freight = 'https://www.freightos.com/freight-resources/what-is-lcl-shipping-the-complete-guide/'
    load_version = hashlib.sha256((Path(__file__).resolve().parents[1] / 'public/assets/load-estimate.mjs').read_bytes()).hexdigest()[:10]
    fleet = ''.join(
        f'<tr><th scope="row"><a href="{sources}{url}.html">{name}</a></th><td>{inner}</td><td>{door}</td><td>{kg}</td></tr>'
        for url,name,inner,door,kg in [
            ('20-standard','20GP','5,900 × 2,352 × 2,395','2,340 × 2,292','28,130'),
            ('40-standard','40GP','12,032 × 2,352 × 2,395','2,340 × 2,292','28,750'),
            ('40-standard-high-cube','40HQ','12,032 × 2,350 × 2,700','2,340 × 2,597','28,600')])
    body = f"""
        <div class="dt-head">
          <h1>{title}</h1>
          <p>{t('集装箱 CBM 计算器用封箱后的长、宽、高和箱数计算总体积，再结合毛重、柜门和整箱排布估算柜数。输入同一航线的拼箱与整柜价格后，可以比较主运费，并把箱规与计算依据一起保存。','The container CBM calculator multiplies the outside dimensions of a packed carton by the carton count to find shipment volume. It checks the door opening, whole-carton layout and weight limit before estimating units. Enter comparable LCL and FCL rates to compare main freight.')}</p>
          <p class="dt-by">{t('由','By')} <a href="{pfx}/about">BuyerNova</a> · {t('更新于','Updated')} <time datetime="{lastmod}">{lastmod}</time></p>
        </div>
        <div class="dt-calc" id="bnCbmCalc" data-zh="{int(zh)}">
          <aside class="dt-inputs">
            <h2>{t('这批货怎么装？','What are you shipping?')}</h2>
            <p class="dt-small">{t('切换示例会重置所有输入','Choose a sample to reset all inputs')}</p>
            <div class="dt-presets">{buttons}</div>
            <div class="dt-fields dt-3">{''.join(markup[:3])}</div>
            <div class="dt-fields">{''.join(markup[3:5])}</div>
            <label class="dt-upright"><input type="checkbox" checked id="cbmUpright">{t('保持直立，只在底面旋转','Keep cartons upright')}</label>
            <details class="dt-rates" open>
              <summary>{t('填写货代报价（可选）','Enter forwarder rates (optional)')}</summary>
              <div class="dt-fields">{''.join(markup[5:])}</div>
            </details>
          </aside>
          <div class="dt-results">
            <div class="dt-by" id="cbmScenario"></div>
            <dl class="dt-numbers">{numbers}</dl>
            <div class="dt-scroll" tabindex="0" role="region" aria-label="{t('装柜与费用对比','Freight comparison')}">
              <table><thead><tr><th>{t('方案','Mode')}</th><th>{t('单柜上限','Cartons per unit')}</th><th>{t('用量 / 平均容积占比','Units / volume fill')}</th><th>{t('主运费','Freight')} · USD</th></tr></thead>
                <tbody id="cbmFillBody"></tbody></table>
            </div>
            <h3 id="cbmVerdictTitle"></h3><p class="dt-small" id="cbmVerdictDesc"></p>
            <p class="dt-small" id="cbmLimits">{t('按同尺寸、可堆叠、整箱同向排列估算。未扣除托盘、加固和操作间隙，未计两端费用与最低收费。订舱前核对箱型、实际限重和堆叠承压。','This grid assumes identical stackable cartons facing one way. Allow for pallets, securing and clearance. Local charges and minimums are excluded. Confirm equipment, permitted weight and stacking strength before booking.')}</p>
            <div class="dt-actions"><button class="btn btn-primary" id="cbmExport" disabled>{t('保存测算表 CSV','Download estimate CSV')}</button>
            <button class="btn btn-secondary" id="cbmCopyBtn" disabled>{t('复制摘要','Copy summary')}</button></div>
            <p role="status" id="cbmStatus"></p>
            <noscript>{t('启用 JavaScript 即可计算，下方有可手算的示例。','Enable JavaScript for calculations or follow the example below.')}</noscript>
          </div>
        </div>
        <script type="module" src="/assets/load-estimate.mjs?v={load_version}"></script>
        <section class="dt-guide dt-split">
          <div>
            <h2>{t('怎样复算计费吨和运费临界点？','How do I check the W/M charge?')}</h2>
            <p>{t('把外箱尺寸统一换成米，长乘宽乘高得到单箱立方数，再乘箱数。按','Convert carton dimensions to metres. Multiply length by width, height and carton count. For a')} <a href="{freight}">{t('拼箱 W/M 计费约定','weight-or-measure tariff')}</a>{t('，总体积（立方米）与总毛重（公吨）取较大值。',' compare cubic metres with gross metric tonnes and use the larger number.')}</p>
            <p>{t('只需一柜且报价范围一致时，整柜价除以每计费吨的拼箱价就是主运费打平点。重货要用计费吨比较，不能直接用体积代替。','When one container fits, divide its quote by the LCL unit price for the freight parity point. Compare it to chargeable units. A dense shipment can be weight-rated even when it takes up very little space.')}</p>
          </div>
          <figure><img src="/assets/carton-clearance.svg" width="660" height="376" loading="lazy" decoding="async" alt="{t('同一纸箱与集装箱柜门的横向及高度净空示意','Packed carton aligned with the width and height of a container doorway')}">
          <figcaption>{t('先量外箱，再核对进门方向和柜内排布。图示不按比例。','Measure the sealed carton, then check the door and the interior layout. Diagram not to scale.')}</figcaption></figure>
        </section>
        <section class="dt-guide dt-example">
          <h2>{t('计算示例 · 以日用品为例怎么核对货代报价？','Worked example · How can I check a homeware quote?')}</h2>
          <p>{t('以下均为假设输入，方便您复算。选“日用品”后，50 × 40 × 35 cm 的单箱体积为 0.07 m³，260 箱合计 18.2 m³。若每箱重 18 kg，总毛重为 4.68 公吨，因此按 18.2 计费吨算。','These are illustrative inputs. Choose Homeware. A carton measuring 50 × 40 × 35 cm occupies 0.07 m³. For 260 cartons that gives 18.2 m³. At 18 kg per carton, gross weight is 4.68 tonnes, so the chargeable quantity is 18.2 W/M.')}</p>
          <p>{t('假设拼箱单价为 85 美元，单柜报价为 1,450 美元，主运费分别为 1,547 与 1,450 美元。两者只差 97 美元，目的港费用可能改变选择。请用货代的有效报价替换这些假设。','Try a hypothetical $85 per W/M and $1,450 per 20GP. The main freight works out to $1,547 for LCL and $1,450 for one container. A $97 difference could disappear after destination fees. Replace both rates with current quotes before choosing.')}</p>
        </section>
        <section class="dt-guide">
          <h2>{t('装柜计算用了哪些设备尺寸？','Which equipment does this model use?')}</h2>
          <div class="dt-scroll" tabindex="0" role="region" aria-label="{t('参考柜型尺寸','Reference equipment dimensions')}">
            <table><thead><tr><th>{t('柜型与来源','Type and source')}</th><th>{t('内长 × 宽 × 高','Inside L × W × H')} · mm</th><th>{t('门宽 × 高','Door W × H')} · mm</th><th>{t('设备载重','Payload')} · kg</th></tr></thead><tbody>{fleet}</tbody></table>
          </div>
          <p class="dt-small">{t('资料来源为 Hapag-Lloyd 的示例设备表，点击各柜型查看。实际箱体和运输路线的限重可能更低。','Source material comes from the Hapag-Lloyd example specifications linked in each row. The assigned unit and route may allow less weight.')}</p>
        </section>
        <section class="dt-guide dt-next">
          <h2>{t('需要把这次测算留给同事？','How do I keep this with a customer project?')}</h2>
          <ol>
            <li>{t('下载 CSV，注明航线与报价有效期。','Save the CSV and add the lane and quote expiry date.')}</li>
            <li>{t('列出尚未包含的起运港、目的港和内陆运输费用。','List any origin, destination or inland charges still missing.')}</li>
            <li>{t('在对应客户档案里手动附上表格。换箱规时另存一版，保留原报价。','Attach the file to the customer record in BuyerNova. Save a separate revision for new carton dimensions.')}</li>
          </ol>
          <a href="{pfx}/download">{t('查看安装步骤和文件校验方法','View installation and file checks')} →</a>
        </section>
    """
    return title, description, faq, body


RESOURCES = {
    # code, plan, event, receipt context, page, labels (ZH, EN)
    "cbm": ("container-packing-template", "container_cbm_template", "Container packing template",
            "container-cbm-load-calculator", "申请装箱单模板", "Request a packing list template"),
    "dhc": ("dns-fix-checklist", "dns_checklist", "DNS checklist",
            "domain-health-checker", "申请域名检查清单", "Request the DNS checklist"),
    "ecc": ("cold-email-templates", "cold_email_templates", "Email template pack",
            "cold-email-deliverability-checker", "申请纯文本开发信模板", "Request plain-text email templates"),
    "dg":  ("spf-dmarc-records", "spf_dmarc_records", "SPF and DMARC setup checklist",
            "spf-dmarc-record-generator", "申请 SPF 与 DMARC 配置清单", "Request an SPF and DMARC setup checklist"),
    "ru":  ("ramp-up-schedule-checklist", "ramp_up_schedule", "Six-week planning checklist",
            "ramp-up-calculator", "申请六周排期复核清单", "Request a six-week review checklist"),
    "fq":  ("fob-cif-quote-template", "fob_cif_template", "FOB and CIF quote template",
            "export-quote-fob-cif-calculator", "申请 FOB 与 CIF 报价模板", "Request an FOB and CIF quote template"),
    "mxv": ("mx-null-mx-triage-checklist", "mx_verifier_checklist", "MX and Null-MX verification checklist",
            "mx-smtp-mailbox-verifier", "申请买家域名发信前核验清单", "Request the pre-send MX triage checklist"),
    "tco": ("export-crm-tco-worksheet", "crm_tco_worksheet", "Export CRM 3-year TCO worksheet",
            "export-crm-tco-calculator", "申请外贸 CRM 三年预算对比表", "Request the 3-year export CRM TCO worksheet"),
    "slc": ("b2b-subject-line-checklist", "subject_line_checklist", "B2B subject line deliverability checklist",
            "b2b-email-subject-line-deliverability-checker", "申请外贸开发信主题行核对清单", "Request the B2B subject line checklist"),
    "spfi": ("spf-10-lookup-audit-sheet", "spf_lookup_audit", "SPF 10-lookup tree audit checklist",
             "spf-lookup-flattening-inspector", "申请 SPF 十次查询树自查清单", "Request the SPF 10-lookup audit checklist"),
    "rua": ("dmarc-rua-alignment-guide", "dmarc_rua_guide", "DMARC RUA XML alignment checklist",
            "dmarc-rua-aggregate-xml-reader", "申请 DMARC RUA 对齐排查表", "Request the DMARC RUA alignment checklist"),
    "ddp": ("incoterms-ddp-margin-sheet", "incoterms_ddp_sheet", "EXW FOB CIF DDP margin worksheet",
            "icp-incoterms-landed-margin-calculator", "申请 EXW-DDP 到岸毛利核价表", "Request the EXW-DDP margin worksheet"),
}


def request_form(zh, code):
    plan, event, topic, slug, cn, en = RESOURCES[code]
    path = ('/zh' if zh else '') + '/tools/' + slug
    return f"""
    <form id="{code}LeadForm" data-resource="{code}" data-event="{event}" class="dt-form" method="post" action="/api/contact">
      <label for="{code}LeadEmail">{cn if zh else en}</label>
      <input type="text" name="_gotcha" tabindex="-1" hidden autocomplete="off">
      <input type="hidden" name="plan" value="{plan}">
      <input type="hidden" name="page_lang" value="{'zh' if zh else 'en'}">
      <input type="hidden" name="message" value="{topic} requested from {path}">
      <input required name="email" autocomplete="email" type="email" maxlength="200" id="{code}LeadEmail"
        placeholder="name@company.com" aria-describedby="{code}LeadNote">
      <button type="submit" class="btn btn-secondary" id="{code}LeadSubmit">{'提交申请' if zh else 'Submit request'}</button>
      <small id="{code}LeadNote">{'选填。提交会登记工作邮箱和申请项目，不含计算器输入。收到工单号只表示申请已保存，无法确认邮件已送达。' if zh else 'Optional. We record the work email and request, excluding tool inputs. A ticket ID confirms storage only. It does not confirm email delivery.'} <a href="{'/zh/privacy' if zh else '/privacy'}">{'隐私说明' if zh else 'Privacy'}</a></small>
      <small id="{code}LeadStatus" role="status"></small>
    </form>"""


def dns_content(zh, pfx, lastmod):
    def t(cn, en):
        return cn if zh else en

    title = t("免费域名邮箱体检与 MX / SPF / DKIM / DMARC 检测", "Free Domain Email Health Checker for MX, SPF, DKIM and DMARC")
    desc = t("用域名邮箱体检工具核对公开的 MX、SPF、DKIM 和 DMARC 记录。查看本次查询时间、缺失项与未知项，并按邮件原文复核发件人认证结果。无需输入邮箱密码或客户名单。",
             "Use the domain email health checker to inspect MX, SPF, DMARC and common DKIM selectors. Compare public DNS with a message you already received.")
    intro = f"""
        <div class="dt-head">
          <h1>{title}</h1>
          <p>{t('域名邮箱体检会检查公开的 MX、SPF、DMARC 和常见 DKIM 选择器。输入自己管理的发件域名，先核对查询时间和记录，再用一封已收到的邮件检查实际签名和发件人域名对齐情况。单看分数无法判断邮件是否进箱。','The domain email health checker reads public MX, SPF and DMARC records and checks common DKIM selectors. Enter a domain you manage, review the returned records, then check authentication on a message you already received. The score cannot predict inbox placement.')}</p>
          <p class="dt-by">{t('由','By')} <a href="{pfx}/about">BuyerNova</a> · {t('更新于','Updated')} <time datetime="{lastmod}">{lastmod}</time></p>
        </div>"""
    faq = [
        (t("检查域名需要登录邮箱吗？","Do I need to sign in to my mailbox?"),
         t("不用。检查会把公开域名提交到本站接口，接口向 Cloudflare 查询 DNS。请只输入域名，切勿提供密码、邮件内容或客户名单。","No. The site sends the domain to its lookup endpoint, which queries Cloudflare DNS. Enter only a domain. Keep passwords, message content and customer lists private.")),
        (t("没有找到 DKIM 就代表没签名吗？","What if the checker finds no DKIM key?"),
         t("这里仅检查部分常见选择器。请打开一封由该域名发出的已收邮件，在 DKIM-Signature 字段核实 s= 和 d=，再请管理员核查对应记录。","This check samples common selectors. Inspect s= and d= in the DKIM-Signature header of an existing message from your domain. Ask the administrator to verify the matching record.")),
        (t("为什么有时不显示总分？","Why is there no score?"),
         t("超时、被拒绝和响应截断都会留下未知项。先复查，确认解析服务返回完整结果后再考虑是否调整配置。","A timeout, refusal or truncated DNS answer leaves a gap. Retry the lookup and verify an authoritative response before deciding whether anything needs changing.")),
        (t("拿到高分后还要看什么？","What else should I check after a high score?"),
         t("核对已收邮件原文里的 SPF、DKIM 和 DMARC 结果。发件身份、收件人意愿和实际投递结果仍需分别判断。","Look at SPF, DKIM and DMARC results in the received message. Sender identity, recipient permission and actual delivery each need their own evidence.")),
    ]
    rows = [
        ("MX", "7505",t("收件路由是否符合预期","Inbound routing"),
         t("空 MX 表明该域名声明不接收邮件。请核实是否用错收件域名。","A null MX declares that the domain accepts no mail. Confirm the intended receiving domain.")),
        ("SPF", "7208",t("哪些服务可代表域名发送","Authorized sending hosts"),
         t("与管理员维护的发件服务清单核对，再检查实际邮件的 SPF 判定。","Compare with your administrator’s service list and an actual SPF result.")),
        ("DKIM", "6376",t("常见选择器下的公开记录","Public selector records"),
         t("从邮件原文取得签名域和选择器。自定义选择器可能未被本工具检查。","Find the signing domain and selector in the header. A custom selector may be outside this check.")),
        ("DMARC", "9989",t("发件人域名的策略与对齐","Policy and alignment"),
         t("核对可见 From 域名与通过认证的 SPF 或 DKIM 域名是否对齐。","Check whether the visible From domain aligns with a passing SPF or DKIM identity.")),
    ]
    table = ''.join(f'<tr><th scope="row"><a href="https://www.rfc-editor.org/rfc/rfc{num}.html">{tag}</a></th><td>{scope}</td><td>{check}</td></tr>'
                    for tag,num,scope,check in rows)
    guide = f"""
        <section class="dt-guide">
          <h2>{t('哪些结果需要发件管理员复核？','Which results need a mail administrator?')}</h2>
          <div class="dt-scroll" tabindex="0" role="region" aria-label="{t('邮件认证检查表','Authentication checklist')}">
          <table><thead><tr><th>{t('记录与规范','Record')}</th><th>{t('观察项','What to inspect')}</th><th>{t('下一步','Next check')}</th></tr></thead>
          <tbody>{table}</tbody></table></div>
          <p class="dt-small">{t('各项链接指向协议原文。查询工具按','Each record links to its standard. This tool reads')} <a href="https://developers.cloudflare.com/1.1.1.1/encryption/dns-over-https/make-api-requests/dns-json/">Cloudflare DNS JSON</a> {t('中的状态与截断标记区分查询结果。','status and truncation indicators to distinguish a negative answer from an incomplete lookup.')}</p>
        </section>
        <section class="dt-guide dt-split">
          <div>
            <h2>{t('怎样从一封邮件核对真实认证结果？','How do I verify a real message?')}</h2>
            <p>{t('打开一封已收到的业务邮件，按','Open a message already received in Gmail and follow')} <a href="https://support.google.com/mail/answer/29436?hl={'zh-Hans' if zh else 'en'}">{t('Gmail 原始邮件查看步骤','the Gmail header instructions')}</a>{t('查看原文。在收件服务商写入的 Authentication-Results 中逐项核对，保留检查时间和结果，完整邮件头留在本机。','. Read the recipient server’s Authentication-Results. Keep the time and findings for your team. Keep the full header private.')}</p>
            <p>{t('例如，域名能查到 DKIM 记录，但邮件用的是另一个选择器。此时应先核实实际签名，再按','For example, the tool may find a published key while the message uses another selector. Verify the signing identity and compare it with')} <a href="https://support.google.com/a/answer/81126?hl={'zh-Hans' if zh else 'en'}">{t('Google 发件人指南','Google’s sender guidelines')}</a>{t('核对对齐要求。',' for alignment requirements.')}</p>
          </div>
          <figure><img src="/assets/authentication-evidence.svg" loading="lazy" decoding="async" width="660" height="330" alt="{t('左边为公开 DNS 记录，右边为收件时产生的认证结果，需分别核对','DNS records on the left and received message evidence on the right')}">
            <figcaption>{t('左侧查记录，右侧查实际邮件。示意图不代表任何域名的检测结果。','Read DNS on the left and the received message on the right. Illustrative fields only.')}</figcaption></figure>
        </section>
        <section class="dt-guide">
          <h2>{t('SPF 十次 DNS 查询上限（RFC 7208 §4.6.4）与 RFC 8058 一键退订自查','SPF 10-Lookup Limit (RFC 7208 Section 4.6.4) & RFC 8058 One-Click Unsubscribe Readiness')}</h2>
          <p>{t('除了上面四项公开 DNS 记录，Gmail 与 Yahoo 批量发件规则还重点核查两项极易被忽略的工程门槛：一是 ','Beyond the four DNS cards above, Gmail and Yahoo sender rules enforce two technical gates that DNS presence alone cannot establish: first, ')}<a href="https://www.rfc-editor.org/rfc/rfc7208.html#section-4.6.4">RFC 7208 §4.6.4</a>{t(' 规定一次 SPF 评估过程中触发 DNS 查询的机制（含嵌套 include、a、mx、ptr、exists、redirect）总计不得超过 10 次，超限直接返回 PermError；二是 ',' caps DNS-querying SPF mechanisms (including nested include, a, mx, ptr, exists, and redirect terms) at 10 total lookups before returning PermError; second, ')}<a href="https://www.rfc-editor.org/rfc/rfc8058">RFC 8058</a>{t(' 要求营销与开发外联邮件头同时包含 HTTPS 退订链接的 List-Unsubscribe 与 List-Unsubscribe-Post: List-Unsubscribe=One-Click，且两者必须被同一条有效 DKIM-Signature 的 h= 字段签名覆盖。',' requires outbound marketing headers to include an HTTPS List-Unsubscribe URI plus List-Unsubscribe-Post: List-Unsubscribe=One-Click, with both headers covered inside the message DKIM-Signature h= tag.')}</p>
          <p class="dt-small">{t('下一步配套自查：','Next verification steps: ')}<a href="{pfx}/docs/spf-10-dns-lookup-limit-rfc-8058-one-click-unsubscribe-guide">{t('SPF 十次查询上限与 RFC 8058 配置实操指南','SPF 10-Lookup Limit & RFC 8058 Setup Playbook')}</a> · <a href="{pfx}/tools/cold-email-deliverability-checker#eccHeaders">{t('粘贴脱敏邮件头核对一键退订格式','Test Redacted One-Click Unsubscribe Headers')}</a> · <a href="{pfx}/tools/mx-smtp-mailbox-verifier">{t('检测买家域名 MX 与 Null-MX','Verify Buyer Domain MX & Null-MX')}</a>。</p>
        </section>
        <section class="dt-guide dt-next">
          <h2>{t('怎样留给同事复查？','How do I hand this off to a colleague?')}</h2>
          <ol>
            <li>{t('复制摘要，标明查询日期和未返回结果的记录。','Copy the summary and note the check date and any missing responses.')}</li>
            <li>{t('在本机核对一封实际邮件，记录已核实的结果和复查日期。','Review an actual message locally. Keep the confirmed findings and the next check date.')}</li>
            <li>{t('在 BuyerNova 客户备注中只记录必要的业务结论。此检查不连接邮箱或修改 DNS。','Keep only the business conclusion in your BuyerNova notes. This check does not access your mailbox or change DNS.')}</li>
          </ol>
          <a href="{pfx}/download">{t('查看桌面版安装步骤和校验值','Check desktop installation steps and checksums')} →</a>
        </section>
    """
    return title,desc,faq,intro,guide


def activation_guide(zh,pfx,lastmod):
    def t(cn,en):
        return cn if zh else en

    sections = [
        (t('已打开结账页','Checkout opened'), t('先看套餐、应付金额和币种','Check the plan, price and currency'), t('需要改套餐时先返回，确认没有已完成的付款','Return to choose a different plan if needed. Check for an existing payment before retrying.')),
        (t('已付款，页面仍在处理','Receipt available, order processing'), t('保留收据并等待订单核对','Keep the receipt while the order is checked'), t('请勿重复付款。若状态未更新，请通过支持渠道核对订单。','Avoid paying again. Ask support to check the order if its status does not update.')),
        (t('已显示 BNO 口令','BNO pass available'), t('在准备使用的电脑上打开 BuyerNova','Open BuyerNova on the intended computer'), t('把口令粘贴到软件激活框，在软件内查看授权状态。','Paste the pass into the activation field and check the license status in the app.')),
        (t('激活未成功','Activation unsuccessful'), t('记录系统版本和错误提示','Note the OS and exact error'), t('请先核实账号和设备，向客服说明发生问题的步骤。','Check the account and device. Tell support which step failed.')),
    ]
    rows=''.join('<tr><th scope="row">'+s+'</th><td>'+a+'</td><td>'+b+'</td></tr>' for s,a,b in sections)
    faq=[
        (t('购买前一定要填写设备号吗？','Do I need a machine code to buy?'),
         t('在线结账可以把设备号留空。选择预先绑定时，请从实际使用的电脑复制 BRM 设备号。若您不确定使用哪台电脑，请先联系团队确认。','You may leave the machine field blank at online checkout. If you choose to pre-bind a device, copy the BRM code from the intended computer. Confirm which device your team will use before binding.')),
        (t('收据和激活口令有什么区别？','Can I paste the receipt into the desktop app?'),
         t('收据供对账使用。桌面端需要订单确认后提供的激活口令或对应授权码。请在本机激活界面核实套餐和状态。','Keep the receipt for accounting. The app expects the activation pass or license code issued for the confirmed order. Review the plan and status on the desktop after activation.')),
        (t('同事需要换电脑时应该怎么做？','What if a colleague is moving to another computer?'),
         t('先核实当前套餐、已绑定设备和剩余换机次数，再按软件里的换机说明操作。请勿把团队口令放进共享工单或公开聊天。','Check the plan, registered devices and available transfers before using the desktop transfer controls. Keep the pass out of shared support tickets and public conversations.')),
        (t('找不到付款后的页面怎么办？','What if I closed the payment page?'),
         t('先检查购买时提供的邮箱和收据。若仍找不到激活信息，请通过本站支持渠道提供套餐、付款时间和脱敏后的订单参考信息。','Check the purchase inbox and receipt. If you cannot locate the activation details, contact support with the plan, payment time and a redacted order reference.')),
    ]
    guide=f"""
        <section class="dt-guide">
          <h2>{t('如何确认购买和激活进行到了哪一步？','Which step has completed?')}</h2>
          <div class="dt-scroll" tabindex="0" role="region" aria-label="{t('购买和激活核对表','Checkout and activation checks')}">
            <table><thead><tr><th>{t('当前情况','What you see')}</th><th>{t('先检查','Check first')}</th><th>{t('下一步','Next action')}</th></tr></thead><tbody>{rows}</tbody></table>
          </div>
          <p class="dt-small">{t('若使用 Creem 结账，可核对其','For Creem checkout, review the provider’s')} <a href="https://docs.creem.io/features/one-time-payment">{t('单次付款说明','one-time payment guide')}</a> {t('和','and')} <a href="https://docs.creem.io/features/customer-portal">{t('发票入口说明','invoice instructions')}</a>.</p>
        </section>
        <section class="dt-guide dt-split">
          <div>
            <h2>{t('订单处理中，怎样避免重复扣款？','How do I avoid a duplicate order?')}</h2>
            <p>{t('假设已经收到扣款通知，浏览器却仍在等待。请保留原页面和收据。网站要等到收到','Suppose a payment notification arrives while your browser still shows a pending order. Keep the page and receipt. The site waits for a')} <a href="https://docs.creem.io/code/webhooks">{t('支付平台的订单通知','payment notification from the provider')}</a>{t('并完成核对，才能显示对应授权信息。不要在另一个浏览器重复购买。',' before it can associate that order with the activation details. Avoid starting another checkout in a second browser.')}</p>
          <ol>
            <li>{t('保留原订单页面，核对付款邮箱及垃圾邮件文件夹。','Keep the original order page open and check your payment inbox and spam folder.')}</li>
            <li>{t('记录操作系统、应用版本和最后完成的一步。遮住截图中的邮箱、客户信息与口令。','Record the OS, app version and last completed step. Cover addresses, customer details and passes in screenshots.')}</li>
            <li>{t('仍在等待时，用原订单信息联系','If the order is still pending, use the original reference to contact')} <a href="{pfx}/contact">{t('授权支持团队','license support')}</a>.</li>
          </ol>
          </div>
          <figure><img src="/assets/support-redaction.svg" width="640" height="336" alt="{t('报错示例保留系统版本和操作步骤，已遮盖邮箱和口令','Illustrative support note with system and action visible and private fields masked')}" loading="lazy" decoding="async">
            <figcaption>{t('示例截图。仅保留排查所需字段。','Example support note. Keep only the fields needed for diagnosis.')}</figcaption></figure>
        </section>"""
    return guide,faq
