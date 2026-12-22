"""Two supplier quotes with independent repeat setup fees, rendered into one article."""
from html import escape

SLUG = "handle-b2b-export-price-objections-without-discounting-guide"

def quote_compare(zh, version):
    def t(cn, en):
        return cn if zh else en

    def control(key, label, value, issue, account=""):
        title = (account+" · " if account else "") + label
        msg = (account+" · " if account else "") + issue
        return f"""<label class="qc-field"><span>{label}</span>
          <input data-amount="{key}{account}" type="text" autocomplete="off" spellcheck="false" inputmode="{'numeric' if key == 'units' else 'decimal'}"
            aria-describedby="qc-note qc-inputs" aria-label="{escape(title)}" value="{value}" data-issue="{escape(msg)}"></label>"""

    def column(name, price, extra, fee):
        return f"""<fieldset><legend>{t('方案','Offer')} {name}</legend>
            {control("price", t("报价单价", "Quoted unit price"), price, t("单价须大于 0，最多四位小数，上限 99999.9999。", "Use a positive price up to 99999.9999 with up to four decimals."), name)}
            {control("extra", t("每套另计费用", "Extra cost per set"), extra, t("每套另计费用填 0 至 99999.9999，最多四位小数。", "Enter extras from 0 to 99999.9999 with up to four decimals."), name)}
            {control("fee", t("整单开机费", "Setup per order"), fee, t("整单开机费填 0 至 999999.99，最多两位小数。", "Enter a setup fee from 0 to 999999.99 with up to two decimals."), name)}
            <label class="qc-box"><input type="checkbox" data-amount="waive{name}" checked autocomplete="off"><span>{t('复单免开机费','Waive setup on repeat')}</span></label>
        </fieldset>"""

    def line(key, label):
        return f"""<div class="qc-row"><strong>{label}</strong>
          <div>A <span data-value="{key}A"></span></div><div>B <span data-value="{key}B"></span></div>
          <div data-value="{key}Gap"></div></div>"""

    return f"""
    <section class="quote-compare" data-quote-compare hidden lang="{t('zh-CN', 'en')}" aria-labelledby="qc-label">
      <div class="qc-top"><h3 id="qc-label">{t('比较两份报价','Compare two offers')}</h3><span>USD</span></div>
      <p id="qc-inputs">{t('两份报价按同样的数量、币种和交货点比较。已含内托时，每套另计费用填 0。用小数点，不加逗号。仅在复单确认免开机费时勾选。','Use the same quantity, currency and delivery point. Enter 0 for extras already included. Use a decimal point and no commas. Check a waiver only if confirmed.')}</p>
      <div class="qc-units">{control("units", t("每单套数","Sets per order"), "2000", t("套数填 1 至 1000000 的整数，不加分隔符。","Enter 1 to 1000000 whole sets without separators."))}
        <button type="button" data-reset>{t('恢复示例','Reset example')}</button></div>
      <div class="qc-columns">{column("A","1.25","0.15","150")}{column("B","1.36","0","230")}</div>
      <div data-summary>{line("first",t("首单","First run"))}{line("repeat",t("复单","Repeat"))}</div>
      <p id="qc-note" data-note role="status" aria-atomic="true"></p>
      <details><summary>{t('怎么算？','How to read the comparison')}</summary>
        <p>{t('单价与每套另计费用相加后乘套数，四舍五入到美分，再加收该单的开机费。复单若未勾选免收，则再次计入这笔费用。未计运费、税费和打样费。','Add extras to the unit price, multiply by the number of sets, then round half up to cents. Add setup to each order unless waived for the repeat. Freight, taxes and samples are excluded.')}</p>
        <p>{t('计算在本页完成，不上传输入。上方表格始终展示原示例。','Calculations run on this page. Your entries are not submitted. The example table above stays unchanged.')}</p>
      </details>
    </section>
    <script type="module" src="/assets/quote-compare.mjs?v={version}"></script>"""
