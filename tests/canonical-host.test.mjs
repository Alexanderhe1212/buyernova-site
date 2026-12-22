import test from 'node:test';
import assert from 'node:assert/strict';
import { canonicalRedirect } from '../lib/canonical-host.js';

test('www and pages.dev alias redirect to apex with path and query', () => {
  assert.equal(canonicalRedirect('https://www.buyernova.com/pricing?plan=pro'), 'https://buyernova.com/pricing?plan=pro');
  assert.equal(canonicalRedirect('http://WWW.buyernova.com/'), 'https://buyernova.com/');
  assert.equal(canonicalRedirect('https://buyernova.pages.dev/zh/docs'), 'https://buyernova.com/zh/docs');
});

test('apex, preview deployments and API calls on apex are untouched', () => {
  assert.equal(canonicalRedirect('https://buyernova.com/api/checkout'), null);
  assert.equal(canonicalRedirect('https://4c90b26a.buyernova.pages.dev/'), null);
});

import {readFileSync} from 'node:fs';
import {onRequest} from '../functions/_middleware.js';

test('sitemap paths, extension and directory aliases converge in a single request', async () => {
  const sitemap=readFileSync(new URL('../dist/sitemap.xml',import.meta.url),'utf8');
  const routes=Array.from(sitemap.matchAll(/<loc>https:\/\/buyernova\.com(\/[^<]*)<\/loc>/g),m=>m[1]);
  assert.ok(routes.length>100);
  const suffix='?plan=team&from=site%20A&ref=1&ref=2';
  for(const route of routes){
    const page='https://buyernova.com'+route+suffix;
    assert.equal(canonicalRedirect(page),null);
    for(const host of ['buyernova.com','www.buyernova.com','buyernova.pages.dev']){
      const aliases=route==='/'?['/index.html']: [route+'/', route+'.html', route+'/index.html'];
      for(const alias of aliases){
        const url='https://'+host+alias+suffix;
        assert.equal(canonicalRedirect(url),page,url);
        const response=await onRequest({request:new Request(url,{method:'HEAD'}),next:()=>null});
        assert.equal(response.status,301);
        assert.equal(response.headers.get('location'),page);
        assert.equal(canonicalRedirect(response.headers.get('location')),null);
      }
    }
  }
});

test('read aliases exclude private pages, unknown paths, API calls, preflights and preview hosts', async()=>{
  const skip=['/api/checkout/','/api/checkout.html','/api/activate/','/api/checkout/status/',
    '/assets/','/not-a-route/','/pricing//','/zh/nothing.html','/index/','/foo/','/success/','/zh/success/',
    '/.well-known/search/','/pricing%2F','/docs/%2f/'];
  for(const x of skip) assert.equal(canonicalRedirect('https://buyernova.com'+x),null,x);
  for(const host of ['localhost:8790','fake.example','a99.buyernova.pages.dev']){
    assert.equal(canonicalRedirect('https://'+host+'/pricing/'),null);
  }
  for(const method of ['POST','PUT','PATCH','DELETE','OPTIONS']){
    assert.equal(await onRequest({request:new Request('https://buyernova.com/zh/pricing/',{method}),next:()=>17}),17);
  }
});
