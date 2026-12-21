// Inlined by the page generator. Never replay actions that preceded consent.
(function (id, clarityId, pagePath) {
  'use strict';
  const key = 'bn_cookie_consent_v1';
  const touch = 'bn_first_touch';
  let loaded = false;
  const permitted = () => {
    try { return !navigator.globalPrivacyControl && localStorage.getItem(key) === 'granted'; }
    catch { return false; }
  };
  const query = new URLSearchParams(location.search);
  const publicPage = !location.pathname.includes('/success') && location.pathname === pagePath &&
    (!location.hash || /^#[a-z][a-z0-9_-]{0,60}$/i.test(location.hash)) &&
    Array.from(query).every(([k, v]) => (
      (/^utm_(source|medium|campaign|content|term)$/.test(k) && /^[a-z0-9._-]{1,64}$/i.test(v)) ||
      (k === 'plan' && /^(trial|pro|monthly|team)$/.test(v))
    ));
  if (!permitted()) {
    try { localStorage.removeItem(touch); } catch {}
  }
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
      window.gtag('js',new Date());
      window.gtag('config',id,{
        page_location:location.origin + pagePath,
        page_referrer:referrer, allow_google_signals:false, allow_ad_personalization_signals:false
      });
      include('https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id));
    }
    if (clarityId) {
      window.clarity = window.clarity || function () {
        (window.clarity.q = window.clarity.q || []).push(arguments);
      };
      include('https://www.clarity.ms/tag/' + encodeURIComponent(clarityId));
    }
  };
  window.bnLoadAnalytics();
})(__PUBLIC_ANALYTICS_CONFIG__);
