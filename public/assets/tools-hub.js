// Explicit actions only. Register a request only after a saved ticket is returned.
(() => {
  'use strict';
  const get = (id) => document.getElementById(id);
  const form = get('bnPlaybookEmailForm');
  if (!form) return;
  const zh = form.dataset.lang === 'zh';
  const locale = zh ? 'zh' : 'en';
  const status = get('bnPlaybookStatus');
  const submit = get('bnPlaybookEmailSubmit');
  const file = get('bnPlaybookDownloadBtn');
  function record(name, fields) {
    try {
      if (typeof window.gtag === 'function') window.gtag('event', name, {...fields, page_lang: locale});
    } catch { /* The local file or saved ticket is independent of event collection. */ }
  }
  if (file) {
    file.addEventListener('click', () => {
      record('playbook_download', {
        playbook_id: '5-day-export-outreach-v1', file_name: file.download
      });
    });
  }
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (submit.disabled || !form.reportValidity()) return;
    const recipient = form.elements.email.value;
    submit.disabled = true;
    status.textContent = zh ? '正在登记申请…' : 'Saving request…';
    try {
      const response = await fetch(form.action, {
        method:'POST', headers:{'Content-Type':'application/json', Accept:'application/json'},
        body:JSON.stringify({email:recipient.trim(), plan:'free-5day-playbook', page_lang:locale,
          message:'Requested 5-Day Export Outreach Playbook from /tools', _gotcha:form.elements._gotcha.value})
      });
      const ticket = await response.json();
      if (!response.ok || ticket?.ok !== true || ticket.saved !== true || typeof ticket.id !== 'string' ||
          !/^BN-\d{8}-[A-Z0-9]{12,32}$/.test(ticket.id)) throw new Error('Missing receipt');
      status.textContent = (zh ? '申请已登记，工单号 ' : 'Request saved. Keep ticket ') + ticket.id +
        (zh ? '。尚未确认邮件送达。' : '. Email delivery is unconfirmed.');
      if (form.elements.email.value === recipient) form.reset();
      record('form_submit', {form_type:'5day_playbook'});
    } catch {
      status.textContent = zh ? '未能确认登记。请直接下载手册，避免重复提交。'
        : 'We could not confirm your request. Download the file directly to avoid duplicate requests.';
    } finally {
      submit.disabled = false;
    }
  });
  form.hidden = false;
})();
