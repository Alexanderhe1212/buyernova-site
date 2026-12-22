// Planning only. Both tools run without contacting a mailbox or changing an account.
export const PRESETS = {
  soho:    {boxes:1, start:30, increment:10, ceiling:100},
  small:   {boxes:2, start:30, increment:10, ceiling:100},
  factory: {boxes:5, start:30, increment:10, ceiling:120},
  scale:   {boxes:8, start:30, increment:10, ceiling:150}
};

function range(value, min, max) {
  if (!Number.isInteger(value) || value<min || value>max) throw new RangeError('Outside planning range');
}

// 5.1.0 mailbox_mode, new-baseline branch only. Actual history and overrides are unknown here.
// At most 750 first contacts: a tie at 3.05% or 6.05% requires a larger denominator.
export function points(first) {
  range(first,1,750);
  function above(percent) {
    if (first<20) return null;
    for (let hard=1;hard<=first;hard++) {
      if (Math.round(hard*1000/first)>10*percent) return hard;
    }
    return null;
  }
  return {recovery:above(3),pause:above(6)};
}

export function plan({boxes,start,increment,ceiling,weeks}) {
  range(boxes,1,20);
  range(ceiling,50,150);
  range(start,1,Math.min(100,ceiling));
  range(increment,0,30);
  if (![4,6,8].includes(weeks)) throw new RangeError('Unsupported horizon');
  let total=0;
  return Array.from({length:weeks},(_,i)=>{
    const day=Math.min(ceiling,start+i*increment);
    const teamDay=day*boxes;
    const week=teamDay*5;
    total+=week;
    return {day,teamDay,week,total,...points(day*5)};
  });
}

const rowCells=(r,i,zh)=>[zh?`第 ${i+1} 周`:`Week ${i+1}`,r.day,r.teamDay,r.week,r.total,r.recovery??'—',r.pause??'—'];

export function report(rows,zh) {
  const line=cells=>'| '+cells.join(' | ')+' |';
  return [
    zh ? '工作量示例。每周 5 个工作日。末两列是单箱的首个触发数量，按 5.1.0 默认规则、基线后 7 天内首封样本充足计算。实际账户还有独立限制。本表不授权发送。'
       : 'Workload example, five business days a week. Last two columns show first trigger counts per mailbox under 5.1.0 defaults, assuming sufficient post-baseline first contacts in seven days. Actual account limits apply. No sending permission is implied.',
    '',
    line(zh ? ['周次','单箱/天','团队/天','团队/周','累计','单箱限量示例','单箱暂停示例']
            : ['Week','Mailbox/day','Team/day','Team/week','Cumulative','Example recovery/box','Example pause/box']),
    '|---|---:|---:|---:|---:|---:|---:|',
    ...rows.map((r,i)=>line(rowCells(r,i,zh)))
  ].join('\n');
}

function attach(root,compact) {
  const zh=root.dataset.zh==='1';
  const node=id=>root.querySelector('#'+id);
  const inputs=compact
    ? {boxes:node('rampBoxes'),start:node('rampStart'),increment:node('rampStep'),weeks:node('rampWeeks')}
    : {boxes:node('ruMailboxes'),start:node('ruStartCap'),increment:node('ruIncrement'),ceiling:node('ruCeiling')};
  const table=node(compact?'rampTableBody':'ruTableBody');
  const headings=Array.from(table?.closest('table')?.querySelectorAll('thead th')||[],el=>el.textContent);
  const status=node(compact?'rampSummary':'ruStatus');
  const copy=node('ruCopyBtn');
  const fallback=node('ruTextCopy');
  const summary=['ruStatW1','ruStatW6','ruStatCum'].map(node);
  const presets=root.querySelectorAll('[data-ru-preset]');
  if (!table || !status || Object.values(inputs).some(el=>!el)) return;
  const fmt=n=>n.toLocaleString(zh?'zh-CN':'en-US');
  let latest='';
  function refresh() {
    latest='';
    if (copy) copy.disabled=true;
    if (fallback) {fallback.hidden=true;fallback.value='';}
    const args={weeks:6,ceiling:120};
    let invalid=false;
    for (const [key,el] of Object.entries(inputs)) {
      const value=Number(el.value);
      const bad=!el.value || !Number.isInteger(value) || !el.validity.valid;
      el.setAttribute('aria-invalid',String(bad));
      if (bad) invalid=true;
      args[key]=value;
    }
    for(const btn of presets){
      const preset=PRESETS[btn.dataset.ruPreset];
      btn.setAttribute('aria-pressed',String(!!preset && Object.entries(preset).every(([k,v])=>args[k]===v)));
    }
    if (invalid) {
      status.textContent=zh?'请填写范围内的整数。请检查标出的项目。':'Use whole numbers in range. Check the highlighted inputs.';
      table.replaceChildren();
      summary.forEach(el=>{if (el) el.textContent='—';});
      return;
    }
    const rows=plan(args);
    const body=document.createDocumentFragment();
    rows.forEach((row,i)=>{
      const tr=document.createElement('tr');
      let cells=rowCells(row,i,zh);
      if (compact) cells=[...cells.slice(0,4),row.day*5];
      cells.forEach((value,col)=>{
        const cell=document.createElement(col===0?'th':'td');
        if (col===0) {
          cell.scope='row';
        } else {
          cell.dataset.label=headings[col];
        }
        cell.textContent=typeof value==='number'?fmt(value):value;
        tr.appendChild(cell);
      });
      body.appendChild(tr);
    });
    table.replaceChildren(body);
    const last=rows[rows.length-1];
    if(compact) {
      status.textContent=zh
        ? `${args.weeks} 周共计划复核 ${fmt(last.total)} 条，末周每天 ${fmt(last.teamDay)} 条。单箱每天最多按 120 条估算，不会发送邮件。`
        : `${fmt(last.total)} planned reviews over ${args.weeks} weeks, ${fmt(last.teamDay)} per day in the last week. This preview uses a 120/day ceiling per mailbox and sends nothing.`;
    }else{
      [rows[0].teamDay,last.teamDay,last.total].forEach((n,i)=>{summary[i].textContent=fmt(n);});
      status.textContent=zh
        ? `按 ${args.boxes} 个邮箱估算。末两列以单个邮箱为单位，实际发信状态请在工作区核对。`
        : `Estimate for ${args.boxes} mailboxes. The last two columns are per mailbox. Check actual status in the workspace.`;
      latest=report(rows,zh);
      copy.disabled=false;
    }
  }
  for(const el of Object.values(inputs)) {
    el.disabled=false;
    el.addEventListener('input',refresh);
    el.addEventListener('change',refresh);
  }
  for(const btn of presets) {
    btn.disabled=false;
    btn.addEventListener('click',()=>{
      const preset=PRESETS[btn.dataset.ruPreset];
      if(!preset)return;
      for(const [k,v]of Object.entries(preset)) inputs[k].value=String(v);
      refresh();
    });
  }
  copy?.addEventListener('click',async()=>{
    refresh();
    if (!latest) return;
    const requested=latest;
    try {
      await navigator.clipboard.writeText(requested);
      if (requested===latest)status.textContent=zh?'已复制 6 周排期示例。':'Six-week example copied.';
    }catch{
      if(requested!==latest)return;
      status.textContent=zh?'浏览器不允许自动复制。请手动复制下方已选文字。':'Clipboard unavailable. Copy the selected text manually.';
      fallback.value=requested;
      fallback.hidden=false;
      fallback.focus();
      fallback.select();
    }
  });
  refresh();
}
if (typeof document!=='undefined') {
  for (const id of ['bnReviewPreview','bnRampCalc']) {
    const root=document.getElementById(id);
    if (root) attach(root,id==='bnReviewPreview');
  }
}
