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
    })
  );
  document.querySelectorAll('[data-cycle]').forEach((b) =>
    b.addEventListener('click', () => {
      curCycle = b.getAttribute('data-cycle');
      syncPricingUI();
    })
  );
  syncPricingUI();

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
    if (!midInput || !midStatus) return false;
    const formatted = normalizeMid(midInput.value);
    if (formatted !== midInput.value && MID_RE.test(formatted)) {
      midInput.value = formatted;
    }
    if (!formatted) {
      midStatus.className = 'mid-status';
      midStatus.textContent = isZh
        ? '打开 BuyerNova 软件，点击复制屏幕上的 17 位机器码（或直接在软件激活屏点「去官网买码」自动带入）'
        : 'Open BuyerNova on your Mac/PC and paste the 17-character code (e.g. BRM-8F2A-49C1-E07B)';
      return false;
    }
    if (MID_RE.test(formatted)) {
      midStatus.className = 'mid-status ok';
      midStatus.textContent = isZh
        ? `✓ 本机硬件机器码核验通过（${formatted}）· 支持签发 ECDSA P-256 一机一码专属授权`
        : `✓ Valid hardware Machine Code (${formatted}) · Ready for ECDSA P-256 license signing`;
      return true;
    }
    midStatus.className = 'mid-status err';
    midStatus.textContent = isZh
      ? '⚠️ 格式尚未匹配：应为 BRM-XXXX-XXXX-XXXX（由数字 0-9 与字母 A-F 组成）'
      : '⚠️ Expected format: BRM-XXXX-XXXX-XXXX (hexadecimal characters 0-9, A-F)';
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

      const waNum = orderForm.getAttribute('data-wa') || '8617207110964';
      const supMail = (orderForm.getAttribute('data-email') || '').trim();
      if (waBtn) {
        waBtn.href = `https://wa.me/${waNum}?text=${encodeURIComponent(summary)}`;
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

  /* 6. Online checkout (Creem): pay by card / PayPal, license is issued automatically by the webhook */
  const onlineBtn = document.getElementById('btnOnlineCheckout');
  const onlineMsg = document.getElementById('onlineCheckoutMsg');
  let onlinePlans = [];
  function syncOnlineBtn() {
    if (!onlineBtn || !planSel) return;
    onlineBtn.style.display = onlinePlans.includes(planSel.value) ? 'inline-flex' : 'none';
  }
  if (onlineBtn && planSel) {
    fetch('/api/checkout', { headers: { Accept: 'application/json' } })
      .then((r) => (r.ok ? r.json() : { plans: [] }))
      .then((d) => {
        onlinePlans = Array.isArray(d.plans) ? d.plans : [];
        syncOnlineBtn();
      })
      .catch(() => {});
    planSel.addEventListener('change', syncOnlineBtn);
    onlineBtn.addEventListener('click', async () => {
      if (!checkMid()) {
        midInput.focus();
        return;
      }
      onlineBtn.disabled = true;
      if (onlineMsg) {
        onlineMsg.className = 'mid-status';
        onlineMsg.textContent = isZh ? '正在打开安全支付页面…' : 'Opening secure checkout…';
      }
      try {
        const r = await fetch('/api/checkout', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify({
            plan: planSel.value,
            mid: midInput.value.trim(),
            email: (document.getElementById('orderEmail') || {}).value || '',
            company: (document.getElementById('orderCompany') || {}).value || '',
            lang: isZh ? 'zh' : 'en'
          })
        });
        const d = await r.json();
        if (!r.ok || !d.checkout_url) throw new Error(d.error || 'checkout failed');
        window.location.href = d.checkout_url;
      } catch (err) {
        if (onlineMsg) {
          onlineMsg.className = 'mid-status err';
          onlineMsg.textContent = (isZh ? '⚠️ 暂时无法在线支付：' : '⚠️ Online payment unavailable: ') + err.message;
        }
        onlineBtn.disabled = false;
      }
    });
  }

  /* 7. Payment success page: poll for the auto-issued BRK1 code */
  const successBox = document.getElementById('orderSuccess');
  if (successBox) {
    const statusEl = document.getElementById('orderStatusText');
    const codeBox = document.getElementById('orderCodeBox');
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
        if (r.ok && d.status === 'issued' && d.code) {
          codeEl.value = d.code;
          codeBox.style.display = 'block';
          statusEl.className = 'mid-status ok';
          statusEl.textContent = isZh
            ? `✓ 注册码已签发（机器码 ${d.mid}，到期 ${String(d.exp || '').slice(0, 10)}）`
            : `✓ License issued (machine ${d.mid}, valid until ${String(d.exp || '').slice(0, 10)})`;
          return;
        }
        if (r.ok && d.status === 'refunded') {
          statusEl.className = 'mid-status err';
          statusEl.textContent = isZh ? '这笔订单已退款，注册码已停用。' : 'This order was refunded and its license is no longer valid.';
          return;
        }
        if (r.ok && d.status === 'manual') {
          statusEl.className = 'mid-status err';
          statusEl.textContent = isZh ? '付款已收到，但需要人工签发注册码，请联系我们。' : 'Payment received; this order needs a manual license. Please contact us.';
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
        statusEl.textContent = isZh ? '签发时间比预期长，请联系我们人工补发。' : 'This is taking longer than expected. Please contact us.';
      }
    };
    poll();
    if (copyCode) {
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
})();
