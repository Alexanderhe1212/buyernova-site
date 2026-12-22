// No form, network or persistent storage. Dollar amounts are integer cents;
// offered unit prices and CNY/USD spot rates use four decimal places.
const preset=(mode,cost,qty,port,freight,ins,fx,margin)=>Object.freeze({
  mode,cost,qty,port,freight,ins,fx,margin,airFee:mode==='air'?'0':''
});
export const examples=Object.freeze({
  fcl:preset('sea','36.00','2000','3200','1450','0.30','7.20','22'),
  lcl:preset('sea','58','500','1650','480','0.30','7.20','25'),
  air:preset('air','115','300','950','1850','','7.20','28'),
  oem:preset('sea','18.50','10000','4800','2600','0.25','7.20','18')
});
const ranges=Object.freeze({
  cost:   [4,100n,100000000000n],
  qty:    [0,1n,100000000n],
  port:   [2,0n,1000000000n],
  freight:[2,0n,1000000000n],
  ins:    [4,1n,100000n],
  fx:     [4,1000n,1000000n],
  margin: [2,0n,8500n],
  airFee: [2,0n,1000000000n]
});
function decimal(raw,[digits,low,high]){
  if (typeof raw!=='string' || raw.length>32) return null;
  const s=raw.trim();
  if (!/^(?:(?:0|[1-9]\d{0,8})(?:\.\d{1,4})?|\.\d{1,4})$/.test(s)) return null;
  const [head,tail='']=s.split('.');
  if(tail.length>digits) return null;
  const scaled=BigInt((head || '0')+tail.padEnd(digits,'0'));
  return scaled<low || scaled>high ? null : scaled;
}
const ceil=(x,y)=>(x+y-1n)/y;
const halfUp=(x,y)=>(2n*x+y)/(2n*y);
const thousands=x=>x.replace(/\B(?=(\d{3})+(?!\d))/g,',');
export function amount(n,digits=2){
  const s=String(n<0n?-n:n).padStart(digits+1,'0');
  return (n<0n?'-':'')+thousands(s.slice(0,-digits))+'.'+s.slice(-digits);
}
export function percent(profit,sale){
  if(!sale) return '—';
  const v=halfUp((profit<0n?-profit:profit)*10000n,sale);
  return amount(profit<0n?-v:v)+'%';
}

function line(unit,qty,cost,cover=0n){
  const total=halfUp(unit*qty,100n);
  return {unit,total,cover,profit:total-cost-cover};
}
export function calculate(row){
  const out={errors:[]};
  if(!['sea','air'].includes(row?.mode))return {errors:['mode']};
  const sea=row.mode==='sea';
  const inputs=['cost','qty','fx','margin','port','freight',sea?'ins':'airFee'];
  const v={};
  for (const key of inputs){
    v[key]=decimal(row[key],ranges[key]);
    if(v[key]===null)out.errors.push(key);
  }
  if(['cost','qty','fx','margin'].some(k=>v[k]===null))return out;
  const {qty,fx,cost,port,margin,freight,ins,airFee}=v;
  out.qty=qty;
  const base=cost*qty;
  out.costs={goods:halfUp(base*100n,fx)};
  // Round the quoted unit up before extending it. All downstream costs use
  // the same extended amount visible in the previous row.
  const price=cny4=>ceil(cny4*100000000n,fx*qty*(10000n-margin));
  const exw=line(price(base),qty,out.costs.goods);
  if(!exw.total){out.errors.push('precision');return out}
  out.EXW=exw;
  if(port===null)return out;
  const start=base+port*100n;
  const origin=out.costs.origin=halfUp(start*100n,fx);
  const originLine=line(price(start),qty,origin);
  if(sea)out.FOB=originLine;
  if(out.errors.length)return out;
  out.costs.freight=freight;
  const subtotal=originLine.total+freight;
  if(sea){
    // 110% assumed cover, with rate entered as a percentage (4 decimal places).
    const ratio=11n*ins;
    const d=10000000n;
    const unit=ceil(subtotal*100n*d,qty*(d-ratio));
    const premium=halfUp(halfUp(unit*qty,100n)*ratio,d);
    out.CIF=line(unit,qty,origin+freight,premium);
  }else{
    out.AIR=line(ceil((subtotal+airFee)*100n,qty),qty,origin+freight,airFee);
  }
  return out;
}

const scopes=Object.freeze({
  EXW:['EXW · 具体交货地点待确认','EXW · Collection point to confirm'],
  FOB:['FOB · 装运港待确认','FOB · Port of shipment to confirm'],
  CIF:['CIF · 目的港待确认','CIF · Destination port to confirm'],
  AIR:['空运预算 · 航线与交付范围待确认','Air budget · Route and delivery scope to confirm']
});
// A draft is built from a single trade basis and public price fields only.
export function preview(result,key,zh){
  if(typeof key!=='string'||!Object.hasOwn(scopes,key)||!result?.[key])return '';
  const {unit,total}=result[key];
  const qty=thousands(String(result.qty));
  return [zh?'价格试算 · 美元':'Price estimate · USD',
    scopes[key][zh?0:1],
    (zh?'数量 · ':'Quantity · ')+qty,
    (zh?'试算单价 · $':'Unit price · $')+amount(unit,4),
    (zh?'试算合计 · $':'Estimated total · $')+amount(total),
    zh?'规格、运输条件、付款方式和有效期有待双方确认。':'Subject to confirmation of specifications, shipping terms, payment and validity.'
  ].join('\n');
}

// Bind only the calculator. The separate email resource form receives no input here.
function attach(root){
  const zh=root.dataset.zh==='1';
  const tr=(z,e)=>zh?z:e;
  const pick=s=>root.querySelector(s);
  const fields=[...root.querySelectorAll('[data-fq]')];
  const paper=document.createElement('pre');
  paper.hidden=true;
  paper.className='fq-paper';
  document.body.appendChild(paper);
  const controls=Object.fromEntries(fields.map(f=>[f.dataset.fq,f]));
  const gross=pick('[data-gross]');
  const language=pick('#fqLocale');
  const choose=pick('#fqBasis');
  const review=pick('[data-review]');
  const draft=pick('[data-draft]');
  const status=pick('[data-copy-note]');
  const copy=pick('#fqCopyBtn');
  const warn=pick('[data-fq-issue]');
  const current=()=>Object.fromEntries(fields.map(f=>[f.dataset.fq,f.value]));
  let revision=0, busy=false;
  function fitPreview(){
    if(draft.hidden||root.hidden||!draft.clientWidth)return;
    draft.style.height='auto';
    draft.style.height=(draft.scrollHeight+4)+'px';
  }
  function render(){
    revision++;
    status.textContent='';
    status.classList.remove('fq-attention');
    const input=current();
    const sea=input.mode==='sea';
    root.querySelectorAll('[data-route]').forEach(el=>{
      const other=el.dataset.route!==input.mode;
      el.hidden=other;
      if(el.tagName==='OPTION')el.disabled=other;
    });
    controls.ins.disabled=!sea;
    controls.airFee.disabled=sea;
    if(choose.selectedOptions[0]?.disabled)choose.value=sea?'FOB':'AIR';
    const r=calculate(input);
    for(const f of fields)f.removeAttribute('aria-invalid');
    for(const key of r.errors)controls[key]?.setAttribute('aria-invalid','true');
    const errors=r.errors.map(k=>controls[k]?.dataset.rule ||
      tr('金额不足一美分，请核实币种、数量和成本。','The order is below one cent. Check currency, quantity and cost.'));
    warn.textContent=errors.join(' ');
    warn.hidden=!errors.length;
    for(const term of ['EXW','FOB','CIF','AIR']){
      const area=pick('[data-result='+term+']');
      const row=r[term];
      area.classList.toggle('fq-current',term===choose.value);
      const cell=k=>area.querySelector('[data-col='+k+']');
      cell('unit').textContent=row?'$'+amount(row.unit,4):'—';
      cell('total').textContent=row?'$'+amount(row.total):'—';
      cell('profit').textContent=row?'$'+amount(row.profit):'—';
      cell('margin').textContent=row?percent(row.profit,row.total):'—';
    }
    const cost=r.costs;
    const term=sea?'CIF':'AIR';
    for(const [key,val] of Object.entries({
      goods:cost?.goods,origin:cost?.origin,freight:cost?.freight,cover:r[term]?.cover
    })){
      pick('[data-cost-entry='+key+']').textContent=typeof val==='bigint'?'$'+amount(val):'—';
    }
    pick('.fq-table').classList.toggle('fq-wide',
      ['EXW','FOB','CIF','AIR'].some(k=>r[k]&&r[k].total>=100000000n));
    draft.lang=paper.lang=language.value==='zh'?'zh-CN':'en';
    const text=preview(r,choose.value,language.value==='zh');
    const chosen=r[choose.value];
    draft.value=text;
    draft.rows=2;
    paper.textContent=text || tr('尚未生成价格试算。','No estimate is available.');
    draft.hidden=!text;
    fitPreview();
    review.hidden=!!text;
    gross.textContent=chosen?tr('本项毛利率 ','Selected margin ')+percent(chosen.profit,chosen.total):tr('本项待补全','Selected basis incomplete');
    copy.disabled=!text || busy;
    pick('[data-print]').disabled=!text;
    root.classList.toggle('fq-incomplete',!text);
    return text;
  }
  function presetClick(e){
    const key=e.currentTarget.dataset.fqPreset;
    if(!Object.hasOwn(examples,key))return;
    const data=examples[key];
    for(const f of fields)f.value=data[f.dataset.fq];
    choose.value=data.mode==='sea'?'FOB':'AIR';
    render();
    pick('[data-example]').textContent=tr('已加载示例 · ','Example loaded · ')+e.currentTarget.textContent.trim();
  }
  function edit(e){
    if(e.target===controls.mode)choose.value=controls.mode.value==='sea'?'FOB':'AIR';
    if(e.target!==choose&&e.target!==language)pick('[data-example]').textContent=tr('已调整参数','Custom values');
    render();
  }
  for(const f of [...fields,choose,language]){
    f.addEventListener('input',edit);
    f.addEventListener('change',edit);
  }
  root.querySelectorAll('[data-fq-preset]').forEach(b=>b.addEventListener('click',presetClick));
  function reviewed(){
    const before=draft.value;
    const current=render();
    if(current && current!==before){
      status.classList.add('fq-attention');
      status.textContent=tr('价格已变化，请核对更新后的预览。','Prices changed. Check the new preview first.');
      return '';
    }
    return current;
  }
  async function copyDraft(){
    if(busy)return;
    const text=reviewed();
    if(!text)return;
    const ref=revision;
    busy=true;
    copy.disabled=true;
    status.textContent=tr('正在复制…','Copying…');
    let done=false;
    try{
      await navigator.clipboard.writeText(text);
      done=true;
    }catch{
      // No implicit fallback. Select only a current, reviewed price.
      if(ref===revision){
        draft.focus();
        draft.select();
      }
    }finally{
      busy=false;
      copy.disabled=!draft.value;
      const stale=ref!==revision;
      status.classList.toggle('fq-attention',stale||!done);
      status.textContent=stale
        ? tr('试算已变动。请重新核对预览并复制，剪贴板中可能仍是先前版本。','Values changed. Review and copy again. The clipboard may hold an earlier version.')
        : done ? tr('已复制客户预览。','Buyer preview copied.')
          : tr('浏览器没有完成复制，请手动复制已选中的预览。','Copy failed. Copy the selected preview manually.');
    }
  }
  copy.addEventListener('click',copyDraft);
  pick('[data-print]').addEventListener('click',()=>{if(reviewed())window.print()});
  window.addEventListener('pageshow',render);
  window.addEventListener('beforeprint',render);
  root.hidden=false;
  render();
  window.addEventListener('resize',fitPreview);
  if(document.fonts)document.fonts.ready.then(fitPreview);
  const fallback=document.querySelector('[data-fq-static]');
  if(fallback)fallback.hidden=true;
}
if(typeof document!=='undefined'){
  const root=document.getElementById('bnQuoteCalc');
  if(root)attach(root);
}
