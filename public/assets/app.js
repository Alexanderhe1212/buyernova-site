/* Interactive Simulator, OS Detector, Pricing Switcher & Hardware Machine-Code Validator */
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
        ['🇫🇷 France', 'Fragonard Parfumeur', 'fragonard.com', 'achats@ / contact@', 'AI 94 pts · Native FR'],
        ['🇫🇷 France', 'Maison Mathilde M', 'mathilde-m.com', 'export@ / info@', 'AI 91 pts · Native FR'],
        ['🇩🇪 Germany', 'Candelae Manufaktur', 'candelae.de', 'kontakt@candelae.de', 'AI 89 pts · Native DE'],
        ['🇮🇹 Italy', 'Profumi Artigianali Milano', 'profumimilano.it', 'commerciale@...', 'AI 88 pts · Native IT']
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
        ['🇩🇪 Germany', 'Südmetall Beschläge GmbH', 'suedmetall.com', 'einkauf@...', 'AI 93 pts · Native DE'],
        ['🇪🇸 Spain', 'Ferretería Industrial Iberia', 'ferreteriaiberia.es', 'compras@...', 'AI 90 pts · Native ES'],
        ['🇵🇱 Poland', 'Technika Narzędzia Sp. z o.o.', 'technika-narzedzia.pl', 'biuro@...', 'AI 87 pts · Native PL']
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
        ['🇮🇹 Italy', 'Luce & Design Venezia', 'lucedesign.it', 'ufficio.acquisti@...', 'AI 92 pts · Native IT'],
        ['🇳🇱 Netherlands', 'Noordlicht Interieur BV', 'noordlicht.nl', 'inkoop@...', 'AI 89 pts · Native NL'],
        ['🇫🇷 France', 'Atelier Lumière Lyon', 'atelierlumiere.fr', 'bonjour@...', 'AI 88 pts · Native FR']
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

  /* 2. Pricing Currency & Billing Cycle Switcher */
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

  /* 3. Pre-select plan from URL ?plan=pro */
  const params = new URLSearchParams(window.location.search);
  const planParam = params.get('plan');
  const planSel = document.getElementById('orderPlan');
  if (planParam && planSel) {
    for (const opt of planSel.options) {
      if (opt.value === planParam) planSel.value = planParam;
    }
  }

  /* 4. Hardware Machine-Code Live Validator (BRM-XXXX-XXXX-XXXX) & Zero-Cost Order Packet */
  const midInput = document.getElementById('machineCodeInput');
  const midStatus = document.getElementById('midStatusText');
  const orderForm = document.getElementById('licenseOrderForm');
  const packetOut = document.getElementById('orderPacketOutput');
  const packetBox = document.getElementById('orderPacketBox');
  const waBtn = document.getElementById('btnSendWhatsAppOrder');
  const mailBtn = document.getElementById('btnSendEmailOrder');
  const copyBtn = document.getElementById('btnCopyOrderPacket');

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
        ? '打开 Buyer Radar 软件，复制屏幕显示的 17 位本机机器码（如 BRM-8F2A-49C1-E07B）'
        : 'Open Buyer Radar on your Mac/PC and paste the 17-character code (e.g. BRM-8F2A-49C1-E07B)';
      return false;
    }
    if (MID_RE.test(formatted)) {
      midStatus.className = 'mid-status ok';
      midStatus.textContent = isZh
        ? `✓ 硬件机器码校验通过（${formatted}）· 支持签发 ECDSA P-256 一机一码专属授权`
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
        ? `【Buyer Radar 官方注册码签发申请】\n套餐档位：${plan}\n本机机器码：${mid}\n客户/企业：${company}\n接收邮箱/微信：${email}\n支付渠道与单号后四位：${payRef || '待扫码/对公确认'}\n提交时间：${stamp}`
        : `[Buyer Radar Official License Request]\nPlan: ${plan}\nHardware Machine Code: ${mid}\nCompany / Name: ${company}\nDelivery Email: ${email}\nPayment Method / Ref: ${payRef || 'Pending invoice / payment link'}\nSubmitted: ${stamp}`;

      if (packetOut && packetBox) {
        packetOut.value = summary;
        packetBox.style.display = 'block';
      }

      const waNum = orderForm.getAttribute('data-wa') || '8617207110964';
      const supMail = orderForm.getAttribute('data-email') || 'info@mttpackaging.com';
      if (waBtn) {
        waBtn.href = `https://wa.me/${waNum}?text=${encodeURIComponent(summary)}`;
      }
      if (mailBtn) {
        mailBtn.href = `mailto:${supMail}?subject=${encodeURIComponent('Buyer Radar License Order - ' + mid)}&body=${encodeURIComponent(summary)}`;
      }

      const endpoint = orderForm.getAttribute('data-formspree');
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
})();
