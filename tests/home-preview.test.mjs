import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

// Run the actual preview event handlers with isolated controls. No DOM or network access.
const script = fs.readFileSync(new URL('../public/assets/app.js', import.meta.url), 'utf8');
const start = script.indexOf('  const pwTabs =');
const end = script.indexOf('  const productFilm =', start);
assert(start >= 0 && end > start);

function preview(isZh) {
  const controls = new Map();
  const fields = new Map();
  for (const [group, keys] of Object.entries({
    tab: ['discover', 'outreach', 'crm'], panel: ['discover', 'outreach', 'crm'],
    buyer: ['de', 'fr', 'nl'], week: ['1', '2', '3', '4'], incoterm: ['FOB', 'CIF', 'DDP'],
  })) {
    const attr = 'data-pw-' + group;
    controls.set('[' + attr + ']', keys.map(key => ({
      [attr]: key, classList: {toggle() {}}, focus() {},
      getAttribute(name) { return this[name]; },
      setAttribute(name, value) { this[name] = value; },
      addEventListener(name, callback) { this[name] = callback; },
    })));
  }
  const document = {
    querySelectorAll: sel => controls.get(sel),
    querySelector(sel) {
      if (!fields.has(sel)) fields.set(sel, {style: {}, setAttribute(name, value) { this[name] = value; }});
      return fields.get(sel);
    },
  };
  vm.runInNewContext(script.slice(start, end), {document, isZh, window: {}}, {timeout: 1000});
  return {
    all: group => document.querySelectorAll('[data-pw-' + group + ']'),
    field: (group, key) => document.querySelector('[data-pw-' + group + '="' + key + '"]'),
  };
}

for (const isZh of [true, false]) {
  const lang = isZh ? 'zh' : 'en';
  test(lang + ' previews always match the count, limit, width and accessible value', () => {
    const {all, field} = preview(isZh);
    for (const index of [0, 1, 2, 3, 0]) {
      const buttons = all('week');
      buttons[index].click();
      assert.equal(buttons.filter(b => b['aria-pressed'] === 'true').length, 1);
      const [sent, limit] = [[18, 30], [26, 40], [38, 50], [52, 60]][index];
      const pct = Math.round(sent * 100 / limit);
      assert.equal(field('ramp', 'bar-fill').style.width, pct + '%');
      assert.equal(field('ramp', 'bar-wrap')['aria-valuenow'], String(pct));
      const label = field('ramp', 'progress-label').textContent;
      assert(label.includes(sent + ' / ' + limit));
      assert(label.includes(pct + '%'));
      assert(!/18[-–]30/.test(label));
      assert(field('ramp', 'cap').textContent.includes(String(limit)));
    }
  });
  test(lang + ' sample domains and role evidence stay separate', () => {
    const {all, field} = preview(isZh);
    for (const button of all('buyer')) {
      button.click();
      const read = key => field('field', key).textContent;
      assert.match(read('domain'), /\.example$/);
      assert(read('email').endsWith('@' + read('domain')));
      assert.doesNotMatch(read('market') + read('fit') + read('mx'), /250 OK|Buying Page|法定采购|[0-9]+%/);
      assert.match(read('mx'), /待核|Unconfirmed/);
    }
  });
  test(lang + ' sample quotes keep the route and unit price tied to the chosen term', () => {
    const {all, field} = preview(isZh);
    for (const [index, button] of all('incoterm').entries()) {
      button.click();
      const term = button.getAttribute('data-pw-incoterm');
      assert(field('quote', 'title').textContent.includes(term));
      assert(field('quote', 'route').textContent.includes(term));
      assert(field('quote', 'price').textContent.includes(['$4.80', '$5.35', '$6.15'][index]));
    }
  });
}
