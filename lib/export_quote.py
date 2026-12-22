"""Static examples plus a local-only price preview for the export calculator."""
from html import escape

PATH = "/tools/export-quote-fob-cif-calculator"
ICC = "https://academy.iccwbo.org/incoterms/article/"

def questions(zh):
    if zh:
        return [
            ("海运、空运和多式联运怎么选？",
             "FOB 和 CIF 用于海运或内河运输。实际交给承运人的位置很重要。空运预算单独计算。若在集装箱码头交接或涉及多段运输，按合同核对 FCA、CPT 或 CIP 及其具体交货地点。"),
            ("目标毛利率用在什么地方？",
             "用成本除以一减目标毛利率，算出加价后的报价。EXW 使用工厂成本。FOB 和空运的起运段再加始发地费用。主运费和保险本例按成本计入，最终毛利率会变。"),
            ("保险试算中，保额和保费有什么区别？",
             "保额表示按约定计算的保障金额。保费是为这份保险支付的费用。下方链接给出从报价到保费的复算过程。实际保额、保障范围、最低保费与附加费请按合同及保险报价核实。"),
            ("复制给买家时会包含什么？",
             "只复制所选方案、数量、美元单价与合计，以及待确认条件。内部毛利、成本和汇率留在工作区。试算不提交输入内容。下方资源表单是单独的申请。"),
            ("怎样保证报价单价与总价一致？",
             "先将美元单价向上取到四位小数，乘实际数量，再将总额四舍五入至美分。缺失数字不会用示例值代替。只在所需输入完整时生成对应的预览。"),
        ]
    return [
        ("Can I use FOB or CIF for air or multimodal shipping?",
         "FOB and CIF cover sea and inland waterway shipments. The air budget is separate. For a container terminal handoff or several transport modes, check the agreed delivery point and the suitability of FCA, CPT or CIP."),
        ("Where does the target margin apply?",
         "Divide cost by one minus the target margin. EXW uses the factory cost. For FOB and the origin leg of the air estimate, include origin charges first. Main freight and cover are passed through at cost in this model, so the final percentage changes."),
        ("How does the insured amount differ from the premium?",
         "The amount insured is the value used for cover. The premium is the cost of that insurance. The worked example shows both. Confirm the sum insured, policy scope, minimum premium and fees with the insurer and your contract."),
        ("What goes into the buyer preview?",
         "Only the selected basis, quantity, USD unit price, total and conditions to confirm. The preview omits internal margin, costs and exchange rate. Calculations do not submit your inputs. The optional resource form is separate."),
        ("How can I reconcile the unit price and the total?",
         "The calculator rounds the quoted USD unit up to four decimals, multiplies by the quantity and rounds the total half up to cents. It only produces a preview when all required values for that basis are available."),
    ]


def render(zh, version):
    def t(cn, en):
        return cn if zh else en

    def field(key, name, title, guide, default, mode=''):
        inp = "numeric" if key=="qty" else "decimal"
        show = f' data-route="{mode}"' if mode else ''
        return f"""<label class="fq-control"{show} for="{name}"><span>{title}</span>
            <input type="text" autocomplete="off" spellcheck="false" id="{name}" inputmode="{inp}" data-fq="{key}" data-rule="{escape(title+' · '+guide)}" value="{default}" aria-describedby="{name}Hint fqIssue">
            <small id="{name}Hint">{guide}</small></label>"""

    def row(key, text, ship=''):
        mode = f' data-route="{ship}"' if ship else ''
        return f"""<tr data-result="{key}"{mode}><th scope="row">{text}</th>
          <td id="fqOut{key.title()}Unit" ><span class="fq-caption" aria-hidden="true">{t("单价","Unit price")}</span><span data-col="unit">—</span></td>
          <td id="fqOut{key.title()}Total" ><span class="fq-caption" aria-hidden="true">{t("合计","Order total")}</span><span data-col="total">—</span></td>
          <td ><span class="fq-caption" aria-hidden="true">{t("预计毛利","Gross profit")}</span><span data-col="profit">—</span></td><td ><span class="fq-caption" aria-hidden="true">{t("毛利率","Margin")}</span><span data-col="margin">—</span></td></tr>"""

    def preset(key,label):
        return f'<button type="button" data-fq-preset="{key}">{label}</button>'

    per_order = t("整单 0 至 1000 万，最多两位小数。","Order total, 0 to 10 million, up to two decimals.")
    cost = field("cost","fqUnitCost", t("工厂单件成本 · CNY","Factory cost per unit · CNY"),
                 t("0.01 至 1000 万，最多四位小数。","0.01 to 10 million, up to four decimals."),"36.00")
    qty = field("qty","fqQty", t("订单数量","Order quantity"), t("1 至 1 亿的整数。","Whole units from 1 to 100 million."),"2000")
    fx = field("fx","fqFx",t("每美元兑换人民币","CNY per USD"), t("0.1 至 100，最多四位小数。","0.1 to 100, up to four decimals."),"7.20")
    margin = field("margin","fqMargin", t("目标毛利率 · %","Target gross margin · %"),
                   t("0 至 85，最多两位小数。","0 to 85, up to two decimals."),"22")
    port = field("port","fqLocalPort", t("始发地费用 · CNY","Origin charges · CNY"),per_order,"3200")
    freight = field("freight","fqFreight", t("主程运费 · USD","Main freight · USD"),per_order,"1450")
    ins = field("ins","fqInsRate", t("水运保险费率 · %","Marine premium rate · %"),
                t("大于 0 且不超过 10，最多四位小数。","Above 0 up to 10, up to four decimals."),"0.30","sea")
    air = field("airFee","fqAirFee", t("空运保险费 · USD","Air insurance charge · USD"),per_order,"","air")
    return f"""
    <!-- kb:BN-F-0253 BN-F-0254 -->
    <div class="fq-example" data-fq-static>
      <h2>{t("计算示例 · 2,000 件","Worked example for 2,000 units")}</h2>
      <p>{t("示例采用每件 36 元、始发地费用 3,200 元、汇率 7.20 和 22% 目标毛利率。主程运费 1,450 美元，保险按 CIF 价格的 110% 和 0.30% 费率试算。",
             "Factory cost CNY 36 per unit, CNY 3,200 in origin charges, CNY 7.20 per USD and 22% target margin. The example uses USD 1,450 freight and a 0.30% premium on 110% of the CIF price.")}</p>
      <ul><li>EXW · $6.4103 × 2,000 = $12,820.60</li>
        <li>FOB · $6.6952 × 2,000 = $13,390.40</li>
        <li>CIF · $7.4448 × 2,000 = $14,889.60</li></ul>
      <p>{t("这是静态算例。交互试算需成功加载页面脚本。","These are static examples. Interactive estimates require the calculator script.")}</p>
    </div>
    <section class="dhc-shell fq-panel" id="bnQuoteCalc" data-zh="{int(zh)}" hidden aria-labelledby="fqHeading">
      <div class="fq-top"><h2 id="fqHeading">{t("内部核价","Internal costing")}</h2>
        <span data-example>{t("示例 · 2,000 件","Example · 2,000 units")}</span></div>
      <div class="fq-samples" role="group" aria-label="{t('载入示例','Load an example')}">
        {preset('fcl',t('海运 · 2,000 件','Ocean · 2,000'))}
        {preset('lcl',t('海运 · 500 件','Ocean · 500'))}
        {preset('air',t('空运 · 300 件','Air · 300'))}
        {preset('oem',t('海运 · 10,000 件','Ocean · 10,000'))}
      </div>
      <p class="fq-help">{t('点击示例会替换当前数字。输入用小数点，不加千位分隔符。主程运费和保险按整单计。','An example replaces the current figures. Use a decimal point without commas. Enter freight and cover for the whole order.')}</p>
      <div class="fq-grid">
        {qty}{cost}{fx}{margin}
        <label class="fq-control" for="fqRoute"><span>{t("运输范围","Transport")}</span>
          <select id="fqRoute" autocomplete="off" data-fq="mode">
            <option value="sea">{t('海运或内河运输','Sea or inland waterway')}</option>
            <option value="air">{t('空运费用预算','Air budget')}</option>
          </select>
          <small>{t('按双方约定的交货点核实。','Check the agreed delivery point.')}</small>
        </label>
        {port}{freight}{ins}{air}
      </div>
      <p class="fq-issue" role="alert" id="fqIssue" data-fq-issue hidden></p>
      <div class="fq-top fq-results"><h3>{t('内部对比 · 美元','Internal comparison · USD')}</h3><span data-gross></span></div>
      <div class="fq-table" role="region" tabindex="0" aria-label="{t('核价明细','Order cost comparison')}">
        <table><thead><tr><th scope="col">{t('范围','Basis')}</th><th scope="col">{t('单价','Unit price')}</th><th scope="col">{t('合计','Order total')}</th><th scope="col">{t('预计毛利','Gross profit')}</th><th scope="col">{t('毛利率','Margin')}</th></tr></thead><tbody>
          {row("EXW","EXW")}{row("FOB","FOB","sea")}{row("CIF","CIF","sea")}{row("AIR",t("空运预算","Air budget"),"air")}
        </tbody></table>
      </div>
      <details class="fq-private">
        <summary>{t("查看内部成本与计算顺序","Review internal costs and calculation order")}</summary>
        <dl><div><dt>{t("货物成本","Goods cost")}</dt><dd data-cost-entry="goods"></dd></div>
          <div><dt>{t("货物加始发地费用","Goods plus origin charges")}</dt><dd data-cost-entry="origin"></dd></div>
          <div><dt>{t("主程运费","Main freight")}</dt><dd data-cost-entry="freight"></dd></div>
          <div><dt>{t("保险费","Premium")}</dt><dd data-cost-entry="cover"></dd></div>
        </dl>
        <p>{t('目标毛利率只用于工厂或起运段。以成本除以一减毛利率，再将美元单价向上取到四位小数，乘数量后四舍五入到美分。下游计算沿用此合计。','The target applies to factory or origin costs. Divide those costs by one minus the target margin. Round the USD unit up to four decimals, multiply by quantity and round half up to cents. The next stage starts from that total.')}</p>
        <p data-route="sea">{t('CIF 试算以 FOB 合计加主程运费，再除以 1 − 1.10 × 保险费率。0.30% 代入 0.003。保费按最终 CIF 合计计算。实际保单以保险方确认为准。','For CIF, divide the FOB total plus freight by 1 − 1.10 × the premium rate. Use 0.003 for 0.30%. The estimated premium uses the resulting CIF total. Check the actual insurance terms separately.')}</p>
        <p data-route="air">{t('空运预算在起运段报价上加运费与单列保费，不指定贸易术语。仅在已核实无额外保险费用时填 0。','The air budget adds freight and the stated premium to the origin estimate. No trade rule is assigned. Use zero only if there is no extra insurance charge.')}</p>
        <p>{t('毛利按各档销售额减去对应成本，未包含未录入的税费、佣金、融资、换汇与交付费用。','Gross profit subtracts the included costs from each selling price. Omitted taxes, commissions, financing, exchange fees and delivery charges remain outside this model.')}</p>
      </details>

      <div class="fq-share">
        <div class="fq-top">
          <h3 id="fqBuyer">{t("客户预览","Buyer preview")}</h3>
          <div class="fq-selectors">
          <label for="fqLocale">{t("预览语言","Language")}
            <select id="fqLocale" autocomplete="off">
              <option value="en"{"" if zh else " selected"} lang="en">English</option>
              <option value="zh"{' selected' if zh else ''} lang="zh-CN">中文</option>
            </select>
          </label>
          <label for="fqBasis">{t("仅显示","Show only")}
            <select id="fqBasis" autocomplete="off">
              <option value="EXW">EXW</option>
              <option value="FOB" selected data-route="sea">FOB</option>
              <option value="CIF" data-route="sea">CIF</option>
              <option value="AIR" data-route="air">{t('空运预算','Air budget')}</option>
            </select>
          </label>
          </div>
        </div>
        <p class="fq-help">{t("核对下方文本再复制或打印。交货地点、运价、保险和有效期需另行确认。","Check the text before copying or printing. Confirm place, freight, cover and validity separately.")}</p>
        <p role="status" data-review hidden>{t("请先补全选中方案所需的输入。","Complete the inputs for the selected basis first.")}</p>
        <textarea data-draft rows="9" readonly spellcheck="false" autocomplete="off" aria-labelledby="fqBuyer"></textarea>
        <div class="fq-actions">
          <button type="button" id="fqCopyBtn" disabled>{t("复制客户预览","Copy buyer preview")}</button>
          <button type="button" data-print disabled>{t("打印预览","Print preview")}</button>
          <span data-copy-note role="status" aria-atomic="true"></span>
        </div>
      </div>
    </section>
    <style media="print">
      body > :not(.fq-paper) {{display:none!important}}
      body > pre.fq-paper[hidden] {{display:block!important;white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.7;background:white;color:#111;border:none;padding:12mm 5mm;font:14pt/1.8 system-ui,sans-serif}}
    </style>
    <script type="module" src="/assets/export-quote.mjs?v={version}"></script>
    <section class="fq-terms" aria-labelledby="fqTerms">
      <section id="fqInsurance" style="scroll-margin-top:104px">
          <h2>{t("保费计算示例","Worked example for the insurance premium")}</h2>
          <p>{t("假定 CIF 总价 15,000 美元，按 110% 计入保额，试算费率 0.30%。保额 15,000 × 1.10 = 16,500 美元，保费 16,500 × 0.003 = 49.50 美元。","Assume a CIF total of $15,000, cover at 110% and a sample rate of 0.30%. The amount insured is $15,000 × 1.10 = $16,500. The premium is $16,500 × 0.003 = $49.50.")}</p>
          <p>{t("这个算例使用固定数字。修改上面的报价不会改变本段，实际出单请核对合同和保险报价。","This fixed example stays the same when you edit the calculator. Check the sales contract and insurance quote before you issue an offer.")}</p>
        </section>
        <h2 id="fqTerms">{t("费用与风险在哪一步交接？","Where do costs and risk change hands?")}</h2>
      <p><strong>EXW</strong> · {t("写明交货地点。在约定地点将货物交由买方处置时交货，装车与出口安排需单独核实。","Name the collection point. Delivery occurs when goods are made available there. Check loading and export arrangements.")}</p>
      <p><strong>FOB</strong> · {t("写明装运港。货物在该港装上指定船舶时风险转移。主程运输通常由买方安排。","Name the shipment port. Risk transfers on board the nominated vessel there. The buyer normally arranges the main carriage.")}</p>
      <p><strong>CIF</strong> · {t("写明目的港。卖方安排至该港的运费与保险，风险仍在装运港装船时转移。买方另核进口手续、税费与后程。","Name the destination port. The seller arranges freight and insurance to it. Risk transfers on board at shipment. Check import formalities, duties and onward charges separately.")}</p>
      <p>{t("按实际交接点选择条款。集装箱在码头先交承运人时，应重新核对适用规则。","Choose a rule for the actual handoff. Review the terms for containers handed to a carrier before loading.")}</p>
      <p>{t("参考","References")} · <a href="{ICC}incoterms-2020-fca-or-fob/">ICC Academy · FCA / FOB</a> · <a href="{ICC}incoterms-2020-cfr-or-cif/">CFR / CIF</a> · <a href="{ICC}incoterms-2020-cip-or-cif/">CIP / CIF</a></p>
    </section>"""
