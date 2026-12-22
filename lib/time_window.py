"""Public planning view. Desktop mapping reviewed against v5.1.0 deliverability.TZ.

UK/GB share London. Extra city choices are web-only and do not alter the desktop map.
"""
from html import escape

# region label, IANA zone, English city, Chinese city, preset, initial selection
CITIES = (
    ('US', 'America/Los_Angeles', 'Los Angeles', '洛杉矶', 'americas', True),
    ('MX', 'America/Mexico_City', 'Mexico City', '墨西哥城', 'americas', True),
    ('US', 'America/New_York', 'New York', '纽约', 'americas', True),
    ('BR', 'America/Sao_Paulo', 'São Paulo', '圣保罗', 'americas', True),
    ('KR', 'Asia/Seoul', 'Seoul', '首尔', 'asia', True),
    ('AU', 'Australia/Sydney', 'Sydney', '悉尼', 'asia', True),
    ('JP', 'Asia/Tokyo', 'Tokyo', '东京', 'asia', True),
    ('DE', 'Europe/Berlin', 'Berlin', '柏林', 'europe', True),
    ('GB/UK', 'Europe/London', 'London', '伦敦', 'europe', True),
    ('FR', 'Europe/Paris', 'Paris', '巴黎', 'europe', True),
    ('AE', 'Asia/Dubai', 'Dubai', '迪拜', 'gulf', True),
    ('SA', 'Asia/Riyadh', 'Riyadh', '利雅得', 'gulf', True),
    ('CO', 'America/Bogota', 'Bogota', '波哥大', 'americas', False),
    ('AR', 'America/Argentina/Buenos_Aires', 'Buenos Aires', '布宜诺斯艾利斯', 'americas', False),
    ('US', 'America/Chicago', 'Chicago', '芝加哥', 'americas', False),
    ('US', 'America/Denver', 'Denver', '丹佛', 'americas', False),
    ('PE', 'America/Lima', 'Lima', '利马', 'americas', False),
    ('CL', 'America/Santiago', 'Santiago', '圣地亚哥', 'americas', False),
    ('CA', 'America/Toronto', 'Toronto', '多伦多', 'americas', False),
    ('CA', 'America/Vancouver', 'Vancouver', '温哥华', 'americas', False),
    ('AU', 'Australia/Adelaide', 'Adelaide', '阿德莱德', 'asia', False),
    ('NZ', 'Pacific/Auckland', 'Auckland', '奥克兰', 'asia', False),
    ('TH', 'Asia/Bangkok', 'Bangkok', '曼谷', 'asia', False),
    ('VN', 'Asia/Ho_Chi_Minh', 'Ho Chi Minh City', '胡志明市', 'asia', False),
    ('HK', 'Asia/Hong_Kong', 'Hong Kong', '香港', 'asia', False),
    ('ID', 'Asia/Jakarta', 'Jakarta', '雅加达', 'asia', False),
    ('PK', 'Asia/Karachi', 'Karachi', '卡拉奇', 'asia', False),
    ('IN', 'Asia/Kolkata', 'Kolkata', '加尔各答', 'asia', False),
    ('MY', 'Asia/Kuala_Lumpur', 'Kuala Lumpur', '吉隆坡', 'asia', False),
    ('PH', 'Asia/Manila', 'Manila', '马尼拉', 'asia', False),
    ('AU', 'Australia/Perth', 'Perth', '珀斯', 'asia', False),
    ('CN', 'Asia/Shanghai', 'Shanghai', '上海', 'asia', False),
    ('SG', 'Asia/Singapore', 'Singapore', '新加坡', 'asia', False),
    ('TW', 'Asia/Taipei', 'Taipei', '台北', 'asia', False),
    ('NL', 'Europe/Amsterdam', 'Amsterdam', '阿姆斯特丹', 'europe', False),
    ('GR', 'Europe/Athens', 'Athens', '雅典', 'europe', False),
    ('RS', 'Europe/Belgrade', 'Belgrade', '贝尔格莱德', 'europe', False),
    ('SK', 'Europe/Bratislava', 'Bratislava', '布拉迪斯拉发', 'europe', False),
    ('BE', 'Europe/Brussels', 'Brussels', '布鲁塞尔', 'europe', False),
    ('RO', 'Europe/Bucharest', 'Bucharest', '布加勒斯特', 'europe', False),
    ('HU', 'Europe/Budapest', 'Budapest', '布达佩斯', 'europe', False),
    ('DK', 'Europe/Copenhagen', 'Copenhagen', '哥本哈根', 'europe', False),
    ('IE', 'Europe/Dublin', 'Dublin', '都柏林', 'europe', False),
    ('FI', 'Europe/Helsinki', 'Helsinki', '赫尔辛基', 'europe', False),
    ('UA', 'Europe/Kyiv', 'Kyiv', '基辅', 'europe', False),
    ('PT', 'Europe/Lisbon', 'Lisbon', '里斯本', 'europe', False),
    ('SI', 'Europe/Ljubljana', 'Ljubljana', '卢布尔雅那', 'europe', False),
    ('LU', 'Europe/Luxembourg', 'Luxembourg', '卢森堡', 'europe', False),
    ('ES', 'Europe/Madrid', 'Madrid', '马德里', 'europe', False),
    ('RU', 'Europe/Moscow', 'Moscow', '莫斯科', 'europe', False),
    ('NO', 'Europe/Oslo', 'Oslo', '奥斯陆', 'europe', False),
    ('CZ', 'Europe/Prague', 'Prague', '布拉格', 'europe', False),
    ('LV', 'Europe/Riga', 'Riga', '里加', 'europe', False),
    ('IT', 'Europe/Rome', 'Rome', '罗马', 'europe', False),
    ('BG', 'Europe/Sofia', 'Sofia', '索非亚', 'europe', False),
    ('SE', 'Europe/Stockholm', 'Stockholm', '斯德哥尔摩', 'europe', False),
    ('EE', 'Europe/Tallinn', 'Tallinn', '塔林', 'europe', False),
    ('AT', 'Europe/Vienna', 'Vienna', '维也纳', 'europe', False),
    ('LT', 'Europe/Vilnius', 'Vilnius', '维尔纽斯', 'europe', False),
    ('PL', 'Europe/Warsaw', 'Warsaw', '华沙', 'europe', False),
    ('HR', 'Europe/Zagreb', 'Zagreb', '萨格勒布', 'europe', False),
    ('CH', 'Europe/Zurich', 'Zurich', '苏黎世', 'europe', False),
    ('EG', 'Africa/Cairo', 'Cairo', '开罗', 'gulf', False),
    ('MA', 'Africa/Casablanca', 'Casablanca', '卡萨布兰卡', 'gulf', False),
    ('TR', 'Europe/Istanbul', 'Istanbul', '伊斯坦布尔', 'gulf', False),
    ('IL', 'Asia/Jerusalem', 'Jerusalem', '耶路撒冷', 'gulf', False),
    ('ZA', 'Africa/Johannesburg', 'Johannesburg', '约翰内斯堡', 'gulf', False),
    ('KW', 'Asia/Kuwait', 'Kuwait City', '科威特城', 'gulf', False),
    ('NG', 'Africa/Lagos', 'Lagos', '拉各斯', 'gulf', False),
    ('OM', 'Asia/Muscat', 'Muscat', '马斯喀特', 'gulf', False),
    ('KE', 'Africa/Nairobi', 'Nairobi', '内罗毕', 'gulf', False),
    ('QA', 'Asia/Qatar', 'Qatar', '多哈', 'gulf', False),
)


def planner_intro(zh):
    if zh:
        return (
            "按买家当地日期，将纽约、伦敦、悉尼等城市的工作时间换算到你的时区。核对夏令时、周末和跨日变化，可在浏览器直接复制或免费下载排期表。",
            [
                ("应该按买家日期还是发件日期选择？", "选择买家当地的工作日期。表格按该日期换算成你所在地的日期和时间。两地可能相差一天，请把结果中的日期和时间一起交给同事。"),
                ("同一国家有多个时区怎么办？", "先向买家核实城市，再找对应的时区。纽约和洛杉矶分别计算。若客户只提供国家或通用邮箱，先确认实际办公地点。"),
                ("切换夏令时后还需要手动加减一小时吗？", "浏览器使用所选城市在指定日期的时区规则。遇到时钟切换，缺失或重复的本地时间会提示重新选择。请更新浏览器，并复核刚调整过规则的市场。"),
                ("为什么选择周末仍能看到排期？", "周末也可以换算时间，表格会提示暂停联系。下一工作日按钮只跳过周六和周日，节假日与当地休息日需另行核实。"),
                ("这张表会自动发送邮件吗？", "这里只做换算和导出。实际联系还要检查授权、退订、回复、发信额度及账户暂停状态。你在这里选的城市不会改变桌面端设置。"),
            ],
        )
    return (
        "Convert a buyer’s working hours to your time zone by date and city. Check daylight saving and overnight shifts, then copy or download the schedule.",
        [
            ("Which date should I enter?", "Use the working date in the buyer’s city. The table shows the corresponding calendar dates and times where you work. Share both dates when a window crosses midnight."),
            ("Which city should I use for a country with multiple time zones?", "Check the office location with your buyer. New York and Los Angeles need separate rows. A country tag or a generic email domain may not identify the right office."),
            ("Should I add an hour for daylight saving?", "Your browser applies the city rules for the selected date. A clock change can skip or repeat a local time. The tool asks for another time in either case. Keep your browser current and verify recent rule changes locally."),
            ("Why can I see a weekend schedule?", "The table still shows the time conversion. A weekend flag asks you to hold outreach. The weekday button skips Saturday and Sunday. Check local holidays and different workweeks separately."),
            ("Does this planner send emails?", "The planner converts times and exports a table. It leaves your desktop settings alone. Check permission, opt-outs, replies, mailbox limits and paused sequences before any contact."),
        ],
    )


def planner(zh, pfx, lastmod, version):
    def t(cn, en):
        return cn if zh else en

    label = lambda row: (row[3] if zh else row[2]) + ' · ' + row[0]
    options = [f'<option value="Asia/Shanghai" selected>{t("北京 / 上海", "Beijing / Shanghai")}</option>']
    for row in sorted(CITIES, key=lambda a: a[2]):
        if row[1] != "Asia/Shanghai":
            options.append(f'<option value="{row[1]}">{escape(label(row))}</option>')
    boxes = []
    for key, zone, en, cn, region, chosen in CITIES:
        name = escape(t(cn, en))
        text = name + ' · ' + key
        search = escape(" ".join((en, cn, key, zone, "London 英国" if key == "GB/UK" else "")))
        checked = " checked" if chosen else ""
        boxes.append(f'<label><input type="checkbox" class="st-region-cb" value="{zone}" data-region="{region}" '
                     f'data-name="{text}" data-search="{search}"{checked}><span>{name} <small>{key}</small></span></label>')
    presets = [("main", t("常用", "Popular")), ("americas", t("美洲", "Americas")), ("europe", t("欧洲", "Europe")),
               ("asia", t("亚太", "Asia Pacific")), ("gulf", t("西亚及非洲", "West Asia & Africa")),
               ("all", t("全选", "All cities")), ("none", t("清空", "Clear"))]
    buttons = "".join(f'<button type="button" data-preset="{name}">{escape(title)}</button>' for name, title in presets)
    return f"""
    <div class="st-page">
      <div class="st-intro">
        <div class="st-kicker">{t('免费工具 · 浏览器本地换算', 'Free tool · Calculated in your browser')}</div>
        <h1>{t('免费外贸开发信跨时区发送时间排期计算器','Free B2B Cold Email Send-Time &amp; Timezone Planner')}</h1>
        <p class="quick-answer">{t(
        '选买家所在城市的工作日期，输入当地上班和下班时间，再选你自己的城市。表中会列出你这边对应的日期和时间，并提醒你注意周末、跨日和夏令时变化。确认买家所在城市后，可直接复制或下载结果。换算无需邮箱。',
        'Choose the buyer’s working date and office hours, then select your city. The table shows when that window opens and closes on your own calendar. Check the dates for overnight shifts or weekend overlap, confirm the buyer’s location, and copy or download the table without entering an email address.')}</p>
        <p class="st-meta">{t('原作者与维护人：','Maintained by')} <a href="{pfx}/about">Hugo He</a> · {t('更新于','Updated')} <time datetime="{lastmod}">{lastmod}</time></p>
      </div>
      <div id="bnSendPlanner" data-zh="{int(zh)}">
        <section class="st-input">
          <h2>{t('买家在哪天工作？', 'When does the buyer work?')}</h2>
          <div class="st-fields">
            <label>{t('买家当地日期','Date in buyer city')}<input id="stDate" type="date" min="2000-01-01" max="2099-12-31" required></label>
            <label>{t('买家上班','Office opens')}<input id="stWinStart" type="time" value="08:30" required></label>
            <label>{t('买家下班','Office closes')}<input id="stWinEnd" type="time" value="17:30" required></label>
            <label>{t('你所在的城市','Your city')}<select id="stExporterTz">{''.join(options)}</select></label>
          </div>
          <p class="st-help">{t('日期初始为北京时间的今天。切换城市会保留所选日期，请按买家日历确认。','The initial date is today in Beijing. It stays fixed when you change cities. Check it against the buyer’s calendar.')}</p>
          <fieldset><legend>{t('买家城市','Buyer cities')} <span class="st-badge">{t('已选','Selected')} <span id="stCount" aria-live="polite"></span></span></legend>
          <div id="stPresets">{buttons}</div>
          <details id="stChoices"><summary>{t('逐个选择城市或搜索时区','Choose individual cities or search by time zone')}</summary>
            <label class="st-find">{t('搜索城市、地区代码或时区名','Search city, region code or zone')}<input type="search" id="stFind" placeholder="{t('例如 纽约、US','e.g. London, GB')}"></label>
            <small>{t('搜索只筛选列表。隐藏的已选城市会保留，想从头选择可先点清空。','Filtering keeps your selections. Choose Clear to start a fresh list.')}</small>
            <p id="stFound" role="status"></p>
            <div id="stRegionGrid">{''.join(boxes)}</div>
          </details></fieldset>
        </section>
        <noscript><p>{t('请开启 JavaScript 后换算时间。','Enable JavaScript to calculate the table.')}</p></noscript>
        <div id="stWarningText" role="alert"></div>
        <button type="button" class="st-weekday" id="stWeekday" hidden>{t('切到下个工作日','Use next weekday')}</button>
        <section class="st-out">
          <div class="st-bar">
            <h2>{t('换算到你所在地','On your calendar')}</h2>
            <div class="st-actions">
              <button type="button" id="stCopyBtn" disabled>{t('复制表格','Copy table')}</button>
              <button type="button" id="stCsv" disabled>{t('下载 CSV','Download CSV')}</button>
            </div>
          </div>
          <div id="stFeedback" role="status"></div>
          <textarea id="stManual" aria-label="{t('手动复制','Copy manually')}" rows="4" hidden readonly></textarea>
          <div id="stResults" hidden>
            <p id="stSummary" aria-live="polite"></p>
            <table aria-describedby="stMethod">
              <thead><tr><th scope="col">{t('买家城市','Buyer city')}</th><th scope="col">{t('完整窗口','Full window')}</th><th scope="col">{t('开工时段','Early window')}</th><th scope="col">{t('核对','Review')}</th></tr></thead>
              <tbody id="stScheduleBody"></tbody>
            </table>
          </div>
          <p id="stMethod" class="st-help">{t('开工时段取上班后最初两小时，短班次以实际下班时间截止。周六、周日会提示暂停。请另查法定假期，并与买家确认当地作息。',
          'Early window means the first two hours of the shift, capped at closing time. Saturday and Sunday trigger a hold notice. Confirm the buyer’s workweek and any local holidays.')}</p>
        </section>
      </div>
      <script type="module" src="/assets/time-window.mjs?v={version}"></script>
      {explain(zh, pfx)}
    </div>"""



def explain(zh, pfx):
    def t(cn, en):
        return cn if zh else en
    return f"""
    <section class="st-decision">
      <h2>{t('换算后，选哪段时间？','Which window fits the handoff?')}</h2>
      <table>
        <thead><tr><th scope="col">{t('情况','Situation')}</th><th scope="col">{t('先看','Read first')}</th><th scope="col">{t('行动','Next step')}</th></tr></thead>
        <tbody>
          <tr><th scope="row">{t('买家等你确认样品','A sample needs approval')}</th>
          <td data-label="{t('先看','Read first')}">{t('开工时段','Early window')}</td><td data-label="{t('行动','Next step')}">{t('核对双方是否都在办公，再约通话。','Find an overlap before suggesting a call.')}</td></tr>
          <tr><th scope="row">{t('买家很晚才下班','Closing time falls overnight')}</th>
          <td data-label="{t('先看','Read first')}">{t('完整窗口两端日期','Both calendar dates')}</td><td data-label="{t('行动','Next step')}">{t('交接时写清日期、城市和当地时间。','Include the day, city and local time in your handoff.')}</td></tr>
          <tr><th scope="row">{t('时钟切换或遇周末','Clock change or weekend')}</th>
          <td data-label="{t('先看','Read first')}">{t('提示列','Review column')}</td><td data-label="{t('行动','Next step')}">{t('确认办公日后再选日期，重新导出。','Confirm the next working day and export a fresh table.')}</td></tr>
        </tbody>
      </table>
    </section>
    <section class="st-checklist">
      <h2>{t('交接前，按什么顺序核对？','What goes in the handoff?')}</h2>
      <ol>
        <li><strong>{t('核实城市。','Confirm the office.')}</strong> {t('以买家实际办公地点为准。仓库、总部和收件人可能各在不同城市。','Use the buyer’s office city. The warehouse and registered address may be elsewhere.')}</li>
        <li><strong>{t('同时记录两端日期。','Record both dates.')}</strong> {t('遇到跨日，写清上班和下班在你所在地分别是哪一天。','If the result crosses midnight, write the opening and closing dates in your own time zone.')}</li>
        <li><strong>{t('交给负责同事。','Share the result.')}</strong> {t('复制换算表，标明还要核实的假期或班次。需要改发件时间时，再到桌面端检查队列。','Copy the table and flag any unconfirmed holidays or shifts. Review the desktop queue separately before changing any send time.')}</li>
      </ol>
    </section>
    <figure class="st-midnight">
      <div>
        <h3>{t('跨日算例','When the date changes')}</h3>
        <p>{t('以 2026 年 12 月 22 日为例，纽约周二上班时，上海已经是周二晚上。纽约下班时，上海是周三早上。交接时写清两端的日期。','On 22 December 2026, the New York workday starts on Tuesday evening in Shanghai and ends on Wednesday morning there. Include both dates in the handoff.')}</p>
      </div>
      <svg role="img" viewBox="0 0 346 162" aria-label="{t('纽约工作日和上海对应时段，虚线标出上海午夜','New York working hours and the same interval in Shanghai. The dashed line marks Shanghai midnight.')}">
        <g fill="#173d39" font-weight="650" font-size="14">
          <text x="4" y="18">{t('纽约 · 周二','New York · Tue')}</text>
          <text x="342" y="18" text-anchor="end">08:30 – 17:30</text>
          <rect x="5" width="336" y="29" height="12" rx="6" fill="#176e5a"/>
          <text x="4" y="77">{t('上海','Shanghai')}</text>
          <text x="342" y="77" text-anchor="end">21:30 – 06:30</text>
          <rect x="5" width="336" y="88" height="12" rx="6" fill="#324974"/>
          <path fill="#176e5a" d="M98.33 88H11a6 6 0 0 0 0 12h87.33Z"/>
          <path d="M98.33 82V123" stroke="#fff" stroke-width="5"/>
          <path d="M98.33 82V123" stroke="#263b57" stroke-width="1.6" stroke-dasharray="4 3"/>
          <text x="4" y="121">{t('周二','Tue')}</text>
          <text x="342" y="121" text-anchor="end">{t('周三','Wed')}</text>
          <text x="98.33" y="144" text-anchor="middle">{t('午夜 00:00','Midnight 00:00')}</text>
        </g>
      </svg>
      <figcaption>{t('纽约 08:30 至 17:30 对应上海当晚 21:30 至次日 06:30。这是固定算例。所选城市和日期的结果见上表。','New York 08:30–17:30 corresponds to Shanghai 21:30–06:30 the next day. This example is fixed. See the results above for your selection.')}</figcaption>
    </figure>
    <div class="st-explain">
      <section>
        <h2>{t('怎样判断排期能否使用？','Which city should you use?')}</h2>
        <p>{t('先和客户核实办公城市。只有国家和邮箱时，先把这一行标作待核实。例如美国西海岸的仓库可能使用洛杉矶时间，采购部门却在纽约。迪拜和利雅得也要分开看。','Check the office location first. A warehouse in Los Angeles and a purchasing team in New York keep different hours. Dubai and Riyadh also need separate rows. If all you have is a country tag or an email suffix, verify the city before using the result.')}</p>
        <p>{t('跨日时请读完整日期。例如上海团队核对纽约周五的工作时间时，纽约下班时上海可能已到周六。请结合团队是否有人值班，选能及时处理回复的时间。','Read both dates. At closing time on a Friday in New York, a Shanghai team may already be on Saturday. Pick a time when someone can handle a reply, or agree on a different working day.')}</p>
        <h3>{t('为什么同样的班次每周可能差一小时？','Why can a shift move by an hour?')}</h3>
        <p>{t('各地切换夏令时的日期不同。请分别核对','Clock changes follow local calendars. Check the ')}<a href="https://www.gov.uk/when-do-the-clocks-change">{t('英国政府换季日历','UK clock calendar')}</a>{t('、',' and the ')}<a href="https://www.nsw.gov.au/about-nsw/daylight-saving">{t('澳大利亚新南威尔士州公告','New South Wales dates')}</a>{t('。建议在换季周重新计算，旧表格不会自动更新。','. Recalculate for the intended week. Saved tables stay as originally exported.')}</p>
        <p>{t('本页分别换算开工与收工时刻，依据浏览器中的','The tool converts opening and closing times separately using the browser’s ')}<a href="https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Intl/DateTimeFormat/formatToParts" lang="en">Intl.DateTimeFormat</a>{t(' 和 ',' and named zones from the ')}<a href="https://www.iana.org/time-zones" lang="en">IANA Time Zone Database</a>{t('。系统时区数据过旧时请先更新。','. Update your system if its time zone data is out of date.')}</p>
      </section>
      <section>
        <h2>{t('桌面端什么时候才会发出？','When is a desktop follow-up due?')}</h2>
        <p>{t('新工作区默认在加入序列后第 4 天和第 10 天检查跟进 [1]。前一步延迟，下一步也可能顺延。已有工作区沿用自己的设置。买家回复、退订、停发和邮箱额度都可能推迟或取消发送。',
          'A new workspace schedules follow-up checks 4 and 10 days after enrollment [1]. A late step can delay the next one. Existing workspaces keep their settings. Replies, opt-outs, account pauses and mailbox limits can delay or cancel a send.')}<!-- kb:BN-F-0060 BN-F-0064 --> <a href="/assets/desktop-defaults-5.1.0.txt">{t('[1] 复核默认设置和起算时间（C 节）','[1] Check the timing defaults in section C')}</a></p>
        <p>{t('批量首封只在开启买家工作时间选项后检查窗口。自动跟进会单独检查，默认是工作日 08:30 至 17:30。时区无法识别时，这条规则不会挡住发送。请补全国家并确认实际办公城市。',
          'For a first batch, turn on recipient business hours to apply the time check. Automated follow-ups run their own check. The default is 08:30 to 17:30 on weekdays. An unknown time zone leaves this check inactive. Add the country and confirm the buyer’s actual office city.')}<!-- kb:BN-F-0065 BN-F-0066 BN-F-0197 --></p>
        <p>{t('换算、复制和下载在浏览器内运行。桌面版的客户档案保存在本机。使用邮箱或选配的 AI 功能时，相应服务商会处理执行该功能所需的信息。',
          'Conversions, copies and CSV downloads run in your browser. The desktop CRM keeps its records on your device. When you use email or optional AI features, the selected provider processes the information needed for that action.')}</p>
        <div class="st-links"><a href="{pfx}/download">{t('下载桌面端','Download BuyerNova')}</a> <a href="{pfx}/pricing">{t('核对套餐','Review pricing')}</a></div>
        <p class="st-related"><a href="{pfx}/docs/b2b-cold-email-time-zone-send-window">{t('核对工作时间','Check working hours')}</a> · <a href="{pfx}/docs/cold-email-out-of-office-reply-handling">{t('处理休假回复','Handle absence notices')}</a> · <a href="{pfx}/tools/domain-health-checker">{t('检查邮箱域名','Check your sending domain')}</a></p>
      </section>
    </div>
    <form id="stLeadForm" data-zh="{int(zh)}" method="post" action="/api/contact">
      <h2>{t('需要桌面版地区与时区对照表？','Need the desktop country-to-zone reference?')}</h2>
      <p>{t('可选。仅在你提交时，本站会收到并保存邮箱和这项申请。申请单号可用于查询进度。另存自己的排期表可直接用上方下载按钮。',
             'Optional. Submitting this form stores your email address and reference request with BuyerNova. Keep the ticket to check on it. Use Download CSV above to save your own schedule directly.')}</p>
      <input type="text" name="_gotcha" tabindex="-1" hidden autocomplete="off">
      <div class="st-request"><label>{t('工作邮箱','Work email')}
        <input id="stLeadEmail" name="email" type="email" maxlength="200" required autocomplete="email" placeholder="name@company.com"></label>
        <button type="submit" id="stLeadSubmit" disabled>{t('登记申请','Request reference')}</button></div>
      <div id="stLeadStatus" role="status"></div>
      <a href="{pfx}/contact">{t('联系支持','Contact support')}</a>
    </form>"""
