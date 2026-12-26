import {reviewState, SAMPLE_PRESETS as PRESETS} from './email-checker.js';
import {renderResultCta} from './result-cta.js';

const eccRoot = document.getElementById('bnEmailChecker');
if (eccRoot) {
  const isZh = eccRoot.dataset.zh === '1';
  const subjectInput = document.getElementById('eccSubject');
  const bodyInput = document.getElementById('eccBody');
  const subjectMeta = document.getElementById('eccSubjectMeta');
  const bodyMeta = document.getElementById('eccBodyMeta');
  const resultsBox = document.getElementById('eccResults');
  const scoreRing = document.getElementById('eccScoreRing');
  const scoreTitle = document.getElementById('eccScoreTitle');
  const scoreSub = document.getElementById('eccScoreSub');
  const metricsBox = document.getElementById('eccMetrics');
  const rulesBox = document.getElementById('eccRules');
  const previewBox = document.getElementById('eccPreview');
  const triggerTagsBox = document.getElementById('eccTriggerTags');
  const checklistBox = document.getElementById('eccChecklist');
  const copyReportBtn = document.getElementById('eccCopyReport');
  const analyzeBtn = document.getElementById('eccAnalyzeBtn');
  const clearBtn = document.getElementById('eccClearBtn');

  const escHtml = (s) => String(s || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');

  const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

  const text = (zh,en) => isZh ? zh : en;
  const messages = {
    unfinished_template:text('还有未替换的占位符。核实收件人姓名，无法确认时使用公司团队称呼。','Replace any remaining template fields. Verify the recipient or use the company team greeting.'),
    subject_empty:text('补充与当前项目相关的主题。','Add a subject specific to the project.'),
    subject_too_short:text('主题偏短，加入具体产品或用途。','Name the product or use case in the subject.'),
    subject_too_long:text('主题较长。将产品与联系目的放在开头。','Trim the subject. Put the product and reason for writing first.'),
    subject_all_caps:text('检查主题里的大写词，保留确有必要的缩写。','Keep necessary acronyms and use normal capitalization elsewhere.'),
    subject_punctuation:text('移除主题里重复的标点和促销符号。','Remove repeated punctuation and sales symbols.'),
    subject_deceptive_prefix:text('首次联系不能冒充原有对话。请检查 Re: 或 Fwd: 前缀。','Review Re: or Fwd: on a first message. Avoid implying an earlier exchange.'),
    body_empty:text('加入邮件正文。','Add the body of the message.'),
    body_too_short:text('检查是否交代了联系缘由和具体建议。','Explain why you are writing and what you can offer.'),
    body_slightly_short:text('确认已写出可核对的客户观察和一个简单问题。','Check for a specific observation and one clear question.'),
    body_slightly_long:text('缩短背景介绍，保留与对方产品直接相关的内容。','Shorten the introduction and keep details that relate to the product.'),
    body_wall_of_text:text('先保留一项具体建议，把次要资料留到对方需要时。','Keep one specific proposal. Save supporting detail for a request.'),
    paragraph_too_dense:text('拆分长段，方便手机阅读。','Split the long paragraph for easier reading on a phone.'),
    spam_no_content:text('补充文字后可检查促销用语。','Enter text to review promotional language.'),
    spam_triggers_found:text('复核高亮短语，将夸大的承诺换成可以核对的事实。','Review the highlighted phrases and replace promises with verifiable detail.'),
    body_all_caps:text('核对正文的大写用法。','Review all-caps wording in the body.'),
    excessive_exclamations:text('减少重复的感叹号。','Remove repeated exclamation marks.'),
    links_no_content:text('补充正文后可检查链接。','Enter the draft to check its links.'),
    multiple_links:text('检查每个链接是否必要。','Check whether each link is necessary.'),
    too_many_links:text('多个链接分散了重点。请优先保留必要资料。','Keep only necessary links.'),
    url_shortener:text('短链接隐藏目的地址，请改用经核对的原始网址。','Use a verified direct URL so the destination is visible.'),
    raw_ip_link:text('检查直接指向 IP 地址的链接。','Verify links that point to an IP address.'),
    cold_attachment:text('确认对方需要附件，并核实文件版本与收件人。','Check that attachments were requested and match the intended recipient and revision.'),
    cta_no_content:text('加入正文后可核对称呼和问题。','Add the body to check greeting and question cues.'),
    generic_greeting:text('称呼过于笼统。核对联系人或使用公司团队称呼。','Use a verified contact or the company team greeting.'),
    missing_personalization:text('补充一项可核实的产品或目录观察。','Add a verifiable observation from the company catalogue or product page.'),
    hard_sell_cta:text('将催单或付款要求改成易回答的问题。','Replace pressure to order or pay with an easy question.'),
    missing_clear_question:text('结尾留一个对方能直接回答的问题。','End with one question the reader can answer directly.'),
    multiple_questions:text('检测到多个问题。优先保留最容易回答的一个。','Keep the single easiest question to answer.'),
  };
  const issueText = issue => messages[issue.code] || text('人工复核此项。','Review this item manually.');

  const ruleDefs = [
    ['subject','主题','Subject','检查产品名称与联系目的。','Confirm the product name and purpose.'],
    ['length','篇幅与段落','Length and paragraphs','段落长度在参考范围内。','Length is within the review range.'],
    ['spam','促销用语','Promotional wording','未触发主要促销用语规则。','No primary promotional cues found.'],
    ['links','链接与附件提示','Links and attachment cues','请人工核实网址与附件内容。','Verify destinations and attachment contents manually.'],
    ['cta','称呼与问题','Greeting and question','请对照原始资料核实对方身份和观察。','Confirm the identity and observation against the original source.'],
  ].map(([key,cn,en,cnDetail,enDetail])=>({key,title:text(cn,en),passMsg:text(cnDetail,enDetail),wide:key==='cta'}));

  const highlightCopy = (text, triggers, urls) => {
    const riskyTokens = [
      ...triggers.map((t) => t.phrase),
      ...urls.filter((u) => u.isShortener || u.isIp).map((u) => u.raw),
    ].filter(Boolean);
    if (!riskyTokens.length) return escHtml(text);
    // Very long links remain visible as text. Limit the highlight expression
    // and keep the complete link analysis above it.
    if (riskyTokens.length>120 || riskyTokens.some(token=>token.length>480))return escHtml(text);
    // Sort longest first so multi-word phrases match before substrings
    const unique = Array.from(new Set(riskyTokens)).sort((a, b) => b.length - a.length);
    const re = new RegExp(`(${unique.map(escRe).join('|')})`, 'gi');
    return text.split(re).map((part, idx) => (
      idx % 2 === 1 ? `<mark class="ecc-mark">${escHtml(part)}</mark>` : escHtml(part)
    )).join('');
  };

  const restoreBtn=document.getElementById('eccRestore');
  let savedDraft;
  const forget=()=>{savedDraft=undefined;restoreBtn.hidden=true;};
  let lastSummary = '';
  let debounceTimer = null;

  const render = (trackEvent) => {
    clearTimeout(debounceTimer);
    const subj = subjectInput.value || '';
    const body = bodyInput.value || '';
    const {res,practice,incomplete,blocked,attention,label,tone}=reviewState({subject:subj,body},isZh);
    subjectMeta.textContent = text(res.stats.subjectChars+' 字符',res.stats.subjectChars+' characters');
    bodyMeta.textContent = text('约 '+res.stats.bodyWords+' 词','About '+res.stats.bodyWords+' words');
    scoreRing.textContent = incomplete?'—':String(res.score);
    scoreRing.className = 'dhc-score-ring '+tone;
    scoreTitle.textContent=label;
    scoreSub.textContent = blocked ? messages[res.blockers[0]] :
      text('分数仅代表文案规则。请另查身份、事实、停联和邮箱状态。','Copy score only. Check identity, facts, suppression and mailbox status separately.');

    metricsBox.innerHTML = [
      { label: isZh ? '主题字符数' : 'Subject Length', val: `${res.stats.subjectChars} ${isZh ? '字符' : 'chars'}` },
      { label: isZh ? '正文字数' : 'Body Words', val: `${res.stats.bodyWords} ${isZh ? '词' : 'words'}` },
      { label: isZh ? '垃圾触发词' : 'Spam Triggers', val: String(res.stats.spamMatchCount) },
      { label: isZh ? '外部链接数' : 'External Links', val: String(res.stats.linkCount) },
    ].map((m) => `<div class="ecc-metric"><div class="ecc-metric-label">${m.label}</div><div class="ecc-metric-val">${m.val}</div></div>`).join('');

    const pillLabel = (st) => {
      if (st === 'pass') return isZh ? '✓ 通过' : '✓ Pass';
      if (st === 'warn') return isZh ? '⚠ 优化' : '⚠ Warn';
      return isZh ? '✕ 需修复' : '✕ Fix';
    };

    rulesBox.innerHTML = ruleDefs.map((r) => {
      const chk = res.checks[r.key];
      const bodyHtml = chk.issues.length
        ? `<ul class="ecc-issue-list">${chk.issues.map((i) => `<li>${escHtml(issueText(i))}</li>`).join('')}</ul>`
        : `<p style="margin:0;font-size:13px;color:var(--muted)">${escHtml(r.passMsg)}</p>`;
      return `<div class="ecc-rule-card${r.wide ? ' wide' : ''}">
        <div class="dhc-check-head">
          <h3 class="dhc-check-title">${r.title}</h3>
          <div style="display:flex;align-items:center;gap:8px">
            <span class="ecc-rule-pts">${chk.score}/${chk.max}</span>
            <span class="dhc-pill ${chk.status}">${pillLabel(chk.status)}</span>
          </div>
        </div>
        ${bodyHtml}
      </div>`;
    }).join('');

    // Highlighted copy preview
    const combined = subj || body
      ? `${isZh ? '主题：' : 'Subject: '}${subj}\n\n${body}`
      : (isZh ? '在上方粘贴您的开发信主题与正文，系统将实时高亮所有垃圾触发词与风险链接。' : 'Paste your subject line and email body above to see exact spam-trigger phrases and risky links highlighted.');
    previewBox.innerHTML = highlightCopy(combined, res.matchedTriggers, res.urls);

    if (res.matchedTriggers.length) {
      triggerTagsBox.innerHTML = res.matchedTriggers
        .map((t) => `<span class="ecc-trigger-tag">${escHtml(t.phrase)}${t.count > 1 ? ` ×${t.count}` : ''}</span>`)
        .join('');
    } else if (!subj.trim() && !body.trim()){
      triggerTagsBox.replaceChildren();
    } else {
      triggerTagsBox.innerHTML = `<span class="dhc-pill pass">${isZh ? '✓ 未命中高风险垃圾触发词' : '✓ 0 spam-trigger phrases matched'}</span>`;
    }

    // Live actionable checklist
    const items = [];
    ruleDefs.forEach((r) => {
      const chk = res.checks[r.key];
      if (!chk.issues.length) {
        items.push({ status: 'pass', text: `${r.title}: ${r.passMsg}` });
      } else {
        chk.issues.forEach((iss) => {
          items.push({ status: iss.severity === 'fail' ? 'fail' : 'warn', text: issueText(iss) });
        });
      }
    });
    checklistBox.innerHTML = items.map((it) => `
      <li class="ecc-check-item">
        <span class="dhc-pill ${it.status}" style="flex-shrink:0">${pillLabel(it.status)}</span>
        <span>${escHtml(it.text)}</span>
      </li>`).join('');

    const scope=practice?text('虚构示例','Fictional example'):text('文案检查','Copy review');
    const notes=res.blockers.map(key=>messages[key]).filter(Boolean);
    lastSummary=incomplete?'':[
      'BuyerNova · '+scope+' · '+label+' · '+res.score+'/100',
      ruleDefs.map(r=>r.title+' '+res.checks[r.key].score+'/'+res.checks[r.key].max).join(' · '),
      ...notes, text('仅供文案复核。未验证身份、发件许可、送达或回复。','Copy review only. Identity, permission, delivery and replies have not been verified.'),
    ].join('\n');
    copyReportBtn.disabled=incomplete;
    resultsBox.classList.add('show');
    renderResultCta(resultsBox, {
      toolName: 'cold_email_deliverability_checker',
      state: incomplete ? null : (tone === 'ready' && !blocked && !attention ? 'green' : 'red'),
      zh: isZh,
    });
    if(trackEvent && !practice && !incomplete && typeof window.gtag==='function'){
      window.gtag('event','email_deliverability_check',{
        page_path:window.location.pathname, score:res.score, grade:attention && res.grade==='ready'?'needs_attention':res.grade,
        triggers:res.stats.spamMatchCount,words:res.stats.bodyWords,
      });
    }
  };

  restoreBtn.addEventListener('click',()=>{
    if(!savedDraft)return;
    subjectInput.value=savedDraft.subject;
    bodyInput.value=savedDraft.body;
    forget();
    render(false);
    subjectInput.focus();
  });
  window.addEventListener('pagehide',forget);
  window.addEventListener('pageshow',e=>{if(e.persisted)render(false);});
  const scheduleRender = () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => render(false), 120);
  };

  subjectInput.addEventListener('input', scheduleRender);
  bodyInput.addEventListener('input', scheduleRender);

  if (analyzeBtn) {
    analyzeBtn.addEventListener('click', () => {
      render(true);
      resultsBox.scrollIntoView({ behavior: 'auto', block: 'nearest' });
    });
  }

  if (clearBtn) {
    clearBtn.addEventListener('click', () => {
      forget();
      subjectInput.value = '';
      bodyInput.value = '';
      render(false);
      subjectInput.focus();
    });
  }

  eccRoot.addEventListener('click', (e) => {
    const btn = e.target && e.target.closest ? e.target.closest('[data-ecc-preset]') : null;
    if (!btn) return;
    const preset = PRESETS[btn.dataset.eccPreset];
    if (!preset) return;
    if(!savedDraft && (subjectInput.value || bodyInput.value) &&
      !Object.values(PRESETS).some(d=>d.subject===subjectInput.value && d.body===bodyInput.value)){
      savedDraft={subject:subjectInput.value,body:bodyInput.value};
      restoreBtn.hidden=false;
    }
    subjectInput.value = preset.subject;
    bodyInput.value = preset.body;
    render(false);
  });

  let feedbackTimer;
  const originalLabel=copyReportBtn.textContent;
  copyReportBtn.addEventListener('click',async()=>{
    render(false);
    if(!lastSummary)return;
    clearTimeout(feedbackTimer);
    try{
      await navigator.clipboard.writeText(lastSummary);
      copyReportBtn.textContent=text('已复制检查摘要','Review copied');
    }catch{
      copyReportBtn.textContent=text('未复制，请检查剪贴板权限','Copy failed. Check clipboard access.');
    }
    feedbackTimer=setTimeout(()=>{copyReportBtn.textContent=originalLabel;},2400);
  });

  // Leave user text intact if it arrived before the module loaded.
  render(false);
}
