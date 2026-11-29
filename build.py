#!/usr/bin/env python3
"""Static Bilingual SEO/GEO Website Compiler for RadarStack Software Studio & Buyer Radar.

Reads `config/brand.json`, `data/products.json`, `data/pricing.json`, and `data/articles.json`
and emits 18 pre-rendered static HTML5 routes (`dist/`), `sitemap.xml`, `robots.txt`, `llms.txt`,
IndexNow verification key, and `404.html`. Changing `brandName` or `siteUrl` in `config/brand.json`
rebrands the entire bilingual website in under 1 second.
"""
from __future__ import annotations

import html as h
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
INDEXNOW_KEY = "a8f4c291d7e04b6392c150e87a3b6d41"


def load_json(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def esc(val: str) -> str:
    return h.escape(str(val or ""), quote=True)


def build_site() -> None:
    brand = load_json("config/brand.json")
    products = load_json("data/products.json")
    pricing = load_json("data/pricing.json")
    articles = load_json("data/articles.json")

    site_url = brand["siteUrl"].rstrip("/")
    bname = brand["brandName"]
    dl = brand["downloads"]

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    shutil.copytree(ROOT / "public/assets", DIST / "assets")

    org_schema = {
        "@type": "Organization",
        "@id": f"{site_url}/#organization",
        "name": bname,
        "url": site_url,
        "email": brand["supportEmail"],
        "sameAs": [brand["githubOrgUrl"]],
        "contactPoint": {
            "@type": "ContactPoint",
            "contactType": "sales and license support",
            "email": brand["supportEmail"],
            "telephone": brand["whatsappDisplay"],
            "availableLanguage": ["English", "Chinese"],
        },
    }

    def pair_paths(en_path: str) -> tuple[str, str]:
        clean = "/" + en_path.strip("/") if en_path.strip("/") else "/"
        zh = "/zh" if clean == "/" else f"/zh{clean}"
        return clean, zh

    sitemap_routes: list[tuple[str, str]] = []

    def write_page(
        en_path: str,
        zh: bool,
        title: str,
        description: str,
        body_html: str,
        extra_graph: list[dict],
        active_nav: str = "",
        lastmod: str = "2026-11-29",
    ) -> None:
        p_en, p_zh = pair_paths(en_path)
        cur_path = p_zh if zh else p_en
        canon_url = f"{site_url}{cur_path}" if cur_path != "/" else site_url
        en_url = f"{site_url}{p_en}" if p_en != "/" else site_url
        zh_url = f"{site_url}{p_zh}"
        sitemap_routes.append((canon_url, lastmod))

        lang_attr = "zh-Hans" if zh else "en"
        switch_href = p_en if zh else p_zh
        switch_label = "EN · Global" if zh else "中文 · 中国出海版"

        nav_items = (
            [
                ("/zh", "首页", "home"),
                ("/zh/products/buyer-radar", "Buyer Radar 4.3", "radar"),
                ("/zh/products", "软件矩阵", "products"),
                ("/zh/open-source", "GitHub 开源", "oss"),
                ("/zh/pricing", "价格与购买", "pricing"),
                ("/zh/activate", "机器码激活", "activate"),
                ("/zh/docs", "教程与实战", "docs"),
            ]
            if zh
            else [
                ("/", "Home", "home"),
                ("/products/buyer-radar", "Buyer Radar 4.3", "radar"),
                ("/products", "Software Suite", "products"),
                ("/open-source", "GitHub & Open Source", "oss"),
                ("/pricing", "Pricing", "pricing"),
                ("/activate", "Buy & Activate", "activate"),
                ("/docs", "Playbooks & Docs", "docs"),
            ]
        )

        nav_html = "".join(
            f'<a href="{href}" class="{"active" if key == active_nav else ""}">{esc(lbl)}</a>'
            for href, lbl, key in nav_items
        )

        cta_top_href = "/zh/activate" if zh else "/activate"
        cta_top_txt = "获取激活码 →" if zh else "Get License →"

        schema_doc = {
            "@context": "https://schema.org",
            "@graph": [org_schema, *extra_graph],
        }

        footer_html = (
            f"""
  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div class="footer-col">
          <a class="brand-link" href="{'/zh' if zh else '/'}"><span class="brand-mark">R</span><span>{esc(bname)}</span></a>
          <p style="margin-top:10px">{esc(brand['brandTaglineZh'] if zh else brand['brandTaglineEn'])}</p>
          <p>✉️ <a href="mailto:{esc(brand['supportEmail'])}">{esc(brand['supportEmail'])}</a> · 💬 WhatsApp <a href="https://wa.me/{esc(brand['whatsappNumber'])}" target="_blank" rel="noopener">{esc(brand['whatsappDisplay'])}</a></p>
        </div>
        <div class="footer-col">
          <h4>{'旗舰软件与矩阵' if zh else 'Software Matrix'}</h4>
          <ul>
            <li><a href="{'/zh/products/buyer-radar' if zh else '/products/buyer-radar'}">Buyer Radar {esc(dl['latestVersion'])}</a></li>
            <li><a href="{'/zh/products' if zh else '/products'}">{'全部商业软件路线图' if zh else 'All Products & Suite'}</a></li>
            <li><a href="{'/zh/open-source' if zh else '/open-source'}">{'GitHub 开源项目中心' if zh else 'GitHub Open-Source Hub'}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>{'商业授权与闭环' if zh else 'Licensing & Checkout'}</h4>
          <ul>
            <li><a href="{'/zh/pricing' if zh else '/pricing'}">{'版本对比与透明定价' if zh else 'Pricing & Plans'}</a></li>
            <li><a href="{'/zh/activate' if zh else '/activate'}">{'提交 BRM 机器码领码' if zh else 'BRM Machine-Code Activation'}</a></li>
            <li><a href="{'/zh/docs/quickstart-installation-and-machine-code-activation' if zh else '/docs/quickstart-installation-and-machine-code-activation'}">{'Windows / Mac 安装指南' if zh else 'macOS & Windows Quickstart'}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>{'外贸获客工程专栏' if zh else 'Growth Playbooks'}</h4>
          <ul>
            <li><a href="{'/zh/docs/minor-language-b2b-buyer-discovery' if zh else '/docs/minor-language-b2b-buyer-discovery'}">{'24国小语种蓝海搜客法' if zh else '24-Language Native Search'}</a></li>
            <li><a href="{'/zh/docs/safe-cold-email-warmup-5-gate-verification' if zh else '/docs/safe-cold-email-warmup-5-gate-verification'}">{'5道门禁企业邮防封指南' if zh else '5-Gate Cold Email Safety'}</a></li>
            <li><a href="{esc(brand['githubOrgUrl'])}" target="_blank" rel="noopener">GitHub @Alexanderhe1212 ↗</a></li>
          </ul>
        </div>
      </div>
      <div style="border-top:1px solid rgba(148,163,184,0.14);padding-top:20px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px">
        <span>© 2026 {esc(bname)}. {'本地优先 · 一机一码数字签名保护 · 保留所有权利。' if zh else 'Local-First Privacy Architecture · ECDSA Hardware Licensing.'}</span>
        <span><a href="{switch_href}">{switch_label}</a> · <a href="/llms.txt">llms.txt</a> · <a href="/sitemap.xml">Sitemap</a></span>
      </div>
    </div>
  </footer>"""
        )

        doc = f"""<!DOCTYPE html>
<html lang="{lang_attr}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
  <link rel="canonical" href="{esc(canon_url)}">
  <link rel="alternate" hreflang="en" href="{esc(en_url)}">
  <link rel="alternate" hreflang="zh-Hans" href="{esc(zh_url)}">
  <link rel="alternate" hreflang="x-default" href="{esc(en_url)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{esc(bname)}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{esc(canon_url)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(description)}">
  <link rel="stylesheet" href="/assets/styles.css">
  <script type="application/ld+json">{json.dumps(schema_doc, ensure_ascii=False)}</script>
</head>
<body>
  <header class="site-header">
    <div class="container nav-inner">
      <a class="brand-link" href="{'/zh' if zh else '/'}"><span class="brand-mark">R</span><span>{esc(bname)}</span></a>
      <nav class="nav-links" aria-label="Main navigation">{nav_html}</nav>
      <div class="nav-actions">
        <a class="lang-pill" href="{switch_href}">{switch_label}</a>
        <a class="btn btn-primary btn-sm" href="{cta_top_href}">{cta_top_txt}</a>
      </div>
    </div>
  </header>
  <main id="main-content">
{body_html}
  </main>
{footer_html}
  <script src="/assets/app.js" defer></script>
</body>
</html>
"""
        rel_dir = DIST / cur_path.strip("/") if cur_path != "/" else DIST
        rel_dir.mkdir(parents=True, exist_ok=True)
        (rel_dir / "index.html").write_text(doc, encoding="utf-8")
        if cur_path != "/":
            flat_html = DIST / (cur_path.strip("/") + ".html")
            flat_html.parent.mkdir(parents=True, exist_ok=True)
            flat_html.write_text(doc, encoding="utf-8")

    # Shared Interactive Workbench Component
    def workbench_html(zh: bool) -> str:
        return f"""
    <div class="workbench" aria-label="{'Buyer Radar 4.3 实时仿真工作台' if zh else 'Buyer Radar 4.3 Interactive Preview'}">
      <div class="wb-top">
        <div class="wb-dots"><i style="background:#ef4444"></i><i style="background:#f59e0b"></i><i style="background:#10b981"></i>
          <strong style="font-size:12.5px;margin-left:8px;color:#e2e8f0">Buyer Radar {esc(dl['latestVersion'])} · {'本地客户端实机界面预览' if zh else 'Live Desktop Engine Preview'}</strong>
        </div>
        <div class="wb-tabs">
          <button type="button" class="wb-tab active" data-wb-tab="fission">{'🌐 24国小语种裂变' if zh else '🌐 24-Lang Native Fission'}</button>
          <button type="button" class="wb-tab" data-wb-tab="social">{'📱 7大社媒 + WhatsApp验号' if zh else '📱 Social & WhatsApp Scanner'}</button>
          <button type="button" class="wb-tab" data-wb-tab="queue">{'🛡️ 5道门禁先审后发' if zh else '🛡️ 5-Gate Review Queue'}</button>
        </div>
      </div>
      <div class="wb-body">
        <div class="wb-panel active" data-wb-panel="fission">
          <div class="fission-bar">
            <span style="font-size:13px;font-weight:700;color:#34d399">{'试玩体验：切换您的出口产品类目 →' if zh else 'Try live: Switch export vertical →'}</span>
            <select id="simCategory" aria-label="Export Category">
              <option value="perfume">{'美妆香氛 / 礼盒包装（香薰蜡烛·香水）' if zh else 'Fragrance, Cosmetics & Luxury Packaging'}</option>
              <option value="hardware">{'五金工具 / 建筑门窗配件' if zh else 'Hardware Tools & Architectural Fittings'}</option>
              <option value="lighting">{'家居灯饰 / 室内装饰品牌' if zh else 'Home Lighting & Interior Decor Brands'}</option>
            </select>
            <span style="font-size:12px;color:#94a3b8">{'模式：🔥 纯小语种蓝海（跳过英语内卷）' if zh else 'Mode: 🔥 Pure Native Blue-Ocean (Skip English Competition)'}</span>
          </div>
          <div id="simPills" class="pill-row"></div>
          <div class="table-scroll">
            <table class="demo-table">
              <thead><tr><th>{'目标市场' if zh else 'Market'}</th><th>{'清洗后真实品牌名' if zh else 'Verified Brand'}</th><th>{'独立站域名' if zh else 'Official Domain'}</th><th>{'采购/企业邮箱' if zh else 'Buyer Mailbox'}</th><th>{'AI 真买家评分' if zh else 'Site DNA Score'}</th></tr></thead>
              <tbody id="simTableBody"></tbody>
            </table>
          </div>
        </div>
        <div class="wb-panel" data-wb-panel="social">
          <p style="margin:0 0 12px;font-size:13.5px;color:#cbd5e1">{'深层帖子 URL 自动归一主页 + 当地母语高管头衔注入 + WhatsApp Web 扫码实测海外手机是否开通（自动剔除 +86 国内同行）：' if zh else 'Deep post/reel URL normalization + native executive role titles + live WhatsApp registration verification (auto-excludes +86):'}</p>
          <div class="table-scroll">
            <table class="demo-table">
              <thead><tr><th>{'渠道' if zh else 'Channel'}</th><th>{'高管 / 品牌主页' if zh else 'Decision-Maker / Profile'}</th><th>{'反查关联官网' if zh else 'Resolved Website'}</th><th>{'WhatsApp 实测状态' if zh else 'WhatsApp Status'}</th></tr></thead>
              <tbody>
                <tr><td>LinkedIn [FR]</td><td><strong>Fondatrice · Maison Candela Paris</strong></td><td><code>maisoncandela.fr</code></td><td><span class="pill">✓ 已开通 WhatsApp (+33 6...)</span></td></tr>
                <tr><td>LinkedIn [DE]</td><td><strong>Einkaufsleiter · DuftManufaktur GmbH</strong></td><td><code>duftmanufaktur.de</code></td><td><span class="pill">✓ MX 邮局存活 (einkauf@)</span></td></tr>
                <tr><td>Instagram</td><td><strong>@atelier_profumi_milano (42K Followers)</strong></td><td><code>atelierprofumi.it</code></td><td><span class="pill">✓ 已开通 WhatsApp (+39 3...)</span></td></tr>
              </tbody>
            </table>
          </div>
        </div>
        <div class="wb-panel" data-wb-panel="queue">
          <p style="margin:0 0 12px;font-size:13.5px;color:#cbd5e1">{'自动拦截盘点水文、卖参展名单中介与 privacy@/noreply@ 高危邮箱，生成 12 国母语定制开发信草稿，1 分钟人工审阅后后台按 18–30 秒拟人间隔匀速发出：' if zh else 'Automatically blocks listicles, data brokers, and toxic mailboxes (privacy@/noreply@). Review AI-tailored native-language drafts in 1 minute, then dispatch safely at 18–30s intervals:'}</p>
          <div class="bento-grid" style="grid-template-columns:repeat(auto-fit,minmax(260px,1fr))">
            <div class="card" style="padding:16px">
              <span class="card-badge">🇫🇷 French Auto-Draft · AI 92分</span>
              <h4 style="margin:0 0 6px">Maison Esteban (esteban.fr)</h4>
              <p style="font-size:12.5px;margin:0">"Bonjour l'équipe Esteban, En découvrant vos collections de bougies parfumées, nous vérifions d'abord la rigidité du carton et le calage anti-casse sur prototype physique..."</p>
            </div>
            <div class="card" style="padding:16px;border-color:rgba(245,158,11,0.35)">
              <span class="card-badge" style="color:#fbbf24;background:rgba(245,158,11,0.12)">🛡️ 门禁已自动拦截剔除</span>
              <h4 style="margin:0 0 6px">visitorslist.com / Cosmoprof List</h4>
              <p style="font-size:12.5px;margin:0">{'识别为「展会名单数据贩子」+ 高危投诉前缀，已从发信队列永久隔离，保护企业邮箱信誉。' if zh else 'Flagged as Trade-Show List Broker by Gate-1 Site DNA Verifier — permanently quarantined to protect your SMTP domain.'}</p>
            </div>
          </div>
        </div>
      </div>
    </div>"""

    def pricing_cards_html(zh: bool) -> str:
        cards = []
        for p in pricing:
            act_url = f"{'/zh' if zh else ''}/activate?plan={p['id']}"
            feats = "".join(f"<li>{esc(f)}</li>" for f in (p["featuresZh"] if zh else p["featuresEn"]))
            pop_cls = " featured" if p["popular"] else ""
            badge = (
                f'<span class="card-badge">{"🔥 85% 外贸企业首选" if zh else "🔥 MOST POPULAR FOR EXPORTERS"}</span>'
                if p["popular"]
                else f'<span class="card-badge">{esc(p["code"])}</span>'
            )
            init_price = f"¥{p['priceCnyAnnual']}" if zh else f"${p['priceUsdAnnual']}"
            u_ann_en = "one-time (7 days)" if p["id"] == "trial" else "/ year"
            u_mon_en = "one-time (7 days)" if p["id"] == "trial" else "/ month"
            u_ann_zh = "（7天体验）" if p["id"] == "trial" else "/ 年"
            u_mon_zh = "（7天体验）" if p["id"] == "trial" else "/ 月"
            init_unit = u_ann_zh if zh else u_ann_en
            cards.append(
                f"""
        <div class="card price-card{pop_cls}" id="{esc(p['id'])}">
          <div>
            {badge}
            <h3>{esc(p['nameZh'] if zh else p['nameEn'])}</h3>
            <div class="price-num" data-price-el
              data-usd-annual="{p['priceUsdAnnual']}" data-usd-monthly="{p['priceUsdMonthly']}"
              data-cny-annual="{p['priceCnyAnnual']}" data-cny-monthly="{p['priceCnyMonthly']}"
              data-unit-annual-en="{u_ann_en}" data-unit-monthly-en="{u_mon_en}"
              data-unit-annual-zh="{u_ann_zh}" data-unit-monthly-zh="{u_mon_zh}">
              {init_price} <small>{init_unit}</small>
            </div>
            <div class="price-note">{esc(p['billingNoteZh'] if zh else p['billingNoteEn'])}</div>
            <p>{esc(p['descZh'] if zh else p['descEn'])}</p>
            <ul class="check-list">{feats}</ul>
          </div>
          <a class="btn {'btn-primary' if p['popular'] else 'btn-secondary'}" style="width:100%" href="{act_url}">
            {'立即提交机器码开通 →' if zh else 'Select & Activate Machine Code →'}
          </a>
        </div>"""
            )
        return "\n".join(cards)

    # ── Build EN & ZH Routes ──
    for zh in (False, True):
        pfx = "/zh" if zh else ""
        software_schema = {
            "@type": "SoftwareApplication",
            "name": "Buyer Radar",
            "softwareVersion": dl["latestVersion"],
            "applicationCategory": "BusinessApplication",
            "operatingSystem": "Windows 10, Windows 11, macOS 12+",
            "offers": {
                "@type": "AggregateOffer",
                "lowPrice": "9",
                "highPrice": "499",
                "priceCurrency": "USD",
                "offerCount": "3",
            },
            "publisher": {"@id": f"{site_url}/#organization"},
        }

        home_faqs = (
            [
                ("为什么 Buyer Radar 采用本地桌面端，而不是纯网页 SaaS？", "外贸客户名录与企业 SMTP 邮箱密码是公司的核心商业机密。Buyer Radar 将所有挖掘到的买家、决策人、跟进记录加密存储在您自己电脑的本地 SQLite 数据库中，绝不上传第三方共享云，同时避免了云端共享 IP 发信导致的连坐封号。"),
                ("没有海外技术人员，Windows 和苹果电脑安装麻烦吗？", "完全免配置：Windows 10/11 解压即双击运行（已内置全部运行环境，无需装 Python）；macOS 拖入「应用程序」即可运行。首次打开复制屏幕上的 BRM 机器码，在本站激活中心粘贴注册码即可解锁。"),
                ("7天体验卡（¥49 / $9）和正式年卡功能有阉割吗？", "核心搜客功能完全一致！体验卡开放全部 24 国小语种母语裂变搜客、7 大社媒高管挖掘与每日 60 封先审后发额度，让您用真金白银的目标词验证效果；7 天内升级专业版年卡可 100% 全额抵扣体验费。"),
                ("后期你们发布的新软件或新版本怎么获取？", "所有商业版期内用户可在软件左上角一键检测 GitHub 最新版本热更新；同时我们会在本站「软件矩阵」与「GitHub 开源中心」持续发布外贸效率、报价核验与 AI 自动化系列工具。"),
            ]
            if zh
            else [
                ("Why is Buyer Radar a local-first desktop app instead of a cloud SaaS?", "Your discovered overseas buyer lists and corporate SMTP credentials are your core trade secrets. Buyer Radar stores 100% of your leads locally in an encrypted SQLite vault on your Mac or PC—never in a shared SaaS database—and sends directly through your own mailbox IP without shared-pool blacklisting."),
                ("Does Buyer Radar require Python or technical setup on Windows or macOS?", "Zero setup required. Windows 10/11 ships as a standalone x64 executable (`BuyerRadar.exe`), and macOS ships as a signed `.dmg` bundle for Apple Silicon & Intel. Launch, copy your `BRM-XXXX-XXXX-XXXX` hardware code, and paste your `BRK1` license key."),
                ("How does 24-language native minor-language search find better buyers?", "Over 70% of regional European, Latin American, and Middle Eastern brands build websites exclusively in French, German, Italian, Spanish, Polish, or Arabic. Pure Native Mode skips overcrowded English queries so you reach high-margin local buyers your competitors never see."),
                ("Can I try Buyer Radar before purchasing an annual Pro or Team license?", "Yes. Grab a 7-Day Live Trial Pass ($9 / ¥49) to run real searches in your own export category; 100% of your trial fee is credited toward an annual Pro or Team upgrade within 7 days."),
            ]
        )

        faq_schema = {
            "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in home_faqs],
        }

        prod_cards = "".join(
            f"""
        <div class="card">
          <span class="card-badge">{esc(p['badgeZh'] if zh else p['badgeEn'])}</span>
          <h3>{esc(p['nameZh'] if zh else p['nameEn'])}</h3>
          <p>{esc(p['pitchZh'] if zh else p['pitchEn'])}</p>
          <ul class="check-list">{''.join(f'<li>{esc(x)}</li>' for x in (p['highlightsZh'] if zh else p['highlightsEn']))}</ul>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
            <strong style="color:#34d399;font-size:13.5px">{esc(p['priceFromZh'] if zh else p['priceFromEn'])}</strong>
            <a class="btn btn-secondary btn-sm" href="{esc(p['urlZh'] if zh else p['urlEn'])}">{esc(p['ctaPrimaryZh'] if zh else p['ctaPrimaryEn'])}</a>
          </div>
        </div>"""
            for p in products
        )

        faq_html = "".join(
            f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>'
            for q, a in home_faqs
        )

        # 1. HOME PAGE
        home_body = f"""
    <section class="hero">
      <div class="container">
        <div class="eyebrow">🚀 {'旗舰首发 Buyer Radar ' + dl['latestVersion'] + ' · 24国母语蓝海引擎已上线' if zh else 'NEW RELEASE: Buyer Radar ' + dl['latestVersion'] + ' · 24-Language Native Discovery'}</div>
        <h1>{('跳出英语内卷红海，<br><span class="gradient-text">用 24 国本土母语精准捕获全球真买家</span>' if zh else 'Stop Competing on Crowded English Keywords.<br><span class="gradient-text">Discover Local B2B Buyers in 24 Native Languages.</span>')}</h1>
        <p class="hero-sub">{('专为中国出海工厂、跨境品牌与全球 B2B 团队打造的本地优先商业软件矩阵。从 24 国母语独立站裂变、7 大社媒高管穿透、WhatsApp 实测验号，到 5 道门禁 AI 先审后发，数据 100% 留存您自己的电脑。' if zh else 'Local-first AI acquisition and trade automation software studio. Uncover non-English local brands across Europe, LatAm & MENA, verify WhatsApp & executive emails, and run 5-gate safe outreach from your own Mac or Windows PC.')}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary" href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener">⬇️ {'下载 Windows 独立版 (.zip)' if zh else 'Download for Windows 10/11'}</a>
          <a class="btn btn-secondary" href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener">🍎 {'下载 macOS 签名版 (.dmg)' if zh else 'Download for macOS (.dmg)'}</a>
          <a class="btn btn-secondary" href="{pfx}/activate?plan=trial">🔑 {'¥49 / $9 申请 7 天真机体验码' if zh else 'Get 7-Day Trial Pass ($9)'}</a>
        </div>
        <div class="hero-meta">
          <span>✓ {'免装 Python 解压即用' if zh else 'Zero-Dependency Standalone Installer'}</span>
          <span>✓ {'ECDSA 硬件一机一码保护' if zh else 'ECDSA P-256 Hardware Licensing'}</span>
          <span>✓ {'客户资产 100% 本地私有存储' if zh else '100% Local SQLite Data Privacy'}</span>
        </div>

        <div class="trust-strip">
          <div class="trust-item"><strong>🌐 {'24 国地道母语商业裂变' if zh else '24 Native Trade Languages'}</strong><span>{'法/德/意/西/荷/波兰/阿联酋/日韩跳过英语同行轰炸' if zh else 'FR, DE, IT, ES, NL, PL, AR, JA, KO & 15 more local markets'}</span></div>
          <div class="trust-item"><strong>🛡️ {'5 道发信前真买家门禁' if zh else '5-Gate Pre-Send Safety'}</strong><span>{'自动剔除水文博客、名单贩子与高危投诉邮箱' if zh else 'Blocks listicles, data brokers & toxic compliance mailboxes'}</span></div>
          <div class="trust-item"><strong>💬 {'WhatsApp 扫码实测核验' if zh else 'Live WhatsApp Verifier'}</strong><span>{'批量实测海外号码是否开通，严格过滤 +86 号段' if zh else 'Verifies active overseas WhatsApp accounts, excludes +86'}</span></div>
          <div class="trust-item"><strong>🔒 {'本地优先 · 绝不卖客户库' if zh else 'Zero Cloud Data Leakage'}</strong><span>{'自有企业邮箱直发，100→220 封/日阶梯养号防封' if zh else 'Direct corporate SMTP with 18–30s human jitter warm-up'}</span></div>
        </div>

        {workbench_html(zh)}
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <h2>{'不止一款工具：持续进化的外贸与 AI 软件矩阵' if zh else 'One Tech Studio. A Growing Matrix of Revenue Software.'}</h2>
          <p>{'以旗舰获客软件 Buyer Radar 为核心，结合 GitHub 开源工具引流与商业专业版闭环，一站式武装您的出海团队。' if zh else 'Starting with Buyer Radar 4.3 and expanding across team anti-collision outreach, quotation verification, and open-source GitHub utilities.'}</p>
        </div>
        <div class="bento-grid">{prod_cards}</div>
      </div>
    </section>

    <section class="section" style="padding-top:20px">
      <div class="container">
        <div class="section-head">
          <h2>{'为什么外贸老板纷纷从「高价年费 SaaS」迁往 Buyer Radar？' if zh else 'Why Export Teams Switch from Expensive Cloud SaaS to Buyer Radar'}</h2>
          <p>{'拒绝花两三万买全行业共享的陈旧死名单，用十分之一的成本掌握实时一手海外买家生产线。' if zh else 'Own your acquisition engine locally at a fraction of legacy B2B database subscriptions.'}</p>
        </div>
        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'对比维度' if zh else 'Capability'}</th>
                <th><strong>Buyer Radar {esc(dl['latestVersion'])} ({esc(bname)})</strong></th>
                <th>{'传统国内高价外贸软件 / 海关库' if zh else 'Legacy Trade SaaS ($2,500–$5,000/yr)'}</th>
                <th>{'海外英文工具拼凑 (Apollo + Instantly)' if zh else 'Stitched Cloud Stack ($3,000+/yr)'}</th>
              </tr>
            </thead>
            <tbody>
              <tr><td><strong>{'非英语国家本土挖掘' if zh else 'Minor-Language Local Buyers'}</strong></td><td>✅ <strong>{'内置 24 国地道母语商业词裂变 + 纯小语种模式' if zh else '24-Language Native Fission + Pure Native Mode'}</strong></td><td>❌ {'仅靠英文词或滞后报关单，同行几百家抢同一客户' if zh else 'Shared historical customs records pitched by 500+ factories'}</td><td>⚠️ {'以英语美区为主，缺乏外贸小语种裂变' if zh else 'English-centric; misses local EU/LatAm native sites'}</td></tr>
              <tr><td><strong>{'客户数据隐私安全' if zh else 'Data Ownership & Privacy'}</strong></td><td>✅ <strong>{'100% 存在您自己电脑 SQLite，断网可查永不丢失' if zh else '100% Local SQLite on Your Mac/PC'}</strong></td><td>❌ {'存于平台服务器，到期不续费即锁死甚至撞单' if zh else 'Locked in vendor cloud; lost if subscription ends'}</td><td>⚠️ {'云端托管，按联系人额度层层加价' if zh else 'Cloud-hosted with strict per-credit overages'}</td></tr>
              <tr><td><strong>{'群发防封与垃圾过滤' if zh else 'Anti-Ban & Junk Filtering'}</strong></td><td>✅ <strong>{'5 道门禁识别真独立站 + 1 分钟先审后发队列' if zh else '5-Gate Site DNA Verifier + 1-Min Review Queue'}</strong></td><td>❌ {'经常把开发信盲发给新闻水文与投诉邮箱导致封号' if zh else 'High bounce & spam-trap risk from stale scraped lists'}</td><td>✅ {'支持养号，但无外贸独立站真伪 DNA 质检' if zh else 'Good warm-up, but no B2B storefront DNA filter'}</td></tr>
              <tr><td><strong>{'综合投入成本' if zh else 'Annual Total Cost'}</strong></td><td>✅ <strong>{'¥1,280 / 年（体验卡仅 ¥49）' if zh else '$199 / year ($9 7-day trial)'}</strong></td><td>❌ {'¥19,800 – ¥39,800 / 年（强绑销售合同）' if zh else '$2,800 – $5,500 / year annual lock-in'}</td><td>❌ {'$2,400 – $4,000+ / 年（多平台叠加扣费）' if zh else '$2,400 – $4,000+ / year across 3 subscriptions'}</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:10px">
      <div class="container">
        <div class="section-head">
          <h2>{'简单透明的商业授权定价' if zh else 'Transparent, Founder-Friendly Licensing'}</h2>
          <p>{'先花一杯咖啡钱真机实测 7 天，看到真实海外客户邮箱与回复后再升级年卡（体验费全额抵扣）。' if zh else 'Validate on your own keywords for 7 days first—upgrade only after you see real verified buyer leads.'}</p>
        </div>
        <div class="billing-toggle-bar">
          <div class="seg-group">
            <button type="button" class="seg-btn active" data-cycle="annual">{'年付省 43%（含全年更新）' if zh else 'Annual Billing (Save 43%)'}</button>
            <button type="button" class="seg-btn" data-cycle="monthly">{'按月灵活订阅' if zh else 'Monthly'}</button>
          </div>
          <div class="seg-group">
            <button type="button" class="seg-btn {'active' if zh else ''}" data-currency="CNY">CNY (¥ 人民币)</button>
            <button type="button" class="seg-btn {'' if zh else 'active'}" data-currency="USD">USD ($ 美金)</button>
          </div>
        </div>
        <div class="pricing-grid">{pricing_cards_html(zh)}</div>
      </div>
    </section>

    <section class="section" style="padding-top:10px">
      <div class="container prose">
        <h2 style="text-align:center">{'常见问题解答（购买与激活前必读）' if zh else 'Frequently Asked Questions'}</h2>
        {faq_html}
      </div>
    </section>"""

        write_page(
            "/",
            zh,
            f"{bname} | {'24国小语种外贸获客软件 Buyer Radar 官方网站' if zh else 'Buyer Radar 4.3 & Local-First AI B2B Sales Tools'}",
            (
                "下载 Buyer Radar 4.3 旗舰外贸获客桌面软件：支持 24 国小语种母语裂变搜客、7 大社媒高管穿透、WhatsApp 实测验号与 5 道门禁防封开发信，¥49 真机体验。"
                if zh
                else "Official home of Buyer Radar 4.3: 24-language native B2B buyer search, social decision-maker discovery, WhatsApp verifier, and safe cold outreach."
            ),
            home_body,
            [software_schema, faq_schema],
            active_nav="home",
        )

        # 2. FLAGSHIP PRODUCT PAGE: /products/buyer-radar
        radar_body = f"""
    <section class="hero" style="padding-bottom:24px">
      <div class="container">
        <div class="eyebrow">⚡ Buyer Radar v{esc(dl['latestVersion'])} · {'双端原生签名商用版' if zh else 'Signed Universal macOS & Windows x64'}</div>
        <h1>{('Buyer Radar 4.3 全球买家雷达<br><span class="gradient-text">从「母语搜客」到「安全成交」的全闭环桌面工作台</span>' if zh else 'Buyer Radar 4.3 Desktop Workbench<br><span class="gradient-text">From 24-Language Discovery to Verified Replies</span>')}</h1>
        <p class="hero-sub">{('专为解决外贸搜客三大顽疾而生：① 只搜英文漏掉 70% 本土高毛利客户；② 社媒搜不出人且联系不上；③ 盲目群发导致企业邮箱进垃圾箱。' if zh else 'Engineered to solve the three hardest bottlenecks in B2B export sales: English-only search blindspots, broken social scraping, and domain-burning blind email blasts.')}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary" href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener">⬇️ {'下载 Windows 10/11 免安装版' if zh else 'Download Windows x64 (.zip)'}</a>
          <a class="btn btn-secondary" href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener">🍎 {'下载 macOS 安装镜像 (.dmg)' if zh else 'Download macOS (.dmg)'}</a>
          <a class="btn btn-secondary" href="{pfx}/activate?plan=pro">🔑 {'获取本机 BRM 激活注册码 →' if zh else 'Purchase & Activate BRM Key →'}</a>
        </div>
        {workbench_html(zh)}
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <h2>{'六大核心商用引擎拆解' if zh else 'Six Production-Grade Acquisition Engines Inside'}</h2>
        </div>
        <div class="bento-grid">
          <div class="card"><span class="card-badge">MODULE 01</span><h3>{'24 国小语种母语商业裂变' if zh else '24-Language Native Keyword Fission'}</h3><p>{'支持「智能双轨」与「纯小语种蓝海模式」，内置 13 大出口类目母语行话库（0ms 响应）+ 大模型地道商业词缓存，支持瑞士(德+法)、比利时(法+荷)双母语并发。' if zh else 'Dual-track or Pure Native Blue-Ocean search across 24 languages with an instant 13-vertical commercial glossary and localized Google country/language routing.'}</p></div>
          <div class="card"><span class="card-badge">MODULE 02</span><h3>{'7 大海外社媒深链归一与反查官网' if zh else '7-Platform Social & Website Resolver'}</h3><p>{'覆盖 LinkedIn 决策人、Instagram、Facebook、X、Telegram、Reddit，自动从帖子/Reels 深链归一品牌主页，并一键反查企业独立站与采购邮箱。' if zh else 'Normalizes deep post/status/reel URLs into clean profiles across LinkedIn, IG, FB, X, Telegram & Reddit, then resolves official company domains and emails in 1 click.'}</p></div>
          <div class="card"><span class="card-badge">MODULE 03</span><h3>{'国际展会参展商两跳穿透引擎' if zh else '2-Hop Global Trade-Show Exhibitor Hunter'}</h3><p>{'内置 Cosmoprof、Ambiente、Maison&Objet 等全球顶级行业展会检索式，支持直接粘贴任意展会官方展商名录网址，自动穿透展商详情页提取真实独立站。' if zh else 'Built-in presets for major global trade fairs plus 2-hop exhibitor directory penetration that extracts each exhibitor’s real external website.'}</p></div>
          <div class="card"><span class="card-badge">MODULE 04</span><h3>{'WhatsApp Web 扫码实测开通核验' if zh else 'Live WhatsApp Registration Verifier'}</h3><p>{'告别空号盲加：扫码登录您自己的 WhatsApp Web，按 5–8 秒防封安全间隔批量实测海外电话是否已注册开通 WhatsApp，并硬性剔除全部 +86 号码。' if zh else 'Verify whether extracted overseas mobile numbers have active WhatsApp accounts with 5–8s safety pacing while strictly filtering out +86 domestic numbers.'}</p></div>
          <div class="card"><span class="card-badge">MODULE 05</span><h3>{'5 道门禁质检 + 1 分钟先审后发队列' if zh else '5-Gate Site DNA + 1-Min Review Queue'}</h3><p>{'自动查验 Shopify/WooCommerce/商品库 DNA、MX 邮局记录与高危前缀，提取干净品牌短名，生成 12 语种定制信，人工扫一眼确认后后台关页面匀速代发。' if zh else 'Verifies storefront DNA and DNS MX records, sanitizes brand short-names, stages 12-language AI drafts for a 60-second human review, and dispatches with 18–30s jitter.'}</p></div>
          <div class="card"><span class="card-badge">MODULE 06</span><h3>{'外贸十步全流程 CRM 与回信熔断' if zh else '10-Stage Trade CRM & Reply Circuit Breaker'}</h3><p>{'从「已背调待开发 → 开发信已发 → 客户已回复人工介入 → 寄样打样 → PI 定金 → 翻单复购」全链路留档，检测到客户回信立即停止自动跟进并高亮提醒。' if zh else 'Track every prospect from initial outreach to sample, PI, and repeat order, with automatic IMAP reply detection that halts follow-ups immediately.'}</p></div>
        </div>
      </div>
    </section>"""

        write_page(
            "/products/buyer-radar",
            zh,
            f"Buyer Radar {dl['latestVersion']} | {'24国小语种搜客+社媒穿透+防封开发信桌面软件' if zh else '24-Language B2B Buyer Search & Safe Outreach'}",
            (
                "深入了解 Buyer Radar 4.3 六大核心引擎：24 国小语种母语裂变、7 大社媒反查官网、国际展会两跳穿透、WhatsApp 实测验号与 5 道门禁防封队列。"
                if zh
                else "Technical breakdown of Buyer Radar 4.3 for macOS & Windows: 24-language native buyer search, 7-platform social discovery, WhatsApp check & 5-gate outreach."
            ),
            radar_body,
            [software_schema],
            active_nav="radar",
        )

        # 3. SOFTWARE MATRIX HUB: /products
        matrix_body = f"""
    <section class="section">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🧩 {'多软件产品矩阵 · 持续上新' if zh else 'MULTI-PRODUCT SOFTWARE STUDIO'}</div>
          <h1>{'我们的商业软件与行业工具矩阵' if zh else 'Commercial Software & Trade Automation Matrix'}</h1>
          <p>{'所有桌面软件均遵循「本地数据私有、买断/年付高性价比、真实业务闭环」工程标准，共用统一硬件授权体系。' if zh else 'Every tool we ship is local-first, evidence-bounded, and engineered around real B2B revenue workflows.'}</p>
        </div>
        <div class="bento-grid">{prod_cards}</div>
      </div>
    </section>"""

        write_page(
            "/products",
            zh,
            f"{'软件产品矩阵：Buyer Radar 与外贸自动化套件' if zh else 'Software Product Matrix: Buyer Radar & B2B Tools'} | {bname}",
            (
                f"浏览 {bname} 旗下全部商业软件：旗舰全球搜客系统 Buyer Radar 4.3、多团队防撞单套件 OutreachPilot 与外贸计费重核验工具。"
                if zh
                else f"Explore all commercial desktop and workflow tools by {bname}: Buyer Radar 4.3, OutreachPilot Team Guard, and TradeQuote CBM precision utilities."
            ),
            matrix_body,
            [software_schema],
            active_nav="products",
        )

        # 4. GITHUB & OPEN-SOURCE HUB: /open-source
        oss_body = f"""
    <section class="section">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⭐ GitHub Ecosystem & Releases</div>
          <h1>{'GitHub 开源引流矩阵 & 官方安装包分发中心' if zh else 'GitHub Open-Source Tools & Official Release Hub'}</h1>
          <p>{'我们坚持把通用基础组件开源在 GitHub 接受全球开发者检验，并通过 GitHub Releases 分发经过自动化测试与代码签名的 Windows / macOS 官方安装包。' if zh else 'We publish open-source utilities and verified cross-platform binary releases on GitHub—combining transparent engineering with commercial-grade desktop suites.'}</p>
        </div>
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">GITHUB RELEASES · v{esc(dl['latestVersion'])}</span>
            <h3>Buyer Radar Dual-OS Installer Feed</h3>
            <p>{'每次版本迭代均通过 GitHub Actions 云端自动运行 30 项安全与功能回归测试，编译产出签名版 macOS .dmg 与免配置 Windows x64 .zip。' if zh else 'Automated CI/CD builds and verifies every macOS Universal .dmg and standalone Windows x64 .zip against our 30-test security suite.'}</p>
            <div style="display:flex;gap:10px;flex-wrap:wrap">
              <a class="btn btn-primary btn-sm" href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener">Windows x64 (.zip) ↗</a>
              <a class="btn btn-secondary btn-sm" href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener">macOS (.dmg) ↗</a>
            </div>
          </div>
          <div class="card">
            <span class="card-badge">OPEN-SOURCE ROADMAP</span>
            <h3>{'即将陆续开源的引流工具集' if zh else 'Upcoming Open-Source Developer & Trade CLI Kits'}</h3>
            <ul class="check-list">
              <li>{'外贸 24 国小语种商业词裂变词典子集 (b2b-multilingual-glossary)' if zh else 'b2b-multilingual-glossary: Idiomatic B2B search terms across 24 languages'}</li>
              <li>{'独立站真伪买家 HTML DNA 轻量检测脚本 (storefront-dna-check)' if zh else 'storefront-dna-check: Detect real e-commerce/B2B sites vs. listicle blogs'}</li>
              <li>{'外贸装箱 CBM 与空海运材积重/实重核验 CLI (cbm-chargeable-weight)' if zh else 'cbm-chargeable-weight: Master-carton CBM & volumetric freight calculator'}</li>
            </ul>
            <a class="btn btn-secondary btn-sm" href="{esc(brand['githubOrgUrl'])}" target="_blank" rel="noopener">{'访问官方 GitHub 主页 →' if zh else 'Follow on GitHub →'}</a>
          </div>
        </div>
      </div>
    </section>"""

        write_page(
            "/open-source",
            zh,
            f"{'GitHub 开源矩阵与官方安装包下载中心' if zh else 'GitHub Open-Source Tools & Official Downloads'} | {bname}",
            (
                f"查看 {bname} 在 GitHub 发布的官方签名版安装包与开源外贸/AI 工具集，透明可信，支持软件内一键检测热更新。"
                if zh
                else f"Download verified macOS and Windows releases and explore open-source B2B engineering utilities published by {bname} on GitHub."
            ),
            oss_body,
            [],
            active_nav="oss",
        )

        # 5. PRICING PAGE: /pricing
        pricing_body = f"""
    <section class="section">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">💎 {'0 套路透明授权 · 体验费可全额抵扣年卡' if zh else 'TRANSPARENT HARDWARE LICENSING'}</div>
          <h1>{'选择适合您的商业授权方案' if zh else 'Simple Pricing That Pays for Itself on Your First Order'}</h1>
          <p>{'所有授权均采用 ECDSA P-256 硬件机器码数字签名，一次激活立即解锁本地私有搜客与安全发信全闭环。' if zh else 'Every plan includes local SQLite data ownership, 24-language native search, and zero per-lead credit fees.'}</p>
        </div>
        <div class="billing-toggle-bar">
          <div class="seg-group">
            <button type="button" class="seg-btn active" data-cycle="annual">{'年付省 43%（最划算）' if zh else 'Annual Billing (Save 43%)'}</button>
            <button type="button" class="seg-btn" data-cycle="monthly">{'月付体验' if zh else 'Monthly'}</button>
          </div>
          <div class="seg-group">
            <button type="button" class="seg-btn {'active' if zh else ''}" data-currency="CNY">CNY (¥ 人民币)</button>
            <button type="button" class="seg-btn {'' if zh else 'active'}" data-currency="USD">USD ($ 美金)</button>
          </div>
        </div>
        <div class="pricing-grid">{pricing_cards_html(zh)}</div>
      </div>
    </section>"""

        write_page(
            "/pricing",
            zh,
            f"{'价格方案：Buyer Radar 7天体验卡、专业版与团队版' if zh else 'Pricing & Plans: Buyer Radar 7-Day Trial, Pro & Team'} | {bname}",
            (
                "查看 Buyer Radar 4.3 官方授权价格：¥49 七天真机体验卡（升级年卡全额抵扣）、¥1,280/年专业出海版与 ¥2,980/年五席位企业团队版。"
                if zh
                else "Compare Buyer Radar 4.3 licensing tiers: $9 7-Day Live Trial Pass (100% credited on upgrade), $199/yr Pro Commercial Edition, and $499/yr 5-Seat Team Suite."
            ),
            pricing_body,
            [software_schema],
            active_nav="pricing",
        )

        # 6. CHECKOUT & MACHINE-CODE ACTIVATION CENTER: /activate
        activate_body = f"""
    <section class="section">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🔐 {'ECDSA P-256 一机一码实时核验与开通中心' if zh else 'INSTANT HARDWARE LICENSE CHECKOUT & ACTIVATION'}</div>
          <h1>{'在线购买 & 提交本机 BRM 机器码获取激活码' if zh else 'Order & Submit Your BRM Machine Code'}</h1>
          <p>{'三步完成闭环：① 下载打开软件复制屏幕上的 BRM 机器码 → ② 扫码或卡付完成订单 → ③ 收到 BRK1 专属签名注册码粘贴即激活！' if zh else '3-step activation: (1) Install & copy the BRM code shown in Buyer Radar, (2) complete payment & submit your code below, (3) paste your signed BRK1 license key.'}</p>
        </div>

        <div class="checkout-grid">
          <div class="card">
            <h3>{'第一步：填写授权信息并实时核验机器码' if zh else 'Step 1: Validate Your Hardware Machine Code'}</h3>
            <form id="licenseOrderForm" data-wa="{esc(brand['whatsappNumber'])}" data-email="{esc(brand['supportEmail'])}" data-formspree="{esc(brand['checkout']['formspreeEndpoint'])}">
              <div class="form-field">
                <label for="orderPlan">{'选择授权套餐档位 *' if zh else 'Select License Tier *'}</label>
                <select id="orderPlan" name="plan" required>
                  <option value="trial">{'7 天实战验证卡 — ¥49 / $9（7天内升年卡全额抵扣）' if zh else '7-Day Live Trial Pass — $9 / ¥49 (Credited on upgrade)'}</option>
                  <option value="pro" selected>{'专业出海商用版（年卡）— ¥1,280 / $199（主推 · 1台电脑+全年更新）' if zh else 'Pro Commercial Annual — $199 / ¥1,280 (Most Popular · 12 Months)'}</option>
                  <option value="monthly">{'专业出海版（月卡）— ¥199 / $29（30天授权）' if zh else 'Pro Monthly — $29 / ¥199 (30 Days)'}</option>
                  <option value="team">{'企业外贸团队版（5台电脑年卡）— ¥2,980 / $499' if zh else 'Enterprise Team Suite (5 Machines Annual) — $499 / ¥2,980'}</option>
                </select>
              </div>
              <div class="form-field">
                <label for="machineCodeInput">{'本机硬件机器码（打开软件即可看到）*' if zh else 'Hardware Machine Code (Shown on App Launch) *'}</label>
                <input id="machineCodeInput" name="machine_code" type="text" required placeholder="BRM-8F2A-49C1-E07B" autocomplete="off" spellcheck="false" style="font-family:monospace;font-size:16px;letter-spacing:0.05em">
                <div id="midStatusText" class="mid-status"></div>
              </div>
              <div class="form-field">
                <label for="orderCompany">{'您的企业名称或称呼 *' if zh else 'Company or Full Name *'}</label>
                <input id="orderCompany" name="company" type="text" required placeholder="{'例如：常州美特包装 / 张总' if zh else 'e.g. Apex Hardware Co., Ltd.'}">
              </div>
              <div class="form-field">
                <label for="orderEmail">{'接收 BRK1 注册码的邮箱或微信号 *' if zh else 'Delivery Email (or WhatsApp/WeChat) *'}</label>
                <input id="orderEmail" name="email" type="text" required placeholder="{'例如：sales@yourcompany.com 或微信号' if zh else 'you@company.com'}">
              </div>
              <div class="form-field">
                <label for="orderPayRef">{'付款方式与转账单号后四位（海外客户可填 Request Card Link）' if zh else 'Payment Reference / Last 4 Digits (or write Request Card Invoice)'}</label>
                <input id="orderPayRef" name="payment_ref" type="text" placeholder="{'例如：微信已付 ¥1280 尾号 6821 / 申请美金刷卡链接' if zh else 'e.g. Paid via Alipay/WeChat #6821, or Request Stripe/PayPal Link'}">
              </div>
              <button type="submit" class="btn btn-primary" style="width:100%">{'✅ 校验机器码并生成领码凭证 →' if zh else '✅ Validate Machine Code & Generate Order Packet →'}</button>
            </form>

            <div id="orderPacketBox" style="display:none;margin-top:20px;padding:16px;background:rgba(16,185,129,0.1);border:1px solid var(--accent);border-radius:12px">
              <strong style="color:#34d399;display:block;margin-bottom:8px">{'🎉 机器码核验通过！订单凭证已自动复制，任选下方任一通道一键发送即可极速领码：' if zh else '🎉 Machine Code Verified! Send your packet via WhatsApp or Email for rapid BRK1 key delivery:'}</strong>
              <textarea id="orderPacketOutput" rows="6" readonly style="width:100%;background:#050811;color:#a7f3d0;border:1px solid var(--border);border-radius:8px;padding:10px;font-family:monospace;font-size:12.5px;margin-bottom:10px"></textarea>
              <div style="display:flex;gap:10px;flex-wrap:wrap">
                <a id="btnSendWhatsAppOrder" class="btn btn-primary btn-sm" href="#" target="_blank" rel="noopener">💬 {'一键拉起 WhatsApp 秒发领码 ↗' if zh else 'Send via WhatsApp Instant ↗'}</a>
                <a id="btnSendEmailOrder" class="btn btn-secondary btn-sm" href="#">✉️ {'一键邮件发送领码' if zh else 'Send via Email'}</a>
                <button type="button" id="btnCopyOrderPacket" class="btn btn-secondary btn-sm">📋 {'复制凭证发微信客服' if zh else 'Copy Order Packet'}</button>
              </div>
            </div>
          </div>

          <div class="card">
            <h3>{'第二步：0 手续费直付通道 & 全球收款说明' if zh else 'Step 2: Direct Scan Pay & Global Card Checkout'}</h3>
            <p style="font-size:13.5px">{'国内用户支持微信 / 支付宝直接扫码支付对应套餐金额（¥49 体验 / ¥1,280 年卡 / ¥2,980 团队版），备注您的机器码前 4 位即可极速核销发码：' if zh else 'China/RMB buyers can scan via WeChat Pay or Alipay directly. International USD buyers can submit Step 1 to receive an instant card/PayPal/Wire invoice link:'}</p>
            <div class="qr-box">
              <div class="qr-card">
                <img src="{esc(brand['checkout']['wechatQrImage'])}" alt="WeChat Pay QR Code" width="165" height="165">
                <strong>微信支付 (WeChat Pay)</strong>
              </div>
              <div class="qr-card">
                <img src="{esc(brand['checkout']['alipayQrImage'])}" alt="Alipay QR Code" width="165" height="165">
                <strong>支付宝 (Alipay)</strong>
              </div>
            </div>
            <ul class="check-list" style="margin-top:16px">
              <li>{'还没安装软件？先免费下载安装包打开即可看到机器码：' if zh else 'Need the installer first? Download free to view your Machine Code:'}<br>
                <a href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener">Windows (.zip)</a> · <a href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener">macOS (.dmg)</a>
              </li>
              <li>{'一机一码加密签名：发出的 BRK1 注册码仅在您提交的机器码电脑上生效，安全防盗用。' if zh else 'Hardware-locked security: Issued BRK1 keys are cryptographically bound to your exact BRM machine ID.'}</li>
              <li>{'支持开具正规发票 / 企业对公转账合同（团队版及年卡客户联系客服即可办理）。' if zh else 'Commercial invoices & B2B wire receipts available upon request for Pro & Team editions.'}</li>
            </ul>
          </div>
        </div>
      </div>
    </section>"""

        write_page(
            "/activate",
            zh,
            f"{'在线购买与 BRM 机器码激活中心' if zh else 'Buy License & BRM Machine-Code Activation'} | {bname}",
            (
                "在线校验您的 Buyer Radar 本机硬件机器码（BRM-XXXX-XXXX-XXXX），支持微信/支付宝与国际通道付款，快速获取官方 ECDSA 签名 BRK1 激活注册码。"
                if zh
                else "Validate your Buyer Radar hardware Machine Code (BRM-XXXX-XXXX-XXXX) and order your 7-day Trial, Pro Annual, or 5-Seat Team license key."
            ),
            activate_body,
            [software_schema],
            active_nav="activate",
        )

        # 7. DOCS & PLAYBOOKS INDEX: /docs
        doc_cards = "".join(
            f"""
        <div class="card">
          <span class="card-badge">{esc(a['categoryZh'] if zh else a['categoryEn'])} · {esc(a['dateModified'])}</span>
          <h3><a href="{pfx}/docs/{esc(a['slug'])}" style="color:#fff">{esc(a['titleZh'] if zh else a['titleEn'])}</a></h3>
          <p>{esc(a['summaryZh'] if zh else a['summaryEn'])}</p>
          <a class="btn btn-secondary btn-sm" href="{pfx}/docs/{esc(a['slug'])}">{'阅读完整实战指南 →' if zh else 'Read Playbook →'}</a>
        </div>"""
            for a in articles
        )

        docs_index_body = f"""
    <section class="section">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">📚 {'外贸获客工程专栏 & 官方文档' if zh else 'ACQUISITION ENGINEERING & DOCS'}</div>
          <h1>{'实战获客方法论与软件操作手册' if zh else 'B2B Outbound Playbooks & Product Documentation'}</h1>
          <p>{'深入拆解 24 国小语种搜客底层逻辑、企业邮箱防封 5 道门禁架构与 3 分钟安装激活教程。' if zh else 'Actionable engineering guides on native minor-language search, cold email deliverability, and Buyer Radar setup.'}</p>
        </div>
        <div class="bento-grid">{doc_cards}</div>
      </div>
    </section>"""

        write_page(
            "/docs",
            zh,
            f"{'外贸小语种获客实战教程与官方安装文档' if zh else 'B2B Buyer Discovery Playbooks & Setup Docs'} | {bname}",
            (
                "学习如何使用 24 国母语商业词挖掘非英语蓝海买家、配置 5 道门禁防封企业邮箱，以及完成 Buyer Radar 4.3 安装与机器码激活。"
                if zh
                else "Engineering guides on 24-language native B2B buyer discovery, 5-gate cold email domain protection, and Buyer Radar 4.3 installation."
            ),
            docs_index_body,
            [],
            active_nav="docs",
        )

        # 8. INDIVIDUAL DOC ARTICLES: /docs/<slug>
        for a in articles:
            art_url = f"{site_url}{pfx}/docs/{a['slug']}"
            art_schema = [
                {
                    "@type": "TechArticle",
                    "headline": a["titleZh"] if zh else a["titleEn"],
                    "description": a["summaryZh"] if zh else a["summaryEn"],
                    "datePublished": a["datePublished"],
                    "dateModified": a["dateModified"],
                    "author": {"@type": "Person", "name": brand["founderName"]},
                    "publisher": {"@id": f"{site_url}/#organization"},
                    "mainEntityOfPage": art_url,
                },
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}".rstrip("/") or site_url},
                        {"@type": "ListItem", "position": 2, "name": "教程与实战" if zh else "Playbooks & Docs", "item": f"{site_url}{pfx}/docs"},
                        {"@type": "ListItem", "position": 3, "name": a["seoTitleZh"] if zh else a["seoTitleEn"], "item": art_url},
                    ],
                },
            ]

            art_body = f"""
    <article class="section">
      <div class="container prose">
        <p style="font-size:13px;color:var(--muted)"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/docs">{'教程与实战' if zh else 'Docs'}</a> / {esc(a['categoryZh'] if zh else a['categoryEn'])} · Updated {esc(a['dateModified'])}</p>
        <h1>{esc(a['titleZh'] if zh else a['titleEn'])}</h1>
        <div class="quick-answer">
          <strong>{'核心结论速览 (Quick Answer)' if zh else 'Quick Answer'}</strong>
          <p style="margin:0">{esc(a['quickAnswerZh'] if zh else a['quickAnswerEn'])}</p>
        </div>
        {a['bodyHtmlZh'] if zh else a['bodyHtmlEn']}
        <div class="card" style="margin-top:38px;border-color:var(--accent)">
          <h3>{'立即在您的电脑上实测这套获客工作流' if zh else 'Run This Exact Workflow Locally on Your Mac or PC'}</h3>
          <p>{'下载 Buyer Radar 4.3 桌面端，使用 ¥49 / $9 七天体验卡即可完整跑通 24 国母语搜客、社媒穿透与安全发信（升级年卡全额抵扣）。' if zh else 'Download Buyer Radar 4.3 for Windows or macOS and unlock a 7-Day Live Trial Pass ($9, 100% credited toward Pro Annual).'}</p>
          <div style="display:flex;gap:10px;flex-wrap:wrap">
            <a class="btn btn-primary btn-sm" href="{pfx}/products/buyer-radar">{'下载 Buyer Radar 4.3 →' if zh else 'Download Buyer Radar 4.3 →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/activate?plan=trial">{'获取本机激活码 →' if zh else 'Get Trial License Key →'}</a>
          </div>
        </div>
      </div>
    </article>"""

            seo_t = f"{a['seoTitleZh'] if zh else a['seoTitleEn']} | {bname}"
            write_page(
                f"/docs/{a['slug']}",
                zh,
                seo_t[:68],
                a["summaryZh"] if zh else a["summaryEn"],
                art_body,
                art_schema,
                active_nav="docs",
                lastmod=a["dateModified"],
            )

    # 9. Emit sitemap.xml, robots.txt, llms.txt, IndexNow key & 404.html
    sm_items = "\n".join(f"  <url><loc>{esc(u)}</loc><lastmod>{lm}</lastmod></url>" for u, lm in sitemap_routes)
    (DIST / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm_items}\n</urlset>\n',
        encoding="utf-8",
    )
    (DIST / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {site_url}/sitemap.xml\n",
        encoding="utf-8",
    )
    (DIST / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8")
    (DIST / ".nojekyll").write_text("", encoding="utf-8")

    llms_lines = [
        f"# {bname}",
        f"> {brand['brandTaglineEn']}",
        "",
        "## Flagship Commercial Software",
        f"- [Buyer Radar {dl['latestVersion']}]({site_url}/products/buyer-radar): 24-language native minor-language B2B buyer discovery, 7-platform social executive search, live WhatsApp registration verifier, and 5-gate safe cold outreach desktop software for Windows 10/11 and macOS 12+.",
        f"- [Pricing & Licensing]({site_url}/pricing): 7-Day Live Trial ($9 / ¥49), Pro Commercial Annual ($199 / ¥1,280), and 5-Seat Team Suite ($499 / ¥2,980).",
        f"- [Hardware Machine-Code Activation]({site_url}/activate): Instant BRM-XXXX-XXXX-XXXX validation and ECDSA P-256 BRK1 license key issuance.",
        "",
        "## Technical Playbooks & Documentation",
        *[f"- [{a['titleEn']}]({site_url}/docs/{a['slug']}): {a['summaryEn']}" for a in articles],
        "",
        "## Contact & Support",
        f"- Founder: {brand['founderName']} · Email: {brand['supportEmail']} · WhatsApp: {brand['whatsappDisplay']} · GitHub: {brand['githubOrgUrl']}",
    ]
    (DIST / "llms.txt").write_text("\n".join(llms_lines) + "\n", encoding="utf-8")

    (DIST / "404.html").write_text(
        f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Page Not Found | {esc(bname)}</title><meta name="robots" content="noindex, follow"><link rel="stylesheet" href="/assets/styles.css"></head><body><main class="section container" style="text-align:center"><h1>404 — Page Not Found</h1><p style="color:var(--muted)">The page you requested does not exist.</p><div class="hero-ctas"><a class="btn btn-primary" href="/">English Home →</a><a class="btn btn-secondary" href="/zh">中文首页 →</a></div></main></body></html>""",
        encoding="utf-8",
    )

    print(f"[OK] Built {len(sitemap_routes)} bilingual SEO/GEO static pages into {DIST}")


if __name__ == "__main__":
    build_site()
