// The three-year estimate runs locally. All amounts are integer cents within a single price sheet.
export function amount(value) {
  if (typeof value !== 'string') return null;
  const input = value.trim();
  if (!/^(?:0|[1-9]\d{0,6})(?:\.\d{1,2})?$/.test(input)) return null;
  const [whole, fractional=''] = input.split('.');
  return Number(whole) * 100 + Number(fractional.padEnd(2, '0'));
}

const moneyFields = ['monthly','desktopOnce','desktopAnnual','cloudOnce','cloudAnnual'];
export function estimate(inputs, prices) {
  const { currency, plan } = inputs;
  if (!['USD','CNY'].includes(currency)) return {error:'currency'};
  if (!['pro','team'].includes(plan)) return {error:'plan'};
  if (typeof inputs.seats !== 'string' || !/^(?:[1-9]\d?|100)$/.test(inputs.seats.trim())) return {error:'seats'};
  const seats = Number(inputs.seats);
  const rate = prices?.[currency]?.[plan];
  const price = amount(rate?.price);
  if (!price || !Number.isInteger(rate.seats) || rate.seats < 1 || rate.seats > 100) return {error:'rates'};
  const costs = {};
  for (const name of moneyFields) {
    costs[name] = amount(inputs[name]);
    if (costs[name] === null) return {error:name};
  }
  const packs = Math.ceil(seats / rate.seats);
  const licence = price * packs * 3;
  const desktop = licence + costs.desktopOnce + 3 * costs.desktopAnnual;
  const fixedCloud = costs.cloudOnce + 3 * costs.cloudAnnual;
  const subscription = 36 * seats * costs.monthly;
  const cloud = fixedCloud + subscription;
  const firstHigher = Math.max(0, Math.floor((desktop - fixedCloud) / (36 * seats)) + 1);
  return {currency, plan, seats, ...costs, packs, price, capacity: packs*rate.seats,
    licence, desktop, subscription, cloud, cloudMinusDesktop:cloud-desktop, firstHigher};
}

function formatPrice(cents,currency) {
  return currency + ' ' + (cents/100).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
}

function describe(r,zh) {
  const t=(z,e)=>zh?z:e, money=n=>formatPrice(n,r.currency);
  const title = t('三年 CRM 成本估算','Three-year CRM cost estimate');
  const plan = r.plan==='team' ? 'Team' : 'Pro';
  const capacity = t(
    r.seats+' 人 · '+plan+' 年度授权 × '+r.packs+' · 共 '+r.capacity+' 席，空余 '+(r.capacity-r.seats)+' 席',
    r.seats+' users · '+plan+' annual × '+r.packs+' · '+r.capacity+' seats, '+(r.capacity-r.seats)+' unused');
  const desktopLine = t('授权','Licences')+' '+money(r.price)+' × '+r.packs+' × 3 = '+money(r.licence);
  const cloudLine = t('订阅','Subscription')+' '+money(r.monthly)+' × '+r.seats+' × 36 = '+money(r.subscription);
  const extra = (once,annual)=>t('一次性 ','Setup ')+money(once)+t('，每年 ',' · Yearly ')+money(annual)+' × 3';
  const delta = r.cloudMinusDesktop;
  const difference = delta===0 ? t('两项估算相同','Both estimates are equal')
    : (delta>0 ? t('桌面方案少支出 ','Desktop costs less by ') : t('云端方案少支出 ','Cloud costs less by ')) + money(Math.abs(delta));
  const crossover = r.firstHigher===0
    ? t('即使每席月费为零，云端方案的其他费用也已超过桌面总额。','Cloud extras alone exceed the desktop total, even at a zero seat price.')
    : t('其他条件保持不变，云端每席月费从 '+money(r.firstHigher)+' 起，三年总计会高于桌面方案。',
        'With other inputs fixed, the first monthly seat price that puts cloud above desktop is '+money(r.firstHigher)+'.');
  return {title,capacity,desktopLine,cloudLine,difference,crossover,
    desktopExtra:extra(r.desktopOnce,r.desktopAnnual),cloudExtra:extra(r.cloudOnce,r.cloudAnnual),
    desktopTotal:money(r.desktop),cloudTotal:money(r.cloud)};
}

export function report(r,zh) {
  const s=describe(r,zh);
  return [s.title,s.capacity,'',(zh?'桌面端合计 ':'Desktop total ')+s.desktopTotal,s.desktopLine,s.desktopExtra,
    '',(zh?'云端合计 ':'Cloud total ')+s.cloudTotal,s.cloudLine,s.cloudExtra,'',s.difference,s.crossover,
    zh?'假设三年价格和人数不变。仅含已填项目，未换汇。实际套餐和费用以报价为准。'
      :'Fixed headcount and prices for three years. Includes only entered costs, with no currency conversion. Confirm package availability and fees.'].join('\n');
}

function mount(root) {
  const zh=root.lang.startsWith('zh'), t=(z,e)=>zh?z:e;
  const prices=JSON.parse(root.dataset.prices);
  const by=name=>root.querySelector('[data-cost="'+name+'"]');
  const fields = ['currency','plan','seats',...moneyFields];
  const read=()=>Object.fromEntries(fields.map(k=>[k,by(k).value]));
  const blank={monthly:'',desktopOnce:'0',desktopAnnual:'0',cloudOnce:'0',cloudAnnual:'0'};
  const drafts=new Map();
  let currency=by('currency').value;
  let revision=0;
  const errorFor = key=>key==='seats'?t('人数须为 1 至 100 的整数。','Use a whole number from 1 to 100.')
    : ['rates','currency','plan'].includes(key)?t('价格暂不可用，请核对价格页。','Pricing unavailable. Check the pricing page.')
    : t('请输入 0 至 9999999.99 的数字，最多两位小数，不要加币种或千位分隔符。','Enter 0 to 9999999.99 with up to two decimals and no commas or currency symbol.');
  function render() {
    const inputs=read(),r=estimate(inputs,prices);
    revision++;
    by('copied').textContent='';
    by('manual').value='';
    by('manual').hidden=true;
    by('copy').disabled=true;
    for(const k of fields)by(k).removeAttribute('aria-invalid');
    for(const el of root.querySelectorAll('[data-unit]'))el.textContent=currency;
    const row=prices[currency]?.[inputs.plan];
    by('rate').textContent=row?formatPrice(amount(row.price),currency)+t(' / 年 · 每份 '+row.seats+' 席',' / year · '+row.seats+' seats per licence'):'';
    by('results').hidden=!!r.error;
    by('waiting').hidden=!r.error;
    if (r.error) {
      const el=by(r.error);
      if(r.error==='monthly' && inputs.monthly===''){
        by('waiting').textContent=t('输入云端每席月费，或载入示例查看三年对比。','Enter the monthly cloud price per user or load an example.');
      } else {
        if(el) el.setAttribute('aria-invalid','true');
        const label=el?.closest('label')?.querySelector('.cost-name')?.textContent || '';
        by('waiting').textContent=label+' · '+errorFor(r.error);
      }
      return;
    }
    const view=describe(r,zh);
    for(const [k,v] of Object.entries(view)){
      const el=by(k);
      if(el)el.textContent=v;
    }
    const max=Math.max(r.desktop,r.cloud);
    by('desktopBar').style.width=(100*r.desktop/max)+'%';
    by('cloudBar').style.width=(100*r.cloud/max)+'%';
    by('copy').disabled=false;
  }
  for (const k of fields) {
    const el=by(k);
    el.addEventListener(el.tagName==='SELECT'?'change':'input',()=>{
      if(k==='currency'){
        drafts.set(currency,Object.fromEntries(moneyFields.map(id=>[id,by(id).value])));
        currency=el.value;
        const current=drafts.get(currency)||blank;
        for(const name of moneyFields)by(name).value=current[name];
      }
      render();
    });
  }
  function reset(sample){
    for(const name of moneyFields)by(name).value=blank[name];
    by('seats').value='5';
    by('plan').value='team';
    if(sample)by('monthly').value=currency==='CNY'?'180':'25';
    render();
    by('monthly').focus({preventScroll:true});
  }
  by('reset').addEventListener('click',()=>reset(false));
  by('example').addEventListener('click',()=>reset(true));
  by('copy').addEventListener('click',async()=>{
    const result=estimate(read(),prices);
    if(result.error)return render();
    const text=report(result,zh), version=revision;
    by('copy').disabled=true;
    try {
      await navigator.clipboard.writeText(text);
      if(version!==revision)return;
      by('manual').hidden=true;
      by('copied').textContent=t('已复制计算条件与结果。','Inputs and results copied.');
    }catch {
      if(version!==revision)return;
      const area=by('manual');
      area.value=text; area.hidden=false; area.focus(); area.select();
      by('copied').textContent=t('请手动复制下方内容。','Copy the selected text below.');
    }finally{
      if(version===revision)by('copy').disabled=false;
    }
  });
  render();
  root.hidden=false;
}

if(typeof document!=='undefined')document.querySelectorAll('[data-crm-cost]').forEach(mount);

// Independent annual orders. A combined total is a planning example, not a new SKU.
export function annualOptions(count,currency,alternative,rates) {
  if(typeof count!=='string'||!/^(?:[1-9]|10)$/.test(count))return {error:'count'};
  if(!['USD','CNY'].includes(currency))return {error:'currency'};
  const plan=rates?.[currency],p=amount(plan?.pro?.price),t=amount(plan?.team?.price);
  const size=plan?.team?.seats;
  if(!p||!t||plan.pro.seats!==1||!Number.isInteger(size)||size<1||size>100)return {error:'rates'};
  if(typeof alternative!=='string')return {error:'input'};
  const ref=amount(alternative);
  if(alternative.trim()!==''&&ref===null)return {error:'input'};
  const n=Number(count),max=Math.ceil(n/size);
  let best;
  for(let team=0;team<=max;team++){
    const pro=Math.max(n-team*size,0);
    const unused=pro+team*size-n;
    const total=team*t+pro*p;
    if(!best||total<best.total||(total===best.total&&unused<best.unused))best={pro,team,total,unused};
  }
  const other=ref===null?null:ref*n;
  return {...best,other,allPro:p*n,allTeam:t*max,difference:other===null?null:other-best.total};
}

function mountAnnual(root){
  const zh=root.lang.startsWith('zh'),t=(cn,en)=>zh?cn:en;
  const $=id=>root.querySelector('[data-annual="'+id+'"]');
  const prices=JSON.parse(root.dataset.prices);
  const seats=$('count'), alternative=$('other'), currency=$('currency');
  let previousCurrency=currency.value;
  function render(){
    const unit=currency.value;
    const count=seats.value;
    const changed=unit!==previousCurrency;
    if(changed){alternative.value='';previousCurrency=unit;}
    const x=annualOptions(count,unit,alternative.value,prices);
    const cost=v=>(unit==='USD'?'$':'¥')+(v/100).toLocaleString('en-US',{minimumFractionDigits:v%100?2:0,maximumFractionDigits:2});
    $('unit').textContent=unit;
    $('selected').textContent=count;
    seats.setAttribute('aria-valuetext',zh?count+' 台电脑':count+(count==='1'?' computer':' computers'));
    $('total').textContent='—';
    $('basket').textContent=$('costPro').textContent=$('costTeam').textContent='';
    alternative.setAttribute('aria-invalid',x.error==='input'?'true':'false');
    if(x.error){
      $('comparison').textContent=x.error==='input'?
        t('请输入非负年费，最多七位整数和两位小数，省略千分位。','Enter a nonnegative annual fee with up to seven digits and two decimals. Omit commas.'):
        t('无法核对报价，请查看授权价格表。','Prices unavailable. Check current licence terms.');
      return;
    }
    $('total').textContent=cost(x.total);
    const packs=[];
    if(x.team)packs.push(t('团队年卡','Team')+' × '+x.team);
    if(x.pro)packs.push(t('专业年卡','Pro')+' × '+x.pro);
    $('basket').textContent=packs.join(' + ')+(x.unused?t('，空余 '+x.unused+' 个设备名额',' · '+x.unused+' unused device slots'):'');
    $('costPro').textContent=cost(x.allPro);
    $('costTeam').textContent=cost(x.allTeam);
    const diff=x.difference;
    $('comparison').textContent=diff===null?(changed?
      t('币种已变更，请重新填写同币种的报价。','Currency changed. Enter a new quote in the same currency.'):
      t('填写可比报价后，这里会显示两边的年费差额。','Enter a comparable quote to see the annual difference.')):
      t('对方年费合计 ','Other annual total ')+cost(x.other)+' · '+
      (diff===0?t('两项相同','Same price'):(zh?(diff>0?'本组合少 ':'本组合多 ')+cost(Math.abs(diff)):'These licences cost '+cost(Math.abs(diff))+(diff>0?' less':' more')));
  }
  for(const el of [seats,alternative,currency])el.addEventListener('input',render);
  currency.addEventListener('change',()=>{if(previousCurrency!==currency.value)render();});
  window.addEventListener('pageshow',render);
  render();root.hidden=false;
}

if(typeof document!=='undefined')document.querySelectorAll('[data-annual-options]').forEach(mountAnnual);
