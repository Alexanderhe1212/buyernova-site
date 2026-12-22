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
