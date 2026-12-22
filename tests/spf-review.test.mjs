import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {evaluateDomainHealth} from '../lib/domain-check.js';

const review = async (spf, name='sender.example.org') => {
  const {inspectRecord} = await import('../public/assets/spf-review.mjs');
  return inspectRecord(spf,name);
};

test('pasting SPF does not claim to check one-click headers or a DNS verdict',()=>{
  for (const prefix of ['', '/zh']) {
    const text=readFileSync(new URL('../dist'+prefix+'/tools/cold-email-deliverability-checker.html', import.meta.url),'utf8');
    assert.doesNotMatch(text,/within RFC 7208 budget|Flatten redundant includes|符合 RFC 7208 安全预算|List-Unsubscribe-Post readiness|一键退订快速核验/);
    assert.match(text,/for="eccSpfInput"/);
    assert.match(text,/List-Unsubscribe=One-Click/);
    assert.match(text,/\/assets\/spf-review\.mjs\?v=[\da-f]{10}/);
  }
});

test('a direct count cannot prove a live SPF result or a nested total',async()=>{
  const a=await review('v=spf1 include:_spf.example.com a mx:relay.example.net ip4:192.0.2.4 -all');
  assert.equal(a.direct,3);
  assert.equal(a.nested,true);
  assert.deepEqual(a.flags,[]);
  assert.equal(a.result,undefined);
  const b=await review('v=spf1 ip4:192.0.2.0/24 ip6:2001:db8::/32 ~all');
  assert.equal(b.direct,0);assert.equal(b.nested,false);assert.deepEqual(b.flags,[]);
  const limit=await review('v=spf1 '+'mx '.repeat(11)+'-all');
  assert.equal(limit.direct,11);
  assert.ok(limit.flags.includes('over'));
  assert.equal((await review('v=spf1 '+'mx '.repeat(10)+'~all')).flags.includes('over'),false);
});

test('all terminates mechanisms and disables redirect wherever written',async()=>{
  for(const input of ['v=spf1 redirect=_spf.example.org a -all','v=spf1 a ~all redirect=_spf.example.net']){
    const r=await review(input);
    assert.equal(r.direct,1);
    assert.ok(r.flags.includes('ignored'));
    assert.equal(r.nested,false);
  }
  const early=await review('v=spf1 -all '+'include:example.net '.repeat(12));
  assert.equal(early.direct,0);
  assert.ok(early.flags.includes('ignored'));
  const active=await review('v=spf1 A redirect=_spf.example.net');
  assert.equal(active.direct,2);
  assert.equal(active.nested,true);
});

test('obvious errors and broad authorizations require review in both tools',async()=>{
  for(const body of ['+all','ALL','+ip4:0.0.0.0/0 ~all','ip6:::/0 -all','include: -all',
     'include:sender.example.org -all','mx:n..example.org -all','a:-a.example.net -all',
     'a:mail.example.net/44 -all','ip4:203.0.113.300 -all','ip6:bad:addr ~all',
     'v=spf1 -all','redirect= -all','-all +all','mx -all a','ptr ~all','?all']){
    const input='v=spf1 '+body;
    const result=evaluateDomainHealth({domain:'sender.example.org',rootTxt:[input],mxRecords:[],dmarcTxt:[],dkimHits:[]});
    assert.notEqual(result.checks.spf.status,'pass',body);
    assert.ok((await review(input)).flags.length,body);
  }
});

test('pasted records stay local and unsupported conditions remain explicit',async()=>{
  for (const input of ['spf1 mx','v=spf10 -all','v=spf1 include:example..org -all','v=spf1 -all\nv=spf1 +all','v=spf1 exists:%{i}.example.com ~all', 'v=spf1 a exp= -all','"v=spf1 mx -all"']){
    assert.ok((await review(input)).flags.length,input);
  }
  const moduleText=readFileSync(new URL('../public/assets/spf-review.mjs',import.meta.url),'utf8');
  assert.doesNotMatch(moduleText,/\b(?:fetch|XMLHttpRequest|sendBeacon|sessionStorage|localStorage|indexedDB|innerHTML)\b/);
});

test('ten potential terms get a boundary warning without asserting a DNS outcome',async()=>{
  const {reviewText}=await import('../public/assets/spf-review.mjs');
  const ten='v=spf1 '+'mx '.repeat(9)+'include:_spf.example.org -all';
  assert.match(reviewText(ten,false),/all ten/i);
  assert.match(reviewText(ten,true),/正好十项/);
  assert.ok((await review(ten)).flags.includes('boundary'));
  assert.equal((await review('v=spf1 a mx -all')).flags.includes('boundary'),false);
});

const stop='List-Unsubscribe: <https://example.org/leave/REDACTED>';
const post='List-Unsubscribe-Post: List-Unsubscribe=One-Click';
const signed='DKIM-Signature: h=From:List-Unsubscribe:List-Unsubscribe-Post';
const summary=async(...lines)=>{
  const {inspectHeaders}=await import('../public/assets/header-review.mjs');
  return inspectHeaders(lines.join('\r\n'));
};
test('one-click review reads only the structure and accepts folded field names in one h list',async()=>{
  const got=await summary(stop+',',' <mailto:leave@example.org>',post,'dkim-signature: h=from:list-unsubscribe:', '  list-unsubscribe-post;');
  assert.deepEqual(got,{address:'one',post:'one',coverage:'both'});
  assert.equal((await summary(stop,post)).coverage,'missing');
  assert.equal((await summary(stop,post,signed,'DKIM-Signature: h=subject:from')).coverage,'both');
  assert.equal((await summary(stop,post,'DKIM-Signature: h=list-unsubscribe','DKIM-Signature: h=list-unsubscribe-post')).coverage,'incomplete');
  assert.equal((await summary(stop,post,'DKIM-Signature: h=list-unsubscribe; h=list-unsubscribe-post')).coverage,'incomplete');
  assert.equal((await summary(stop,post,signed+'-fake')).coverage,'incomplete');
});
test('conflicting headers and bare unsubscribe links are held for review',async()=>{
  assert.equal((await summary(stop,stop,post)).address,'multiple');
  assert.equal((await summary(post)).address,'missing');
  for(const sample of ['<mailto:leave@example.org>', '<http://example.org/x>', '<https://user@example.org/x>', '<https://example.org>, <https://example.org/again>', 'https://example.org/x', '<https://>', '<https://example.org> trailing', '<https://example.org>, <http://example.org>', '<https://ex ample.org/leave>', '<https://example.org/join\\test>']){
    const got=await summary('List-Unsubscribe: '+sample,post,signed);
    assert.equal(got.address,'review',sample);
  }
  assert.equal((await summary(stop,post,post,signed)).post,'multiple');
  assert.equal((await summary(stop,post+'; other=1',signed)).post,'review');
  assert.equal((await summary(stop,'List-Unsubscribe-Post: List-Unsubscribe=Yes')).post,'review');
  assert.equal((await summary(stop)).post,'missing');
});
test('redaction, no raw message input or reflection and no external actions',async()=>{
  const {describeHeaders,inspectHeaders}=await import('../public/assets/header-review.mjs');
  for (const sample of ['', ' ', 'abc', 'h=from', 'From: buyer@example.org\n'+stop,
      stop+'\n\nbody',stop+'\r'+post,' '+stop, 'x'.repeat(8193),stop+'\0', 'Subject: <script>']){
    const got=inspectHeaders(sample);
    assert.ok(got.issue,sample.slice(0,20));
    assert.doesNotMatch(JSON.stringify(got),/script|example\.org|REDACTED/);
  }
  const result=await summary(stop,post,signed);
  for(const zh of [false,true]){
    const lines=describeHeaders(result,zh);
    assert.equal(lines.length,4);
    assert.doesNotMatch(JSON.stringify(lines),/REDACTED|example\.org|guaranteed|verified delivery|验证通过|退订成功/i);
    assert.match(lines.at(-1),zh?/未验证.*DKIM/:/does not verify.*DKIM/i);
  }
  const src=readFileSync(new URL('../public/assets/header-review.mjs',import.meta.url),'utf8');
  assert.doesNotMatch(src,/\b(?:fetch|XMLHttpRequest|sendBeacon|sessionStorage|localStorage|indexedDB|innerHTML|console|gtag|location|eval|document\.cookie)\b/);
});
test('both languages include the optional, local header checker and localized path to the desktop download',()=>{
  for (const prefix of ['', '/zh']) {
    const html=readFileSync(new URL('../dist'+prefix+'/tools/cold-email-deliverability-checker.html',import.meta.url),'utf8');
    assert.match(html,/id="eccHeaderCheck"/);
    assert.match(html,/for="eccHeaderText"/);
    assert.match(html,/id="eccHeaderOutput"[^>]*aria-live="polite"/);
    assert.match(html,/\/assets\/header-review\.mjs\?v=[\da-f]{10}/);
    assert.ok(html.includes('id="eccHeaderDownload" href="'+prefix+'/download"'));
    assert.ok(html.includes('id="eccResultDownload" href="'+prefix+'/download"'));
  }
});
