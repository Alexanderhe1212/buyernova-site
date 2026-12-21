/* Convert civil times for a named city. This module never schedules messages. */
const MS=60_000, HOUR=60*MS, DAY=24*HOUR;
const formats=new Map();

function error(code) {
  throw Object.assign(new RangeError(code),{code});
}
function format(zone) {
  if (typeof zone!=="string" || !zone) error("zone");
  if (!formats.has(zone)) {
    try {
      formats.set(zone,new Intl.DateTimeFormat("en-GB-u-ca-iso8601-nu-latn",{
        timeZone:zone, year:"numeric",month:"2-digit",day:"2-digit",
        hour:"2-digit",minute:"2-digit",hourCycle:"h23",
      }));
    } catch { error("zone"); }
  }
  return formats.get(zone);
}
function iso(epoch) { return new Date(epoch).toISOString().slice(0,10); }
export function asClock(epoch,zone) {
  const parts=Object.fromEntries(format(zone).formatToParts(epoch).map(o=>[o.type,o.value]));
  const date=[parts.year,parts.month,parts.day].join("-");
  const clock=[parts.hour==="24"?"00":parts.hour,parts.minute].join(":");
  const civil=Date.parse(date+"T"+clock+":00Z");
  return {date,clock,offset:(civil-Math.floor(epoch/MS)*MS)/MS};
}
export function dateAt(epoch,zone) { return asClock(epoch,zone).date; }
function midnight(date) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || date<"2000-01-01" || date>"2099-12-31") error("date");
  const value=Date.parse(date+"T00:00:00Z");
  if (!Number.isFinite(value) || iso(value)!==date) error("date");
  return value;
}
function minutes(clock) {
  if (!/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(clock)) error("clock");
  return Number(clock.slice(0,2))*60+Number(clock.slice(3));
}
export function validate(date,a,b) {
  const t=midnight(date), start=minutes(a), end=minutes(b);
  if(end<=start) error("order");
  return {t,start,end};
}
function weekendAt(day) { return [0,6].includes(new Date(day).getUTCDay()); }
export function nextWorkingDate(date) {
  let t=midnight(date);
  while(weekendAt(t)) t+=DAY;
  return iso(t);
}

// Sample both sides of a clock change. A valid wall time must round-trip
// to exactly one instant, even for half-hour changes and skipped days.
function resolve(t,clock,zone,offsets) {
  const matches=[];
  for(const off of offsets) {
    const epoch=t-off*MS;
    const local=asClock(epoch,zone);
    if(local.date===iso(t) && local.clock===clock) matches.push({epoch,off});
  }
  if (matches.length!==1) error(matches.length?"fold":"gap");
  return matches[0];
}
export function makeWindow({date,buyer,exporter,a,b}) {
  const {t,start,end}=validate(date,a,b);
  const offsets=new Set([-36,-12,0,12,36,60].map(h=>asClock(t+h*HOUR,buyer).offset));
  const left=resolve(t+start*MS,a,buyer,offsets), right=resolve(t+end*MS,b,buyer,offsets);
  if(right.epoch<=left.epoch) error("order");
  const first=asClock(left.epoch,exporter),last=asClock(right.epoch,exporter);
  const earlyEnd=Math.min(right.epoch,left.epoch+2*HOUR);
  return {
    start:first, end:last, primeEnd:asClock(earlyEnd,exporter),
    buyerStart:left.off, buyerEnd:right.off, weekend:weekendAt(t),
    changed:left.off!==right.off || first.offset!==last.offset,
    exporterWeekend:weekendAt(left.epoch+first.offset*MS)||weekendAt(right.epoch+last.offset*MS),
    firstEpoch:left.epoch, lastEpoch:right.epoch,
  };
}

export function csv(rows) {
  function cell(value) {
    const raw=String(value);
    const text=/^(?:\s*[=+\-@]|[\t\r\n])/.test(raw)?"'"+raw:raw;
    return '"'+text.replaceAll('"','""')+'"';
  }
  return "\uFEFF"+rows.map(row=>row.map(cell).join(",")).join("\r\n")+"\r\n";
}
export function validReceipt(ok,result) {
  return !!(ok && result?.ok===true && result.saved===true &&
    typeof result.id==="string" && /^BN-\d{8}-[A-F0-9]{16}$/.test(result.id));
}

function offsetName(n) {
  return "UTC"+(n<0?"−":"+")+String(Math.floor(Math.abs(n)/60)).padStart(2,"0")+":"+String(Math.abs(n)%60).padStart(2,"0");
}
function mount(root) {
  const $=id=>root.querySelector("#st"+id), zh=root.dataset.zh==="1";
  const say=(cn,en)=>zh?cn:en;
  const fields=[$("Date"),$("ExporterTz"),$("WinStart"),$("WinEnd")];
  const places=Array.from(root.querySelectorAll(".st-region-cb"));
  const dateField=fields[0], sender=fields[1], result=$("ScheduleBody");
  const messages={
    order:say("结束时间须晚于开始时间。跨午夜时请分两天核对。","End must be later than start. Split overnight shifts into separate days."),
    date:say("请选择有效的买家当地日期。","Choose a valid date in the buyer’s city."),
    clock:say("请填写有效的起止时间。","Check both times."),
    gap:say("此刻因调快时钟而跳过，请换一个时间。","This time is skipped when clocks move forward. Choose another time."),
    fold:say("此刻因调慢时钟而出现两次，请换一个时间。","This time occurs twice when clocks move back. Choose another time."),
    zone:say("浏览器无法核对所选时区。请更新浏览器后重试。","Your browser cannot resolve a selected zone. Update it and try again."),
    none:say("请至少选择一个买家城市。","Select at least one buyer city."),
  };
  const heading=[say("城市","City"),say("买家时区","Buyer zone"),say("买家日期","Buyer date"),
    say("开始","Opens"),say("结束","Closes"),say("我方时区","Sender zone"),
    say("我方开始","Sender opens"),say("我方结束","Sender closes"),say("前段结束","Early window ends"),say("提示","Notes")];
  const stamp=x=>x.date+" "+x.clock+" "+offsetName(x.offset);
  const when=(x,y)=>x.date+"  "+x.clock+" – "+(x.date===y.date?"":y.date+"  ")+y.clock;
  const utc=(a,b)=>a===b?offsetName(a):offsetName(a)+" → "+offsetName(b);
  const warn=$("WarningText"), copy=$("CopyBtn"), csvBtn=$("Csv"), detail=$("Feedback"), manual=$("Manual");
  let items=[], revision=0;
  function reset() {
    items=[]; revision++;
    result.replaceChildren();
    warn.textContent=""; detail.textContent=""; manual.value=""; manual.hidden=true;
    copy.disabled=csvBtn.disabled=true;
    $("Results").hidden=true;
    $("Weekday").hidden=true;
  }
  function showError(e,city="") {
    warn.textContent=(city?city+" · ":"")+(messages[e.code]||messages.zone);
  }
  function cell(tr,title,main,note) {
    const el=document.createElement(tr.cells.length?"td":"th");
    if(!tr.cells.length)el.scope="row";
    el.dataset.label=title;
    const b=document.createElement("strong");
    const dates=main.split(/( \u2013 )(?=\d{4}-\d{2}-\d{2})/u);
    if(dates.length===3){
      for(const part of [dates[0],"→ "+dates[2]]){
        const line=document.createElement("span");
        line.className="st-day";
        line.textContent=part;
        b.append(line);
      }
    } else b.textContent=main;
    el.append(b);
    if(note) {
      const extra=document.createElement("small");
      extra.textContent=note;
      el.append(extra);
    }
    tr.append(el);
  }
  const heads=Array.from(root.querySelectorAll("#stResults thead th")).map(node=>node.textContent);
  function calculate() {
    reset();
    const [date,exporter,a,b]=fields.map(el=>el.value);
    const active=places.filter(el=>el.checked);
    $("Count").textContent=String(active.length);
    const fragment=document.createDocumentFragment(), rows=[];
    let changed=false, weekend=false, name="";
    try {
      validate(date,a,b);
      if(!active.length) error("none");
      for(const el of active) {
        name=el.dataset.name;
        const buyer=el.value;
        const row=makeWindow({date,buyer,exporter,a,b});
        const {start,end,primeEnd}=row;
        changed ||= row.changed; weekend ||= row.weekend;
        const hints=[];
        if(row.weekend) hints.push(say("买家周末，暂停","Buyer weekend · hold"));
        if(row.changed) hints.push(say("窗口内有时钟切换","Clock change in this window"));
        if(row.exporterWeekend && !row.weekend) hints.push(say("涉及我方周末","Sender weekend"));
        if(date!==start.date || date!==end.date) hints.push(say("两地日期有差异","Check calendar date"));
        const note=hints.join(" / ")||say("同一日期","Same date");
        const tr=document.createElement("tr");
        cell(tr,heads[0],name,utc(row.buyerStart,row.buyerEnd));
        cell(tr,heads[1],when(start,end),utc(start.offset,end.offset));
        cell(tr,heads[2],when(start,primeEnd),"");
        cell(tr,heads[3],note,"");
        if(row.weekend||row.changed) tr.className="st-hold";
        fragment.append(tr);
        rows.push([name,buyer,date,a,b,exporter,stamp(start),stamp(end),stamp(primeEnd),note]);
      }
    } catch(e) { showError(e,name); return; }
    items=[heading,...rows];
    result.append(fragment);
    const notices=[];
    if(weekend) notices.push(say("买家当地是周末。表内仅作时间对照，请先确认工作日。",
                                "Buyer weekend. Hold outreach until you have confirmed their working days."));
    if(changed) notices.push(say("窗口内发生时钟切换，请复核两端的当地时间。",
                                "Clocks change within the window. Check both local dates and offsets."));
    warn.textContent=notices.join(" ");
    $("Weekday").hidden=!weekend;
    $("Results").hidden=false;
    $("Summary").textContent=date+"   "+a+"–"+b+"   ·   "+sender.selectedOptions[0].textContent;
    copy.disabled=csvBtn.disabled=false;
  }
  for(const el of fields)for(const type of ["input","change"])el.addEventListener(type,calculate);
  for(const el of places) el.addEventListener("change",calculate);
  for(const el of root.querySelectorAll("[data-preset]")) el.addEventListener("click",()=>{
    const preset=el.dataset.preset;
    for(const box of places) box.checked=preset==="all" || (preset==="main"?box.defaultChecked:box.dataset.region===preset);
    calculate();
  });
  $("Find").addEventListener("input",e=>{
    const q=e.target.value.trim().toLowerCase();
    let hits=0;
    for(const el of places) {
      const visible=!q || el.dataset.search.toLowerCase().includes(q);
      el.closest("label").hidden=!visible;
      hits+=Number(visible);
    }
    $("Found").textContent=hits?"":say("没有匹配城市，请试试英文或时区名。","No matches. Try a city or zone name.");
  });
  $("Weekday").addEventListener("click",()=>{
    dateField.value=nextWorkingDate(dateField.value);
    calculate(); dateField.focus();
  });
  copy.addEventListener("click",async()=>{
    if(!items.length)return;
    const text=items.map(v=>v.join("\t")).join("\n"),captured=revision;
    detail.textContent="";
    try {
      await navigator.clipboard.writeText(text);
      if(captured===revision)detail.textContent=say("已复制，粘贴到表格即可。","Copied. Paste into a spreadsheet.");
    } catch {
      if(captured!==revision)return;
      manual.hidden=false; manual.value=text; manual.focus(); manual.select();
      detail.textContent=say("剪贴板不可用，请复制下方已选中内容。","Copy the selected text below.");
    }
  });
  csvBtn.addEventListener("click",()=>{
    if(!items.length)return;
    try {
      const a=document.createElement("a");
      const url=URL.createObjectURL(new Blob([csv(items)],{type:"text/csv;charset=utf-8"}));
      a.href=url; a.download="BuyerNova-window-"+dateField.value+".csv";
      a.hidden=true; root.append(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(url),3000);
      detail.textContent=say("已请求浏览器下载。如被拦截，可用复制功能。","Download requested. Use Copy if your browser blocks it.");
    } catch { detail.textContent=say("请改用复制功能。","Use Copy to save this table."); }
  });
  try {
    if(!dateField.value) dateField.value=dateAt(Date.now(),sender.value);
    calculate();
  } catch(e) { reset();showError(e); }
}

function requestSheet(form) {
  const zh=form.dataset.zh==="1", status=form.querySelector('[role="status"]');
  const btn=form.querySelector("button"), email=form.querySelector('[name="email"]');
  let pending=false;
  btn.disabled=false;
  form.addEventListener("submit",async e=>{
    e.preventDefault();
    if(pending || !form.reportValidity())return;
    const body={email:email.value.trim(),plan:"send-time-window-sheet",page_lang:zh?"zh":"en",
      message:"Requested BuyerNova country-to-city time zone reference from /tools/send-time-window-planner",
      _gotcha:form.elements.namedItem("_gotcha").value};
    pending=true; btn.disabled=true; email.readOnly=true;
    status.textContent=zh?"正在登记…":"Saving…";
    const ac=new AbortController(), timer=setTimeout(()=>ac.abort(),15000);
    try {
      const r=await fetch("/api/contact",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},
        signal:ac.signal,body:JSON.stringify(body)});
      const receipt=await r.json();
      if(!validReceipt(r.ok,receipt))throw new Error("unconfirmed");
      status.textContent=(zh?"已保存申请，请保留工单号 ":"Request saved. Keep ticket ")+receipt.id;
      email.value="";
      try { window.gtag?.("event","form_submit",{form_type:"send_time_sheet",page_lang:body.page_lang}); } catch {}
    } catch {
      status.textContent=zh?"暂时无法确认结果。邮箱仍保留，请先向支持团队核实，避免重复提交。":
        "Receipt unconfirmed. Your email is still here. Check with support before submitting again.";
    } finally { clearTimeout(timer); pending=false; btn.disabled=false; email.readOnly=false; }
  });
}
if(typeof document!=="undefined"){
  const root=document.getElementById("bnSendPlanner"), form=document.getElementById("stLeadForm");
  if(root)mount(root);
  if(form)requestSheet(form);
}
