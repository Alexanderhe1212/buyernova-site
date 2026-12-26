import {reviewState,reviewCard,SAMPLE_PRESETS} from './email-checker.js';
import {renderResultCta} from './result-cta.js';

const qecRoot = document.getElementById('email-copy-checker');
if(qecRoot){
  const qecZh = qecRoot.getAttribute('data-zh') === '1';
  const subjEl = document.getElementById('qecSubject');
  const bodyEl = document.getElementById('qecBody');
  const runBtn = document.getElementById('qecAnalyzeBtn');
  const sampleBtn = document.getElementById('qecSampleBtn');
  const cleanBtn = document.getElementById('qecCleanBtn');
  const exportBtn = document.getElementById('qecExportPngBtn');
  const scoreNumEl = document.getElementById('qecScoreNum');
  const gradeEl = document.getElementById('qecGradePill');
  const mSpam = document.getElementById('qecMetricSpam');
  const mAi = document.getElementById('qecMetricAi');
  const mWords = document.getElementById('qecMetricWords');
  const mLinks = document.getElementById('qecMetricLinks');
  const flagsEl = document.getElementById('qecFlags');
  const statusEl = document.getElementById('qecStatus');
  const STOCK_PHRASES = [
    'delve',
    'elevate',
    'seamless',
    'game-changer',
    'synergy',
    'hope this email finds you well',
    'unlock your potential',
    'i hope you are doing well',
    'leverage',
    'streamline',
    'revolutionize',
    'cutting-edge',
    'tapestry',
    'testament',
    'paradigm',
    'in today\'s fast-paced',
  ];
  function setMetric(cardEl, status, valText, subText) {
    if (!cardEl) return;
    cardEl.classList.remove('is-pass', 'is-warn', 'is-fail');
    if (status) cardEl.classList.add('is-' + status);
    const valNode = cardEl.querySelector('.qec-metric-val');
    const subNode = cardEl.querySelector('.qec-metric-sub');
    if (valNode) valNode.textContent = valText;
    if (subNode) subNode.textContent = subText;
  }


  const txt=(zh,en)=>qecZh?zh:en;
  const clear=document.getElementById('qecClear'), restore=document.getElementById('qecRestore');
  const read=()=>({subject:subjEl.value,body:bodyEl.value});
  let original, timer, revision=0;
  const forget=()=>{original=undefined;restore.hidden=true;};
  const say=s=>statusEl.textContent=s;
  const levels=['pass','warn','fail'];
  function show(manual=false){
    clearTimeout(timer);
    const draft=read();
    const state=reviewState(draft,qecZh);
    const {res,practice,incomplete,blocked,label,tone}=state;
    const {stats:s,checks}=res;
    const raw=(draft.subject+'\n'+draft.body).toLowerCase();
    const stock=STOCK_PHRASES.filter(phrase=>new RegExp('\\b'+phrase+'\\b','i').test(raw));
    const n=s.bodyWords;
    const triggers=s.spamMatchCount+res.bodyCaps.length;
    const flags=[];
    if(incomplete) flags.push(label);
    if(res.blockers.includes('unfinished_template'))flags.push(txt('替换模板占位符并核对称呼。','Resolve template fields and verify the greeting.'));
    if(s.questions!==1&&!incomplete)flags.push(txt('正文尽量只留一个容易回答的问题。','Keep one clear question in the body.'));
    if(blocked && !incomplete)flags.push(txt('打开详细检查逐项核对。','Review the flagged items in the detailed checker.'));
    if(stock.length)flags.push(txt('可精简的常用语','Phrases to review')+' · '+stock.join(' · '));
    if(practice)flags.unshift(txt('虚构示例','Fictional example'));
    scoreNumEl.textContent=incomplete?'—':String(res.score);
    const scale = document.getElementById('qecScoreScale');
    if (scale) scale.textContent = incomplete ? '' : '/ 100';
    gradeEl.textContent=label;
    gradeEl.className='qec-grade-pill'+(tone==='at_risk'?' is-risk':tone==='ready'?'':' is-warn');
    flagsEl.textContent=flags.join(' ')||txt('另行核对收件人和发送许可。','Verify the recipient and permission to contact separately.');
    const metric=(el,k,v,hint)=>setMetric(el,incomplete?'':levels[k],v,hint);
    metric(mSpam,triggers?1:0,String(triggers),txt('促销用语和全大写词','Promotional or uppercase wording'));
    metric(mAi,stock.length?1:0,String(stock.length),txt('单独提示，不据此判断作者。','Advisory only. Authorship is unknown.'));
    metric(mWords,checks.length.status==='fail'?2:Math.min(2,checks.length.issues.length),String(n),txt('词数仅供编辑参考。','A length cue for editing.'));
    const k=Math.max(levels.indexOf(checks.links.status),s.questions===1?0:1);
    metric(mLinks,k,s.linkCount+' / '+s.questions,txt('链接数 / 正文提问数','Links / body questions'));
    exportBtn.disabled=incomplete;
    renderResultCta(qecRoot, {
      toolName: 'tools_hub_email_checker',
      state: incomplete ? null : (tone === 'ready' && !blocked ? 'green' : 'red'),
      zh: qecZh,
    });
    if(manual&&!incomplete&&!practice&&typeof window.gtag==='function'){
      window.gtag('event','email_checker_run',{score:res.score,grade:tone,word_count:n,trigger:'button',page_lang:qecZh?'zh':'en'});
    }
    return state;
  }
  function schedule(){
    ++revision;
    say('');
    clearTimeout(timer);
    exportBtn.disabled=true;
    timer=setTimeout(()=>show(),120);
  }
  function fill(draft){
    ++revision;
    subjEl.value=draft.subject;
    bodyEl.value=draft.body;
    say('');
    show();
  }
  function example(name){
    const draft=read();
    if(!original&&(draft.subject||draft.body)&&!reviewState(draft,qecZh).practice){
      original=draft;
      restore.hidden=false;
    }
    fill(SAMPLE_PRESETS[name]);
  }
  subjEl.addEventListener('input',schedule);
  bodyEl.addEventListener('input',schedule);
  runBtn.addEventListener('click',()=>show(true));
  sampleBtn.addEventListener('click',()=>example('risky'));
  cleanBtn.addEventListener('click',()=>example('clean'));
  restore.addEventListener('click',()=>{if(original)fill(original);forget();subjEl.focus();});
  clear.addEventListener('click',()=>{forget();fill({subject:'',body:''});subjEl.focus();});
  window.addEventListener('pagehide',()=>{forget();clearTimeout(timer);++revision;});
  window.addEventListener('pageshow',e=>{if(e.persisted)show();});

  function scoreImage(card) {
    const canvas=document.createElement('canvas');
    canvas.width=1280;canvas.height=924;
    const c=canvas.getContext('2d');
    if(!c)throw new Error('Canvas unavailable');
    const label=(value,x,y,size=30,color='#173735',bold=false)=>{
      c.fillStyle=color;
      c.font=(bold?'600 ':'400 ')+size+'px -apple-system, Arial, "PingFang SC", sans-serif';
      c.fillText(String(value),x,y);
    };
    c.fillStyle='#f6f8f7';c.fillRect(0,0,1280,924);
    c.fillStyle='#103b37';c.fillRect(0,0,1280,252);
    label('BuyerNova',62,69,34,'#ffffff',true);
    label(card.practice?txt('虚构示例','Fictional example'):txt('文案复核','Copy review'),851,69,30,'#99e0cc');
    label(card.label,62,171,49,'#ffffff',true);
    label(card.score,884,176,83,'#ffffff',true);
    label('/ 100',1060,174,39,'#99e0cc');
    const names={subject:txt('主题','Subject'),length:txt('篇幅和段落','Length and paragraphs'),spam:txt('促销用语','Promotional wording'),links:txt('链接和附件提示','Links and attachment cues'),cta:txt('称呼和问题','Greeting and question')};
    card.rules.forEach(({key,score,max},idx)=>{
      const y=334+idx*90;
      label(names[key],65,y,30);
      c.fillStyle='#d9e6e1';c.fillRect(539,y-19,412,11);
      c.fillStyle='#08745e';c.fillRect(539,y-19,Math.round(412*score/max),11);
      label(score+' / '+max,1020,y,33,'#0e5148',true);
    });
    c.fillStyle='#d9e6e1';c.fillRect(63,755,1154,2);
    label(txt('请另行核对联系人、发送许可和实际回复。','Verify identity, permission and actual replies separately.'),64,821,29);
    label(txt('仅用于编辑文案，无法预测邮件能否进入收件箱。','Editorial checks cannot predict inbox placement.'),64,868,26,'#395b57');
    return canvas;
  }
  const failed=()=>say(txt('图片未生成，请重试或使用详细页的文字摘要。','No image was saved. Retry or use the detailed text summary.'));
  exportBtn.addEventListener('click',()=>{
    const card=reviewCard(show());
    if(!card)return;
    const current=revision;
    try{
      scoreImage(card).toBlob(blob=>{
        if(current!==revision)return;
        if(!blob){failed();return;}
        try{
          const a=document.createElement('a');
          const url=URL.createObjectURL(blob);
          a.download='BuyerNova-copy-review.png';a.href=url;
          document.body.appendChild(a);
          try{a.click();}finally{a.remove();setTimeout(()=>URL.revokeObjectURL(url),3000);}
          say(txt('已生成 PNG 摘要，未包含邮件内容。','PNG prepared without the email text.'));
          if(!card.practice&&typeof window.gtag==='function')window.gtag('event','email_scorecard_export',{score:card.score,grade:card.tone});
        }catch{failed();}
      },'image/png');
    }catch{failed();}
  });
  show();
}
