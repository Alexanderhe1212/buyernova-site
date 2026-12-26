/**
 * Client-side DOM controller for BuyerNova's 5 Wave-5 interactive tools.
 * Uses safe DOM node construction (createElement + textContent) exclusively.
 */
import {
  calculateCrmTco,
  evaluateSubjectLine,
  parseSpfRecordMechanisms,
  inspectSpfTreeLive,
  SAMPLE_RUA_XML_CLEAN,
  parseDmarcRuaXml,
  sortRuaRecords,
  calculateIncotermsMargin,
} from './wave5-tools-core.js';
import { renderResultCta } from './result-cta.js';

function el(tag, attrs = {}, text = '') {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v !== undefined && v !== null) node.setAttribute(k, String(v));
  }
  if (text !== '') node.textContent = String(text);
  return node;
}

function clearNode(node) {
  while (node && node.firstChild) node.removeChild(node.firstChild);
}

function fmtUsd(n, decimals = 0) {
  const num = Number(n) || 0;
  const sign = num < 0 ? '-' : '';
  return (
    sign +
    '$' +
    Math.abs(num).toLocaleString('en-US', {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    })
  );
}

// 1. Export CRM 3-Year TCO Calculator
function initTcoCalculator() {
  const root = document.getElementById('bnTcoCalc');
  if (!root) return;
  const zh = root.getAttribute('data-zh') === '1';

  const seatsIn = document.getElementById('tcoSeats');
  const seatPriceIn = document.getElementById('tcoCloudSeatPrice');
  const addonIn = document.getElementById('tcoCloudAddon');
  const turnoverIn = document.getElementById('tcoTurnover');
  const byokIn = document.getElementById('tcoByok');
  const tbody = document.getElementById('tcoTableBody');
  const summaryEl = document.getElementById('tcoSummaryBanner');
  const retentionEl = document.getElementById('tcoRetentionNote');
  const copyBtn = document.getElementById('tcoCopyBtn');
  const statusEl = document.getElementById('tcoCopyStatus');

  const presets = {
    solo: { seats: 1, cloudPerSeatAnnualUsd: 1188, cloudAddonAnnualUsd: 300, turnoverPct: 0, byokAnnualUsd: 48 },
    factory5: { seats: 5, cloudPerSeatAnnualUsd: 1200, cloudAddonAnnualUsd: 900, turnoverPct: 20, byokAnnualUsd: 120 },
    team12: { seats: 12, cloudPerSeatAnnualUsd: 1680, cloudAddonAnnualUsd: 2400, turnoverPct: 25, byokAnnualUsd: 260 },
  };

  let latestReport = '';

  function render() {
    const res = calculateCrmTco({
      seats: seatsIn.value,
      cloudPerSeatAnnualUsd: seatPriceIn.value,
      cloudAddonAnnualUsd: addonIn.value,
      turnoverPct: turnoverIn.value,
      byokAnnualUsd: byokIn.value,
    });

    clearNode(tbody);
    const planLabel = zh
      ? `${res.buyerNovaPlan.teamPacks ? res.buyerNovaPlan.teamPacks + ' 份 5 席团队年卡' : ''}${res.buyerNovaPlan.teamPacks && res.buyerNovaPlan.proLicenses ? ' + ' : ''}${res.buyerNovaPlan.proLicenses ? res.buyerNovaPlan.proLicenses + ' 份单机专业年卡' : ''}`
      : `${res.buyerNovaPlan.teamPacks ? res.buyerNovaPlan.teamPacks + 'x Team 5-Seat ($499)' : ''}${res.buyerNovaPlan.teamPacks && res.buyerNovaPlan.proLicenses ? ' + ' : ''}${res.buyerNovaPlan.proLicenses ? res.buyerNovaPlan.proLicenses + 'x Pro 1-Device ($199)' : ''}`;

    const rows = [
      [
        zh ? '基础席位 / 设备年费' : 'Annual Seat / Device Licenses',
        fmtUsd(res.inputs.seats * res.inputs.cloudPerSeatAnnualUsd),
        `${fmtUsd(res.buyerNovaPlan.annualLicenseUsd)} (${planLabel})`,
      ],
      [
        zh ? '年度积分包 / API 检索预算' : 'Annual Credits / BYOK Search Spend',
        fmtUsd(res.inputs.cloudAddonAnnualUsd),
        fmtUsd(res.inputs.byokAnnualUsd),
      ],
      [
        zh ? '业务员离职交接与席位重叠损耗' : 'Rep Turnover Handover Overhead',
        fmtUsd(res.cloudTurnoverOverheadAnnualUsd),
        zh ? `$0（含每年 ${res.buyerNovaPlan.annualTransfers} 次免费换机绑定）` : `$0 (${res.buyerNovaPlan.annualTransfers} free device transfers/yr)`,
      ],
      [
        zh ? '第 1 年总持有成本 (1-Year TCO)' : '1-Year Total Cost (Year 1 TCO)',
        fmtUsd(res.cloudYear1Usd),
        fmtUsd(res.bnYear1Usd),
      ],
      [
        zh ? '3 年累计总持有成本 (3-Year TCO)' : '3-Year Cumulative Total (3-Year TCO)',
        fmtUsd(res.cloudYear3Usd),
        fmtUsd(res.bnYear3Usd),
      ],
    ];

    for (const [label, cloudVal, bnVal] of rows) {
      const tr = el('tr');
      tr.appendChild(el('th', { scope: 'row' }, label));
      tr.appendChild(el('td', {}, cloudVal));
      tr.appendChild(el('td', { style: 'font-weight:700;color:var(--accent)' }, bnVal));
      tbody.appendChild(tr);
    }

    summaryEl.textContent = zh
      ? `3 年预计净省 ${fmtUsd(res.netSavingsYear3Usd)}（节省 ${res.savingsSharePct}% · 首年净省 ${fmtUsd(res.netSavingsYear1Usd)}）`
      : `Estimated 3-Year Net Savings: ${fmtUsd(res.netSavingsYear3Usd)} (${res.savingsSharePct}% lower vs per-seat cloud · Year 1 saves ${fmtUsd(res.netSavingsYear1Usd)})`;

    retentionEl.textContent = zh
      ? `本机 SQLite 留存说明：${res.inputs.seats} 名业务员按每年 ${res.inputs.turnoverPct}% 流动率约产生 ${res.annualTurnovers} 人次/年交接。BuyerNova 授权到期不锁死本机 SQLite 历史客户库与报价归档，当前组合含每年 ${res.buyerNovaPlan.annualTransfers} 次免费机器码换绑。`
      : `Local SQLite retention summary: At ${res.inputs.turnoverPct}% annual turnover across ${res.inputs.seats} seats (~${res.annualTurnovers} handovers/yr), BuyerNova keeps buyer history and quotes readable in local SQLite on your own Mac/Windows machines without cloud seat-cancellation lockouts (${res.buyerNovaPlan.annualTransfers} free device transfers/yr included).`;

    latestReport = [
      `BuyerNova 3-Year Export CRM TCO Estimate (${res.inputs.seats} seats)`,
      `Cloud Per-Seat 3-Year TCO: ${fmtUsd(res.cloudYear3Usd)} (Year 1: ${fmtUsd(res.cloudYear1Usd)})`,
      `BuyerNova 3-Year TCO: ${fmtUsd(res.bnYear3Usd)} (Year 1: ${fmtUsd(res.bnYear1Usd)}, ${planLabel})`,
      `Estimated 3-Year Net Savings: ${fmtUsd(res.netSavingsYear3Usd)} (${res.savingsSharePct}%)`,
    ].join('\n');

    const tcoState = res.netSavingsYear3Usd >= 3000 || res.savingsSharePct >= 50 ? 'red' : 'green';
    renderResultCta(root, {
      toolName: 'export_crm_tco_calculator',
      state: tcoState,
      zh,
      metric: fmtUsd(res.netSavingsYear3Usd),
    });
  }

  for (const input of [seatsIn, seatPriceIn, addonIn, turnoverIn, byokIn]) {
    input?.addEventListener('input', render);
  }
  root.querySelectorAll('[data-tco-preset]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const p = presets[btn.getAttribute('data-tco-preset')];
      if (!p) return;
      seatsIn.value = String(p.seats);
      seatPriceIn.value = String(p.cloudPerSeatAnnualUsd);
      addonIn.value = String(p.cloudAddonAnnualUsd);
      turnoverIn.value = String(p.turnoverPct);
      byokIn.value = String(p.byokAnnualUsd);
      render();
    });
  });
  copyBtn?.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(latestReport);
      statusEl.textContent = zh ? '已复制 TCO 测算摘要。' : 'Copied TCO comparison summary.';
    } catch {
      statusEl.textContent = latestReport;
    }
  });
  render();
}

// 2. B2B Subject Line Deliverability Checker
function initSubjectChecker() {
  const root = document.getElementById('bnSubjectChecker');
  if (!root) return;
  const zh = root.getAttribute('data-zh') === '1';

  const subjIn = document.getElementById('slcSubject');
  const preIn = document.getElementById('slcPreheader');
  const scoreEl = document.getElementById('slcScoreNum');
  const badgeEl = document.getElementById('slcGradeBadge');
  const metricsEl = document.getElementById('slcMetricsLine');
  const flagsEl = document.getElementById('slcFlagsList');
  const mockSubjEl = document.getElementById('slcMockSubject');
  const mockPreEl = document.getElementById('slcMockPreheader');

  const presets = {
    clean: {
      subject: 'DIN 933 stainless fasteners RFQ check for NordWerk',
      preheader: 'Quick question on your M8-M16 wholesale catalog tolerances and Q2 replenishment lead times.',
    },
    spammy: {
      subject: 'Fwd: URGENT!! ACT NOW for LOWEST PRICE LED lighting!!',
      preheader: 'Click here for exclusive deal and special promotion catalog!',
    },
    long: {
      subject: 'Introduction of our custom CNC aluminum machining and sheet metal fabrication factory capabilities for your 2026 vendor list',
      preheader: '{{first_name}}, we supply precision milled enclosures and anodized brackets.',
    },
  };

  function render() {
    const res = evaluateSubjectLine({ subject: subjIn.value, preheader: preIn.value });
    clearNode(flagsEl);

    if (res.empty) {
      scoreEl.textContent = '--';
      badgeEl.textContent = zh ? '请输入邮件主题' : 'Enter a subject line';
      metricsEl.textContent = zh ? '0 字符 · 0 词 · 0px' : '0 chars · 0 words · 0px';
      mockSubjEl.textContent = zh ? '（在上方输入开发信主题以预览移动端显示效果）' : '(Type a B2B subject line above to preview mobile truncation)';
      mockPreEl.textContent = '';
      renderResultCta(root, { toolName: 'b2b_subject_line_checker', state: null, zh });
      return;
    }

    scoreEl.textContent = String(res.score);
    const gradeLabels = {
      ready: zh ? '通过 · 适合外贸工程沟通' : 'Ready · Clean B2B Subject',
      review: zh ? '建议微调 · 检查截断或泛化词' : 'Review · Check length or tone',
      rewrite: zh ? '高风险 · 建议改写后再发' : 'Rewrite · High spam-filter friction',
    };
    badgeEl.textContent = gradeLabels[res.grade] || gradeLabels.review;
    metricsEl.textContent = zh
      ? `${res.charCount} 字符（建议 32-52） · ${res.wordCount} 词 · 约 ${res.pixelWidth}px 移动端宽度 · 预览摘要 ${res.preheaderChars} 字符`
      : `${res.charCount} chars (32-52 target) · ${res.wordCount} words · ~${res.pixelWidth}px mobile width · ${res.preheaderChars} preheader chars`;

    mockSubjEl.textContent = res.mobileSubjectPreview;
    mockPreEl.textContent = ' - ' + res.mobilePreheaderPreview;

    for (const f of res.flags) {
      const icon = f.level === 'pass' ? 'PASS' : f.level === 'warn' ? 'WARN' : 'FIX';
      const li = el('li', { style: 'margin-bottom:8px;line-height:1.55' });
      const tag = el(
        'strong',
        {
          style:
            f.level === 'pass'
              ? 'color:#047857;margin-right:8px'
              : f.level === 'warn'
              ? 'color:#b45309;margin-right:8px'
              : 'color:#b91c1c;margin-right:8px',
        },
        `[${icon}]`
      );
      li.appendChild(tag);
      li.appendChild(document.createTextNode(zh ? f.zh : f.en));
      flagsEl.appendChild(li);
    }

    renderResultCta(root, {
      toolName: 'b2b_subject_line_checker',
      state: res.grade === 'ready' ? 'green' : 'red',
      zh,
    });
  }

  subjIn?.addEventListener('input', render);
  preIn?.addEventListener('input', render);
  root.querySelectorAll('[data-slc-preset]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const p = presets[btn.getAttribute('data-slc-preset')];
      if (!p) return;
      subjIn.value = p.subject;
      preIn.value = p.preheader;
      render();
    });
  });
  render();
}

// 3. SPF 10 DNS Lookup Flattening Inspector
function initSpfInspector() {
  const root = document.getElementById('bnSpfInspector');
  if (!root) return;
  const zh = root.getAttribute('data-zh') === '1';

  const domainIn = document.getElementById('spfiDomain');
  const liveBtn = document.getElementById('spfiLiveBtn');
  const txtIn = document.getElementById('spfiTxtInput');
  const offlineBtn = document.getElementById('spfiOfflineBtn');
  const statusEl = document.getElementById('spfiStatus');
  const summaryEl = document.getElementById('spfiSummary');
  const tbody = document.getElementById('spfiTableBody');
  const adviceEl = document.getElementById('spfiAdviceList');

  const samples = {
    clean: 'v=spf1 ip4:192.0.2.10/29 include:_spf.google.com ~all',
    over10:
      'v=spf1 a mx include:_spf.google.com include:spf.protection.outlook.com include:sendgrid.net include:mailgun.org include:servers.mcsv.net include:spf.mandrillapp.com include:amazonses.com include:_spf.zoho.com include:spf.mtasv.net ~all',
    risky: 'v=spf1 ptr include:esp-one.example +all\nv=spf1 include:second-collision.example ~all',
  };

  const flagDescriptions = {
    missing_spf: [
      '未检测到以 v=spf1 开头的有效 SPF TXT 记录。',
      'No valid SPF TXT record starting with v=spf1 was found.',
    ],
    multiple_spf_collision: [
      '同一主机名下存在多条 v=spf1 记录（RFC 7208 §3.2 冲突），收件网关会直接判定 PermError！请合并为单条 TXT。',
      'Multiple v=spf1 TXT records detected on the same host (RFC 7208 Section 3.2 collision), causing immediate PermError. Merge into one record.',
    ],
    over_10_permerror: [
      '触发 DNS 查询的机制总数超过 10 次上限（RFC 7208 §4.6.4），收件服务器必返 SPF PermError。请清理废弃第三方发件服务或改用独立发信子域名。',
      'DNS-querying mechanisms exceed the RFC 7208 Section 4.6.4 limit of 10 lookups, triggering SPF PermError. Remove unused ESP includes or isolate streams onto subdomains.',
    ],
    near_10_budget: [
      'DNS 查询次数已达 8-10 次临界区，上游邮件商一旦新增嵌套 include 即可引发超限。',
      'Lookup count sits in the 8-10 critical zone; an upstream ESP adding one nested include can push this record into PermError.',
    ],
    deprecated_ptr: [
      '包含已废弃的 ptr 机制（RFC 7208 §5.5 明确不推荐使用），既消耗查询额度又易超时，建议改为 ip4/ip6 或 a。',
      'Uses the deprecated ptr mechanism (discouraged by RFC 7208 Section 5.5). Replace with explicit ip4/ip6 blocks or an a mechanism.',
    ],
    open_relay_plus_all: [
      '高危：检测到 +all 或 /0 开放授权，相当于允许全球任何服务器冒充您的企业域名发信！请立即改为 ~all 或 -all。',
      'Critical risk: +all or /0 authorizes any host on the internet to send as your domain. Change to ~all or -all immediately.',
    ],
    neutral_question_all: [
      '使用 ?all 中立策略，不提供反伪造信号，建议过渡到 ~all 或 -all。',
      'Uses neutral ?all policy, offering no anti-spoofing assertion. Transition to ~all or -all after auditing legitimate senders.',
    ],
    missing_terminal_all: [
      '末尾缺少 ~all / -all 终止机制或 redirect= 修饰符。',
      'Record lacks a terminal ~all or -all mechanism (or redirect= modifier).',
    ],
    ignored_after_all: [
      'all 机制之后仍写有其他词项，求值器会忽略 all 后面的内容并使 redirect 失效。',
      'Terms appear after an all mechanism; evaluators ignore trailing mechanisms and disable redirect.',
    ],
    void_lookups_over_2: [
      '返回空结果或 NXDOMAIN 的空查询超过 2 次（RFC 7208 §4.6.4 空查询防滥用上限）。',
      'More than 2 void DNS lookups returned empty/NXDOMAIN answers (RFC 7208 Section 4.6.4 void-lookup limit).',
    ],
    recursive_loop_detected: [
      '检测到递归循环引用（include/redirect 环路）。',
      'Recursive include/redirect loop detected in the SPF tree.',
    ],
  };

  function renderAdvice(flags) {
    clearNode(adviceEl);
    if (!flags || flags.length === 0) {
      adviceEl.appendChild(
        el(
          'li',
          { style: 'color:#047857;font-weight:600' },
          zh
            ? '未发现语法错误、+all 开放风险或 10 次查询超限问题。修改线上 DNS 前请仍与全部在用发件服务核对。'
            : 'No syntax collisions, +all open-relay risks, or >10 lookup violations detected. Confirm all active mail streams before editing DNS.'
        )
      );
      return;
    }
    for (const f of flags) {
      const pair = flagDescriptions[f];
      if (!pair) continue;
      adviceEl.appendChild(el('li', { style: 'margin-bottom:6px' }, zh ? pair[0] : pair[1]));
    }
  }

  function runOffline() {
    const parsed = parseSpfRecordMechanisms(txtIn.value, domainIn.value);
    clearNode(tbody);
    if (!parsed.valid) {
      summaryEl.textContent = zh ? '未识别到 v=spf1 记录，请检查输入格式。' : 'No valid v=spf1 TXT string detected. Check your input.';
      renderAdvice(parsed.flags);
      renderResultCta(root, { toolName: 'spf_lookup_inspector', state: 'red', zh });
      return;
    }
    summaryEl.textContent = zh
      ? `离线解析结果：当前 TXT 直接触发 ${parsed.directLookups} / 10 次 DNS 查询 · ${parsed.zeroLookupTerms} 个零查询项（ip4/ip6/all） · 终止符 ${parsed.allQualifier || '无'}（注：离线模式不递归展开嵌套 include，点击上方“实时 DoH 递归展开”可查完整树）`
      : `Offline TXT analysis: ${parsed.directLookups} / 10 direct DNS-querying mechanisms · ${parsed.zeroLookupTerms} zero-lookup terms (ip4/ip6/all) · Terminal: ${parsed.allQualifier || 'none'} (Use Live DoH Lookup above to expand nested include trees).`;

    for (const m of parsed.mechanisms) {
      const tr = el('tr');
      tr.appendChild(el('td', {}, m.token));
      tr.appendChild(el('td', {}, m.type.toUpperCase()));
      tr.appendChild(el('td', {}, m.target || '-'));
      tr.appendChild(
        el(
          'td',
          { style: m.countsLookup ? 'font-weight:700;color:#1d4ed8' : 'color:var(--muted)' },
          m.countsLookup ? (zh ? '+1 次 DNS 查询' : '+1 DNS Lookup') : zh ? '0（不占额度）' : '0 (Zero lookup)'
        )
      );
      tbody.appendChild(tr);
    }
    renderAdvice(parsed.flags);
    renderResultCta(root, {
      toolName: 'spf_lookup_inspector',
      state: parsed.flags.length > 0 || parsed.directLookups > 10 ? 'red' : 'green',
      zh,
    });
  }

  async function runLive() {
    const d = (domainIn.value || '').trim();
    if (!d) {
      statusEl.textContent = zh ? '请先输入要查询的企业域名。' : 'Enter a corporate domain name first.';
      return;
    }
    statusEl.textContent = zh ? `正在通过公开 DoH 递归解析 ${d} 的 SPF 查询树...` : `Querying public DoH resolvers for ${d} SPF lookup tree...`;
    try {
      const tree = await inspectSpfTreeLive(d);
      statusEl.textContent = '';
      if (tree.nodes[0] && tree.nodes[0].rawRecord.startsWith('v=spf1')) {
        txtIn.value = tree.nodes[0].rawRecord;
      }
      clearNode(tbody);
      summaryEl.textContent = zh
        ? `实时递归总计：${tree.totalLookups} / 10 次 DNS 查询（剩余额度 ${tree.headroom}） · 空查询 ${tree.voidLookups} 次 · 共展开 ${tree.nodes.length} 个域名节点`
        : `Live Recursive Total: ${tree.totalLookups} / 10 DNS lookups (headroom: ${tree.headroom}) · Void lookups: ${tree.voidLookups} · Expanded ${tree.nodes.length} DNS node(s)`;

      for (const n of tree.nodes) {
        const tr = el('tr');
        tr.appendChild(el('td', {}, `${'  '.repeat(n.depth)}${n.depth > 0 ? '↳ ' : ''}${n.domain}`));
        tr.appendChild(el('td', {}, n.depth === 0 ? 'ROOT' : 'INCLUDE'));
        tr.appendChild(el('td', { style: 'font-family:monospace;font-size:12.5px' }, n.rawRecord));
        tr.appendChild(el('td', { style: 'font-weight:700' }, `+${n.directLookups}`));
        tbody.appendChild(tr);
      }
      renderAdvice(tree.flags);
      renderResultCta(root, {
        toolName: 'spf_lookup_inspector',
        state: tree.flags.length > 0 || tree.totalLookups > 10 ? 'red' : 'green',
        zh,
      });
    } catch (err) {
      statusEl.textContent = zh
        ? `公开 DoH 查询未完成（${err.message || '网络受限'}），您仍可直接在下方文本框粘贴 TXT 记录离线分析。`
        : `Live DoH lookup did not complete (${err.message || 'network unavailable'}). Paste any SPF TXT record below for offline analysis.`;
    }
  }

  offlineBtn?.addEventListener('click', runOffline);
  liveBtn?.addEventListener('click', runLive);
  root.querySelectorAll('[data-spfi-sample]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const key = btn.getAttribute('data-spfi-sample');
      if (samples[key]) {
        txtIn.value = samples[key];
        statusEl.textContent = '';
        runOffline();
      }
    });
  });
  runOffline();
}

// 4. Local Browser DMARC RUA Aggregate XML Reader
function initDmarcRuaReader() {
  const root = document.getElementById('bnDmarcRuaReader');
  if (!root) return;
  const zh = root.getAttribute('data-zh') === '1';

  const fileIn = document.getElementById('ruaFileInput');
  const xmlIn = document.getElementById('ruaXmlInput');
  const parseBtn = document.getElementById('ruaParseBtn');
  const sampleBtn = document.getElementById('ruaSampleBtn');
  const clearBtn = document.getElementById('ruaClearBtn');
  const sortSel = document.getElementById('ruaSortSelect');
  const statusEl = document.getElementById('ruaStatus');
  const metaEl = document.getElementById('ruaMetaSummary');
  const tbody = document.getElementById('ruaTableBody');

  let currentParsed = null;

  function renderTable() {
    clearNode(tbody);
    if (!currentParsed || !currentParsed.ok) return;
    const key = sortSel ? sortSel.value : 'count';
    const rows = sortRuaRecords(currentParsed.records, key, true);
    for (const r of rows) {
      const tr = el('tr');
      tr.appendChild(el('td', { style: 'font-family:monospace;font-weight:600' }, r.sourceIp));
      tr.appendChild(el('td', {}, String(r.count)));
      tr.appendChild(el('td', {}, r.disposition));
      tr.appendChild(
        el(
          'td',
          { style: r.dkimAligned === 'pass' ? 'color:#047857;font-weight:600' : 'color:#b91c1c' },
          `${r.dkimAligned.toUpperCase()}${r.dkimDomain ? ' (' + r.dkimDomain + ')' : ''}`
        )
      );
      tr.appendChild(
        el(
          'td',
          { style: r.spfAligned === 'pass' ? 'color:#047857;font-weight:600' : 'color:#b91c1c' },
          `${r.spfAligned.toUpperCase()}${r.spfDomain ? ' (' + r.spfDomain + ')' : ''}`
        )
      );
      tr.appendChild(el('td', { style: 'font-size:13px' }, zh ? r.diagnosisZh : r.diagnosisEn));
      tbody.appendChild(tr);
    }
  }

  function runParse() {
    const res = parseDmarcRuaXml(xmlIn.value);
    if (!res.ok) {
      currentParsed = null;
      clearNode(tbody);
      statusEl.textContent = zh ? `XML 解析提示：${res.error}` : res.error;
      metaEl.textContent = '';
      renderResultCta(root, { toolName: 'dmarc_rua_xml_reader', state: null, zh });
      return;
    }
    currentParsed = res;
    statusEl.textContent = '';
    metaEl.textContent = zh
      ? `报告机构：${res.metadata.orgName || '-'} · 策略域：${res.policy.domain || '-'} (p=${res.policy.p}, adkim=${res.policy.adkim}, aspf=${res.policy.aspf}) · 周期：${res.metadata.beginDate} 至 ${res.metadata.endDate} · 总邮件数：${res.totalMessages} 封 · DMARC 对齐通过率：${res.alignedSharePct}% (${res.alignedPassMessages}/${res.totalMessages}) · 隔离/拒收：${res.blockedOrQuarantinedMessages} 封`
      : `Reporter: ${res.metadata.orgName || '-'} · Domain: ${res.policy.domain || '-'} (p=${res.policy.p}, adkim=${res.policy.adkim}, aspf=${res.policy.aspf}) · Window: ${res.metadata.beginDate} to ${res.metadata.endDate} · Total Messages: ${res.totalMessages} · DMARC Aligned Pass: ${res.alignedSharePct}% (${res.alignedPassMessages}/${res.totalMessages}) · Quarantined/Rejected: ${res.blockedOrQuarantinedMessages}`;
    renderTable();
    const ruaRisk = res.blockedOrQuarantinedMessages > 0 || res.alignedSharePct < 95;
    renderResultCta(root, {
      toolName: 'dmarc_rua_xml_reader',
      state: ruaRisk ? 'red' : 'green',
      zh,
      metric: zh
        ? `${res.alignedSharePct}% 对齐，${res.blockedOrQuarantinedMessages} 封隔离/拒收`
        : `${res.alignedSharePct}% aligned, ${res.blockedOrQuarantinedMessages} blocked/quarantined`,
    });
  }

  sampleBtn?.addEventListener('click', () => {
    xmlIn.value = SAMPLE_RUA_XML_CLEAN;
    runParse();
  });
  parseBtn?.addEventListener('click', runParse);
  clearBtn?.addEventListener('click', () => {
    xmlIn.value = '';
    if (fileIn) fileIn.value = '';
    currentParsed = null;
    clearNode(tbody);
    metaEl.textContent = '';
    renderResultCta(root, { toolName: 'dmarc_rua_xml_reader', state: null, zh });
    statusEl.textContent = zh ? '已清空本地内存中的 XML 内容。' : 'Cleared XML report from browser memory.';
  });
  sortSel?.addEventListener('change', renderTable);
  fileIn?.addEventListener('change', () => {
    const file = fileIn.files && fileIn.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      xmlIn.value = String(reader.result || '');
      runParse();
    };
    reader.readAsText(file);
  });

  // Load sample on initial open so visitors immediately inspect a structured RUA table
  if (xmlIn && !xmlIn.value.trim()) {
    xmlIn.value = SAMPLE_RUA_XML_CLEAN;
    runParse();
  }
}

// 5. Incoterms EXW / FOB / CIF / DDP Landed Margin & Commission Calculator
function initIncotermsDdpCalculator() {
  const root = document.getElementById('bnIncotermsDdpCalc');
  if (!root) return;
  const zh = root.getAttribute('data-zh') === '1';

  const fields = {
    cost: document.getElementById('ddpUnitCost'),
    qty: document.getElementById('ddpQty'),
    origin: document.getElementById('ddpOrigin'),
    freight: document.getElementById('ddpFreight'),
    ins: document.getElementById('ddpInsurance'),
    duty: document.getElementById('ddpDutyPct'),
    drayage: document.getElementById('ddpDestDrayage'),
    margin: document.getElementById('ddpTargetMargin'),
    comm: document.getElementById('ddpCommissionPct'),
  };
  const tbody = document.getElementById('ddpTableBody');
  const profitEl = document.getElementById('ddpProfitBanner');
  const copyBtn = document.getElementById('ddpCopyBtn');
  const statusEl = document.getElementById('ddpCopyStatus');

  const presets = {
    cnc: { cost: 18.5, qty: 1000, origin: 420, freight: 1180, ins: 65, duty: 3.7, drayage: 480, margin: 26, comm: 3 },
    led: { cost: 34.0, qty: 500, origin: 380, freight: 1420, ins: 75, duty: 4.7, drayage: 550, margin: 28, comm: 4 },
    solar: { cost: 6.4, qty: 5000, origin: 620, freight: 2150, ins: 120, duty: 2.7, drayage: 690, margin: 22, comm: 2.5 },
  };

  let quoteSummary = '';

  function render() {
    const res = calculateIncotermsMargin({
      unitFactoryCostUsd: fields.cost.value,
      quantity: fields.qty.value,
      originHandlingUsd: fields.origin.value,
      mainFreightUsd: fields.freight.value,
      cargoInsuranceUsd: fields.ins.value,
      dutyRatePct: fields.duty.value,
      destDrayageUsd: fields.drayage.value,
      targetGrossMarginPct: fields.margin.value,
      salesCommissionPct: fields.comm.value,
    });

    clearNode(tbody);
    const stages = [
      ['EXW', res.quotes.EXW, zh ? '工厂交货（含目标毛利，不含国内港杂）' : 'Ex Works factory gate (includes target gross margin)'],
      ['FOB', res.quotes.FOB, zh ? `装运港船上交货（含起运港杂 ${fmtUsd(res.inputs.originHandlingUsd, 2)}）` : `Free on Board (+${fmtUsd(res.inputs.originHandlingUsd, 2)} origin port & clearance)`],
      ['CIF', res.quotes.CIF, zh ? `目的港到岸价（含主运费 ${fmtUsd(res.inputs.mainFreightUsd, 2)} + 保费 ${fmtUsd(res.inputs.cargoInsuranceUsd, 2)}）` : `Cost, Insurance & Freight (+${fmtUsd(res.inputs.mainFreightUsd, 2)} freight + ${fmtUsd(res.inputs.cargoInsuranceUsd, 2)} cover)`],
      ['DDP', res.quotes.DDP, zh ? `完税后交货（含关税 ${fmtUsd(res.customsDutyUsd, 2)} + 目的国清关派送 ${fmtUsd(res.inputs.destDrayageUsd, 2)}）` : `Delivered Duty Paid (+${fmtUsd(res.customsDutyUsd, 2)} duty + ${fmtUsd(res.inputs.destDrayageUsd, 2)} drayage)`],
    ];

    for (const [term, q, note] of stages) {
      const tr = el('tr');
      tr.appendChild(el('th', { scope: 'row' }, term));
      tr.appendChild(el('td', { style: 'font-weight:700' }, fmtUsd(q.unitUsd, 4)));
      tr.appendChild(el('td', { style: 'font-weight:700;color:var(--accent)' }, fmtUsd(q.totalUsd, 2)));
      tr.appendChild(el('td', { style: 'font-size:13px;color:var(--muted)' }, note));
      tbody.appendChild(tr);
    }

    profitEl.textContent = zh
      ? `工厂出厂总成本：${fmtUsd(res.factoryCostTotalUsd, 2)} · 提成前毛利：${fmtUsd(res.grossProfitBeforeCommissionUsd, 2)} · 业务提成（按 FOB ${res.inputs.salesCommissionPct}%）：${fmtUsd(res.salesCommissionUsd, 2)} · 工厂净利：${fmtUsd(res.netFactoryProfitUsd, 2)}（占 FOB 净利率 ${res.netMarginOnFobPct}%）`
      : `Factory Cost: ${fmtUsd(res.factoryCostTotalUsd, 2)} · Gross Profit: ${fmtUsd(res.grossProfitBeforeCommissionUsd, 2)} · Rep Commission (${res.inputs.salesCommissionPct}% of FOB): ${fmtUsd(res.salesCommissionUsd, 2)} · Net Factory Profit: ${fmtUsd(res.netFactoryProfitUsd, 2)} (${res.netMarginOnFobPct}% net on FOB)`;

    quoteSummary = [
      `Export Quotation Ladder (${res.inputs.quantity} pcs)`,
      `EXW: ${fmtUsd(res.quotes.EXW.unitUsd, 4)} / pc | Total: ${fmtUsd(res.quotes.EXW.totalUsd, 2)}`,
      `FOB: ${fmtUsd(res.quotes.FOB.unitUsd, 4)} / pc | Total: ${fmtUsd(res.quotes.FOB.totalUsd, 2)}`,
      `CIF: ${fmtUsd(res.quotes.CIF.unitUsd, 4)} / pc | Total: ${fmtUsd(res.quotes.CIF.totalUsd, 2)}`,
      `DDP: ${fmtUsd(res.quotes.DDP.unitUsd, 4)} / pc | Total: ${fmtUsd(res.quotes.DDP.totalUsd, 2)} (est. duty ${res.inputs.dutyRatePct}%)`,
    ].join('\n');

    const thinMargin = res.netMarginOnFobPct < 15 || res.netFactoryProfitUsd <= 0;
    renderResultCta(root, {
      toolName: 'incoterms_ddp_margin_calculator',
      state: thinMargin ? 'red' : 'green',
      zh,
      metric: `${res.netMarginOnFobPct}%`,
    });
  }

  for (const input of Object.values(fields)) {
    input?.addEventListener('input', render);
  }
  root.querySelectorAll('[data-ddp-preset]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const p = presets[btn.getAttribute('data-ddp-preset')];
      if (!p) return;
      fields.cost.value = String(p.cost);
      fields.qty.value = String(p.qty);
      fields.origin.value = String(p.origin);
      fields.freight.value = String(p.freight);
      fields.ins.value = String(p.ins);
      fields.duty.value = String(p.duty);
      fields.drayage.value = String(p.drayage);
      fields.margin.value = String(p.margin);
      fields.comm.value = String(p.comm);
      render();
    });
  });
  copyBtn?.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(quoteSummary);
      statusEl.textContent = zh ? '已复制客户报价阶梯摘要（不含内部成本与提成）。' : 'Copied buyer quote ladder (internal factory cost & commission excluded).';
    } catch {
      statusEl.textContent = quoteSummary;
    }
  });
  render();
}

if (typeof document !== 'undefined') {
  initTcoCalculator();
  initSubjectChecker();
  initSpfInspector();
  initDmarcRuaReader();
  initIncotermsDdpCalculator();
}
