#!/usr/bin/env node
// One-command Creem setup for buyernova.com:  node scripts/creem-provision.mjs
//
// Asks for ONE Creem API key (hidden input; creem_test_... = test mode, otherwise live), then:
//   1. creates or updates the 4 one-time products (idempotent via external_id),
//   2. creates the webhook https://buyernova.com/api/creem/webhook (checkout.completed + refund.created) or updates the existing one,
//   3. stores API key, webhook secret, product IDs and test flag as Cloudflare Pages secrets,
//   4. redeploys and checks /api/checkout.
// No secret is printed, logged or written to disk. Safe to re-run.
import { spawnSync } from 'node:child_process';
import readline from 'node:readline';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PROJECT = 'buyernova';
const SITE = 'https://buyernova.com';
const WEBHOOK_URL = `${SITE}/api/creem/webhook`;
const WEBHOOK_EVENTS = ['checkout.completed', 'refund.created'];

// Prices must match data/pricing.json and lib/license.js PLANS.
const PRODUCTS = [
  { plan: 'trial', name: 'BuyerNova 24-Hour Pass', price: 900,
    description: 'One-time 24-hour license for one computer (bound to its machine code). No auto-renewal.' },
  { plan: 'monthly', name: 'BuyerNova 30-Day License', price: 2900,
    description: 'One-time 30-day license for one computer (bound to its machine code). No auto-renewal.' },
  { plan: 'pro', name: 'BuyerNova 1-Year License', price: 19900,
    description: 'One-time 1-year license for one computer, includes 2 machine transfers. No auto-renewal.' },
  { plan: 'team', name: 'BuyerNova Team License (5 computers, 1 year)', price: 49900,
    description: 'One-time 1-year license for up to 5 computers. No auto-renewal.' },
];

function askHidden(prompt) {
  return new Promise((resolve) => {
    const rl = readline.createInterface({ input: process.stdin, output: process.stdout, terminal: true });
    rl.stdoutMuted = false;
    rl._writeToOutput = (s) => { if (!rl.stdoutMuted) rl.output.write(s); };
    rl.question(prompt, (v) => { rl.close(); process.stdout.write('\n'); resolve(v.trim()); });
    rl.stdoutMuted = true;
  });
}

function fail(msg) {
  console.error(`\n✗ ${msg}`);
  process.exit(1);
}

async function api(base, key, method, p, body) {
  const res = await fetch(`${base}${p}`, {
    method,
    headers: { 'x-api-key': key, 'Content-Type': 'application/json', 'User-Agent': 'buyernova-setup/1.0' },
    body: body ? JSON.stringify(body) : undefined,
  });
  let data = {};
  try { data = await res.json(); } catch {}
  return { status: res.status, data };
}

function errText(r) {
  const d = r.data || {};
  return `HTTP ${r.status} ${d.code || ''} ${Array.isArray(d.message) ? d.message.join('; ') : d.message || d.error || ''}`.trim();
}

function putSecret(name, value) {
  const r = spawnSync('npx', ['wrangler', 'pages', 'secret', 'put', name, '--project-name', PROJECT],
    { cwd: ROOT, input: value, encoding: 'utf8' });
  if (r.status !== 0) fail(`写入 Cloudflare 失败：${name}\n${(r.stderr || '').slice(-400)}`);
  console.log(`  ✓ ${name}`);
}

function run(cmd, args) {
  const r = spawnSync(cmd, args, { cwd: ROOT, encoding: 'utf8' });
  if (r.status !== 0) fail(`${cmd} ${args.join(' ')} 失败\n${(r.stdout || '').slice(-600)}${(r.stderr || '').slice(-600)}`);
  return r.stdout;
}

const key = (process.env.CREEM_API_KEY_INPUT || (await askHidden('粘贴 Creem API Key（输入不会显示）: '))).replace(/\s+/g, '');
if (!/^creem_/.test(key)) fail('这不像 Creem API Key（应以 creem_ 开头）。');
const test = key.startsWith('creem_test_');
const base = test ? 'https://test-api.creem.io' : 'https://api.creem.io';
console.log(`模式：${test ? '测试模式（不会真实扣款）' : '正式模式（真实收款）'}`);

// 1. Products
console.log('\n1/4 创建或更新 4 个产品...');
const ids = {};
for (const p of PRODUCTS) {
  const r = await api(base, key, 'POST', '/v1/products', {
    external_id: `buyernova-${p.plan}`,
    name: p.name,
    description: p.description,
    price: p.price,
    currency: 'USD',
    billing_type: 'onetime',
    tax_category: 'saas',
  });
  if (r.status === 401) fail('API Key 无效，或测试/正式模式选错了。');
  if (r.status >= 300 || !r.data.id) fail(`创建产品 ${p.name} 失败：${errText(r)}`);
  ids[p.plan] = r.data.id;
  console.log(`  ✓ ${p.name}  $${p.price / 100}  ${r.data.id}  (${r.data.write_result?.action || r.data.write_result?.result || 'ok'})`);
}

// 2. Webhook
console.log('\n2/4 配置 Webhook...');
let whSecret = '';
const list = await api(base, key, 'GET', '/v1/webhooks?page_size=100');
if (list.status === 403) fail('这个 API Key 没有 webhooks 权限。请在 Creem 后台 Developers 里新建一个有 webhooks:write 权限的 Key（或全部权限）再运行。');
if (list.status >= 300) fail(`读取 Webhook 列表失败：${errText(list)}`);
const existing = (list.data.items || []).find((w) => w.url === WEBHOOK_URL);
if (existing) {
  const s = await api(base, key, 'GET', `/v1/webhooks/${existing.id}/secret`);
  if (s.status >= 300 || !s.data.secret) fail(`读取 Webhook 密钥失败：${errText(s)}`);
  whSecret = s.data.secret;
  const ev = existing.events || [];
  console.log(`  ✓ 已存在 ${existing.id}（状态 ${existing.status}，事件 ${ev.length ? ev.join(', ') : '全部'}）`);
  if (ev.length && WEBHOOK_EVENTS.some((e) => !ev.includes(e))) {
    const u = await api(base, key, 'PATCH', `/v1/webhooks/${existing.id}`, { events: WEBHOOK_EVENTS });
    if (u.status >= 300) fail(`更新 Webhook 事件失败：${errText(u)}`);
    console.log(`  ✓ 已补充订阅事件：${WEBHOOK_EVENTS.join(', ')}`);
  }
  if (existing.status && existing.status !== 'enabled' && existing.status !== 'active') {
    console.log('  ⚠ 这个 Webhook 不是启用状态，请在 Creem 后台启用它。');
  }
} else {
  const c = await api(base, key, 'POST', '/v1/webhooks', {
    url: WEBHOOK_URL,
    name: 'buyernova.com license delivery',
    events: WEBHOOK_EVENTS,
  });
  if (c.status >= 300 || !c.data.secret) fail(`创建 Webhook 失败：${errText(c)}`);
  whSecret = c.data.secret;
  console.log(`  ✓ 新建 ${c.data.id} → ${WEBHOOK_URL}`);
}

if (process.argv.includes('--no-cloudflare')) {
  console.log('\n--no-cloudflare：只验证 Creem 步骤，未写入 Cloudflare。');
  process.exit(0);
}

// 3. Cloudflare secrets
console.log('\n3/4 写入 Cloudflare Pages（buyernova）...');
putSecret('CREEM_API_KEY', key);
putSecret('CREEM_WEBHOOK_SECRET', whSecret);
putSecret('CREEM_PRODUCT_TRIAL', ids.trial);
putSecret('CREEM_PRODUCT_MONTHLY', ids.monthly);
putSecret('CREEM_PRODUCT_PRO', ids.pro);
putSecret('CREEM_PRODUCT_TEAM', ids.team);
if (test) {
  putSecret('CREEM_TEST_MODE', '1');
} else {
  spawnSync('npx', ['wrangler', 'pages', 'secret', 'delete', 'CREEM_TEST_MODE', '--project-name', PROJECT],
    { cwd: ROOT, input: 'y\n', encoding: 'utf8' });
  console.log('  ✓ CREEM_TEST_MODE 已删除（正式模式）');
}

// 4. Redeploy + check
console.log('\n4/4 重新部署（密钥在部署后生效）...');
run('python3', ['build.py']);
run('npx', ['wrangler', 'pages', 'deploy', 'dist', '--project-name', PROJECT, '--branch', 'main',
  '--commit-hash', run('git', ['rev-parse', '--short', 'HEAD']).trim(), '--commit-message', 'enable Creem checkout']);
let state = {};
for (let i = 0; i < 10; i++) {
  await new Promise((r) => setTimeout(r, 6000));
  try { state = await (await fetch(`${SITE}/api/checkout`, { cache: 'no-store' })).json(); } catch {}
  if (state.enabled) break;
}
console.log(`\n/api/checkout → ${JSON.stringify(state)}`);
if (!state.enabled) fail('部署后仍未开启，请把上面的输出发给 AI 排查。');
console.log(`\n✅ 在线收款已开启（${test ? '测试模式' : '正式模式'}）。打开 ${SITE}/activate 测试。`);
