// Inlined at the end of the body, after the banner and privacy controls.
(function () {
  'use strict';
  const byId = id => document.getElementById(id);
  const banner = byId('bnCookieBanner');
  const status = byId('bnAnalyticsStatus');
  const allow = byId('bnAllowStatistics');
  const stop = byId('bnStopStatistics');
  const zh = document.documentElement.lang.startsWith('zh');
  const messages = zh ? {
    granted:'已允许访问统计。',
    denied:'已关闭访问统计。文档、工具和下载仍可使用。',
    gpc:'浏览器启用了全局隐私控制信号（GPC），访问统计已关闭。',
    ask:'尚未选择。访问统计默认关闭。',
    blocked:'浏览器无法保存选择。本页已关闭统计。请在浏览器设置中清除本站数据以撤回旧选择。',
    off:'本站未启用访问统计。'
  } : {
    granted:'Analytics allowed.',
    denied:'Analytics off. Docs, tools and downloads are still available.',
    gpc:'Global Privacy Control (GPC) is enabled in your browser. Analytics is off.',
    ask:'No preference yet. Analytics is off by default.',
    blocked:'Your browser could not save the choice. Analytics is off on this page. Clear site data in your browser to remove an older choice.',
    off:'Analytics is unavailable on this site.'
  };
  window.bnRenderChoice = function () {
    const state = window.bnAnalyticsStatus?.() || 'off';
    if (banner) banner.style.display = !status && state === 'ask' ? 'block' : 'none';
    if (status) status.textContent = messages[state];
    if (allow) allow.disabled = ['off','gpc','granted'].includes(state);
    if (stop) stop.disabled = ['off','denied'].includes(state);
  };
  function bind(button, value) {
    button?.addEventListener('click', () => {
      window.bnSetAnalytics?.(value);
      if (status) status.focus({preventScroll:true});
    });
  }
  bind(allow,true);
  bind(stop,false);
  bind(byId('bnCookieAccept'),true);
  bind(byId('bnCookieReject'),false);
  window.bnRenderChoice();
})();
