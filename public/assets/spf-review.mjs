// A static reading of one TXT value. A real evaluation also needs a sender,
// an IP address and the DNS tree. This helper has no network or persistence.
const HOST = /^(?!-)[a-z0-9_-]{1,63}(?<!-)$/i;
function hostOK(raw) {
  const host=raw.replace(/\.$/,'');
  const parts=host.split('.');
  return host.length<=253 && parts.length>1 && parts.every(s=>HOST.test(s)) &&
    /^[a-z0-9-]*[a-z][a-z0-9-]*$/i.test(parts.at(-1));
}
function validIp(value,v6){
  if(!v6){
    const parts=value.split('.');
    return parts.length===4 && parts.every(x=>/^(0|[1-9]\d{0,2})$/.test(x) && +x<=255);
  }
  if(!/^[a-f0-9:]+$/i.test(value) || !value.includes(':'))return false;
  try { return Boolean(new URL('https://['+value+']/').hostname); } catch { return false; }
}

export function inspectRecord(text,domain='') {
  const raw=typeof text==='string'?text.trim().toLowerCase():'';
  const flags=new Set();
  let direct=0,nested=false,all='',redirects=0;
  const result=()=>({direct,nested,all,flags:[...flags]});
  if(!raw || raw.length>4096 || /[^\x20-\x7e]/.test(raw) || !/^v=spf1(?: |$)/.test(raw)) {
    flags.add('format');
    return result();
  }
  const own=domain.toLowerCase().replace(/\.$/,'');
  const recursive=name=>name.replace(/\.$/,'')===own;
  for(const term of raw.split(/ +/).slice(1)){
    if(term.startsWith('redirect=')){
      redirects++;
      const target=term.slice(9);
      if(!hostOK(target) || redirects>1)flags.add('syntax');
      if(own && recursive(target))flags.add('self');
      continue;
    }
    if(/^exp=/.test(term)) {
      // Explanations are separate from lookup terms during evaluation.
      flags.add('partial');
      continue;
    }
    if(all)flags.add('ignored');
    const q=/^[+?~-]/.test(term)?term[0]:'+';
    const mech=term.replace(/^[+?~-]/,'');
    if(mech==='all'){
      if(!all)all=q+'all';
      else flags.add('syntax');
      if(q==='+')flags.add('open');
      if(q==='?')flags.add('neutral');
      continue;
    }
    const addr=mech.match(/^ip([46]):([^/]+)(?:\/(\d{1,3}))?$/);
    if(addr){
      const v6=addr[1]==='6';
      if(!validIp(addr[2],v6) || Number(addr[3])>(v6?128:32))flags.add('syntax');
      if(q==='+' && Number(addr[3])===0)flags.add('open');
      continue;
    }
    const test=mech.match(/^(a|mx|exists|ptr|include)(?::([^/]*))?(.*)$/);
    if(!test){
      flags.add('partial');
      continue;
    }
    const [,name,host,suffix]=test;
    if(!all)direct++;
    if(name==='ptr')flags.add('ptr');
    if(name==='include' && !all){
      nested=true;
      if(host && own && recursive(host))flags.add('self');
    }
    if(host?.includes('%'))flags.add('partial');
    else if((host!==undefined || name==='exists' || name==='include') && !hostOK(host||''))flags.add('syntax');
    if(suffix){
      const range=suffix.match(/^(?:\/(\d{1,2}))?(?:\/\/(\d{1,3}))?$/);
      if(!['a','mx'].includes(name)||!range||Number(range[1])>32||Number(range[2])>128)flags.add('syntax');
      else if(q==='+' && (Number(range[1])===0 || Number(range[2])===0))flags.add('broad');
    }
  }
  // RFC 7208 sections 5.1 and 6.1. A redirect is ignored in the presence
  // of any all mechanism. Earlier matches can stop the path sooner.
  if(redirects){
    if(all)flags.add('ignored');
    else { direct++; nested=true; }
  }
  if(!redirects && !all)flags.add('neutral');
  if(direct>10)flags.add('over');
  if(direct===10)flags.add('boundary');
  return result();
}

const messages={
  format:['请粘贴一条以 v=spf1 开头的纯文本记录，去掉分段引号。','Paste one plain TXT value starting with v=spf1 and remove any zone file quotes.'],
  syntax:['发现格式或目标异常。检查参数和重复项。','Check malformed targets, values or repeated terms.'],
  partial:['含宏、修饰符或无法识别的内容，结果不完整。','Macros, modifiers or unfamiliar terms require separate review. This count is incomplete.'],
  open:['发现可能允许任意来源的写法，请让管理员核实。','An entry may authorize any sender. Ask your administrator to review it.'],
  broad:['发现覆盖范围过宽的地址前缀，请复核。','Review the wide network prefix.'],
  ignored:['all 会终止后续机制，并使 redirect 失效。','An all mechanism ends the remaining mechanisms and disables redirect wherever it occurs.'],
  neutral:['检查未匹配的邮件如何处理。','Check how unmatched senders are treated.'],
  ptr:['请向管理员确认 ptr 是否仍然需要。','Review the use of ptr with your administrator.'],
  self:['检查自引用的目标。','Check the self-reference.'],
  boundary:['直接项正好十项。若求值走完这些项，嵌套记录再触发查询就可能超限。','This record lists all ten potential terms. A path that reaches them all can exceed the limit if it also evaluates nested terms.'],
  over:['直接项超过十项。实际求值路径若超过上限会返回 PermError。','More than ten direct terms. Exceeding the limit during evaluation returns PermError.']
};

export function reviewText(value,zh) {
  if(!value.trim())return '';
  const lang=zh?0:1;
  const {direct,nested,flags}=inspectRecord(value);
  if(flags.includes('format'))return messages.format[lang];
  const note=flags.map(key=>messages[key][lang]).join(' ');
  const count=zh?'识别到可能触发 DNS 查询的直接项 '+direct+' 个。':'Potential DNS-query terms on this record: '+direct+'.';
  const extra=nested?(zh?'尚未展开关联记录。':'Nested policies have not been evaluated.'):'';
  const limit=zh?'没有执行 DNS 查询，不能据此确认 SPF 结果。':'No DNS queries were made. This does not establish an SPF result.';
  return [count,note,extra,limit].filter(Boolean).join(zh?'':' ');
}

if(typeof document!=='undefined'){
  const input=document.getElementById('eccSpfInput');
  const button=document.getElementById('eccSpfCheckBtn');
  const out=document.getElementById('eccSpfResult');
  if(input && button && out){
    input.disabled=false;
    button.disabled=false;
    const clear=()=>{
      input.value='';
      out.textContent='';
    };
    document.getElementById('eccClearBtn')?.addEventListener('click',clear);
    window.addEventListener('pageshow',e=>{if(e.persisted)clear();});
    const review=()=>{out.textContent=reviewText(input.value,document.documentElement.lang.startsWith('zh'));};
    button.addEventListener('click',review);
    input.addEventListener('input',()=>{out.textContent='';});
    input.addEventListener('keydown',e=>{if(e.key==='Enter' && !e.isComposing){e.preventDefault();review();}});
  }
}
