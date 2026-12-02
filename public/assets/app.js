/* Interactive Simulator, Pricing Switcher, FAQ Filter & Hardware Machine-Code Checkout */
(function () {
  const isZh = document.documentElement.lang.startsWith('zh');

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
        ['🇫🇷 France', 'Fragonard Parfumeur', 'fragonard.com', 'achats@fragonard.com (已滤除 sav@)', 'AI 94 pts · 法人页穿透'],
        ['🇫🇷 France', 'Maison Mathilde M', 'mathilde-m.com', 'export@mathilde-m.com', 'AI 91 pts · 批发部直邮'],
        ['🇩🇪 Germany', 'Candelae Manufaktur', 'candelae.de', 'einkauf@candelae.de (已滤除 kundenservice@)', 'AI 90 pts · Impressum'],
        ['🇮🇹 Italy', 'Profumi Artigianali Milano', 'profumimilano.it', 'acquisti@profumimilano.it', 'AI 88 pts · Native IT']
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
        ['🇩🇪 Germany', 'Südmetall Beschläge GmbH', 'suedmetall.com', 'einkauf@suedmetall.com', 'AI 93 pts · Impressum'],
        ['🇪🇸 Spain', 'Ferretería Industrial Iberia', 'ferreteriaiberia.es', 'compras@ferreteriaiberia.es', 'AI 90 pts · 采购专线'],
        ['🇵🇱 Poland', 'Technika Narzędzia Sp. z o.o.', 'technika-narzedzia.pl', 'zakupy@technika-narzedzia.pl (已滤除 bok@)', 'AI 87 pts · Native PL']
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
        ['🇮🇹 Italy', 'Luce & Design Venezia', 'lucedesign.it', 'acquisti@lucedesign.it', 'AI 92 pts · Native IT'],
        ['🇳🇱 Netherlands', 'Noordlicht Interieur BV', 'noordlicht.nl', 'inkoop@noordlicht.nl (已滤除 klantenservice@)', 'AI 89 pts · Native NL'],
        ['🇫🇷 France', 'Atelier Lumière Lyon', 'atelierlumiere.fr', 'direction@atelierlumiere.fr', 'AI 88 pts · Mentions Légales']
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
        ? '打开 Buyer Radar 软件，点击复制屏幕上的 17 位机器码（或直接在软件激活屏点「去官网买码」自动带入）'
        : 'Open Buyer Radar on your Mac/PC and paste the 17-character code (e.g. BRM-8F2A-49C1-E07B)';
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
        ? `【BuyerNova 4.6.1 官方注册码签发申请】\n套餐档位：${plan}\n本机机器码：${mid}\n客户/企业：${company}\n接收邮箱/微信：${email}\n支付渠道与单号后四位：${payRef || '待扫码/国际卡付确认'}\n提交时间：${stamp}`
        : `[BuyerNova 4.6.1 Official License Request]\nPlan: ${plan}\nHardware Machine Code: ${mid}\nCompany / Name: ${company}\nDelivery Contact: ${email}\nPayment Method / Ref: ${payRef || 'Request International Card / PayPal Link'}\nSubmitted: ${stamp}`;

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
})();
