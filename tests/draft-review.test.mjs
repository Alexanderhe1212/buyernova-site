import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {analyzeEmail, SAMPLE_PRESETS} from '../lib/email-checker.js';
const clean={
  subject:'Insert for the travel set',
  body:'Hello Example Studio team,\n\nI noticed your catalog pairs a candle and travel tin in a gift set. If the tins shift under the lid, the label may rub against the insert.\n\nOur packaging team can compare paperboard supports against the sample before the first production run.\n\nWould it be useful to see a sketch for the two shapes?'
};

test('placeholder tokens in any field require correction even on strong drafts',()=>{
  for(const token of ['{{first_name}}','{{ company.name }}','[Name]','[First Name]','[company]','{firstName}','\u0024{customer}','<<company>>','[公司名]','[姓名]','{{name|there}}','%FIRSTNAME%','*|FNAME|*']){
    for(const field of ['body','subject']){
      const res=analyzeEmail({...clean,[field]:clean[field]+' '+token});
      assert.notEqual(res.grade,'ready',token);
      assert.ok(res.blockers.includes('unfinished_template'));
      assert.equal(res.checks.cta.status,'fail');
      assert.equal(res.checks.cta.score,0);
    }
  }
});
test('company-team greetings are useful and a bare job title is not a verified name',()=>{
  const team=analyzeEmail(clean);
  assert.equal(team.checks.cta.score,15);
  assert.equal(team.grade,'ready');
  assert.deepEqual(team.blockers,[]);
  for(const first of ['Dear Sir/Madam','Hi Customer','Hello Friend','Dear Valued Customer']){
    const res=analyzeEmail({...clean,body:clean.body.replace('Hello Example Studio team',first)});
    assert.notEqual(res.grade,'ready');
    assert.ok(res.blockers.includes('generic_greeting'));
  }
});
test('separate field completion and examples from a total score',()=>{
  for(const data of [{subject:''},{body:''},{subject:'Re: weekly sample quote'}]){
    const result=analyzeEmail({...clean,...data});
    assert.notEqual(result.grade,'ready');
    assert.ok(result.blockers.length);
    for(const rule of Object.values(result.checks)){
      if(rule.issues.some(i=>i.severity==='fail'))assert.equal(rule.status,'fail');
    }
  }
  const source=SAMPLE_PRESETS.risky.body+SAMPLE_PRESETS.clean.body;
  assert.doesNotMatch(source,/nordwerk|45\.33\.32\.156|bit\.ly\/|tinyurl\.com\/|Hi Lukas|Hannah Lin|50,000 sqm/i);
  assert.match(SAMPLE_PRESETS.clean.body,/team,/i);
});
test('question count ignores query strings and accepts full-width question marks',()=>{
  const base=clean.body.split('Would it')[0]+'See https://docs.example/product?id=42';
  const no=analyzeEmail({...clean,body:base});
  assert.equal(no.stats.hasQuestion,false);
  assert.ok(no.checks.cta.issues.some(a=>a.code==='missing_clear_question'));
  const yes=analyzeEmail({...clean,body:base+'\n需要图纸吗？'});
  assert.equal(yes.stats.hasQuestion,true);
  assert.equal(yes.stats.questions,1);
  const two=analyzeEmail({...clean,body:clean.body+'\nMay I call? Even now??'});
  assert.equal(two.stats.questions,3);
  assert.ok(two.checks.cta.issues.some(a=>a.code==='multiple_questions'));
});
test('ordinary package dimensions, units and cross-references are not placeholders',()=>{
  const result=analyzeEmail({...clean,body:clean.body+' [120 x 80 mm] {SBS} [ref 17] [A]'});
  assert.ok(!result.blockers.includes('unfinished_template'));
});
test('the browser imports the tested scorer and labels copy checks accurately',()=>{
  const file=n=>readFileSync(new URL('../'+n,import.meta.url),'utf8');
  assert.doesNotMatch(file('public/assets/app.js'),/Inbox & Reply Ready|文案送达就绪|const SPAM_TRIGGERS =/);
  for(const p of ['', 'zh/']){
    const html=file('dist/'+p+'tools/cold-email-deliverability-checker.html');
    assert.match(html,/email-review\.mjs\?v=[a-f0-9]{10}/);
    assert.doesNotMatch(html,/Reply-Readiness Score|送达与回复就绪评分/);
  }
});

test('Tool hub and detailed editor use a single revision of the same evaluation and display rules',()=>{
  const file=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
  assert.doesNotMatch(file('public/assets/app.js'),/Ready to Send|高送达 · 真人语气|function evaluateCopy|subjPreview/);
  for(const lang of ['','zh/']){
    const hub=file('dist/'+lang+'tools.html');
    assert.match(hub,/id="email-copy-checker"/);
    assert.match(hub,/id="qecRestore"/);
    assert.match(hub,/id="qecClear"/);
    assert.match(hub,/email-quick\.mjs\?v=[a-f0-9]{10}/);
    assert.doesNotMatch(hub,/NordWerk|Lukas|Ready to Send|词数黄金区间/);
    assert.doesNotMatch(file('dist/'+lang+'index.html'),/email-quick\.mjs/);
    const version=module=>file('dist/assets/'+module+'.mjs').match(/email-checker\.js\?v=([a-f0-9]{10})/)[1];
    assert.equal(version('email-quick'),version('email-review'));
  }
});
test('Incomplete drafts and unexplained placeholders do not pass the short review',async()=>{
  const {reviewState,reviewCard,analyzeEmail}=await import('../lib/email-checker.js');
  const sample={subject:'Paper for tomorrow',body:'Hello {{first_name}},\n\nWould you like a sample?'};
  const incomplete={...sample,body:' '};
  for(const lang of ['en','zh']){
    const mk=o=>reviewState(o,lang==='zh');
    assert.equal(mk(incomplete).incomplete,true);
    assert.equal(reviewCard(mk(incomplete)),null);
    const blocked=mk(sample);
    assert.equal(blocked.blocked,true);
    assert.equal(blocked.res.score,analyzeEmail(sample).score);
    assert.equal(blocked.tone,'at_risk');
    assert.equal(mk(SAMPLE_PRESETS.clean).practice,true);
    assert.equal(mk(clean).practice,false);
    for(const o of [clean,sample,incomplete]){
      assert.equal(mk(o).res.score,analyzeEmail(o).score);
    }
  }
});
test('PNG data is an allowlist of rule scores, no customer text, phrases or hostnames',async()=>{
  const {reviewState,reviewCard}=await import('../lib/email-checker.js');
  function sample(token){
    const input={subject:'Box for '+token,body:'Hello '+token+' team,\n\nWe noticed your range includes ACT NOW in the heading at https://'+token+'.example/private. Would a sample help?'};
    const card=reviewCard(reviewState(input,false));
    assert.deepEqual(Object.keys(card).sort(),['label','practice','rules','score','tone']);
    assert.equal(card.rules.length,5);
    assert(card.rules.every(r=>['subject','length','spam','links','cta'].includes(r.key) &&
      typeof r.score==='number' && typeof r.max==='number'));
    assert.doesNotMatch(JSON.stringify(card),new RegExp(token+'|private|ACT NOW|https:|example','i'));
    return card;
  }
  assert.deepEqual(sample('Alpha'),sample('Bravo'));
});
