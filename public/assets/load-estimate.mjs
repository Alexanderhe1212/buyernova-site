// Reference units in mm and kg. Fleet examples, never a freight or payload approval.
export const equipment = [
  { name: '20GP', inside: [5900, 2352, 2395], door: [2340, 2292], kg: 28130, rate: 'gp', ref: '20-standard' },
  { name: '40GP', inside: [12032, 2352, 2395], door: [2340, 2292], kg: 28750, rate: 'std', ref: '40-standard' },
  { name: '40HQ', inside: [12032, 2350, 2700], door: [2340, 2597], kg: 28600, rate: 'hq', ref: '40-standard-high-cube' },
];

const presets = {
  hardware: [42,32,28,24,350], textiles: [60,40,40,14.5,420],
  electronics: [45,35,30,12,200], consumer: [50,40,35,18,260],
};
const keys = ['l','w','h','kg','n','lcl','gp','std','hq'];
const round = n => Number(n.toFixed(9));

function number(raw, key, max, optional = false) {
  if (optional && (raw == null || raw === '')) return null;
  const n = Number(raw);
  if (!/^\d+(?:\.\d{1,2})?$/.test(String(raw)) || n <= 0 || n > max ||
      (key === 'n' && !Number.isInteger(n))) throw new RangeError(key);
  return n;
}

export function estimate(input) {
  const dims = ['l','w','h'].map(k => number(input[k], k, 2500));
  const kg = number(input.kg,'kg',100000);
  const n = number(input.n,'n',1000000);
  const lcl = number(input.lcl,'lcl',1000000,true);
  const upright = input.upright !== false;
  // Hundredths of a cm keep integral carton counts exact at a dimensional boundary.
  const [a,b,c] = dims.map(v => Math.round(v*100));
  const grams10 = Math.round(kg*100);
  const unit = a*b*c/1e12;
  const cbm = round(unit*n);
  const gross = grams10*n/100;
  const wm = Math.max(cbm, gross/1000);
  const lclCost = lcl === null ? null : round(lcl*wm);
  const options = [[a,b,c],[b,a,c]];
  if (!upright) options.push([a,c,b],[c,a,b],[b,c,a],[c,b,a]);
  const containers = equipment.map(box => {
    const rate = number(input[box.rate], box.rate, 10000000, true);
    let slots = 0, grid = [], facing = [];
    for (const orientation of options) {
      const [,w,h] = orientation;
      if (w > box.door[0]*10 || h > box.door[1]*10) continue;
      const arrangement = box.inside.map((mm,i) => Math.floor(mm*10/orientation[i]));
      const places = arrangement.reduce((v,x) => v*x, 1);
      if (places > slots) {
        slots = places;
        grid = arrangement;
        facing = orientation.map(v => v/100);
      }
    }
    const weightLimit = Math.floor(box.kg*100/grams10);
    const capacity = Math.min(slots, weightLimit);
    const count = capacity ? Math.ceil(n/capacity) : null;
    const cost = count !== null && rate !== null ? round(count*rate) : null;
    const breakEven = count === 1 && lcl !== null && rate !== null ? rate/lcl : null;
    const binding = !slots ? 'size' : weightLimit < slots ? 'weight' : 'grid';
    const fill = count ? 100*cbm / (box.inside.reduce((v,x) => v*x, 1)/1e9*count) : null;
    return { ...box, rate, grid, facing, slots, weightLimit, capacity, count, cost, breakEven, binding, fill };
  });
  return {dims, kg, n, upright, unit, cbm, gross, wm, lcl, lclCost, containers};
}

export function exportRows(r, example=false) {
  const rows = [
    ['BuyerNova','Carton estimate',example ? 'Example inputs' : 'Check actual measurements and rates'],
    ['Carton cm',...r.dims],['Gross kg per carton',r.kg],['Cartons',r.n],['Upright only',r.upright],
    ['CBM per carton',r.unit],['CBM total',r.cbm],['Gross kg total',r.gross],
    ['W/M units',r.wm],['USD per W/M',r.lcl],['LCL main freight USD',r.lclCost],
    ['Type','Grid','Carton orientation cm','Geometric slots','Weight ceiling cartons','Cartons per unit','Units','USD per unit','Main freight USD','One unit parity W/M','Constraint','Reference equipment'],
  ];
  for (const c of r.containers) rows.push([
    c.name,c.grid.join(' x '),c.facing.join(' x '),c.slots,c.weightLimit,c.capacity,c.count,c.rate,c.cost,
    c.breakEven === null ? null : round(c.breakEven),c.binding,
    'https://www.hapag-lloyd.com/en/services-information/cargo-fleet/container/'+c.ref+'.html'
  ]);
  rows.push(['Limits','Same-size stackable cartons in a uniform grid. Verify actual equipment, local payload, pallets, clearance and fees with the forwarder. Empty cost means unquoted or unavailable.']);
  return rows.map(row => row.map(v => v == null ? '' : String(v)));
}

function mount(shell) {
  const zh = shell.dataset.zh === '1';
  const t = (cn,en) => zh ? cn : en;
  const q = selector => shell.querySelector(selector);
  const field = key => q('[data-input="' + key + '"]');
  const decimal = (n, precision=2) => n.toLocaleString(zh?'zh-CN':'en-US', {maximumFractionDigits:precision});
  const usd = n => n == null ? '—' : '$' + n.toLocaleString('en-US',{minimumFractionDigits:2, maximumFractionDigits:2});
  const copyButton = q('#cbmCopyBtn'), saveButton = q('#cbmExport');
  const message = q('#cbmStatus'), body = q('#cbmFillBody');
  let result = null, summary = '', isExample = true;
  const state = q('#cbmScenario');
  const show = (id,value) => { q('#'+id).textContent = value; };
  function recalc() {
    message.textContent = '';
    body.replaceChildren();
    copyButton.disabled = saveButton.disabled = true;
    result = null;
    summary = '';
    state.textContent = isExample ? t('示例数据 · 请替换成实际箱规','Example inputs · replace with your cartons') : t('本次输入 · 请核对每项数据','Edited inputs · verify each field');
    const raw = { upright: q('#cbmUpright').checked };
    for (const k of keys) {
      const f=field(k);
      raw[k]=f.validity.badInput ? 'invalid' : f.value;
      f.removeAttribute('aria-invalid');
    }
    try { result = estimate(raw); }
    catch (error) {
      const bad = field(error.message);
      if (bad) bad.setAttribute('aria-invalid','true');
      for (const id of ['cbmOutSingle','cbmOutTotal','cbmOutWeight','cbmOutWm','cbmVerdictTitle','cbmVerdictDesc']) show(id,'—');
      message.textContent = (bad?.labels[0]?.textContent.trim() || '') + t(' 请检查高亮项。箱数须为正整数，其他数值最多保留两位小数。',' Check the highlighted value. Use whole cartons and positive numbers with up to two decimal places.');
      return;
    }
    const r=result;
    show('cbmOutSingle', decimal(r.unit,9)+' m³');
    show('cbmOutTotal', decimal(r.cbm,7)+' m³');
    show('cbmOutWeight',decimal(r.gross)+' kg');
    show('cbmOutWm',decimal(r.wm,7)+' W/M');
    const line = labels => {
      const tr=document.createElement('tr');
      labels.forEach((label,i) => {
        const td=document.createElement(i?'td':'th');
        if (!i) td.scope='row';
        td.textContent=label;
        tr.append(td);
      });
      body.append(tr);
    };
    line(['LCL', r.gross/1000>r.cbm ? t('按重量','Weight') : t('按体积','Volume'),decimal(r.wm,7)+' W/M',usd(r.lclCost)]);
    const statements=[];
    for (const c of r.containers) {
      const bound = c.binding==='size' ? t('尺寸或门高受限','Size or doorway') : c.binding==='weight' ? t('载重受限','Payload') : t('排布受限','Grid');
      const fit = c.capacity ? decimal(c.capacity)+t(' 箱 / 柜',' cartons/unit') : t('当前摆法不可装','No fit');
      const units = c.count ? decimal(c.count)+t(' 柜 · ',' unit(s) · ')+decimal(c.fill,1)+'%' : '—';
      line([c.name,fit+' · '+bound,units,usd(c.cost)]);
      if (c.count) statements.push(c.name+' '+c.grid.join(' × ')+t(' 个位置，单箱朝向 ',' slots, carton ')+c.facing.join(' × ')+' cm');
    }
    const parity = r.containers.filter(c=>c.breakEven!==null).map(c=>c.name+' '+decimal(c.breakEven,2)+' W/M');
    show('cbmVerdictTitle',parity.length ? t('单柜运费与拼箱打平时的计费吨','Single-container freight parity')+' · '+parity.join(' / ') :
      t('输入同一航线的单价，比较主运费','Add comparable lane rates to compare main freight'));
    const note = statements.length ? statements.join(' · ') :
      t('当前箱规或重量超出参考设备的限制，请核实设备。','Check equipment size and payload with your carrier.');
    show('cbmVerdictDesc',note);
    summary=[state.textContent, r.dims.join(' × ')+' cm · '+r.kg+' kg × '+r.n,
      decimal(r.cbm,7)+' m³ · '+decimal(r.gross)+' kg · '+decimal(r.wm,7)+' W/M',
      ...[...body.rows].map(row=>[...row.cells].map(c=>c.textContent).join(' | ')),
      note, q('#cbmLimits').textContent.trim()].join('\n');
    copyButton.disabled = saveButton.disabled = false;
  }
  function choose(name) {
    const preset=presets[name];
    if(!preset) return;
    keys.slice(0,5).forEach((k,i)=>{field(k).value=preset[i];});
    for(const k of keys.slice(5)) field(k).value='';
    q('#cbmUpright').checked=true;
    isExample=true;
    recalc();
  }
  shell.querySelectorAll('[data-cbm-preset]').forEach(btn=>btn.addEventListener('click',()=>choose(btn.dataset.cbmPreset)));
  shell.addEventListener('input', event=>{
    if (!keys.slice(5).includes(event.target.dataset.input)) isExample=false;
    recalc();
  });
  copyButton.addEventListener('click',async()=>{
    if(!result)return;
    try {await navigator.clipboard.writeText(summary);message.textContent=t('已复制，未上传。','Copied locally.');}
    catch {message.textContent=t('剪贴板不可用，请下载 CSV。','Clipboard unavailable. Download the CSV instead.');}
  });
  saveButton.addEventListener('click',()=>{
    if(!result)return;
    const csv=exportRows(result,isExample).map(r=>r.map(v=>'"'+v.replaceAll('"','""')+'"').join(',')).join('\r\n');
    const link=document.createElement('a');
    const url=URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv;charset=utf-8'}));
    link.href=url; link.download='BuyerNova-carton-estimate.csv';
    link.click(); setTimeout(()=>URL.revokeObjectURL(url),1500);
    message.textContent=t('已请求下载。可把文件附到本机客户项目，尚未同步至 CRM。','Download requested. Attach the file to a local customer project if needed. No CRM sync occurred.');
  });
  recalc();
}
if(typeof document!=='undefined') {
  const shell=document.querySelector('#bnCbmCalc');
  if (shell) mount(shell);
}
