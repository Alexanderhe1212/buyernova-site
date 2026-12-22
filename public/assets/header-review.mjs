// Local, structural checks for a redacted test sample. Never follow a link,
// submit opt-outs, expose pasted strings in the result or verify a signature.
const list = 'list-unsubscribe';
const post = 'list-unsubscribe-post';
const signature = 'dkim-signature';
const example = [
  'List-Unsubscribe: <https://example.org/leave/REDACTED>',
  'List-Unsubscribe-Post: List-Unsubscribe=One-Click',
  'DKIM-Signature: h=from:subject:list-unsubscribe:list-unsubscribe-post'
].join('\n');

function oneAddress(value) {
  // Check the common bracketed HTTPS / mailto forms. Leave other syntax
  // for manual review. Commas inside the angle brackets are URL data.
  const entries = value.split(/>\s*,\s*(?=<)/);
  let count = 0;
  for (const [i,part] of entries.entries()) {
    const token = part + (i < entries.length-1 ? '>' : '');
    const parsed = /^<([^<>\s\\]+)>$/.exec(token);
    if (!parsed) return false;
    const link = parsed[1];
    if (/^mailto:[^@]+@[^@]+$/i.test(link)) continue;
    if (!/^https:\/\/[^/?#]/i.test(link) || /%(?![0-9a-f]{2})/i.test(link)) return false;
    try {
      const url = new URL(link);
      if (!url.hostname || url.username || url.password || link.includes('#')) return false;
    } catch { return false; }
    count++;
  }
  return count === 1;
}

function bothNamed(value) {
  const tags = value.split(';').map(part=>part.trim()).filter(part=>/^h[ \t]*=/.test(part));
  if (tags.length !== 1) return false;
  const names = tags[0].slice(tags[0].indexOf('=')+1).split(':').map(n=>n.trim().toLowerCase());
  return names.every(n=>/^[!-9;-~]+$/.test(n)) && names.includes(list) && names.includes(post);
}

export function inspectHeaders(raw) {
  if (typeof raw !== 'string' || !raw.trim()) return {issue:'empty'};
  if (raw.length > 8192 || /[^\t\n\r\x20-\x7e]|\r(?!\n)/.test(raw)) return {issue:'input'};
  const lines = raw.replace(/\r\n/g,'\n').replace(/\n+$/,'').split('\n');
  const fields = new Map([[list,[]],[post,[]],[signature,[]]]);
  let current;
  for (const line of lines) {
    if (!line.trim()) return {issue:'input'};
    if (/^[ \t]/.test(line)) {
      if (!current || current === post) return {issue:'input'};
      const values=fields.get(current);
      values[values.length-1]+=' '+line.trim();
      continue;
    }
    const mark=line.indexOf(':');
    current=line.slice(0,mark).toLowerCase();
    if (mark<1 || !fields.has(current)) return {issue:'input'};
    fields.get(current).push(line.slice(mark+1));
  }
  function check(name,test) {
    const entries=fields.get(name);
    if (!entries.length) return 'missing';
    if (entries.length>1) return 'multiple';
    return test(entries[0]) ? 'one' : 'review';
  }
  const signatures=fields.get(signature);
  return {
    address:check(list,v=>oneAddress(v.trim())),
    post:check(post,v=>/^[ \t]?List-Unsubscribe=One-Click$/.test(v)),
    coverage:signatures.some(bothNamed)?'both':signatures.length?'incomplete':'missing'
  };
}

export function describeHeaders(result,zh) {
  if (result.issue==='empty') return [zh?'请先填入脱敏的测试邮件头，或试用示例。':'Enter redacted test headers or try the example.'];
  if (result.issue) return [zh?'请只保留两行退订字段和可选的 DKIM-Signature 字段。去除正文、空行、个人地址和专属链接参数。':'Use only the two list fields and optional DKIM-Signature lines. Remove the body, blank lines, personal addresses and private link parameters.'];
  const nameField=(name,value,ok,fix)=>{
    if(value==='missing')return zh?'未提供 '+name+'。':'Missing '+name+'.';
    if(value==='multiple')return zh?name+' 重复出现，请核对原邮件。':'More than one '+name+' field. Check the original message.';
    return value==='one'?ok:fix;
  };
  return [
    nameField('List-Unsubscribe',result.address,
      zh?'List-Unsubscribe 中找到一个带尖括号的 HTTPS 地址。':'List-Unsubscribe contains one bracketed HTTPS URL.',
      zh?'核对 List-Unsubscribe，应有一个用尖括号包住的 HTTPS 地址。其他格式需人工核对。':'Review List-Unsubscribe for one HTTPS URL in angle brackets. Uncommon formats need a manual check.'),
    nameField('List-Unsubscribe-Post',result.post,
      zh?'List-Unsubscribe-Post 与一键退订示例值一致。':'List-Unsubscribe-Post matches the one-click example.',
      zh?'请核对 List-Unsubscribe-Post 的值是否为 List-Unsubscribe=One-Click。':'Check that List-Unsubscribe-Post contains only List-Unsubscribe=One-Click.'),
    result.coverage==='both'
      ?(zh?'同一份 DKIM 的 h= 清单列出了两个退订字段。':'Both names appear in the same DKIM h= list.')
      :result.coverage==='missing'
        ? (zh?'未提供 DKIM-Signature，无法核对 h= 清单。':'No DKIM-Signature supplied. The h= list remains unchecked.')
        : (zh?'未找到同时列出两个退订字段的 h= 清单。':'No single h= list names both fields.'),
    zh?'这里只核对格式。未验证 DKIM 签名，也未访问退订地址。请在受控测试邮箱核对签名结果和停联记录。':'This checks the format only. It does not verify DKIM or visit the URL. Check authentication and suppression on a controlled test account.'
  ];
}

function bind(root) {
  const input=root.querySelector('#eccHeaderText');
  const check=root.querySelector('#eccHeaderCheck');
  const demo=root.querySelector('#eccHeaderDemo');
  const clear=root.querySelector('#eccHeaderClear');
  const output=root.querySelector('#eccHeaderOutput');
  const panel=root.querySelector('#eccHeaderReport');
  const zh=document.documentElement.lang.startsWith('zh');
  const reset=()=>{
    output.replaceChildren();
    panel.hidden=true;
    demo.disabled=Boolean(input.value);
  };
  const review=()=>{
    const lines=describeHeaders(inspectHeaders(input.value),zh);
    panel.hidden=false;
    output.replaceChildren(...lines.map(text=>{
      const li=document.createElement('li');
      li.textContent=text;
      return li;
    }));
  };
  const wipe=()=>{input.value='';reset();};
  input.disabled=check.disabled=clear.disabled=false;
  reset();
  input.addEventListener('input',reset);
  demo.addEventListener('click',()=>{
    if(input.value)return;
    input.value=example;
    reset();
    review();
  });
  check.addEventListener('click',review);
  clear.addEventListener('click',()=>{wipe();input.focus();});
  document.getElementById('eccClearBtn')?.addEventListener('click',wipe);
  window.addEventListener('pagehide',wipe);
  window.addEventListener('pageshow',e=>{if(e.persisted)wipe();});
}
if(typeof document!=='undefined'){
  const root=document.getElementById('eccHeaders');
  if(root)bind(root);
}
