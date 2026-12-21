import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

function visit({ query = '', consent, gpc = false, old = false } = {}) {
  const html = readFileSync(new URL('../dist/contact/index.html', import.meta.url), 'utf8');
  const code = [...html.matchAll(/<script(?: [^>]*)?>([\s\S]*?)<\/script>/g)].map(x=>x[1]);
  const tags = [], data = new Map();
  if (consent) data.set('bn_cookie_consent_v1', consent);
  if (old) data.set('bn_first_touch', '{}');
  const context = {
    document: { referrer: 'https://perplexity.ai/research?name=private', createElement: () => ({}),
      head: { appendChild: t => tags.push(t.src) } },
    navigator: {globalPrivacyControl:gpc}, URL, URLSearchParams,
    location: new URL('https://buyernova.com/contact'+query),
    localStorage: {getItem:k=>data.get(k),setItem:(k,v)=>data.set(k,v),removeItem:k=>data.delete(k)},
  };
  context.window=context;
  for (const block of code.filter(x=>x.includes('bn_first_touch')||x.includes('ga-disable-'))) {
    if (!block.includes('bnCookieBanner')) runInNewContext(block, context);
  }
  return {context, tags, data};
}

test('a new visitor cannot queue analytics or save first touch before consent',()=>{
  const {context:w,tags,data}=visit();
  w.gtag?.('event','early_attempt',{});
  assert.equal(tags.length,0);
  assert.equal(data.has('bn_first_touch'),false);
  data.set('bn_cookie_consent_v1','granted');
  w.bnLoadAnalytics();w.bnLoadAnalytics();
  assert.equal(tags.length,1);
  assert.deepEqual(JSON.parse(data.get('bn_first_touch')), {cat:'ai_search',entry:'/contact'});
  assert.doesNotMatch(JSON.stringify(w.dataLayer),/early_attempt|private/);
  assert.equal(w.dataLayer.filter(t=>t[0]==='config').length,1);
});

test('global privacy control and a declined preference suppress old attribution',()=>{
  for (const p of [{gpc:true,consent:'granted'},{consent:'denied'}]) {
    const {context:w,tags,data}=visit({...p,old:true});
    w.bnLoadAnalytics();
    assert.equal(tags.length,0);
    assert.equal(data.has('bn_first_touch'),false);
  }
});

test('sensitive URLs never load a tag, even after consent',()=>{
  for(const query of ['?email=client%40example.test','?mid=BRM-FFFF','?domain=example.test','?checkout_id=private','?utm_source=private%40example.test']) {
    const {context:w,tags}=visit({query,consent:'granted'});
    w.bnLoadAnalytics();
    assert.equal(tags.length,0);
  }
});

test('only a canonical path and referring origin can enter configuration',()=>{
  const {context:w,tags}=visit({query:'?utm_source=newsletter',consent:'granted'});
  assert.equal(tags.length,1);
  const cfg=w.dataLayer.find(t=>t[0]==='config')[2];
  assert.equal(cfg.page_location,'https://buyernova.com/contact');
  assert.equal(cfg.page_referrer,'https://perplexity.ai/');
});
