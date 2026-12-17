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

  /* Before/After Drag-to-Compare Slider */
  const baShell = document.getElementById('bnBaShell');
  const baNew = document.getElementById('bnBaNew');
  const baHandle = document.getElementById('bnBaHandle');
  if (baShell && baNew && baHandle) {
    let dragging = false;
    function moveBA(clientX) {
      const r = baShell.getBoundingClientRect();
      const pct = Math.max(8, Math.min(92, ((clientX - r.left) / Math.max(1, r.width)) * 100));
      baNew.style.clipPath = `inset(0 ${100 - pct}% 0 0)`;
      baHandle.style.left = pct + '%';
    }
    baShell.addEventListener('pointerdown', (e) => {
      dragging = true;
      moveBA(e.clientX);
    });
    window.addEventListener('pointermove', (e) => {
      if (dragging) moveBA(e.clientX);
    });
    window.addEventListener('pointerup', () => {
      dragging = false;
    });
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

  /* Interactive ROI Cost-Savings Slider */
  const seatSlider = document.getElementById('bnSeatSlider');
  if (seatSlider) {
    const seatCount = document.getElementById('bnSeatCount');
    const roiSave = document.getElementById('bnRoiSave');
    const roiDetail = document.getElementById('bnRoiDetail');
    function updateROI() {
      const s = parseInt(seatSlider.value, 10) || 1;
      if (isZh) {
        const cloud = s * 9800;
        const bn = Math.min(s * 1280, Math.ceil(s / 5) * 2980);
        const save = cloud - bn;
        if (seatCount) seatCount.textContent = `${s} 个外贸席位`;
        if (roiSave) roiSave.textContent = `¥${save.toLocaleString()} / 年`;
        if (roiDetail) roiDetail.textContent = `按云端软件每席位约 ¥9,800/年估算：¥${cloud.toLocaleString()}/年 vs. BuyerNova ¥${bn.toLocaleString()}/年`;
      } else {
        const cloud = s * 999;
        const bn = Math.min(s * 199, Math.ceil(s / 5) * 499);
        const save = cloud - bn;
        if (seatCount) seatCount.textContent = s === 1 ? '1 Seat' : `${s} Seats`;
        if (roiSave) roiSave.textContent = `$${save.toLocaleString()} / yr`;
        if (roiDetail) roiDetail.textContent = `Assuming ~$999/seat/yr for cloud tools: $${cloud.toLocaleString()}/yr vs. BuyerNova $${bn.toLocaleString()}/yr`;
      }
    }
    seatSlider.addEventListener('input', updateROI);
    updateROI();
  }

  /* Titanium Pricing Spotlight Switcher */
  document.querySelectorAll('[data-spot-price]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('[data-spot-price]').forEach((b) => b.classList.toggle('active', b === btn));
      const p = document.getElementById('bnSpotPrice');
      const n = document.getElementById('bnSpotName');
      const d = document.getElementById('bnSpotDesc');
      const cta = document.getElementById('bnSpotCta');
      if (p) p.textContent = btn.getAttribute('data-spot-price') || '';
      if (n) n.textContent = btn.getAttribute('data-spot-name') || '';
      if (d) d.textContent = btn.getAttribute('data-spot-desc') || '';
      if (cta && btn.getAttribute('data-spot-href')) cta.href = btn.getAttribute('data-spot-href');
    });
  });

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
  document.querySelectorAll('[data-faq-cat]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const cat = btn.getAttribute('data-faq-cat');
      document.querySelectorAll('[data-faq-cat]').forEach((b) => b.classList.toggle('active', b === btn));
      document.querySelectorAll('[data-faq-item]').forEach((item) => {
        item.style.display = cat === 'all' || item.getAttribute('data-faq-item') === cat ? '' : 'none';
      });
    });
  });

  /* 3. Pricing Currency & Billing Cycle Switcher */
  let curCurrency = isZh ? 'CNY' : 'USD';
  let curCycle = 'annual';
  function syncPricingUI() {
    document.querySelectorAll('[data-currency]').forEach((b) =>
      b.classList.toggle('active', b.getAttribute('data-currency') === curCurrency)
    );
    document.querySelectorAll('[data-cycle]').forEach((b) =>
      b.classList.toggle('active', b.getAttribute('data-cycle') === curCycle)
    );
    document.querySelectorAll('[data-price-el]').forEach((el) => {
      const val = el.getAttribute(`data-${curCurrency.toLowerCase()}-${curCycle}`);
      const unit = el.getAttribute(`data-unit-${curCycle}-${isZh ? 'zh' : 'en'}`);
      if (val) {
        const sym = curCurrency === 'CNY' ? '¥' : '$';
        el.innerHTML = `${sym}${val} <small>${unit || ''}</small>`;
      }
    });
  }
  document.querySelectorAll('[data-currency]').forEach((b) =>
    b.addEventListener('click', () => {
      curCurrency = b.getAttribute('data-currency');
      syncPricingUI();
      if (typeof renderPlanMatcher === 'function') renderPlanMatcher(activeScenario, { syncCycle: false, highlightCards: matcherInteracted });
    })
  );
  document.querySelectorAll('[data-cycle]').forEach((b) =>
    b.addEventListener('click', () => {
      curCycle = b.getAttribute('data-cycle');
      syncPricingUI();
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
        cycle: null,
        jump: '#trial',
        en: {
          badgeUsd: 'MATCHED: 24-HOUR LIVE SPRINT PASS · $9 (CREDITED WITHIN 48H)',
          badgeCny: 'MATCHED: 24-HOUR LIVE SPRINT PASS · ¥39 (CREDITED WITHIN 48H)',
          reasonUsd: 'Best for a first-time test on your own keywords across 24 languages before committing. Includes up to 25 live test emails using our 30/day (+10/week) warm-up ramp and 5% hard-bounce auto-pause, with 100% of your $9 credited toward Pro Annual within 48h.',
          reasonCny: 'Best for a first-time test on your own keywords across 24 languages before committing. Includes up to 25 live test emails using our 30/day (+10/week) warm-up ramp and 5% hard-bounce auto-pause, with 100% of your ¥39 credited toward Pro Annual within 48h.',
          ctaUsd: '⚡ Start 24-Hour Pass ($9) →',
          ctaCny: '⚡ Start 24-Hour Pass (¥39) →',
        },
        zh: {
          badgeUsd: '推荐方案：24 小时极速实战体验卡 · $9（48h 升年卡全额抵扣）',
          badgeCny: '推荐方案：24 小时极速实战体验卡 · ¥39（48h 升年卡全额抵扣）',
          reasonUsd: '适合首次真机验证：用自己的真实产品词实测 24 国母语买家研究，含最多 25 封发信测试（遵循 30 封/天起、每周 +10 预热节奏与 5% 硬退信自动暂停），48 小时内升专业年卡全额抵扣 $9。',
          reasonCny: '适合首次真机验证：用自己的真实产品词实测 24 国母语买家研究，含最多 25 封发信测试（遵循 30 封/天起、每周 +10 预热节奏与 5% 硬退信自动暂停），48 小时内升专业年卡全额抵扣 ¥39。',
          ctaUsd: '⚡ 开通 24h 体验卡（$9）→',
          ctaCny: '⚡ 开通 24h 体验卡（¥39）→',
        },
      },
      solo: {
        plan: 'monthly',
        cards: ['pro'],
        cycle: 'monthly',
        jump: '#pro',
        en: {
          badgeUsd: 'MATCHED: PRO 30-DAY PASS · $29 (ONE-TIME, NO AUTO-RENEWAL)',
          badgeCny: 'MATCHED: PRO 30-DAY PASS · ¥199 (ONE-TIME, NO AUTO-RENEWAL)',
          reasonUsd: 'Built for a solo exporter running weekly buyer research and outreach from a corporate mailbox. Unlocks CSV/Excel export, local SQLite CRM, 30/day (+10/week) warm-up ramp, and 5% hard-bounce auto-pause with zero auto-renewal.',
          reasonCny: 'Built for a solo exporter running weekly buyer research and outreach from a corporate mailbox. Unlocks CSV/Excel export, local SQLite CRM, 30/day (+10/week) warm-up ramp, and 5% hard-bounce auto-pause with zero auto-renewal.',
          ctaUsd: 'Activate 30-Day Pass ($29) →',
          ctaCny: 'Activate 30-Day Pass (¥199) →',
        },
        zh: {
          badgeUsd: '推荐方案：专业版 30 天月卡 · $29（一次性付款，无自动续费）',
          badgeCny: '推荐方案：专业版 30 天月卡 · ¥199（一次性付款，无自动续费）',
          reasonUsd: '适合外贸 SOHO 或个人业务员每周持续开发客户：解锁完整 CSV/Excel 导出与本机 SQLite 客户档案，搭配 30 封/天起（每周 +10）保守预热节奏与 5% 硬退信自动暂停，一次性付款不自动扣费。',
          reasonCny: '适合外贸 SOHO 或个人业务员每周持续开发客户：解锁完整 CSV/Excel 导出与本机 SQLite 客户档案，搭配 30 封/天起（每周 +10）保守预热节奏与 5% 硬退信自动暂停，一次性付款不自动扣费。',
          ctaUsd: '开通 30 天月卡（$29）→',
          ctaCny: '开通 30 天月卡（¥199）→',
        },
      },
      team: {
        plan: 'pro',
        cards: ['pro', 'team'],
        cycle: 'annual',
        jump: '#pro',
        showTeamCta: true,
        en: {
          badgeUsd: 'MATCHED: PRO ANNUAL ($199/YR) OR 5-SEAT TEAM ($499/YR)',
          badgeCny: 'MATCHED: PRO ANNUAL (¥1,280/YR) OR 5-SEAT TEAM (¥2,980/YR)',
          reasonUsd: 'Best value for a year-round export desk: Pro Annual ($199/yr) includes 2 free PC transfers/yr, while 5-Seat Team ($499/yr) gives each rep an isolated local CRM, 30/day (+10/week) warm-up ramp, 5% hard-bounce auto-pause, and custom 24-language glossary setup.',
          reasonCny: 'Best value for a year-round export desk: Pro Annual (¥1,280/yr) includes 2 free PC transfers/yr, while 5-Seat Team (¥2,980/yr) gives each rep an isolated local CRM, 30/day (+10/week) warm-up ramp, 5% hard-bounce auto-pause, and custom 24-language glossary setup.',
          ctaUsd: '🔥 Activate Pro Annual ($199/yr) →',
          ctaCny: '🔥 Activate Pro Annual (¥1,280/yr) →',
          teamUsd: '🏢 Activate 5-Seat Team ($499/yr) →',
          teamCny: '🏢 Activate 5-Seat Team (¥2,980/yr) →',
        },
        zh: {
          badgeUsd: '推荐方案：专业年卡（$199/年）或 5 席团队版（$499/年）',
          badgeCny: '推荐方案：专业年卡（¥1,280/年）或 5 席团队版（¥2,980/年）',
          reasonUsd: '适合全年持续出海的个人与外贸团队：专业年卡（$199/年）含每年 2 次免费换机；5 席团队版（$499/年）支持 5 台电脑独立本机 CRM 与企业邮，每席位均启用 30 封/天起（每周 +10）预热与 5% 硬退信自动暂停，并协助定制 24 国行业词库。',
          reasonCny: '适合全年持续出海的个人与外贸团队：专业年卡（¥1,280/年）含每年 2 次免费换机；5 席团队版（¥2,980/年）支持 5 台电脑独立本机 CRM 与企业邮，每席位均启用 30 封/天起（每周 +10）预热与 5% 硬退信自动暂停，并协助定制 24 国行业词库。',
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

      if (opts.syncCycle && cfg.cycle && curCycle !== cfg.cycle) {
        curCycle = cfg.cycle;
        syncPricingUI();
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
        renderPlanMatcher(scenarioId, { syncCycle: true, highlightCards: true });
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
  const packetOut = document.getElementById('orderPacketOutput');
  const packetBox = document.getElementById('orderPacketBox');
  const waBtn = document.getElementById('btnSendWhatsAppOrder');
  const mailBtn = document.getElementById('btnSendEmailOrder');
  const copyBtn = document.getElementById('btnCopyOrderPacket');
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
        ? '✓ 可留空：直接付款后系统会自动生成 BNO 专属激活口令，打开软件粘贴口令即可自动激活'
        : '✓ Optional: leave blank to receive an instant BNO activation pass after payment';
      return true;
    }
    if (MID_RE.test(formatted)) {
      midStatus.className = 'mid-status ok';
      midStatus.textContent = isZh
        ? `✓ 本机设备号核验通过（${formatted}）· 将同时生成 BNO 激活口令与离线证书`
        : `✓ Valid Machine ID (${formatted}) · Will issue both BNO pass & offline key`;
      return true;
    }
    midStatus.className = 'mid-status err';
    midStatus.textContent = isZh
      ? '⚠️ 设备号格式应为 BRM-XXXX-XXXX-XXXX（或清空此框直接购买通用激活口令）'
      : '⚠️ Expected BRM-XXXX-XXXX-XXXX (or clear this field to buy an instant BNO pass)';
    return false;
  }

  if (midInput) {
    midInput.addEventListener('input', checkMid);
    midInput.addEventListener('blur', checkMid);
    checkMid();
  }

  if (orderForm) {
    orderForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!checkMid()) {
        midInput.focus();
        return;
      }
      const plan = document.getElementById('orderPlan').value;
      const email = document.getElementById('orderEmail').value.trim();
      const company = document.getElementById('orderCompany').value.trim();
      const payRef = document.getElementById('orderPayRef').value.trim();
      const mid = midInput.value.trim();
      const stamp = new Date().toISOString().slice(0, 19).replace('T', ' ') + ' UTC';

      const summary = isZh
        ? `【BuyerNova 官方注册码签发申请】\n套餐档位：${plan}\n本机机器码：${mid}\n客户/企业：${company}\n接收邮箱/微信：${email}\n支付渠道与单号后四位：${payRef || '待扫码/国际卡付确认'}\n提交时间：${stamp}`
        : `[BuyerNova Official License Request]\nPlan: ${plan}\nHardware Machine Code: ${mid}\nCompany / Name: ${company}\nDelivery Contact: ${email}\nPayment Method / Ref: ${payRef || 'Request International Card / PayPal Link'}\nSubmitted: ${stamp}`;

      if (packetOut && packetBox) {
        packetOut.value = summary;
        packetBox.style.display = 'block';
      }

      const waNum = (orderForm.getAttribute('data-wa') || '').trim();
      const supMail = (orderForm.getAttribute('data-email') || '').trim();
      if (waBtn) {
        if (waNum) {
          waBtn.href = `https://wa.me/${waNum}?text=${encodeURIComponent(summary)}`;
        } else {
          waBtn.style.display = 'none';
        }
      }
      if (mailBtn) {
        if (supMail) {
          mailBtn.href = `mailto:${supMail}?subject=${encodeURIComponent('BuyerNova License Order - ' + mid)}&body=${encodeURIComponent(summary)}`;
        } else {
          mailBtn.style.display = 'none';
        }
      }

      const endpoint = orderForm.getAttribute('data-formspree') || '/api/contact';
      if (endpoint) {
        try {
          await fetch(endpoint, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
            body: JSON.stringify({ plan, machine_code: mid, company, email, payment_ref: payRef, submitted_at: stamp })
          });
        } catch {}
      }

      try {
        await navigator.clipboard.writeText(summary);
      } catch {}
    });
  }

  if (copyBtn && packetOut) {
    copyBtn.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(packetOut.value);
        copyBtn.textContent = isZh ? '✓ 已复制订单凭证！' : '✓ Copied to Clipboard!';
      } catch {}
    });
  }

  /* 6. Online checkout (Creem): 1-click pay-first anywhere on site or on /activate */
  async function launchDirectCheckout(planId, triggerEl, opts = {}) {
    const cleanMid = opts.mid ? normalizeMid(opts.mid) : (midParam && MID_RE.test(normalizeMid(midParam)) ? normalizeMid(midParam) : '');
    const origHtml = triggerEl ? triggerEl.innerHTML : '';
    if (triggerEl) {
      triggerEl.style.pointerEvents = 'none';
      triggerEl.style.opacity = '0.75';
      triggerEl.textContent = isZh ? '⏳ 正在跳转安全收银台…' : '⏳ Opening secure checkout…';
    }
    try {
      const r = await fetch('/api/checkout', {
        method: 'POST',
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
      if (!r.ok || !d.checkout_url) throw new Error(d.error || 'checkout failed');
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
      let planId = btn.getAttribute('data-direct-checkout') || 'pro';
      try {
        const hrefPlan = new URL(btn.getAttribute('href') || '', window.location.origin).searchParams.get('plan');
        if (hrefPlan) planId = hrefPlan;
      } catch {}
      if (planId === 'pro' && curCycle === 'monthly' && btn.closest('.price-card')) planId = 'monthly';
      const fallbackHref = `${isZh ? '/zh' : ''}/activate?plan=${encodeURIComponent(planId)}`;
      const ok = await launchDirectCheckout(planId, btn);
      if (!ok) window.location.href = fallbackHref;
    });
  });

  const onlineBtn = document.getElementById('btnOnlineCheckout');
  const onlineMsg = document.getElementById('onlineCheckoutMsg');
  let onlinePlans = ['trial', 'monthly', 'pro', 'team'];
  function syncOnlineBtn() {
    if (!onlineBtn || !planSel) return;
    onlineBtn.style.display = onlinePlans.includes(planSel.value) ? 'inline-flex' : 'none';
  }
  if (onlineBtn && planSel) {
    syncOnlineBtn();
    fetch('/api/checkout', { headers: { Accept: 'application/json' } })
      .then((r) => (r.ok ? r.json() : { plans: onlinePlans }))
      .then((d) => {
        if (Array.isArray(d.plans) && d.plans.length) onlinePlans = d.plans;
        syncOnlineBtn();
      })
      .catch(() => {});
    planSel.addEventListener('change', syncOnlineBtn);
    if (orderForm) {
      orderForm.addEventListener('submit', (e) => {
        e.preventDefault();
        onlineBtn.click();
      });
    }
    onlineBtn.addEventListener('click', async () => {
      if (!checkMid()) {
        const advMid = document.getElementById('advMidDetails');
        if (advMid) advMid.open = true;
        if (midInput) midInput.focus();
        return;
      }
      onlineBtn.disabled = true;
      if (onlineMsg) {
        onlineMsg.className = 'mid-status';
        onlineMsg.textContent = isZh ? '正在打开安全支付页面…' : 'Opening secure checkout…';
      }
      const ok = await launchDirectCheckout(planSel.value, onlineBtn, {
        mid: midInput ? midInput.value.trim() : '',
        email: (document.getElementById('orderEmail') || {}).value || '',
        company: (document.getElementById('orderCompany') || {}).value || '',
        onError: (err) => {
          if (onlineMsg) {
            onlineMsg.className = 'mid-status err';
            onlineMsg.textContent = (isZh ? '⚠️ 暂时无法在线支付：' : '⚠️ Online payment unavailable: ') + err.message;
          }
          onlineBtn.disabled = false;
        },
      });
      if (!ok) onlineBtn.disabled = false;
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
    const codeEl = document.getElementById('orderCode');
    const copyCode = document.getElementById('btnCopyCode');
    let tries = 0;
    const poll = async () => {
      tries += 1;
      try {
        const r = await fetch('/api/order', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify({ query: window.location.search })
        });
        const d = await r.json();
        if (r.ok && (d.status === 'ready' || d.status === 'issued') && (d.pass_code || d.code)) {
          codeBox.style.display = 'block';
          if (passEl && d.pass_code) {
            passEl.value = d.pass_code;
            if (passWrap) passWrap.style.display = 'block';
          } else if (passWrap) {
            passWrap.style.display = 'none';
          }
          if (codeEl && d.code) {
            codeEl.value = d.code;
            if (legacyWrap) legacyWrap.style.display = d.pass_code ? 'block' : 'open';
          }
          statusEl.className = 'mid-status ok';
          const seatTxt = Number(d.seats) > 1
            ? (isZh ? `（可激活 ${d.seats} 台电脑）` : ` (unlocks up to ${d.seats} machines)`)
            : '';
          statusEl.textContent = isZh
            ? `✓ 您的专属激活口令已生成${seatTxt}！复制口令并在软件内粘贴即可一键激活。`
            : `✓ Your activation pass is ready${seatTxt}! Copy and paste it inside BuyerNova to unlock.`;
          return;
        }
        if (r.ok && d.status === 'refunded') {
          statusEl.className = 'mid-status err';
          statusEl.textContent = isZh ? '这笔订单已退款，激活口令已停用。' : 'This order was refunded and its pass is no longer valid.';
          return;
        }
        if (r.ok && d.status === 'manual') {
          statusEl.className = 'mid-status err';
          statusEl.textContent = isZh ? '付款已收到，但需要人工协助发放激活口令，请联系我们。' : 'Payment received; please contact support for manual pass delivery.';
          return;
        }
        if (!r.ok) {
          statusEl.className = 'mid-status err';
          statusEl.textContent = (isZh ? '无法读取订单：' : 'Cannot read this order: ') + (d.error || r.status);
          return;
        }
      } catch {}
      if (tries < 40) setTimeout(poll, 3000);
      else {
        statusEl.className = 'mid-status err';
        statusEl.textContent = isZh ? '生成时间比预期长，请带上付款邮箱联系客服补发。' : 'Taking longer than expected. Please contact support with your payment email.';
      }
    };
    poll();
    if (copyPass && passEl) {
      copyPass.addEventListener('click', async () => {
        try {
          await navigator.clipboard.writeText(passEl.value);
          copyPass.textContent = isZh ? '✓ 已复制激活口令' : '✓ Activation Pass Copied';
        } catch {}
      });
    }
    if (copyCode && codeEl) {
      copyCode.addEventListener('click', async () => {
        try {
          await navigator.clipboard.writeText(codeEl.value);
          copyCode.textContent = isZh ? '✓ 已复制' : '✓ Copied';
        } catch {}
      });
    }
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
    if (/\.dmg($|\?)|\.zip($|\?)|releases\/download/i.test(href)) {
      const platform = /dmg|mac/i.test(href) ? 'macos' : /win|zip/i.test(href) ? 'windows' : 'other';
      track('download_click', { platform, link_url: href });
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
    let lastReportText = '';

    const escHtml = (s) =>
      String(s == null ? '' : s)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');

    const statusLabel = (st) => {
      if (st === 'pass') return isZh ? '✓ 通过' : '✓ Pass';
      if (st === 'warn') return isZh ? '⚠ 建议优化' : '⚠ Warning';
      return isZh ? '✕ 缺失 / 异常' : '✕ Fail';
    };

    const gradeText = (grade, domain) => {
      if (grade === 'ready') {
        return isZh
          ? `${domain}：DNS 基础健康，可进入保守养号阶段`
          : `${domain}: Strong DNS baseline for conservative outreach`;
      }
      if (grade === 'needs_attention') {
        return isZh
          ? `${domain}：基础可用，但仍有影响进箱率的 DNS 待优化项`
          : `${domain}: Usable baseline, with DNS gaps that can hurt inbox placement`;
      }
      return isZh
        ? `${domain}：高风险，请先补齐缺失记录再开始外贸开发信`
        : `${domain}: High risk. Fix missing DNS records before sending outreach`;
    };

    const localizedSummary = (key, chk, domain) => {
      if (!isZh) return chk.summary;
      if (key === 'mx') {
        return chk.records && chk.records.length
          ? `检测到 ${chk.records.length} 条 MX 记录（主记录：${chk.records[0].exchange}），企业收发路由正常。`
          : '未检测到 MX 记录，收件方服务器无法验证该域名的退信路由。';
      }
      if (key === 'spf') {
        if (chk.qualifier === '-all') return '检测到唯一有效的 SPF 记录，并启用了严格的硬拒策略（-all）。';
        if (chk.qualifier === '~all') return '检测到唯一有效的 SPF 记录，并启用了推荐的软拒策略（~all）。';
        if (chk.qualifier === '+all') return 'SPF 使用了不安全的 +all，相当于允许全网任意 IP 冒充您的域名发信。';
        if (chk.qualifier === 'multiple') return `检测到 ${chk.records.length} 条 SPF 记录，RFC 7208 规定每个域名只能有 1 条，多条会导致 PermError。`;
        if (chk.qualifier === 'missing') return '未检测到 SPF 记录，海外企业邮箱很容易将您的开发信判为垃圾邮件。';
        return '检测到 SPF 记录，但缺少严格的 ~all 或 -all 结尾限定符。';
      }
      if (key === 'dmarc') {
        if (chk.policy === 'missing') return `未在 _dmarc.${domain} 检测到 DMARC 记录。主流收件商（Google/Microsoft）要求配置 DMARC 才能稳定进箱。`;
        if (chk.policy === 'reject' || chk.policy === 'quarantine') {
          return chk.hasRua
            ? `已启用强策略（p=${chk.policy}）且已配置 rua 报告邮箱。`
            : `已启用强策略（p=${chk.policy}），建议补充 rua= 报告邮箱以便监控投递异常。`;
        }
        if (chk.policy === 'none') {
          return chk.hasRua
            ? '当前处于监控模式（p=none）并已配置 rua 报告邮箱。新域名先观察 2 周无误后，建议升级到 p=quarantine。'
            : '当前为 p=none 且未配置 rua 报告邮箱，既无拦截也无法收到投递报告。';
        }
        return '检测到 DMARC 记录，但缺少有效的 p=none|quarantine|reject 策略标签。';
      }
      if (key === 'dkim') {
        return chk.selectorsFound && chk.selectorsFound.length
          ? `在常见选择器中检测到 DKIM 公钥：${chk.selectorsFound.join(', ')}。`
          : `在常见选择器（${(chk.selectorsChecked || []).join(', ')}）未命中 DKIM 公钥。若您使用了自定义选择器，请在企业邮箱后台核对。`;
      }
      return chk.summary;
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

      let fixHtml = '';
      if (chk.recommendation) {
        const rec = chk.recommendation;
        const copyVal = rec.value || '';
        const showCopy = copyVal.startsWith('v=');
        fixHtml = `
          <div class="dhc-fix">
            <div class="dhc-fix-head">
              <strong>${isZh ? '建议修复配置' : 'Recommended DNS Fix'} · ${escHtml(rec.type)} (${escHtml(rec.host)})</strong>
              ${showCopy ? `<button type="button" class="dhc-copy-btn" data-copy-dns="${escHtml(copyVal)}">${isZh ? '复制记录' : 'Copy Record'}</button>` : ''}
            </div>
            <div style="font-family:ui-monospace,SFMono-Regular,Menlo,monospace;word-break:break-all">${escHtml(copyVal)}</div>
            ${rec.note ? `<div style="margin-top:6px;color:var(--muted)">${escHtml(rec.note)}</div>` : ''}
          </div>`;
      }

      return `
        <div class="dhc-check-card">
          <div class="dhc-check-head">
            <h3 class="dhc-check-title">${escHtml(title)}</h3>
            <span class="dhc-pill ${escHtml(chk.status)}">${statusLabel(chk.status)} · ${chk.score}/${chk.maxScore}</span>
          </div>
          <p style="margin:0;font-size:13.5px;color:var(--ink-2)">${escHtml(localizedSummary(key, chk, domain))}</p>
          <pre class="dhc-raw">${escHtml(rawText)}</pre>
          ${fixHtml}
        </div>`;
    };

    const runCheck = async (rawVal) => {
      const val = (rawVal || '').trim();
      if (!val) return;
      input.value = val;
      statusBox.className = 'dhc-status show loading';
      statusBox.textContent = isZh
        ? `正在通过 Cloudflare DNS-over-HTTPS 实时查询 ${val} 的 MX / SPF / DMARC / DKIM 记录…`
        : `Querying live MX, SPF, DMARC, and DKIM records for ${val} via Cloudflare DNS-over-HTTPS...`;
      submitBtn.disabled = true;

      try {
        const resp = await fetch(`/api/domain-check?domain=${encodeURIComponent(val)}`, {
          headers: { Accept: 'application/json' },
        });
        const data = await resp.json();
        if (!resp.ok || !data.ok) {
          statusBox.className = 'dhc-status show error';
          statusBox.textContent = data.error || (isZh ? '域名格式无效或查询失败，请检查输入。' : 'Invalid domain or DNS lookup failed.');
          resultsBox.classList.remove('show');
          return;
        }
        statusBox.className = 'dhc-status';
        scoreRing.className = `dhc-score-ring ${data.grade}`;
        scoreRing.textContent = `${data.score}`;
        scoreTitle.textContent = gradeText(data.grade, data.domain);
        scoreSub.textContent = isZh
          ? `总分 ${data.score}/100（MX ${data.checks.mx.score}/25 · SPF ${data.checks.spf.score}/30 · DMARC ${data.checks.dmarc.score}/30 · DKIM ${data.checks.dkim.score}/15）`
          : `Deliverability Readiness Score: ${data.score}/100 (MX ${data.checks.mx.score}/25 · SPF ${data.checks.spf.score}/30 · DMARC ${data.checks.dmarc.score}/30 · DKIM ${data.checks.dkim.score}/15)`;

        cardsGrid.innerHTML = [
          renderCard('mx', isZh ? '1. MX 邮件交换记录' : '1. MX Mail Routing', data.checks.mx, data.domain),
          renderCard('spf', isZh ? '2. SPF 发件人策略' : '2. SPF Sender Policy', data.checks.spf, data.domain),
          renderCard('dmarc', isZh ? '3. DMARC 认证与报告' : '3. DMARC Policy & Reporting', data.checks.dmarc, data.domain),
          renderCard('dkim', isZh ? '4. DKIM 常见选择器探测' : '4. DKIM Selector Check', data.checks.dkim, data.domain),
        ].join('');

        lastReportText = `${data.domain} DNS Health: ${data.score}/100 | MX:${data.checks.mx.status.toUpperCase()} SPF:${data.checks.spf.status.toUpperCase()} DMARC:${data.checks.dmarc.status.toUpperCase()} DKIM:${data.checks.dkim.status.toUpperCase()} | Checked via https://buyernova.com/tools/domain-health-checker`;
        resultsBox.classList.add('show');
        track('domain_health_check', { domain: data.domain, score: data.score, grade: data.grade });
      } catch {
        statusBox.className = 'dhc-status show error';
        statusBox.textContent = isZh ? '网络请求失败，请稍后重试。' : 'Network error while querying DNS. Please try again.';
        resultsBox.classList.remove('show');
      } finally {
        submitBtn.disabled = false;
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
      const copyBtn = e.target && e.target.closest ? e.target.closest('[data-copy-dns]') : null;
      if (copyBtn) {
        try {
          await navigator.clipboard.writeText(copyBtn.dataset.copyDns);
          const orig = copyBtn.textContent;
          copyBtn.textContent = isZh ? '✓ 已复制' : '✓ Copied';
          setTimeout(() => { copyBtn.textContent = orig; }, 1800);
        } catch {}
      }
    });

    if (copyReportBtn) {
      copyReportBtn.addEventListener('click', async () => {
        if (!lastReportText) return;
        try {
          await navigator.clipboard.writeText(lastReportText);
          const orig = copyReportBtn.textContent;
          copyReportBtn.textContent = isZh ? '✓ 已复制体检摘要' : '✓ Summary Copied';
          setTimeout(() => { copyReportBtn.textContent = orig; }, 1800);
        } catch {}
      });
    }

    const qDomain = new URLSearchParams(window.location.search).get('domain');
    if (qDomain) runCheck(qDomain);
  }

  /* 10. Safe Ramp-Up & 5% Bounce Guardrail Calculator */
  const rampRoot = document.getElementById('bnRampCalc');
  if (rampRoot) {
    const isZh = rampRoot.dataset.zh === '1';
    const elStart = document.getElementById('rampStart');
    const elStep = document.getElementById('rampStep');
    const elBoxes = document.getElementById('rampBoxes');
    const elWeeks = document.getElementById('rampWeeks');
    const elBody = document.getElementById('rampTableBody');
    const elSummary = document.getElementById('rampSummary');

    const recalc = () => {
      const start = Math.max(5, Math.min(100, parseInt(elStart.value, 10) || 30));
      const step = Math.max(0, Math.min(30, parseInt(elStep.value, 10) || 10));
      const boxes = Math.max(1, Math.min(20, parseInt(elBoxes.value, 10) || 1));
      const weeks = Math.max(2, Math.min(8, parseInt(elWeeks.value, 10) || 4));

      let rows = '';
      let totalPeriod = 0;
      for (let w = 1; w <= weeks; w++) {
        const perBoxDay = Math.min(120, start + (w - 1) * step);
        const totalDay = perBoxDay * boxes;
        const weeklyVol = totalDay * 5; // 5 business days/week
        totalPeriod += weeklyVol;
        // 5% hard-bounce pause threshold (minimum 20 sends over 7 days)
        const maxHardBounces = Math.max(1, Math.floor(weeklyVol * 0.05));
        rows += `<tr>
          <td><strong>${isZh ? `第 ${w} 周` : `Week ${w}`}</strong></td>
          <td>${perBoxDay} ${isZh ? '封/天' : '/day'}</td>
          <td>${totalDay} ${isZh ? '封/天' : '/day'}</td>
          <td>${weeklyVol} ${isZh ? '封/周（5 工作日）' : '/week (5 biz days)'}</td>
          <td><span class="dhc-pill warn">${isZh ? `≤ ${maxHardBounces} 封硬退信` : `Stop at > ${maxHardBounces} hard bounces`}</span></td>
        </tr>`;
      }
      elBody.innerHTML = rows;
      const finalDaily = Math.min(120, start + (weeks - 1) * step) * boxes;
      elSummary.textContent = isZh
        ? `按 5 个工作日计算，${weeks} 周稳健养号累计可发送 ${totalPeriod} 封精准 1 对 1 开发信，第 ${weeks} 周日产能达 ${finalDaily} 封。任意 7 天内发满 20 封且硬退信率超过 5%，应立即暂停自动跟进并清洗名单。`
        : `Across ${weeks} weeks (5 business days/week), this conservative schedule sends ${totalPeriod} targeted 1-to-1 outreach emails, reaching ${finalDaily}/day by Week ${weeks}. If rolling 7-day hard bounces exceed 5% (min 20 sends), pause automated follow-ups immediately and re-verify your list.`;
    };

    [elStart, elStep, elBoxes, elWeeks].forEach((el) => {
      if (el) el.addEventListener('input', recalc);
    });
    recalc();
  }

  /* 11. Free B2B Cold Email Deliverability & Spam-Trigger Checker */
  const eccRoot = document.getElementById('bnEmailChecker');
  if (eccRoot) {
    const isZh = eccRoot.dataset.zh === '1';
    const subjectInput = document.getElementById('eccSubject');
    const bodyInput = document.getElementById('eccBody');
    const subjectMeta = document.getElementById('eccSubjectMeta');
    const bodyMeta = document.getElementById('eccBodyMeta');
    const resultsBox = document.getElementById('eccResults');
    const scoreRing = document.getElementById('eccScoreRing');
    const scoreTitle = document.getElementById('eccScoreTitle');
    const scoreSub = document.getElementById('eccScoreSub');
    const metricsBox = document.getElementById('eccMetrics');
    const rulesBox = document.getElementById('eccRules');
    const previewBox = document.getElementById('eccPreview');
    const triggerTagsBox = document.getElementById('eccTriggerTags');
    const checklistBox = document.getElementById('eccChecklist');
    const copyReportBtn = document.getElementById('eccCopyReport');
    const analyzeBtn = document.getElementById('eccAnalyzeBtn');
    const clearBtn = document.getElementById('eccClearBtn');

    const SPAM_TRIGGERS = [
      'free money', '100% guaranteed', '100% free', 'act now', 'buy now',
      'urgent', 'click here', 'limited time offer', 'limited time', 'no risk',
      'risk free', 'risk-free', 'guaranteed results', 'make money fast',
      'double your', 'congratulations', 'order now', 'special promotion',
      'exclusive deal', 'lowest price', 'cash bonus', 'earn extra',
      'no obligation', 'apply now', 'once in a lifetime', 'unbelievable',
      'miracle', 'instant access', 'best price guaranteed', 'free gift',
      'call now', 'wire transfer', 'act immediately', 'winner',
      'huge discount', 'discount code',
    ];

    const SHORTENER_DOMAINS = [
      'bit.ly', 'tinyurl.com', 't.co', 'goo.gl', 'ow.ly', 'is.gd',
      'buff.ly', 'cutt.ly', 'rb.gy', 'shorturl.at', 'rebrand.ly',
    ];

    const SAFE_ACRONYMS = new Set([
      'HTTP', 'HTTPS', 'HTML', 'SMTP', 'DMARC', 'DKIM', 'GDPR', 'PECR', 'CASL',
      'MOQ', 'OEM', 'ODM', 'ISO', 'ROHS', 'REACH', 'ASTM', 'ANSI', 'NEMA', 'IP67',
      'IP68', 'EXW', 'FOB', 'CIF', 'DDP', 'DAP', 'USD', 'EUR', 'GBP', 'RMB',
      'HVAC', 'PTFE', 'EPDM', 'HDPE', 'LDPE', 'PP', 'ABS', 'CNC', 'PCB', 'PCBA',
      'LED', 'OLED', 'RFID', 'ERP', 'CRM', 'SaaS', 'API', 'SDK', 'B2B', 'RFQ',
      'ASAP', 'CE', 'UL', 'FCC', 'FDA', 'SGS', 'BSCI', 'SEDEX', 'TUV',
    ]);

    const PRESETS = {
      risky: {
        subject: 'Re: URGENT!! 100% GUARANTEED LOWEST PRICE FACTORY OFFER $$$',
        body: `Dear Sir/Madam,

ACT NOW for a LIMITED TIME OFFER! We are a leading manufacturer offering HUGE DISCOUNT and 100% FREE samples with NO RISK and GUARANTEED RESULTS!

Click here to see our full catalog: http://bit.ly/factory-deal-2026
Check our promo page: https://tinyurl.com/best-price-99
Or visit our server directly: http://45.33.32.156/catalog.zip

We have been established for 20 years with ISO9001, CE, RoHS, SGS, BSCI, FDA certifications, 50,000 sqm factory, 500 workers, and 80 production lines. We manufacture all kinds of industrial components, consumer goods, packaging, hardware, plastics, electronics, and custom OEM/ODM products at the lowest price in the world. Please find attached catalog.pdf and price-list.zip for your immediate review.

BUY NOW and ORDER NOW to get an EXCLUSIVE DEAL and CASH BONUS on your first wire transfer! This is a ONCE IN A LIFETIME opportunity, so please reply immediately and place an order today!!!

Best regards,
Sales Team`,
      },
      clean: {
        subject: 'CNC aluminum housings for NordWerk Q3 line',
        body: `Hi Lukas,

I noticed NordWerk recently added two compact IP67 enclosures to your industrial sensor catalog on nordwerk.de.

We machine 6061-T6 aluminum housings in Changzhou with +/-0.02 mm tolerance and 200-unit pilot runs for European sensor brands. Most teams use us as a secondary supplier when local lead times stretch past 6 weeks.

Would it be useful if I sent a 1-page tolerance and lead-time spec sheet for your Q3 review?

Best regards,
Hannah Lin
Export Engineer, Precision Metal Co.
https://precisionmetal.example/specs
Reply "no" if this is not relevant and I will not follow up.`,
      },
    };

    const escHtml = (s) => String(s || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');

    const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

    const countWords = (text) => {
      const s = String(text || '').trim();
      if (!s) return 0;
      const cjk = s.match(/[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]/g) || [];
      const nonCjk = s.replace(/[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]/g, ' ');
      const latin = nonCjk.trim() ? nonCjk.trim().split(/\s+/).filter(Boolean).length : 0;
      return latin + Math.ceil(cjk.length / 2);
    };

    const extractUrls = (text) => {
      const matches = String(text || '').match(/\b(?:https?:\/\/|www\.)[^\s<>"')]+/gi) || [];
      return matches.map((raw) => {
        const cleaned = raw.replace(/[.,;:!?]+$/, '');
        const normalized = /^https?:\/\//i.test(cleaned) ? cleaned : `https://${cleaned}`;
        let host = '';
        try { host = new URL(normalized).hostname.toLowerCase(); } catch {}
        const isIp = /^\d{1,3}(?:\.\d{1,3}){3}$/.test(host) || (/^\[?[0-9a-f:]+\]?$/i.test(host) && host.includes(':'));
        const isShortener = SHORTENER_DOMAINS.some((d) => host === d || host.endsWith(`.${d}`));
        return { raw: cleaned, host, isIp, isShortener };
      });
    };

    const findAllCaps = (text) => {
      const tokens = String(text || '').match(/\b[A-Z]{4,}\b/g) || [];
      return tokens.filter((w) => !SAFE_ACRONYMS.has(w));
    };

    const findSpamMatches = (text) => {
      const s = String(text || '');
      if (!s.trim()) return [];
      const out = [];
      for (const phrase of SPAM_TRIGGERS) {
        const re = new RegExp(`(?<![a-z0-9])${escRe(phrase)}(?![a-z0-9])`, 'gi');
        const found = s.match(re);
        if (found && found.length) out.push({ phrase, count: found.length, sample: found[0] });
      }
      return out;
    };

    const analyze = (subject, body) => {
      const subj = String(subject || '').trim();
      const content = String(body || '').trim();
      const fullText = `${subj}\n${content}`.trim();
      const subjectChars = subj.length;
      const subjectWords = countWords(subj);
      const bodyWords = countWords(content);
      const paragraphs = content ? content.split(/\n\s*\n+/).map((p) => p.trim()).filter(Boolean) : [];
      const longestParagraphWords = paragraphs.reduce((m, p) => Math.max(m, countWords(p)), 0);

      // 1. Subject (20)
      let subjectScore = 20;
      const subjectIssues = [];
      if (!subj) {
        subjectScore = 0;
        subjectIssues.push({ code: 'subject_empty', severity: 'fail' });
      } else {
        if (subjectWords < 3 || subjectWords > 8 || subjectChars > 50) {
          subjectScore -= subjectChars > 65 || subjectWords > 10 ? 7 : 4;
          subjectIssues.push({ code: subjectWords < 3 ? 'subject_too_short' : 'subject_too_long', severity: subjectChars > 65 ? 'fail' : 'warn' });
        }
        const subjCaps = findAllCaps(subj);
        const letters = subj.replace(/[^a-zA-Z]/g, '');
        const upperRatio = letters.length >= 6 ? letters.replace(/[^A-Z]/g, '').length / letters.length : 0;
        if (subjCaps.length >= 2 || upperRatio > 0.55) {
          subjectScore -= 6;
          subjectIssues.push({ code: 'subject_all_caps', severity: 'fail' });
        }
        if (/[!?]{2,}|\${2,}|!!|\$\$/.test(subj)) {
          subjectScore -= 5;
          subjectIssues.push({ code: 'subject_punctuation', severity: 'fail' });
        }
        if (/^(?:re|fwd|fw)\s*:/i.test(subj)) {
          subjectScore -= 6;
          subjectIssues.push({ code: 'subject_deceptive_prefix', severity: 'fail' });
        }
      }
      subjectScore = Math.max(0, Math.min(20, subjectScore));

      // 2. Length & Scannability (20)
      let lengthScore = 20;
      const lengthIssues = [];
      if (!content) {
        lengthScore = 0;
        lengthIssues.push({ code: 'body_empty', severity: 'fail' });
      } else {
        if (bodyWords < 25) {
          lengthScore -= 10;
          lengthIssues.push({ code: 'body_too_short', severity: 'warn' });
        } else if (bodyWords < 50) {
          lengthScore -= 4;
          lengthIssues.push({ code: 'body_slightly_short', severity: 'warn' });
        } else if (bodyWords > 180) {
          lengthScore -= 12;
          lengthIssues.push({ code: 'body_wall_of_text', severity: 'fail' });
        } else if (bodyWords > 125) {
          lengthScore -= 5;
          lengthIssues.push({ code: 'body_slightly_long', severity: 'warn' });
        }
        if (longestParagraphWords > 85) {
          lengthScore -= 5;
          lengthIssues.push({ code: 'paragraph_too_dense', severity: 'warn' });
        }
      }
      lengthScore = Math.max(0, Math.min(20, lengthScore));

      // 3. Spam-Trigger Risk (25)
      let spamScore = 25;
      const spamIssues = [];
      const matchedTriggers = findSpamMatches(fullText);
      const bodyCaps = findAllCaps(content);
      const exclCount = (content.match(/!/g) || []).length;
      if (!fullText) {
        spamScore = 0;
        spamIssues.push({ code: 'spam_no_content', severity: 'fail' });
      } else {
        if (matchedTriggers.length > 0) {
          spamScore -= Math.min(22, matchedTriggers.length * 6);
          spamIssues.push({ code: 'spam_triggers_found', severity: matchedTriggers.length >= 2 ? 'fail' : 'warn', count: matchedTriggers.length });
        }
        if (bodyCaps.length >= 3) {
          spamScore -= 5;
          spamIssues.push({ code: 'body_all_caps', severity: 'warn', words: bodyCaps.slice(0, 6) });
        }
        if (exclCount >= 3) {
          spamScore -= 4;
          spamIssues.push({ code: 'excessive_exclamations', severity: 'warn', count: exclCount });
        }
      }
      spamScore = Math.max(0, Math.min(25, spamScore));

      // 4. Links & Attachments (20)
      let linksScore = 20;
      const linkIssues = [];
      const urls = extractUrls(fullText);
      const shortenerUrls = urls.filter((u) => u.isShortener);
      const ipUrls = urls.filter((u) => u.isIp);
      const attachmentMention = /\b(?:attached|attachment|see attached|find attached)\b.*\b(?:\.pdf|\.zip|\.rar|\.exe|\.docx?|catalog|price\s*list|brochure)\b|\b(?:\.zip|\.rar|\.exe)\b/i.test(content);
      if (!fullText) {
        linksScore = 0;
        linkIssues.push({ code: 'links_no_content', severity: 'fail' });
      } else {
        if (urls.length > 2) {
          linksScore -= 10;
          linkIssues.push({ code: 'too_many_links', severity: 'fail', count: urls.length });
        } else if (urls.length === 2) {
          linksScore -= 5;
          linkIssues.push({ code: 'multiple_links', severity: 'warn', count: urls.length });
        }
        if (shortenerUrls.length > 0) {
          linksScore -= 10;
          linkIssues.push({ code: 'url_shortener', severity: 'fail', hosts: shortenerUrls.map((u) => u.host) });
        }
        if (ipUrls.length > 0) {
          linksScore -= 12;
          linkIssues.push({ code: 'raw_ip_link', severity: 'fail', urls: ipUrls.map((u) => u.raw) });
        }
        if (attachmentMention) {
          linksScore -= 5;
          linkIssues.push({ code: 'cold_attachment', severity: 'warn' });
        }
      }
      linksScore = Math.max(0, Math.min(20, linksScore));

      // 5. Personalization & CTA (15)
      let ctaScore = 0;
      const ctaIssues = [];
      const hasGenericGreeting = /\b(?:dear sir\/madam|dear sir or madam|to whom it may concern|dear friend|dear valued customer)\b/i.test(content);
      const hasPersonalGreeting = /(?:^|\n)\s*(?:hi|hello|dear|good morning|good afternoon)\s+(?!sir|madam|friend|team|all\b)[A-Z][a-z]{1,20}\b|\{\{[^}]+\}\}|\[(?:name|first\s*name|company|brand)\]/i.test(content);
      const hasBuyerContext = /\b(?:noticed|saw your|your website|your catalog|your store|your line|your team|your product|your range|on\s+[a-z0-9-]+\.[a-z]{2,})\b/i.test(content);
      const hasQuestion = /\?/.test(content);
      const hasLowFrictionCta = /\b(?:would it be useful|worth a quick|open to|can i send|happy to share|should i send|mind if i send|interested in seeing|would you like me to send|make sense to)\b/i.test(content);
      const hasHardSell = /\b(?:buy now|order now|place an order|wire transfer|reply immediately|act now|pay today)\b/i.test(content);

      if (!content) {
        ctaScore = 0;
        ctaIssues.push({ code: 'cta_no_content', severity: 'fail' });
      } else {
        if (hasGenericGreeting) {
          ctaIssues.push({ code: 'generic_greeting', severity: 'fail' });
        } else if (hasPersonalGreeting || hasBuyerContext) {
          ctaScore += hasPersonalGreeting && hasBuyerContext ? 8 : 6;
        } else {
          ctaScore += 2;
          ctaIssues.push({ code: 'missing_personalization', severity: 'warn' });
        }
        if (hasHardSell) {
          ctaIssues.push({ code: 'hard_sell_cta', severity: 'fail' });
        } else if (hasQuestion && hasLowFrictionCta) {
          ctaScore += 7;
        } else if (hasQuestion) {
          ctaScore += 5;
        } else {
          ctaScore += 1;
          ctaIssues.push({ code: 'missing_clear_question', severity: 'warn' });
        }
      }
      ctaScore = Math.max(0, Math.min(15, ctaScore));

      const score = subjectScore + lengthScore + spamScore + linksScore + ctaScore;
      const grade = score >= 80 ? 'ready' : score >= 55 ? 'needs_attention' : 'at_risk';

      return {
        score,
        grade,
        stats: { subjectChars, subjectWords, bodyWords, paragraphCount: paragraphs.length, linkCount: urls.length, spamMatchCount: matchedTriggers.length },
        matchedTriggers,
        urls,
        checks: {
          subject: { score: subjectScore, max: 20, status: subjectScore >= 16 ? 'pass' : subjectScore >= 10 ? 'warn' : 'fail', issues: subjectIssues },
          length: { score: lengthScore, max: 20, status: lengthScore >= 16 ? 'pass' : lengthScore >= 10 ? 'warn' : 'fail', issues: lengthIssues },
          spam: { score: spamScore, max: 25, status: spamScore >= 20 ? 'pass' : spamScore >= 12 ? 'warn' : 'fail', issues: spamIssues },
          links: { score: linksScore, max: 20, status: linksScore >= 16 ? 'pass' : linksScore >= 10 ? 'warn' : 'fail', issues: linkIssues },
          cta: { score: ctaScore, max: 15, status: ctaScore >= 12 ? 'pass' : ctaScore >= 7 ? 'warn' : 'fail', issues: ctaIssues },
        },
      };
    };

    const issueText = (issue) => {
      const map = isZh ? {
        subject_empty: '请填写邮件主题行。',
        subject_too_short: '主题行偏短（建议 3-7 个词），缺少具体业务语境。',
        subject_too_long: '主题行过长（建议 3-7 个词且 ≤50 字符），移动端易被截断。',
        subject_all_caps: '主题行包含过多全大写字母（ALL CAPS），易触发垃圾箱过滤。',
        subject_punctuation: '主题行含连用感叹号（!!）或美元符号（$$），典型促销垃圾特征。',
        subject_deceptive_prefix: '首封开发信请勿伪造 Re: 或 Fwd: 前缀，极易导致买家投诉标记垃圾。',
        body_empty: '请粘贴邮件正文内容。',
        body_too_short: '正文过短（<25 词），缺乏足够的专业信息让买家回复。',
        body_slightly_short: '正文略短（<50 词），可补充 1 句具体工艺/交期优势。',
        body_slightly_long: '正文略长（126-180 词），建议精简至 50-125 词提升移动端阅读率。',
        body_wall_of_text: '正文超过 180 词形成「文字墙」，首次联系海外买家回复率会显著下降。',
        paragraph_too_dense: '存在超过 85 词的长段落，请拆分为 2-3 行短段落。',
        spam_no_content: '输入内容后自动扫描垃圾触发词。',
        spam_triggers_found: `检测到 ${issue.count} 个高风险促销/垃圾触发词，请替换下方高亮短语。`,
        body_all_caps: `正文存在多处全大写词（${(issue.words || []).join(', ')}），请改回正常大小写。`,
        excessive_exclamations: `正文感叹号过多（${issue.count} 次），建议首封开发信控制在 0-1 个。`,
        links_no_content: '输入内容后自动检测链接与附件卫生。',
        multiple_links: `检测到 ${issue.count} 个外部链接，建议首封开发信只保留 0-1 个官网链接。`,
        too_many_links: `检测到 ${issue.count} 个外部链接，多链接首封邮件极易进入促销或垃圾箱。`,
        url_shortener: `检测到短链接域名（${(issue.hosts || []).join(', ')}），企业邮件网关常直接拦截短链。`,
        raw_ip_link: '检测到裸 IP 链接，几乎必定被企业邮箱安全网关拒收。',
        cold_attachment: '首封陌生开发信提及附件（PDF/ZIP 等），建议等买家回复后再发目录。',
        cta_no_content: '输入内容后评估个性化与低门槛行动号召。',
        generic_greeting: '使用了「Dear Sir/Madam」类群发称呼，建议改为买家姓名或具体公司名。',
        missing_personalization: '缺少明确的买家称呼或具体产品/官网观察细节，容易像群发模板。',
        hard_sell_cta: '包含强推成交词（Buy now / Order now / Wire transfer），首封建议改为低门槛提问。',
        missing_clear_question: '缺少 1 个清晰的低门槛问句（例如是否方便发 1 页规格表）。',
      } : {
        subject_empty: 'Add a subject line to analyze.',
        subject_too_short: 'Subject is very short (aim for 3-7 words) and may lack clear context.',
        subject_too_long: 'Subject is too long (aim for 3-7 words and <=50 characters so mobile inboxes do not truncate it).',
        subject_all_caps: 'Avoid ALL CAPS shouting in the subject line; spam filters flag uppercase subjects.',
        subject_punctuation: 'Remove repeated exclamation marks (!!) or currency symbols ($$) from the subject.',
        subject_deceptive_prefix: 'Remove deceptive Re: or Fwd: prefixes on first-touch emails to prevent spam complaints.',
        body_empty: 'Paste your email body to analyze.',
        body_too_short: 'Body is under 25 words. Add brief buyer context and one concrete capability.',
        body_slightly_short: 'Body is slightly short (<50 words). Aim for 50-125 words for first-touch B2B emails.',
        body_slightly_long: 'Body is slightly long (126-180 words). Trimming to 50-125 words improves reply rates.',
        body_wall_of_text: 'Wall of text detected (>180 words). Busy B2B buyers skip long first-touch pitches.',
        paragraph_too_dense: 'One paragraph exceeds 85 words. Break it into short 2-3 line paragraphs.',
        spam_no_content: 'Paste copy to scan for spam-trigger phrases.',
        spam_triggers_found: `Found ${issue.count} high-risk promotional or spam-trigger phrase(s). Rewrite the highlighted words below.`,
        body_all_caps: `Multiple ALL CAPS words in body (${(issue.words || []).join(', ')}). Use normal sentence case.`,
        excessive_exclamations: `Too many exclamation marks (${issue.count}). Keep B2B first-touch copy calm (0-1 max).`,
        links_no_content: 'Paste copy to inspect links and attachments.',
        multiple_links: `Found ${issue.count} external links. Keep first-touch emails to 0-1 plain domain link.`,
        too_many_links: `Found ${issue.count} external links. Multiple links in a first touch heavily trigger junk filters.`,
        url_shortener: `URL shortener detected (${(issue.hosts || []).join(', ')}). Corporate mail gateways routinely block shortened links.`,
        raw_ip_link: 'Raw IP URL detected. Enterprise spam filters treat bare IP links as phishing.',
        cold_attachment: 'Avoid sending or promising .zip/.pdf catalog attachments on the first touch. Share after the buyer replies.',
        cta_no_content: 'Paste copy to check buyer personalization and CTA friction.',
        generic_greeting: 'Generic greeting ("Dear Sir/Madam") signals a mass template. Use the buyer name or company.',
        missing_personalization: 'Add concrete buyer context (their product line, catalog, or website) so it reads like a real 1-to-1 email.',
        hard_sell_cta: 'Hard-sell phrasing ("buy now", "order now", "wire transfer") hurts trust. Ask a low-friction question instead.',
        missing_clear_question: 'End with one simple question (e.g. asking permission to send a 1-page spec sheet).',
      };
      return map[issue.code] || issue.code;
    };

    const highlightCopy = (text, triggers, urls) => {
      const riskyTokens = [
        ...triggers.map((t) => t.phrase),
        ...urls.filter((u) => u.isShortener || u.isIp).map((u) => u.raw),
      ].filter(Boolean);
      if (!riskyTokens.length) return escHtml(text);
      // Sort longest first so multi-word phrases match before substrings
      const unique = Array.from(new Set(riskyTokens)).sort((a, b) => b.length - a.length);
      const re = new RegExp(`(${unique.map(escRe).join('|')})`, 'gi');
      return text.split(re).map((part, idx) => (
        idx % 2 === 1 ? `<mark class="ecc-mark">${escHtml(part)}</mark>` : escHtml(part)
      )).join('');
    };

    let lastSummary = '';
    let debounceTimer = null;

    const render = (trackEvent) => {
      const subj = subjectInput.value || '';
      const body = bodyInput.value || '';
      const res = analyze(subj, body);

      subjectMeta.textContent = isZh
        ? `${res.stats.subjectWords} 词 · ${res.stats.subjectChars} 字符（建议 3-7 词 / ≤50 字符）`
        : `${res.stats.subjectWords} words · ${res.stats.subjectChars} chars (target: 3-7 words / <=50 chars)`;
      bodyMeta.textContent = isZh
        ? `${res.stats.bodyWords} 词（首次开发信建议 50-125 词）`
        : `${res.stats.bodyWords} words (target: 50-125 words)`;

      scoreRing.textContent = String(res.score);
      scoreRing.className = `dhc-score-ring ${res.grade}`;

      if (res.grade === 'ready') {
        scoreTitle.textContent = isZh ? `文案送达就绪（${res.score}/100）` : `Inbox & Reply Ready (${res.score}/100)`;
        scoreSub.textContent = isZh
          ? '您的首封开发信简洁、无促销敏感词且低门槛，适合通过合规企业邮箱按 30 封/天节奏发送。'
          : 'Clean, concise, and low-friction. Pair this copy with verified DNS records and a 30/day (+10/week) sending schedule.';
      } else if (res.grade === 'needs_attention') {
        scoreTitle.textContent = isZh ? `有优化空间（${res.score}/100）` : `Needs Polish (${res.score}/100)`;
        scoreSub.textContent = isZh
          ? '整体尚可，但存在影响打开率或触发过滤的细节，建议按下方清单微调。'
          : 'Decent foundation, but a few friction points could lower reply rates or trigger spam filters. Fix the yellow/red items below.';
      } else {
        scoreTitle.textContent = isZh ? `高垃圾箱风险（${res.score}/100）` : `High Spam-Filter Risk (${res.score}/100)`;
        scoreSub.textContent = isZh
          ? '检测到多项高风险促销词、链接或格式问题，直接发送极易进垃圾箱，请先修改再发。'
          : 'Multiple spam triggers, link issues, or aggressive sales signals detected. Rewrite the highlighted items before sending.';
      }

      metricsBox.innerHTML = [
        { label: isZh ? '主题字符数' : 'Subject Length', val: `${res.stats.subjectChars} ${isZh ? '字符' : 'chars'}` },
        { label: isZh ? '正文字数' : 'Body Words', val: `${res.stats.bodyWords} ${isZh ? '词' : 'words'}` },
        { label: isZh ? '垃圾触发词' : 'Spam Triggers', val: String(res.stats.spamMatchCount) },
        { label: isZh ? '外部链接数' : 'External Links', val: String(res.stats.linkCount) },
      ].map((m) => `<div class="ecc-metric"><div class="ecc-metric-label">${m.label}</div><div class="ecc-metric-val">${m.val}</div></div>`).join('');

      const pillLabel = (st) => {
        if (st === 'pass') return isZh ? '✓ 通过' : '✓ Pass';
        if (st === 'warn') return isZh ? '⚠ 优化' : '⚠ Warn';
        return isZh ? '✕ 需修复' : '✕ Fix';
      };

      const ruleDefs = [
        { key: 'subject', title: isZh ? '1. 主题行健康度' : '1. Subject Line Health', passMsg: isZh ? '长度适中，无全大写、无夸张符号、无伪造 Re:/Fwd:。' : 'Concise length, no ALL CAPS, no spammy punctuation, no fake Re:/Fwd:.' },
        { key: 'length', title: isZh ? '2. 字数与可读性' : '2. Word Count & Scannability', passMsg: isZh ? '篇幅精准控制在 50-125 词黄金区间，段落清晰易扫读。' : 'Right in the 50-125 word sweet spot with clean, scannable paragraphs.' },
        { key: 'spam', title: isZh ? '3. 垃圾词与促销风险' : '3. Spam-Trigger & Promotional Risk', passMsg: isZh ? '未命中高风险促销垃圾短语，语气自然专业。' : 'Zero high-risk promotional or spam-trigger phrases detected.' },
        { key: 'links', title: isZh ? '4. 链接与附件卫生' : '4. Links, Attachments & Tracking Hygiene', passMsg: isZh ? '外链数量克制（0-1 个），无短链接、无裸 IP 与冷附件风险。' : 'Clean link hygiene (0-1 link), no URL shorteners, raw IP links, or risky cold attachments.' },
        { key: 'cta', title: isZh ? '5. 个性化与低门槛 CTA' : '5. Personalization & Low-Friction CTA', passMsg: isZh ? '具备明确买家语境，并以单一低门槛问句自然收尾。' : 'Specific buyer context with a single clear, low-friction question.', wide: true },
      ];

      rulesBox.innerHTML = ruleDefs.map((r) => {
        const chk = res.checks[r.key];
        const bodyHtml = chk.issues.length
          ? `<ul class="ecc-issue-list">${chk.issues.map((i) => `<li>${escHtml(issueText(i))}</li>`).join('')}</ul>`
          : `<p style="margin:0;font-size:13px;color:var(--muted)">${escHtml(r.passMsg)}</p>`;
        return `<div class="ecc-rule-card${r.wide ? ' wide' : ''}">
          <div class="dhc-check-head">
            <h3 class="dhc-check-title">${r.title}</h3>
            <div style="display:flex;align-items:center;gap:8px">
              <span class="ecc-rule-pts">${chk.score}/${chk.max}</span>
              <span class="dhc-pill ${chk.status}">${pillLabel(chk.status)}</span>
            </div>
          </div>
          ${bodyHtml}
        </div>`;
      }).join('');

      // Highlighted copy preview
      const combined = subj || body
        ? `${isZh ? '主题：' : 'Subject: '}${subj}\n\n${body}`
        : (isZh ? '在上方粘贴您的开发信主题与正文，系统将实时高亮所有垃圾触发词与风险链接。' : 'Paste your subject line and email body above to see exact spam-trigger phrases and risky links highlighted.');
      previewBox.innerHTML = highlightCopy(combined, res.matchedTriggers, res.urls);

      if (res.matchedTriggers.length) {
        triggerTagsBox.innerHTML = res.matchedTriggers
          .map((t) => `<span class="ecc-trigger-tag">${escHtml(t.phrase)}${t.count > 1 ? ` ×${t.count}` : ''}</span>`)
          .join('');
      } else {
        triggerTagsBox.innerHTML = `<span class="dhc-pill pass">${isZh ? '✓ 未命中高风险垃圾触发词' : '✓ 0 spam-trigger phrases matched'}</span>`;
      }

      // Live actionable checklist
      const items = [];
      ruleDefs.forEach((r) => {
        const chk = res.checks[r.key];
        if (!chk.issues.length) {
          items.push({ status: 'pass', text: `${r.title}: ${r.passMsg}` });
        } else {
          chk.issues.forEach((iss) => {
            items.push({ status: iss.severity === 'fail' ? 'fail' : 'warn', text: issueText(iss) });
          });
        }
      });
      checklistBox.innerHTML = items.map((it) => `
        <li class="ecc-check-item">
          <span class="dhc-pill ${it.status}" style="flex-shrink:0">${pillLabel(it.status)}</span>
          <span>${escHtml(it.text)}</span>
        </li>`).join('');

      lastSummary = `BuyerNova Cold Email Score: ${res.score}/100 (${res.grade}) | Subject:${res.checks.subject.score}/20 Length:${res.checks.length.score}/20 Spam:${res.checks.spam.score}/25 Links:${res.checks.links.score}/20 CTA:${res.checks.cta.score}/15 | Triggers:${res.stats.spamMatchCount} | Checked via https://buyernova.com/tools/cold-email-deliverability-checker`;
      resultsBox.classList.add('show');

      if (trackEvent) {
        track('email_deliverability_check', {
          score: res.score,
          grade: res.grade,
          triggers: res.stats.spamMatchCount,
          words: res.stats.bodyWords,
        });
      }
    };

    const scheduleRender = () => {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(() => render(false), 120);
    };

    subjectInput.addEventListener('input', scheduleRender);
    bodyInput.addEventListener('input', scheduleRender);

    if (analyzeBtn) {
      analyzeBtn.addEventListener('click', () => {
        render(true);
        resultsBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      });
    }

    if (clearBtn) {
      clearBtn.addEventListener('click', () => {
        subjectInput.value = '';
        bodyInput.value = '';
        render(false);
        subjectInput.focus();
      });
    }

    eccRoot.addEventListener('click', (e) => {
      const btn = e.target && e.target.closest ? e.target.closest('[data-ecc-preset]') : null;
      if (!btn) return;
      const preset = PRESETS[btn.dataset.eccPreset];
      if (!preset) return;
      subjectInput.value = preset.subject;
      bodyInput.value = preset.body;
      render(true);
    });

    if (copyReportBtn) {
      copyReportBtn.addEventListener('click', async () => {
        if (!lastSummary) return;
        try {
          await navigator.clipboard.writeText(lastSummary);
          const orig = copyReportBtn.textContent;
          copyReportBtn.textContent = isZh ? '✓ 已复制评分摘要' : '✓ Summary Copied';
          setTimeout(() => { copyReportBtn.textContent = orig; }, 1800);
        } catch {}
      });
    }

    // Preload the risky preset on first visit so users immediately see live red highlights and can compare with Clean B2B Draft
    subjectInput.value = PRESETS.risky.subject;
    bodyInput.value = PRESETS.risky.body;
    render(false);
  }

  /* 12. Free Online SPF & DMARC DNS Record Generator */
  const dgRoot = document.getElementById('bnDnsGen');
  if (dgRoot) {
    const isZh = dgRoot.dataset.zh === '1';
    const domainInput = document.getElementById('dgDomain');
    const ruaInput = document.getElementById('dgRua');
    const spfPolicySelect = document.getElementById('dgSpfPolicy');
    const dmarcPolicySelect = document.getElementById('dgDmarcPolicy');
    const pctInput = document.getElementById('dgPct');
    const customIncInput = document.getElementById('dgCustomIncludes');
    const customIp4Input = document.getElementById('dgCustomIp4');
    const providerBoxes = Array.from(dgRoot.querySelectorAll('input[name="dgProvider"]'));

    const spfHostEl = document.getElementById('dgSpfHost');
    const spfValEl = document.getElementById('dgSpfVal');
    const spfWarnEl = document.getElementById('dgSpfWarnings');
    const spfCopyBtn = document.getElementById('dgCopySpf');

    const dmarcHostEl = document.getElementById('dgDmarcHost');
    const dmarcValEl = document.getElementById('dgDmarcVal');
    const dmarcWarnEl = document.getElementById('dgDmarcWarnings');
    const dmarcCopyBtn = document.getElementById('dgCopyDmarc');

    const copyBothBtn = document.getElementById('dgCopyBoth');
    const lookupBadge = document.getElementById('dgLookupBadge');
    const lookupText = document.getElementById('dgLookupText');
    const lookupFill = document.getElementById('dgLookupFill');
    const dkimHintsEl = document.getElementById('dgDkimHints');
    const testLiveLink = document.getElementById('dgTestLiveLink');

    const PROVIDERS = {
      tencent: {
        nameEn: 'Tencent Exmail',
        nameZh: '腾讯企业邮',
        include: 'spf.mail.qq.com',
        estimatedLookups: 3,
        dkimEn: 'Tencent Exmail: Enable DKIM in Admin -> Domain Management -> DKIM.',
        dkimZh: '腾讯企业邮：在管理后台「我的企业 -> 域名管理 -> DKIM」开启并添加 TXT 记录。',
      },
      alibaba: {
        nameEn: 'Alibaba Mail',
        nameZh: '阿里企业邮',
        include: 'spf.mxhichina.com',
        estimatedLookups: 2,
        dkimEn: 'Alibaba Mail: Enable DKIM in Admin -> Security -> DKIM Settings.',
        dkimZh: '阿里企业邮：在管理后台「安全管理 -> DKIM 设置」生成并发布 TXT 公钥。',
      },
      google: {
        nameEn: 'Google Workspace',
        nameZh: 'Google Workspace',
        include: '_spf.google.com',
        estimatedLookups: 4,
        dkimEn: 'Google Workspace: Generate a 2048-bit key in Admin -> Apps -> Gmail -> Authenticate email.',
        dkimZh: 'Google Workspace：在管理控制台「应用 -> Gmail -> 验证电子邮件」生成 2048 位 DKIM 密钥。',
      },
      microsoft: {
        nameEn: 'Microsoft 365',
        nameZh: 'Microsoft 365',
        include: 'spf.protection.outlook.com',
        estimatedLookups: 2,
        dkimEn: 'Microsoft 365: Publish selector1 and selector2 CNAME records in Defender -> DKIM.',
        dkimZh: 'Microsoft 365：在 Defender「DKIM」中发布 selector1 与 selector2 两条 CNAME 记录。',
      },
      zoho: {
        nameEn: 'Zoho Mail',
        nameZh: 'Zoho Mail',
        include: 'zoho.com',
        estimatedLookups: 2,
        dkimEn: 'Zoho Mail: Add a selector in Admin -> Domains -> Email Configuration -> DKIM.',
        dkimZh: 'Zoho Mail：在管理后台「Domains -> Email Configuration -> DKIM」添加选择器。',
      },
      feishu: {
        nameEn: 'Feishu / Lark Mail',
        nameZh: '飞书邮箱 (Lark)',
        include: '_spf.larksuite.com',
        estimatedLookups: 2,
        dkimEn: 'Feishu / Lark Mail: Enable DKIM in Admin -> Workplace -> Mail -> Domain Management.',
        dkimZh: '飞书邮箱：在管理后台「工作台 -> 邮箱 -> 域名管理」开启 DKIM 签名。',
      },
    };

    const DOMAIN_RE = /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/i;
    const SPF_INC_RE = /^(?:_?[a-z0-9](?:[a-z0-9_-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/i;
    const EMAIL_RE = /^[a-z0-9._%+-]+@(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/i;

    const escHtml = (s) => String(s || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');

    const normalizeDomain = (raw) => {
      let s = String(raw || '').trim().toLowerCase();
      if (!s) return '';
      if (s.includes('@')) s = s.split('@').pop();
      s = s.replace(/^https?:\/\//i, '');
      s = s.split(/[/?#]/)[0].split(':')[0].replace(/^\.+|\.+$/g, '');
      return s;
    };

    const isValidIpv4OrCidr = (raw) => {
      const parts = String(raw || '').trim().split('/');
      if (parts.length > 2) return false;
      const octets = parts[0].split('.');
      if (octets.length !== 4) return false;
      for (const o of octets) {
        if (!/^\d{1,3}$/.test(o) || Number(o) > 255) return false;
      }
      if (parts.length === 2) {
        if (!/^\d{1,2}$/.test(parts[1]) || Number(parts[1]) > 32) return false;
      }
      return true;
    };

    const splitTokens = (val) => String(val || '').split(/[\s,;]+/).map((t) => t.trim()).filter(Boolean);

    let lastSpf = '';
    let lastDmarc = '';
    let lastDomain = 'yourdomain.com';

    const render = () => {
      const rawDom = normalizeDomain(domainInput.value);
      const validDom = Boolean(rawDom && rawDom.length <= 253 && DOMAIN_RE.test(rawDom));
      const displayDom = validDom ? rawDom : 'yourdomain.com';
      lastDomain = displayDom;

      const selectedIds = [];
      providerBoxes.forEach((cb) => {
        const label = cb.closest('.dg-provider-opt');
        if (label) label.classList.toggle('checked', cb.checked);
        if (cb.checked && PROVIDERS[cb.value]) selectedIds.push(cb.value);
      });

      const includes = [];
      const seenInc = new Set();
      let estLookups = 0;

      selectedIds.forEach((id) => {
        const p = PROVIDERS[id];
        if (!seenInc.has(p.include)) {
          seenInc.add(p.include);
          includes.push(p.include);
          estLookups += p.estimatedLookups;
        }
      });

      const invalidInc = [];
      splitTokens(customIncInput.value).forEach((tok) => {
        const cleaned = tok.toLowerCase().replace(/^include:/i, '').replace(/^\.+|\.+$/g, '');
        if (!cleaned) return;
        if (!SPF_INC_RE.test(cleaned)) {
          invalidInc.push(tok);
          return;
        }
        if (!seenInc.has(cleaned)) {
          seenInc.add(cleaned);
          includes.push(cleaned);
          estLookups += 1;
        }
      });

      const ip4s = [];
      const seenIp4 = new Set();
      const invalidIp4 = [];
      splitTokens(customIp4Input.value).forEach((tok) => {
        const cleaned = tok.replace(/^ip4:/i, '').trim();
        if (!cleaned) return;
        if (!isValidIpv4OrCidr(cleaned)) {
          invalidIp4.push(tok);
          return;
        }
        if (!seenIp4.has(cleaned)) {
          seenIp4.add(cleaned);
          ip4s.push(cleaned);
        }
      });

      const spfPolicy = spfPolicySelect.value === '-all' ? '-all' : '~all';
      const mechanisms = [
        ...includes.map((inc) => `include:${inc}`),
        ...ip4s.map((ip) => `ip4:${ip}`),
      ];
      const spfVal = ['v=spf1', ...mechanisms, spfPolicy].join(' ');
      lastSpf = spfVal;

      const lookupStatus = (includes.length > 10 || estLookups > 10)
        ? 'fail'
        : (estLookups >= 8 ? 'warn' : 'pass');

      // Update RFC 7208 lookup meter
      const pctWidth = Math.min(100, Math.round((estLookups / 10) * 100));
      lookupFill.style.width = `${Math.max(4, pctWidth)}%`;
      lookupFill.className = `dg-meter-fill ${lookupStatus}`;
      lookupBadge.className = `dhc-pill ${lookupStatus}`;
      lookupBadge.textContent = isZh
        ? (lookupStatus === 'fail' ? `超限 (${estLookups}/10)` : lookupStatus === 'warn' ? `偏高 (${estLookups}/10)` : `安全 (${estLookups}/10)`)
        : (lookupStatus === 'fail' ? `Limit Exceeded (${estLookups}/10)` : lookupStatus === 'warn' ? `Near Limit (${estLookups}/10)` : `Safe (${estLookups}/10)`);
      lookupText.textContent = isZh
        ? `当前包含 ${includes.length} 条 include 机制，预估总 DNS 查询次数约 ${estLookups} / 10（RFC 7208 硬性上限为 10 次；ip4 不消耗 DNS 查询）。`
        : `${includes.length} include mechanism(s), estimated ${estLookups} / 10 total DNS lookups (RFC 7208 hard limit is 10; ip4 blocks use 0 lookups).`;

      spfHostEl.textContent = `@ (${displayDom})`;
      spfValEl.textContent = spfVal;

      const spfWarns = [];
      if (mechanisms.length === 0) {
        spfWarns.push({
          cls: 'warn',
          msg: isZh
            ? '未选择任何发件服务商或自定义 include/IPv4。请至少勾选 1 个企业邮箱服务商。'
            : 'No mail providers or custom includes selected yet. Select at least one sending provider above.',
        });
      }
      if (lookupStatus === 'fail') {
        spfWarns.push({
          cls: 'fail',
          msg: isZh
            ? `RFC 7208 警告：预估 DNS 查询次数已达 ${estLookups} 次（超过 10 次上限），收件服务器会返回 PermError 导致 SPF 失效！请移除未使用的服务商，或用 ip4 地址替代部分 include。`
            : `RFC 7208 Warning: Estimated DNS lookups (${estLookups}) exceed the 10-lookup limit. Receiving servers return PermError and fail SPF. Remove unused providers or replace includes with ip4 blocks.`,
        });
      } else if (lookupStatus === 'warn') {
        spfWarns.push({
          cls: 'warn',
          msg: isZh
            ? `提示：预估 DNS 查询次数已达 ${estLookups}/10，接近 RFC 7208 上限。新增第三方发信工具前请先精简旧的 include。`
            : `Heads up: Estimated DNS lookups (${estLookups}/10) are close to the RFC 7208 limit. Prune unused providers before adding more includes.`,
        });
      }
      if (spfVal.length > 255) {
        spfWarns.push({
          cls: 'warn',
          msg: isZh
            ? `当前 SPF 长度 ${spfVal.length} 字符（超过 255 字节），部分 DNS 后台会自动分段，建议精简。`
            : `SPF value is ${spfVal.length} characters (over 255 bytes). Some DNS panels require splitting long TXT strings.`,
        });
      }
      if (invalidInc.length) {
        spfWarns.push({
          cls: 'fail',
          msg: isZh
            ? `已忽略格式无效的自定义 include：${invalidInc.join(', ')}`
            : `Ignored invalid custom include(s): ${invalidInc.join(', ')}`,
        });
      }
      if (invalidIp4.length) {
        spfWarns.push({
          cls: 'fail',
          msg: isZh
            ? `已忽略格式无效的 IPv4/CIDR：${invalidIp4.join(', ')}`
            : `Ignored invalid IPv4/CIDR value(s): ${invalidIp4.join(', ')}`,
        });
      }
      spfWarnEl.innerHTML = spfWarns
        .map((w) => `<div class="dg-warn-item ${w.cls}">${escHtml(w.msg)}</div>`)
        .join('');

      // DMARC calculation
      const dmarcPolicy = ['none', 'quarantine', 'reject'].includes(dmarcPolicySelect.value)
        ? dmarcPolicySelect.value
        : 'none';
      const parsedPct = parseInt(pctInput.value, 10);
      const pct = Number.isFinite(parsedPct) ? Math.max(1, Math.min(100, parsedPct)) : 100;
      const rawRua = String(ruaInput.value || '').trim().toLowerCase().replace(/^mailto:/i, '');
      const effectiveRua = rawRua || `dmarc@${displayDom}`;
      const ruaValid = EMAIL_RE.test(effectiveRua);
      const ruaDom = ruaValid ? effectiveRua.split('@')[1] : '';
      const externalRua = Boolean(validDom && ruaValid && ruaDom !== rawDom);

      const dmarcParts = ['v=DMARC1', `p=${dmarcPolicy}`, `pct=${pct}`];
      if (ruaValid) dmarcParts.push(`rua=mailto:${effectiveRua}`);
      dmarcParts.push('adkim=r', 'aspf=r');
      const dmarcVal = dmarcParts.join('; ');
      lastDmarc = dmarcVal;

      dmarcHostEl.textContent = `_dmarc (${`_dmarc.${displayDom}`})`;
      dmarcValEl.textContent = dmarcVal;

      const dmarcWarns = [];
      if (!ruaValid) {
        dmarcWarns.push({
          cls: 'fail',
          msg: isZh
            ? 'DMARC 报告接收邮箱（rua）格式无效，当前记录已省略 rua 字段。'
            : 'Invalid DMARC report email (rua). The rua tag is omitted until a valid email is entered.',
        });
      }
      if (externalRua) {
        dmarcWarns.push({
          cls: 'warn',
          msg: isZh
            ? `报告邮箱域名（${ruaDom}）与发件域名（${rawDom}）不同，需在 ${ruaDom} 添加跨域名授权记录，否则可能收不到聚合报告。`
            : `Report email domain (${ruaDom}) differs from sending domain (${rawDom}). External DMARC reporting requires a _report._dmarc TXT authorization record on ${ruaDom}.`,
        });
      }
      if (dmarcPolicy === 'reject' && pct === 100) {
        dmarcWarns.push({
          cls: 'warn',
          msg: isZh
            ? '您选择了严格模式 p=reject (pct=100)。新配置域名建议先用 p=none 观察 1-2 周，确认 SPF 与 DKIM 均稳定通过后再切换。'
            : 'Strict p=reject (pct=100) selected. For a newly configured domain, start with p=none for 1 to 2 weeks to verify SPF and DKIM alignment before enforcing reject.',
        });
      }
      dmarcWarnEl.innerHTML = dmarcWarns
        .map((w) => `<div class="dg-warn-item ${w.cls}">${escHtml(w.msg)}</div>`)
        .join('');

      // DKIM hints for selected providers
      if (dkimHintsEl) {
        if (selectedIds.length === 0) {
          dkimHintsEl.innerHTML = `<li style="color:var(--muted)">${isZh ? '勾选上方企业邮箱服务商后，这里会显示对应的 DKIM 开启入口。' : 'Select one or more mail providers above to view exact DKIM setup locations.'}</li>`;
        } else {
          dkimHintsEl.innerHTML = selectedIds
            .map((id) => `<li>${escHtml(isZh ? PROVIDERS[id].dkimZh : PROVIDERS[id].dkimEn)}</li>`)
            .join('');
        }
      }

      // Dynamic Tool 1 cross-link
      if (testLiveLink) {
        const basePath = isZh ? '/zh/tools/domain-health-checker' : '/tools/domain-health-checker';
        testLiveLink.href = validDom ? `${basePath}?domain=${encodeURIComponent(rawDom)}` : basePath;
      }
    };

    const flashCopy = async (btn, text, doneLabel) => {
      try {
        await navigator.clipboard.writeText(text);
        const orig = btn.textContent;
        btn.textContent = doneLabel;
        setTimeout(() => { btn.textContent = orig; }, 1800);
      } catch {}
    };

    if (spfCopyBtn) {
      spfCopyBtn.addEventListener('click', () => {
        flashCopy(spfCopyBtn, lastSpf, isZh ? '✓ 已复制 SPF' : '✓ SPF Copied');
        track('dns_gen_copy_spf', { domain: lastDomain });
      });
    }
    if (dmarcCopyBtn) {
      dmarcCopyBtn.addEventListener('click', () => {
        flashCopy(dmarcCopyBtn, lastDmarc, isZh ? '✓ 已复制 DMARC' : '✓ DMARC Copied');
        track('dns_gen_copy_dmarc', { domain: lastDomain });
      });
    }
    if (copyBothBtn) {
      copyBothBtn.addEventListener('click', () => {
        const combined = [
          `# BuyerNova SPF & DMARC Records for ${lastDomain}`,
          `Host: @ | Type: TXT | Value: ${lastSpf}`,
          `Host: _dmarc | Type: TXT | Value: ${lastDmarc}`,
        ].join('\n');
        flashCopy(copyBothBtn, combined, isZh ? '✓ 已复制全部两条记录' : '✓ Copied Both Records');
        track('dns_gen_copy_both', { domain: lastDomain });
      });
    }

    dgRoot.addEventListener('click', (e) => {
      const presetBtn = e.target && e.target.closest ? e.target.closest('[data-dg-preset]') : null;
      if (!presetBtn) return;
      const pid = presetBtn.dataset.dgPreset;
      providerBoxes.forEach((cb) => {
        cb.checked = cb.value === pid;
      });
      render();
    });

    [domainInput, ruaInput, spfPolicySelect, dmarcPolicySelect, pctInput, customIncInput, customIp4Input]
      .forEach((el) => {
        if (el) el.addEventListener('input', render);
        if (el && el.tagName === 'SELECT') el.addEventListener('change', render);
      });
    providerBoxes.forEach((cb) => cb.addEventListener('change', render));

    const qDom = new URLSearchParams(window.location.search).get('domain');
    if (qDom) domainInput.value = qDom;
    render();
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
        fit: isZh ? '匹配度 94%' : 'Fit 94%',
        domain: 'nordlicht-kerzen.example',
        email: 'einkauf@nordlicht-kerzen.example',
        mx: 'MX + SMTP 250 OK',
        market: isZh
          ? '🇩🇪 德国 · 德语原生匹配（Impressum 法定采购页）'
          : '🇩🇪 Germany · Native German (Impressum Buying Page)',
      },
      fr: {
        company: 'Maison Solene Parfums',
        fit: isZh ? '匹配度 91%' : 'Fit 91%',
        domain: 'maison-solene.example',
        email: 'achats@maison-solene.example',
        mx: 'MX + SMTP 250 OK',
        market: isZh
          ? '🇫🇷 法国 · 法语原生匹配（Wholesale 批发合作页）'
          : '🇫🇷 France · Native French (Wholesale Contact Page)',
      },
      nl: {
        company: 'Kustlijn Cosmetics BV',
        fit: isZh ? '匹配度 87%' : 'Fit 87%',
        domain: 'kustlijn-cosmetics.example',
        email: 'inkoop@kustlijn-cosmetics.example',
        mx: 'MX + SMTP 250 OK',
        market: isZh
          ? '🇳🇱 荷兰 · 荷语原生匹配（B2B 采购入口页）'
          : '🇳🇱 Netherlands · Native Dutch (B2B Portal Page)',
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
      '1': { cap: '30/day (+10/week)', sent: 18, max: 30, pct: 50 },
      '2': { cap: '40/day (+10/week)', sent: 26, max: 40, pct: 65 },
      '3': { cap: '50/day (+10/week)', sent: 38, max: 50, pct: 76 },
      '4': { cap: '60/day (+10/week)', sent: 52, max: 60, pct: 87 },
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
        if (capEl) capEl.textContent = data.cap;
        if (progEl) {
          progEl.textContent = isZh
            ? data.sent + ' / ' + data.max + ' 封（间隔 18-30 秒自然抖动）'
            : data.sent + ' / ' + data.max + ' sent (18-30s natural jitter)';
        }
        if (fillEl) fillEl.style.width = data.pct + '%';
        if (wrapEl) wrapEl.setAttribute('aria-valuenow', String(data.pct));
      });
    });

    /* Tab 3: Interactive 1-Click Quote Draft (FOB / CIF / DDP) */
    const pwQuotes = {
      FOB: {
        title: isZh ? 'FOB 宁波 · 样单报价草稿' : 'FOB Ningbo · Sample Quote Draft',
        route: 'Nordlicht Kerzen GmbH · FOB Ningbo Port',
        price: '$4.80 / unit · MOQ 1,000',
        scope: isZh
          ? '18-22 天 · 含出厂包装与出口报关（不含海运）'
          : '18-22 days · Factory export packing & customs clearance',
      },
      CIF: {
        title: isZh ? 'CIF 汉堡 · 样单报价草稿' : 'CIF Hamburg · Sample Quote Draft',
        route: 'Nordlicht Kerzen GmbH · CIF Hamburg Port',
        price: '$5.35 / unit · MOQ 1,000',
        scope: isZh
          ? '32-36 天 · 含出口报关、海运费与货运保险'
          : '32-36 days · Includes ocean freight & cargo insurance to Hamburg',
      },
      DDP: {
        title: isZh ? 'DDP 慕尼黑 · 样单报价草稿' : 'DDP Munich · Sample Quote Draft',
        route: 'Nordlicht Kerzen GmbH · DDP Munich Warehouse',
        price: '$6.15 / unit · MOQ 1,000',
        scope: isZh
          ? '35-40 天 · 含清关、关税与门到门派送'
          : '35-40 days · Duty-paid customs clearance & door delivery',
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

  /* Official 48-Second Product Film GA4 Play Event (guarded) */
  const productFilm = document.getElementById('bnProductFilm');
  if (productFilm) {
    let filmPlayLogged = false;
    productFilm.addEventListener('play', () => {
      if (filmPlayLogged) return;
      filmPlayLogged = true;
      if (typeof window.gtag === 'function') {
        try {
          window.gtag('event', 'product_film_play', {
            video_title: 'BuyerNova Official Product Commercial (48s)',
            video_url: '/assets/buyernova-demo.mp4',
            video_duration_sec: 48,
            page_lang: isZh ? 'zh' : 'en',
          });
        } catch (e) {}
      }
    });
  }

  /* 1-Second Cold Email Spam-Risk & AI-Slop Checker (#email-copy-checker on /tools) */
  const qecRoot = document.getElementById('email-copy-checker');
  if (qecRoot) {
    const qecZh = qecRoot.getAttribute('data-zh') === '1';
    const subjEl = document.getElementById('qecSubject');
    const bodyEl = document.getElementById('qecBody');
    const runBtn = document.getElementById('qecAnalyzeBtn');
    const sampleBtn = document.getElementById('qecSampleBtn');
    const cleanBtn = document.getElementById('qecCleanBtn');
    const exportBtn = document.getElementById('qecExportPngBtn');
    const scoreNumEl = document.getElementById('qecScoreNum');
    const gradeEl = document.getElementById('qecGradePill');
    const mSpam = document.getElementById('qecMetricSpam');
    const mAi = document.getElementById('qecMetricAi');
    const mWords = document.getElementById('qecMetricWords');
    const mLinks = document.getElementById('qecMetricLinks');
    const flagsEl = document.getElementById('qecFlags');
    const statusEl = document.getElementById('qecStatus');

    const SPAM_PHRASES = [
      'guaranteed',
      '100% free',
      'act now',
      'urgent',
      'click here',
      'risk-free',
      'limited time',
      'buy now',
      'free offer',
      'special promotion',
      'no obligation',
      'best price',
      'lowest price',
      'act fast',
      'winner',
      'double your',
    ];
    const AI_SLOP_PHRASES = [
      'delve',
      'elevate',
      'seamless',
      'game-changer',
      'synergy',
      'hope this email finds you well',
      'unlock your potential',
      'i hope you are doing well',
      'leverage',
      'streamline',
      'revolutionize',
      'cutting-edge',
      'tapestry',
      'testament',
      'paradigm',
      'in today\'s fast-paced',
    ];
    const B2B_ACRONYMS = new Set([
      'OEM', 'ODM', 'ISO', 'FOB', 'MOQ', 'CIF', 'DDP', 'EXW', 'CRM', 'DNS',
      'SPF', 'DKIM', 'DMARC', 'CNC', 'PCB', 'LED', 'USD', 'EUR', 'GBP', 'CNY',
      'B2B', 'RFQ', 'ROHS', 'REACH', 'FDA', 'ASTM', 'ANSI', 'HVAC', 'SKU', 'HTML',
    ]);
    const SHORTENERS = ['bit.ly', 'tinyurl.com', 't.co', 'goo.gl', 'ow.ly', 'rb.gy', 'is.gd', 'cutt.ly'];

    const SAMPLE_RISKY = {
      subject: 'URGENT: Act Now for 100% FREE Seamless Supply Chain Synergy!',
      body: 'Hi Lukas,\n\nI hope this email finds you well! Let us delve into how our cutting-edge factory can elevate your business and unlock your potential with a game-changer sourcing solution.\n\nWe offer the best price and a risk-free, guaranteed limited time offer for your team. Click here to see our catalog: https://bit.ly/promo-offer and https://example.com/catalog and https://example.com/pricing.\n\nACT NOW before this special promotion expires!',
    };
    const SAMPLE_CLEAN = {
      subject: 'Quick question on CNC aluminum housings for NordWerk',
      body: 'Hi Lukas,\n\nI noticed NordWerk distributes industrial enclosures across Bavaria.\n\nWe manufacture ISO 9001 CNC aluminum housings with 15-day sample lead times and flexible trial MOQs for regional distributors.\n\nWould it make sense to send our 1-page spec sheet and FOB price range for your Q3 supplier review, or are you all set right now?\n\nBest regards,\nAlex | Precision Metal Works',
    };

    function countEmailWords(text) {
      const cleaned = String(text || '').trim();
      if (!cleaned) return 0;
      const latin = cleaned.match(/[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*/g) || [];
      const cjk = cleaned.match(/[\u4E00-\u9FFF]/g) || [];
      return latin.length + Math.ceil(cjk.length / 2);
    }

    function escapeHtml(s) {
      return String(s || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
    }

    function evaluateCopy(subject, body) {
      const combined = (subject + '\n' + body).trim();
      const lower = combined.toLowerCase();
      const words = countEmailWords(body);

      if (!combined) {
        return {
          empty: true,
          score: 0,
          grade: 'empty',
          spamHits: [],
          capsHits: [],
          aiHits: [],
          words: 0,
          linkCount: 0,
          hasShortener: false,
          hasCta: false,
          subject: '',
        };
      }

      const spamHits = [];
      SPAM_PHRASES.forEach((p) => {
        if (lower.includes(p)) spamHits.push(p);
      });

      const capsMatches = combined.match(/\b[A-Z]{4,}\b/g) || [];
      const capsHits = Array.from(new Set(capsMatches.filter((w) => !B2B_ACRONYMS.has(w))));

      const aiHits = [];
      AI_SLOP_PHRASES.forEach((p) => {
        if (lower.includes(p)) aiHits.push(p);
      });

      const urlMatches = combined.match(/https?:\/\/[^\s)>"']+/gi) || [];
      const linkCount = urlMatches.length;
      const hasShortener = urlMatches.some((u) => {
        const lu = u.toLowerCase();
        return SHORTENERS.some((s) => lu.includes(s));
      });

      const bodyLower = String(body || '').toLowerCase();
      const hasCta =
        bodyLower.includes('?') ||
        /\b(worth|open to|make sense|would you|can i send|spec sheet|price range|interested|reply)\b/.test(bodyLower) ||
        /[？吗呢]/.test(bodyLower);

      let score = 100;
      const spamCount = spamHits.length + capsHits.length;
      score -= Math.min(40, spamCount * 11);
      score -= Math.min(30, aiHits.length * 9);

      if (words === 0) score -= 25;
      else if (words < 35) score -= 14;
      else if (words < 50) score -= 6;
      else if (words > 150) score -= 16;
      else if (words > 110) score -= 7;

      if (hasShortener) score -= 18;
      if (linkCount >= 3) score -= 14;
      else if (linkCount === 2) score -= 7;
      if (!hasCta) score -= 8;

      score = Math.max(0, Math.min(100, Math.round(score)));
      const grade = score >= 82 ? 'ready' : score >= 58 ? 'warn' : 'risk';

      return {
        empty: false,
        score,
        grade,
        spamHits,
        capsHits,
        aiHits,
        words,
        linkCount,
        hasShortener,
        hasCta,
        subject: subject.trim(),
      };
    }

    function setMetric(cardEl, status, valText, subText) {
      if (!cardEl) return;
      cardEl.classList.remove('is-pass', 'is-warn', 'is-fail');
      if (status) cardEl.classList.add('is-' + status);
      const valNode = cardEl.querySelector('.qec-metric-val');
      const subNode = cardEl.querySelector('.qec-metric-sub');
      if (valNode) valNode.textContent = valText;
      if (subNode) subNode.textContent = subText;
    }

    let lastResult = evaluateCopy(subjEl ? subjEl.value : '', bodyEl ? bodyEl.value : '');

    function renderResult(res) {
      lastResult = res;
      if (!scoreNumEl || !gradeEl) return;

      if (res.empty) {
        scoreNumEl.textContent = '--';
        scoreNumEl.style.color = 'var(--muted)';
        gradeEl.className = 'qec-grade-pill';
        gradeEl.textContent = qecZh ? '等待输入开发信' : 'Waiting for copy';
        setMetric(mSpam, '', '0', qecZh ? '粘贴文案后立即扫描' : 'Paste copy to scan');
        setMetric(mAi, '', '0', qecZh ? '识别 AI 模板腔与高频套话' : 'Detects AI-slop clichés');
        setMetric(mWords, '', '0', qecZh ? '推荐 B2B 黄金篇幅 50-110 词' : 'Sweet spot: 50-110 words');
        setMetric(mLinks, '', '0', qecZh ? '建议 <=1 条干净链接 + 轻提问' : 'Target <=1 link + soft CTA');
        if (flagsEl) {
          flagsEl.innerHTML =
            '<span class="qec-flag-chip ok">' +
            (qecZh ? '点击「一键加载示例开发信」1 秒体验评分与 PNG 报告导出' : 'Click "Load Sample Email" to preview instant scoring & PNG scorecard export') +
            '</span>';
        }
        return;
      }

      scoreNumEl.textContent = String(res.score);
      if (res.grade === 'ready') {
        scoreNumEl.style.color = '#0A7B68';
        gradeEl.className = 'qec-grade-pill';
        gradeEl.textContent = qecZh ? '高送达 · 真人语气' : 'Ready to Send';
      } else if (res.grade === 'warn') {
        scoreNumEl.style.color = '#B45309';
        gradeEl.className = 'qec-grade-pill is-warn';
        gradeEl.textContent = qecZh ? '中风险 · 建议微调' : 'Needs Polish';
      } else {
        scoreNumEl.style.color = '#B91C1C';
        gradeEl.className = 'qec-grade-pill is-risk';
        gradeEl.textContent = qecZh ? '高垃圾风险 · 需重写' : 'High Spam Risk';
      }

      const spamTotal = res.spamHits.length + res.capsHits.length;
      setMetric(
        mSpam,
        spamTotal === 0 ? 'pass' : spamTotal === 1 ? 'warn' : 'fail',
        qecZh ? spamTotal + ' 处命中' : spamTotal + (spamTotal === 1 ? ' trigger' : ' triggers'),
        spamTotal === 0
          ? (qecZh ? '无垃圾促销词或全大写词' : 'Zero spam phrases or ALL CAPS')
          : (qecZh ? '含促销垃圾词或全大写词' : 'Risky promo words or ALL CAPS found')
      );

      setMetric(
        mAi,
        res.aiHits.length === 0 ? 'pass' : res.aiHits.length === 1 ? 'warn' : 'fail',
        qecZh ? res.aiHits.length + ' 处 AI 腔' : res.aiHits.length + (res.aiHits.length === 1 ? ' AI tell' : ' AI tells'),
        res.aiHits.length === 0
          ? (qecZh ? '自然人工商务表达' : 'Natural human B2B tone')
          : (qecZh ? '含高频 AI 套话，易被秒删' : 'Generic AI phrasing hurts reply rate')
      );

      const wordStatus =
        res.words >= 50 && res.words <= 110
          ? 'pass'
          : (res.words >= 35 && res.words <= 150 ? 'warn' : 'fail');
      setMetric(
        mWords,
        qecZh ? res.words + ' 词' : res.words + ' words',
        wordStatus === 'pass'
          ? (qecZh ? '命中 50-110 词黄金区间' : 'Inside 50-110 word sweet spot')
          : res.words < 50
            ? (qecZh ? '偏短，建议补充具体产品/场景' : 'Too short (target 50-110 words)')
            : (qecZh ? '偏长，建议精简至 50-110 词' : 'Too long (trim to 50-110 words)')
      );

      const linkStatus =
        !res.hasShortener && res.linkCount <= 1 && res.hasCta
          ? 'pass'
          : (res.hasShortener || res.linkCount >= 3 ? 'fail' : 'warn');
      setMetric(
        mLinks,
        qecZh
          ? res.linkCount + ' 链接 · ' + (res.hasCta ? '有轻 CTA' : '缺提问')
          : res.linkCount + (res.linkCount === 1 ? ' link' : ' links') + ' · ' + (res.hasCta ? 'Soft CTA' : 'No CTA'),
        res.hasShortener
          ? (qecZh ? '检测到短链（高风险）' : 'URL shortener detected (high risk)')
          : res.linkCount > 1
            ? (qecZh ? '首触建议不超过 1 条链接' : 'Keep first-touch links <= 1')
            : !res.hasCta
              ? (qecZh ? '结尾缺少低门槛提问 CTA' : 'Add a low-friction question CTA')
              : (qecZh ? '链接克制且 CTA 清晰' : 'Clean links & low-friction CTA')
      );

      if (flagsEl) {
        const chips = [];
        res.spamHits.forEach((w) => {
          chips.push('<span class="qec-flag-chip spam">SPAM: ' + escapeHtml(w) + '</span>');
        });
        res.capsHits.forEach((w) => {
          chips.push('<span class="qec-flag-chip spam">ALL CAPS: ' + escapeHtml(w) + '</span>');
        });
        res.aiHits.forEach((w) => {
          chips.push('<span class="qec-flag-chip ai">AI-SLOP: ' + escapeHtml(w) + '</span>');
        });
        if (!chips.length) {
          chips.push(
            '<span class="qec-flag-chip ok">' +
              (qecZh ? '✓ 未发现垃圾触发词与 AI 模板套话' : '✓ Zero spam triggers & zero AI-slop tells detected') +
              '</span>'
          );
        }
        flagsEl.innerHTML = chips.join('');
      }
    }

    function runCheck(triggerSource) {
      const res = evaluateCopy(subjEl ? subjEl.value : '', bodyEl ? bodyEl.value : '');
      renderResult(res);
      if (!res.empty && typeof window.gtag === 'function') {
        try {
          window.gtag('event', 'email_checker_run', {
            score: res.score,
            grade: res.grade,
            spam_hits: res.spamHits.length + res.capsHits.length,
            ai_slop_hits: res.aiHits.length,
            word_count: res.words,
            trigger: triggerSource || 'manual',
            page_lang: qecZh ? 'zh' : 'en',
          });
        } catch (e) {}
      }
    }

    function drawRoundRect(ctx, x, y, w, h, r) {
      ctx.beginPath();
      ctx.moveTo(x + r, y);
      ctx.arcTo(x + w, y, x + w, y + h, r);
      ctx.arcTo(x + w, y + h, x, y + h, r);
      ctx.arcTo(x, y + h, x, y, r);
      ctx.arcTo(x, y, x + w, y, r);
      ctx.closePath();
    }

    function exportScorecardPng() {
      if (lastResult.empty) {
        if (subjEl && bodyEl) {
          subjEl.value = SAMPLE_RISKY.subject;
          bodyEl.value = SAMPLE_RISKY.body;
          runCheck('auto_sample_for_export');
        }
      }
      const res = lastResult;
      const canvas = document.createElement('canvas');
      canvas.width = 1200;
      canvas.height = 630;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;

      const bgGrad = ctx.createLinearGradient(0, 0, 1200, 630);
      bgGrad.addColorStop(0, '#F8FAFC');
      bgGrad.addColorStop(0.55, '#ECFDF5');
      bgGrad.addColorStop(1, '#EFF6FF');
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, 1200, 630);

      drawRoundRect(ctx, 44, 38, 1112, 554, 28);
      ctx.fillStyle = '#FFFFFF';
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = 'rgba(11, 13, 18, 0.1)';
      ctx.stroke();

      ctx.fillStyle = '#0B0D12';
      ctx.font = '800 26px -apple-system, BlinkMacSystemFont, "Inter", sans-serif';
      ctx.fillText('BuyerNova', 84, 96);
      ctx.fillStyle = '#0A7B68';
      ctx.font = '700 16px ui-monospace, SFMono-Regular, Menlo, monospace';
      ctx.fillText('COLD EMAIL SPAM-RISK & AI-SLOP SCORECARD', 238, 95);

      const accentColor = res.grade === 'ready' ? '#0A7B68' : res.grade === 'warn' ? '#D97706' : '#DC2626';
      drawRoundRect(ctx, 84, 130, 260, 210, 22);
      ctx.fillStyle = res.grade === 'ready' ? '#ECFDF5' : res.grade === 'warn' ? '#FFFBEB' : '#FEF2F2';
      ctx.fill();
      ctx.strokeStyle = accentColor;
      ctx.lineWidth = 2;
      ctx.stroke();

      ctx.fillStyle = accentColor;
      ctx.font = '900 88px -apple-system, BlinkMacSystemFont, "Inter", sans-serif';
      ctx.fillText(String(res.score), 124, 240);
      ctx.font = '700 22px -apple-system, BlinkMacSystemFont, "Inter", sans-serif';
      ctx.fillStyle = '#5C6475';
      ctx.fillText('/ 100', 248, 240);

      const gradeText =
        res.grade === 'ready'
          ? 'READY TO SEND'
          : res.grade === 'warn'
            ? 'NEEDS POLISH'
            : 'HIGH SPAM RISK';
      ctx.fillStyle = accentColor;
      ctx.font = '800 18px ui-monospace, SFMono-Regular, Menlo, monospace';
      ctx.fillText(gradeText, 124, 296);

      const cards = [
        {
          title: 'SPAM TRIGGERS & CAPS',
          val: String(res.spamHits.length + res.capsHits.length) + ' flagged',
          sub: res.spamHits.length + res.capsHits.length === 0 ? 'Clean corporate tone' : 'Remove promo words / ALL CAPS',
        },
        {
          title: 'AI-SLOP TELLS',
          val: String(res.aiHits.length) + ' detected',
          sub: res.aiHits.length === 0 ? 'Sounds human & direct' : 'Cut generic AI filler phrases',
        },
        {
          title: 'WORD COUNT (TARGET 50-110)',
          val: String(res.words) + ' words',
          sub: res.words >= 50 && res.words <= 110 ? 'Inside B2B sweet spot' : 'Aim for 50-110 words',
        },
        {
          title: 'LINKS & LOW-FRICTION CTA',
          val: String(res.linkCount) + ' links | ' + (res.hasCta ? 'CTA OK' : 'No CTA'),
          sub: res.hasShortener ? 'Remove URL shorteners' : 'Keep <=1 link + soft question',
        },
      ];

      cards.forEach((c, idx) => {
        const col = idx % 2;
        const row = Math.floor(idx / 2);
        const cx = 374 + col * 378;
        const cy = 130 + row * 112;
        drawRoundRect(ctx, cx, cy, 358, 96, 16);
        ctx.fillStyle = '#F8FAFC';
        ctx.fill();
        ctx.strokeStyle = 'rgba(11, 13, 18, 0.08)';
        ctx.lineWidth = 1.5;
        ctx.stroke();

        ctx.fillStyle = '#5C6475';
        ctx.font = '700 12px ui-monospace, SFMono-Regular, Menlo, monospace';
        ctx.fillText(c.title, cx + 18, cy + 28);
        ctx.fillStyle = '#0B0D12';
        ctx.font = '800 22px -apple-system, BlinkMacSystemFont, "Inter", sans-serif';
        ctx.fillText(c.val, cx + 18, cy + 58);
        ctx.fillStyle = '#5C6475';
        ctx.font = '500 13px -apple-system, BlinkMacSystemFont, "Inter", sans-serif';
        ctx.fillText(c.sub, cx + 18, cy + 80);
      });

      const subjPreview = (res.subject || '(No subject line)').slice(0, 74);
      ctx.fillStyle = '#3A3F4B';
      ctx.font = '700 15px -apple-system, BlinkMacSystemFont, "Inter", sans-serif';
      ctx.fillText('Subject: ' + subjPreview, 84, 392);

      const allFlags = []
        .concat(res.spamHits.map((w) => 'SPAM:' + w))
        .concat(res.capsHits.map((w) => 'CAPS:' + w))
        .concat(res.aiHits.map((w) => 'AI:' + w));
      const flagSummary = allFlags.length
        ? 'Flagged: ' + allFlags.slice(0, 7).join('  |  ') + (allFlags.length > 7 ? ' ...' : '')
        : 'Flagged: None - Zero spam triggers & zero AI-slop clichés detected.';
      ctx.fillStyle = allFlags.length ? '#B91C1C' : '#047857';
      ctx.font = '600 15px ui-monospace, SFMono-Regular, Menlo, monospace';
      ctx.fillText(flagSummary.slice(0, 96), 84, 434);

      ctx.strokeStyle = 'rgba(11, 13, 18, 0.09)';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(84, 492);
      ctx.lineTo(1116, 492);
      ctx.stroke();

      ctx.fillStyle = '#0B0D12';
      ctx.font = '800 18px -apple-system, BlinkMacSystemFont, "Inter", sans-serif';
      ctx.fillText('Local-First B2B Buyer Research & Export CRM  |  30/day (+10/week) Safe Ramp', 84, 540);
      ctx.fillStyle = '#0A7B68';
      ctx.font = '800 20px ui-monospace, SFMono-Regular, Menlo, monospace';
      ctx.fillText('buyernova.com/tools', 886, 540);

      try {
        const dataUrl = canvas.toDataURL('image/png');
        const a = document.createElement('a');
        a.href = dataUrl;
        a.download = 'buyernova-email-scorecard.png';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        if (statusEl) {
          statusEl.textContent = qecZh
            ? '✓ 已导出高清 PNG 体检评分卡（buyernova-email-scorecard.png）'
            : '✓ Exported PNG scorecard (buyernova-email-scorecard.png)';
        }
        if (typeof window.gtag === 'function') {
          try {
            window.gtag('event', 'email_scorecard_export', {
              score: res.score,
              grade: res.grade,
              page_lang: qecZh ? 'zh' : 'en',
            });
          } catch (e) {}
        }
      } catch (e) {
        if (statusEl) {
          statusEl.textContent = qecZh ? '导出 PNG 失败，请重试。' : 'Could not export PNG. Please try again.';
        }
      }
    }

    if (runBtn) runBtn.addEventListener('click', () => runCheck('button'));
    if (sampleBtn) {
      sampleBtn.addEventListener('click', () => {
        if (subjEl) subjEl.value = SAMPLE_RISKY.subject;
        if (bodyEl) bodyEl.value = SAMPLE_RISKY.body;
        if (statusEl) statusEl.textContent = '';
        runCheck('load_sample');
      });
    }
    if (cleanBtn) {
      cleanBtn.addEventListener('click', () => {
        if (subjEl) subjEl.value = SAMPLE_CLEAN.subject;
        if (bodyEl) bodyEl.value = SAMPLE_CLEAN.body;
        if (statusEl) statusEl.textContent = '';
        runCheck('load_clean');
      });
    }
    if (exportBtn) exportBtn.addEventListener('click', exportScorecardPng);

    let liveTimer = null;
    function scheduleLive() {
      if (liveTimer) clearTimeout(liveTimer);
      liveTimer = setTimeout(() => {
        renderResult(evaluateCopy(subjEl ? subjEl.value : '', bodyEl ? bodyEl.value : ''));
      }, 120);
    }
    if (subjEl) subjEl.addEventListener('input', scheduleLive);
    if (bodyEl) bodyEl.addEventListener('input', scheduleLive);

    renderResult(lastResult);
  }

  /* 14. OS Auto-Detection & Checksum Copy on /download (+ /zh/download) */
  const dlHub = document.getElementById('bnDownloadHub');
  if (dlHub) {
    const dlZh = dlHub.dataset.zh === '1';
    const ua = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || navigator.userAgent || '';
    const isMac = /mac|iphone|ipad/i.test(ua);
    const isWin = /win/i.test(ua);
    const badge = document.getElementById('bnDetectedOs');
    const macBtn = document.getElementById('bnDlMacBtn');
    const winBtn = document.getElementById('bnDlWinBtn');
    const macCard = document.getElementById('bnOsCardMac');
    const winCard = document.getElementById('bnOsCardWin');

    if (isMac && !isWin) {
      if (badge) {
        badge.textContent = dlZh
          ? '已自动识别您的系统：macOS（Apple Silicon / Intel 通用）'
          : 'Detected your OS: macOS (Apple Silicon & Intel)';
      }
      if (macBtn) { macBtn.classList.remove('btn-secondary'); macBtn.classList.add('btn-primary'); }
      if (winBtn) { winBtn.classList.remove('btn-primary'); winBtn.classList.add('btn-secondary'); }
      if (macCard) macCard.style.borderColor = 'var(--accent)';
    } else if (isWin) {
      if (badge) {
        badge.textContent = dlZh
          ? '已自动识别您的系统：Windows 10/11 (x64)'
          : 'Detected your OS: Windows 10/11 (x64)';
      }
      if (winBtn) { winBtn.classList.remove('btn-secondary'); winBtn.classList.add('btn-primary'); }
      if (macBtn) { macBtn.classList.remove('btn-primary'); macBtn.classList.add('btn-secondary'); }
      if (winCard) winCard.style.borderColor = 'var(--accent)';
    } else if (badge) {
      badge.textContent = dlZh
        ? '请选择与您电脑匹配的安装包：Windows 10/11 (x64) 或 macOS 12+'
        : 'Choose the installer for your desktop OS: macOS 12+ or Windows 10/11 (x64)';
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

  /* 15. Interactive 6-Week Safe Ramp-Up Schedule Calculator on /tools/ramp-up-calculator */
  const ruShell = document.getElementById('bnRampCalc');
  if (ruShell) {
    const ruZh = ruShell.dataset.zh === '1';
    const elBoxes = document.getElementById('ruMailboxes');
    const elStart = document.getElementById('ruStartCap');
    const elInc = document.getElementById('ruIncrement');
    const elCeil = document.getElementById('ruCeiling');
    const elW1 = document.getElementById('ruStatW1');
    const elW6 = document.getElementById('ruStatW6');
    const elCum = document.getElementById('ruStatCum');
    const elTbody = document.getElementById('ruTableBody');
    const elCopy = document.getElementById('ruCopyBtn');

    function clampInt(val, min, max, fallback) {
      const n = parseInt(val, 10);
      if (!Number.isFinite(n)) return fallback;
      return Math.max(min, Math.min(max, n));
    }

    let lastMarkdown = '';
    function computeRamp() {
      const boxes = clampInt(elBoxes && elBoxes.value, 1, 10, 2);
      const start = clampInt(elStart && elStart.value, 10, 50, 30);
      const inc = clampInt(elInc && elInc.value, 5, 20, 10);
      const ceil = clampInt(elCeil && elCeil.value, 50, 150, 100);
      const daysPerWeek = 5;

      let cum = 0;
      let w1Total = 0;
      let w6Total = 0;
      const rows = [];
      const mdLines = [
        ruZh
          ? '| 周次 | 单箱日上限 | 全部邮箱日合计 | 本周发信量(5天) | 累计安全发信量 | <=3% 恢复红线 | <=5% 自动暂停 |'
          : '| Week | Per-Mailbox/Day | Total Daily Cap | Weekly Vol (5d) | Cumulative Safe | <=3% Recovery | <=5% Pause |',
        '|---|---:|---:|---:|---:|---:|---:|',
      ];

      for (let w = 1; w <= 6; w += 1) {
        const perBox = Math.min(ceil, start + (w - 1) * inc);
        const totalDay = perBox * boxes;
        const weekVol = totalDay * daysPerWeek;
        cum += weekVol;
        const recCap = Math.floor(weekVol * 0.03);
        const pauseCap = Math.floor(weekVol * 0.05);
        if (w === 1) w1Total = totalDay;
        if (w === 6) w6Total = totalDay;
        const wLabel = ruZh ? `第 ${w} 周` : `Week ${w}`;
        rows.push(
          `<tr><td><strong>${wLabel}</strong></td><td>${perBox}</td><td>${totalDay}</td><td>${weekVol.toLocaleString()}</td><td>${cum.toLocaleString()}</td><td>${recCap}</td><td>${pauseCap}</td></tr>`
        );
        mdLines.push(`| ${wLabel} | ${perBox} | ${totalDay} | ${weekVol} | ${cum} | ${recCap} | ${pauseCap} |`);
      }

      if (elW1) elW1.textContent = `${w1Total.toLocaleString()} / day`;
      if (elW6) elW6.textContent = `${w6Total.toLocaleString()} / day`;
      if (elCum) elCum.textContent = cum.toLocaleString();
      if (elTbody) elTbody.innerHTML = rows.join('');
      lastMarkdown = mdLines.join('\n');
    }

    const presets = {
      soho: [1, 30, 10, 100],
      small: [2, 30, 10, 100],
      factory: [5, 30, 10, 120],
      scale: [8, 30, 10, 150],
    };
    ruShell.querySelectorAll('[data-ru-preset]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const p = presets[btn.getAttribute('data-ru-preset') || ''];
        if (!p) return;
        if (elBoxes) elBoxes.value = String(p[0]);
        if (elStart) elStart.value = String(p[1]);
        if (elInc) elInc.value = String(p[2]);
        if (elCeil) elCeil.value = String(p[3]);
        computeRamp();
      });
    });

    [elBoxes, elStart, elInc, elCeil].forEach((inp) => {
      if (inp) inp.addEventListener('input', computeRamp);
    });

    if (elCopy) {
      elCopy.addEventListener('click', async () => {
        if (!lastMarkdown) computeRamp();
        try {
          await navigator.clipboard.writeText(lastMarkdown);
          const orig = elCopy.textContent;
          elCopy.textContent = ruZh ? '✓ 已复制 6 周排期表' : '✓ Copied 6-Week Schedule';
          setTimeout(() => { elCopy.textContent = orig; }, 1800);
        } catch {}
      });
    }

    computeRamp();
  }
})();
