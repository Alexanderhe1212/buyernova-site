/* BuyerNova — Golden 8 GPU Motion, Simulator, Pricing Switcher & Hardware Machine-Code Checkout */
(function () {
  const isZh = document.documentElement.lang.startsWith('zh');
  const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ── GOLDEN 8 KINETIC INTERACTIONS (Lightweight GPU-only, ~2.5KB) ── */
  const scrollBar = document.getElementById('bnScrollBar');
  const floatDock = document.getElementById('bnFloatDock');
  const hw3d = document.getElementById('bnHw3d');
  const chipL = document.getElementById('bnChipL');
  const chipR = document.getElementById('bnChipR');

  function onScroll() {
    const y = window.scrollY;
    const docH = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    if (scrollBar) scrollBar.style.width = Math.min(100, (y / docH) * 100) + '%';
    if (floatDock) floatDock.classList.toggle('show', y > 420);
    if (hw3d && !reducedMotion) {
      const rect = hw3d.getBoundingClientRect();
      const p = Math.max(0, Math.min(1, 1 - (rect.top - 110) / 520));
      hw3d.style.transform = `rotateX(${((1 - p) * 14).toFixed(2)}deg) scale(${(0.93 + p * 0.07).toFixed(3)})`;
      hw3d.style.setProperty('--sheen', `${(-100 + p * 200).toFixed(1)}%`);
      if (chipL) chipL.style.transform = `translateY(${((0.5 - p) * 48).toFixed(1)}px)`;
      if (chipR) chipR.style.transform = `translateY(${((p - 0.5) * 48).toFixed(1)}px)`;
    }
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  // Leave the full width available when comparing costs, reviewing a sample or filling out a tool.
  if (floatDock && 'IntersectionObserver' in window) {
    const visible = new Set();
    const observer = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) visible.add(entry.target);
        else visible.delete(entry.target);
      }
      floatDock.classList.toggle('dock-clearance', visible.size > 0);
    });
    document.querySelectorAll('#cost-estimate, #product-preview, #product-film, .dhc-shell, form[data-resource], .quote-compare, .guide-scroll, [data-guide-copy]')
      .forEach((el) => observer.observe(el));
  }

  /* Stage Screenshot Tabs */
  document.querySelectorAll('[data-stage-src]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const img = document.getElementById('bnHwImg');
      const label = document.getElementById('bnHwLabel');
      const src = btn.getAttribute('data-stage-src');
      const txt = btn.getAttribute('data-stage-label');
      document.querySelectorAll('[data-stage-src]').forEach((b) => b.classList.toggle('active', b === btn));
      if (img && src) {
        img.style.opacity = '0.25';
        setTimeout(() => {
          img.src = src;
          if (label && txt) label.textContent = txt;
          img.style.opacity = '1';
        }, 130);
      }
    });
  });

  /* Live Event Ticker */
  const liveTicker = document.getElementById('bnLiveTicker');
  if (liveTicker && !reducedMotion) {
    const events = isZh
      ? [
          '示例：🇩🇪 einkauf@kerzenhaus.example · MX 核验通过 → 已入本地 CRM',
          '示例：🛡 recht@shop.example · 法务信箱 → 已跳过',
          '示例：🇫🇷 achats@lavande.example · 官网公开的采购邮箱 → 法语草稿待审核',
          '🔒 vault.sqlite · 本地硬盘存储'
        ]
      : [
          'Example: 🇩🇪 einkauf@kerzenhaus.example · MX verified → added to local CRM',
          'Example: 🛡 recht@shop.example · legal inbox → skipped',
          'Example: 🇫🇷 achats@lavande.example · published buying inbox → draft awaiting review',
          '🔒 vault.sqlite · stored on your own disk'
        ];
    let evIdx = 0;
    setInterval(() => {
      evIdx = (evIdx + 1) % events.length;
      liveTicker.style.opacity = '0';
      liveTicker.style.transform = 'translateY(5px)';
      setTimeout(() => {
        liveTicker.textContent = events[evIdx];
        liveTicker.style.opacity = '1';
        liveTicker.style.transform = 'translateY(0)';
      }, 240);
    }, 3400);
  }

  /* Auto-Advancing 3-Step Workflow Theatre */
  const wfSteps = Array.from(document.querySelectorAll('[data-wf-idx]'));
  const wfImg = document.getElementById('bnWfImg');
  if (wfSteps.length && wfImg) {
    let wfIdx = 0;
    let wfTimer = null;
    function pickWf(idx) {
      wfIdx = idx % wfSteps.length;
      wfSteps.forEach((s, i) => {
        s.classList.remove('active');
        void s.offsetWidth;
        if (i === wfIdx) s.classList.add('active');
      });
      const nextSrc = wfSteps[wfIdx].getAttribute('data-wf-src');
      if (nextSrc) {
        wfImg.style.opacity = '0.25';
        wfImg.style.transform = 'scale(0.985)';
        setTimeout(() => {
          wfImg.src = nextSrc;
          wfImg.style.opacity = '1';
          wfImg.style.transform = 'scale(1)';
        }, 150);
      }
      if (!reducedMotion) {
        clearInterval(wfTimer);
        wfTimer = setInterval(() => pickWf(wfIdx + 1), 4500);
      }
    }
    wfSteps.forEach((s) => s.addEventListener('click', () => pickWf(parseInt(s.getAttribute('data-wf-idx'), 10) || 0)));
    if (!reducedMotion) wfTimer = setInterval(() => pickWf(wfIdx + 1), 4500);
  }

  /* Magnetic Hover & 3D Tilt Bento Cards */
  if (!reducedMotion && window.matchMedia && window.matchMedia('(hover: hover)').matches) {
    document.querySelectorAll('.magnetic').forEach((el) => {
      el.addEventListener('mousemove', (e) => {
        const r = el.getBoundingClientRect();
        el.style.transform = `translate(${((e.clientX - r.left - r.width / 2) * 0.18).toFixed(1)}px, ${((e.clientY - r.top - r.height / 2) * 0.18).toFixed(1)}px)`;
      });
      el.addEventListener('mouseleave', () => {
        el.style.transform = '';
      });
    });

    document.querySelectorAll('.tilt-card').forEach((card) => {
      card.addEventListener('mousemove', (e) => {
        const r = card.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width - 0.5;
        const y = (e.clientY - r.top) / r.height - 0.5;
        card.style.setProperty('--gx', `${e.clientX - r.left}px`);
        card.style.setProperty('--gy', `${e.clientY - r.top}px`);
        card.style.transform = `perspective(900px) rotateX(${(-y * 6).toFixed(2)}deg) rotateY(${(x * 6).toFixed(2)}deg) translateY(-3px)`;
      });
      card.addEventListener('mouseleave', () => {
        card.style.transform = '';
      });
    });
  }

  /* Scroll Reveal + Animated Counters */
  const revealEls = document.querySelectorAll('.reveal');
  if (revealEls.length) {
    if ('IntersectionObserver' in window && !reducedMotion) {
      const io = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (!entry.isIntersecting) return;
            entry.target.classList.add('in');
            entry.target.querySelectorAll('.count').forEach((c) => {
              if (c.dataset.done) return;
              c.dataset.done = '1';
              const target = parseInt(c.dataset.to, 10) || 0;
              const start = performance.now();
              function tick(now) {
                const t = Math.min(1, (now - start) / 850);
                c.textContent = String(Math.round(target * (1 - Math.pow(1 - t, 3))));
                if (t < 1) requestAnimationFrame(tick);
              }
              requestAnimationFrame(tick);
            });
          });
        },
        { threshold: 0.14 }
      );
      revealEls.forEach((el) => io.observe(el));
    } else {
      revealEls.forEach((el) => el.classList.add('in'));
      document.querySelectorAll('.count').forEach((c) => {
        c.textContent = c.dataset.to || c.textContent;
      });
    }
  }

  /* 1. Workbench Simulator Tabs & Live Minor-Language Fission Demo */
  document.querySelectorAll('[data-wb-tab]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.getAttribute('data-wb-tab');
      document.querySelectorAll('[data-wb-tab]').forEach((b) => b.classList.toggle('active', b === btn));
      document.querySelectorAll('[data-wb-panel]').forEach((p) => p.classList.toggle('active', p.getAttribute('data-wb-panel') === target));
    });
  });

  const FISSION_DATA = {
    perfume: {
      pills: [
        ['France [FR]', 'parfum eau de parfum marque boutique'],
        ['Germany [DE]', 'Parfüm Duft Manufaktur Shop'],
        ['Italy [IT]', 'profumo fragranza marchio artigianale'],
        ['Poland [PL]', 'perfumy zapachy marka hurtownia'],
        ['UAE [AR]', 'عطور علامة تجارية متجر']
      ],
      rows: [
        ['🇫🇷 France', 'Parfums Lavande (example)', 'lavande.example', 'achats@lavande.example (skipped sav@)', 'Fit 94 · Mentions Légales'],
        ['🇫🇷 France', 'Maison Verveine (example)', 'verveine.example', 'export@verveine.example', 'Fit 91 · Wholesale page'],
        ['🇩🇪 Germany', 'Kerzenhaus Nord (example)', 'kerzenhaus.example', 'einkauf@kerzenhaus.example (skipped kundenservice@)', 'Fit 90 · Impressum'],
        ['🇮🇹 Italy', 'Profumi Esempio (example)', 'profumi.example', 'acquisti@profumi.example', 'Fit 88 · Native IT']
      ]
    },
    hardware: {
      pills: [
        ['Germany [DE]', 'Werkzeuge Beschläge Großhandel'],
        ['Spain [ES]', 'ferretería herramientas mayorista'],
        ['Poland [PL]', 'narzędzia okucia hurtownia'],
        ['France [FR]', 'quincaillerie outillage grossiste'],
        ['Brazil [PT]', 'ferramentas ferragens atacado']
      ],
      rows: [
        ['🇩🇪 Germany', 'Beschlag Muster GmbH (example)', 'beschlag.example', 'einkauf@beschlag.example', 'Fit 93 · Impressum'],
        ['🇪🇸 Spain', 'Ferretería Ejemplo (example)', 'ferreteria.example', 'compras@ferreteria.example', 'Fit 90 · Contact page'],
        ['🇵🇱 Poland', 'Narzędzia Przykład (example)', 'narzedzia.example', 'zakupy@narzedzia.example (skipped bok@)', 'Fit 87 · Native PL']
      ]
    },
    lighting: {
      pills: [
        ['Italy [IT]', 'illuminazione lampade design marchio'],
        ['Germany [DE]', 'Beleuchtung Wohnlicht Marke Shop'],
        ['France [FR]', 'luminaires éclairage décoration'],
        ['Netherlands [NL]', 'verlichting designlampen groothandel']
      ],
      rows: [
        ['🇮🇹 Italy', 'Luce Esempio (example)', 'luce.example', 'acquisti@luce.example', 'Fit 92 · Native IT'],
        ['🇳🇱 Netherlands', 'Licht Voorbeeld BV (example)', 'licht.example', 'inkoop@licht.example (skipped klantenservice@)', 'Fit 89 · Native NL'],
        ['🇫🇷 France', 'Atelier Lumière (example)', 'lumiere.example', 'contact@lumiere.example', 'Fit 88 · Mentions Légales']
      ]
    }
  };

  const catSelect = document.getElementById('simCategory');
  const pillsBox = document.getElementById('simPills');
  const tbody = document.getElementById('simTableBody');
  function renderFissionSim() {
    if (!catSelect || !pillsBox || !tbody) return;
    const item = FISSION_DATA[catSelect.value] || FISSION_DATA.perfume;
    pillsBox.innerHTML = item.pills
      .map(([c, q]) => `<span class="pill">🌐 ${c} → <code>${q}</code></span>`)
      .join('');
    tbody.innerHTML = item.rows
      .map(
        ([country, brand, domain, mail, score]) =>
          `<tr><td>${country}</td><td><strong>${brand}</strong></td><td><code>${domain}</code></td><td>${mail}</td><td><span class="pill">${score}</span></td></tr>`
      )
      .join('');
  }
  if (catSelect) {
    catSelect.addEventListener('change', renderFissionSim);
    renderFissionSim();
  }

  /* 2. FAQ Category Filter Pills */
  document.querySelectorAll('.faq-tabs').forEach((filters) => {
    const items = filters.closest('section')?.querySelectorAll('[data-faq-item]');
    if (!items?.length) return;
    const buttons = filters.querySelectorAll('[data-faq-cat]');
    buttons.forEach((button) => button.addEventListener('click', () => {
      buttons.forEach((other) => {
        other.classList.toggle('active', other === button);
        other.setAttribute('aria-pressed', String(other === button));
      });
      const category = button.dataset.faqCat;
      items.forEach((item) => {
        item.hidden = category !== 'all' && item.dataset.faqItem !== category;
      });
    }));
    filters.hidden = false;
  });

  /* 3. Display order only. No client-side plan or billing-cycle substitution. */
  let curCurrency = isZh ? 'CNY' : 'USD';
  function syncPricingUI() {
    document.querySelectorAll('[data-currency]').forEach(b => {
      const selected = b.dataset.currency === curCurrency;
      b.classList.toggle('active', selected);
      b.setAttribute('aria-pressed', String(selected));
    });
    document.querySelectorAll('[data-offer] [data-price-el]').forEach(el => {
      const cny = curCurrency === 'CNY';
      el.querySelector('span').textContent = cny ? el.dataset.cny : el.dataset.usd;
      el.querySelector('small').textContent = cny ? el.dataset.usd : el.dataset.cny;
    });
    document.querySelectorAll('[data-price-controls]').forEach(el => el.hidden = false);
  }
  document.querySelectorAll('[data-currency]').forEach(b =>
    b.addEventListener('click', () => {
      curCurrency = b.dataset.currency;
      syncPricingUI();
      if (typeof renderPlanMatcher === 'function') renderPlanMatcher(activeScenario, { highlightCards: matcherInteracted });
    })
  );
  syncPricingUI();

  /* 3b. Interactive 3-Scenario Plan Matcher (/pricing & /zh/pricing) */
  const planMatcher = document.getElementById('planMatcher');
  let activeScenario = 'test';
  let matcherInteracted = false;
  let renderPlanMatcher = null;
  if (planMatcher) {
    const matcherBtns = Array.from(planMatcher.querySelectorAll('[data-scenario]'));
    const badgeEl = document.getElementById('planMatcherBadge');
    const reasonEl = document.getElementById('planMatcherReason');
    const primaryCta = document.getElementById('planMatcherPrimaryCta');
    const teamCta = document.getElementById('planMatcherTeamCta');
    const jumpLink = document.getElementById('planMatcherJumpLink');
    const priceCards = Array.from(document.querySelectorAll('.pricing-grid .price-card'));
    const pfx = isZh ? '/zh' : '';

    const SCENARIOS = {
      test: {
        plan: 'trial',
        cards: ['trial'],
        jump: '#trial',
        en: {
          badgeUsd: 'MATCHED: 24-HOUR LIVE SPRINT PASS · $9',
          badgeCny: 'MATCHED: 24-HOUR LIVE SPRINT PASS · ¥39',
          reasonUsd: 'Try your own product keywords. The pass allows up to 25 test sends, subject to account and mailbox limits and pauses. Upgrade to an annual plan within 48 hours and contact support for $9 credit.',
          reasonCny: 'Try your own product keywords. The pass allows up to 25 test sends, subject to account and mailbox limits and pauses. Upgrade to an annual plan within 48 hours and contact support for ¥39 credit.',
          ctaUsd: '⚡ Start 24-Hour Pass ($9) →',
          ctaCny: '⚡ Start 24-Hour Pass (¥39) →',
        },
        zh: {
          badgeUsd: '推荐方案：24 小时极速实战体验卡 · $9',
          badgeCny: '推荐方案：24 小时极速实战体验卡 · ¥39',
          reasonUsd: '用自己的产品词测试买家研究。按授权最多可试发 25 封，受账户额度、邮箱限制与暂停状态约束。48 小时内升级年卡可联系支持抵扣 $9。',
          reasonCny: '用自己的产品词测试买家研究。按授权最多可试发 25 封，受账户额度、邮箱限制与暂停状态约束。48 小时内升级年卡可联系支持抵扣 ¥39。',
          ctaUsd: '⚡ 开通 24h 体验卡（$9）→',
          ctaCny: '⚡ 开通 24h 体验卡（¥39）→',
        },
      },
      solo: {
        plan: 'monthly',
        cards: ['monthly'],
        jump: '#monthly',
        en: {
          badgeUsd: 'MATCHED: PRO 30-DAY PASS · $29 (ONE-TIME, NO AUTO-RENEWAL)',
          badgeCny: 'MATCHED: PRO 30-DAY PASS · ¥199 (ONE-TIME, NO AUTO-RENEWAL)',
          reasonUsd: 'For one exporter. Includes CSV/Excel export, a local SQLite CRM and per-mailbox bounce checks. Limits and pauses apply. Pay once, with no automatic renewal.',
          reasonCny: 'For one exporter. Includes CSV/Excel export, a local SQLite CRM and per-mailbox bounce checks. Limits and pauses apply. Pay once, with no automatic renewal.',
          ctaUsd: 'Activate 30-Day Pass ($29) →',
          ctaCny: 'Activate 30-Day Pass (¥199) →',
        },
        zh: {
          badgeUsd: '推荐方案：专业版 30 天月卡 · $29（一次性付款，无自动续费）',
          badgeCny: '推荐方案：专业版 30 天月卡 · ¥199（一次性付款，无自动续费）',
          reasonUsd: '个人按月使用，包含 CSV/Excel 导出、本机 SQLite 客户档案与按邮箱检查退信。一次性付款，实际发信量受邮箱限制与暂停状态约束。',
          reasonCny: '个人按月使用，包含 CSV/Excel 导出、本机 SQLite 客户档案与按邮箱检查退信。一次性付款，实际发信量受邮箱限制与暂停状态约束。',
          ctaUsd: '开通 30 天月卡（$29）→',
          ctaCny: '开通 30 天月卡（¥199）→',
        },
      },
      team: {
        plan: 'pro',
        cards: ['pro', 'team'],
        jump: '#pro',
        showTeamCta: true,
        en: {
          badgeUsd: 'MATCHED: PRO ANNUAL ($199/YR) OR 5-SEAT TEAM ($499/YR)',
          badgeCny: 'MATCHED: PRO ANNUAL (¥1,280/YR) OR 5-SEAT TEAM (¥2,980/YR)',
          reasonUsd: 'Pro Annual ($199/year) includes two device transfers each year. The five-seat Team plan ($499/year) offers separate local records on five devices and help with industry terms. Review each mailbox separately.',
          reasonCny: 'Pro Annual (¥1,280/year) includes two device transfers each year. The five-seat Team plan (¥2,980/year) offers separate local records on five devices and help with industry terms. Review each mailbox separately.',
          ctaUsd: '🔥 Activate Pro Annual ($199/yr) →',
          ctaCny: '🔥 Activate Pro Annual (¥1,280/yr) →',
          teamUsd: '🏢 Activate 5-Seat Team ($499/yr) →',
          teamCny: '🏢 Activate 5-Seat Team (¥2,980/yr) →',
        },
        zh: {
          badgeUsd: '推荐方案：专业年卡（$199/年）或 5 席团队版（$499/年）',
          badgeCny: '推荐方案：专业年卡（¥1,280/年）或 5 席团队版（¥2,980/年）',
          reasonUsd: '专业年卡（$199/年）含每年 2 次免费换机。5 席团队版（$499/年）支持 5 台电脑各自保存档案，并提供行业词库设置协助。每个邮箱需单独复核。',
          reasonCny: '专业年卡（¥1,280/年）含每年 2 次免费换机。5 席团队版（¥2,980/年）支持 5 台电脑各自保存档案，并提供行业词库设置协助。每个邮箱需单独复核。',
          ctaUsd: '🔥 开通专业年卡（$199/年）→',
          ctaCny: '🔥 开通专业年卡（¥1,280/年）→',
          teamUsd: '🏢 开通 5 席团队版（$499/年）→',
          teamCny: '🏢 开通 5 席团队版（¥2,980/年）→',
        },
      },
    };

    renderPlanMatcher = function (scenarioId, opts = {}) {
      const cfg = SCENARIOS[scenarioId] || SCENARIOS.test;
      activeScenario = scenarioId in SCENARIOS ? scenarioId : 'test';
      const copy = isZh ? cfg.zh : cfg.en;
      const isCny = curCurrency === 'CNY';

      matcherBtns.forEach((b) => {
        const isOn = b.getAttribute('data-scenario') === activeScenario;
        b.classList.toggle('active', isOn);
        b.setAttribute('aria-pressed', isOn ? 'true' : 'false');
        const scent = b.querySelector('.plan-matcher-scent');
        if (scent) {
          const nextScent = scent.getAttribute(isCny ? 'data-scent-cny' : 'data-scent-usd');
          if (nextScent) scent.textContent = nextScent;
        }
      });

      if (badgeEl) badgeEl.textContent = isCny ? copy.badgeCny : copy.badgeUsd;
      if (reasonEl) reasonEl.textContent = isCny ? copy.reasonCny : copy.reasonUsd;
      if (primaryCta) {
        primaryCta.textContent = isCny ? copy.ctaCny : copy.ctaUsd;
        primaryCta.setAttribute('data-direct-checkout', cfg.plan);
        primaryCta.setAttribute('href', `${pfx}/activate?plan=${encodeURIComponent(cfg.plan)}`);
      }
      if (teamCta) {
        teamCta.hidden = !cfg.showTeamCta;
        if (cfg.showTeamCta) {
          teamCta.textContent = isCny ? copy.teamCny : copy.teamUsd;
        }
      }
      if (jumpLink) {
        jumpLink.hidden = Boolean(cfg.showTeamCta);
        jumpLink.setAttribute('href', cfg.jump);
      }

      if (opts.highlightCards && priceCards.length) {
        priceCards.forEach((card) => {
          const matched = cfg.cards.includes(card.id);
          card.classList.toggle('scenario-match', matched);
          card.classList.toggle('scenario-dim', !matched);
        });
      }
    };

    matcherBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const scenarioId = btn.getAttribute('data-scenario') || 'test';
        matcherInteracted = true;
        renderPlanMatcher(scenarioId, { highlightCards: true });
        if (typeof window.gtag === 'function') {
          const cfg = SCENARIOS[scenarioId] || SCENARIOS.test;
          window.gtag('event', 'pricing_scenario_select', {
            scenario_id: scenarioId,
            recommended_plan: cfg.plan,
            page_lang: isZh ? 'zh' : 'en',
          });
        }
      });
    });
  }

  /* 4. Pre-select plan & auto-fill Machine Code from URL (?plan=trial&mid=BRM-XXXX-XXXX-XXXX) */
  const params = new URLSearchParams(window.location.search);
  const planParam = params.get('plan');
  const midParam = params.get('mid');
  const planSel = document.getElementById('orderPlan');
  const midInput = document.getElementById('machineCodeInput');
  const midStatus = document.getElementById('midStatusText');
  const orderForm = document.getElementById('licenseOrderForm');
  const intlPayBtn = document.getElementById('btnDirectIntlCheckout');

  if (planParam && planSel) {
    for (const opt of planSel.options) {
      if (opt.value === planParam) planSel.value = planParam;
    }
  }
  if (midParam && midInput) {
    midInput.value = midParam.trim().toUpperCase();
    const advMid = document.getElementById('advMidDetails');
    if (advMid) advMid.open = true;
  }

  function syncIntlPayButton() {
    if (!intlPayBtn || !planSel) return;
    const chosen = planSel.value;
    const url = intlPayBtn.getAttribute(`data-pay-${chosen}`) || '';
    if (url) {
      intlPayBtn.href = url;
      intlPayBtn.style.display = 'inline-flex';
    } else {
      intlPayBtn.style.display = 'none';
    }
  }
  if (planSel) {
    planSel.addEventListener('change', syncIntlPayButton);
    syncIntlPayButton();
  }

  /* 5. Hardware Machine-Code Live Validator (BRM-XXXX-XXXX-XXXX) */
  const MID_RE = /^BRM-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}$/;

  function normalizeMid(raw) {
    const clean = (raw || '').toUpperCase().replace(/[^0-9A-Z]/g, '');
    if (clean.startsWith('BRM') && clean.length === 15) {
      return `BRM-${clean.slice(3, 7)}-${clean.slice(7, 11)}-${clean.slice(11, 15)}`;
    }
    return (raw || '').trim().toUpperCase();
  }

  function checkMid() {
    if (!midInput || !midStatus) return true;
    const formatted = normalizeMid(midInput.value);
    if (formatted !== midInput.value && MID_RE.test(formatted)) {
      midInput.value = formatted;
    }
    if (!formatted) {
      midStatus.className = 'mid-status';
      midStatus.textContent = isZh
        ? '选填。留空时不指定电脑，订单确认后按页面提示使用 BNO 激活口令。'
        : 'Optional. Leave blank to choose your computer after order confirmation.';
      return true;
    }
    if (MID_RE.test(formatted)) {
      midStatus.className = 'mid-status ok';
      midStatus.textContent = isZh
        ? `设备号格式正确。请确认来自要使用的电脑，不指定电脑请清空此框。`
        : `Format accepted. Check that this is the intended computer or clear the field to choose later.`;
      return true;
    }
    midStatus.className = 'mid-status err';
    midStatus.textContent = isZh
      ? '⚠️ 设备号格式应为 BRM-XXXX-XXXX-XXXX，也可留空。'
      : '⚠️ Expected BRM-XXXX-XXXX-XXXX (or leave blank)';
    return false;
  }

  if (midInput) {
    midInput.addEventListener('input', checkMid);
    midInput.addEventListener('blur', checkMid);
    checkMid();
  }

  function savedTicket(response, receipt) {
    return response.ok && receipt?.ok===true && receipt.saved===true &&
      typeof receipt.id==='string' && /^BN-\d{8}-[A-Z0-9]{12,32}$/.test(receipt.id);
  }
  // Optional resources use their existing form event only after a saved ticket.
  document.querySelectorAll('form[data-resource]').forEach(form => {
    const formType = form.dataset.event;
    if (!formType) return;
    form.addEventListener('submit',async event=>{
      event.preventDefault();
      const submit=form.querySelector('button'), status=form.querySelector('[role=status]');
      if (submit.disabled || !form.reportValidity()) return;
      submit.disabled=true;
      const data = Object.fromEntries(new FormData(form));
      status.textContent=isZh?'正在保存申请…':'Saving your request…';
      try {
        const response = await fetch(form.action, {method:'POST',
          headers:{'Content-Type':'application/json', Accept:'application/json'}, body:JSON.stringify(data)});
        const receipt = await response.json();
        if (!savedTicket(response,receipt)) throw new Error('Missing receipt');
        status.textContent=(isZh?'申请已登记，请保留工单号 ':'Request saved. Your ticket ID is ')+receipt.id;
        form.reset();
        try { if (typeof window.gtag==='function') window.gtag('event','form_submit',{form_type:formType,page_lang:data.page_lang}); } catch {}
      } catch {
        status.textContent=isZh?'未能确认提交。请先联系支持团队核对。':'Receipt unconfirmed. Please check with support before trying again.';
      } finally {
        submit.disabled=false;
      }
    });
  });

  // A support request is not a checkout. Keep the visitor's draft on errors.
  const supportForm = document.getElementById('bnContactForm');
  if (supportForm) {
    const status = document.getElementById('bnContactMsg');
    const submit = supportForm.querySelector('[type=submit]');
    supportForm.addEventListener('submit', async event => {
      event.preventDefault();
      if (submit.disabled || !supportForm.reportValidity()) return;
      submit.disabled = true;
      const input = Object.fromEntries(new FormData(supportForm));
      try { input.first_touch_attribution = window.bnAttribution?.() || ''; } catch {}
      status.textContent = isZh ? '正在保存工单…' : 'Saving your request…';
      try {
        const response = await fetch(supportForm.action, {
          method: 'POST', body: JSON.stringify(input),
          headers: { 'Content-Type': 'application/json', Accept: 'application/json' }
        });
        const receipt = await response.json();
        if (!savedTicket(response,receipt)) throw new Error('Missing receipt');
        status.textContent = isZh
          ? '工单已保存，编号 ' + receipt.id + '。请保留编号，方便查询。'
          : 'Request saved. Keep ticket ' + receipt.id + ' for reference.';
        supportForm.reset();
        try { if (typeof window.gtag === 'function') window.gtag('event', 'generate_lead', { form_id: 'contact', page_lang: isZh ? 'zh' : 'en' }); } catch {}
      } catch {
        status.textContent = isZh
          ? '未能确认保存，表单内容已保留。请通过下方支持邮箱核对，避免重复提交。'
          : 'We could not confirm receipt. Your text is still here. Check with support below before resubmitting.';
      } finally {
        submit.disabled = false;
      }
    });
  }

  /* 6. Online checkout (Creem): 1-click pay-first anywhere on site or on /activate */
  async function launchDirectCheckout(planId, triggerEl, opts = {}) {
    // A link may prefill the visible field. Only its submitted value can bind an order.
    const cleanMid = typeof opts.mid==='string' ? normalizeMid(opts.mid) : '';
    const origHtml = triggerEl ? triggerEl.innerHTML : '';
    if (triggerEl) {
      triggerEl.style.pointerEvents = 'none';
      triggerEl.style.opacity = '0.75';
      triggerEl.textContent = isZh ? '⏳ 正在跳转安全收银台…' : '⏳ Opening secure checkout…';
    }
    try {
      const r = await fetch('/api/checkout', {
        method: 'POST', referrerPolicy: 'no-referrer',
        signal: globalThis.AbortSignal?.timeout?.(20000),
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({
          plan: planId,
          mid: MID_RE.test(cleanMid) ? cleanMid : '',
          email: opts.email || '',
          company: opts.company || '',
          lang: isZh ? 'zh' : 'en',
        }),
      });
      const d = await r.json();
      if (!r.ok || d?.ok!==true || typeof d.checkout_url!=='string' || !d.checkout_url.startsWith('https://')) {
        throw new Error('checkout failed');
      }
      window.location.href = d.checkout_url;
      return true;
    } catch (err) {
      if (triggerEl) {
        triggerEl.style.pointerEvents = '';
        triggerEl.style.opacity = '';
        triggerEl.innerHTML = origHtml;
      }
      if (opts.onError) opts.onError(err);
      return false;
    }
  }

  document.querySelectorAll('[data-direct-checkout]').forEach((btn) => {
    btn.addEventListener('click', async (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      if (checkoutBusy) return;
      checkoutBusy = true;
      let planId = btn.getAttribute('data-direct-checkout') || 'pro';
      try {
        const hrefPlan = new URL(btn.getAttribute('href') || '', window.location.origin).searchParams.get('plan');
        if (hrefPlan) planId = hrefPlan;
      } catch {}
      const fallbackHref = `${isZh ? '/zh' : ''}/activate?plan=${encodeURIComponent(planId)}`;
      const ok = await launchDirectCheckout(planId, btn);
      if (!ok) {
        checkoutBusy = false;
        window.location.href = fallbackHref;
      }
    });
  });

  const onlineBtn = document.getElementById('btnOnlineCheckout');
  const onlineMsg = document.getElementById('onlineCheckoutMsg');
  let onlinePlans = null;
  let checkoutBusy = false;
  // A restored checkout page must not keep disabled fields or a previous receipt.
  window.addEventListener('pageshow', e => {
    if (e.persisted && (checkoutBusy || document.getElementById('orderSuccess'))) window.location.reload();
  });
  function syncOnlineBtn() {
    if (!onlineBtn || !planSel) return;
    const detail = document.getElementById('orderPlanDetail');
    if (detail) detail.textContent = planSel.selectedOptions[0]?.dataset.detail || '';
    const enabled = onlinePlans?.includes(planSel.value) === true;
    onlineBtn.disabled = checkoutBusy || !enabled;
    if (!onlineMsg || checkoutBusy) return;
    onlineMsg.className = 'mid-status';
    if (onlinePlans === null) onlineMsg.textContent=isZh?'正在核对可用套餐…':'Checking available plans…';
    else if (!enabled) onlineMsg.textContent=isZh?'该套餐的在线结账暂不可用，请联系支持团队。':'Online checkout is unavailable for this plan. Please contact support.';
    else onlineMsg.textContent='';
  }
  if (onlineBtn && planSel && orderForm) {
    const orderInputs = orderForm.querySelectorAll('input, select');
    syncOnlineBtn();
    fetch('/api/checkout', { headers: { Accept: 'application/json' },cache:'no-store' })
      .then(r => r.ok ? r.json() : null)
      .then(d => { onlinePlans = d?.enabled && Array.isArray(d.plans) ? d.plans : []; })
      .catch(() => { onlinePlans = []; })
      .finally(syncOnlineBtn);
    planSel.addEventListener('change', syncOnlineBtn);
    orderForm.addEventListener('submit', async event => {
      event.preventDefault();
      if (checkoutBusy || !onlinePlans?.includes(planSel.value) || !orderForm.reportValidity()) return;
      if (!checkMid()) {
        const advMid = document.getElementById('advMidDetails');
        if (advMid) advMid.open = true;
        if (midInput) midInput.focus();
        return;
      }
      checkoutBusy = true;
      orderInputs.forEach(el=>{ el.disabled=true; });
      onlineBtn.disabled = true;
      if (onlineMsg) {
        onlineMsg.className = 'mid-status';
        onlineMsg.textContent = isZh ? '正在打开安全支付页面…' : 'Opening secure checkout…';
      }
      const ok = await launchDirectCheckout(planSel.value, onlineBtn, {
        mid: midInput ? midInput.value.trim() : '',
        email: (document.getElementById('orderEmail') || {}).value || '',
        company: (document.getElementById('orderCompany') || {}).value || '',
        onError: () => {
          if (onlineMsg) {
            onlineMsg.className = 'mid-status err';
            onlineMsg.textContent = isZh ? '收银台未打开。已付款请先联系支持，避免重复支付。' : 'Checkout could not open. If already charged, contact support before trying again.';
          }

        },
      });
      if (!ok) {
        orderInputs.forEach(el=>{ el.disabled=false; });
        checkoutBusy = onlineBtn.disabled = false;
      }
    });
  }

  /* 7. Payment success page: poll for the auto-issued BNO activation pass (and optional BRK1 code) */
  const successBox = document.getElementById('orderSuccess');
  if (successBox) {
    const statusEl = document.getElementById('orderStatusText');
    const codeBox = document.getElementById('orderCodeBox');
    const passWrap = document.getElementById('orderPassWrap');
    const passEl = document.getElementById('orderPassCode');
    const copyPass = document.getElementById('btnCopyPassCode');
    const legacyWrap = document.getElementById('orderLegacyCodeWrap');
    const steps = document.getElementById('orderPassSteps');
    const codeEl = document.getElementById('orderCode');
    const copyCode = document.getElementById('btnCopyCode');
    let tries = 0;
    const poll = async () => {
      tries += 1;
      try {
        const r = await fetch('/api/order', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          referrerPolicy:'no-referrer', cache:'no-store', signal:globalThis.AbortSignal?.timeout?.(10000),
          body: JSON.stringify({ query: window.location.search })
        });
        const d = await r.json();
        const confirmed=r.ok && d?.ok===true;
        const pass=typeof d?.pass_code==='string'?d.pass_code.trim():'';
        const code=typeof d?.code==='string'?d.code.trim():'';
        if (confirmed && (d.status==='ready' || d.status==='issued') && (pass || code)) {
          if (passEl) passEl.value=pass;
          if (passWrap) passWrap.style.display=pass?'block':'none';
          if (steps) steps.hidden=!pass;
          if (codeEl) codeEl.value=code;
          if (legacyWrap) {
            legacyWrap.style.display=code?'block':'none';
            legacyWrap.open=Boolean(code&&!pass);
          }
          statusEl.className='mid-status ok';
          statusEl.textContent=pass
            ? (isZh?'已取得 BNO 激活口令，请在指定电脑上核对并激活。':'Your BNO pass is ready. Check the intended computer before activation.')
            : (isZh?'已取得离线 BRK1 证书，请核对绑定的电脑。':'Your offline BRK1 certificate is ready. Check the bound computer.');
          codeBox.style.display='block';
          return;
        }
        if (confirmed && d.status === 'refunded') {
          statusEl.className = 'mid-status err';
          statusEl.textContent = isZh ? '这笔订单已退款，激活口令已停用。' : 'This order was refunded and its pass is no longer valid.';
          return;
        }
        if (confirmed && d.status === 'manual') {
          statusEl.className = 'mid-status err';
          statusEl.textContent = isZh ? '订单需要人工核对，请联系支持团队，暂勿重复付款。' : 'Contact support for an order review. Please avoid duplicate payment.';
          return;
        }
        if (!confirmed) {
          statusEl.className = 'mid-status err';
          statusEl.textContent = isZh ? '暂时无法核实订单。请核对付款凭证，暂勿重复付款。' : 'Order unconfirmed. Check your receipt before making another payment.';
          return;
        }
      } catch {
        statusEl.textContent = isZh ? '暂时无法连接，正在重试。请勿重复付款。' : 'Retrying after a connection problem. Please avoid duplicate payment.';
      }
      if (tries < 40) setTimeout(poll, 3000);
      else {
        statusEl.className = 'mid-status err';
        statusEl.textContent = isZh ? '仍无法确认授权，请使用付款凭证联系支持团队，暂勿重复付款。' : 'Activation is unconfirmed. Contact support with your receipt before paying again.';
      }
    };
    poll();
    function setupReceiptCopy(button,field) {
      if (!button || !field) return;
      button.addEventListener('click', async () => {
        if (!field.value) return;
        const msg=document.getElementById('orderCopyStatus');
        try {
          await navigator.clipboard.writeText(field.value);
          if (msg) msg.textContent=isZh?'已复制，请妥善保存。':'Copied. Keep this private.';
        } catch {
          field.focus();
          field.select();
          if (msg) msg.textContent=isZh?'已选中文本，请使用系统复制功能。':'Text selected. Use your device to copy it manually.';
        }
      });
    }
    setupReceiptCopy(copyPass,passEl);
    setupReceiptCopy(copyCode,codeEl);
  }

  /* 8. GA4 conversion funnel tracking (never blocks user actions) */
  const track = (name, params = {}) => {
    try {
      if (typeof window.gtag === 'function') {
        window.gtag('event', name, { page_path: window.location.pathname, ...params });
      }
    } catch {}
  };
  document.addEventListener('click', (e) => {
    const a = e.target && e.target.closest ? e.target.closest('a,button') : null;
    if (!a) return;
    const href = (a.getAttribute('href') || '').trim();
    if (/\.(?:dmg|zip)(?:$|[?#])/i.test(href)) {
      const platform = /dmg|mac/i.test(href) ? 'macos' : /win|zip/i.test(href) ? 'windows' : 'other';
      track('download_click', { platform });
    } else if (/wa\.me|api\.whatsapp\.com/i.test(href)) {
      track('whatsapp_click');
    } else if (/^mailto:/i.test(href)) {
      track('email_click');
    } else if (a.dataset && a.dataset.checkoutPlan) {
      track('checkout_start', { plan: a.dataset.checkoutPlan });
    }
  });

  /* 9. Domain Email Health Checker & Safe Ramp-Up Calculator (/tools/domain-health-checker) */
  const dhcRoot = document.getElementById('bnDomainChecker');
  if (dhcRoot) {
    const isZh = dhcRoot.dataset.zh === '1';
    const form = document.getElementById('dhcForm');
    const input = document.getElementById('dhcInput');
    const submitBtn = document.getElementById('dhcSubmit');
    const statusBox = document.getElementById('dhcStatus');
    const resultsBox = document.getElementById('dhcResults');
    const scoreRing = document.getElementById('dhcScoreRing');
    const scoreTitle = document.getElementById('dhcScoreTitle');
    const scoreSub = document.getElementById('dhcScoreSub');
    const cardsGrid = document.getElementById('dhcCards');
    const copyReportBtn = document.getElementById('dhcCopyReport');
    const copyLabel = copyReportBtn?.textContent;
    let lastReportText = '', currentLookup = 0, pending = null, restoreLabel;
    function renderDomainResultCta(state) {
      let slot = resultsBox.querySelector('[data-bn-result-cta]');
      if (!state) {
        if (slot) slot.remove();
        return;
      }
      const isRed = state === 'red';
      if (!slot) {
        slot = document.createElement('aside');
        slot.setAttribute('data-bn-result-cta', 'domain_health_checker');
        slot.setAttribute('aria-live', 'polite');
        resultsBox.appendChild(slot);
      }
      slot.className = 'bn-result-cta ' + (isRed ? 'is-red' : 'is-green');
      slot.setAttribute('data-result-state', isRed ? 'red' : 'green');
      slot.replaceChildren();

      const main = document.createElement('div');
      main.className = 'bn-result-cta-main';
      const head = document.createElement('div');
      head.className = 'bn-result-cta-head';
      const dot = document.createElement('span');
      dot.className = 'bn-result-cta-dot';
      dot.setAttribute('aria-hidden', 'true');
      const badge = document.createElement('span');
      badge.className = 'bn-result-cta-badge';
      badge.textContent = isRed ? (isZh ? '域名风险' : 'DOMAIN RISK') : (isZh ? '检测通过' : 'DOMAIN PASSED');
      const title = document.createElement('strong');
      title.className = 'bn-result-cta-title';
      title.textContent = isRed
        ? (isZh ? '检测到该域名存在投递或退信风险' : 'Detected deliverability or bounce risk on this domain')
        : (isZh ? '域名体检通过' : 'Domain check passed');
      head.append(dot, badge, title);

      const body = document.createElement('p');
      body.className = 'bn-result-cta-body';
      body.textContent = isRed
        ? (isZh
            ? '检测到该域名存在投递或退信风险。发信前在 macOS/Windows 本机批量核验 1,000+ 买家域名。'
            : 'Detected deliverability/bounce risk on this domain. Verify 1,000+ buyer domains locally on macOS/Windows before sending.')
        : (isZh
            ? '域名检测通过。需要批量核验 1,000+ 海外买家域名且不付云端席位租金？在 BuyerNova 本机运行批量核验。'
            : 'Domain check passed. Need to verify 1,000+ overseas buyer domains without per-seat SaaS rent? Run local batch verification in BuyerNova.');
      main.append(head, body);

      const actions = document.createElement('div');
      actions.className = 'bn-result-cta-actions';
      const link = document.createElement('a');
      link.className = 'btn btn-sm btn-primary bn-result-cta-btn';
      link.href = isZh ? '/zh/download' : '/download';
      link.textContent = isRed ? (isZh ? '本机批量核验' : 'Verify Domains') : (isZh ? '本机批量核验' : 'Batch Verify Free');
      link.addEventListener('click', () => {
        try {
          if (typeof window.gtag === 'function') {
            window.gtag('event', 'tool_cta_click', {
              tool_name: 'domain_health_checker',
              result_state: isRed ? 'red' : 'green',
            });
          }
        } catch {}
      });
      actions.appendChild(link);
      slot.append(main, actions);
    }

    function resetLookup() {
      currentLookup++;
      pending?.abort();
      pending = null;
      submitBtn.disabled = false;
      lastReportText = '';
      clearTimeout(restoreLabel);
      if (copyReportBtn) copyReportBtn.textContent = copyLabel;
      resultsBox.classList.remove('show');
      statusBox.className = 'dhc-status';
      statusBox.textContent = scoreTitle.textContent = scoreRing.textContent = scoreSub.textContent = '';
      cardsGrid.replaceChildren();
      renderDomainResultCta(null);
    }
    input.addEventListener('input',resetLookup);

    const escHtml = (s) =>
      String(s == null ? '' : s)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');

    const statusLabel = st => {
      if (st === 'pass') return isZh ? '已检测' : 'Found';
      if (st === 'warn') return isZh ? '需复核' : 'Review';
      if (st === 'unknown') return isZh ? '未知' : 'Unknown';
      return isZh ? '需检查' : 'Check';
    };

    const actions = {
      mx: isZh ? '向收件服务商核实收信路由。' : 'Check inbound routing with the receiving provider.',
      spf: isZh ? '请管理员核实所有实际发件服务。' : 'Verify all authorized sending services with your administrator.',
      dmarc: isZh ? '查看真实邮件中发件人域名的对齐结果。' : 'Verify alignment with the visible From domain on a real message.',
      dkim: isZh ? '从一封已签名邮件中核对实际选择器。' : 'Confirm the actual selector on a signed message.',
    };
    const localizedSummary = (key, chk) => {
      if (chk.status === 'unknown') return isZh ? '本次查询结果不完整，请稍后复查。' : chk.summary;
      if (chk.qualifier === 'null_mx') return isZh ? '发现空 MX，域名声明不接收邮件。' : chk.summary;
      if (chk.policy === 'multiple') return isZh ? '检测到多条 DMARC 策略，需要管理员核对。' : chk.summary;
      if (key === 'dmarc') {
        if (chk.policy === 'missing') return isZh ? '该主机没有直接策略，上级域名的策略仍待核对。' : 'No direct record. Check whether a parent policy applies.';
        if (chk.policy === 'unknown') return isZh ? '策略缺失、格式异常或字段冲突。请逐项复核。' : 'Missing, malformed or conflicting policy fields. Review the tags.';
        if (chk.testing) return isZh ? '已请求测试模式。p 标签本身无法证明已全面执行。' : 'Test mode requested. The p tag alone does not confirm enforcement.';
        if (chk.historicalPct) return isZh ? '包含旧版 pct 字段。RFC 9989 已移除此项，需核对执行范围。' : 'Historical pct found. RFC 9989 removed this tag. Review the intended scope.';
      }
      if (key === 'spf') {
        const lk = typeof chk.directLookups === 'number'
          ? (isZh ? `（顶层直接查询项 ${chk.directLookups}/10，RFC 7208 §4.6.4 上限 10 次）` : ` (${chk.directLookups}/10 direct DNS-querying terms; RFC 7208 §4.6.4 max 10)`)
          : '';
        if (['+all','wide_network'].includes(chk.qualifier)) return (isZh ? '存在无限制发件来源，请管理员核对全部来源。' : 'Unrestricted source detected. Review the entire SPF path.') + lk;
        if (chk.qualifier === 'review') return (isZh ? '查询项（警惕超 10 次 PermError）、限定符或语法需要复核。' : 'Review lookup budget (RFC 7208 10-lookup PermError risk), qualifiers and SPF path.') + lk;
        if (chk.qualifier === 'redirect') return (isZh ? '包含重定向，尚未核实目标策略。' : 'Redirect found. The target policy was not evaluated.') + lk;
        if (chk.records && chk.records.length === 1 && chk.qualifier && chk.qualifier !== 'multiple') {
          return (isZh ? '检测到的 SPF 限定符为 ' : 'Observed SPF qualifier is ') + chk.qualifier + lk;
        }
      }
      if (key === 'dkim') return chk.records.length
        ? (isZh ? '常见选择器下发现公钥记录，仍需核对实际签名。' : 'A published key was found. Check an actual signature.')
        : (isZh ? '未命中常见选择器，自定义选择器仍待核实。' : 'No key found on the tested selectors. Custom selectors remain unverified.');
      if (!chk.records.length) return isZh ? '此次查询未返回匹配的记录。' : 'No matching record in this response.';
      if (key === 'spf' && chk.qualifier === 'multiple') return isZh ? '检测到多条 SPF 记录。' : 'Multiple SPF records were returned.';
      if (key === 'dmarc') return (isZh ? '检测到的策略为 ' : 'Observed policy is ') + chk.policy;
      if (key === 'spf') return (isZh ? '检测到的 SPF 限定符为 ' : 'Observed SPF qualifier is ') + (chk.qualifier || '?');
      return isZh ? '已检测到邮件路由记录。' : 'Mail routing record found.';
    };

    const renderCard = (key, title, chk, domain) => {
      let rawText = '';
      if (key === 'mx') {
        rawText = chk.records.length
          ? chk.records.map((r) => `Priority ${r.priority}  ${r.exchange}`).join('\n')
          : (isZh ? '（无 MX 记录）' : '(No MX records found)');
      } else if (key === 'dkim') {
        rawText = chk.records.length
          ? chk.records.map((r) => `${r.host}\n${r.record}`).join('\n\n')
          : (isZh ? '（常见选择器未命中：default, google, selector1, selector2, qq, k1, s1）' : '(No hit on default, google, selector1, selector2, qq, k1, s1)');
      } else {
        rawText = chk.records.length
          ? chk.records.join('\n')
          : (isZh ? '（未找到对应 TXT 记录）' : '(No matching TXT record found)');
      }

      if (chk.status === 'unknown') rawText = isZh ? '查询不完整' : 'Incomplete response';
      const explain = chk.status === 'unknown' ? '' : actions[key];

      return `
        <div class="dhc-check-card">
          <div class="dhc-check-head">
            <h3 class="dhc-check-title">${escHtml(title)}</h3>
            <span class="dhc-pill ${escHtml(chk.status)}">${statusLabel(chk.status)}</span>
          </div>
          <p style="margin:0;font-size:13.5px;color:var(--ink-2)">${escHtml(localizedSummary(key, chk, domain))}</p>
          <pre class="dhc-raw">${escHtml(rawText)}</pre>
          <p class="dt-small">${escHtml(explain)}</p>
        </div>`;
    };

    const runCheck = async (rawVal) => {
      resetLookup();
      const version = currentLookup;
      const raw = (rawVal || '').trim();
      const val = raw.toLowerCase().replace(/^https?:\/\//,'').split(/[/?#]/)[0].replace(/:\d+$/,'').replace(/\.$/,'');
      if (!val || raw.includes('@') || !/^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9]{2,59})$/.test(val)) {
        statusBox.className = 'dhc-status show error';
        statusBox.textContent = isZh ? '请只填写公开域名，不要输入邮箱或私人链接。' : 'Enter a public domain only. Leave out email addresses and private links.';
        return;
      }
      input.value = val;
      statusBox.className = 'dhc-status show loading';
      statusBox.textContent = isZh
        ? `正在通过 Cloudflare DNS-over-HTTPS 实时查询 ${val} 的 MX / SPF / DMARC / DKIM 记录…`
        : `Querying live MX, SPF, DMARC, and DKIM records for ${val} via Cloudflare DNS-over-HTTPS...`;
      submitBtn.disabled = true;
      pending = new AbortController();
      try {
        const resp = await fetch(`/api/domain-check?domain=${encodeURIComponent(val)}`, {
          headers: { Accept: 'application/json' }, signal:pending.signal, referrerPolicy:'no-referrer',
        });
        const data = await resp.json();
        if (version!==currentLookup) return;
        if (data.ok && data.domain !== val) throw Error('DNS reply did not match the request');
        if (!resp.ok || !data.ok) {
          statusBox.className = 'dhc-status show error';
          statusBox.textContent = data.error || (isZh ? '域名格式无效或查询失败，请检查输入。' : 'Invalid domain or DNS lookup failed.');
          resultsBox.classList.remove('show');
          return;
        }
        statusBox.className = 'dhc-status';
        const partial = data.grade === 'incomplete';
        scoreRing.className = 'dhc-score-ring ' + (partial ? 'needs_attention' : data.grade);
        scoreRing.textContent = partial ? '?' : String(data.score);
        scoreTitle.textContent = data.domain + (partial
          ? (isZh ? ' · 查询不完整，本次不评分' : ' · Incomplete lookup, score withheld')
          : (isZh ? ' · 公开记录检查分' : ' · DNS configuration score'));
        scoreSub.textContent = (isZh ? '检查时间 ' : 'Checked ') + new Date(data.checkedAt).toLocaleString()
          + (isZh ? '。实际签名与投递仍需核实。' : '. Verify actual signatures and delivery separately.');

        cardsGrid.innerHTML = [
          renderCard('mx', isZh ? '1. MX 邮件交换记录' : '1. MX Mail Routing', data.checks.mx, data.domain),
          renderCard('spf', isZh ? '2. SPF 发件人策略' : '2. SPF Sender Policy', data.checks.spf, data.domain),
          renderCard('dmarc', isZh ? '3. DMARC 认证与报告' : '3. DMARC Policy & Reporting', data.checks.dmarc, data.domain),
          renderCard('dkim', isZh ? '4. DKIM 常见选择器探测' : '4. DKIM Selector Check', data.checks.dkim, data.domain),
        ].join('');

        lastReportText = [data.domain, data.checkedAt, scoreTitle.textContent, ...Object.entries(data.checks).map(
          ([key,value]) => key.toUpperCase() + ' · ' + statusLabel(value.status) + ' · ' + localizedSummary(key,value)
        )].join('\n');
        resultsBox.classList.add('show');
        const coreChecks = [data.checks?.mx, data.checks?.spf, data.checks?.dmarc];
        const hasCoreRisk = data.grade !== 'ready' || coreChecks.some((c) => c && c.status !== 'pass');
        renderDomainResultCta(hasCoreRisk ? 'red' : 'green');
        track('domain_health_check', { grade:data.grade });
      } catch {
        if (version!==currentLookup) return;
        statusBox.className = 'dhc-status show error';
        statusBox.textContent = isZh ? '网络请求失败，请稍后重试。' : 'Network error while querying DNS. Please try again.';
        resultsBox.classList.remove('show');
      } finally {
        if(version===currentLookup){pending=null;submitBtn.disabled=false;}
      }
    };

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      runCheck(input.value);
    });

    dhcRoot.addEventListener('click', async (e) => {
      const chip = e.target && e.target.closest ? e.target.closest('[data-dhc-preset]') : null;
      if (chip) {
        runCheck(chip.dataset.dhcPreset);
        return;
      }
    });

    if (copyReportBtn) {
      copyReportBtn.addEventListener('click', async () => {
        if (!lastReportText) return;
        const version=currentLookup;
        let ok=false;
        try { await navigator.clipboard.writeText(lastReportText); ok=true; } catch {}
        if (version!==currentLookup) return;
        copyReportBtn.textContent=ok ? (isZh?'已复制摘要':'Summary copied') : (isZh?'未能复制':'Copy failed');
        clearTimeout(restoreLabel);
        restoreLabel=setTimeout(()=>{copyReportBtn.textContent=copyLabel;},1800);
      });
    }

    // Prefill locally. A DNS request requires an explicit click, even on old bookmarked links.
    const qDomain = new URLSearchParams(location.hash.slice(1)).get('domain') ||
      new URLSearchParams(location.search).get('domain');
    if (qDomain && /^[a-z0-9.-]{4,253}$/i.test(qDomain)) {
      input.value = qDomain;
      statusBox.className = 'dhc-status show';
      statusBox.textContent = isZh ? '已填入域名。点击检测后，域名会发送给本站接口和公开 DNS 解析服务。' :
        'Domain prefilled. Checking it will send the domain to this site and the public DNS resolver.';
    }
  }

  /* Interactive 3-Step Product Preview Widget (Homepage Hero) */
  const pwTabs = Array.from(document.querySelectorAll('[data-pw-tab]'));
  const pwPanels = Array.from(document.querySelectorAll('[data-pw-panel]'));
  if (pwTabs.length && pwPanels.length) {
    function selectPwTab(key) {
      pwTabs.forEach((t) => {
        const active = t.getAttribute('data-pw-tab') === key;
        t.classList.toggle('active', active);
        t.setAttribute('aria-selected', active ? 'true' : 'false');
        t.setAttribute('tabindex', active ? '0' : '-1');
      });
      pwPanels.forEach((p) => {
        const active = p.getAttribute('data-pw-panel') === key;
        p.classList.toggle('active', active);
      });
      if (typeof window.gtag === 'function') {
        try {
          window.gtag('event', 'preview_tab_select', { tab_key: key, page_lang: isZh ? 'zh' : 'en' });
        } catch (e) {}
      }
    }
    pwTabs.forEach((btn, idx) => {
      btn.addEventListener('click', () => {
        const key = btn.getAttribute('data-pw-tab');
        if (key) selectPwTab(key);
      });
      btn.addEventListener('keydown', (e) => {
        let nextIdx = -1;
        if (e.key === 'ArrowRight') nextIdx = (idx + 1) % pwTabs.length;
        else if (e.key === 'ArrowLeft') nextIdx = (idx + pwTabs.length - 1) % pwTabs.length;
        else if (e.key === 'Home') nextIdx = 0;
        else if (e.key === 'End') nextIdx = pwTabs.length - 1;
        if (nextIdx < 0) return;
        e.preventDefault();
        pwTabs[nextIdx].focus();
        const key = pwTabs[nextIdx].getAttribute('data-pw-tab');
        if (key) selectPwTab(key);
      });
    });

    /* Tab 1: Interactive Sample Buyer Company Card */
    const pwBuyers = {
      de: {
        company: 'Nordlicht Kerzen GmbH',
        fit: isZh ? '德语线索' : 'German source',
        domain: 'nordlicht-kerzen.example',
        email: 'einkauf@nordlicht-kerzen.example',
        mx: isZh ? '角色待核' : 'Unconfirmed role',
        market: isZh
          ? '🇩🇪 德国 · Impressum 可核公司信息，采购职责待查'
          : '🇩🇪 Germany · Impressum identifies the business. Check purchasing roles separately.',
      },
      fr: {
        company: 'Maison Solene Parfums',
        fit: isZh ? '法语线索' : 'French source',
        domain: 'maison-solene.example',
        email: 'achats@maison-solene.example',
        mx: isZh ? '角色待核' : 'Unconfirmed role',
        market: isZh
          ? '🇫🇷 法国 · 批发合作页，需区分销售与采购'
          : '🇫🇷 France · Wholesale page. Check whether it serves suppliers or resellers.',
      },
      nl: {
        company: 'Kustlijn Cosmetics BV',
        fit: isZh ? '荷兰语线索' : 'Dutch source',
        domain: 'kustlijn-cosmetics.example',
        email: 'inkoop@kustlijn-cosmetics.example',
        mx: isZh ? '角色待核' : 'Unconfirmed role',
        market: isZh
          ? '🇳🇱 荷兰 · 企业门户，需查找供应商登记入口'
          : '🇳🇱 Netherlands · B2B portal. Look for a supplier registration route.',
      },
    };
    const pwBuyerBtns = Array.from(document.querySelectorAll('[data-pw-buyer]'));
    pwBuyerBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const key = btn.getAttribute('data-pw-buyer');
        const data = key ? pwBuyers[key] : null;
        if (!data) return;
        pwBuyerBtns.forEach((b) => {
          const active = b === btn;
          b.classList.toggle('active', active);
          b.setAttribute('aria-pressed', active ? 'true' : 'false');
        });
        Object.keys(data).forEach((field) => {
          const el = document.querySelector('[data-pw-field="' + field + '"]');
          if (el) el.textContent = data[field];
        });
      });
    });

    /* Tab 2: Interactive Weekly Ramp-Up Deliverability Meter */
    const pwWeeks = {
      '1': { sent: 18, max: 30 },
      '2': { sent: 26, max: 40 },
      '3': { sent: 38, max: 50 },
      '4': { sent: 52, max: 60 },
    };
    const pwWeekBtns = Array.from(document.querySelectorAll('[data-pw-week]'));
    pwWeekBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const key = btn.getAttribute('data-pw-week');
        const data = key ? pwWeeks[key] : null;
        if (!data) return;
        pwWeekBtns.forEach((b) => {
          const active = b === btn;
          b.classList.toggle('active', active);
          b.setAttribute('aria-pressed', active ? 'true' : 'false');
        });
        const capEl = document.querySelector('[data-pw-ramp="cap"]');
        const progEl = document.querySelector('[data-pw-ramp="progress-label"]');
        const fillEl = document.querySelector('[data-pw-ramp="bar-fill"]');
        const wrapEl = document.querySelector('[data-pw-ramp="bar-wrap"]');
        const pct = Math.round(data.sent * 100 / data.max);
        if (capEl) capEl.textContent = data.max + (isZh ? ' 封/天' : ' per day');
        if (progEl) {
          progEl.textContent = data.sent + ' / ' + data.max + (isZh ? ' 封 · ' : ' sent · ') + pct + '%';
        }
        if (fillEl) fillEl.style.width = pct + '%';
        if (wrapEl) wrapEl.setAttribute('aria-valuenow', String(pct));
      });
    });

    /* Tab 3: Interactive 1-Click Quote Draft (FOB / CIF / DDP) */
    const pwQuotes = {
      FOB: {
        title: isZh ? 'FOB 宁波 · 样单报价草稿' : 'FOB Ningbo · Sample Quote Draft',
        route: 'Nordlicht Kerzen GmbH · FOB Ningbo Port',
        price: '$4.80 / unit · MOQ 1,000',
        scope: isZh
          ? '示例 18–22 天 · 含出口包装和报关，未含海运'
          : 'Example 18–22 days · Export packing and clearance, excluding ocean freight',
      },
      CIF: {
        title: isZh ? 'CIF 汉堡 · 样单报价草稿' : 'CIF Hamburg · Sample Quote Draft',
        route: 'Nordlicht Kerzen GmbH · CIF Hamburg Port',
        price: '$5.35 / unit · MOQ 1,000',
        scope: isZh
          ? '示例 32–36 天 · 含出口报关、海运费与货运保险'
          : 'Example 32–36 days · Export clearance, ocean freight and cargo insurance to Hamburg',
      },
      DDP: {
        title: isZh ? 'DDP 慕尼黑 · 样单报价草稿' : 'DDP Munich · Sample Quote Draft',
        route: 'Nordlicht Kerzen GmbH · DDP Munich Warehouse',
        price: '$6.15 / unit · MOQ 1,000',
        scope: isZh
          ? '示例 35–40 天 · 含清关、关税与到门派送'
          : 'Example 35–40 days · Import clearance, duties and delivery to the door',
      },
    };
    const pwIncotermBtns = Array.from(document.querySelectorAll('[data-pw-incoterm]'));
    pwIncotermBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const key = btn.getAttribute('data-pw-incoterm');
        const data = key ? pwQuotes[key] : null;
        if (!data) return;
        pwIncotermBtns.forEach((b) => {
          const active = b === btn;
          b.classList.toggle('active', active);
          b.setAttribute('aria-pressed', active ? 'true' : 'false');
        });
        Object.keys(data).forEach((field) => {
          const el = document.querySelector('[data-pw-quote="' + field + '"]');
          if (el) el.textContent = data[field];
        });
      });
    });
  }

  /* Local walkthrough. Cues link directly to media when JS is disabled. */
  const productFilm = document.getElementById('bnProductFilm');
  if (productFilm) {
    let filmPlayLogged = false;
    productFilm.addEventListener('playing', () => {
      if (filmPlayLogged || window.bnAnalyticsStatus?.() !== 'granted') return;
      filmPlayLogged = true;
      track('product_film_play', {
        video_title: 'BuyerNova gift box walkthrough',
        video_url: '/assets/buyernova-demo.mp4',
        video_duration_sec: 48,
        page_lang: isZh ? 'zh' : 'en',
      });
    });
    document.querySelectorAll('a[data-film-cue]').forEach(link => {
      link.addEventListener('click', event => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return;
        const time = Number(link.dataset.filmCue);
        if (!Number.isFinite(time) || time < 0) return;
        event.preventDefault();
        productFilm.focus({preventScroll: true});
        productFilm.scrollIntoView({block: 'center'});
        productFilm.currentTime = time;
        // If a browser blocks playback, retain the seek for the native Play button.
        productFilm.play().catch(() => {});
      });
    });
  }

  /* 14. OS Auto-Detection & Checksum Copy on /download (+ /zh/download) */
  const dlHub = document.getElementById('bnDownloadHub');
  if (dlHub) {
    const dlZh = dlHub.dataset.zh === '1';
    const ua = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || navigator.userAgent || '';
    const mobile = /Mobile|iPhone|iPad|Android/i.test(navigator.userAgent) ||
      (/mac/i.test(ua) && navigator.maxTouchPoints > 1);
    const isMac = !mobile && /mac/i.test(ua);
    const isWin = !mobile && /win(?:dows|32|64)/i.test(ua);
    const badge = document.getElementById('bnDetectedOs');
    const macBtn = document.getElementById('bnDlMacBtn');
    const winBtn = document.getElementById('bnDlWinBtn');
    const macCard = document.getElementById('bnOsCardMac');
    const winCard = document.getElementById('bnOsCardWin');

    if (isMac && !isWin) {
      if (badge) {
        badge.textContent = dlZh
          ? '检测到 Mac，请确认 macOS 版本和芯片要求。'
          : 'Mac detected. Check the macOS and processor requirements.';
      }
      if (macBtn) { macBtn.classList.remove('btn-secondary'); macBtn.classList.add('btn-primary'); }
      if (winBtn) { winBtn.classList.remove('btn-primary'); winBtn.classList.add('btn-secondary'); }
      if (macCard) macCard.style.borderColor = 'var(--accent)';
    } else if (isWin) {
      if (badge) {
        badge.textContent = dlZh
          ? '检测到 Windows，请确认电脑使用 x64 架构。'
          : 'Windows detected. Check that your PC uses x64.';
      }
      if (winBtn) { winBtn.classList.remove('btn-secondary'); winBtn.classList.add('btn-primary'); }
      if (macBtn) { macBtn.classList.remove('btn-primary'); macBtn.classList.add('btn-secondary'); }
      if (winCard) winCard.style.borderColor = 'var(--accent)';
    } else if (badge) {
      badge.textContent = dlZh
        ? '请在电脑上选择对应版本，支持 macOS 和 Windows x64。'
        : 'Choose a desktop download for macOS or Windows x64.';
    }

    dlHub.querySelectorAll('[data-copy-cmd]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const cmd = btn.getAttribute('data-copy-cmd') || '';
        if (!cmd) return;
        try {
          await navigator.clipboard.writeText(cmd);
          const orig = btn.textContent;
          btn.textContent = dlZh ? '✓ 已复制' : '✓ Copied';
          setTimeout(() => { btn.textContent = orig; }, 1800);
        } catch {}
      });
    });
  }


})();
