(() => {
  const button = document.querySelector('[data-guide-copy]');
  if (!button) return;
  const text = document.getElementById('guide-copy-text');
  const message = document.getElementById('guide-copy-status');
  button.addEventListener('click', async () => {
    button.disabled = true;
    try {
      await navigator.clipboard.writeText(text.value);
      text.hidden = true;
      message.textContent = button.dataset.done;
    } catch {
      text.hidden = false;
      text.focus();
      text.select();
      message.textContent = button.dataset.manual;
    } finally {
      button.disabled = false;
    }
  });
})();
