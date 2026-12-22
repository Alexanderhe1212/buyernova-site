// The builder bundles this adapter with dns-record-generator.js as a single same-origin module.
const root = document.getElementById('bnDnsGen');
if (root) {
  const field = id => document.getElementById('dg'+id);
  const zh = root.dataset.zh === '1';
  const t = (cn, en) => zh ? cn : en;
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  };
  const boxes = [];
  for (const provider of MAIL_PROVIDERS) {
    const label = el('label','dg-provider-opt');
    const box = el('input');
    box.name = 'dgProvider';
    box.type = 'checkbox';
    box.value = provider.id;
    const meta = el('span','dg-provider-meta');
    meta.append(el('span','dg-provider-name',t(provider.nameZh,provider.nameEn)),
      el('span','dg-provider-inc','include:'+provider.include));
    label.append(box, meta);
    field('Providers').append(label);
    boxes.push(box);
  }
  const messages = {
    invalid_domain:t('请填写完整的公开发件域名，不含网址路径或邮箱。','Enter a valid public sending domain without a URL path or mailbox.'),
    invalid_rua_email:t('请填一个有效的报告邮箱，或清空此项。','Enter a valid report address or leave it blank.'),
    invalid_policy:t('请重新选择策略。','Select a valid policy.'),
    historical_pct:t('旧版 pct 已移除，请重新核对策略范围。','The former pct tag has been removed. Review the scope.'),
    no_senders:t('请选择实际发件服务或填写已核实的发件来源。','Select an active sender or add a verified sending source.'),
    unknown_provider:t('请核对服务商选项。','Review the provider selection.'),
    include_self:t('不能把发件域名本身作为 include 来源。','An include cannot refer to the sending domain itself.'),
    invalid_custom_include:t('自定义 include 格式错误，请检查域名。','Check each custom include. Enter a host name, without a URL or policy.'),
    invalid_custom_ip4:t('请检查 IPv4 地址及网段。工具不允许 /0。','Check the IPv4 address or prefix. This tool disallows /0.'),
    lookup_limit_exceeded:t('直接 include 已超过 10 项。请先清点仍在使用的发件服务。','More than 10 direct includes. Review which sending services are in use.'),
    lookup_limit_near:t('直接 include 已达 8 项或以上。请逐项检查嵌套记录。','Eight or more direct includes. Check each nested record.'),
    txt_length_over_255:t('长度超过 255 字节，请核对同一 TXT 记录的分段方式。','Over 255 bytes. Check how your DNS host splits strings within one TXT record.'),
    external_rua_domain:t('报告地址域名不同。跨组织发送前，请核实接收方授权和报告内容。','The report domain differs. Verify authorization and data sharing before routing reports outside your organization.'),
    strict_reject_caution:t('reject 请求拒收不通过的邮件。先确认每个合法来源的对齐结果。','Reject requests refusal of failing mail. Verify alignment for each legitimate source first.'),
    quarantine_caution:t('quarantine 请求隔离不通过的邮件。请先验证合法来源的对齐结果。','Quarantine asks receivers to isolate failing mail. Check alignment for legitimate senders first.'),
  };
  const clear = () => { field('CopyStatus').textContent = ''; };
  let output;
  function display(key, item) {
    field(key+'Host').textContent = item.fqdn || '—';
    field(key+'Val').textContent = item.canCopy ? item.value : '—';
    field('Copy'+key).disabled = !item.canCopy;
    field(key+'Warnings').replaceChildren(...item.warnings.map(code =>
      el('div','dg-warn-item '+(item.blockers.includes(code) ? 'fail' : 'warn'),messages[code])));
  }
  function render() {
    clear();
    boxes.forEach(box => box.closest('label').classList.toggle('checked',box.checked));
    output = generateDnsRecords({
      domain:field('Domain').value, ruaEmail:field('Rua').value,
      spfPolicy:field('SpfPolicy').value, dmarcPolicy:field('DmarcPolicy').value,
      providers:boxes.filter(x=>x.checked).map(x=>x.value),
      customIncludes:field('CustomIncludes').value, customIp4s:field('CustomIp4').value,
    });
    const {spf,dmarc,providers} = output;
    display('Spf',spf); display('Dmarc',dmarc);
    field('CopyBoth').disabled = field('Download').disabled = !spf.canCopy || !dmarc.canCopy;
    const count = spf.directLookups;
    const severity = spf.lookupStatus==='fail'?'fail':spf.lookupStatus==='warn'?'warn':'pending';
    field('LookupFill').style.width = Math.min(100,100*count/SPF_LOOKUP_LIMIT)+'%';
    field('LookupFill').className = 'dg-meter-fill '+severity;
    field('LookupBadge').textContent = count+' / '+SPF_LOOKUP_LIMIT;
    field('LookupBadge').className = 'dhc-pill '+severity;
    field('LookupText').textContent = t(
      '只数草稿去重后的直接 include。实际限制按评估时经过的查询项计算，包含嵌套。本页不查 DNS。',
      'Counts unique direct includes in this draft. The actual limit covers evaluated DNS terms, including nested records. This tool does not query DNS.');
    const notes = [el('li','',t(
      '到发件服务后台取得 DKIM 选择器和记录值，核对签名域名。下方链接是各服务的 SPF 参考示例，实际取值请核对账号和地区。',
      'Get the DKIM selector and value from the sending service and check the signing domain. These SPF examples vary by account and region.'))];
    for (const id of providers) {
      const provider = PROVIDER_MAP.get(id);
      const anchor = el('a','',t(provider.nameZh,provider.nameEn)+' · SPF');
      anchor.href = provider.guide;
      anchor.rel = 'noreferrer noopener';
      anchor.target = '_blank';
      const line = el('li'); line.append(anchor); notes.push(line);
    }
    field('DkimHints').replaceChildren(...notes);
  }

  function report(o) {
    return [t('待审核的 TXT 草稿。主机栏使用完整域名，请按 DNS 区域调整。','TXT drafts for review. Names are fully qualified. Adjust them for your DNS zone.'),
      o.spf.fqdn+'  TXT  '+o.spf.value,
      o.dmarc.fqdn+'  TXT  '+o.dmarc.value,
      t('发布前核对全部来源、已有记录、嵌套查询和报告接收授权。','Review sources, existing records, nested lookups and report authorization before publishing.'),
      ...[...o.spf.warnings,...o.dmarc.warnings].map(code=>messages[code])].join('\n');
  }
  function countAction(name) {
    try { window.gtag?.('event',name,{page_lang:zh?'zh':'en'}); } catch {}
  }
  for (const [id,key] of [['CopySpf','spf'],['CopyDmarc','dmarc'],['CopyBoth','both']]) {
    field(id).addEventListener('click',async()=>{
      render(); if (field(id).disabled) return;
      const version = output;
      try {
        await navigator.clipboard.writeText(key==='both'?report(version):version[key].value);
        if (version === output) field('CopyStatus').textContent=t('草稿已复制。','Draft copied.');
        countAction('dns_gen_copy_'+key);
      } catch {
        if (version === output) field('CopyStatus').textContent=t('未能复制，请手动选取草稿。','Copy failed. Select the draft manually.');
      }
    });
  }
  field('Download').addEventListener('click',()=>{
    render(); if (field('Download').disabled) return;
    const link = el('a');
    link.href = URL.createObjectURL(new Blob([report(output)+'\n'],{type:'text/plain;charset=utf-8'}));
    link.download = 'dns-review.txt';
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href), 1500);
    countAction('dns_gen_download');
  });
  field('TestLiveLink').addEventListener('click',e=>{
    if (!output.validDomain || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button!==0) return;
    e.preventDefault();
    const url = new URL(e.currentTarget.href);
    url.hash = 'domain='+encodeURIComponent(output.domain);
    location.assign(url.href);
  });
  root.querySelectorAll('[data-dg-preset]').forEach(btn=>btn.addEventListener('click',()=>{
    boxes.forEach(x=>{ x.checked = x.value===btn.dataset.dgPreset; });
    render();
  }));
  for (const node of [...boxes,...['Domain','Rua','SpfPolicy','DmarcPolicy','CustomIncludes','CustomIp4'].map(field)]) {
    node.addEventListener('input',render);
    node.addEventListener('change',render);
  }
  const presetDomain = new URLSearchParams(location.search).get('domain');
  if (isValidDomain(presetDomain)) field('Domain').value = presetDomain;
  render();
}
