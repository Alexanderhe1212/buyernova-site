// Parse the written USD amount without passing through binary floating point.
// Unit components use ten-thousandths. Fixed fees and all results use cents.
function decimal(raw, digits) {
  if (typeof raw !== 'string') return null;
  const text = raw.trim();
  const valid = digits === 2
    ? /^(?:(?:0|[1-9]\d{0,5})(?:\.\d{1,2})?|\.\d{1,2})$/
    : /^(?:(?:0|[1-9]\d{0,4})(?:\.\d{1,4})?|\.\d{1,4})$/;
  if (!valid.test(text)) return null;
  const [whole, part=''] = text.split('.');
  return BigInt((whole || '0') + part.padEnd(digits,'0'));
}

export function compare(row) {
  if (typeof row?.units !== 'string' || !/^(?:[1-9]\d{0,5}|1000000)$/.test(row.units.trim())) {
    return {error:'units'};
  }
  const units = BigInt(row.units.trim());
  const first=[], repeat=[];
  for (const side of ['A','B']) {
    const price = decimal(row['price'+side],4);
    if (price===null || price===0n) return {error:'price'+side};
    const extra = decimal(row['extra'+side],4);
    if (extra===null) return {error:'extra'+side};
    const fee = decimal(row['fee'+side],2);
    if (fee===null) return {error:'fee'+side};
    const waived = row['waive'+side];
    if (typeof waived!=='boolean') return {error:'waive'+side};
    const subtotal = ((price+extra)*units+50n)/100n;
    first.push(subtotal+fee);
    repeat.push(waived ? subtotal : subtotal+fee);
  }
  for (const pair of [first, repeat]) pair.push(pair[0]-pair[1]);
  return {first,repeat};
}

export function usd(cents) {
  const x = cents<0n ? -cents : cents;
  const whole = (x/100n).toString().replace(/\B(?=(\d{3})+(?!\d))/g,',');
  return (cents<0n ? '-$' : '$') + whole + '.' + String(x%100n).padStart(2,'0');
}

function bind(root) {
  const zh = root.lang === 'zh-CN';
  const fields = [...root.querySelectorAll('[data-amount]')];
  const summary = root.querySelector('[data-summary]');
  const notice = root.querySelector('[data-note]');
  const col = (item) => root.querySelector('[data-value="'+item+'"]');
  const read = f=>f.type==='checkbox' ? f.checked : f.value;
  const defaults=fields.map(f=>f.type==='checkbox' ? f.defaultChecked : f.defaultValue);
  function difference(delta) {
    if (!delta) return zh ? '相同' : 'Equal';
    const who = delta>0n ? 'B' : 'A';
    const amount = usd(delta>0n ? delta : -delta);
    return zh ? who+' 少 '+amount : who+' saves '+amount;
  }
  function update() {
    const data = Object.fromEntries(fields.map(f=>[f.dataset.amount,read(f)]));
    const result = compare(data);
    for (const f of fields) f.removeAttribute('aria-invalid');
    if (result.error) {
      summary.hidden=true;
      for (const el of summary.querySelectorAll('[data-value]')) el.textContent='—';
      const bad=fields.find(f=>f.dataset.amount===result.error);
      bad.setAttribute('aria-invalid','true');
      notice.classList.add('qc-warning');
      notice.textContent=bad.dataset.issue;
      return;
    }
    notice.classList.remove('qc-warning');
    for (const k of ['first','repeat']) {
      const [a,b,delta] = result[k];
      col(k+'A').textContent=usd(a);
      col(k+'B').textContent=usd(b);
      col(k+'Gap').textContent=difference(delta);
    }
    summary.hidden=false;
    const [a,b] = result.first.map((x,i)=>x+result.repeat[i]);
    notice.textContent=(zh?'首单加一次复单 · A ':'First run plus one repeat · A ')+usd(a)+' · B '+usd(b)+' · '+difference(a-b);
  }
  root.addEventListener('input',update);
  root.querySelector('[data-reset]').addEventListener('click',()=>{
    fields.forEach((f,i)=>{
      if (f.type==='checkbox') f.checked=defaults[i];
      else f.value=defaults[i];
    });
    update();
  });
  window.addEventListener('pageshow', update);
  update();
  root.hidden=false;
}
if (typeof document !== 'undefined') {
  const root=document.querySelector('[data-quote-compare]');
  if (root) bind(root);
}
