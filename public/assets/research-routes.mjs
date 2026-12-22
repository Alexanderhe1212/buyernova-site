const root = document.querySelector('[data-routes]');
if (root) {
  const zh = document.documentElement.lang.startsWith('zh');
  const controls = root.querySelector('.rs-switch');
  const count = controls.querySelector('.rs-count');
  const filters = Array.from(controls.querySelectorAll('button[data-kind-choice]'));
  const guides = Array.from(root.querySelectorAll('[data-kind]'));
  function filter(group) {
    let visible = 0;
    for (const guide of guides) {
      guide.hidden = group !== 'all' && group !== guide.dataset.kind;
      if (!guide.hidden) visible++;
    }
    for (const button of filters) {
      button.setAttribute('aria-pressed', String(button.dataset.kindChoice === group));
    }
    count.textContent = zh ? `显示 ${visible} 个场景` : `${visible} guides`;
  }
  for (const button of filters) button.addEventListener('click', () => filter(button.dataset.kindChoice));
  filter('all');
  controls.hidden = false;
}

const print = document.querySelector('[data-print-guide]');
if (print && typeof window.print === 'function') {
  print.addEventListener('click', () => window.print());
  print.hidden = false;
}
