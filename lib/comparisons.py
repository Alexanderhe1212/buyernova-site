"""Generate the bilingual comparison pages from public, dated plan checks."""

from html import escape
from urllib.parse import urlparse


def source_list(r, zh):
    def anchor(url, title):
        parts = urlparse(url)
        if parts.scheme != 'https' or not parts.hostname:
            raise ValueError("Expected a secure public pricing or help URL")
        return f'<a href="{escape(url, quote=True)}" rel="noopener">{escape(title)}</a>'

    name = r['comp_name']
    citations = [anchor(r['comp_url'], name + (' 定价' if zh else ' pricing'))]
    labels = {
        'apollo': [('配置估算', 'Price calculator'), ('联系人数据', 'Contact data')],
        'hunter': [('验证扣费', 'Verification costs'), ('验证规则', 'Verification FAQ')],
        'snov': [('用量上限', 'Plan quotas')],
        'instantly': [('联系人容量', 'Contact limit'), ('套餐说明', 'Plan details')],
        'smartlead': [('数据服务', 'SmartProspect')],
        'lemlist': [('选择方案', 'Plan options'), ('价格说明', 'Billing details')],
    }.get(r['slug'].split('/')[-1], [])
    if len(labels) != len(r['sources']):
        raise ValueError(f"Check source labels for {name}")
    for u, labels_pair in zip(r['sources'], labels):
        citations.append(anchor(u, labels_pair[0 if zh else 1]))
    return ' · '.join(citations)


def comparison_pages(records, bname, pricing, articles, zh):
    lang = 0 if zh else 1
    def local(cn, en):
        return cn if zh else en

    pfx = local('/zh', '')
    products = {row['id']: row for row in pricing}
    pro, team = products['pro'], products['team']
    seats = team['seats']
    price = local(
        f"Pro 每年 ¥{pro['priceCnyAnnual']:,}，Team 每年 ¥{team['priceCnyAnnual']:,}。另算检索、模型、邮箱及维护支出。",
        f"Pro costs ${pro['priceUsdAnnual']:,}/year. Team costs ${team['priceUsdAnnual']:,}/year. Add search, model, email and maintenance costs.",
    )
    labels = {r['slug']: r[local('crumb_zh', 'crumb_en')] for r in records}
    labels.update({'/docs/' + a['slug']: a[local('titleZh', 'titleEn')] for a in articles})
    labels.update({
        '/docs/best-lusha-alternatives-for-small-export-sales-teams-2026': local('小型团队如何比较 Lusha 替代方案', 'Lusha options for small teams'),
        '/solutions/europe-b2b-importer-discovery': local('欧洲进口商研究', 'Research European importers'),
        '/tools/domain-health-checker': local('发信域名检查', 'Sending domain check'),
        '/tools/ramp-up-calculator': local('用量测算', 'Volume planner'),
    })
    output = []
    for r in records:
        def content(field):
            return escape(r['copy'][field][lang], quote=False)

        page = {**r, 'sources_html': source_list(r, zh)}
        for code in ('en', 'zh'):
            key = 'title_' + code
            page[key] = page[key].format(bname=bname)
        page['desc'] = r['copy']['desc'][lang]
        page['quick'] = content('intro')
        for field in ('sample', 'example', 'figure'):
            page[field] = content(field)
        page['pricing_intro'] = local(
            "先确定团队人数、每月动作和实际使用期限。按各家计费单位分别计算，再统一换算到同币种、同税费口径下的一年。",
            "Set team size, expected monthly activity and contract length. Price each service in its own units, then compare a year in the same currency on the same tax basis.",
        )
        page['pricing_rows'] = [
            (local('计费单位', 'Billing unit'), content('unit'), local(
                f"年度设备授权。Pro 可激活 {pro['seats']} 台，Team 最多 {seats} 台。",
                f"Annual device license. Pro activates {pro['seats']} device. Team covers up to {seats}.",
            )),
            (local('公开方案', 'Public terms'), content('cost'), price),
            (local('另查限制', 'Check separately'), content('ceiling'), local(
                "设备授权与共享数据库分开评估。各台电脑有独立的本机档案。第三方额度以及邮箱规则单独核对。",
                "Devices keep separate local records. Check data sharing needs, third-party quotas and mailbox limits separately.",
            )),
        ]
        page['decision_rows'] = [
            [escape(value, quote=False) for value in r['copy'][key][lang::2]]
            for key in ('decision', 'hold')
        ]
        security = f'<a href="{pfx}/security">' + local('查看安全说明', 'Read the security notes') + '</a>'
        page['eu_note'] = local(
            "下载版 5.1.0 在本机保存 SQLite 档案。开启检索、远程模型、邮箱或备份前，逐项查明数据去向。Mac 默认备份可能进入 iCloud Drive，钥匙串异常时邮箱凭据可能写进备用文件。获得联系方式后还要按当地规则判断能否联系。",
            "Version 5.1.0 keeps SQLite records locally. Review where searches, remote models, email and backups go. Mac backups may use iCloud Drive by default. A Keychain failure can leave mailbox credentials in a fallback file. Check local rules before contacting anyone.",
        ) + ' ' + security
        page['migration_title'] = local(
            f"从 {r['comp_name']} 迁移前，先做一次可撤销的演练",
            f"Test a reversible move from {r['comp_name']}",
        )
        page['migration_steps'] = [
            (local('留底', 'Keep a copy'), content('move')),
            (local('映射', 'Map fields'), local(
                '在隔离环境用虚构样本映射公司、品牌、联系人和停发原因。软件不支持的字段留在受控原件里。',
                'In an isolated test, map synthetic companies, brands, roles and opt-outs. Keep unsupported fields in a protected source copy.',
            )),
            (local('复核', 'Verify'), content('verify')),
            (local('回退', 'Roll back'), local(
                '保持发送暂停，逐项比对数量、归属和退订状态。试还原一个测试档案，确认无误后再安排切换。',
                'Keep sending paused. Reconcile counts, ownership and opt-outs. Restore a test record before planning a changeover.',
            )),
        ]
        page['migration_checks'] = [
            local('同一家公司跨品牌或多个域名时，谁有权处理？', 'Who owns a company that spans brands or domains?'),
            local('退订、硬退信及结果未知的邮件会保留原状态吗？', 'Will opt-outs, hard bounces and unknown send outcomes stay intact?'),
            local('切换时能否恢复旧流程，并按合同停掉不再需要的付费项？', 'Can you restore the old workflow and cancel unused services under the contract?'),
        ]
        page['faqs'] = [
            (r['copy'][key][lang * 2], escape(r['copy'][key][lang * 2 + 1], quote=False))
            for key in ('q1', 'q2')
        ] + [(local('如何比较每家有效目标公司的成本？', 'How do I compare cost per qualified account?'), local(
            '先约定什么算合格，再把这批研究的费用和工时成本除以合格的去重公司数。分母为零时记录总花费和零家合格。另跟踪真实询价和订单。',
            'Define qualification first. Divide research spend plus labor for this cohort by distinct qualifying companies. With zero qualifying companies, report spend and zero results. Track inquiries and orders separately.',
        ))]
        page['related'] = [(pfx + slug, escape(labels[slug], quote=False)) for slug in r['related']]
        output.append(page)
    return output


def table_row(heading, values, labels):
    if len(values) != len(labels):
        raise ValueError("A label is required for each table cell")
    cells = ''.join(
        f'<td role="cell"><span aria-hidden="true" class="cell-label">{escape(label)}</span> {value}</td>'
        for value, label in zip(values, labels)
    )
    return f'<tr role="row"><th scope="row" role="rowheader">{heading}</th>{cells}</tr>'


def comparison_rows(page, field):
    labels = [page['comp_name'], "BuyerNova"]
    return '\n'.join(table_row(row[0], row[1:], labels) for row in page[field])


def summary_rows(pages, zh):
    pfx = '/zh' if zh else ''
    labels = ('计费单位', '方案示例', '还要核对') if zh else ('Billing unit', 'Plan examples', 'What to check')
    example = '演算' if zh else 'Example'
    official = '官方定价' if zh else 'Pricing'
    license_label = '年费' if zh else 'Annual fees'
    policy = '数据去向' if zh else 'Data handling'
    rows = {}
    for page in pages:
        name = escape(page['comp_name'])
        detail = pfx + page['slug']
        url = escape(page['comp_url'], quote=True)
        unit, terms, check = [row[1] for row in page['pricing_rows']]
        rows[name] = table_row(
            f'<a href="{detail}">{name}</a>',
            [unit, f'{terms} <a href="{url}" rel="noopener">{official}</a>',
             f'{check} <a href="{detail}#worked-example">{example}</a>'],
            labels,
        )
    unit, terms, check = [row[2] for row in pages[0]['pricing_rows']]
    rows['BuyerNova'] = table_row(
        f'<a href="{pfx}/download">BuyerNova</a>',
        [unit, f'{terms} <a href="{pfx}/pricing">{license_label}</a>',
         f'{check} <a href="{pfx}/security">{policy}</a>'],
        labels,
    )
    return '\n'.join(rows[name] for name in sorted(rows, key=str.casefold))
