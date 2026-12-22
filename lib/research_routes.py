"""Bilingual research cases. Native links and details work without JavaScript."""
from html import escape as e
from hashlib import sha256
import re


def _brief(case, lang, url, sources, dest):
    """Build a static, unfilled handover. No leads or exercise state enter the file."""
    def t(zh, en):
        return zh if lang == 0 else en

    lines = [
        case['heading'][lang], url, '',
        t('核查日期 __________    复核人 __________    内部项目编号 __________',
          'Date __________    Reviewer __________    Internal project reference __________'),
        t('状态  待核。保留在获准的工作区内。', 'Status  Pending review. Keep in an approved workspace.'),
        '',
    ]
    for key, term, note in case['rows']:
        lines += [
            f'[ ] {key[lang]}   ·   {term[lang]}', note[lang],
            t('来源与日期  ________________________', 'Source and date  ________________________'),
            t('查到的事实与缺口  ________________________', 'Evidence and gaps  ________________________'), '',
        ]
    lines += [
        case['handoff'][lang], '',
        t('下一步与责任人  ________________________', 'Next step and owner  ________________________'), '',
        t('参考资料', 'References'),
    ]
    for src in sources:
        lines += [src['label'][lang], src['url']]
    content = ('\n'.join(lines) + '\n').encode('utf-8-sig')
    locale = t('zh', 'en')
    checksum = sha256(content).hexdigest()[:10]
    path = f'assets/briefs/{case["slug"]}-{locale}-{checksum}.txt'
    out = dest / path
    out.parent.mkdir(exist_ok=True, parents=True)
    out.write_bytes(content)
    return '/' + path


def pages(data, articles, zh, site_url, dest, versions, lastmod):
    pfx = '/zh' if zh else ''
    lang = 0 if zh else 1
    hub = pfx + '/solutions'
    routes = data['routes']
    docs = {article['slug']: article for article in articles}

    def t(cn, en):
        return cn if zh else en

    def loc(pair):
        return e(pair[lang])

    def worked_case(case):
        example = case["worked"]
        labels = [loc(label) for label in example["labels"]]
        if len(labels) != 3 or len(example["rows"]) != 3 or len(example["steps"]) != 3:
            raise ValueError("Expected three columns, rows and review steps")
        header = ''.join(f'<th scope="col">{label}</th>' for label in labels)
        body = ''.join(
            f'<tr><th scope="row">{loc(topic)}</th>'
            f'<td><span class="bn-column" aria-hidden="true">{labels[1]}</span>{loc(calculation)}</td>'
            f'<td><span class="bn-column" aria-hidden="true">{labels[2]}</span>{loc(finding)}</td></tr>'
            for topic, calculation, finding in example["rows"]
        )
        steps = ''.join(f'<li>{loc(step)}</li>' for step in example["steps"])
        return f"""
        <section id="case-review" class="rs-review" aria-labelledby="worked-title">
          <p class="rs-label">{t('虚构案例 · 内部复核', 'Fictional case · Internal review')}</p>
          <h2 id="worked-title">{t('算例', 'Worked example')}<span aria-hidden="true"> / </span>{loc(example["title"])}</h2>
          <p>{loc(example["context"])}</p>
          <table aria-labelledby="worked-title">
            <thead><tr>{header}</tr></thead>
            <tbody>{body}</tbody>
          </table>
          <p class="rs-result"><strong>{t('算例结论', 'Worked example result')}</strong> {loc(example["takeaway"])}</p>
          <h3>{t('交接前的三步复核', 'Three checks before handover')}</h3>
          <ol>{steps}</ol>
        </section>"""

    groups = {
        'market': t('地区与渠道', 'Markets'),
        'sector': t('行业采购', 'Industries'),
        'work': t('工厂运营', 'Operations'),
    }
    name = t('外贸场景', 'Export solutions')
    all_title = t('B2B 外贸获客与本地化出口 CRM 解决方案总览',
                  'B2B Export Buyer Research & Local CRM Solutions') + ' | BuyerNova'
    heading = t('B2B 外贸买家研究与本地化出口 CRM 解决方案',
                'B2B Buyer Research & Local-First Export CRM Solutions')
    desc = t('用出口实务案例练习核对进口商、分销商与采购责任。从企业登记和供应商入口，到工厂客户交接、报价和网站询盘，按市场与行业选择场景，下载对应的空白核查表。',
             'Choose a market or industry, check buyer roles and try a sourcing decision. Download a blank review sheet for supplier research or a CRM handover.')
    intro = t('从你手里的线索开始。一个公司名、一份采购公告，或一封等待交接的报价，都有不同的核查顺序。选择对应场景，先看证据，再试做一道采购判断。每页都可以下载一份空白交接表。',
              'Start with the evidence you have. A company name, a tender notice and an open quote each call for different checks. Choose a field guide, work through a sourcing decision and take a blank review sheet back to your own team.')
    updated = t('页面更新', 'Page updated') + ' ' + lastmod
    js = '/assets/research-routes.mjs?v=' + versions['research-routes.mjs']

    def trail(c=None):
        parts = [('BuyerNova', pfx or '/'), (name, hub)]
        if c:
            parts.append((c['short'][lang], hub + '/' + c['slug']))
        return {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'name': title, 'item': site_url + route}
            for i, (title, route) in enumerate(parts, start=1)
        ]}

    def doc_links(slugs):
        return '<ul class="rs-links">' + ''.join(
            f'<li><a href="{pfx}/docs/{e(slug)}">{e(docs[slug][t("titleZh", "titleEn")])}</a></li>'
            for slug in slugs
        ) + '</ul>'

    def card(c):
        return f"""<li data-kind="{c['group']}">
          <a href="{hub}/{c['slug']}">
            <span class="rs-category">{groups[c['group']]}</span>
            <strong>{loc(c['short'])}</strong>
            <span class="rs-question">{loc(c['caseTitle'])}</span>
            <span aria-hidden="true" class="rs-arrow">↗</span>
          </a>
        </li>"""

    buttons = ''.join(
        f'<button type="button" data-kind-choice="{key}" aria-pressed="{"true" if key == "all" else "false"}">{label}</button>'
        for key, label in [('all', t('全部场景', 'All guides')), *groups.items()]
    )
    extras = doc_links([
        'cosmetics-skincare-export-buyer-discovery-guide',
        'hardware-tools-b2b-distributor-outreach-guide',
        'find-indie-dtc-shopify-buyers-for-export-factories',
        'export-soho-1-person-crm-and-outreach-system',
    ])
    filters = t('按场景筛选', 'Filter field guides')
    hub_html = f"""
      <!-- kb:BN-F-0228 BN-F-0231 -->
      <article class="rs-wrap" data-routes>
        <div class="rs-heading">
          <div class="rs-line"><span>{t('外贸实务手册','Export field guide')}</span><span>{updated}</span></div>
          <h1>{e(heading)}</h1>
          <p class="rs-intro">{intro}</p>
        </div>
        <section aria-labelledby="rs-library">
          <h2 id="rs-library">{t('今天要核实什么？','What do you need to check?')}</h2>
          <div class="rs-switch" hidden>
            <div class="rs-tabs" role="group" aria-label="{filters}">{buttons}</div>
            <span class="rs-count" role="status"></span>
          </div>
          <ul class="rs-library">{''.join(card(c) for c in routes)}</ul>
        </section>
        <section class="rs-decision">
          <h2>{t('从公司名到样品询问','From company name to sample request')}</h2>
          <p>{t('查英国主体时，可先看','For a UK company, start with the')} <a href="https://www.gov.uk/guidance/searching-the-companies-house-register">{t('英国公司注册处查询指南','Companies House search guide')}</a>{t('。另行核对实际经营的网站和采购渠道。','. Verify the trading website and supplier channel separately.')}</p>
          <div class="bn-decision-wrap" role="region" aria-labelledby="rs-decision" tabindex="0">
            <table class="bn-decision-table">
              <caption id="rs-decision">{'按手头证据选择下一步' if zh else 'Choose a route from the evidence in hand'}</caption>
              <thead><tr><th scope="col">{'手头证据' if zh else 'Evidence'}</th><th scope="col">{'先查什么' if zh else 'Check next'}</th><th scope="col">{'还缺什么' if zh else 'Still unknown'}</th></tr></thead>
              <tbody><tr><th scope="row"><a href="{pfx}/solutions/uk-us-wholesale-buyer-discovery">{'只知道英国公司名' if zh else 'A UK company name'}</a></th><td><span class="bn-column" aria-hidden="true">{'先查什么' if zh else 'Check next'}</span>{'按公司编号、登记状态和地址区分重名企业。' if zh else 'Use the company number, status and address to distinguish namesakes.'}</td><td><span class="bn-column" aria-hidden="true">{'还缺什么' if zh else 'Still unknown'}</span>{'登记记录无法确认采购负责人。' if zh else 'Who is responsible for purchasing.'}</td></tr>
<tr><th scope="row"><a href="{pfx}/solutions/dach-b2b-distributor-outreach">{'德语经销商产品目录' if zh else 'A German distributor catalogue'}</a></th><td><span class="bn-column" aria-hidden="true">{'先查什么' if zh else 'Check next'}</span>{'核对网站主体、经营品类与供应商入口。' if zh else 'Match the legal notice, product range and supplier channel.'}</td><td><span class="bn-column" aria-hidden="true">{'还缺什么' if zh else 'Still unknown'}</span>{'本期是否有采购需求。' if zh else 'Whether a current buying need exists.'}</td></tr>
<tr><th scope="row"><a href="{pfx}/solutions/export-factory-local-crm">{'已收到样品询问' if zh else 'A sample request'}</a></th><td><span class="bn-column" aria-hidden="true">{'先查什么' if zh else 'Check next'}</span>{'保留原对话，复核来信人、规格、数量和交付地点。' if zh else 'Keep the thread and verify sender, specification, quantity and destination.'}</td><td><span class="bn-column" aria-hidden="true">{'还缺什么' if zh else 'Still unknown'}</span>{'预算和最终订单仍须确认。' if zh else 'Budget and authorization to place an order.'}</td></tr></tbody>
            </table>
          </div>
        </section>
        <section class="rs-related">
          <h2>{t('按业务类型继续阅读','Guides for other business types')}</h2>
          {extras}
          <div class="rs-buttons">
            <a href="{pfx}/tools">{t('免费工具', 'Free tools')}</a>
            <a href="{pfx}/docs">{t('全部实战教程', 'All playbooks')}</a>
            <a href="{pfx}/download">{t('查看桌面版', 'Desktop builds')}</a>
          </div>
        </section>
      </article>
      <script type="module" src="{js}"></script>"""
    listing = {'@type': 'CollectionPage', 'name': heading, 'url': site_url + hub,
               'description': desc, 'dateModified': lastmod, 'inLanguage': t('zh-Hans', 'en'),
               'mainEntity': {'@type': 'ItemList', 'itemListElement': [
                   {'@type': 'ListItem', 'position': i, 'url': site_url + hub + '/' + c['slug'],
                    'name': c['short'][lang]} for i, c in enumerate(routes, start=1)
               ]}}
    yield '/solutions', all_title, desc, hub_html, [listing, trail()]

    for c in routes:
        if not re.fullmatch(r'[a-z0-9-]+', c['slug']):
            raise ValueError('Invalid field guide path')
        path = '/solutions/' + c['slug']
        url = site_url + pfx + path
        refs = [data['sources'][key] for key in c['refs']]
        brief = _brief(c, lang, url, refs, dest)
        markers = ' '.join(c['marker'])
        table_id, trial_id, *anchors, faq_id = c['ids']
        hand_id, links_id = anchors or ('handoff', 'references')
        cols = [t('核查对象', 'Check'), t('从这里找', 'Look for'), t('判断依据', 'What to verify')]
        def term(value):
            label = loc(value)
            if re.search(r'[\u0600-\u06ff]', label):
                return f'<bdi dir="rtl" lang="ar">{label}</bdi>'
            return f'<bdi>{label}</bdi>'

        table_rows = ''.join(
            f'<tr><th scope="row">{loc(a)}</th>'
            f'<td><span class="bn-column" aria-hidden="true">{cols[1]}</span>{term(b)}</td><td><span class="bn-column" aria-hidden="true">{cols[2]}</span>{loc(note)}</td></tr>'
            for a, b, note in c['rows']
        )
        # The native controls expose the same reasoning when scripts are blocked.
        choices = []
        for i, (action, why) in enumerate(c['choices']):
            best = i == c['correct']
            verdict = t('这一步有依据', 'Supported by the evidence') if best else t('还需核实', 'Check again')
            choices.append(f"""
            <details name="case-options" data-review="{'pass' if best else 'hold'}">
              <summary><span aria-hidden="true" class="rs-letter">{'ABC'[i]}</span>{loc(action)}</summary>
              <div><strong>{verdict}</strong><p>{loc(why)}</p></div>
            </details>""")
        faq_html = ''.join(f'<details><summary>{loc(q)}</summary><p>{loc(a)}</p></details>' for q, a in c['faq'])
        faq_graph = {'@type': 'FAQPage', 'url': url + '#' + faq_id, 'inLanguage': t('zh-Hans', 'en'),
                     'mainEntity': [
                         {'@type': 'Question', 'name': q[lang],
                          'acceptedAnswer': {'@type': 'Answer', 'text': a[lang]}} for q, a in c['faq']
                     ]}
        ref_links = ''.join(
            f'<li><a referrerpolicy="no-referrer" href="{e(ref["url"])}">{loc(ref["label"])}</a></li>'
            for ref in refs
        )
        guidance = t('查不到时，记录查询日期和缺口，保留待核状态。页面内容仅供核查练习，具体规则请查适用的官方资料。',
                     'If a source is unavailable, note the date and leave the field open. Check current official guidance for the rules that apply.')
        all_link = f'<a href="{hub}">{t("全部外贸场景", "All field guides")}</a>'
        cta = f'<a class="rs-primary" href="{pfx}{e(c["route"])}">{loc(c["go"])}</a>'
        desktop = f'<a href="{pfx}/products/buyer-radar">{t("了解桌面版工作区","Explore the desktop workspace")}</a>'
        content = f"""
        <!-- kb:{markers} -->
        <article class="rs-wrap rs-guide">
          <div class="rs-heading">
            <div class="rs-line"><span>{all_link} <span aria-hidden="true">/</span> {groups[c['group']]}</span>
              <span>{updated}</span></div>
            <h1>{loc(c['heading'])}</h1>
            <p class="rs-intro">{loc(c['intro'])}</p>
            <nav class="rs-jump" aria-label="{t('本页导航','In this field guide')}">
              <a href="#{table_id}">{t('核查表', 'Checklist')}</a>
              <a href="#{trial_id}">{t('案例练习', 'Try the case')}</a>
              <a href="#case-review">{t('算例', 'Worked example')}</a>
              <a href="#{hand_id}">{t('交接记录', 'Handover')}</a>
              <a href="#{faq_id}">{t('常见问题', 'Questions')}</a>
              <a href="#{links_id}">{t('参考资料', 'References')}</a>
            </nav>
          </div>
          <section id="{table_id}" aria-labelledby="rs-table">
            <h2 id="rs-table">{loc(c['table'])}</h2>
            <table aria-labelledby="rs-table">
              <thead><tr>{''.join(f'<th scope="col">{key}</th>' for key in cols)}</tr></thead>
              <tbody>{table_rows}</tbody>
            </table>
          </section>
          <section class="rs-example" id="{trial_id}">
            <div class="rs-scenario">
              <div class="rs-category">{t('模拟采购案例','Practice case')}</div>
              <h2>{loc(c['caseTitle'])}</h2>
              <p>{loc(c['example'])}</p>
            </div>
            <div class="rs-choices">
              <p>{t('展开一个选择，查看依据。','Open a choice to see the reasoning.')}</p>
              {''.join(choices)}
            </div>
          </section>

          {worked_case(c)}
          <section id="{hand_id}" class="rs-handoff">
            <h2>{t('交接时留下什么', 'What to hand over')}</h2>
            <p>{loc(c['handoff'])}</p>
            <div class="rs-buttons">
              <a class="rs-primary" href="{brief}" download>{t('下载空白核查表 · TXT', 'Download blank checklist · TXT')}</a>
              <button type="button" data-print-guide hidden>{t('打印核查表','Print checklist')}</button>
            </div>
            <p class="rs-hint">{t('练习选择仅在本页显示。下载文件不包含填写内容。','Practice choices stay on this page. The file contains a blank checklist.')}</p>
          </section>
          <section id="{faq_id}" class="rs-faq">
            <h2>{t('常见问题','Common questions')}</h2>
            {faq_html}
          </section>
          <section class="rs-sources" id="{links_id}">
            <h2>{t('参考资料与查询入口', 'Sources and official lookups')}</h2>
            <p>{guidance}</p>
            <ul class="rs-links">{ref_links}</ul>
          </section>
          <section class="rs-related">
            <h2>{loc(c['related'])}</h2>
            {doc_links(c['docs'])}
            <div class="rs-buttons">{cta}{desktop}{all_link}</div>
          </section>
        </article>
        <script type="module" src="{js}"></script>"""
        article = {
            '@type': 'Article', '@id': url + '#field-guide', 'url': url, 'mainEntityOfPage': url,
            'headline': c['heading'][lang], 'description': c['intro'][lang],
            'inLanguage': t('zh-Hans', 'en'), 'dateModified': lastmod,
            'publisher': {'@id': site_url + '/#organization'},
            'isPartOf': {'@type': 'CollectionPage', 'url': site_url + hub},
            'citation': [
                {'@type': 'CreativeWork', 'name': ref['label'][lang], 'url': ref['url']} for ref in refs
            ],
            'hasPart': [
                {'@type': 'LearningResource', 'url': url + '#' + anchor,
                 'name': name, 'learningResourceType': kind, 'inLanguage': t('zh-Hans', 'en')}
                for anchor, name, kind in [
                    (trial_id, c['caseTitle'][lang], t('模拟采购案例', 'Practice case')),
                    ('case-review', c['worked']['title'][lang], t('算例', 'Worked example')),
                ]
            ],
        }
        yield path, c['title'][lang], c['meta'][lang], content, [article, faq_graph, trail(c)]
