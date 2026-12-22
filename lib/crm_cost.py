"""Render the local-only comparison using the same two annual prices as checkout cards."""
from html import escape
import json


def annual_rates(pricing):
    offers = {}
    for unit, field in (("USD", "priceUsdAnnual"), ("CNY", "priceCnyAnnual")):
        offers[unit] = {
            item["id"]: {"seats": item["seats"], "price": str(item[field])}
            for item in pricing if item["id"] in {"team", "pro"}
        }
        if set(offers[unit]) != {"team", "pro"}:
            raise ValueError("Annual pricing missing")
    return escape(json.dumps(offers, separators=(',', ':')), quote=True)


def annual_options(zh, pricing, version):
    def t(cn, en):
        return cn if zh else en

    prefix = "/zh" if zh else ""
    rates = annual_rates(pricing)
    return f"""
    <section id="spotlight-pricing" aria-labelledby="annualTitle">
      <div class="annual-pick" hidden lang="{t('zh-CN','en')}" data-annual-options data-prices="{rates}">
        <div>
          <span class="annual-kicker">{t('设备预算 · 年度授权','Equipment budget · Annual licences')}</span>
          <h2 id="annualTitle">{t('需要给几台电脑授权？','How many computers need access?')}</h2>
          <div class="annual-controls">
            <label for="bnSeatSlider">{t('电脑数量','Computers')}</label>
            <strong data-annual="selected">3</strong>
            <input type="range" min="1" max="10" value="3" aria-describedby="licenceMethod" id="bnSeatSlider" data-annual="count">
          </div>
          <label for="annualCurrency">{t('比较币种','Comparison currency')}</label>
          <select id="annualCurrency" data-annual="currency">
            <option value="USD"{' selected' if not zh else ''}>USD ($)</option>
            <option value="CNY"{' selected' if zh else ''}>CNY (¥)</option>
          </select>
          <label for="annualAlternative">{t('可选，其他方案每台电脑的年费','Other annual price per computer, optional')} (<span data-annual="unit">{t('CNY','USD')}</span>)</label>
          <input type="text" inputmode="decimal" autocomplete="off" spellcheck="false" id="annualAlternative" data-annual="other" aria-describedby="annualComparison">
          <p>{t('只在本页计算。请填写同币种、同期限的单台年费。换币种后重新输入。','Use a quote in the same currency and for the same term. Changing currency clears the quote. Calculations run here in your browser.')}</p>
        </div>
        <div class="annual-breakdown" role="status" aria-live="polite" aria-atomic="true">
          <span class="annual-kicker">{t('可选组合中较低的年费','Lowest annual total among these options')}</span>
          <strong class="annual-total" data-annual="total">—</strong>
          <p data-annual="basket"></p>
          <dl>
            <div><dt>{t('全部使用专业年卡','Pro only')}</dt><dd data-annual="costPro"></dd></div>
            <div><dt>{t('全部使用团队年卡','Team only')}</dt><dd data-annual="costTeam"></dd></div>
          </dl>
          <p id="annualComparison" data-annual="comparison"></p>
        </div>
        <p class="annual-method" id="licenceMethod">{t('按下方授权价组合独立订单，取可覆盖全部设备的最低合计。此处仅估算授权费，组合购买需分别确认订单与设备。税费、检索、模型、邮箱和迁移另计。','The estimate combines separate orders at the listed annual prices and takes the lowest total covering every computer. Confirm each order and device before buying. Add tax, search, model, email and migration costs separately.')}</p>
      </div>
      <script type="module" src="/assets/crm-cost.mjs?v={version}"></script>
      <div class="annual-links">
        <a href="{prefix}/pricing">{t('核对各档授权和付款方式','Review all plans and terms')}</a>
        <a href="{prefix}/docs/export-crm-3-year-tco-local-vs-cloud#cost-estimate">{t('把使用费计入三年总预算','Include running costs in the three-year budget')}</a>
      </div>
    </section>"""


def crm_cost(zh, pricing, version):
    def t(cn, en):
        return cn if zh else en

    def option(key, label, active):
        selected = " selected" if active else ""
        return f'<option value="{key}"{selected}>{label}</option>'

    def selector(key, label, choices):
        return (f'<label><span class="cost-name">{label}</span>'
                f'<select autocomplete="off" data-cost="{key}">{choices}</select></label>')

    def entry(key, label, value="0", count=False):
        unit = '' if count else ' <small data-unit></small>'
        mode = 'numeric' if count else 'decimal'
        return (f'<label><span class="cost-name">{label}</span>{unit}'
                f'<input autocomplete="off" type="text" inputmode="{mode}" data-cost="{key}"'
                f' value="{value}" spellcheck="false" aria-describedby="cost-note cost-wait"></label>')

    def extra(side, label):
        setup = t("一次性投入", "One-time setup")
        annual = t("年度其他支出", "Other costs per year")
        return (f'<fieldset><legend>{label}</legend><div class="cost-fields">'
                f'{entry(side+"Once", setup)}{entry(side+"Annual", annual)}</div></fieldset>')

    def lines(side, title):
        return f"""<div class="cost-side">
          <div><strong>{title}</strong><bdi data-cost="{side}Total"></bdi></div>
          <div class="cost-track" aria-hidden="true"><span data-cost="{side}Bar"></span></div>
          <p data-cost="{side}Line"></p><p data-cost="{side}Extra"></p>
        </div>"""

    rates = annual_rates(pricing)
    plan = option('team', t('Team 团队年卡', 'Team annual'), True) + option('pro', t('Pro 单机年卡', 'Pro annual'), False)
    currency = option('USD', t('USD 美元', 'USD'), not zh) + option('CNY', t('CNY 人民币', 'CNY'), zh)
    return f"""
<section hidden data-crm-cost data-prices="{rates}" lang="{t('zh-CN','en')}" id="cost-estimate" aria-labelledby="cost-heading">
  <div class="cost-title">
    <h3 id="cost-heading">{t('比较你的三年预算','Compare your three-year budget')}</h3>
    <span>{t('36 个月', '36 months')}</span>
  </div>
  <p id="cost-note">{t('单币种计算，不换汇。按每人一台电脑估算，其他费用填写整个团队的总额。','Use one currency. No exchange rates are applied. Assume one device per user. Enter extra costs for the whole team.')}</p>
  <div class="cost-fields">
    {selector("currency",t('币种','Currency'),currency)}
    {selector("plan",t('桌面端授权','Desktop plan'),plan)}
    {entry('seats',t('使用人数','Users'),'5',True)}
    {entry('monthly',t('云端每席月费','Cloud per user per month'),'')}
  </div>
  <p class="cost-rate">BuyerNova · <span data-cost="rate"></span></p>
  <details>
    <summary>{t('计入培训、迁移与维护费用','Include training, migration and maintenance')}</summary>
    {extra('desktop',t('桌面方案','Desktop costs'))}
    {extra('cloud',t('云端方案','Cloud costs'))}
  </details>
  <div class="cost-actions">
    <button data-cost="example" type="button">{t('载入 5 人示例','Load five-user example')}</button>
    <button data-cost="reset" type="button">{t('重置当前币种','Reset this currency')}</button>
  </div>
  <p data-cost="waiting" role="status" id="cost-wait"></p>
  <div data-cost="results" hidden>
    <p data-cost="capacity"></p>
    {lines('desktop', t('桌面端三年合计','Desktop total'))}
    {lines('cloud', t('云端三年合计','Cloud total'))}
    <p role="status" data-cost="difference"></p>
    <p data-cost="crossover"></p>
    <button type="button" data-cost="copy" disabled>{t('复制计算明细','Copy cost breakdown')}</button>
    <span role="status" data-cost="copied"></span>
    <textarea hidden readonly rows="7" aria-label="{t('估算明细','Estimate details')}" data-cost="manual"></textarea>
  </div>
  <p class="cost-note">{t('示例月费为假设输入。按整份年卡计算，不混搭套餐。输入留在此页面，复制前请核对费用范围。','Example rates are hypothetical. Annual packs are priced in full without mixing plans. Inputs stay on this page. Check the scope before copying.')}</p>
</section>
<script type="module" src="/assets/crm-cost.mjs?v={version}"></script>"""
