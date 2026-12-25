// Inlined by the page generator. Never replay actions that preceded consent.
(function (id, pagePath) {
  'use strict';
  const key = 'bn_cookie_consent_v1';
  const touch = 'bn_first_touch';
  let loaded = false;
  let configured = false;
  let blocked = false;
  window.bnAnalyticsStatus = function () {
    if (navigator.globalPrivacyControl) return 'gpc';
    if (blocked) return 'blocked';
    try {
      const value = localStorage.getItem(key);
      return value === 'granted' || value === 'denied' ? value : 'ask';
    } catch { return 'blocked'; }
  };
  const permitted = () => window.bnAnalyticsStatus() === 'granted';
  const query = new URLSearchParams(location.search);
  const publicPage = !location.pathname.includes('/success') && location.pathname === pagePath &&
    (!location.hash || /^#[a-z][a-z0-9_-]{0,60}$/i.test(location.hash)) &&
    Array.from(query).every(([k, v]) => (
      (/^utm_(source|medium|campaign|content|term)$/.test(k) && /^[a-z0-9._-]{1,64}$/i.test(v)) ||
      (k === 'plan' && /^(trial|pro|monthly|team)$/.test(v))
    ));
  window.bnAttribution = () => {
    try { return permitted() && loaded ? localStorage.getItem(touch) || '' : ''; }
    catch { return ''; }
  };
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () {
    if (arguments[0] !== 'consent' && (!loaded || !permitted())) return;
    window.dataLayer.push(arguments);
  };
  window.gtag('consent','default',{
    analytics_storage:'denied', ad_storage:'denied', ad_user_data:'denied', ad_personalization:'denied'
  });
  if (id) window['ga-disable-' + id] = true;
  function include(src) {
    const script = document.createElement('script');
    script.referrerPolicy = 'origin';
    script.async = true;
    script.src = src;
    document.head.appendChild(script);
  }
  window.bnLoadAnalytics = function () {
    if (loaded || !publicPage || !permitted()) return;
    loaded = true;
    let referrer = '';
    try {
      const ref = new URL(document.referrer);
      if (/^https?:$/.test(ref.protocol)) referrer = ref.origin + '/';
    } catch {}
    try {
      if (!localStorage.getItem(touch)) {
        const src = query.get('utm_source') || '';
        const ai = /(^|[./])(chatgpt\.com|openai\.com|perplexity\.ai|claude\.ai|gemini\.google\.com|copilot\.microsoft\.com)\/?$/i;
        const cat = ai.test(src) || ai.test(referrer) ? 'ai_search' :
          src ? 'campaign' : referrer && referrer !== location.origin + '/' ? 'referral' : 'direct';
        localStorage.setItem(touch, JSON.stringify({cat,entry:pagePath}));
      }
    } catch {}
    if (id) {
      window['ga-disable-' + id] = false;
      window.gtag('consent','update',{analytics_storage:'granted'});
      if (configured) return;
      configured = true;
      window.gtag('js',new Date());
      let internal = false;
      try {
        if (/[?&]internal=1/.test(location.search)) localStorage.setItem('bn_internal','1');
        if (/[?&]internal=0/.test(location.search)) localStorage.removeItem('bn_internal');
        internal = localStorage.getItem('bn_internal') === '1' || navigator.webdriver === true || /HeadlessChrome|Lighthouse|PageSpeed/.test(navigator.userAgent);
      } catch {}
      window.gtag('config',id,Object.assign({
        page_location:location.origin + pagePath,
        page_referrer:referrer, allow_google_signals:false, allow_ad_personalization_signals:false
      }, internal ? {traffic_type:'internal'} : {}));
      include('https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id));
    }
  };
  function sync() {
    if (permitted()) {
      window.bnLoadAnalytics();
    } else {
      if (id) window['ga-disable-' + id] = true;
      const wasActive = loaded;
      loaded = false;
      try { localStorage.removeItem(touch); } catch {}
      if (wasActive && id) window.gtag('consent','update',{analytics_storage:'denied'});
    }
    window.bnRenderChoice?.();
  }
  window.bnSetAnalytics = function (allow) {
    if (typeof allow !== 'boolean' || (allow && navigator.globalPrivacyControl)) {
      sync();
      return false;
    }
    const value = allow ? 'granted' : 'denied';
    blocked = true;
    try {
      localStorage.setItem(key,value);
      blocked = localStorage.getItem(key) !== value;
    } catch {}
    if (blocked && !allow) {
      try { localStorage.removeItem(key); } catch {}
    }
    sync();
    return !blocked;
  };
  window.addEventListener('storage', event => {
    if (event.key === key || event.key === null) sync();
  });
  window.addEventListener('pageshow',sync);
  sync();
})(__PUBLIC_ANALYTICS_CONFIG__);
