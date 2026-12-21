// A self-contained teaching exercise. No account or application state is read.
(() => {
  'use strict';
  const root = document.getElementById('bn-practice');
  if (!root) return;
  const zh = root.dataset.lang === 'zh';
  const tr = (cn, en) => zh ? cn : en;
  const cases = [
    ['Field No. 8','field8.example',tr('供应商登记','Supplier registration'),
      tr('香氛品牌官网展示了节日礼盒，也接受供应商注册。没有找到包装负责人或在谈项目。',
         'A fragrance brand lists holiday gift sets and accepts supplier registrations. The packaging contact and any open brief are unknown.'),'research'],
    ['Field No. 8 Studio','field8.example',tr('同一官网 · 售后客服','Same site · Customer support'),
      tr('第二条来源指向同一官网，只有退换货和售后入口。保留原公司，下一步做什么？',
         'A second source points to the same site. It handles returns and customer service. Keep the existing company. What should you do next?'),'research'],
    ['Byline Journal','byline.example',tr('媒体征稿','Press enquiries'),
      tr('行业杂志接受新品投稿。编辑部可以收新闻稿，尚无采购包装的证据。',
         'A trade publication invites product news. Its editors accept press releases. There is no evidence of a packaging project.'),'skip'],
    ['Estuary House','estuary.example',tr('采购团队来信','Verified purchasing team'),
      tr('已核实的采购团队请你评估两款礼盒，每款 1,200 件。来信只说明产品类型和数量。',
         'A verified purchasing team asks about two gift box designs, 1,200 units each. The brief gives only the product type and quantities.'),'project'],
  ];
  const actions = {
    research: tr('补查采购角色','Find the buying contact'),
    project: tr('核实项目规格','Check project details'),
    skip: tr('暂不作为买家','Set aside for now'),
  };
  const title = tr('四条线索，哪一家值得追问规格？','Four leads. Which one needs a follow-up?');
  const box = (tag, style, text) => {
    const e = document.createElement(tag);
    if (style) e.className = 'bn-p-' + style;
    if (text != null) e.textContent = text;
    return e;
  };
  const button = (choice, label, action, primary=false) => {
    const btn = box('button', primary ? 'primary' : 'option', label);
    btn.type = 'button';
    btn.dataset.choice = choice;
    btn.addEventListener('click', action);
    return btn;
  };
  let step=-1, retries=0, start=0, status='', finalSeconds=0;
  const records = new Map();
  function reset() {
    step=-1; retries=0; start=0; finalSeconds=0; status=''; records.clear();
    render(true);
  }
  function retry(text) {
    retries++; status=text + tr(' 请再选一次。',' Try again.'); render(true);
  }
  function decide(key) {
    const [company,domain,,,answer] = cases[step];
    if (key !== answer) {
      return retry([
        tr('官网产品能说明匹配度，还需找出采购角色。','A product match still leaves the buying role unknown.'),
        tr('客服入口没有补齐采购身份，官网相同只保留一家公司。','Support does not establish a buying role. Keep a single company for this site.'),
        tr('媒体征稿无法证明有采购项目。','A request for press releases is not a purchase request.'),
        tr('这次有明确的款式数和数量，可以继续问规格。','A direct project request includes designs and quantities. Ask for details.')
      ][step]);
    }
    const prior=records.get(domain);
    if (prior) prior.count++;
    else records.set(domain,{company,count:1,key});
    status=prior ? tr('同一官网已合并，两条来源都保留。','One company, both sources kept.') : '';
    step++; render(true);
  }
  function render(focus=false) {
    const panel=box('div','panel'), body=box('div','body'), rail=box('div','rail');
    const intro=step===-1, card=cases[step], done=step===6;
    const overline = intro ? tr('免安装练习','Try before installing') :
      card ? tr('来源 ','Source ') + (step+1) + ' / 4' :
      done ? tr('练习结果','Your result') : tr('项目复核','Project review');
    const heading = box('h3','title',intro ? title : card ? card[0] :
      done ? tr('模拟 CRM 已保留 1 个项目','1 project saved in the practice CRM') :
      tr('Estuary House 还缺什么？','What is missing from the Estuary House brief?'));
    heading.tabIndex=-1;
    body.append(box('p','kicker',overline),heading);
    const buttons=box('div','actions');
    if (intro) {
      body.append(box('p','copy',tr('查看四条来源，合并重复企业，找出一个可以继续谈的礼盒项目。',
        'Review four sources, combine duplicate companies and find the gift box project worth discussing.')));
      buttons.append(button('begin',tr('开始练习','Start the exercise'),()=>{
        start=Date.now(); step=0; render(true);
      },true));
    } else if (card) {
      body.append(box('p','domain',card[1]+'   ·   '+card[2]),box('p','copy',card[3]));
      Object.entries(actions).forEach(([key,value])=>buttons.append(button(key,value,()=>decide(key))));
    } else {
      body.append(box('p','copy',tr('两款礼盒，每款 1,200 件。','Two gift box designs, 1,200 units each.')));
      if (step===4) {
        body.append(box('p','prompt',tr('核价前，先确认哪两项？','Which two details should you confirm before quoting?')));
        const miss=()=>retry(tr('先看哪些信息会改变盒型或内部保护。','Think about what affects fit and protection.'));
        buttons.append(button('budget',tr('公司规模和年预算','Team size and annual budget'),miss),
          button('specs',tr('产品尺寸和内托要求','Product dimensions and insert needs'),()=>{status='';step=5;render(true);}),
          button('terms',tr('职级和付款方式','Job title and payment method'),miss));
      } else {
        body.append(box('p','prompt',tr('下一步先问单件产品的长、宽、高，再核对内托怎么固定产品。',
          'Ask for the length, width and height of each product. Then check how the insert should hold it in place.')));
        if (!done) buttons.append(button('transfer',tr('转入模拟 CRM','Save to practice CRM'),()=>{
          finalSeconds=Math.max(0,Math.floor((Date.now()-start)/1000)); step=6; render(true);
        },true));
        else body.append(box('p','time',tr('用时 '+finalSeconds+' 秒 · 重试 '+retries+' 次',
          finalSeconds+' seconds · '+retries+(retries===1?' retry':' retries'))));
      }
    }
    const msg=box('p','feedback',status);
    msg.setAttribute('role','status');
    body.append(buttons,msg);
    if (!intro) body.append(button('reset',tr('重新开始','Start over'),reset));
    rail.append(box('p','kicker',tr('本次练习','Exercise summary')));
    if (intro) {
      const stats=box('ol','steps');
      for (const [n,what] of [['04',tr('条线索来源','sources')],['03',tr('家独立公司','companies')],['01',tr('个具体项目','project')]]) {
        const li=box('li');li.append(box('strong','number',n),box('span',null,what));stats.append(li);
      }
      rail.append(stats);
    } else {
      rail.append(box('p','count',zh ? records.size+' 家企业' :
        records.size+(records.size===1?' company':' companies')));
      if (!records.size) rail.append(box('p','copy',tr('判断一条，保留一条依据。','Decide how to handle the first source.')));
      for (const entry of records.values()) {
        const line=box('div','result');
        line.append(box('b',null,entry.company),box('span',null,
          tr(entry.count+' 条来源',entry.count+(entry.count===1?' source':' sources'))+' · '+
          (done&&entry.key==='project'?tr('待补规格','Specs pending'):actions[entry.key])));
        rail.append(line);
      }
    }
    panel.append(body,rail);
    const privacy=box('p','privacy',tr('全部是虚构资料。练习不发信、不写入真实 CRM，重新开始就会清空。',
      'All examples are fictional. This exercise sends no email and makes no changes to your CRM. Start over to clear it.'));
    root.replaceChildren(panel,privacy);
    if (focus) heading.focus({preventScroll:true});
  }
  render();
})();
