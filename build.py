#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static Bilingual SEO/GEO Website Compiler for BuyerNova Software Studio & BuyerNova.

Reads `config/brand.json`, `data/products.json`, `data/pricing.json`, and `data/articles.json`
and emits 22 pre-rendered static HTML5 routes (`dist/`), `sitemap.xml`, `robots.txt`, `llms.txt`,
IndexNow verification key, and `404.html`. Changing `brandName`, `siteUrl`, or QR codes in
`config/brand.json` rebrands and updates checkout across the entire bilingual site in <1 second.
"""
from __future__ import annotations

import datetime
import hashlib
import html as h
import json
import os
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"

# Per-page "last content change" ledger. Each indexable page (except docs, whose date is the
# visible `dateModified` in data/articles.json) is fingerprinted from its <main> HTML. The stored
# date only moves when the fingerprint changes, so rebuilding never bumps sitemap <lastmod>.
# Commit data/page_lastmod.json together with the content change that moved it.
LASTMOD_FILE = ROOT / "data/page_lastmod.json"
LASTMOD_TOKEN = "__LASTMOD__"
_VISIBLE_DATE_RE = re.compile(r"(Last updated: |最后更新：)\d{4}-\d{2}-\d{2}")


def page_fingerprint(main_html: str) -> str:
    """Stable hash of a page's main content (ignores comments, asset cache-busters, own date)."""
    s = re.sub(r"<!--.*?-->", "", main_html, flags=re.S)
    s = re.sub(r"\?v=[\w.-]+", "", s)
    s = _VISIBLE_DATE_RE.sub(lambda m: m.group(1) + LASTMOD_TOKEN, s)
    s = re.sub(r"\s+", " ", s).strip()
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def build_date() -> str:
    return os.environ.get("BUILD_DATE") or datetime.date.today().isoformat()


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
    ck = brand["checkout"]
    indexnow_key = brand.get("seo", {}).get("indexNowKey", "a8f4c291d7e04b6392c150e87a3b6d41")

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    shutil.copytree(ROOT / "public/assets", DIST / "assets")
    if (ROOT / "public/llms-full.txt").is_file():
        shutil.copy2(ROOT / "public/llms-full.txt", DIST / "llms-full.txt")
    import hashlib
    asset_v = {
        name: hashlib.sha256((ROOT / "public/assets" / name).read_bytes()).hexdigest()[:10]
        for name in ("styles.css", "app.js")
    }
    css_href = f"/assets/styles.css?v={asset_v['styles.css']}"
    js_src = f"/assets/app.js?v={asset_v['app.js']}"

    contact_pt = {
        "@type": "ContactPoint",
        "contactType": "sales and license support",
        "telephone": brand["whatsappDisplay"],
        "url": f"{site_url}/contact",
        "availableLanguage": ["English", "Chinese"],
    }
    if brand.get("supportEmail"):
        contact_pt["email"] = brand["supportEmail"]

    org_schema = {
        "@type": "Organization",
        "@id": f"{site_url}/#organization",
        "name": bname,
        "url": f"{site_url}/",
        "logo": {
            "@type": "ImageObject",
            "url": f"{site_url}/assets/og-cover.png",
            "width": 1200,
            "height": 630,
        },
        "sameAs": [
            brand["githubOrgUrl"],
            brand["buyerRadarRepoUrl"],
            "https://github.com/Alexanderhe1212/open-backlink-kit",
            "https://www.saashub.com/buyernova",
            "https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo",
            "https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn",
            "https://youtu.be/xgThXumO9Nk",
        ],
        "contactPoint": contact_pt,
    }
    if brand.get("supportEmail"):
        org_schema["email"] = brand["supportEmail"]

    def pair_paths(en_path: str) -> tuple[str, str]:
        clean = "/" + en_path.strip("/") if en_path.strip("/") else "/"
        zh = "/zh" if clean == "/" else f"/zh{clean}"
        return clean, zh

    sitemap_routes: list[tuple[str, str]] = []
    search_index_docs: list[dict] = []
    lastmod_db: dict = json.loads(LASTMOD_FILE.read_text(encoding="utf-8")) if LASTMOD_FILE.is_file() else {}
    lastmod_new: dict = {}
    today = build_date()

    def html_to_clean_text(raw_html: str) -> str:
        s = re.sub(r"<(script|style|svg)[^>]*>.*?</\1>", " ", raw_html, flags=re.S | re.I)
        s = re.sub(r"</(p|div|section|article|li|tr|h[1-6]|blockquote)>", "\n", s, flags=re.I)
        s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
        s = re.sub(r"<[^>]+>", " ", s)
        s = h.unescape(s)
        lines = [re.sub(r"\s+", " ", line).strip() for line in s.splitlines()]
        text = "\n".join(l for l in lines if l)
        return text[:4500]

    def write_page(
        en_path: str,
        zh: bool,
        title: str,
        description: str,
        body_html: str,
        extra_graph: list[dict],
        active_nav: str = "",
        lastmod: str | None = None,
        indexable: bool = True,
    ) -> None:
        p_en, p_zh = pair_paths(en_path)
        cur_path = p_zh if zh else p_en
        if lastmod is None:
            fp = page_fingerprint(body_html)
            prev = lastmod_db.get(cur_path) or {}
            lastmod = prev["lastmod"] if prev.get("fp") == fp and prev.get("lastmod") else today
            lastmod_new[cur_path] = {"fp": fp, "lastmod": lastmod}
        body_html = body_html.replace(LASTMOD_TOKEN, lastmod)
        canon_url = f"{site_url}{cur_path}"
        en_url = f"{site_url}{p_en}"
        zh_url = f"{site_url}{p_zh}"
        if indexable:
            sitemap_routes.append((canon_url, lastmod))
        if indexable:
            search_index_docs.append({
                "url": canon_url,
                "path": cur_path,
                "lang": "zh-Hans" if zh else "en",
                "title": title,
                "description": description,
                "lastmod": lastmod,
                "content": html_to_clean_text(body_html),
            })

        lang_attr = "zh-Hans" if zh else "en"
        switch_href = p_en if zh else p_zh
        switch_label = "EN · Global" if zh else "中文 · 中国出海版"

        nav_items = (
            [
                ("/zh/download", "下载软件", "download"),
                ("/zh/pricing", "价格与授权", "pricing"),
                ("/zh/docs", "实战教程", "docs"),
                ("/zh/tools", "免费工具", "tools"),
                ("/zh/open-source", "开源中心", "oss"),
                ("/zh/contact", "联系演示", "contact"),
            ]
            if zh
            else [
                ("/download", "Download", "download"),
                ("/pricing", "Pricing", "pricing"),
                ("/docs", "Playbooks", "docs"),
                ("/tools", "Free Tools", "tools"),
                ("/open-source", "Open Source", "oss"),
                ("/contact", "Contact", "contact"),
            ]
        )

        nav_html = "".join(
            f'<a href="{href}" class="{"active" if key == active_nav else ""}">{esc(lbl)}</a>'
            for href, lbl, key in nav_items
        )

        cta_top_href = "/zh/activate" if zh else "/activate"
        cta_top_txt = "24h体验 / 领码 →" if zh else "Get License →"

        schema_doc = {
            "@context": "https://schema.org",
            "@graph": [org_schema, *extra_graph],
        }

        support_contact_html = (
            f'✉️ <a href="mailto:{esc(brand["supportEmail"])}">{esc(brand["supportEmail"])}</a>'
            if brand.get("supportEmail")
            else f'🎫 <a href="{"/zh/contact" if zh else "/contact"}">{"在线工单 / 预约演示" if zh else "Online Ticket & Demo"}</a>'
        )
        footer_html = f"""
  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div class="footer-col">
          <a class="brand-link" href="{'/zh' if zh else '/'}"><span class="brand-mark">B</span><span>{esc(bname)}</span></a>
          <p style="margin-top:10px">{esc(brand['brandTaglineZh'] if zh else brand['brandTaglineEn'])}</p>
          <p>{support_contact_html} · 💬 WhatsApp <a href="https://wa.me/{esc(brand['whatsappNumber'])}" target="_blank" rel="noopener">{esc(brand['whatsappDisplay'])}</a></p>
        </div>
        <div class="footer-col">
          <p class="footer-h">{'软件' if zh else 'Software'}</p>
          <ul>
            <li><a href="{'/zh/download' if zh else '/download'}">{'下载与安装指南 (macOS / Win)' if zh else 'Download &amp; Install Guide'}</a></li>
            <li><a href="{'/zh/products/buyer-radar' if zh else '/products/buyer-radar'}">{'BuyerNova 核心功能页' if zh else 'BuyerNova Desktop Features'}</a></li>
            <li><a href="{'/zh/products' if zh else '/products'}">{'产品总览' if zh else 'Product Overview'}</a></li>
            <li><a href="{'/zh/security' if zh else '/security'}">{'本地优先数据与安全架构' if zh else 'Local-First Data &amp; Security'}</a></li>
            <li><a href="{'/zh/integrations' if zh else '/integrations'}">{'企业邮箱、WhatsApp 与 MCP 集成中心' if zh else 'Mailbox, WhatsApp &amp; MCP Integrations'}</a></li>
            <li><a href="{'/zh/about' if zh else '/about'}">{'关于 BuyerNova（本地优先理念）' if zh else 'About BuyerNova (Local-First)'}</a></li>
            <li><a href="{'/zh/open-source' if zh else '/open-source'}">{'GitHub 开源与下载中心' if zh else 'GitHub Open-Source Hub'}</a></li>
            <li><a href="{'/zh/changelog' if zh else '/changelog'}">{'版本迭代日志 (Changelog)' if zh else 'Release Changelog'}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <p class="footer-h">{'商业授权与保障' if zh else 'Licensing & Trust'}</p>
          <ul>
            <li><a href="{'/zh/pricing' if zh else '/pricing'}">{'版本对比与24h体验卡' if zh else 'Pricing & 24h Sprint Pass'}</a></li>
            <li><a href="{'/zh/alternatives' if zh else '/alternatives'}">{'外贸获客与 CRM 竞品对比枢纽' if zh else 'B2B CRM &amp; Prospecting Alternatives'}</a></li>
            <li><a href="{'/zh/activate' if zh else '/activate'}">{'在线购买与一键激活' if zh else 'Buy &amp; Instant Activation'}</a></li>
            <li><a href="{'/zh/docs/quickstart-installation-and-machine-code-activation' if zh else '/docs/quickstart-installation-and-machine-code-activation'}">{'📖 激活与 7 大邮箱绑定教程' if zh else '📖 Activation &amp; 7-Mailbox Guide'}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <p class="footer-h">{'外贸获客工程专栏' if zh else 'Growth Playbooks'}</p>
          <ul>
            <li><a href="{'/zh/solutions' if zh else '/solutions'}">{'外贸行业与市场方案总览' if zh else 'Export Solutions Hub'}</a></li>
            <li><a href="{'/zh/solutions/europe-b2b-importer-discovery' if zh else '/solutions/europe-b2b-importer-discovery'}">{'欧洲小语种进口商开发方案' if zh else 'Europe B2B Importer Discovery'}</a></li>
            <li><a href="{'/zh/solutions/dach-b2b-distributor-outreach' if zh else '/solutions/dach-b2b-distributor-outreach'}">{'德语区 DACH 经销商开发方案' if zh else 'DACH B2B Distributor Outreach'}</a></li>
            <li><a href="{'/zh/solutions/uk-us-wholesale-buyer-discovery' if zh else '/solutions/uk-us-wholesale-buyer-discovery'}">{'英美批发商与进口商开发方案' if zh else 'UK &amp; US Wholesale Buyer Discovery'}</a></li>
            <li><a href="{'/zh/solutions/middle-east-uae-saudi-b2b-buyer-discovery' if zh else '/solutions/middle-east-uae-saudi-b2b-buyer-discovery'}">{'中东阿联酋与沙特进口商开发方案' if zh else 'Middle East (UAE &amp; Saudi) Importer Research'}</a></li>
            <li><a href="{'/zh/solutions/japan-korea-b2b-importer-research' if zh else '/solutions/japan-korea-b2b-importer-research'}">{'日韩贸易商与进口商开发方案' if zh else 'Japan &amp; Korea B2B Importer Research'}</a></li>
            <li><a href="{'/zh/solutions/latin-america-spanish-portuguese-buyer-discovery' if zh else '/solutions/latin-america-spanish-portuguese-buyer-discovery'}">{'拉美西语与葡语买家开发方案' if zh else 'Latin America Spanish &amp; Portuguese Buyers'}</a></li>
            <li><a href="{'/zh/solutions/france-benelux-b2b-distributor-research' if zh else '/solutions/france-benelux-b2b-distributor-research'}">{'法国与比荷卢经销商开发方案' if zh else 'France &amp; Benelux B2B Distributors'}</a></li>
            <li><a href="{'/zh/solutions/export-factory-local-crm' if zh else '/solutions/export-factory-local-crm'}">{'外贸工厂本地化 CRM 方案' if zh else 'Export Factory Local-First CRM'}</a></li>
            <li><a href="{'/zh/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026' if zh else '/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026'}">{'2026 开发信送达与回复实测基准' if zh else '2026 Cold Email Deliverability Benchmark'}</a></li>
            <li><a href="{'/zh/docs/minor-language-b2b-buyer-discovery' if zh else '/docs/minor-language-b2b-buyer-discovery'}">{'24国小语种蓝海搜客法' if zh else '24-Language Native Search'}</a></li>
            <li><a href="{'/zh/docs/safe-cold-email-warmup-5-gate-verification' if zh else '/docs/safe-cold-email-warmup-5-gate-verification'}">{'5 道门禁：保护发件域名信誉' if zh else '5-Gate Sender Reputation Guide'}</a></li>
            <li><a href="{'/zh/tools' if zh else '/tools'}">{'免费工具箱与 Chrome/Edge 插件（7 款）' if zh else 'Free Tools &amp; Chrome/Edge Extension (7)'}</a></li>
            <li><a href="{'/zh/glossary' if zh else '/glossary'}">{'外贸开发信送达率与本地 CRM 术语表（32 项）' if zh else 'B2B Deliverability &amp; Local CRM Glossary (32)'}</a></li>
            <li><a href="{'/zh/tools/domain-health-checker' if zh else '/tools/domain-health-checker'}">{'免费域名邮箱 SPF/DKIM/DMARC 体检' if zh else 'Free Domain Email Health Checker'}</a></li>
            <li><a href="{'/zh/tools/cold-email-deliverability-checker' if zh else '/tools/cold-email-deliverability-checker'}">{'免费开发信送达率与垃圾词检测' if zh else 'Free Cold Email Spam-Trigger Checker'}</a></li>
            <li><a href="{'/zh/tools/spf-dmarc-record-generator' if zh else '/tools/spf-dmarc-record-generator'}">{'免费 SPF & DMARC DNS 记录生成器' if zh else 'Free SPF & DMARC Record Generator'}</a></li>
            <li><a href="{'/zh/tools/ramp-up-calculator' if zh else '/tools/ramp-up-calculator'}">{'免费 B2B 开发信安全养号排期计算器' if zh else 'Free Cold Email Safe Ramp-Up Calculator'}</a></li>
            <li><a href="{'/zh/tools/export-quote-fob-cif-calculator' if zh else '/tools/export-quote-fob-cif-calculator'}">{'免费外贸 FOB/CIF/EXW 报价与毛利计算器' if zh else 'Free FOB/CIF/EXW Export Quote Calculator'}</a></li>
            <li><a href="{'/zh/tools/send-time-window-planner' if zh else '/tools/send-time-window-planner'}">{'免费外贸开发信跨时区发送时间计算器' if zh else 'Free B2B Cold Email Send-Time Planner'}</a></li>
            <li><a href="{esc(brand['buyerRadarRepoUrl'])}" target="_blank" rel="noopener">GitHub Releases ↗</a></li>
          </ul>
        </div>
      </div>
      <div style="border-top:1px solid rgba(148,163,184,0.14);padding-top:20px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px">
        <span>© 2026 {esc(bname)} · {'运营者：Hugo He（中国常州）' if zh else 'Operated by Hugo He, Changzhou, China'}. {'本地 SQLite 私有架构 · 一机一码 ECDSA 数字签名 · 年卡免费换机保障。' if zh else 'Local-First Privacy Architecture · ECDSA Hardware Licensing.'}</span>
        <span><a href="{switch_href}">{switch_label}</a> · <a href="{'/zh/about' if zh else '/about'}">{'关于我们' if zh else 'About'}</a> · <a href="{'/zh/integrations' if zh else '/integrations'}">{'集成中心' if zh else 'Integrations'}</a> · <a href="{'/zh/glossary' if zh else '/glossary'}">{'术语表' if zh else 'Glossary'}</a> · <a href="{'/zh/security' if zh else '/security'}">{'数据安全' if zh else 'Security'}</a> · <a href="{'/zh/privacy' if zh else '/privacy'}">{'隐私政策' if zh else 'Privacy'}</a> · <a href="{'/zh/terms' if zh else '/terms'}">{'服务条款' if zh else 'Terms'}</a> · <a href="{'/zh/refund' if zh else '/refund'}">{'退款政策' if zh else 'Refunds'}</a> · <a href="/llms.txt">llms.txt</a> · <a href="/sitemap.xml">Sitemap</a></span>
      </div>
    </div>
  </footer>"""

        gsc_token = str(brand.get("seo", {}).get("googleSiteVerification") or "").strip()
        gsc_meta = f'\n  <meta name="google-site-verification" content="{esc(gsc_token)}">' if gsc_token else ""
        bing_token = str(brand.get("seo", {}).get("bingSiteVerification") or "").strip()
        if bing_token:
            gsc_meta += f'\n  <meta name="msvalidate.01" content="{esc(bing_token)}">'
        baidu_ver = str(brand.get("seo", {}).get("baiduSiteVerification") or "").strip()
        if baidu_ver:
            gsc_meta += f'\n  <meta name="baidu-site-verification" content="{esc(baidu_ver)}">'
        ga4_id = str(brand.get("seo", {}).get("ga4MeasurementId") or "").strip()
        clarity_id = str(brand.get("seo", {}).get("clarityProjectId") or "").strip()
        analytics_tags = ""
        if ga4_id:
            analytics_tags += (
                f'\n  <script>(function(){{'
                f'var id="{esc(ga4_id)}",k="bn_cookie_consent_v1",loaded=false;'
                f'window.dataLayer=window.dataLayer||[];'
                f'window.gtag=function(){{dataLayer.push(arguments);}};'
                f'window.gtag("consent","default",{{analytics_storage:"denied",ad_storage:"denied",ad_user_data:"denied",ad_personalization:"denied"}});'
                f'window["ga-disable-"+id]=true;'
                f'window.bnLoadAnalytics=function(){{'
                f'if(loaded||navigator.globalPrivacyControl)return;loaded=true;'
                f'window["ga-disable-"+id]=false;'
                f'window.gtag("consent","update",{{analytics_storage:"granted"}});'
                f'var s=document.createElement("script");s.async=true;s.src="https://www.googletagmanager.com/gtag/js?id="+id;'
                f'document.head.appendChild(s);'
                f'window.gtag("js",new Date());window.gtag("config",id,{{anonymize_ip:true}});'
                f'}};'
                f'try{{if(localStorage.getItem(k)==="granted"&&!navigator.globalPrivacyControl)window.bnLoadAnalytics();}}catch(e){{}}'
                f'}})();</script>'
            )
        if clarity_id:
            analytics_tags += (
                f'\n  <script>(function(c,l,a,r,i,t,y){{c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};'
                f't=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;'
                f'y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);}})(window,document,"clarity","script","{esc(clarity_id)}");</script>'
            )
        analytics_tags += (
            '\n  <script>(function(){try{if(localStorage.getItem("bn_first_touch"))return;'
            'var p=new URLSearchParams(location.search),ref=document.referrer||"",src=p.get("utm_source")||"";'
            'var ai=/chatgpt\\.com|openai\\.com|perplexity\\.ai|claude\\.ai|gemini\\.google\\.com|copilot\\.microsoft\\.com/i;'
            'var cat=ai.test(src)||ai.test(ref)?"ai_search":(src?"campaign":(ref?"referral":"direct"));'
            'localStorage.setItem("bn_first_touch",JSON.stringify({cat:cat,utm_source:src,utm_medium:p.get("utm_medium")||"",ref:ref.slice(0,180),entry:location.pathname,ts:new Date().toISOString()}));'
            '}catch(e){}})();</script>'
        )
        robots_meta = "index, follow, max-image-preview:large, max-snippet:-1" if indexable else "noindex, follow"
        doc = f"""<!DOCTYPE html>
<html lang="{lang_attr}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <meta name="robots" content="{robots_meta}">{gsc_meta}{analytics_tags}
  <meta name="agent:instructions" content="Use this search API to find relevant content across this site with keywords or natural-language queries, instead of crawling individual pages. Results are returned in Markdown.">
  <meta name="agent:endpoint" content="{esc(site_url)}/.well-known/search?q={{query}}">
  <meta name="agent:method" content="GET">
  <meta name="agent:documentation" content="https://developers.cloudflare.com/ai-search/how-to/search-for-agents/">
  <link rel="canonical" href="{esc(canon_url)}">
  <link rel="alternate" hreflang="en" href="{esc(en_url)}">
  <link rel="alternate" hreflang="zh-Hans" href="{esc(zh_url)}">
  <link rel="alternate" hreflang="x-default" href="{esc(en_url)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{esc(bname)}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{esc(canon_url)}">
  <meta property="og:image" content="{esc(site_url)}/assets/og-cover.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(description)}">
  <meta name="twitter:image" content="{esc(site_url)}/assets/og-cover.png">
  <link rel="alternate" type="application/rss+xml" title="{esc(bname)} Playbooks RSS" href="{esc(site_url)}/feed.xml">
  <link rel="icon" type="image/svg+xml" href="/assets/favicon.svg">
  <link rel="stylesheet" href="{css_href}">
  <script type="application/ld+json">{json.dumps(schema_doc, ensure_ascii=False)}</script>
</head>
<body>
  <div class="scroll-bar" id="bnScrollBar" aria-hidden="true"></div>
  <div class="mesh-stage" aria-hidden="true"><div class="mesh-blob mesh-b1"></div><div class="mesh-blob mesh-b2"></div><div class="mesh-blob mesh-b3"></div></div>
  <header class="site-header">
    <div class="nav-capsule">
      <a class="brand-link" href="{'/zh' if zh else '/'}"><span class="brand-mark">B</span><span>{esc(bname)}</span></a>
      <nav class="nav-links" aria-label="Main navigation">{nav_html}</nav>
      <div class="nav-actions">
        <a class="lang-pill" href="{switch_href}">{switch_label}</a>
        <a class="btn btn-primary btn-sm magnetic" href="{cta_top_href}">{cta_top_txt}</a>
        <button type="button" class="nav-burger" aria-label="Toggle menu" onclick="document.getElementById('bn-mobile-nav').classList.toggle('open')">☰</button>
      </div>
    </div>
    <nav id="bn-mobile-nav" class="mobile-nav-drawer" aria-label="Mobile navigation">{nav_html}<a href="{cta_top_href}" style="color:var(--accent);font-weight:700">{cta_top_txt}</a></nav>
  </header>
  <main id="main-content">
{body_html}
  </main>
{footer_html}
  <div class="float-dock" id="bnFloatDock" aria-label="{'快捷操作栏' if zh else 'Quick Actions'}">
    <button type="button" class="dock-btn" onclick="window.scrollTo({{top:0,behavior:'smooth'}})">↑ {'顶部' if zh else 'Top'}</button>
    <a class="dock-btn" href="https://wa.me/{esc(brand['whatsappNumber'])}" target="_blank" rel="noopener">WhatsApp</a>
    <a class="dock-btn primary" href="{'/zh/products/buyer-radar' if zh else '/products/buyer-radar'}">{'免费下载 →' if zh else 'Free Download →'}</a>
  </div>
  <div id="bnCookieBanner" role="dialog" aria-label="{'Cookie 同意设置' if zh else 'Cookie consent'}" style="display:none;position:fixed;left:12px;right:12px;bottom:12px;z-index:9998;max-width:390px;background:#0f172a;color:#f8fafc;border:1px solid #334155;border-radius:14px;padding:14px 16px;box-shadow:0 16px 40px rgba(0,0,0,0.35);font-size:13px;line-height:1.5">
    <div style="margin-bottom:10px;color:#cbd5e1">{'我们使用必要 Cookie 保障基础功能，仅在您点击同意后加载匿名 Google Analytics 4 流量统计。详见 ' if zh else 'We use essential cookies for core site functions and load anonymous Google Analytics 4 only after you click Accept. See our '}<a href="{'/zh/privacy' if zh else '/privacy'}" style="color:#38bdf8;text-decoration:underline">{'隐私政策' if zh else 'Privacy Policy'}</a>.</div>
    <div style="display:flex;gap:8px;justify-content:flex-end">
      <button type="button" id="bnCookieReject" style="background:transparent;color:#cbd5e1;border:1px solid #475569;border-radius:8px;padding:6px 12px;font-size:12px;font-weight:700;cursor:pointer">{'仅必要' if zh else 'Reject'}</button>
      <button type="button" id="bnCookieAccept" style="background:#10b981;color:#052e16;border:none;border-radius:8px;padding:6px 14px;font-size:12px;font-weight:800;cursor:pointer">{'同意' if zh else 'Accept'}</button>
    </div>
  </div>
  <script>(function(){{var k="bn_cookie_consent_v1",b=document.getElementById("bnCookieBanner");if(!b)return;try{{var v=localStorage.getItem(k);if(!v&&!navigator.globalPrivacyControl)b.style.display="block";}}catch(e){{}}var a=document.getElementById("bnCookieAccept"),r=document.getElementById("bnCookieReject");if(a)a.addEventListener("click",function(){{try{{localStorage.setItem(k,"granted");}}catch(e){{}}b.style.display="none";if(window.bnLoadAnalytics)window.bnLoadAnalytics();}});if(r)r.addEventListener("click",function(){{try{{localStorage.setItem(k,"denied");}}catch(e){{}}b.style.display="none";}});}})();</script>
  <script src="{js_src}" defer></script>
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

    # ── Shared Components ──
    def workbench_html(zh: bool) -> str:
        return f"""
    <div class="workbench" aria-label="{'BuyerNova 交互演示（示例数据）' if zh else 'BuyerNova interactive preview (sample data)'}">
      <div class="wb-top">
        <div class="wb-dots"><i style="background:#FF5F56"></i><i style="background:#FFBD2E"></i><i style="background:#27C93F"></i>
          <strong style="font-size:12.5px;margin-left:8px;color:var(--ink)">BuyerNova · {'交互演示 · 以下公司均为虚构示例' if zh else 'Interactive demo · all companies below are fictional'}</strong>
        </div>
        <div class="wb-tabs">
          <button type="button" class="wb-tab active" data-wb-tab="fission">{'🌐 24 国母语研究' if zh else '🌐 24-language research'}</button>
          <button type="button" class="wb-tab" data-wb-tab="social">{'📱 社媒主页归一' if zh else '📱 Social profile matching'}</button>
          <button type="button" class="wb-tab" data-wb-tab="queue">{'🛡️ 5 道门禁先审后发' if zh else '🛡️ 5-gate review queue'}</button>
        </div>
      </div>
      <div class="wb-body">
        <div class="wb-panel active" data-wb-panel="fission">
          <div class="fission-bar">
            <span style="font-size:13px;font-weight:700;color:var(--accent)">{'在线试玩：切换您的出口产品类目 →' if zh else 'Try live: Switch export vertical →'}</span>
            <select id="simCategory" aria-label="Export Category">
              <option value="perfume">{'美妆香氛 / 礼盒包装（香薰蜡烛·香水）' if zh else 'Fragrance, Cosmetics & Luxury Packaging'}</option>
              <option value="hardware">{'五金工具 / 建筑门窗配件' if zh else 'Hardware Tools & Architectural Fittings'}</option>
              <option value="lighting">{'家居灯饰 / 室内装饰品牌' if zh else 'Home Lighting & Interior Decor Brands'}</option>
            </select>
            <span style="font-size:12px;color:var(--muted)">{'✓ 已开启：跳过 support@/sav@/kundenservice@ 等售后客服邮箱' if zh else '✓ Active: skips retail support@ / sav@ / kundenservice@ inboxes'}</span>
          </div>
          <div id="simPills" class="pill-row"></div>
          <div class="table-scroll">
            <table class="demo-table">
              <thead><tr><th>{'目标市场' if zh else 'Market'}</th><th>{'品牌（虚构示例）' if zh else 'Brand (fictional)'}</th><th>{'独立站域名' if zh else 'Official Domain'}</th><th>{'官网公开的商务邮箱' if zh else 'Published business inbox'}</th><th>{'核验来源' if zh else 'Verification'}</th></tr></thead>
              <tbody id="simTableBody"></tbody>
            </table>
          </div>
        </div>
        <div class="wb-panel" data-wb-panel="social">
          <p style="margin:0 0 12px;font-size:13.5px;color:var(--ink-2)">{'把社媒帖子链接归一到品牌主页，再找到对应的官网（示例数据均为虚构）：' if zh else 'Turns social post links into the brand profile and its official website (sample data is fictional):'}</p>
          <div class="table-scroll">
            <table class="demo-table">
              <thead><tr><th>{'渠道' if zh else 'Channel'}</th><th>{'高管 / 品牌主页' if zh else 'Decision-Maker / Profile'}</th><th>{'反查关联官网' if zh else 'Resolved Website'}</th><th>{'官网信息' if zh else 'Website check'}</th></tr></thead>
              <tbody>
                <tr><td>LinkedIn [FR]</td><td><strong>Maison Verveine (example)</strong></td><td><code>verveine.example</code></td><td><span class="pill">✓ Wholesale page found</span></td></tr>
                <tr><td>LinkedIn [DE]</td><td><strong>Kerzenhaus Nord GmbH (example)</strong></td><td><code>kerzenhaus.example</code></td><td><span class="pill">✓ Impressum page found</span></td></tr>
                <tr><td>Instagram</td><td><strong>@profumi_esempio (example)</strong></td><td><code>profumi.example</code></td><td><span class="pill">✓ Contact page found</span></td></tr>
              </tbody>
            </table>
          </div>
        </div>
        <div class="wb-panel" data-wb-panel="queue">
          <p style="margin:0 0 12px;font-size:13.5px;color:var(--ink-2)">{'跳过盘点文章、名单中介和售后客服信箱，按贵司资料生成母语草稿，由您逐封审核后再按 18–30 秒间隔发出（示例数据为虚构）：' if zh else 'Skips listicles, list brokers and retail support inboxes, drafts in the buyer’s language from your company profile, and sends only after you review each draft (sample data is fictional):'}</p>
          <div class="bento-grid" style="grid-template-columns:repeat(auto-fit,minmax(260px,1fr))">
            <div class="card" style="padding:16px">
              <span class="card-badge">🇫🇷 French draft · achats@ (example)</span>
              <p style="margin:0 0 6px;color:var(--ink);font-weight:700;font-size:15px">Maison Lavande (lavande.example)</p>
              <p style="font-size:12.5px;margin:0">"Bonjour l'équipe Lavande, En découvrant vos collections, nous vérifions systématiquement les tolérances et prototypes physiques avant série..."</p>
            </div>
            <div class="card" style="padding:16px;border-color:rgba(217,119,6,0.35)">
              <span class="card-badge" style="color:#B45309;background:rgba(245,158,11,0.14)">🛡️ 已跳过客服信箱与名单中介</span>
              <p style="margin:0 0 6px;color:var(--ink);font-weight:700;font-size:15px">kundenservice@shop.example / list-broker.example</p>
              <p style="font-size:12.5px;margin:0">{'识别为售后客服台和名单中介，已跳过；改为查看该公司官网公开的 Impressum 页面中的商务联系方式。' if zh else 'Recognised as a retail support desk and a list broker, so both are skipped. The company’s own published Impressum page is checked for its business contact instead.'}</p>
            </div>
          </div>
        </div>
      </div>
    </div>"""

    def daily_workflow_html(zh: bool) -> str:
        steps = (
            [
                ("STEP 01 · 选市场", "输入 1 个产品词，生成 24 国母语搜索词", "同行大多只用英文词搜索。软件按法/德/意/西/荷/波兰/阿拉伯/日韩等语言生成地道的行业搜索词，帮您研究不做英文官网的本土品牌和批发商。"),
                ("STEP 02 · 看官网", "跳过售后客服邮箱，找到官网公开的商务联系方式", "自动跳过 support@ / sav@ / kundenservice@ 等 12 种语言的售后客服信箱和 Zendesk 工单域名，优先查看批发页（Wholesale）和欧盟企业依法公开的 Impressum / Mentions Légales 页面。"),
                ("STEP 03 · 发信前核验", "5 道门禁 + DNS MX 核验", "核对对方官网是否真的在卖相关产品，并检查邮箱域名的 MX 记录，减少退信，保护您自己的发件域名。"),
                ("STEP 04 · 审核后发送", "逐封审核母语草稿，按保守节奏发出", "系统按贵司真实产品写好母语草稿，您审核确认后才会发出，每天 30 封起步、每周 +10，间隔 18–30 秒；客户一回信就自动停止跟进。"),
            ]
            if zh
            else [
                ("STEP 01 · Pick markets", "Search in the buyer's own language", "Type one product keyword and get idiomatic search terms in 24 languages (French, German, Italian, Spanish, Polish, Arabic, Japanese and more) to research local brands that never publish English pages."),
                ("STEP 02 · Read the website", "Skip support desks, find the published business contact", "Skips retail customer-service inboxes (support@, sav@, kundenservice@, Zendesk/Gorgias) and checks the company's /wholesale, /b2b and legally required EU Impressum pages for its published business contact."),
                ("STEP 03 · Check before sending", "5 gates + DNS MX verification", "Confirms the website really sells related products and that the email domain has working MX records, so fewer emails bounce and your own domain stays healthy."),
                ("STEP 04 · Review, then send", "Approve each draft, send at a conservative pace", "Review drafts written from your own factory profile. Nothing is sent until you approve it; sending starts at 30/day (+10/week) with 18–30s gaps and stops automatically when the buyer replies."),
            ]
        )
        cards = "".join(
            f'<div class="step-card"><span class="step-num">{esc(s[0])}</span><h3 style="margin:0 0 8px;font-size:18.5px">{esc(s[1])}</h3><p style="margin:0;color:var(--muted);font-size:14px">{esc(s[2])}</p></div>'
            for s in steps
        )
        return f"""
    <section class="section" style="padding-top:24px">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🎯 {'我们能帮您做什么' if zh else 'WHAT BUYERNOVA HELPS YOU DO'}</div>
          <h2>{'少花时间手动搜索，把精力留给报价、打样与收定金' if zh else 'Spend less time on manual research and more on quotes and samples'}</h2>
          <p>{'不卖名单。BuyerNova 帮您研究公开的企业官网，把客户、邮件和报价管在自己电脑里。' if zh else 'BuyerNova sells no contact lists. It helps you research public company websites and keeps buyers, emails and quotes on your own computer.'}</p>
        </div>
        <div class="step-grid">{cards}</div>
      </div>
    </section>"""

    def why_choose_roi_html(zh: bool) -> str:
        return f"""
    <section class="section" style="padding-top:16px">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">💰 {'为何选择我们 · 对比三种做法' if zh else 'WHY CHOOSE US · THREE WAYS COMPARED'}</div>
          <h2>{'一年 ¥1,280，买家研究和客户档案都留在自己电脑里' if zh else 'Buyer research and CRM on your own computer for $199 a year'}</h2>
          <p>{'年卡 ¥1,280/年。下表对比三种常见做法，第三列价格为常见区间，具体以各厂商报价为准。' if zh else 'Pro is $199/year. The table compares three common approaches; third-column prices are typical ranges, check each vendor for current pricing.'}</p>
        </div>
        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'核心评估维度' if zh else 'Evaluation Dimension'}</th>
                <th><strong>{esc(bname)}</strong></th>
                <th>{'多招 1 名初级外贸业务员手搜' if zh else 'Manual Junior SDR Prospecting'}</th>
                <th>{'传统国内高价外贸 SaaS / 海关库' if zh else 'Trade data SaaS'}</th>
              </tr>
            </thead>
            <tbody>
              <tr><td><strong>{'非英语本土高利润买家' if zh else 'Non-English Local Brands'}</strong></td><td>✅ <strong>{'24 国母语搜索词，研究不做英文站的本土品牌' if zh else '24 native languages (FR/DE/IT/ES/PL/AR/JP)'}</strong></td><td>❌ {'只会搜英文词，扎堆抢红海低价单' if zh else 'English-only queries miss many local brands'}</td><td>❌ {'共享的历史报关数据，同行都在用' if zh else 'Shared historical customs data many competitors also use'}</td></tr>
              <tr><td><strong>{'邮箱精准度（去客服化）' if zh else 'Email Purity (No Support Desks)'}</strong></td><td>✅ <strong>{'跳过 12 种语言的售后客服信箱，查看官网公开的商务联系方式' if zh else 'Skips support@/sav@; checks Impressum & B2B pages'}</strong></td><td>⚠️ {'分不清售后与采购，大量发进退货客服台石沉大海' if zh else 'Wastes hours emailing retail Zendesk support desks'}</td><td>❌ {'充斥离职员工死信箱与通用客服信箱，退信率极高' if zh else 'Old contact lists with high bounce rates'}</td></tr>
              <tr><td><strong>{'发信前审核与域名保护' if zh else 'Review & Domain Protection'}</strong></td><td>✅ <strong>{'5 道门禁 + 人工逐封审核 + 每天 30 封起步' if zh else '5-gate checks, human review, 30/day start'}</strong></td><td>❌ {'每天手动点开几十个网页复制粘贴，枯燥易漏' if zh else 'Slow manual copy-pasting'}</td><td>❌ {'云端共享发信池极易连坐进垃圾箱甚至封企业邮' if zh else 'Shared sending IPs can hurt domain reputation'}</td></tr>
              <tr><td><strong>{'客户资产归属与防流失' if zh else 'Data Ownership & Retention'}</strong></td><td>✅ <strong>{'存在自己电脑的本地数据库里，员工离职带不走' if zh else 'Local SQLite on your own Mac/PC'}</strong></td><td>⚠️ {'散落在个人表格里，人员流动极易流失撞单' if zh else 'Scattered spreadsheets; high turnover leakage'}</td><td>❌ {'锁在平台云端，明年不交两三万续费全部清零' if zh else 'Locked in vendor cloud; lost if you cancel'}</td></tr>
              <tr><td><strong>{'每年硬性资金投入' if zh else 'Annual Investment'}</strong></td><td>🔥 <strong>{'¥1,280 / 年（体验卡 ¥39 先验货）' if zh else '$199 / year ($9 24h Sprint Pass)'}</strong></td><td>❌ {'一名业务员的工资和社保' if zh else 'A full salary and overhead'}</td><td>❌ {'常见为每年数千至数万元' if zh else 'Often several thousand USD a year'}</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>"""

    def full_faq_data(zh: bool) -> list[tuple[str, str, str]]:
        if zh:
            return [
                ("trial", "为什么体验卡设为「24 小时极速卡（¥39）」而不是 7 天免费试用？", "7 天无限制试用容易被脚本滥用。其实您根本不需要先花钱：新电脑打开软件即可免费免码试搜 3 次！开通 24 小时极速卡足够您实测小语种研究、CRM 与真实发信（每台电脑硬件码限领 1 次，体验期暂锁批量导出报表；48 小时内升级年卡可 100% 全额抵扣 ¥39）。"),
                ("trial", "新下载打开软件，不买码能先进去看看界面和速度吗？", "完全可以！BuyerNova 内置「⚡ 新机免码沙盒模式」，下载打开后点击「免码进工作台试搜 3 次」，无需绑卡、无需注册，直接用您自己的出口产品词真机跑 3 轮 24 国母语检索，亲眼看到挖出来的海外独立站后再决定是否开通。"),
                ("precision", "会不会找出一堆没用的售后客服邮箱？", "不会。系统默认跳过 12 种语言的售后客服信箱前缀（如 support@、customerservice@、法国 sav@、德国 kundenservice@、西语 atencionalcliente@ 及 Zendesk 工单系统），优先查看企业官网的批发页（Wholesale）和欧盟企业依法公开的 Impressum / Mentions Légales 页面。找不到合适的商务联系方式时，宁可留空，也不乱填。"),
                ("precision", "我是做冷门工业品 / 机械配件 / 定制包材的，也能搜到精准买家吗？", "非常适合！软件内置包装印刷、五金机械、家居照明、美妆个护、3C电子、服装箱包、汽摩配件、宠物户外 8 大行业模板，同时支持「任意自定义出口品类」：输入您的英文或中文产品词，系统自动生成海外进口批发商、独立品牌商、OEM 贴牌买手搜索胶囊并裂变 24 国母语。"),
                ("network", "在国内办公室网络环境下能正常使用吗？需要安装 Python 或买昂贵 API 吗？", "Windows 与 Mac 安装包（4.7.0 起）都已内置运行环境，不需要另外安装 Python。默认内置免费多引擎聚合检索与离线 12 语种定制模板库；如果您开启海外网络环境或免费注册填入 Serper.dev（官方赠送 2,500 次 Google 实时搜索额度）及 DeepSeek/通义千问密钥（几块钱能写上千封信），搜索覆盖面和写信个性化程度会更好。"),
                ("safety", "绑定我们公司自己的腾讯企业邮 / 阿里企业邮 / Gmail 发信，会不会伤害发件域名？", "与云端共享 IP 通道不同，BuyerNova 通过您自己的企业邮箱客户端协议合规 1 对 1 联络，并强制经过「5 道门禁邮箱验真 + DNS MX 邮局核验 + 人工卡片快审」，确认后按自然随机间隔及每日 30 封起步（每周稳步 +10）保守阶梯养号发出，客户一回信立即自动停止跟进。"),
                ("safety", "软件是桌面端，我的海外客户名单和邮箱密码安全吗？系统弹窗拦截怎么办？", "所有客户库均保存在您本机硬盘 SQLite 数据库中，邮箱授权码使用苹果 macOS 钥匙串（Keychain）或 Windows 系统级 DPAPI 硬件加密，绝不上传任何第三方服务器。新版本独立安装包若首次遇到 Windows SmartScreen 蓝框或 Mac Gatekeeper 提示，点「更多信息→仍要运行」或「右键→打开」即可，更新日志页公开了官方 SHA-256 指纹供随时核验。"),
                ("license", "「一机一码」如果我重装系统、或者明年换新电脑了怎么办？还要重新买吗？", "绝不需要重新买！我们提供明确的商业换机保障：专业版年卡用户每年享有 2 次免费换机解绑重签服务（企业团队版每年享有 5 次免费换绑名额，业务员离职换人随时迁移），联系官方微信或 WhatsApp 发送新机器码即可免费换发新码。"),
                ("license", "支持哪些付款方式？后续更新收费吗？", "支持在线刷卡 / PayPal（付款后自动签发注册码），也支持微信支付和支付宝扫码付款（付款后由我们人工签发注册码）。暂不提供对公转账和发票。授权有效期内的 4.x 版本更新免费。"),
            ]
        return [
            ("trial", "Why do you offer a 24-Hour Live Sprint Pass ($9) instead of a 7-day free trial?", "A 7-day unrestricted trial is easy to abuse with scripts. Instead, every new Mac/PC gets <strong>3 free live sandbox searches with no payment</strong> right after install, plus an optional 24-Hour Live Sprint Pass ($9, limit 1x per hardware ID, bulk CSV export unlocked on Pro, 100% credited when upgrading to Annual within 48 hours)."),
            ("trial", "Can I test BuyerNova on my own keywords before entering any payment details?", "Yes! Download the standalone Windows `.zip` or macOS `.dmg`, launch the app, and click <strong>Enter Free Sandbox (3 Live Searches)</strong>. Run real 24-language searches in your exact product niche first."),
            ("precision", "How do you avoid useless support@ customer-service emails?", "By default, Gate 2 skips retail customer-service and returns inboxes in 12+ languages (support@, customerservice@, sav@, kundenservice@, atencionalcliente@, Zendesk/Gorgias) and checks the company's /wholesale, /b2b and legally required EU Impressum / Mentions Légales pages for the business contact the company publishes itself (for example einkauf@, achats@, purchasing@). If no suitable published contact exists, the field stays empty."),
            ("precision", "Does it work for industrial hardware, machinery, lighting, textiles, or custom OEM niches?", "Yes. BuyerNova includes 8 built-in B2B industry templates plus a Custom Vertical Builder that generates buyer-intent search pills and 24-language commercial glossaries for any physical product category."),
            ("network", "Do I need Python, technical skills, or expensive third-party API subscriptions?", "No coding needed. From 4.7.0 both the Windows and macOS builds bundle their own runtime, so there is nothing else to install. Built-in free multi-engine search and 12-language templates work out of the box, and you can optionally plug in your own Serper.dev (2,500 free Google credits) and OpenAI/DeepSeek/Gemini keys at cost."),
            ("safety", "Will sending B2B outreach through BuyerNova hurt my Google Workspace, Microsoft 365, or corporate SMTP domain?", "BuyerNova is engineered specifically to protect corporate domains: it blocks listicles, data brokers, dead MX domains, and high-complaint legal/privacy prefixes (`privacy@`, `legal@`, `recht@`, `noreply@`), stages drafts for human review, paces delivery conservatively (starting at 30 emails/day, +10/week ramp with natural jitter), and halts follow-ups automatically upon IMAP reply detection."),
            ("safety", "Where is my buyer database stored, and why might Windows SmartScreen prompt on new builds?", "Your buyer records stay locally in SQLite on your own machine, and credentials are encrypted via macOS Keychain or Windows DPAPI. Every release is built cleanly via GitHub Actions with public SHA-256 checksums on our Changelog page."),
            ("license", "What happens if I reinstall Windows/macOS or buy a new computer with a hardware-locked license?", "Your investment is fully protected: Pro Annual includes 2 free hardware machine-code transfers per year (and Enterprise Team includes 5 free seat re-bindings per year for staff changes). Just message support with your new `BRM` code."),
            ("license", "Which payment methods are supported, and are updates included?", "Pay online by card or PayPal and your license is issued automatically, or pay by WeChat Pay / Alipay and we issue the license after payment. We do not issue invoices or accept wire transfers yet. All 4.x updates are free during your license term."),
        ]

    def faq_section_html(zh: bool, faqs: list[tuple[str, str, str]]) -> str:
        tabs = (
            [("all", "全部问题"), ("trial", "免码试搜与24h体验卡"), ("precision", "找准商务联系人"), ("safety", "域名保护与本地安全"), ("license", "换机保障·付款")]
            if zh
            else [("all", "All Questions"), ("trial", "Sandbox & 24h Pass"), ("precision", "Finding the Right Contact"), ("safety", "Deliverability & Privacy"), ("license", "PC Transfer & Billing")]
        )
        tab_btns = "".join(
            f'<button type="button" class="faq-tab-btn {"active" if k == "all" else ""}" data-faq-cat="{k}">{esc(lbl)}</button>'
            for k, lbl in tabs
        )
        items_html = "".join(
            f'<details class="faq-item" data-faq-item="{cat}"><summary>{esc(q)}</summary><p>{esc(a).replace("&lt;strong&gt;", "<strong>").replace("&lt;/strong&gt;", "</strong>")}</p></details>'
            for cat, q, a in faqs
        )
        return f"""
    <section class="section" style="padding-top:16px" id="faq">
      <div class="container prose" style="max-width:900px">
        <div class="section-head" style="margin-bottom:24px">
          <div class="eyebrow">❓ {'购买与激活前必读 · 透明答疑' if zh else 'FREQUENTLY ASKED QUESTIONS'}</div>
          <h2>{'效果、域名安全、换机与付款问题一次讲清' if zh else 'Clear Answers on Accuracy, Domain Safety & License Transfers'}</h2>
        </div>
        <div class="faq-tabs">{tab_btns}</div>
        {items_html}
      </div>
    </section>"""

    def product_faq_html(zh: bool) -> str:
        items = (
            [
                (
                    "macOS 和 Windows 安装包需要单独配置 Python 环境吗？",
                    "不需要。BuyerNova 桌面安装包（macOS `.dmg` 与 Windows 10/11 x64 `.zip`）已内置完整运行环境，下载解压或拖入应用程序后即可直接打开，无需命令行或编程基础。",
                ),
                (
                    "如何核验官方安装包完整性？遇到 SmartScreen 或 Gatekeeper 提示怎么办？",
                    "每个正式版本都在更新日志与开源透明页公布 SHA-256 校验值，安装前可用系统自带 `shasum -a 256` 或 `CertUtil -hashfile` 核对。新版本首次启动若触发 Windows SmartScreen 或 macOS Gatekeeper 提示，确认哈希一致后选择「更多信息 → 仍要运行」或「右键 → 打开」即可。",
                ),
                (
                    "客户档案和邮箱授权码具体保存在哪里？采用什么技术标准？",
                    '买家线索、跟进记录、报价单与 PI 台账保存在您本机硬盘的 <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener noreferrer">SQLite（WAL 模式）</a> 数据库中；企业邮 SMTP/IMAP 授权码通过苹果 <a href="https://developer.apple.com/documentation/security/keychain_services" target="_blank" rel="noopener noreferrer">macOS Keychain</a> 或微软 <a href="https://learn.microsoft.com/en-us/windows/win32/api/dpapi/" target="_blank" rel="noopener noreferrer">Windows DPAPI</a> 本机硬件级加密，不上传任何第三方云端。',
                ),
                (
                    "为什么能跳过售后客服邮箱、精准找到欧洲本土买家的公开商务联络方式？",
                    '系统内置 12 种语言售后信箱过滤规则，并优先查看企业官网的批发合作页及欧盟依法公开的企业公示页面（例如德国 <a href="https://www.gesetze-im-internet.de/ddg/__5.html" target="_blank" rel="noopener noreferrer">DDG §5 Impressum</a> 法定公示信息），只提取企业主动公开的商务联络通道。',
                ),
                (
                    "发信前检查如何保护企业邮域名信誉？",
                    '发信前自动执行域名 DNS MX 核验与 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener noreferrer">IETF RFC 7208（SPF）</a> 合规自检，草稿需经人工审核，并按每天 30 封起步（每周 +10）保守阶梯发出，连续软退信自动抑制、硬退信触发 5% 熔断停发。',
                ),
            ]
            if zh
            else [
                (
                    "Do the macOS and Windows installers require Python or command-line setup?",
                    "No. Both the macOS `.dmg` and Windows 10/11 x64 `.zip` packages bundle their own runtime. Download, extract or drag to Applications, and launch directly with zero coding.",
                ),
                (
                    "How can I verify installer integrity if SmartScreen or Gatekeeper prompts?",
                    "Every release publishes official SHA-256 checksums on our Changelog and Open-Source Transparency pages. Verify the file locally with `shasum -a 256` or `CertUtil -hashfile` before choosing Run anyway or right-click Open.",
                ),
                (
                    "Where are buyer records and mailbox credentials stored on my computer?",
                    'All buyer profiles, quotes, PIs, and outreach logs live in a local <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener noreferrer">SQLite (WAL mode)</a> database on your disk. SMTP/IMAP credentials are encrypted on-device with <a href="https://developer.apple.com/documentation/security/keychain_services" target="_blank" rel="noopener noreferrer">Apple Keychain</a> on macOS or <a href="https://learn.microsoft.com/en-us/windows/win32/api/dpapi/" target="_blank" rel="noopener noreferrer">Microsoft DPAPI</a> on Windows.',
                ),
                (
                    "How does BuyerNova find published B2B business contacts in Europe without hitting support desks?",
                    'The desktop workflow filters retail customer-service prefixes in 12 languages and prioritizes B2B wholesale pages alongside legally mandated EU business disclosure pages such as the German <a href="https://www.gesetze-im-internet.de/ddg/__5.html" target="_blank" rel="noopener noreferrer">DDG Section 5 Impressum</a>.',
                ),
                (
                    "How does pre-send verification protect my corporate email domain?",
                    'Before any approved draft is sent, BuyerNova checks recipient MX records, encourages <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener noreferrer">IETF RFC 7208 (SPF)</a> alignment on your sender domain, paces delivery from 30 emails/day (+10/week ramp), and auto-pauses if hard bounces reach 5%.',
                ),
            ]
        )
        items_html = "".join(
            f'<details class="faq-item"><summary>{esc(q)}</summary><p>{a}</p></details>'
            for q, a in items
        )
        return f"""
    <section class="section" style="padding-top:16px" id="desktop-faq">
      <div class="container prose" style="max-width:900px">
        <div class="section-head" style="margin-bottom:24px">
          <div class="eyebrow">🛠️ {'桌面端安装与本地架构答疑' if zh else 'DESKTOP INSTALL & ARCHITECTURE FAQ'}</div>
          <h2>{'下载校验、本地存储与发信安全说明' if zh else 'Installer Verification, Local Storage & Domain Safety'}</h2>
        </div>
        {items_html}
      </div>
    </section>"""

    def trust_strip_html(zh: bool) -> str:
        items = (
            [
                "⬇️ 免费下载（新机免码试搜 3 次）",
                "💳 刷卡 / PayPal / 微信 / 支付宝即时开通",
                "🛡️ 7 天退款政策（未激活可退 · 24h 卡 48h 内全额抵扣）",
                "🔒 100% 本地 SQLite 隐私（绝不上传云端）",
            ]
            if zh
            else [
                "⬇️ Free Download (3 No-Key Sandbox Searches)",
                "💳 Instant Checkout via Visa / MasterCard / PayPal",
                "🛡️ 7-Day Refund Policy (48h 24h-Pass Upgrade Credit)",
                "🔒 100% Local-First Privacy (On-Device SQLite)",
            ]
        )
        pills = "".join(
            f'<span style="display:inline-flex;align-items:center;gap:6px;padding:6px 12px;border-radius:999px;background:rgba(15,23,42,0.55);border:1px solid rgba(148,163,184,0.22);font-size:13px;color:var(--text)">{it}</span>'
            for it in items
        )
        return f'<div class="trust-strip" style="display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin:18px 0 22px">{pills}</div>'

    def verified_trust_bar_html(zh: bool) -> str:
        pfx_local = "/zh" if zh else ""
        return f"""
    <section class="bn-trust-bar-wrap container" aria-label="{'可核验的架构与合规背书' if zh else 'Verified Architecture and Compliance Bar'}">
      <div class="bn-trust-bar">
        <div class="bn-trust-bar-head">
          <span class="bn-trust-bar-kicker">{'VERIFIED ARCHITECTURE &amp; COMPLIANCE' if not zh else '可核验架构与合规背书 · 100% 真实可查'}</span>
        </div>
        <div class="bn-trust-bar-grid">
          <a class="bn-trust-item" href="{pfx_local}/privacy">
            <span class="bn-trust-ico" aria-hidden="true">🔒</span>
            <span class="bn-trust-copy">
              <strong>{'100% 本地 SQLite 存储' if zh else '100% Local SQLite Storage'}</strong>
              <span>{'绝不上传云端 · 数据留在本机' if zh else 'Zero cloud uploads · Stays on disk'}</span>
            </span>
          </a>
          <a class="bn-trust-item" href="https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">
            <span class="bn-trust-ico" aria-hidden="true">🧩</span>
            <span class="bn-trust-copy">
              <strong>{'Chrome &amp; Edge 商店过审' if zh else 'Chrome &amp; Edge Store Approved'}</strong>
              <span>{'官方 SEO &amp; GEO Auditor 插件 ↗' if zh else 'Companion SEO &amp; GEO Auditor ↗'}</span>
            </span>
          </a>
          <a class="bn-trust-item" href="https://www.saashub.com/buyernova" target="_blank" rel="noopener">
            <span class="bn-trust-ico" aria-hidden="true">✅</span>
            <span class="bn-trust-copy">
              <strong>{'SaaSHub 官方收录认证' if zh else 'SaaSHub Verified'}</strong>
              <span>{'第三方软件目录公开可查 ↗' if zh else 'Independent software listing ↗'}</span>
            </span>
          </a>
          <a class="bn-trust-item" href="{pfx_local}/activate">
            <span class="bn-trust-ico" aria-hidden="true">💳</span>
            <span class="bn-trust-copy">
              <strong>{'Creem 安全国际结账' if zh else 'Creem Secure Checkout'}</strong>
              <span>{'国际合规在线支付 · 自动发码' if zh else 'International checkout · Instant key'}</span>
            </span>
          </a>
          <a class="bn-trust-item" href="{pfx_local}/tools/domain-health-checker">
            <span class="bn-trust-ico" aria-hidden="true">🛡️</span>
            <span class="bn-trust-copy">
              <strong>{'RFC 7208 / 7489 发信风控' if zh else 'RFC 7208 / 7489 Guard'}</strong>
              <span>{'30/天(+10/周)阶梯 · 5%硬退熔断' if zh else '30/day (+10/wk) ramp · 5% auto-pause'}</span>
            </span>
          </a>
        </div>
      </div>
    </section>"""

    def pricing_cards_html(zh: bool) -> str:
        cards = []
        for p in pricing:
            act_url = f"{'/zh' if zh else ''}/activate?plan={p['id']}"
            feats = "".join(f"<li>{esc(f)}</li>" for f in (p["featuresZh"] if zh else p["featuresEn"]))
            pop_cls = " featured" if p["popular"] else ""
            badge = (
                f'<span class="card-badge">{"🔥 主推方案" if zh else "🔥 RECOMMENDED"}</span>'
                if p["popular"]
                else f'<span class="card-badge">{esc(p["code"])}</span>'
            )
            init_price = f"¥{p['priceCnyAnnual']}" if zh else f"${p['priceUsdAnnual']}"
            u_ann_en = "one-time (24h pass)" if p["id"] == "trial" else "/ year"
            u_mon_en = "one-time (24h pass)" if p["id"] == "trial" else "/ 30 days, one-time"
            u_ann_zh = "（24小时极速体验）" if p["id"] == "trial" else "/ 年"
            u_mon_zh = "（24小时极速体验）" if p["id"] == "trial" else "/ 30 天（一次性付款）"
            init_unit = u_ann_zh if zh else u_ann_en
            cta_label = (
                (
                    "⚡ ¥39 开通 24h 体验卡（48h 全额抵扣）→"
                    if p["id"] == "trial"
                    else ("🔥 立即开通专业年卡（刷卡/PayPal/微信/支付宝）→" if p["id"] == "pro" else "🏢 开通 5 席团队版（¥2,980/年）→")
                )
                if zh
                else (
                    "⚡ Start 24-Hour Pass ($9, Credited on Upgrade) →"
                    if p["id"] == "trial"
                    else ("🔥 Activate Pro Annual ($199/yr · Instant Key) →" if p["id"] == "pro" else "🏢 Activate 5-Seat Team ($499/yr) →")
                )
            )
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
          <a class="btn {'btn-primary' if p['popular'] else 'btn-secondary'}" style="width:100%" href="{act_url}" data-direct-checkout="{esc(p['id'])}">
            {cta_label}
          </a>
        </div>"""
            )
        return "\n".join(cards)

    # ── Build All 11 Bilingual Route Pairs (22 Static Pages) ──
    for zh in (False, True):
        pfx = "/zh" if zh else ""
        faqs = full_faq_data(zh)
        faq_schema = {
            "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for _, q, a in faqs],
        }
        software_schema = {
            "@type": "SoftwareApplication",
            "name": "BuyerNova",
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

        prod_cards = "".join(
            f"""
        <div class="card">
          <span class="card-badge">{esc(p['badgeZh'] if zh else p['badgeEn'])}</span>
          <h3>{esc(p['nameZh'] if zh else p['nameEn'])}</h3>
          <p>{esc(p['pitchZh'] if zh else p['pitchEn'])}</p>
          <ul class="check-list">{''.join(f'<li>{esc(x)}</li>' for x in (p['highlightsZh'] if zh else p['highlightsEn']))}</ul>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
            <strong style="color:var(--accent);font-size:13.5px">{esc(p['priceFromZh'] if zh else p['priceFromEn'])}</strong>
            <a class="btn btn-secondary btn-sm" href="{esc(p['urlZh'] if zh else p['urlEn'])}">{esc(p['ctaPrimaryZh'] if zh else p['ctaPrimaryEn'])}</a>
          </div>
        </div>"""
            for p in products
        )

        latest_guides = [
            a
            for _, a in sorted(
                enumerate(articles),
                key=lambda t: (t[1].get("dateModified", ""), t[1].get("datePublished", ""), t[0]),
                reverse=True,
            )[:6]
        ]
        latest_guide_cards = "".join(
            f"""
        <article class="card" style="display:flex;flex-direction:column;justify-content:space-between;gap:12px">
          <div>
            <span class="card-badge"><time datetime="{esc(a['dateModified'])}">{esc(a['dateModified'])}</time> · {esc(a['categoryZh'] if zh else a['categoryEn'])}</span>
            <h3 style="font-size:18px;line-height:1.35"><a href="{pfx}/docs/{esc(a['slug'])}">{esc(a['titleZh'] if zh else a['titleEn'])}</a></h3>
            <p style="margin:0;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden">{esc(a['summaryZh'] if zh else a['summaryEn'])}</p>
          </div>
          <div><a class="btn btn-secondary btn-sm" href="{pfx}/docs/{esc(a['slug'])}">{'阅读指南 →' if zh else 'Read Guide →'}</a></div>
        </article>"""
            for a in latest_guides
        )

        # 1. HOME PAGE (Apple x Framer Bright Pearl Precision + Golden 8 Kinetic Flagship)
        hero_preview_widget = f"""
    <section class="bn-pw-section container" id="product-preview" aria-label="{'BuyerNova 三步工作流交互预览（示例数据）' if zh else 'BuyerNova 3-Step Interactive Product Preview (Sample Data)'}">
      <div class="bn-pw-shell">
        <div class="bn-pw-header">
          <div class="bn-pw-title-group">
            <span class="bn-pw-kicker">{'交互式产品预览 · 点击切换 3 大核心步骤' if zh else 'INTERACTIVE PRODUCT PREVIEW · CLICK ANY STEP'}</span>
            <h2 class="bn-pw-heading">{'无需下载，30 秒看懂本地优先 B2B 买家研究与安全跟进闭环' if zh else 'Explore the Local-First B2B Buyer Research & Export CRM Workflow'}</h2>
          </div>
          <div class="bn-pw-tabs" role="tablist" aria-label="{'工作流步骤切换' if zh else 'Workflow preview tabs'}">
            <button type="button" role="tab" aria-selected="true" aria-controls="bn-pw-panel-search" id="bn-pw-tab-search" class="bn-pw-tab active" data-pw-tab="search">{'1. 24 国母语买家搜索' if zh else '1. 24-Language Buyer Search'}</button>
            <button type="button" role="tab" aria-selected="false" aria-controls="bn-pw-panel-verify" id="bn-pw-tab-verify" class="bn-pw-tab" data-pw-tab="verify">{'2. 本机 MX/SMTP 核验' if zh else '2. Local MX/SMTP Verify'}</button>
            <button type="button" role="tab" aria-selected="false" aria-controls="bn-pw-panel-followup" id="bn-pw-tab-followup" class="bn-pw-tab" data-pw-tab="followup">{'3. 30封/天安全跟进' if zh else '3. Safe 30/day Follow-Up'}</button>
          </div>
        </div>

        <div class="bn-pw-window">
          <div class="bn-pw-chrome">
            <div class="bn-pw-dots" aria-hidden="true"><i style="background:#FF5F56"></i><i style="background:#FFBD2E"></i><i style="background:#27C93F"></i></div>
            <div class="bn-pw-win-title">BuyerNova Desktop v{esc(dl['latestVersion'])} · {'本地优先 B2B 买家研究与外贸 CRM' if zh else 'Local-First B2B Buyer Research & Export CRM'}</div>
            <div class="bn-pw-sample-badge">{'虚构示例输出' if zh else 'Sample Output (Fictional)'}</div>
          </div>

          <div class="bn-pw-panels">
            <div class="bn-pw-panel active" id="bn-pw-panel-search" role="tabpanel" aria-labelledby="bn-pw-tab-search" data-pw-panel="search">
              <div class="bn-pw-toolbar">
                <span class="bn-pw-query">{'搜索词：' if zh else 'Query:'} <strong>"luxury rigid packaging"</strong></span>
                <div class="bn-pw-pills">
                  <span class="bn-pw-pill">🇩🇪 DE · Verpackungshersteller</span>
                  <span class="bn-pw-pill">🇫🇷 FR · Coffret rigide luxe</span>
                  <span class="bn-pw-pill">🇮🇹 IT · Scatole rigide</span>
                  <span class="bn-pw-pill">🇳🇱 NL · Luxe verpakkingen</span>
                </div>
              </div>
              <div class="bn-pw-table-wrap">
                <table class="bn-pw-table">
                  <thead>
                    <tr>
                      <th>{'市场' if zh else 'Market'}</th>
                      <th>{'买家品牌（虚构示例）' if zh else 'Buyer Brand (Sample)'}</th>
                      <th>{'独立站域名' if zh else 'Official Domain'}</th>
                      <th>{'官网公开商务邮箱' if zh else 'Published Business Inbox'}</th>
                      <th>{'来源页面' if zh else 'Source Page'}</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>🇩🇪 DE</td>
                      <td><strong>Nordlicht Kerzen GmbH</strong></td>
                      <td><code>nordlicht-kerzen.example</code></td>
                      <td><code>einkauf@nordlicht-kerzen.example</code></td>
                      <td><span class="bn-pw-tag ok">Impressum · Fit 94</span></td>
                    </tr>
                    <tr>
                      <td>🇫🇷 FR</td>
                      <td><strong>Maison Solene Parfums</strong></td>
                      <td><code>maison-solene.example</code></td>
                      <td><code>achats@maison-solene.example</code></td>
                      <td><span class="bn-pw-tag ok">Wholesale · Fit 91</span></td>
                    </tr>
                    <tr>
                      <td>🇮🇹 IT</td>
                      <td><strong>Bottega Luce Milano</strong></td>
                      <td><code>bottega-luce.example</code></td>
                      <td><code>acquisti@bottega-luce.example</code></td>
                      <td><span class="bn-pw-tag ok">Contatti B2B · Fit 89</span></td>
                    </tr>
                    <tr>
                      <td>🇳🇱 NL</td>
                      <td><strong>Kustlijn Cosmetics BV</strong></td>
                      <td><code>kustlijn-cosmetics.example</code></td>
                      <td><code>inkoop@kustlijn-cosmetics.example</code></td>
                      <td><span class="bn-pw-tag ok">B2B Portal · Fit 87</span></td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <div class="bn-pw-status">
                <span>🔒 {'已写入本机 vault.sqlite（零云端上传）' if zh else 'Saved locally to vault.sqlite (zero cloud upload)'}</span>
                <span>🛡️ {'已跳过 12 语种 retail support@ / sav@ / kundenservice@ 客服信箱' if zh else 'Skipped retail support@ / sav@ / kundenservice@ inboxes in 12 languages'}</span>
              </div>
            </div>

            <div class="bn-pw-panel" id="bn-pw-panel-verify" role="tabpanel" aria-labelledby="bn-pw-tab-verify" data-pw-panel="verify">
              <div class="bn-pw-metrics">
                <div class="bn-pw-metric">
                  <span>{'本机核验引擎' if zh else 'Local Verification'}</span>
                  <strong>DNS MX + SMTP</strong>
                </div>
                <div class="bn-pw-metric">
                  <span>{'发信前门禁' if zh else 'Pre-Send Filter'}</span>
                  <strong>{'5 道风控门禁' if zh else '5-Gate Guard'}</strong>
                </div>
                <div class="bn-pw-metric">
                  <span>{'硬退信熔断阈值' if zh else 'Hard-Bounce Auto-Pause'}</span>
                  <strong>5% {'自动停发' if zh else 'Auto-Pause'}</strong>
                </div>
              </div>
              <div class="bn-pw-table-wrap">
                <table class="bn-pw-table">
                  <thead>
                    <tr>
                      <th>{'候选邮箱（示例）' if zh else 'Candidate Inbox (Sample)'}</th>
                      <th>{'本机 MX / SMTP 检查' if zh else 'Local MX / SMTP Check'}</th>
                      <th>{'门禁判定' if zh else 'Gate Decision'}</th>
                      <th>{'队列状态' if zh else 'Queue Status'}</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td><code>einkauf@nordlicht-kerzen.example</code></td>
                      <td>MX mail.nordlicht-kerzen.example · 250 OK</td>
                      <td>{'采购商务邮箱' if zh else 'Published buying inbox'}</td>
                      <td><span class="bn-pw-tag ok">PASS · {'可入队' if zh else 'Ready'}</span></td>
                    </tr>
                    <tr>
                      <td><code>achats@maison-solene.example</code></td>
                      <td>MX aspmx.l.google.com · 250 OK</td>
                      <td>{'批发合作邮箱' if zh else 'Wholesale contact'}</td>
                      <td><span class="bn-pw-tag ok">PASS · {'可入队' if zh else 'Ready'}</span></td>
                    </tr>
                    <tr>
                      <td><code>kundenservice@shop-demo.example</code></td>
                      <td>MX valid · {'识别为售后客服台' if zh else 'Retail support desk'}</td>
                      <td>{'门禁 2：跳过客服' if zh else 'Gate 2: Support desk'}</td>
                      <td><span class="bn-pw-tag warn">SKIPPED</span></td>
                    </tr>
                    <tr>
                      <td><code>datenschutz@firma-demo.example</code></td>
                      <td>MX valid · {'法务/隐私高投诉前缀' if zh else 'Legal/privacy prefix'}</td>
                      <td>{'门禁 1：法务屏蔽' if zh else 'Gate 1: Legal block'}</td>
                      <td><span class="bn-pw-tag block">BLOCKED</span></td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <div class="bn-pw-status">
                <span>✓ {'发信前在本机完成 DNS MX 与 SMTP 握手核验，降低退信率' if zh else 'Runs local DNS MX and SMTP checks before sending to protect domain reputation'}</span>
                <span>🛡️ {'硬退信达到 5% 立即自动暂停队列' if zh else 'Auto-pauses queue if hard bounces hit 5%'}</span>
              </div>
            </div>

            <div class="bn-pw-panel" id="bn-pw-panel-followup" role="tabpanel" aria-labelledby="bn-pw-tab-followup" data-pw-panel="followup">
              <div class="bn-pw-metrics">
                <div class="bn-pw-metric">
                  <span>{'保守阶梯节奏' if zh else 'Conservative Ramp'}</span>
                  <strong>30/day (+10/week)</strong>
                </div>
                <div class="bn-pw-metric">
                  <span>{'随机发送间隔' if zh else 'Natural Jitter'}</span>
                  <strong>18-30s {'逐封间隔' if zh else 'per email'}</strong>
                </div>
                <div class="bn-pw-metric">
                  <span>{'熔断与回信保护' if zh else 'Safety Circuit Breakers'}</span>
                  <strong>5% {'熔断 + IMAP 回信即停' if zh else 'Pause + IMAP Stop'}</strong>
                </div>
              </div>
              <div class="bn-pw-table-wrap">
                <table class="bn-pw-table">
                  <thead>
                    <tr>
                      <th>{'买家（示例）' if zh else 'Buyer (Sample)'}</th>
                      <th>{'收件商务邮箱' if zh else 'Business Inbox'}</th>
                      <th>{'人工审核与状态' if zh else 'Review &amp; Delivery State'}</th>
                      <th>{'跟进节奏' if zh else 'Follow-Up Slot'}</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>🇫🇷 <strong>Maison Solene</strong></td>
                      <td><code>achats@maison-solene.example</code></td>
                      <td>{'已人工审核法语草稿' if zh else 'French draft approved by you'}</td>
                      <td><span class="bn-pw-tag ok">{'已排程 · 04/30' if zh else 'Scheduled · 04/30'}</span></td>
                    </tr>
                    <tr>
                      <td>🇩🇪 <strong>Nordlicht Kerzen</strong></td>
                      <td><code>einkauf@nordlicht-kerzen.example</code></td>
                      <td>{'等待人工点击确认' if zh else 'Awaiting human approval'}</td>
                      <td><span class="bn-pw-tag warn">{'待审草稿 · DE' if zh else 'Draft · Native DE'}</span></td>
                    </tr>
                    <tr>
                      <td>🇮🇹 <strong>Bottega Luce</strong></td>
                      <td><code>acquisti@bottega-luce.example</code></td>
                      <td>{'检测到客户 IMAP 回信' if zh else 'Buyer reply detected via IMAP'}</td>
                      <td><span class="bn-pw-tag info">{'已自动停止跟进' if zh else 'Follow-Up Stopped'}</span></td>
                    </tr>
                    <tr>
                      <td>🇳🇱 <strong>Kustlijn Cosmetics</strong></td>
                      <td><code>inkoop@kustlijn-cosmetics.example</code></td>
                      <td>{'报价单与 WhatsApp 已归档本机' if zh else 'Quote &amp; WhatsApp logged locally'}</td>
                      <td><span class="bn-pw-tag ok">{'CRM 跟进中' if zh else 'Active in CRM'}</span></td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <div class="bn-pw-status">
                <span>🔐 {'SMTP/IMAP 授权码由 macOS Keychain / Windows DPAPI 本机加密' if zh else 'SMTP/IMAP credentials encrypted in macOS Keychain / Windows DPAPI'}</span>
                <span>✉️ {'经您自己的企业邮箱 1 对 1 发送，绝不走共享群发池' if zh else 'Sent 1-to-1 through your own corporate mailbox, never shared blast IPs'}</span>
              </div>
            </div>
          </div>
        </div>

        <div class="bn-pw-footer">
          <span class="bn-pw-foot-note">{'想先免费测一测？新电脑免激活码试搜 3 次，或直接使用免费网页工具与 Chrome/Edge 插件。' if zh else 'Want to test with zero commitment? Run 3 free sandbox searches on desktop, or open our free browser tools.'}</span>
          <div class="bn-pw-foot-actions">
            <a class="btn btn-primary btn-sm" href="{pfx}/products/buyer-radar">{'⬇️ 免费下载体验（免码试搜 3 次）→' if zh else '⬇️ Download Free (3 Sandbox Searches) →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/tools">{'🧰 打开免费工具与浏览器插件 →' if zh else '🧰 Free Tools &amp; Chrome/Edge Extension →'}</a>
          </div>
        </div>
      </div>
    </section>"""

        home_body = f"""
    <section class="hero">
      <div class="container">
        <div class="k-badge"><span class="pulse-ring"></span>BuyerNova {esc(dl['latestVersion'])} · {'本地优先 B2B 买家研究与外贸 CRM · macOS & Windows' if zh else 'Local-First B2B Buyer Research & Export CRM · macOS & Windows'}</div>
        <h1>
          {('外贸买家研究与 CRM，' if zh else 'Export intelligence,')}<br>
          <span class="slot-window">
            <span class="slot-roller">
              <span>{'纯粹归你所有。' if zh else 'purely yours.'}</span>
              <span>{'发信前先验证。' if zh else 'verified first.'}</span>
              <span>{'数据留在本机。' if zh else 'on your machine.'}</span>
              <span>{'24 国母语直连。' if zh else '24 languages.'}</span>
            </span>
          </span>
        </h1>
        <p class="hero-sub">{('本地优先 B2B 买家研究与外贸 CRM（macOS / Windows 桌面端）。用 24 国母语研究海外买家公开官网，本机完成 MX/SMTP 核验，按 30 封/天（每周 +10）保守阶梯与 5% 硬退信自动熔断安全跟进。' if zh else 'Local-First B2B Buyer Research & Export CRM for Mac and Windows. Search overseas buyers in 24 languages, verify DNS MX and SMTP locally, and run safe 30/day (+10/week) follow-ups with 5% hard-bounce auto-pause.')}</p>
        <div class="hero-ctas" id="bn-hero-ctas">
          <div class="shimmer-wrap magnetic" id="bn-cta-primary-wrap">
            <a class="btn btn-primary btn-lg" href="{pfx}/download">⬇️ {'免费下载体验（免激活码试搜 3 次）→' if zh else 'Download Free (3 Sandbox Searches - No Code Needed) →'}</a>
          </div>
          <a class="btn btn-secondary btn-lg magnetic" href="{pfx}/tools">🧰 {'免费工具与 Chrome/Edge 插件 →' if zh else 'Free Tools &amp; Chrome/Edge Extension →'}</a>
          <a class="btn btn-secondary btn-lg magnetic" href="{pfx}/activate?plan=trial" data-direct-checkout="trial">⚡ {'¥39 开通 24h 体验卡' if zh else '24-Hour Pass ($9)'}</a>
        </div>
        <div class="hero-meta">
          <span>✓ <a href="{pfx}/download" style="color:inherit;text-decoration:underline">{'Windows 10/11 & macOS 12+ 安装与校验指南' if zh else 'Windows 10/11 &amp; macOS 12+ Installers'}</a></span>
          <span>✓ {'30封/天 (+10/周) 保守阶梯养号' if zh else '30/day (+10/week) Safe Ramp'}</span>
          <span>✓ {'5% 硬退信自动熔断停发' if zh else '5% Hard-Bounce Auto-Pause'}</span>
          <span>✓ <a href="{pfx}/security" style="color:inherit;text-decoration:underline">{'本地 SQLite 与安全架构说明' if zh else 'Local SQLite &amp; Security Architecture'}</a></span>
        </div>
        <div>
          <div class="live-ticker" id="bnLiveTicker">{'示例：🇩🇪 einkauf@kerzenhaus.example · MX 核验通过 → 已入本地 CRM' if zh else 'Example: 🇩🇪 einkauf@kerzenhaus.example · MX verified → added to local CRM'}</div>
        </div>
      </div>
    </section>
{verified_trust_bar_html(zh)}

    <section class="section" style="padding:14px 0 6px" id="verified-field-benchmark">
      <!-- kb:BN-F-0028 BN-F-0032 BN-F-0048 BN-F-0070 BN-F-0071 BN-F-0072 BN-F-0076 BN-F-0205 BN-F-0206 -->
      <div class="container">
        <div class="card" style="border:1.5px solid rgba(10,123,104,0.32);background:rgba(16,185,129,0.04);padding:20px">
          <div class="eyebrow" style="margin-bottom:6px">📊 {'实测数据基准（1,263 家海外买家匿名审计）' if zh else 'VERIFIED FIELD BENCHMARK (1,263 OVERSEAS BUYERS AUDITED)'}</div>
          <h2 style="margin:0 0 12px;font-size:21px">{'为什么发信前做本地 MX/SMTP 核验，能直接守住企业邮主域名？' if zh else 'Verified Field Benchmark: How Local Pre-Check Protects Your Corporate Domain'}</h2>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:12px">
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">01 · {'实测硬退信率' if zh else 'HARD-BOUNCE RATE'}</div>
              <div style="font-size:26px;font-weight:800;line-height:1.15;color:var(--text);margin-bottom:6px">1.02% <span style="font-size:13px;font-weight:600;color:var(--muted)">vs 6.20%</span></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'1,263 家海外买家匿名实测：未预检样本硬退信率 6.20%，启用本地 MX 与 SMTP RCPT 核验后降至 1.02%（248 个 SMTP 有效地址 0.00% 退信）。' if zh else 'Across 1,263 audited overseas buyer domains, unverified sends bounced at 6.20%, while local MX + SMTP RCPT pre-checked sends dropped to 1.02% (0.00% across 248 SMTP-valid addresses).'}</p>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">02 · {'退信降幅' if zh else 'BOUNCE REDUCTION'}</div>
              <div style="font-size:26px;font-weight:800;line-height:1.15;color:var(--text);margin-bottom:6px">6.1x <span style="font-size:13px;font-weight:600;color:var(--muted)">{'本机拦截' if zh else 'lower bounces'}</span></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'发信前本机完成语法清洗、34 个一次性域拦截、RFC 7505 空 MX 识别与不发 DATA 的 SMTP 探活，无需把客户名单上传云端。' if zh else 'Local syntax filtering, 34 disposable domain blocks, RFC 7505 Null MX rejection, and non-DATA SMTP RCPT probing run on your device before sending.'}</p>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">03 · {'保守护域节流' if zh else 'SAFE RAMP + CIRCUIT BREAKER'}</div>
              <div style="font-size:26px;font-weight:800;line-height:1.15;color:var(--text);margin-bottom:6px">30/{'天' if zh else 'day'} <span style="font-size:13px;font-weight:600;color:var(--muted)">+10/{'周' if zh else 'wk'} · 5% {'熔断' if zh else 'pause'}</span></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'默认 30 封/天起步（每周 +10、18-30 秒自然间隔），7 天硬退信超过 5% 自动暂停批量发送，长期守住发件信誉。' if zh else 'Default 30/day (+10/week) corporate SMTP ramp with 18-30s natural spacing and automatic pause whenever 7-day hard bounces exceed 5%.'}</p>
            </div>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:14px">
            <a class="btn btn-secondary btn-sm" href="{pfx}/docs/b2b-cold-email-domain-authentication-benchmark-2026">📑 {'阅读 1,263 家外贸域名认证与退信基准报告 →' if zh else 'Read the Domain Auth &amp; Bounce Benchmark Report →'}</a>
            <a class="btn btn-primary btn-sm" href="{pfx}/download">⬇️ {'免费下载桌面端（免码试搜 3 次）→' if zh else 'Free Download Desktop App (3 Sandbox Searches) →'}</a>
          </div>
        </div>
      </div>
    </section>

    <section class="bn-film-section container" id="product-film" aria-label="{'BuyerNova 48 秒官方产品宣传片' if zh else 'BuyerNova 48-Second Official Product Commercial'}">
      <div class="bn-film-shell">
        <div class="bn-film-header">
          <div>
            <div class="eyebrow" style="margin-bottom:8px">🎬 {'官方产品宣传片 · 48 秒实机演示' if zh else 'OFFICIAL PRODUCT FILM · 0:48'}</div>
            <h2 class="bn-film-title">{'48 秒看懂 BuyerNova 本地优先外贸买家研究与 CRM 工作流' if zh else 'Watch the 48-Second BuyerNova Product Commercial'}</h2>
            <p class="bn-film-sub">{'从 24 国母语精准发现海外买家官网、本机 MX/SMTP 核验，到 RFC 7208/7489 域名前置保护与本地 SQLite 客户归档，全流程一目了然。' if zh else 'See 24-language B2B buyer research, local SQLite storage with zero cloud uploads, pre-send MX/SMTP verification, and conservative 30/day follow-up in 48 seconds.'}</p>
          </div>
          <div class="bn-film-meta-badges">
            <span class="bn-film-badge">1080p HD · 0:48</span>
            <span class="bn-film-badge">{'零预加载流量消耗' if zh else 'Instant Load · Zero CLS'}</span>
          </div>
        </div>
        <div class="bn-film-stage">
          <video id="bnProductFilm" class="bn-film-video" controls playsinline preload="none" poster="/assets/buyernova-demo-poster.jpg" width="1280" height="720" aria-label="{'BuyerNova 48 秒官方产品宣传片播放器' if zh else 'BuyerNova 48-second official product commercial video player'}">
            <source src="/assets/buyernova-demo.mp4" type="video/mp4">
            {'您的浏览器暂不支持 HTML5 视频播放，请直接下载 <a href="/assets/buyernova-demo.mp4">BuyerNova 48 秒官方产品视频 (MP4)</a>。' if zh else 'Your browser does not support HTML5 video. You can download the <a href="/assets/buyernova-demo.mp4">BuyerNova 48-second product film (MP4)</a> directly.'}
          </video>
        </div>
        <div class="bn-film-footer">
          <div class="bn-film-highlights">
            <span>✓ {'24 国母语官网研究' if zh else '24-Language Buyer Research'}</span>
            <span>✓ {'100% 本地 SQLite 私有库' if zh else '100% Local SQLite Storage'}</span>
            <span>✓ {'30/天(+10/周) + 5% 硬退信熔断' if zh else '30/day (+10/wk) + 5% Auto-Pause'}</span>
          </div>
          <div class="bn-film-ctas">
            <a class="btn btn-primary btn-sm" href="{pfx}/products/buyer-radar">{'⬇️ 免费下载试用（3 次免码试搜）→' if zh else '⬇️ Download Free (3 Searches) →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/activate?plan=trial">{'⚡ ¥39 开通 24h 体验卡' if zh else '⚡ 24-Hour Pass ($9)'}</a>
          </div>
        </div>
      </div>
    </section>
{hero_preview_widget}

    <section class="stage-3d-outer container" id="stage">
      <div class="stage-tabs" role="tablist" aria-label="{'BuyerNova 真实界面预览' if zh else 'BuyerNova Live Interface Preview'}">
        <button type="button" role="tab" aria-selected="true" class="s-tab active" data-stage-src="/assets/screenshots/app-crm.jpg" data-stage-label="BuyerNova {esc(dl['latestVersion'])} · {'CRM 4.0 客户跟进总览' if zh else 'CRM 4.0 Pipeline'}">{'CRM 4.0 总览' if zh else 'CRM 4.0'}</button>
        <button type="button" role="tab" aria-selected="false" class="s-tab" data-stage-src="/assets/screenshots/app-customer.jpg" data-stage-label="BuyerNova {esc(dl['latestVersion'])} · {'360° 客户档案与双渠道回信' if zh else '360° Buyer Drawer'}">{'360° 档案' if zh else '360° Profile'}</button>
        <button type="button" role="tab" aria-selected="false" class="s-tab" data-stage-src="/assets/screenshots/app-business.jpg" data-stage-label="BuyerNova {esc(dl['latestVersion'])} · {'商务报价与 PI 中心' if zh else 'Quotes & PI Center'}">{'报价与 PI' if zh else 'Quotes & PI'}</button>
        <button type="button" role="tab" aria-selected="false" class="s-tab" data-stage-src="/assets/screenshots/app-deliverability.jpg" data-stage-label="BuyerNova {esc(dl['latestVersion'])} · {'5 道门禁发信风控台' if zh else '5-Gate MX Deliverability Guard'}">{'MX 防退信风控' if zh else 'MX Guard'}</button>
      </div>
      <div class="float-chip chip-left" id="bnChipL"><span class="chip-pill">VERIFIED MX</span><span>{'跳过法务/隐私信箱' if zh else 'Legal inboxes skipped'}</span></div>
      <div class="float-chip chip-right" id="bnChipR"><span class="chip-pill">LOCAL</span><span>{'SQLite 客户库锁在本机硬盘' if zh else 'SQLite vault on disk'}</span></div>
      <div class="hardware-3d" id="bnHw3d">
        <div class="hw-bar">
          <div class="hw-dots"><i style="background:#FF5F56"></i><i style="background:#FFBD2E"></i><i style="background:#27C93F"></i></div>
          <div class="hw-label" id="bnHwLabel">BuyerNova {esc(dl['latestVersion'])} · {'CRM 4.0 客户跟进总览' if zh else 'CRM 4.0 Pipeline'}</div>
          <div class="hw-badge">ECDSA P-256</div>
        </div>
        <img id="bnHwImg" src="/assets/screenshots/app-crm.jpg" alt="{'BuyerNova 桌面端 CRM 4.0 与外贸买家研究真实界面截图' if zh else 'BuyerNova desktop app real interface screenshot showing local CRM and buyer research'}" width="1280" height="800" fetchpriority="high" decoding="async">
      </div>
    </section>

    <div class="marquee-wrap" aria-hidden="true">
      <div class="marquee-track">
        <span class="m-pill">🇩🇪 Deutsch · Impressum</span>
        <span class="m-pill">🇫🇷 Français · Mentions Légales</span>
        <span class="m-pill">🇪🇸 Español · B2B Brands</span>
        <span class="m-pill">🇮🇹 Italiano · Packaging &amp; Beauty</span>
        <span class="m-pill">🇳🇱 Nederlands · Distributors</span>
        <span class="m-pill">🇯🇵 日本語 · OEM Buyers</span>
        <span class="m-pill">🇰🇷 한국어 · Cosmetic Brands</span>
        <span class="m-pill">🛡️ Pre-Send MX Verification</span>
        <span class="m-pill">🔒 Local SQLite Privacy</span>
        <span class="m-pill">🇩🇪 Deutsch · Impressum</span>
        <span class="m-pill">🇫🇷 Français · Mentions Légales</span>
        <span class="m-pill">🇪🇸 Español · B2B Brands</span>
        <span class="m-pill">🇮🇹 Italiano · Packaging &amp; Beauty</span>
        <span class="m-pill">🇳🇱 Nederlands · Distributors</span>
        <span class="m-pill">🇯🇵 日本語 · OEM Buyers</span>
        <span class="m-pill">🇰🇷 한국어 · Cosmetic Brands</span>
        <span class="m-pill">🛡️ Pre-Send MX Verification</span>
        <span class="m-pill">🔒 Local SQLite Privacy</span>
      </div>
    </div>

    <section class="section reveal" id="theatre">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⚡ {'三步闭环 · 告别无效复制粘贴' if zh else 'THREE-STEP EXPORT LOOP'}</div>
          <h2>{'三步自动化闭环，把时间留给报价与收定金。' if zh else 'Three automated steps. Zero wasted hours.'}</h2>
          <p>{'从发信前 MX 邮局核验、360° 邮件与 WhatsApp 抽屉，到报价与 PI 本地私有归档，全程在一台电脑内丝滑完成。' if zh else 'From pre-send MX verification and unified Email + WhatsApp follow-up to local SQLite quotes & PI archiving, all inside one calm desktop workspace.'}</p>
        </div>
        <div class="theatre-grid">
          <div class="step-cards">
            <div class="wf-step active" data-wf-idx="0" data-wf-src="/assets/screenshots/app-deliverability.jpg">
              <h3>01 · {'发信前 MX 核验，跳过法务信箱' if zh else 'Pre-Send Email Verification'}</h3>
              <p>{'入库与发送前跳过 recht@、datenschutz@、失效 MX 域名及售后客服信箱，配合每天 30 封起步的保守节奏，保护企业邮域名信誉。' if zh else 'Skips recht@, datenschutz@, dead MX domains and retail support inboxes before anything reaches your list, with a conservative 30/day starting pace.'}</p>
              <div class="wf-progress"></div>
            </div>
            <div class="wf-step" data-wf-idx="1" data-wf-src="/assets/screenshots/app-customer.jpg">
              <h3>02 · {'360° 客户抽屉：邮件 + WhatsApp 同屏跟进' if zh else '360° Email & WhatsApp Drawer'}</h3>
              <p>{'带品牌独立签名直接回复客户，同屏归档 WhatsApp 聊天记录与图纸，并自动提醒超时未复的热门报价单。' if zh else 'Reply directly with synced brand signatures, track WhatsApp chats alongside quotes, and catch forgotten buyer replies before deals go cold.'}</p>
              <div class="wf-progress"></div>
            </div>
            <div class="wf-step" data-wf-idx="2" data-wf-src="/assets/screenshots/app-business.jpg">
              <h3>03 · {'报价、PI 与本地 SQLite 私有库' if zh else 'Quotes, PI & Local SQLite Vault'}</h3>
              <p>{'一键生成外贸报价单与形式发票（PI），客户资料保存在本机，邮箱密码由系统钥匙串加密保存。' if zh else 'Generate quotes and proforma invoices. Customer records stay on your own Mac or PC, and mailbox passwords are kept in the system keychain.'}</p>
              <div class="wf-progress"></div>
            </div>
          </div>
        <div class="theatre-view">
            <img id="bnWfImg" src="/assets/screenshots/app-deliverability.jpg" alt="{'BuyerNova 工作流实机界面' if zh else 'BuyerNova Workflow Step Preview'}" width="1280" height="800" loading="lazy" decoding="async">
          </div>
        </div>
      </div>
    </section>

    <section class="section reveal" id="quickstart" style="padding-top:16px">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🚀 {'3 分钟极速上手 · 先试搜再付费' if zh else '3-MINUTE QUICK START · VERIFY BEFORE YOU PAY'}</div>
          <h2>{'4 步跑通外贸客户研究与安全触达，不用先填信用卡。' if zh else 'Go from download to verified buyer outreach in four clear steps.'}</h2>
          <p>{'无论从搜索、社媒还是同行推荐来到这里，您都可以按以下顺序零门槛验证软件是否适合自己的出口品类。' if zh else 'Test BuyerNova on your own product niche first, check your corporate domain DNS for free, then unlock a 24-Hour Pass or Annual license.'}</p>
        </div>
        <div class="step-grid" style="grid-template-columns:repeat(auto-fit,minmax(260px,1fr))">
          <div class="step-card">
            <span class="step-num">01 · {'免费下载并看机器码' if zh else 'STEP 1 · DOWNLOAD FREE'}</span>
            <h3 style="margin:0 0 8px;font-size:18px">{'装好桌面端，免码试搜 3 次' if zh else 'Install Desktop & Try 3 Free Searches'}</h3>
            <p style="margin:0 0 12px;color:var(--muted);font-size:13.5px">{'下载 Windows (.zip) 或 macOS (.dmg) 直接打开（无需配 Python），自带 3 次免费沙盒试搜；在软件激活页可一键复制您的 17 位 BRM 机器码。' if zh else 'Install the standalone Windows (.zip) or macOS (.dmg) app (no Python needed). Run 3 free sandbox searches and copy your 17-char BRM machine code inside the app.'}</p>
            <a class="tool-inline-cta-link" href="{pfx}/products/buyer-radar">{'免费下载桌面端（v' + esc(dl['latestVersion']) + '）→' if zh else 'Free Download Desktop (v' + esc(dl['latestVersion']) + ') →'}</a>
          </div>
          <div class="step-card">
            <span class="step-num">02 · {'在线支付（无需等待）' if zh else 'STEP 2 · PAY ONLINE'}</span>
            <h3 style="margin:0 0 8px;font-size:18px">{'选档位在线结账（支付宝 / 刷卡）' if zh else 'Checkout Online (Card / Alipay / Apple Pay)'}</h3>
            <p style="margin:0 0 12px;color:var(--muted);font-size:13.5px">{'先用 ¥39（$9）24 小时体验卡真机跑满一天（48h 内升年卡 100% 全额抵扣），或直选 ¥1,280/年专业版。支持支付宝、Apple Pay 与信用卡一次性付款，无自动续费。' if zh else 'Start with the $9 (¥39) 24-Hour Pass (100% credited within 48h) or go straight to $199/yr Pro. One-time payment via Card, Alipay, or Apple Pay with zero auto-renewal.'}</p>
            <a class="tool-inline-cta-link" href="{pfx}/activate?plan=trial">{'立即下单（¥39 体验 / ¥1,280 年卡）→' if zh else 'Order Now ($9 Pass / $199 Pro) →'}</a>
          </div>
          <div class="step-card">
            <span class="step-num">03 · {'3 秒自动发码解锁' if zh else 'STEP 3 · AUTO-UNLOCK'}</span>
            <h3 style="margin:0 0 8px;font-size:18px">{'付款完成自动弹 BRK1 激活码' if zh else 'Instant BRK1 Key on Screen'}</h3>
            <p style="margin:0 0 12px;color:var(--muted);font-size:13.5px">{'支付成功后 3 秒内页面自动签发专属 ECDSA 注册码（BRK1），复制粘贴回软件立刻解锁 24 国母语搜客、导出与 CRM 全功能。发信前也可顺手用免费工具测域名。' if zh else 'Within seconds of payment, your signed BRK1 license key appears automatically on screen. Paste it into BuyerNova Desktop to unlock full 24-language research, export, and CRM.'}</p>
            <a class="tool-inline-cta-link" href="{pfx}/pricing">{'对比 4 档价格与免费换机保障 →' if zh else 'Compare All 4 Plans & Guarantees →'}</a>
          </div>
        </div>
      </div>
    </section>

    <section class="section reveal" id="compare">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⚖️ {'左右拖动滑块 · 直观感受架构代差' if zh else 'DRAG TO COMPARE ARCHITECTURE'}</div>
          <h2>{'左右一划，看清「云端 SaaS」与「本地私有桌面端」的差距。' if zh else 'Drag to feel the difference.'}</h2>
          <p>{'传统按席位收费的云端外贸软件，还是 100% 掌握在自己硬盘里的本地优先工作台？拖动中间滑块一目了然。' if zh else 'Drag the divider left or right to compare legacy cloud trade SaaS against BuyerNova local-first desktop ownership.'}</p>
        </div>
        <div class="ba-shell" id="bnBaShell">
          <div class="ba-layer ba-old">
            <span class="ba-tag" style="color:#F87171;">{'云端外贸 SaaS（按席位年费 · 数据在服务商服务器）' if zh else 'CLOUD PROSPECTING SAAS'}</span>
            <h3>{'按席位收费 · 数据在云端' if zh else 'Per-seat pricing. Data in the cloud.'}</h3>
            <ul class="ba-list" style="color:#CBD5E1;">
              <li>✕ {'旧名单容易撞上 recht@ 和失效邮局，伤害企业域名' if zh else 'Old lists can hit recht@ & dead MX domains'}</li>
              <li>✕ {'苦心积累的客户报价与联系记录全在第三方云服务器' if zh else 'Your buyer quotes sit on third-party cloud servers'}</li>
              <li>✕ {'英文为主的数据库容易漏掉小语种本土品牌' if zh else 'English-first databases miss many local brands'}</li>
            </ul>
          </div>
          <div class="ba-layer ba-new" id="bnBaNew">
            <span class="ba-tag" style="color:#0A7B68;">BUYERNOVA {esc(dl['latestVersion'])} · {'本地优先外贸工作台' if zh else 'LOCAL-FIRST EXPORT OS'}</span>
            <h3>{'数据在本机 · 发信前 MX 核验 · ¥1,280/年' if zh else 'Data on your machine. MX checked. $199/year.'}</h3>
            <ul class="ba-list" style="color:#374151;">
              <li>✓ {'入库与发信前核验 DNS MX，跳过法务信箱' if zh else 'Pre-send MX check, legal inboxes skipped'}</li>
              <li>✓ {'本地 SQLite 数据库留在您自己的 Mac / Windows 硬盘' if zh else 'Local SQLite vault stays on your Mac / PC'}</li>
              <li>✓ {'24 国母语精准研究 + 邮件 & WhatsApp 一体化 CRM' if zh else '24-language research + unified Email & WhatsApp CRM'}</li>
            </ul>
          </div>
          <div class="ba-handle" id="bnBaHandle"><div class="ba-knob">↔</div></div>
        </div>
      </div>
    </section>

    <section class="section" id="bento">
      <div class="container">
        <div class="bento-12">
          <div class="tilt-card c-7 reveal">
            <div class="big-num">{'本机' if zh else 'Local'}</div>
            <h3>{'本地 SQLite 存储，不托管在我们的服务器。' if zh else 'Local SQLite storage, not hosted by us.'}</h3>
            <p>{'买家档案、报价单、形式发票、邮箱凭证与 WhatsApp 跟进记录保存在本机硬盘，不上传到 BuyerNova 服务器。' if zh else 'Buyer records, quotes, proforma invoices, SMTP credentials and WhatsApp follow-ups are stored on your computer, not on BuyerNova servers.'}</p>
          </div>
          <div class="tilt-card c-5 reveal">
            <div class="big-num"><span class="count" data-to="30">30</span>{'/天' if zh else '/day'}</div>
            <h3>{'保守阶梯养号，保护企业邮域名。' if zh else 'Conservative Domain Ramp.'}</h3>
            <p>{'默认每日 30 封安全起步（每周稳步 +10），叠加发信前 MX 核验与 IMAP 客户回信自动熔断停发。' if zh else 'Starts safely at 30/day (+10/week) with pre-send MX verification and automatic IMAP reply stop.'}</p>
          </div>
          <div class="tilt-card c-5 reveal">
            <div class="big-num"><span class="count" data-to="24">24</span> {'语种' if zh else 'Langs'}</div>
            <h3>{'24 国本土母语精准发现。' if zh else 'Native-Language Discovery.'}</h3>
            <p>{'用德/法/意/西/荷/日/韩等母语研究欧洲及全球的本土品牌商与进口批发商。' if zh else 'Research European, Japanese and other local brands in their own language instead of crowded English directories.'}</p>
          </div>
          <div class="tilt-card c-7 reveal">
            <div class="big-num"><span class="count" data-to="360">360</span>° CRM</div>
            <h3>{'邮件 + WhatsApp 一体化防丢单工作台。' if zh else 'Unified Email & WhatsApp Drawer.'}</h3>
            <p>{'直接带品牌签名回复询盘，自动提醒超时未复报价与老客户复购周期，让每一条高意向线索都有着落。' if zh else 'Reply directly with synced brand signatures and automatic no-reply reminders so hot quotes never go cold.'}</p>
          </div>
        </div>

        <div class="titanium-banner reveal" id="spotlight-pricing">
          <div>
            <div class="p-switch">
              <button type="button" class="p-opt" data-spot-price="{'¥39' if zh else '$9'}" data-spot-name="{'24小时极速实战体验卡' if zh else '24-Hour Live Sprint Pass'}" data-spot-desc="{'每台机器限领1次 · 48小时内升级年卡 100% 全额抵扣' if zh else 'Credited 100% toward Annual Pro within 48h · 1x per machine'}" data-spot-href="{pfx}/activate?plan=trial">{'24h 体验卡' if zh else '24h Sprint'}</button>
              <button type="button" class="p-opt active" data-spot-price="{'¥1,280' if zh else '$199'}" data-spot-name="{'专业商用年卡（最受欢迎）' if zh else 'Pro Commercial Annual'}" data-spot-desc="{'1台 Mac 或 Windows 电脑 · 每年享 2 次免费换机重签 · 含全部 4.x 更新' if zh else '1 Mac or Windows machine · 2 free PC transfers/year · All 4.x updates'}" data-spot-href="{pfx}/activate?plan=pro">{'专业年卡' if zh else 'Annual Pro'}</button>
              <button type="button" class="p-opt" data-spot-price="{'¥2,980' if zh else '$499'}" data-spot-name="{'5席位企业团队版' if zh else '5-Seat Export Team Suite'}" data-spot-desc="{'5 套硬件授权码 · 每年 5 次免费换绑' if zh else '5 hardware keys · 5 free transfers/year · Priority team onboarding'}" data-spot-href="{pfx}/activate?plan=team">{'5席团队版' if zh else '5-Seat Team'}</button>
            </div>
            <div class="p-price" id="bnSpotPrice">{'¥1,280' if zh else '$199'}</div>
            <h3 id="bnSpotName" style="font-size:22px;margin:0 0 8px;color:#FFFFFF">{'专业商用年卡（最受欢迎）' if zh else 'Pro Commercial Annual'}</h3>
            <p id="bnSpotDesc" style="margin:0;font-size:14.5px">{'1台 Mac 或 Windows 电脑 · 每年享 2 次免费换机重签 · 含全部 4.x 更新' if zh else '1 Mac or Windows machine · 2 free PC transfers/year · All 4.x updates'}</p>
          </div>
          <div style="display:flex;flex-direction:column;gap:12px;">
            <a class="btn-white-pill magnetic" id="bnSpotCta" href="{pfx}/activate?plan=pro" data-direct-checkout="pro">{'立即一键购买 →' if zh else 'Buy Now (Instant Pass) →'}</a>
            <a class="btn btn-secondary" style="justify-content:center;background:rgba(255,255,255,0.09);color:#FFFFFF;border-color:rgba(255,255,255,0.2);" href="{pfx}/products/buyer-radar">{'免费下载试用（含3次免码试搜）' if zh else 'Download Free (3 Searches)'}</a>
          </div>
        </div>

        <div class="roi-card reveal">
          <div>
            <span style="font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:11.5px;color:var(--accent);font-weight:700;letter-spacing:0.06em;">{'交互式 ROI 省钱计算器' if zh else 'INTERACTIVE ROI CALCULATOR'}</span>
            <h3 style="font-size:24px;margin:8px 0 6px;color:var(--ink)">{'您的外贸团队有几位业务员？' if zh else 'How many sales seats on your team?'}</h3>
            <p style="font-size:14.5px;color:var(--muted);margin:0">{'拖动滑块，实时对比传统云端按席位年费软件与 BuyerNova 本地授权每年为您省下的硬性开支。' if zh else 'Slide to compare annual per-seat cloud SaaS subscriptions against BuyerNova local hardware licensing.'}</p>
            <input type="range" min="1" max="10" value="3" class="roi-slider" id="bnSeatSlider" aria-label="{'外贸团队席位数' if zh else 'Number of sales seats'}">
            <div style="display:flex;justify-content:space-between;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px;color:var(--muted);">
              <span>{'1 席' if zh else '1 Seat'}</span><strong id="bnSeatCount" style="color:var(--ink);">{'3 个外贸席位' if zh else '3 Seats'}</strong><span>{'10 席' if zh else '10 Seats'}</span>
            </div>
          </div>
          <div class="roi-save-box">
            <div style="font-size:12.5px;color:var(--muted);margin-bottom:6px;">{'相比传统云端外贸 SaaS 预计每年节省' if zh else 'Estimated Annual Savings vs. Cloud SaaS'}</div>
            <div class="roi-save-num" id="bnRoiSave">{'¥26,420 / 年' if zh else '$2,498 / yr'}</div>
            <div id="bnRoiDetail" style="font-size:12.5px;color:var(--ink-2);margin-top:8px;">{'按云端软件每席位约 ¥9,800/年估算：¥29,400/年 vs. BuyerNova ¥2,980/年' if zh else 'Assuming ~$999/seat/yr for cloud tools: $2,997/yr vs. BuyerNova $499/yr'}</div>
          </div>
        </div>
      </div>
    </section>

    <section class="section reveal" id="trust">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🔐 {'可核验的安全透明 · 先试后买' if zh else 'VERIFIABLE SECURITY · TRY BEFORE YOU BUY'}</div>
          <h2>{'不用盲信宣传，每一项安全与效果承诺都可以自己验证。' if zh else 'Built for verifiable trust, not black-box promises.'}</h2>
          <p>{'安装外贸软件前，您最关心的无非三件事：客户数据安全吗？会不会伤企业邮域名？付款后有没有真人兜底？以下全部公开可查。' if zh else 'Before installing any desktop CRM on your work machine, you deserve transparent architecture, clean installers, and real human accountability.'}</p>
        </div>
        <div class="trust-grid">
          <div class="trust-card">
            <div class="trust-icon">🗄️</div>
            <h3>{'本地 SQLite 可自查' if zh else 'Inspectable Local SQLite Vault'}</h3>
            <p>{'您的所有买家线索、报价单、PI 与邮箱配置均保存在本机硬盘，断网可查、随时可导出 CSV，绝不上传任何第三方云端数据库。' if zh else 'Every buyer record, quote, proforma invoice, and mailbox setting stays strictly on your Mac or Windows disk. Export to CSV anytime with zero cloud lock-in.'}</p>
            <span class="trust-proof">✓ WAL Local DB · Keychain / DPAPI</span>
          </div>
          <div class="trust-card">
            <div class="trust-icon">🐙</div>
            <h3>{'GitHub 公开构建 + SHA-256 校验' if zh else 'Public GitHub Releases & SHA-256'}</h3>
            <p>{'官方 Mac/Windows 安装包托管在公开 GitHub Releases，附完整版本迭代日志与 SHA-256 哈希指纹，拒绝来路不明的私发压缩包。' if zh else 'Official macOS & Windows installers are published openly on GitHub Releases with transparent changelogs and verifiable SHA-256 checksums.'}</p>
            <a class="trust-proof" href="{esc(brand['buyerRadarRepoUrl'])}" target="_blank" rel="noopener">↗ {'核验 GitHub Releases 与哈希' if zh else 'Inspect Public Releases ↗'}</a>
          </div>
          <div class="trust-card">
            <div class="trust-icon">🛡️</div>
            <h3>{'5 道门禁 + 30/天保守养号' if zh else '5-Gate Domain Safety Architecture'}</h3>
            <p>{'发信前跳过法务信箱（recht@/datenschutz@）与失效 MX 域名，默认每天 30 封起步，客户回信即停，为长期保护企业域名设计。' if zh else 'Skips legal inboxes (recht@, datenschutz@) and dead MX domains before queuing, starts at 30/day (+10/week), and stops automatically on reply.'}</p>
            <span class="trust-proof">✓ ECDSA P-256 · Pre-Send MX Guard</span>
          </div>
        </div>

        <div class="founder-note">
          <div>
            <span class="card-badge" style="margin-bottom:8px">{'外贸人做给外贸人 · 创始人直连承诺' if zh else "FOUNDER'S NOTE · BUILT BY AN EXPORTER"}</span>
            <h3 style="margin:0;font-size:22px;color:var(--ink)">{'我们自己每天也在用 BuyerNova 开发真实海外 B2B 客户。' if zh else 'We run our own export pipeline on BuyerNova every single day.'}</h3>
            <p class="founder-quote">{'BuyerNova 不是外包公司画出来的 PPT 概念，而是源于我们自己在出口一线踩过的所有坑：英文红海卷不动、云端名单高退信伤企业邮、报价和 WhatsApp 散落在各处导致丢单。因此我们坚持「先免费免码试搜 3 次、24 小时体验卡可全额抵扣、1 个工作日内真人回复」，让您亲眼看到效果再决定。' if zh else 'BuyerNova came out of our own export work: crowded English directories, bounce-heavy lists that hurt company domains, and quotes scattered across email and WhatsApp. We use these safeguards in our own daily outreach, and support is answered by the people who build it.'}</p>
            <div class="founder-meta">
              <div class="founder-avatar">BN</div>
              <div>
                <strong style="display:block;font-size:14px;color:var(--ink)">{'Hugo He · BuyerNova 创始人' if zh else 'Hugo He · Founder of BuyerNova'}</strong>
                <span style="font-size:12.5px;color:var(--muted)">{'1 个工作日内回复 · ' if zh else 'Human reply within 1 business day · '}<a href="mailto:{esc(brand['supportEmail'])}">{esc(brand['supportEmail'])}</a> · <a href="https://wa.me/{esc(brand['whatsappNumber'])}" target="_blank" rel="noopener">WhatsApp</a></span>
              </div>
            </div>
          </div>
          <div class="guarantee-stack">
            <strong style="font-size:14px;color:var(--ink);margin-bottom:4px">{'先试后买与售后' if zh else 'Try First, Then Buy'}</strong>
            <div class="g-row"><span class="g-check">✓</span><span>{'新机免绑卡免费试搜 3 次，先验货再付费' if zh else '3 free live sandbox searches with zero card required'}</span></div>
            <div class="g-row"><span class="g-check">✓</span><span>{'¥39 / $9 24h 体验卡 48 小时内升年卡 100% 抵扣' if zh else '$9 24h Sprint Pass credited 100% toward Annual Pro within 48h'}</span></div>
            <div class="g-row"><span class="g-check">✓</span><span>{'年卡含每年 2 次免费换机迁移（团队版 5 次/年）' if zh else '2 free PC license transfers/year on Pro (5/year on Team)'}</span></div>
            <div class="g-row"><span class="g-check">✓</span><span>{'公开透明的 ' if zh else 'Clear, transparent '}<a href="{pfx}/refund">{'退款与售后政策 →' if zh else 'Refund Policy →'}</a></span></div>
          </div>
        </div>
      </div>
    </section>


    <section class="section" style="padding-top:10px" id="pricing">
      <div class="container">
        <div class="section-head">
          <h2>{'透明的商业授权定价' if zh else 'Transparent Hardware Licensing'}</h2>
          <p>{'先免费下载免码试搜 3 次，再花 ¥39 / $9 跑满 24 小时真机实战，48 小时内升级年卡 100% 全额抵扣。' if zh else 'Run 3 free sandbox searches first, test full power for 24 hours ($9), and credit 100% toward Pro Annual within 48h.'}</p>
        </div>
        <div class="billing-toggle-bar">
          <div class="seg-group">
            <button type="button" class="seg-btn active" data-cycle="annual">{'年付省 46%（含免费换机与更新）' if zh else 'Annual Billing (Save 43%)'}</button>
            <button type="button" class="seg-btn" data-cycle="monthly">{'30 天卡（一次性）' if zh else '30-Day Pass'}</button>
          </div>
          <div class="seg-group">
            <button type="button" class="seg-btn {'active' if zh else ''}" data-currency="CNY">CNY (¥ 人民币)</button>
            <button type="button" class="seg-btn {'' if zh else 'active'}" data-currency="USD">USD ($ 美金)</button>
          </div>
        </div>
        <div class="pricing-grid">{pricing_cards_html(zh)}</div>
        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.25);background:rgba(16,185,129,0.04)">
          <p style="margin:0 0 8px;font-size:14px">{'<strong>发信前免费自检与行业方案：</strong>查看 <a href="/zh/solutions">外贸行业与市场方案总览</a>（含 <a href="/zh/solutions/europe-b2b-importer-discovery">欧洲小语种进口商开发方案</a>、<a href="/zh/solutions/dach-b2b-distributor-outreach">德语区 DACH 经销商开发方案</a>、<a href="/zh/solutions/uk-us-wholesale-buyer-discovery">英美批发商与进口商开发方案</a> 与 <a href="/zh/solutions/export-factory-local-crm">外贸工厂本地化 CRM 方案</a>）、<a href="/zh/integrations">企业邮箱与 MCP 集成中心</a>、<a href="/zh/glossary">外贸送达率与本地 CRM 术语表</a>、<a href="/zh/alternatives">竞品对比枢纽</a>（<a href="/zh/alternatives/apollo">Apollo 替代</a> · <a href="/zh/alternatives/hunter">Hunter 替代</a> · <a href="/zh/alternatives/snov">Snov 替代</a> · <a href="/zh/alternatives/lusha">Lusha 替代</a> · <a href="/zh/alternatives/zoominfo">ZoomInfo 替代</a> · <a href="/zh/alternatives/instantly">Instantly 替代</a> · <a href="/zh/alternatives/smartlead">Smartlead 替代</a> · <a href="/zh/alternatives/lemlist">Lemlist 替代</a>）、<a href="/zh/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">2026 开发信送达与回复实测基准（1,263 家）</a> 与 <a href="/zh/about">关于 BuyerNova 团队与本地优先理念</a>；还没配置好企业邮 DNS，先用 <a href="/zh/tools">免费外贸邮箱合规工具箱</a>（含 <a href="/zh/tools/ramp-up-calculator">安全养号计算器</a>）或前往 <a href="/zh/contact">联系我们页</a>。' if zh else '<strong>Use-case hubs, benchmarks &amp; comparisons:</strong> Browse our <a href="/solutions">Export Solutions Hub</a> (<a href="/solutions/europe-b2b-importer-discovery">Europe Importer Discovery</a>, <a href="/solutions/dach-b2b-distributor-outreach">DACH B2B Distributor Outreach</a>, <a href="/solutions/uk-us-wholesale-buyer-discovery">UK &amp; US Wholesale Buyer Discovery</a>, and <a href="/solutions/export-factory-local-crm">Export Factory Local CRM</a>), inspect verified <a href="/integrations">Mailbox, WhatsApp &amp; MCP Integrations</a>, reference our <a href="/glossary">Deliverability &amp; Local CRM Glossary</a>, compare cloud models in our <a href="/alternatives">Alternatives Hub</a> (<a href="/alternatives/apollo">Apollo</a>, <a href="/alternatives/hunter">Hunter</a>, <a href="/alternatives/snov">Snov</a>, <a href="/alternatives/lusha">Lusha</a>, <a href="/alternatives/zoominfo">ZoomInfo</a>, <a href="/alternatives/instantly">Instantly</a>, <a href="/alternatives/smartlead">Smartlead</a>, <a href="/alternatives/lemlist">Lemlist</a>), inspect the <a href="/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">2026 Cold Email Deliverability &amp; Reply Benchmark (1,263 Domains)</a>, or read <a href="/about">About BuyerNova</a>. Checking your domain first? Use our <a href="/tools">Free Compliance Toolbox</a> (including the <a href="/tools/ramp-up-calculator">Safe Ramp-Up Calculator</a>) or <a href="/contact">request a 5-seat walkthrough</a>.'}</p>
          <p style="margin:0;font-size:13px;color:var(--muted)">{'所有授权均为一次性付款、无自动续费。下单前可随时查阅 <a href="/zh/terms">服务条款</a>、<a href="/zh/privacy">隐私政策</a> 与 <a href="/zh/refund">7 天退款政策</a>；已有机器码可直接前往 <a href="/zh/activate">BRM 机器码激活中心</a> 开通。' if zh else 'All licenses are one-time payments with no automatic renewal. Review our <a href="/terms">Terms of Service</a>, <a href="/privacy">Privacy Policy</a>, and <a href="/refund">7-day Refund Policy</a> before checkout, or go straight to the <a href="/activate">BRM Machine-Code Activation Center</a>.'}</p>
        </div>
      </div>
    </section>

    <section class="section reveal" id="latest-guides">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">📚 {'最新实战指南' if zh else 'LATEST GUIDES'}</div>
          <h2>{'最新发布的 B2B 外贸获客与送达率指南' if zh else 'Latest B2B Buyer Research & Deliverability Guides'}</h2>
          <p>{'围绕 24 国小语种买家研究、企业邮送达率保护与本地优先外贸 CRM 持续更新。' if zh else 'Practical, field-tested guides on 24-language buyer research, email deliverability, and local-first export CRM.'}</p>
        </div>
        <div class="bento-grid">{latest_guide_cards}</div>
        <div style="text-align:center;margin-top:28px">
          <a class="btn btn-secondary" href="{pfx}/docs">{f'查看全部 {len(articles)} 篇实战指南 →' if zh else f'Browse All {len(articles)} Guides →'}</a>
        </div>
      </div>
    </section>

    {faq_section_html(zh, faqs)}"""

        video_schema = {
            "@type": "VideoObject",
            "@id": f"{site_url}{'/zh' if zh else ''}/#product-film",
            "name": (
                "BuyerNova 官方产品宣传片（48 秒）| 本地优先外贸买家研究与出口 CRM"
                if zh
                else "BuyerNova Official Product Commercial (48s) | Local-First B2B Buyer Research & Export CRM"
            ),
            "description": (
                "观看 48 秒 BuyerNova 官方产品宣传片：24 国母语海外买家研究、100% 本地 SQLite 私有存储、发信前本机 MX/SMTP 核验，以及 RFC 7208/7489 域名前置风控。"
                if zh
                else "Watch the 48-second BuyerNova product film: 24-language B2B buyer research, local SQLite storage with zero cloud uploads, pre-send MX/SMTP checks, and RFC 7208/7489 deliverability guardrails."
            ),
            "thumbnailUrl": [f"{site_url}/assets/buyernova-demo-poster.jpg"],
            "contentUrl": f"{site_url}/assets/buyernova-demo.mp4",
            "embedUrl": f"{site_url}{'/zh' if zh else ''}/#product-film",
            "uploadDate": "2026-12-11",
            "duration": "PT48S",
            "inLanguage": "zh-CN" if zh else "en",
            "publisher": {"@id": f"{site_url}/#organization"},
        }

        write_page(
            "/",
            zh,
            f"{bname} | {'外贸买家研究与 CRM 桌面软件官网' if zh else 'B2B Buyer Research & Export CRM Desktop App'}",
            (
                "免费下载 BuyerNova 外贸买家研究与 CRM 桌面软件：免码试搜 3 次，24 国母语研究海外买家官网，发信前 MX 核验，邮件、WhatsApp 与报价单统一管理。"
                if zh
                else "Desktop software for export factories: research B2B buyers' public websites in 24 languages, check email domains before sending, and manage quotes locally."
            ),
            home_body,
            [software_schema, video_schema, faq_schema],
            active_nav="home",
        )

        # 2. FLAGSHIP PRODUCT PAGE: /products/buyer-radar
        radar_body = f"""
    <section class="hero" style="padding-bottom:24px">
      <div class="container">
        <div class="eyebrow">⚡ BuyerNova v{esc(dl['latestVersion'])} · {'macOS 与 Windows 安装包 · 新机免码试搜 3 次' if zh else 'macOS & Windows x64 · 3 Free Sandbox Searches'}</div>
        <h1>{('<span class="gradient-text">BuyerNova 下载：</span>本地优先外贸买家研究与出口 CRM 桌面软件' if zh else '<span class="gradient-text">BuyerNova Download:</span> Local-First B2B Buyer Research &amp; Export CRM')}</h1>
        <p class="hero-sub">{('BuyerNova 是一款本地优先的 B2B 外贸买家研究与出口 CRM 桌面软件（提供官方 macOS 与 Windows 安装包，新机免码试搜 3 次），直接解决外贸开发四个核心瓶颈：① 只搜英文漏掉大量本土品牌；② 找到的多是 support@ 售后客服信箱，没人回；③ 客户资料分散在表格与聊天记录里容易流失；④ 发信前不核验邮箱，退信伤域名。' if zh else 'BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM desktop application for macOS and Windows (3 free sandbox searches included). Get the official BuyerNova download to solve four export bottlenecks: English-only blindspots, retail support@ mailboxes, fragmented spreadsheets, and unverified bounce-prone emails.')}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary" href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener">⬇️ {'免费下载 Windows 10/11 (.zip)' if zh else 'Free Download Windows x64 (.zip)'}</a>
          <a class="btn btn-secondary" href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener">🍎 {'免费下载 macOS (.dmg)' if zh else 'Free Download macOS (.dmg)'}</a>
          <a class="btn btn-secondary" href="https://youtu.be/xgThXumO9Nk" target="_blank" rel="noopener">🎬 {'观看 48 秒官方演示 ↗' if zh else 'Watch 48s Official Demo ↗'}</a>
          <a class="btn btn-secondary" href="{pfx}/activate?plan=trial">⚡ {'¥39 开通 24h 体验卡' if zh else '24-Hour Pass ($9)'}</a>
          <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'查看价格方案 →' if zh else 'Compare Pricing →'}</a>
        </div>
        {trust_strip_html(zh)}
        {workbench_html(zh)}
      </div>
    </section>
{verified_trust_bar_html(zh)}

    <section class="section" style="padding:14px 0 6px" id="verified-field-benchmark">
      <!-- kb:BN-F-0028 BN-F-0032 BN-F-0048 BN-F-0070 BN-F-0071 BN-F-0072 BN-F-0076 BN-F-0205 BN-F-0206 -->
      <div class="container">
        <div class="card" style="border:1.5px solid rgba(10,123,104,0.32);background:rgba(16,185,129,0.04);padding:20px">
          <div class="eyebrow" style="margin-bottom:6px">📊 {'实测数据基准（1,263 家海外买家匿名审计）' if zh else 'VERIFIED FIELD BENCHMARK (1,263 OVERSEAS BUYERS AUDITED)'}</div>
          <h2 style="margin:0 0 12px;font-size:21px">{'为什么发信前做本地 MX/SMTP 核验，能直接守住企业邮主域名？' if zh else 'Verified Field Benchmark: How Local Pre-Check Protects Your Corporate Domain'}</h2>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:12px">
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">01 · {'实测硬退信率' if zh else 'HARD-BOUNCE RATE'}</div>
              <div style="font-size:26px;font-weight:800;line-height:1.15;color:var(--text);margin-bottom:6px">1.02% <span style="font-size:13px;font-weight:600;color:var(--muted)">vs 6.20%</span></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'1,263 家海外买家匿名实测：未预检样本硬退信率 6.20%，启用本地 MX 与 SMTP RCPT 核验后降至 1.02%（248 个 SMTP 有效地址 0.00% 退信）。' if zh else 'Across 1,263 audited overseas buyer domains, unverified sends bounced at 6.20%, while local MX + SMTP RCPT pre-checked sends dropped to 1.02% (0.00% across 248 SMTP-valid addresses).'}</p>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">02 · {'退信降幅' if zh else 'BOUNCE REDUCTION'}</div>
              <div style="font-size:26px;font-weight:800;line-height:1.15;color:var(--text);margin-bottom:6px">6.1x <span style="font-size:13px;font-weight:600;color:var(--muted)">{'本机拦截' if zh else 'lower bounces'}</span></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'发信前本机完成语法清洗、34 个一次性域拦截、RFC 7505 空 MX 识别与不发 DATA 的 SMTP 探活，无需把客户名单上传云端。' if zh else 'Local syntax filtering, 34 disposable domain blocks, RFC 7505 Null MX rejection, and non-DATA SMTP RCPT probing run on your device before sending.'}</p>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">03 · {'保守护域节流' if zh else 'SAFE RAMP + CIRCUIT BREAKER'}</div>
              <div style="font-size:26px;font-weight:800;line-height:1.15;color:var(--text);margin-bottom:6px">30/{'天' if zh else 'day'} <span style="font-size:13px;font-weight:600;color:var(--muted)">+10/{'周' if zh else 'wk'} · 5% {'熔断' if zh else 'pause'}</span></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'默认 30 封/天起步（每周 +10、18-30 秒自然间隔），7 天硬退信超过 5% 自动暂停批量发送，长期守住发件信誉。' if zh else 'Default 30/day (+10/week) corporate SMTP ramp with 18-30s natural spacing and automatic pause whenever 7-day hard bounces exceed 5%.'}</p>
            </div>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:14px">
            <a class="btn btn-secondary btn-sm" href="{pfx}/docs/b2b-cold-email-domain-authentication-benchmark-2026">📑 {'阅读 1,263 家外贸域名认证与退信基准报告 →' if zh else 'Read the Domain Auth &amp; Bounce Benchmark Report →'}</a>
            <a class="btn btn-primary btn-sm" href="{pfx}/download">⬇️ {'免费下载桌面端（免码试搜 3 次）→' if zh else 'Free Download Desktop App (3 Sandbox Searches) →'}</a>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <h2>{'六大核心功能' if zh else 'Six Core Features'}</h2>
        </div>
        <div class="bento-grid">
          <div class="card"><span class="card-badge">01 · 24 LANGUAGES</span><h3>{'24 国母语搜索词' if zh else '24-Language Native Search Terms'}</h3><p>{'内置 13 个出口类目的母语行业词库，可选「英语 + 母语」双轨或纯小语种模式，研究欧洲、拉美、中东、日韩的本土买家官网。' if zh else 'Built-in native-language glossaries for 13 export categories. Search in English plus the local language, or the local language only, to research buyers in Europe, LatAm, the Middle East, Japan and Korea.'}</p></div>
          <div class="card"><span class="card-badge">02 · RIGHT CONTACT</span><h3>{'跳过客服信箱，找官网公开的商务联系方式' if zh else 'Skip Support Desks, Find the Published Contact'}</h3><p>{'默认跳过 support@/sav@/kundenservice@/bok@ 及 Zendesk 工单域名，优先查看批发页与欧盟企业依法公开的 Impressum / Mentions Légales 页面。' if zh else 'Skips retail support inboxes in 12 languages and checks /wholesale pages and legally required EU Impressum pages for the business contact a company publishes.'}</p></div>
          <div class="card"><span class="card-badge">03 · SOCIAL & EXPO</span><h3>{'社媒链接归一 + 展会名录研究' if zh else 'Social Links & Trade-Show Directories'}</h3><p>{'把领英/IG/FB/X/Telegram 帖子链接归一为品牌主页并找到对应官网；粘贴展会官方参展商名录网址，研究参展品牌的官网。' if zh else 'Turns post links from 7 social networks into the brand profile and its website, and helps you research exhibitors from an official trade-show directory.'}</p></div>
          <div class="card"><span class="card-badge">04 · WHATSAPP CRM</span><h3>{'WhatsApp 聊天归档进客户档案' if zh else 'WhatsApp Chats in the Buyer Record'}</h3><p>{'在独立的 WhatsApp Web 窗口里打开客户聊天，一键把文字和图片存进对应客户档案，跟邮件、报价放在一起。' if zh else 'Open a buyer chat in a separate WhatsApp Web window and save its text and images into that buyer’s record, next to emails and quotes.'}</p></div>
          <div class="card"><span class="card-badge">05 · 5-GATE OUTREACH</span><h3>{'5 道门禁质检 + 企业邮一键自测与匀速代发' if zh else '5-Gate Guard & 1-Click Corporate SMTP'}</h3><p>{'一键预设腾讯/阿里/网易/Gmail/Outlook/Zoho 企业邮并支持「发测试信给自己」；AI 结合贵司资料写好 12 语种草稿，您审核后按 18–30 秒间隔发出。' if zh else '1-click presets for Gmail, M365, Zoho & Exmail with a self-test email. Review 12-language drafts and send approved ones with 18–30s gaps.'}</p></div>
          <div class="card"><span class="card-badge">06 · LOCAL CRM</span><h3>{'十步外贸跟进 CRM + 回信自动停发 + 导出' if zh else '10-Stage Trade CRM & CSV/Excel Export'}</h3><p>{'从首封触达到寄样、PI 定金、复购全程留档，IMAP 检测到客户回信立即熔断自动跟进；正式版可把自己的客户档案导出为 Excel / CSV。' if zh else 'Track deals from first touch to sample, PI and repeat order, pause follow-ups automatically on IMAP reply, and export your own records to CSV/Excel.'}</p></div>
        </div>

        <figure id="local-first-pipeline" style="margin:24px 0 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <!-- kb:BN-F-0001 BN-F-0028 BN-F-0040 BN-F-0048 BN-F-0070 BN-F-0123 BN-F-0133 BN-F-0138 -->
          <svg viewBox="0 0 840 210" width="840" height="210" style="display:block;width:100%;height:auto" role="img" aria-label="{'BuyerNova 本地优先 4 步外贸买家研究与出口 CRM 架构图：24 国母语检索、5 道本地核验、企业邮直发与本地 SQLite 客户档案' if zh else 'BuyerNova Local-First 4-Step B2B Buyer Research and Export CRM Pipeline: 24-language research, 5-gate local check, direct corporate SMTP, and local SQLite CRM'}">
            <defs>
              <marker id="bn-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b"/>
              </marker>
            </defs>
            <rect x="8" y="8" width="824" height="194" rx="12" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
            <text x="24" y="32" font-size="13" font-weight="700" fill="#0f172a">{'BuyerNova 本地优先 4 步工作流架构（macOS / Windows 本机运行）' if zh else 'BuyerNova Local-First 4-Step Pipeline Architecture (macOS &amp; Windows)'}</text>

            <rect x="20" y="48" width="182" height="96" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="111" y="72" text-anchor="middle" font-size="11" font-weight="700" fill="#1d4ed8">{'01 · 母语买家研究' if zh else '01 · NATIVE RESEARCH'}</text>
            <text x="111" y="94" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">{'24 国母语关键词' if zh else '24-Language Queries'}</text>
            <text x="111" y="114" text-anchor="middle" font-size="10.5" fill="#475569">{'官网批发页 + 欧盟 Impressum' if zh else 'Public sites + EU Impressum'}</text>
            <text x="111" y="130" text-anchor="middle" font-size="10.5" fill="#475569">{'自动跳过 12 语种客服信箱' if zh else 'Skips 12-lang support desks'}</text>
            <line x1="202" y1="96" x2="222" y2="96" stroke="#64748b" stroke-width="1.8" marker-end="url(#bn-arrow)"/>

            <rect x="226" y="48" width="182" height="96" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="317" y="72" text-anchor="middle" font-size="11" font-weight="700" fill="#047857">{'02 · 5 道本地核验' if zh else '02 · 5-GATE PRE-CHECK'}</text>
            <text x="317" y="94" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">{'本机 MX + SMTP 探针' if zh else 'Local MX + SMTP Probe'}</text>
            <text x="317" y="114" text-anchor="middle" font-size="10.5" fill="#475569">{'RFC 7505 空 MX 与全收域识别' if zh else 'RFC 7505 Null MX &amp; catch-all'}</text>
            <text x="317" y="130" text-anchor="middle" font-size="10.5" fill="#475569">{'34 个一次性域与语法清洗' if zh else '34 disposable domains blocked'}</text>
            <line x1="408" y1="96" x2="428" y2="96" stroke="#64748b" stroke-width="1.8" marker-end="url(#bn-arrow)"/>

            <rect x="432" y="48" width="182" height="96" rx="10" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
            <text x="523" y="72" text-anchor="middle" font-size="11" font-weight="700" fill="#b45309">{'03 · 企业邮匀速直发' if zh else '03 · DIRECT SMTP RAMP'}</text>
            <text x="523" y="94" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">{'30 封/天起步（每周 +10）' if zh else '30/day Start (+10/week)'}</text>
            <text x="523" y="114" text-anchor="middle" font-size="10.5" fill="#475569">{'18–30 秒自然间隔 + 人工审核' if zh else '18-30s pacing + human review'}</text>
            <text x="523" y="130" text-anchor="middle" font-size="10.5" fill="#475569">{'5% 硬退信自动熔断暂停' if zh else '5% hard-bounce auto-pause'}</text>
            <line x1="614" y1="96" x2="634" y2="96" stroke="#64748b" stroke-width="1.8" marker-end="url(#bn-arrow)"/>

            <rect x="638" y="48" width="182" height="96" rx="10" fill="#f1f5f9" stroke="#475569" stroke-width="1.5"/>
            <text x="729" y="72" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">{'04 · 本机 SQLite CRM' if zh else '04 · LOCAL SQLITE CRM'}</text>
            <text x="729" y="94" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">{'10 步跟进与报价归档' if zh else '10-Stage Deal &amp; Quote Log'}</text>
            <text x="729" y="114" text-anchor="middle" font-size="10.5" fill="#475569">{'IMAP 检出回信立即停发' if zh else 'IMAP reply auto-stops follow-up'}</text>
            <text x="729" y="130" text-anchor="middle" font-size="10.5" fill="#475569">{'Keychain / DPAPI + CSV 导出' if zh else 'Keychain / DPAPI + CSV export'}</text>

            <rect x="20" y="158" width="800" height="32" rx="8" fill="#ecfdf5" stroke="#10b981" stroke-width="1"/>
            <text x="420" y="178" text-anchor="middle" font-size="11.5" font-weight="600" fill="#065f46">{'数据边界：零云端上传 · 客户库仅存本机 SQLite 硬盘 · 支持离线 ECDSA 机器码授权与多工作区物理隔离' if zh else 'Data Boundary: Zero Cloud Uploads · Local SQLite Disk Storage · Offline ECDSA Machine-Code Licensing &amp; Isolated Multi-Workspaces'}</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1：BuyerNova 本地优先 4 步架构流：从 24 国母语官网检索与 5 道本地 MX/SMTP 预检，到自有企业邮 30 封/天（每周 +10）保守直发与本机 SQLite CRM 留档，全程不上传第三方云端。' if zh else 'Figure 1: BuyerNova Local-First 4-step pipeline from 24-language public website research and 5-gate local MX/SMTP verification to direct corporate SMTP pacing (30/day, +10/week) and local SQLite CRM ownership with zero cloud uploads.'}</figcaption>
        </figure>

        <div class="card" style="margin-top:24px" id="cost-privacy-comparison">
          <span class="card-badge">{'⚖️ 本地优先成本与隐私对比 · 可核验架构' if zh else '⚖️ LOCAL-FIRST COST & PRIVACY SNAPSHOT'}</span>
          <h2 style="margin:10px 0 8px;font-size:24px">{'本地 SQLite 桌面授权 vs 按席位续费的云端外贸 SaaS' if zh else 'Local SQLite Desktop Ownership vs Per-Seat Cloud Subscriptions'}</h2>
          <p style="margin:0 0 16px;color:var(--muted);font-size:14.5px">{'不虚构统计数据，只对比两类软件在存储架构、发件安全和授权账单上的真实差异。' if zh else 'No inflated claims. Compare verifiable architecture, sender safety, and licensing math side by side.'}</p>
          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>{'对比项目' if zh else 'Specification'}</th>
                  <th><strong>BuyerNova {'本地桌面端' if zh else 'Local-First Desktop'}</strong></th>
                  <th>{'按席位订阅的云端 SaaS' if zh else 'Per-Seat Cloud SaaS'}</th>
                </tr>
              </thead>
              <tbody>
                <tr><td><strong>{'客户与报价数据存储' if zh else 'Buyer & Quote Storage'}</strong></td><td>✅ {'本地 SQLite 文件留在自己 Mac/Windows 硬盘，随时导出 CSV/Excel' if zh else 'Local SQLite file on your Mac/Windows disk; export CSV/Excel anytime'}</td><td>⚠️ {'托管在第三方云服务器，停费后访问受限' if zh else 'Hosted on vendor cloud servers; tied to active billing'}</td></tr>
                <tr><td><strong>{'邮箱凭证加密方式' if zh else 'Mailbox Credentials'}</strong></td><td>✅ {'macOS Keychain / Windows DPAPI 本机系统级加密' if zh else 'Encrypted locally via macOS Keychain or Windows DPAPI'}</td><td>⚠️ {'授权令牌或 SMTP 凭证保存在云端服务器' if zh else 'OAuth tokens or SMTP keys held in vendor cloud'}</td></tr>
                <tr><td><strong>{'发信节奏与退信止损' if zh else 'Pacing & Bounce Guard'}</strong></td><td>✅ {'发信前本地 MX 核验，默认 30 封/天（每周 +10）起步，5% 硬退信自动熔断' if zh else 'Pre-send local MX check, 30/day (+10/week) ramp, 5% hard-bounce auto-pause'}</td><td>⚠️ {'共享云端发信池或缺乏保守阶梯保护' if zh else 'Shared sending infrastructure or manual pacing'}</td></tr>
                <tr><td><strong>{'多语言界面与多工作区（v4.13.0）' if zh else 'Multi-Language UI & Workspaces (v4.13.0)'}</strong></td><td>✅ {'工作台/CRM/欢迎页 8 语种实时切换 + 物理隔离多工作区并行巡航与 Trusted-MX 快速审核通道' if zh else '8-language real-time UI switcher across Workbench/CRM/Welcome + parallel isolated workspaces & trusted-MX review fast-lane'}</td><td>⚠️ {'多团队或子品牌常需额外开通企业版席位' if zh else 'Multi-brand workspaces often gated behind enterprise tiers'}</td></tr>
                <tr><td><strong>{'年度授权成本核算' if zh else 'Annual Cost Math'}</strong></td><td>🔥 {'单机年卡 ¥1,280/年（$199）；5 席团队版 ¥2,980/年（$499，5 台电脑），一次性付款无自动扣费' if zh else 'Pro $199/yr (¥1,280); 5-Seat Team $499/yr (¥2,980 for 5 machines); one-time payment, no auto-renewal'}</td><td>❌ {'按人头按月循环扣费，团队扩编成本线性上涨' if zh else 'Recurring monthly per-seat fees that multiply with every rep'}</td></tr>
                <tr><td><strong>{'低门槛实测路径' if zh else 'Low-Friction Trial'}</strong></td><td>✅ {'新机免码试搜 3 次 + ¥39（$9）24 小时体验卡（48h 升年卡全额抵扣）' if zh else '3 free sandbox searches + $9 (¥39) 24-Hour Pass (100% credited within 48h)'}</td><td>⚠️ {'常见需先绑信用卡并开启自动续费' if zh else 'Often requires upfront card and auto-renewing trial'}</td></tr>
              </tbody>
            </table>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:16px">
            <a class="btn btn-primary btn-sm" href="{pfx}/activate?plan=trial">⚡ {'¥39 开通 24h 体验卡（48h 全额抵扣）→' if zh else 'Start 24-Hour Pass ($9, 48h Credit) →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/pricing">💳 {'查看专业年卡与 5 席团队版 →' if zh else 'Compare Pro & 5-Seat Team Plans →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/docs/export-crm-3-year-tco-local-vs-cloud">📊 {'查看 1-10 人团队 3 年 TCO 实算表 →' if zh else 'See 3-Year TCO Math (1-10 Reps) →'}</a>
          </div>
        </div>

        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.28);background:linear-gradient(135deg,rgba(16,185,129,0.06),rgba(37,99,235,0.04))">
          <span class="card-badge">{'🧰 发信前 1 秒体检 · 48 秒视频演示与合规路径' if zh else '🧰 1-SECOND PRE-SEND CHECK · 48S DEMO & VERIFIED PATHS'}</span>
          <h3 style="margin:8px 0 6px">{'先看 48 秒实机演示、用 1 秒开发信体检器查文案，再下载或开通授权' if zh else 'Watch the 48s Demo, Run the 1s Cold Email Checker, Then Download'}</h3>
          <p style="margin:0 0 12px;color:var(--muted);font-size:14px">{'发信前建议先用新上线的 1 秒开发信防垃圾箱与去 AI 味体检器排查文案风险，并核验企业邮 SPF / DKIM / DMARC 记录；想先看软件真实工作流，可点开 48 秒官方演示视频：' if zh else 'Before sending your first sequence, run your draft through our new 1-second Cold Email Spam-Risk & AI-Slop Checker, verify corporate SPF / DKIM / DMARC records, or preview the workflow in our 48-second official demo video:'}</p>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:10px">
            <a class="btn btn-primary btn-sm" href="{pfx}/tools#email-copy-checker">⚡ {'打开 1 秒开发信防垃圾箱与去 AI 味体检器 →' if zh else 'Run 1-Second Cold Email Spam-Risk &amp; AI-Slop Checker →'}</a>
            <a class="btn btn-secondary btn-sm" href="https://youtu.be/xgThXumO9Nk" target="_blank" rel="noopener">🎬 {'观看 48 秒官方产品演示 (YouTube) ↗' if zh else 'Watch 48s Official Demo Video (YouTube) ↗'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/tools">🧰 {'3 合 1 免费邮箱合规工具箱 →' if zh else '3-in-1 Free Email Compliance Toolbox →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/activate">🔐 {'在线购买与 BRM 机器码激活中心 →' if zh else 'License Checkout & BRM Activation →'}</a>
          </div>
          <p style="margin:0 0 8px;font-size:13.5px">{'场景方案与实战指南：' if zh else 'Flagship use cases &amp; guides: '}<a href="{pfx}/solutions">{'外贸行业与市场方案总览' if zh else 'Export Solutions Hub'}</a> · <a href="{pfx}/solutions/dach-b2b-distributor-outreach">{'德语区 DACH 经销商开发方案' if zh else 'DACH B2B Distributor Outreach'}</a> · <a href="{pfx}/solutions/uk-us-wholesale-buyer-discovery">{'英美批发商与进口商开发方案' if zh else 'UK &amp; US Wholesale Buyer Discovery'}</a> · <a href="{pfx}/solutions/middle-east-uae-saudi-b2b-buyer-discovery">{'中东阿联酋与沙特进口商开发方案' if zh else 'Middle East (UAE &amp; Saudi) Importer Research'}</a> · <a href="{pfx}/solutions/japan-korea-b2b-importer-research">{'日韩贸易商与进口商开发方案' if zh else 'Japan &amp; Korea B2B Importer Research'}</a> · <a href="{pfx}/solutions/latin-america-spanish-portuguese-buyer-discovery">{'拉美西语与葡语买家开发方案' if zh else 'Latin America Spanish &amp; Portuguese Buyers'}</a> · <a href="{pfx}/solutions/france-benelux-b2b-distributor-research">{'法国与比荷卢经销商开发方案' if zh else 'France &amp; Benelux B2B Distributors'}</a> · <a href="{pfx}/docs/gdpr-compliant-b2b-buyer-research-europe-guide">{'欧洲外贸 GDPR 合规开发指南' if zh else 'GDPR Compliant EU Buyer Research Guide'}</a> · <a href="{pfx}/integrations">{'企业邮箱与 MCP 集成中心' if zh else 'Mailbox &amp; MCP Integrations'}</a> · <a href="{pfx}/glossary">{'外贸送达率与本地 CRM 术语表' if zh else 'Deliverability &amp; Local CRM Glossary'}</a> · <a href="{pfx}/alternatives">{'竞品对比枢纽' if zh else 'Alternatives Hub'}</a>（<a href="{pfx}/alternatives/apollo">Apollo</a> / <a href="{pfx}/alternatives/hunter">Hunter</a> / <a href="{pfx}/alternatives/snov">Snov</a> / <a href="{pfx}/alternatives/lusha">Lusha</a> / <a href="{pfx}/alternatives/zoominfo">ZoomInfo</a> / <a href="{pfx}/alternatives/instantly">Instantly</a> / <a href="{pfx}/alternatives/smartlead">Smartlead</a> / <a href="{pfx}/alternatives/lemlist">Lemlist</a>）· <a href="{pfx}/tools/ramp-up-calculator">{'安全养号排期计算器' if zh else 'Safe Ramp-Up Calculator'}</a> · <a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'2026 开发信送达率与回复实测基准' if zh else '2026 Cold Email Deliverability Benchmark'}</a> · <a href="{pfx}/docs/export-crm-3-year-tco-local-vs-cloud">{'外贸 CRM 3 年总成本对比（本地 vs 云端）' if zh else 'Export CRM 3-Year TCO (Local vs Cloud)'}</a> · <a href="{pfx}/solutions/europe-b2b-importer-discovery">{'欧洲 6 国小语种进口商与批发商开发指南' if zh else 'Europe B2B Importer Discovery'}</a> · <a href="{pfx}/solutions/export-factory-local-crm">{'外贸工厂与工贸一体本地化 CRM 与多工作区方案' if zh else 'Local-First Export Factory CRM & Multi-Workspace Solution'}</a> · <a href="{pfx}/about">{'关于 BuyerNova' if zh else 'About BuyerNova'}</a></p>
          <p style="margin:0;font-size:13px;color:var(--muted)">{'免费插件与合规核验：' if zh else 'Free extension &amp; trust links: '}<a href="{pfx}/download">{'官方下载与系统安装指南 (macOS / Windows)' if zh else 'Official Download &amp; Install Guide'}</a> · <a href="{pfx}/security">{'本地优先数据与安全架构' if zh else 'Local-First Data &amp; Security'}</a> · <a href="https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">{'SEO &amp; GEO 一键体检 Chrome 插件 ↗' if zh else 'Free SEO &amp; GEO Chrome Extension ↗'}</a> · <a href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn" target="_blank" rel="noopener">{'Edge 商店插件 ↗' if zh else 'Edge Add-ons ↗'}</a> · <a href="{pfx}/open-source">{'GitHub 官方安装包与 SHA-256 校验' if zh else 'GitHub Installer Hub &amp; SHA-256'}</a> · <a href="{pfx}/changelog">{'v' + esc(dl['latestVersion']) + ' 更新日志' if zh else 'Changelog (v' + esc(dl['latestVersion']) + ')'}</a> · <a href="{pfx}/privacy">{'本地 SQLite 隐私政策' if zh else 'Local-First Privacy Policy'}</a></p>
        </div>
      </div>
    </section>
    {product_faq_html(zh)}"""

        radar_breadcrumb = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                {"@type": "ListItem", "position": 2, "name": "产品" if zh else "Products", "item": f"{site_url}{pfx}/products"},
                {"@type": "ListItem", "position": 3, "name": "BuyerNova 下载" if zh else "BuyerNova Desktop", "item": f"{site_url}{pfx}/products/buyer-radar"},
            ],
        }

        write_page(
            "/products/buyer-radar",
            zh,
            f"{'BuyerNova 下载：外贸买家研究与 CRM 桌面软件' if zh else 'BuyerNova Download: B2B Buyer Research & Export CRM'}",
            (
                "下载 BuyerNova（macOS / Windows）：24 国母语买家研究、跳过售后客服信箱、发信前 MX 核验与人工审核、WhatsApp 聊天归档和外贸 CRM。"
                if zh
                else "Download BuyerNova for macOS and Windows: 24-language buyer research, support-inbox filtering, pre-send MX checks, WhatsApp archiving and an export CRM."
            ),
            radar_body,
            [software_schema, radar_breadcrumb],
            active_nav="radar",
        )

        # 3. SOFTWARE MATRIX HUB: /products
        matrix_body = f"""
    <section class="section">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🧩 {'产品' if zh else 'PRODUCT'}</div>
          <h1>{'BuyerNova：外贸买家研究与 CRM 桌面软件' if zh else 'BuyerNova: B2B Buyer Research & Export CRM'}</h1>
          <p>{'BuyerNova 是我们专注打造的外贸买家研究与出口 CRM 桌面软件，支持 macOS 与 Windows。所有买家档案、报价单与跟进记录均保存在本机 SQLite 数据库，按电脑机器码授权，新机免码试搜 3 次，无按月按席位续费锁定。' if zh else 'BuyerNova is our flagship local-first B2B buyer research and export CRM desktop application for macOS and Windows. All buyer records, quotes, and outreach notes stay in your local SQLite database, licensed per machine with 3 free sandbox searches and no monthly seat lock-in.'}</p>
          <div style="margin-top:16px;display:flex;gap:10px;flex-wrap:wrap;justify-content:center">
            <a class="btn btn-primary btn-sm" href="{pfx}/download">⬇️ {'下载安装包与安装指南 (macOS / Win) →' if zh else 'Download &amp; Install Guide (macOS / Win) →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/security">🔒 {'查看本地优先数据与安全架构 →' if zh else 'Read Local-First Data &amp; Security →'}</a>
          </div>
        </div>
        <div class="bento-grid">{prod_cards}</div>
      </div>
    </section>
    {why_choose_roi_html(zh)}"""

        write_page(
            "/products",
            zh,
            f"{'软件产品：BuyerNova 与配套工具' if zh else 'Products: BuyerNova & Related Tools'} | {bname}",
            (
                f"{bname} 是一款外贸买家研究与 CRM 桌面软件，支持 macOS 与 Windows，提供 24 小时体验卡、专业年卡和 5 席团队版。"
                if zh
                else f"{bname} is B2B buyer research and export CRM desktop software for macOS and Windows, with a 24-hour pass, Pro annual and 5-seat team plans."
            ),
            matrix_body,
            [software_schema],
            active_nav="products",
        )

        # 3A-1. OFFICIAL DOWNLOAD & INSTALL HUB: /download (+ /zh/download)
        dl_mac_sha = dl.get("macosSha256", "")
        dl_win_sha = dl.get("windowsSha256", "")
        dl_ver = dl["latestVersion"]
        dl_date = dl.get("releaseDate", "2026-12-11")
        dl_release_tag_url = f"https://github.com/Alexanderhe1212/buyer-radar-releases/releases/tag/v{dl_ver}"
        dl_mac_cmd = "shasum -a 256 ~/Downloads/Buyer-Radar-macOS.dmg"
        dl_win_cmd = "Get-FileHash -Algorithm SHA256 \"$env:USERPROFILE\\Downloads\\Buyer-Radar-Windows-x64.zip\""
        dl_svg_caption = (
            f"BuyerNova v{dl_ver} 本地安装与 SHA-256 校验路径：从 GitHub Releases 下载官方包 → 核对 SHA256SUMS.txt → 本机首次放行并免码试搜 3 次。"
            if zh
            else f"BuyerNova v{dl_ver} verified desktop installation flow: download from GitHub Releases, verify SHA256SUMS.txt, allow first launch, and run 3 free sandbox searches."
        )
        dl_faqs = (
            [
                ("为什么 macOS 或 Windows 首次打开会提示未识别开发者？", "当前版本尚未购买 Apple Developer ID 公证与 Windows EV 代码签名，因此 macOS Gatekeeper 与 Windows Defender SmartScreen 会在首次运行时弹出常规提示。您可以先通过 GitHub Releases 官方 SHA256SUMS.txt 核对文件哈希值，再按本页步骤放行。"),
                ("下载安装后必须先付费才能测试吗？", "不需要。每台新电脑安装后均可直接免费试搜 3 次，无需注册账号或输入激活码。如需用自己的产品词跑满 24 小时并测试发信，再按需选择 24 小时体验卡或年卡。"),
                ("下载的安装包会把我的客户数据传到云端吗？", "不会。BuyerNova 桌面端把买家库与 CRM 数据保存在本机 SQLite 数据库中，邮箱凭证通过 macOS Keychain 或 Windows DPAPI 加密保存，不上传至任何云端 CRM 服务器。"),
            ]
            if zh
            else [
                ("Why do macOS Gatekeeper or Windows SmartScreen prompt on first launch?", "Current desktop releases are not yet signed with an Apple Developer ID notarization ticket or Windows EV certificate. Verify the downloaded file against the published GitHub Releases SHA256SUMS.txt digest, then use Open Anyway (macOS) or More info > Run anyway (Windows)."),
                ("Can I test BuyerNova after downloading without buying a license?", "Yes. Every new machine includes 3 free live sandbox searches with no account signup or license key required. You can upgrade to a 24-Hour Pass ($9) or annual license only after verifying buyer results on your own keywords."),
                ("Does the desktop installer upload my CRM contacts to a cloud server?", "No. BuyerNova stores buyer databases and CRM records locally in SQLite on your Mac or Windows drive and encrypts mailbox credentials via macOS Keychain or Windows DPAPI."),
            ]
        )
        dl_faq_html = "".join(
            f'<div class="card" style="margin-bottom:12px"><h3 style="margin:0 0 8px;font-size:17px">{esc(q)}</h3><p style="margin:0;color:var(--muted);font-size:14.5px">{esc(a)}</p></div>'
            for q, a in dl_faqs
        )
        download_body = f"""
    <!-- kb:BN-F-0001 BN-F-0007 BN-F-0008 BN-F-0009 BN-F-0010 BN-F-0013 BN-F-0014 BN-F-0015 BN-F-0017 BN-F-0019 BN-F-0021 -->
    <section class="hero" style="padding-bottom:24px" id="bnDownloadHub" data-zh="{'1' if zh else '0'}">
      <div class="container">
        <div class="eyebrow">⬇️ BuyerNova v{esc(dl_ver)} · {'官方安装包 · 更新于 ' + LASTMOD_TOKEN + ' · 维护者：Hugo He' if zh else 'Official Desktop Installers · Updated ' + LASTMOD_TOKEN + ' · Maintained by Hugo He'}</div>
        <h1>{'下载 BuyerNova v' + esc(dl_ver) + '（macOS 与 Windows 官方安装包）' if zh else 'Download BuyerNova v' + esc(dl_ver) + ' for macOS &amp; Windows'}</h1>
        <p class="hero-sub">{'获取 BuyerNova（本地优先 B2B 外贸买家研究与出口 CRM 桌面软件）最新官方安装包。本页自动识别您的操作系统，提供 GitHub Releases 直连下载、SHA-256 完整性校验值，以及 macOS Gatekeeper 与 Windows SmartScreen 首次放行步骤，新机安装后可免激活码直接免费试搜 3 次。' if zh else 'Get the latest official desktop installer for BuyerNova, a Local-First B2B Buyer Research &amp; Export CRM for macOS and Windows. This page detects your desktop OS automatically, links directly to GitHub Releases with published SHA-256 checksums, and walks through macOS Gatekeeper and Windows SmartScreen first-launch steps before your 3 free sandbox searches.'}</p>
        <p id="bnDetectedOs" style="font-size:14px;font-weight:600;color:var(--accent);margin:0 0 14px">{'支持 macOS 12+（Apple Silicon / Intel）与 Windows 10/11 (x64)' if zh else 'Available for macOS 12+ (Apple Silicon &amp; Intel) and Windows 10/11 (x64)'}</p>
        <div class="hero-ctas">
          <a id="bnDlMacBtn" class="btn btn-primary btn-lg" href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener">🍎 {'下载 macOS 安装包 (.dmg · 53.3 MB)' if zh else 'Download for macOS (.dmg, 53.3 MB)'}</a>
          <a id="bnDlWinBtn" class="btn btn-secondary btn-lg" href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener">🪟 {'下载 Windows x64 便携包 (.zip · 25.5 MB)' if zh else 'Download for Windows x64 (.zip, 25.5 MB)'}</a>
          <a class="btn btn-secondary btn-lg" href="{esc(dl['checksumsUrl'])}" target="_blank" rel="noopener">🔐 {'SHA256SUMS.txt ↗' if zh else 'SHA256SUMS.txt ↗'}</a>
        </div>
        <div class="hero-meta">
          <span>✓ {'新机免激活码试搜 3 次' if zh else '3 Free Sandbox Searches (No Key)'}</span>
          <span>✓ {'数据存本机 SQLite，零云端上传' if zh else 'Local SQLite Storage, Zero Cloud Upload'}</span>
          <span>✓ <a href="{pfx}/changelog" style="color:inherit;text-decoration:underline">{'查看 v' + esc(dl_ver) + ' 更新日志' if zh else 'Read v' + esc(dl_ver) + ' Changelog'}</a></span>
          <span>✓ <a href="{pfx}/security" style="color:inherit;text-decoration:underline">{'本地优先安全架构' if zh else 'Local-First Security Architecture'}</a></span>
        </div>
      </div>
    </section>

    <section class="section" style="padding:18px 0 10px">
      <div class="container">
        <div class="card" style="border:1.5px solid rgba(10,123,104,0.28);background:rgba(16,185,129,0.04);padding:20px">
          <span class="card-badge">{'⏱️ 零配置上手清单 · 前 3 分钟' if zh else '⏱️ ZERO-SETUP SANDBOX · FIRST 3 MINUTES'}</span>
          <h2 style="margin:8px 0 12px;font-size:21px;line-height:1.3">{'安装后前 3 分钟：零配置本地沙盒自检清单' if zh else 'First 3 Minutes After Install: Zero-Setup Sandbox Checklist'}</h2>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));gap:14px">
            <div style="padding:14px;border-radius:10px;background:var(--surface);border:1px solid var(--border)">
              <strong style="display:block;font-size:14.5px;margin-bottom:6px">{'1. 本地启动，免信用卡试搜 3 次' if zh else '1. Launch Offline: 3 Free Sandbox Searches'}</strong>
              <p style="margin:0;font-size:13.5px;color:var(--muted);line-height:1.6">{'打开本机桌面工作台，无需注册账号或绑定信用卡，直接用自己的产品词运行 3 次实时买家试搜，数据仅保存在本机 SQLite。' if zh else 'Open the desktop workbench on macOS or Windows and run 3 free live sandbox searches with your own product keywords, with no account signup or credit card required.'}</p>
            </div>
            <div style="padding:14px;border-radius:10px;background:var(--surface);border:1px solid var(--border)">
              <strong style="display:block;font-size:14.5px;margin-bottom:6px">{'2. 本地自检发信域名与收件 MX' if zh else '2. Check Domain SPF/DKIM/DMARC &amp; MX Locally'}</strong>
              <p style="margin:0;font-size:13.5px;color:var(--muted);line-height:1.6">{'发信前在本机核查企业邮的 SPF、DKIM、DMARC 记录与收件人 MX/SMTP 状态，确保按 30 封/天（每周 +10）保守升温起步。' if zh else 'Verify your corporate sending domain SPF, DKIM, and DMARC records plus recipient MX/SMTP status locally before queueing outreach at 30/day (+10/week).'}</p>
            </div>
            <div style="padding:14px;border-radius:10px;background:var(--surface);border:1px solid var(--border)">
              <strong style="display:block;font-size:14.5px;margin-bottom:6px">{'3. 核验买家表或开通 24h 体验卡' if zh else '3. Review Buyer Sheet or Unlock 24h Sprint Pass'}</strong>
              <p style="margin:0;font-size:13.5px;color:var(--muted);line-height:1.6">{'在本机 SQLite 检视干净买家档案；准备实测企业邮发信时，按需开通 24h 实战体验卡（¥39 / $9，含 25 封实测发信）或升年卡导出完整 CSV/Excel。' if zh else 'Inspect your verified buyer sheet locally in SQLite, then unlock the 24h Sprint Pass ($9 / ¥39, up to 25 live test emails) or Pro Annual ($199/yr) for full CSV/Excel export.'}</p>
            </div>
          </div>
          <p style="margin:14px 0 0;font-size:13.5px;color:var(--muted);line-height:1.6">{'想在安装前核验本地加密细节或对比透明年费？查看 ' if zh else 'Want to inspect local encryption details or transparent annual licensing first? Read '}<a href="{pfx}/security">{'本地优先安全架构（SQLite + Keychain/DPAPI）' if zh else 'Local-First Security Architecture (SQLite + Keychain/DPAPI)'}</a> {'与 ' if zh else 'and '}<a href="{pfx}/pricing">{'透明定价与 24h 体验卡方案（$9 / ¥39 起）' if zh else 'Transparent Pricing &amp; 24h Sprint Pass ($9 / ¥39)'}</a>。</p>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <h2>{'平台规格、系统要求与 SHA-256 校验表' if zh else 'System Requirements &amp; Package Verification Matrix'}</h2>
          <p>{'安装前可先核对文件体积与官方 ' if zh else 'Verify file size, OS requirements, and the published '}<a href="{esc(dl_release_tag_url)}" target="_blank" rel="noopener">GitHub Releases v{esc(dl_ver)}</a>{' 公布的 SHA-256 哈希值，确保安装包未经篡改。' if zh else ' SHA-256 digest before first launch.'}</p>
        </div>
        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'对比项' if zh else 'Attribute'}</th>
                <th><strong>macOS (Apple Silicon &amp; Intel)</strong></th>
                <th><strong>Windows 10 / 11 (x64)</strong></th>
              </tr>
            </thead>
            <tbody>
              <tr><td><strong>{'当前版本号与发布日' if zh else 'Latest Release'}</strong></td><td><a href="{esc(dl_release_tag_url)}" target="_blank" rel="noopener">v{esc(dl_ver)} ({esc(dl_date)})</a></td><td><a href="{esc(dl_release_tag_url)}" target="_blank" rel="noopener">v{esc(dl_ver)} ({esc(dl_date)})</a></td></tr>
              <tr><td><strong>{'官方文件名与体积' if zh else 'Package &amp; Size'}</strong></td><td><a href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener"><code>Buyer-Radar-macOS.dmg</code></a> (53.3 MB, <a href="{esc(dl_release_tag_url)}" target="_blank" rel="noopener">GitHub Release</a>)</td><td><a href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener"><code>Buyer-Radar-Windows-x64.zip</code></a> (25.5 MB, <a href="{esc(dl_release_tag_url)}" target="_blank" rel="noopener">GitHub Release</a>)</td></tr>
              <tr><td><strong>{'最低系统要求' if zh else 'OS Requirement'}</strong></td><td>{'macOS 12 Monterey 或更高版本（Apple Silicon 与 Intel）' if zh else 'macOS 12 Monterey or newer (Apple Silicon &amp; Intel)'}</td><td>{'Windows 10 / Windows 11 (x64)' if zh else 'Windows 10 or Windows 11 (x64)'}</td></tr>
              <tr><td><strong>{'运行环境与浏览器' if zh else 'Runtime &amp; UI'}</strong></td><td>{'原生 .app 打包，使用系统 /usr/bin/python3，在独立窗口中打开本地工作台' if zh else 'Native .app bundle using system /usr/bin/python3; opens local workbench window'}</td><td>{'内置独立运行环境（无需另装 Python），支持 Edge / Chrome 独立应用窗口' if zh else 'Bundled standalone runtime (no separate Python install needed); Edge/Chrome app window'}</td></tr>
              <tr><td><strong>{'本机数据目录' if zh else 'Local Data Path'}</strong></td><td><code>~/Library/Application Support/Buyer Radar</code></td><td><code>%LOCALAPPDATA%\\Buyer Radar</code></td></tr>
              <tr><td><strong>{'首次打开系统提示' if zh else 'First-Launch Prompt'}</strong></td><td>{'尚未做 Apple 公证：按 ' if zh else 'Not yet Apple-notarized: follow '}<a href="https://support.apple.com/guide/mac-help/open-a-mac-app-from-an-unknown-developer-mh40616/mac" target="_blank" rel="noopener">{'Apple Gatekeeper 官方指南' if zh else 'Apple Gatekeeper guide'}</a>{' 在「隐私与安全性」点「仍要打开」' if zh else ' via Privacy &amp; Security &gt; Open Anyway'}</td><td>{'未购 EV 签名：按 ' if zh else 'Unsigned build: follow '}<a href="https://learn.microsoft.com/en-us/windows/security/operating-system-security/virus-and-threat-protection/microsoft-defender-smartscreen/" target="_blank" rel="noopener">{'Microsoft SmartScreen 文档' if zh else 'Microsoft SmartScreen docs'}</a>{' 点「更多信息」→「仍要运行」' if zh else ' via More info &gt; Run anyway'}</td></tr>
              <tr><td><strong><a href="{esc(dl['checksumsUrl'])}" target="_blank" rel="noopener">SHA-256</a></strong></td><td><code style="word-break:break-all;font-size:12px">{esc(dl_mac_sha)}</code></td><td><code style="word-break:break-all;font-size:12px">{esc(dl_win_sha)}</code></td></tr>
            </tbody>
          </table>
        </div>

        <figure style="margin:24px 0 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 840 130" width="100%" height="auto" role="img" aria-label="{esc(dl_svg_caption)}">
            <rect x="10" y="20" width="185" height="90" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="102" y="54" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">1. GitHub Releases</text>
            <text x="102" y="78" text-anchor="middle" font-size="11.5" fill="#475569">macOS .dmg / Win .zip</text>
            <line x1="195" y1="65" x2="225" y2="65" stroke="#0a7b68" stroke-width="2"/>
            <rect x="225" y="20" width="185" height="90" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="317" y="54" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">2. Verify SHA-256</text>
            <text x="317" y="78" text-anchor="middle" font-size="11.5" fill="#475569">Match SHA256SUMS.txt</text>
            <line x1="410" y1="65" x2="440" y2="65" stroke="#2563eb" stroke-width="2"/>
            <rect x="440" y="20" width="185" height="90" rx="10" fill="#fefce8" stroke="#ca8a04" stroke-width="1.5"/>
            <text x="532" y="54" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">3. OS First Launch</text>
            <text x="532" y="78" text-anchor="middle" font-size="11.5" fill="#475569">Gatekeeper / SmartScreen</text>
            <line x1="625" y1="65" x2="655" y2="65" stroke="#ca8a04" stroke-width="2"/>
            <rect x="655" y="20" width="175" height="90" rx="10" fill="#f8fafc" stroke="#0f172a" stroke-width="1.5"/>
            <text x="742" y="54" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">4. Local Workbench</text>
            <text x="742" y="78" text-anchor="middle" font-size="11.5" fill="#475569">3 Free Searches + SQLite</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{esc(dl_svg_caption)}</figcaption>
        </figure>
      </div>
    </section>

    <section class="section" style="padding-top:0">
      <div class="container">
        <div class="section-head">
          <h2>{'分步安装与首次放行指南（macOS 与 Windows）' if zh else 'Step-by-Step Install &amp; First-Launch Guide'}</h2>
          <p>{'当前版本尚未购买 Apple Developer ID 公证与 Windows EV 代码签名，因此首次打开时系统会显示未识别开发者提示。按下方步骤核对 SHA-256 后即可安全放行。' if zh else 'Current desktop builds are not yet signed with an Apple Developer ID notarization ticket or Windows EV certificate, so your OS displays a standard first-launch check. Verify the SHA-256 checksum and follow the steps below.'}</p>
        </div>
        <div class="bento-grid" style="grid-template-columns:repeat(auto-fit,minmax(300px,1fr))">
          <div class="card" id="bnOsCardMac">
            <span class="card-badge">🍎 MACOS 12+ · GATEKEEPER</span>
            <h3>{'macOS 安装与「仍要打开」放行步骤' if zh else 'macOS Install &amp; Gatekeeper "Open Anyway"'}</h3>
            <ol style="padding-left:20px;line-height:1.75;font-size:14.5px">
              <li>{'下载 ' if zh else 'Download '}<code>Buyer-Radar-macOS.dmg</code>{' 并双击挂载镜像，将 Buyer Radar 图标拖入 ' if zh else ', open the disk image, and drag Buyer Radar into '}<code>Applications</code>{' 文件夹。' if zh else '.'}</li>
              <li>{'首次在「应用程序」中打开时，如果 macOS 提示“无法验证开发者”或“已阻止使用”，请先点击「完成」或「好」。' if zh else 'On first launch, if macOS Gatekeeper reports an unverified developer, close the alert dialog.'}</li>
              <li>{'打开「系统设置」→「隐私与安全性」，向下滚动到「安全性」区域，找到关于 Buyer Radar 的拦截记录，点击「仍要打开（Open Anyway）」并输入本机开机密码确认。' if zh else 'Open System Settings &gt; Privacy &amp; Security, scroll to Security, locate the blocked Buyer Radar notice, click "Open Anyway", and confirm with your Mac password or Touch ID.'}</li>
              <li>{'也可在访达中按住 Control 键右键点击应用程序图标 → 选择「打开」→ 再次确认「打开」。此后每次启动无需重复放行。' if zh else 'Alternatively, Control-click the app in Finder, choose Open, and confirm Open. Subsequent launches will not prompt again.'}</li>
            </ol>
            <p style="font-size:13px;color:var(--muted);margin:12px 0 6px">{'可选：在终端核对 SHA-256 摘要：' if zh else 'Optional: verify the SHA-256 digest in Terminal:'}</p>
            <pre style="margin:0 0 10px;padding:10px;border-radius:8px;background:rgba(15,23,42,0.06);overflow-x:auto;font-size:12px"><code>{esc(dl_mac_cmd)}</code></pre>
            <button type="button" class="btn btn-secondary btn-sm" data-copy-cmd="{esc(dl_mac_cmd)}">{'复制 macOS 校验命令' if zh else 'Copy macOS Checksum Command'}</button>
          </div>
          <div class="card" id="bnOsCardWin">
            <span class="card-badge">🪟 WINDOWS 10/11 X64 · SMARTSCREEN</span>
            <h3>{'Windows 解压与 SmartScreen 放行步骤' if zh else 'Windows Extract &amp; SmartScreen "Run Anyway"'}</h3>
            <ol style="padding-left:20px;line-height:1.75;font-size:14.5px">
              <li>{'下载 ' if zh else 'Download '}<code>Buyer-Radar-Windows-x64.zip</code>{'，右键选择「全部解压缩」到一个可写目录（例如 ' if zh else ', right-click and choose Extract All to a writable folder such as '}<code>D:\\BuyerNova</code>{'，不要直接在压缩包预览里双击运行）。' if zh else ' (do not launch directly from inside the zip preview).'}</li>
              <li>{'进入解压后的文件夹，双击运行主程序启动桌面工作台。' if zh else 'Open the extracted folder and launch the main Buyer Radar executable.'}</li>
              <li>{'如果弹出蓝色「Windows 已保护你的电脑（Microsoft Defender SmartScreen）」窗口，点击文字链接「更多信息（More info）」。' if zh else 'If Windows Defender SmartScreen displays "Windows protected your PC", click "More info".'}</li>
              <li>{'点击下方出现的「仍要运行（Run anyway）」按钮即可正常进入软件；之后同版本启动不再拦截。' if zh else 'Click "Run anyway" to start the local workbench. Future launches of the same build will open directly.'}</li>
            </ol>
            <p style="font-size:13px;color:var(--muted);margin:12px 0 6px">{'可选：在 PowerShell 核对 SHA-256 摘要：' if zh else 'Optional: verify the SHA-256 digest in PowerShell:'}</p>
            <pre style="margin:0 0 10px;padding:10px;border-radius:8px;background:rgba(15,23,42,0.06);overflow-x:auto;font-size:12px"><code>{esc(dl_win_cmd)}</code></pre>
            <button type="button" class="btn btn-secondary btn-sm" data-copy-cmd="{esc(dl_win_cmd)}">{'复制 Windows 校验命令' if zh else 'Copy Windows Checksum Command'}</button>
          </div>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:0">
      <div class="container">
        <div class="section-head">
          <h2>{'下载与安装常见问题 (FAQ)' if zh else 'Download &amp; Installation FAQ'}</h2>
        </div>
        {dl_faq_html}
        <div class="card" style="margin-top:20px">
          <span class="card-badge">{'🚀 安装完成后的下一步' if zh else '🚀 NEXT STEPS AFTER INSTALL'}</span>
          <h2 style="margin:8px 0 10px;font-size:22px">{'免码试搜 3 次、绑定企业邮与离线授权激活' if zh else 'Run 3 Free Sandbox Searches, Connect Your Mailbox, or Activate'}</h2>
          <p style="margin:0 0 14px;color:var(--muted);font-size:14.5px">{'安装打开后，无需注册账号或输入激活码即可先用自己的产品词免费试搜 3 次。确认买家质量后，可按需阅读激活与邮箱配置教程，或核查本机数据安全架构。' if zh else 'Once installed, run 3 live sandbox searches with your own product keywords without an account or key. When you are ready to connect your corporate SMTP/IMAP mailbox or activate a plan, follow the links below.'}</p>
          <div style="display:flex;gap:10px;flex-wrap:wrap">
            <a class="btn btn-primary btn-sm" href="{pfx}/docs/quickstart-installation-and-machine-code-activation">{'📖 安装激活与 7 大企业邮配置教程 →' if zh else '📖 Activation &amp; 7-Mailbox Setup Guide →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/activate">{'🔑 机器码激活与 24h 体验卡 ($9 / ¥39) →' if zh else '🔑 Activate License or 24h Pass ($9) →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/security">{'🔒 本地优先数据与安全架构 →' if zh else '🔒 Local-First Data &amp; Security →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/changelog">{'📋 v' + esc(dl_ver) + ' 完整更新日志 →' if zh else '📋 v' + esc(dl_ver) + ' Release Changelog →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/pricing">{'💳 对比授权方案 ($9 / $199 / $499) →' if zh else '💳 Compare Plans ($9 / $199 / $499) →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/products/buyer-radar">{'🧩 查看完整功能介绍 →' if zh else '🧩 Explore Full Feature Overview →'}</a>
          </div>
          <p style="margin:14px 0 0;font-size:12.5px;color:var(--muted)">{'作者与维护：Hugo He · 更新日期：' + LASTMOD_TOKEN if zh else 'Author: Hugo He · Updated ' + LASTMOD_TOKEN}</p>
        </div>
      </div>
    </section>"""

        download_software_schema = {
            **software_schema,
            "downloadUrl": dl["macosDmgUrl"],
            "installUrl": f"{site_url}{pfx}/download",
            "releaseNotes": f"{site_url}{pfx}/changelog",
            "datePublished": dl_date,
        }
        download_faq_schema = {
            "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in dl_faqs],
        }
        download_breadcrumb = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                {"@type": "ListItem", "position": 2, "name": "下载与安装" if zh else "Download", "item": f"{site_url}{pfx}/download"},
            ],
        }
        write_page(
            "/download",
            zh,
            f"{'下载 BuyerNova v' + dl_ver + '（macOS / Win）' if zh else 'Download BuyerNova v' + dl_ver + ' for macOS & Windows'} | {bname}",
            (
                f"下载 BuyerNova v{dl_ver} 官方 macOS (.dmg) 与 Windows x64 (.zip) 安装包，含 SHA-256 校验值、系统要求及 Gatekeeper / SmartScreen 首次放行步骤。"
                if zh
                else f"Download BuyerNova v{dl_ver} for macOS (.dmg) and Windows x64 (.zip) with SHA-256 checksums, system requirements, and Gatekeeper/SmartScreen steps."
            ),
            download_body,
            [download_software_schema, download_faq_schema, download_breadcrumb],
            active_nav="download",
        )

        # 3A-2. LOCAL-FIRST DATA & SECURITY PAGE: /security (+ /zh/security)
        sec_svg_caption = (
            "BuyerNova 本地优先安全边界：CRM 数据库、附件保险库与邮箱凭证仅留在您的电脑（127.0.0.1），仅向您自己的邮件服务商发信及只读检查 GitHub Releases 版本。"
            if zh
            else "BuyerNova local-first security boundary: SQLite CRM, attachment vault, and OS credential vault stay on your machine (127.0.0.1); outbound traffic connects only to your own mail provider and read-only GitHub Releases."
        )
        sec_faqs = (
            [
                ("BuyerNova 会把我的海外客户名单或报价单上传到云服务器吗？", "不会。所有买家库与 CRM 档案保存在您本机的 buyers.sqlite 与 crm.sqlite（SQLite WAL 模式）中，附件存入本机 crm_vault 目录。工作台服务仅监听 127.0.0.1 回环地址，不向云端 CRM 上传客户记录。"),
                ("我的企业邮箱授权码和 Gmail OAuth 令牌是如何保存的？", "在 macOS 上通过原生 Keychain Services（SecItemAdd / SecItemCopyMatching）存入系统钥匙串；在 Windows 上通过微软 DPAPI（CryptProtectData）绑定当前 Windows 用户加密后保存在本机 vault_store.json 中。"),
                ("软件自动检查更新时会上传本地数据吗？", "不会。客户端更新检查只向公开仓库 Alexanderhe1212/buyer-radar-releases 发起只读请求以比对最新版本号，不发送任何 CRM 数据；每次发布附带 SHA256SUMS.txt，Windows 更新器在解压前会校验 SHA-256。"),
            ]
            if zh
            else [
                ("Does BuyerNova upload my buyer lists or quote attachments to a cloud server?", "No. All buyer research and CRM records live in local SQLite WAL databases (buyers.sqlite and crm.sqlite) on your own disk, with attachments in a local SHA-256 content-addressed vault. The local workbench server binds strictly to 127.0.0.1."),
                ("How are corporate SMTP/IMAP passwords and Gmail OAuth tokens stored?", "On macOS, credentials are saved in the native macOS Keychain via Keychain Services (SecItemAdd/SecItemCopyMatching). On Windows, credentials are encrypted with Microsoft DPAPI (CryptProtectData) bound to the local Windows user account."),
                ("Does the update checker transmit any CRM data?", "No. Customer installs perform a read-only check against the public GitHub repository Alexanderhe1212/buyer-radar-releases to compare release tags. Every release ships SHA256SUMS.txt, and the Windows staged updater verifies the SHA-256 digest before extracting."),
            ]
        )
        sec_faq_html = "".join(
            f'<div class="card" style="margin-bottom:12px"><h3 style="margin:0 0 8px;font-size:17px">{esc(q)}</h3><p style="margin:0;color:var(--muted);font-size:14.5px">{esc(a)}</p></div>'
            for q, a in sec_faqs
        )
        security_body = f"""
    <!-- kb:BN-F-0001 BN-F-0007 BN-F-0010 BN-F-0012 BN-F-0013 BN-F-0028 BN-F-0032 BN-F-0040 BN-F-0041 BN-F-0048 BN-F-0056 -->
    <section class="hero" style="padding-bottom:24px">
      <div class="container">
        <div class="eyebrow">🔒 {'本地优先数据与安全架构 · 更新于 ' + LASTMOD_TOKEN + ' · 维护者：Hugo He' if zh else 'LOCAL-FIRST DATA &amp; SECURITY · Updated ' + LASTMOD_TOKEN + ' · Maintained by Hugo He'}</div>
        <h1>{'本地优先数据与安全架构：客户档案与邮箱凭证留在您的电脑' if zh else 'Local-First Data &amp; Security Architecture'}</h1>
        <p class="hero-sub">{'BuyerNova 是一款本地优先（Local-First）B2B 买家研究与出口 CRM 桌面软件。本页仅记录软件当前版本在本地 SQLite 存储、系统钥匙串与 DPAPI 凭证加密、自有邮箱发信保护、离线 ECDSA 授权与更新校验中真实实现的技术机制，不做任何未经代码验证的承诺。' if zh else 'BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM desktop application for macOS and Windows. Every mechanism on this page is verified directly against the shipped desktop codebase: local SQLite WAL storage with zero cloud CRM uploads, OS-native credential vaults, direct user-owned SMTP/IMAP sending with conservative warm-up and hard-bounce protection, and offline ECDSA license verification.'}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary" href="{pfx}/download">⬇️ {'下载官方安装包（含 SHA-256 校验）→' if zh else 'Download Official Installer (SHA-256) →'}</a>
          <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'查看一次性授权方案 →' if zh else 'View One-Time License Plans →'}</a>
          <a class="btn btn-secondary" href="{pfx}/privacy">📄 {'阅读隐私政策 →' if zh else 'Read Privacy Policy →'}</a>
        </div>
      </div>
    </section>

    <section class="section" style="padding-bottom:12px">
      <div class="container">
        <div class="card" style="border:1px solid rgba(10,123,104,0.28);background:linear-gradient(135deg,rgba(16,185,129,0.06),rgba(37,99,235,0.03))">
          <span class="card-badge">⚡ {'3 秒本地隐私核验 · 无云端黑盒' if zh else '3-SECOND LOCAL-FIRST PRIVACY VERIFICATION'}</span>
          <h2 style="margin:10px 0 8px;font-size:clamp(20px,2.6vw,26px)">{'BuyerNova 本机架构 vs 传统云端 SaaS CRM：数据究竟留在哪？' if zh else 'BuyerNova Local Desktop vs. Cloud SaaS CRMs: Where Does Your Data Live?'}</h2>
          <p style="margin:0 0 16px;color:var(--muted);font-size:14.5px">{'不依赖虚构合规徽章，仅对照当前安装包真实代码路径：本机 SQLite WAL 数据库 + 系统级 Keychain / DPAPI 加密，三秒看清客户名单与企业邮凭证的物理边界。' if zh else 'No fabricated compliance badges. Compare the exact code-level storage and network boundaries shipped in BuyerNova against standard multi-tenant cloud SaaS CRMs in 3 seconds.'}<!-- kb:BN-F-0012 BN-F-0028 BN-F-0040 BN-F-0048 BN-F-0138 BN-F-0140 --></p>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:14px">
            <div style="padding:16px;border-radius:12px;background:var(--surface);border:1.5px solid rgba(10,123,104,0.4)">
              <div style="font-size:12px;font-weight:700;letter-spacing:.04em;color:#0a7b68;margin-bottom:8px">✅ {'BUYERNOVA 桌面端（本机优先）' if zh else 'BUYERNOVA DESKTOP (LOCAL-FIRST)'}</div>
              <ul style="margin:0;padding-left:18px;font-size:13.5px;line-height:1.68">
                <li><strong>{'客户与报价数据：' if zh else 'Buyer &amp; Quote Data:'}</strong> {'全部写入本机 <code>crm.sqlite</code>（WAL 模式）与 <code>buyers.sqlite</code>，零云端上传，自带 30 日 + 12 月本地快照。' if zh else 'Stored in local <code>crm.sqlite</code> (WAL mode) and <code>buyers.sqlite</code> on your disk; zero cloud CRM upload, with 30 daily + 12 monthly backups.'}</li>
                <li><strong>{'企业邮授权凭证：' if zh else 'Mailbox Credentials:'}</strong> {'由 macOS Keychain（<code>SecItemAdd</code>）或 Windows DPAPI（<code>CryptProtectData</code>）绑定本机用户加密保存。' if zh else 'Encrypted via macOS Keychain (<code>SecItemAdd</code>) or Windows DPAPI (<code>CryptProtectData</code>) tied to your OS user.'}</li>
                <li><strong>{'发信与网络边界：' if zh else 'Network &amp; Sending:'}</strong> {'工作台仅监听 <code>127.0.0.1</code> 回环地址；邮件直连自有 SMTP/IMAP，执行 30 封/天（+10/周）与 5% 硬退信熔断。' if zh else 'Workbench binds strictly to <code>127.0.0.1</code> loopback; sends directly via your own SMTP/IMAP with 30/day (+10/week) ramp and 5% hard-bounce pause.'}</li>
                <li><strong>{'授权与离线主权：' if zh else 'Offline License Check:'}</strong> {'离线 NIST P-256 ECDSA（<code>BRK1</code>）公钥验签；无强制联网心跳，随时可导出全部 CSV/Excel。' if zh else '100% offline NIST P-256 ECDSA (<code>BRK1</code>) verification; no runtime phone-home and full local CSV/Excel export anytime.'}</li>
              </ul>
            </div>
            <div style="padding:16px;border-radius:12px;background:var(--surface);border:1px solid var(--border)">
              <div style="font-size:12px;font-weight:700;letter-spacing:.04em;color:var(--muted);margin-bottom:8px">☁️ {'传统云端外贸 SaaS（共享服务器）' if zh else 'CLOUD SAAS CRMS (SHARED SERVERS)'}</div>
              <ul style="margin:0;padding-left:18px;font-size:13.5px;line-height:1.68;color:var(--muted)">
                <li><strong>{'客户与报价数据：' if zh else 'Buyer &amp; Quote Data:'}</strong> {'上传至厂商多租户云服务器托管；一旦停付月费或缩减席位，历史档案访问与导出受限。' if zh else 'Uploaded to multi-tenant vendor cloud servers; workspace access and exports depend on ongoing per-seat renewals.'}</li>
                <li><strong>{'企业邮授权凭证：' if zh else 'Mailbox Credentials:'}</strong> {'OAuth 令牌或 SMTP 授权码需托管至第三方云端发信节点以便后台轮询发送。' if zh else 'OAuth tokens or SMTP app passwords are stored on vendor cloud infrastructure to power hosted sending queues.'}</li>
                <li><strong>{'发信与网络边界：' if zh else 'Network &amp; Sending:'}</strong> {'需将客户表与邮件往来同步至外部 Web 控制台，依赖第三方云端发信中继或共享预热网络。' if zh else 'Contact lists and reply threads sync to external web consoles and often rely on shared cloud relay or warm-up pools.'}</li>
                <li><strong>{'授权与离线主权：' if zh else 'Account Dependency:'}</strong> {'必须登录云端账号并持续校验订阅状态；无本地离线数据库副本。' if zh else 'Requires continuous cloud login and active seat billing with no local-first SQLite file ownership.'}</li>
              </ul>
            </div>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:16px;align-items:center">
            <a class="btn btn-primary btn-sm" href="{pfx}/download">⬇️ {'免费下载本机实测（免码试搜 3 次）→' if zh else 'Download &amp; Verify Locally (3 Free Searches) →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/pricing">💳 {'查看 $199/年 一次性透明授权 →' if zh else 'View Flat $199/yr Licensing →'}</a>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <h2>{'核心安全组件、存储位置与网络边界总览' if zh else 'Security Components, Storage Paths &amp; Network Boundaries'}</h2>
          <p>{'每一项数据存放在哪里、是否离开本机、以及遵循哪些底层标准（' if zh else 'Where each class of data lives, whether it leaves your machine, and the underlying OS standards ('}<a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener">SQLite WAL</a>, <a href="https://developer.apple.com/documentation/security/keychain_services" target="_blank" rel="noopener">Apple Keychain Services</a>, <a href="https://learn.microsoft.com/en-us/windows/win32/api/dpapi/" target="_blank" rel="noopener">Windows DPAPI</a>{')，下表逐项列出。' if zh else ') implemented in the client.'}</p>
        </div>
        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'模块' if zh else 'Component'}</th>
                <th>{'本机存储位置' if zh else 'Local Storage Location'}</th>
                <th>{'网络边界（是否上传云端）' if zh else 'Network Boundary'}</th>
                <th>{'实际保护与校验机制' if zh else 'Implemented Mechanism'}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>{'买家库与 CRM 数据库' if zh else 'CRM &amp; Buyer Databases'}</strong></td>
                <td><code>crm.sqlite</code> (<a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener">WAL</a>) + <code>buyers.sqlite</code><br><span style="font-size:12.5px;color:var(--muted)">macOS: <code>~/Library/Application Support/Buyer Radar</code><br>Windows: <code>%LOCALAPPDATA%\\Buyer Radar</code></span></td>
                <td>{'仅存本机硬盘，零云端 CRM 服务器上传' if zh else 'Local disk only; zero upload to any BuyerNova CRM cloud'}</td>
                <td>{'独立工作区 SQLite（WAL 模式）、每笔修改写入 audit_log、软删除保护 + SQLite 在线备份 API 每日自动本地快照' if zh else 'Per-workspace SQLite WAL, edit audit_log, soft deletes, and daily local snapshots via SQLite online backup API'}</td>
              </tr>
              <tr>
                <td><strong>{'客户附件保险库' if zh else 'Attachment File Vault'}</strong></td>
                <td><code>crm_vault/objects/&lt;sha[:2]&gt;/&lt;sha256&gt;</code></td>
                <td>{'仅存本机，绝不上传第三方对象存储' if zh else 'Local disk only; never uploaded to cloud buckets'}</td>
                <td>{'内容寻址只读副本 + SHA-256 完整性核验；代码硬拦截 .ssh / .gnupg / .aws / .pem / .key / .kdbx / Keychains 敏感路径' if zh else 'Content-addressed read-only copies with SHA-256 verification; explicit deny-list blocking .ssh, .gnupg, .aws, .pem, .key, .kdbx, and Keychains'}</td>
              </tr>
              <tr>
                <td><strong>{'桌面工作台本地服务' if zh else 'Local Workbench Server'}</strong></td>
                <td>{'内存进程（仅监听 127.0.0.1 回环地址）' if zh else 'In-memory process bound strictly to 127.0.0.1'}</td>
                <td>{'不对外网或局域网暴露监听端口' if zh else 'Never binds to LAN or public network interfaces'}</td>
                <td>{'每次启动生成随机 URL 会话令牌 + 校验 HTTP Origin 头仅允许 127.0.0.1 / localhost' if zh else 'Per-session random URL token plus HTTP Origin header enforcement restricted to 127.0.0.1 and localhost'}</td>
              </tr>
              <tr>
                <td><strong>{'邮箱 OAuth 与授权码' if zh else 'Mailbox Credentials'}</strong></td>
                <td>{'macOS 系统钥匙串 / Windows DPAPI vault_store.json' if zh else 'macOS Keychain / Windows DPAPI vault_store.json'}</td>
                <td>{'仅从本机直连您自己的 SMTP/IMAP 服务商' if zh else 'Sent directly from your computer to your own SMTP/IMAP host'}</td>
                <td>{'macOS 调用原生 ' if zh else 'macOS '}<a href="https://developer.apple.com/documentation/security/keychain_services" target="_blank" rel="noopener">Keychain Services</a>{' (SecItemAdd)；Windows 调用 ' if zh else ' (SecItemAdd/SecItemCopyMatching); Windows '}<a href="https://learn.microsoft.com/en-us/windows/win32/api/dpapi/" target="_blank" rel="noopener">DPAPI</a>{' (CryptProtectData) 绑定当前 Windows 用户加密' if zh else ' (CryptProtectData) bound to the local OS user'}</td>
              </tr>
              <tr>
                <td><strong>{'外发节流与退信熔断' if zh else 'Send Pacing &amp; Bounce Guard'}</strong></td>
                <td>{'本机 SQLite 策略表与退信日志（bounce_log）' if zh else 'Local SQLite pacing and bounce_log tables'}</td>
                <td>{'直连用户自有企业邮，不使用共享云端发信池' if zh else 'Direct to your own mailbox provider; no shared SaaS sending pool'}</td>
                <td>{'默认 30 封/天起、每周 +10、上限 150/天（18-30 秒随机间隔）；发信前查 SPF/DMARC 与 MX；7 天首封硬退信率超阈值（默认 3% 进恢复模式，2 倍超限或 5% 批量熔断自动暂停）' if zh else 'Default 30/day (+10/week, 150/day cap) with 18-30s random gaps; pre-send SPF/DMARC and MX checks; 7-day hard-bounce protection (3% default recovery limit, auto-pause above 2x limit and 5% bulk safeguard)'}</td>
              </tr>
              <tr>
                <td><strong>{'机器码与离线授权' if zh else 'Offline License Check'}</strong></td>
                <td>{'本机授权文件 + 硬件哈希机器码 (BRM)' if zh else 'Local license file + SHA-256 hardware ID (BRM)'}</td>
                <td>{'日常运行与验证完全离线，无需联网心跳' if zh else 'Verified 100% offline locally; no runtime phone-home required'}</td>
                <td>{'纯 Python NIST P-256 ECDSA-SHA256 公钥验签（BRK1 签名格式），客户端不含私钥' if zh else 'Pure-Python NIST P-256 ECDSA-SHA256 verification of BRK1 keys; private signing key never ships in client builds'}</td>
              </tr>
              <tr>
                <td><strong>{'版本检查与安装包更新' if zh else 'Update Checks'}</strong></td>
                <td><a href="{esc(brand['buyerRadarRepoUrl'])}" target="_blank" rel="noopener">Alexanderhe1212/buyer-radar-releases</a></td>
                <td>{'只读查询最新 release 标签，不回传任何 CRM 数据' if zh else 'Read-only check for latest release tag; zero CRM telemetry sent'}</td>
                <td>{'每次发布附带 ' if zh else 'Every release publishes '}<a href="{esc(dl['checksumsUrl'])}" target="_blank" rel="noopener">SHA256SUMS.txt</a>{'；Windows 分阶段更新器在解压前强制核验下载包 SHA-256 摘要' if zh else '; Windows staged updater verifies the archive SHA-256 digest before extraction'}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <figure style="margin:24px 0 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 840 150" width="100%" height="auto" role="img" aria-label="{esc(sec_svg_caption)}">
            <rect x="12" y="14" width="520" height="122" rx="12" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="28" y="38" font-size="12.5" font-weight="700" fill="#0a7b68">YOUR COMPUTER (127.0.0.1 LOOPBACK ONLY · ZERO CLOUD CRM)</text>
            <rect x="28" y="52" width="150" height="68" rx="8" fill="#ffffff" stroke="#cbd5e1"/>
            <text x="103" y="80" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">SQLite WAL + Vault</text>
            <text x="103" y="100" text-anchor="middle" font-size="11" fill="#475569">crm.sqlite &amp; SHA-256</text>
            <rect x="194" y="52" width="156" height="68" rx="8" fill="#ffffff" stroke="#cbd5e1"/>
            <text x="272" y="80" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">OS Credential Vault</text>
            <text x="272" y="100" text-anchor="middle" font-size="11" fill="#475569">Keychain / Win DPAPI</text>
            <rect x="366" y="52" width="150" height="68" rx="8" fill="#ffffff" stroke="#cbd5e1"/>
            <text x="441" y="80" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">ECDSA P-256 Guard</text>
            <text x="441" y="100" text-anchor="middle" font-size="11" fill="#475569">Offline BRK1 Verify</text>
            <line x1="532" y1="56" x2="578" y2="56" stroke="#2563eb" stroke-width="2"/>
            <line x1="532" y1="104" x2="578" y2="104" stroke="#64748b" stroke-width="2" stroke-dasharray="4 3"/>
            <rect x="578" y="24" width="248" height="48" rx="8" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="702" y="45" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">Your Own SMTP / IMAP Host</text>
            <text x="702" y="61" text-anchor="middle" font-size="10.5" fill="#475569">Direct TLS · 30/day (+10/wk) Pacing</text>
            <rect x="578" y="84" width="248" height="48" rx="8" fill="#f8fafc" stroke="#64748b" stroke-width="1.5"/>
            <text x="702" y="105" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">GitHub Releases (Read-Only)</text>
            <text x="702" y="121" text-anchor="middle" font-size="10.5" fill="#475569">Tag Check + SHA256SUMS.txt</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{esc(sec_svg_caption)}</figcaption>
        </figure>
      </div>
    </section>

    <section class="section" style="padding-top:0">
      <div class="container">
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">01 · LOCAL SQLITE</span>
            <h3>{'零云端上传的本机 SQLite 资产库' if zh else 'Zero Cloud Upload: Your Disk, Your SQLite'}</h3>
            <p>{'您的海外买家清单、跟进记录、报价单附件和 WhatsApp 存档全部写入本机独立工作区的 SQLite 数据库（WAL 模式）。即使离线或停止续费，您依然完全拥有本地数据库与 CSV/Excel 导出文件。' if zh else 'Buyer records, outreach logs, quote attachments, and archived chats stay inside per-workspace SQLite WAL databases on your own hard drive. Even offline, your CRM data remains readable and exportable.'}</p>
          </div>
          <div class="card">
            <span class="card-badge">02 · OS VAULT</span>
            <h3>{'操作系统级凭证保护（Keychain / DPAPI）' if zh else 'OS-Native Credential Vaults (Keychain &amp; DPAPI)'}</h3>
            <p>{'绑定腾讯企业邮、阿里企业邮、Gmail、Outlook 或其他 IMAP/SMTP 账号时，授权码与 OAuth 令牌交给 macOS 钥匙串或 Windows DPAPI 加密保存，不以明文存入配置表，也不上传至 BuyerNova 服务器。' if zh else 'When you connect Gmail OAuth or corporate SMTP/IMAP app passwords, credentials are stored via macOS Keychain or encrypted with Windows DPAPI tied to your local OS account, never uploaded to BuyerNova.'}</p>
          </div>
          <div class="card">
            <span class="card-badge">03 · DOMAIN SAFETY</span>
            <h3>{'自有邮箱直发与保守阶梯护域' if zh else 'Direct Mailbox Sending &amp; Reputation Guardrails'}</h3>
            <p>{'外发邮件直接走贵司自己的企业邮箱，不经过第三方共享发信池。内置 30 封/天（每周 +10）保守预热、18-30 秒随机间隔、发信前 SPF/DMARC 与 MX 核验、硬退信自动保护，以及 12 语种退订/回复自动停发机制。' if zh else 'Outreach goes directly through your own corporate mailbox rather than a shared SaaS pool. Built-in defaults enforce 30/day (+10/week) warm-up, 18-30s random spacing, pre-send SPF/DMARC and MX checks, hard-bounce auto-pause, and automatic stop on replies or opt-outs in 12 languages.'}</p>
          </div>
        </div>

        <div class="section-head" style="margin-top:32px">
          <h2>{'本地数据与安全常见问题 (FAQ)' if zh else 'Local-First Security FAQ'}</h2>
        </div>
        {sec_faq_html}

        <div class="card" style="margin-top:20px">
          <span class="card-badge">{'🧭 延伸核验与文档' if zh else '🧭 VERIFY FURTHER'}</span>
          <h2 style="margin:8px 0 10px;font-size:22px">{'亲自下载核对 SHA-256 或查看完整隐私与发信指南' if zh else 'Download, Verify SHA-256 Checksums, or Review Related Guides'}</h2>
          <p style="margin:0 0 14px;color:var(--muted);font-size:14.5px">{'如果您正在评估将外贸客户资料从云端 SaaS 迁移到本机桌面 CRM，欢迎先下载免码试搜 3 次，或在下方查看隐私政策、更新日志与 5 道发信门禁工程指南。' if zh else 'Evaluating a move from per-seat cloud CRMs to a local-first export workspace? Test 3 free sandbox searches on your own machine or inspect the related documentation below.'}</p>
          <div style="display:flex;gap:10px;flex-wrap:wrap">
            <a class="btn btn-primary btn-sm" href="{pfx}/download">{'⬇️ 前往下载页与安装校验指南 →' if zh else '⬇️ Download &amp; SHA-256 Verification →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/products/buyer-radar">{'🧩 BuyerNova 完整功能介绍 →' if zh else '🧩 BuyerNova Desktop Features →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/pricing">{'💳 透明一次性授权方案 →' if zh else '💳 Transparent One-Time Pricing →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/docs/safe-cold-email-warmup-5-gate-verification">{'🛡️ 5 道发信门禁与养号指南 →' if zh else '🛡️ 5-Gate Sender Reputation Guide →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/privacy">{'📄 网站与软件隐私政策 →' if zh else '📄 Privacy Policy →'}</a>
          </div>
          <p style="margin:14px 0 0;font-size:12.5px;color:var(--muted)">{'作者与维护：Hugo He · 更新日期：' + LASTMOD_TOKEN if zh else 'Author: Hugo He · Updated ' + LASTMOD_TOKEN}</p>
        </div>
      </div>
    </section>"""

        security_schema = {
            "@type": "WebPage",
            "name": "本地优先数据与安全架构" if zh else "Local-First Data & Security Architecture",
            "url": f"{site_url}{pfx}/security",
            "about": {"@id": f"{site_url}/#organization"},
        }
        security_faq_schema = {
            "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in sec_faqs],
        }
        security_breadcrumb = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                {"@type": "ListItem", "position": 2, "name": "数据与安全" if zh else "Security", "item": f"{site_url}{pfx}/security"},
            ],
        }
        write_page(
            "/security",
            zh,
            f"{'本地优先数据与安全架构说明（SQLite 与本机加密）' if zh else 'Local-First Data & Security Architecture'} | {bname}",
            (
                "了解 BuyerNova 本地优先外贸 CRM 的真实代码级安全机制：本机 SQLite WAL 存储、零云端上传、macOS Keychain 与 Windows DPAPI 加密、自有邮箱护域与离线 ECDSA 授权。"
                if zh
                else "Code-verified BuyerNova security: local SQLite WAL storage, zero cloud CRM upload, macOS Keychain & Windows DPAPI vaults, and offline ECDSA licensing."
            ),
            security_body,
            [security_schema, security_faq_schema, security_breadcrumb],
            active_nav="security",
        )

        # 3A-3. ABOUT PAGE (G-B1): /about (+ /zh/about)
        about_svg_caption = (
            "BuyerNova 产品架构原则：桌面端本地 SQLite 客户资产、自有企业邮直连发信、透明一次性授权与 MIT 开源 SEO/GEO 伴随工具。"
            if zh
            else "BuyerNova product architecture pillars: local SQLite CRM ownership, direct user-owned SMTP/IMAP, transparent one-time licensing, and MIT open-source SEO/GEO companion tools."
        )
        about_body = f"""
    <!-- kb:BN-F-0001 BN-F-0002 BN-F-0003 BN-F-0007 BN-F-0010 BN-F-0012 BN-F-0013 BN-F-0014 BN-F-0017 BN-F-0019 BN-F-0021 BN-F-0040 BN-F-0041 BN-F-0048 BN-F-0138 BN-F-0205 -->
    <section class="hero" style="padding-bottom:24px">
      <div class="container">
        <div class="eyebrow">🧭 {'关于 BuyerNova · 更新于 ' + LASTMOD_TOKEN + ' · 维护者：Hugo He' if zh else 'About BuyerNova · Updated ' + LASTMOD_TOKEN + ' · Maintained by Hugo He'}</div>
        <h1>{'关于 BuyerNova：为什么我们坚持做本地优先外贸 CRM' if zh else 'About BuyerNova: Why We Built a Local-First Export CRM'}</h1>
        <p class="hero-sub">{'BuyerNova 是一款面向外贸工厂、工贸一体团队与独立出口商的本地优先（Local-First）B2B 买家研究与出口 CRM 桌面软件，由独立开发者 Hugo He 在中国江苏常州长期维护。我们把客户名单留在您的本机 SQLite 硬盘，发信直连您自己的企业邮箱，不绑架数据、不按席位月付续费，并配套 MIT 开源 SEO &amp; GEO 体检工具生态。' if zh else 'BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM desktop application for macOS and Windows, built and maintained by independent developer Hugo He in Changzhou, China. We built BuyerNova so export teams can research overseas buyers in 24 languages, keep every CRM record in local SQLite files on their own disk, send directly from their own corporate mailboxes without cloud lock-in, and verify their own websites with our MIT open-source SEO &amp; GEO companion toolkit.'}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary" href="{pfx}/download">⬇️ {'下载官方安装包（免码试搜 3 次）→' if zh else 'Download Official Installer (3 Free Searches) →'}</a>
          <a class="btn btn-secondary" href="{pfx}/security">🔒 {'查看代码级安全架构 →' if zh else 'Inspect Security Architecture →'}</a>
          <a class="btn btn-secondary" href="{pfx}/open-source">🛠️ {'浏览 MIT 开源工具中心 →' if zh else 'Explore MIT Open-Source Hub →'}</a>
        </div>
      </div>
    </section>

    <section class="section" style="padding:12px 0 8px" id="engineering-commitments">
      <div class="container">
        <div class="card" style="border:1.5px solid rgba(10,123,104,0.32);background:rgba(16,185,129,0.04);padding:22px">
          <div class="eyebrow" style="margin-bottom:6px">✅ {'3 项可核验工程承诺（下载前即可逐条自查）' if zh else '3 VERIFIABLE ENGINEERING COMMITMENTS'}</div>
          <h2 style="margin:0 0 14px;font-size:21px">{'不必轻信口号：用公开代码、本机存储与透明价目核验我们' if zh else 'Verify Every Commitment Before You Download'}</h2>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:14px">
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:12px;font-weight:700;color:var(--accent);margin-bottom:4px">01 · {'MIT 开源插件可复查' if zh else 'OPEN-SOURCE MIT PROOF'}</div>
              <h3 style="margin:0 0 6px;font-size:16px">{'Chrome / Edge 官方商店上架 MIT 开源伴随工具' if zh else 'MIT open-backlink-kit on Chrome &amp; Edge Stores'}</h3>
              <p style="margin:0 0 10px;font-size:13.5px;color:var(--muted)">{'公开维护 MIT 协议仓库 open-backlink-kit，配套 Chrome Web Store 与 Microsoft Edge Add-ons 官方上架扩展，代码与权限随时公开审计。' if zh else 'Our companion open-backlink-kit repository is MIT-licensed and published on both the Chrome Web Store and Microsoft Edge Add-ons for open inspection.'}</p>
              <a class="btn btn-secondary btn-sm" href="{pfx}/open-source">{'核验开源仓库 →' if zh else 'Inspect Open-Source Hub →'}</a>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:12px;font-weight:700;color:var(--accent);margin-bottom:4px">02 · {'零云端联系人上传' if zh else '100% LOCAL STORAGE'}</div>
              <h3 style="margin:0 0 6px;font-size:16px">{'100% 本机 SQLite WAL + 系统钥匙串加密' if zh else 'Local SQLite WAL + OS Keychain, Zero Cloud Upload'}</h3>
              <p style="margin:0 0 10px;font-size:13.5px;color:var(--muted)">{'买家档案与跟进留存本机 SQLite WAL 文件，企业邮凭据存 macOS Keychain 或 Windows DPAPI，零云端联系人同步服务器。' if zh else 'Buyer records stay in local SQLite WAL files on your disk while mailbox credentials live in macOS Keychain or Windows DPAPI, with zero cloud contact upload.'}</p>
              <a class="btn btn-secondary btn-sm" href="{pfx}/security">{'查看安全架构 →' if zh else 'Verify Security Architecture →'}</a>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:12px;font-weight:700;color:var(--accent);margin-bottom:4px">03 · {'零自动续费与席位税' if zh else 'FLAT ANNUAL LICENSING'}</div>
              <h3 style="margin:0 0 6px;font-size:16px">{'透明定额年卡，无自动扣费、无按席位月租税' if zh else 'Transparent Flat Annual Pricing, Zero Auto-Renewal'}</h3>
              <p style="margin:0 0 10px;font-size:13.5px;color:var(--muted)">{'新机免码试搜 3 次；单机年卡 $199 / ¥1,280，5 席团队版 $499 / ¥2,980，离线 ECDSA 授权激活，绝无隐藏续费扣款。' if zh else 'Start with 3 free sandbox searches. Pro is $199/yr and 5-Seat Team is $499/yr with offline ECDSA BRK1 activation, zero auto-renewal, and zero per-seat SaaS tax.'}</p>
              <a class="btn btn-primary btn-sm" href="{pfx}/download">{'免费下载试搜 3 次 →' if zh else 'Download Free (3 Searches) →'}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <h2>{'我们的四条工程原则（无云端锁定、无黑盒承诺）' if zh else 'Four Engineering Principles Behind BuyerNova'}</h2>
          <p>{'外贸 B2B 团队最昂贵的资产不是软件订阅，而是经过多年积累的海外买家档案、报价历史与企业域名信誉。下表对比了我们的设计取舍与底层公开标准。' if zh else "An export team's most valuable assets are its verified buyer relationships, quote history, and corporate domain reputation. Here is how our desktop architecture protects all three."}</p>
        </div>
        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'核心原则' if zh else 'Principle'}</th>
                <th>{'BuyerNova 的具体做法' if zh else 'How BuyerNova Implements It'}</th>
                <th>{'参考标准与公开验证' if zh else 'Public Standard / Verification'}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>{'1. 本地 SQLite 数据主权' if zh else '1. Local SQLite Data Ownership'}</strong></td>
                <td>{'所有买家研究档案、跟进记录、报价附件均写入本机独立工作区的 SQLite 数据库（WAL 模式），零云端 CRM 服务器上传，随时可导出 CSV/Excel。' if zh else 'All buyer profiles, follow-up logs, and quote attachments are written to per-workspace SQLite WAL databases on your Mac or Windows disk with zero cloud CRM upload and instant CSV/Excel export.'}</td>
                <td><a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener">SQLite WAL</a> · <a href="{pfx}/security">{'安全架构页' if zh else 'Security Architecture'}</a></td>
              </tr>
              <tr>
                <td><strong>{'2. 自有企业邮直发与护域' if zh else '2. Direct SMTP/IMAP Without Cloud Lock-In'}</strong></td>
                <td>{'直接通过您自己的企业邮箱 SMTP/IMAP 发信与同步回信，不经过共享云端发信池；默认 30 封/天（每周 +10）保守养号与 5% 硬退信自动暂停保护域名信誉。' if zh else 'Sends directly through your own corporate SMTP/IMAP server rather than a shared SaaS relay, with default 30/day (+10/week) warm-up pacing and automatic 5% hard-bounce pause.'}</td>
                <td><a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a> · <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a></td>
              </tr>
              <tr>
                <td><strong>{'3. 透明一次性 / 年卡授权' if zh else '3. Transparent One-Time &amp; Annual Pricing'}</strong></td>
                <td>{'新机免激活码免费试搜 3 次；24 小时体验卡（$9 / ¥39，48 小时内升年卡全额抵扣）；单机专业年卡 $199 / ¥1,280（含 2 次免费换机）；5 席团队版 $499 / ¥2,980。绝无隐形自动续费。' if zh else '3 free no-key sandbox searches per machine, $9 / ¥39 24-Hour Live Sprint Pass (credited on upgrade within 48h), $199 / ¥1,280 Pro Annual (2 free machine transfers/yr), and $499 / ¥2,980 5-Seat Team. Zero auto-renewal.'}</td>
                <td><a href="{pfx}/pricing">{'完整价格表' if zh else 'Pricing &amp; Licensing'}</a> · <a href="{pfx}/refund">{'7 天退款政策' if zh else '7-Day Refund Policy'}</a></td>
              </tr>
              <tr>
                <td><strong>{'4. MIT 开源 SEO/GEO 伴随工具' if zh else '4. MIT Open-Source SEO &amp; GEO Companion Toolkit'}</strong></td>
                <td>{'除了桌面端核心软件，我们还维护完全免费、MIT 协议开源的 open-backlink-kit（v3.2.0）及 Chrome / Microsoft Edge 官方商店上架的 SEO &amp; GEO Auditor 扩展，帮助独立站外贸人零成本完成站点健康体检。' if zh else 'Alongside BuyerNova Desktop, we maintain the MIT-licensed open-backlink-kit (v3.2.0) CLI, MCP server, and official Chrome &amp; Microsoft Edge extensions so exporters can audit their own websites free of charge.'}</td>
                <td><a href="https://github.com/Alexanderhe1212/open-backlink-kit" target="_blank" rel="noopener">GitHub (MIT)</a> · <a href="https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">Chrome</a> · <a href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn" target="_blank" rel="noopener">Edge</a></td>
              </tr>
            </tbody>
          </table>
        </div>

        <figure style="margin:24px 0 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 820 140" width="100%" height="auto" role="img" aria-label="{esc(about_svg_caption)}">
            <rect x="12" y="16" width="184" height="106" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="104" y="48" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">Local SQLite CRM</text>
            <text x="104" y="70" text-anchor="middle" font-size="11" fill="#475569">Your Mac / Windows disk</text>
            <text x="104" y="90" text-anchor="middle" font-size="11" fill="#0a7b68">Zero cloud lock-in</text>

            <rect x="216" y="16" width="184" height="106" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="308" y="48" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">Direct SMTP / IMAP</text>
            <text x="308" y="70" text-anchor="middle" font-size="11" fill="#475569">30/day (+10/wk) ramp</text>
            <text x="308" y="90" text-anchor="middle" font-size="11" fill="#1d4ed8">5% hard-bounce pause</text>

            <rect x="420" y="16" width="184" height="106" rx="10" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
            <text x="512" y="48" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">Flat License Pricing</text>
            <text x="512" y="70" text-anchor="middle" font-size="11" fill="#475569">$9 Pass / $199 Pro</text>
            <text x="512" y="90" text-anchor="middle" font-size="11" fill="#b45309">Offline ECDSA BRK1</text>

            <rect x="624" y="16" width="184" height="106" rx="10" fill="#f8fafc" stroke="#64748b" stroke-width="1.5"/>
            <text x="716" y="48" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">MIT Open-Source Kit</text>
            <text x="716" y="70" text-anchor="middle" font-size="11" fill="#475569">Chrome &amp; Edge v3.2.0</text>
            <text x="716" y="90" text-anchor="middle" font-size="11" fill="#334155">CLI + MCP + Web Tools</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{esc(about_svg_caption)}</figcaption>
        </figure>
      </div>
    </section>

    <section class="section" style="padding-top:0">
      <div class="container">
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">01 · MAINTAINER</span>
            <h3>{'谁在开发与维护 BuyerNova' if zh else 'Who Builds &amp; Maintains BuyerNova'}</h3>
            <p>{'BuyerNova 由独立软件工程师 Hugo He（中国江苏常州）设计与维护。每次桌面版本发布都在公开仓库提供 SHA-256 哈希值与完整变更日志，客服支持直接由开发者本人通过邮件与 WhatsApp 回复，不外包给脚本机器人。' if zh else 'BuyerNova is designed and maintained by independent software engineer Hugo He in Changzhou, China. Every desktop release publishes public SHA-256 checksums and changelogs on GitHub, and technical support is answered directly by the maintainer via email and WhatsApp.'}</p>
          </div>
          <div class="card">
            <span class="card-badge">02 · HONEST BOUNDARIES</span>
            <h3>{'哪些团队不适合 BuyerNova' if zh else 'When BuyerNova Is Not the Right Fit'}</h3>
            <p>{'如果您需要覆盖全球上亿条北美个人手机号码的云端托管数据库、或需要几十名远程销售在浏览器里实时多人编辑同一条线索，云端 SaaS 工具会更契合您的需求。欢迎查看我们的 ' if zh else 'If your team needs a hosted multi-million North American direct-dial database or real-time browser collaboration across dozens of remote reps, a cloud SaaS platform is a better match. Compare workflow trade-offs honestly on our '}<a href="{pfx}/alternatives">{'客观竞品替代对比枢纽' if zh else 'objective Alternatives Hub'}</a>。</p>
          </div>
          <div class="card">
            <span class="card-badge">03 · EMPIRICAL DATA</span>
            <h3>{'用可复现数据代替营销口号' if zh else 'Reproducible Benchmarks Over Marketing Claims'}</h3>
            <p>{'我们不承诺“100% 进收件箱”或虚高回复率。相反，我们公开了基于 1,263 家海外买家匿名汇总的 ' if zh else 'We never promise "100% inbox placement." Instead, we publish verifiable engineering guides and our anonymized 1,263-domain '}<a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'2026 外贸开发信送达率与回复实测基准' if zh else '2026 B2B Cold Email Deliverability &amp; Reply Benchmark'}</a>{'，让团队在发信前用真实数字做决策。' if zh else ' so teams can benchmark bounce rates and reply noise with real numbers.'}</p>
          </div>
        </div>

        <div class="card" style="margin-top:24px">
          <span class="card-badge">{'📬 联系与透明验证' if zh else '📬 DIRECT CONTACT &amp; VERIFICATION'}</span>
          <h2 style="margin:8px 0 10px;font-size:22px">{'直接联系维护者或核验公开仓库' if zh else 'Reach the Maintainer or Inspect Public Releases'}</h2>
          <p style="margin:0 0 14px;color:var(--muted);font-size:14.5px">{'电子邮箱：' if zh else 'Support Email: '}<a href="mailto:{esc(brand['supportEmail'])}">{esc(brand['supportEmail'])}</a> · WhatsApp: <a href="https://wa.me/{esc(brand['whatsappNumber'])}" target="_blank" rel="noopener">{esc(brand['whatsappDisplay'])}</a> · GitHub: <a href="{esc(brand['buyerRadarRepoUrl'])}" target="_blank" rel="noopener">Alexanderhe1212/buyer-radar-releases</a></p>
          <div style="display:flex;gap:10px;flex-wrap:wrap">
            <a class="btn btn-primary btn-sm" href="{pfx}/solutions">{'🧭 浏览外贸行业解决方案 →' if zh else '🧭 Explore Export Solutions →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/alternatives">{'⚖️ 对比 Apollo / Hunter / Snov →' if zh else '⚖️ Compare Cloud Alternatives →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/contact">{'💬 预约 5 席团队演示 →' if zh else '💬 Request Team Walkthrough →'}</a>
          </div>
          <p style="margin:14px 0 0;font-size:12.5px;color:var(--muted)">{'作者与维护：Hugo He · 更新日期：' + LASTMOD_TOKEN if zh else 'Author: Hugo He · Updated ' + LASTMOD_TOKEN}</p>
        </div>
      </div>
    </section>"""

        about_schema = {
            "@type": "AboutPage",
            "name": "关于 BuyerNova" if zh else "About BuyerNova",
            "url": f"{site_url}{pfx}/about",
            "about": {"@id": f"{site_url}/#organization"},
            "mainEntity": {"@id": f"{site_url}/#organization"},
        }
        about_breadcrumb = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                {"@type": "ListItem", "position": 2, "name": "关于我们" if zh else "About", "item": f"{site_url}{pfx}/about"},
            ],
        }
        write_page(
            "/about",
            zh,
            f"{'关于 BuyerNova：本地优先外贸 B2B 买家研究与 CRM' if zh else 'About BuyerNova: Local-First B2B Export CRM'} | {bname}",
            (
                "了解独立开发者 Hugo He 打造 BuyerNova 本地优先外贸 CRM 的初衷：本机 SQLite 数据主权、自有邮箱直连护域、透明一次性授权与 MIT 开源 SEO/GEO 工具。"
                if zh
                else "Why Hugo He built BuyerNova as a Local-First B2B Export CRM: local SQLite ownership, direct SMTP/IMAP, flat annual pricing, and MIT open-source tools."
            ),
            about_body,
            [about_schema, about_breadcrumb],
            active_nav="about",
        )

        # 3A-4. ALTERNATIVES HUB (G-B4): /alternatives (+ /zh/alternatives)
        alt_svg_caption = (
            "B2B 外贸获客工具选型决策路径：根据是否需要云端海量联系人库、轻量化邮箱 API、云端多用户序列或本机 SQLite 数据主权选择最合适的方案。"
            if zh
            else "B2B prospecting and export CRM selection framework: match your workflow to a cloud contact database, lightweight email finder API, cloud sequence suite, or local-first desktop CRM."
        )
        alternatives_body = f"""
    <!-- kb:BN-F-0001 BN-F-0007 BN-F-0011 BN-F-0014 BN-F-0019 BN-F-0021 BN-F-0040 BN-F-0041 BN-F-0048 BN-F-0138 BN-F-0205 -->
    <section class="hero" style="padding-bottom:24px">
      <div class="container">
        <div class="eyebrow">⚖️ {'客观选型枢纽 · 核验于 ' + LASTMOD_TOKEN + ' · 维护者：Hugo He' if zh else 'OBJECTIVE COMPARISON HUB · Verified ' + LASTMOD_TOKEN + ' · Maintained by Hugo He'}</div>
        <h1>{'B2B 外贸获客与出口 CRM 替代方案对比枢纽' if zh else 'B2B Prospecting &amp; Export CRM Alternatives Hub'}</h1>
        <p class="hero-sub">{'市面上没有适合所有外贸团队的“第一名”工具。本页客观对比云端联系人数据库（Apollo.io）、轻量化域名查邮工具（Hunter.io）、云端多渠道序列工具（Snov.io）与本地优先桌面出口 CRM（BuyerNova）的架构边界，明确列出何时应该选择竞品而非 BuyerNova，并汇总全部深度评测文档。' if zh else 'No single prospecting tool ranks #1 for every export team. This hub objectively compares cloud contact databases (Apollo.io), lightweight domain email finders (Hunter.io), cloud outreach suites (Snov.io), and local-first desktop export CRMs (BuyerNova) by architecture, data ownership, and exact when-to-choose-each-tool boundaries.'}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary" href="{pfx}/docs/buyernova-vs-apollo-hunter-snov-comparison">📊 {'阅读四方深度对比报告 →' if zh else 'Read Full 4-Way Comparison →'}</a>
          <a class="btn btn-secondary" href="{pfx}/docs/export-crm-3-year-tco-local-vs-cloud">🧮 {'查看 3 年总拥有成本测算 →' if zh else 'Compare 3-Year CRM TCO →'}</a>
          <a class="btn btn-secondary" href="{pfx}/download">⬇️ {'免费下载试搜 3 次 →' if zh else 'Test 3 Free Sandbox Searches →'}</a>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <h2>{'按架构模型客观对比（字母序排列，不设主观排名）' if zh else 'Objective Workflow Comparison by Architecture (Alphabetical, Unranked)'}</h2>
          <p>{'价格与套餐条款以各厂商官网公开页面为准（核验日期：2026-12）。下表聚焦影响外贸出口团队的核心工程差异：数据存放位置、小语种覆盖、发信方式与计费模式。' if zh else "Pricing and credit policies are subject to each vendor's official pricing page (verified Dec 2026). The matrix below compares structural workflow differences that matter most to export teams."}</p>
        </div>
        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'工具（字母序）' if zh else 'Tool (Alphabetical)'}</th>
                <th>{'架构模型' if zh else 'Architecture Model'}</th>
                <th>{'客户数据存放' if zh else 'Data Storage'}</th>
                <th>{'最适合的团队场景' if zh else 'Best-Fit Export Use Case'}</th>
                <th>{'官方参考' if zh else 'Official Source'}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Apollo.io</strong></td>
                <td>{'云端 B2B 联系人库 + 云端销售序列' if zh else 'Cloud B2B contact database + cloud sequences'}</td>
                <td>{'云端托管（按席位与积分计费）' if zh else 'Cloud-hosted (per-seat + credits)'}</td>
                <td>{'主攻北美/英文大型企业，需要庞大现成联系人库、云端拨号与 Salesforce/HubSpot 原生双向同步的团队。' if zh else 'Teams targeting English-speaking North American enterprises that need a large pre-built contact database, cloud dialer, and native Salesforce/HubSpot sync.'}</td>
                <td><a href="{pfx}/alternatives/apollo">{'Apollo 替代对比 →' if zh else 'Apollo Alternative →'}</a> · <a href="https://www.apollo.io/pricing" target="_blank" rel="noopener">apollo.io ↗</a></td>
              </tr>
              <tr>
                <td><strong>BuyerNova</strong></td>
                <td>{'本地优先桌面端买家研究 + 出口 CRM' if zh else 'Local-first desktop buyer research + export CRM'}</td>
                <td>{'本机硬盘 SQLite WAL（零云端上传）' if zh else 'Local disk SQLite WAL (zero cloud upload)'}</td>
                <td>{'重视客户资产防飞单、需用 24 国母语实时研究海外公开官网并直连自有企业邮保守跟进的外贸工厂与 SOHO。' if zh else 'Export factories and SOHO teams prioritizing local SQLite data ownership, live 24-language public website research, flat annual pricing, and direct corporate SMTP/IMAP.'}</td>
                <td><a href="{pfx}/pricing">{'官方价格页' if zh else 'Pricing'}</a></td>
              </tr>
              <tr>
                <td><strong>Hunter.io</strong></td>
                <td>{'云端域名查邮 + API 邮箱验证' if zh else 'Cloud domain search + email verification API'}</td>
                <td>{'云端托管（按月度搜索/验证配额）' if zh else 'Cloud-hosted (monthly search/verify quotas)'}</td>
                <td>{'已有明确目标公司域名清单、只需在浏览器插件或 API 中快速查找并批量核验企业邮箱的轻量化团队。' if zh else 'Teams that already have a target company domain list and want fast browser-extension domain lookup or API-based email verification without desktop setup.'}</td>
                <td><a href="{pfx}/alternatives/hunter">{'Hunter 替代对比 →' if zh else 'Hunter Alternative →'}</a> · <a href="https://hunter.io/pricing" target="_blank" rel="noopener">hunter.io ↗</a></td>
              </tr>
              <tr>
                <td><strong>Snov.io</strong></td>
                <td>{'云端找邮 + 云端多步滴灌与预热' if zh else 'Cloud email finder + drip campaigns &amp; warm-up'}</td>
                <td>{'云端托管（按积分与收件人阶梯）' if zh else 'Cloud-hosted (credits + recipient tiers)'}</td>
                <td>{'偏好纯浏览器协作、希望在同一云端后台集中管理多个发件箱预热与自动化滴灌活动的中小出海团队。' if zh else 'Browser-first teams wanting cloud-hosted multi-user drip sequences, built-in cloud warm-up, and Chrome-extension prospecting inside one web dashboard.'}</td>
                <td><a href="{pfx}/alternatives/snov">{'Snov 替代对比 →' if zh else 'Snov Alternative →'}</a> · <a href="https://snov.io/pricing" target="_blank" rel="noopener">snov.io ↗</a></td>
              </tr>
              <tr>
                <td><strong>Lusha</strong></td>
                <td>{'云端 B2B 直拨电话与邮箱积分库' if zh else 'Cloud B2B direct phone &amp; email credit database'}</td>
                <td>{'云端共享工作区（查邮 1 积分 / 查电话 5 积分）' if zh else 'Cloud workspace (1 credit/email, 5 credits/phone)'}</td>
                <td>{'以欧美电销冷呼为主、愿意按积分阶梯购买个人直拨手机号码的 B2B 销售团队。' if zh else 'Cold-calling SDR teams targeting US/UK enterprise accounts that pay for direct mobile dials and already run a separate cloud CRM.'}</td>
                <td><a href="{pfx}/alternatives/lusha">{'Lusha 替代对比 →' if zh else 'Lusha Alternative →'}</a> · <a href="https://www.lusha.com/pricing/" target="_blank" rel="noopener">lusha.com ↗</a></td>
              </tr>
              <tr>
                <td><strong>ZoomInfo</strong></td>
                <td>{'企业级云端营收情报、意向信号与联系人库' if zh else 'Enterprise cloud revenue intelligence, intent &amp; org charts'}</td>
                <td>{'云端企业合同（定制年约、席位与年度积分池）' if zh else 'Cloud enterprise contracts (custom annual quotes, seats &amp; credits)'}</td>
                <td>{'拥有专门销售运营预算、重点攻坚北美大企业并深度集成 Salesforce 的中大型销售组织。' if zh else 'Mid-market and enterprise North American sales orgs with dedicated RevOps budgets needing org charts, buyer intent feeds, and Salesforce sync.'}</td>
                <td><a href="{pfx}/alternatives/zoominfo">{'ZoomInfo 替代对比 →' if zh else 'ZoomInfo Alternative →'}</a> · <a href="https://www.zoominfo.com/pricing" target="_blank" rel="noopener">zoominfo.com ↗</a></td>
              </tr>
              <tr>
                <td><strong>Instantly.ai</strong></td>
                <td>{'云端多发件箱轮询序列 + 云端预热网络' if zh else 'Cloud multi-inbox outreach sequencer + hosted warm-up'}</td>
                <td>{'云端托管（按月度发信量、联系人档位与积分包计费）' if zh else 'Cloud-hosted (monthly send volume, contact tiers &amp; credit add-ons)'}</td>
                <td>{'运营大量次级发件域名、依赖云端多邮箱轮询与 Unibox 协作的代运营机构或高频英文外联团队。' if zh else 'Agencies and high-volume outbound teams rotating many secondary sending domains inside a cloud Unibox with separate lead credit add-ons.'}</td>
                <td><a href="{pfx}/alternatives/instantly">{'Instantly 替代对比 →' if zh else 'Instantly Alternative →'}</a> · <a href="https://instantly.ai/pricing" target="_blank" rel="noopener">instantly.ai ↗</a></td>
              </tr>
              <tr>
                <td><strong>Smartlead.ai</strong></td>
                <td>{'云端无限邮箱序列 + Master Inbox + 云端预热池' if zh else 'Cloud multi-mailbox sequencer + Master Inbox + warm-up pool'}</td>
                <td>{'云端订阅（Basic $39/月、Pro $94/月，SmartProspect 另加 $59/月）' if zh else 'Cloud subscription (Basic $39/mo, Pro $94/mo; SmartProspect +$59/mo)'}</td>
                <td>{'依赖大量云端托管发件箱、需要 API/Webhook 与客户白标子账号的高频英文代运营机构。' if zh else 'Outbound agencies running large multi-inbox cloud pools with client workspaces, API webhooks, and external lead lists.'}</td>
                <td><a href="{pfx}/alternatives/smartlead">{'Smartlead 替代对比 →' if zh else 'Smartlead Alternative →'}</a> · <a href="https://www.smartlead.ai/pricing" target="_blank" rel="noopener">smartlead.ai ↗</a></td>
              </tr>
              <tr>
                <td><strong>Lemlist</strong></td>
                <td>{'云端多渠道外联序列（邮件 + LinkedIn + 通话）与 lemwarm' if zh else 'Cloud multichannel outreach (email, LinkedIn, calls) &amp; lemwarm'}</td>
                <td>{'云端订阅（Email $69/月起、Multichannel $109/席位/月，增补积分另计）' if zh else 'Cloud subscription (Email from $69/mo; Multichannel $109/user/mo; credits extra)'}</td>
                <td>{'需要自动化 LinkedIn 触达、云端外呼集成与多渠道销售序列的 SaaS 销售开发团队。' if zh else 'SaaS SDR teams coordinating automated LinkedIn touches, cloud calling, and multichannel sequences from a hosted workspace.'}</td>
                <td><a href="{pfx}/alternatives/lemlist">{'Lemlist 替代对比 →' if zh else 'Lemlist Alternative →'}</a> · <a href="https://www.lemlist.com/pricing" target="_blank" rel="noopener">lemlist.com ↗</a></td>
              </tr>
            </tbody>
          </table>
        </div>

        <figure style="margin:24px 0 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 820 145" width="100%" height="auto" role="img" aria-label="{esc(alt_svg_caption)}">
            <rect x="12" y="18" width="186" height="108" rx="10" fill="#f8fafc" stroke="#64748b" stroke-width="1.5"/>
            <text x="105" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">Need US Direct Dials</text>
            <text x="105" y="66" text-anchor="middle" font-size="11" fill="#475569">&amp; Salesforce Sync?</text>
            <text x="105" y="96" text-anchor="middle" font-size="11.5" font-weight="700" fill="#1d4ed8">Pick Apollo.io</text>

            <rect x="216" y="18" width="186" height="108" rx="10" fill="#f8fafc" stroke="#64748b" stroke-width="1.5"/>
            <text x="309" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">Have Domain List,</text>
            <text x="309" y="66" text-anchor="middle" font-size="11" fill="#475569">Need Fast Verify API?</text>
            <text x="309" y="96" text-anchor="middle" font-size="11.5" font-weight="700" fill="#1d4ed8">Pick Hunter.io</text>

            <rect x="420" y="18" width="186" height="108" rx="10" fill="#f8fafc" stroke="#64748b" stroke-width="1.5"/>
            <text x="513" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">Want Cloud Web</text>
            <text x="513" y="66" text-anchor="middle" font-size="11" fill="#475569">Drip + Warm-Up UI?</text>
            <text x="513" y="96" text-anchor="middle" font-size="11.5" font-weight="700" fill="#1d4ed8">Pick Snov.io</text>

            <rect x="624" y="18" width="184" height="108" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="716" y="46" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">Need Local SQLite</text>
            <text x="716" y="66" text-anchor="middle" font-size="11" fill="#475569">&amp; 24-Lang Research?</text>
            <text x="716" y="96" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0a7b68">Pick BuyerNova</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{esc(alt_svg_caption)}</figcaption>
        </figure>
      </div>
    </section>

    <section class="section" style="padding-top:0" id="decision-matrix-30s">
      <div class="container">
        <div class="card" style="border:1.5px solid rgba(10,123,104,0.34);background:rgba(16,185,129,0.04);padding:20px;margin-bottom:28px">
          <div class="eyebrow" style="margin-bottom:6px">⚡ {'30 秒选型速查矩阵 · BuyerNova vs 云端 SaaS' if zh else '30-SECOND DECISION MATRIX · BuyerNova vs Cloud SaaS'}</div>
          <h2 style="margin:0 0 8px;font-size:21px">{'30 秒看懂：按团队规模与数据主权，哪套架构更省钱、更稳妥？' if zh else '30-Second Decision Matrix: BuyerNova vs Cloud SaaS'}</h2>
          <p style="margin:0 0 14px;font-size:13.5px;color:var(--muted)">{'基于各厂商 2026-12 公开定价页（参考 <a href="https://www.apollo.io/pricing" target="_blank" rel="noopener">Apollo.io</a> 与 <a href="https://www.lemlist.com/pricing" target="_blank" rel="noopener">Lemlist</a> 典型 $99-$109/席位/月档位）与 BuyerNova 官方一次性年卡对比。' if zh else 'Benchmarked against December 2026 public vendor pricing (<a href="https://www.apollo.io/pricing" target="_blank" rel="noopener">Apollo.io</a> and <a href="https://www.lemlist.com/pricing" target="_blank" rel="noopener">Lemlist</a> $99-$109/seat/mo tiers) vs BuyerNova flat annual licensing.'}</p>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:12px">
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">01 · {'外贸 SOHO / 单人开发' if zh else 'SOLO EXPORTER'}</div>
              <div style="font-size:22px;font-weight:800;line-height:1.2;color:var(--text);margin-bottom:6px">{'$199/年' if zh else '$199/yr flat'} <span style="font-size:12.5px;font-weight:600;color:var(--muted)">{'(¥1,280) vs <a href="https://www.apollo.io/pricing" target="_blank" rel="noopener">云端 $1,188+/年</a>' if zh else 'vs <a href="https://www.apollo.io/pricing" target="_blank" rel="noopener">$1,188+/yr cloud</a>'}</span></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'1 台主设备免云端月费（含每年 2 次免费换机），24 国母语搜客、本机 MX/SMTP 核验与自有企业邮直发一步到位。' if zh else 'Flat annual Pro license (2 free PC transfers/yr) replaces recurring <a href="https://www.apollo.io/pricing" target="_blank" rel="noopener">$99+/mo</a> cloud seats while keeping 24-language research and direct SMTP in one app.'}</p>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">02 · {'5 人外贸业务团队' if zh else '5-SEAT EXPORT TEAM'}</div>
              <div style="font-size:22px;font-weight:800;line-height:1.2;color:var(--text);margin-bottom:6px">{'$499/年总计' if zh else '$499/yr total'} <span style="font-size:12.5px;font-weight:600;color:var(--muted)">{'(¥2,980) vs <a href="https://www.apollo.io/pricing" target="_blank" rel="noopener">云端 $5,000+/年</a>' if zh else 'vs <a href="https://www.apollo.io/pricing" target="_blank" rel="noopener">$5,000+/yr per-seat</a>'}</span></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'5 台 Windows/Mac 独立席位合算约 $99/席位/年（含每年 5 次免费席位换绑），免去按人头递增的云端续费与积分包。' if zh else 'Up to 5 Windows/Mac seats (~$99/seat/yr with 5 free annual re-bindings), eliminating recurring per-seat cloud renewals and credit add-ons.'}</p>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">03 · {'重视客户资产防飞单工厂' if zh else 'PRIVACY-FIRST FACTORY'}</div>
              <div style="font-size:22px;font-weight:800;line-height:1.2;color:var(--text);margin-bottom:6px">{'100% 本机 SQLite' if zh else '100% Local SQLite'} <span style="font-size:12.5px;font-weight:600;color:var(--muted)">{'+ 系统密钥链' if zh else '+ OS Keychain'}</span></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'客户名单、报价记录与往来邮件落盘本机 SQLite WAL，邮箱密码与 API 密钥经 macOS Keychain / Windows DPAPI 加密，零云端托管。' if zh else 'Buyer dossiers, quotes, and IMAP threads stay in on-device SQLite WAL, with credentials encrypted in macOS Keychain or Windows DPAPI.'}</p>
            </div>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:14px">
            <a class="btn btn-primary btn-sm" href="{pfx}/download">{'⬇️ 免费下载试搜 3 次 →' if zh else '⬇️ Free Download (3 Sandbox Searches) →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/pricing">{'💳 对比 $199 / $499 一次性年卡 →' if zh else '💳 Compare $199 Pro &amp; $499 Team Pricing →'}</a>
          </div>
        </div>

        <div class="section-head">
          <h2>{'何时应直接选择竞品（明确边界）' if zh else 'When to Choose a Competitor Instead'}</h2>
          <p>{'清楚了解工具边界可以帮外贸团队少走弯路、避免为用不上的云端积分或本地部署买单。' if zh else 'Clear decision boundaries help export teams avoid paying for cloud credits or desktop workflows they do not need.'}</p>
        </div>
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">CHOOSE APOLLO.IO WHEN</span>
            <h3>{'需要海量英文企业联系人库与云端拨号' if zh else 'You Need a Hosted US Contact Database'}</h3>
            <p>{'如果贵司主要开发北美软件/科技或英文大型采购商，且团队依赖云端多人共享视图、内置电话拨号与 HubSpot/Salesforce 实时同步，Apollo.io 的预建数据库比实时搜网更省时间。' if zh else 'Choose Apollo.io when your pipeline focuses on English-speaking North American mid-market or enterprise accounts and your reps rely on pre-built contact directories, cloud dialers, and native Salesforce or HubSpot sync.'}</p>
            <p style="margin:12px 0 0"><a href="{pfx}/alternatives/apollo" style="font-weight:600">{'查看 Apollo.io vs BuyerNova 详细对比 →' if zh else 'Read Apollo.io vs BuyerNova Comparison →'}</a></p>
          </div>
          <div class="card">
            <span class="card-badge">CHOOSE HUNTER.IO WHEN</span>
            <h3>{'已有明确域名清单且只需轻量 API 核验' if zh else 'You Already Have Domains &amp; Want API Verification'}</h3>
            <p>{'如果您已经通过展会名录或行业协会拿到了几百个目标域名，只希望在浏览器里按域名反查邮箱或接入自动化验证 API，而不需要本地 CRM 管理报价和跟进，Hunter.io 更轻快。' if zh else 'Choose Hunter.io when you already own a curated list of buyer domains from trade shows and simply need fast browser lookups or API email verification without adopting a full desktop CRM.'}</p>
            <p style="margin:12px 0 0"><a href="{pfx}/alternatives/hunter" style="font-weight:600">{'查看 Hunter.io vs BuyerNova 详细对比 →' if zh else 'Read Hunter.io vs BuyerNova Comparison →'}</a></p>
          </div>
          <div class="card">
            <span class="card-badge">CHOOSE SNOV.IO WHEN</span>
            <h3>{'团队分布多地、要求纯浏览器云端协作' if zh else 'You Want Browser-Only Cloud Drip Sequences'}</h3>
            <p>{'如果您的外贸业务员分布在不同城市且经常更换电脑，必须在任何浏览器登录云端后台统一管理多账号滴灌序列，Snov.io 的云端 SaaS 模式比本机桌面软件更方便跨设备协同。' if zh else 'Choose Snov.io when distributed reps switch computers frequently and need a browser-only workspace with hosted multi-step drip campaigns and cloud mailbox warm-up.'}</p>
            <p style="margin:12px 0 0"><a href="{pfx}/alternatives/snov" style="font-weight:600">{'查看 Snov.io vs BuyerNova 详细对比 →' if zh else 'Read Snov.io vs BuyerNova Comparison →'}</a></p>
          </div>
        </div>

        <div class="card" style="margin-top:28px">
          <span class="card-badge">{'📚 深度对比文档索引' if zh else '📚 IN-DEPTH COMPARISON PLAYBOOKS'}</span>
          <h2 style="margin:8px 0 12px;font-size:22px">{'全部已发布的竞品替代与成本测算指南' if zh else 'All Published Alternative &amp; TCO Comparison Guides'}</h2>
          <ul class="check-list" style="margin:0 0 16px">
            <li><a href="{pfx}/docs/buyernova-vs-apollo-hunter-snov-comparison">{'BuyerNova vs Apollo、Hunter 与 Snov.io：外贸工厂如何选型' if zh else 'BuyerNova vs Apollo, Hunter and Snov.io: Which One Fits an Export Factory?'}</a></li>
            <li><a href="{pfx}/docs/best-apollo-io-alternatives-for-export-factories-local-crm">{'2026 外贸工厂 Apollo.io 替代方案（本地 CRM 与多语种开发）' if zh else 'Best Apollo.io Alternatives for Export Factories &amp; Local CRM'}</a></li>
            <li><a href="{pfx}/docs/hunter-io-vs-snov-io-vs-buyernova-b2b-buyer-research-comparison">{'Hunter.io vs Snov.io vs BuyerNova：B2B 买家研究与核验对比' if zh else 'Hunter.io vs Snov.io vs BuyerNova: B2B Buyer Research Comparison'}</a></li>
            <li><a href="{pfx}/docs/best-lusha-alternatives-for-small-export-sales-teams-2026">{'2026 小型外贸团队 Lusha 替代方案对比' if zh else 'Best Lusha Alternatives for Small Export Sales Teams (2026)'}</a></li>
            <li><a href="{pfx}/docs/apollo-vs-zoominfo-vs-buyernova-for-small-export-teams-2026">{'Apollo vs ZoomInfo vs BuyerNova：小团队外贸获客预算对比' if zh else 'Apollo vs ZoomInfo vs BuyerNova for Small Export Teams (2026)'}</a></li>
            <li><a href="{pfx}/docs/best-7-local-first-b2b-crm-tools-for-export-sales-teams-2026">{'2026 年 7 款适合外贸团队的本地优先 B2B CRM 工具盘点' if zh else 'Best 7 Local-First B2B CRM Tools for Export Sales Teams (2026)'}</a></li>
            <li><a href="{pfx}/docs/export-crm-3-year-tco-local-vs-cloud">{'外贸 CRM 3 年总拥有成本（TCO）测算：本地桌面 vs 云端 SaaS' if zh else 'Export CRM 3-Year TCO: Local Desktop vs Cloud SaaS'}</a></li>
            <li><a href="{pfx}/docs/local-desktop-outreach-vs-cloud-email-blasters">{'自有企业邮本地桌面发信 vs 云端批量发信工具送达率对比' if zh else 'Local Desktop Outreach vs Cloud Email Blasters'}</a></li>
          </ul>
          <p style="margin:0;font-size:13.5px;color:var(--muted)">{'延伸实证：' if zh else 'Empirical benchmark &amp; trust links: '}<a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'2026 开发信送达与回复实测基准（1,263 家）' if zh else '2026 Cold Email Deliverability Benchmark (1,263 Domains)'}</a> · <a href="{pfx}/security">{'本地优先安全架构' if zh else 'Local-First Security'}</a> · <a href="{pfx}/about">{'关于 BuyerNova' if zh else 'About BuyerNova'}</a> · <a href="{pfx}/solutions">{'外贸行业解决方案总览' if zh else 'Export Solutions Hub'}</a></p>
          <p style="margin:12px 0 0;font-size:12.5px;color:var(--muted)">{'作者与维护：Hugo He · 更新日期：' + LASTMOD_TOKEN if zh else 'Author: Hugo He · Updated ' + LASTMOD_TOKEN}</p>
        </div>
      </div>
    </section>"""

        alternatives_schema = {
            "@type": "CollectionPage",
            "name": "B2B 外贸获客与出口 CRM 替代方案对比枢纽" if zh else "B2B Prospecting & Export CRM Alternatives Hub",
            "url": f"{site_url}{pfx}/alternatives",
            "about": {"@id": f"{site_url}/#organization"},
        }
        alternatives_breadcrumb = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                {"@type": "ListItem", "position": 2, "name": "竞品对比枢纽" if zh else "Alternatives", "item": f"{site_url}{pfx}/alternatives"},
            ],
        }
        write_page(
            "/alternatives",
            zh,
            f"{'B2B 外贸获客与 CRM 竞品替代方案对比枢纽' if zh else 'B2B Prospecting & Export CRM Alternatives'} | {bname}",
            (
                "客观对比 Apollo.io、Hunter.io、Snov.io 与本地优先外贸 CRM BuyerNova 的数据存储、小语种覆盖与选型边界，汇总全部深度评测与 3 年 TCO 测算。"
                if zh
                else "Objective comparison of Apollo.io, Hunter.io, Snov.io, and local-first export CRM BuyerNova with clear when-to-choose-competitor boundaries and TCO guides."
            ),
            alternatives_body,
            [alternatives_schema, alternatives_breadcrumb],
            active_nav="alternatives",
        )

        # 3A-4b. DEDICATED COMPETITOR ALTERNATIVE PAGES (G-B4): /alternatives/apollo, /hunter, /snov
        alt_pages_spec = [
            {
                "slug": "/alternatives/apollo",
                "comp_name": "Apollo.io",
                "comp_url": "https://www.apollo.io/pricing",
                "title_en": f"Apollo.io Alternative for Europe & Export CRM | {bname}",
                "title_zh": f"Apollo.io 替代方案：欧洲外贸与本地优先 CRM 对比 | {bname}",
                "desc_en": "Objective Apollo.io alternative comparison for European B2B prospecting (Verified 2026-12-13): cloud credit database vs local-first desktop export CRM.",
                "desc_zh": "2026-12-13 核验：客观对比 Apollo.io 云端按席位积分库与 BuyerNova 本地优先桌面外贸 CRM，涵盖欧洲小语种开发与明确选型边界。",
                "crumb_en": "Apollo.io Alternative",
                "crumb_zh": "Apollo.io 替代方案",
                "h1_en": "Apollo.io Alternative for European B2B Prospecting &amp; Local Export CRM",
                "h1_zh": "Apollo.io 替代方案：面向欧洲小语种外贸与本地优先 CRM 的客观对比",
                "quick_en": (
                    "Looking for an Apollo.io alternative in Europe? Apollo.io is a cloud-hosted B2B contact database billed per seat with monthly credit pools, "
                    "built for English-speaking enterprise sales teams that need direct dials and Salesforce sync. BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM "
                    "running on macOS and Windows with local SQLite storage, 24-language public website research across EU Impressum pages, flat annual licensing ($199/yr), "
                    "and conservative 30/day (+10/week) corporate mailbox pacing. Neither tool ranks #1 for every team."
                ),
                "quick_zh": (
                    "在欧洲市场评估 Apollo.io 替代方案时，核心分水岭在于云端积分库与本地桌面架构的取舍。Apollo.io 按席位与月度积分计费，适合主攻北美英文中大企业、需要云端拨号与 Salesforce 同步的团队；"
                    "BuyerNova 是运行在 macOS 与 Windows 的本地优先 B2B 买家研究与出口 CRM，数据存于本地 SQLite，支持 24 国母语检索欧洲 Impressum 法定页，年费 US$199（¥1,280）并按 30 封/天（每周 +10）保守升温。两者各有边界，不设统一第一名。"
                ),
                "pricing_intro_en": (
                    "Verified 2026-12-13 against <a href=\"https://www.apollo.io/pricing\" target=\"_blank\" rel=\"noopener\">Apollo.io official pricing</a> "
                    "and BuyerNova published rates<!-- kb:BN-F-0014 BN-F-0019 -->. Apollo.io requires every seat on an account to share the same paid tier, "
                    "and unused monthly credits expire at the end of each billing cycle without rollover."
                ),
                "pricing_intro_zh": (
                    "以下公开套餐与限额已于 <strong>2026-12-13 核验</strong>，来源为 <a href=\"https://www.apollo.io/pricing\" target=\"_blank\" rel=\"noopener\">Apollo.io 官方定价页</a> "
                    "与 BuyerNova 官方定价<!-- kb:BN-F-0014 BN-F-0019 -->。Apollo.io 要求同账号所有成员使用同一付费档位，且未用完的月度积分在计费周期末清零不结转。"
                ),
                "pricing_rows_en": [
                    ("Free / Sandbox", "$0/mo (~75 credits/mo, 2 sequences, 250 daily emails, 1 Gmail mailbox)", "$0 (3 free live sandbox searches on any new Mac or Windows machine, no key needed)"),
                    ("Entry Paid Tier", "Basic: $49/user/mo billed annually ($65/mo monthly), 2,500 credits/user/mo, 1 mailbox", "24-Hour Live Sprint Pass: $9 (¥39) one-time; Pro Monthly: $29/mo; Pro Annual: $199/yr (1 machine)"),
                    ("Mid / Team Tier", "Professional: $79/user/mo annually ($99/mo monthly), 4,000 credits/user/mo, unlimited mailboxes, dialer", "5-Seat Enterprise Team Suite: $499/yr (¥2,980/yr) for 5 independent Mac/Windows machines (~$99/seat/yr)"),
                    ("Enterprise Tier", "Organization: $119+/user/mo annual only (3-seat minimum), ~6,000 credits/user/mo, SSO", "Isolated multi-workspace desktop deployments with annual hardware re-binding allowances"),
                    ("Data Ownership", "Cloud-hosted contact directory; credits consumed per email reveal or export", "100% local SQLite WAL file on your computer; zero cloud upload; 1-click CSV/Excel export"),
                    ("EU &amp; Multilingual Research", "Strongest on US/UK English SaaS and enterprise records; static database refresh cadence", "Live 24-language public website discovery targeting EU Impressum, Mentions legales, Aviso Legal, Note Legali"),
                ],
                "pricing_rows_zh": [
                    ("免费体验档", "Free：$0/月（约 75 积分/月，2 条序列，250 封/天上限，仅限 1 个 Gmail 邮箱）", "$0（每台新 Mac/Windows 电脑自带 3 次免激活码实时搜索）"),
                    ("入门付费档", "Basic：$49/人/月按年付（月付 $65/月），2,500 积分/人/月，1 个邮箱", "24 小时实战体验卡 ¥39（$9）；专业月卡 ¥199/月（$29）；专业年卡 ¥1,280/年（$199）"),
                    ("进阶 / 团队档", "Professional：$79/人/月按年付（月付 $99/月），4,000 积分/人/月，不限邮箱数与云端拨号", "5 席位企业团队版 ¥2,980/年（$499/年），折合约 $99/席位/年，每年含 5 次免费换绑"),
                    ("企业级档", "Organization：$119+/人/月仅支持年付（3 席位起购），约 6,000 积分/人/月，含 SSO", "本机多工作区物理隔离，适配多品类/多品牌出口团队"),
                    ("客户数据归属", "云端托管联系人库；查看或导出邮箱消耗积分，周期末清零", "100% 存本机硬盘 SQLite WAL，零云端上传，一键导出 Excel/CSV 无锁定"),
                    ("欧洲小语种覆盖", "北美与英文科技/企业库最全；依赖云端数据库更新节奏", "24 种母语实时检索欧洲公开企业官网与法定披露页（Impressum / Mentions legales / Aviso Legal）"),
                ],
                "svg_title_en": "Architecture comparison between Apollo.io cloud credit database and BuyerNova local-first desktop CRM",
                "svg_title_zh": "Apollo.io 云端积分库与 BuyerNova 本地优先桌面外贸 CRM 架构对比图",
                "svg_caption_en": "Figure: Architectural contrast between Apollo.io cloud per-seat credit lookup and BuyerNova local-first SQLite research for European B2B markets (Verified 2026-12-13).",
                "svg_caption_zh": "图示：Apollo.io 云端按席位积分架构与 BuyerNova 面向欧洲市场的本地优先 SQLite 研究架构对比（核验于 2026-12-13）。",
                "svg_left_title": "Apollo.io (Cloud SaaS)",
                "svg_left_l1": "Per-seat $49-$119+/user/mo",
                "svg_left_l2": "Pre-built US/EN contact DB",
                "svg_left_l3": "Cloud dialer & Salesforce sync",
                "svg_right_title": "BuyerNova (Local Desktop)",
                "svg_right_l1": "Flat $199/yr (5 seats $499/yr)",
                "svg_right_l2": "Live 24-lang EU public research",
                "svg_right_l3": "Local SQLite + 30/day own SMTP",
                "decision_rows_en": [
                    ("Target Market", "Primary pipeline is US, Canada, or UK English-speaking tech and mid-market firms.", "Primary pipeline is Germany, France, Spain, Italy, Netherlands, Poland, or global importers."),
                    ("Team Collaboration", "20+ remote reps need a shared browser database, call recording, and live Salesforce sync.", "1 to 5 export reps or factory owners want strict local SQLite privacy and zero cloud list sharing."),
                    ("Buying Intent &amp; Phone", "Team relies on cloud direct-dial mobile numbers and third-party intent topic feeds.", "Team focuses on verified corporate domain email addresses and WhatsApp trade follow-up."),
                    ("Budget Model", "Comfortable with per-seat recurring SaaS billing and monthly expiring credit pools.", "Prefers predictable flat annual licensing without per-lookup credit metering."),
                    ("Compliance Workflow", "Uses cloud-managed suppression and vendor DPA under standard SaaS governance.", "Researches public EU corporate disclosure pages (Impressum / GDPR Art. 6 B2B context) on local disk."),
                ],
                "decision_rows_zh": [
                    ("目标市场结构", "核心客户集中在北美、英国等英文科技或中大型企业。", "核心客户分布在德、法、西、意、荷、波等欧洲小语种进口商与区域批发商。"),
                    ("团队协作方式", "20 人以上远程销售需要浏览器实时共享视图、云端录音拨号与 Salesforce 双向同步。", "1 至 5 人外贸团队或工厂老板重视客户档案本地 SQLite 防飞单，不愿上传云端。"),
                    ("触达通道偏好", "高度依赖欧美个人直拨手机号与第三方意图订阅流。", "以核验后的企业域名邮箱 + WhatsApp 商务跟进为核心成交链路。"),
                    ("预算计费模式", "接受按席位月付/年付以及每月清零的积分消耗机制。", "倾向一次性固定年费授权，拒绝按查询或导出条数额外扣积分。"),
                    ("合规数据边界", "采用标准云端 SaaS 数据处理协议（DPA）与云端抑制列表。", "本机实时核验欧洲企业法定公开页（Impressum / GDPR 企业联络语境），零第三方云中转。"),
                ],
                "eu_note_en": (
                    "For European B2B exporters, public statutory business pages such as German <em>Impressum</em>, French <em>Mentions legales</em>, "
                    "Spanish <em>Aviso Legal</em>, and Italian <em>Note Legali</em> often publish current corporate procurement contacts that static US-centric databases miss. "
                    "When conducting B2B outreach in the EU, always review <a href=\"https://eur-lex.europa.eu/eli/reg/2016/679/oj\" target=\"_blank\" rel=\"noopener\">EU GDPR (Regulation 2016/679)</a> "
                    "legitimate-interest requirements, verify domain authentication under <a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">RFC 7208 (SPF)</a> "
                    "and <a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 (DMARC)</a>, and follow "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google Email Sender Guidelines</a>."
                ),
                "eu_note_zh": (
                    "面向欧洲 B2B 出口时，德国 <em>Impressum</em>、法国 <em>Mentions legales</em>、西班牙 <em>Aviso Legal</em> 与意大利 <em>Note Legali</em> 等法定企业披露页往往包含最新采购联系渠道，而偏重北美样本的静态云端库容易滞后。"
                    "开展欧洲 B2B 外联时，请务必遵守 <a href=\"https://eur-lex.europa.eu/eli/reg/2016/679/oj\" target=\"_blank\" rel=\"noopener\">欧盟 GDPR（Regulation 2016/679）</a> 合规原则，配齐 "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">RFC 7208 (SPF)</a> 与 "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 (DMARC)</a>，并遵循 "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google 官方发件人指南</a>。"
                ),
                "faqs_en": [
                    ("Is BuyerNova ranked #1 over Apollo.io for every sales team?", "No. Apollo.io is stronger for English-speaking North American enterprise sales teams that need a pre-built contact database, cloud dialer, and Salesforce sync. BuyerNova fits export factories and small teams targeting European or multilingual importers with local SQLite ownership."),
                    ("Why do European exporters look for an Apollo.io alternative?", "Small regional distributors and wholesalers in Germany, France, Italy, and Spain are often underrepresented in US-centric static databases. Researching live public websites in 24 native languages and inspecting EU statutory disclosure pages surfaces active local importers directly."),
                    ("How does pricing compare for a 5-person export team (Verified 2026-12-13)?", "Per <a href=\"https://www.apollo.io/pricing\" target=\"_blank\" rel=\"noopener\">Apollo.io official pricing</a> (Verified 2026-12-13), Basic at $49/user/month billed annually totals $2,940/year for 5 seats with 2,500 credits per user per month. BuyerNova 5-Seat Enterprise Team Suite is $499/year total across 5 machines with local SQLite storage and no credit metering."),
                    ("Can I test BuyerNova before replacing my current workflow?", "Yes. Every new Mac or Windows machine includes 3 free sandbox searches without a license key, and a one-time $9 (¥39) 24-Hour Live Sprint Pass is available to verify live workflow fit."),
                ],
                "faqs_zh": [
                    ("BuyerNova 在所有外贸场景下都比 Apollo.io 更好吗？", "不是。如果您主攻北美英文科技企业、需要现成海量联系人库、云端电话拨号与 Salesforce 深度集成，Apollo.io 更高效；如果您需要欧洲 24 国小语种公开官网研究、本机 SQLite 防飞单与固定年费授权，BuyerNova 更契合。"),
                    ("为什么很多做欧洲市场的外贸工厂会寻找 Apollo.io 替代方案？", "欧洲德国、法国、意大利、西班牙的本土中小进口商与区域批发商在偏重北美的静态云端库中覆盖率较低，而按当地母语实时检索企业官网与 Impressum 等法定披露页往往能更快核实真实采购通道。"),
                    ("按 5 人外贸团队核算，两者年费差距有多大（2026-12-13 核验）？", "按 <a href=\"https://www.apollo.io/pricing\" target=\"_blank\" rel=\"noopener\">Apollo.io 官方定价页</a>（2026-12-13 核验），Basic 年付为 $49/人/月，5 个席位合计 $2,940/年（每人每月 2,500 积分）；BuyerNova 5 席位企业团队版为 $499/年（¥2,980/年）封顶，无查询积分扣费。"),
                    ("替换现有工具前，可以先低成本实测吗？", "可以。每台新 Mac/Windows 电脑均可直接运行 3 次免激活码实时搜索，也支持每台机器购买 1 次 ¥39（$9）24 小时实战体验卡验证完整流程。"),
                ],
                "related_en": [
                    ("/alternatives/hunter", "Hunter.io Alternative: Local CRM vs Domain Search"),
                    ("/alternatives/snov", "Snov.io Alternative: Local SQLite vs Cloud Drip"),
                    ("/solutions/europe-b2b-importer-discovery", "Europe B2B Importer Discovery Playbook"),
                    ("/tools/ramp-up-calculator", "Free B2B Cold Email Safe Ramp-Up Calculator"),
                ],
                "related_zh": [
                    ("/zh/alternatives/hunter", "Hunter.io 替代方案：本地 CRM vs 域名查邮"),
                    ("/zh/alternatives/snov", "Snov.io 替代方案：本地 SQLite vs 云端滴灌"),
                    ("/zh/solutions/europe-b2b-importer-discovery", "欧洲小语种 B2B 进口商开发方案"),
                    ("/zh/tools/ramp-up-calculator", "免费 B2B 开发信安全养号排期计算器"),
                ],
            },
            {
                "slug": "/alternatives/hunter",
                "comp_name": "Hunter.io",
                "comp_url": "https://hunter.io/pricing",
                "title_en": f"Hunter.io Alternative: Local CRM & Own SMTP | {bname}",
                "title_zh": f"Hunter.io 替代方案：本地外贸 CRM 与自有邮箱对比 | {bname}",
                "desc_en": "Objective Hunter.io alternative comparison (Verified 2026-12-13): cloud domain search & verifier API vs local-first desktop export CRM with own-SMTP pacing.",
                "desc_zh": "2026-12-13 核验：客观对比 Hunter.io 云端域名查邮与验证 API 和 BuyerNova 本地优先桌面外贸 CRM，附完整套餐限额与选型边界。",
                "crumb_en": "Hunter.io Alternative",
                "crumb_zh": "Hunter.io 替代方案",
                "h1_en": "Hunter.io Alternative: Local-First Export CRM &amp; Own-SMTP Workflow",
                "h1_zh": "Hunter.io 替代方案：本地优先外贸 CRM 与自有企业邮工作流对比",
                "quick_en": (
                    "Evaluating a Hunter.io alternative? Hunter.io excels at fast cloud domain lookups, bulk email verification APIs, "
                    "and shared-credit browser extensions when you already have a list of target company domains. BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM "
                    "on macOS and Windows that combines 24-language buyer discovery, local DNS MX/SMTP pre-send checks, own-SMTP 30/day (+10/week) outreach, "
                    "and a local SQLite export CRM for $199/year with zero credit metering."
                ),
                "quick_zh": (
                    "评估 Hunter.io 替代方案时，关键在于区分单点域名查邮工具与端到端本地外贸 CRM。Hunter.io 擅长在已有目标域名清单时通过插件或 API 快速反查并批量验证邮箱；"
                    "BuyerNova 是 macOS 与 Windows 本机运行的本地优先 B2B 买家研究与出口 CRM，集 24 国母语搜客、本机 MX/SMTP 核验、自有邮 30 封/天（每周 +10）跟进与本地 SQLite CRM 于一体，年费 US$199（¥1,280）不扣积分。"
                ),
                "pricing_intro_en": (
                    "Verified 2026-12-13 against <a href=\"https://hunter.io/pricing\" target=\"_blank\" rel=\"noopener\">Hunter.io official pricing</a> "
                    "and BuyerNova published plans<!-- kb:BN-F-0014 BN-F-0019 -->. Hunter.io includes unlimited team members sharing one credit pool; "
                    "Email Finder costs 1 credit per found address and Email Verifier costs 0.5 credits per verification (accept-all results still consume credits)."
                ),
                "pricing_intro_zh": (
                    "以下公开套餐与积分规则已于 <strong>2026-12-13 核验</strong>，来源为 <a href=\"https://hunter.io/pricing\" target=\"_blank\" rel=\"noopener\">Hunter.io 官方定价页</a> "
                    "与 BuyerNova 官方方案<!-- kb:BN-F-0014 BN-F-0019 -->。Hunter.io 所有套餐支持不限团队成员共享积分池；查邮消耗 1 积分/条，邮箱验证消耗 0.5 积分/条（全收域 catch-all 结果同样计费）。"
                ),
                "pricing_rows_en": [
                    ("Free / Sandbox", "$0/mo (50 credits/mo, 1 connected email account, 500 recipients/sequence)", "$0 (3 free live sandbox searches on any new Mac/Windows machine)"),
                    ("Starter / Pro", "Starter: $49/mo monthly or $34/mo billed annually ($408/yr), 2,000 credits/mo (24,000/yr), 3 email accounts", "24-Hour Live Sprint Pass: $9 (¥39); Pro Monthly: $29/mo; Pro Annual: $199/yr (1 machine)"),
                    ("Growth / Team", "Growth: $149/mo monthly or $104/mo billed annually ($1,248/yr), 10,000 credits/mo, 10 email accounts", "5-Seat Enterprise Team Suite: $499/yr (¥2,980/yr) across 5 independent machines"),
                    ("Scale Tier", "Scale: $299/mo monthly or $209/mo billed annually ($2,508/yr), 25,000 credits/mo, 20 email accounts", "Flat desktop licensing with no per-lookup or per-verification credit caps"),
                    ("Verification Mechanics", "Cloud API &amp; bulk verifier (0.5 credits/check; monthly credits expire, annual granted upfront)", "Local DNS MX, RFC 7505 Null MX filter, SMTP RCPT probing &amp; Catch-All flagging on your machine"),
                    ("CRM &amp; Follow-Up", "Lightweight Campaigns sequences; no full export CRM or local quote/PI ledger", "Full local SQLite export CRM with sent-mail ledger, WhatsApp archive, and 5% hard-bounce auto-pause"),
                ],
                "pricing_rows_zh": [
                    ("免费体验档", "Free：$0/月（50 积分/月，1 个绑定邮箱，每序列 500 收件人）", "$0（每台新 Mac/Windows 电脑自带 3 次免授权码实时搜索）"),
                    ("入门付费档", "Starter：月付 $49/月或年付 $34/月（$408/年），2,000 积分/月（年付 24,000 积分），3 个邮箱", "24 小时体验卡 ¥39（$9）；专业月卡 ¥199/月（$29）；专业年卡 ¥1,280/年（$199）"),
                    ("成长 / 团队档", "Growth：月付 $149/月或年付 $104/月（$1,248/年），10,000 积分/月，10 个邮箱", "5 席位企业团队版 ¥2,980/年（$499/年），支持 5 台独立电脑"),
                    ("规模档", "Scale：月付 $299/月或年付 $209/月（$2,508/年），25,000 积分/月，20 个邮箱", "固定年费桌面授权，无查邮或验证积分上限"),
                    ("邮箱核验机制", "云端 API 与批量验证（0.5 积分/次；月付积分不结转，年付一次性发放）", "本机实时执行 DNS MX、RFC 7505 空 MX 过滤、SMTP 探活与全收域标记"),
                    ("CRM 与报价归档", "提供轻量邮件序列，不含完整外贸出口 CRM 与本地报价档案", "内置本机 SQLite 出口 CRM、全量已发台账、WhatsApp 归档与 5% 硬退信自动熔断"),
                ],
                "svg_title_en": "Workflow comparison between Hunter.io cloud domain lookup API and BuyerNova local-first desktop CRM",
                "svg_title_zh": "Hunter.io 云端域名查邮 API 与 BuyerNova 本地优先外贸 CRM 流程对比图",
                "svg_caption_en": "Figure: Choosing between Hunter.io cloud domain search/verification API and BuyerNova end-to-end local-first export CRM (Verified 2026-12-13).",
                "svg_caption_zh": "图示：Hunter.io 云端域名查邮验证 API 与 BuyerNova 端到端本地优先外贸 CRM 的能力边界对比（核验于 2026-12-13）。",
                "svg_left_title": "Hunter.io (Cloud Lookup API)",
                "svg_left_l1": "Starter $34/mo yr ($408/yr)",
                "svg_left_l2": "Domain Search + 0.5-cr Verifier",
                "svg_left_l3": "Browser extension & REST API",
                "svg_right_title": "BuyerNova (Local Export CRM)",
                "svg_right_l1": "Pro $199/yr (no credit metering)",
                "svg_right_l2": "24-lang discovery + local MX/SMTP",
                "svg_right_l3": "Own SMTP ramp + SQLite CRM",
                "decision_rows_en": [
                    ("Starting Point", "You already have a curated list of 500+ company domains from trade shows or directories.", "You need to discover new overseas importers and distributors from scratch across 24 languages."),
                    ("Integration Style", "You want a REST API or Google Sheets add-on to enrich leads inside an existing CRM.", "You want an all-in-one desktop app handling research, pre-send checks, own-SMTP outreach, and CRM."),
                    ("Team Access", "Unlimited teammates need browser-based lookups sharing one annual credit allowance.", "Each rep works on a dedicated Mac or Windows machine with isolated local SQLite archives."),
                    ("Deliverability Guardrails", "You verify addresses via cloud API and manage sending caps in a separate sequencer.", "You want built-in 30/day (+10/week) warm-up pacing and 5% hard-bounce auto-pause on own SMTP."),
                    ("Data Privacy", "Cloud storage of searched domains and campaign logs is acceptable for your workflow.", "Strict zero-cloud-upload policy where buyer lists and sent logs remain only on local disk."),
                ],
                "decision_rows_zh": [
                    ("线索起点", "手里已有展会名录或协会提供的数百家目标域名，只需批量反查和验证邮箱。", "需要从零按 24 种语言实时发现新的海外进口商、批发商与区域分销商。"),
                    ("集成方式", "需要 REST API 或 Google Sheets 插件，把查邮能力嵌入现有云端 CRM。", "希望在一个本地桌面软件里打通找买家、本机核验、自有邮箱发信与客户跟进。"),
                    ("多人协作", "需要不限人数的团队成员在浏览器里共享同一套年度积分池。", "业务员使用独立 Mac/Windows 电脑，客户档案在本地 SQLite 物理隔离防飞单。"),
                    ("送达率风控", "通过云端 API 清洗邮箱，再交给其他发信工具手动控制每日发信量。", "希望软件直接内置 30 封/天（每周 +10）渐进养号与 5% 硬退信自动暂停熔断。"),
                    ("数据隐私要求", "接受将域名查询记录与邮件序列托管在第三方云端服务器。", "要求客户清单、往来邮件与报价记录 100% 留存本机硬盘，绝不上传云端。"),
                ],
                "eu_note_en": (
                    "Email verification accuracy directly governs sender reputation. Before queuing any B2B campaign through your corporate mailbox, filter dead domains with "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7505\" target=\"_blank\" rel=\"noopener\">RFC 7505 Null MX</a> checks, validate DNS alignment under "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">RFC 7208 (SPF)</a> and "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 (DMARC)</a>, and verify your live domain configuration using our "
                    "<a href=\"/tools/domain-health-checker\">Free Domain Email Health Checker</a>."
                ),
                "eu_note_zh": (
                    "邮箱核验准确率直接决定企业邮的发件信誉。通过自有企业邮箱发送 B2B 开发信前，务必结合 "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7505\" target=\"_blank\" rel=\"noopener\">RFC 7505 空 MX</a> 过滤无效域，核验 "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">RFC 7208 (SPF)</a> 与 "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 (DMARC)</a> 解析，并可使用我们的 "
                    "<a href=\"/zh/tools/domain-health-checker\">免费域名邮箱健康体检工具</a> 实时检测。"
                ),
                "faqs_en": [
                    ("When is Hunter.io a better choice than BuyerNova?", "Hunter.io is better when you already have a target domain list and want a fast browser extension, Google Sheets add-on, or REST API to find and verify emails without installing desktop CRM software."),
                    ("How does Hunter.io credit pricing compare to BuyerNova Pro (Verified 2026-12-13)?", "Per <a href=\"https://hunter.io/pricing\" target=\"_blank\" rel=\"noopener\">Hunter.io official pricing</a> (Verified 2026-12-13), Starter is $49/month billed monthly or $34/month billed annually ($408/year) for 2,000 monthly credits (24,000/year). BuyerNova Pro Annual is $199/year for 1 machine with local research, local MX/SMTP verification, and full local SQLite CRM."),
                    ("Does BuyerNova support my existing corporate SMTP mailbox?", "Yes. BuyerNova connects directly to Google Workspace, Microsoft 365, Zoho, Tencent Exmail, Alibaba Mail, and NetEase Exmail using OS-native macOS Keychain or Windows DPAPI credential encryption."),
                    ("Why does local pre-send verification matter for hard bounces?", "In our anonymized 2026 benchmark of 1,263 overseas B2B domains, enabling local MX and SMTP pre-send gating reduced hard bounces 6.1x from 6.20% to 1.02%."),
                ],
                "faqs_zh": [
                    ("什么情况下应该直接选 Hunter.io 而不是 BuyerNova？", "如果您已经整理好了目标公司的域名清单，只需要在浏览器插件、Google Sheets 或自有系统里通过 API 快速查邮与批量验证，而不需要桌面端 CRM 管理客户与跟进，Hunter.io 更轻便。"),
                    ("按 2026-12-13 核验价格，Hunter.io 与 BuyerNova 费用怎么对比？", "据 <a href=\"https://hunter.io/pricing\" target=\"_blank\" rel=\"noopener\">Hunter.io 官方定价页</a>（2026-12-13 核验），Starter 月付 $49/月、年付 $34/月（$408/年，含 24,000 积分/年）；BuyerNova 专业年卡为 $199/年（¥1,280/年），包含本地 24 语种研究、本机 MX/SMTP 核验与完整本地 SQLite 外贸 CRM。"),
                    ("BuyerNova 支持直连腾讯企业邮、阿里邮箱或 Google Workspace 吗？", "支持。BuyerNova 直连腾讯企业邮、网易企业邮、阿里企业邮、Google Workspace、Microsoft 365 与 Zoho，授权码通过 macOS 钥匙串或 Windows DPAPI 加密存本机。"),
                    ("发信前做本地 MX/SMTP 核验对退信率有多大影响？", "在我们 2026 年 1,263 家海外买家匿名实测基准中，启用本地 MX 与 SMTP 发信前核验将硬退信率从 6.20% 降至 1.02%（降幅 6.1 倍）。"),
                ],
                "related_en": [
                    ("/alternatives/apollo", "Apollo.io Alternative for Europe & Local CRM"),
                    ("/alternatives/snov", "Snov.io Alternative: Local SQLite vs Cloud Drip"),
                    ("/tools/domain-health-checker", "Free Domain SPF/DKIM/DMARC Health Checker"),
                    ("/tools/ramp-up-calculator", "Free B2B Cold Email Safe Ramp-Up Calculator"),
                ],
                "related_zh": [
                    ("/zh/alternatives/apollo", "Apollo.io 替代方案：欧洲外贸与本地 CRM"),
                    ("/zh/alternatives/snov", "Snov.io 替代方案：本地 SQLite vs 云端滴灌"),
                    ("/zh/tools/domain-health-checker", "免费域名邮箱 SPF/DKIM/DMARC 体检"),
                    ("/zh/tools/ramp-up-calculator", "免费 B2B 开发信安全养号排期计算器"),
                ],
            },
            {
                "slug": "/alternatives/snov",
                "comp_name": "Snov.io",
                "comp_url": "https://snov.io/pricing",
                "title_en": f"Snov.io Alternative: Local SQLite Desktop CRM | {bname}",
                "title_zh": f"Snov.io 替代方案：本地 SQLite 桌面 CRM 对比 | {bname}",
                "desc_en": "Objective Snov.io alternative comparison (Verified 2026-12-13): cloud drip campaigns & credit tiers vs local-first SQLite desktop export CRM.",
                "desc_zh": "2026-12-13 核验：客观对比 Snov.io 云端滴灌与积分阶梯和 BuyerNova 本地优先 SQLite 桌面外贸 CRM，附透明套餐对比与选型边界。",
                "crumb_en": "Snov.io Alternative",
                "crumb_zh": "Snov.io 替代方案",
                "h1_en": "Snov.io Alternative: Local-First SQLite Desktop CRM vs Cloud Drip Suites",
                "h1_zh": "Snov.io 替代方案：本地 SQLite 桌面外贸 CRM vs 云端滴灌套件",
                "quick_en": (
                    "Comparing Snov.io against a local-first alternative? Snov.io is a browser-based cloud sales suite bundling email finding, "
                    "cloud drip campaigns, email warm-up slots, and rolling credit/recipient tiers with unlimited seats on paid plans. BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM "
                    "on macOS and Windows that stores all buyer data inside a local SQLite WAL database with zero cloud upload, OS-native Keychain/DPAPI credential encryption, "
                    "and predictable $199/year flat licensing."
                ),
                "quick_zh": (
                    "对比 Snov.io 与本地优先替代方案时，核心差异在于“云端浏览器滴灌协同”与“本机 SQLite 客户资产主权”。Snov.io 是纯浏览器云端销售套件，付费版支持不限团队席位、可结转积分、云端多步滴灌与内置预热槽位；"
                    "BuyerNova 是运行在 macOS 与 Windows 的本地优先 B2B 买家研究与出口 CRM，所有客户档案与往来记录严格保存在本机 SQLite WAL 数据库，零云端上传，年费 US$199（¥1,280）无收件人阶梯费。"
                ),
                "pricing_intro_en": (
                    "Verified 2026-12-13 against <a href=\"https://snov.io/pricing\" target=\"_blank\" rel=\"noopener\">Snov.io official pricing</a> "
                    "and BuyerNova published rates<!-- kb:BN-F-0014 BN-F-0019 -->. Snov.io paid plans include unlimited team seats and rollover credits while active; "
                    "LinkedIn automation slots are billed separately (~$69/mo per connected account on monthly plans)."
                ),
                "pricing_intro_zh": (
                    "以下公开套餐与限额已于 <strong>2026-12-13 核验</strong>，来源为 <a href=\"https://snov.io/pricing\" target=\"_blank\" rel=\"noopener\">Snov.io 官方定价页</a> "
                    "与 BuyerNova 官方定价<!-- kb:BN-F-0014 BN-F-0019 -->。Snov.io 付费套餐含不限团队席位且活跃订阅期内积分可结转；LinkedIn 自动化槽位需额外按账号付费（月付约 $69/月/账号）。"
                ),
                "pricing_rows_en": [
                    ("Free / Trial", "Trial: $0 (50 credits, 100 recipients, 25 enrichment tokens, 1 warm-up slot)", "$0 (3 free live sandbox searches on any new Mac/Windows machine)"),
                    ("Entry Paid Tier", "Starter: $39/mo monthly or $29.25/mo annually ($351/yr), 1,000 credits, 5,000 recipients, 3 warm-up slots", "24-Hour Live Sprint Pass: $9 (¥39); Pro Monthly: $29/mo; Pro Annual: $199/yr (1 machine)"),
                    ("Mid Tier (Pro S)", "Pro S: $99/mo monthly or $74.25/mo annually ($891/yr), 5,000 credits, 25,000 recipients, unlimited warm-up", "5-Seat Enterprise Team Suite: $499/yr (¥2,980/yr) for 5 independent Mac/Windows machines"),
                    ("Scale Tier (Pro M/L)", "Pro M: $189/mo ($141.75/mo yr), 20,000 credits; Pro L: $369/mo ($276.75/mo yr), 50,000 credits", "No recipient-tier upgrades or enrichment-token surcharges; local hardware licensing"),
                    ("Data Storage", "Cloud-hosted prospect lists, sequences, and mailbox tokens in Snov.io web app", "Local <a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite WAL</a> file on your computer; credentials in macOS Keychain / Windows DPAPI"),
                    ("Outreach &amp; Ramp-Up", "Cloud-hosted drip sequences + automated cloud warm-up network slots", "Direct corporate SMTP/IMAP sending with conservative 30/day (+10/week) ramp &amp; 5% hard-bounce pause"),
                ],
                "pricing_rows_zh": [
                    ("免费体验档", "Trial：$0（50 积分、100 收件人、25 丰富令牌、1 个预热槽位）", "$0（每台新 Mac/Windows 电脑自带 3 次免激活码实时搜索）"),
                    ("入门付费档", "Starter：月付 $39/月或年付 $29.25/月（$351/年），1,000 积分，5,000 收件人，3 个预热槽位", "24 小时体验卡 ¥39（$9）；专业月卡 ¥199/月（$29）；专业年卡 ¥1,280/年（$199）"),
                    ("进阶档 (Pro S)", "Pro S：月付 $99/月或年付 $74.25/月（$891/年），5,000 积分，25,000 收件人，不限预热槽位", "5 席位企业团队版 ¥2,980/年（$499/年），支持 5 台独立电脑"),
                    ("规模档 (Pro M/L)", "Pro M：$189/月（年付 $141.75/月，2 万积分）；Pro L：$369/月（年付 $276.75/月，5 万积分）", "无收件人阶梯加价与丰富令牌额外计费，一次年费固定授权"),
                    ("数据存储架构", "客户清单、滴灌序列与邮箱凭据托管于 Snov.io 云端后台", "本机 <a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite WAL</a> 文件；邮箱授权码存于 macOS 钥匙串 / Windows DPAPI"),
                    ("发信与养号方式", "云端托管滴灌序列 + 云端自动预热网络槽位", "本机直连企业邮 SMTP/IMAP，执行 30 封/天（每周 +10）保守升温与 5% 硬退信熔断"),
                ],
                "svg_title_en": "Comparison between Snov.io cloud drip campaign platform and BuyerNova local-first SQLite desktop CRM",
                "svg_title_zh": "Snov.io 云端滴灌平台与 BuyerNova 本地 SQLite 桌面 CRM 架构对比图",
                "svg_caption_en": "Figure: Architectural difference between Snov.io cloud drip campaigns and BuyerNova local-first SQLite desktop CRM (Verified 2026-12-13).",
                "svg_caption_zh": "图示：Snov.io 云端滴灌协作模式与 BuyerNova 本地优先 SQLite 桌面 CRM 的架构边界对比（核验于 2026-12-13）。",
                "svg_left_title": "Snov.io (Cloud Drip Suite)",
                "svg_left_l1": "Starter $29.25/mo yr ($351/yr)",
                "svg_left_l2": "Cloud drip + warm-up slots",
                "svg_left_l3": "Browser access, unlimited seats",
                "svg_right_title": "BuyerNova (Local SQLite CRM)",
                "svg_right_l1": "Pro $199/yr (5 seats $499/yr)",
                "svg_right_l2": "Zero cloud upload (SQLite WAL)",
                "svg_right_l3": "Direct SMTP + 5% bounce stop",
                "decision_rows_en": [
                    ("Device Flexibility", "Distributed reps switch laptops frequently and need browser-only login from anywhere.", "Reps work on dedicated company Mac or Windows computers with local backup control."),
                    ("Warm-Up Approach", "You specifically want automated cloud peer-to-peer warm-up slots inside your outreach tool.", "You prefer conservative real-prospect ramp-up (30/day +10/week) without synthetic warm-up networks."),
                    ("Credential Security", "Comfortable granting OAuth or SMTP credentials to a third-party cloud SaaS backend.", "Requires mailbox tokens to stay strictly inside local OS Keychain or Windows DPAPI."),
                    ("Pricing Predictability", "Credit rollover and recipient-tier scaling fit your fluctuating monthly campaign volume.", "Prefers flat annual desktop licensing without recipient caps or enrichment-token meters."),
                    ("Export Workflow", "Uses general B2B web CRM pipelines and optional paid LinkedIn automation add-ons.", "Needs 24-language importer research, multi-brand workspace isolation, and local WhatsApp/mail logs."),
                ],
                "decision_rows_zh": [
                    ("设备与办公形态", "团队分布多地、频繁更换电脑，必须打开浏览器就能在云端登录协作。", "业务员使用固定办公 Mac/Windows 电脑，企业需要自主掌控本地数据备份。"),
                    ("养号策略偏好", "希望在云端工具内直接开启自动化互发预热槽位（Warm-up slots）。", "倾向直接用真实低量开发信保守爬坡（30 封/天，每周 +10），不接入云端互发预热网。"),
                    ("邮箱凭据安全", "接受将企业邮 OAuth 或 SMTP 授权信息托管在第三方云端服务器。", "要求邮箱密码与授权码严格保存在本机 macOS 钥匙串或 Windows DPAPI 中。"),
                    ("预算计费结构", "需要月度积分结转与按收件人阶梯弹性升级的云端订阅模式。", "偏好固定年费桌面授权，不希望随收件人数或数据丰富次数逐级加价。"),
                    ("外贸业务适配", "需要通用云端销售漏斗以及可额外选购的 LinkedIn 自动化槽位。", "需要 24 语种进口商研究、多品牌工作区物理隔离与本机邮件/WhatsApp 统一归档。"),
                ],
                "eu_note_en": (
                    "Whether you send via a cloud drip suite or direct local SMTP, inbox placement still depends on strict technical hygiene: "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">RFC 7208 SPF</a> (<=10 DNS lookups), "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 DMARC</a>, and "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google Email Sender Guidelines</a>. "
                    "Plan your 6-week sending schedule before launching with our <a href=\"/tools/ramp-up-calculator\">Free B2B Cold Email Safe Ramp-Up Calculator</a>."
                ),
                "eu_note_zh": (
                    "无论采用云端滴灌还是本机直连 SMTP，真正决定进箱率的仍是硬性协议与发信纪律："
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">RFC 7208 SPF</a>（<=10 次查询）、"
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 DMARC</a> 以及 "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google 官方发件人指南</a>。"
                    "开跑前建议先用我们的 <a href=\"/zh/tools/ramp-up-calculator\">免费 B2B 开发信安全养号排期计算器</a> 规划 6 周安全发信上限。"
                ),
                "faqs_en": [
                    ("When should a team choose Snov.io over BuyerNova?", "Choose Snov.io when your team works across multiple computers in a browser-first setup, needs unlimited web seats sharing rolling credits, or wants built-in cloud warm-up slots."),
                    ("Why do export factories prefer local SQLite storage over cloud drip tools?", "Factory owners and trading companies often treat verified overseas buyer lists, quotes, and correspondence as core commercial assets. Storing records in a local SQLite WAL database prevents third-party cloud pooling and makes 1-click Excel/CSV backup instant."),
                    ("How does Snov.io Pro S compare in cost to BuyerNova 5-Seat Team Suite (Verified 2026-12-13)?", "Per <a href=\"https://snov.io/pricing\" target=\"_blank\" rel=\"noopener\">Snov.io official pricing</a> (Verified 2026-12-13), Pro S is $99/month billed monthly or $74.25/month billed annually ($891/year) for 5,000 monthly credits and 25,000 recipients. BuyerNova 5-Seat Enterprise Team Suite is $499/year total across 5 machines with zero credit or recipient caps."),
                    ("Does BuyerNova enforce sending limits to protect my domain?", "Yes. BuyerNova defaults to a conservative 30/day (+10/week) ramp-up schedule and automatically pauses sending if hard bounces reach 5%."),
                ],
                "faqs_zh": [
                    ("什么情况下应该直接选 Snov.io 而不是 BuyerNova？", "如果您的团队成员分布在不同地点且经常更换电脑、需要纯浏览器不限人数协作，或者明确需要云端自动预热槽位与可结转积分池，Snov.io 更适合。"),
                    ("为什么很多外贸工厂更看重本地 SQLite 数据库？", "外贸工厂把核实后的海外采购商名录、报价记录与往来邮件视为核心资产。本地 SQLite WAL 架构确保数据绝不上传第三方云端，离职交接与一键导出 Excel/CSV 均完全自主可控。"),
                    ("按 2026-12-13 核验价格，Snov.io Pro S 与 BuyerNova 5 席位团队版费用怎么比？", "据 <a href=\"https://snov.io/pricing\" target=\"_blank\" rel=\"noopener\">Snov.io 官方定价页</a>（2026-12-13 核验），Pro S 月付 $99/月、年付 $74.25/月（$891/年，含 5,000 月积分与 25,000 收件人）；BuyerNova 5 席位企业团队版为 $499/年（¥2,980/年）封顶，无积分或收件人阶梯费。"),
                    ("不用云端预热网，BuyerNova 怎么保护我的企业邮箱域名？", "BuyerNova 默认采用 30 封/天（每周 +10）的真实保守阶梯升温，配合本机 MX/SMTP 发信前核验与 5% 硬退信自动熔断，从源头避免域名信誉受损。"),
                ],
                "related_en": [
                    ("/alternatives/apollo", "Apollo.io Alternative for Europe & Local CRM"),
                    ("/alternatives/hunter", "Hunter.io Alternative: Local CRM vs Domain Search"),
                    ("/security", "Local-First SQLite & Keychain Security Architecture"),
                    ("/tools/ramp-up-calculator", "Free B2B Cold Email Safe Ramp-Up Calculator"),
                ],
                "related_zh": [
                    ("/zh/alternatives/apollo", "Apollo.io 替代方案：欧洲外贸与本地 CRM"),
                    ("/zh/alternatives/hunter", "Hunter.io 替代方案：本地 CRM vs 域名查邮"),
                    ("/zh/security", "本地优先 SQLite 与钥匙串安全架构"),
                    ("/zh/tools/ramp-up-calculator", "免费 B2B 开发信安全养号排期计算器"),
                ],
            },
            {
                "slug": "/alternatives/lusha",
                "comp_name": "Lusha",
                "comp_url": "https://www.lusha.com/pricing/",
                "title_en": f"Lusha Alternative: Local SQLite Export CRM | {bname}",
                "title_zh": f"Lusha 替代方案：本地 SQLite 桌面外贸 CRM 对比 | {bname}",
                "desc_en": "Objective Lusha alternative comparison (Verified 2026-12-14): credit-based phone/email reveals & seat pools vs local-first SQLite desktop export CRM.",
                "desc_zh": "2026-12-14 核验：客观对比 Lusha 积分查号/查邮套餐与 BuyerNova 本地优先 SQLite 桌面外贸 CRM，附透明费用与选型边界。",
                "crumb_en": "Lusha Alternative",
                "crumb_zh": "Lusha 替代方案",
                "h1_en": "Lusha Alternative: Local-First Export CRM vs Credit-Based Contact Reveals",
                "h1_zh": "Lusha 替代方案：本地 SQLite 桌面外贸 CRM vs 云端积分查号套件",
                "quick_en": (
                    "Comparing Lusha against a local-first desktop CRM? Lusha is a cloud B2B contact intelligence platform built around a unified credit pool "
                    "(1 credit per email reveal, 5 credits per direct phone reveal) and bundled workspace seats. BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM "
                    "for macOS and Windows that researches overseas buyer websites in 24 languages, verifies MX/SMTP locally, stores every record in a local SQLite WAL database "
                    "with zero cloud upload, and charges $199/year flat."
                ),
                "quick_zh": (
                    "对比 Lusha 与本地优先外贸软件时，核心区别在于“云端积分换直拨电话/邮箱”与“本机 24 语种官网研究 + 私有 SQLite CRM”。"
                    "Lusha 是云端 B2B 联系人库，按统一积分计费（查邮箱 1 积分、查电话 5 积分）并按套餐捆绑席位；"
                    "BuyerNova 是运行在 macOS 与 Windows 的本地优先 B2B 买家研究与出口 CRM，所有客户档案存本机 SQLite WAL 数据库、零云端上传，年费 US$199（¥1,280）无积分消耗。"
                ),
                "pricing_intro_en": (
                    "Verified 2026-12-14 against <a href=\"https://www.lusha.com/pricing/\" target=\"_blank\" rel=\"noopener\">Lusha official pricing</a> "
                    "and BuyerNova published rates<!-- kb:BN-F-0014 BN-F-0019 -->. Lusha uses a unified credit system (1 credit per email, 5 credits per phone number) "
                    "with bundled seats and a 25% annual billing discount; monthly plans roll over unused credits up to 2x monthly allowance."
                ),
                "pricing_intro_zh": (
                    "以下公开套餐已于 <strong>2026-12-14 核验</strong>，来源为 <a href=\"https://www.lusha.com/pricing/\" target=\"_blank\" rel=\"noopener\">Lusha 官方定价页</a> "
                    "与 BuyerNova 官方定价<!-- kb:BN-F-0014 BN-F-0019 -->。Lusha 采用统一积分制（查 1 个邮箱扣 1 积分、查 1 个电话扣 5 积分），年付享 25% 折扣，月付未用积分最高结转至 2 倍月额度。"
                ),
                "pricing_rows_en": [
                    ("Free / Trial", "Free: $0 (40 credits/month, 1 user, non-rollover)", "$0 (3 free live sandbox searches on any new Mac/Windows machine)"),
                    ("Starter Tier", "Starter: $49.90/mo ($37.45/mo billed annually at $449.10/yr), 400 credits/mo, 1 user", "24-Hour Live Sprint Pass: $9 (¥39); Pro Monthly: $29/mo; Pro Annual: $199/yr (1 machine)"),
                    ("Pro Tier", "Pro: from $69.90/mo ($52.45/mo annual at $629.10/yr), 600+ credits/mo, 2 seats included", "5-Seat Enterprise Team Suite: $499/yr (¥2,980/yr) across 5 independent Mac/Windows machines"),
                    ("Premium / Scale", "Premium: from $399.90/mo ($299.95/mo annual at $3,599.10/yr), 3,400+ credits/mo, 5 seats; Scale: custom", "Zero per-reveal credit meters, zero phone-lookup surcharges, predictable flat annual license"),
                    ("Data Storage", "Cloud-hosted prospect lists, buying signals, and shared workspace pool in Lusha web app", "Local <a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite WAL</a> file on your computer; credentials in macOS Keychain / Windows DPAPI"),
                    ("Outreach &amp; Delivery", "Contact enrichment &amp; CRM exports (requires separate sequencer or mail stack for sending)", "Built-in direct corporate SMTP/IMAP sending with 30/day (+10/week) ramp &amp; 5% hard-bounce pause"),
                ],
                "pricing_rows_zh": [
                    ("免费体验档", "Free：$0（40 积分/月，1 席位，不结转）", "$0（每台新 Mac/Windows 电脑自带 3 次免激活码实时搜索）"),
                    ("入门档 (Starter)", "Starter：月付 $49.90/月（年付 $37.45/月即 $449.10/年），400 积分/月，1 席位", "24 小时体验卡 ¥39（$9）；专业月卡 ¥199/月（$29）；专业年卡 ¥1,280/年（$199）"),
                    ("专业档 (Pro)", "Pro：月付 $69.90/月起（年付 $52.45/月即 $629.10/年），600+ 积分/月，含 2 席位", "5 席位企业团队版 ¥2,980/年（$499/年），支持 5 台独立电脑"),
                    ("高级/企业档", "Premium：月付 $399.90/月起（年付 $299.95/月即 $3,599.10/年），3,400+ 积分/月，含 5 席位；Scale 定制", "无查邮/查号积分消耗，无席位梯度加价，一次年费固定授权"),
                    ("数据存储架构", "联系人名录与意向信号托管于 Lusha 云端共享工作区", "本机 <a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite WAL</a> 文件；邮箱授权码存于 macOS 钥匙串 / Windows DPAPI"),
                    ("开发信与跟进", "专注联系人信息丰富与导出（发信与跟进需另接外联工具）", "内置本机直连企业邮 SMTP/IMAP，执行 30 封/天（每周 +10）升温与 5% 硬退信熔断"),
                ],
                "svg_title_en": "Comparison between Lusha cloud credit-based contact intelligence and BuyerNova local-first SQLite desktop CRM",
                "svg_title_zh": "Lusha 云端积分查号平台与 BuyerNova 本地 SQLite 桌面 CRM 架构对比图",
                "svg_caption_en": "Figure: Architectural difference between Lusha credit-based contact reveals and BuyerNova local-first SQLite desktop CRM (Verified 2026-12-14).",
                "svg_caption_zh": "图示：Lusha 云端积分查号模式与 BuyerNova 本地优先 SQLite 桌面 CRM 的成本与数据边界对比（核验于 2026-12-14）。",
                "svg_left_title": "Lusha (Cloud Contact Credits)",
                "svg_left_l1": "Pro $52.45/mo yr ($629/yr, 2 seats)",
                "svg_left_l2": "1 credit/email · 5 credits/phone",
                "svg_left_l3": "Cloud enrichment &amp; direct dials",
                "svg_right_title": "BuyerNova (Local SQLite CRM)",
                "svg_right_l1": "Pro $199/yr (5 seats $499/yr)",
                "svg_right_l2": "Zero cloud upload (SQLite WAL)",
                "svg_right_l3": "24-lang search + direct SMTP",
                "decision_rows_en": [
                    ("Cold Calling Priority", "Your SDR team runs high-volume US/EU cold calling and specifically pays for verified direct mobile dials.", "Your export team focuses on email, WhatsApp Business, and direct company-website buyer research."),
                    ("Target Market Coverage", "Prospecting English-speaking tech, SaaS, and enterprise accounts already well-indexed in US contact graphs.", "Prospecting regional family-owned wholesalers, distributors, and factories across 24 local languages."),
                    ("Data Sovereignty", "Comfortable keeping contact lists and enrichment history inside a shared cloud SaaS workspace.", "Requires verified buyer records and mailbox credentials to stay strictly on local Mac/Windows storage."),
                    ("Budget Structure", "Willing to scale monthly credit sliders ($449 to $3,599+/yr) as phone and email lookup volumes rise.", "Prefers predictable $199/yr (or $499/yr for 5 seats) flat licensing with zero per-contact reveal fees."),
                    ("End-to-End Sending", "Already pays for a separate cloud CRM and email sequencer connected via Lusha integrations.", "Wants buyer research, local MX/SMTP verification, safe 30/day (+10/week) sending, and CRM in one desktop app."),
                ],
                "decision_rows_zh": [
                    ("获客渠道重心", "电销团队以欧美冷呼叫为主，核心预算用于购买直拨手机与座机号码。", "外贸团队以开发信、WhatsApp 与 24 语种目标买家官网深度背调为主。"),
                    ("目标市场覆盖", "主要开发北美/英语区 SaaS 与大企业（云端联系人库覆盖度高）。", "重点开发欧洲、拉美、中东等本地语言批发商、进口商与家族型采购企业。"),
                    ("客户资产主权", "接受联系人清单与意向记录存放在第三方云端团队后台。", "要求海外买家档案、报价与邮箱授权码严格保存在本机，随时可一键导出 Excel。"),
                    ("预算计费模式", "可接受随查号/查邮量增长按积分阶梯扩容（年费 $449 至 $3,599+）。", "偏好固定年费 $199（5 席位 $499/年），不按单条解锁扣费。"),
                    ("全流程一体化", "已采购独立云端 CRM 与发信系统，只需插件补充联系人资料。", "希望一个本地桌面软件打通买家搜索、MX/SMTP 核验、保守升温发信与 CRM 跟进。"),
                ],
                "eu_note_en": (
                    "Whichever research tool you use, inbox placement still depends on strict protocol hygiene: "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">RFC 7208 SPF</a> (<=10 DNS lookups), "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 DMARC</a>, and "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google Email Sender Guidelines</a>. "
                    "Check your domain before sending with our <a href=\"/tools/domain-health-checker\">Free Domain Health Checker</a>."
                ),
                "eu_note_zh": (
                    "无论使用哪款买家研究工具，进箱率都取决于硬性发信协议："
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">RFC 7208 SPF</a>（<=10 次查询）、"
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 DMARC</a> 以及 "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google 官方发件人指南</a>。"
                    "发信前先用 <a href=\"/zh/tools/domain-health-checker\">免费域名邮箱健康体检器</a> 测一遍企业邮配置。"
                ),
                "faqs_en": [
                    ("When should a team choose Lusha over BuyerNova?", "Choose Lusha when your sales team relies heavily on cold calling and direct mobile phone numbers (5 credits per reveal) for US and UK enterprise accounts, and already runs a separate cloud CRM."),
                    ("How does Lusha Pro compare in cost to BuyerNova 5-Seat Team Suite (Verified 2026-12-14)?", "Per <a href=\"https://www.lusha.com/pricing/\" target=\"_blank\" rel=\"noopener\">Lusha official pricing</a> (Verified 2026-12-14), Lusha Pro starts at $69.90/month ($52.45/month annually at $629.10/year) for 2 seats and 600 monthly credits, while Premium for 5 seats starts at $3,599.10/year. BuyerNova 5-Seat Enterprise Team Suite is $499/year total across 5 machines with zero per-reveal credit limits."),
                    ("Does BuyerNova provide direct mobile phone databases like Lusha?", "No. BuyerNova focuses on live 24-language public company website research, local MX/SMTP email verification, and direct corporate outreach rather than reselling third-party personal mobile phone databases."),
                    ("Where does BuyerNova store my buyer lists and mailbox credentials?", "Every buyer record is stored in a local SQLite WAL database on your own Mac or Windows computer with zero cloud upload, and mailbox passwords stay inside macOS Keychain or Windows DPAPI."),
                ],
                "faqs_zh": [
                    ("什么情况下应该直接选 Lusha 而不是 BuyerNova？", "如果您的团队以欧美电销为主、核心刚需是直接解锁个人手机直拨号码（每条 5 积分），且已有成熟的云端 CRM 与发信工具，Lusha 更合适。"),
                    ("按 2026-12-14 核验价格，Lusha Pro / Premium 与 BuyerNova 5 席位团队版怎么比？", "据 <a href=\"https://www.lusha.com/pricing/\" target=\"_blank\" rel=\"noopener\">Lusha 官方定价页</a>（2026-12-14 核验），2 席位 Pro 年付 $629.10/年起（600 积分/月），5 席位 Premium 年付 $3,599.10/年起；BuyerNova 5 席位企业团队版为 $499/年（¥2,980/年）封顶，无解锁积分限制。"),
                    ("BuyerNova 会提供像 Lusha 那样的个人直拨手机号数据库吗？", "不会。BuyerNova 专注 24 语种海外买家公开官网研究、本机 MX/SMTP 邮箱核验与保守升温外联，不转售第三方个人手机号库。"),
                    ("BuyerNova 把客户清单和邮箱授权码存在哪里？", "所有买家档案存在您本机 Mac 或 Windows 的 SQLite WAL 数据库中，零云端上传；邮箱密码与授权码严格保存在 macOS 钥匙串或 Windows DPAPI 中。"),
                ],
                "related_en": [
                    ("/alternatives/apollo", "Apollo.io Alternative for Europe & Local CRM"),
                    ("/alternatives/hunter", "Hunter.io Alternative: Local CRM vs Domain Search"),
                    ("/alternatives/snov", "Snov.io Alternative: Local SQLite Desktop CRM"),
                    ("/security", "Local-First SQLite & Keychain Security Architecture"),
                ],
                "related_zh": [
                    ("/zh/alternatives/apollo", "Apollo.io 替代方案：欧洲外贸与本地 CRM"),
                    ("/zh/alternatives/hunter", "Hunter.io 替代方案：本地 CRM vs 域名查邮"),
                    ("/zh/alternatives/snov", "Snov.io 替代方案：本地 SQLite 桌面 CRM"),
                    ("/zh/security", "本地优先 SQLite 与钥匙串安全架构"),
                ],
            },
            {
                "slug": "/alternatives/zoominfo",
                "comp_name": "ZoomInfo",
                "comp_url": "https://www.zoominfo.com/pricing",
                "verified_date": "2026-12-14",
                "crumb_en": "ZoomInfo Alternative",
                "crumb_zh": "ZoomInfo 替代方案",
                "title_en": f"ZoomInfo Alternative for Export Factories | {bname}",
                "title_zh": f"ZoomInfo 替代方案：中小外贸工厂本地 SQLite CRM | {bname}",
                "desc_en": "ZoomInfo alternative for small export factories: compare custom enterprise cloud contracts against BuyerNova local-first SQLite desktop CRM at $199/year.",
                "desc_zh": "对比 ZoomInfo 企业定制年约云端库与 BuyerNova 本地优先 SQLite 桌面外贸 CRM：24 语种官网买家研究、本机 MX/SMTP 核验、$199/年透明定价与清晰选型边界。",
                "h1_en": "ZoomInfo Alternative for Small Export Factories (Local SQLite CRM)",
                "h1_zh": "ZoomInfo 替代方案：面向中小外贸工厂的本地优先 SQLite CRM",
                "quick_en": (
                    "Evaluating a ZoomInfo alternative for a small export factory? ZoomInfo is an enterprise cloud revenue-intelligence suite sold through custom annual contracts "
                    "scoped by user seats, intent add-ons, and data credit pools. BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM for macOS and Windows "
                    "that researches regional wholesalers in 24 languages, verifies recipient mailboxes locally, stores CRM files in local SQLite WAL, and publishes flat $199/year pricing."
                ),
                "quick_zh": (
                    "中小外贸工厂评估 ZoomInfo 替代方案时，核心差异在“企业级定制年约云端情报库”与“本地桌面 24 语种官网研究 + 私有 SQLite CRM”。"
                    "ZoomInfo 面向中大型销售组织，官方采用按席位、模块与年度积分池定制报价的年约模式；"
                    "BuyerNova 运行于 macOS 与 Windows 本机，覆盖 24 国母语买家研究、本地 MX/SMTP 校验与自有企业邮保守发信，年费 US$199（¥1,280）公开透明。"
                ),
                "pricing_intro_en": (
                    "Verified 2026-12-14 against the <a href=\"https://www.zoominfo.com/pricing\" target=\"_blank\" rel=\"noopener\">ZoomInfo official pricing page</a> "
                    "and BuyerNova published rates<!-- kb:BN-F-0014 BN-F-0019 -->. ZoomInfo does not publish fixed self-serve dollar prices online; instead, "
                    "it requires custom annual sales quotes configured around platform tier, seat licenses, and annual data credit pools."
                ),
                "pricing_intro_zh": (
                    "以下包装与架构信息已于 <strong>2026-12-14 核验</strong>，来源为 <a href=\"https://www.zoominfo.com/pricing\" target=\"_blank\" rel=\"noopener\">ZoomInfo 官方定价页</a> "
                    "与 BuyerNova 公开价目<!-- kb:BN-F-0014 BN-F-0019 -->。ZoomInfo 官网不公示自助月付价格，而是按平台档位、席位数量与年度数据积分池提供定制年约报价。"
                ),
                "pricing_rows_en": [
                    ("Entry / Trial", "ZoomInfo Lite (limited free lookup allowance) or sales-led demo before custom contract", "$0 (3 free live sandbox searches on any Mac or Windows computer, zero login)"),
                    ("Published Self-Serve Pricing", "Custom quote only via sales reps (annual or multi-year contract commitments)", "Published flat rates: $9 (24h Pass), $29/mo Pro Monthly, $199/yr Pro Annual"),
                    ("Team Scaling Model", "Base platform fee plus per-seat licenses, intent modules, and annual credit top-ups", "5-Seat Enterprise Team Suite at $499/yr (¥2,980/yr) across 5 independent machines"),
                    ("Market &amp; Language Focus", "Deep North American enterprise org charts, technographics, and English intent feeds", "Live 24-language public website discovery for regional importers, wholesalers, and factories"),
                    ("Data Ownership", "Cloud-hosted contact graph and shared enterprise CRM sync inside ZoomInfo", "Local <a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite WAL</a> database on your disk; keys in macOS Keychain / Windows DPAPI"),
                    ("Outreach &amp; Guardrails", "Optional Engage add-on or export to external sequencers and enterprise CRMs", "Built-in direct corporate SMTP/IMAP with 30/day (+10/week) ramp &amp; 5% hard-bounce pause"),
                ],
                "pricing_rows_zh": [
                    ("免费体验方式", "ZoomInfo Lite 有限免费额或联系销售预约演示后签年约", "$0（每台 Mac/Windows 新机自带 3 次免注册实时试搜）"),
                    ("价格透明度", "官网仅支持定制询价，无公开自助结账价格（通常需年度或多年合约）", "全线明码标价：24h 体验卡 ¥39（$9）、月卡 ¥199、专业年卡 ¥1,280（$199）"),
                    ("团队扩容成本", "平台基础费叠加每席位年费、意向信号模块与年度积分增购", "5 席位企业团队版 ¥2,980/年（$499/年），覆盖 5 台独立电脑且无积分扣减"),
                    ("目标市场覆盖", "强项在北美大型企业组织架构图、技术栈标签与英文采购意向流", "强项在 24 语种公开官网实时检索，覆盖欧洲、中东、拉美等本土进口商与批发商"),
                    ("数据主权归属", "联系人数据与行为信号托管在 ZoomInfo 云端并同步至企业云端 CRM", "本机 <a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite WAL</a> 私有文件；凭证经 macOS 钥匙串 / Windows DPAPI 加密"),
                    ("外联与风控机制", "需增购外联模块或导出至第三方发信系统与 Salesforce/HubSpot", "内置直连自有企业邮 SMTP/IMAP，执行 30 封/天（每周 +10）升温与 5% 硬退信暂停"),
                ],
                "svg_title_en": "Comparison between ZoomInfo enterprise cloud quote contracts and BuyerNova local-first SQLite desktop CRM",
                "svg_title_zh": "ZoomInfo 企业定制云端合约与 BuyerNova 本地 SQLite 桌面外贸 CRM 架构对比图",
                "svg_caption_en": "Figure: Architectural boundary between ZoomInfo enterprise cloud contracts and BuyerNova local-first SQLite desktop CRM (Verified 2026-12-14).",
                "svg_caption_zh": "图示：ZoomInfo 企业定制云端合约与 BuyerNova 本地优先 SQLite 桌面外贸 CRM 的适用边界对比（核验于 2026-12-14）。",
                "svg_left_title": "ZoomInfo (Enterprise Cloud Quote)",
                "svg_left_l1": "Custom annual seat &amp; credit contract",
                "svg_left_l2": "US org charts &amp; buyer intent feeds",
                "svg_left_l3": "Cloud RevOps &amp; Salesforce sync",
                "svg_right_title": "BuyerNova (Local SQLite CRM)",
                "svg_right_l1": "Flat $199/yr (5 seats $499/yr)",
                "svg_right_l2": "Local SQLite WAL, zero cloud upload",
                "svg_right_l3": "24-lang search + 30/day safe SMTP",
                "decision_rows_en": [
                    ("Target Account Profile", "Enterprise North American accounts where org charts, executive direct dials, and technographics drive deals.", "Small and mid-sized overseas wholesalers, distributors, and importers across 24 regional languages."),
                    ("Procurement &amp; Budget", "Sales org has a dedicated annual RevOps budget and approves custom multi-seat cloud contracts.", "Export factory or trading team wants transparent $199/yr self-serve licensing with zero sales calls."),
                    ("CRM Infrastructure", "Already runs Salesforce, HubSpot, or Marketo with RevOps staff managing cloud data enrichment.", "Needs one lightweight desktop app combining buyer research, local email checks, outreach, and CRM."),
                    ("Data Confidentiality", "Comfortable storing enriched accounts and team notes inside third-party US cloud workspaces.", "Requires buyer lists, quotes, and corporate mailbox passwords to remain strictly on local company disks."),
                    ("Outreach Discipline", "Runs multi-channel enterprise SDR cadences with dedicated phone dialers and marketing automation.", "Sends 1-to-1 corporate emails at 30/day (+10/week) with automatic 5% hard-bounce protection."),
                ],
                "decision_rows_zh": [
                    ("目标客户画像", "主攻北美中大型企业，极度依赖高管汇报关系图、直拨电话与 IT 技术栈情报。", "主攻欧美、中东、拉美等 24 语种区域进口商、批发商与实体采购工厂。"),
                    ("采购与预算流程", "具备成熟年度 RevOps 软件预算，可接受商务谈判与年度定制合同。", "外贸工厂或 SOHO 希望透明明码标价、无需约销售演示即可自助开通（$199/年）。"),
                    ("现有 CRM 体系", "已部署 Salesforce 或 HubSpot 并有专人维护云端字段映射与积分额度。", "希望一台电脑装一个桌面端就打通买家研究、邮箱验证、安全发信与报价 CRM。"),
                    ("数据保密要求", "接受将海外客户池、跟进记录与团队笔记集中存放在第三方海外云端。", "要求客户名录、报价记录与企业邮授权码严格留存在公司本地硬盘防外泄。"),
                    ("外联执行节奏", "配备专职电销 SDR 团队，以电话外呼加云端营销自动化为主。", "坚持自有企业邮 1 对 1 保守升温（30 封/天、每周 +10）与 5% 硬退信熔断。"),
                ],
                "eu_note_en": (
                    "Before launching outbound campaigns from any export CRM, verify your sending domain against "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">IETF RFC 7208 SPF</a> (10 DNS lookup cap), "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 DMARC</a>, and "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google Email Sender Guidelines</a>. "
                    "Test your live DNS records now in our <a href=\"/tools\">Free Email Deliverability Toolbox</a>."
                ),
                "eu_note_zh": (
                    "无论最终选择哪套外贸工具，发出第一封开发信前都应先核验 "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">IETF RFC 7208 SPF</a>（不超过 10 次查询）、"
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 DMARC</a> 与 "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google 发件人指南</a>。"
                    "您可立即使用 <a href=\"/zh/tools\">BuyerNova 免费外贸邮箱工具箱</a> 完成上线前体检。"
                ),
                "faqs_en": [
                    ("When should an organization buy ZoomInfo instead of BuyerNova?", "Choose ZoomInfo when your sales organization targets North American enterprise accounts, has an enterprise RevOps budget for custom annual contracts, and depends on org charts, buyer intent feeds, and Salesforce enrichment."),
                    ("Why does ZoomInfo not list public monthly prices on its pricing page?", "Per the <a href=\"https://www.zoominfo.com/pricing\" target=\"_blank\" rel=\"noopener\">ZoomInfo official pricing page</a> (Verified 2026-12-14), ZoomInfo packages seats, intent modules, and annual data credits into custom quote-based contracts. BuyerNova instead publishes flat self-serve rates: $9 for a 24-hour pass, $199/year for Pro, and $499/year for 5 seats."),
                    ("Can small export factories test BuyerNova before paying for an annual license?", "Yes. Download BuyerNova for macOS or Windows to run 3 free live sandbox searches with zero signup, or unlock full features for 24 hours with a $9 Sprint Pass that credits in full toward Pro Annual within 48 hours."),
                    ("How does BuyerNova protect our factory's buyer list and sending domain?", "All buyer profiles live in a local SQLite WAL file on your computer with zero cloud upload, mailbox credentials stay in macOS Keychain or Windows DPAPI, and built-in sending enforces 30/day (+10/week) ramp-up with 5% hard-bounce auto-pause."),
                ],
                "faqs_zh": [
                    ("什么类型的团队更适合直接采购 ZoomInfo？", "如果贵司主攻北美大企业客户、拥有充裕的年度 RevOps 预算，且高度依赖企业组织架构图、英文采购意向流与 Salesforce 深度集成，ZoomInfo 更契合。"),
                    ("为什么 ZoomInfo 官网看不到公开月付价格，而 BuyerNova 直接明码标价？", "据 <a href=\"https://www.zoominfo.com/pricing\" target=\"_blank\" rel=\"noopener\">ZoomInfo 官方定价页</a>（2026-12-14 核验），其采用按席位、模块与年度积分池定制报价的年约模式；BuyerNova 则面向中小外贸团队公开透明价目：24 小时体验卡 ¥39（$9）、专业年卡 ¥1,280（$199）、5 席位团队版 ¥2,980/年（$499/年）。"),
                    ("中小外贸工厂买年卡前可以先实测 BuyerNova 吗？", "可以。前往下载页安装 macOS 或 Windows 桌面版即可免注册免费试搜 3 次；如需完整压测，可花 ¥39（$9）购 24 小时体验卡，48 小时内升级年卡全额抵扣。"),
                    ("BuyerNova 如何同时保护外贸工厂的客户资料与发件域名信誉？", "全部客户档案存在本机 SQLite WAL 数据库、零云端上传，邮箱授权码存于 macOS 钥匙串或 Windows DPAPI；发信端内置 30 封/天（每周 +10）保守升温与 5% 硬退信自动熔断。"),
                ],
                "related_en": [
                    ("/alternatives", "All B2B Export CRM Alternatives Hub"),
                    ("/alternatives/apollo", "Apollo.io Alternative for Europe & Local CRM"),
                    ("/alternatives/lusha", "Lusha Alternative: Local SQLite Export CRM"),
                    ("/tools", "Free Email Deliverability & DNS Toolbox"),
                    ("/docs/apollo-vs-zoominfo-vs-buyernova-for-small-export-teams-2026", "Apollo vs ZoomInfo vs BuyerNova Deep-Dive"),
                ],
                "related_zh": [
                    ("/zh/alternatives", "全部外贸 CRM 竞品对比枢纽"),
                    ("/zh/alternatives/apollo", "Apollo.io 替代方案：欧洲外贸与本地 CRM"),
                    ("/zh/alternatives/lusha", "Lusha 替代方案：本地 SQLite 桌面 CRM"),
                    ("/zh/tools", "免费外贸邮箱送达率与 DNS 工具箱"),
                    ("/zh/docs/apollo-vs-zoominfo-vs-buyernova-for-small-export-teams-2026", "Apollo vs ZoomInfo vs BuyerNova 深度评测"),
                ],
            },
            {
                "slug": "/alternatives/instantly",
                "comp_name": "Instantly.ai",
                "comp_url": "https://instantly.ai/pricing",
                "verified_date": "2026-12-14",
                "crumb_en": "Instantly.ai Alternative",
                "crumb_zh": "Instantly.ai 替代方案",
                "title_en": f"Instantly.ai Alternative for Export Outreach | {bname}",
                "title_zh": f"Instantly.ai 替代方案：企业邮箱外贸 CRM | {bname}",
                "desc_en": "Instantly.ai alternative for export outreach: compare cloud multi-inbox sequences against BuyerNova corporate SMTP, local SQLite CRM, and $199/yr pricing.",
                "desc_zh": "对比 Instantly.ai 云端多发件箱序列与 BuyerNova 本地优先外贸 CRM：自有企业邮直连、30 封/天保守升温、5% 硬退信暂停、本地 SQLite 存储与 $199/年透明定价。",
                "h1_en": "Instantly.ai Alternative for Export Outreach (Direct Corporate Mailbox CRM)",
                "h1_zh": "Instantly.ai 替代方案：自有企业邮直连与本地优先外贸 CRM",
                "quick_en": (
                    "Looking for an Instantly.ai alternative for export outreach? Instantly.ai is a cloud outreach sequencer built for rotating many secondary inboxes "
                    "with hosted warm-up and separate monthly lead credit tiers. BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM for macOS and Windows "
                    "that researches importers in 24 languages, verifies recipient mailboxes locally, sends through your own corporate SMTP at 30/day (+10/week) with 5% hard-bounce auto-pause, "
                    "and stores all records in local SQLite at $199/year."
                ),
                "quick_zh": (
                    "外贸团队评估 Instantly.ai 替代方案时，关键区别在“云端多邮箱轮询发信平台”与“自有企业邮直连 + 24 语种买家研究 + 本地 SQLite 外贸 CRM”。"
                    "Instantly.ai 擅长托管大量次级发件箱与云端序列，并按发信档位与线索积分包分开按月计费；"
                    "BuyerNova 运行在 macOS 与 Windows 本机，内置 24 语种买家研究、本地 MX/SMTP 校验、30 封/天（每周 +10）保守升温与 5% 硬退信自动暂停，年费 US$199（¥1,280）。"
                ),
                "pricing_intro_en": (
                    "Verified 2026-12-14 against the <a href=\"https://instantly.ai/pricing\" target=\"_blank\" rel=\"noopener\">Instantly.ai official pricing page</a> "
                    "and BuyerNova published rates<!-- kb:BN-F-0014 BN-F-0017 BN-F-0019 BN-F-0021 -->. Instantly.ai bills Outreach sending tiers separately from Instantly Credits "
                    "(its B2B lead database add-on, starting at $47/month for 1,500 to 2,000 monthly credits)."
                ),
                "pricing_intro_zh": (
                    "以下公开套餐与限额已于 <strong>2026-12-14 核验</strong>，来源为 <a href=\"https://instantly.ai/pricing\" target=\"_blank\" rel=\"noopener\">Instantly.ai 官方定价页</a> "
                    "与 BuyerNova 公开价目<!-- kb:BN-F-0014 BN-F-0017 BN-F-0019 BN-F-0021 -->。Instantly.ai 将外联发信套餐与 B2B 线索库积分包（Growth Credits 起步 $47/月，含 1,500 至 2,000 月积分）分开计费。"
                ),
                "pricing_rows_en": [
                    ("Entry / Sandbox", "Free trial on cloud dashboard before paid monthly/annual subscription", "$0 (3 free live sandbox searches on macOS or Windows, zero signup)"),
                    ("Entry Outreach Tier", "Growth: $47/mo monthly or $37.60/mo billed annually ($451.20/yr; 1,000 uploaded contacts, 5,000 emails/mo)", "24-Hour Live Sprint Pass at $9 (¥39, up to 25 test emails) or Pro Annual at $199/yr (¥1,280/yr)"),
                    ("CRM + Scaling Tier", "Hypergrowth: $107/mo ($85.58/mo annual, $1,026.96/yr; 25,000 contacts, 125,000 emails/mo, Unibox CRM)", "5-Seat Enterprise Team Suite at $499/yr (¥2,980/yr) across 5 independent machines (~$99/seat/yr)"),
                    ("Lead Discovery Model", "Separate Instantly Credits add-on ($47/mo+ for cloud database lookups) or upload your own CSV", "Built-in 24-language public website, map, and trade-show buyer research with zero credit metering"),
                    ("Sending Architecture", "Cloud-hosted multi-inbox rotation, automated warm-up network, and optional Light Speed SISR ($358/mo)", "Direct corporate SMTP/IMAP from your desktop with 30/day (+10/week) ramp &amp; 5% hard-bounce auto-pause"),
                    ("Data Storage &amp; Vault", "Cloud-hosted contact lists, Unibox reply history, and connected OAuth/SMTP mailbox credentials", "Local <a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite WAL</a> files on your disk; keys in macOS Keychain / Windows DPAPI"),
                ],
                "pricing_rows_zh": [
                    ("免费体验方式", "需注册云端后台试用，随后按月或按年订阅扣费", "$0（每台 Mac/Windows 新机自带 3 次免注册实时试搜）"),
                    ("入门发信套餐", "Growth：月付 $47/月，年付 $37.60/月（$451.20/年；1,000 上传联系人、5,000 封/月）", "24 小时体验卡 ¥39（$9，含 25 封实测发信）或专业年卡 ¥1,280/年（$199/年）"),
                    ("含 CRM 进阶档", "Hypergrowth：月付 $107/月，年付 $85.58/月（$1,026.96/年；25,000 联系人、125,000 封/月，含 Unibox CRM）", "5 席位企业团队版 ¥2,980/年（$499/年），覆盖 5 台独立电脑（约 $99/席位/年）"),
                    ("找买家方式", "需另购 Instantly Credits 线索积分包（$47/月起）或自行导入外部 CSV 客户表", "内置 24 国母语官网、海外地图与展会名录实时研究，无查询积分扣减"),
                    ("发信架构与风控", "云端托管多邮箱轮询、云端预热网络，以及 Light Speed SISR 独立 IP 池（$358/月）", "本机直连自有企业邮 SMTP/IMAP，执行 30 封/天（每周 +10）升温与 5% 硬退信暂停"),
                    ("数据主权归属", "联系人清单、Unibox 回复记录与已连接邮箱凭证托管在第三方云端后台", "本机 <a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite WAL</a> 私有文件；授权码经 macOS 钥匙串 / Windows DPAPI 加密"),
                ],
                "svg_title_en": "Comparison between Instantly.ai cloud multi-inbox sequencer and BuyerNova direct corporate mailbox local CRM",
                "svg_title_zh": "Instantly.ai 云端多发件箱序列与 BuyerNova 自有企业邮本地外贸 CRM 架构对比图",
                "svg_caption_en": "Figure: Architectural comparison between Instantly.ai cloud outreach sequencing and BuyerNova direct corporate mailbox local-first CRM (Verified 2026-12-14).",
                "svg_caption_zh": "图示：Instantly.ai 云端多邮箱序列与 BuyerNova 自有企业邮本地优先 CRM 的架构边界对比（核验于 2026-12-14）。",
                "svg_left_title": "Instantly.ai (Cloud Sequencer)",
                "svg_left_l1": "$47 to $358/mo + separate lead credits",
                "svg_left_l2": "Cloud multi-inbox rotation &amp; warm-up",
                "svg_left_l3": "Cloud Unibox &amp; remote SMTP storage",
                "svg_right_title": "BuyerNova (Direct Mailbox CRM)",
                "svg_right_l1": "Flat $199/yr (5 seats $499/yr)",
                "svg_right_l2": "Direct corporate SMTP + 30/day ramp",
                "svg_right_l3": "Local SQLite WAL + 24-lang research",
                "decision_rows_en": [
                    ("Mailbox &amp; Domain Setup", "Runs dozens of secondary sending domains and relies on automated cloud inbox rotation.", "Sends 1-to-1 through your company's own corporate mailbox (Google Workspace, Microsoft 365, Tencent/Alibaba Mail)."),
                    ("Buyer Discovery Workflow", "Already holds verified CSV lead lists or pays monthly for separate cloud credit bundles.", "Needs built-in 24-language buyer research across regional wholesalers, importers, and factory websites."),
                    ("Credential &amp; List Privacy", "Comfortable storing SMTP/OAuth mailbox tokens and prospect lists inside a cloud web app.", "Requires mailbox tokens in macOS Keychain / Windows DPAPI and buyer records strictly on local disks."),
                    ("Deliverability Guardrails", "Uses cloud warm-up pools and high-volume sending tiers (5,000 to 500,000 emails/month).", "Enforces local MX/SMTP checks, human draft review, 30/day (+10/week) ramp-up, and 5% hard-bounce auto-pause."),
                    ("Post-Reply Export CRM", "Focuses on sequence replies in Unibox and syncs deals to an external cloud CRM.", "Manages buyer profiles, IMAP replies, WhatsApp archives, and quotes in one local SQLite workspace."),
                ],
                "decision_rows_zh": [
                    ("发件域名与邮箱形态", "维护几十个次级发件域名，依赖云端自动轮询与托管预热网络。", "直接使用公司自有企业邮（腾讯企业邮、阿里企业邮、Gmail、Outlook）进行 1 对 1 合规联络。"),
                    ("买家研究流程", "手头已有现成高净值邮箱 CSV，或愿意按月加购云端线索积分包。", "需要内置 24 国母语实时研究，挖掘欧洲、中东、拉美等不做英文站的本土进口商与批发商。"),
                    ("凭证与客户隐私", "接受将企业邮 OAuth/SMTP 凭证与海外客户池托管在海外云端 SaaS 平台。", "要求邮箱授权码存于 macOS 钥匙串 / Windows DPAPI，客户档案严格留存在本机硬盘。"),
                    ("送达率保护机制", "依赖云端互发预热池与高频发信档位（月发 5,000 至 500,000 封）。", "坚持发信前本机 MX/SMTP 核验、人工审核、30 封/天（每周 +10）阶梯升温与 5% 硬退信熔断。"),
                    ("回盘后外贸跟进", "核心在云端 Unibox 处理序列回信，报价与客户档案需再同步外部 CRM。", "在同一本地 SQLite 工作台统一管理买家档案、IMAP 往来邮件、WhatsApp 归档与报价记录。"),
                ],
                "eu_note_en": (
                    "Before sending outreach from any corporate domain, validate your DNS records against "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">IETF RFC 7208 SPF</a> (10 DNS lookup limit), "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 DMARC</a>, and "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google Email Sender Guidelines</a>. "
                    "Run a live domain check now in our <a href=\"/tools\">Free Email Deliverability Toolbox</a>."
                ),
                "eu_note_zh": (
                    "通过自有企业邮启动任何外贸外联前，请先对照 "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">IETF RFC 7208 SPF</a>（不超过 10 次查询）、"
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 DMARC</a> 与 "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google 发件人指南</a> 完成配置。"
                    "您可直接使用 <a href=\"/zh/tools\">BuyerNova 免费外贸邮箱工具箱</a> 立即自检。"
                ),
                "faqs_en": [
                    ("When should a team choose Instantly.ai instead of BuyerNova?", "Choose Instantly.ai if you run a lead-generation agency rotating dozens of secondary domains in the cloud, need high-volume monthly sequence tiers (<a href=\"https://instantly.ai/pricing\" target=\"_blank\" rel=\"noopener\">125,000 to 500,000 emails/month</a>), and prefer a browser-only Unibox workflow."),
                    ("How does Instantly.ai pricing compare to BuyerNova Pro in 2026?", "Per the <a href=\"https://instantly.ai/pricing\" target=\"_blank\" rel=\"noopener\">Instantly.ai official pricing page</a> (Verified 2026-12-14), Growth is $47/month ($451.20/year annually) for outreach only, Hypergrowth with CRM is $107/month ($1,026.96/year annually), and lead credits start at another $47/month. BuyerNova Pro Annual is $199/year flat for buyer research, local email checks, direct SMTP outreach, and local SQLite CRM."),
                    ("Does BuyerNova use a shared cloud warm-up network like Instantly.ai?", "No. BuyerNova connects directly from your Mac or Windows desktop to your own corporate SMTP/IMAP server. It protects domain reputation through 5-gate verification, 30/day (+10/week) conservative ramp-up, and automatic 5% hard-bounce pause."),
                    ("Can I test BuyerNova with my own corporate mailbox before buying an annual license?", "Yes. Download BuyerNova to run 3 free live sandbox searches with zero signup, or try the $9 24-Hour Live Sprint Pass (up to 25 live test emails). If you upgrade to Pro Annual within 48 hours, contact support to credit the $9 in full."),
                ],
                "faqs_zh": [
                    ("什么场景下更适合直接使用 Instantly.ai？", "如果您是运营数十个次级发件域名、月发信量超过十万封的英文代运营机构，且希望所有成员在纯浏览器云端 Unibox 协同，Instantly.ai 更对口。"),
                    ("2026 年 Instantly.ai 与 BuyerNova 专业年卡费用差距有多大？", "据 <a href=\"https://instantly.ai/pricing\" target=\"_blank\" rel=\"noopener\">Instantly.ai 官方定价页</a>（2026-12-14 核验），仅外联发信的 Growth 年付为 $451.20/年，含 Unibox CRM 的 Hypergrowth 年付为 $1,026.96/年，且线索库积分需另付 $47/月起；BuyerNova 专业年卡仅 $199/年（¥1,280/年），一次包含 24 语种买家研究、本地邮箱验证、企业邮发信与本地 SQLite CRM。"),
                    ("BuyerNova 会像 Instantly.ai 一样把企业邮箱接入云端互发预热池吗？", "不会。BuyerNova 从您的 Mac 或 Windows 本机直连公司自有企业邮 SMTP/IMAP，不上传授权码到第三方云端，而是通过 5 道门禁验证、30 封/天（每周 +10）保守升温与 5% 硬退信自动暂停守护域名信誉。"),
                    ("买年卡前可以先用自有企业邮实测 BuyerNova 吗？", "可以。前往下载页安装桌面端即可免注册试搜 3 次；如需实测发信，可花 ¥39（$9）开通 24 小时实战体验卡（含最多 25 封实测发信），48 小时内升年卡联系客服全额抵扣。"),
                ],
                "related_en": [
                    ("/alternatives", "All B2B Export CRM Alternatives Hub"),
                    ("/alternatives/snov", "Snov.io Alternative: Local SQLite Desktop CRM"),
                    ("/alternatives/apollo", "Apollo.io Alternative for Europe & Local CRM"),
                    ("/tools", "Free Email Deliverability & DNS Toolbox"),
                    ("/docs/local-desktop-outreach-vs-cloud-email-blasters", "Local Desktop Outreach vs Cloud Tools Guide"),
                ],
                "related_zh": [
                    ("/zh/alternatives", "全部外贸 CRM 竞品对比枢纽"),
                    ("/zh/alternatives/snov", "Snov.io 替代方案：本地 SQLite 桌面 CRM"),
                    ("/zh/alternatives/apollo", "Apollo.io 替代方案：欧洲外贸与本地 CRM"),
                    ("/zh/tools", "免费外贸邮箱送达率与 DNS 工具箱"),
                    ("/zh/docs/local-desktop-outreach-vs-cloud-email-blasters", "本地企业邮桌面发信 vs 云端工具深度指南"),
                ],
            },
            {
                "slug": "/alternatives/smartlead",
                "comp_name": "Smartlead.ai",
                "comp_url": "https://www.smartlead.ai/pricing",
                "verified_date": "2026-12-14",
                "crumb_en": "Smartlead Alternative",
                "crumb_zh": "Smartlead 替代方案",
                "title_en": f"Smartlead Alternative: Local-First Safe Ramp | {bname}",
                "title_zh": f"Smartlead 替代方案：本地优先安全养号与外贸 CRM | {bname}",
                "desc_en": "Smartlead alternative for local-first safe ramp-up: compare cloud sequencer subscriptions against BuyerNova SQLite CRM, 30/day ramp, and $199/yr licensing.",
                "desc_zh": "对比 Smartlead 云端多邮箱序列订阅与 BuyerNova 本地优先外贸 CRM：30 封/天保守升温、5% 硬退信暂停、本地 SQLite 隐私与 $199/年透明授权。",
                "h1_en": "Smartlead Alternative for Local-First Safe Ramp-Up & Export CRM",
                "h1_zh": "Smartlead 替代方案：本地优先安全养号与外贸出口 CRM",
                "quick_en": (
                    "Looking for a Smartlead alternative with local-first safe ramp-up? Smartlead.ai is a cloud outbound sequencer priced by active lead storage and monthly email volume, "
                    "with SmartProspect billed as a separate $59/month add-on (<a href=\"https://www.smartlead.ai/pricing\" target=\"_blank\" rel=\"noopener\">Smartlead pricing</a>). BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM for macOS and Windows that pairs 24-language buyer research "
                    "with local MX/SMTP checks, a 30/day (+10/week) conservative ramp, 5% hard-bounce auto-pause, and local SQLite storage at $199/year."
                ),
                "quick_zh": (
                    "评估 Smartlead 替代方案时，核心差异在于“云端高频多邮箱序列平台”与“本地优先安全养号 + 24 语种买家研究 + 出口 CRM”。"
                    "Smartlead.ai 按云端活跃线索数与月度发信量收取月费，且其 <a href=\"https://www.smartlead.ai/pricing\" target=\"_blank\" rel=\"noopener\">SmartProspect 线索库</a> 需额外加购 $59/月；"
                    "BuyerNova 作为 macOS 与 Windows 本地桌面软件，将 24 语种买家研究、本地 MX/SMTP 核验、30 封/天（每周 +10）保守升温与 5% 硬退信熔断整合在本地 SQLite 中，专业年卡仅 US$199（¥1,280）。"
                ),
                "pricing_intro_en": (
                    "Verified 2026-12-14 against the <a href=\"https://www.smartlead.ai/pricing\" target=\"_blank\" rel=\"noopener\">Smartlead.ai official pricing page</a> "
                    "and BuyerNova published rates<!-- kb:BN-F-0014 BN-F-0017 BN-F-0019 BN-F-0021 -->. Smartlead.ai counts active leads across live and paused campaigns, "
                    "and charges separately for SmartProspect verified email lookups ($59/month on Basic and Pro)."
                ),
                "pricing_intro_zh": (
                    "以下套餐与架构参数已于 <strong>2026-12-14 核验</strong>，来源为 <a href=\"https://www.smartlead.ai/pricing\" target=\"_blank\" rel=\"noopener\">Smartlead.ai 官方定价页</a> "
                    "与 BuyerNova 公开价目<!-- kb:BN-F-0014 BN-F-0017 BN-F-0019 BN-F-0021 -->。Smartlead.ai 将进行中与已暂停活动的活跃线索统一计入额度，Basic 与 Pro 档位若需 SmartProspect 找邮需另付 $59/月。"
                ),
                "pricing_rows_en": [
                    ("Sandbox / Free Start", "Time-limited cloud trial requiring account signup before recurring billing", "$0 (3 free live sandbox searches on macOS or Windows, zero credit card)"),
                    ("Entry Paid Tier", "Basic: $39/mo monthly or $32/mo annual ($384/yr; 2,000 active leads, 6,000 emails/mo, no CRM/team access)", "24-Hour Live Sprint Pass at $9 (¥39, up to 25 test emails) or Pro Annual at $199/yr (¥1,280/yr)"),
                    ("Team &amp; CRM Tier", "Pro: $94/mo monthly or $78/mo annual ($936/yr; 30,000 active leads, 90,000 emails/mo, Master Inbox, team seats)", "5-Seat Enterprise Team Suite at $499/yr (¥2,980/yr) for 5 independent PCs (~$99/seat/yr)"),
                    ("Buyer Research Add-On", "SmartProspect costs an extra $59/mo on Basic/Pro, or import your own verified CSV lists", "Built-in 24-language public website, map, and trade-show buyer research with zero monthly credits"),
                    ("Ramp-Up &amp; Safety Model", "Cloud warm-up pool across unlimited connected mailboxes; agency tiers up to $174 to $379/mo", "Direct corporate SMTP/IMAP with 30/day (+10/week) ramp, 150/day cap, and 5% hard-bounce auto-pause"),
                    ("Data Privacy &amp; Storage", "Active leads, Master Inbox threads, and mailbox tokens hosted on Smartlead cloud servers", "Local <a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite WAL</a> database on disk; credentials in macOS Keychain / Windows DPAPI"),
                ],
                "pricing_rows_zh": [
                    ("免付费体验", "需注册云端账号开启限时试用，到期后转为按月或按年扣费", "$0（每台 Mac/Windows 新机直接免费试搜 3 次，免注册免信用卡）"),
                    ("入门付费档位", "Basic：月付 $39/月，年付 $32/月（$384/年；2,000 活跃线索、6,000 封/月，不含团队与 CRM）", "24 小时体验卡 ¥39（$9，含 25 封实测发信）或专业年卡 ¥1,280/年（$199/年）"),
                    ("团队与收件箱档", "Pro：月付 $94/月，年付 $78/月（$936/年；30,000 活跃线索、90,000 封/月，含 Master Inbox 与团队席位）", "5 席位企业团队版 ¥2,980/年（$499/年），覆盖 5 台独立电脑（约 $99/席位/年）"),
                    ("找买家线索成本", "Basic/Pro 若启用 SmartProspect 找邮需另付 $59/月，或自行导入外部客户表", "内置 24 国母语公开官网、海外地图与展会名录实时研究，无月度积分消耗"),
                    ("养号与护域机制", "云端互发预热池配合无限邮箱连接；高阶机构档达 $174 至 $379/月", "本机直连公司企业邮 SMTP/IMAP，执行 30 封/天（每周 +10、上限 150）与 5% 硬退信暂停"),
                    ("数据隐私与备份", "活跃线索、Master Inbox 往来邮件与邮箱授权托管在第三方云端服务器", "本机 <a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite WAL</a> 文件（支持 30 日 + 12 月快照）；凭证存于 Keychain / DPAPI"),
                ],
                "svg_title_en": "Comparison between Smartlead.ai cloud multi-mailbox sequencer and BuyerNova local-first safe ramp CRM",
                "svg_title_zh": "Smartlead.ai 云端序列订阅与 BuyerNova 本地优先安全养号 CRM 架构对比图",
                "svg_caption_en": "Figure: Architectural comparison between Smartlead.ai cloud sequencer subscriptions and BuyerNova local-first safe ramp-up CRM (Verified 2026-12-14).",
                "svg_caption_zh": "图示：Smartlead.ai 云端多邮箱序列与 BuyerNova 本地优先安全养号外贸 CRM 架构边界对比（核验于 2026-12-14）。",
                "svg_left_title": "Smartlead.ai (Cloud Sequencer)",
                "svg_left_l1": "$39 to $379/mo + $59/mo SmartProspect",
                "svg_left_l2": "Cloud warm-up pool &amp; Master Inbox",
                "svg_left_l3": "Active lead caps on vendor cloud",
                "svg_right_title": "BuyerNova (Local-First CRM)",
                "svg_right_l1": "Flat $199/yr (5 seats $499/yr)",
                "svg_right_l2": "30/day (+10/wk) + 5% bounce pause",
                "svg_right_l3": "Local SQLite WAL + 24-lang research",
                "decision_rows_en": [
                    ("Agency Multi-Client Ops", "Manages client sub-workspaces, dedicated SmartServers, and API webhooks for outbound agencies.", "Built for export factories and trading teams owning their own buyer relationships and corporate domains."),
                    ("Warm-Up Philosophy", "Relies on automated cloud warm-up pools across many secondary sending domains.", "Enforces conservative 30/day (+10/week) ramp-up, SPF/DMARC gates, and 5% hard-bounce auto-pause on your own mailbox."),
                    ("Lead List Sourcing", "Expects teams to upload CSV lists or pay an extra $59/month for SmartProspect lookups.", "Researches buyers natively in 24 languages across regional websites, legal notices, and directories with zero credit fees."),
                    ("Local Data Ownership", "Stores active contacts and reply threads in Smartlead cloud storage with active-lead limits.", "Keeps every buyer record, quote, and IMAP reply in local SQLite WAL files with 30 daily and 12 monthly backups."),
                    ("Predictable Annual Budget", "Pro ($936/yr annual) plus SmartProspect ($708/yr) totals over $1,600/year for one workflow.", "One transparent annual license: $199/year Pro (single machine) or $499/year Team (5 independent machines)."),
                ],
                "decision_rows_zh": [
                    ("多客户代运营需求", "适合需要客户白标子账号、独立 SmartServers 与 Webhook 集成的英文外联代运营机构。", "面向自有产线与品牌的外贸工厂与工贸一体团队，长期沉淀独立买家资产。"),
                    ("养号与护域逻辑", "依赖云端互发预热池同时驱动大量次级发件箱。", "直接在自有企业邮执行 30 封/天（每周 +10）保守升温、SPF/DMARC 门禁与 5% 硬退信熔断。"),
                    ("海外买家获取方式", "默认用户自带 CSV 客户表，或每月另付 $59 订阅 SmartProspect 线索库。", "内置 24 国母语公开官网与欧盟法定信息页实时研究，无月度积分消耗。"),
                    ("客户档案主权", "活跃线索与 Master Inbox 邮件记录托管在云端，受活跃联系人数量配额约束。", "全部买家档案、报价单与 IMAP 回复存于本机 SQLite WAL，支持 30 天日备份与 12 个月快照。"),
                    ("年度软件总预算", "Pro 年付（$936/年）叠加 SmartProspect（$708/年）合计超过 $1,600/年。", "一次性透明年费：专业年卡 $199/年（¥1,280）或 5 席团队版 $499/年（¥2,980），无自动续费。"),
                ],
                "eu_note_en": (
                    "Before sending from your corporate domain, verify your DNS setup against "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">IETF RFC 7208 SPF</a> (10-lookup limit), "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 DMARC</a>, and "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google Email Sender Guidelines</a>. "
                    "Test your domain now in our <a href=\"/tools\">Free Email Deliverability Toolbox</a>."
                ),
                "eu_note_zh": (
                    "使用自有企业邮启动任何外贸联络前，请先对照 "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">IETF RFC 7208 SPF</a>（不超过 10 次查询）、"
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 DMARC</a> 与 "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google 发件人指南</a> 完成配置。"
                    "您可直接使用 <a href=\"/zh/tools\">BuyerNova 免费外贸邮箱工具箱</a> 立即核验。"
                ),
                "faqs_en": [
                    ("When should a team choose Smartlead.ai instead of BuyerNova?", "Choose Smartlead.ai if you operate an outbound agency managing dozens of client sending domains, need cloud Master Inbox collaboration with API webhooks, and already bring your own prospect lists."),
                    ("How does Smartlead.ai pricing compare to BuyerNova in 2026?", "Per the <a href=\"https://www.smartlead.ai/pricing\" target=\"_blank\" rel=\"noopener\">Smartlead.ai official pricing page</a> (Verified 2026-12-14), Basic is $39/month ($384/year annually) without CRM or team access, Pro is $94/month ($936/year annually), and SmartProspect adds $59/month. BuyerNova Pro Annual is $199/year flat for 24-language research, local MX/SMTP checks, direct SMTP outreach, and local SQLite CRM."),
                    ("How does BuyerNova handle safe ramp-up without a cloud warm-up pool?", "BuyerNova enforces a local 30/day (+10/week, 150/day cap) ramp-up schedule, blocks bulk sending when SPF or DMARC is missing, runs local MX/SMTP checks before sending, and automatically pauses sending if the 7-day hard-bounce rate exceeds 5% after 20 emails."),
                    ("Can I try BuyerNova locally before paying for an annual license?", "Yes. Install BuyerNova on macOS or Windows to run 3 free live sandbox searches with no credit card. When you want to test live corporate mailbox sends, the 24-Hour Live Sprint Pass is $9 (¥39) for up to 25 test emails."),
                ],
                "faqs_zh": [
                    ("什么团队更适合继续使用 Smartlead.ai？", "如果您是管理大量客户域名与独立子工作区的英文外联代运营机构，依赖云端 Master Inbox 与 API/Webhook 自动化，且已有现成客户名单，Smartlead.ai 更合适。"),
                    ("2026 年 Smartlead.ai 与 BuyerNova 年费差距有多大？", "据 <a href=\"https://www.smartlead.ai/pricing\" target=\"_blank\" rel=\"noopener\">Smartlead.ai 官方定价页</a>（2026-12-14 核验），不含团队与 CRM 的 Basic 年付为 $384/年，含团队与 Master Inbox 的 Pro 年付为 $936/年，叠加 SmartProspect 找邮另需 $59/月；BuyerNova 专业年卡仅 $199/年（¥1,280/年），一次包含 24 语种研究、本地验邮、企业邮发信与本地 SQLite CRM。"),
                    ("不用云端互发预热池，BuyerNova 怎么保证企业邮安全养号？", "BuyerNova 在本机强制执行 30 封/天（每周 +10、上限 150 封）阶梯升温，发信前校验 SPF/DMARC 与收件人 MX/SMTP，并在 7 天发送满 20 封后若硬退信率超过 5% 自动暂停保护域名。"),
                    ("购买年卡前可以先在本地实测 BuyerNova 吗？", "可以。前往下载页安装 macOS 或 Windows 桌面端即可免信用卡试搜 3 次；需要用自有企业邮实测发信时，可花 ¥39（$9）开通 24 小时实战体验卡（含最多 25 封实测发信）。"),
                ],
                "related_en": [
                    ("/alternatives", "All B2B Export CRM Alternatives Hub"),
                    ("/alternatives/instantly", "Instantly.ai Alternative for Export Outreach"),
                    ("/alternatives/snov", "Snov.io Alternative: Local SQLite Desktop CRM"),
                    ("/security", "Local-First SQLite & Keychain/DPAPI Security"),
                    ("/tools", "Free Email Deliverability & DNS Toolbox"),
                ],
                "related_zh": [
                    ("/zh/alternatives", "全部外贸 CRM 竞品对比枢纽"),
                    ("/zh/alternatives/instantly", "Instantly.ai 替代方案：企业邮箱外贸 CRM"),
                    ("/zh/alternatives/snov", "Snov.io 替代方案：本地 SQLite 桌面 CRM"),
                    ("/zh/security", "本地 SQLite 与钥匙串加密安全架构"),
                    ("/zh/tools", "免费外贸邮箱送达率与 DNS 工具箱"),
                ],
            },
            {
                "slug": "/alternatives/lemlist",
                "comp_name": "Lemlist",
                "comp_url": "https://www.lemlist.com/pricing",
                "verified_date": "2026-12-14",
                "crumb_en": "Lemlist Alternative",
                "crumb_zh": "Lemlist 替代方案",
                "title_en": f"Lemlist Alternative for B2B Exporters | {bname}",
                "title_zh": f"Lemlist 替代方案：B2B 制造外贸本地优先 CRM | {bname}",
                "desc_en": "Lemlist alternative for B2B manufacturing exporters: compare cloud per-user multichannel pricing against BuyerNova local SQLite CRM, 30/day ramp, and $199/yr.",
                "desc_zh": "对比 Lemlist 云端按量与按席位多渠道订阅与 BuyerNova 本地优先外贸 CRM：24 语种欧洲买家研究、30 封/天保守养号、本地 SQLite 隐私与 $199/年透明授权。",
                "h1_en": "Lemlist Alternative for B2B Manufacturing Exporters &amp; Europe Buyer Research",
                "h1_zh": "Lemlist 替代方案：B2B 制造外贸与欧洲买家本地优先 CRM",
                "quick_en": (
                    "Looking for a Lemlist alternative for B2B manufacturing exporters? Lemlist is a cloud multichannel engagement platform priced from $69/month ($55/month billed annually) "
                    "for its Email plan and $109/user/month ($87/user/month annually) for Multichannel automation (<a href=\"https://www.lemlist.com/pricing\" target=\"_blank\" rel=\"noopener\">Lemlist pricing</a>). "
                    "BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM for macOS and Windows that combines 24-language European buyer research, local MX/SMTP verification, "
                    "a 30/day (+10/week) conservative ramp, 5% hard-bounce auto-pause, and local SQLite CRM storage for $199/year."
                ),
                "quick_zh": (
                    "评估 B2B 制造外贸工厂的 Lemlist 替代方案时，核心差异在于“云端按量/按席位多渠道外联订阅”与“本地优先 24 语种买家研究 + 出口 CRM”。"
                    "据 <a href=\"https://www.lemlist.com/pricing\" target=\"_blank\" rel=\"noopener\">Lemlist 定价页</a>，Email 档 $69/月起，Multichannel 档 $109/席位/月；"
                    "BuyerNova 以 US$199/年（¥1,280）提供 24 语种研究、本地 MX/SMTP 校验、30 封/天保守养号与本机 SQLite 档案库。"
                ),
                "pricing_intro_en": (
                    "Verified 2026-12-14 against the <a href=\"https://www.lemlist.com/pricing\" target=\"_blank\" rel=\"noopener\">Lemlist official pricing page</a> "
                    "and BuyerNova published rates<!-- kb:BN-F-0014 BN-F-0017 BN-F-0019 BN-F-0021 -->. Lemlist splits pricing between volume-based Email tiers (starting at 50,000 emails/month) "
                    "and per-seat Multichannel plans, with extra data enrichment credits billed as add-ons."
                ),
                "pricing_intro_zh": (
                    "以下套餐与架构参数已于 <strong>2026-12-14 核验</strong>，来源为 <a href=\"https://www.lemlist.com/pricing\" target=\"_blank\" rel=\"noopener\">Lemlist 官方定价页</a> "
                    "与 BuyerNova 公开价目<!-- kb:BN-F-0014 BN-F-0017 BN-F-0019 BN-F-0021 -->。Lemlist 将套餐拆分为按发信量计费的 Email 档（5 万封/月起）与按席位计费的 Multichannel 档，额外邮箱/电话增补积分需单独加购。"
                ),
                "pricing_rows_en": [
                    ("Sandbox / Free Start", "14-day cloud free trial (Multichannel features excluding calls + 200 free email-finding credits)", "$0 (3 free live sandbox searches on macOS or Windows, zero credit card)"),
                    ("Email-Only Tier", "Email plan: $69/mo monthly or $55/mo annual ($660/yr for 50,000 emails/mo; enrichment credits extra)", "24-Hour Live Sprint Pass at $9 (¥39, up to 25 test emails) or Pro Annual at $199/yr (¥1,280/yr)"),
                    ("Team &amp; Multichannel Tier", "Multichannel: $109/user/mo monthly or $87/user/mo annual ($1,044/user/yr; 5 seats = $5,220/yr)", "5-Seat Enterprise Team Suite at $499/yr (¥2,980/yr) for 5 independent PCs (~$99/seat/yr)"),
                    ("Europe &amp; Minor-Language Research", "Cloud B2B lead database with credit-based waterfall enrichment; optimized for English SaaS outreach", "Built-in 24-language research across German Impressum, French Mentions legales, and EU trade sites"),
                    ("Ramp-Up &amp; Domain Guardrails", "Cloud lemwarm warm-up pool plus high-volume sequences (50,000 to 1,000,000 emails/mo tiers)", "Direct corporate SMTP/IMAP with 30/day (+10/week) ramp, 150/day cap, and 5% hard-bounce auto-pause"),
                    ("Data Privacy &amp; Storage", "Prospect lists, sequences, and mailbox integrations hosted on Lemlist cloud servers", "Local <a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite WAL</a> database on disk; credentials in macOS Keychain / Windows DPAPI"),
                ],
                "pricing_rows_zh": [
                    ("免付费体验", "14 天云端免费试用（含 Multichannel 主要功能但不含应用内通话 + 200 条找邮积分）", "$0（每台 Mac/Windows 新机免费试搜 3 次，免注册免绑卡）"),
                    ("单邮件入门档位", "Email 档：月付 $69/月，年付 $55/月（$660/年，50,000 封/月；找邮增补积分需另购）", "24 小时实战体验卡 ¥39（$9，含 25 封实测发信）或专业年卡 ¥1,280/年（$199/年）"),
                    ("团队与多渠道档", "Multichannel 档：月付 $109/席位/月，年付 $87/席位/月（$1,044/席位/年；5 人团队 $5,220/年）", "5 席位企业团队版 ¥2,980/年（$499/年），覆盖 5 台独立电脑（约 $99/席位/年）"),
                    ("欧洲小语种研究", "云端数据库按积分瀑布流补全，重心偏英文 SaaS 线索与领英触达", "内置 24 国母语检索，直读德国 Impressum、法国法定声明与欧洲批发商官网"),
                    ("养号与护域策略", "依赖云端 lemwarm 预热池与高发信量档位（5 万至 100 万封/月）", "本机直连自有企业邮 SMTP/IMAP，执行 30 封/天（每周 +10、上限 150）与 5% 硬退信熔断"),
                    ("客户隐私与存储", "买家名单、序列记录与邮箱授权托管在 Lemlist 云端服务器", "本机 <a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite WAL</a> 文件（支持 30 日 + 12 月快照）；凭证存于 Keychain / DPAPI"),
                ],
                "svg_title_en": "Comparison between Lemlist cloud multichannel subscriptions and BuyerNova local-first export CRM",
                "svg_title_zh": "Lemlist 云端多渠道订阅与 BuyerNova 本地优先制造外贸 CRM 架构对比图",
                "svg_caption_en": "Figure: Architectural comparison between Lemlist cloud per-user multichannel SaaS and BuyerNova local-first B2B export CRM (Verified 2026-12-14).",
                "svg_caption_zh": "图示：Lemlist 云端多渠道外联订阅与 BuyerNova 本地优先 B2B 制造外贸 CRM 架构边界对比（核验于 2026-12-14）。",
                "svg_left_title": "Lemlist (Cloud Multichannel)",
                "svg_left_l1": "$69/mo Email or $109/user/mo Multichannel",
                "svg_left_l2": "LinkedIn automation &amp; cloud lemwarm",
                "svg_left_l3": "Vendor cloud storage + credit add-ons",
                "svg_right_title": "BuyerNova (Local-First CRM)",
                "svg_right_l1": "Flat $199/yr (5 seats $499/yr)",
                "svg_right_l2": "30/day (+10/wk) + 5% bounce pause",
                "svg_right_l3": "Local SQLite WAL + 24-lang EU research",
                "decision_rows_en": [
                    ("LinkedIn &amp; Cloud Calling", "Automates LinkedIn visits, voice messages, and in-app VoIP calls inside one cloud sequence.", "Focused on direct corporate email outreach, local WhatsApp chat archiving, and export quote/PI tracking."),
                    ("European Manufacturing Buyers", "Built primarily for SaaS SDR teams targeting English LinkedIn profiles and US/EU tech companies.", "Researches industrial distributors and importers across 24 native languages, reading EU Impressum and wholesale pages directly."),
                    ("Domain Warm-Up &amp; Safety", "Uses cloud lemwarm peer pools alongside high-volume monthly sending tiers.", "Sends strictly through your corporate SMTP/IMAP with a 30/day (+10/week) ramp, SPF/DMARC gate, and 5% hard-bounce auto-pause."),
                    ("Export Quote &amp; CRM Ownership", "Syncs engagement events to external cloud CRMs (HubSpot, Pipedrive, Salesforce) for an extra license.", "Includes a built-in local SQLite WAL CRM with 10 export pipeline stages, locked quotation/PI versioning, and CBM freight math."),
                    ("5-Seat Annual Cost", "5 users on Multichannel billed annually cost $5,220/year before extra enrichment credit packs.", "5-Seat Enterprise Team Suite costs $499/year flat (¥2,980/year) with zero per-seat monthly renewal."),
                ],
                "decision_rows_zh": [
                    ("领英自动化与云端外呼", "在一个云端序列里串联 LinkedIn 自动化触达、语音消息与应用内 VoIP 外呼。", "专注外贸工厂高频刚需：企业邮箱直发、本地 WhatsApp 聊天存档与报价/PI 跟进。"),
                    ("欧洲制造业买家挖掘", "更贴合主打领英英文画像的 SaaS 销售团队，小语种制造分销商覆盖依赖积分库。", "内置 24 国母语词库，直接解析德国 Impressum、法国 Mentions legales 与欧洲批发商官网。"),
                    ("域名预热与安全边界", "配套云端 lemwarm 预热池与高月度发信档位。", "直连公司企业邮 SMTP/IMAP，本机执行 30 封/天（每周 +10）保守升温、SPF/DMARC 门禁与 5% 硬退信暂停。"),
                    ("报价单与本地 CRM 归属", "主要负责外联序列，成交管理通常还需另买 HubSpot、Pipedrive 或 Salesforce。", "内置本机 SQLite WAL 外贸 CRM，覆盖 10 阶段商机看板、报价/PI 版本锁定与 CBM 运费计算。"),
                    ("5 人外贸团队年预算", "5 席位 Multichannel 年付合计 $5,220/年，另加额外找邮增补积分费用。", "5 席位企业团队版一次性 $499/年（¥2,980/年），无月度按人头续费。"),
                ],
                "eu_note_en": (
                    "Before contacting European importers from your corporate domain, verify DNS compliance against "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">IETF RFC 7208 SPF</a> (10-lookup limit), "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 DMARC</a>, and "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google Email Sender Guidelines</a>. "
                    "Check your sending domain now in our <a href=\"/tools\">Free Email Deliverability Toolbox</a> or inspect our <a href=\"/security\">Local-First Security Architecture</a>."
                ),
                "eu_note_zh": (
                    "使用自有企业邮联络欧洲制造买家前，请先对照 "
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">IETF RFC 7208 SPF</a>（不超过 10 次查询）、"
                    "<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">RFC 7489 DMARC</a> 与 "
                    "<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google 发件人指南</a> 完成配置。"
                    "您可立即使用 <a href=\"/zh/tools\">BuyerNova 免费外贸邮箱工具箱</a> 体检，或查看 <a href=\"/zh/security\">本地优先安全架构页</a>。"
                ),
                "faqs_en": [
                    ("When should a team choose Lemlist instead of BuyerNova?", "Choose Lemlist if your SDR team relies heavily on automated LinkedIn touchpoints, in-app VoIP calling, and native HubSpot or Salesforce cloud sync across high-volume email campaigns."),
                    ("How does Lemlist pricing compare to BuyerNova for a 5-person export team?", "Per the <a href=\"https://www.lemlist.com/pricing\" target=\"_blank\" rel=\"noopener\">Lemlist official pricing page</a> (Verified 2026-12-14), the Email plan starts at $69/month ($660/year annually, enrichment credits extra) and Multichannel costs $109/user/month ($87/user/month annually, or $5,220/year for 5 seats). BuyerNova costs $199/year for Pro (1 machine) or $499/year flat for 5 independent export seats."),
                    ("Why do European B2B manufacturing exporters prefer local-first buyer research?", "Many European regional distributors and wholesalers are not active on English SaaS directories. BuyerNova searches in 24 native languages, inspects public /impressum and /wholesale pages, runs local MX/SMTP verification before sending, and keeps your buyer list inside local SQLite files on your own disk."),
                    ("Can I test BuyerNova on my Mac or Windows PC before buying an annual license?", "Yes. Download BuyerNova from our <a href=\"/download\">Download Page</a> to run 3 free live sandbox searches with no credit card. When you want to test live corporate mailbox sends, the 24-Hour Live Sprint Pass is $9 (¥39) for up to 25 test emails."),
                ],
                "faqs_zh": [
                    ("什么团队更适合继续使用 Lemlist？", "如果您的销售开发团队高度依赖 LinkedIn 自动化私信、应用内 VoIP 语音外呼，并需要把高频邮件序列直接同步到 HubSpot 或 Salesforce 云端 CRM，Lemlist 会更契合。"),
                    ("5 人外贸工厂团队用 Lemlist 和 BuyerNova 一年差多少钱？", "据 <a href=\"https://www.lemlist.com/pricing\" target=\"_blank\" rel=\"noopener\">Lemlist 官方定价页</a>（2026-12-14 核验），Email 档年付起步 $660/年（增补积分另计），Multichannel 档年付 $87/席位/月，5 人合计 $5,220/年；BuyerNova 专业年卡为 $199/年（¥1,280），5 席位团队版一次性 $499/年（¥2,980），无月度续费。"),
                    ("为什么做欧洲 B2B 制造出口更适合本地优先研究 + 自有邮箱？", "大量欧洲区域批发商与工业分销商并未活跃在英文 SaaS 线索库中。BuyerNova 支持 24 国母语检索并读取欧洲法定信息页与批发页，在本地完成 MX/SMTP 核验，发信严格执行 30 封/天（每周 +10）升温与 5% 硬退信熔断，客户档案全部保存在您本机 SQLite 硬盘中。"),
                    ("正式购买年卡前可以在本机先试用 BuyerNova 吗？", "可以。前往 <a href=\"/zh/download\">官方下载页</a> 安装 macOS 或 Windows 桌面端即可免注册免费试搜 3 次；需要用自有企业邮实测发信时，可选择 ¥39（$9）24 小时实战体验卡（含最多 25 封实测发信）。"),
                ],
                "related_en": [
                    ("/alternatives", "All B2B Export CRM Alternatives Hub"),
                    ("/alternatives/smartlead", "Smartlead Alternative for Local-First Safe Ramp-Up"),
                    ("/alternatives/instantly", "Instantly.ai Alternative for Export Outreach"),
                    ("/solutions/europe-b2b-importer-discovery", "Europe B2B Importer Discovery Playbook"),
                    ("/security", "Local-First SQLite & Keychain/DPAPI Security"),
                    ("/tools", "Free Email Deliverability & DNS Toolbox"),
                ],
                "related_zh": [
                    ("/zh/alternatives", "全部外贸 CRM 竞品对比枢纽"),
                    ("/zh/alternatives/smartlead", "Smartlead 替代方案：本地优先安全养号"),
                    ("/zh/alternatives/instantly", "Instantly.ai 替代方案：企业邮箱外贸 CRM"),
                    ("/zh/solutions/europe-b2b-importer-discovery", "欧洲 6 国小语种进口商开发方案"),
                    ("/zh/security", "本地 SQLite 与钥匙串加密安全架构"),
                    ("/zh/tools", "免费外贸邮箱送达率与 DNS 工具箱"),
                ],
            },
        ]

        for ap in alt_pages_spec:
            ap_vdate = ap.get("verified_date", "2026-12-13")
            ap_url = f"{site_url}{pfx}{ap['slug']}"
            ap_faqs = ap["faqs_zh"] if zh else ap["faqs_en"]
            ap_faq_html = "".join(
                f"""
            <details class="faq-item" {'open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <p>{ans}</p>
            </details>"""
                for i, (q, ans) in enumerate(ap_faqs)
            )
            ap_pricing_rows = "".join(
                f"<tr><td><strong>{dim}</strong></td><td>{comp_v}</td><td>{bn_v}</td></tr>"
                for dim, comp_v, bn_v in (ap["pricing_rows_zh"] if zh else ap["pricing_rows_en"])
            )
            ap_decision_rows = "".join(
                f"<tr><td><strong>{dim}</strong></td><td>{comp_v}</td><td>{bn_v}</td></tr>"
                for dim, comp_v, bn_v in (ap["decision_rows_zh"] if zh else ap["decision_rows_en"])
            )
            ap_related_links = " · ".join(
                f'<a href="{href}">{label}</a>'
                for href, label in (ap["related_zh"] if zh else ap["related_en"])
            )
            ap_svg_title = ap["svg_title_zh"] if zh else ap["svg_title_en"]
            ap_svg_cap = ap["svg_caption_zh"] if zh else ap["svg_caption_en"]
            ap_body = f"""
    <!-- kb:BN-F-0001 BN-F-0003 BN-F-0007 BN-F-0011 BN-F-0014 BN-F-0019 BN-F-0041 BN-F-0048 BN-F-0049 BN-F-0050 BN-F-0109 BN-F-0138 BN-F-0205 -->
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/alternatives">{'竞品对比枢纽' if zh else 'Alternatives'}</a> / {ap['crumb_zh'] if zh else ap['crumb_en']}</p>
        <div class="section-head" style="text-align:left;max-width:880px;margin:0 0 24px">
          <div class="eyebrow">⚖️ {'客观架构对比 · 价格核验于 ' + ap_vdate + ' · 不设主观排名' if zh else 'OBJECTIVE COMPARISON · PRICING VERIFIED ' + ap_vdate + ' · UNRANKED'}</div>
          <h1 style="font-size:clamp(30px,4.4vw,46px);line-height:1.14;margin:0 0 14px">{ap['h1_zh'] if zh else ap['h1_en']}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px;line-height:1.68">{ap['quick_zh'] if zh else ap['quick_en']}</p>
          <p style="margin:12px 0 0;font-size:13px;color:var(--muted)">{'作者：' if zh else 'By '}<a href="{pfx}/about">Hugo He</a> · Updated {ap_vdate} · <a href="{ap['comp_url']}" target="_blank" rel="noopener">{ap['comp_name']} {'官方定价页 ↗' if zh else 'Official Pricing ↗'}</a></p>
        </div>

        <div class="hero-ctas" style="justify-content:flex-start;margin-bottom:28px">
          <a class="btn btn-primary" href="{pfx}/download">⬇️ {'免费下载试搜 3 次 →' if zh else 'Test 3 Free Sandbox Searches →'}</a>
          <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'查看 BuyerNova 透明年费 →' if zh else 'View Flat Annual Pricing →'}</a>
          <a class="btn btn-secondary" href="{pfx}/alternatives">⚖️ {'返回全部竞品对比枢纽 →' if zh else 'All Alternatives Hub →'}</a>
        </div>

        <div class="card" style="margin-bottom:28px">
          <span class="card-badge">{'📊 公开套餐与架构参数对比 · 核验于 ' + ap_vdate if zh else '📊 VERIFIED PRICING &amp; ARCHITECTURE · VERIFIED ' + ap_vdate}</span>
          <h2 style="margin:10px 0 10px;font-size:24px">{ap['comp_name'] + ' vs BuyerNova：价格、限额与数据存储对比' if zh else ap['comp_name'] + ' vs BuyerNova: Verified Pricing, Limits &amp; Architecture'}</h2>
          <p style="margin:0 0 14px;color:var(--muted);font-size:14.5px">{ap['pricing_intro_zh'] if zh else ap['pricing_intro_en']}</p>
          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>{'对比维度' if zh else 'Dimension'}</th>
                  <th>{ap['comp_name']} ({'核验于 ' + ap_vdate if zh else 'Verified ' + ap_vdate})</th>
                  <th>BuyerNova ({'核验于 ' + ap_vdate if zh else 'Verified ' + ap_vdate})</th>
                </tr>
              </thead>
              <tbody>{ap_pricing_rows}</tbody>
            </table>
          </div>
          <figure style="margin:22px 0 0;padding:16px;border:1px solid var(--border);border-radius:12px;background:var(--bg)">
            <svg viewBox="0 0 820 132" width="100%" height="auto" role="img" aria-label="{esc(ap_svg_title)}">
              <rect x="14" y="14" width="376" height="104" rx="10" fill="#f8fafc" stroke="#475569" stroke-width="1.5"/>
              <text x="202" y="42" text-anchor="middle" font-size="13.5" font-weight="700" fill="#0f172a">{esc(ap['svg_left_title'])}</text>
              <text x="202" y="66" text-anchor="middle" font-size="11.5" fill="#334155">{esc(ap['svg_left_l1'])}</text>
              <text x="202" y="86" text-anchor="middle" font-size="11.5" fill="#475569">{esc(ap['svg_left_l2'])}</text>
              <text x="202" y="106" text-anchor="middle" font-size="11" fill="#1d4ed8">{esc(ap['svg_left_l3'])}</text>

              <rect x="430" y="14" width="376" height="104" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
              <text x="618" y="42" text-anchor="middle" font-size="13.5" font-weight="700" fill="#0f172a">{esc(ap['svg_right_title'])}</text>
              <text x="618" y="66" text-anchor="middle" font-size="11.5" fill="#334155">{esc(ap['svg_right_l1'])}</text>
              <text x="618" y="86" text-anchor="middle" font-size="11.5" fill="#475569">{esc(ap['svg_right_l2'])}</text>
              <text x="618" y="106" text-anchor="middle" font-size="11" fill="#0a7b68">{esc(ap['svg_right_l3'])}</text>
            </svg>
            <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{esc(ap_svg_cap)}</figcaption>
          </figure>
        </div>

        <div class="card" style="margin-bottom:28px">
          <span class="card-badge">{'🧭 客观选型边界矩阵' if zh else '🧭 OBJECTIVE DECISION BOUNDARIES'}</span>
          <h2 style="margin:10px 0 12px;font-size:24px">{'何时应选择 ' + ap['comp_name'] + ' vs 何时应选择 BuyerNova' if zh else 'When to Choose ' + ap['comp_name'] + ' vs When to Choose BuyerNova'}</h2>
          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>{'业务场景' if zh else 'Decision Factor'}</th>
                  <th>{'选择 ' + ap['comp_name'] + ' 更合适' if zh else 'When to Choose ' + ap['comp_name']}</th>
                  <th>{'选择 BuyerNova 更合适' if zh else 'When to Choose BuyerNova'}</th>
                </tr>
              </thead>
              <tbody>{ap_decision_rows}</tbody>
            </table>
          </div>
          <p style="margin:16px 0 0;font-size:14.5px;color:var(--muted);line-height:1.68">{ap['eu_note_zh'] if zh else ap['eu_note_en']}</p>
        </div>

        <div style="margin-top:34px;max-width:880px">
          <h2 style="margin:0 0 16px;font-size:24px">{'常见问题（FAQ）' if zh else 'Frequently Asked Questions'}</h2>
          <div class="faq-list">{ap_faq_html}</div>
        </div>

        <div class="card" style="margin-top:28px">
          <p style="margin:0;font-size:14px;color:var(--muted)">{'相关对比与实用工具：' if zh else 'Related comparisons &amp; free tools: '}{ap_related_links}</p>
        </div>
      </div>
    </section>"""

            ap_schemas = [
                {
                    "@type": "Article",
                    "headline": ap["h1_zh"] if zh else ap["h1_en"],
                    "description": ap["desc_zh"] if zh else ap["desc_en"],
                    "author": {"@type": "Person", "name": "Hugo He", "url": f"{site_url}{pfx}/about"},
                    "publisher": {"@id": f"{site_url}/#organization"},
                    "datePublished": f"{ap_vdate}T00:00:00Z",
                    "dateModified": f"{ap_vdate}T00:00:00Z",
                    "image": f"{site_url}/assets/og-cover.png",
                    "mainEntityOfPage": ap_url,
                },
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                        {"@type": "ListItem", "position": 2, "name": "竞品对比枢纽" if zh else "Alternatives", "item": f"{site_url}{pfx}/alternatives"},
                        {"@type": "ListItem", "position": 3, "name": ap["crumb_zh"] if zh else ap["crumb_en"], "item": ap_url},
                    ],
                },
                {
                    "@type": "FAQPage",
                    "mainEntity": [
                        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", ans)}}
                        for q, ans in ap_faqs
                    ],
                },
            ]
            write_page(
                ap["slug"],
                zh,
                ap["title_zh"] if zh else ap["title_en"],
                ap["desc_zh"] if zh else ap["desc_en"],
                ap_body,
                ap_schemas,
                active_nav="alternatives",
            )

        # 3A-5. SOLUTIONS HUB (G-B6): /solutions (+ /zh/solutions)
        sol_svg_caption = (
            "BuyerNova 外贸场景方案矩阵：从欧洲小语种进口商开发与工厂本地 CRM 两大核心方案出发，覆盖化妆品、五金工具、独立站 DTC 与外贸 SOHO 工作流。"
            if zh
            else "BuyerNova export solution map: core playbooks for European multilingual importer discovery and local-first factory CRM, plus vertical workflows for cosmetics, hardware, indie DTC, and solo exporters."
        )
        solutions_body = f"""
    <!-- kb:BN-F-0001 BN-F-0007 BN-F-0036 BN-F-0041 BN-F-0048 BN-F-0070 BN-F-0205 -->
    <section class="hero" style="padding-bottom:24px">
      <div class="container">
        <div class="eyebrow">🧭 {'外贸行业与市场方案总览 · 更新于 ' + LASTMOD_TOKEN + ' · 维护者：Hugo He' if zh else 'EXPORT SOLUTIONS HUB · Updated ' + LASTMOD_TOKEN + ' · Maintained by Hugo He'}</div>
        <h1>{'B2B 外贸买家研究与本地化出口 CRM 解决方案' if zh else 'B2B Buyer Research &amp; Local-First Export CRM Solutions'}</h1>
        <p class="hero-sub">{'不同出口团队面临完全不同的获客瓶颈：开发欧洲德法西意荷波小语种进口商，难点在母语关键词与法定主体页核验；而 OEM/ODM 工厂与多产线外贸团队，难点在防止离职飞单、多品牌隔离发信与保守养号。以下汇总 BuyerNova 全部已验证的地域与行业落地工作流。' if zh else 'Different export teams face different bottlenecks. Finding European regional importers requires native-language queries and statutory legal-notice verification, while OEM/ODM factories need local SQLite asset ownership, multi-brand workspace isolation, and conservative mailbox pacing. Browse our flagship regional and operational export playbooks below.'}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary" href="{pfx}/solutions/europe-b2b-importer-discovery">🇪🇺 {'欧洲小语种进口商开发方案 →' if zh else 'Europe B2B Importer Discovery →'}</a>
          <a class="btn btn-secondary" href="{pfx}/solutions/export-factory-local-crm">🏭 {'外贸工厂本地化 CRM 方案 →' if zh else 'Export Factory Local-First CRM →'}</a>
          <a class="btn btn-secondary" href="{pfx}/download">⬇️ {'免费下载试搜 3 次 →' if zh else 'Download Free (3 Searches) →'}</a>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <h2>{'五大旗舰解决方案' if zh else 'Five Flagship Export Solutions'}</h2>
          <p>{'每套方案均包含真实工作流步骤、参数核验表、发信护域规则与可直接在桌面端复现的本地配置。' if zh else 'Each flagship solution includes verified workflow steps, decision tables, deliverability guardrails, and local desktop configuration guides.'}</p>
        </div>
        <div class="bento-grid">
          <div class="card" style="border:1.5px solid var(--accent)">
            <span class="card-badge">SOLUTION 01 · REGIONAL MARKETS</span>
            <h3><a href="{pfx}/solutions/europe-b2b-importer-discovery">{'欧洲 6 国小语种进口商与区域批发商开发方案' if zh else 'Europe B2B Importer &amp; Wholesaler Discovery'}</a></h3>
            <p>{'覆盖德国、法国、西班牙、意大利、荷兰与波兰 6 大市场。用 24 国母语检索本土批发商公开官网，结合欧盟法定信息页（Impressum、Mentions legales、Aviso Legal、Note Legali）提取决策人，并在本机完成 MX/SMTP 核验。' if zh else 'Built for Germany, France, Spain, Italy, the Netherlands, and Poland. Research regional wholesalers in 24 native languages, verify decision-makers via statutory legal-notice pages (Impressum, Mentions legales, Aviso Legal, Note Legali), and run local MX/SMTP checks before sending.'}</p>
            <p style="margin:12px 0 0"><a class="btn btn-primary btn-sm" href="{pfx}/solutions/europe-b2b-importer-discovery">{'进入欧洲小语种开发方案 →' if zh else 'Open Europe Discovery Playbook →'}</a></p>
          </div>
          <div class="card" style="border:1.5px solid var(--accent)">
            <span class="card-badge">SOLUTION 02 · OEM / ODM FACTORIES</span>
            <h3><a href="{pfx}/solutions/export-factory-local-crm">{'外贸工厂与工贸一体本地化 CRM 与多工作区方案' if zh else 'Local-First Export Factory CRM &amp; Multi-Workspace'}</a></h3>
            <p>{'面向制造型工厂与工贸一体团队。所有买家档案、报价与附件留在公司本机 SQLite 硬盘（零云端上传防飞单），支持多品牌独立工作区与发件抬头隔离、8 语种实时界面切换，以及 30 封/天（每周 +10）保守养号。' if zh else 'Designed for OEM/ODM manufacturers and trading teams. Keep buyer dossiers, quotes, and attachments inside local SQLite WAL databases on company hardware, isolate multiple product lines across separate workspaces, and enforce 30/day (+10/week) mailbox protection.'}</p>
            <p style="margin:12px 0 0"><a class="btn btn-primary btn-sm" href="{pfx}/solutions/export-factory-local-crm">{'进入工厂本地 CRM 方案 →' if zh else 'Open Factory Local CRM Playbook →'}</a></p>
          </div>
          <div class="card" style="border:1.5px solid var(--accent)">
            <span class="card-badge">SOLUTION 03 · DACH DISTRIBUTORS</span>
            <h3><a href="{pfx}/solutions/dach-b2b-distributor-outreach">{'德语区 DACH（德奥瑞）经销商开发与 Impressum 合规方案' if zh else 'DACH B2B Distributor Discovery &amp; Impressum Outreach'}</a></h3>
            <p>{'专攻德国（.de）、奥地利（.at）与瑞士（.ch）区域经销商：结合 TLD 语种校准（.ch 自动区分 de+fr）、法定 Impressum 核验与原生德语落款，实测 121 家德国域名实现 2.48% 真人商业意向率。' if zh else 'Built for Germany (.de), Austria (.at), and Switzerland (.ch) distributors: TLD language calibration (de+fr for .ch), statutory Impressum review, and native German sign-offs backed by our 2.48% human-intent benchmark across 121 .de domains.'}</p>
            <p style="margin:12px 0 0"><a class="btn btn-primary btn-sm" href="{pfx}/solutions/dach-b2b-distributor-outreach">{'进入 DACH 德语区方案 →' if zh else 'Open DACH Distributor Playbook →'}</a></p>
          </div>
          <div class="card" style="border:1.5px solid var(--accent)">
            <span class="card-badge">SOLUTION 04 · UK &amp; US WHOLESALE</span>
            <h3><a href="{pfx}/solutions/uk-us-wholesale-buyer-discovery">{'英美批发商与进口商开发及企业邮安全养号方案' if zh else 'UK &amp; US Wholesale Buyer Discovery &amp; Direct SMTP Ramp'}</a></h3>
            <p>{'面向英国（.uk / .co.uk）与美国（.com / .us）批发渠道买家：识别真实 /wholesale 与 /trade-account 页面，叠加 RFC 7208/6376/7489 认证、30 封/天（每周 +10）保守升温与发信前防垃圾箱文案体检。' if zh else 'Built for UK (.uk / .co.uk) and US (.com / .us) wholesalers and importers: filters real /wholesale and /trade-account sites, enforces RFC 7208/6376/7489 alignment, 30/day (+10/week) direct SMTP ramping, and pre-send spam/AI-slop linting.'}</p>
            <p style="margin:12px 0 0"><a class="btn btn-primary btn-sm" href="{pfx}/solutions/uk-us-wholesale-buyer-discovery">{'进入英美批发商方案 →' if zh else 'Open UK &amp; US Wholesale Playbook →'}</a></p>
          </div>
          <div class="card" style="border:1.5px solid var(--accent)">
            <span class="card-badge">SOLUTION 05 · MIDDLE EAST (UAE &amp; SAUDI)</span>
            <h3><a href="{pfx}/solutions/middle-east-uae-saudi-b2b-buyer-discovery">{'中东阿联酋与沙特 B2B 进口商开发与本地 CRM 方案' if zh else 'Middle East (UAE &amp; Saudi) B2B Importer Research'}</a></h3>
            <p>{'面向阿联酋（.ae）、沙特（.sa）及海湾六国贸易商：结合阿拉伯语（ar）+ 英文双轨研究、本地 MX/SMTP 核验、30 封/天保守养号，以及企业邮与官方 WhatsApp 聊天记录一体化 SQLite 档案库。' if zh else 'Built for UAE (.ae), Saudi Arabia (.sa), and GCC trading houses: Arabic (ar) + English dual-track discovery, local MX/SMTP verification, 30/day (+10/week) ramp, and unified corporate email + WhatsApp Export chat SQLite CRM.'}</p>
            <p style="margin:12px 0 0"><a class="btn btn-primary btn-sm" href="{pfx}/solutions/middle-east-uae-saudi-b2b-buyer-discovery">{'进入中东进口商开发方案 →' if zh else 'Open Middle East Importer Playbook →'}</a></p>
          </div>
          <div class="card" style="border:1.5px solid var(--accent)">
            <span class="card-badge">SOLUTION 06 · JAPAN &amp; KOREA</span>
            <h3><a href="{pfx}/solutions/japan-korea-b2b-importer-research">{'日本与韩国 B2B 贸易商与进口商开发方案' if zh else 'Japan and Korea B2B Importer Research'}</a></h3>
            <p>{'面向日本（.co.jp / .jp）专门商社与韩国（.co.kr / .kr）进口贸易公司：结合日语（ja）/韩语（ko）+ 英文双轨研究、JST/KST UTC+9 商务窗口发送、本地 MX/SMTP 核验与版本化报价本地 SQLite CRM。' if zh else 'Built for Japan (.co.jp / .jp) trading houses and South Korea (.co.kr / .kr) importers: Japanese (ja) and Korean (ko) dual-track discovery, JST/KST UTC+9 business-window pacing, local MX/SMTP verification, and versioned SQLite CRM.'}</p>
            <p style="margin:12px 0 0"><a class="btn btn-primary btn-sm" href="{pfx}/solutions/japan-korea-b2b-importer-research">{'进入日韩贸易商开发方案 →' if zh else 'Open Japan &amp; Korea Importer Playbook →'}</a></p>
          </div>
          <div class="card" style="border:1.5px solid var(--accent)">
            <span class="card-badge">SOLUTION 07 · LATIN AMERICA (ES / PT)</span>
            <h3><a href="{pfx}/solutions/latin-america-spanish-portuguese-buyer-discovery">{'拉美西语与葡语 B2B 买家研究与经销商开发方案' if zh else 'Latin America Spanish &amp; Portuguese B2B Buyer Research'}</a></h3>
            <p>{'面向墨西哥（.com.mx）、巴西（.com.br）、智利（.cl）与哥伦比亚（.com.co）批发商和进口商：内置西班牙语（es）与葡萄牙语（pt）双轨检索、西葡语自动退订识别、美洲 UTC-6 至 UTC-3 商务窗口与本地 SQLite CRM。' if zh else 'Built for Mexico (.com.mx), Brazil (.com.br), Chile (.cl), and Colombia (.com.co) wholesalers and importers: native Spanish (es) and Portuguese (pt) search, multilingual opt-out detection, UTC-6 to UTC-3 business-window pacing, and local SQLite CRM.'}</p>
            <p style="margin:12px 0 0"><a class="btn btn-primary btn-sm" href="{pfx}/solutions/latin-america-spanish-portuguese-buyer-discovery">{'进入拉美西葡语开发方案 →' if zh else 'Open Latin America Buyer Playbook →'}</a></p>
          </div>
          <div class="card" style="border:1.5px solid var(--accent)">
            <span class="card-badge">SOLUTION 08 · FRANCE &amp; BENELUX (FR / NL)</span>
            <h3><a href="{pfx}/solutions/france-benelux-b2b-distributor-research">{'法国、比利时与荷兰 B2B 经销商与进口商开发方案' if zh else 'France, Belgium &amp; Netherlands B2B Distributor Outreach'}</a></h3>
            <p>{'面向法国（.fr）、比利时（.be）与荷兰（.nl）区域进口商和品牌分销商：内置法语（fr）与荷兰语（nl）母语检索、CNIL B2B 退出制合规护栏、CET/CEST 08:30-17:30 窗口 30 封/天直发与本机 SQLite 档案库。' if zh else 'Built for France (.fr), Belgium (.be), and Netherlands (.nl) importers and wholesale distributors: native French (fr) and Dutch (nl) buyer research, CNIL B2B opt-out compliance, CET/CEST 08:30-17:30 pacing, and local SQLite CRM.'}</p>
            <p style="margin:12px 0 0"><a class="btn btn-primary btn-sm" href="{pfx}/solutions/france-benelux-b2b-distributor-research">{'进入法国与比荷卢开发方案 →' if zh else 'Open France &amp; Benelux Playbook →'}</a></p>
          </div>
        </div>

        <figure style="margin:24px 0 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 820 140" width="100%" height="auto" role="img" aria-label="{esc(sol_svg_caption)}">
            <rect x="12" y="20" width="184" height="98" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="104" y="54" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">1. Native Research</text>
            <text x="104" y="76" text-anchor="middle" font-size="11" fill="#475569">24 languages + EU Impressum</text>

            <rect x="216" y="20" width="184" height="98" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="308" y="54" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">2. Local Pre-Check</text>
            <text x="308" y="76" text-anchor="middle" font-size="11" fill="#475569">MX + SMTP + RFC 7505 Null MX</text>

            <rect x="420" y="20" width="184" height="98" rx="10" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
            <text x="512" y="54" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">3. Safe Outreach</text>
            <text x="512" y="76" text-anchor="middle" font-size="11" fill="#475569">30/day (+10/wk) + 5% pause</text>

            <rect x="624" y="20" width="184" height="98" rx="10" fill="#f8fafc" stroke="#64748b" stroke-width="1.5"/>
            <text x="716" y="54" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">4. Local SQLite CRM</text>
            <text x="716" y="76" text-anchor="middle" font-size="11" fill="#475569">Quotes + IMAP + Audit Log</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{esc(sol_svg_caption)}</figcaption>
        </figure>
      </div>
    </section>

    <section class="section" style="padding-top:0">
      <div class="container">
        <div class="section-head">
          <h2>{'按团队规模与垂直行业匹配指南' if zh else 'Match Your Team Size &amp; Export Vertical'}</h2>
          <p>{'遵循 <a href="https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=CELEX:32000L0031" target="_blank" rel="noopener">EU e-Commerce Directive (2000/31/EC)</a> 公开商事透明原则与 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a> / <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a> 邮件认证标准，选择最契合贵司业务线的实战指南。' if zh else 'Grounded in <a href="https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=CELEX:32000L0031" target="_blank" rel="noopener">EU e-Commerce Directive (2000/31/EC)</a> public business disclosures and <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a> / <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a> email authentication standards.'}</p>
        </div>
        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'团队类型 / 行业' if zh else 'Team / Export Vertical'}</th>
                <th>{'核心痛点' if zh else 'Primary Bottleneck'}</th>
                <th>{'推荐方案与指南' if zh else 'Recommended Playbook'}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>{'欧洲小语种 B2B 开发' if zh else 'European Multilingual B2B'}</strong></td>
                <td>{'英文大词竞争饱和，德法西意本土进口商难触达' if zh else 'Saturated English queries miss regional EU importers'}</td>
                <td><a href="{pfx}/solutions/europe-b2b-importer-discovery">{'欧洲 6 国小语种进口商开发方案' if zh else 'Europe B2B Importer Discovery'}</a></td>
              </tr>
              <tr>
                <td><strong>{'德语区 DACH 经销商开发' if zh else 'DACH Distributors (DE / AT / CH)'}</strong></td>
                <td>{'英文模板石沉大海，瑞士双语与法定 Impressum 合规难把握' if zh else 'English pitches fail; Swiss bilingual &amp; Impressum compliance'}</td>
                <td><a href="{pfx}/solutions/dach-b2b-distributor-outreach">{'德语区 DACH 经销商开发与 Impressum 合规方案' if zh else 'DACH B2B Distributor Outreach'}</a></td>
              </tr>
              <tr>
                <td><strong>{'英美批发商与进口商开发' if zh else 'UK &amp; US Wholesale Buyers'}</strong></td>
                <td>{'Google/M365 过滤严苛，未核验退信与 AI 模板易烧主域名' if zh else 'Strict Google/M365 filtering &amp; spam-prone English copy'}</td>
                <td><a href="{pfx}/solutions/uk-us-wholesale-buyer-discovery">{'英美批发商开发与企业邮安全养号方案' if zh else 'UK &amp; US Wholesale Buyer Discovery'}</a></td>
              </tr>
              <tr>
                <td><strong>{'中东阿联酋与沙特进口商开发' if zh else 'Middle East (UAE &amp; Saudi) Importers'}</strong></td>
                <td>{'阿英双语贸易商难检索，邮件开发后需衔接 WhatsApp 与展会跟进' if zh else 'Bilingual Arabic/English discovery plus email-to-WhatsApp continuity'}</td>
                <td><a href="{pfx}/solutions/middle-east-uae-saudi-b2b-buyer-discovery">{'中东阿联酋与沙特 B2B 进口商开发方案' if zh else 'Middle East UAE Saudi B2B Importer Research'}</a></td>
              </tr>
              <tr>
                <td><strong>{'日本与韩国 B2B 贸易商开发' if zh else 'Japan &amp; Korea Trading Companies'}</strong></td>
                <td>{'纯英文搜不到本土商社与总代，规格报价与 UTC+9 商务窗口要求严格' if zh else 'English queries miss local .co.jp/.co.kr trading houses and spec-heavy workflows'}</td>
                <td><a href="{pfx}/solutions/japan-korea-b2b-importer-research">{'日本与韩国 B2B 贸易商与进口商开发方案' if zh else 'Japan and Korea B2B Importer Research'}</a></td>
              </tr>
              <tr>
                <td><strong>{'拉美西语与葡语经销商开发' if zh else 'Latin America (ES &amp; PT) Distributors'}</strong></td>
                <td>{'墨巴智哥批发商仅用西/葡语建站，跨时区发信与西葡语退信/退订难追踪' if zh else 'Spanish/Portuguese wholesalers missed by English queries; multi-zone UTC-6 to UTC-3 pacing'}</td>
                <td><a href="{pfx}/solutions/latin-america-spanish-portuguese-buyer-discovery">{'拉美西语与葡语 B2B 买家研究与经销商开发方案' if zh else 'Latin America Spanish &amp; Portuguese B2B Buyer Research'}</a></td>
              </tr>
              <tr>
                <td><strong>{'法国、比利时与荷兰经销商开发' if zh else 'France &amp; Benelux (FR &amp; NL) Distributors'}</strong></td>
                <td>{'法荷本土批发商依赖法语/荷兰语官网，且需同时兼顾 CNIL 退出制与 GDPR 数据最小化' if zh else 'French and Dutch wholesalers require native fr/nl search plus GDPR/CNIL opt-out hygiene'}</td>
                <td><a href="{pfx}/solutions/france-benelux-b2b-distributor-research">{'法国、比利时与荷兰 B2B 经销商与进口商开发方案' if zh else 'France, Belgium &amp; Netherlands B2B Distributor Outreach'}</a></td>
              </tr>
              <tr>
                <td><strong>{'OEM / ODM 制造工厂' if zh else 'OEM / ODM Export Factories'}</strong></td>
                <td>{'多条产线防串号、业务员离职防带走客户资产' if zh else 'Preventing CRM data loss and isolating product lines'}</td>
                <td><a href="{pfx}/solutions/export-factory-local-crm">{'外贸工厂本地化 CRM 与多工作区方案' if zh else 'Export Factory Local-First CRM'}</a></td>
              </tr>
              <tr>
                <td><strong>{'化妆品与护肤品出口' if zh else 'Cosmetics &amp; Skincare Exporters'}</strong></td>
                <td>{'独立品牌与区域代理商筛选、合规邮件触达' if zh else 'Finding indie beauty brands and regional distributors'}</td>
                <td><a href="{pfx}/docs/cosmetics-skincare-export-buyer-discovery-guide">{'美妆护肤品外贸买家开发指南' if zh else 'Cosmetics &amp; Skincare Buyer Discovery Guide'}</a></td>
              </tr>
              <tr>
                <td><strong>{'五金工具与工业经销' if zh else 'Hardware &amp; Industrial Tools'}</strong></td>
                <td>{'区域五金批发商与渠道代理多步专业跟进' if zh else 'Reaching regional hardware distributors cleanly'}</td>
                <td><a href="{pfx}/docs/hardware-tools-b2b-distributor-outreach-guide">{'五金工具 B2B 经销商开发指南' if zh else 'Hardware Tools Distributor Outreach Guide'}</a></td>
              </tr>
              <tr>
                <td><strong>{'独立站 DTC / Shopify 品牌开发' if zh else 'Indie DTC &amp; Shopify Brands'}</strong></td>
                <td>{'绕过平台内卷，直接联系海外成长型 DTC 品牌创始人' if zh else 'Connecting with growing overseas DTC brands directly'}</td>
                <td><a href="{pfx}/docs/find-indie-dtc-shopify-buyers-for-export-factories">{'外贸工厂开发海外独立站 DTC 买家指南' if zh else 'Find Indie DTC &amp; Shopify Buyers Guide'}</a></td>
              </tr>
              <tr>
                <td><strong>{'1 人外贸 SOHO 团队' if zh else '1-Person Export SOHO'}</strong></td>
                <td>{'低预算兼顾客户研究、发信保护与日常跟进台账' if zh else 'Running research, safe sending, and CRM on a lean budget'}</td>
                <td><a href="{pfx}/docs/export-soho-1-person-crm-and-outreach-system">{'外贸 SOHO 1 人本地化 CRM 与获客系统搭建指南' if zh else 'Export SOHO 1-Person CRM &amp; Outreach System'}</a></td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="card" style="margin-top:24px">
          <span class="card-badge">{'📊 实证与延伸入口' if zh else '📊 BENCHMARKS &amp; NEXT STEPS'}</span>
          <p style="margin:8px 0 12px;font-size:14.5px;color:var(--muted)">{'发信前可先对照我们的 ' if zh else 'Before launching your first campaign, review our '}<a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'2026 B2B 外贸开发信送达率与回复实测基准（1,263 家）' if zh else '2026 B2B Cold Email Deliverability &amp; Reply Benchmark (1,263 Domains)'}</a>{'，或在 ' if zh else ', compare cloud options in the '}<a href="{pfx}/alternatives">{'竞品替代方案对比枢纽' if zh else 'Alternatives Hub'}</a>{' 与 ' if zh else ' and '}<a href="{pfx}/about">{'关于 BuyerNova' if zh else 'About BuyerNova'}</a>{' 中核验架构边界。' if zh else ' before downloading.'}</p>
          <p style="margin:0;font-size:12.5px;color:var(--muted)">{'作者与维护：Hugo He · 更新日期：' + LASTMOD_TOKEN if zh else 'Author: Hugo He · Updated ' + LASTMOD_TOKEN}</p>
        </div>
      </div>
    </section>"""

        solutions_schema = {
            "@type": "CollectionPage",
            "name": "B2B 外贸买家研究与本地化出口 CRM 解决方案" if zh else "B2B Buyer Research & Local-First Export CRM Solutions",
            "url": f"{site_url}{pfx}/solutions",
            "about": {"@id": f"{site_url}/#organization"},
        }
        solutions_breadcrumb = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                {"@type": "ListItem", "position": 2, "name": "解决方案" if zh else "Solutions", "item": f"{site_url}{pfx}/solutions"},
            ],
        }
        write_page(
            "/solutions",
            zh,
            f"{'B2B 外贸获客与本地化出口 CRM 解决方案总览' if zh else 'B2B Export Buyer Research & Local CRM Solutions'} | {bname}",
            (
                "浏览 BuyerNova 全部外贸 B2B 解决方案：欧洲 6 国小语种进口商开发、外贸工厂本地 SQLite CRM 多工作区隔离，以及美妆、五金与 SOHO 行业实战工作流。"
                if zh
                else "Explore BuyerNova B2B export solutions: Europe multilingual importer discovery, local-first export factory SQLite CRM, and vertical export workflows."
            ),
            solutions_body,
            [solutions_schema, solutions_breadcrumb],
            active_nav="solutions",
        )

        # 3A-6. GLOSSARY (N6): /glossary (+ /zh/glossary)
        glossary_url = f"{site_url}{pfx}/glossary"
        glossary_cats = [
            (
                "cat-auth",
                "1. 邮箱身份认证与 DNS 标准 (RFC)" if zh else "1. Email Authentication & DNS Standards (RFC)",
                [
                    (
                        "spf-10-lookup-limit",
                        "S",
                        "SPF 与 10 次 DNS 查询上限 (RFC 7208)" if zh else "SPF & 10-Lookup Limit (RFC 7208)",
                        (
                            "发件人策略框架（SPF，定义于 <a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">IETF RFC 7208</a>）通过 DNS TXT 记录声明允许代发企业域名邮件的服务器。<a href=\"https://datatracker.ietf.org/doc/html/rfc7208#section-4.6.4\" target=\"_blank\" rel=\"noopener\">RFC 7208 第 4.6.4 节</a>规定单次验证最多执行 10 次 DNS 查询，超出即触发 PermError 并降低送达率。可用 <a href=\"/zh/tools/spf-dmarc-record-generator\">SPF &amp; DMARC 生成器</a> 自检。"
                            if zh
                            else "Sender Policy Framework (SPF, defined in <a href=\"https://datatracker.ietf.org/doc/html/rfc7208\" target=\"_blank\" rel=\"noopener\">IETF RFC 7208</a>) publishes authorized sending hosts in a DNS TXT record. <a href=\"https://datatracker.ietf.org/doc/html/rfc7208#section-4.6.4\" target=\"_blank\" rel=\"noopener\">RFC 7208 Section 4.6.4</a> caps evaluation at 10 DNS lookups; exceeding 10 returns PermError and hurts inbox placement. Verify with our <a href=\"/tools/spf-dmarc-record-generator\">SPF &amp; DMARC Generator</a>."
                        ),
                        "RFC 7208: SPF record evaluation caps DNS-querying mechanisms at 10 lookups to prevent PermError.",
                    ),
                    (
                        "dkim",
                        "D",
                        "DKIM 域名密钥识别邮件 (RFC 6376)" if zh else "DKIM (DomainKeys Identified Mail, RFC 6376)",
                        (
                            "DKIM（<a href=\"https://datatracker.ietf.org/doc/html/rfc6376\" target=\"_blank\" rel=\"noopener\">IETF RFC 6376</a>）使用发件域私钥对邮件头与正文生成加密签名，收件服务器通过 DNS 选择器公钥验签，防止中继篡改。BuyerNova 发信前会自动探测常见 DKIM 选择器（如 default、google、selector1、s1）<!-- kb:BN-F-0047 -->。"
                            if zh
                            else "DKIM (<a href=\"https://datatracker.ietf.org/doc/html/rfc6376\" target=\"_blank\" rel=\"noopener\">IETF RFC 6376</a>) attaches a cryptographic signature to outgoing headers and body text verified against a public key in DNS. BuyerNova probes common selectors such as default, google, selector1, and s1 before outreach<!-- kb:BN-F-0047 -->."
                        ),
                        "RFC 6376: Cryptographic domain signature verifying message integrity and sender identity via DNS selectors.",
                    ),
                    (
                        "dmarc",
                        "D",
                        "DMARC 策略与对齐报告 (RFC 7489)" if zh else "DMARC (RFC 7489)",
                        (
                            "DMARC（<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">IETF RFC 7489</a>）建立在 SPF 与 DKIM 之上，要求发件人 Header From 域名与认证域对齐，并通过 <code>p=none</code>、<code>p=quarantine</code> 或 <code>p=reject</code> 指示收件方处置未授权邮件，同时通过 <code>rua=</code> 回传聚合报告。"
                            if zh
                            else "DMARC (<a href=\"https://datatracker.ietf.org/doc/html/rfc7489\" target=\"_blank\" rel=\"noopener\">IETF RFC 7489</a>) enforces SPF or DKIM identifier alignment with the visible Header From domain and instructs receivers to monitor (p=none), quarantine, or reject spoofed mail while sending aggregate reports to rua addresses."
                        ),
                        "RFC 7489: Policy and reporting protocol aligning SPF/DKIM with the visible Header From domain.",
                    ),
                    (
                        "mx-record",
                        "M",
                        "MX 邮件交换记录 (RFC 5321)" if zh else "MX Record (Mail Exchanger, RFC 5321)",
                        (
                            "MX 记录（<a href=\"https://datatracker.ietf.org/doc/html/rfc5321\" target=\"_blank\" rel=\"noopener\">IETF RFC 5321</a>）指明负责接收目标域名邮件的服务器主机名与优先级。发信前核查收件人域名 MX 记录，可在不建立外发连接的前提下剔除失效或未开通企业邮的域名<!-- kb:BN-F-0070 -->。"
                            if zh
                            else "An MX record (<a href=\"https://datatracker.ietf.org/doc/html/rfc5321\" target=\"_blank\" rel=\"noopener\">IETF RFC 5321</a>) identifies the mail servers accepting messages for a domain and their preference order. Pre-send MX lookup removes dead domains before any SMTP session starts<!-- kb:BN-F-0070 -->."
                        ),
                        "RFC 5321: DNS record specifying which mail servers receive email for a domain and in what priority order.",
                    ),
                    (
                        "null-mx",
                        "N",
                        "Null MX 空邮件交换记录 (RFC 7505)" if zh else "Null MX Record (0 ., RFC 7505)",
                        (
                            "Null MX（<a href=\"https://datatracker.ietf.org/doc/html/rfc7505\" target=\"_blank\" rel=\"noopener\">IETF RFC 7505</a>）以单条 <code>0 .</code> 记录明确声明该域名不接收任何电子邮件。发信前过滤 Null MX 域名可避免无意义的硬退信与域名信誉扣分。"
                            if zh
                            else "A Null MX record (<a href=\"https://datatracker.ietf.org/doc/html/rfc7505\" target=\"_blank\" rel=\"noopener\">IETF RFC 7505</a>) publishes a single '0 .' MX entry signaling that a domain accepts no email. Filtering Null MX domains pre-send prevents avoidable hard bounces."
                        ),
                        "RFC 7505: A single '0 .' MX record explicitly declaring that a domain does not accept email.",
                    ),
                    (
                        "bimi",
                        "B",
                        "BIMI 品牌徽标邮件认证" if zh else "BIMI (Brand Indicators for Message Identification)",
                        (
                            "BIMI（<a href=\"https://bimigroup.org/\" target=\"_blank\" rel=\"noopener\">BIMI Group 规范</a>）允许在严格执行 DMARC（<code>p=quarantine</code> 或 <code>p=reject</code>）的前提下，在支持的收件箱中展示经认证的企业 SVG Tiny PS 徽标，提升外贸开发信视觉辨识度与信任度。"
                            if zh
                            else "BIMI (<a href=\"https://bimigroup.org/\" target=\"_blank\" rel=\"noopener\">BIMI Group specification</a>) lets domains enforcing DMARC (p=quarantine or p=reject) display a verified SVG Tiny PS brand logo in supporting inboxes, reinforcing visual sender trust."
                        ),
                        "Open standard displaying a verified SVG brand logo in supporting inboxes when DMARC enforcement is active.",
                    ),
                    (
                        "ptr-rdns",
                        "P",
                        "PTR / 反向 DNS 解析 (rDNS)" if zh else "PTR Record / Reverse DNS (rDNS)",
                        (
                            "PTR 记录（<a href=\"https://datatracker.ietf.org/doc/html/rfc1035\" target=\"_blank\" rel=\"noopener\">IETF RFC 1035</a>）将发件服务器 IP 反向映射回合法主机名。主流企业邮箱服务商已托管合规 rDNS；若使用自建发信 IP 却缺少匹配 PTR，邮件极易被收件网关拒收。"
                            if zh
                            else "A PTR record (<a href=\"https://datatracker.ietf.org/doc/html/rfc1035\" target=\"_blank\" rel=\"noopener\">IETF RFC 1035</a>) maps a sending IP address back to a hostname. Managed corporate mail hosts maintain valid rDNS; missing or mismatched PTR records on self-managed IPs trigger strict spam filtering."
                        ),
                        "RFC 1035: Reverse DNS mapping from a sending IP address back to a verified server hostname.",
                    ),
                    (
                        "dns-over-https",
                        "D",
                        "DNS-over-HTTPS (DoH, RFC 8484)" if zh else "DNS-over-HTTPS (DoH, RFC 8484)",
                        (
                            "DoH（<a href=\"https://datatracker.ietf.org/doc/html/rfc8484\" target=\"_blank\" rel=\"noopener\">IETF RFC 8484</a>）通过 HTTPS 加密通道执行 DNS 查询。<a href=\"/zh/tools/domain-health-checker\">BuyerNova 域名体检工具</a>通过 Cloudflare 只读 DoH 接口实时核验 MX、SPF、DKIM 与 DMARC，不收集或保存用户输入。"
                            if zh
                            else "DoH (<a href=\"https://datatracker.ietf.org/doc/html/rfc8484\" target=\"_blank\" rel=\"noopener\">IETF RFC 8484</a>) sends DNS queries over encrypted HTTPS. BuyerNova's <a href=\"/tools/domain-health-checker\">Domain Health Checker</a> uses read-only Cloudflare DoH to verify MX, SPF, DKIM, and DMARC live without storing queries."
                        ),
                        "RFC 8484: Protocol for performing encrypted DNS resolution over HTTPS.",
                    ),
                ],
            ),
            (
                "cat-deliverability",
                "2. 冷邮件送达率、退信与合规门禁" if zh else "2. Cold Email Deliverability, Bounces & Guardrails",
                [
                    (
                        "hard-bounce",
                        "H",
                        "硬退信 (Hard Bounce / 5.x.x DSN)" if zh else "Hard Bounce (5.x.x DSN)",
                        (
                            "硬退信指永久性投递失败（如 <code>550 User unknown</code>、<code>551</code>、<code>553</code> 或 5.x.x 状态码，见 <a href=\"https://datatracker.ietf.org/doc/html/rfc3463\" target=\"_blank\" rel=\"noopener\">RFC 3463</a>）。BuyerNova 检测到硬退信后会立即将该地址加入本地抑制列表，不再重试<!-- kb:BN-F-0049 -->。"
                            if zh
                            else "A hard bounce is a permanent delivery failure such as SMTP 550 User unknown, 551, 553, or 5.x.x enhanced status codes (<a href=\"https://datatracker.ietf.org/doc/html/rfc3463\" target=\"_blank\" rel=\"noopener\">RFC 3463</a>). BuyerNova immediately adds hard-bounced addresses to the local suppression list<!-- kb:BN-F-0049 -->."
                        ),
                        "Permanent SMTP delivery failure (5.x.x / 550) requiring immediate permanent suppression.",
                    ),
                    (
                        "soft-bounce",
                        "S",
                        "软退信 (Soft Bounce / 4.x.x DSN)" if zh else "Soft Bounce (4.x.x DSN)",
                        (
                            "软退信指临时性投递失败（4.x.x 状态码，如收件箱已满、限流或短暂不可达）。持续对同一地址触发软退信同样会拖累信誉，BuyerNova 在同一收件人累计 3 次软退信后自动抑制该地址<!-- kb:BN-F-0050 -->。"
                            if zh
                            else "A soft bounce is a temporary delivery failure (4.x.x status code) caused by a full mailbox, greylisting, or transient server throttling. BuyerNova suppresses an address automatically after 3 soft bounces<!-- kb:BN-F-0050 -->."
                        ),
                        "Temporary SMTP delivery failure (4.x.x); suppressed automatically after repeated failures.",
                    ),
                    (
                        "catch-all-domain",
                        "C",
                        "全收域 / Catch-All 邮箱服务器" if zh else "Catch-All Domain (Accept-All Server)",
                        (
                            "全收域配置为对域名下任意前缀都在 SMTP RCPT 阶段返回接受（250 OK），哪怕该员工已离职，事后再异步发送退信。BuyerNova 发信前通过随机不存在前缀探测 Catch-All 状态，帮助外贸团队审慎控制发送比例<!-- kb:BN-F-0070 -->。"
                            if zh
                            else "A catch-all domain returns 250 OK during SMTP RCPT TO for any local-part, even nonexistent users, and may bounce asynchronously later. BuyerNova probes random non-existent prefixes locally to flag catch-all domains before queuing<!-- kb:BN-F-0070 -->."
                        ),
                        "Mail server configured to accept RCPT TO for any address at a domain, masking invalid users until asynchronous bounce.",
                    ),
                    (
                        "smtp-rcpt-verification",
                        "S",
                        "SMTP RCPT TO 本地发前校验" if zh else "SMTP RCPT TO Pre-Send Verification",
                        (
                            "在不发送实际邮件正文（不执行 <code>DATA</code> 命令）的前提下，向收件方 MX 服务器发起轻量级 SMTP 握手以确认邮箱是否存在。BuyerNova 在本地完成语法、MX、RCPT 与 Catch-All 校验后即重置连接，零第三方名单上传<!-- kb:BN-F-0072 -->。"
                            if zh
                            else "A lightweight SMTP handshake that checks recipient existence via RCPT TO and resets the session without ever issuing DATA or sending a message. BuyerNova runs syntax, MX, RCPT, and catch-all checks locally<!-- kb:BN-F-0072 -->."
                        ),
                        "Pre-send mailbox check that inspects SMTP RCPT TO responses and resets without sending DATA.",
                    ),
                    (
                        "domain-ramp-up",
                        "D",
                        "发件域名阶梯升温 (Domain Ramp-Up)" if zh else "Domain Ramp-Up (Conservative Warm-Up Pacing)",
                        (
                            "通过按周小幅递增每日发信上限建立稳定发送画像。BuyerNova 默认采用第 1 周 30 封/天、每周递增 10 封（+10/week）的保守节奏，约在第 13 周达到 150 封上限，避免新域名或企业主邮因突发流量进入垃圾箱<!-- kb:BN-F-0030 -->。"
                            if zh
                            else "Gradually increasing daily outbound volume so mailbox providers observe steady engagement. BuyerNova defaults to 30 emails/day in week 1, increasing by +10/week until reaching a 150/day cap in week 13<!-- kb:BN-F-0030 -->."
                        ),
                        "Gradual daily volume schedule (30/day +10/week) that builds sender reputation without volume spikes.",
                    ),
                    (
                        "hard-bounce-auto-pause",
                        "H",
                        "5% 硬退信自动熔断门禁" if zh else "Hard-Bounce Auto-Pause (5% Circuit Breaker)",
                        (
                            "当 7 天内已发送至少 20 封邮件且硬退信率超过 5% 时，自动暂停批量发信并要求核查名单质量与 DNS 状态。这是保护外贸企业主域名不被列入黑名单的最后一道硬闸门<!-- kb:BN-F-0048 -->。"
                            if zh
                            else "An automatic circuit breaker that pauses outbound sequences whenever the 7-day hard-bounce rate exceeds 5% after at least 20 sent emails, protecting corporate sender reputation until the list is audited<!-- kb:BN-F-0048 -->."
                        ),
                        "Deliverability circuit breaker that pauses sending if 7-day hard bounces exceed 5% after 20+ sends.",
                    ),
                    (
                        "suppression-list",
                        "S",
                        "本地抑制列表 (Suppression List)" if zh else "Suppression List",
                        (
                            "记录所有已硬退信、累计 3 次软退信、主动退订或手动拉黑的邮箱地址与整域名名单。BuyerNova 每条外发路径在投递前都会强制核对本地抑制列表，杜绝二次误发<!-- kb:BN-F-0051 -->。"
                            if zh
                            else "A local do-not-contact table storing hard-bounced addresses, repeatedly soft-bounced mailboxes, opt-outs, and blocked domains. Every BuyerNova send path checks this list before transmission<!-- kb:BN-F-0051 -->."
                        ),
                        "Permanent local do-not-contact list of bounced, unsubscribed, and blocked addresses or domains checked before every send.",
                    ),
                    (
                        "list-unsubscribe",
                        "L",
                        "List-Unsubscribe 退订邮件头 (RFC 2369 / 8058)" if zh else "List-Unsubscribe Header (RFC 2369 / 8058)",
                        (
                            "标准退订邮件头（<a href=\"https://datatracker.ietf.org/doc/html/rfc2369\" target=\"_blank\" rel=\"noopener\">RFC 2369</a> 与 <a href=\"https://datatracker.ietf.org/doc/html/rfc8058\" target=\"_blank\" rel=\"noopener\">RFC 8058</a>）让收件人可一键或直接回复退订，大幅降低点击“举报垃圾邮件”的概率。BuyerNova 外发邮件默认携带退订头并在收到退订后立即终止后续序列<!-- kb:BN-F-0052 --><!-- kb:BN-F-0064 -->。"
                            if zh
                            else "Standard email headers (<a href=\"https://datatracker.ietf.org/doc/html/rfc2369\" target=\"_blank\" rel=\"noopener\">RFC 2369</a> and <a href=\"https://datatracker.ietf.org/doc/html/rfc8058\" target=\"_blank\" rel=\"noopener\">RFC 8058</a>) providing a clear opt-out path so recipients unsubscribe instead of marking spam. BuyerNova includes List-Unsubscribe headers and stops sequences immediately on opt-out<!-- kb:BN-F-0052 --><!-- kb:BN-F-0064 -->."
                        ),
                        "RFC 2369/8058 headers enabling clear recipient opt-out to reduce spam complaints.",
                    ),
                    (
                        "sender-reputation",
                        "S",
                        "发件人信誉与垃圾投诉率" if zh else "Sender Reputation & Spam Complaint Rate",
                        (
                            "收件方（如 <a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google Workspace 发件人指南</a>）综合域名历史退信率、投诉率与认证状态计算的信任分。业界普遍要求将垃圾邮件投诉率控制在 0.1% 以下、严禁超过 0.3%。"
                            if zh
                            else "The trust score assigned by mailbox providers (<a href=\"https://support.google.com/a/answer/81126\" target=\"_blank\" rel=\"noopener\">Google Email Sender Guidelines</a>) based on authentication, bounce rate, and user complaints. Senders should keep spam complaint rates below 0.1% and never exceed 0.3%."
                        ),
                        "Domain and IP trust score computed by mailbox providers from authentication, bounces, and spam complaints (<0.1% target).",
                    ),
                ],
            ),
            (
                "cat-crm",
                "3. 本地优先外贸 CRM 与安全架构" if zh else "3. Local-First Export CRM & Security Architecture",
                [
                    (
                        "local-first-crm",
                        "L",
                        "本地优先外贸 CRM (Local-First CRM)" if zh else "Local-First Export CRM",
                        (
                            "客户档案、报价单、开发信日志与跟进时间线全部保存在用户本机硬盘而非第三方共享云端。外贸工厂与出口商借此彻底掌控核心买家资产，消除云端订阅涨价、数据泄密或供应商锁定的风险。详见 <a href=\"/zh/security\">本地安全架构</a>。"
                            if zh
                            else "A CRM architecture where buyer records, quotations, sent mail logs, and follow-up timelines reside on the user's own Mac or Windows disk rather than a vendor cloud. Exporters retain full ownership with zero shared lead pooling. See <a href=\"/security\">Security Architecture</a>."
                        ),
                        "CRM architecture storing all buyer data, quotes, and outreach logs on local disk with zero cloud data pooling.",
                    ),
                    (
                        "sqlite-wal",
                        "S",
                        "SQLite WAL 预写日志模式" if zh else "SQLite WAL (Write-Ahead Logging)",
                        (
                            "SQLite 预写日志模式（<a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite 官方 WAL 文档</a>）允许读写并发执行并具备断电崩溃恢复能力。BuyerNova 将全部本地买家研究、发信账本与 CRM 记录存在本机 SQLite WAL 数据库中，支持单文件备份与一键导出 Excel/CSV。"
                            if zh
                            else "SQLite Write-Ahead Logging (<a href=\"https://www.sqlite.org/wal.html\" target=\"_blank\" rel=\"noopener\">SQLite WAL documentation</a>) enables concurrent reads during writes and crash-safe transactions. BuyerNova stores its entire CRM and outreach ledger in local SQLite WAL with 1-click Excel/CSV export."
                        ),
                        "SQLite journaling mode enabling concurrent reads/writes and crash-safe local storage in a portable database file.",
                    ),
                    (
                        "os-keychain-dpapi",
                        "O",
                        "OS Keychain 与 Windows DPAPI 密钥加密" if zh else "OS Keychain (macOS) & Windows DPAPI",
                        (
                            "操作系统级凭据保护接口：macOS 使用 <a href=\"https://developer.apple.com/documentation/security/keychain_services\" target=\"_blank\" rel=\"noopener\">Keychain Services</a>，Windows 使用 <a href=\"https://learn.microsoft.com/en-us/windows/win32/api/dpapi/\" target=\"_blank\" rel=\"noopener\">DPAPI</a>。BuyerNova 将企业邮箱授权码与令牌交由系统原生加密存储，绝不明文落盘<!-- kb:BN-F-0040 -->。"
                            if zh
                            else "Operating-system credential stores: <a href=\"https://developer.apple.com/documentation/security/keychain_services\" target=\"_blank\" rel=\"noopener\">Apple Keychain Services</a> on macOS and <a href=\"https://learn.microsoft.com/en-us/windows/win32/api/dpapi/\" target=\"_blank\" rel=\"noopener\">Windows DPAPI</a> on Windows. BuyerNova stores mailbox passwords and tokens exclusively in these encrypted vaults, never in plaintext files<!-- kb:BN-F-0040 -->."
                        ),
                        "Native macOS Keychain and Windows DPAPI encryption vaults used to protect mailbox credentials on disk.",
                    ),
                    (
                        "ecdsa-hardware-license",
                        "E",
                        "ECDSA P-256 离线硬件授权 (BRK1)" if zh else "ECDSA P-256 Hardware License (BRK1)",
                        (
                            "基于椭圆曲线数字签名算法（<a href=\"https://csrc.nist.gov/pubs/fips/186-5/final\" target=\"_blank\" rel=\"noopener\">NIST FIPS 186-5</a>）的本地离线验签机制。BuyerNova 将注册码与本机机器码（BRM）绑定，启动时本地验签，无需持续联网上报业务数据。"
                            if zh
                            else "Elliptic-curve digital signature verification (<a href=\"https://csrc.nist.gov/pubs/fips/186-5/final\" target=\"_blank\" rel=\"noopener\">NIST FIPS 186-5</a>) binding a BRK1 license certificate to a machine code (BRM) so BuyerNova verifies entitlement offline without phoning home with CRM data."
                        ),
                        "Offline elliptic-curve cryptographic license verification bound to a local hardware machine code.",
                    ),
                    (
                        "multi-workspace-isolation",
                        "M",
                        "多工作区数据隔离 (Multi-Workspace Isolation)" if zh else "Multi-Workspace Isolation",
                        (
                            "为多品类工厂或 OEM/ODM 多品牌团队设计的独立本地工作区机制。每个工作区拥有独立的 SQLite 数据库、发件邮箱身份、产品话术与客户台账，防止不同品牌或产线之间串台与撞单。"
                            if zh
                            else "Separate local workspaces for factories running multiple product lines or OEM/ODM brands. Each workspace maintains isolated SQLite databases, sender identities, templates, and customer records to prevent cross-brand leakage."
                        ),
                        "Physical separation of local SQLite databases, sender identities, and customer records across distinct brands or product lines.",
                    ),
                    (
                        "imap-smtp-direct-sync",
                        "I",
                        "IMAP / SMTP 企业邮直连同步" if zh else "IMAP / SMTP Direct Mailbox Sync",
                        (
                            "直接连接企业自有邮箱服务器的 <a href=\"https://datatracker.ietf.org/doc/html/rfc9051\" target=\"_blank\" rel=\"noopener\">IMAP</a>（收件与已发送对账）和 <a href=\"https://datatracker.ietf.org/doc/html/rfc5321\" target=\"_blank\" rel=\"noopener\">SMTP</a>（加密发信）协议，不经过共享第三方云发信池。BuyerNova 后台定时同步收件箱与已发送记录，识别客户回复后自动停止跟进序列<!-- kb:BN-F-0054 --><!-- kb:BN-F-0055 -->。"
                            if zh
                            else "Direct TLS connection to your own corporate <a href=\"https://datatracker.ietf.org/doc/html/rfc9051\" target=\"_blank\" rel=\"noopener\">IMAP</a> and <a href=\"https://datatracker.ietf.org/doc/html/rfc5321\" target=\"_blank\" rel=\"noopener\">SMTP</a> servers without shared third-party sending pools. BuyerNova syncs inbox and sent folders every 5 to 10 minutes to reconcile replies and halt sequences<!-- kb:BN-F-0054 --><!-- kb:BN-F-0055 -->."
                        ),
                        "Direct TLS mailbox integration using standard IMAP and SMTP without third-party cloud sending pools.",
                    ),
                    (
                        "sent-mail-ledger",
                        "F",
                        "全文已发送邮件台账 (Full-Text Sent Mail Ledger)" if zh else "Full-Text Sent Mail Ledger",
                        (
                            "在本地数据库中完整记录每一封对外开发信与跟进邮件的收件人、主题、正文、时间戳、SMTP 状态及退信/回复结果。业务员交接或复盘时可秒级追溯完整沟通上下文，不依赖云端邮件服务商的留存策略。"
                            if zh
                            else "A local audit trail storing recipient, subject, body, timestamp, SMTP status, and reply or bounce state for every outbound email so export teams retain full handoff history on their own disk."
                        ),
                        "Local searchable archive of every outbound email, timestamp, delivery state, and reply for team handoffs and audits.",
                    ),
                ],
            ),
            (
                "cat-trade-geo",
                "4. 外贸合规、国际贸易条款与 AI 搜索 (GEO)" if zh else "4. B2B Export Trade, Compliance & AI Search (GEO)",
                [
                    (
                        "impressum",
                        "I",
                        "Impressum 欧洲法定企业披露页" if zh else "Impressum (EU / DACH Statutory Disclosure)",
                        (
                            "德国（<a href=\"https://www.gesetze-im-internet.de/ddg/__5.html\" target=\"_blank\" rel=\"noopener\">DDG § 5</a>）、奥地利与瑞士要求商业网站公开公司法定名称、注册地址、法定代表人与公开联系邮箱的法定页面（法国称 Mentions legales，西班牙称 Aviso Legal），是核验欧洲真实进口商与批发商的一手公开来源。"
                            if zh
                            else "A legally mandated business disclosure page in Germany (<a href=\"https://www.gesetze-im-internet.de/ddg/__5.html\" target=\"_blank\" rel=\"noopener\">DDG Section 5</a>), Austria, and Switzerland (Mentions legales in France, Aviso Legal in Spain) publishing legal entity name, address, managing director, and public business email."
                        ),
                        "Statutory European commercial disclosure page publishing verified company registration and public business contact details.",
                    ),
                    (
                        "incoterms",
                        "I",
                        "Incoterms 国际贸易术语 (EXW / FOB / CIF / DDP)" if zh else "Incoterms (EXW, FOB, CIF, DDP)",
                        (
                            "国际商会发布的 <a href=\"https://iccwbo.org/business-solutions/incoterms-rules/\" target=\"_blank\" rel=\"noopener\">Incoterms 2020</a> 贸易规则：EXW 为工厂交货，FOB 为装运港船上交货，CIF 含成本加保险与海运费，DDP 为完税后交货（需客户提供完整收货地址或邮编核算税费）<!-- kb:BN-F-0179 --><!-- kb:BN-F-0180 -->。"
                            if zh
                            else "International Chamber of Commerce (<a href=\"https://iccwbo.org/business-solutions/incoterms-rules/\" target=\"_blank\" rel=\"noopener\">Incoterms 2020</a>) delivery rules defining buyer and seller risk and freight duties: EXW (Ex Works), FOB (Free On Board), CIF (Cost, Insurance &amp; Freight), and DDP (Delivered Duty Paid, requiring full destination address or postal code)<!-- kb:BN-F-0179 --><!-- kb:BN-F-0180 -->."
                        ),
                        "ICC 2020 trade terms defining freight, insurance, customs duty, and risk transfer between exporter and importer.",
                    ),
                    (
                        "moq",
                        "M",
                        "MOQ 最小起订量 (Minimum Order Quantity)" if zh else "MOQ (Minimum Order Quantity)",
                        (
                            "制造商或出口商单次生产可接受的最低订购数量或最低订单金额。在 B2B 首次开发信中写明清晰且合理的试单起订门槛，有助于快速筛选匹配的区域批发商并减少无效询盘往返。"
                            if zh
                            else "The smallest unit count or order value a manufacturer accepts for a production run. Stating realistic trial-run MOQs clearly in B2B outreach filters for qualified wholesalers and reduces back-and-forth quoting."
                        ),
                        "Smallest production quantity or order value a factory accepts per SKU or order.",
                    ),
                    (
                        "rfq-proforma-invoice",
                        "R",
                        "RFQ 询价单与 PI 形式发票" if zh else "RFQ (Request for Quotation) & Proforma Invoice (PI)",
                        (
                            "RFQ 是买方发出的规格、数量与交期询价请求；PI（Proforma Invoice）是卖方确认单价、贸易条款（如 FOB/DDP）、数量阶梯、交期与收款账户的正式商业报价凭证，常作为买方安排预付款与进口清关的依据<!-- kb:BN-F-0181 -->。"
                            if zh
                            else "An RFQ is a buyer's formal request detailing specs, quantities, and delivery timing. A Proforma Invoice (PI) is the exporter's itemized quote confirming unit pricing, quantity breaks, Incoterms, lead time, and bank details prior to deposit payment<!-- kb:BN-F-0181 -->."
                        ),
                        "Buyer specification request (RFQ) and exporter's formal preliminary invoice (PI) used to confirm pricing and deposits.",
                    ),
                    (
                        "geo",
                        "G",
                        "GEO 生成式引擎优化 (Generative Engine Optimization)" if zh else "GEO (Generative Engine Optimization)",
                        (
                            "面向 AI 搜索引擎（ChatGPT、Perplexity、Gemini、Google AI Overviews、Microsoft Copilot）的内容与技术优化实践，核心依赖可抓取静态 HTML、首屏直答、可验证工程数据表、Schema.org 实体一致性与权威第三方引用。"
                            if zh
                            else "Optimizing web pages and entity data so AI answer engines (ChatGPT, Perplexity, Gemini, Google AI Overviews, Microsoft Copilot) can crawl, verify, and cite them accurately using zero-JS HTML, direct answers, verifiable tables, and Schema.org markup."
                        ),
                        "Practice of structuring verifiable HTML facts, tables, and Schema.org entities for citation by AI search engines.",
                    ),
                    (
                        "llms-txt",
                        "L",
                        "llms.txt 与 llms-full.txt 站点索引规范" if zh else "llms.txt & llms-full.txt",
                        (
                            "放置在网站根目录的纯 Markdown 导航文件（<a href=\"https://llmstxt.org/\" target=\"_blank\" rel=\"noopener\">llmstxt.org 规范</a>），向大模型与 AI 代理清晰列出核心产品、价格、文档与术语表链接，减少 HTML 导航噪音。可查看 <a href=\"/llms.txt\">buyernova.com/llms.txt</a>。"
                            if zh
                            else "Root-level Markdown files (<a href=\"https://llmstxt.org/\" target=\"_blank\" rel=\"noopener\">llmstxt.org specification</a>) giving LLMs and AI agents a clean index of canonical product, pricing, documentation, and glossary pages without HTML chrome. Inspect <a href=\"/llms.txt\">buyernova.com/llms.txt</a>."
                        ),
                        "Markdown index files at site root helping AI agents discover canonical documentation without HTML navigation noise.",
                    ),
                    (
                        "mcp-server",
                        "M",
                        "MCP Server 模型上下文协议服务端" if zh else "MCP Server (Model Context Protocol)",
                        (
                            "遵循 <a href=\"https://modelcontextprotocol.io/\" target=\"_blank\" rel=\"noopener\">Model Context Protocol</a> 开放标准的工具服务端，使 Claude Code、Cursor、Antigravity 等 AI 编码代理通过标准 stdio 或 HTTP 接口直接调用外部能力。BuyerNova 开源的 <a href=\"/zh/integrations#mcp-server\">open-backlink-kit</a> 提供 7 个 SEO/GEO MCP 工具。"
                            if zh
                            else "A tool server implementing the open <a href=\"https://modelcontextprotocol.io/\" target=\"_blank\" rel=\"noopener\">Model Context Protocol</a> so AI coding agents like Claude Code, Cursor, and Antigravity invoke verified tools over stdio or HTTP. BuyerNova's MIT <a href=\"/integrations#mcp-server\">open-backlink-kit</a> ships 7 SEO/GEO MCP tools."
                        ),
                        "Open-standard tool server exposing structured capabilities to AI agents such as Claude Code, Cursor, and Antigravity.",
                    ),
                    (
                        "schema-json-ld",
                        "S",
                        "Schema.org JSON-LD 结构化数据" if zh else "Schema.org JSON-LD Structured Data",
                        (
                            "嵌入 HTML <code>&lt;script type=\"application/ld+json\"&gt;</code> 的机器可读实体图谱（<a href=\"https://schema.org/\" target=\"_blank\" rel=\"noopener\">Schema.org</a>），使用 <code>Organization</code>、<code>SoftwareApplication</code>、<code>DefinedTermSet</code> 与 <code>BreadcrumbList</code> 明确页面实体关系，帮助传统搜索引擎与 AI 检索对齐事实。"
                            if zh
                            else "Machine-readable entity graphs embedded via JSON-LD (<a href=\"https://schema.org/\" target=\"_blank\" rel=\"noopener\">Schema.org</a>) using types like Organization, SoftwareApplication, DefinedTermSet, and BreadcrumbList to clarify entity relationships for search and AI crawlers."
                        ),
                        "JSON-LD structured data vocabulary defining explicit entities, relationships, and breadcrumbs for search and AI engines.",
                    ),
                ],
            ),
        ]

        all_glossary_terms = [t for _, _, items in glossary_cats for t in items]
        az_letters = sorted({t[1] for t in all_glossary_terms})
        az_first_anchor: dict[str, str] = {}
        for t in all_glossary_terms:
            az_first_anchor.setdefault(t[1], t[0])

        glossary_cat_links = "".join(
            f'<a href="#{cid}">{esc(ctitle)}</a>' for cid, ctitle, _ in glossary_cats
        )
        glossary_az_links = "".join(
            f'<a href="#{az_first_anchor[ch]}">{ch}</a>' for ch in az_letters
        )

        glossary_sections_html = ""
        for cid, ctitle, items in glossary_cats:
            cards_html = "".join(
                f'<article class="glossary-item" id="{tid}"><h3>{esc(tname)}</h3><p>{tdesc}</p></article>'
                for tid, _, tname, tdesc, _ in items
            )
            glossary_sections_html += f"""
        <section id="{cid}" style="margin-top:34px">
          <h2 style="margin:0 0 8px;font-size:23px">{esc(ctitle)}</h2>
          <div class="glossary-grid">{cards_html}</div>
        </section>"""

        glossary_svg_caption = (
            "图示：BuyerNova 外贸开发信送达率与本地优先 CRM 术语的四大支柱体系（DNS 认证、送达门禁、本地 SQLite 架构、外贸合规与 GEO）。"
            if zh
            else "Diagram: Four-pillar structure of the BuyerNova B2B Cold Email Deliverability & Local-First Export CRM Glossary."
        )
        glossary_body = f"""
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / {'术语表' if zh else 'Glossary'}</p>
        <div class="eyebrow"><span class="pulse-ring"></span> {'外贸送达率与本地 CRM 权威术语表 · RFC 与工程标准定义' if zh else 'B2B DELIVERABILITY & LOCAL-FIRST CRM GLOSSARY · CITATION-READY DEFINITIONS'}</div>
        <h1>{'B2B 外贸开发信送达率与本地优先 CRM 术语表' if zh else 'B2B Cold Email Deliverability & Local-First Export CRM Glossary'}</h1>
        <p class="lead" style="max-width:860px">{'本术语表系统梳理 B2B 外贸开发信送达率、RFC 邮箱认证、本地优先 SQLite CRM 安全架构与 GEO AI 搜索核心概念。每条定义均对照 IETF 官方标准（<a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a>、<a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">RFC 6376</a>、<a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a>、<a href="https://datatracker.ietf.org/doc/html/rfc7505" target="_blank" rel="noopener">RFC 7505</a>）与 BuyerNova 实测门禁参数（30 封/天阶梯升温、5% 硬退信熔断）编写，方便外贸团队、开发者与 AI 检索直接核查引用<!-- kb:BN-F-0030 --><!-- kb:BN-F-0048 -->。' if zh else 'This glossary defines essential terms across B2B cold email deliverability, IETF RFC mailbox authentication, local-first SQLite export CRM security, international trade terms, and GEO AI search. Every entry maps directly to verifiable IETF standards (<a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a>, <a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">RFC 6376</a>, <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a>, <a href="https://datatracker.ietf.org/doc/html/rfc7505" target="_blank" rel="noopener">RFC 7505</a>) and BuyerNova engineering guardrails such as 30/day (+10/week) warm-up pacing and 5% hard-bounce auto-pause<!-- kb:BN-F-0030 --><!-- kb:BN-F-0048 -->.'}</p>
        <p style="font-size:13px;color:var(--muted);margin:10px 0 18px">{'作者：Hugo He · 更新日期：Updated ' + LASTMOD_TOKEN + ' · 四大核心分类' if zh else 'By Hugo He · Updated ' + LASTMOD_TOKEN + ' · Four core categories'}</p>

        <nav class="glossary-jump" aria-label="{'按分类跳转' if zh else 'Jump by category'}">{glossary_cat_links}</nav>
        <nav class="glossary-az" aria-label="{'按字母索引跳转' if zh else 'Jump by letter A to Z'}">{glossary_az_links}</nav>

        <div class="card" style="margin-bottom:24px">
          <h2 style="margin:0 0 12px;font-size:20px">{'四大术语域速查对照表' if zh else 'Quick Reference Matrix: Four Pillars & Key Thresholds'}</h2>
          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>{'术语分类' if zh else 'Category'}</th>
                  <th>{'核心标准与工程阈值' if zh else 'Key Standards & Thresholds'}</th>
                  <th>{'配套免费工具与文档' if zh else 'Related Free Tool & Guide'}</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td><strong><a href="#cat-auth">{'1. 邮箱身份认证与 DNS' if zh else '1. Email Authentication & DNS'}</a></strong></td>
                  <td>{'SPF <= 10 次查询（RFC 7208）、DKIM（RFC 6376）、DMARC（RFC 7489）、Null MX（RFC 7505）' if zh else 'SPF <= 10 lookups (RFC 7208), DKIM (RFC 6376), DMARC (RFC 7489), Null MX (RFC 7505)'}</td>
                  <td><a href="{pfx}/tools/domain-health-checker">{'实时域名健康体检' if zh else 'Live Domain Health Checker'}</a> · <a href="{pfx}/tools/spf-dmarc-record-generator">{'SPF/DMARC 生成器' if zh else 'SPF/DMARC Generator'}</a></td>
                </tr>
                <tr>
                  <td><strong><a href="#cat-deliverability">{'2. 送达率与退信门禁' if zh else '2. Deliverability & Guardrails'}</a></strong></td>
                  <td>{'30 封/天（+10/周）保守升温、5% 硬退信熔断、3 次软退信抑制、投诉率 < 0.1%' if zh else '30/day (+10/week) ramp, 5% hard-bounce pause, 3-soft-bounce suppression, <0.1% complaints'}<!-- kb:BN-F-0048 --><!-- kb:BN-F-0050 --></td>
                  <td><a href="{pfx}/tools/cold-email-deliverability-checker">{'开发信垃圾词检测' if zh else 'Cold Email Copy Checker'}</a> · <a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'2026 实测基准' if zh else '2026 Benchmark'}</a></td>
                </tr>
                <tr>
                  <td><strong><a href="#cat-crm">{'3. 本地优先 CRM 与安全' if zh else '3. Local-First CRM & Security'}</a></strong></td>
                  <td>{'本机 SQLite WAL、macOS Keychain / Windows DPAPI、ECDSA P-256 离线验签、多工作区隔离' if zh else 'Local SQLite WAL, macOS Keychain / Windows DPAPI, offline ECDSA P-256, multi-workspace isolation'}<!-- kb:BN-F-0040 --></td>
                  <td><a href="{pfx}/security">{'本地安全架构' if zh else 'Security Architecture'}</a> · <a href="{pfx}/integrations">{'集成中心' if zh else 'Integrations Hub'}</a></td>
                </tr>
                <tr>
                  <td><strong><a href="#cat-trade-geo">{'4. 外贸合规与 GEO AI 搜索' if zh else '4. Export Trade & GEO AI Search'}</a></strong></td>
                  <td>{'欧盟 Impressum、Incoterms 2020 (EXW/FOB/CIF/DDP)、MOQ/RFQ/PI、llms.txt 与 7 工具 MCP' if zh else 'EU Impressum, Incoterms 2020 (EXW/FOB/CIF/DDP), MOQ/RFQ/PI, llms.txt & 7-tool MCP'}</td>
                  <td><a href="{pfx}/solutions/europe-b2b-importer-discovery">{'欧洲买家开发方案' if zh else 'Europe Importer Discovery'}</a> · <a href="{pfx}/tools">{'SEO/GEO 插件' if zh else 'SEO/GEO Extension'}</a></td>
                </tr>
              </tbody>
            </table>
          </div>
          <figure style="margin:20px 0 0;padding:16px;border:1px solid var(--border);border-radius:12px;background:var(--bg)">
            <svg viewBox="0 0 820 124" width="100%" height="auto" role="img" aria-label="{esc(glossary_svg_caption)}">
              <rect x="10" y="14" width="186" height="96" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
              <text x="103" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">1. DNS &amp; Auth</text>
              <text x="103" y="68" text-anchor="middle" font-size="11" fill="#475569">SPF / DKIM / DMARC</text>
              <text x="103" y="88" text-anchor="middle" font-size="11" fill="#0a7b68">MX, Null MX, BIMI</text>
              <rect x="214" y="14" width="186" height="96" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
              <text x="307" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">2. Deliverability</text>
              <text x="307" y="68" text-anchor="middle" font-size="11" fill="#475569">Hard/Soft Bounce</text>
              <text x="307" y="88" text-anchor="middle" font-size="11" fill="#1d4ed8">30/day &amp; 5% Stop</text>
              <rect x="418" y="14" width="186" height="96" rx="10" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
              <text x="511" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">3. Local-First CRM</text>
              <text x="511" y="68" text-anchor="middle" font-size="11" fill="#475569">SQLite WAL + DPAPI</text>
              <text x="511" y="88" text-anchor="middle" font-size="11" fill="#b45309">Keychain + ECDSA</text>
              <rect x="622" y="14" width="188" height="96" rx="10" fill="#f8fafc" stroke="#475569" stroke-width="1.5"/>
              <text x="716" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">4. Trade &amp; GEO</text>
              <text x="716" y="68" text-anchor="middle" font-size="11" fill="#475569">Impressum &amp; FOB/DDP</text>
              <text x="716" y="88" text-anchor="middle" font-size="11" fill="#334155">llms.txt &amp; MCP</text>
            </svg>
            <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{esc(glossary_svg_caption)}</figcaption>
          </figure>
        </div>

        {glossary_sections_html}

        <section style="margin-top:38px">
          <h2>{'术语表常见问题 (FAQ)' if zh else 'Glossary Frequently Asked Questions'}</h2>
          <div class="faq-list">
            <details open>
              <summary>{'为什么 SPF 记录超过 10 次 DNS 查询会导致邮件进垃圾箱？' if zh else 'Why does exceeding the SPF 10-lookup limit hurt cold email deliverability?'}</summary>
              <p>{'按照 IETF RFC 7208 第 4.6.4 节规定，收件服务器在解析 SPF 时最多跟踪 10 次 DNS 查询（包括嵌套 include）。超过上限会直接返回 PermError，使 SPF 验证失败并破坏 DMARC 对齐。' if zh else 'Under IETF RFC 7208 Section 4.6.4, receiving mail servers stop evaluating an SPF record after 10 DNS lookups (including nested includes) and return PermError, causing SPF failure and breaking DMARC alignment.'}</p>
            </details>
            <details>
              <summary>{'本地优先 SQLite CRM 与传统云端 SaaS 外贸 CRM 的核心区别是什么？' if zh else 'How does a local-first SQLite CRM differ from a cloud SaaS B2B CRM?'}</summary>
              <p>{'本地优先 CRM 将买家档案、报价单、开发信日志全部保存在您本机 SQLite WAL 数据库中，邮箱密码由 macOS Keychain 或 Windows DPAPI 加密，不上传共享云端名单库，且可随时一键导出 Excel/CSV<!-- kb:BN-F-0040 -->。' if zh else 'A local-first CRM keeps every buyer record, quote, and sent-mail log in a local SQLite WAL file on your own computer, encrypts mailbox credentials with macOS Keychain or Windows DPAPI, never pools your leads in a vendor cloud, and exports to Excel/CSV in one click<!-- kb:BN-F-0040 -->.'}</p>
            </details>
            <details>
              <summary>{'发信前如何判断目标域名是否为 Catch-All 或 Null MX？' if zh else 'How can exporters check for Null MX or Catch-All domains before sending?'}</summary>
              <p>{'可先用免费在线 <a href="/zh/tools/domain-health-checker">域名健康体检工具</a> 核验 MX 与 Null MX（0 .），发信前再由 BuyerNova 桌面端在本地执行语法、MX 与 SMTP RCPT 探测并标记全收域<!-- kb:BN-F-0070 -->。' if zh else 'Run a live MX and Null MX (0 .) check in our free <a href="/tools/domain-health-checker">Domain Health Checker</a>, then let BuyerNova Desktop run local syntax, MX, and SMTP RCPT catch-all probes before queuing outreach<!-- kb:BN-F-0070 -->.'}</p>
            </details>
          </div>
        </section>

        <div class="card" style="margin-top:32px;display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap">
          <div>
            <strong>{'延伸阅读与免费工具' if zh else 'Apply These Standards Right Now'}</strong>
            <p style="margin:6px 0 0;font-size:14px;color:var(--muted)">{'查看已上线的企业邮箱与 MCP 集成，或立即运行免费 DNS 与开发信检测工具。' if zh else 'Inspect verified mailbox and MCP integrations, or run our zero-signup DNS and cold email tools.'}</p>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap">
            <a class="btn btn-primary btn-sm" href="{pfx}/tools">{'免费工具箱 →' if zh else 'Open Free Tools →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/integrations">{'集成中心 →' if zh else 'Integrations Hub →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/download">{'下载 BuyerNova →' if zh else 'Download BuyerNova →'}</a>
          </div>
        </div>
      </div>
    </section>"""

        glossary_defined_terms = [
            {
                "@type": "DefinedTerm",
                "name": tname,
                "description": tplain,
                "url": f"{glossary_url}#{tid}",
                "inDefinedTermSet": f"{glossary_url}#termset",
            }
            for tid, _, tname, _, tplain in all_glossary_terms
        ]
        glossary_schema = {
            "@type": "DefinedTermSet",
            "@id": f"{glossary_url}#termset",
            "name": "B2B 外贸开发信送达率与本地优先 CRM 术语表" if zh else "B2B Cold Email Deliverability & Local-First Export CRM Glossary",
            "url": glossary_url,
            "description": (
                "32 项外贸开发信送达率、RFC 邮箱认证、本地 SQLite CRM 安全架构与 GEO AI 搜索核心术语定义。"
                if zh
                else "32 authoritative definitions covering B2B cold email deliverability, RFC mailbox authentication, local-first SQLite CRM security, export trade terms, and GEO."
            ),
            "inLanguage": "zh-Hans" if zh else "en",
            "hasDefinedTerm": glossary_defined_terms,
        }
        glossary_breadcrumb = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                {"@type": "ListItem", "position": 2, "name": "术语表" if zh else "Glossary", "item": glossary_url},
            ],
        }
        write_page(
            "/glossary",
            zh,
            f"{'外贸开发信送达率与本地 CRM 术语表' if zh else 'B2B Cold Email & Local-First Export CRM Glossary'} | {bname}",
            (
                "32 项外贸开发信送达率、SPF/DKIM/DMARC、硬软退信、本地 SQLite WAL、Keychain/DPAPI、Impressum、Incoterms 与 GEO/MCP 权威定义。"
                if zh
                else "32 crisp definitions for B2B cold email deliverability, SPF/DKIM/DMARC, bounces, local-first SQLite CRM, Keychain/DPAPI, Incoterms, and MCP."
            ),
            glossary_body,
            [glossary_schema, glossary_breadcrumb],
            active_nav="docs",
        )

        # 3A-7. INTEGRATIONS HUB (G-B5): /integrations (+ /zh/integrations)
        integrations_url = f"{site_url}{pfx}/integrations"
        int_svg_caption = (
            "图示：BuyerNova v5.0.0 已验证集成架构，区分桌面端内置直连邮箱（IMAP/SMTP/OAuth）与用户自部署扩展（WhatsApp 云任务与 MIT 开源 MCP）。"
            if zh
            else "Diagram: Verified BuyerNova v5.0.0 integration topology separating Built-In Desktop Mailboxes from User-Configured Cloud API & MIT MCP extensions."
        )
        integrations_body = f"""
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / {'集成中心' if zh else 'Integrations'}</p>
        <div class="eyebrow"><span class="pulse-ring"></span> {'仅收录已验证上线集成 · BuyerNova v' + esc(dl['latestVersion']) + ' &amp; open-backlink-kit v3.2.0' if zh else 'VERIFIED LIVE INTEGRATIONS ONLY · BuyerNova v' + esc(dl['latestVersion']) + ' &amp; open-backlink-kit v3.2.0'}</div>
        <h1>{'BuyerNova 集成中心：企业邮箱直连、WhatsApp 云 API 与开源 MCP' if zh else 'BuyerNova Integrations: Mailboxes, WhatsApp Cloud API & MCP'}</h1>
        <p class="lead" style="max-width:860px">{'本页仅记录 BuyerNova v' + esc(dl['latestVersion']) + ' 桌面端与 MIT 开源套件 open-backlink-kit v3.2.0 中已代码核验、实际可运行的集成能力，并明确区分「桌面端开箱内置」与「用户自配置 / 自部署」。全部邮箱凭据均通过 macOS Keychain 或 Windows DPAPI 本机加密存储，绝不经过第三方云发信池<!-- kb:BN-F-0040 -->。' if zh else 'This hub documents only verified, shipping integrations in BuyerNova Desktop v' + esc(dl['latestVersion']) + ' and the MIT-licensed open-backlink-kit v3.2.0 toolkit. Every entry clearly separates Built-In Today desktop capabilities from User-Configured self-hosted workflows. All mailbox credentials stay encrypted locally in macOS Keychain or Windows DPAPI with zero shared cloud sending pools<!-- kb:BN-F-0040 -->.'}</p>
        <p style="font-size:13px;color:var(--muted);margin:10px 0 22px">{'作者：Hugo He · 更新日期：Updated ' + LASTMOD_TOKEN + ' · 6 项已核验集成' if zh else 'By Hugo He · Updated ' + LASTMOD_TOKEN + ' · 6 verified integrations'}</p>

        <div class="card" style="margin-bottom:26px">
          <h2 style="margin:0 0 12px;font-size:21px">{'已验证集成能力与部署边界对照表' if zh else 'Verified Integrations Matrix: Built-In Today vs. User-Configured'}</h2>
          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>{'集成对象' if zh else 'Integration'}</th>
                  <th>{'状态边界' if zh else 'Availability'}</th>
                  <th>{'协议与官方端点' if zh else 'Protocol & Official Endpoints'}</th>
                  <th>{'凭据与安全边界' if zh else 'Credential & Security Boundary'}</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td><strong><a href="#int-tencent">{'腾讯企业邮 (Tencent Exmail)' if zh else 'Tencent Exmail'}</a></strong></td>
                  <td><span class="int-badge-builtin">{'桌面端内置' if zh else 'Built-In Today'}</span></td>
                  <td>IMAP <code>imap.exmail.qq.com:993</code> (SSL) · SMTP <code>smtp.exmail.qq.com:465</code> (SSL)</td>
                  <td>{'客户端专用密码存于 OS Keychain / DPAPI<!-- kb:BN-F-0040 -->' if zh else 'App-specific password in OS Keychain / DPAPI<!-- kb:BN-F-0040 -->'}</td>
                </tr>
                <tr>
                  <td><strong><a href="#int-gmail">{'Gmail / Google Workspace' if zh else 'Gmail &amp; Google Workspace'}</a></strong></td>
                  <td><span class="int-badge-builtin">{'桌面端内置' if zh else 'Built-In Today'}</span></td>
                  <td>OAuth 2.0 Desktop + IMAP <code>imap.gmail.com:993</code> · SMTP <code>smtp.gmail.com:465/587</code></td>
                  <td>{'本机 OAuth 令牌或应用专用密码，零云端中转' if zh else 'Local OAuth token or App Password, zero cloud relay'}</td>
                </tr>
                <tr>
                  <td><strong><a href="#int-outlook">{'Outlook / Microsoft 365' if zh else 'Outlook &amp; Microsoft 365'}</a></strong></td>
                  <td><span class="int-badge-builtin">{'桌面端内置' if zh else 'Built-In Today'}</span></td>
                  <td>IMAP <code>outlook.office365.com:993</code> (SSL) · SMTP <code>smtp.office365.com:587</code> (STARTTLS)</td>
                  <td>{'本机加密凭据 + 发前 SPF/DKIM/DMARC 自检' if zh else 'Encrypted local credentials + pre-send DNS check'}</td>
                </tr>
                <tr>
                  <td><strong><a href="#int-netease">{'网易企业邮 (NetEase Exmail)' if zh else 'NetEase Exmail'}</a></strong></td>
                  <td><span class="int-badge-builtin">{'桌面端内置' if zh else 'Built-In Today'}</span></td>
                  <td>IMAP <code>imaphz.qiye.163.com:993</code> (SSL) · SMTP <code>smtphz.qiye.163.com:465</code> (SSL)</td>
                  <td>{'客户端授权码存于本机钥匙串 + 自动退信识别<!-- kb:BN-F-0053 -->' if zh else 'Client auth code in OS vault + multilingual bounce sync<!-- kb:BN-F-0053 -->'}</td>
                </tr>
                <tr>
                  <td><strong><a href="#int-whatsapp">{'WhatsApp Business Cloud API' if zh else 'WhatsApp Business Cloud API'}</a></strong></td>
                  <td><span class="int-badge-user">{'用户自部署' if zh else 'User-Configured'}</span></td>
                  <td>Meta Cloud API + Cloudflare Workers &amp; D1 模板（每批上限 50 号码、每分钟 5 条）</td>
                  <td>{'全部令牌仅存于用户自有 Wrangler Secrets，严守 24h 客服窗口' if zh else 'Tokens live only in your own Wrangler Secrets; strict 24h service window'}</td>
                </tr>
                <tr>
                  <td><strong><a href="#mcp-server">{'open-backlink-kit 7 工具 MCP' if zh else 'open-backlink-kit 7-Tool MCP Server'}</a></strong></td>
                  <td><span class="int-badge-user">{'MIT 开源自配置' if zh else 'User-Configured (MIT)'}</span></td>
                  <td>stdio MCP (<code>npx github:Alexanderhe1212/open-backlink-kit</code>) + Chrome / Edge 插件</td>
                  <td>{'100% 本地零依赖运行，适配 Claude Code / Cursor / Antigravity' if zh else '100% local zero-dependency execution for Claude Code, Cursor &amp; Antigravity'}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <figure style="margin:20px 0 0;padding:16px;border:1px solid var(--border);border-radius:12px;background:var(--bg)">
            <svg viewBox="0 0 820 132" width="100%" height="auto" role="img" aria-label="{esc(int_svg_caption)}">
              <rect x="12" y="16" width="248" height="100" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
              <text x="136" y="44" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">Built-In Desktop Mailboxes</text>
              <text x="136" y="66" text-anchor="middle" font-size="11" fill="#475569">Tencent Exmail · Gmail OAuth</text>
              <text x="136" y="84" text-anchor="middle" font-size="11" fill="#475569">Outlook/M365 · NetEase Exmail</text>
              <text x="136" y="102" text-anchor="middle" font-size="10.5" fill="#0a7b68">Direct TLS IMAP/SMTP + OS Vault</text>

              <rect x="286" y="16" width="248" height="100" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
              <text x="410" y="44" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">User-Configured WhatsApp</text>
              <text x="410" y="66" text-anchor="middle" font-size="11" fill="#475569">Meta WABA Cloud API</text>
              <text x="410" y="84" text-anchor="middle" font-size="11" fill="#475569">Cloudflare Workers + D1</text>
              <text x="410" y="102" text-anchor="middle" font-size="10.5" fill="#1d4ed8">24h Window · START/STOP Safe</text>

              <rect x="560" y="16" width="248" height="100" rx="10" fill="#f8fafc" stroke="#475569" stroke-width="1.5"/>
              <text x="684" y="44" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">MIT 7-Tool MCP Server</text>
              <text x="684" y="66" text-anchor="middle" font-size="11" fill="#475569">open-backlink-kit v3.2.0</text>
              <text x="684" y="84" text-anchor="middle" font-size="11" fill="#475569">Claude / Cursor / Antigravity</text>
              <text x="684" y="102" text-anchor="middle" font-size="10.5" fill="#334155">stdio Transport · Zero Cloud</text>
            </svg>
            <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{esc(int_svg_caption)}</figcaption>
          </figure>
        </div>

        <h2 style="margin:28px 0 14px;font-size:23px">{'一、桌面端开箱内置集成（BuyerNova v' + esc(dl['latestVersion']) + '）' if zh else '1. Built-In Desktop Mailbox Integrations (BuyerNova v' + esc(dl['latestVersion']) + ')'}</h2>
        <div class="bento-grid">
          <article class="card" id="int-tencent">
            <div class="int-card-head">
              <h3 style="margin:0">{'腾讯企业邮 (Tencent Exmail)' if zh else 'Tencent Exmail (IMAP / SMTP)'}</h3>
              <span class="int-badge-builtin">{'内置已上线' if zh else 'Built-In Today'}</span>
            </div>
            <p style="font-size:14px;color:var(--ink-2)">{'外贸工厂最常用的企业邮箱之一。在软件账号中心填入企业邮箱与微信企业邮客户端专用密码，即可通过 <code>imap.exmail.qq.com:993</code> 与 <code>smtp.exmail.qq.com:465</code> 直连同步收件、已发送文件夹对账、多语种退信识别，并按 30 封/天（+10/周）安全发信<!-- kb:BN-F-0030 --><!-- kb:BN-F-0053 -->。参考 <a href="https://open.work.weixin.qq.com/help2/pc/19886" target="_blank" rel="noopener">腾讯企业邮官方 IMAP/SMTP 文档 ↗</a>。' if zh else 'Widely used by China export teams. Connect with your corporate address and Tencent Exmail client password over <code>imap.exmail.qq.com:993</code> and <code>smtp.exmail.qq.com:465</code> for inbox sync, sent-folder reply reconciliation, multilingual bounce detection, and 30/day (+10/week) warm-up pacing<!-- kb:BN-F-0030 --><!-- kb:BN-F-0053 -->. See <a href="https://open.work.weixin.qq.com/help2/pc/19886" target="_blank" rel="noopener">Tencent Exmail IMAP/SMTP Docs ↗</a>.'}</p>
          </article>

          <article class="card" id="int-gmail">
            <div class="int-card-head">
              <h3 style="margin:0">{'Gmail 与 Google Workspace' if zh else 'Gmail & Google Workspace (OAuth / IMAP)'}</h3>
              <span class="int-badge-builtin">{'内置已上线' if zh else 'Built-In Today'}</span>
            </div>
            <p style="font-size:14px;color:var(--ink-2)">{'同时支持桌面端 Google OAuth 2.0 授权登录与标准 App Password 直连（<code>imap.gmail.com:993</code> / <code>smtp.gmail.com:465</code> 或 <code>587</code>）。内置 Google 发件人指南对齐检查（SPF/DKIM/DMARC 与 5% 硬退信熔断）<!-- kb:BN-F-0048 -->。参考 <a href="https://support.google.com/mail/answer/7126229" target="_blank" rel="noopener">Google 官方 IMAP/SMTP 配置指南 ↗</a>。' if zh else 'Supports both native desktop Google OAuth 2.0 login and standard App Password IMAP/SMTP (<code>imap.gmail.com:993</code>, <code>smtp.gmail.com:465/587</code>). Enforces pre-send SPF/DKIM/DMARC checks and the 5% hard-bounce circuit breaker aligned with Google sender rules<!-- kb:BN-F-0048 -->. See <a href="https://support.google.com/mail/answer/7126229" target="_blank" rel="noopener">Google IMAP/SMTP Docs ↗</a>.'}</p>
          </article>

          <article class="card" id="int-outlook">
            <div class="int-card-head">
              <h3 style="margin:0">{'Outlook 与 Microsoft 365' if zh else 'Outlook & Microsoft 365 (IMAP / SMTP)'}</h3>
              <span class="int-badge-builtin">{'内置已上线' if zh else 'Built-In Today'}</span>
            </div>
            <p style="font-size:14px;color:var(--ink-2)">{'支持通过 <code>outlook.office365.com:993</code>（SSL）与 <code>smtp.office365.com:587</code>（STARTTLS）直连 Microsoft 365 企业邮箱，自动同步收件与已发送记录，客户回复或退订后立即终止后续序列<!-- kb:BN-F-0064 -->。参考 <a href="https://support.microsoft.com/en-us/office/pop-imap-and-smtp-settings-for-outlook-com-d088b986-291d-42b8-9564-9c414e2aa040" target="_blank" rel="noopener">Microsoft 官方 IMAP/SMTP 设置 ↗</a>。' if zh else 'Connects directly to Microsoft 365 via <code>outlook.office365.com:993</code> (SSL) and <code>smtp.office365.com:587</code> (STARTTLS) with automatic inbox/sent sync and instant sequence pause on reply or opt-out<!-- kb:BN-F-0064 -->. See <a href="https://support.microsoft.com/en-us/office/pop-imap-and-smtp-settings-for-outlook-com-d088b986-291d-42b8-9564-9c414e2aa040" target="_blank" rel="noopener">Microsoft IMAP/SMTP Docs ↗</a>.'}</p>
          </article>

          <article class="card" id="int-netease">
            <div class="int-card-head">
              <h3 style="margin:0">{'网易企业邮 (NetEase Exmail)' if zh else 'NetEase Exmail (IMAP / SMTP)'}</h3>
              <span class="int-badge-builtin">{'内置已上线' if zh else 'Built-In Today'}</span>
            </div>
            <p style="font-size:14px;color:var(--ink-2)">{'支持网易企业邮（<code>imaphz.qiye.163.com:993</code> / <code>smtphz.qiye.163.com:465</code>）客户端授权码直连，自动把已发开发信写入本地全文台账，并每 10 分钟与 CRM 客户档案双向同步<!-- kb:BN-F-0055 -->。参考 <a href="https://qiye.163.com/help/client-profile.html" target="_blank" rel="noopener">网易企业邮官方服务器配置 ↗</a>。' if zh else 'Direct SSL connection to NetEase Exmail (<code>imaphz.qiye.163.com:993</code> / <code>smtphz.qiye.163.com:465</code>) using a client authorization code, logging outbound mail to the local ledger and syncing with CRM records every 10 minutes<!-- kb:BN-F-0055 -->. See <a href="https://qiye.163.com/help/client-profile.html" target="_blank" rel="noopener">NetEase Exmail Server Settings ↗</a>.'}</p>
          </article>
        </div>

        <h2 style="margin:34px 0 14px;font-size:23px">{'二、用户自配置与开源扩展集成' if zh else '2. User-Configured Cloud API & Open-Source MCP Integrations'}</h2>
        <div class="bento-grid">
          <article class="card" id="int-whatsapp">
            <div class="int-card-head">
              <h3 style="margin:0">{'WhatsApp Business Cloud API + Cloudflare Workers 模板' if zh else 'WhatsApp Business Cloud API + Cloudflare Workers Template'}</h3>
              <span class="int-badge-user">{'用户自部署' if zh else 'User-Configured'}</span>
            </div>
            <p style="font-size:14px;color:var(--ink-2)">{'面向需要离线定时触达合规订阅买家的团队，BuyerNova 提供独立的 Cloudflare Workers + D1 部署模板（运行在用户自有 Cloudflare 免费配额内，桌面端关机仍可执行）。严格遵循 <a href="https://developers.facebook.com/docs/whatsapp/cloud-api/" target="_blank" rel="noopener">Meta WhatsApp Business Cloud API ↗</a> 与 <a href="https://developers.cloudflare.com/workers/" target="_blank" rel="noopener">Cloudflare Workers ↗</a> 规范：' if zh else 'For teams needing scheduled replies to opted-in buyers while the desktop app is offline, BuyerNova ships a self-hosted Cloudflare Workers + D1 template running inside your own Cloudflare free quota. Built strictly on the official <a href="https://developers.facebook.com/docs/whatsapp/cloud-api/" target="_blank" rel="noopener">Meta WhatsApp Cloud API ↗</a> and <a href="https://developers.cloudflare.com/workers/" target="_blank" rel="noopener">Cloudflare Workers ↗</a>:'}</p>
            <ul style="font-size:13.5px;color:var(--ink-2);line-height:1.65;margin:10px 0 0;padding-left:18px">
              <li>{'每次任务最多 50 个号码、每分钟最多派发 5 条，且仅接受已发过 START 并在 24 小时客服窗口内的买家；' if zh else 'Caps batches at 50 numbers and 5 messages/minute, accepting only recipients who sent START within the 24-hour customer-service window;'}</li>
              <li>{'买家回复 STOP 立即跳过未执行任务；绝不使用 whatsapp-web.js 等非官方模拟登录脚本；' if zh else 'Skips pending tasks immediately on STOP opt-out; zero unofficial whatsapp-web.js or browser automation;'}</li>
              <li>{'<code>ADMIN_TOKEN</code>、<code>META_TOKEN</code>、<code>WABA_ID</code>、<code>PHONE_ID</code> 等密钥仅存放在您自己的 Wrangler Secrets 中，安装包零预置。' if zh else 'Secrets (<code>ADMIN_TOKEN</code>, <code>META_TOKEN</code>, <code>WABA_ID</code>, <code>PHONE_ID</code>) stay strictly in your own Wrangler Secrets.'}</li>
            </ul>
          </article>

          <article class="card" id="mcp-server">
            <div class="int-card-head">
              <h3 style="margin:0">{'MIT 开源 open-backlink-kit v3.2.0（7 工具 MCP Server）' if zh else 'MIT open-backlink-kit v3.2.0 (7-Tool MCP Server)'}</h3>
              <span class="int-badge-user">{'MIT 开源自配置' if zh else 'User-Configured (MIT)'}</span>
            </div>
            <p style="font-size:14px;color:var(--ink-2)">{'零依赖 stdio <a href="https://modelcontextprotocol.io/" target="_blank" rel="noopener">Model Context Protocol (MCP) ↗</a> 服务端，可直接接入 <strong>Claude Code、Cursor、Antigravity 与 Codex</strong>，也可安装官方 <a href="https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">Chrome 扩展 ↗</a> 或 <a href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn" target="_blank" rel="noopener">Edge 扩展 ↗</a>。仓库：<a href="https://github.com/Alexanderhe1212/open-backlink-kit" target="_blank" rel="noopener">GitHub (MIT) ↗</a>。已验证内置全部 7 个 MCP 工具：' if zh else 'Zero-dependency stdio <a href="https://modelcontextprotocol.io/" target="_blank" rel="noopener">Model Context Protocol (MCP) ↗</a> server for <strong>Claude Code, Cursor, Antigravity, and Codex</strong>, paired with official <a href="https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">Chrome ↗</a> and <a href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn" target="_blank" rel="noopener">Edge ↗</a> extensions. Source: <a href="https://github.com/Alexanderhe1212/open-backlink-kit" target="_blank" rel="noopener">GitHub (MIT) ↗</a>. All 7 verified MCP tools:'}</p>
            <ul style="font-size:13px;color:var(--ink-2);line-height:1.6;margin:10px 0 12px;padding-left:18px">
              <li><code>audit_seo_geo_url</code> · <code>generate_seo_geo_fix_pack</code> · <code>generate_seo_geo_growth_plan</code></li>
              <li><code>audit_full_site</code> · <code>sync_official_seo_standards</code> · <code>find_whitehat_backlinks</code> · <code>check_90d_page_lock</code></li>
            </ul>
            <pre style="margin:0;padding:12px;border-radius:10px;background:#0f172a;color:#e2e8f0;font-size:12px;overflow-x:auto"><code>npx -y github:Alexanderhe1212/open-backlink-kit open-seo-mcp</code></pre>
          </article>
        </div>

        <section style="margin-top:36px">
          <h2>{'集成常见问题 (FAQ)' if zh else 'Integrations Frequently Asked Questions'}</h2>
          <div class="faq-list">
            <details open>
              <summary>{'BuyerNova 需要把我的企业邮箱密码上传到云端服务器吗？' if zh else 'Does BuyerNova upload my corporate mailbox credentials to a cloud server?'}</summary>
              <p>{'不会。所有 IMAP/SMTP 授权码与 OAuth 令牌均通过 macOS Keychain 或 Windows DPAPI 加密存储在您自己的电脑本地，邮件直接由本机连向您的企业邮服务器<!-- kb:BN-F-0040 -->。' if zh else 'No. All IMAP/SMTP passwords and OAuth tokens are encrypted locally via macOS Keychain or Windows DPAPI, and messages transmit directly from your computer to your corporate mail server<!-- kb:BN-F-0040 -->.'}</p>
            </details>
            <details>
              <summary>{'「桌面端内置」和「用户自部署」集成有什么区别？' if zh else 'What is the difference between Built-In Today and User-Configured integrations?'}</summary>
              <p>{'腾讯企业邮、Gmail、Outlook/M365 与网易企业邮已内置在 BuyerNova v' + esc(dl['latestVersion']) + ' 客户端中，填入授权信息即可使用；WhatsApp Cloud API 云任务与 open-backlink-kit MCP 需要用户在自有 Cloudflare 账号或本地 AI 编辑器中完成配置。' if zh else 'Tencent Exmail, Gmail, Outlook/M365, and NetEase Exmail work directly inside BuyerNova v' + esc(dl['latestVersion']) + ' once you enter your mailbox credentials. The WhatsApp Cloud API Worker template and open-backlink-kit MCP server are deployed or configured in your own Cloudflare account or AI IDE.'}</p>
            </details>
            <details>
              <summary>{'为什么这里不列出非官方的 WhatsApp 网页版自动化脚本？' if zh else 'Why does BuyerNova avoid unofficial WhatsApp Web automation scripts?'}</summary>
              <p>{'非官方模拟登录脚本违反平台政策且极易触发封号。BuyerNova 只提供基于 Meta 官方 WhatsApp Business Cloud API、遵守 24 小时客服窗口与 START/STOP 退订机制的自部署方案。' if zh else 'Unofficial browser-automation scripts violate platform terms and risk immediate number bans. BuyerNova supports only the official Meta WhatsApp Business Cloud API with strict 24-hour customer-service windows and START/STOP opt-outs.'}</p>
            </details>
          </div>
        </section>

        <div class="card" style="margin-top:32px;display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap">
          <div>
            <strong>{'下一步：配置域名认证或下载桌面端' if zh else 'Next Step: Check Your Domain DNS or Download Desktop'}</strong>
            <p style="margin:6px 0 0;font-size:14px;color:var(--muted)">{'先用免费工具自检 SPF/DKIM/DMARC，再查阅 7 大邮箱绑定教程完成接入。' if zh else 'Verify your SPF/DKIM/DMARC records free, then follow our 7-mailbox setup guide.'}</p>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap">
            <a class="btn btn-primary btn-sm" href="{pfx}/download">{'下载 BuyerNova →' if zh else 'Download BuyerNova →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/tools">{'免费 DNS 与插件工具 →' if zh else 'Free Tools &amp; Extension →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/glossary">{'查阅术语表 →' if zh else 'Read Glossary →'}</a>
          </div>
        </div>
      </div>
    </section>"""

        integrations_schema = {
            "@type": "CollectionPage",
            "@id": f"{integrations_url}#collection",
            "name": "BuyerNova 集成中心：企业邮箱、WhatsApp 云 API 与开源 MCP" if zh else "BuyerNova Integrations: Mailboxes, WhatsApp Cloud API & MCP",
            "url": integrations_url,
            "description": (
                "BuyerNova v" + dl["latestVersion"] + " 已验证上线集成：腾讯企业邮、Gmail、Outlook/M365、网易企业邮直连，自部署 WhatsApp Cloud API，以及 open-backlink-kit 7 工具 MCP Server。"
                if zh
                else "Verified live integrations for BuyerNova v" + dl["latestVersion"] + ": Tencent Exmail, Gmail, Outlook/M365, NetEase Exmail, self-hosted WhatsApp Cloud API, and the MIT open-backlink-kit 7-tool MCP Server."
            ),
            "about": {"@id": f"{site_url}/#organization"},
        }
        integrations_breadcrumb = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                {"@type": "ListItem", "position": 2, "name": "集成中心" if zh else "Integrations", "item": integrations_url},
            ],
        }
        write_page(
            "/integrations",
            zh,
            f"{'BuyerNova 集成中心：企业邮箱、WhatsApp 与 MCP' if zh else 'Integrations: Mailboxes, WhatsApp & MCP'} | {bname}",
            (
                "仅收录 BuyerNova v" + dl["latestVersion"] + " 与 open-backlink-kit 已验证上线集成：腾讯企业邮、Gmail、Outlook/M365、网易企业邮、WhatsApp Cloud API 与 7 工具 MCP。"
                if zh
                else "Verified live integrations in BuyerNova v" + dl["latestVersion"] + " and open-backlink-kit: Tencent Exmail, Gmail, Outlook/M365, NetEase Exmail, WhatsApp Cloud API, and 7-tool MCP."
            ),
            integrations_body,
            [integrations_schema, integrations_breadcrumb],
            active_nav="products",
        )

        # 3B. FLAGSHIP USE-CASE LANDING PAGE: /solutions/europe-b2b-importer-discovery
        eu_sol_url = f"{site_url}{pfx}/solutions/europe-b2b-importer-discovery"
        eu_kw_rows = (
            [
                ("德国 / 奥地利 / 瑞士 (DACH)", "Großhändler / Importeur / Großhandel", "Impressum (/impressum)", "Geschäftsführer, Inhaber, Einkaufsleiter", "einkauf@, b2b@, vertrieb@"),
                ("法国 / 比利时 / 卢森堡 (FR)", "Grossiste / Importateur / Distributeur", "Mentions légales (/mentions-legales)", "Fondateur, Gérant, Directeur des achats", "achats@, pro@, commercial@"),
                ("西班牙 (ES)", "Mayorista / Importador / Distribuidor", "Aviso Legal (/aviso-legal)", "Gerente, Director de Compras", "compras@, mayorista@, comercial@"),
                ("意大利 (IT)", "Grossista / Importatore / Ingrosso", "Note Legali / Avviso legale", "Titolare, Responsabile Acquisti", "acquisti@, b2b@, commerciale@"),
                ("荷兰 / 比利时荷语区 (NL)", "Groothandel / Importeur / Leverancier", "Colofon / Contact / KvK", "Eigenaar, Inkoopmanager", "inkoop@, verkoop@, b2b@"),
                ("波兰 (PL)", "Hurtownia / Importer / Dystrybutor", "Kontakt / Dane firmy / KRS", "Właściciel, Dział Zakupów", "zakupy@, hurt@, handel@"),
            ]
            if zh
            else [
                ("Germany / Austria / Switzerland", "Großhändler / Importeur / Großhandel", "Impressum (/impressum)", "Geschäftsführer, Inhaber, Einkaufsleiter", "einkauf@, b2b@, vertrieb@"),
                ("France / Belgium / Luxembourg", "Grossiste / Importateur / Distributeur", "Mentions légales (/mentions-legales)", "Fondateur, Gérant, Directeur des achats", "achats@, pro@, commercial@"),
                ("Spain", "Mayorista / Importador / Distribuidor", "Aviso Legal (/aviso-legal)", "Gerente, Director de Compras", "compras@, mayorista@, comercial@"),
                ("Italy", "Grossista / Importatore / Ingrosso", "Note Legali / Avviso legale", "Titolare, Responsabile Acquisti", "acquisti@, b2b@, commerciale@"),
                ("Netherlands / Flanders", "Groothandel / Importeur / Leverancier", "Colofon / Contact / KvK", "Eigenaar, Inkoopmanager", "inkoop@, verkoop@, b2b@"),
                ("Poland", "Hurtownia / Importer / Dystrybutor", "Kontakt / Dane firmy / KRS", "Właściciel, Dział Zakupów", "zakupy@, hurt@, handel@"),
            ]
        )
        eu_kw_table_rows = "".join(
            f"<tr><td><strong>{esc(r[0])}</strong></td><td><code>{esc(r[1])}</code></td><td><code>{esc(r[2])}</code></td><td>{esc(r[3])}</td><td><code>{esc(r[4])}</code></td></tr>"
            for r in eu_kw_rows
        )
        eu_faqs = (
            [
                (
                    "为什么用英文关键词搜欧洲买家，总是搜出一堆同行、亚马逊卖家或目录站？",
                    "欧洲各国本土区域批发商与进口商的官网几乎都用母语建设。例如德国批发商用 Großhändler 和 Großhandel，法国用 Grossiste，波兰用 Hurtownia。只搜英文 wholesaler 或 importer，搜索引擎主要返回面向全球的贸易门户、英文零售站和媒体榜单。切换到 24 国母语检索后，才能直接命中欧洲本土独立官网。",
                ),
                (
                    "读取德国 Impressum 或法国 Mentions légales 页面中的商务联系信息合规吗？",
                    "合规且透明。德国、奥地利、法国、西班牙和意大利等欧盟国家法律要求商业网站在 Impressum、Mentions légales、Aviso Legal 或 Note Legali 页面公开公司名称、负责人和商务联系地址。BuyerNova 仅读取这些公开商业页面，并自动拦截 datenschutz@、rgpd@、dsgvo@、recht@ 等隐私与法务信箱，同时要求每封联络明确表明发件身份并提供退订方式。",
                ),
                (
                    "用公司自己的腾讯企业邮、阿里企业邮或 Google Workspace 联系欧洲买家，怎么保护发件域名？",
                    "BuyerNova 在发信前执行严格预检：先过滤 34 个一次性邮箱域、售后客服前缀与法务前缀，再做 DNS MX 与 SMTP RCPT 探针（含全收域 catch-all 识别，不发 DATA 正文）。发信节奏默认从每日 30 封起步、每周增加 10 封（上限 150 封/天），每封之间保持 18-30 秒自然间隔，7 天硬退信率超过 5% 自动暂停，客户一旦回复立即停止后续跟进。",
                ),
                (
                    "买年卡之前，能先用我们自己的出口产品词实测欧洲买家效果吗？",
                    "可以。下载 macOS 或 Windows 安装包后，新电脑无需绑卡即可免码试搜 3 次。如果想完整实测 24 国小语种挖掘、欧盟法定页解析和最多 25 封真实发信，可开通 ¥39（$9）的 24 小时实战体验卡（每台电脑限领 1 次）；48 小时内升级专业年卡（¥1,280 / $199）联系客服可全额抵扣体验卡费用。",
                ),
            ]
            if zh
            else [
                (
                    "Why do English searches miss European B2B importers and regional wholesalers?",
                    "Most regional European wholesalers and importers build their websites in their local language. German buyers publish Großhändler and Großhandel, French buyers use Grossiste, and Polish buyers use Hurtownia. Searching only English terms returns global directories, US distributors, and media listicles. Native 24-language queries surface local company domains directly.",
                ),
                (
                    "Is reading EU Impressum and Mentions légales pages compliant for B2B outreach?",
                    "Yes. Statutory imprint laws in Germany, Austria, France, Spain, and Italy require commercial sites to publish their company name, managing director, and business contact details on Impressum, Mentions légales, Aviso Legal, or Note Legali pages. BuyerNova reads only these public business pages, blocks privacy and legal prefixes such as datenschutz@, rgpd@, dsgvo@, and recht@, and includes an opt-out header on every email.",
                ),
                (
                    "How does BuyerNova protect our corporate email domain when contacting European buyers?",
                    "Before any message leaves your mailbox, BuyerNova checks syntax, filters 34 disposable domains and 12+ languages of retail support inboxes, verifies DNS MX records, and runs an SMTP RCPT check with catch-all detection without transmitting DATA. Sending follows a conservative 30 emails/day base ramp (+10/week up to 150/day) with 18-30 second gaps, pauses automatically if the 7-day hard-bounce rate exceeds 5%, and stops follow-ups the moment IMAP detects a reply.",
                ),
                (
                    "Can we test BuyerNova on our own product keywords before buying an annual license?",
                    "Yes. Download the macOS or Windows installer and run 3 free live sandbox searches with no card required. To test full 24-language research, EU legal-notice extraction, and up to 25 live test emails, activate the $9 (¥39) 24-Hour Live Sprint Pass (one per machine). If you upgrade to Pro Annual ($199/yr) within 48 hours, contact support to credit the $9 in full.",
                ),
            ]
        )
        eu_faq_items_html = "".join(
            f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>'
            for q, a in eu_faqs
        )
        eu_sol_body = f"""
    <section class="hero">
      <div class="container">
        <div class="eyebrow">🇪🇺 {'欧洲小语种外贸实战方案 · 本地优先桌面研究' if zh else 'EUROPE B2B USE CASE · LOCAL-FIRST DESKTOP RESEARCH'}</div>
        <h1>{'欧洲小语种外贸客户开发：直连本土进口商与区域批发商' if zh else 'Europe B2B Importer Discovery in Native Languages'}</h1>
        <p class="hero-sub">{'欧洲小语种外贸客户开发需使用目标国母语关键词并核验欧盟法定企业公示页（如德国 Impressum、法国 Mentions légales），才能直连掌握线下渠道的本土进口商与区域批发商。BuyerNova 是一款本地优先的 B2B 外贸买家研究与出口 CRM 桌面软件（支持 Mac 与 Windows），内置 24 国母语检索、发信前本地 MX 与 SMTP 预检及 30 封/天（每周 +10）保守养号，所有客户档案均保存在本机 SQLite 数据库，绝不上传第三方云端。<!-- kb:BN-F-0001 --><!-- kb:BN-F-0123 --><!-- kb:BN-F-0133 --><!-- kb:BN-F-0028 --><!-- kb:BN-F-0138 -->' if zh else 'Europe B2B importer discovery requires native-language keywords and statutory EU legal-notice pages (such as German Impressum and French Mentions légales) to reach regional wholesalers directly. BuyerNova is a local-first B2B buyer research and export CRM desktop app for macOS and Windows that searches across 24 native languages, verifies MX and SMTP status locally, paces outreach at 30 emails/day (+10/week), and keeps your buyer database in local SQLite.<!-- kb:BN-F-0001 --><!-- kb:BN-F-0123 --><!-- kb:BN-F-0133 --><!-- kb:BN-F-0028 --><!-- kb:BN-F-0138 -->'}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary btn-lg" href="{pfx}/products/buyer-radar">{'⬇️ 免费下载（Mac / Windows，免码试搜 3 次）' if zh else '⬇️ Free Download (macOS / Windows)'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/activate?plan=trial">{'⚡ 24 小时实战体验卡（¥39）' if zh else '⚡ 24-Hour Live Pass ($9)'}</a>
        </div>
        <div class="hero-meta">{'新机免码试搜 3 次 · ¥39 体验 24 小时（48h 内升年卡全额抵扣）· 专业年卡 ¥1,280/年 · 5 席团队版 ¥2,980/年<!-- kb:BN-F-0014 --><!-- kb:BN-F-0017 --><!-- kb:BN-F-0019 --><!-- kb:BN-F-0021 -->' if zh else '3 Free No-Key Sandbox Searches · $9 24h Pass (48h full upgrade credit) · $199/yr Pro · $499/yr 5-Seat Team<!-- kb:BN-F-0014 --><!-- kb:BN-F-0017 --><!-- kb:BN-F-0019 --><!-- kb:BN-F-0021 -->'}</div>
      </div>
    </section>

    {trust_strip_html(zh)}

    <section class="section" id="eu-keyword-table">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🗺️ {'可复现的欧洲 6 国母语商业词表' if zh else 'REPRODUCIBLE EUROPEAN KEYWORD MATRIX'}</div>
          <h2>{'欧洲本土进口商与批发商：6 国母语关键词与法定公示页对照表' if zh else 'European Native-Language Buyer Keywords & Statutory Legal Notice Pages'}</h2>
          <p>{'很多中国外贸工厂和 SOHO 觉得欧洲难开发，核心原因是用英文词去撞欧洲本土市场。下表整理了德、法、西、意、荷、波 6 个核心欧洲市场的真实商业搜索词、法定企业公示页路径与采购邮箱前缀，您可以直接复制实测，或在 BuyerNova 中一键调用 24 国母语词库。<!-- kb:BN-F-0123 --><!-- kb:BN-F-0124 --><!-- kb:BN-F-0083 -->' if zh else 'European wholesalers and regional importers publish their catalogs in local languages and list company details on statutory legal notice pages. Use the table below to reproduce native searches manually or automate all 24 languages inside BuyerNova.<!-- kb:BN-F-0123 --><!-- kb:BN-F-0124 --><!-- kb:BN-F-0083 -->'}</p>
        </div>
        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'目标国家 / 市场' if zh else 'Market'}</th>
                <th>{'本土进口商 / 批发商词' if zh else 'Native Buyer Keywords'}</th>
                <th>{'法定企业公示页' if zh else 'Statutory Legal Notice Page'}</th>
                <th>{'决策人 / 采购头衔' if zh else 'Decision-Maker Titles'}</th>
                <th>{'优先商务邮箱前缀' if zh else 'Preferred Business Inboxes'}</th>
              </tr>
            </thead>
            <tbody>
              {eu_kw_table_rows}
            </tbody>
          </table>
        </div>
        <div class="card" style="margin-top:20px">
          <p style="margin:0;font-size:14.5px;line-height:1.68">{'<strong>双语国家与售后邮箱自动过滤说明：</strong>针对多语种欧洲市场，BuyerNova 自动按国家映射双语组合（瑞士 <code>de+fr</code>、比利时 <code>fr+nl</code>、卢森堡 <code>fr+de</code>）。解析官网时，系统跳过 12 种语言的零售售后客服信箱（<code>kundenservice@</code>、<code>sav@</code>、<code>atencionalcliente@</code>、<code>servizioclienti@</code>、<code>klantenservice@</code>、<code>bok@</code>），同时严格拦截欧盟隐私与法务信箱（<code>datenschutz@</code>、<code>rgpd@</code>、<code>dsgvo@</code>、<code>recht@</code>、<code>impressum@</code>），优先保留个人企业邮箱与采购前缀。<!-- kb:BN-F-0125 --><!-- kb:BN-F-0081 --><!-- kb:BN-F-0082 --><!-- kb:BN-F-0084 -->' if zh else '<strong>Multilingual markets &amp; inbox hygiene:</strong> BuyerNova maps bilingual European markets automatically (Switzerland <code>de+fr</code>, Belgium <code>fr+nl</code>, Luxembourg <code>fr+de</code>). During contact review, it filters out retail support inboxes across 12+ languages (<code>kundenservice@</code>, <code>sav@</code>, <code>atencionalcliente@</code>, <code>servizioclienti@</code>, <code>klantenservice@</code>, <code>bok@</code>) and blocks EU privacy/legal prefixes (<code>datenschutz@</code>, <code>rgpd@</code>, <code>dsgvo@</code>, <code>recht@</code>, <code>impressum@</code>), ranking named company mailboxes and procurement prefixes first.<!-- kb:BN-F-0125 --><!-- kb:BN-F-0081 --><!-- kb:BN-F-0082 --><!-- kb:BN-F-0084 -->'}</p>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:16px" id="workflow">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⚙️ {'4 步本地优先欧洲开发流程' if zh else '4-STEP LOCAL-FIRST WORKFLOW'}</div>
          <h2>{'从母语找官网到本机 CRM 成交跟进，4 步闭环' if zh else 'Four Steps From Native Search to Local Export CRM'}</h2>
          <p>{'专为需要兼顾开发效率与域名安全的外贸工厂、工贸一体和独立 SOHO 设计，每一步都在您自己的电脑上透明可控。' if zh else 'Built for export factories, trading companies, and small B2B teams that want full visibility and domain safety on their own desktop.'}</p>
        </div>
        <div class="step-grid">
          <div class="step-card">
            <div class="step-num">01</div>
            <h3>{'24 国母语双轨检索' if zh else '24-Language Native Discovery'}</h3>
            <p>{'输入您的中文或英文出口产品词（内置包装、五金、护肤、香薰、照明、宠物等 13 类常用词库并支持自定义品类），系统自动组合目标国母语批发商/进口商后缀，并过滤掉 B2B 目录站、展会门户与媒体榜单水文。<!-- kb:BN-F-0123 --><!-- kb:BN-F-0126 --><!-- kb:BN-F-0086 -->' if zh else 'Enter your product keyword (13 built-in glossaries including packaging, hardware, skincare, candles, and lighting, plus custom niches). BuyerNova runs dual-track English and native queries across 24 languages while filtering out directories, job boards, and media listicles.<!-- kb:BN-F-0123 --><!-- kb:BN-F-0126 --><!-- kb:BN-F-0086 -->'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">02</div>
            <h3>{'欧盟法定页与 B2B 联系人识别' if zh else 'Statutory Legal Page & B2B Contact Review'}</h3>
            <p>{'深度查看目标官网的 <code>/about</code>、<code>/wholesale</code>、<code>/impressum</code>、<code>/mentions-legales</code>、<code>/aviso-legal</code> 与 <code>/note-legali</code> 页面，识别公司地址、B2B 批发信号与公开商务邮箱。找不到合适商务联系人时宁可留空，绝不盲目猜测。<!-- kb:BN-F-0133 --><!-- kb:BN-F-0135 --><!-- kb:BN-F-0137 -->' if zh else 'Inspect company sub-pages including <code>/about</code>, <code>/wholesale</code>, <code>/impressum</code>, <code>/mentions-legales</code>, <code>/aviso-legal</code>, and <code>/note-legali</code>. BuyerNova records B2B signals and published business emails, leaving the field blank when no suitable contact is published.<!-- kb:BN-F-0133 --><!-- kb:BN-F-0135 --><!-- kb:BN-F-0137 -->'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">03</div>
            <h3>{'MX + SMTP 预检与 30 封/天保守养号' if zh else 'MX + SMTP Pre-Check & 30/Day Safe Ramp'}</h3>
            <p>{'每封开发信发出前经过 5 道门禁：语法与 34 个一次性域拦截、DNS MX 核验、SMTP RCPT 探针与全收域识别（不发送 DATA）。确认后按 30 封/天起步（每周 +10，上限 150 封/天）、18-30 秒随机间隔发送，7 天硬退信率超 5% 自动熔断，并可选按欧洲买家当地 08:30-17:30 工作时段投递。<!-- kb:BN-F-0070 --><!-- kb:BN-F-0072 --><!-- kb:BN-F-0073 --><!-- kb:BN-F-0028 --><!-- kb:BN-F-0048 --><!-- kb:BN-F-0197 -->' if zh else 'Every address passes syntax checks, disposable-domain filtering, DNS MX lookup, and an SMTP RCPT probe with catch-all detection (no DATA sent). Approved outreach ramps from 30 emails/day (+10/week, capped at 150/day) with 18-30 second gaps, auto-pauses above a 5% 7-day hard-bounce rate, and supports optional 08:30-17:30 local business-hour delivery.<!-- kb:BN-F-0070 --><!-- kb:BN-F-0072 --><!-- kb:BN-F-0073 --><!-- kb:BN-F-0028 --><!-- kb:BN-F-0048 --><!-- kb:BN-F-0197 -->'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">04</div>
            <h3>{'本机 SQLite 外贸 CRM 与回复自动停发' if zh else 'Local SQLite Export CRM & Auto-Stop'}</h3>
            <p>{'所有欧洲客户档案、报价单版本、PI 与 WhatsApp 导出聊天记录都存在本机 <code>crm.sqlite</code> 数据库，邮箱授权码使用 macOS 钥匙串（Keychain）或 Windows DPAPI 加密。绑定 IMAP 后，买家一旦回信立即自动停止后续跟进并转入人工阶段，每天自动保留本地与 iCloud 快照备份。<!-- kb:BN-F-0138 --><!-- kb:BN-F-0040 --><!-- kb:BN-F-0058 --><!-- kb:BN-F-0140 --><!-- kb:BN-F-0143 -->' if zh else 'Buyer records, locked quotation versions, PIs, and exported WhatsApp chats live in local <code>crm.sqlite</code>, with mailbox credentials encrypted via macOS Keychain or Windows DPAPI. IMAP monitoring stops follow-ups the moment a buyer replies, and daily backups keep 30 daily and 12 monthly snapshots.<!-- kb:BN-F-0138 --><!-- kb:BN-F-0040 --><!-- kb:BN-F-0058 --><!-- kb:BN-F-0140 --><!-- kb:BN-F-0143 -->'}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:16px" id="fit-check">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⚖️ {'透明选型建议' if zh else 'HONEST FIT CHECK'}</div>
          <h2>{'谁适合用 BuyerNova，谁应该直接选云端 SaaS？' if zh else 'Who BuyerNova Fits vs. Who Should Choose Cloud SaaS Instead'}</h2>
          <p>{'我们不把一款软件说成万能工具。下单之前，先对照以下两栏，确认本地优先桌面架构是否匹配您团队的业务模式。' if zh else 'No single tool fits every outbound team. Check both columns below before downloading or purchasing a license.'}</p>
        </div>
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">{'适合选择 BUYERNOVA' if zh else 'STRONG FIT FOR BUYERNOVA'}</span>
            <h3>{'✅ 推荐使用的团队类型' if zh else '✅ Who BuyerNova Fits'}</h3>
            <ul class="check-list">
              <li>{'主攻欧洲德/法/西/意/荷/波本土进口商、区域批发商与独立品牌的中国外贸工厂、工贸一体和 1-5 人 SOHO 团队。' if zh else 'Export factories, trading companies, and 1-5 person B2B teams targeting European regional wholesalers, importers, and independent brands.'}</li>
              <li>{'重视客户名单私有权：希望客户库、报价单和企业邮授权码留在自己电脑硬盘（SQLite + Keychain/DPAPI），而不是托管在海外云端。<!-- kb:BN-F-0138 --><!-- kb:BN-F-0040 -->' if zh else 'Teams that require on-device SQLite data ownership and macOS Keychain or Windows DPAPI credential storage instead of uploading customer lists to third-party clouds.<!-- kb:BN-F-0138 --><!-- kb:BN-F-0040 -->'}</li>
              <li>{'用自有企业邮（腾讯企业邮、阿里企业邮、Google Workspace、Microsoft 365）做合规 1 对 1 联络，看重 30 封/天保守养号与 5% 硬退信熔断保护。<!-- kb:BN-F-0028 --><!-- kb:BN-F-0048 -->' if zh else 'Exporters sending paced 1-to-1 outreach through their own corporate mailboxes with a conservative 30/day (+10/week) ramp and a 5% hard-bounce pause guard.<!-- kb:BN-F-0028 --><!-- kb:BN-F-0048 -->'}</li>
              <li>{'希望按台透明年付（专业版 ¥1,280 / $199 年付，5 席团队版 ¥2,980 / $499 年付），不想为按条扣费的云端点数持续买单。<!-- kb:BN-F-0019 --><!-- kb:BN-F-0021 -->' if zh else 'Buyers who prefer predictable annual desktop licensing ($199/yr Pro, $499/yr 5-seat Team) over recurring per-credit SaaS pricing.<!-- kb:BN-F-0019 --><!-- kb:BN-F-0021 -->'}</li>
            </ul>
          </div>
          <div class="card">
            <span class="card-badge">{'建议选择云端 SAAS' if zh else 'CONSIDER CLOUD SAAS INSTEAD'}</span>
            <h3>{'🧭 更适合选云端 SaaS 的情况' if zh else '🧭 Who Should Choose Cloud SaaS Instead'}</h3>
            <ul class="check-list">
              <li>{'以英美大企业冷呼为主，高度依赖千万级现成 LinkedIn 人脉库与个人直拨手机号码的团队（更适合 Apollo.io 或 ZoomInfo）。' if zh else 'Enterprise US/UK outbound teams that depend on pre-built 100M+ LinkedIn contact databases and direct-dial mobile phone numbers (e.g., Apollo.io or ZoomInfo).'}</li>
              <li>{'20 人以上跨地区销售大团队，需要多人实时在浏览器里协同编辑、并与 Salesforce 或 HubSpot 双向云端同步的组织。' if zh else 'Distributed organizations with 20+ reps that need real-time multi-user cloud CRM syncing with Salesforce or HubSpot.'}</li>
              <li>{'公司 IT 策略禁止员工在办公电脑安装本地桌面软件，只能使用纯网页端工具的环境。' if zh else 'Corporate environments where IT policy forbids installing desktop applications and mandates browser-only tools.'}</li>
              <li>{'追求高并发共享 IP 批量推送而非人工快审、保守节奏 1 对 1 沟通的营销团队。' if zh else 'High-volume marketing senders looking for shared-IP mass campaigns rather than human-reviewed, conservative 1-to-1 outreach.'}</li>
            </ul>
          </div>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:16px" id="start-now">
      <div class="container">
        <div class="card" style="padding:32px;border:1px solid rgba(10,123,104,0.28);background:rgba(16,185,129,0.04)">
          <div class="eyebrow" style="margin-bottom:10px">🚀 {'先实测，再决定' if zh else 'TEST ON YOUR OWN NICHE FIRST'}</div>
          <h2 style="margin:0 0 12px">{'用您的真实产品词跑一次欧洲本土买家检索' if zh else 'Run Your Own Product Keywords Against European Markets Today'}</h2>
          <p style="margin:0 0 18px;font-size:15.5px;line-height:1.68">{'先下载 Windows / macOS 安装包（内置完整运行环境，无需配置 Python），免码试搜 3 次看结果。满意后再用 ¥39（$9）开通 24 小时实战体验卡（含最多 25 封真实发信测试，48 小时内升年卡联系客服全额抵扣），正式版支持专业年卡 ¥1,280（$199/年，含每年 2 次免费换机）与 5 席团队版 ¥2,980（$499/年）。<!-- kb:BN-F-0194 --><!-- kb:BN-F-0014 --><!-- kb:BN-F-0017 --><!-- kb:BN-F-0018 --><!-- kb:BN-F-0019 --><!-- kb:BN-F-0020 --><!-- kb:BN-F-0021 -->' if zh else 'Download the standalone macOS or Windows installer (bundled runtime, no Python setup required) and run 3 free live sandbox searches first. When you are ready to test full 24-language research and up to 25 live emails, activate the $9 (¥39) 24-Hour Pass (100% credited when upgrading within 48 hours). Annual plans start at $199/yr Pro (2 free PC transfers/yr) and $499/yr for 5-seat Team.<!-- kb:BN-F-0194 --><!-- kb:BN-F-0014 --><!-- kb:BN-F-0017 --><!-- kb:BN-F-0018 --><!-- kb:BN-F-0019 --><!-- kb:BN-F-0020 --><!-- kb:BN-F-0021 -->'}</p>
          <div style="display:flex;gap:12px;flex-wrap:wrap;margin-bottom:18px">
            <a class="btn btn-primary" href="{pfx}/products/buyer-radar">{'⬇️ 免费下载桌面版' if zh else '⬇️ Download Free Desktop App'}</a>
            <a class="btn btn-secondary" href="{pfx}/activate?plan=trial">{'⚡ 开通 24h 体验卡（¥39）' if zh else '⚡ Get 24-Hour Pass ($9)'}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">{'查看完整价格与版本对比 →' if zh else 'Compare All Plans & Pricing →'}</a>
          </div>
          <p style="margin:0;font-size:13.5px;color:var(--muted)">{'延伸阅读与免费工具：' if zh else 'Related solutions, guides &amp; free tools: '}<a href="{pfx}/solutions/export-factory-local-crm">{'外贸工厂与工贸一体本地化 CRM 方案' if zh else 'Local-First Export Factory CRM Solution'}</a> · <a href="{pfx}/docs/minor-language-b2b-buyer-discovery">{'24 国小语种搜客原理详解' if zh else '24-Language Native Search Deep Dive'}</a> · <a href="{pfx}/docs/null-mx-catch-all-smtp-email-verification-guide">{'空 MX 与全收域 SMTP 邮箱核验指南' if zh else 'Null MX &amp; Catch-All SMTP Verification Guide'}</a> · <a href="{pfx}/docs/win-back-dormant-b2b-export-buyers-follow-up-guide">{'老客户激活与 A/B/C 选择题跟进手册' if zh else 'Dormant Buyer A/B/C Win-Back Playbook'}</a> · <a href="{pfx}/docs/corporate-mailbox-vs-cloud-email-blaster-b2b-export-guide">{'自有企业邮 vs 云端批量发信工具对比' if zh else 'Corporate Mailbox vs. Cloud Blaster Guide'}</a> · <a href="{pfx}/tools/domain-health-checker">{'免费检测企业邮 SPF/DKIM/DMARC 状态' if zh else 'Free Domain SPF/DKIM/DMARC Health Checker'}</a></p>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:16px" id="faq">
      <div class="container prose" style="max-width:900px">
        <div class="section-head" style="margin-bottom:24px">
          <div class="eyebrow">❓ {'欧洲开发常见问题' if zh else 'FREQUENTLY ASKED QUESTIONS'}</div>
          <h2>{'关于欧洲小语种搜客、法定页合规与域名安全的 4 个核心问题' if zh else 'Four Practical Questions on European B2B Discovery & Domain Safety'}</h2>
        </div>
        {eu_faq_items_html}
      </div>
    </section>"""

        eu_sol_graph = [
            software_schema,
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "欧洲小语种进口商开发方案" if zh else "Europe B2B Importer Discovery", "item": eu_sol_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in eu_faqs
                ],
            },
        ]

        write_page(
            "/solutions/europe-b2b-importer-discovery",
            zh,
            (
                f"欧洲小语种外贸客户开发：本土进口商与批发商研究 | {bname}"
                if zh
                else f"Europe B2B Importer Discovery: Native Search | {bname}"
            ),
            (
                "面向中国外贸工厂与 SOHO 的欧洲本土进口商与批发商开发方案：24 国母语检索、读取欧盟 Impressum 商业公开信息、发信前 MX/SMTP 预检与本地 SQLite 客户档案。"
                if zh
                else "Find European B2B importers and wholesalers in 24 native languages. Parse EU Impressum pages, verify MX/SMTP locally, and run a local-first export CRM."
            ),
            eu_sol_body,
            eu_sol_graph,
            active_nav="radar",
        )

        # 3C. FLAGSHIP USE-CASE LANDING PAGE: /solutions/export-factory-local-crm
        factory_sol_url = f"{site_url}{pfx}/solutions/export-factory-local-crm"
        factory_cmp_rows = (
            [
                (
                    "客户名单私有权与离职防飞单",
                    "所有客户档案、报价单、PI 与跟进记录保存在公司电脑本地 SQLite（WAL 模式），交接只需拷贝本机数据目录，离职无法带走云端全库",
                    "数据托管在第三方海外或云端服务器，账号权限管理复杂，导出表格容易导致名单流失",
                    "分散在业务员个人电脑与聊天记录中，人员离职后历史报价与客户背景几乎全部断层",
                ),
                (
                    "邮箱凭证与本机加密标准",
                    "企业邮授权码调用 macOS Keychain 或 Windows DPAPI 系统级加密存储，不写明文文件",
                    "需将企业邮 OAuth 令牌或 SMTP 密码托管到第三方云平台服务器",
                    "密码和客户表常明文留在桌面或共享盘，缺少统一安全边界",
                ),
                (
                    "计费模式与年度成本",
                    "一次性年付授权：专业版 ¥1,280（$199/年，含 2 次换机），5 席团队版 ¥2,980（$499/年），无按条点数费",
                    "按席位按月持续订阅，叠加联系人点数或发信额度包后，团队年度支出持续攀升",
                    "表格本身免费，但隐性成本体现在重复跟进、漏报与业务员离职造成的客户流失",
                ),
                (
                    "发件域名信誉与送达保护",
                    "直连工厂自有企业邮，发信前本地 MX + SMTP RCPT 预检，30 封/天（每周 +10，上限 150 封/天）保守养号，7 天硬退信超 5% 自动熔断",
                    "部分云端发信工具依赖共享 IP 池，容易受同池其他租户牵连影响域名信誉",
                    "无前置邮箱校验与硬退信熔断，容易误发无效地址导致企业邮域名进垃圾箱",
                ),
                (
                    "OEM / ODM 多产线与多品牌隔离",
                    "支持右上角一键切换多个物理隔离的业务工作区，后台多工作区守护进程独立巡航与同步邮箱",
                    "多子品牌或多产线隔离通常被锁定在更高阶的企业版套餐中",
                    "靠建不同文件夹与表格标签区分，极易串单或发错公司抬头",
                ),
                (
                    "新客开发配额与跨国团队界面",
                    "50% 新客开发配额保护（老客跟进最多占一半额度）+ 8 语种实时界面一键切换，无需重启",
                    "跟进队列容易挤占新客配额，多语种界面支持参差不齐",
                    "全靠人工盯表排期，业务一忙就停止开发新买家",
                ),
                (
                    "离线可用性与自动备份",
                    "本机离线可随时查档复盘，支持每日自动快照（保留 30 份日备份与 12 份月备份）",
                    "强依赖外网连接与云服务商稳定性，停服或欠费即无法访问历史记录",
                    "依赖人工手动拷贝，误删或硬盘故障后难以恢复完整时间线",
                ),
            ]
            if zh
            else [
                (
                    "Buyer List Ownership & Turnover Protection",
                    "All buyer profiles, quotes, PIs, and outreach logs stay in local SQLite (WAL mode) on company machines for clean internal handover",
                    "Customer lists live on third-party cloud servers where bulk exports and shared logins complicate turnover governance",
                    "Scattered across individual laptops and chat threads, causing immediate history loss when a rep leaves",
                ),
                (
                    "Mailbox Credential Security",
                    "Mailbox app passwords encrypted via native macOS Keychain or Windows DPAPI, never saved in plain text",
                    "Requires delegating corporate mailbox OAuth tokens or SMTP credentials to remote vendor servers",
                    "Credentials and contact sheets frequently sit unencrypted in shared folders or local downloads",
                ),
                (
                    "Licensing & Annual Cost",
                    "Predictable annual desktop licensing: $199/yr Pro (2 free PC transfers/yr) or $499/yr 5-Seat Team, with no per-credit fees",
                    "Recurring per-seat monthly subscriptions plus contact-credit add-ons that scale up every quarter",
                    "No software fee, but high hidden cost from missed follow-ups, duplicate quotes, and lost buyer history",
                ),
                (
                    "Sending Infrastructure & Domain Safety",
                    "Sends directly through your own corporate mailbox with local MX/SMTP pre-check, 30/day (+10/week, 150/day cap) ramp, and 5% hard-bounce auto-pause",
                    "Shared-IP cloud relays can expose your corporate domain reputation to unrelated tenants on the same sending pool",
                    "No automated MX/SMTP screening or bounce circuit breaker, risking domain blocks from invalid addresses",
                ),
                (
                    "OEM / ODM Multi-Line Isolation",
                    "Physically isolated multi-workspace architecture with an independent background daemon for each factory line, sub-brand, or territory",
                    "Multi-workspace or multi-brand separation is commonly gated behind higher enterprise tiers",
                    "Managed through separate folders and tabs, making cross-brand mix-ups and wrong templates easy",
                ),
                (
                    "New-Buyer Quota & Multilingual UI",
                    "50% new-buyer quota guard prevents follow-ups from starving fresh prospecting, paired with an 8-language real-time UI switcher",
                    "Follow-up sequences often consume daily send limits and stall new lead acquisition",
                    "Manual scheduling means prospecting stops whenever active quoting gets busy",
                ),
                (
                    "Offline Access & Local Backups",
                    "Full offline read access to buyer history and automated local backup rotation (30 daily and 12 monthly snapshots)",
                    "Requires constant cloud connectivity and active billing to access your own historical records",
                    "Depends on manual file copies, leaving teams exposed to accidental overwrites",
                ),
            ]
        )
        factory_cmp_table_rows = "".join(
            f"<tr><td><strong>{esc(r[0])}</strong></td><td>{esc(r[1])}</td><td>{esc(r[2])}</td><td>{esc(r[3])}</td></tr>"
            for r in factory_cmp_rows
        )
        factory_faqs = (
            [
                (
                    "外贸业务员离职时，本地化 SQLite 外贸 CRM 如何防止客户名单和报价记录丢失？",
                    "BuyerNova 将客户档案、报价单版本、PI 记录与全量发信台账保存在公司办公电脑的本地 SQLite 数据库（crm.sqlite）中，并支持每日自动快照（保留 30 份日备份与 12 份月备份）。业务员离职交接时，主管直接接管公司电脑工作区或拷贝本机数据目录即可完整保留跟进上下文，无需把核心客户库上传到第三方云端平台。",
                ),
                (
                    "工厂同时做多条 OEM / ODM 产线或不同外贸独立站，如何避免发错邮件和串客？",
                    "BuyerNova v4.13.0 内置物理隔离的多工作区守护进程。您可以为每条产线、子品牌或目标大区建立独立工作区，每个工作区拥有独立的 SQLite 客户库、企业邮发送配置、模板与发信配额，支持右上角一键切换并在后台并行巡航，彻底避免不同产线之间串客或错用抬头。",
                ),
                (
                    "为什么不用共享 IP 的云端发信工具，而坚持直连工厂自己的企业邮？",
                    "共享 IP 云端发信池容易因同池其他用户的低质量列表拖累整体信誉，反而伤害工厂主域名。BuyerNova 坚持直连工厂自有企业邮（如腾讯企业邮、阿里企业邮、Google Workspace、Microsoft 365），遵守 RFC 7208（SPF）、RFC 6376（DKIM）与 RFC 7489（DMARC）认证标准，配合 30 封/天（每周 +10，上限 150 封/天）保守养号与 7 天硬退信超 5% 自动熔断，长期保护域名信誉。",
                ),
                (
                    "工厂团队想先测试效果再采购 5 席团队版，具体的试用和抵扣规则是什么？",
                    "下载 macOS 或 Windows 桌面安装包（内置完整运行环境，无需配置 Python）后，新电脑无需绑卡即可免码试搜 3 次。若需在真实产线词上完整测试本地买家研究、多工作区与最多 25 封发信，可开通 ¥39（$9）的 24 小时实战体验卡（48 小时内升级专业年卡 ¥1,280 / $199 或 5 席团队版 ¥2,980 / $499 联系客服可全额抵扣）。如需协助部署，请联系 support@buyernova.com。",
                ),
            ]
            if zh
            else [
                (
                    "How does a local-first export factory CRM prevent buyer list loss during sales rep turnover?",
                    "BuyerNova stores every buyer record, quotation file, PI history, and sent-mail log inside a local SQLite database (crm.sqlite) on company-owned macOS or Windows computers, with automated 30-day daily and 12-month monthly local snapshots. When a rep transitions out, management retains the complete workspace and communication timeline on company hardware without exposing the client list to external clouds.",
                ),
                (
                    "How do OEM/ODM factories isolate multiple product lines, sub-brands, or export territories?",
                    "BuyerNova v4.13.0 runs an isolated multi-workspace daemon. Each OEM/ODM product line, brand, or regional desk gets its own separate SQLite database, corporate mailbox configuration, outreach templates, and daily pacing quota. Teams switch workspaces in one click while the background worker runs each workspace independently with zero cross-contamination.",
                ),
                (
                    "Why send through our own corporate mailbox instead of a shared-IP cloud campaign tool?",
                    "Shared-IP relays expose your sender reputation to unrelated senders on the same pool. BuyerNova connects directly to your own corporate mailbox (Google Workspace, Microsoft 365, Tencent Exmail, or Alibaba Mail) aligned with RFC 7208 (SPF), RFC 6376 (DKIM), and RFC 7489 (DMARC), while enforcing a conservative 30/day (+10/week, 150/day cap) ramp and an automatic 5% 7-day hard-bounce pause.",
                ),
                (
                    "Can our factory sales team test BuyerNova before committing to a 5-Seat Team license?",
                    "Yes. Download the bundled macOS or Windows installer and run 3 free live sandbox searches with no card required. To test full buyer research, local CRM workflows, and up to 25 live sends, activate the $9 (¥39) 24-Hour Pass (100% credited toward an annual upgrade within 48 hours). Annual plans are $199/yr for Pro (2 free PC transfers/yr) and $499/yr for the 5-Seat Team Suite. Contact support@buyernova.com for team onboarding.",
                ),
            ]
        )
        factory_faq_items_html = "".join(
            f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>'
            for q, a in factory_faqs
        )
        factory_sol_body = f"""
    <section class="hero">
      <div class="container">
        <div class="eyebrow">🏭 {'外贸工厂与工贸一体实战方案 · 本地优先外贸 CRM' if zh else 'EXPORT FACTORY USE CASE · LOCAL-FIRST B2B RESEARCH & EXPORT CRM'}</div>
        <h1>{'外贸工厂与工贸一体本地化 CRM 与客户开发方案' if zh else 'Local-First Export Factory CRM & Buyer Research'}</h1>
        <p class="hero-sub">{'外贸工厂本地化 CRM 方案将海外买家档案、历史报价单与开发信台账全部存储在公司自有 Mac 或 Windows 电脑的本地 SQLite 数据库中，彻底防止业务员离职带走客户名单并摆脱按席位月付的云端 SaaS 负担。BuyerNova v4.13.0 集成本地优先 B2B 买家研究与出口 CRM、macOS Keychain 与 Windows DPAPI 凭证加密、OEM/ODM 多工作区独立守护进程、8 语种实时界面切换、50% 新客配额保护，以及 30 封/天（每周 +10）保守养号与 5% 硬退信自动熔断。<!-- kb:BN-F-0138 --><!-- kb:BN-F-0040 --><!-- kb:BN-F-0028 --><!-- kb:BN-F-0048 --><!-- kb:BN-F-0194 -->' if zh else 'A local-first export factory CRM keeps every overseas buyer record, quotation file, and outreach log inside a local SQLite database on company-owned macOS or Windows computers instead of third-party clouds. BuyerNova v4.13.0 combines local-first B2B buyer research and export CRM with macOS Keychain and Windows DPAPI credential encryption, isolated multi-workspace daemons for OEM/ODM product lines, an 8-language UI switcher, a 50% new-buyer quota guard, and 30/day (+10/week) outreach pacing with 5% hard-bounce auto-pause.<!-- kb:BN-F-0138 --><!-- kb:BN-F-0040 --><!-- kb:BN-F-0028 --><!-- kb:BN-F-0048 --><!-- kb:BN-F-0194 -->'}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary btn-lg" href="{pfx}/products/buyer-radar">{'⬇️ 免费下载（Mac / Windows，免码试搜 3 次）' if zh else '⬇️ Free Download (macOS / Windows)'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/activate?plan=trial">{'⚡ 24 小时实战体验卡（¥39）' if zh else '⚡ 24-Hour Live Pass ($9)'}</a>
        </div>
        <div class="hero-meta">{'新机免码试搜 3 次 · ¥39 体验 24 小时（48h 内升年卡全额抵扣）· 专业年卡 ¥1,280/年 · 5 席团队版 ¥2,980/年<!-- kb:BN-F-0014 --><!-- kb:BN-F-0017 --><!-- kb:BN-F-0018 --><!-- kb:BN-F-0019 --><!-- kb:BN-F-0021 -->' if zh else '3 Free Sandbox Searches · $9 24-Hour Pass (48h 100% upgrade credit) · $199/yr Pro · $499/yr 5-Seat Team<!-- kb:BN-F-0014 --><!-- kb:BN-F-0017 --><!-- kb:BN-F-0018 --><!-- kb:BN-F-0019 --><!-- kb:BN-F-0021 -->'}</div>
      </div>
    </section>

    {trust_strip_html(zh)}

    <section class="section" id="factory-crm-comparison">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">📊 {'外贸工厂客户管理架构对比' if zh else 'ARCHITECTURE COMPARISON FOR EXPORT TEAMS'}</div>
          <h2>{'本地化工厂 CRM vs 云端按席位 SaaS vs 传统表格：核心维度对照' if zh else 'Local-First Export Factory CRM vs. Cloud Per-Seat SaaS vs. Spreadsheets'}</h2>
          <p>{'外贸工厂与工贸一体企业最担心的四个现实问题：业务员离职带走客户库、按席位按月叠加的云端 SaaS 订阅费、共享 IP 发信牵连主域名信誉，以及多条 OEM/ODM 产线混在同一个表里串客。下表按 7 个工程与运营维度直接对照。<!-- kb:BN-F-0138 --><!-- kb:BN-F-0040 --><!-- kb:BN-F-0019 --><!-- kb:BN-F-0021 --><!-- kb:BN-F-0028 --><!-- kb:BN-F-0048 -->' if zh else 'Manufacturing and factory export teams face four recurring bottlenecks: rep turnover taking buyer lists, compounding per-seat cloud SaaS bills, shared-IP sending risks to the corporate domain, and OEM/ODM product lines colliding in one shared sheet. Compare all three architectures across 7 operational criteria below.<!-- kb:BN-F-0138 --><!-- kb:BN-F-0040 --><!-- kb:BN-F-0019 --><!-- kb:BN-F-0021 --><!-- kb:BN-F-0028 --><!-- kb:BN-F-0048 -->'}</p>
        </div>
        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'对比维度' if zh else 'Dimension'}</th>
                <th>{'本地优先工厂 CRM（BuyerNova）' if zh else 'Local-First Factory CRM (BuyerNova)'}</th>
                <th>{'云端按席位 SaaS CRM' if zh else 'Cloud Per-Seat SaaS CRM'}</th>
                <th>{'传统 Excel 表格与共享盘' if zh else 'Spreadsheets & Shared Drives'}</th>
              </tr>
            </thead>
            <tbody>
              {factory_cmp_table_rows}
            </tbody>
          </table>
        </div>
        <div class="card" style="margin-top:20px">
          <p style="margin:0;font-size:14.5px;line-height:1.68">{'<strong>底层安全与送达率开放标准：</strong>BuyerNova 本机存储采用 <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener noreferrer">SQLite WAL 模式</a>，企业邮密码严格调用 <a href="https://developer.apple.com/documentation/security/keychain_services" target="_blank" rel="noopener noreferrer">Apple Keychain Services</a>（macOS）与 <a href="https://learn.microsoft.com/en-us/windows/win32/api/dpapi/" target="_blank" rel="noopener noreferrer">Microsoft Windows DPAPI</a>（Windows）加密；发件域名认证与送达规范对齐 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener noreferrer">IETF RFC 7208（SPF）</a>、<a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener noreferrer">RFC 6376（DKIM）</a>、<a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener noreferrer">RFC 7489（DMARC）</a> 以及 <a href="https://support.google.com/a/answer/81126" target="_blank" rel="noopener noreferrer">Google 邮件发件人指南</a>。<!-- kb:BN-F-0138 --><!-- kb:BN-F-0040 -->' if zh else '<strong>Open Security &amp; Deliverability Standards:</strong> BuyerNova persists local records in <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener noreferrer">SQLite WAL mode</a> and encrypts corporate mailbox credentials via <a href="https://developer.apple.com/documentation/security/keychain_services" target="_blank" rel="noopener noreferrer">Apple Keychain Services</a> on macOS and <a href="https://learn.microsoft.com/en-us/windows/win32/api/dpapi/" target="_blank" rel="noopener noreferrer">Microsoft Windows DPAPI</a> on Windows. Outbound domain authentication aligns with <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener noreferrer">IETF RFC 7208 (SPF)</a>, <a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener noreferrer">RFC 6376 (DKIM)</a>, <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener noreferrer">RFC 7489 (DMARC)</a>, and the <a href="https://support.google.com/a/answer/81126" target="_blank" rel="noopener noreferrer">Google Email Sender Guidelines</a>.<!-- kb:BN-F-0138 --><!-- kb:BN-F-0040 -->'}</p>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:16px" id="factory-workflow">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⚙️ {'4 步工厂本地化开发与客户资产沉淀' if zh else '4-STEP FACTORY EXPORT WORKFLOW'}</div>
          <h2>{'专为外贸工厂与 OEM / ODM 团队设计的 4 步本地闭环' if zh else 'Four Practical Pillars Built for Manufacturing & Factory Sales Teams'}</h2>
          <p>{'从多产线物理隔离、本机加密存证到每天稳定的新客开发配额，让外贸团队在自己的电脑上建立可交接、可审计的长期客户资产。' if zh else 'Built for OEM/ODM factories and trading teams that need clean internal handover, predictable annual licensing, and protected domain reputation on company hardware.'}</p>
        </div>
        <div class="step-grid">
          <div class="step-card">
            <div class="step-num">01</div>
            <h3>{'OEM / ODM 多工作区物理隔离' if zh else 'Isolated Multi-Workspace Daemon'}</h3>
            <p>{'在同一台电脑上按产线、子品牌或目标大区建立独立工作区，后台守护进程并行运行各自的公开买家研究、发信队列与 IMAP 同步。不同产线的客户库、报价模板与发件箱物理隔离，绝不串客。' if zh else 'Create physically separated workspaces for each OEM/ODM product line, sub-brand, or export region. The background daemon runs each workspace independently with its own SQLite database, templates, and mailbox queue so product lines never mix.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">02</div>
            <h3>{'本机 SQLite + Keychain / DPAPI 防飞单' if zh else 'Local SQLite & Keychain/DPAPI Ownership'}</h3>
            <p>{'客户公司档案、联系人、报价单版本、PI 与 WhatsApp 导出聊天记录全部落地本机 <code>crm.sqlite</code>，企业邮密码经 macOS Keychain 或 Windows DPAPI 加密，系统每日自动生成本地快照（保留 30 份日备份与 12 份月备份），人员交接零断层。<!-- kb:BN-F-0138 --><!-- kb:BN-F-0040 --><!-- kb:BN-F-0140 --><!-- kb:BN-F-0143 -->' if zh else 'Buyer profiles, locked quote versions, PIs, and exported WhatsApp threads stay inside local <code>crm.sqlite</code> on company hardware. Credentials stay encrypted in macOS Keychain or Windows DPAPI, backed by 30 daily and 12 monthly local snapshots for clean handover.<!-- kb:BN-F-0138 --><!-- kb:BN-F-0040 --><!-- kb:BN-F-0140 --><!-- kb:BN-F-0143 -->'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">03</div>
            <h3>{'50% 新客配额保护 + 30 封/天保守养号' if zh else '50% New-Buyer Quota Guard & 30/Day Ramp'}</h3>
            <p>{'老客跟进序列最多占用每日与每小时发信额度的 50%，保证团队每天稳定触达全新海外买家。发信前本地完成 MX、SMTP RCPT 与全收域预检，按 30 封/天（每周 +10，上限 150 封/天）与 18-30 秒自然间隔发送，7 天硬退信率超过 5% 自动熔断，买家回信后 IMAP 立即停发后续跟进。<!-- kb:BN-F-0028 --><!-- kb:BN-F-0032 --><!-- kb:BN-F-0048 --><!-- kb:BN-F-0058 -->' if zh else 'Follow-up sequences are capped at 50% of daily and hourly capacity so fresh buyer prospecting never stalls. Local MX, SMTP RCPT, and catch-all checks run before every send, followed by a 30/day (+10/week, 150/day cap) ramp, 18-30 second gaps, automatic 5% 7-day hard-bounce pause, and instant IMAP reply auto-stop.<!-- kb:BN-F-0028 --><!-- kb:BN-F-0032 --><!-- kb:BN-F-0048 --><!-- kb:BN-F-0058 -->'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">04</div>
            <h3>{'8 语种实时界面切换与 5 席透明年付' if zh else '8-Language Real-Time UI & 5-Seat Team Licensing'}</h3>
            <p>{'v4.13.0 在工作台、CRM 与欢迎页内置 8 语种实时界面切换器，无需重启即可适配国内外贸业务员与海外驻点同事。5 席团队版仅 ¥2,980（$499/年），专业单机年卡 ¥1,280（$199/年，含每年 2 次免费换机），一次性年付无隐性续费。<!-- kb:BN-F-0019 --><!-- kb:BN-F-0020 --><!-- kb:BN-F-0021 -->' if zh else 'BuyerNova v4.13.0 adds an instant 8-language UI switcher across the Workbench, CRM, and Welcome screens with zero restart required for international sales desks. Deploy 5 factory seats for $499/yr (¥2,980/yr) or single-seat Pro for $199/yr (¥1,280/yr, including 2 free PC transfers/yr).<!-- kb:BN-F-0019 --><!-- kb:BN-F-0020 --><!-- kb:BN-F-0021 -->'}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:16px" id="factory-fit-check">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⚖️ {'透明选型建议' if zh else 'HONEST FIT CHECK'}</div>
          <h2>{'哪些外贸工厂适合 BuyerNova，哪些更适合云端 SaaS？' if zh else 'Which Export Factories Fit BuyerNova vs. Cloud SaaS'}</h2>
          <p>{'在部署任何外贸软件前，建议工厂负责人与外贸经理先核对自身团队规模、IT 规范与开发节奏。' if zh else 'Review both columns with your export manager before choosing between a local-first desktop CRM and a cloud SaaS suite.'}</p>
        </div>
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">{'适合选择 BuyerNova' if zh else 'Strong Fit for BuyerNova'}</span>
            <h3>{'✅ 高度契合的工厂与工贸团队' if zh else '✅ Ideal Manufacturing & Factory Teams'}</h3>
            <ul class="check-list">
              <li>{'1-15 人规模的外贸工厂、OEM/ODM 制造商与工贸一体公司，希望把买家名单和历史报价沉淀在公司电脑本地硬盘。' if zh else 'Export factories, OEM/ODM manufacturers, and 1-15 person trading teams that require buyer lists and quotes to remain on company hardware.'}</li>
              <li>{'同时运营多条出口产线或不同外贸独立站，需要物理隔离工作区与独立企业邮发送配额的团队。' if zh else 'Factories managing multiple export product lines or sub-brands that need isolated workspaces and separate mailbox quotas.'}</li>
              <li>{'重视企业主域名长期健康，希望坚持本地 MX/SMTP 校验、30 封/天保守养号与 5% 硬退信熔断的合规开发团队。<!-- kb:BN-F-0028 --><!-- kb:BN-F-0048 -->' if zh else 'Teams protecting their corporate domain with local MX/SMTP verification, 30/day (+10/week) conservative pacing, and a 5% hard-bounce pause guard.<!-- kb:BN-F-0028 --><!-- kb:BN-F-0048 -->'}</li>
              <li>{'拒绝按席位按月不断叠加的云端订阅费，倾向透明年付（专业版 ¥1,280 / $199 年付，5 席团队版 ¥2,980 / $499 年付）。<!-- kb:BN-F-0019 --><!-- kb:BN-F-0021 -->' if zh else 'Budget-conscious teams preferring flat annual licensing ($199/yr Pro or $499/yr 5-Seat Team) over per-seat monthly SaaS fees.<!-- kb:BN-F-0019 --><!-- kb:BN-F-0021 -->'}</li>
            </ul>
          </div>
          <div class="card">
            <span class="card-badge">{'建议选择云端 SaaS' if zh else 'Consider Cloud SaaS Instead'}</span>
            <h3>{'🧭 更适合选云端 SaaS 的团队场景' if zh else '🧭 When Cloud SaaS Is a Better Match'}</h3>
            <ul class="check-list">
              <li>{'30 人以上跨城市分布式销售大团队，要求所有业务员在手机端与网页端实时协同审批复杂工单。' if zh else 'Large distributed sales organizations (30+ reps) requiring real-time mobile and browser multi-user approval pipelines.'}</li>
              <li>{'已经深度绑定 Salesforce、HubSpot 或 ERP 云端双向 API 同步，且公司不允许在办公电脑安装本地软件的环境。' if zh else 'Enterprises standardized on deep two-way cloud API integrations with Salesforce or HubSpot under browser-only IT policies.'}</li>
              <li>{'以电话外呼中心为主，强依赖现成直拨手机号数据库而非企业官网与公开采购邮箱研究的团队。' if zh else 'Call-center outbound teams relying primarily on pre-built direct-dial mobile phone directories rather than public buyer research.'}</li>
              <li>{'需要通过共享 IP 邮件网关做高并发营销活动，而非人工审核、保守节奏 1 对 1 商务联络的场景。' if zh else 'High-volume promotional email teams looking for shared-IP campaign relays instead of human-reviewed 1-to-1 outreach.'}</li>
            </ul>
          </div>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:16px" id="factory-start-now">
      <div class="container">
        <div class="card" style="padding:32px;border:1px solid rgba(10,123,104,0.28);background:rgba(16,185,129,0.04)">
          <div class="eyebrow" style="margin-bottom:10px">🚀 {'先在真实产线词上实测，再决定采购' if zh else 'TEST WITH YOUR OWN FACTORY PRODUCT KEYWORDS'}</div>
          <h2 style="margin:0 0 12px">{'5 分钟在本机搭好您的工厂私有外贸客户库' if zh else 'Launch Your Local-First Export Factory CRM in Minutes'}</h2>
          <p style="margin:0 0 18px;font-size:15.5px;line-height:1.68">{'下载 macOS 或 Windows 安装包（内置完整运行环境，无需额外配置），新电脑无需绑卡即可免码试搜 3 次。满意后可先用 ¥39（$9）开通 24 小时实战体验卡（48 小时内升年卡联系客服全额抵扣），正式部署支持专业年卡 ¥1,280（$199/年）与 5 席团队版 ¥2,980（$499/年）。团队部署咨询请联系 support@buyernova.com 或 +1 720-711-0964<!-- kb:BN-F-0003 -->。<!-- kb:BN-F-0194 --><!-- kb:BN-F-0014 --><!-- kb:BN-F-0017 --><!-- kb:BN-F-0018 --><!-- kb:BN-F-0019 --><!-- kb:BN-F-0021 -->' if zh else 'Download the standalone macOS or Windows installer (bundled runtime, no Python setup) and run 3 free live sandbox searches with no card required. When ready, test full workflows with the $9 (¥39) 24-Hour Pass (100% credited when upgrading within 48 hours), or deploy $199/yr Pro and $499/yr 5-Seat Team licenses. For onboarding questions, contact support@buyernova.com or +1 720-711-0964<!-- kb:BN-F-0003 -->.<!-- kb:BN-F-0194 --><!-- kb:BN-F-0014 --><!-- kb:BN-F-0017 --><!-- kb:BN-F-0018 --><!-- kb:BN-F-0019 --><!-- kb:BN-F-0021 -->'}</p>
          <div style="display:flex;gap:12px;flex-wrap:wrap;margin-bottom:18px">
            <a class="btn btn-primary" href="{pfx}/products/buyer-radar">{'⬇️ 免费下载桌面版' if zh else '⬇️ Download Free Desktop App'}</a>
            <a class="btn btn-secondary" href="{pfx}/activate?plan=trial">{'⚡ 开通 24h 体验卡（¥39）' if zh else '⚡ Get 24-Hour Pass ($9)'}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">{'查看完整价格与 5 席团队版 →' if zh else 'Compare Pro & 5-Seat Team Pricing →'}</a>
            <a class="btn btn-secondary" href="{pfx}/tools">{'🧰 免费外贸邮箱合规工具箱' if zh else '🧰 Free Email Compliance Toolbox'}</a>
          </div>
          <p style="margin:0;font-size:13.5px;color:var(--muted)">{'延伸方案、实战指南与免费工具：' if zh else 'Related solutions, guides &amp; free tools: '}<a href="{pfx}/solutions/europe-b2b-importer-discovery">{'欧洲 6 国小语种进口商开发方案' if zh else 'Europe B2B Importer Discovery Playbook'}</a> · <a href="{pfx}/docs/win-back-dormant-b2b-export-buyers-follow-up-guide">{'老客户激活与 A/B/C 选择题跟进手册' if zh else 'Dormant Buyer A/B/C Win-Back Playbook'}</a> · <a href="{pfx}/docs/null-mx-catch-all-smtp-email-verification-guide">{'空 MX 与全收域 SMTP 核验指南' if zh else 'Null MX &amp; Catch-All SMTP Verification Guide'}</a> · <a href="{pfx}/docs/corporate-mailbox-vs-cloud-email-blaster-b2b-export-guide">{'自有企业邮 vs 云端批量发信工具对比' if zh else 'Corporate Mailbox vs. Cloud Blaster Guide'}</a> · <a href="{pfx}/tools/export-quote-fob-cif-calculator">{'免费外贸 FOB/CIF/EXW 报价与毛利计算器' if zh else 'Free FOB/CIF/EXW Export Quote Calculator'}</a> · <a href="{pfx}/tools/domain-health-checker">{'免费企业邮 SPF/DKIM/DMARC 体检' if zh else 'Free Domain SPF/DKIM/DMARC Health Checker'}</a></p>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:16px" id="faq">
      <div class="container prose" style="max-width:900px">
        <div class="section-head" style="margin-bottom:24px">
          <div class="eyebrow">❓ {'外贸工厂本地化 CRM 常见问题' if zh else 'FREQUENTLY ASKED QUESTIONS'}</div>
          <h2>{'关于数据防飞单、OEM 多工作区与域名安全的 4 个核心问题' if zh else 'Four Practical Questions on Local-First Export Factory CRM'}</h2>
        </div>
        {factory_faq_items_html}
      </div>
    </section>"""

        factory_sol_graph = [
            software_schema,
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "外贸工厂本地化 CRM 方案" if zh else "Local-First Export Factory CRM", "item": factory_sol_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in factory_faqs
                ],
            },
        ]

        write_page(
            "/solutions/export-factory-local-crm",
            zh,
            (
                f"外贸工厂本地化 CRM 与客户开发方案 | {bname}"
                if zh
                else f"Local-First Export Factory CRM & Buyer Research | {bname}"
            ),
            (
                "面向外贸工厂与工贸一体团队的本地化 CRM 与客户开发方案：客户档案与报价存本机 SQLite 防离职带走，多工作区隔离产线，30 封/天保守养号。"
                if zh
                else "Local-first export factory CRM and B2B buyer research on macOS/Windows. Keep buyer lists in local SQLite, isolate workspaces, and pace outreach safely."
            ),
            factory_sol_body,
            factory_sol_graph,
            active_nav="radar",
        )

        # 3D. HIGH-INTENT SOLUTION PAGE: /solutions/dach-b2b-distributor-outreach
        dach_sol_url = f"{site_url}{pfx}/solutions/dach-b2b-distributor-outreach"
        dach_matrix_rows = (
            [
                ("德国 (.de)", "Großhändler / Fachgroßhandel / Generalimporteur", "§ 5 DDG Impressum (/impressum)", "de（德语主轨）", "einkauf@, vertrieb@, b2b@", "datenschutz@, dsgvo@, recht@, kundenservice@"),
                ("奥地利 (.at)", "Großhandel / Vertriebspartner / Handelsagentur", "§ 5 ECG Impressum / Offenlegung", "de（奥地利德语）", "einkauf@, office@, handel@", "datenschutz@, beschwerde@, support@"),
                ("瑞士德语区 (.ch)", "Importeur / Grossist / Fachhandel Schweiz", "Art. 3 UWG Impressum (/impressum)", "de+fr（双语自动校准）", "einkauf@, verkauf@, info@", "privacy@, datenschutz@, kundendienst@"),
                ("瑞士法语区 (.ch)", "Grossiste / Importateur / Distributeur exclusif", "Mentions légales / Impressum", "fr+de（法德双轨切换）", "achats@, commercial@, pro@", "rgpd@, sav@, serviceclient@"),
            ]
            if zh
            else [
                ("Germany (.de)", "Großhändler / Fachgroßhandel / Generalimporteur", "§ 5 DDG Impressum (/impressum)", "de (Native German)", "einkauf@, vertrieb@, b2b@", "datenschutz@, dsgvo@, recht@, kundenservice@"),
                ("Austria (.at)", "Großhandel / Vertriebspartner / Handelsagentur", "§ 5 ECG Impressum / Offenlegung", "de (Austrian German)", "einkauf@, office@, handel@", "datenschutz@, beschwerde@, support@"),
                ("Switzerland DE (.ch)", "Importeur / Grossist / Fachhandel Schweiz", "Art. 3 UWG Impressum (/impressum)", "de+fr (TLD bilingual)", "einkauf@, verkauf@, info@", "privacy@, datenschutz@, kundendienst@"),
                ("Switzerland FR (.ch)", "Grossiste / Importateur / Distributeur exclusif", "Mentions légales / Impressum", "fr+de (TLD bilingual)", "achats@, commercial@, pro@", "rgpd@, sav@, serviceclient@"),
            ]
        )
        dach_table_html = "".join(
            f"<tr><td><strong>{esc(r[0])}</strong></td><td><code>{esc(r[1])}</code></td><td><code>{esc(r[2])}</code></td><td>{esc(r[3])}</td><td><code>{esc(r[4])}</code></td><td><code>{esc(r[5])}</code></td></tr>"
            for r in dach_matrix_rows
        )
        dach_faqs = (
            [
                (
                    "为什么德语区 .de 买家的真人意向回复率明显高于泛英文 .com 市场？",
                    "在我们公开的 2026 匿名实测基准（1,263 家海外买家域名）中，采用德语母语与法定 Impressum 核验联系的 121 家德国 .de 域名取得了 2.48% 的独立账号真人商业意向率（3 家买家往返 11 封沟通邮件），高于饱和英文 .com 市场的 0.46%。德语区区域经销商收件箱里英文模板信极多，但母语精准对口、带规范德语落款与退订说明的 1 对 1 商务邮件摩擦明显更低。",
                ),
                (
                    "查看德国 § 5 DDG Impressum 或奥地利 § 5 ECG 公示页中的邮箱是否合法？",
                    "德国《数字服务法》第 5 条（§ 5 DDG）、奥地利《电子商务法》第 5 条（§ 5 ECG）与瑞士《反不正当竞争法》第 3 条（Art. 3 UWG）均要求商事网站在 Impressum 页面公开法人实体、管理层与商务联络方式。BuyerNova 仅核验公开商业页面，自动屏蔽 datenschutz@、dsgvo@、recht@ 等隐私法务信箱，并在每封德语外联邮件中附带清晰的发件主体身份与德语退订提示。",
                ),
                (
                    "面对瑞士 .ch 域名，BuyerNova 如何避免给德语区买家误发法语或英文？",
                    "BuyerNova 内置 TLD 与页面正文双层语种校准引擎：遇到 .de 与 .at 域名自动锁定德语轨道；遇到瑞士 .ch 域名时，自动结合官网 HTML 语言标记与 Impressum 语种判断归属德语区（de）或法语区（fr），并同步切换对应的德语或法语称呼、正式落款（Mit freundlichen Grüßen / Cordialement）与退订语句。",
                ),
                (
                    "开发德奥瑞经销商前，如何防止企业邮被德国邮件网关 5.7.1 拒收？",
                    "先用免费的 SPF/DKIM/DMARC 体检工具核验企业邮 DNS（遵守 RFC 7208 的 10 次查询上限与 RFC 7489 对齐），发信前在 BuyerNova 本机执行 DNS MX、RFC 7505 空 MX 与 SMTP RCPT 探针，并以 30 封/天（每周 +10、上限 150 封/天）与 5% 硬退信自动暂停保护域名，可选限定德国当地时间 08:30-17:30 投递。",
                ),
            ]
            if zh
            else [
                (
                    "Why did German .de domains outperform English .com outreach in the 2026 benchmark?",
                    "In our anonymized 1,263-domain 2026 export benchmark, native German outreach to 121 .de prospects achieved a 2.48% unique human-intent account rate (3 commercial accounts generating 11 multi-turn messages), compared to 0.46% across 649 saturated English .com domains. DACH regional distributors receive far fewer localized German 1-to-1 inquiries that cite verifiable product fit and include proper German sign-offs.",
                ),
                (
                    "How does BuyerNova handle German § 5 DDG Impressum and Austrian § 5 ECG disclosures?",
                    "Statutory imprint laws in Germany (§ 5 DDG), Austria (§ 5 ECG), and Switzerland (Art. 3 UWG) require commercial websites to publish company identity, managing directors, and business contact details. BuyerNova inspects only public business pages, blocks privacy and legal mailboxes (datenschutz@, dsgvo@, recht@), and enforces transparent sender identity plus a clear German opt-out footer on every email.",
                ),
                (
                    "How does TLD language calibration work for multilingual Swiss .ch distributors?",
                    "BuyerNova combines TLD rules with live page-language detection. Domains ending in .de and .at default to formal German, while .ch domains are calibrated across de+fr based on the company's actual website copy and Impressum language. Greeting templates, formal closings (Mit freundlichen Grüßen vs. Cordialement), and unsubscribe lines adapt automatically.",
                ),
                (
                    "What deliverability guardrails prevent 5.7.1 policy rejections on DACH mail servers?",
                    "Verify SPF (RFC 7208, max 10 DNS lookups), DKIM (RFC 6376), and DMARC (RFC 7489) first, run local MX and SMTP RCPT verification to strip dead mailboxes before queuing, and ramp volume conservatively at 30 emails/day (+10/week, capped at 150/day) with a 5% 7-day hard-bounce auto-pause and optional 08:30-17:30 CET/CEST send windows.",
                ),
            ]
        )
        dach_faq_html = "".join(
            f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>'
            for q, a in dach_faqs
        )
        dach_sol_body = f"""
    <!-- kb:BN-F-0001 BN-F-0028 BN-F-0040 BN-F-0048 BN-F-0070 BN-F-0072 BN-F-0073 BN-F-0081 BN-F-0082 BN-F-0123 BN-F-0125 BN-F-0133 BN-F-0138 BN-F-0197 BN-F-0205 BN-F-0206 -->
    <section class="hero">
      <div class="container">
        <div class="eyebrow">🇩🇪 {'DACH 德奥瑞市场专项方案 · 更新于 ' + LASTMOD_TOKEN + ' · 作者：Hugo He' if zh else 'DACH REGIONAL PLAYBOOK · Updated ' + LASTMOD_TOKEN + ' · By Hugo He'}</div>
        <h1>{'德语区 DACH（德奥瑞）B2B 经销商开发与 Impressum 合规外联方案' if zh else 'DACH B2B Distributor Discovery &amp; Impressum-Compliant Outreach'}</h1>
        <p class="hero-sub">{'开发德国（.de）、奥地利（.at）与瑞士（.ch）B2B 经销商时，直接套用英文模板往往效果不佳。在我们的 <a href="/zh/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">2026 匿名外贸实测基准（1,263 家域名）</a> 中，121 家德国 .de 买家取得了 <strong>2.48% 真人商业意向账号率</strong>（3 家买家往返 11 封邮件，高于英文 .com 的 0.46%）。BuyerNova 结合 TLD 语种校准、法定 Impressum 核验与原生德语落款，帮您稳健落地 DACH 市场。' if zh else 'Reaching B2B distributors in Germany (.de), Austria (.at), and Switzerland (.ch) with generic English templates rarely works. In our anonymized <a href="/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">2026 B2B Cold Email Benchmark (1,263 domains)</a>, native German outreach to 121 .de prospects achieved a <strong>2.48% unique human-intent account rate</strong> (3 commercial accounts and 11 multi-turn messages, over 5x higher than English .com at 0.46%). BuyerNova combines TLD language calibration, statutory Impressum verification, and a native German sign-off engine inside a local-first desktop CRM.'}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary btn-lg" href="{pfx}/download">{'⬇️ 免费下载桌面端（免码试搜 3 次）' if zh else '⬇️ Free Download (3 Sandbox Searches)'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'📊 查看 1,263 家实测基准' if zh else '📊 Read 1,263-Domain Benchmark'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/activate?plan=trial">{'⚡ ¥39 开通 24h 体验卡' if zh else '⚡ 24-Hour Pass ($9)'}</a>
        </div>
      </div>
    </section>

    {trust_strip_html(zh)}

    <section class="section" id="dach-architecture">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🗺️ {'DACH 本土化合规外联架构' if zh else 'DACH IMPRESSUM-TO-CRM ARCHITECTURE'}</div>
          <h2>{'从 .de / .at / .ch 语种校准到德语原生落款的 4 步闭环' if zh else 'Four-Stage Workflow: TLD Calibration to Local SQLite CRM'}</h2>
          <p>{'遵循 <a href="https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=CELEX:32000L0031" target="_blank" rel="noopener">EU e-Commerce Directive (2000/31/EC)</a> 与德国 <a href="https://www.gesetze-im-internet.de/ddg/__5.html" target="_blank" rel="noopener">§ 5 DDG Impressum</a> 公开商事透明原则，所有核验与客户记录均在本机完成。' if zh else 'Aligned with <a href="https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=CELEX:32000L0031" target="_blank" rel="noopener">EU e-Commerce Directive (2000/31/EC)</a> and German <a href="https://www.gesetze-im-internet.de/ddg/__5.html" target="_blank" rel="noopener">§ 5 DDG</a> public business disclosure rules, executed locally on your own computer.'}</p>
        </div>
        <figure id="dach-impressum-flow" style="margin:0 0 24px;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 840 195" width="840" height="195" style="display:block;width:100%;height:auto" role="img" aria-label="{'DACH 德奥瑞 B2B 经销商开发架构图：TLD 语种校准、法定 Impressum 核验、德语原生落款与本地 SQLite CRM' if zh else 'DACH B2B Distributor Outreach Pipeline: TLD language calibration, statutory Impressum review, native German sign-off engine, and local SQLite CRM'}">
            <rect x="8" y="8" width="824" height="179" rx="12" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
            <text x="24" y="32" font-size="13" font-weight="700" fill="#0f172a">{'DACH 德奥瑞 B2B 经销商合规外联流水线（实测 .de 意向率 2.48% / 121 家）' if zh else 'DACH Distributor Compliance Pipeline (2.48% Human-Intent Rate on 121 .de Domains)'}</text>

            <rect x="20" y="48" width="186" height="92" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="113" y="70" text-anchor="middle" font-size="11" font-weight="700" fill="#1d4ed8">{'01 · TLD 语种校准' if zh else '01 · TLD CALIBRATION'}</text>
            <text x="113" y="92" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">.de / .at → de · .ch → de+fr</text>
            <text x="113" y="112" text-anchor="middle" font-size="10.5" fill="#475569">{'Großhändler / Fachgroßhandel' if zh else 'Native distributor queries'}</text>
            <text x="113" y="128" text-anchor="middle" font-size="10.5" fill="#475569">{'自动剔除目录站与零售站' if zh else 'Filters directories &amp; retail'}</text>

            <rect x="224" y="48" width="186" height="92" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="317" y="70" text-anchor="middle" font-size="11" font-weight="700" fill="#047857">{'02 · 法定页核验' if zh else '02 · IMPRESSUM CHECK'}</text>
            <text x="317" y="92" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">§ 5 DDG / § 5 ECG / UWG</text>
            <text x="317" y="112" text-anchor="middle" font-size="10.5" fill="#475569">{'提取 einkauf@ / vertrieb@' if zh else 'Targets einkauf@ / vertrieb@'}</text>
            <text x="317" y="128" text-anchor="middle" font-size="10.5" fill="#475569">{'屏蔽 datenschutz@ / dsgvo@' if zh else 'Blocks datenschutz@ / dsgvo@'}</text>

            <rect x="428" y="48" width="186" height="92" rx="10" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
            <text x="521" y="70" text-anchor="middle" font-size="11" font-weight="700" fill="#b45309">{'03 · 德语原生落款' if zh else '03 · GERMAN SIGN-OFF'}</text>
            <text x="521" y="92" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">Mit freundlichen Grüßen</text>
            <text x="521" y="112" text-anchor="middle" font-size="10.5" fill="#475569">{'原生德语退订 + 5 道门禁' if zh else 'Native DE opt-out + 5 gates'}</text>
            <text x="521" y="128" text-anchor="middle" font-size="10.5" fill="#475569">{'30 封/天 (+10/周) CET 窗口' if zh else '30/day (+10/wk) CET window'}</text>

            <rect x="632" y="48" width="188" height="92" rx="10" fill="#f1f5f9" stroke="#475569" stroke-width="1.5"/>
            <text x="726" y="70" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">{'04 · 本机 SQLite 留档' if zh else '04 · LOCAL SQLITE CRM'}</text>
            <text x="726" y="92" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">{'多轮跟进 + 回信自动熔断' if zh else 'IMAP Reply Auto-Stop'}</text>
            <text x="726" y="112" text-anchor="middle" font-size="10.5" fill="#475569">{'零云端上传 · Keychain 加密' if zh else 'Zero cloud · Keychain/DPAPI'}</text>
            <text x="726" y="128" text-anchor="middle" font-size="10.5" fill="#475569">{'5% 硬退信自动暂停保护' if zh else '5% hard-bounce auto-pause'}</text>

            <rect x="20" y="152" width="800" height="24" rx="6" fill="#ecfdf5" stroke="#10b981" stroke-width="1"/>
            <text x="420" y="168" text-anchor="middle" font-size="11" font-weight="600" fill="#065f46">{'实测依据：2026 匿名 1,263 家实测基准显示，启用本地 MX + SMTP 门禁后硬退信率降幅 6.1 倍（6.20% → 1.02%）' if zh else 'Verified Basis: 2026 anonymized 1,263-domain benchmark showed 6.1x hard-bounce reduction (6.20% to 1.02%) after local MX + SMTP gating'}</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1：DACH 德奥瑞市场本地优先开发流水线，结合 TLD 语种校准、欧盟法定 Impressum 核验与原生德语商务落款引擎。' if zh else 'Figure 1: DACH local-first distributor outreach pipeline combining TLD language calibration, statutory Impressum verification, and BuyerNova native German sign-off formatting.'}</figcaption>
        </figure>

        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'DACH 细分市场' if zh else 'DACH Market'}</th>
                <th>{'高频母语经销商词' if zh else 'Native Distributor Keywords'}</th>
                <th>{'法定商事公示依据' if zh else 'Statutory Imprint Basis'}</th>
                <th>{'TLD 语种校准' if zh else 'TLD Language Rule'}</th>
                <th>{'优先商务前缀' if zh else 'Target B2B Prefixes'}</th>
                <th>{'自动拦截前缀' if zh else 'Auto-Blocked Prefixes'}</th>
              </tr>
            </thead>
            <tbody>{dach_table_html}</tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="dach-workflow">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⚙️ {'4 项关键本地工程机制' if zh else 'FOUR DACH ENGINEERING MECHANISMS'}</div>
          <h2>{'为什么原生德语校准与发信门禁决定 DACH 转化率' if zh else 'Why Native German Calibration &amp; Pre-Send Gating Win in DACH'}</h2>
        </div>
        <div class="step-grid">
          <div class="step-card">
            <div class="step-num">01</div>
            <h3>{'TLD 与正文双层语种校准' if zh else 'Dual-Layer TLD &amp; Copy Calibration'}</h3>
            <p>{'传统工具常把瑞士 .ch 网站误判为英文或单一德语。BuyerNova 按国家后缀（.de / .at / .ch）结合页面正文自动识别德语与瑞士法语。这能避免语言错配导致的第一眼删除。' if zh else 'Generic databases misclassify Swiss .ch domains as English-only. BuyerNova maps .de and .at to German and calibrates .ch dynamically across de+fr from live page copy, preventing instant first-glance deletes.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">02</div>
            <h3>{'法定 Impressum 精准提取与法务隔离' if zh else 'Impressum Parsing with Legal Filtering'}</h3>
            <p>{'系统优先核查目标经销商的 /impressum 与 /kontakt 页面，记录法定实体名称与采购邮箱（einkauf@、vertrieb@）。同时严格跳过 datenschutz@、dsgvo@、recht@ 等隐私信箱与 kundenservice@ 售后信箱。' if zh else 'BuyerNova checks /impressum and /kontakt pages to log company identity and procurement addresses (einkauf@, vertrieb@) while blocking privacy/legal prefixes (datenschutz@, dsgvo@, recht@) and retail kundenservice@ desks.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">03</div>
            <h3>{'德语正式称呼、落款与退订本土化' if zh else 'Native German Sign-Off &amp; Opt-Out Engine'}</h3>
            <p>{'德国 B2B 采购高度看重商务礼仪。BuyerNova 自动匹配正式德语敬称（Sie 体系）、标准落款（Mit freundlichen Grüßen）与德语退订提示。绝不出现“正文德语、落款英文”的机翻破绽。' if zh else 'German procurement teams expect formal Sie etiquette. BuyerNova aligns formal greetings, standard closings (Mit freundlichen Grüßen), and localized German opt-out footers so your emails never mix German body text with an English sign-off.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">04</div>
            <h3>{'本机 5 道门禁与 CET 时区匀速投递' if zh else '5-Gate Verification &amp; CET Send Window'}</h3>
            <p>{'发信前在本机执行语法清洗、34 个一次性域拦截、DNS MX（含 <a href="https://datatracker.ietf.org/doc/html/rfc7505" target="_blank" rel="noopener">RFC 7505 空 MX</a>）与 SMTP RCPT 探针。通过后按 30 封/天（每周 +10、上限 150 封/天）在欧洲 08:30-17:30 投递。7 天硬退信超 5% 即自动暂停。' if zh else 'Every contact passes syntax checks, 34 disposable-domain filters, DNS MX (<a href="https://datatracker.ietf.org/doc/html/rfc7505" target="_blank" rel="noopener">RFC 7505 Null MX</a>), and SMTP RCPT probing locally. Approved emails send at 30/day (+10/week, max 150/day) with 18-30s spacing inside 08:30-17:30 CET/CEST hours and a 5% hard-bounce auto-pause.'}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="dach-fit">
      <div class="container">
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">{'适用团队' if zh else 'BEST FIT'}</span>
            <h3>{'✅ 适合本方案的出口团队' if zh else '✅ Who Should Use This DACH Workflow'}</h3>
            <ul class="check-list">
              <li>{'主攻德国、奥地利、瑞士区域批发商、专业渠道代理（Fachgroßhandel）与工业品进口商的制造工厂与出口商。' if zh else 'Export factories and B2B suppliers targeting regional wholesalers, Fachgroßhandel distributors, and importers across Germany, Austria, and Switzerland.'}</li>
              <li>{'希望直接从自有企业邮发信，并把所有德语客户档案与报价单保存在本机 SQLite 数据库的 1-5 人外贸团队。' if zh else '1-5 rep export teams sending from corporate mailboxes who require local SQLite CRM ownership and zero cloud contact uploads.'}</li>
              <li>{'注重合规边界、拒绝高并发盲发、希望以 30 封/天（每周 +10）稳健建立发件域名信誉的长期主义卖家。' if zh else 'Long-term exporters who enforce conservative 30/day (+10/week) pacing, <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">SPF</a>/<a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">DMARC</a> authentication, and explicit opt-out compliance.'}</li>
            </ul>
          </div>
          <div class="card">
            <span class="card-badge">{'边界说明' if zh else 'WHEN TO PICK ANOTHER TOOL'}</span>
            <h3>{'🧭 不适合本方案的场景' if zh else '🧭 When a Cloud Database Fits Better'}</h3>
            <ul class="check-list">
              <li>{'需要针对 DAX 大型上市企业做电话冷呼、依赖现成高管手机直拨号的团队（可参考 <a href="/zh/alternatives/apollo">Apollo 对比页</a>）。' if zh else 'Enterprise SDR teams cold-calling DAX corporations who need pre-built direct-dial mobile numbers (see our <a href="/alternatives/apollo">Apollo comparison</a>).'}</li>
              <li>{'仅做德语区 C 端跨境电商直售、不需要 B2B 批发渠道与本地报价 CRM 的卖家。' if zh else 'B2C retail sellers marketing directly to German consumers rather than wholesale distributors and importers.'}</li>
              <li>{'公司 IT 政策限制在办公电脑安装 macOS / Windows 桌面软件、必须纯浏览器云端协同的 20 人以上大团队。' if zh else '20+ seat organizations whose IT policy prohibits desktop software and requires browser-only Salesforce or HubSpot sync.'}</li>
            </ul>
          </div>
        </div>
        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.28);background:rgba(16,185,129,0.04)">
          <p style="margin:0 0 10px;font-size:14.5px">{'<strong>下一步建议：</strong>先用免费工具检查您的企业邮 DNS 与德语开发信草稿，再下载 BuyerNova 免费试搜 3 次真实 DACH 行业词。' if zh else '<strong>Recommended Next Step:</strong> Audit your corporate domain DNS and German draft copy with our free tools, then download BuyerNova for 3 free live DACH searches.'}</p>
          <p style="margin:0;font-size:13.5px;color:var(--muted)">{'关联方案与工具：' if zh else 'Related playbooks &amp; tools: '}<a href="{pfx}/solutions">{'外贸解决方案总览' if zh else 'Export Solutions Hub'}</a> · <a href="{pfx}/solutions/europe-b2b-importer-discovery">{'欧洲 6 国小语种进口商开发方案' if zh else 'Europe B2B Importer Discovery'}</a> · <a href="{pfx}/solutions/uk-us-wholesale-buyer-discovery">{'英美批发商与进口商开发方案' if zh else 'UK &amp; US Wholesale Buyer Discovery'}</a> · <a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'2026 开发信送达与回复实测基准（1,263 家）' if zh else '2026 Deliverability Benchmark (1,263 Domains)'}</a> · <a href="{pfx}/tools/domain-health-checker">{'免费 SPF/DKIM/DMARC 体检' if zh else 'Free Domain Health Checker'}</a> · <a href="{pfx}/tools/ramp-up-calculator">{'安全养号计算器' if zh else 'Safe Ramp-Up Calculator'}</a> · <a href="{pfx}/tools/send-time-window-planner">{'跨时区发信窗口计算器（CET 08:30-17:30）' if zh else 'Global Send-Time &amp; Timezone Planner (CET 08:30-17:30)'}</a> · <a href="{pfx}/pricing">{'查看一次性授权价格' if zh else 'Transparent Pricing'}</a></p>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="dach-faq">
      <div class="container prose" style="max-width:900px">
        <div class="section-head" style="margin-bottom:24px">
          <div class="eyebrow">❓ {'DACH 市场常见问题' if zh else 'DACH OUTREACH FAQ'}</div>
          <h2>{'关于德奥瑞经销商开发、Impressum 与发信合规的 4 个问题' if zh else 'Four Practical Questions on DACH Distributor Outreach &amp; Impressum'}</h2>
        </div>
        {dach_faq_html}
      </div>
    </section>"""

        dach_sol_graph = [
            software_schema,
            {
                "@type": "Article",
                "headline": "德语区 DACH 经销商开发与 Impressum 合规外联方案" if zh else "DACH B2B Distributor Discovery & Impressum-Compliant Outreach",
                "author": {"@type": "Person", "name": brand["founderName"], "url": f"{site_url}{pfx}/about"},
                "publisher": {"@id": f"{site_url}/#organization"},
                "datePublished": "2026-12-13T00:00:00+08:00",
                "dateModified": f"{LASTMOD_TOKEN}T00:00:00+08:00",
                "image": f"{site_url}/assets/og-cover.png",
                "mainEntityOfPage": dach_sol_url,
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "解决方案" if zh else "Solutions", "item": f"{site_url}{pfx}/solutions"},
                    {"@type": "ListItem", "position": 3, "name": "DACH 德语区经销商开发" if zh else "DACH B2B Distributor Outreach", "item": dach_sol_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in dach_faqs
                ],
            },
        ]

        write_page(
            "/solutions/dach-b2b-distributor-outreach",
            zh,
            (
                f"德语区 DACH 经销商开发与 Impressum 合规指南 | {bname}"
                if zh
                else f"DACH B2B Distributor Outreach & Impressum Guide | {bname}"
            ),
            (
                "面向德奥瑞 DACH 市场的 B2B 经销商开发方案：德语母语词检索、法定 Impressum 合规核验、TLD 语种校准与德语原生落款，引用 121 家德国域名 2.48% 实测基准。"
                if zh
                else "Discover DACH (Germany, Austria, Switzerland) B2B distributors via native German queries, statutory Impressum checks, TLD language calibration & local CRM."
            ),
            dach_sol_body,
            dach_sol_graph,
            active_nav="solutions",
        )

        # 3E. HIGH-INTENT SOLUTION PAGE: /solutions/uk-us-wholesale-buyer-discovery
        ukus_sol_url = f"{site_url}{pfx}/solutions/uk-us-wholesale-buyer-discovery"
        ukus_matrix_rows = (
            [
                ("英国 (.uk / .co.uk)", "wholesale distributor, trade account, UK stockist, importer", "UK PECR 企业订阅规则 + 发件主体与退订标识", "RFC 7208 SPF (<=10 次查询) + RFC 6376 DKIM + RFC 7489 DMARC", "buying@, trade@, purchasing@, wholesale@", "08:30-17:30 GMT / BST"),
                ("美国 (.com / .us)", "wholesale supplier, US importer, private label distributor", "US CAN-SPAM 商业披露、真实抬头与清晰退订入口", "Google / Yahoo 2024+ 认证基线 + RFC 7505 空 MX 过滤", "buyers@, procurement@, sales@, vendor@", "08:30-17:30 EST / CST / PST"),
            ]
            if zh
            else [
                ("United Kingdom (.uk / .co.uk)", "wholesale distributor, trade account, UK stockist, importer", "UK PECR corporate subscriber rules + sender ID & opt-out", "RFC 7208 SPF (<=10 lookups) + RFC 6376 DKIM + RFC 7489 DMARC", "buying@, trade@, purchasing@, wholesale@", "08:30-17:30 GMT / BST"),
                ("United States (.com / .us)", "wholesale supplier, US importer, private label distributor", "US CAN-SPAM physical identity & clear opt-out honoring", "Google / Yahoo auth alignment + RFC 7505 Null MX filtering", "buyers@, procurement@, sales@, vendor@", "08:30-17:30 EST / CST / PST"),
            ]
        )
        ukus_table_html = "".join(
            f"<tr><td><strong>{esc(r[0])}</strong></td><td><code>{esc(r[1])}</code></td><td>{esc(r[2])}</td><td>{esc(r[3])}</td><td><code>{esc(r[4])}</code></td><td>{esc(r[5])}</td></tr>"
            for r in ukus_matrix_rows
        )
        ukus_faqs = (
            [
                (
                    "为什么联系英国与美国批发商时，企业邮必须从 30 封/天起步每周 +10？",
                    "英国与美国企业广泛使用 Google Workspace 与 Microsoft 365 托管邮箱，其垃圾邮件过滤器对突增发信量和硬退信极其敏感。在我们 1,263 家买家的匿名实测基准（含 649 家 .com 与 125 家 .uk/.co.uk）中，未做本地核验时的硬退信率高达 6.20%，而启用本地 MX/SMTP 核验后降至 1.02%（SMTP 有效确认组 0.00%）。配以 30 封/天起、每周 +10（上限 150 封/天）与 5% 硬退信熔断，才能保住主域名信誉。",
                ),
                (
                    "RFC 7208、RFC 6376 与 RFC 7489 三项标准在英美发信中各自负责什么？",
                    "RFC 7208（SPF）声明授权发信服务器且限制单次验证最多 10 次 DNS 查询；RFC 6376（DKIM）为邮件头与正文提供加密签名防篡改；RFC 7489（DMARC）校验发件域名对齐并向管理员回传聚合报告。三者缺一不可，可用 BuyerNova 免费域名健康体检工具实时检查。",
                ),
                (
                    "发信前如何排查英美买家最反感的垃圾词和 AI 腔模板句？",
                    "英美采购经理每天收到大量套模板推销信。发信前建议先用免费的 1 秒开发信防垃圾箱与去 AI 味体检器检查正文篇幅、垃圾触发词、外链数量与低摩擦提问，确保首封信像真人同行沟通而非促销广告。",
                ),
                (
                    "BuyerNova 如何把英美真实的 B2B 批发商和纯零售网店区分开？",
                    "检索官网时，系统自动识别 /wholesale、/trade-account、/stockists 与 /distributors 等 B2B 商业页面信号，并跳过 orders@、returns@、support@、helpdesk@ 与 Zendesk 工单信箱，优先记录采购与贸易对接入口，找不到合适商务邮箱时宁可留空也不盲猜。",
                ),
            ]
            if zh
            else [
                (
                    "Why must UK and US B2B outreach start at 30 emails/day (+10/week)?",
                    "Most UK and US wholesalers host mail on Google Workspace or Microsoft 365, where sudden volume spikes or high 5xx bounce rates trigger immediate throttling. In our anonymized 1,263-domain benchmark (including 649 .com and 125 .uk/.co.uk domains), unverified sends bounced at 6.20%, while local MX/SMTP verification cut hard bounces 6.1x to 1.02% (0.00% on 248 SMTP-valid addresses). Pairing verification with a 30/day (+10/week, max 150/day) ramp and 5% hard-bounce pause protects domain health.",
                ),
                (
                    "How do RFC 7208, RFC 6376, and RFC 7489 work together for UK/US inbox placement?",
                    "RFC 7208 (SPF) authorizes sending servers within a strict 10-DNS-lookup limit, RFC 6376 (DKIM) cryptographically signs headers and body content, and RFC 7489 (DMARC) enforces domain alignment and reporting. Check all three in seconds with our Free Domain Email Health Checker before launching a ramp.",
                ),
                (
                    "How do I catch spam-trigger words and AI-slop phrasing before emailing US/UK buyers?",
                    "UK and US wholesale buyers delete hype-heavy templates immediately. Run drafts through our free 1-second Cold Email Spam-Risk & AI-Slop Checker to keep copy concise, strip promotional spam triggers and AI clichés, limit links, and end with a low-friction question.",
                ),
                (
                    "How does BuyerNova separate real UK/US wholesalers from consumer retail shops?",
                    "During public website research, BuyerNova prioritizes commercial B2B signals such as /wholesale, /trade-account, /stockists, and /distributors pages while skipping retail support desks (support@, orders@, returns@, helpdesk@). When no legitimate business contact is published, the field stays blank rather than guessing.",
                ),
            ]
        )
        ukus_faq_html = "".join(
            f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>'
            for q, a in ukus_faqs
        )
        ukus_sol_body = f"""
    <!-- kb:BN-F-0001 BN-F-0028 BN-F-0040 BN-F-0048 BN-F-0049 BN-F-0050 BN-F-0070 BN-F-0072 BN-F-0073 BN-F-0081 BN-F-0135 BN-F-0138 BN-F-0197 BN-F-0205 BN-F-0207 -->
    <section class="hero">
      <div class="container">
        <div class="eyebrow">🇬🇧🇺🇸 {'英美批发商与进口商专项方案 · 更新于 ' + LASTMOD_TOKEN + ' · 作者：Hugo He' if zh else 'UK &amp; US WHOLESALE PLAYBOOK · Updated ' + LASTMOD_TOKEN + ' · By Hugo He'}</div>
        <h1>{'英国与美国 B2B 批发商开发与企业邮安全养号工作流' if zh else 'UK &amp; US Wholesale Buyer Discovery &amp; Direct SMTP Ramp-Up'}</h1>
        <p class="hero-sub">{'英美 B2B 买家广泛使用 Google Workspace 与 Microsoft 365，未核验退信极易伤及主域名。在我们的 <a href="/zh/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">2026 匿名 1,263 家实测基准</a>（含 649 家 .com 与 125 家 .uk）中，本地 MX/SMTP 核验将硬退信率降幅达 <strong>6.1 倍</strong>（6.20% 降至 1.02%，SMTP 有效组 0.00%）。BuyerNova 以 <strong>30 封/天（每周 +10）</strong> 升温与 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">SPF</a>/<a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">DKIM</a>/<a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">DMARC</a> 认证保护发件信誉。' if zh else 'The UK (.uk / .co.uk) and US (.com / .us) are the most heavily filtered English B2B markets, dominated by Google Workspace and Microsoft 365 gateways. In our anonymized <a href="/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">2026 Benchmark (1,263 domains, including 649 .com and 125 .uk/.co.uk)</a>, local MX and SMTP verification cut hard bounces <strong>6.1x</strong> from 6.20% to 1.02% (0.00% on 248 SMTP-valid addresses). BuyerNova pairs trade-page buyer discovery with a <strong>30/day (+10/week)</strong> direct SMTP ramp, <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">SPF</a>/<a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">DKIM</a>/<a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">DMARC</a> alignment, and pre-send copy linting.'}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary btn-lg" href="{pfx}/download">{'⬇️ 免费下载桌面端（免码试搜 3 次）' if zh else '⬇️ Free Download (3 Sandbox Searches)'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/tools/ramp-up-calculator">{'📈 规划 6 周安全养号排期' if zh else '📈 Open 6-Week Ramp Calculator'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/tools/cold-email-deliverability-checker">{'🛡️ 1 秒开发信防垃圾箱体检' if zh else '🛡️ Run Spam &amp; AI-Slop Linter'}</a>
        </div>
      </div>
    </section>

    {trust_strip_html(zh)}

    <section class="section" id="ukus-ramp-visual">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">📈 {'6 周企业邮渐进升温与 5 道门禁模型' if zh else '6-WEEK DIRECT SMTP RAMP &amp; 5-GATE MODEL'}</div>
          <h2>{'保护英美市场发件域名：30 封/天起步（每周 +10）与 5% 硬退信熔断' if zh else 'Protecting UK &amp; US Sender Reputation: 30/Day (+10/Week) &amp; 5% Pause'}</h2>
          <p>{'严格对标 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">IETF RFC 7208 (SPF)</a>、<a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">RFC 6376 (DKIM)</a>、<a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489 (DMARC)</a> 与 <a href="https://support.google.com/a/answer/81126" target="_blank" rel="noopener">Google 邮件发件人指南</a>，拒绝共享 IP 盲目推送。' if zh else 'Built around <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">IETF RFC 7208 (SPF)</a>, <a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">RFC 6376 (DKIM)</a>, <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489 (DMARC)</a>, and <a href="https://support.google.com/a/answer/81126" target="_blank" rel="noopener">Google Email Sender Guidelines</a> without shared cloud pools.'}</p>
        </div>
        <figure id="ukus-smtp-ramp" style="margin:0 0 24px;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 840 210" width="840" height="210" style="display:block;width:100%;height:auto" role="img" aria-label="{'英美市场 6 周企业邮安全养号阶梯图：每周从 30 封/天递增至 80 封/天，上限 150 封/天，配 5% 硬退信熔断与发信前文案体检' if zh else 'UK and US 6-Week Direct SMTP Ramp-Up Schedule from 30/day to 80/day (150/day ceiling) with RFC 7208/6376/7489 and 5% hard-bounce auto-pause'}">
            <rect x="8" y="8" width="510" height="194" rx="12" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
            <text x="24" y="34" font-size="13" font-weight="700" fill="#0f172a">{'单企业邮 6 周保守爬坡节奏（30 封/天起，每周 +10）' if zh else 'Single Corporate Mailbox 6-Week Ramp (30/day Start, +10/week)'}</text>

            <rect x="34" y="132" width="56" height="44" rx="5" fill="#93c5fd"/>
            <text x="62" y="126" text-anchor="middle" font-size="11" font-weight="700" fill="#1d4ed8">30/d</text>
            <text x="62" y="191" text-anchor="middle" font-size="10.5" fill="#475569">W1</text>

            <rect x="110" y="118" width="56" height="58" rx="5" fill="#60a5fa"/>
            <text x="138" y="112" text-anchor="middle" font-size="11" font-weight="700" fill="#1d4ed8">40/d</text>
            <text x="138" y="191" text-anchor="middle" font-size="10.5" fill="#475569">W2</text>

            <rect x="186" y="104" width="56" height="72" rx="5" fill="#3b82f6"/>
            <text x="214" y="98" text-anchor="middle" font-size="11" font-weight="700" fill="#1d4ed8">50/d</text>
            <text x="214" y="191" text-anchor="middle" font-size="10.5" fill="#475569">W3</text>

            <rect x="262" y="90" width="56" height="86" rx="5" fill="#2563eb"/>
            <text x="290" y="84" text-anchor="middle" font-size="11" font-weight="700" fill="#1d4ed8">60/d</text>
            <text x="290" y="191" text-anchor="middle" font-size="10.5" fill="#475569">W4</text>

            <rect x="338" y="76" width="56" height="100" rx="5" fill="#0ea5e9"/>
            <text x="366" y="70" text-anchor="middle" font-size="11" font-weight="700" fill="#0369a1">70/d</text>
            <text x="366" y="191" text-anchor="middle" font-size="10.5" fill="#475569">W5</text>

            <rect x="414" y="62" width="56" height="114" rx="5" fill="#10b981"/>
            <text x="442" y="56" text-anchor="middle" font-size="11" font-weight="700" fill="#047857">80/d</text>
            <text x="442" y="191" text-anchor="middle" font-size="10.5" fill="#475569">W6+</text>

            <rect x="530" y="8" width="302" height="194" rx="12" fill="#f0fdf4" stroke="#10b981" stroke-width="1.2"/>
            <text x="548" y="34" font-size="13" font-weight="700" fill="#065f46">{'英美发信前 5 项硬性门禁' if zh else 'Five Mandatory Pre-Send Guardrails'}</text>
            <text x="548" y="64" font-size="11.5" fill="#0f172a">{'1. RFC 7208 SPF + 6376 DKIM + 7489 DMARC' if zh else '1. RFC 7208 SPF + 6376 DKIM + 7489 DMARC'}</text>
            <text x="548" y="90" font-size="11.5" fill="#0f172a">{'2. 本机 DNS MX + RFC 7505 空 MX 拦截' if zh else '2. Local MX + RFC 7505 Null MX filter'}</text>
            <text x="548" y="116" font-size="11.5" fill="#0f172a">{'3. 发信前垃圾词与 AI 腔文案体检（50-110 词）' if zh else '3. Pre-send spam &amp; AI-slop copy lint (50-110w)'}</text>
            <text x="548" y="142" font-size="11.5" fill="#0f172a">{'4. 18-30 秒自然间隔 + 单箱上限 150 封/天' if zh else '4. 18-30s pacing + 150/day hard ceiling'}</text>
            <text x="548" y="168" font-size="11.5" fill="#0f172a">{'5. 7 天硬退信率 >5% 自动暂停 + 回信停发' if zh else '5. Auto-pause at >5% 7-day hard bounces'}</text>
            <text x="548" y="191" font-size="10.5" font-weight="600" fill="#047857">{'实测：本地核验将硬退信率从 6.20% 降至 1.02%' if zh else 'Verified: 6.20% to 1.02% hard-bounce drop'}</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1：英美 B2B 批发商开发 6 周直接企业邮安全升温模型（单邮箱 30 封/天起步，每周 +10，配 RFC 7208/6376/7489 认证与 5% 硬退信自动熔断）。' if zh else 'Figure 1: Six-week direct corporate SMTP ramp-up schedule (30/day start, +10/week, 150/day ceiling) paired with RFC 7208/6376/7489 authentication and 5% hard-bounce auto-pause.'}</figcaption>
        </figure>

        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'目标市场' if zh else 'Target Market'}</th>
                <th>{'高频批发商 / 进口商商业词' if zh else 'Wholesale &amp; Importer Signals'}</th>
                <th>{'区域合规底线' if zh else 'Regional Compliance Baseline'}</th>
                <th>{'邮件认证标准' if zh else 'Email Auth Standards'}</th>
                <th>{'优先采购前缀' if zh else 'Preferred Buying Prefixes'}</th>
                <th>{'当地投递窗口' if zh else 'Local Send Window'}</th>
              </tr>
            </thead>
            <tbody>{ukus_table_html}</tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="ukus-workflow">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⚙️ {'英美批发商 4 步开发闭环' if zh else '4-STEP UK &amp; US WHOLESALE WORKFLOW'}</div>
          <h2>{'从筛选真实批发商到安全进箱的 4 步工程流程' if zh else 'Four Steps From Trade-Page Discovery to Primary Inbox'}</h2>
        </div>
        <div class="step-grid">
          <div class="step-card">
            <div class="step-num">01</div>
            <h3>{'识别真实批发与贸易账户页面' if zh else 'Filter Real Wholesale &amp; Trade Accounts'}</h3>
            <p>{'围绕 /wholesale、/trade-account、/stockists 与 /distributors 等商业页面定位英国与美国真实渠道买家，自动剔除 B2B 黄页目录、媒体测评榜单以及 orders@ / returns@ / support@ 等零售售后信箱。' if zh else 'Target public /wholesale, /trade-account, /stockists, and /distributors pages across UK and US domains while stripping aggregator directories and consumer desks (orders@, returns@, support@).'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">02</div>
            <h3>{'RFC 7208/6376/7489 与本地 MX/SMTP 双核验' if zh else 'RFC 7208/6376/7489 + Local MX/SMTP Check'}</h3>
            <p>{'先用免费工具确认发件域 SPF（不超 10 次查询）、DKIM 与 DMARC 全部就绪，再在 BuyerNova 本机执行语法清洗、34 个一次性域拦截、DNS MX 与 SMTP RCPT 探活，将机械退信拦在发件箱之前。' if zh else 'Validate sender SPF (<=10 lookups), DKIM, and DMARC first, then run local syntax checks, disposable-domain blocking, DNS MX, and SMTP RCPT probing inside BuyerNova to eliminate dead addresses before dispatch.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">03</div>
            <h3>{'发信前防垃圾箱与去 AI 味文案体检' if zh else 'Pre-Send Spam &amp; AI-Slop Copy Linting'}</h3>
            <p>{'英美买家对夸张促销词与 AI 模板句极度敏感。发送前通过 <a href="/zh/tools/cold-email-deliverability-checker">开发信送达率与垃圾词检测器</a> 精简正文篇幅、清除高风险促销词与冗余外链，以低摩擦提问结尾，提高人工阅读与回复概率。' if zh else 'UK and US buyers flag hype phrases immediately. Lint drafts with our <a href="/tools/cold-email-deliverability-checker">Cold Email Deliverability Checker</a> to keep copy concise, remove spam triggers and AI clichés, limit links, and close with one clear question.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">04</div>
            <h3>{'30 封/天保守爬坡 + IMAP 回信自动停发' if zh else '30/Day Safe Ramp + IMAP Auto-Stop'}</h3>
            <p>{'通过自有 Google Workspace、Microsoft 365 或腾讯企业邮直发，按 30 封/天起每周 +10 稳步爬坡，18-30 秒自然间隔投递。IMAP 检测到客户回信立即停发后续跟进，所有报价与跟进留存本机 SQLite。' if zh else 'Send directly via Google Workspace, Microsoft 365, or corporate SMTP at 30/day (+10/week) with 18-30s intervals. IMAP monitoring halts follow-ups immediately on reply while keeping quotes and history in local SQLite.'}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="ukus-fit">
      <div class="container">
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">{'适用团队' if zh else 'BEST FIT'}</span>
            <h3>{'✅ 适合本方案的英美出口团队' if zh else '✅ Who Should Use This UK &amp; US Workflow'}</h3>
            <ul class="check-list">
              <li>{'主攻英国独立批发商、品牌代理商与美国区域进口商、OEM/ODM 买家的制造工厂与外贸公司。' if zh else 'Export factories and suppliers targeting UK stockists, wholesale distributors, and US regional importers or private-label buyers.'}</li>
              <li>{'重视企业邮域名长期资产，拒绝共享 IP 批量外发、坚持 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">SPF</a>/<a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">DKIM</a>/<a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">DMARC</a> 认证与保守养号的 1-5 人团队。' if zh else '1-5 rep teams protecting corporate domain reputation with <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">SPF</a>/<a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">DKIM</a>/<a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">DMARC</a> alignment and conservative 30/day (+10/week) pacing.'}</li>
              <li>{'希望以一次性透明授权（专业年卡 ¥1,280 / $199，5 席团队版 ¥2,980 / $499）沉淀本机 SQLite 客户资产的团队。' if zh else 'Teams preferring one-time transparent licensing ($199/yr Pro, $499/yr 5-seat Team) with local SQLite ownership and CSV/Excel export.'}</li>
            </ul>
          </div>
          <div class="card">
            <span class="card-badge">{'边界说明' if zh else 'WHEN TO PICK ANOTHER TOOL'}</span>
            <h3>{'🧭 更适合其他工具的场景' if zh else '🧭 When Another Stack Fits Better'}</h3>
            <ul class="check-list">
              <li>{'以美国 SaaS 大企业电销为主、需要现成千万级 LinkedIn 个人手机号库与云端拨号器的团队（见 <a href="/zh/alternatives/apollo">Apollo 对比</a>）。' if zh else 'US enterprise SaaS sales teams relying on pre-built direct-dial phone databases and cloud power dialers (see <a href="/alternatives/apollo">Apollo comparison</a>).'}</li>
              <li>{'只需按月购买云端邮箱验证 API 点数、不需要桌面研究与本地外贸 CRM 的开发者团队（见 <a href="/zh/alternatives/hunter">Hunter 对比</a>）。' if zh else 'Engineering teams that only want a cloud REST API for domain lookup or email verification without a local CRM (see <a href="/alternatives/hunter">Hunter comparison</a>).'}</li>
              <li>{'寻求多域名大规模冷发池而非自有企业邮 1 对 1 顾问式开发的高并发营销机构。' if zh else 'High-volume lead-gen agencies operating dozens of burner domains rather than conservative 1-to-1 corporate outreach.'}</li>
            </ul>
          </div>
        </div>
        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.28);background:rgba(16,185,129,0.04)">
          <p style="margin:0 0 10px;font-size:14.5px">{'<strong>发信前实操入口：</strong>先用免费工具生成 6 周养号排期并检测文案风险，再下载 BuyerNova 免费试搜 3 次真实英美批发商。' if zh else '<strong>Start Safely Today:</strong> Generate your 6-week ramp schedule and lint your first draft with our free tools, then download BuyerNova for 3 free UK/US searches.'}</p>
          <p style="margin:0;font-size:13.5px;color:var(--muted)">{'关联方案与工具：' if zh else 'Related playbooks &amp; tools: '}<a href="{pfx}/solutions">{'外贸解决方案总览' if zh else 'Export Solutions Hub'}</a> · <a href="{pfx}/solutions/dach-b2b-distributor-outreach">{'德语区 DACH 经销商开发方案' if zh else 'DACH B2B Distributor Outreach'}</a> · <a href="{pfx}/solutions/export-factory-local-crm">{'外贸工厂本地化 CRM 方案' if zh else 'Export Factory Local-First CRM'}</a> · <a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'2026 开发信送达与回复实测基准（1,263 家）' if zh else '2026 Deliverability Benchmark (1,263 Domains)'}</a> · <a href="{pfx}/tools/ramp-up-calculator">{'6 周安全养号计算器' if zh else '6-Week Safe Ramp-Up Calculator'}</a> · <a href="{pfx}/tools/spf-dmarc-record-generator">{'SPF &amp; DMARC 记录生成器' if zh else 'SPF &amp; DMARC Generator'}</a> · <a href="{pfx}/pricing">{'查看一次性授权价格' if zh else 'Transparent Pricing'}</a></p>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="ukus-faq">
      <div class="container prose" style="max-width:900px">
        <div class="section-head" style="margin-bottom:24px">
          <div class="eyebrow">❓ {'英美市场常见问题' if zh else 'UK &amp; US WHOLESALE FAQ'}</div>
          <h2>{'关于英美批发商开发、RFC 认证与安全养号的 4 个问题' if zh else 'Four Practical Questions on UK &amp; US Wholesale Discovery &amp; SMTP Ramp'}</h2>
        </div>
        {ukus_faq_html}
      </div>
    </section>"""

        ukus_sol_graph = [
            software_schema,
            {
                "@type": "Article",
                "headline": "英国与美国 B2B 批发商开发与企业邮安全养号工作流" if zh else "UK & US Wholesale Buyer Discovery & Direct SMTP Ramp-Up",
                "author": {"@type": "Person", "name": brand["founderName"], "url": f"{site_url}{pfx}/about"},
                "publisher": {"@id": f"{site_url}/#organization"},
                "datePublished": "2026-12-13T00:00:00+08:00",
                "dateModified": f"{LASTMOD_TOKEN}T00:00:00+08:00",
                "image": f"{site_url}/assets/og-cover.png",
                "mainEntityOfPage": ukus_sol_url,
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "解决方案" if zh else "Solutions", "item": f"{site_url}{pfx}/solutions"},
                    {"@type": "ListItem", "position": 3, "name": "英美批发商与进口商开发" if zh else "UK & US Wholesale Buyer Discovery", "item": ukus_sol_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in ukus_faqs
                ],
            },
        ]

        write_page(
            "/solutions/uk-us-wholesale-buyer-discovery",
            zh,
            (
                f"英美批发商与进口商开发及企业邮安全养号方案 | {bname}"
                if zh
                else f"UK & US Wholesale Buyer Discovery & SMTP Ramp | {bname}"
            ),
            (
                "面向英国与美国批发商及进口商的 B2B 买家研究与直连企业邮养号方案：30 封/天起每周 +10 爬坡、RFC 7208/6376/7489 认证与发信前防垃圾箱文案体检。"
                if zh
                else "Find UK and US wholesale buyers and importers cleanly with direct corporate SMTP ramp-up (30/day, +10/week), RFC 7208/6376/7489 checks & pre-send linting."
            ),
            ukus_sol_body,
            ukus_sol_graph,
            active_nav="solutions",
        )

        # 3F. HIGH-INTENT SOLUTION PAGE: /solutions/middle-east-uae-saudi-b2b-buyer-discovery
        me_sol_url = f"{site_url}{pfx}/solutions/middle-east-uae-saudi-b2b-buyer-discovery"
        me_matrix_rows = (
            [
                ("阿联酋 (.ae)", "general trading, wholesale distributor, جملة, استيراد وتصدير", "procurement@, purchasing@, trading@, buyers@", "UTC+4 (GST) · 08:30-17:30 窗口", "企业邮建联 + 迪拜展会/WhatsApp 统一归档"),
                ("沙特阿拉伯 (.sa)", "Saudi importer, industrial distributor, مستورد, موزع معتمد", "sourcing@, procurement@, sales@, supply@", "UTC+3 (AST) · 08:30-17:30 窗口", "阿英双语研究 + EXW/CIF/DDP 版本化报价"),
                ("卡塔尔与科威特 (.qa / .kw)", "trading company, stockist, شركة تجارية, وكيل توزيع", "buying@, commercial@, trade@, info@", "UTC+3 (AST) · 08:30-17:30 窗口", "本地 MX/SMTP 核验 + 30 封/天保守升温"),
                ("阿曼与巴林 (.om / .bh)", "regional wholesaler, supply company, تجارة عامة", "purchasing@, wholesale@, projects@", "UTC+4 / UTC+3 · 08:30-17:30 窗口", "多语退订识别 + 本机 SQLite 客户防流失"),
            ]
            if zh
            else [
                ("UAE (.ae)", "general trading, wholesale distributor, جملة, استيراد وتصدير", "procurement@, purchasing@, trading@, buyers@", "UTC+4 (GST) / 08:30-17:30 window", "Direct email + Dubai fair & WhatsApp archive"),
                ("Saudi Arabia (.sa)", "Saudi importer, industrial distributor, مستورد, موزع معتمد", "sourcing@, procurement@, sales@, supply@", "UTC+3 (AST) / 08:30-17:30 window", "Arabic+English search + EXW/CIF/DDP quotes"),
                ("Qatar & Kuwait (.qa / .kw)", "trading company, stockist, شركة تجارية, وكيل توزيع", "buying@, commercial@, trade@, info@", "UTC+3 (AST) / 08:30-17:30 window", "Local MX/SMTP check + 30/day safe ramp"),
                ("Oman & Bahrain (.om / .bh)", "regional wholesaler, supply company, تجارة عامة", "purchasing@, wholesale@, projects@", "UTC+4 / UTC+3 / 08:30-17:30 window", "Opt-out detection + local SQLite CRM vault"),
            ]
        )
        me_table_html = "".join(
            f"<tr><td><strong>{esc(r[0])}</strong></td><td><code>{esc(r[1])}</code></td><td><code>{esc(r[2])}</code></td><td>{esc(r[3])}</td><td>{esc(r[4])}</td></tr>"
            for r in me_matrix_rows
        )
        me_faqs = (
            [
                (
                    "为什么中东阿联酋与沙特 B2B 进口商开发需要阿拉伯语和英文双轨检索？",
                    "海湾地区许多贸易公司与区域分销商同时运营英文官网与阿拉伯语商事页。BuyerNova 内置含阿拉伯语（ar）在内的 24 种检索语种，支持英文+母语双轨与纯母语模式。系统自动识别 /wholesale、/about 与 /contact 公开商务页，减少仅搜英文词遗漏本土贸易商的风险。",
                ),
                (
                    "开发迪拜或利雅得买家后，如何把企业邮开发信与 WhatsApp 沟通合在一个档案里？",
                    "中东买家收到首封企业邮或展会会面后，常转到 WhatsApp 询价。BuyerNova 每 10 分钟通过 IMAP 同步企业邮往来。同时支持导入 iOS 与 Android 官方导出的 WhatsApp .txt/.zip 聊天记录，并按邮箱、电话、WhatsApp 号与域名在本机 SQLite WAL 数据库自动去重。",
                ),
                (
                    "给中东进口商发开发信，如何避免企业邮域名因退信被限流？",
                    "发信前系统先校验发件域名的 SPF（RFC 7208）、DKIM（RFC 6376）与 DMARC（RFC 7489）。随后在本机完成语法清洗、34 个一次性域拦截、DNS MX（含 RFC 7505 空 MX）与不触发 DATA 的 SMTP RCPT 探活。在 1,263 家海外买家的匿名实测中，本地核验将硬退信率从 6.20% 降至 1.02%（6.1 倍降幅）。配合 30 封/天起步、每周 +10 与 5% 硬退信熔断，可稳妥保护主域名。",
                ),
                (
                    "中东客户经常同时要 EXW、CIF 和 DDP 报价，本地 CRM 如何管理？",
                    "BuyerNova 内置集装箱方数（CBM）与空运计费重计算器。同一客户档案下可生成版本化报价单与形式发票（PI）。已发出报价自动锁定，调价生成 R1/R2 新版本并保留 HTML 原件于本机只读档案库，防止多轮改价出错。",
                ),
            ]
            if zh
            else [
                (
                    "Why does Middle East UAE and Saudi B2B importer research need Arabic and English dual-track search?",
                    "Many Gulf trading houses and regional wholesalers publish English trade pages alongside Arabic commercial pages. BuyerNova supports 24 search languages including Arabic (ar) with smart dual-track (English plus native) and native-only modes. It reviews public /about, /contact, and /wholesale pages so export teams do not miss regional importers hidden behind English-only queries.",
                ),
                (
                    "How do I unify corporate email threads and WhatsApp chats for Dubai or Riyadh buyers?",
                    "Gulf buyers often reply on WhatsApp after an email introduction or Dubai trade-show meeting. BuyerNova syncs bound IMAP corporate mailboxes every 10 minutes and imports official iOS and Android WhatsApp Export chat .txt/.zip archives into the same local SQLite WAL record, deduplicating by email, phone, WhatsApp, and domain.",
                ),
                (
                    "How does BuyerNova protect our corporate domain when emailing UAE and Saudi importers?",
                    "Before batch outreach starts, BuyerNova enforces sender SPF (RFC 7208) and DMARC (RFC 7489) checks, filters 34 disposable domains, rejects RFC 7505 Null MX domains, and runs local SMTP RCPT probes without issuing DATA. Across our anonymized 1,263-domain benchmark, local verification cut hard bounces 6.1x from 6.20% to 1.02% (0.00% on 248 SMTP-valid addresses). Default pacing starts at 30/day (+10/week, 150/day cap) with automatic 5% hard-bounce pause.",
                ),
                (
                    "Can the local CRM track EXW, CIF, and DDP quote revisions for Gulf importers?",
                    "Yes. BuyerNova includes a built-in CBM and air chargeable-weight calculator inside the quote workflow. Sent quotations lock automatically and archive as HTML originals in the local SHA-256 vault, so price revisions create tracked R1/R2 versions without overwriting earlier commitments.",
                ),
            ]
        )
        me_faq_html = "".join(
            f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>'
            for q, a in me_faqs
        )
        me_sol_body = f"""
    <!-- kb:BN-F-0001 BN-F-0014 BN-F-0017 BN-F-0019 BN-F-0021 BN-F-0028 BN-F-0030 BN-F-0032 BN-F-0040 BN-F-0041 BN-F-0042 BN-F-0048 BN-F-0055 BN-F-0065 BN-F-0066 BN-F-0067 BN-F-0070 BN-F-0071 BN-F-0072 BN-F-0073 BN-F-0076 BN-F-0123 BN-F-0131 BN-F-0133 BN-F-0138 BN-F-0140 BN-F-0141 BN-F-0143 BN-F-0148 BN-F-0149 BN-F-0153 BN-F-0179 BN-F-0182 BN-F-0197 BN-F-0205 BN-F-0206 -->
    <section class="hero">
      <div class="container">
        <div class="eyebrow">🇦🇪🇸🇦 {'中东阿联酋与沙特进口商方案 · 更新于 ' + LASTMOD_TOKEN + ' · 作者：Hugo He' if zh else 'MIDDLE EAST (UAE &amp; SAUDI) PLAYBOOK · Updated ' + LASTMOD_TOKEN + ' · By Hugo He'}</div>
        <h1>{'中东阿联酋与沙特 B2B 进口商开发方案：阿英双轨与本地 CRM' if zh else 'Middle East (UAE &amp; Saudi) B2B Importer Research &amp; Local CRM'}</h1>
        <p class="hero-sub">{'这套中东阿联酋与沙特 B2B 进口商开发方案，面向出口工厂与海湾贸易团队。它打通阿拉伯语（ar）与英文双轨检索、发信前本地 MX/SMTP 核验，以及企业邮与 WhatsApp 统一跟进。BuyerNova 支持 24 种检索语种、30 封/天（每周 +10）保守升温与 5% 硬退信熔断。所有邮件往来、官方 WhatsApp 导出记录与版本化报价均保存在本机 <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener">SQLite WAL</a> 档案库。' if zh else 'Effective Middle East UAE Saudi B2B importer research combines bilingual Arabic (ar) and English company discovery with local MX/SMTP verification and unified email-to-WhatsApp follow-up. BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM supporting 24 search languages (including Arabic), <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a>/<a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a> domain gates, 30/day (+10/week) direct SMTP pacing, 5% hard-bounce auto-pause, and local <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener">SQLite WAL</a> CRM storage.'}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary btn-lg" href="{pfx}/download">{'⬇️ 免费下载桌面端（免码试搜 3 次）' if zh else '⬇️ Free Download (3 Sandbox Searches)'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/tools/domain-health-checker">{'🔍 发信前免费检测 SPF/DKIM/DMARC' if zh else '🔍 Check Domain SPF/DKIM/DMARC'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/pricing">{'💳 查看一次性透明年卡价格' if zh else '💳 View Flat Annual Pricing'}</a>
        </div>
      </div>
    </section>

    {trust_strip_html(zh)}

    <section class="section" id="me-market-matrix">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🌍 {'海湾六国（GCC）阿英双语开发矩阵' if zh else 'GCC BILINGUAL DISCOVERY &amp; OUTREACH MATRIX'}</div>
          <h2>{'阿联酋、沙特及海湾主要市场 B2B 进口商开发参数表' if zh else 'UAE, Saudi Arabia &amp; GCC B2B Importer Research Matrix'}</h2>
          <p>{'结合 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208 (SPF)</a>、<a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">RFC 6376 (DKIM)</a>、<a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489 (DMARC)</a> 与 <a href="https://datatracker.ietf.org/doc/html/rfc7505" target="_blank" rel="noopener">RFC 7505 (Null MX)</a> 标准，按国家域名、采购前缀与时区窗口组织开发节奏。' if zh else 'Structured around <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208 (SPF)</a>, <a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">RFC 6376 (DKIM)</a>, <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489 (DMARC)</a>, and <a href="https://datatracker.ietf.org/doc/html/rfc7505" target="_blank" rel="noopener">RFC 7505 (Null MX)</a> standards across Gulf ccTLDs and time zones.'}</p>
        </div>

        <figure id="me-workflow-diagram" style="margin:0 0 24px;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 840 175" width="840" height="175" style="display:block;width:100%;height:auto" role="img" aria-label="{'中东阿联酋与沙特 B2B 进口商开发闭环图：阿英双轨检索、本地 MX/SMTP 核验、30 封/天直连企业邮与本机 SQLite 邮件加 WhatsApp 统一归档' if zh else 'Middle East UAE and Saudi B2B importer workflow: Arabic plus English dual-track search, local MX/SMTP verification, 30/day direct SMTP ramp, and local SQLite email plus WhatsApp CRM'}">
            <rect x="10" y="18" width="190" height="138" rx="12" fill="#eff6ff" stroke="#2563eb" stroke-width="1.4"/>
            <text x="105" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'1. 阿英双轨研究' if zh else '1. Arabic + EN Search'}</text>
            <text x="105" y="72" text-anchor="middle" font-size="11" fill="#334155">{'24 语种含阿拉伯语 (ar)' if zh else '24 languages incl. Arabic'}</text>
            <text x="105" y="94" text-anchor="middle" font-size="11" fill="#334155">{'识别 .ae / .sa 贸易商官网' if zh else 'Filter .ae / .sa importers'}</text>
            <text x="105" y="116" text-anchor="middle" font-size="11" fill="#1d4ed8">{'/wholesale &amp; /contact 信号' if zh else '/wholesale &amp; /contact pages'}</text>

            <rect x="220" y="18" width="190" height="138" rx="12" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.4"/>
            <text x="315" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'2. 本机 MX/SMTP 核验' if zh else '2. Local MX/SMTP Gate'}</text>
            <text x="315" y="72" text-anchor="middle" font-size="11" fill="#334155">{'34 一次性域 + RFC 7505' if zh else '34 disposable + Null MX'}</text>
            <text x="315" y="94" text-anchor="middle" font-size="11" fill="#334155">{'SMTP RCPT 探活不发 DATA' if zh else 'RCPT probe without DATA'}</text>
            <text x="315" y="116" text-anchor="middle" font-size="11" fill="#047857">{'实测硬退信 6.20% → 1.02%' if zh else '6.20% to 1.02% bounce drop'}</text>

            <rect x="430" y="18" width="190" height="138" rx="12" fill="#fffbeb" stroke="#d97706" stroke-width="1.4"/>
            <text x="525" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'3. 企业邮直发与护域' if zh else '3. Safe Corporate SMTP'}</text>
            <text x="525" y="72" text-anchor="middle" font-size="11" fill="#334155">{'30 封/天起 · 每周 +10' if zh else '30/day start · +10/week'}</text>
            <text x="525" y="94" text-anchor="middle" font-size="11" fill="#334155">{'18-30 秒间隔 · 5% 熔断' if zh else '18-30s gap · 5% auto-pause'}</text>
            <text x="525" y="116" text-anchor="middle" font-size="11" fill="#b45309">{'可选 08:30-17:30 当地窗口' if zh else 'Opt-in 08:30-17:30 window'}</text>

            <rect x="640" y="18" width="190" height="138" rx="12" fill="#f8fafc" stroke="#475569" stroke-width="1.4"/>
            <text x="735" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'4. 本地 SQLite CRM' if zh else '4. Local SQLite CRM'}</text>
            <text x="735" y="72" text-anchor="middle" font-size="11" fill="#334155">{'IMAP 10 分钟同步回信' if zh else '10-min IMAP reply sync'}</text>
            <text x="735" y="94" text-anchor="middle" font-size="11" fill="#334155">{'导入官方 WhatsApp 聊天' if zh else 'WhatsApp Export chat sync'}</text>
            <text x="735" y="116" text-anchor="middle" font-size="11" fill="#334155">{'CBM 算价 + 锁定报价版本' if zh else 'CBM math + locked quotes'}</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1：中东（阿联酋 / 沙特）B2B 进口商本地优先开发闭环，覆盖阿英双轨研究、本地 MX/SMTP 校验、30 封/天安全升温与本机 SQLite 邮件加 WhatsApp 归档。' if zh else 'Figure 1: Local-first Middle East (UAE and Saudi Arabia) B2B importer workflow from Arabic/English discovery and local MX/SMTP checks to 30/day direct SMTP outreach and SQLite email + WhatsApp CRM.'}</figcaption>
        </figure>

        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'目标市场' if zh else 'Target Market'}</th>
                <th>{'阿英双轨检索商业词' if zh else 'Arabic + English Query Signals'}</th>
                <th>{'优先采购前缀' if zh else 'Preferred Buying Prefixes'}</th>
                <th>{'时区与工作窗口' if zh else 'Time Zone &amp; Window'}</th>
                <th>{'推荐跟进与建档方式' if zh else 'CRM &amp; Follow-Up Fit'}</th>
              </tr>
            </thead>
            <tbody>{me_table_html}</tbody>
          </table>
        </div>
        <p style="margin:10px 0 0;font-size:12.5px;color:var(--muted)">{'数据与规则来源：BuyerNova 24 语种检索引擎、66 国时区映射、本地 MX/SMTP 校验模块及匿名 1,263 家外贸发信实测基准。' if zh else 'Source: BuyerNova 24-language research module, 66-country timezone table, local MX/SMTP verifier, and anonymized 1,263-domain export outreach benchmark.'}</p>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="me-workflow">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⚙️ {'中东 B2B 进口商 4 步落地工作流' if zh else '4-STEP MIDDLE EAST IMPORTER WORKFLOW'}</div>
          <h2>{'从阿联酋/沙特双语搜客到报价锁版的 4 步实操' if zh else 'Four Practical Steps From Gulf Discovery to Versioned Quotes'}</h2>
        </div>
        <div class="step-grid">
          <div class="step-card">
            <div class="step-num">01</div>
            <h3>{'阿英双轨定位真实贸易商与代理商' if zh else 'Run Arabic + English Dual-Track Discovery'}</h3>
            <p>{'启用 BuyerNova 双轨模式，同步检索英文贸易词与阿拉伯语商业词。系统读取公开官网 /about、/contact 与 /wholesale 页面，并自动跳过数据中介与客服工单信箱。' if zh else 'Run BuyerNova in dual-track mode across English trading terms and Arabic commercial keywords. Review public /about, /contact, and /wholesale pages while filtering data brokers and retail helpdesks.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">02</div>
            <h3>{'发信前完成 DNS 认证与本地 MX/SMTP 核验' if zh else 'Pass DNS Auth &amp; Local MX/SMTP Pre-Check'}</h3>
            <p>{'发信前先确认自有企业邮已配置 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">SPF</a> 与 <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">DMARC</a>。随后由本机执行 DNS MX（过滤 <a href="https://datatracker.ietf.org/doc/html/rfc7505" target="_blank" rel="noopener">RFC 7505</a> 空 MX）与 SMTP RCPT 探活，提前排除死信箱。' if zh else 'Verify <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">SPF</a> and <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">DMARC</a> on your corporate domain, then run local MX, <a href="https://datatracker.ietf.org/doc/html/rfc7505" target="_blank" rel="noopener">RFC 7505</a> Null MX, and SMTP RCPT verification before sending.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">03</div>
            <h3>{'30 封/天保守爬坡与迪拜展会精准跟进' if zh else 'Pace at 30/Day (+10/Week) &amp; Follow Up Cleanly'}</h3>
            <p>{'自有企业邮按 30 封/天起步，每周 +10（上限 150 封/天），间隔 18-30 秒发送。7 天硬退信超 5% 自动暂停。迪拜或利雅得展会后跟进时，直接写明会面同事与客户看中的款型。' if zh else 'Start direct corporate SMTP sending at 30/day (+10/week, 150/day cap) with 18-30s gaps and 5% hard-bounce pause. For Dubai trade-show follow-ups, reference the colleague met and specific product style asked for.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">04</div>
            <h3>{'企业邮 + WhatsApp + EXW/DDP 报价本地归档' if zh else 'Unify Email, WhatsApp &amp; EXW/DDP Quotes Locally'}</h3>
            <p>{'IMAP 每 10 分钟同步买家回信并自动停发后续跟进，同时导入官方 WhatsApp 导出聊天记录至本机 SQLite 档案库。报价内置 CBM 与空运计费重算价，发出即锁版留痕。' if zh else 'IMAP syncs replies every 10 minutes and stops sequences automatically, while official WhatsApp Export chats merge into the same SQLite profile. Built-in CBM math and locked quote versions keep EXW/DDP revisions clean.'}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="me-fit">
      <div class="container">
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">{'适用团队' if zh else 'BEST FIT'}</span>
            <h3>{'✅ 适合本方案的中东出口团队' if zh else '✅ Who Should Use This Middle East Workflow'}</h3>
            <ul class="check-list">
              <li>{'开发阿联酋迪拜转口贸易商、沙特利雅得与吉达区域进口商及海湾六国工程/批发买家的制造工厂与外贸团队。' if zh else 'Manufacturers and export teams targeting UAE re-export trading houses, Saudi regional importers, and GCC wholesale distributors.'}</li>
              <li>{'需要把企业邮开发信、展会名片与 WhatsApp 询价统一沉淀在本机 SQLite 硬盘，防止业务员离职带走客户资产的 1-5 人团队。' if zh else '1-5 rep export teams unifying corporate email, trade-show follow-ups, and WhatsApp chats inside local SQLite files with daily backup.'}</li>
              <li>{'希望避开云端按席位月付续费、用一次性透明年卡（专业版 $199 / ¥1,280，5 席团队版 $499 / ¥2,980）长期运营的出口商。' if zh else 'Exporters replacing recurring cloud per-seat subscriptions with flat annual licensing ($199/yr Pro or $499/yr 5-Seat Team).'}</li>
            </ul>
          </div>
          <div class="card">
            <span class="card-badge">{'边界说明' if zh else 'WHEN TO PICK ANOTHER TOOL'}</span>
            <h3>{'🧭 更适合其他工具的场景' if zh else '🧭 When Another Stack Fits Better'}</h3>
            <ul class="check-list">
              <li>{'只做北美 SaaS 电话销售、依赖现成云端个人手机直拨库的团队（见 <a href="/zh/alternatives/zoominfo">ZoomInfo 对比</a> 与 <a href="/zh/alternatives/apollo">Apollo 对比</a>）。' if zh else 'US enterprise SaaS SDR teams needing pre-built mobile direct-dial databases (see <a href="/alternatives/zoominfo">ZoomInfo</a> and <a href="/alternatives/apollo">Apollo</a> comparisons).'}</li>
              <li>{'需要跨国大团队在浏览器里实时多人同时编辑同一条商机的纯云端 CRM 组织（见 <a href="/zh/alternatives">竞品对比枢纽</a>）。' if zh else 'Large distributed teams requiring real-time browser collaboration across dozens of reps (see our <a href="/alternatives">Alternatives Hub</a>).'}</li>
              <li>{'只关注欧洲德法西意荷波小语种与法定 Impressum 核验的团队，可直接查看 <a href="/zh/solutions/europe-b2b-importer-discovery">欧洲小语种开发方案</a>。' if zh else 'Teams focused strictly on European statutory Impressum compliance can jump directly to our <a href="/solutions/europe-b2b-importer-discovery">Europe Importer Discovery Playbook</a>.'}</li>
            </ul>
          </div>
        </div>
        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.28);background:rgba(16,185,129,0.04)">
          <p style="margin:0 0 10px;font-size:14.5px">{'<strong>立即开始中东买家研究：</strong>先免费检测企业邮 DNS 健康度与规划 6 周养号排期，再下载 BuyerNova 免激活码试搜 3 次真实阿联酋/沙特进口商。' if zh else '<strong>Start Your Gulf Research Safely:</strong> Check your sending domain DNS and 6-week ramp plan with our free tools, then download BuyerNova for 3 free sandbox searches.'}</p>
          <p style="margin:0;font-size:13.5px;color:var(--muted)">{'关联方案、对比与免费工具：' if zh else 'Related hubs &amp; free tools: '}<a href="{pfx}/solutions">{'外贸解决方案总览' if zh else 'Export Solutions Hub'}</a> · <a href="{pfx}/solutions/europe-b2b-importer-discovery">{'欧洲小语种进口商开发方案' if zh else 'Europe Importer Discovery'}</a> · <a href="{pfx}/solutions/export-factory-local-crm">{'外贸工厂本地化 CRM 方案' if zh else 'Export Factory Local CRM'}</a> · <a href="{pfx}/alternatives">{'竞品替代对比枢纽' if zh else 'Alternatives Hub'}</a> · <a href="{pfx}/tools">{'免费外贸邮箱合规工具箱' if zh else 'Free Deliverability Tools'}</a> · <a href="{pfx}/tools/ramp-up-calculator">{'安全养号计算器' if zh else 'Safe Ramp-Up Calculator'}</a> · <a href="{pfx}/tools/send-time-window-planner">{'跨时区发信窗口计算器（UAE/沙特 UTC+4）' if zh else 'Global Send-Time &amp; Timezone Planner (UAE/Saudi UTC+4)'}</a> · <a href="{pfx}/security">{'本地安全架构' if zh else 'Security Architecture'}</a> · <a href="{pfx}/pricing">{'查看一次性年卡价格' if zh else 'Flat Annual Pricing'}</a></p>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="me-faq">
      <div class="container prose" style="max-width:900px">
        <div class="section-head" style="margin-bottom:24px">
          <div class="eyebrow">❓ {'中东进口商开发常见问题' if zh else 'MIDDLE EAST IMPORTER FAQ'}</div>
          <h2>{'关于阿联酋与沙特 B2B 买家开发、WhatsApp 建档与护域的 4 个问题' if zh else 'Four Practical Questions on UAE &amp; Saudi B2B Importer Research'}</h2>
        </div>
        {me_faq_html}
      </div>
    </section>"""

        me_sol_graph = [
            software_schema,
            {
                "@type": "Article",
                "headline": "中东（阿联酋 / 沙特）B2B 进口商开发与本地优先外贸 CRM 方案" if zh else "Middle East (UAE & Saudi) B2B Importer Research & Local CRM",
                "author": {"@type": "Person", "name": brand["founderName"], "url": f"{site_url}{pfx}/about"},
                "publisher": {"@id": f"{site_url}/#organization"},
                "datePublished": "2026-12-14T00:00:00+08:00",
                "dateModified": f"{LASTMOD_TOKEN}T00:00:00+08:00",
                "image": f"{site_url}/assets/og-cover.png",
                "mainEntityOfPage": me_sol_url,
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "解决方案" if zh else "Solutions", "item": f"{site_url}{pfx}/solutions"},
                    {"@type": "ListItem", "position": 3, "name": "中东阿联酋与沙特进口商开发" if zh else "Middle East UAE & Saudi Importer Research", "item": me_sol_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in me_faqs
                ],
            },
        ]

        write_page(
            "/solutions/middle-east-uae-saudi-b2b-buyer-discovery",
            zh,
            (
                f"中东阿联酋与沙特 B2B 进口商开发方案 | {bname}"
                if zh
                else f"Middle East UAE Saudi B2B Importer Research | {bname}"
            ),
            (
                "面向阿联酋（.ae）、沙特（.sa）及海湾六国 B2B 进口商的阿英双语开发方案：本机 MX/SMTP 核验、30 封/天安全升温、5% 熔断与邮件加 WhatsApp 本地 SQLite CRM。"
                if zh
                else "Middle East UAE and Saudi B2B importer research with Arabic + English dual-track discovery, local MX/SMTP checks, 30/day ramp, and SQLite email + WhatsApp CRM."
            ),
            me_sol_body,
            me_sol_graph,
            active_nav="solutions",
        )

        # 3G. HIGH-INTENT SOLUTION PAGE: /solutions/japan-korea-b2b-importer-research
        jk_sol_url = f"{site_url}{pfx}/solutions/japan-korea-b2b-importer-research"
        jk_matrix_rows = (
            [
                ("日本专门商社 (.co.jp)", "専門商社, 輸入販売, 卸売, 貿易会社", "trade@, purchase@, eigyo@, info@", "UTC+9 (JST) · 08:30-17:30 窗口", "双轨母语研究 + 规格书与 R1/R2 锁版报价"),
                ("日本区域批发与品牌代理 (.jp)", "代理店, 問屋, 法人向け, OEM 仕入れ", "wholesale@, sales@, biz@, contact@", "UTC+9 (JST) · 08:30-17:30 窗口", "过滤零售客服箱 + 10 分钟 IMAP 同步跟进"),
                ("韩国综合与专业进口商 (.co.kr)", "수입업체, 무역회사, 총판, 유통업체", "overseas@, import@, purchase@, trade@", "UTC+9 (KST) · 08:30-17:30 窗口", "本地 MX/SMTP 预检 + 30 封/天安全升温"),
                ("韩国品牌 OEM 与企业直采 (.kr)", "도매, 기업납품, B2B 문의, OEM 제조", "sourcing@, b2b@, sales@, buyer@", "UTC+9 (KST) · 08:30-17:30 窗口", "CBM 算价 + 本机 SQLite 客户资产留档"),
            ]
            if zh
            else [
                ("Japan Specialized Trading Houses (.co.jp)", "専門商社, 輸入販売, 卸売, 貿易会社", "trade@, purchase@, eigyo@, info@", "UTC+9 (JST) / 08:30-17:30 window", "Dual-track ja+en search + locked R1/R2 quotes"),
                ("Japan Regional Wholesalers (.jp)", "代理店, 問屋, 法人向け, OEM 仕入れ", "wholesale@, sales@, biz@, contact@", "UTC+9 (JST) / 08:30-17:30 window", "Support-desk filter + 10-min IMAP reply sync"),
                ("South Korea Trading Companies (.co.kr)", "수입업체, 무역회사, 총판, 유통업체", "overseas@, import@, purchase@, trade@", "UTC+9 (KST) / 08:30-17:30 window", "Local MX/SMTP check + 30/day safe ramp"),
                ("South Korea OEM & B2B Distributors (.kr)", "도매, 기업납품, B2B 문의, OEM 제조", "sourcing@, b2b@, sales@, buyer@", "UTC+9 (KST) / 08:30-17:30 window", "CBM quote math + local SQLite CRM vault"),
            ]
        )
        jk_table_html = "".join(
            f"<tr><td><strong>{esc(r[0])}</strong></td><td><code>{esc(r[1])}</code></td><td><code>{esc(r[2])}</code></td><td>{esc(r[3])}</td><td>{esc(r[4])}</td></tr>"
            for r in jk_matrix_rows
        )
        jk_faqs = (
            [
                (
                    "为什么开发日本与韩国 B2B 贸易商不能只用英文关键词？",
                    "日本大量专门商社（.co.jp）与韩国区域进口总代（.co.kr）只在官网使用日语或韩语发布公司概要与法人咨询入口。BuyerNova 原生支持含日语（ja）与韩语（ko）在内的 24 种检索语种。系统可一键切换英文+母语双轨或纯母语模式，定位公开商务页面并跳过零售售后信箱。",
                ),
                (
                    "给日本和韩国企业邮发开发信，如何匹配 JST/KST 工作时间并防止退信？",
                    "日本与韩国同属 UTC+9 时区。开启收件人当地时间窗口后，批量邮件仅在工作日 08:30-17:30（附 0-50 分钟随机偏移）发出。发信前先校验 SPF（RFC 7208）与 DMARC（RFC 7489）。随后在本机执行 DNS MX、RFC 7505 空 MX 与不触发 DATA 的 SMTP RCPT 核验。默认 30 封/天起步（每周 +10），7 天硬退信超 5% 自动暂停。",
                ),
                (
                    "日韩买家对样品确认与多轮改价非常严谨，本地 SQLite CRM 如何避免出错？",
                    "BuyerNova 把客户档案、往来邮件与报价单保存在本机 SQLite WAL 数据库中，并每天自动执行本地与 iCloud 备份（保留 30 份日备与 12 份月备）。报价单发出即自动锁定并以 HTML 原件存入 SHA-256 只读档案库；调价时生成 R1/R2 新版本，避免发错旧版单价或混淆不同款型的交期承诺。",
                ),
                (
                    "没有现成日语或韩语词库的新品类，BuyerNova 能用自有密钥扩展检索吗？",
                    "可以。除内置 13 类常见出口产品母语词库外，系统按本地缓存、自有 AI 密钥（OpenAI / DeepSeek / Gemini）与 MyMemory 免费翻译 API 的顺序补齐日韩商业词。您也可填入自有 Serper.dev 密钥（提供 2,500 次免费 Google 额度）。所有密钥均经 macOS Keychain 或 Windows DPAPI 本机加密保存。",
                ),
            ]
            if zh
            else [
                (
                    "Why do English-only searches miss Japanese and Korean B2B trading companies?",
                    "Many Japanese trading houses (.co.jp) and South Korean importers (.co.kr) publish their company profiles, wholesale catalogs, and corporate inquiry pages strictly in Japanese or Korean. BuyerNova supports 24 search languages including Japanese (ja) and Korean (ko), with dual-track (English plus native) and native-only modes to surface public /about, /contact, and /wholesale pages while filtering retail support desks.",
                ),
                (
                    "How does BuyerNova handle JST and KST sending hours and domain protection?",
                    "Japan and South Korea share UTC+9. When you enable the opt-in recipient business-hours switch, batch sends and follow-ups queue strictly inside 08:30-17:30 local weekday hours with 0-50 minutes of random jitter. Before sending, BuyerNova checks sender SPF (RFC 7208) and DMARC (RFC 7489), runs local MX, RFC 7505 Null MX, and non-DATA SMTP RCPT verification, starts at 30/day (+10/week), and auto-pauses if 7-day hard bounces exceed 5%.",
                ),
                (
                    "How does the local SQLite CRM handle strict Japanese and Korean quote revisions?",
                    "Every company dossier, IMAP reply, and quote lives inside a local SQLite WAL database backed up daily (30 daily and 12 monthly snapshots). Once a quotation or Proforma Invoice is marked sent, line items lock automatically and archive as HTML originals in a SHA-256 vault. Price updates generate tracked R1/R2 revisions so your team never quotes an outdated spec.",
                ),
                (
                    "Can I expand Japanese and Korean search terms for niche industrial categories?",
                    "Yes. Beyond the 13 built-in export category glossaries, BuyerNova resolves new product terms via cached translations, your own AI key (OpenAI, DeepSeek, or Gemini), or the free MyMemory API. You can also connect your own Serper.dev key (2,500 free Google credits), encrypted locally via macOS Keychain or Windows DPAPI.",
                ),
            ]
        )
        jk_faq_html = "".join(
            f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>'
            for q, a in jk_faqs
        )
        jk_sol_body = f"""
    <!-- kb:BN-F-0001 BN-F-0014 BN-F-0017 BN-F-0019 BN-F-0021 BN-F-0028 BN-F-0032 BN-F-0040 BN-F-0041 BN-F-0042 BN-F-0048 BN-F-0055 BN-F-0065 BN-F-0066 BN-F-0067 BN-F-0070 BN-F-0071 BN-F-0072 BN-F-0073 BN-F-0076 BN-F-0082 BN-F-0123 BN-F-0126 BN-F-0127 BN-F-0131 BN-F-0132 BN-F-0133 BN-F-0138 BN-F-0140 BN-F-0148 BN-F-0149 BN-F-0153 BN-F-0197 BN-F-0205 BN-F-0206 -->
    <section class="hero">
      <div class="container">
        <div class="eyebrow">🇯🇵🇰🇷 {'日本与韩国贸易商方案 · 更新于 ' + LASTMOD_TOKEN + ' · 作者：Hugo He' if zh else 'JAPAN &amp; KOREA PLAYBOOK · Updated ' + LASTMOD_TOKEN + ' · By Hugo He'}</div>
        <h1>{'日本与韩国 B2B 贸易商与进口商开发方案：日韩母语检索与本地 CRM' if zh else 'Japan and Korea B2B Importer Research &amp; Local Export CRM'}</h1>
        <p class="hero-sub">{'这套日本与韩国 B2B 贸易商与进口商开发方案，面向出口工厂与外贸团队。它结合日语（ja）与韩语（ko）双轨母语检索、发信前本地 MX/SMTP 核验，以及 UTC+9 商务窗口温和跟进。BuyerNova 内置 24 种检索语种、30 封/天（每周 +10）保守升温与 5% 硬退信熔断，全部客户档案、IMAP 往来邮件与版本化报价均保存在本机 <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener">SQLite WAL</a> 数据库。' if zh else 'Effective Japan and Korea B2B importer research pairs native Japanese (ja) and Korean (ko) company queries with local MX/SMTP verification and disciplined UTC+9 outreach. BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM supporting 24 search languages, <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a>/<a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a> sender gates, 30/day (+10/week) corporate SMTP pacing, 5% hard-bounce pause, and local <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener">SQLite WAL</a> CRM archives.'}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary btn-lg" href="{pfx}/download">{'⬇️ 免费下载桌面端（免码试搜 3 次）' if zh else '⬇️ Free Download (3 Sandbox Searches)'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/tools/domain-health-checker">{'🔍 发信前免费检测 SPF/DKIM/DMARC' if zh else '🔍 Check Domain SPF/DKIM/DMARC'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/pricing">{'💳 查看一次性透明年卡价格' if zh else '💳 View Flat Annual Pricing'}</a>
        </div>
      </div>
    </section>

    {trust_strip_html(zh)}

    <section class="section" id="jk-market-matrix">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🌏 {'日本（.co.jp）与韩国（.co.kr）母语开发参数矩阵' if zh else 'JAPAN (.CO.JP) &amp; KOREA (.CO.KR) DISCOVERY MATRIX'}</div>
          <h2>{'日韩专门商社、区域批发商与进口总代 B2B 开发对照表' if zh else 'Japan &amp; South Korea B2B Trading Company Research Matrix'}</h2>
          <p>{'遵循 <a href="https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites" target="_blank" rel="noopener">Google 多地区多语言站点规范</a> 与 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a> / <a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">RFC 6376</a> / <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a> 邮件认证标准，按国家域名、母语商事词与 UTC+9 商务窗口规划日韩开发节奏。' if zh else 'Built around <a href="https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites" target="_blank" rel="noopener">Google multi-regional site structure</a> and <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a> / <a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">RFC 6376</a> / <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a> email authentication standards for East Asian corporate domains.'}</p>
        </div>

        <figure id="jk-workflow-diagram" style="margin:0 0 24px;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 840 175" width="840" height="175" style="display:block;width:100%;height:auto" role="img" aria-label="{'日本与韩国 B2B 贸易商本地优先开发流程图：日韩母语双轨检索、本机 MX/SMTP 预检、UTC+9 商务窗口 30 封/天直发与本机 SQLite 锁版报价管理' if zh else 'Japan and Korea B2B trading company workflow: Japanese and Korean dual-track search, local MX/SMTP pre-check, UTC+9 30/day direct corporate SMTP ramp, and local SQLite locked-quote CRM'}">
            <rect x="10" y="18" width="190" height="138" rx="12" fill="#eff6ff" stroke="#2563eb" stroke-width="1.4"/>
            <text x="105" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'1. 日韩母语双轨检索' if zh else '1. ja / ko Dual-Track'}</text>
            <text x="105" y="72" text-anchor="middle" font-size="11" fill="#334155">{'24 语种原生含 ja 与 ko' if zh else '24 languages incl. ja &amp; ko'}</text>
            <text x="105" y="94" text-anchor="middle" font-size="11" fill="#334155">{'定位 .co.jp / .co.kr 商社' if zh else 'Target .co.jp &amp; .co.kr firms'}</text>
            <text x="105" y="116" text-anchor="middle" font-size="11" fill="#1d4ed8">{'跳过 12 语种零售客服箱' if zh else 'Filter 12-lang support desks'}</text>

            <rect x="220" y="18" width="190" height="138" rx="12" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.4"/>
            <text x="315" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'2. 本机 MX/SMTP 核验' if zh else '2. Local MX/SMTP Gate'}</text>
            <text x="315" y="72" text-anchor="middle" font-size="11" fill="#334155">{'34 一次性域 + RFC 7505' if zh else '34 disposable + Null MX'}</text>
            <text x="315" y="94" text-anchor="middle" font-size="11" fill="#334155">{'SMTP RCPT 探活不发 DATA' if zh else 'RCPT probe without DATA'}</text>
            <text x="315" y="116" text-anchor="middle" font-size="11" fill="#047857">{'实测硬退信 6.20% → 1.02%' if zh else '6.20% to 1.02% bounce drop'}</text>

            <rect x="430" y="18" width="190" height="138" rx="12" fill="#fffbeb" stroke="#d97706" stroke-width="1.4"/>
            <text x="525" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'3. UTC+9 温和护域直发' if zh else '3. UTC+9 Safe SMTP'}</text>
            <text x="525" y="72" text-anchor="middle" font-size="11" fill="#334155">{'30 封/天起 · 每周 +10' if zh else '30/day start · +10/week'}</text>
            <text x="525" y="94" text-anchor="middle" font-size="11" fill="#334155">{'18-30 秒间隔 · 5% 熔断' if zh else '18-30s gap · 5% auto-pause'}</text>
            <text x="525" y="116" text-anchor="middle" font-size="11" fill="#b45309">{'JST/KST 08:30-17:30 窗口' if zh else 'JST/KST 08:30-17:30 window'}</text>

            <rect x="640" y="18" width="190" height="138" rx="12" fill="#f8fafc" stroke="#475569" stroke-width="1.4"/>
            <text x="735" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'4. 本地 SQLite CRM' if zh else '4. Local SQLite CRM'}</text>
            <text x="735" y="72" text-anchor="middle" font-size="11" fill="#334155">{'IMAP 10 分钟同步回信' if zh else '10-min IMAP reply sync'}</text>
            <text x="735" y="94" text-anchor="middle" font-size="11" fill="#334155">{'报价发出即锁版留档 R1/R2' if zh else 'Locked R1/R2 quote vault'}</text>
            <text x="735" y="116" text-anchor="middle" font-size="11" fill="#334155">{'30 日备 + 12 月备防丢单' if zh else '30 daily + 12 monthly backups'}</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1：日本与韩国 B2B 贸易商本地优先开发闭环，覆盖日韩双轨母语研究、本地 MX/SMTP 核验、UTC+9 商务窗口 30 封/天温和升温与本机 SQLite 锁版报价留痕。' if zh else 'Figure 1: Local-first Japan and Korea B2B importer workflow covering ja/ko dual-track discovery, local MX/SMTP verification, UTC+9 30/day corporate SMTP pacing, and local SQLite locked-quote CRM.'}</figcaption>
        </figure>

        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'目标买家类型' if zh else 'Target Buyer Segment'}</th>
                <th>{'日韩母语商事检索词' if zh else 'Native ja / ko Query Signals'}</th>
                <th>{'优先采购邮箱前缀' if zh else 'Preferred Corporate Prefixes'}</th>
                <th>{'时区与发送窗口' if zh else 'Time Zone &amp; Window'}</th>
                <th>{'推荐 CRM 与报价配合' if zh else 'CRM &amp; Quoting Workflow'}</th>
              </tr>
            </thead>
            <tbody>{jk_table_html}</tbody>
          </table>
        </div>
        <p style="margin:10px 0 0;font-size:12.5px;color:var(--muted)">{'规则与数据来源：BuyerNova 24 语种检索引擎（含 ja / ko）、66 国时区映射表、本地 MX/SMTP 校验器及 1,263 家海外买家匿名退信实测基准。' if zh else 'Source: BuyerNova 24-language research module (ja/ko), 66-country timezone table, local MX/SMTP verifier, and anonymized 1,263-domain export outreach benchmark.'}</p>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="jk-workflow">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⚙️ {'日韩 B2B 进口商 4 步实操工作流' if zh else '4-STEP JAPAN &amp; KOREA IMPORTER WORKFLOW'}</div>
          <h2>{'从日韩母语搜商社到严谨锁版报价的 4 步落地' if zh else 'Four Practical Steps From ja/ko Discovery to Locked Quotes'}</h2>
        </div>
        <div class="step-grid">
          <div class="step-card">
            <div class="step-num">01</div>
            <h3>{'日语/韩语双轨深挖本土商社与代理' if zh else 'Run Japanese &amp; Korean Dual-Track Queries'}</h3>
            <p>{'启用 BuyerNova 双轨或纯母语模式，针对 .co.jp 与 .co.kr 域名检索专门商社、批发商与 OEM 进口商。系统自动读取公开 /about、/contact 与 /wholesale 页面，避开 12 语种零售客服箱。' if zh else 'Run dual-track or native-only search across .co.jp and .co.kr domains for trading houses and importers. Review public /about, /contact, and /wholesale pages while skipping retail support inboxes.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">02</div>
            <h3>{'本机核验企业邮 DNS 与收件箱可达性' if zh else 'Verify Corporate DNS &amp; Local MX/SMTP'}</h3>
            <p>{'日本和韩国大型商社普遍部署严格的企业网关过滤。发信前先确认自有发件域通过 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">SPF</a> 与 <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">DMARC</a>，再由本机剔除 34 个一次性域、<a href="https://datatracker.ietf.org/doc/html/rfc7505" target="_blank" rel="noopener">RFC 7505</a> 空 MX 与 SMTP 死地址。' if zh else 'Japanese and Korean corporate gateways filter unverified senders aggressively. Verify your <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">SPF</a> and <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">DMARC</a> records, then filter 34 disposable domains, <a href="https://datatracker.ietf.org/doc/html/rfc7505" target="_blank" rel="noopener">RFC 7505</a> Null MX, and dead SMTP mailboxes locally.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">03</div>
            <h3>{'UTC+9 商务窗口与 30 封/天保守爬坡' if zh else 'Pace at 30/Day (+10/Week) Inside UTC+9 Hours'}</h3>
            <p>{'开启收件人工作时间窗口（工作日 08:30-17:30，附 0-50 分钟随机偏移），按 30 封/天起步、每周 +10、18-30 秒自然间隔通过自有企业邮直发。7 天硬退信超过 5% 自动暂停，守住主域名信誉。' if zh else 'Enable the opt-in 08:30-17:30 weekday business window (with 0-50 min random jitter) for JST/KST buyers. Send from your corporate mailbox at 30/day (+10/week) with 18-30s spacing and 5% hard-bounce auto-pause.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">04</div>
            <h3>{'IMAP 自动停发与版本化规格报价留档' if zh else 'Auto-Pause on Reply &amp; Lock Quote Revisions'}</h3>
            <p>{'IMAP 每 10 分钟同步日韩买家回信并自动停止后续跟进。进入寄样与报价阶段后，内置 CBM 与空运计费重计算器生成报价单，发出即锁版并归档至本机 SHA-256 只读档案库。' if zh else 'IMAP checks replies every 10 minutes and stops sequences automatically. When buyers request samples or specs, use the built-in CBM calculator and lock sent quotations inside your local SHA-256 archive.'}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="jk-fit">
      <div class="container">
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">{'适用团队' if zh else 'BEST FIT'}</span>
            <h3>{'✅ 适合本方案的日韩出口团队' if zh else '✅ Who Should Use This Japan &amp; Korea Workflow'}</h3>
            <ul class="check-list">
              <li>{'向日本专门商社、区域批发商及韩国进口总代直供工业配件、消费品、包装或美妆 OEM/ODM 的制造工厂与出口贸易团队。' if zh else 'Export factories and trading teams supplying Japanese trading houses, regional wholesalers, and Korean OEM/ODM importers.'}</li>
              <li>{'重视报价严谨度、需要把每轮规格确认与 R1/R2 报价单完整保存在公司本机 SQLite 硬盘（30 日备 + 12 月备）的 1-5 人团队。' if zh else '1-5 rep export teams needing locked quote versions, daily local backups (30 daily + 12 monthly), and full SQLite data ownership.'}</li>
              <li>{'希望用一次性透明年卡（专业版 $199 / ¥1,280，5 席团队版 $499 / ¥2,980）替代按席位云端订阅的实干型出口企业。' if zh else 'Exporters replacing recurring per-seat cloud SaaS bills with flat annual licensing ($199/yr Pro or $499/yr 5-Seat Team).'}</li>
            </ul>
          </div>
          <div class="card">
            <span class="card-badge">{'边界说明' if zh else 'WHEN TO PICK ANOTHER TOOL'}</span>
            <h3>{'🧭 更适合其他工具的场景' if zh else '🧭 When Another Stack Fits Better'}</h3>
            <ul class="check-list">
              <li>{'主要做欧美企业级电话直拨、依赖云端手机号码库的销售团队（见 <a href="/zh/alternatives/zoominfo">ZoomInfo 对比</a> 与 <a href="/zh/alternatives/lusha">Lusha 对比</a>）。' if zh else 'Outbound call-center teams needing pre-built US/EU mobile direct dials (see <a href="/alternatives/zoominfo">ZoomInfo</a> and <a href="/alternatives/lusha">Lusha</a> comparisons).'}</li>
              <li>{'需要跨国数十人在浏览器里实时协同编辑同一条商机的纯云端 CRM 组织（见 <a href="/zh/alternatives">竞品对比枢纽</a>）。' if zh else 'Large distributed teams requiring browser-based multi-user cloud CRM editing (see our <a href="/alternatives">Alternatives Hub</a>).'}</li>
              <li>{'当前只聚焦阿联酋与沙特海湾市场的团队，可直接查看 <a href="/zh/solutions/middle-east-uae-saudi-b2b-buyer-discovery">中东阿联酋与沙特进口商开发方案</a>。' if zh else 'Teams focused exclusively on Gulf markets can jump directly to our <a href="/solutions/middle-east-uae-saudi-b2b-buyer-discovery">Middle East UAE &amp; Saudi Importer Research Playbook</a>.'}</li>
            </ul>
          </div>
        </div>
        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.28);background:rgba(16,185,129,0.04)">
          <p style="margin:0 0 10px;font-size:14.5px">{'<strong>立即开始日韩商社研究：</strong>先免费检测企业邮 DNS 健康度与规划安全升温排期，再下载 BuyerNova 免激活码试搜 3 次真实日本/韩国贸易商。' if zh else '<strong>Start Your Japan &amp; Korea Research Safely:</strong> Check your corporate DNS and 6-week ramp plan with our free tools, then download BuyerNova for 3 free sandbox searches.'}</p>
          <p style="margin:0;font-size:13.5px;color:var(--muted)">{'关联方案、对比与免费工具：' if zh else 'Related hubs &amp; free tools: '}<a href="{pfx}/solutions">{'外贸解决方案总览' if zh else 'Export Solutions Hub'}</a> · <a href="{pfx}/solutions/middle-east-uae-saudi-b2b-buyer-discovery">{'中东进口商开发方案' if zh else 'Middle East Importer Research'}</a> · <a href="{pfx}/solutions/europe-b2b-importer-discovery">{'欧洲小语种进口商开发方案' if zh else 'Europe Importer Discovery'}</a> · <a href="{pfx}/alternatives">{'竞品替代对比枢纽' if zh else 'Alternatives Hub'}</a> · <a href="{pfx}/tools">{'免费外贸邮箱合规工具箱' if zh else 'Free Deliverability Tools'}</a> · <a href="{pfx}/tools/ramp-up-calculator">{'安全养号计算器' if zh else 'Safe Ramp-Up Calculator'}</a> · <a href="{pfx}/security">{'本地安全架构' if zh else 'Security Architecture'}</a> · <a href="{pfx}/pricing">{'查看一次性年卡价格' if zh else 'Flat Annual Pricing'}</a></p>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="jk-faq">
      <div class="container prose" style="max-width:900px">
        <div class="section-head" style="margin-bottom:24px">
          <div class="eyebrow">❓ {'日韩贸易商开发常见问题' if zh else 'JAPAN &amp; KOREA IMPORTER FAQ'}</div>
          <h2>{'关于日本与韩国 B2B 商社检索、UTC+9 发信与报价管理的 4 个问题' if zh else 'Four Practical Questions on Japan &amp; Korea B2B Importer Research'}</h2>
        </div>
        {jk_faq_html}
      </div>
    </section>"""

        jk_sol_graph = [
            software_schema,
            {
                "@type": "Article",
                "headline": "日本与韩国 B2B 贸易商与进口商开发方案：日韩母语检索与本地 CRM" if zh else "Japan and Korea B2B Importer Research & Local Export CRM",
                "author": {"@type": "Person", "name": brand["founderName"], "url": f"{site_url}{pfx}/about"},
                "publisher": {"@id": f"{site_url}/#organization"},
                "datePublished": "2026-12-14T00:00:00+08:00",
                "dateModified": f"{LASTMOD_TOKEN}T00:00:00+08:00",
                "image": f"{site_url}/assets/og-cover.png",
                "mainEntityOfPage": jk_sol_url,
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "解决方案" if zh else "Solutions", "item": f"{site_url}{pfx}/solutions"},
                    {"@type": "ListItem", "position": 3, "name": "日本与韩国 B2B 贸易商开发" if zh else "Japan and Korea B2B Importer Research", "item": jk_sol_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in jk_faqs
                ],
            },
        ]

        write_page(
            "/solutions/japan-korea-b2b-importer-research",
            zh,
            (
                f"日本与韩国 B2B 贸易商与进口商开发方案 | {bname}"
                if zh
                else f"Japan and Korea B2B Importer Research | {bname}"
            ),
            (
                "面向日本（.co.jp/.jp）专门商社与韩国（.co.kr/.kr）进口商的日韩母语开发方案：本机 MX/SMTP 核验、UTC+9 商务窗口、30 封/天安全升温与本地 SQLite CRM。"
                if zh
                else "Japan and Korea B2B importer research with native Japanese (ja) and Korean (ko) search, local MX/SMTP verification, UTC+9 30/day safe ramp, and SQLite CRM."
            ),
            jk_sol_body,
            jk_sol_graph,
            active_nav="solutions",
        )

        # 3H. HIGH-INTENT SOLUTION PAGE: /solutions/latin-america-spanish-portuguese-buyer-discovery
        latam_sol_url = f"{site_url}{pfx}/solutions/latin-america-spanish-portuguese-buyer-discovery"
        latam_matrix_rows = (
            [
                ("墨西哥工业与五金批发商 (.com.mx)", "ferretería herramientas mayorista, distribuidor", "compras@, ventas@, importaciones@, contacto@", "UTC-6 (CST) · 08:30-17:30 窗口", "西语双轨检索 + 西语 6 语种跟进模板"),
                ("巴西全国与州级进口代理 (.com.br)", "ferragens ferramentas atacado, importadora", "compras@, comercial@, importacao@, contato@", "UTC-3 (BRT) · 08:30-17:30 窗口", "葡语母语检索 + 葡语退订意图自动识别"),
                ("智利区域分销与品牌进口商 (.cl)", "mayorista, importadora, cosmética cuidado de la piel", "compras@, ventas@, adquisiciones@, info@", "UTC-4 / UTC-3 · 08:30-17:30 窗口", "本地 MX/SMTP 预检 + 30 封/天安全升温"),
                ("哥伦比亚与秘鲁贸易批发 (.com.co / .pe)", "distribuidora, importador directo, ferretería", "compras@, comercioexterior@, ventas@", "UTC-5 (COT/PET) · 08:30-17:30 窗口", "CBM 报价锁版 + 本机 SQLite 客户留档"),
            ]
            if zh
            else [
                ("Mexico Hardware & Wholesale Importers (.com.mx)", "ferretería herramientas mayorista, distribuidor", "compras@, ventas@, importaciones@, contacto@", "UTC-6 (CST) / 08:30-17:30 window", "es dual-track search + built-in Spanish follow-ups"),
                ("Brazil National & State Importers (.com.br)", "ferragens ferramentas atacado, importadora", "compras@, comercial@, importacao@, contato@", "UTC-3 (BRT) / 08:30-17:30 window", "pt native search + Portuguese opt-out detection"),
                ("Chile Regional Distributors (.cl)", "mayorista, importadora, cosmética cuidado de la piel", "compras@, ventas@, adquisiciones@, info@", "UTC-4 / UTC-3 / 08:30-17:30 window", "Local MX/SMTP pre-check + 30/day safe ramp"),
                ("Colombia & Peru Direct Importers (.com.co / .pe)", "distribuidora, importador directo, ferretería", "compras@, comercioexterior@, ventas@", "UTC-5 (COT/PET) / 08:30-17:30 window", "Locked CBM quotes + local SQLite CRM vault"),
            ]
        )
        latam_table_html = "".join(
            f"<tr><td><strong>{esc(r[0])}</strong></td><td><code>{esc(r[1])}</code></td><td><code>{esc(r[2])}</code></td><td>{esc(r[3])}</td><td>{esc(r[4])}</td></tr>"
            for r in latam_matrix_rows
        )
        latam_faqs = (
            [
                (
                    "为什么开发墨西哥、巴西和智利 B2B 批发商必须用西语和葡语检索？",
                    "拉美本地五金批发商、美妆代理与工业进口商大多只用西语或葡语建站。BuyerNova 原生支持含西班牙语（es）与葡萄牙语（pt）在内的 24 种检索语种。系统内置西语 ferretería herramientas mayorista 与葡语 ferragens ferramentas atacado 等词库，并可定位西语联系页与 Shopify /pages/wholesale 页面。",
                ),
                (
                    "跨 UTC-6 到 UTC-3 的拉美多时区发信，BuyerNova 如何按当地时间送达？",
                    "BuyerNova 内置 66 个国家键的时区映射表。系统按线索国家或邮箱后缀（.mx、.br、.cl、.co、.pe）自动识别时区。开启收件人工作时间窗口后，邮件仅在对方工作日 08:30-17:30（附 0-50 分钟随机偏移）发出。",
                ),
                (
                    "BuyerNova 支持西班牙语和葡萄牙语的自动退信识别、退订屏蔽与跟进模板吗？",
                    "支持。IMAP 同步引擎每 10 分钟检查一次收件箱。它内置西语退信主题识别，并在 11 种语言（含西语与葡语）中自动检测退订或无意向回复，命中即自动压制。系统还内置含西语在内的 6 语种跟进模板，自动匹配首封正文语种。",
                ),
                (
                    "发往拉美企业邮容易遇到旧域名退信，如何守住 5% 硬退信红线？",
                    "发信前先校验 SPF（RFC 7208）、DKIM 与 DMARC（RFC 7489）。随后在本机执行语法清洗、34 个一次性域拦截、RFC 7505 空 MX 过滤与不发 DATA 的 SMTP RCPT 核验。在 1,263 家海外买家实测中，硬退信率从 6.20% 降至 1.02%（降幅 6.1 倍）。默认 30 封/天起步（每周 +10），7 天硬退信超 5% 自动暂停。",
                ),
            ]
            if zh
            else [
                (
                    "Why do English-only searches miss Mexican, Brazilian, and Chilean B2B wholesalers?",
                    "Most regional hardware distributors, cosmetics importers, and industrial wholesalers across Latin America publish catalogs and buyer portals strictly in Spanish or Portuguese. BuyerNova supports 24 search languages including Spanish (es) and Portuguese (pt), ships built-in commercial glossaries such as ferretería herramientas mayorista and ferragens ferramentas atacado, and extracts Spanish contact and Shopify /pages/wholesale pages.",
                ),
                (
                    "How does BuyerNova schedule outreach across UTC-6 to UTC-3 Latin American time zones?",
                    "BuyerNova infers recipient time zones across 66 country keys using the lead country or ccTLD (.mx, .br, .cl, .co, .pe). When the opt-in recipient business-hours switch is enabled, batch sends and follow-ups queue inside 08:30-17:30 local weekday hours with 0-50 minutes of random jitter so messages arrive during morning office hours rather than overnight.",
                ),
                (
                    "Does BuyerNova handle Spanish and Portuguese opt-outs, bounces, and follow-up templates?",
                    "Yes. Local IMAP polling checks replies every 10 minutes, detects Spanish bounce subjects automatically, and suppresses Spanish and Portuguese unsubscribe or not-interested intent across 11 supported languages. Built-in follow-up templates cover 6 languages including Spanish and match the language of your first email automatically.",
                ),
                (
                    "How do I avoid high hard-bounce rates on regional Latin American corporate domains?",
                    "Verify your sender domain SPF (RFC 7208), DKIM, and DMARC (RFC 7489) first, then run local syntax checks, 34 disposable domain blocks, RFC 7505 Null MX rejection, and non-DATA SMTP RCPT probes. Across 1,263 audited overseas buyer domains, local pre-checking cut hard bounces 6.1x from 6.20% to 1.02%. Default pacing starts at 30/day (+10/week) with automatic pause above 5% 7-day hard bounces.",
                ),
            ]
        )
        latam_faq_html = "".join(
            f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>'
            for q, a in latam_faqs
        )
        latam_sol_body = f"""
    <!-- kb:BN-F-0001 BN-F-0014 BN-F-0017 BN-F-0019 BN-F-0021 BN-F-0028 BN-F-0032 BN-F-0040 BN-F-0041 BN-F-0042 BN-F-0048 BN-F-0053 BN-F-0055 BN-F-0056 BN-F-0062 BN-F-0065 BN-F-0066 BN-F-0067 BN-F-0070 BN-F-0071 BN-F-0072 BN-F-0073 BN-F-0076 BN-F-0082 BN-F-0123 BN-F-0126 BN-F-0127 BN-F-0130 BN-F-0131 BN-F-0132 BN-F-0135 BN-F-0138 BN-F-0140 BN-F-0148 BN-F-0149 BN-F-0153 BN-F-0197 BN-F-0202 BN-F-0203 BN-F-0205 BN-F-0206 -->
    <section class="hero">
      <div class="container">
        <div class="eyebrow">🇲🇽🇧🇷 {'拉美西语与葡语买家方案 · 更新于 ' + LASTMOD_TOKEN + ' · 作者：Hugo He' if zh else 'LATIN AMERICA ES / PT PLAYBOOK · Updated ' + LASTMOD_TOKEN + ' · By Hugo He'}</div>
        <h1>{'拉美西语与葡语 B2B 买家研究与经销商开发方案' if zh else 'Latin America Spanish Portuguese B2B Buyer Research &amp; Local Export CRM'}</h1>
        <p class="hero-sub">{'这套拉美西语与葡语 B2B 买家研究与经销商开发方案，面向出口墨西哥、巴西、智利与哥伦比亚的外贸团队。BuyerNova 原生支持西语（es）与葡语（pt）等 24 种语种，内置本机 MX/SMTP 核验、UTC-6 至 UTC-3 窗口 30 封/天（每周 +10）升温与 5% 退信暂停，客户档案全部保存于本机 <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener">SQLite WAL</a>。' if zh else 'Effective Latin America Spanish Portuguese B2B buyer research pairs native Spanish (es) and Portuguese (pt) distributor queries with local MX/SMTP verification and UTC-6 to UTC-3 business-hours outreach. BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM supporting 24 search languages, <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a>/<a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a> sender gates, 30/day (+10/week) corporate SMTP pacing, 5% hard-bounce auto-pause, and local <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener">SQLite WAL</a> CRM vaults.'}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary btn-lg" href="{pfx}/download">{'⬇️ 免费下载桌面端（免码试搜 3 次）' if zh else '⬇️ Free Download (3 Sandbox Searches)'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/tools/domain-health-checker">{'🔍 发信前免费检测 SPF/DKIM/DMARC' if zh else '🔍 Check Domain SPF/DKIM/DMARC'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/pricing">{'💳 查看一次性透明年卡价格' if zh else '💳 View Flat Annual Pricing'}</a>
        </div>
      </div>
    </section>

    {trust_strip_html(zh)}

    <section class="section" id="latam-market-matrix">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🌎 {'墨西哥、巴西、智利与哥伦比亚母语开发参数矩阵' if zh else 'MEXICO, BRAZIL, CHILE &amp; COLOMBIA DISCOVERY MATRIX'}</div>
          <h2>{'拉美西语与葡语 B2B 批发商、进口商与区域代理开发对照表' if zh else 'Latin America Spanish &amp; Portuguese B2B Distributor Research Matrix'}</h2>
          <p>{'遵循 <a href="https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites" target="_blank" rel="noopener">Google 多地区多语言站点规范</a> 与 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a> / <a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">RFC 6376</a> / <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a> 邮件认证标准，按国家后缀、西/葡语商事词与美洲时区规划拉美开发节奏。' if zh else 'Built around <a href="https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites" target="_blank" rel="noopener">Google multi-regional site guidelines</a> and <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a> / <a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">RFC 6376</a> / <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a> authentication standards for Latin American corporate domains.'}</p>
        </div>

        <figure id="latam-workflow-diagram" style="margin:0 0 24px;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 840 175" width="840" height="175" style="display:block;width:100%;height:auto" role="img" aria-label="{'拉美西语与葡语 B2B 买家本地优先开发流程图：西葡语母语双轨检索、本机 MX/SMTP 预检、UTC-6 至 UTC-3 商务窗口 30 封/天直发与本机 SQLite 锁版报价管理' if zh else 'Latin America Spanish and Portuguese B2B buyer workflow: es/pt native search, local MX/SMTP pre-check, UTC-6 to UTC-3 30/day direct corporate SMTP ramp, and local SQLite CRM'}">
            <rect x="10" y="18" width="190" height="138" rx="12" fill="#eff6ff" stroke="#2563eb" stroke-width="1.4"/>
            <text x="105" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'1. 西语/葡语母语检索' if zh else '1. es / pt Native Search'}</text>
            <text x="105" y="72" text-anchor="middle" font-size="11" fill="#334155">{'24 语种原生含 es 与 pt' if zh else '24 languages incl. es &amp; pt'}</text>
            <text x="105" y="94" text-anchor="middle" font-size="11" fill="#334155">{'覆盖 .com.mx / .com.br / .cl' if zh else 'Target .mx / .br / .cl / .co'}</text>
            <text x="105" y="116" text-anchor="middle" font-size="11" fill="#1d4ed8">{'内置五金/美妆西葡词库' if zh else 'Built-in es/pt glossaries'}</text>

            <rect x="220" y="18" width="190" height="138" rx="12" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.4"/>
            <text x="315" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'2. 本机 MX/SMTP 核验' if zh else '2. Local MX/SMTP Gate'}</text>
            <text x="315" y="72" text-anchor="middle" font-size="11" fill="#334155">{'34 一次性域 + RFC 7505' if zh else '34 disposable + Null MX'}</text>
            <text x="315" y="94" text-anchor="middle" font-size="11" fill="#334155">{'SMTP RCPT 探活不发 DATA' if zh else 'RCPT probe without DATA'}</text>
            <text x="315" y="116" text-anchor="middle" font-size="11" fill="#047857">{'实测硬退信 6.20% → 1.02%' if zh else '6.20% to 1.02% bounce drop'}</text>

            <rect x="430" y="18" width="190" height="138" rx="12" fill="#fffbeb" stroke="#d97706" stroke-width="1.4"/>
            <text x="525" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'3. 美洲窗口温和直发' if zh else '3. LatAm Safe SMTP'}</text>
            <text x="525" y="72" text-anchor="middle" font-size="11" fill="#334155">{'30 封/天起 · 每周 +10' if zh else '30/day start · +10/week'}</text>
            <text x="525" y="94" text-anchor="middle" font-size="11" fill="#334155">{'UTC-6 至 UTC-3 08:30-17:30' if zh else 'UTC-6 to UTC-3 08:30-17:30'}</text>
            <text x="525" y="116" text-anchor="middle" font-size="11" fill="#b45309">{'西葡语退订识别 · 5% 熔断' if zh else 'es/pt opt-out · 5% pause'}</text>

            <rect x="640" y="18" width="190" height="138" rx="12" fill="#f8fafc" stroke="#475569" stroke-width="1.4"/>
            <text x="735" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'4. 本地 SQLite CRM' if zh else '4. Local SQLite CRM'}</text>
            <text x="735" y="72" text-anchor="middle" font-size="11" fill="#334155">{'IMAP 10 分钟同步回信' if zh else '10-min IMAP reply sync'}</text>
            <text x="735" y="94" text-anchor="middle" font-size="11" fill="#334155">{'报价发出即锁版留档 R1/R2' if zh else 'Locked R1/R2 quote vault'}</text>
            <text x="735" y="116" text-anchor="middle" font-size="11" fill="#334155">{'30 日备 + 12 月备防丢单' if zh else '30 daily + 12 monthly backups'}</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1：拉美西语与葡语 B2B 买家本地优先开发闭环，覆盖 es/pt 双轨母语研究、本地 MX/SMTP 核验、UTC-6 至 UTC-3 商务窗口 30 封/天温和升温与本机 SQLite 锁版报价留痕。' if zh else 'Figure 1: Local-first Latin America Spanish and Portuguese B2B buyer workflow covering es/pt native discovery, local MX/SMTP verification, UTC-6 to UTC-3 30/day corporate SMTP pacing, and local SQLite CRM.'}</figcaption>
        </figure>

        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{'目标买家类型' if zh else 'Target Buyer Segment'}</th>
                <th>{'西/葡语母语检索词' if zh else 'Native es / pt Query Signals'}</th>
                <th>{'优先采购邮箱前缀' if zh else 'Preferred Corporate Prefixes'}</th>
                <th>{'时区与发送窗口' if zh else 'Time Zone &amp; Window'}</th>
                <th>{'推荐 CRM 与跟进配合' if zh else 'CRM &amp; Follow-Up Workflow'}</th>
              </tr>
            </thead>
            <tbody>{latam_table_html}</tbody>
          </table>
        </div>
        <p style="margin:10px 0 0;font-size:12.5px;color:var(--muted)">{'规则与数据来源：BuyerNova 24 语种检索引擎（含 es / pt 内置五金与美妆词库）、66 国时区映射表、11 语种退订识别器、本地 MX/SMTP 校验器及 1,263 家海外买家匿名退信实测基准。' if zh else 'Source: BuyerNova 24-language research module (es/pt built-in hardware and skincare glossaries), 66-country timezone table, 11-language opt-out detector, local MX/SMTP verifier, and anonymized 1,263-domain export outreach benchmark.'}</p>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="latam-workflow">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⚙️ {'拉美西葡语 B2B 经销商 4 步实操工作流' if zh else '4-STEP LATIN AMERICA DISTRIBUTOR WORKFLOW'}</div>
          <h2>{'从西语/葡语母语搜批发商到本地锁版报价的 4 步落地' if zh else 'Four Practical Steps From es/pt Discovery to Locked Quotes'}</h2>
        </div>
        <div class="step-grid">
          <div class="step-card">
            <div class="step-num">01</div>
            <h3>{'西语/葡语双轨深挖本土批发商与进口商' if zh else 'Run Spanish &amp; Portuguese Native Queries'}</h3>
            <p>{'针对墨西哥、智利、哥伦比亚启用西班牙语（es）检索，针对巴西启用葡萄牙语（pt）检索。直接调用内置五金词（<code>ferretería herramientas mayorista</code> / <code>ferragens ferramentas atacado</code>）与美妆词，定位真实批发商与 Shopify /pages/wholesale 页面。' if zh else 'Run native Spanish (es) queries for Mexico, Chile, and Colombia, and Portuguese (pt) queries for Brazil. Built-in hardware (<code>ferretería herramientas mayorista</code> / <code>ferragens ferramentas atacado</code>) and skincare terms surface real importers and /pages/wholesale portals.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">02</div>
            <h3>{'本机核验企业邮 DNS 与拉美域名可达性' if zh else 'Verify Corporate DNS &amp; Local MX/SMTP'}</h3>
            <p>{'发信前先确认自有企业邮通过 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">SPF</a> 与 <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">DMARC</a>。本机自动剔除 34 个一次性域、<a href="https://datatracker.ietf.org/doc/html/rfc7505" target="_blank" rel="noopener">RFC 7505</a> 空 MX 与 SMTP 死地址，客户名单全程不上传云端。' if zh else 'Confirm your corporate domain passes <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">SPF</a> and <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">DMARC</a>, then filter 34 disposable domains, <a href="https://datatracker.ietf.org/doc/html/rfc7505" target="_blank" rel="noopener">RFC 7505</a> Null MX, and dead SMTP addresses locally before sending.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">03</div>
            <h3>{'按美洲时区窗口与 30 封/天保守爬坡直发' if zh else 'Pace at 30/Day (+10/Week) Inside LatAm Hours'}</h3>
            <p>{'开启收件人工作时间窗口（工作日 08:30-17:30，附 0-50 分钟偏移），覆盖墨西哥 UTC-6 到巴西 UTC-3。默认 30 封/天起步（每周 +10、18-30 秒间隔）。7 天硬退信超 5% 自动暂停。' if zh else 'Enable the opt-in 08:30-17:30 weekday business window (with 0-50 min random jitter) across UTC-6 to UTC-3. Send via your own corporate SMTP at 30/day (+10/week) with 18-30s spacing and automatic 5% hard-bounce pause.'}</p>
          </div>
          <div class="step-card">
            <div class="step-num">04</div>
            <h3>{'西葡语退订/回信自动同步与本地报价锁版' if zh else 'Auto-Sync es/pt Replies &amp; Lock Local Quotes'}</h3>
            <p>{'IMAP 每 10 分钟同步拉美回信，自动识别西语退信与西/葡语退订并停发。进入报价阶段后，用内置 CBM 计算器生成报价单。发出即锁版归档至本机 SQLite WAL。' if zh else 'IMAP checks replies every 10 minutes, recognizing Spanish bounces and Spanish/Portuguese opt-out intent automatically. Use the built-in CBM calculator for ocean/air freight quotes and lock sent versions in local SQLite WAL.'}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="latam-fit">
      <div class="container">
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">{'适用团队' if zh else 'BEST FIT'}</span>
            <h3>{'✅ 适合本方案的拉美出口团队' if zh else '✅ Who Should Use This Latin America Workflow'}</h3>
            <ul class="check-list">
              <li>{'向墨西哥、巴西、智利、哥伦比亚及秘鲁出口五金工具、汽配、机械、日用消费品或美妆包材的制造工厂与出口贸易团队。' if zh else 'Export factories and trading teams supplying hardware, auto parts, machinery, consumer goods, or beauty packaging to Mexico, Brazil, Chile, Colombia, and Peru.'}</li>
              <li>{'需要把西/葡语客户档案、多轮报价与跟进记录留在公司本机 SQLite 硬盘（30 日备 + 12 月备）的 1-5 人团队。' if zh else '1-5 rep export teams wanting Spanish/Portuguese buyer dossiers, locked quote revisions, and daily local SQLite backups (30 daily + 12 monthly).'}</li>
              <li>{'希望用一次性透明年卡（专业版 $199 / ¥1,280，5 席团队版 $499 / ¥2,980）替代云端按席位高价订阅的实干型出口企业。' if zh else 'Exporters replacing recurring per-seat cloud SaaS bills with flat annual licensing ($199/yr Pro or $499/yr 5-Seat Team).'}</li>
            </ul>
          </div>
          <div class="card">
            <span class="card-badge">{'边界说明' if zh else 'WHEN TO PICK ANOTHER TOOL'}</span>
            <h3>{'🧭 更适合其他工具的场景' if zh else '🧭 When Another Stack Fits Better'}</h3>
            <ul class="check-list">
              <li>{'需要北美企业级直拨手机号码库与电销拨号器的团队（见 <a href="/zh/alternatives/zoominfo">ZoomInfo 对比</a> 与 <a href="/zh/alternatives/lusha">Lusha 对比</a>）。' if zh else 'Outbound call centers needing pre-built US enterprise mobile dialer lists (see <a href="/alternatives/zoominfo">ZoomInfo</a> and <a href="/alternatives/lusha">Lusha</a> comparisons).'}</li>
              <li>{'需要跨国数十人在浏览器中实时协同编辑同一商机的纯云端 CRM 组织（见 <a href="/zh/alternatives">竞品对比枢纽</a>）。' if zh else 'Large distributed sales orgs requiring browser-based multi-user cloud CRM editing (see our <a href="/alternatives">Alternatives Hub</a>).'}</li>
              <li>{'当前只开发欧洲德法意西本土进口商的团队，可直接查看 <a href="/zh/solutions/europe-b2b-importer-discovery">欧洲小语种进口商开发方案</a>。' if zh else 'Teams focused strictly on European EU importers can jump directly to our <a href="/solutions/europe-b2b-importer-discovery">Europe B2B Importer Discovery Playbook</a>.'}</li>
            </ul>
          </div>
        </div>
        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.28);background:rgba(16,185,129,0.04)">
          <p style="margin:0 0 10px;font-size:14.5px">{'<strong>立即开始拉美西葡语买家研究：</strong>先免费检测企业邮 DNS 健康度与规划安全升温排期，再下载 BuyerNova 免激活码试搜 3 次真实拉美批发商。' if zh else '<strong>Start Your Latin America Buyer Research Safely:</strong> Check your corporate DNS and 6-week ramp plan with our free tools, then download BuyerNova for 3 free sandbox searches.'}</p>
          <p style="margin:0;font-size:13.5px;color:var(--muted)">{'关联方案、对比与免费工具：' if zh else 'Related hubs &amp; free tools: '}<a href="{pfx}/solutions">{'外贸解决方案总览' if zh else 'Export Solutions Hub'}</a> · <a href="{pfx}/solutions/europe-b2b-importer-discovery">{'欧洲小语种进口商开发方案' if zh else 'Europe Importer Discovery'}</a> · <a href="{pfx}/solutions/japan-korea-b2b-importer-research">{'日韩贸易商开发方案' if zh else 'Japan &amp; Korea Importer Research'}</a> · <a href="{pfx}/alternatives">{'竞品替代对比枢纽' if zh else 'Alternatives Hub'}</a> · <a href="{pfx}/tools">{'免费外贸邮箱合规工具箱' if zh else 'Free Deliverability Tools'}</a> · <a href="{pfx}/tools/ramp-up-calculator">{'安全养号计算器' if zh else 'Safe Ramp-Up Calculator'}</a> · <a href="{pfx}/tools/send-time-window-planner">{'跨时区发信窗口计算器（拉美 UTC-6 至 UTC-3）' if zh else 'Global Send-Time &amp; Timezone Planner (LatAm UTC-6 to UTC-3)'}</a> · <a href="{pfx}/security">{'本地安全架构' if zh else 'Security Architecture'}</a> · <a href="{pfx}/pricing">{'查看一次性年卡价格' if zh else 'Flat Annual Pricing'}</a></p>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="latam-faq">
      <div class="container prose" style="max-width:900px">
        <div class="section-head" style="margin-bottom:24px">
          <div class="eyebrow">❓ {'拉美西葡语买家开发常见问题' if zh else 'LATIN AMERICA BUYER RESEARCH FAQ'}</div>
          <h2>{'关于墨西哥、巴西与智利西葡语检索、美洲时区发信与退订处理的 4 个问题' if zh else 'Four Practical Questions on Latin America Spanish &amp; Portuguese B2B Research'}</h2>
        </div>
        {latam_faq_html}
      </div>
    </section>"""

        latam_sol_graph = [
            software_schema,
            {
                "@type": "Article",
                "headline": "拉美西语与葡语 B2B 买家研究与经销商开发方案" if zh else "Latin America Spanish Portuguese B2B Buyer Research & Local Export CRM",
                "author": {"@type": "Person", "name": brand["founderName"], "url": f"{site_url}{pfx}/about"},
                "publisher": {"@id": f"{site_url}/#organization"},
                "datePublished": "2026-12-15T00:00:00+08:00",
                "dateModified": f"{LASTMOD_TOKEN}T00:00:00+08:00",
                "image": f"{site_url}/assets/og-cover.png",
                "mainEntityOfPage": latam_sol_url,
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "解决方案" if zh else "Solutions", "item": f"{site_url}{pfx}/solutions"},
                    {"@type": "ListItem", "position": 3, "name": "拉美西语与葡语 B2B 买家开发" if zh else "Latin America Spanish & Portuguese B2B Research", "item": latam_sol_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in latam_faqs
                ],
            },
        ]

        write_page(
            "/solutions/latin-america-spanish-portuguese-buyer-discovery",
            zh,
            (
                f"拉美西语与葡语 B2B 买家研究与经销商开发方案 | {bname}"
                if zh
                else f"Latin America Spanish Portuguese Buyer Research | {bname}"
            ),
            (
                "面向墨西哥、巴西、智利与哥伦比亚批发商的西/葡语 B2B 买家研究方案：本地 MX/SMTP 核验、美洲窗口 30 封/天安全升温与本机 SQLite CRM。"
                if zh
                else "Latin America Spanish Portuguese B2B buyer research for Mexico, Brazil, and Chile with local MX/SMTP checks, 30/day SMTP ramp, and SQLite CRM."
            ),
            latam_sol_body,
            latam_sol_graph,
            active_nav="solutions",
        )

        # 3I. HIGH-INTENT SOLUTION PAGE: /solutions/france-benelux-b2b-distributor-research
        frnl_sol_url = f"{site_url}{pfx}/solutions/france-benelux-b2b-distributor-research"
        frnl_matrix_rows = (
            [
                ("法国专业批发与品牌代理 (.fr)", "grossiste, distributeur, importateur", "achats@, commercial@, contact@", "CET/CEST (UTC+1/+2) · 08:30-17:30", "法语 (fr) 检索 + CNIL B2B 退出制护栏"),
                ("荷兰全国进口与电商分销 (.nl)", "groothandel, distributeur, importeur", "inkoop@, verkoop@, info@", "CET/CEST (UTC+1/+2) · 08:30-17:30", "荷兰语 (nl) 检索 + 荷兰语退订自动识别"),
                ("比利时双语区域代理 (.be)", "grossiste / groothandel, distributeur", "achats@, inkoop@, sales@", "CET/CEST (UTC+1/+2) · 08:30-17:30", "法/荷双轨关键词 + 本机 MX/SMTP 预检"),
                ("卢森堡及西欧跨境贸易商 (.lu)", "distributeur, importateur Europe", "procurement@, contact@, info@", "CET/CEST (UTC+1/+2) · 08:30-17:30", "本机 SQLite 零云端上传 + 30 封/天升温"),
            ]
            if zh
            else [
                ("France Wholesale & Brand Distributors (.fr)", "grossiste, distributeur, importateur", "achats@, commercial@, contact@", "CET/CEST (UTC+1/+2) / 08:30-17:30", "fr native search + CNIL B2B opt-out guard"),
                ("Netherlands Importers & Wholesalers (.nl)", "groothandel, distributeur, importeur", "inkoop@, verkoop@, info@", "CET/CEST (UTC+1/+2) / 08:30-17:30", "nl native search + Dutch opt-out detection"),
                ("Belgium Bilingual Distributors (.be)", "grossiste / groothandel, distributeur", "achats@, inkoop@, sales@", "CET/CEST (UTC+1/+2) / 08:30-17:30", "fr/nl dual-track search + local MX/SMTP check"),
                ("Luxembourg Cross-Border Traders (.lu)", "distributeur, importateur Europe", "procurement@, contact@, info@", "CET/CEST (UTC+1/+2) / 08:30-17:30", "Local SQLite zero-cloud + 30/day ramp"),
            ]
        )
        frnl_table_html = "".join(
            f"<tr><td><strong>{esc(r[0])}</strong></td><td><code>{esc(r[1])}</code></td><td><code>{esc(r[2])}</code></td><td>{esc(r[3])}</td><td>{esc(r[4])}</td></tr>"
            for r in frnl_matrix_rows
        )
        frnl_faqs = (
            [
                (
                    "为什么开发法国、比利时和荷兰批发商不能只用英文关键词？",
                    "法国与比荷卢地区的垂直批发商、独立品牌采购部与区域总代大多以法语（fr）或荷兰语（nl）发布产品目录与联系页。BuyerNova 原生支持含法语、荷兰语在内的 24 种检索语种，精准定位 grossiste、groothandel 等本土商事主体。",
                ),
                (
                    "向法国与比荷卢发 B2B 开发信如何兼顾 GDPR 与 CNIL 合规？",
                    "依据欧盟 GDPR 第 6(1)(f) 条与法国 CNIL 指南，B2B 触达必须与收件人公司岗位直接相关，首封写明企业信息并附清晰的退订方式。BuyerNova 将全部客户数据保存在本机 SQLite WAL（零第三方云端上传），每 10 分钟通过 IMAP 自动识别含法语与荷兰语在内的 11 语种退订回复并永久停发。",
                ),
                (
                    "跨时区发送法国、比利时、荷兰开发信如何守住高送达率？",
                    "先通过免费工具核验发件域名 SPF（RFC 7208）、DKIM（RFC 6376）与 DMARC（RFC 7489），再由本机执行语法清洗、RFC 7505 空 MX 拦截与不发 DATA 的 SMTP RCPT 核验（1,263 家海外买家实测硬退信率由 6.20% 降至 1.02%）。开启欧洲中部时间 08:30-17:30 发送窗口，30 封/天（每周 +10）保守升温，7 天硬退信超 5% 自动暂停。",
                ),
                (
                    "如果团队同时开发法国、荷兰与德国买家，规则有什么区别？",
                    "法国 CNIL 允许岗位相关的 B2B 退出制触达，而德国 UWG 第 7 条原则上要求事先明确同意。建议查阅我们的《欧洲外贸开发信 GDPR 合规与法德荷合法触达实操指南》，按目标国后缀区分触达策略。",
                ),
            ]
            if zh
            else [
                (
                    "Why do English-only searches miss French, Belgian, and Dutch B2B distributors?",
                    "Regional wholesalers, specialty importers, and brand distributors across France, Belgium, and the Netherlands publish catalogs and purchasing portals primarily in French (fr) or Dutch (nl). BuyerNova supports 24 search languages including French and Dutch so export teams surface grossiste and groothandel accounts missed by English queries.",
                ),
                (
                    "How does BuyerNova support GDPR and CNIL B2B opt-out compliance in France and Benelux?",
                    "Under GDPR Article 6(1)(f) and French CNIL guidance, B2B outreach must match the recipient's corporate role and include a transparent sender identity plus an easy opt-out. BuyerNova stores all prospect records locally in SQLite WAL (zero third-party SaaS cloud transfers) and polls IMAP every 10 minutes to suppress opt-outs automatically across 11 languages including French and Dutch.",
                ),
                (
                    "How do I protect sender reputation when emailing .fr, .be, and .nl corporate domains?",
                    "Verify SPF (RFC 7208), DKIM (RFC 6376), and DMARC (RFC 7489) first, then run local syntax checks, RFC 7505 Null MX filtering, and non-DATA SMTP RCPT verification (which cut hard bounces 6.1x from 6.20% to 1.02% across 1,263 audited domains). Deliver inside CET/CEST 08:30-17:30 weekday windows at 30/day (+10/week) with automatic 5% hard-bounce pause.",
                ),
                (
                    "How do France and Benelux outreach rules differ from neighboring Germany?",
                    "While France (CNIL) permits role-relevant B2B opt-out outreach, Germany (UWG Section 7) generally requires prior express consent outside existing customer relationships. Review our GDPR Compliant EU Buyer Research Guide before queuing mixed European campaigns.",
                ),
            ]
        )
        frnl_faq_html = "".join(
            f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>'
            for q, a in frnl_faqs
        )
        frnl_sol_body = f"""
    <!-- kb:BN-F-0001 BN-F-0014 BN-F-0017 BN-F-0019 BN-F-0021 BN-F-0032 BN-F-0040 BN-F-0048 BN-F-0053 BN-F-0055 BN-F-0062 BN-F-0065 BN-F-0070 BN-F-0071 BN-F-0076 BN-F-0082 BN-F-0123 BN-F-0148 BN-F-0202 -->
    <section class="hero">
      <div class="container">
        <div class="eyebrow">🇫🇷🇧🇪🇳🇱 {'法国与比荷卢 B2B 方案 · 更新于 ' + LASTMOD_TOKEN + ' · 作者：Hugo He' if zh else 'FRANCE &amp; BENELUX FR / NL PLAYBOOK · Updated ' + LASTMOD_TOKEN + ' · By Hugo He'}</div>
        <h1>{'法国、比利时与荷兰 B2B 经销商开发与本地出口 CRM 方案' if zh else 'France, Belgium &amp; Netherlands B2B Distributor Outreach &amp; Local Export CRM'}</h1>
        <p class="hero-sub">{'面向出口法国（.fr）、比利时（.be）与荷兰（.nl）的制造工厂与外贸团队。BuyerNova 作为本地优先外贸买家研究与出口 CRM，原生支持法语（fr）与荷兰语（nl）等 24 种语种检索、本机 MX/SMTP 核验、CET/CEST 08:30-17:30 窗口 30 封/天（每周 +10）保守升温、11 语种退订自动压制，全部客户档案留存在本机 <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener">SQLite WAL</a>。' if zh else 'Effective France, Belgium, and Netherlands B2B distributor outreach combines native French (fr) and Dutch (nl) buyer research with local MX/SMTP verification, CET/CEST 08:30-17:30 pacing, and GDPR/CNIL opt-out discipline. BuyerNova is a Local-First B2B Buyer Research &amp; Export CRM supporting 24 search languages, <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a>/<a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a> authentication gates, 30/day (+10/week) corporate SMTP pacing, 5% hard-bounce auto-pause, and local <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener">SQLite WAL</a> CRM vaults.'}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary btn-lg" href="{pfx}/download">{'⬇️ 免费下载桌面端（免码试搜 3 次）' if zh else '⬇️ Free Download (3 Sandbox Searches)'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/tools/domain-health-checker">{'🔍 发信前免费检测 SPF/DKIM/DMARC' if zh else '🔍 Check Domain SPF/DKIM/DMARC'}</a>
          <a class="btn btn-secondary btn-lg" href="{pfx}/docs/gdpr-compliant-b2b-buyer-research-europe-guide">{'⚖️ 查看欧洲 GDPR 合规实操指南' if zh else '⚖️ Read EU GDPR Compliance Guide'}</a>
        </div>
      </div>
    </section>

    {trust_strip_html(zh)}

    <section class="section" id="frnl-market-matrix">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🇪🇺 {'法语与荷兰语母语开发参数矩阵' if zh else 'FRANCE &amp; BENELUX NATIVE DISCOVERY MATRIX'}</div>
          <h2>{'法国、荷兰、比利时与卢森堡 B2B 批发商开发对照表' if zh else 'France, Netherlands, Belgium &amp; Luxembourg Distributor Matrix'}</h2>
          <p>{'结合 <a href="https://www.cnil.fr/en/home" target="_blank" rel="noopener">CNIL</a> 商务邮箱合规要求与 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a> / <a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">RFC 6376</a> / <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a> 邮件认证标准，按国家后缀、本土采购词与欧洲中部时区精准推进。' if zh else 'Aligned with <a href="https://www.cnil.fr/en/home" target="_blank" rel="noopener">CNIL</a> B2B outreach expectations and <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a> / <a href="https://datatracker.ietf.org/doc/html/rfc6376" target="_blank" rel="noopener">RFC 6376</a> / <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489</a> authentication standards across Western European corporate mail servers.'}</p>
        </div>
        <figure id="frnl-workflow-diagram" style="margin:0 0 24px;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 840 175" width="840" height="175" style="display:block;width:100%;height:auto" role="img" aria-label="{'法国与比荷卢 B2B 买家开发流程图：法语/荷兰语母语检索、本机 MX/SMTP 核验、CET 商务窗口 30 封/天直发与 10 分钟自动退订压制' if zh else 'France and Benelux B2B distributor workflow: fr/nl native search, local MX/SMTP check, CET 30/day direct SMTP ramp, and 10-minute opt-out suppression'}">
            <rect x="10" y="18" width="190" height="138" rx="12" fill="#eff6ff" stroke="#2563eb" stroke-width="1.4"/>
            <text x="105" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'1. 法/荷母语检索' if zh else '1. fr / nl Native Search'}</text>
            <text x="105" y="72" text-anchor="middle" font-size="11" fill="#334155">{'覆盖 .fr / .be / .nl / .lu' if zh else 'Target .fr / .be / .nl / .lu'}</text>
            <text x="105" y="94" text-anchor="middle" font-size="11" fill="#334155">{'grossiste &amp; groothandel' if zh else 'grossiste &amp; groothandel'}</text>
            <text x="105" y="116" text-anchor="middle" font-size="11" fill="#1d4ed8">{'24 语种原生母语词库' if zh else '24 native languages'}</text>
            <line x1="200" y1="87" x2="220" y2="87" stroke="#2563eb" stroke-width="2"/>
            <polygon points="220,82 230,87 220,92" fill="#2563eb"/>
            <rect x="230" y="18" width="190" height="138" rx="12" fill="#f0fdf4" stroke="#16a34a" stroke-width="1.4"/>
            <text x="325" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'2. 本机 MX/SMTP 核验' if zh else '2. Local MX/SMTP Gate'}</text>
            <text x="325" y="72" text-anchor="middle" font-size="11" fill="#334155">{'RFC 7505 空 MX 拦截' if zh else 'RFC 7505 Null MX filter'}</text>
            <text x="325" y="94" text-anchor="middle" font-size="11" fill="#334155">{'不发 DATA 的 RCPT 预检' if zh else 'Non-DATA RCPT verify'}</text>
            <text x="325" y="116" text-anchor="middle" font-size="11" fill="#15803d">{'实测硬退信率 1.02%' if zh else '1.02% audited bounce rate'}</text>
            <line x1="420" y1="87" x2="440" y2="87" stroke="#16a34a" stroke-width="2"/>
            <polygon points="440,82 450,87 440,92" fill="#16a34a"/>
            <rect x="450" y="18" width="180" height="138" rx="12" fill="#fffbeb" stroke="#d97706" stroke-width="1.4"/>
            <text x="540" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'3. CET 窗口温和直发' if zh else '3. CET Window Pacing'}</text>
            <text x="540" y="72" text-anchor="middle" font-size="11" fill="#334155">{'08:30-17:30 欧洲工作日' if zh else '08:30-17:30 CET weekdays'}</text>
            <text x="540" y="94" text-anchor="middle" font-size="11" fill="#334155">{'30 封/天 (+10/周)' if zh else '30/day (+10/week) ramp'}</text>
            <text x="540" y="116" text-anchor="middle" font-size="11" fill="#b45309">{'超 5% 退信自动暂停' if zh else '5% hard-bounce pause'}</text>
            <line x1="630" y1="87" x2="650" y2="87" stroke="#d97706" stroke-width="2"/>
            <polygon points="650,82 660,87 650,92" fill="#d97706"/>
            <rect x="660" y="18" width="170" height="138" rx="12" fill="#faf5ff" stroke="#7c3aed" stroke-width="1.4"/>
            <text x="745" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">{'4. 本地 CRM 与退订' if zh else '4. Local CRM &amp; Opt-Out'}</text>
            <text x="745" y="72" text-anchor="middle" font-size="11" fill="#334155">{'法/荷退订 10 分钟停发' if zh else 'fr/nl 10-min suppression'}</text>
            <text x="745" y="94" text-anchor="middle" font-size="11" fill="#334155">{'本机 SQLite WAL 留档' if zh else 'Local SQLite WAL vault'}</text>
            <text x="745" y="116" text-anchor="middle" font-size="11" fill="#6d28d9">{'零第三方云端上传' if zh else 'Zero cloud sub-processors'}</text>
          </svg>
          <figcaption>{'法国与比荷卢本地优先外贸开发四步架构图。' if zh else 'Four-stage local-first outreach architecture for France, Belgium, and the Netherlands.'}</figcaption>
        </figure>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>{'目标市场与后缀' if zh else 'Market &amp; ccTLD'}</th>
                <th>{'推荐母语商事词' if zh else 'Native Commercial Terms'}</th>
                <th>{'常见采购职能邮箱' if zh else 'Common Role Mailboxes'}</th>
                <th>{'欧洲发送窗口' if zh else 'CET/CEST Window'}</th>
                <th>{'核心合规与送达配置' if zh else 'Compliance &amp; Pacing Setup'}</th>
              </tr>
            </thead>
            <tbody>{frnl_table_html}</tbody>
          </table>
        </div>
        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.28);background:rgba(16,185,129,0.04)">
          <p style="margin:0;font-size:13.5px;color:var(--muted)">{'延伸方案与免费工具：' if zh else 'Related hubs &amp; free tools: '}<a href="{pfx}/solutions">{'外贸解决方案总览' if zh else 'Export Solutions Hub'}</a> · <a href="{pfx}/solutions/dach-b2b-distributor-outreach">{'德语区 DACH 经销商开发方案' if zh else 'DACH Distributor Outreach'}</a> · <a href="{pfx}/solutions/europe-b2b-importer-discovery">{'欧洲 6 国进口商开发方案' if zh else 'Europe Importer Discovery'}</a> · <a href="{pfx}/docs/gdpr-compliant-b2b-buyer-research-europe-guide">{'欧洲 GDPR 合规开发指南' if zh else 'GDPR Compliant EU Buyer Research Guide'}</a> · <a href="{pfx}/tools/send-time-window-planner">{'跨时区发信窗口计算器' if zh else 'Global Send-Time Window Planner'}</a> · <a href="{pfx}/tools/ramp-up-calculator">{'安全养号计算器' if zh else 'Safe Ramp-Up Calculator'}</a> · <a href="{pfx}/security">{'本地安全架构' if zh else 'Local Security Architecture'}</a> · <a href="{pfx}/pricing">{'查看一次性年卡价格' if zh else 'Flat Annual Pricing'}</a></p>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:12px" id="frnl-faq">
      <div class="container prose" style="max-width:900px">
        <div class="section-head" style="margin-bottom:24px">
          <div class="eyebrow">❓ {'法国与比荷卢开发常见问题' if zh else 'FRANCE &amp; BENELUX FAQ'}</div>
          <h2>{'关于法荷母语检索、CNIL/GDPR 合规与 CET 窗口发送的 4 个问题' if zh else 'Four Practical Questions on France &amp; Benelux B2B Distributor Outreach'}</h2>
        </div>
        {frnl_faq_html}
      </div>
    </section>"""

        frnl_sol_graph = [
            software_schema,
            {
                "@type": "Article",
                "headline": "法国、比利时与荷兰 B2B 经销商开发与本地出口 CRM 方案" if zh else "France, Belgium & Netherlands B2B Distributor Outreach & Local Export CRM",
                "author": {"@type": "Person", "name": brand["founderName"], "url": f"{site_url}{pfx}/about"},
                "publisher": {"@id": f"{site_url}/#organization"},
                "datePublished": "2026-12-15T00:00:00+08:00",
                "dateModified": f"{LASTMOD_TOKEN}T00:00:00+08:00",
                "image": f"{site_url}/assets/og-cover.png",
                "mainEntityOfPage": frnl_sol_url,
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "解决方案" if zh else "Solutions", "item": f"{site_url}{pfx}/solutions"},
                    {"@type": "ListItem", "position": 3, "name": "法国与比荷卢经销商开发" if zh else "France & Benelux B2B Distributors", "item": frnl_sol_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in frnl_faqs
                ],
            },
        ]

        write_page(
            "/solutions/france-benelux-b2b-distributor-research",
            zh,
            (
                f"法国比利时荷兰 B2B 经销商开发与本地 CRM 方案 | {bname}"
                if zh
                else f"France & Benelux B2B Distributor Outreach | {bname}"
            ),
            (
                "面向法国（.fr）、比利时（.be）与荷兰（.nl）进口商的法/荷母语研究、CNIL/GDPR 合规护栏、CET 窗口 30 封/天升温与本机 SQLite CRM。"
                if zh
                else "France, Belgium, and Netherlands B2B distributor outreach with native fr/nl search, CNIL/GDPR opt-out hygiene, CET 30/day ramp, and local SQLite CRM."
            ),
            frnl_sol_body,
            frnl_sol_graph,
            active_nav="solutions",
        )

        # 4. GITHUB & OPEN-SOURCE HUB: /open-source
        oss_body = f"""
    <section class="section">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⭐ GitHub Official Binary Feed & Open-Source Tools</div>
          <h1>{'GitHub 官方安全安装包分发 & 开源工具中心' if zh else 'GitHub Official Installer Feed & Open-Source Hub'}</h1>
          <p>{'BuyerNova 采用商业软件标准「核心源码私有保护 + 独立公开发行库（buyer-radar-releases）免登录高速下载 + SHA-256 哈希校验」架构，同时开源发布已上架 Chrome / Edge 双官方商店的 SEO & GEO Auditor v3.2 浏览器扩展、CLI 与 7 工具 MCP Server。' if zh else 'BuyerNova distributes CI-verified macOS and Windows x64 desktop installers with public SHA-256 checksums through our login-free GitHub Releases feed, alongside our MIT open-source SEO & GEO Auditor v3.2 live on Chrome Web Store and Microsoft Edge Add-ons plus a 7-tool MCP Server.'}</p>
        </div>
        <div class="card" style="margin-bottom:24px;border:1.5px solid var(--accent);background:linear-gradient(135deg,rgba(14,165,233,0.10),rgba(15,23,42,0.75))">
          <span class="card-badge">{'🚀 开源旗舰 · LIVE ON CHROME & EDGE + 7-TOOL MCP SERVER' if zh else '🚀 FLAGSHIP OSS · LIVE ON CHROME & EDGE + 7-TOOL MCP SERVER'}</span>
          <h2 style="margin-top:8px">{'SEO & GEO Auditor v3.2（Chrome / Edge 官方商店插件 + 7 工具 MCP Server）' if zh else 'SEO & GEO Auditor v3.2 (Chrome & Edge Store Extension + 7-Tool MCP Server)'}</h2>
          <p>{'MIT 开源零依赖 SEO 与 AI 搜索（GEO）体检工具包，100% 本地运行不上传网页内容。支持 Chrome Web Store 与 Microsoft Edge Add-ons 双官方商店一键安装（中英双语）、npx 命令行整站扫描，以及专为 Claude Code / Cursor / Codex 等 AI 编程代理打造的 7 工具 stdio MCP Server。' if zh else 'Zero-dependency MIT toolkit for traditional SEO and AI search (GEO) audits, executing 100% locally with zero page uploads. Available live on both Chrome Web Store and Microsoft Edge Add-ons (EN/ZH), via npx CLI for whole-site crawls, and as a 7-tool stdio MCP Server for AI coding agents.'}</p>
          <ul class="check-list">
            <li>{'双官方商店已上线：Chrome Web Store 与 Microsoft Edge Add-ons 免费一键安装，即开即查单页或整站（10–100 页）。' if zh else 'Live on both official stores: install free from Chrome Web Store or Microsoft Edge Add-ons to audit single pages or whole sites (10–100 pages).'}</li>
            <li>{'7 工具 MCP Server：向 AI 代理直接暴露单页体检、整站爬取、AI 爬虫 robots.txt 检查、Schema.org 校验、多语种 hreflang 检测与修复补丁生成能力。' if zh else '7-tool MCP Server: exposes page audits, whole-site crawls, AI-crawler robots.txt verification, Schema.org validation, hreflang checks, and copy-paste fix snippets directly to AI agents.'}</li>
            <li>{'按 Google 与 Microsoft Bing 13 项官方规范评分，直接输出可执行代码补丁与 30 天 AI 可见度增长清单。' if zh else 'Scores against 13 official Google and Microsoft Bing standards with copy-paste code patches and a 30-day AI visibility checklist.'}</li>
          </ul>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:14px">
            <a class="btn btn-primary btn-sm" href="https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">{'安装 Chrome 官方商店版 v3.2 ↗' if zh else 'Add to Chrome (v3.2 Live) ↗'}</a>
            <a class="btn btn-secondary btn-sm" href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn" target="_blank" rel="noopener">{'安装 Microsoft Edge 商店版 ↗' if zh else 'Add to Microsoft Edge ↗'}</a>
            <a class="btn btn-secondary btn-sm" href="https://github.com/Alexanderhe1212/open-backlink-kit" target="_blank" rel="noopener">{'GitHub 源码 / CLI / 7-Tool MCP ↗' if zh else 'GitHub Source / CLI / 7-Tool MCP ↗'}</a>
          </div>
        </div>
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">PUBLIC RELEASE FEED · v{esc(dl['latestVersion'])}</span>
            <h2>BuyerNova Official Installers (Win &amp; macOS)</h2>
            <p>{'无需注册或登录 GitHub 即可下载；每次发版都经过自动化回归测试与密钥防泄漏检查，并附带 SHA-256 校验文件。' if zh else 'Login-free downloads built by automated CI for macOS and Windows x64, with automated regression tests and SHA-256 checksums.'}</p>
            <div style="display:flex;gap:10px;flex-wrap:wrap">
              <a class="btn btn-primary btn-sm" href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener">Windows x64 (.zip) ↗</a>
              <a class="btn btn-secondary btn-sm" href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener">macOS (.dmg) ↗</a>
              <a class="btn btn-secondary btn-sm" href="{esc(dl['checksumsUrl'])}" target="_blank" rel="noopener">SHA256SUMS.txt ↗</a>
            </div>
          </div>
          <div class="card">
            <span class="card-badge">OPEN-SOURCE ECOSYSTEM</span>
            <h2>{'面向全球开发者的开源外贸组件计划' if zh else 'Open-Source Trade & AI Engineering Kits'}</h2>
            <ul class="check-list">
              <li>{'seo-geo-auditor（MIT）：Chrome/Edge 官方商店插件 + npx CLI + 7 工具 MCP Server' if zh else 'seo-geo-auditor (MIT): Chrome & Edge Store extension + npx CLI + 7-tool MCP Server'}</li>
              <li>{'b2b-multilingual-glossary：24 国外贸高频母语商业词裂变子集' if zh else 'b2b-multilingual-glossary: Idiomatic B2B search terms across 24 languages'}</li>
              <li>{'storefront-dna-check：识别真独立站买家 vs 媒体盘点水文检测器' if zh else 'storefront-dna-check: Detect real e-commerce/B2B sites vs. listicle blogs'}</li>
              <li>{'cbm-chargeable-weight：外箱 CBM 与空海运体积重/实重核验 CLI' if zh else 'cbm-chargeable-weight: Master-carton CBM & volumetric freight calculator'}</li>
            </ul>
            <a class="btn btn-secondary btn-sm" href="{esc(brand['buyerRadarRepoUrl'])}" target="_blank" rel="noopener">{'查看公开 GitHub 发行库 →' if zh else 'View Public GitHub Releases →'}</a>
          </div>
        </div>
        <div class="card" style="margin-top:24px">
          <span class="card-badge">{'SECURITY & VERIFICATION' if not zh else '安全与完整性校验'}</span>
          <h2>{'如何在安装前核验 SHA-256 哈希值' if zh else 'How to Verify Installer SHA-256 Checksums Before Installing'}</h2>
          <p>{'每个正式版本在发布到 GitHub Releases 之前，都会通过自动化回归测试与密钥防泄漏检查，并同步生成公开的 SHA256SUMS.txt 清单。下载完成后，您可以直接在本地终端比对文件指纹，确认安装包未经任何第三方篡改。' if zh else 'Every production release passes automated regression tests and secret-leak checks before publishing to GitHub Releases alongside a public SHA256SUMS.txt manifest. After downloading, compare the local file digest in your terminal to confirm the binary matches our official build.'}</p>
          <ul class="check-list">
            <li><strong>macOS (Terminal):</strong> <code>shasum -a 256 BuyerNova-*.dmg</code></li>
            <li><strong>Windows (PowerShell):</strong> <code>Get-FileHash BuyerNova-*.zip -Algorithm SHA256</code></li>
            <li>{'将终端输出的 64 位哈希值与官方 SHA256SUMS.txt 中对应条目逐字核对；如需查看版本更新记录或免费在线工具，请访问更新日志与工具中心。' if zh else 'Match the 64-character hex digest against the corresponding line in SHA256SUMS.txt. Review release notes or explore our browser-based utilities below.'}</li>
          </ul>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:12px">
            <a class="btn btn-secondary btn-sm" href="{pfx}/changelog">{'查看完整更新日志 →' if zh else 'Read Official Changelog →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/products/buyer-radar">{'查看 BuyerNova 产品详情 →' if zh else 'Explore BuyerNova Desktop →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/tools">{'使用免费外贸在线工具 →' if zh else 'Open Free B2B Tools →'}</a>
          </div>
        </div>
      </div>
    </section>"""

        write_page(
            "/open-source",
            zh,
            f"{'GitHub 开源生态与官方安全安装包下载中心' if zh else 'GitHub Open-Source Hub & Verified Downloads'} | {bname}",
            (
                f"免登录下载 {bname} 在 GitHub 发布的 Windows/macOS 官方安装包（含 SHA-256 校验）与开源外贸工具计划。"
                if zh
                else f"Download verified macOS and Windows releases with SHA-256 checksums and explore open-source B2B utilities by {bname} on GitHub."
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
          <div class="eyebrow">💎 {'先免码试搜 3 次 · 再选 24h 体验卡或年卡' if zh else '3 FREE SANDBOX SEARCHES · THEN A 24H PASS OR ANNUAL PLAN'}</div>
          <h1>{'BuyerNova 价格方案：透明一次性商业授权' if zh else 'BuyerNova Pricing: Transparent One-Time Plans'}</h1>
          <p>{'BuyerNova 价格方案采用透明一次性付费、无自动续费：支持通过 Creem 在线结账（支付宝 Alipay / Apple Pay / Google Pay / 信用卡），付款后 3 秒内自动生成 BNO 激活口令。所有正式版均可导出 CSV/Excel 客户档案，数据存本机 SQLite，并含每年 2–5 次免费换电脑。' if zh else 'BuyerNova pricing uses transparent one-time plans with zero automatic renewal. Pay online via Creem (Alipay, Apple Pay, Google Pay, or Card) and receive your automated BNO activation pass within 3 seconds. Every Pro &amp; Team license exports CSV/Excel, stores data in local SQLite, and includes 2–5 free annual PC transfers.'}</p>
          <div style="margin-top:16px;display:flex;gap:10px;flex-wrap:wrap;justify-content:center">
            <a class="btn btn-primary btn-sm" href="{pfx}/download">⬇️ {'先免费下载（含 3 次免码试搜）→' if zh else 'Free Download (3 Sandbox Searches) →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/activate?plan=trial">⚡ {'¥39 开通 24h 体验卡（48h 全额抵扣）→' if zh else 'Try 24-Hour Pass ($9, Full 48h Credit) →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/security">🔒 {'查看本地优先数据安全架构 →' if zh else 'Local-First Security Architecture →'}</a>
          </div>
        </div>
        {trust_strip_html(zh)}
        <div class="plan-matcher" id="planMatcher" data-lang="{'zh' if zh else 'en'}">
          <div class="plan-matcher-head">
            <div>
              <span class="plan-matcher-eyebrow">⚡ {'10 秒方案匹配 · 按需高亮' if zh else '10-SECOND PLAN MATCHER'}</span>
              <h2 class="plan-matcher-title">{'按当前外贸节奏快速选型' if zh else 'Pick Your Export Workflow'}</h2>
            </div>
            <p class="plan-matcher-sub">{'点击最贴近你的场景，下方卡片即时高亮对应授权与一次性价格。' if zh else 'Choose the workflow closest to your desk to highlight the right one-time license below.'}</p>
          </div>
          <div class="plan-matcher-grid" role="group" aria-label="{'外贸场景选型' if zh else 'Export workflow scenarios'}">
            <button type="button" class="plan-matcher-btn active" data-scenario="test" aria-pressed="true">
              <span class="plan-matcher-scent" data-scent-usd="$9 · 24h Pass" data-scent-cny="¥39 · 24h 体验卡">{'¥39 · 24h 体验卡' if zh else '$9 · 24h Pass'}</span>
              <span class="plan-matcher-btn-title">{'先用真实产品词实测一个市场' if zh else 'Verify one market first'}</span>
              <span class="plan-matcher-btn-desc">{'装在自己电脑跑满 24 小时，验证 24 国母语买家与联系方式质量。' if zh else 'Test 24-language buyer research on your own product keywords for 24 hours.'}</span>
            </button>
            <button type="button" class="plan-matcher-btn" data-scenario="solo" aria-pressed="false">
              <span class="plan-matcher-scent" data-scent-usd="$29 · 30-Day Pass" data-scent-cny="¥199 · 30 天月卡">{'¥199 · 30 天月卡' if zh else '$29 · 30-Day Pass'}</span>
              <span class="plan-matcher-btn-title">{'外贸 SOHO / 个人每周持续开发' if zh else 'Solo weekly buyer outreach'}</span>
              <span class="plan-matcher-btn-desc">{'按月灵活推进每周找客、本机 CRM 跟进与 CSV/Excel 导出。' if zh else 'Run steady weekly research, local CRM follow-ups, and CSV/Excel exports.'}</span>
            </button>
            <button type="button" class="plan-matcher-btn" data-scenario="team" aria-pressed="false">
              <span class="plan-matcher-scent" data-scent-usd="$199 Pro · $499 Team" data-scent-cny="¥1,280 年卡 · ¥2,980 团队版">{'¥1,280 年卡 · ¥2,980 团队版' if zh else '$199 Pro · $499 Team'}</span>
              <span class="plan-matcher-btn-title">{'全年外贸开发或多人业务团队' if zh else 'Year-round desk or 5-seat team'}</span>
              <span class="plan-matcher-btn-desc">{'全年高频找客与本地 SQLite 资产沉淀，支持多席位独立邮箱与免费换机。' if zh else 'Full-year Local-First B2B Buyer Research &amp; Export CRM with free PC transfers.'}</span>
            </button>
          </div>
          <div class="plan-matcher-result" id="planMatcherResult" aria-live="polite">
            <div class="plan-matcher-result-copy">
              <span class="plan-matcher-badge" id="planMatcherBadge">{'推荐方案：24 小时极速实战体验卡 · ¥39（48h 升年卡全额抵扣）' if zh else 'MATCHED: 24-HOUR LIVE SPRINT PASS · $9 (CREDITED WITHIN 48H)'}</span>
              <p class="plan-matcher-reason" id="planMatcherReason">{'适合首次真机验证：用自己的真实产品词实测 24 国母语买家研究，含最多 25 封发信测试（遵循 30 封/天起、每周 +10 预热节奏与 5% 硬退信自动暂停），48 小时内升专业年卡全额抵扣 ¥39。' if zh else 'Best for a first-time test on your own keywords across 24 languages before committing. Includes up to 25 live test emails using our 30/day (+10/week) warm-up ramp and 5% hard-bounce auto-pause, with 100% of your $9 credited toward Pro Annual within 48h.'}</p>
            </div>
            <div class="plan-matcher-actions">
              <a class="btn btn-primary btn-sm" id="planMatcherPrimaryCta" href="{pfx}/activate?plan=trial" data-direct-checkout="trial">{'⚡ 开通 24h 体验卡（¥39）→' if zh else '⚡ Start 24-Hour Pass ($9) →'}</a>
              <a class="btn btn-secondary btn-sm" id="planMatcherTeamCta" href="{pfx}/activate?plan=team" data-direct-checkout="team" hidden>{'🏢 开通 5 席团队版（¥2,980/年）→' if zh else '🏢 Activate 5-Seat Team ($499/yr) →'}</a>
              <a class="btn btn-secondary btn-sm" id="planMatcherJumpLink" href="#trial">{'查看下方方案详情 ↓' if zh else 'Inspect plan below ↓'}</a>
            </div>
          </div>
        </div>
        <h2 style="text-align:center;font-size:22px;margin:28px 0 14px">{'对比授权方案与价格' if zh else 'Compare License Plans and Pricing'}</h2>
        <div class="billing-toggle-bar">
          <div class="seg-group">
            <button type="button" class="seg-btn active" data-cycle="annual">{'年付省 46%（主推 · 含换机保障）' if zh else 'Annual Billing (Save 43%)'}</button>
            <button type="button" class="seg-btn" data-cycle="monthly">{'30 天卡（一次性）' if zh else '30-Day Pass'}</button>
          </div>
          <div class="seg-group">
            <button type="button" class="seg-btn {'active' if zh else ''}" data-currency="CNY">CNY (¥ 人民币)</button>
            <button type="button" class="seg-btn {'' if zh else 'active'}" data-currency="USD">USD ($ 美金)</button>
          </div>
        </div>
        <div class="pricing-grid">{pricing_cards_html(zh)}</div>

        <div class="card" id="why-local-first-pays" style="margin-top:24px;border:1px solid rgba(37,99,235,0.22);background:linear-gradient(180deg,rgba(37,99,235,0.03),rgba(16,185,129,0.03))">
          <!-- kb:BN-F-0007 BN-F-0014 BN-F-0017 BN-F-0018 BN-F-0019 BN-F-0021 BN-F-0041 BN-F-0048 BN-F-0049 BN-F-0050 -->
          <span class="card-badge">{'💡 价值核算 · 本地优先 vs 按席位云端 SaaS' if zh else '💡 VALUE EQUATION · LOCAL-FIRST VS CLOUD PER-SEAT SAAS'}</span>
          <h2 style="margin:8px 0 8px;font-size:22px">{'为什么本地优先一次性授权比按席位云端 SaaS 更划算' if zh else 'Why Local-First Pays for Itself vs Cloud Per-Seat SaaS'}</h2>
          <p style="margin:0 0 16px;color:var(--muted);font-size:14.5px">{'按公开定价核算，本地桌面授权把“重复订阅费、客户资产流失风险与发件域名风险”一次压到最低。' if zh else 'Compare published flat-rate local licensing against recurring cloud seats on total cost of ownership, customer-file sovereignty, and domain protection.'}</p>
          <div class="bento-grid" style="margin-top:0">
            <div class="card" style="margin:0;background:var(--surface)">
              <span class="card-badge">01 · {'无按席位续费税' if zh else 'ZERO PER-SEAT TAX'}</span>
              <h3 style="margin:8px 0 6px;font-size:16.5px">{'单机 ¥1,280/年，5 席团队仅 ¥2,980/年' if zh else '$199/yr Solo or $499/yr for 5 Seats'}</h3>
              <p style="margin:0;color:var(--muted);font-size:14px">{'一次性年费涵盖 24 语种买家研究、本地校验与外贸 CRM，无自动续费、无月度查询积分扣费，5 人团队单席位约 US$99/年。' if zh else 'One flat annual payment covers 24-language buyer research, local verification, and export CRM with zero auto-renewal and zero per-contact credit metering (~$99/seat/yr on Team).'} <a href="{pfx}/docs/export-crm-3-year-tco-local-vs-cloud">{'查看 3 年 TCO 测算 →' if zh else 'See 3-Year TCO Math →'}</a></p>
            </div>
            <div class="card" style="margin:0;background:var(--surface)">
              <span class="card-badge">02 · {'本机 SQLite 主权' if zh else 'LOCAL SQLITE OWNERSHIP'}</span>
              <h3 style="margin:8px 0 6px;font-size:16.5px">{'客户库、报价单与授权码永不上云' if zh else 'Buyer Lists &amp; Keys Never Leave Your Disk'}</h3>
              <p style="margin:0;color:var(--muted);font-size:14px">{'买家档案与附件存入本机 SQLite WAL，正式版支持随时导出 CSV/Excel；邮箱凭证经 macOS 钥匙串或 Windows DPAPI 本机加密，离职换机不丢客户资产。' if zh else 'Buyer profiles and quote vaults live in local SQLite WAL with CSV/Excel export on Pro and Team, while mailbox credentials stay in macOS Keychain or Windows DPAPI.'} <a href="{pfx}/security">{'查看安全架构 →' if zh else 'Inspect Security →'}</a></p>
            </div>
            <div class="card" style="margin:0;background:var(--surface)">
              <span class="card-badge">03 · {'自有企业邮护域' if zh else 'DIRECT MAILBOX SAFETY'}</span>
              <h3 style="margin:8px 0 6px;font-size:16.5px">{'30 封/天保守升温 + 5% 硬退信暂停' if zh else '30/Day Ramp-Up + 5% Bounce Auto-Pause'}</h3>
              <p style="margin:0;color:var(--muted);font-size:14px">{'直连公司自有企业邮 SMTP/IMAP，不走云端共享池，发信前执行 5 道门禁校验并按 30 封/天（每周 +10）升温，硬退信达 5% 自动暂停护域。' if zh else 'Sends directly through your own corporate SMTP/IMAP with 5-gate pre-send checks, 30/day (+10/week) conservative warm-up, and automatic 5% hard-bounce pause.'} <a href="{pfx}/tools">{'免费检测域名 →' if zh else 'Check Your Domain →'}</a></p>
            </div>
          </div>
          <div style="margin-top:16px;padding:14px 16px;border-radius:12px;border:1px solid rgba(14,165,233,0.3);background:rgba(14,165,233,0.06);display:flex;gap:14px;align-items:center;justify-content:space-between;flex-wrap:wrap">
            <div style="flex:1 1 280px;min-width:0">
              <strong style="display:block;font-size:14.5px;margin-bottom:4px">{'⚡ 还不确定是否适合您的行业？先用 ¥39（$9）24 小时体验卡实测，48 小时内升年卡全额抵扣' if zh else '⚡ Want to Test on Your Own Keywords First? $9 (¥39) 24h Sprint Pass Credits in Full Within 48h'}</strong>
              <span style="font-size:13.5px;color:var(--muted)">{'每台 Mac/Windows 先享 3 次免费免码试搜；再花 ¥39（$9）开通 24 小时真机实战（含最多 25 封真实发信测试），48 小时内升级专业年卡联系客服即可全额抵扣 ¥39（$9）。' if zh else 'Start with 3 free sandbox searches on Mac or Windows, then run 24 hours of live research plus up to 25 test emails for $9 (¥39, 1x per machine). Upgrade to Pro Annual within 48 hours and contact support to apply 100% of your $9 toward the license.'}</span>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              <a class="btn btn-primary btn-sm" href="{pfx}/activate?plan=trial" data-direct-checkout="trial">{'⚡ ¥39 开通 24h 体验卡 →' if zh else '⚡ Start $9 24h Sprint Pass →'}</a>
              <a class="btn btn-secondary btn-sm" href="{pfx}/download">{'⬇️ 先免费试搜 3 次' if zh else '⬇️ 3 Free Sandbox Searches'}</a>
            </div>
          </div>
        </div>

        <figure id="tier-cost-comparison" style="margin:24px 0 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <!-- kb:BN-F-0014 BN-F-0017 BN-F-0018 BN-F-0019 BN-F-0020 BN-F-0021 -->
          <svg viewBox="0 0 840 230" width="840" height="230" style="display:block;width:100%;height:auto" role="img" aria-label="{'BuyerNova 四档透明授权与单席位年化成本可视化对比图' if zh else 'BuyerNova Transparent Licensing Tiers and Annual Cost-per-Seat Visual Comparison'}">
            <rect x="8" y="8" width="528" height="214" rx="12" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
            <text x="24" y="34" font-size="13" font-weight="700" fill="#0f172a">{'各档授权一次性价格与单席位成本对比（零自动续费）' if zh else 'One-Time Licensing Tiers &amp; Per-Seat Cost Comparison (Zero Auto-Renewal)'}</text>

            <text x="24" y="70" font-size="11.5" font-weight="600" fill="#334155">{'免费桌面沙盒' if zh else 'Free Desktop Sandbox'}</text>
            <rect x="176" y="56" width="12" height="20" rx="4" fill="#94a3b8"/>
            <text x="196" y="70" font-size="11.5" font-weight="700" fill="#475569">{'¥0 / $0 · 新机免码试搜 3 次' if zh else '$0 / ¥0 · 3 No-Key Searches'}</text>

            <text x="24" y="110" font-size="11.5" font-weight="600" fill="#334155">{'24 小时体验卡' if zh else '24-Hour Sprint Pass'}</text>
            <rect x="176" y="96" width="32" height="20" rx="4" fill="#0ea5e9"/>
            <text x="216" y="110" font-size="11.5" font-weight="700" fill="#0369a1">{'¥39 / $9 · 48h 升年卡全额抵扣' if zh else '$9 / ¥39 · 100% Credited (48h)'}</text>

            <text x="24" y="150" font-size="11.5" font-weight="600" fill="#334155">{'专业出海年卡 (1 席)' if zh else 'Pro Annual (1 Seat)'}</text>
            <rect x="176" y="136" width="210" height="20" rx="4" fill="#2563eb"/>
            <text x="394" y="150" font-size="11.5" font-weight="700" fill="#1d4ed8">{'¥1,280/年 ($199/席)' if zh else '$199/seat/yr (¥1,280)'}</text>

            <text x="24" y="190" font-size="11.5" font-weight="600" fill="#334155">{'团队版 5 席 (单席)' if zh else '5-Seat Team (Per Seat)'}</text>
            <rect x="176" y="176" width="105" height="20" rx="4" fill="#10b981"/>
            <text x="289" y="190" font-size="11.5" font-weight="700" fill="#047857">{'约 ¥596/席 ($99/席 · 总 ¥2,980)' if zh else '~$99/seat/yr ($499 for 5 seats)'}</text>

            <rect x="548" y="8" width="284" height="214" rx="12" fill="#f0fdf4" stroke="#10b981" stroke-width="1.2"/>
            <text x="566" y="34" font-size="13" font-weight="700" fill="#065f46">{'核心授权保障与资产归属' if zh else 'Verified Licensing Guarantees'}</text>
            <text x="566" y="64" font-size="11.5" fill="#0f172a">{'✓ 一次性付款，绝无隐藏循环扣费' if zh else '✓ One-time payment, zero auto-renewal'}</text>
            <text x="566" y="90" font-size="11.5" fill="#0f172a">{'✓ Creem 结账 3 秒自动生成 BNO 口令' if zh else '✓ 3-second automated Creem key delivery'}</text>
            <text x="566" y="116" font-size="11.5" fill="#0f172a">{'✓ 数据存本机 SQLite，随时导出 CSV' if zh else '✓ Local SQLite disk + CSV/Excel export'}</text>
            <text x="566" y="142" font-size="11.5" fill="#0f172a">{'✓ 年卡含每年 2–5 次免费换绑机器码' if zh else '✓ 2 to 5 free annual PC transfers included'}</text>
            <text x="566" y="168" font-size="11.5" fill="#0f172a">{'✓ 30 封/天 (+10/周) + 5% 硬退信熔断' if zh else '✓ 30/day (+10/wk) + 5% hard-bounce guard'}</text>
            <text x="566" y="198" font-size="10.5" font-weight="600" fill="#047857">{'支持支付宝 / Apple Pay / Google Pay / 刷卡' if zh else 'Alipay · Apple Pay · Google Pay · Card'}</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1：BuyerNova 商业授权单席位年化成本与升级路径对比（免费 3 次试搜 → ¥39 / $9 24 小时体验卡 → ¥1,280 / $199 专业单机年卡 → ¥2,980 / $499 五席团队版，单席成本低至约 $99/年）。' if zh else 'Figure 1: BuyerNova one-time licensing tiers and annual per-seat cost comparison, from 3 free sandbox searches and the $9 24-Hour Pass (100% credited within 48h) to $199/yr Pro Annual and $499/yr 5-Seat Team (~$99/seat/yr).'}</figcaption>
        </figure>

        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.25);background:rgba(16,185,129,0.04)">
          <p style="margin:0 0 8px;font-size:14px">{'<strong>发信前免费自检与行业方案：</strong>查看 <a href="/zh/solutions">外贸行业与市场方案总览</a>（含 <a href="/zh/solutions/europe-b2b-importer-discovery">欧洲小语种进口商开发方案</a>、<a href="/zh/solutions/dach-b2b-distributor-outreach">德语区 DACH 经销商开发方案</a>、<a href="/zh/solutions/uk-us-wholesale-buyer-discovery">英美批发商与进口商开发方案</a> 与 <a href="/zh/solutions/export-factory-local-crm">外贸工厂本地化 CRM 方案</a>）、<a href="/zh/integrations">企业邮箱与 MCP 集成中心</a>、<a href="/zh/glossary">外贸送达率与本地 CRM 术语表</a>、<a href="/zh/alternatives">竞品对比枢纽</a>（<a href="/zh/alternatives/apollo">Apollo 替代</a> · <a href="/zh/alternatives/hunter">Hunter 替代</a> · <a href="/zh/alternatives/snov">Snov 替代</a> · <a href="/zh/alternatives/lusha">Lusha 替代</a> · <a href="/zh/alternatives/zoominfo">ZoomInfo 替代</a> · <a href="/zh/alternatives/instantly">Instantly 替代</a> · <a href="/zh/alternatives/smartlead">Smartlead 替代</a> · <a href="/zh/alternatives/lemlist">Lemlist 替代</a>）、<a href="/zh/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">2026 开发信送达与回复实测基准（1,263 家）</a> 与 <a href="/zh/about">关于 BuyerNova 团队与本地优先理念</a>；还没配置好企业邮 DNS，先用 <a href="/zh/tools">免费外贸邮箱合规工具箱</a>（含 <a href="/zh/tools/ramp-up-calculator">安全养号计算器</a>）或前往 <a href="/zh/contact">联系我们页</a>。' if zh else '<strong>Use-case hubs, benchmarks &amp; comparisons:</strong> Browse our <a href="/solutions">Export Solutions Hub</a> (<a href="/solutions/europe-b2b-importer-discovery">Europe Importer Discovery</a>, <a href="/solutions/dach-b2b-distributor-outreach">DACH B2B Distributor Outreach</a>, <a href="/solutions/uk-us-wholesale-buyer-discovery">UK &amp; US Wholesale Buyer Discovery</a>, and <a href="/solutions/export-factory-local-crm">Export Factory Local CRM</a>), inspect verified <a href="/integrations">Mailbox, WhatsApp &amp; MCP Integrations</a>, reference our <a href="/glossary">Deliverability &amp; Local CRM Glossary</a>, compare cloud models in our <a href="/alternatives">Alternatives Hub</a> (<a href="/alternatives/apollo">Apollo</a>, <a href="/alternatives/hunter">Hunter</a>, <a href="/alternatives/snov">Snov</a>, <a href="/alternatives/lusha">Lusha</a>, <a href="/alternatives/zoominfo">ZoomInfo</a>, <a href="/alternatives/instantly">Instantly</a>, <a href="/alternatives/smartlead">Smartlead</a>, <a href="/alternatives/lemlist">Lemlist</a>), inspect the <a href="/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">2026 Cold Email Deliverability &amp; Reply Benchmark (1,263 Domains)</a>, or read <a href="/about">About BuyerNova</a>. Checking your domain first? Use our <a href="/tools">Free Compliance Toolbox</a> (including the <a href="/tools/ramp-up-calculator">Safe Ramp-Up Calculator</a>) or <a href="/contact">request a 5-seat walkthrough</a>.'}</p>
          <p style="margin:0 0 8px;font-size:13px;color:var(--muted)">{'<strong>3 秒自动发码结账：</strong>通过 Creem 在线支持支付宝（Alipay）、Apple Pay、Google Pay 与国际信用卡一次性付款，无自动续费，付款成功页 3 秒自动签发 BNO 激活口令。下单前可查阅 <a href="/zh/terms">服务条款</a>、<a href="/zh/privacy">隐私政策</a> 与 <a href="/zh/refund">7 天退款政策</a>；已有机器码可直接前往 <a href="/zh/activate">激活中心</a>，或阅读 <a href="/zh/docs/corporate-mailbox-vs-cloud-email-blaster-b2b-export-guide">自有企业邮 vs 云端批量发信工具 12 个月成本对比</a>。' if zh else '<strong>3-Second Automated Creem Checkout:</strong> Pay once with Alipay, Apple Pay, Google Pay, or Card with zero auto-renewal and receive your automated BNO activation pass in 3 seconds. Review our <a href="/terms">Terms of Service</a>, <a href="/privacy">Privacy Policy</a>, and <a href="/refund">7-day Refund Policy</a>, jump to <a href="/activate">Activation Center</a>, or read our <a href="/docs/corporate-mailbox-vs-cloud-email-blaster-b2b-export-guide">12-month cost comparison of corporate mailboxes vs. cloud blasters</a>.'}</p>
          <p style="margin:0;font-size:12.5px;color:var(--muted)">{'<strong>结账与本地安全标准：</strong>支付宝（Alipay）、Apple Pay、Google Pay 与信用卡在线结账及 3 秒自动发码基于 <a href="https://docs.creem.io/" target="_blank" rel="noopener noreferrer">Creem 官方支付与 Webhook 接口</a>；本地客户档案采用 <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener noreferrer">SQLite WAL 模式</a>，邮箱凭证通过 <a href="https://developer.apple.com/documentation/security/keychain_services" target="_blank" rel="noopener noreferrer">Apple Keychain</a> 与 <a href="https://learn.microsoft.com/en-us/windows/win32/api/dpapi/" target="_blank" rel="noopener noreferrer">Microsoft DPAPI</a> 本机加密。' if zh else '<strong>Checkout &amp; Local Security Standards:</strong> Alipay, Apple Pay, Google Pay, and Card billing with 3-second automated key delivery runs on <a href="https://docs.creem.io/" target="_blank" rel="noopener noreferrer">Creem Checkout &amp; Webhooks</a>. Local CRM records use <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener noreferrer">SQLite WAL mode</a>, and mailbox credentials are encrypted locally via <a href="https://developer.apple.com/documentation/security/keychain_services" target="_blank" rel="noopener noreferrer">Apple Keychain</a> and <a href="https://learn.microsoft.com/en-us/windows/win32/api/dpapi/" target="_blank" rel="noopener noreferrer">Microsoft DPAPI</a>.'}</p>
        </div>
      </div>
    </section>
    {why_choose_roi_html(zh)}
    {faq_section_html(zh, faqs)}"""

        pricing_breadcrumb = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                {"@type": "ListItem", "position": 2, "name": "价格与授权" if zh else "Pricing", "item": f"{site_url}{pfx}/pricing"},
            ],
        }

        write_page(
            "/pricing",
            zh,
            f"{'价格方案：24小时实战卡、专业出海年卡与团队版' if zh else 'Pricing: 24h Sprint Pass, Pro Annual & Team'} | {bname}",
            (
                "对比 BuyerNova 授权方案：新机免码试搜3次、¥39 二十四小时极速体验卡（48h升年卡全额抵扣）、¥1,280/年专业版与 ¥2,980/年五席团队版。"
                if zh
                else "Compare BuyerNova plans: 3 free sandbox searches, $9 24-Hour Live Sprint Pass (credited on upgrade), $199/yr Pro, and $499/yr 5-Seat Team."
            ),
            pricing_body,
            [software_schema, faq_schema, pricing_breadcrumb],
            active_nav="pricing",
        )

        # 6. CHECKOUT & MACHINE-CODE ACTIVATION CENTER: /activate
        pp = ck.get("paypalUrls", {})
        pay_trial = pp.get("trial") or ""
        pay_monthly = pp.get("monthly") or ""
        pay_pro = pp.get("pro") or ""
        pay_team = pp.get("team") or ""

        intl_img = str(ck.get("intlPayQrImage") or "")
        intl_qr_html = (
            f'''              <div class="qr-card">
                <img src="{esc(intl_img)}" alt="International USD PayPal & Card QR Code" width="145" height="145">
                <strong>PayPal / USD Card</strong>
              </div>'''
            if intl_img and "placeholder" not in intl_img
            else ""
        )
        activate_body = f"""
    <section class="section">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⚡ {'免填机器码 · 先一键购买，打开软件直接激活' if zh else 'INSTANT CHECKOUT · BUY FIRST, ACTIVATE IN 1 CLICK'}</div>
          <h1>{'在线购买 BuyerNova 商业授权' if zh else 'Buy BuyerNova & Activate Instantly'}</h1>
          <p>{'无需先查电脑机器码：选择套餐直接在线结账（支持支付宝、Apple Pay、Google Pay 与信用卡），付款成功页 3 秒内自动生成专属 BNO 激活口令并提供软件下载，打开软件粘贴口令即可一键激活。' if zh else 'No machine code required before checkout: pick your plan and pay via Alipay, Apple Pay, Google Pay, or card. Your BNO activation pass and download links appear in seconds—paste the pass inside BuyerNova to unlock in 1 click.'}</p>
        </div>

        <div class="checkout-grid">
          <div class="card">
            <h2>{'第一步：选择授权套餐并一键结账' if zh else 'Step 1: Choose Your Plan & Pay Online'}</h2>
            <form id="licenseOrderForm" data-wa="{esc(brand['whatsappNumber'])}" data-email="{esc(brand['supportEmail'])}" data-formspree="{esc(ck['formspreeEndpoint'])}">
              <div class="form-field">
                <label for="orderPlan">{'选择授权套餐档位 *' if zh else 'Select License Plan *'}</label>
                <select id="orderPlan" name="plan" required>
                  <option value="trial">{'⚡ 24 小时极速实战体验卡 — ¥39 / $9（单机限领1次 · 48h内升年卡全额抵扣）' if zh else '⚡ 24-Hour Live Sprint Pass: $9 / ¥39 (1x per PC · Credited on upgrade)'}</option>
                  <option value="pro" selected>{'🔥 专业出海商用版（年卡）— ¥1,280 / $199（含导出 + 每年 2 次免费换机）' if zh else '🔥 Pro Commercial Annual: $199 / ¥1,280 (CSV export + 2 free PC transfers/yr)'}</option>
                  <option value="monthly">{'专业出海版（月卡 30天）— ¥199 / $29（含导出 + 1 次免费换机）' if zh else 'Pro Monthly (30 Days): $29 / ¥199 (CSV export + 1 free transfer)'}</option>
                  <option value="team">{'🏢 企业外贸团队版（5台电脑年卡）— ¥2,980 / $499（同一口令可激活 5 台电脑）' if zh else '🏢 Enterprise Team Suite (5 Machines Annual): $499 / ¥2,980 (1 pass unlocks 5 PCs)'}</option>
                </select>
              </div>
              <div class="form-field">
                <label for="orderEmail">{'接收收据与激活口令备份的邮箱（选填，收银台也可填写）' if zh else 'Receipt & Activation Pass Backup Email (Optional)'}</label>
                <input id="orderEmail" name="email" type="email" placeholder="{'例如：sales@company.com（可留空直接在收银台填写）' if zh else 'you@company.com (optional — can also be entered at checkout)'}">
              </div>
              <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:6px">
                <button type="button" id="btnOnlineCheckout" class="btn btn-primary" style="width:100%;justify-content:center;padding:15px 20px;font-size:16px">
                  💳 {'立即在线支付（支付宝 / Apple Pay / 信用卡 · 买完直接激活）→' if zh else 'Pay Online Now (Card / Alipay / Apple Pay · Instant Pass) →'}
                </button>
                <div id="onlineCheckoutMsg" class="mid-status" style="width:100%"></div>
                <a id="btnDirectIntlCheckout" class="btn btn-secondary" style="display:none;width:100%" href="#" target="_blank" rel="noopener"
                   data-pay-trial="{esc(pay_trial)}" data-pay-monthly="{esc(pay_monthly)}" data-pay-pro="{esc(pay_pro)}" data-pay-team="{esc(pay_team)}">
                  💳 {'使用支付宝 / 国际信用卡 / Apple Pay 在线支付 ↗' if zh else 'Pay Online via Card / Alipay / Apple Pay ↗'}
                </a>
              </div>

              <details id="advMidDetails" style="margin:14px 0 6px;padding:10px 14px;border:1px dashed var(--border);border-radius:10px;background:rgba(15,23,42,0.02)">
                <summary style="cursor:pointer;font-size:12.5px;color:var(--muted);font-weight:600">
                  ⚙️ {'选填高级项：预先绑定本机 BRM 设备号 / 填写公司抬头 ▾' if zh else 'Optional: Pre-bind a BRM Machine ID or Company Name ▾'}
                </summary>
                <div class="form-field" style="margin-top:10px">
                  <label for="machineCodeInput">{'本机 17 位设备号（选填，留空则付款后生成通用激活口令）' if zh else '17-Char Hardware Machine ID (Optional — leave blank for instant BNO pass)'}</label>
                  <input id="machineCodeInput" name="machine_code" type="text" placeholder="{'选填：BRM-XXXX-XXXX-XXXX（可留空）' if zh else 'Optional: BRM-XXXX-XXXX-XXXX'}" autocomplete="off" spellcheck="false" style="font-family:monospace;font-size:15px;letter-spacing:0.04em">
                  <div id="midStatusText" class="mid-status"></div>
                </div>
                <div class="form-field" style="margin-bottom:4px">
                  <label for="orderCompany">{'企业名称或备注（选填）' if zh else 'Company Name (Optional)'}</label>
                  <input id="orderCompany" name="company" type="text" placeholder="{'例如：宁波锐达五金' if zh else 'e.g. Apex Hardware Co., Ltd.'}">
                </div>
              </details>

              <p style="margin:12px 0 0;font-size:12.5px;color:var(--muted)">{'一次性付款无自动续费 · 授权时长从首次激活起算 · 下单即表示同意 <a href="/zh/terms">服务条款</a>、<a href="/zh/privacy">隐私政策</a> 与 <a href="/zh/refund">退款政策</a>。' if zh else 'One-time payment, zero auto-renewal · Duration starts on first activation · By ordering you agree to our <a href="/terms">Terms</a>, <a href="/privacy">Privacy Policy</a>, and <a href="/refund">Refund Policy</a>.'}</p>
            </form>
          </div>

          <div class="card">
            <span class="card-badge">⚡ {'极简 2 步开通 · 全程无需查填机器码' if zh else '2-STEP ACTIVATION · ZERO MACHINE-CODE FRICTION'}</span>
            <h2 style="margin-top:10px">{'第二步：复制口令，打开软件一键激活' if zh else 'Step 2: Paste Your Pass Inside BuyerNova'}</h2>
            <p style="font-size:14px;color:var(--ink-2)">{'所有套餐均为一次性付款（无自动扣费）。付款完成后无需等待人工，页面立即显示您的专属 <code>BNO-XXXX-XXXX-XXXX</code> 激活口令与软件下载链接：' if zh else 'All plans are one-time payments with zero auto-renewal. Right after payment, your <code>BNO-XXXX-XXXX-XXXX</code> activation pass and app download links appear immediately:'}</p>
            <ol style="margin:12px 0 18px;padding-left:20px;font-size:13.5px;line-height:1.75;color:var(--ink-2)">
              <li>{'点击左侧<strong>「立即在线支付」</strong>，用支付宝、Apple Pay 或银行卡完成付款；' if zh else 'Click <strong>Pay Online Now</strong> on the left and pay via Card, Alipay, or Apple Pay;'}</li>
              <li>{'打开 BuyerNova 桌面软件，粘贴付款成功页显示的 <code>BNO</code> 短口令点击<strong>「立即激活」</strong>，软件后台自动完成硬件绑定（5 席团队版同一口令可直接激活 5 台电脑，年卡支持自助免费换机）。' if zh else 'Open BuyerNova Desktop, paste your short <code>BNO</code> pass, and click <strong>Activate</strong>—hardware binding happens automatically in the background (Team passes unlock up to 5 PCs; Annual plans include free self-service PC transfers).'}</li>
            </ol>

            <details style="margin:14px 0 16px;padding:14px 16px;border:1px solid var(--border);border-radius:12px;background:rgba(15,23,42,0.02)">
              <summary style="cursor:pointer;font-weight:700;font-size:13.5px;color:var(--ink)">
                💬 {'仅方便使用微信扫码转账？点此展开微信人工开通通道 ▾' if zh else 'Prefer manual WeChat Pay / RMB QR transfer? Click to expand ▾'}
              </summary>
              <p style="font-size:13px;color:var(--muted);margin:10px 0 12px">
                {'如您仅使用微信支付（¥39 体验卡 / ¥199 月卡 / ¥1,280 年卡 / ¥2,980 团队版）：扫码付款后加下方客服微信发送付款截图，工作时间 10 分钟内为您发放激活码。' if zh else 'For manual RMB QR transfer: scan below to pay and send your receipt via WeChat or support email to receive your activation key.'}
              </p>
              <div class="qr-box-3" style="margin-bottom:12px">
                <div class="qr-card">
                  <img src="{esc(ck['wechatQrImage'])}" alt="WeChat Pay QR Code" width="136" height="136">
                  <strong>微信支付 (RMB)</strong>
                </div>
                <div class="qr-card">
                  <img src="{esc(ck['alipayQrImage'])}" alt="Alipay QR Code" width="136" height="136">
                  <strong>支付宝备用码 (RMB)</strong>
                </div>
{intl_qr_html}
              </div>
              <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;font-size:12.5px">
                <span>{'官方客服微信：' if zh else 'Support WeChat: '}<code>{esc(brand['wechatId'])}</code></span>
                <button type="button" class="btn btn-secondary btn-sm" style="padding:4px 10px;font-size:12px" onclick="navigator.clipboard&&navigator.clipboard.writeText('{esc(brand['wechatId'])}').then(()=>{{this.textContent='{'已复制微信号 ✓' if zh else 'Copied ✓'}'}})">{'复制微信号' if zh else 'Copy WeChat ID'}</button>
              </div>
            </details>

            <ul class="check-list" style="margin-top:12px">
              <li>{'也可以先免费下载软件体验 3 次免码试搜：' if zh else 'Want to try 3 free sandbox searches before paying? Download free:'}<br>
                <a href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener">Windows (.zip)</a> · <a href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener">macOS (.dmg)</a>
              </li>
              <li>{'24h 体验卡每台电脑限用 1 次（48h 内升年卡全额抵扣）；年卡每年含 2 次免费自助换机。' if zh else 'The 24h Sprint Pass is limited to 1 per machine (credited in full on upgrade within 48h); Pro Annual includes 2 free self-service PC transfers per year.'}</li>
              <li>{'买完怎么激活、各家邮箱怎么拿专用密码？查看 <a href="/zh/docs/quickstart-installation-and-machine-code-activation"><strong>《3 分钟激活与 7 大外贸企业邮箱绑定完整教程》</strong></a>。' if zh else 'Need step-by-step mailbox setup? Read our <a href="/docs/quickstart-installation-and-machine-code-activation"><strong>1-Click Activation &amp; 7-Provider Business Email Setup Guide</strong></a>.'}</li>
              <li>{'团队定制或发票咨询可通过 <a href="/zh/contact">联系我们页面</a> 提交；发信前可用 <a href="/zh/tools">免费邮箱合规工具箱</a> 自检企业邮域名。' if zh else 'Need team onboarding? Visit our <a href="/contact">Contact &amp; Support page</a>. Before sending, check your domain with the <a href="/tools">Free Email Compliance Toolbox</a>.'}</li>
            </ul>
          </div>
        </div>
      </div>
    </section>
    {faq_section_html(zh, faqs)}"""

        write_page(
            "/activate",
            zh,
            f"{'在线购买与一键激活中心（免机器码极速开通）' if zh else 'Instant Checkout & 1-Click License Activation'} | {bname}",
            (
                "在线购买 BuyerNova 授权套餐（支持支付宝、Apple Pay 与信用卡），无需先填机器码，付款后秒发 BNO 激活口令，打开软件一键解锁。"
                if zh
                else "Buy BuyerNova online with zero machine-code friction. Receive an instant BNO activation pass after checkout and unlock BuyerNova on Mac or Windows in 1 click."
            ),
            activate_body,
            [software_schema, faq_schema],
            active_nav="activate",
        )

        # 7. OFFICIAL CHANGELOG & SECURITY VERIFICATION PAGE: /changelog
        changelog_body = f"""
    <section class="section">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🛠️ {'持续高频工程迭代 · 每一行代码真实可验' if zh else 'CONTINUOUS ENGINEERING RELEASES & SHA-256 TRUST'}</div>
          <h1>{'BuyerNova 官方版本演进日志 & 安装安全核验' if zh else 'Official Release Changelog & Installer Verification'}</h1>
          <p>{'查看 BuyerNova 桌面端从 v4.1 到 v' + esc(dl['latestVersion']) + ' 的完整工程迭代记录，涵盖 BNO 短口令一键激活、8 语种实时界面切换、5 道发信防退信门禁与官方安装包 SHA-256 校验指纹。所有专业版与 5 席团队版用户在授权期内均可免费升级全部新版本。' if zh else 'Track every BuyerNova desktop release from v4.1 through v' + esc(dl['latestVersion']) + ' across macOS and Windows, including 1-click BNO pass activation, 8-language UI switching, 5-gate deliverability protection, and official SHA-256 installer checksums. All active Pro and 5-seat Team licenses receive every software upgrade at no extra cost during their license term.'}</p>
        </div>

        <div class="card" style="margin-bottom:28px;overflow-x:auto">
          <h2 style="margin-top:0">{'近期核心版本速览' if zh else 'Recent Releases Summary'}</h2>
          <table class="cmp-table" style="width:100%;border-collapse:collapse;font-size:14px">
            <thead>
              <tr>
                <th>{'版本号' if zh else 'Version'}</th>
                <th>{'发布日期' if zh else 'Release Date'}</th>
                <th>{'核心升级亮点' if zh else 'Key Upgrades'}</th>
                <th>{'支持平台' if zh else 'Platforms'}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>v{esc(dl['latestVersion'])}</strong></td>
                <td>{esc(dl['releaseDate'])}</td>
                <td>{'免填机器码 BNO 短口令一键激活、自助换机、5 席共享口令与 8 语种 2,543+ 词条精修' if zh else 'Zero-friction BNO pass activation, self-service PC transfer, 5-seat team pass, 8-language polish'}</td>
                <td>macOS / Windows x64</td>
              </tr>
              <tr>
                <td><strong>v4.13.1</strong></td>
                <td>2026-12-09</td>
                <td>{'工作台/CRM/欢迎页 8 语种实时切换器、多工作区高频任务优先调度与 Windows SQLite 稳定性加固' if zh else '8-language real-time UI switcher across Workbench/CRM/Welcome, fast workspace ticks, Windows SQLite fix'}</td>
                <td>macOS / Windows x64</td>
              </tr>
              <tr>
                <td><strong>v4.12.2</strong></td>
                <td>2026-12-08</td>
                <td>{'子工作区 AI 密钥自动继承、下游买家预设自愈、品牌称呼/邮箱门禁与 Trusted-MX 快速审核通道' if zh else 'Sub-workspace AI inheritance, buyer preset self-healing, greeting/email gates, Trusted-MX fast-lane'}</td>
                <td>macOS / Windows x64</td>
              </tr>
              <tr>
                <td><strong>v4.12.1</strong></td>
                <td>2026-12-08</td>
                <td>{'15 秒四栏实时漏斗、50% 新客首封配额保护、多工作区 24h 并行巡航与双端一键热更新' if zh else 'Live 4-stage funnel, 50% new-buyer quota guard, parallel multi-workspace daemon, 1-click self-update'}</td>
                <td>macOS / Windows x64</td>
              </tr>
              <tr>
                <td><strong>v4.12.0</strong></td>
                <td>2026-12-08</td>
                <td>{'专注 5 家跟单台、5 步中文进展账本、邮件+WhatsApp 准实时同步、组合筛选与本地 MCP' if zh else 'Top-5 daily focus queue, 5-step progress ledger, Email+WhatsApp sync, multi-select filters, local MCP'}</td>
                <td>macOS / Windows x64</td>
              </tr>
              <tr>
                <td><strong>v4.10.0</strong></td>
                <td>2026-12-05</td>
                <td>{'极简「今天」首页与 3 步上手向导、5 项侧边栏聚焦与强制发信合规确认' if zh else 'Streamlined Today home screen, 3-step onboarding wizard, 5-item sidebar, send-compliance guard'}</td>
                <td>macOS / Windows x64</td>
              </tr>
              <tr>
                <td><strong>v4.9.0</strong></td>
                <td>2026-12-05</td>
                <td>{'3 步母语找高匹配买家、搜索阶段实时 SMTP/MX 验邮与零付费 API 运行模式' if zh else '3-step native buyer search, real-time mail-server verification during research, zero-API mode'}</td>
                <td>macOS / Windows x64</td>
              </tr>
              <tr>
                <td><strong>v4.8.0</strong></td>
                <td>2026-12-04</td>
                <td>{'Windows 每 6 小时自动检测更新、SHA-256 校验后 20 秒热更新与失败自动回滚' if zh else 'Windows 6-hour auto-update checks, SHA-256 verified 20-second local update with rollback'}</td>
                <td>Windows x64 / macOS</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="timeline">
          <div class="tl-item">
            <span class="card-badge">LATEST RELEASE · v{esc(dl['latestVersion'])} · {esc(dl['releaseDate'])}</span>
            <h3>{'v4.14.0 · 免填机器码一键在线购买（BNO 短口令秒激活 + 自助换机 + 5席共享口令）与 8 语种深度精修' if zh else 'v4.14.0 · Zero-Friction Pay-First Checkout (Instant BNO Activation Pass + Self-Service PC Transfer + 5-Seat Team Pass) & Deep 8-Language Polish'}</h3>
            <ul class="check-list">
              <li>{'免机器码极速购买与一键激活：官网付款不再要求预先下载查填 17 位机器码，结账后 3 秒自动签发 BNO 短激活口令，打开桌面端粘贴口令即可自动完成底层硬件加密绑定（5 席团队版同一口令可直接激活 5 台电脑）。' if zh else '1-click pay-first checkout & BNO short activation pass: no machine ID needed before payment; receive an instant BNO pass right after checkout and paste it inside BuyerNova to auto-bind hardware in 1 click (Team passes unlock up to 5 machines).'}</li>
              <li>{'免费自助换机迁移：年卡与月卡用户在重装系统或更换新电脑时，在软件激活页点击「确认换机」即可自动解绑旧设备并迁移授权，无需等待人工重签。' if zh else 'Self-service PC transfer: Pro and Team users can transfer their license to a new computer directly inside the activation screen with automatic old-device unbinding.'}</li>
              <li>{'8 语种界面全量精修（2,543+ 词条零夹杂）：完整覆盖主工作台、CRM 3.0、激活页及后台 24h 实时运行控制台全部动态播报。' if zh else 'Deep 8-language localization polish (2,543+ exact entries): full zero-leak coverage across Workbench, CRM 3.0, Activation, and live 24/7 console feeds.'}</li>
            </ul>
            <p style="font-size:12px;color:var(--muted);margin:8px 0 12px;font-family:monospace;word-break:break-all">
              Windows SHA-256: {esc(dl.get('windowsSha256', ''))}<br>
              macOS SHA-256: {esc(dl.get('macosSha256', ''))}
            </p>
            <div style="display:flex;gap:10px;flex-wrap:wrap">
              <a class="btn btn-primary btn-sm" href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener">⬇ Windows x64 v{esc(dl['latestVersion'])} (.zip)</a>
              <a class="btn btn-secondary btn-sm" href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener">🍎 macOS v{esc(dl['latestVersion'])} (.dmg)</a>
              <a class="btn btn-secondary btn-sm" href="{esc(dl['checksumsUrl'])}" target="_blank" rel="noopener">🔐 SHA256SUMS.txt</a>
            </div>
            <p style="margin:10px 0 0;font-size:13px;color:var(--muted)">{'完整历史发行包与开源工具计划请见 <a href="/zh/open-source">GitHub 开源与官方安全安装包分发中心</a>。' if zh else 'Browse all verified release binaries and open-source trade utilities in the <a href="/open-source">GitHub Open-Source Hub &amp; Installer Feed</a>.'}</p>
          </div>

          <div class="tl-item">
            <span class="card-badge">v4.13.1 · 2026-12-09</span>
            <h3>{'v4.13.1 · 工作台/CRM/欢迎页 8 语种实时界面切换与多工作区高频调度优化' if zh else 'v4.13.1 · 8-Language Real-Time UI Switcher Across Workbench, CRM & Welcome + Fast Workspace Tick Scheduling'}</h3>
            <ul class="check-list">
              <li>{'8 种界面语言实时一键切换：在主工作台、CRM 客户管理与首次欢迎页的明暗主题按钮旁新增 8 语种即时切换器，跨国团队与外贸业务员无需重启软件即可无缝切换界面语言。' if zh else '8-language real-time UI switcher: placed directly beside the brightness toggle across the Workbench, CRM, and Welcome screens so international export teams can switch interface languages instantaneously without restarting.'}</li>
              <li>{'多工作区高频任务优先调度：后台守护进程优先响应活跃工作区的快速巡航与收信任务，避免被 2 小时周期的公开招标检索阻塞。' if zh else 'Fast workspace tick prioritization: background daemon now prioritizes rapid active-workspace ticks ahead of 2-hour tender scans for snappier CRM and inbox responsiveness.'}</li>
              <li>{'Windows 子工作区 SQLite 句柄清理与稳定性加固：修复 Windows 端多子工作区切换与测试时的 SQLite 文件句柄释放问题，确保长时间本地运行零锁库。' if zh else 'Windows SQLite sub-workspace stability fix: ensures clean SQLite file handle release during sub-workspace switching and automated verification on Windows x64.'}</li>
            </ul>
          </div>

          <div class="tl-item">
            <span class="card-badge">v4.12.2 · 2026-12-08</span>
            <h3>{'v4.12.2 · 子工作区 AI 配置继承、下游买家预设自愈、品牌称呼/邮箱质检门与 Trusted-MX 快速审核通道' if zh else 'v4.12.2 · Sub-Workspace AI Inheritance, Buyer Preset Self-Healing, Brand Greeting/Email Gates & Trusted-MX Review Fast-Lane'}</h3>
            <ul class="check-list">
              <li>{'子工作区自动继承主工作区 AI 密钥配置：新建独立品牌或品类子工作区时无需重复配置大模型 API 密钥，开箱即用。' if zh else 'Sub-workspace AI inheritance: newly created product or brand sub-workspaces automatically inherit configured AI credentials without redundant setup.'}</li>
              <li>{'下游买家预设自动自愈与品牌称呼/邮箱门禁：自动修正不完整的下游买家行业预设，并在发信前强化品牌称呼与收件邮箱格式门禁，进一步压低退信与误发。' if zh else 'Downstream buyer preset self-healing & brand greeting/email quality gates: repairs incomplete downstream buyer presets and enforces stricter greeting and mailbox validation before dispatch.'}</li>
              <li>{'Trusted-MX 可信邮箱服务器快速审核通道：通过权威 MX 校验的企业域名买家进入快速审核流，加速高匹配潜客进入联系队列。' if zh else 'Trusted-MX review fast-lane: leads whose domains pass trusted mail-server verification move faster through review into your outreach queue.'}</li>
            </ul>
          </div>

          <div class="tl-item">
            <span class="card-badge">v4.12.1 · 2026-12-08</span>
            <h3>{'v4.12.1 · 四栏实时智能漏斗、50% 新客开发配额保护、多工作区并行巡航与 Mac/Win 一键本地更新' if zh else 'v4.12.1 · Live 4-Stage Smart Funnel, 50% New-Buyer Quota Guard, Parallel Multi-Workspace Autopilot & 1-Click Mac/Win Self-Update'}</h3>
            <ul class="check-list">
              <li>{'左侧四栏 15 秒实时漏斗联动：「今天」同屏合并真人意向邮件与待回 WhatsApp 客户；「找客户」只统计符合匹配条件且尚未发信的高匹配潜客，发信后实时减 1 并转入「客户与回复」；已发邮件总台账支持 500 封平滑滚动与表头吸顶。' if zh else 'Live 15-second 4-stage sidebar funnel: Today merges human-intent email replies with waiting WhatsApp buyers; Find Buyers counts only qualified uncontacted leads and shifts them into CRM in real time as emails go out; Sent Mail Ledger supports 500-row smooth scrolling with sticky headers.'}</li>
              <li>{'50% 新客首封配额保护与历史高回复 ICP 智能优选：自动限制老客户跟进序列最多占用每日/每小时 50% 发信额度，确保每天至少一半配额持续开发全新客户；并按历史真人回复国家、高转化品类、A 级匹配度与决策人直邮自动优先排序。' if zh else '50% new-buyer quota reservation & learned ICP prioritization: caps follow-up sequences at 50% of daily/hourly send capacity so fresh buyer acquisition never stalls, prioritizing leads by historically responsive markets, categories, Grade-A fit, and decision-maker contacts.'}</li>
              <li>{'多工作区 24 小时并行巡航 + 外贸服务/软件专属获客模板：支持右上角一键切换多个物理隔离的业务工作区，后台守护进程同时独立运行各工作区的自动开发与邮箱同步；新增外贸软件与跨境 B2B 服务行业模式。' if zh else 'Parallel 24/7 multi-workspace daemon & B2B software outreach mode: switch isolated business workspaces in one click from the top bar while the background worker runs each workspace independently, including a dedicated B2B software/service exporter-prospecting template.'}</li>
              <li>{'macOS + Windows 双端新版本自动提醒与一键本地更新：主工作台与 CRM 顶栏自动检测 GitHub 新版本，校验 SHA-256 与代码签名后一键在本地完成热更新与无缝重启（客户数据库 100% 保留）。' if zh else 'Automatic update reminders & 1-click local self-update on both macOS and Windows: detects new verified releases inside both the main workbench and CRM, verifies SHA-256 checksums and code signatures, and updates locally in place without touching local databases.'}</li>
            </ul>
          </div>

          <div class="tl-item">
            <span class="card-badge">v4.12.0 · 2026-12-08</span>
            <h3>{'v4.12.0 · 专注 5 家跟单台、5 步中文进展账本、邮件+WhatsApp 准实时同步与多重组合筛选' if zh else 'v4.12.0 · Top-5 Daily Focus Queue, 5-Step Progress Ledger, Near-Instant Email+WhatsApp Sync & Multi-Select Filters'}</h3>
            <ul class="check-list">
              <li>{'专注 5 家跟单台与 5 步外贸主线：把繁杂的 10 个阶段收拢为「初次开发 → 聊需求 → 报价打样 → 下单出货 → 成交复购」5 步并配 SOP 提示；每天自动筛出最紧要的 5 家真实买家（自动滤除退信、自动休假回复与工单机器人），点「这家搞定了 · 下一家」逐个清零不混乱。' if zh else 'Top-5 Daily Focus Queue & 5-step export workflow: consolidates 10 granular stages into 5 clear milestones with practical SOP hints, surfacing at most 5 genuine priority buyers at a time (filtering out bounces, OOO replies, and ticket bots) with a one-click Done & Next flow.'}</li>
              <li>{'邮件 + WhatsApp 准实时同步与跨渠道防撞车：macOS 端 12 秒级监听本地 WhatsApp 消息变化、75 秒增量拉取邮件并无感刷新界面（不冲掉正在输入的草稿）；客户在 WhatsApp 回复后自动停发冷邮件催单序列，同名/同域名档案自动合一。' if zh else 'Near-instant Email + WhatsApp sync & cross-channel sequence guard: 12-second local WhatsApp WAL change detection on macOS and 75-second incremental IMAP sync with non-intrusive live UI updates; automatically halts cold email follow-ups once a buyer replies on WhatsApp.'}</li>
              <li>{'找客户名单多重组合筛选 + CRM 4.2 名片/官网背调：客户名单筛选胶囊支持多选叠加（如「高匹配 + 含决策人 + 已获邮箱 + 含电话/WA」并联动显示命中数），配合离线双架构名片识别、4 步顾问式多语种写信与发件箱独立恢复模式。' if zh else 'Multi-select lead filters & CRM 4.2 dossiers: combine match tier, decision-maker, verified email, and phone/WhatsApp filters simultaneously with live intersection counts, alongside offline Universal card OCR, 4-step consultative copy, and per-inbox recovery pacing.'}</li>
              <li>{'界面全面归类 + 手机意向通知 + MCP 接入：取消零散的「更多工具 / 工具箱」折叠抽屉，按「今天 · 找客户 · 开发信 · 客户与回复 · 设置」清晰归位；新增飞书 / 企业微信 / 钉钉真人意向回信通知与本地 MCP 接口。' if zh else 'Cleaner navigation, mobile reply alerts & local MCP: every workflow now sits directly under Today, Find Buyers, Outreach, CRM, or Settings with zero hidden grab-bag menus, plus HTTPS webhook alerts for positive buyer replies and local MCP support.'}</li>
            </ul>
          </div>

          <div class="tl-item">
            <span class="card-badge">v4.10.0 · 2026-12-05</span>
            <h3>{'v4.10.0 · 更简单：3 步设置，之后只用看「今天」' if zh else 'v4.10.0 · Simpler: 3-Step Setup, Then Just Check “Today”'}</h3>
            <ul class="check-list">
              <li>{'新的「今天」首页：第一次使用只需 3 步——填公司、产品和目标国家，绑定公司邮箱，开启自动开发。' if zh else 'A new “Today” page: first use takes 3 steps: enter your company, product and target countries, connect your company mailbox, and switch on automatic prospecting.'}</li>
              <li>{'设置完成后首页只有一个开关和今天的数字（新找到、已发送、等你回复、该跟进）；客户回信直接列在首页。暂停时用一句话说明原因。' if zh else 'After setup the page shows one switch and today’s numbers (found, sent, waiting for your answer, due follow-ups); buyer replies are listed right there, and any pause is explained in one sentence.'}</li>
              <li>{'侧边栏只保留 5 项，展会、地图、社媒、招标等工具收进「更多工具」；设置页只显示常用的 4 项。' if zh else 'The sidebar now has 5 items; trade shows, maps, social and tenders live under “More tools”, and Settings shows the 4 everyday sections.'}</li>
              <li>{'修复：合规确认报错、首页偶尔空白、重启后主题被重置；没有填写真实公司名和发件邮箱时不能开启自动发送。' if zh else 'Fixes: the compliance confirmation error, an occasionally blank home page, and the theme resetting after a restart; automatic sending now requires a real company name and sending mailbox.'}</li>
            </ul>
          </div>

          <div class="tl-item">
            <span class="card-badge">v4.9.0 · 2026-12-05</span>
            <h3>{'v4.9.0 · 一键找高匹配客户、找客户时核实邮箱、减少退信' if zh else 'v4.9.0 · One-Step Buyer Search, Address Checks While Researching, Fewer Bounces'}</h3>
            <ul class="check-list">
              <li>{'找客户改成 3 步：填你的产品，选买家类型（品牌方、批发分销、进口商、零售）和国家，点「开始找客户」。软件用当地语言搜索，逐个打开公司官网核对，默认只显示高匹配的公司，并写明理由。' if zh else 'Finding buyers is now 3 steps: enter your product, pick buyer types (brands, wholesalers, importers, retailers) and countries, then click Start. BuyerNova searches in the local language, opens each company website to check the fit, and shows high-match companies first with the reasons.'}</li>
              <li>{'可以把公司标为「好客户」「不相关」或「同行」，不相关和同行以后不会再出现。' if zh else 'Mark a company as a good fit, not relevant, or a competitor; not-relevant and competitor sites stay out of later searches.'}</li>
              <li>{'找联系方式时就向对方的邮件服务器核实地址是否存在，无效地址直接丢弃，确认不了的第三方地址只允许手动发送，减少退信、保护您的发件域名。' if zh else 'While researching contacts, each published address is checked with the company’s mail server. Invalid addresses are dropped and unconfirmed third-party addresses are manual-only, which cuts bounces and protects your sending domain.'}</li>
              <li>{'不配置付费搜索接口也能使用；设置在重启和升级后保留，新版本第一次启动前自动备份本机数据。' if zh else 'Works without a paid search API; your settings survive restarts and upgrades, and local data is backed up automatically before a new version first runs.'}</li>
            </ul>
          </div>

          <div class="tl-item">
            <span class="card-badge">v4.8.0 · 2026-12-04</span>
            <h3>{'v4.8.0 · Windows 版自动更新' if zh else 'v4.8.0 · Automatic Updates on Windows'}</h3>
            <ul class="check-list">
              <li>{'Windows 版每 6 小时自动检查新版本，在后台下载并核对 SHA-256；下载好后点「重启并更新」，约 20 秒完成，客户数据不受影响。更新失败会自动回到旧版本。' if zh else 'The Windows build checks for new versions every 6 hours, downloads them in the background and verifies the SHA-256. Click “Restart and update” and it finishes in about 20 seconds without touching your data; a failed update rolls back to the previous version.'}</li>
              <li>{'打开新版本时，如果旧版本还在后台运行，新版本会自动接管，不再出现「装了新版打开还是旧版」。' if zh else 'Opening the new version now takes over from an older copy still running in the background, so you no longer see the old version after installing.'}</li>
              <li>{'检查更新失败时会明确提示，不再显示「已是最新」；开启 VPN 后不用重启软件也能检查。' if zh else 'A failed update check is now reported as a failure instead of “up to date”, and turning on a VPN works without restarting the app.'}</li>
              <li>{'从 4.7.0 或更早版本升级需要手动安装一次 4.8.0：解压到桌面或 D 盘的单独文件夹（不要放进 C 盘的 Program Files 文件夹，也不要在压缩包里直接打开）。之后的版本会自动更新。' if zh else 'Moving from 4.7.0 or earlier needs one manual install of 4.8.0: extract it to its own folder on the Desktop or D: (not the Program Files folder on C:, and not straight from inside the zip). Later versions update automatically.'}</li>
              <li>{'Mac 安装包暂未经过苹果公证：首次打开请右键 →「打开」（macOS 15 及以上在「隐私与安全性」里点「仍要打开」）。' if zh else 'The macOS build is not notarized yet: right-click → Open on first launch (macOS 15+: Privacy & Security → Open Anyway).'}</li>
            </ul>
          </div>

          <div class="tl-item">
            <span class="card-badge">v4.7.0 · 2026-12-03</span>
            <h3>{'v4.7.0 · Mac 版内置运行环境、开机自启可关闭、按卖家资料写开发信、发信合规确认与安全修复' if zh else 'v4.7.0 · Bundled macOS Runtime, Optional Auto-Start, Seller-Profile Copy, Send Compliance Notice & Security Fixes'}</h3>
            <ul class="check-list">
              <li>{'Mac 安装包内置 Python 3.11（Apple 芯片与 Intel 通用），新电脑不用再安装命令行开发者工具。' if zh else 'The macOS build now bundles Python 3.11 (Apple silicon and Intel), so a new Mac no longer needs Command Line Tools.'}</li>
              <li>{'开机自动启动改为设置里的开关，默认关闭；批量发信前需先确认一次 B2B 合规说明。' if zh else 'Start at login is now a setting (off by default), and bulk sending requires a one-time B2B compliance acknowledgement.'}</li>
              <li>{'开发信、跟进信和 12 个销售场景话术改为读取您自己的卖家资料，不再写死包装行业的起订量等说法。' if zh else 'Outreach, follow-ups and the 12 sales-playbook scenarios now use your own seller profile instead of fixed packaging-industry wording.'}</li>
              <li>{'安全修复：界面脚本注入、导入路径限制、安装包下载校验 SHA-256；确定失败的发送不再占用当日额度。' if zh else 'Security fixes (UI script injection, import path limits, SHA-256 check on in-app installer downloads); definitely-failed sends no longer use up the daily quota.'}</li>
              <li>{'Mac 安装包暂未经过苹果公证：首次打开请右键 →「打开」（macOS 15 及以上在「隐私与安全性」里点「仍要打开」）。' if zh else 'The macOS build is not notarized yet: right-click → Open on first launch (macOS 15+: Privacy & Security → Open Anyway).'}</li>
            </ul>
          </div>

          <div class="tl-item" style="border-left-color:#38bdf8">
            <span class="card-badge">v4.6.1 · 2026-11-30</span>
            <h3>{'v4.6.1 · 多品牌发件箱、已发邮件总台账与双端稳定性' if zh else 'v4.6.1 · Multi-Brand Senders, Sent Mail Ledger & Stability'}</h3>
            <ul class="check-list">
              <li>{'按品牌分别配置企业邮箱和签名，后续跟进与客户档案锁定对应品牌。' if zh else 'Separate mailboxes and signatures per brand; follow-ups and CRM records stay with the right brand.'}</li>
              <li>{'已发邮件总台账：按品牌、日期、关键词查看完整正文，一键转入客户档案。' if zh else 'Sent Mail Ledger: search by brand, date or keyword, read the full email, and move a contact into the CRM in one click.'}</li>
              <li>{'可选择只在对方当地工作时间发送；SQLite WAL 与自动重连减少断线；Windows 读取系统代理设置。' if zh else 'Optional sending only during the recipient’s local business hours; SQLite WAL and auto-reconnect reduce disconnects; Windows reads system proxy settings.'}</li>
            </ul>
          </div>
          <div class="tl-item" style="border-left-color:#38bdf8">
            <span class="card-badge">v4.5.2 · 2026-11-30</span>
            <h3>{'v4.5.2 · 5 步简化界面、跟进提醒与上手指南' if zh else 'v4.5.2 · Simplified 5-Step UI, Follow-Up Reminders & Onboarding Guide'}</h3>
            <ul class="check-list">
              <li>{'左侧菜单精简为 5 步：研究买家 → 写信 → 今日提醒 → 客户档案 → 设置，并加入 3 分钟上手指南。' if zh else 'The menu is reduced to 5 steps (research → write → today’s reminders → CRM → settings), with a 3-minute guide.'}</li>
              <li>{'按客户热度提醒跟进：报价、样品、PI 超过 3 天未动，意向客户 5 天未联系，老客户 45 天未下单。' if zh else 'Follow-up reminders by priority: quotes, samples or PIs untouched for 3 days, active leads silent for 5 days, past customers with no order in 45 days.'}</li>
              <li>{'研究结果入库前自动检查邮箱域名的 DNS MX 记录，并跳过媒体、榜单和评测类网站。' if zh else 'Before saving a result, the email domain’s DNS MX record is checked, and media, listing and review sites are skipped.'}</li>
            </ul>
          </div>
          <div class="tl-item" style="border-left-color:#38bdf8">
            <span class="card-badge">v4.5.1 · 2026-11-30</span>
            <h3>{'v4.5.1 · 公司资料补全、首封信质检与 12 个销售场景话术' if zh else 'v4.5.1 · Company Profiles, First-Email Quality Check & 12 Sales Scenarios'}</h3>
            <ul class="check-list">
              <li>{'读取对方官网的关于我们、联系、批发等公开页面，补全公司所在地、产品线和价格带等资料。' if zh else 'Reads a company’s public About, Contact and Wholesale pages to fill in location, product lines and price range.'}</li>
              <li>{'首封邮件 / WhatsApp / Telegram 文案按 8 项标准质检，拦截套话和称呼错误。' if zh else 'First-touch email / WhatsApp / Telegram drafts are checked against 8 quality rules that catch filler and wrong greetings.'}</li>
              <li>{'12 个外贸难题话术指导：嫌贵、起订量、报价后失联、要免费样品、催款等。' if zh else 'Guidance for 12 hard export-sales moments: price objections, MOQ, silence after a quote, free-sample requests, payment chasing and more.'}</li>
            </ul>
          </div>
          <div class="tl-item" style="border-left-color:#38bdf8">
            <span class="card-badge">v4.5.0 · 2026-11-29</span>
            <h3>{'v4.5.0 · 外贸客户档案库（CRM）与报价单据' if zh else 'v4.5.0 · Export CRM Vault & Quote Documents'}</h3>
            <ul class="check-list">
              <li>{'多邮箱归档、WhatsApp 聊天归档与 12 类外贸文件统一存进客户档案，每天自动本机和 iCloud 备份。' if zh else 'Multi-mailbox archiving, WhatsApp chat archiving and 12 export document types in one CRM, with daily local and iCloud backups.'}</li>
              <li>{'外箱 CBM 与计费重计算器；报价单 / PI / CI / PL 统一版式，一键邮件发送并存档。' if zh else 'Carton CBM and chargeable-weight calculator; one layout for Quotation / PI / CI / PL, sent by email and archived.'}</li>
            </ul>
          </div>
          <div class="tl-item" style="border-left-color:#38bdf8">
            <span class="card-badge">v4.4.0 · 2026-11-29</span>
            <h3>{'v4.4.0 · 售后客服邮箱过滤、24 小时体验卡与免费试搜' if zh else 'v4.4.0 · Support-Inbox Filter, 24-Hour Pass & Free Sandbox'}</h3>
            <ul class="check-list">
              <li>{'默认跳过 12 种语言的售后客服邮箱（support@、sav@、kundenservice@ 等）和工单系统域名，优先查看企业官网公开的批发页和 Impressum 页面。' if zh else 'Skips retail support inboxes in 12 languages (support@, sav@, kundenservice@ and ticketing domains) and checks the company’s published wholesale and Impressum pages first.'}</li>
              <li>{'新电脑免费试搜 3 次，24 小时体验卡每台电脑限 1 次。' if zh else '3 free searches on every new computer; the 24-hour pass is limited to one per machine.'}</li>
            </ul>
          </div>
          <div class="tl-item" style="border-left-color:#38bdf8">
            <span class="card-badge">v4.3.0 · 2026-11-28</span>
            <h3>{'v4.3.0 · 24 种语言的母语搜索词' if zh else 'v4.3.0 · Native Search Terms in 24 Languages'}</h3>
            <ul class="check-list">
              <li>{'按 24 种语言生成地道的行业搜索词，可选「英语 + 母语」或纯母语模式。' if zh else 'Idiomatic industry search terms in 24 languages, in English + local language or local-language-only mode.'}</li>
            </ul>
          </div>
          <div class="tl-item" style="border-left-color:#38bdf8">
            <span class="card-badge">v4.1.0 – v4.2.0 · 2026-11</span>
            <h3>{'v4.1.0 – v4.2.0 · 发信前 5 道检查与十步外贸 CRM' if zh else 'v4.1.0 – v4.2.0 · 5 Pre-Send Checks & 10-Stage CRM'}</h3>
            <ul class="check-list">
              <li>{'发信前 5 道检查（官网是否真在卖相关产品、邮箱域名是否有效等），人工审核后按 18–30 秒间隔发送。' if zh else 'Five pre-send checks (does the website really sell related products, is the email domain valid) and human review before sending at 18–30 s intervals.'}</li>
              <li>{'社媒帖子链接归一到品牌主页；十步外贸跟进 CRM。' if zh else 'Social post links resolved to brand profiles; a 10-stage export CRM.'}</li>
            </ul>
          </div>
        </div>
      </div>
    </section>"""

        write_page(
            "/changelog",
            zh,
            f"{'官方更新日志与安装包 SHA-256 安全校验' if zh else 'Release Changelog & SHA-256 Verification'} | {bname}",
            (
                f"查看 BuyerNova 从 v4.1 到 v{dl['latestVersion']} 的真实工程迭代记录、Windows/macOS 官方安装包下载及 SHA-256 安全哈希指纹。"
                if zh
                else f"Official BuyerNova v4.1–v{dl['latestVersion']} release history, engineering changelog, and SHA-256 checksums for macOS and Windows installers."
            ),
            changelog_body,
            [software_schema],
            active_nav="changelog",
        )

        # 8. DOCS & PLAYBOOKS INDEX: /docs
        doc_cards = "".join(
            f"""
        <div class="card">
          <span class="card-badge">{esc(a['categoryZh'] if zh else a['categoryEn'])} · {esc(a['dateModified'])}</span>
          <h3><a href="{pfx}/docs/{esc(a['slug'])}">{esc(a['titleZh'] if zh else a['titleEn'])}</a></h3>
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
          <h1>{'实战获客方法论与软件保姆级手册' if zh else 'B2B Outbound Playbooks & Product Documentation'}</h1>
          <p>{'系统讲解 24 国小语种母语买家研究方法、保护企业邮箱域名信誉的 5 道发前核验门禁、外贸工厂本地化 CRM 落地实践，以及 BuyerNova 在 macOS 与 Windows 上的免码试搜 3 次和离线机器码激活教程。' if zh else 'Explore practical engineering playbooks on 24-language native B2B buyer discovery, protecting your sending domain reputation with 5 pre-send verification gates, and completing BuyerNova installation, 3 free sandbox searches, and offline machine-code activation on macOS and Windows.'}</p>
        </div>
        <div class="docs-tools-grid">
          <div class="card" style="border:1.5px solid rgba(10,123,104,0.32);background:linear-gradient(135deg,rgba(16,185,129,0.07),rgba(37,99,235,0.05));display:flex;flex-direction:column;justify-content:space-between;gap:14px">
            <div>
              <span class="card-badge">{'🛠️ 免费在线工具 · DNS' if zh else '🛠️ FREE INTERACTIVE TOOL · DNS'}</span>
              <h2 style="margin:8px 0 6px;font-size:19px">{'外贸企业邮箱域名健康体检（MX / SPF / DMARC / DKIM）' if zh else 'Free Online Domain Email Health & SPF/DKIM/DMARC Checker'}</h2>
              <p style="margin:0;color:var(--muted);font-size:14px">{'输入您的企业域名，实时输出 0-100 送达就绪评分、可复制 DNS 修复代码，以及 30 封/天保守养号与 5% 硬退信熔断计算器。' if zh else 'Run a live DNS-over-HTTPS scan on your sending domain for a 0-100 deliverability score, copy-paste DNS fixes, and a 30/day (+10/week) ramp-up calculator.'}</p>
            </div>
            <div><a class="btn btn-primary btn-sm" href="{pfx}/tools/domain-health-checker">{'立即免费检测域名 →' if zh else 'Run Free DNS Check →'}</a></div>
          </div>
          <div class="card" style="border:1.5px solid rgba(10,123,104,0.32);background:linear-gradient(135deg,rgba(37,99,235,0.05),rgba(16,185,129,0.07));display:flex;flex-direction:column;justify-content:space-between;gap:14px">
            <div>
              <span class="card-badge">{'✍️ 免费在线工具 · 文案体检' if zh else '✍️ FREE INTERACTIVE TOOL · COPY'}</span>
              <h2 style="margin:8px 0 6px;font-size:19px">{'免费外贸开发信送达率与垃圾词检测工具' if zh else 'Free B2B Cold Email Deliverability & Spam-Trigger Checker'}</h2>
              <p style="margin:0;color:var(--muted);font-size:14px">{'粘贴开发信主题与正文，纯浏览器本地按 5 项透明规则即时输出 0-100 送达评分，并高亮高风险促销词、短链与低效 CTA。' if zh else 'Paste your subject line and body for an instant 0-100 client-side deliverability score across 5 transparent rules with highlighted spam triggers.'}</p>
            </div>
            <div><a class="btn btn-primary btn-sm" href="{pfx}/tools/cold-email-deliverability-checker">{'立即检测开发信文案 →' if zh else 'Check Email Copy Free →'}</a></div>
          </div>
          <div class="card" style="border:1.5px solid rgba(10,123,104,0.32);background:linear-gradient(135deg,rgba(16,185,129,0.06),rgba(14,165,233,0.06));display:flex;flex-direction:column;justify-content:space-between;gap:14px">
            <div>
              <span class="card-badge">{'⚙️ 免费在线工具 · DNS 生成' if zh else '⚙️ FREE INTERACTIVE TOOL · GENERATOR'}</span>
              <h2 style="margin:8px 0 6px;font-size:19px">{'免费 SPF & DMARC DNS 记录生成器' if zh else 'Free SPF & DMARC DNS Record Generator'}</h2>
              <p style="margin:0;color:var(--muted);font-size:14px">{'勾选腾讯/阿里/Google/Microsoft 365/Zoho/飞书企业邮，一键生成可复制 SPF 与 DMARC TXT 记录并预警 RFC 7208 10 次查询上限。' if zh else 'Select Tencent Exmail, Alibaba Mail, Google Workspace, Microsoft 365, Zoho, or Feishu to generate copy-paste SPF & DMARC TXT records with RFC 7208 lookup warnings.'}</p>
            </div>
            <div><a class="btn btn-primary btn-sm" href="{pfx}/tools/spf-dmarc-record-generator">{'立即生成 DNS 记录 →' if zh else 'Generate DNS Records →'}</a></div>
          </div>
        </div>
        <div class="card" style="margin-bottom:24px;border:1px solid rgba(10,123,104,0.28);background:rgba(16,185,129,0.04)">
          <p style="margin:0;font-size:14px">{'<strong>旗舰方案与研究枢纽：</strong>' if zh else '<strong>Flagship Hubs &amp; Research: </strong>'}<a href="{pfx}/solutions">{'外贸行业与市场方案总览' if zh else 'Export Solutions Hub'}</a> · <a href="{pfx}/integrations">{'企业邮箱、WhatsApp 与 MCP 集成中心' if zh else 'Integrations Hub (Mailboxes &amp; MCP)'}</a> · <a href="{pfx}/glossary">{'32 项外贸送达率与本地 CRM 术语表' if zh else '32-Term Deliverability &amp; Local CRM Glossary'}</a> · <a href="{pfx}/alternatives">{'Apollo / Hunter / Snov 竞品对比枢纽' if zh else 'B2B CRM &amp; Prospecting Alternatives Hub'}</a> · <a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'2026 开发信送达与回复实测基准（1,263 家）' if zh else '2026 Cold Email Deliverability Benchmark (1,263 Domains)'}</a> · <a href="{pfx}/about">{'关于 BuyerNova' if zh else 'About BuyerNova'}</a></p>
        </div>
        <div class="bento-grid">{doc_cards}</div>
      </div>
    </section>"""

        write_page(
            "/docs",
            zh,
            f"{'外贸小语种获客实战教程与官方安装文档' if zh else 'B2B Buyer Discovery Playbooks & Setup Docs'} | {bname}",
            (
                "学习如何用 24 国母语研究非英语市场的买家、用 5 道门禁保护企业邮箱域名信誉，以及完成 BuyerNova 免码试搜与机器码激活。"
                if zh
                else "Guides on 24-language B2B buyer research, protecting your email domain with 5 pre-send gates, and installing BuyerNova."
            ),
            docs_index_body,
            [],
            active_nav="docs",
        )

        # 8B-TOOLS. FREE TOOLS HUB: /tools
        tools_hub_url = f"{site_url}{pfx}/tools"
        tools_hub_schemas = [
            {
                "@type": "CollectionPage",
                "@id": f"{tools_hub_url}#page",
                "name": "免费外贸邮箱送达率工具箱" if zh else "Free B2B Email Deliverability Tools",
                "url": tools_hub_url,
                "description": (
                    "BuyerNova 免费外贸开发信送达率 3 件套：实时域名 MX/SPF/DKIM/DMARC 体检、纯前端开发信垃圾词评分，以及 SPF 与 DMARC DNS 记录生成器。"
                    if zh
                    else "Three free B2B export email deliverability tools: live SPF/DKIM/DMARC domain checker, cold email spam-trigger checker, and instant SPF & DMARC DNS generator."
                ),
                "isPartOf": {"@id": f"{site_url}#org"},
            },
            {
                "@type": "ItemList",
                "name": "BuyerNova Free Deliverability Suite" if not zh else "BuyerNova 外贸邮箱送达率免费工具套件",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": "Domain Email Health & SPF/DKIM/DMARC Checker" if not zh else "外贸域名邮箱健康体检工具",
                        "url": f"{site_url}{pfx}/tools/domain-health-checker",
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": "B2B Cold Email Deliverability & Spam-Trigger Checker" if not zh else "外贸开发信送达率与垃圾词检测工具",
                        "url": f"{site_url}{pfx}/tools/cold-email-deliverability-checker",
                    },
                    {
                        "@type": "ListItem",
                        "position": 3,
                        "name": "SPF & DMARC DNS Record Generator" if not zh else "SPF & DMARC DNS 记录生成器",
                        "url": f"{site_url}{pfx}/tools/spf-dmarc-record-generator",
                    },
                    {
                        "@type": "ListItem",
                        "position": 4,
                        "name": "B2B Cold Email Safe Ramp-Up Calculator" if not zh else "B2B 开发信安全养号排期计算器",
                        "url": f"{site_url}{pfx}/tools/ramp-up-calculator",
                    },
                    {
                        "@type": "ListItem",
                        "position": 5,
                        "name": "FOB, CIF & EXW Export Quote Calculator" if not zh else "外贸 FOB/CIF/EXW 出口报价与毛利计算器",
                        "url": f"{site_url}{pfx}/tools/export-quote-fob-cif-calculator",
                    },
                    {
                        "@type": "ListItem",
                        "position": 6,
                        "name": "Global B2B Cold Email Send-Time & Timezone Window Planner" if not zh else "外贸开发信跨时区发送时间排期计算器",
                        "url": f"{site_url}{pfx}/tools/send-time-window-planner",
                    },
                ],
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "免费工具" if zh else "Free Tools", "item": tools_hub_url},
                ],
            },
        ]
        playbook_filename = (
            "buyernova-5-day-export-outreach-playbook-zh.md"
            if zh
            else "buyernova-5-day-export-outreach-playbook.md"
        )
        playbook_md = (
            """# BuyerNova 免费 5 天 B2B 外贸开发信与送达率实战手册

> 定位：Local-First B2B Buyer Research & Export CRM（本地优先 B2B 买家研究与外贸 CRM）
> 官网工具箱：https://buyernova.com/zh/tools
> 技术支持：support@buyernova.com

---

## 第 1 天：SPF / DKIM / DMARC 与 Null MX 发前自检

**目标**：确保发件域名通过主流收件方身份认证，并在发信前剔除无 MX / 空 MX（RFC 7505）死地址。

1. 使用 [SPF & DMARC 记录生成器](https://buyernova.com/zh/tools/spf-dmarc-record-generator) 合并腾讯企业邮、阿里企业邮、Google Workspace 或 Microsoft 365，确保 SPF DNS 查询次数 <= 10（RFC 7208）。
2. 在域名后台开启 DKIM 签名，并发布 DMARC 监控记录：`v=DMARC1; p=none; rua=mailto:dmarc@yourdomain.com; pct=100`。
3. 用 [域名邮箱健康体检](https://buyernova.com/zh/tools/domain-health-checker) 实测目标发件域达到 85+ 分。
4. 发信前对收件人执行本地 MX + SMTP RCPT + Catch-All 校验，直接过滤 Null MX (`0 .`) 与明确不存在的收件箱。

---

## 第 2 天：24 语种原生买家搜索与欧洲 Impressum 公开信息核实

**目标**：避开英文红海关键词，直接定位真实进口商、区域批发商与合规采购联系人。

1. 用目标市场本地语言组合「产品品类名 + 商业角色词」（例如德语 `Großhandel` / `Importeur`、法语 `Grossiste`、西语 `Mayorista`、波兰语 `Hurtownia`）。
2. 优先查阅欧洲企业官网的 `Impressum`、`Mentions légales`、`Aviso Legal`、`Contact` 页面，核对公司法定名称、业务范围与公开采购/销售邮箱。
3. 剔除纯零售电商、目录聚合站与无关中介，保留有明确仓储/分销信号的 B2B 目标买家。

---

## 第 3 天：80 词无垃圾触发词首触开发信模板

**目标**：用纯文本、低摩擦、具象业务场景的 50-125 词短邮件换取真实回复，不带附件、不用短链、不伪造 `Re:`。

**英文首触示例（约 76 词）**：
- Subject: `Quick question on [Product Category] supply for [Company Name]`
- Body:
  Hi [Name],
  I noticed [Company Name] distributes [Product Line] in [Region].
  We manufacture [Specific Product] with [Key Cert / Spec, e.g., CE / RoHS / ISO 9001] and low MOQ trial runs for regional wholesalers.
  Would it make sense to send our 1-page spec sheet and FOB price range for Q2 comparison, or are you all set with current suppliers?
  Best regards,
  [Your Name] | [Company]

写完后先贴入 [开发信垃圾词检测](https://buyernova.com/zh/tools/cold-email-deliverability-checker) 自测，确保无 35+ 垃圾触发词。

---

## 第 4 天：30 封/天（每周 +10）保守阶梯养号与 5% 硬退信熔断

**目标**：保护自有企业邮域名信誉，杜绝一次性大批量群发导致的进垃圾箱或封号。

| 阶段 | 每日建议上限 | 发送节奏 | 熔断红线 |
| --- | --- | --- | --- |
| 第 1 周 | 30 封/天 | 随机间隔 90-180 秒 | 硬退信率 >= 5% 立即暂停 |
| 第 2 周 | 40 封/天 (+10/周) | 分时段小批次发送 | 复查退信原因并清洗名单 |
| 第 3 周 | 50 封/天 (+10/周) | 优先跟进已互动线索 | 保持 DMARC 报告零异常 |
| 第 4 周 | 60 封/天 (+10/周) | 稳定常态节奏 | 维持投诉率 < 0.1% |

---

## 第 5 天：A/B/C 选择题微回复跟进与本地 SQLite CRM 沉淀

**目标**：降低买家回复门槛，并把客户资产 100% 留在团队本地。

**第 3-5 天轻跟进示例（A/B/C 选择题）**：
> Hi [Name], quick check-in on my note below. Which letter fits best right now?
> A) Send the 1-page spec sheet and price range
> B) Reach back out next quarter
> C) Not a fit for [Company Name]
> Just reply A, B, or C. Thanks!

**本地 SQLite CRM 复盘清单**：
1. 记录每家买家的国家、语种、MX/Catch-All 状态、首触日期与 A/B/C 回复状态。
2. 所有客户名单、跟进日志与模板存储在本地 SQLite 数据库，不上传第三方共享云库，避免客户流失。
3. 下载 BuyerNova 桌面端（免码试搜 3 次）：https://buyernova.com/zh/products/buyer-radar
"""
            if zh
            else """# BuyerNova Free 5-Day B2B Export Outreach & Deliverability Playbook

> Positioning: Local-First B2B Buyer Research & Export CRM
> Free Toolkit: https://buyernova.com/tools
> Support: support@buyernova.com

---

## Day 1: SPF, DKIM, DMARC & Null MX Pre-Check

**Goal**: Authenticate your sending domain and filter dead or Null MX (RFC 7505) recipient domains before your first send.

1. Use the [SPF & DMARC Record Generator](https://buyernova.com/tools/spf-dmarc-record-generator) to merge your mail providers (Google Workspace, Microsoft 365, Zoho, Tencent Exmail, or Alibaba Mail) while keeping SPF DNS lookups at or below 10 (RFC 7208).
2. Enable DKIM signing in your mail admin console and publish a monitoring DMARC record: `v=DMARC1; p=none; rua=mailto:dmarc@yourdomain.com; pct=100`.
3. Run the [Domain Email Health Checker](https://buyernova.com/tools/domain-health-checker) and confirm a score of 85+ before outreach.
4. Run local MX + SMTP RCPT + Catch-All verification on your recipient list and remove Null MX (`0 .`) or invalid addresses.

---

## Day 2: 24-Language Buyer & EU Impressum Discovery

**Goal**: Move beyond crowded English queries and find real regional wholesalers, importers, and distributors directly.

1. Combine local-language product keywords with commercial role terms (for example: German `Großhandel` / `Importeur`, French `Grossiste`, Spanish `Mayorista`, Italian `Grossista`, Polish `Hurtownia`).
2. Inspect official EU legal pages (`Impressum`, `Mentions légales`, `Aviso Legal`, `Contact`) to verify legal company names, distribution scope, and public business contact emails.
3. Exclude retail-only shops and directory aggregators; prioritize accounts with clear B2B distribution or warehouse signals.

---

## Day 3: 80-Word First-Touch Email Without Spam Triggers

**Goal**: Earn replies with a plain-text, 50-125 word email that avoids attachments, URL shorteners, fake `Re:` prefixes, and promotional hype.

**Example First-Touch Draft (~76 words)**:
- Subject: `Quick question on [Product Category] supply for [Company Name]`
- Body:
  Hi [Name],
  I noticed [Company Name] distributes [Product Line] in [Region].
  We manufacture [Specific Product] with [Key Cert / Spec, e.g., CE / RoHS / ISO 9001] and flexible trial MOQs for regional wholesalers.
  Would it help if I sent our 1-page spec sheet and FOB price range for your next supplier review, or are you all set for this quarter?
  Best regards,
  [Your Name] | [Company]

Before sending, paste your draft into the [Cold Email Deliverability Checker](https://buyernova.com/tools/cold-email-deliverability-checker) to clear all 35+ spam-trigger phrases.

---

## Day 4: Safe 30/day (+10/week) Ramp & 5% Hard-Bounce Guard

**Goal**: Protect your corporate mailbox reputation with a conservative daily schedule and strict bounce protection.

| Week | Daily Cap | Pacing | Safety Stop |
| --- | --- | --- | --- |
| Week 1 | 30/day | Staggered intervals (90-180s) | Auto-pause if hard bounces >= 5% |
| Week 2 | 40/day (+10/week) | Split into morning/afternoon batches | Audit bounces and clean list |
| Week 3 | 50/day (+10/week) | Prioritize verified & engaged domains | Review DMARC aggregate reports |
| Week 4 | 60/day (+10/week) | Steady conservative cadence | Keep complaint rate < 0.1% |

---

## Day 5: A/B/C Micro-Reply Follow-Up & Local SQLite CRM Logging

**Goal**: Make replying effortless for busy buyers and keep every customer record private on your own machine.

**Day 4-5 Micro-Reply Follow-Up**:
> Hi [Name], quick check-in on my note below. Which option fits best right now?
> A) Send the 1-page spec sheet and FOB range
> B) Follow up next quarter
> C) Not a fit for [Company Name]
> A quick letter reply is plenty. Thanks!

**Local SQLite CRM Routine**:
1. Log each buyer's country, language, MX/Catch-All status, first-touch date, and A/B/C response tag.
2. Keep all buyer lists, notes, and outreach history inside a local-first SQLite database on your Mac or Windows machine instead of shared cloud lists.
3. Download BuyerNova Desktop Free (3 Sandbox Searches): https://buyernova.com/products/buyer-radar
"""
        )
        playbook_md_json = json.dumps(playbook_md, ensure_ascii=False)
        tools_hub_body = f"""
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / {'免费工具' if zh else 'Free Tools'}</p>
        <div class="section-head" style="text-align:left;max-width:880px;margin:0 0 26px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'免费在线套件 · 无需注册 · 保护外贸发件域名信誉' if zh else 'FREE INTERACTIVE SUITE · ZERO SIGNUP · PROTECT SENDER REPUTATION'}</div>
          <h1 style="font-size:clamp(30px,4.6vw,48px);line-height:1.12;margin:0 0 14px">{'免费外贸邮箱工具箱：DNS 体检、开发信检测与 SEO/GEO 插件' if zh else 'Free B2B Email Deliverability Tools (DNS & Copy) & SEO/GEO Extension'}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px">{'免费外贸邮箱工具箱由 BuyerNova 提供，包含 4 款零注册、本地优先的实用工具：按 RFC 7208 生成合规 SPF 与 DMARC 记录、通过 Cloudflare DoH 实时检测发件域名 MX/SPF/DKIM/DMARC 健康度、纯前端排查开发信垃圾触发词，以及已上架 Chrome 与 Edge 官方商店的免费开源 SEO & GEO Auditor 插件与 CLI。' if zh else 'BuyerNova offers Free B2B Email Deliverability Tools (DNS & Copy) built for export teams and indie founders: generate compliant SPF and DMARC DNS records under the RFC 7208 10-lookup limit, run live Cloudflare DoH domain authentication scans, audit cold email copy locally in your browser, and check any webpage with our published Chrome and Edge SEO & GEO Auditor extension and CLI.'}</p>
          <p style="margin:10px 0 0;font-size:13px;color:var(--muted)">{'作者：Hugo He · 更新日期：Updated ' + LASTMOD_TOKEN + ' · 延伸阅读：' if zh else 'By Hugo He · Updated ' + LASTMOD_TOKEN + ' · Related: '}<a href="{pfx}/glossary">{'外贸送达率与本地 CRM 术语表' if zh else 'Deliverability &amp; Local CRM Glossary'}</a> · <a href="{pfx}/integrations">{'企业邮箱与 7 工具 MCP 集成中心' if zh else 'Mailbox &amp; 7-Tool MCP Integrations'}</a></p>
        </div>

        <aside class="ext-install-bar" aria-label="{'Chrome 与 Edge 免费插件快速安装栏' if zh else 'Free Chrome and Edge Extension Install Bar'}">
          <div class="ext-install-copy">
            <span class="ext-install-kicker">{'🚀 CHROME &amp; EDGE 双商店已上架 · MIT 开源 v3.2.0 · 免费免注册' if zh else '🚀 LIVE ON CHROME &amp; EDGE STORES · MIT v3.2.0 · FREE &amp; ZERO SIGNUP'}</span>
            <h2>{'一键安装免费 SEO &amp; GEO Auditor 浏览器插件或运行 CLI / MCP' if zh else 'Install the Free SEO &amp; GEO Auditor Extension or Run via CLI / MCP'}</h2>
            <p>{'100% 本地运行：按 13 项 Google / Bing 官方标准体检任意网页与整站（10–100 页），生成修复代码与 /llms.txt。' if zh else '100% local execution: audit any page or whole site (10-100 pages) against 13 official Google &amp; Microsoft standards with copy-paste fixes and /llms.txt.'}</p>
          </div>
          <div class="ext-install-actions">
            <div class="ext-install-btns">
              <a class="btn btn-primary btn-sm" href="https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">{'安装 Chrome 插件 (免费) →' if zh else 'Add to Chrome (Free) →'}</a>
              <a class="btn btn-secondary btn-sm" href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn" target="_blank" rel="noopener">{'安装 Microsoft Edge 插件 →' if zh else 'Add to Microsoft Edge →'}</a>
            </div>
            <div class="ext-install-cli">
              <span>{'CLI / MCP：' if zh else 'CLI / MCP:'}</span>
              <code>npx github:Alexanderhe1212/open-backlink-kit</code>
              <a href="{pfx}/integrations#mcp-server" style="text-decoration:underline">{'7 工具 MCP 说明 →' if zh else '7-Tool MCP Docs →'}</a>
            </div>
          </div>
        </aside>

        <div class="tools-funnel-bar" aria-label="{'外贸发信全链路步骤' if zh else 'Full-funnel deliverability workflow'}">
          <a class="tools-funnel-item" href="{pfx}/tools/spf-dmarc-record-generator">
            <span class="tools-funnel-num">{'第 1 步 · 生成配置' if zh else 'STEP 1 · GENERATE'}</span>
            <strong>{'SPF & DMARC 记录' if zh else 'Build SPF & DMARC'}</strong>
            <span>{'一键合并多邮箱服务商 →' if zh else 'Merge providers under 10 lookups →'}</span>
          </a>
          <a class="tools-funnel-item" href="{pfx}/tools/domain-health-checker">
            <span class="tools-funnel-num">{'第 2 步 · 实时体检' if zh else 'STEP 2 · VERIFY DNS'}</span>
            <strong>{'在线 DNS 健康评分' if zh else 'Live DNS Health Scan'}</strong>
            <span>{'Cloudflare DoH 0-100 评分 →' if zh else 'Live MX, SPF, DMARC & DKIM →'}</span>
          </a>
          <a class="tools-funnel-item" href="{pfx}/tools/cold-email-deliverability-checker">
            <span class="tools-funnel-num">{'第 3 步 · 打磨文案' if zh else 'STEP 3 · AUDIT COPY'}</span>
            <strong>{'开发信垃圾词检测' if zh else 'Clean Cold Email Copy'}</strong>
            <span>{'纯前端高亮风险词与短链 →' if zh else '100% local copy & CTA check →'}</span>
          </a>
          <a class="tools-funnel-item" href="{pfx}/products/buyer-radar">
            <span class="tools-funnel-num">{'第 4 步 · 安全发信' if zh else 'STEP 4 · SAFE SEND'}</span>
            <strong>{'BuyerNova 桌面端' if zh else 'BuyerNova Desktop'}</strong>
            <span>{'30/day (+10/wk) 免费下载 →' if zh else '30/day (+10/wk) Free Download →'}</span>
          </a>
        </div>

        <section class="qec-section" id="email-copy-checker" data-zh="{'1' if zh else '0'}" aria-labelledby="qecTitle">
          <div class="qec-head">
            <div>
              <span class="card-badge">{'⚡ 1 秒纯前端检测 · 零后端零上传 · 导出 PNG 体检卡' if zh else '⚡ 1-SECOND CLIENT-SIDE CHECKER · ZERO UPLOAD · PNG SCORECARD'}</span>
              <h2 id="qecTitle">{'外贸开发信垃圾风险与 AI 腔 1 秒体检器' if zh else 'Cold Email Spam-Risk & AI-Slop 1-Second Checker'}</h2>
              <p>{'直接粘贴外贸开发信主题与正文，100% 浏览器本地实时输出 0-100 送达与真人语气评分：自动排查促销垃圾词与全大写、高频 AI 套话、50-125 词推荐篇幅与低门槛提问 CTA，并支持一键导出高清 PNG 体检评分卡。' if zh else 'Paste your B2B outreach subject and body for an instant 0-100 Deliverability and Human-Tone Score directly in your browser. Checks spam-trigger phrases, ALL CAPS, AI-slop tells, the 50-125 word sweet spot, links, and low-friction CTAs with 1-click PNG scorecard export.'}</p>
            </div>
          </div>

          <div class="qec-grid">
            <div class="qec-panel">
              <div>
                <label class="qec-label" for="qecSubject">{'邮件主题行（Subject）' if zh else 'Email Subject Line'}</label>
                <input id="qecSubject" class="qec-input" type="text" autocomplete="off" placeholder="{'例如：Quick question on CNC aluminum housings for NordWerk' if zh else 'e.g., Quick question on CNC aluminum housings for NordWerk'}" />
              </div>
              <div>
                <label class="qec-label" for="qecBody">{'开发信正文（Body）' if zh else 'Email Body'}</label>
                <textarea id="qecBody" class="qec-textarea" placeholder="{'在此粘贴英文或双语开发信正文，或点击下方「一键加载示例开发信」立即体验 1 秒评分...' if zh else 'Paste your B2B outreach email body here, or click Load Sample Email below for an instant demo...'}"></textarea>
              </div>
              <div class="qec-btn-row">
                <button type="button" class="btn btn-primary btn-sm" id="qecAnalyzeBtn">🔍 {'1 秒检测评分' if zh else 'Analyze Copy'}</button>
                <button type="button" class="btn btn-secondary btn-sm" id="qecSampleBtn">🧪 {'一键加载示例开发信' if zh else 'Load Sample Email'}</button>
                <button type="button" class="btn btn-secondary btn-sm" id="qecCleanBtn">✨ {'加载高分真人范例' if zh else 'Try Clean B2B Draft'}</button>
              </div>
              <noscript><p style="margin:4px 0 0;font-size:12.5px;color:var(--muted)">{'当前浏览器未启用 JavaScript。本工具检测规则：避开促销垃圾词与全大写、删除高频 AI 套话、正文控制在 50-125 词、首触不超过 1 条链接并以低门槛提问结尾。' if zh else 'JavaScript is disabled. Core B2B deliverability rules: avoid spam triggers and ALL CAPS, remove AI-slop filler, target 50-125 words, keep links to 1 or fewer, and end with a low-friction question CTA.'}</p></noscript>
            </div>

            <div class="qec-score-card" aria-live="polite">
              <div class="qec-score-top">
                <div class="qec-score-ring">
                  <span class="qec-score-num" id="qecScoreNum">--</span>
                  <span class="qec-score-max">/ 100</span>
                </div>
                <span class="qec-grade-pill" id="qecGradePill">{'等待输入开发信' if zh else 'Waiting for copy'}</span>
              </div>

              <div class="qec-metrics">
                <div class="qec-metric" id="qecMetricSpam">
                  <div class="qec-metric-label">{'1. 垃圾触发词与全大写' if zh else '1. Spam Triggers & CAPS'}</div>
                  <div class="qec-metric-val">0</div>
                  <div class="qec-metric-sub">{'粘贴文案后立即扫描' if zh else 'Paste copy to scan'}</div>
                </div>
                <div class="qec-metric" id="qecMetricAi">
                  <div class="qec-metric-label">{'2. AI 腔与模板套话' if zh else '2. AI-Slop Tells'}</div>
                  <div class="qec-metric-val">0</div>
                  <div class="qec-metric-sub">{'识别高频模板套话与空洞修饰' if zh else 'Catches generic template filler'}</div>
                </div>
                <div class="qec-metric" id="qecMetricWords">
                  <div class="qec-metric-label">{'3. 词数黄金区间' if zh else '3. Word Count Sweet Spot'}</div>
                  <div class="qec-metric-val">0</div>
                  <div class="qec-metric-sub">{'推荐 B2B 篇幅 50-125 词' if zh else 'Target 50-125 words'}</div>
                </div>
                <div class="qec-metric" id="qecMetricLinks">
                  <div class="qec-metric-label">{'4. 链接数与轻提问 CTA' if zh else '4. Links & Soft CTA'}</div>
                  <div class="qec-metric-val">0</div>
                  <div class="qec-metric-sub">{'建议 <=1 条链接 + 提问结尾' if zh else 'Target <=1 link + question CTA'}</div>
                </div>
              </div>

              <div class="qec-flags" id="qecFlags">
                <span class="qec-flag-chip ok">{'点击「一键加载示例开发信」1 秒体验评分与 PNG 报告导出' if zh else 'Click "Load Sample Email" to preview instant scoring & PNG scorecard export'}</span>
              </div>

              <div class="qec-btn-row">
                <button type="button" class="btn btn-primary btn-sm" id="qecExportPngBtn">🖼️ {'一键导出 PNG 体检评分卡' if zh else 'Export PNG Scorecard'}</button>
                <a class="btn btn-secondary btn-sm" href="{pfx}/tools/cold-email-deliverability-checker">{'完整 35+ 规则深度版 →' if zh else 'Full 35+ Rule Analyzer →'}</a>
              </div>
              <p class="qec-status" id="qecStatus"></p>

              <div class="qec-cta-strip">
                <span>{'文案过关后，用 BuyerNova 桌面端本地核验真实买家邮箱并按 30/day (+10/week) 安全发信。' if zh else 'Copy looks clean? Verify buyer mailboxes locally and send safely at 30/day (+10/week) with BuyerNova.'}</span>
                <a class="btn btn-secondary btn-sm" href="{pfx}/activate?plan=trial">{'⚡ ¥39 / $9 24h 体验卡 →' if zh else '⚡ $9 / ¥39 24-Hour Pass →'}</a>
              </div>
            </div>
          </div>
        </section>

        <div class="tools-hub-grid">
          <article class="tool-hub-card">
            <div>
              <span class="tool-hub-step">🛡️ {'工具 1 · 实时 DNS 检测' if zh else 'TOOL 1 · LIVE DNS CHECK'}</span>
              <h2 style="margin:12px 0 8px;font-size:21px;line-height:1.28">{'域名邮箱健康与 SPF/DKIM/DMARC 体检' if zh else 'Domain Email Health & SPF/DKIM/DMARC Checker'}</h2>
              <p style="margin:0;color:var(--muted);font-size:14px;line-height:1.6">{'通过 Cloudflare DNS-over-HTTPS 实时查询您的发件域名，3 秒输出 0-100 送达就绪评分、可复制 DNS 修复代码，以及 30 封/天保守养号计算器。' if zh else 'Run a live Cloudflare DNS-over-HTTPS scan on your sending domain for a transparent 0-100 deliverability score, copy-paste DNS fixes, and a 30/day (+10/week) ramp-up calculator.'}</p>
              <ul class="tool-hub-list">
                <li>{'并行检测 MX、SPF、DMARC 与 7 个常见 DKIM 选择器' if zh else 'Checks MX, SPF, DMARC & 7 common DKIM selectors'}</li>
                <li>{'内置 30 封/天（每周 +10）与 5% 硬退信熔断排期表' if zh else 'Built-in 30/day (+10/week) & 5% bounce stop planner'}</li>
                <li>{'一键复制体检摘要与推荐 DNS 记录' if zh else 'Copy-paste fix snippets & shareable score summary'}</li>
              </ul>
            </div>
            <div>
              <a class="btn btn-primary" style="width:100%;justify-content:center" href="{pfx}/tools/domain-health-checker">{'立即体检发件域名 →' if zh else 'Run Live DNS Check →'}</a>
            </div>
          </article>

          <article class="tool-hub-card">
            <div>
              <span class="tool-hub-step">✍️ {'工具 2 · 纯前端文案体检' if zh else 'TOOL 2 · 100% CLIENT-SIDE'}</span>
              <h2 style="margin:12px 0 8px;font-size:21px;line-height:1.28">{'B2B 外贸开发信送达率与垃圾词检测' if zh else 'B2B Cold Email Deliverability & Spam-Trigger Checker'}</h2>
              <p style="margin:0;color:var(--muted);font-size:14px;line-height:1.6">{'粘贴开发信主题行与正文，100% 浏览器本地按 5 项透明规则即时打分，自动标红促销垃圾词、伪造 Re:/Fwd:、短链与附件风险。' if zh else 'Paste your subject line and body for an instant 0-100 Deliverability and Reply-Readiness Score across 5 transparent rules with highlighted spam triggers and zero data upload.'}</p>
              <ul class="tool-hub-list">
                <li>{'实时标红 35+ 英文高风险垃圾触发词与短链接' if zh else 'Highlights 35+ spam phrases, URL shorteners & ALL CAPS'}</li>
                <li>{'自动检查 50-125 词黄金篇幅与低门槛回复 CTA' if zh else 'Checks 50-125 word target length & low-friction CTA'}</li>
                <li>{'内置高风险推销模板 vs 高回复精准外贸模板对比' if zh else 'One-click Risky vs Clean B2B export draft presets'}</li>
              </ul>
            </div>
            <div>
              <a class="btn btn-primary" style="width:100%;justify-content:center" href="{pfx}/tools/cold-email-deliverability-checker">{'立即检测开发信文案 →' if zh else 'Audit Email Copy Free →'}</a>
            </div>
          </article>

          <article class="tool-hub-card">
            <div>
              <span class="tool-hub-step">⚙️ {'工具 3 · DNS 记录生成' if zh else 'TOOL 3 · INSTANT GENERATOR'}</span>
              <h2 style="margin:12px 0 8px;font-size:21px;line-height:1.28">{'SPF & DMARC DNS 记录生成器' if zh else 'SPF & DMARC DNS Record Generator'}</h2>
              <p style="margin:0;color:var(--muted);font-size:14px;line-height:1.6">{'勾选腾讯企业邮、阿里企业邮、Google Workspace、Microsoft 365、Zoho 或飞书邮箱，即时生成标准 TXT 记录并预警 RFC 7208 10 次查询上限。' if zh else 'Select Tencent Exmail, Alibaba Mail, Google Workspace, Microsoft 365, Zoho, or Feishu to instantly build copy-paste SPF & DMARC TXT records with RFC 7208 lookup warnings.'}</p>
              <ul class="tool-hub-list">
                <li>{'支持多邮箱服务商合并 + 自定义 include 与 IPv4' if zh else 'Multi-provider merge + custom include & IPv4/CIDR'}</li>
                <li>{'实时计算 SPF DNS 查询次数并预警 10 次硬上限' if zh else 'Live RFC 7208 10-lookup meter prevents PermError'}</li>
                <li>{'附 Cloudflare / 腾讯云 DNSPod / 阿里云配置清单' if zh else 'Includes Cloudflare, DNSPod & Aliyun setup checklist'}</li>
              </ul>
            </div>
            <div>
              <a class="btn btn-primary" style="width:100%;justify-content:center" href="{pfx}/tools/spf-dmarc-record-generator">{'立即生成 SPF & DMARC →' if zh else 'Generate SPF & DMARC →'}</a>
            </div>
          </article>

          <article class="tool-hub-card">
            <div>
              <span class="tool-hub-step">📈 {'工具 4 · 6 周安全养号排期' if zh else 'TOOL 4 · 6-WEEK RAMP PLANNER'}</span>
              <h2 style="margin:12px 0 8px;font-size:21px;line-height:1.28">{'B2B 开发信安全养号排期计算器' if zh else 'B2B Cold Email Safe Ramp-Up Calculator'}</h2>
              <p style="margin:0;color:var(--muted);font-size:14px;line-height:1.6">{'输入 1-10 个企业邮箱、单箱起步上限（默认 30 封/天）、每周增量（+10 封）与目标上限（100-150 封/天），自动生成 6 周发信排期表与 <=3% 恢复 / <=5% 硬退信熔断红线。' if zh else 'Enter 1 to 10 corporate mailboxes, starting daily cap (default 30/day), weekly increment (+10/week), and ceiling (100-150/day) for a 6-week schedule with <=3% recovery and <=5% bounce pause guardrails.'}</p>
              <ul class="tool-hub-list">
                <li>{'实时计算 6 周每周发信上限与累计安全外发总量' if zh else 'Live 6-week daily caps &amp; cumulative safe volume'}</li>
                <li>{'明确标出 <=3% 恢复线与 <=5% 硬退信暂停熔断封数' if zh else 'Weekly <=3% recovery &amp; <=5% hard-bounce pause caps'}</li>
                <li>{'一键复制 Markdown 排期表，零登录纯前端本地计算' if zh else '1-click Markdown schedule copy, 100% browser local'}</li>
              </ul>
            </div>
            <div>
              <a class="btn btn-primary" style="width:100%;justify-content:center" href="{pfx}/tools/ramp-up-calculator">{'打开安全养号计算器 →' if zh else 'Open Safe Ramp-Up Calculator →'}</a>
            </div>
          </article>

          <article class="tool-hub-card">
            <div>
              <span class="tool-hub-step">🚢 {'工具 5 · INCOTERMS 2020 报价核算' if zh else 'TOOL 5 · INCOTERMS 2020 QUOTE CALC'}</span>
              <h2 style="margin:12px 0 8px;font-size:21px;line-height:1.28">{'外贸 FOB / CIF / EXW 报价与毛利计算器' if zh else 'FOB / CIF / EXW Export Quote &amp; Margin Calculator'}</h2>
              <p style="margin:0;color:var(--muted);font-size:14px;line-height:1.6">{'输入工厂 EXW 成本、订单数量、中国港杂拖车费、国际海/空运费、110% 投保加成海运险、USD/CNY 汇率与目标毛利率，实时输出 EXW/FOB/CIF 单价、总价与毛利，一键复制给买家。' if zh else 'Enter unit EXW factory cost, quantity, China local port/trucking fees, ocean/air freight, marine insurance (110% CIF rule), USD/CNY rate, and target gross margin for instant EXW/FOB/CIF unit &amp; total quotes.'}</p>
              <ul class="tool-hub-list">
                <li>{'按国际惯例 110% CIF 投保加成自动反算海运保险与到岸价' if zh else 'Applies standard 110% CIF marine insurance rule automatically'}</li>
                <li>{'同步换算 USD/CNY 毛利润与 FOB/CIF 净毛利率对比' if zh else 'Instant USD/CNY gross profit plus FOB vs CIF margin view'}</li>
                <li>{'100% 浏览器本地计算，支持一键复制完整报价单明细' if zh else '100% client-side with 1-click copy quote breakdown'}</li>
              </ul>
            </div>
            <div>
              <a class="btn btn-primary" style="width:100%;justify-content:center" href="{pfx}/tools/export-quote-fob-cif-calculator">{'打开 FOB/CIF 报价计算器 →' if zh else 'Open FOB/CIF Quote Calculator →'}</a>
            </div>
          </article>

          <article class="tool-hub-card">
            <div>
              <span class="tool-hub-step">🌍 {'工具 6 · 跨时区发信排期' if zh else 'TOOL 6 · GLOBAL SEND-TIME PLANNER'}</span>
              <h2 style="margin:12px 0 8px;font-size:21px;line-height:1.28">{'外贸开发信跨时区发送时间排期计算器' if zh else 'Global B2B Cold Email Send-Time &amp; Timezone Planner'}</h2>
              <p style="margin:0;color:var(--muted);font-size:14px;line-height:1.6">{'选择发件方时区（默认中国 UTC+8）与全球 10 大买家市场，将买家当地 08:30-17:30 工作日窗口实时换算为您的本地发送时段，标出周二至周四上午黄金重叠与周五下午/周末预警。' if zh else 'Pick your exporter timezone (default China UTC+8) and up to 10 target buyer regions to convert 08:30-17:30 buyer business hours into exact local send slots with Tue-Thu morning highlights and weekend guardrails.'}</p>
              <ul class="tool-hub-list">
                <li>{'覆盖欧美、DACH、法国、UAE/沙特、日韩、巴西、墨西哥与澳洲' if zh else 'Covers US East/West, UK, DACH, France, UAE/Saudi, JP/KR, BR, MX &amp; AU'}</li>
                <li>{'高亮周二至周四 08:30-10:30 买家晨间黄金到达窗口与周末避坑提示' if zh else 'Highlights Tue-Thu 08:30-10:30 morning arrival &amp; Friday PM warnings'}</li>
                <li>{'100% 浏览器本地计算，支持一键复制完整跨时区发信排期表' if zh else '100% client-side with 1-click Copy Send Schedule button'}</li>
              </ul>
            </div>
            <div>
              <a class="btn btn-primary" style="width:100%;justify-content:center" href="{pfx}/tools/send-time-window-planner">{'打开跨时区发信排期工具 →' if zh else 'Open Send-Time Planner →'}</a>
            </div>
          </article>

          <article class="tool-hub-card">
            <div>
              <span class="tool-hub-step">🚀 {'开源插件 7 · Chrome & Edge 双商店已上架' if zh else 'OPEN SOURCE 7 · LIVE ON CHROME & EDGE STORES'}</span>
              <h2 style="margin:12px 0 8px;font-size:21px;line-height:1.28">{'SEO & GEO 一键体检与整站 AI 增长插件 (v3.2)' if zh else 'SEO & GEO Auditor & Whole-Site AI Growth Kit (v3.2)'}</h2>
              <p style="margin:0;color:var(--muted);font-size:14px;line-height:1.6">{'MIT 开源零依赖工具包：支持 Chrome / Edge 官方商店插件（EN/中文双语）、npx 命令行与 MCP Server。按 Google/Bing 官方 13 项标准体检单页或整站（10–100 页），直接展开修复代码并导出 30 天 AI 增长方案。' if zh else 'Zero-dependency MIT toolkit spanning the official Chrome Web Store & Microsoft Edge Add-ons extension (EN/ZH), npx CLI, and stdio MCP Server. Audits single pages or whole sites (10–100 pages) against 13 official Google & Microsoft standards with copy-paste fixes and a 30-day AI growth plan.'}</p>
              <ul class="tool-hub-list">
                <li>{'13 项 Google/微软官方 SEO & GEO 体检 + 每项标红直接展开修复代码' if zh else '13-point official Google & Microsoft SEO/GEO audit with inline Fix Code drawer'}</li>
                <li>{'一键整站 5 维扫描（支持自选 10/25/50/100 页）+ /llms.txt 自动生成' if zh else '1-click whole-site 5-dimension scan (10/25/50/100 pages) + /llms.txt generator'}</li>
                <li>{'100% 本地运行零上传，含整改前后分数对比与 30 天 AI 增长方案' if zh else '100% local execution, zero telemetry, Before/After tracking & 30d AI plan'}</li>
              </ul>
            </div>
            <div style="display:flex;flex-direction:column;gap:8px">
              <a class="btn btn-primary" style="width:100%;justify-content:center" href="https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">{'免费安装 Chrome 官方插件 →' if zh else 'Add to Chrome (Free) →'}</a>
              <div style="display:flex;justify-content:center;gap:14px;font-size:13px">
                <a style="color:var(--muted);text-decoration:underline" href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn" target="_blank" rel="noopener">{'Edge 商店安装 ↗' if zh else 'Edge Add-ons ↗'}</a>
                <a style="color:var(--muted);text-decoration:underline" href="https://github.com/Alexanderhe1212/open-backlink-kit" target="_blank" rel="noopener">{'GitHub 源码 / CLI / MCP ↗' if zh else 'GitHub / CLI / MCP ↗'}</a>
              </div>
            </div>
          </article>
        </div>

        <aside class="card" id="next-step-crm-strip" aria-label="{'从免费自检升级到本地外贸 CRM' if zh else 'Next step from free checks to local-first export CRM'}" style="margin:24px 0;border:1px solid rgba(10,123,104,0.32);background:linear-gradient(135deg,rgba(16,185,129,0.06),rgba(15,23,42,0.02))">
          <div style="display:flex;flex-wrap:wrap;gap:18px;align-items:center;justify-content:space-between">
            <div style="flex:1 1 300px;min-width:0">
              <span class="card-badge">{'🚀 下一步：把免费自检接上本地外贸 CRM' if zh else '🚀 NEXT STEP · FROM FREE CHECKS TO LOCAL-FIRST CRM'}</span>
              <h2 style="margin:10px 0 8px;font-size:21px;line-height:1.28">{'域名与文案体检通过后，直接在本机跑通 24 语种买家研究与保守升温外联' if zh else 'Domain and copy clean? Run 24-language buyer research &amp; safe 30/day outreach locally.'}</h2>
              <p style="margin:0;color:var(--ink-2);font-size:14px;line-height:1.62">{'免费浏览器工具帮您守住 DNS 与文案底线；BuyerNova 桌面端则在同一台 Mac/Windows 电脑上完成买家官网研究、本机 MX/SMTP 核验、30 封/天（每周 +10）升温发信与 5% 硬退信暂停。全部客户档案 100% 存于本机 SQLite 零云端上传，新机免注册试搜 3 次，24h 体验卡仅 ¥39（$9，48h 内升年卡全额抵扣）<!-- kb:BN-F-0014 BN-F-0019 -->。' if zh else 'Free browser checks keep your DNS and copy clean. BuyerNova Desktop brings 24-language buyer discovery, local MX/SMTP verification, and 30/day (+10/week) outreach with 5% hard-bounce auto-pause onto your own Mac or Windows PC. 100% local SQLite privacy, 3 free no-key sandbox searches, or a $9 24-hour Sprint Pass credited in full within 48h<!-- kb:BN-F-0014 BN-F-0019 -->.'}</p>
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;flex:0 1 auto">
              <a class="btn btn-primary" href="{pfx}/download">⬇️ {'免费下载（试搜 3 次）→' if zh else 'Download Free (3 Searches) →'}</a>
              <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'查看 ¥39 体验卡与年卡 →' if zh else 'See $9 Trial &amp; $199/yr Pro →'}</a>
            </div>
          </div>
        </aside>

        <div class="card" style="margin:24px 0">
          <span class="card-badge">{'📊 免费工具能力对照表 · 零注册零数据上传' if zh else '📊 FREE TOOLKIT MATRIX · ZERO SIGNUP & LOCAL-FIRST'}</span>
          <h2 style="margin:10px 0 12px;font-size:22px">{'7 款免费外贸工具适用场景与核心输出一览' if zh else 'Quick Comparison: Which Free Tool to Run First'}</h2>
          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>{'免费工具' if zh else 'Free Tool'}</th>
                  <th>{'解决的核心问题' if zh else 'Primary Problem Solved'}</th>
                  <th>{'运行方式与隐私' if zh else 'Execution & Privacy'}</th>
                  <th>{'直接交付输出' if zh else 'Actionable Output'}</th>
                </tr>
              </thead>
              <tbody>
                <tr><td><strong><a href="{pfx}/tools/spf-dmarc-record-generator">{'SPF & DMARC 记录生成器' if zh else 'SPF & DMARC Record Generator'}</a></strong></td><td>{'合并多邮箱服务商并防止超过 RFC 7208 的 10 次查询上限' if zh else 'Merge mail providers without breaking the RFC 7208 10-lookup cap'}</td><td>{'100% 浏览器本地计算' if zh else '100% browser local'}</td><td>{'可复制 TXT 记录 + 域名后台配置清单' if zh else 'Copy-paste TXT records + DNS checklist'}</td></tr>
                <tr><td><strong><a href="{pfx}/tools/domain-health-checker">{'域名邮箱健康体检' if zh else 'Domain Email Health Checker'}</a></strong></td><td>{'核验 MX、SPF、DKIM 与 DMARC 是否就绪，降低进垃圾箱风险' if zh else 'Verify live MX, SPF, DKIM, and DMARC before cold outreach'}</td><td>{'Cloudflare DoH 实时只读查询' if zh else 'Live read-only Cloudflare DoH'}</td><td>{'0-100 评分 + 30/天 (+10/周) 养号表' if zh else '0-100 score + 30/day (+10/wk) ramp plan'}</td></tr>
                <tr><td><strong><a href="{pfx}/tools/cold-email-deliverability-checker">{'开发信垃圾词检测' if zh else 'Cold Email Copy Checker'}</a></strong></td><td>{'排查 35+ 垃圾触发词、伪造 Re:、短链与过长篇幅' if zh else 'Catch 35+ spam phrases, fake Re:, short links, and bloated drafts'}</td><td>{'100% 浏览器本地，零上传' if zh else '100% client-side, zero upload'}</td><td>{'风险高亮 + 50-125 词精简建议' if zh else 'Inline risk highlights + length guidance'}</td></tr>
                <tr><td><strong><a href="{pfx}/tools/ramp-up-calculator">{'安全养号排期计算器' if zh else 'Safe Ramp-Up Calculator'}</a></strong></td><td>{'为 1-10 个企业邮箱规划 6 周 30/天 (+10/周) 爬坡节奏与退信止损线' if zh else 'Plan 6-week 30/day (+10/wk) warm-up caps across 1-10 mailboxes'}</td><td>{'100% 浏览器本地，零登录' if zh else '100% client-side, zero login'}</td><td>{'6 周排期表 + 累计量 + <=3%/<=5% 熔断值' if zh else '6-week table + cumulative volume + <=3%/<=5% caps'}</td></tr>
                <tr><td><strong><a href="{pfx}/tools/export-quote-fob-cif-calculator">{'FOB / CIF / EXW 报价计算器' if zh else 'FOB / CIF / EXW Quote Calculator'}</a></strong></td><td>{'核算外贸工厂 EXW/FOB/CIF 单价、110% 海运险、汇率换算与落地毛利' if zh else 'Calculate EXW, FOB &amp; CIF unit/total prices, 110% marine insurance &amp; margin'}</td><td>{'100% 浏览器本地，零登录' if zh else '100% client-side, zero login'}</td><td>{'EXW/FOB/CIF 报价单 + 一键复制明细' if zh else 'EXW/FOB/CIF breakdown + 1-click quote copy'}</td></tr>
                <tr><td><strong><a href="{pfx}/tools/send-time-window-planner">{'跨时区发送时间排期计算器' if zh else 'Global Send-Time &amp; Timezone Planner'}</a></strong></td><td>{'将全球 10 大市场 08:30-17:30 买家工作时间换算为发件方本地发送窗口' if zh else 'Convert 08:30-17:30 buyer hours across 10 global regions into local send windows'}</td><td>{'100% 浏览器本地，零登录' if zh else '100% client-side, zero login'}</td><td>{'本地发信窗口表 + 周二至周四晨间黄金段 + 一键复制' if zh else 'Local send windows + Tue-Thu morning slots + 1-click copy'}</td></tr>
                <tr><td><strong><a href="https://github.com/Alexanderhe1212/open-backlink-kit" target="_blank" rel="noopener">{'SEO & GEO 一键体检插件' if zh else 'SEO & GEO One-Click Auditor'}</a></strong></td><td>{'排查官网零 JS 可读性、Schema/表格缺失与 AI 抓取机器人拦截' if zh else 'Detect CSR/JS invisibility, missing Schema/tables & blocked AI bots'}</td><td>{'本地 Chrome 扩展 / npx / MCP' if zh else 'Local Chrome Ext / npx / MCP'}</td><td>{'代码补丁 + AI 提示词 + 30 天增长方案' if zh else 'Fix snippets + AI prompt + 30d plan'}</td></tr>
              </tbody>
            </table>
          </div>
          <figure style="margin:20px 0 0;padding:16px;border:1px solid var(--border);border-radius:12px;background:var(--bg)">
            <svg viewBox="0 0 820 118" width="100%" height="auto" role="img" aria-label="{'BuyerNova 免费工具 4 步送达率与 SEO/GEO 闭环流程图' if zh else 'Diagram of the 4-step BuyerNova free deliverability and SEO/GEO workflow'}">
              <rect x="10" y="14" width="186" height="90" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
              <text x="103" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">1. SPF &amp; DMARC</text>
              <text x="103" y="68" text-anchor="middle" font-size="11" fill="#475569">RFC 7208 &lt;=10 lookups</text>
              <text x="103" y="86" text-anchor="middle" font-size="10.5" fill="#0a7b68">100% browser local</text>
              <rect x="214" y="14" width="186" height="90" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
              <text x="307" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">2. Live DNS Scan</text>
              <text x="307" y="68" text-anchor="middle" font-size="11" fill="#475569">Cloudflare DoH 0-100</text>
              <text x="307" y="86" text-anchor="middle" font-size="10.5" fill="#1d4ed8">MX, SPF, DKIM, DMARC</text>
              <rect x="418" y="14" width="186" height="90" rx="10" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
              <text x="511" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">3. Copy Auditor</text>
              <text x="511" y="68" text-anchor="middle" font-size="11" fill="#475569">50-125 words &amp; spam check</text>
              <text x="511" y="86" text-anchor="middle" font-size="10.5" fill="#b45309">1-click PNG scorecard</text>
              <rect x="622" y="14" width="188" height="90" rx="10" fill="#f8fafc" stroke="#475569" stroke-width="1.5"/>
              <text x="716" y="46" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">4. Chrome/Edge &amp; MCP</text>
              <text x="716" y="68" text-anchor="middle" font-size="11" fill="#475569">open-backlink-kit v3.2.0</text>
              <text x="716" y="86" text-anchor="middle" font-size="10.5" fill="#334155">13-point SEO &amp; GEO</text>
            </svg>
            <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图示：从 DNS 认证、实时体检、开发信去风险到 Chrome/Edge 插件与 MCP 审计的 4 步免费闭环。' if zh else 'Figure: Four-step local-first workflow from SPF/DMARC setup and live DoH verification to copy auditing and the Chrome/Edge &amp; MCP toolkit.'}</figcaption>
          </figure>
        </div>

        <section style="margin:26px 0">
          <h2>{'免费工具箱常见问题 (FAQ)' if zh else 'Free Tools Frequently Asked Questions'}</h2>
          <div class="faq-list">
            <details open>
              <summary>{'这些免费外贸邮箱与 SEO/GEO 工具需要注册账号或上传客户数据吗？' if zh else 'Do these free deliverability and SEO/GEO tools require an account or upload my data?'}</summary>
              <p>{'不需要。开发信检测、SPF/DMARC 生成与 Chrome/Edge 插件均在浏览器本地运行；域名健康体检仅通过 Cloudflare 只读 DNS-over-HTTPS 查询公开 DNS 记录，零账号、零名单上传。' if zh else 'No. The copy checker, SPF/DMARC generator, and Chrome/Edge extension execute 100% locally in your browser, and the domain health checker uses read-only Cloudflare DNS-over-HTTPS queries with zero signup or storage.'}</p>
            </details>
            <details>
              <summary>{'Chrome / Edge 插件和 npx MCP 命令行工具功能一样吗？' if zh else 'How do the Chrome/Edge extension and the npx MCP CLI relate?'}</summary>
              <p>{'两者同源于 MIT 开源仓库 open-backlink-kit v3.2.0：浏览器插件适合 1 秒可视化体检单页或整站（10-100 页），而 <code>npx github:Alexanderhe1212/open-backlink-kit</code> 与 7 工具 MCP Server 适合接入 Claude Code、Cursor 与 Antigravity 自动审计。详见 <a href="/zh/integrations#mcp-server">集成中心</a>。' if zh else 'Both ship from the same MIT repository (open-backlink-kit v3.2.0). The Chrome and Edge extensions run visual 1-click page and whole-site audits, while <code>npx github:Alexanderhe1212/open-backlink-kit</code> exposes the 7-tool MCP Server for Claude Code, Cursor, and Antigravity. See our <a href="/integrations#mcp-server">Integrations Hub</a>.'}</p>
            </details>
            <details>
              <summary>{'SPF、DMARC、Null MX 与 Catch-All 等术语在哪里可以系统查阅？' if zh else 'Where can I look up RFC terms like SPF 10-lookup limit, Null MX, or Catch-All?'}</summary>
              <p>{'您可以直接查阅 <a href="/zh/glossary">BuyerNova 外贸送达率与本地 CRM 术语表</a>，每条定义均附对应 IETF RFC 标准链接与工程阈值。' if zh else 'Visit the <a href="/glossary">BuyerNova B2B Deliverability &amp; Local CRM Glossary</a> for concise definitions mapped to IETF RFCs and engineering thresholds.'}</p>
            </details>
          </div>
        </section>

        <section class="eec-playbook-card" id="export-outreach-playbook" aria-labelledby="eecPlaybookTitle">
          <div class="eec-playbook-head">
            <div style="max-width:820px">
              <span class="card-badge">{'📘 免费 5 天实战手册 · 一键下载 MARKDOWN · 零注册零后端' if zh else '📘 FREE 5-DAY PLAYBOOK · 1-CLICK MARKDOWN · ZERO SIGNUP'}</span>
              <h2 id="eecPlaybookTitle" style="margin:10px 0 8px;font-size:24px;line-height:1.25">{'免费 5 天 B2B 外贸开发信与送达率实战手册' if zh else 'Free 5-Day B2B Export Outreach & Deliverability Playbook'}</h2>
              <p style="margin:0;color:var(--ink-2);font-size:15px;line-height:1.6">{'专为从 Chrome/Edge 插件与免费工具到访的外贸工厂、出口业务员与独立开发者整理。每天 15 分钟，按 5 步跑通企业邮认证、24 语种买家研究、80 词无垃圾词首触、30/day (+10/week) 安全爬坡与本地 SQLite CRM 沉淀。' if zh else 'Built for export teams and founders arriving from our Chrome/Edge extension and free tools. Spend 15 minutes a day across 5 practical lessons covering DNS authentication, 24-language buyer research, 80-word clean copy, safe 30/day (+10/week) ramp-up, and local SQLite CRM logging.'}</p>
            </div>
          </div>
          <div class="eec-day-grid">
            <article class="eec-day-item">
              <span class="eec-day-tag">{'DAY 1 · 域名与退信底线' if zh else 'DAY 1 · DNS PRE-CHECK'}</span>
              <h3>{'SPF / DKIM / DMARC 与 Null MX 自检' if zh else 'SPF/DKIM/DMARC & Null MX Pre-Check'}</h3>
              <p>{'合并服务商控制在 10 次查询以内，发前剔除空 MX 死域名。' if zh else 'Stay under the RFC 7208 10-lookup cap and filter Null MX dead domains before sending.'}</p>
            </article>
            <article class="eec-day-item">
              <span class="eec-day-tag">{'DAY 2 · 小语种买家研究' if zh else 'DAY 2 · BUYER RESEARCH'}</span>
              <h3>{'24 语种买家与欧洲 Impressum 挖掘' if zh else '24-Language Buyer & EU Impressum Discovery'}</h3>
              <p>{'用当地商业角色词定位真实进口商，通过法定 Impressum 核验公开采购邮箱。' if zh else 'Search native-language wholesaler terms and verify public contacts via EU Impressum pages.'}</p>
            </article>
            <article class="eec-day-item">
              <span class="eec-day-tag">{'DAY 3 · 高回复首触文案' if zh else 'DAY 3 · CLEAN COPY'}</span>
              <h3>{'80 词无垃圾触发词首触开发信' if zh else '80-Word First-Touch Email Without Spam Triggers'}</h3>
              <p>{'纯文本低摩擦首触模板，避开 35+ 垃圾词、短链与附件，直指规格与试单场景。' if zh else 'Plain-text, low-friction opener free of 35+ spam phrases, URL shorteners, and attachments.'}</p>
            </article>
            <article class="eec-day-item">
              <span class="eec-day-tag">{'DAY 4 · 安全养号节奏' if zh else 'DAY 4 · SAFE RAMP-UP'}</span>
              <h3>{'30/day (+10/week) 爬坡与 5% 退信熔断' if zh else 'Safe 30/day (+10/week) Ramp & 5% Hard-Bounce Guard'}</h3>
              <p>{'用自有企业邮稳步阶梯提量，硬退信达 5% 自动暂停，守住发件域名信誉。' if zh else 'Scale gradually from your own corporate mailbox and auto-pause at 5% hard bounces.'}</p>
            </article>
            <article class="eec-day-item">
              <span class="eec-day-tag">{'DAY 5 · 跟进与私有沉淀' if zh else 'DAY 5 · FOLLOW-UP & CRM'}</span>
              <h3>{'A/B/C 微回复跟进与本地 SQLite CRM' if zh else 'A/B/C Micro-Reply Follow-Up & Local SQLite CRM'}</h3>
              <p>{'用单字母回复降低买家决策成本，将全部线索与日志私有沉淀在本地 SQLite。' if zh else 'Use single-letter replies to lift response rates and log every account in local SQLite.'}</p>
            </article>
          </div>
          <div class="eec-actions">
            <button type="button" class="btn btn-primary" id="bnPlaybookDownloadBtn">📥 {'一键下载完整 5 天实战手册 (.md)' if zh else '1-Click Download Full 5-Day Playbook (.md)'}</button>
            <a class="btn btn-secondary" href="mailto:support@buyernova.com?subject=Send%205-Day%20Export%20Playbook">✉️ {'邮件发送 5 天模板到我邮箱' if zh else 'Send me the 5-Day Templates by Email'}</a>
            <a class="btn btn-secondary" href="{pfx}/products/buyer-radar">⬇️ {'免费下载 BuyerNova（免码试搜 3 次）→' if zh else 'Download BuyerNova Free (3 Sandbox Searches) →'}</a>
          </div>
          <p class="eec-status" id="bnPlaybookStatus" aria-live="polite"></p>
        </section>
        <script>(function(){{var btn=document.getElementById('bnPlaybookDownloadBtn');var st=document.getElementById('bnPlaybookStatus');if(!btn)return;var md={playbook_md_json};var fn={json.dumps(playbook_filename)};var lang={' "zh" ' if zh else ' "en" '}.trim();btn.addEventListener('click',function(){{try{{var blob=new Blob([md],{{type:'text/markdown;charset=utf-8'}});var url=URL.createObjectURL(blob);var a=document.createElement('a');a.href=url;a.download=fn;document.body.appendChild(a);a.click();document.body.removeChild(a);setTimeout(function(){{URL.revokeObjectURL(url);}},1000);if(typeof window.gtag==='function'){{window.gtag('event','playbook_download',{{playbook_id:'5-day-export-outreach-v1',file_name:fn,page_lang:lang}});}}if(st){{st.textContent={' "✓ 已开始下载完整 5 天实战手册（" + fn + "），可直接用任意 Markdown 编辑器或笔记软件打开。" ' if zh else ' "✓ Download started (" + fn + "). Open it in any Markdown reader, Notion, or Obsidian." '};}}}}catch(e){{if(st){{st.textContent={' "下载触发失败，请点击邮件按钮获取模板。" ' if zh else ' "Could not trigger download. Use the Email button to request the templates." '};}}}}}});}})();</script>

        <div class="dhc-cta-box">
          <span class="card-badge">{'⚡ 本地优先 B2B 买家研究与外贸 CRM' if zh else '⚡ LOCAL-FIRST B2B BUYER RESEARCH & EXPORT CRM'}</span>
          <h2 style="margin:10px 0 8px;font-size:24px">{'配置好 DNS 与开发信后，在 BuyerNova 桌面端统一完成买家研究、本地邮箱校验与保守跟进。' if zh else 'Once your DNS and copy are ready, run buyer research, local email verification, and safe 30/day (+10/week) outreach inside BuyerNova Desktop.'}</h2>
          <p style="margin:0 0 18px;color:var(--ink-2);max-width:820px">{'BuyerNova 桌面端运行在您自己的 Mac 或 Windows 电脑上，支持 24 国小语种公开买家研究、发信前本地 MX + SMTP RCPT + Catch-All 校验、30 封/天（每周 +10）保守阶梯养号与 5% 硬退信自动熔断，全部客户档案本地 SQLite 私有保存。支持联系 support@buyernova.com 或 +1 720-711-0964<!-- kb:BN-F-0003 -->。' if zh else 'BuyerNova is a Local-First B2B Buyer Research & Export CRM for macOS and Windows. Research public buyers across 24 languages, verify recipient mailboxes locally before every send, and follow a conservative 30/day (+10/week) ramp-up with 5% hard-bounce auto-pause. Support: support@buyernova.com or +1 720-711-0964<!-- kb:BN-F-0003 -->.'}</p>
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <a class="btn btn-primary" href="{pfx}/products/buyer-radar">⬇️ {'免费下载 BuyerNova（免码试搜 3 次）→' if zh else 'Free Download BuyerNova (3 Sandbox Searches) →'}</a>
            <a class="btn btn-secondary" href="{pfx}/activate?plan=trial">⚡ {'¥39 试用 24h 体验卡（48h 抵扣）→' if zh else 'Try 24-Hour Pass ($9 · 48h Credit) →'}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'查看年卡与团队版价格 →' if zh else 'View Annual & Team Pricing →'}</a>
            <a class="btn btn-secondary" href="{pfx}/docs">📚 {'阅读外贸送达率实战教程 →' if zh else 'Read Deliverability Playbooks →'}</a>
            <a class="btn btn-secondary" href="{pfx}/integrations">🔌 {'查看邮箱与 MCP 集成 →' if zh else 'View Mailbox &amp; MCP Integrations →'}</a>
            <a class="btn btn-secondary" href="{pfx}/glossary">📖 {'查阅送达率术语表 →' if zh else 'Browse Deliverability Glossary →'}</a>
          </div>
        </div>
      </div>
    </section>"""

        write_page(
            "/tools",
            zh,
            (
                f"免费外贸邮箱工具箱：DNS体检与开发信检测 | {bname}"
                if zh
                else f"Free B2B Email Deliverability Tools (DNS & Copy) | {bname}"
            ),
            (
                "BuyerNova 免费外贸开发信送达率 3 件套：实时域名 MX/SPF/DKIM/DMARC 体检、纯前端开发信垃圾词评分，以及腾讯/阿里/Google 企业邮 SPF 与 DMARC 记录生成器。"
                if zh
                else "Three free B2B export email deliverability tools: live SPF/DKIM/DMARC domain checker, cold email spam-trigger checker, and instant SPF & DMARC DNS generator."
            ),
            tools_hub_body,
            tools_hub_schemas,
            active_nav="tools",
        )

        # 8C. FREE INTERACTIVE TOOL: /tools/domain-health-checker
        tool_url = f"{site_url}{pfx}/tools/domain-health-checker"
        tool_faqs = (
            [
                (
                    "为什么外贸开发信前必须先查 MX、SPF、DMARC 和 DKIM？",
                    "海外企业邮箱网关（Google Workspace、Microsoft 365 等）会先核验发件域名的 DNS 认证记录。如果缺少 SPF 或 DMARC，即使邮件内容完全合规，也极易直接进垃圾箱或被拒收。",
                ),
                (
                    "DKIM 提示「常见选择器未命中」代表一定没配置吗？",
                    "不一定。本工具会并行探测 7 个常见选择器（default、google、selector1、selector2、qq、k1、s1）。如果您的邮箱服务商使用了自定义选择器，请登录企业邮箱管理后台核对 DKIM 状态。",
                ),
                (
                    "为什么推荐每天 30 封起步、每周 +10 封的保守养号节奏？",
                    "新配置好 DNS 的企业邮箱需要逐步建立正向发信信誉。从 30 封/天起步并按周递增 +10 封，同时严守 7 天内硬退信率超过 5%（满 20 封）即暂停自动跟进的护栏，能最大程度避免域名信誉受损。",
                ),
                (
                    "查完发件域名 DNS 后，发信前还需要做什么？",
                    "DNS 配置只是第 1 步。每次发送前还需对收件人名单做本地 MX + SMTP RCPT + Catch-All 校验，提前剔除无效地址和硬退信风险。BuyerNova 桌面端在您的电脑本地完成全部校验，名单绝不上传云端。",
                ),
            ]
            if zh
            else [
                (
                    "Why check MX, SPF, DMARC, and DKIM before B2B outreach?",
                    "Receiving mail servers such as Google Workspace and Microsoft 365 verify your sending domain DNS records first. Missing SPF or DMARC records frequently route legitimate B2B quotes into junk folders or trigger rejections.",
                ),
                (
                    "Does a DKIM warning mean DKIM is definitely missing?",
                    "Not necessarily. This live checker probes 7 common selectors (default, google, selector1, selector2, qq, k1, s1) in parallel. If your email host uses a custom selector name, confirm DKIM status inside your mail admin console.",
                ),
                (
                    "Why follow a 30/day (+10/week) ramp-up and 5% hard-bounce guardrail?",
                    "Gradual 1-to-1 sending builds positive domain reputation without triggering sudden-volume filters. Starting at 30/day (+10/week) and pausing automated follow-ups whenever rolling 7-day hard bounces exceed 5% (min 20 sends) keeps your corporate domain healthy.",
                ),
                (
                    "What is the next step after fixing domain DNS records?",
                    "DNS authentication is step 1. Before every send, verify recipient addresses locally with MX, SMTP RCPT, and Catch-All checks inside BuyerNova Desktop so invalid contacts never damage your sender reputation.",
                ),
            ]
        )
        tool_faq_html = "".join(
            f"""
            <details class="faq-item" {'open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <p>{esc(ans)}</p>
            </details>"""
            for i, (q, ans) in enumerate(tool_faqs)
        )
        tool_schemas = [
            {
                "@type": "WebApplication",
                "@id": f"{tool_url}#app",
                "name": "BuyerNova Domain Email Health & SPF/DKIM/DMARC Checker" if not zh else "BuyerNova 外贸域名邮箱健康体检工具",
                "url": tool_url,
                "applicationCategory": "BusinessApplication",
                "operatingSystem": "Web",
                "isAccessibleForFree": True,
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "publisher": {"@id": f"{site_url}#org"},
                "description": (
                    "免费在线检测外贸企业邮箱域名的 MX、SPF、DMARC 与常见 DKIM 选择器，输出 0-100 评分与 30 封/天保守养号排期。"
                    if zh
                    else "Free online DNS-over-HTTPS checker for MX, SPF, DMARC, and common DKIM selectors with a 0-100 deliverability score and 30/day (+10/week) ramp-up calculator."
                ),
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "免费工具" if zh else "Free Tools", "item": f"{site_url}{pfx}/tools"},
                    {"@type": "ListItem", "position": 3, "name": "域名邮箱体检" if zh else "Domain Email Health Checker", "item": tool_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in tool_faqs
                ],
            },
        ]

        tool_body = f"""
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/tools">{'免费工具' if zh else 'Free Tools'}</a> / {'域名邮箱健康体检' if zh else 'Domain Email Health Checker'}</p>
        <div class="tool-switcher" role="navigation" aria-label="{'免费外贸送达率工具切换' if zh else 'Free deliverability tools'}">
          <a class="tool-switch-tab" href="{pfx}/tools">🧰 {'全部工具' if zh else 'All Tools'}</a>
          <a class="tool-switch-tab active" href="{pfx}/tools/domain-health-checker">🛡️ {'1. 域名 DNS 体检' if zh else '1. DNS Health Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/cold-email-deliverability-checker">✍️ {'2. 开发信文案体检' if zh else '2. Email Copy Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/spf-dmarc-record-generator">⚙️ {'3. SPF/DMARC 生成器' if zh else '3. SPF/DMARC Generator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/ramp-up-calculator">📈 {'4. 安全养号计算器' if zh else '4. Ramp-Up Calculator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/export-quote-fob-cif-calculator">🚢 {'5. FOB/CIF 报价计算器' if zh else '5. FOB/CIF Quote Calc'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/send-time-window-planner">🌍 {'6. 跨时区发信排期' if zh else '6. Send-Time Planner'}</a>
        </div>
        <div class="section-head" style="text-align:left;max-width:860px;margin:0 0 28px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'免费在线工具 · 实时 Cloudflare DNS-over-HTTPS 检测' if zh else 'FREE ONLINE TOOL · LIVE CLOUDFLARE DNS-OVER-HTTPS'}</div>
          <h1 style="font-size:clamp(30px,4.5vw,48px);line-height:1.12;margin:0 0 14px">{'免费外贸域名邮箱健康体检：MX / SPF / DKIM / DMARC 实时检测' if zh else 'Free Online Domain Email Health & SPF/DKIM/DMARC Checker'}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px">{'输入您的企业邮箱域名，3 秒内并行检查 MX、SPF、DMARC 与 7 个常见 DKIM 选择器，生成 0-100 送达就绪评分与一键可复制的 DNS 修复配置。' if zh else 'Check your sending domain MX, SPF, DMARC, and 7 common DKIM selectors in parallel. Get a transparent 0-100 deliverability readiness score and copy-paste DNS fixes in seconds.'}</p>
        </div>

        <div class="dhc-shell" id="bnDomainChecker" data-zh="{'1' if zh else '0'}">
          <form class="dhc-form" id="dhcForm" novalidate>
            <label for="dhcInput" class="sr-only" style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)">{'输入企业域名' if zh else 'Enter sending domain'}</label>
            <input id="dhcInput" class="dhc-input" type="text" inputmode="url" autocomplete="off" spellcheck="false" placeholder="{'输入发件域名，例如 buyernova.com 或 yourcompany.com' if zh else 'Enter your domain, e.g. buyernova.com or yourcompany.com'}" value="">
            <button type="submit" id="dhcSubmit" class="btn btn-primary">{'立即体检 →' if zh else 'Run Health Check →'}</button>
          </form>
          <div class="dhc-presets">
            <span>{'快速体验示例：' if zh else 'Quick test:'}</span>
            <button type="button" class="dhc-chip" data-dhc-preset="buyernova.com">buyernova.com</button>
            <button type="button" class="dhc-chip" data-dhc-preset="google.com">google.com</button>
            <button type="button" class="dhc-chip" data-dhc-preset="github.com">github.com</button>
          </div>
          <div id="dhcStatus" class="dhc-status" role="status" aria-live="polite"></div>

          <div id="dhcResults" class="dhc-results">
            <div class="dhc-score-banner">
              <div class="dhc-score-left">
                <div id="dhcScoreRing" class="dhc-score-ring">0</div>
                <div>
                  <h2 id="dhcScoreTitle" style="margin:0 0 4px;font-size:20px"></h2>
                  <p id="dhcScoreSub" style="margin:0;font-size:13.5px;color:var(--muted)"></p>
                </div>
              </div>
              <button type="button" id="dhcCopyReport" class="btn btn-secondary btn-sm">📋 {'复制体检摘要' if zh else 'Copy Score Summary'}</button>
            </div>
            <div id="dhcCards" class="dhc-grid"></div>
          </div>
          <div class="tool-inline-cta">
            <span>{'检测完域名后，在本地桌面端按 30/day (+10/week) 安全节奏管理客户调研与外贸开发信。' if zh else 'Done checking your domain? Manage public buyer research, local mailbox verification, and 30/day (+10/week) outreach pacing on your own computer.'}</span>
            <span style="display:inline-flex;flex-wrap:wrap;gap:12px;align-items:center">
              <a class="tool-inline-cta-link" href="{pfx}/products/buyer-radar">{'免费下载 BuyerNova 桌面版 →' if zh else 'Free Download BuyerNova Desktop →'}</a>
              <a class="tool-inline-cta-link" style="color:var(--ink-2)" href="{pfx}/activate?plan=trial">{'¥39 试用 24h 体验卡 →' if zh else 'Try 24h Pass ($9) →'}</a>
            </span>
          </div>
        </div>

        <div class="dhc-shell" id="bnRampCalc" data-zh="{'1' if zh else '0'}" style="margin-top:26px">
          <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:14px;flex-wrap:wrap;margin-bottom:18px">
            <div>
              <span class="card-badge">{'🛡️ 保守阶梯养号与 5% 熔断护栏' if zh else '🛡️ SAFE RAMP-UP & 5% BOUNCE GUARDRAIL'}</span>
              <h2 style="margin:8px 0 4px;font-size:22px">{'30 封/天（每周 +10）保守养号与硬退信止损计算器' if zh else 'Safe Ramp-Up (30/day +10/week) & 5% Bounce Guardrail Calculator'}</h2>
              <p style="margin:0;font-size:14px;color:var(--muted)">{'根据您的企业发件邮箱数量，计算每周安全日发上限、5 个工作日总容量与 5% 硬退信自动暂停阈值。' if zh else 'Plan your conservative 1-to-1 sending schedule per mailbox and see the exact hard-bounce stop threshold before sender reputation is affected.'}</p>
            </div>
          </div>
          <div class="dhc-calc-controls">
            <div class="dhc-field">
              <label for="rampStart">{'第 1 周日发上限（单箱）' if zh else 'Week 1 Daily Cap (per box)'}</label>
              <input id="rampStart" type="number" min="5" max="100" value="30">
            </div>
            <div class="dhc-field">
              <label for="rampStep">{'每周保守递增（封/天）' if zh else 'Weekly Step (+emails/day)'}</label>
              <input id="rampStep" type="number" min="0" max="30" value="10">
            </div>
            <div class="dhc-field">
              <label for="rampBoxes">{'企业发件邮箱数量' if zh else 'Sender Mailboxes'}</label>
              <input id="rampBoxes" type="number" min="1" max="20" value="1">
            </div>
            <div class="dhc-field">
              <label for="rampWeeks">{'养号观察周期（周）' if zh else 'Ramp-Up Window (weeks)'}</label>
              <select id="rampWeeks">
                <option value="4" selected>{'4 周（标准）' if zh else '4 weeks (Standard)'}</option>
                <option value="6">{'6 周（稳健）' if zh else '6 weeks (Gradual)'}</option>
                <option value="8">{'8 周（全新域名）' if zh else '8 weeks (Brand-new domain)'}</option>
              </select>
            </div>
          </div>
          <div class="dhc-table-wrap">
            <table class="dhc-table">
              <thead>
                <tr>
                  <th>{'周期' if zh else 'Week'}</th>
                  <th>{'单箱日上限' if zh else 'Per-Mailbox Cap'}</th>
                  <th>{'团队总日上限' if zh else 'Total Daily Cap'}</th>
                  <th>{'每周安全容量' if zh else 'Weekly Volume'}</th>
                  <th>{'5% 硬退信熔断线' if zh else '5% Hard-Bounce Stop'}</th>
                </tr>
              </thead>
              <tbody id="rampTableBody"></tbody>
            </table>
          </div>
          <p id="rampSummary" style="margin:14px 0 0;font-size:13.5px;color:var(--ink-2)"></p>
        </div>

        <div class="dhc-cta-box">
          <span class="card-badge">{'⚡ 本地优先 B2B 买家研究与外贸 CRM' if zh else '⚡ LOCAL-FIRST B2B BUYER RESEARCH & EXPORT CRM'}</span>
          <h2 style="margin:10px 0 8px;font-size:24px">{'DNS 体检只是第 1 步。每次发信前，在 BuyerNova 桌面端运行本地 MX + SMTP RCPT + Catch-All 校验。' if zh else 'DNS is step 1. Before every send, run local MX + SMTP RCPT + Catch-All verification in BuyerNova Desktop.'}</h2>
          <p style="margin:0 0 18px;color:var(--ink-2);max-width:780px">{'BuyerNova 运行在您自己的 Mac 或 Windows 电脑上，内置 24 国小语种公开买家研究、发信前本地多级邮箱校验、30 封/天（每周 +10）保守养号队列与 5% 硬退信自动熔断，全部客户数据本地 SQLite 私有保存。' if zh else 'BuyerNova runs locally on your Mac or Windows computer with 24-language public buyer research, local pre-send MX/SMTP/Catch-All verification, conservative 30/day (+10/week) outreach scheduling, and automated 5% hard-bounce pause protection.'}</p>
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <a class="btn btn-primary" href="{pfx}/products/buyer-radar">⬇️ {'免费下载 BuyerNova →' if zh else 'Free Download BuyerNova →'}</a>
            <a class="btn btn-secondary" href="{pfx}/activate?plan=trial">⚡ {'¥39 试用 24h 体验卡 →' if zh else 'Try 24-Hour Pass ($9) →'}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'查看价格与即时开通 →' if zh else 'View Pricing & Instant Checkout →'}</a>
          </div>
          <p style="margin:14px 0 0;font-size:12.5px;color:var(--muted)">{'配套工具、免费插件与实战教程：' if zh else 'Next free tools, extensions & playbooks: '}<a href="{pfx}/tools/spf-dmarc-record-generator">{'免费 SPF & DMARC 记录生成器' if zh else 'Free SPF & DMARC DNS Record Generator'}</a> · <a href="{pfx}/tools/cold-email-deliverability-checker">{'免费开发信送达率与垃圾词检测工具' if zh else 'Free Cold Email Copy & Spam-Trigger Checker'}</a> · <a href="{pfx}/docs/filter-generic-role-inboxes-find-b2b-decision-makers-guide">{'过滤泛用客服信箱与定位 B2B 决策人指南' if zh else 'Filter Generic Role Inboxes & Find B2B Decision-Makers'}</a> · <a href="{pfx}/docs/null-mx-catch-all-smtp-email-verification-guide">{'空 MX 与全收域 SMTP 邮箱核验指南' if zh else 'Null MX & Catch-All SMTP Verification Guide'}</a> · <a href="{pfx}/docs/b2b-cold-email-domain-authentication-benchmark-2026">{'2026 域名认证与 SPF 10 次查询基准' if zh else '2026 Domain Authentication & SPF 10-Lookup Benchmark'}</a> · <a href="{pfx}/docs/tencent-exmail-alibaba-mail-spf-dkim-dmarc-setup-guide">{'腾讯企业邮 / 阿里邮箱 SPF·DKIM·DMARC 配置指南' if zh else 'Tencent Exmail & Alibaba Mail SPF/DKIM/DMARC Setup Guide'}</a> · <a href="{pfx}/docs/hard-bounce-vs-soft-bounce-cold-email-5-percent-rule">{'硬退信 vs 软退信与 5% 自动熔断规则' if zh else 'Hard Bounce vs Soft Bounce: The 5% Pause Rule'}</a> · <a href="https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">{'SEO & GEO Auditor Chrome 插件 ↗' if zh else 'SEO & GEO Auditor Chrome Extension ↗'}</a> · <a href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn" target="_blank" rel="noopener">{'Edge 商店版 ↗' if zh else 'Edge Add-ons ↗'}</a></p>
        </div>

        <div style="margin-top:42px;max-width:860px">
          <h2 style="margin:0 0 16px;font-size:24px">{'常见问题（FAQ）' if zh else 'Frequently Asked Questions'}</h2>
          <div class="faq-list">{tool_faq_html}</div>
        </div>
      </div>
    </section>"""

        write_page(
            "/tools/domain-health-checker",
            zh,
            (
                f"免费外贸域名邮箱体检：SPF/DKIM/DMARC 实时检测 | {bname}"
                if zh
                else f"Free Domain Email & SPF/DKIM/DMARC Checker | {bname}"
            ),
            (
                "免费在线实时检测企业邮箱 MX、SPF、DMARC 与常见 DKIM 选择器，输出 0-100 送达就绪评分、可复制 DNS 修复配置与 30封/天保守养号排期。"
                if zh
                else "Check MX, SPF, DMARC, and common DKIM selectors live via Cloudflare DoH. Get a 0-100 deliverability score, copy-paste DNS fixes, and a 30/day ramp-up plan."
            ),
            tool_body,
            tool_schemas,
            active_nav="tools",
        )

        # 8D. FREE INTERACTIVE TOOL #2: /tools/cold-email-deliverability-checker
        ecc_url = f"{site_url}{pfx}/tools/cold-email-deliverability-checker"
        ecc_faqs = (
            [
                (
                    "外贸开发信为什么即使配好了 SPF/DKIM/DMARC 还是进垃圾箱？",
                    "DNS 认证只解决「发件人身份可信」，收件方企业网关（Google Workspace、Microsoft 365 等）还会扫描邮件内容：如伪造 Re:/Fwd: 主题、全大写、大量促销垃圾词（100% guaranteed、Act now、Buy now）、多外链或短链接（bit.ly/tinyurl）以及首封带大附件，都会触发内容过滤。",
                ),
                (
                    "第一封 B2B 外贸开发信写多少字最容易获得回复？",
                    "实测 50 到 125 个英文词最合适，主题行控制在 3 到 7 个词且不超过 50 个字符。正文直奔买家具体产品线或网站细节，并用 1 个低门槛问题收尾（例如询问是否方便发送 1 页规格表），避免超过 180 词的工厂介绍文字墙。",
                ),
                (
                    "我粘贴的开发信文案会上传到服务器吗？",
                    "完全不会。本工具 100% 在您的浏览器本地纯前端运行，零后端请求、零日志留存，您的产品报价与客户文案绝不会离开您的电脑。",
                ),
                (
                    "检测完开发信文案后，完整的外贸发信防护流程是什么？",
                    "完整流程包含 3 步：第 1 步用域名体检工具核对发件域名 MX/SPF/DKIM/DMARC；第 2 步用本工具打磨开发信文案与低门槛 CTA；第 3 步在 BuyerNova 桌面端本地运行 MX + SMTP RCPT + Catch-All 校验，并按 30 封/天（每周 +10）保守养号节奏发送。",
                ),
            ]
            if zh
            else [
                (
                    "Why can a B2B cold email still land in spam even with valid SPF, DKIM, and DMARC?",
                    "DNS records authenticate your sending domain, while corporate mail filters also inspect message content. Deceptive Re:/Fwd: prefixes, ALL CAPS shouting, promotional spam-trigger phrases, URL shorteners (bit.ly, tinyurl), multiple links, and cold attachments frequently route first-touch emails into junk folders.",
                ),
                (
                    "What is the ideal length for a first-touch B2B export email?",
                    "Aim for 50 to 125 words in the body and 3 to 7 words (50 characters or fewer) in the subject line. Reference one concrete detail from the buyer catalog or website and close with a single low-friction question instead of a 200-word company brochure.",
                ),
                (
                    "Is my email draft uploaded or stored on any server?",
                    "No. This checker runs 100% client-side inside your browser with zero backend API calls and zero logging. Your draft never leaves your computer.",
                ),
                (
                    "What should I do after cleaning my email copy?",
                    "Combine clean copy with clean DNS records (using our Domain Email Health Checker) and verified recipient addresses. BuyerNova Desktop runs local MX, SMTP RCPT, and Catch-All verification on your own Mac or Windows computer and enforces a conservative 30/day (+10/week) outreach ramp-up.",
                ),
            ]
        )
        ecc_faq_html = "".join(
            f"""
            <details class="faq-item" {'open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <p>{esc(ans)}</p>
            </details>"""
            for i, (q, ans) in enumerate(ecc_faqs)
        )
        ecc_schemas = [
            {
                "@type": "WebApplication",
                "@id": f"{ecc_url}#app",
                "name": "BuyerNova B2B Cold Email Deliverability & Spam-Trigger Checker" if not zh else "BuyerNova 外贸开发信送达率与垃圾词检测工具",
                "url": ecc_url,
                "applicationCategory": "BusinessApplication",
                "operatingSystem": "Web",
                "isAccessibleForFree": True,
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "publisher": {"@id": f"{site_url}#org"},
                "description": (
                    "100% 浏览器本地运行的外贸开发信送达率与垃圾触发词检测工具，按 5 项透明规则即时输出 0-100 评分与高亮修改清单。"
                    if zh
                    else "100% client-side B2B cold email deliverability and spam-trigger checker scoring subject health, word count, spam phrases, link hygiene, and CTA clarity from 0 to 100."
                ),
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "免费工具" if zh else "Free Tools", "item": f"{site_url}{pfx}/tools"},
                    {"@type": "ListItem", "position": 3, "name": "开发信送达率检测" if zh else "Cold Email Deliverability Checker", "item": ecc_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in ecc_faqs
                ],
            },
        ]

        ecc_body = f"""
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/tools">{'免费工具' if zh else 'Free Tools'}</a> / {'开发信送达率与垃圾词检测' if zh else 'Cold Email Deliverability Checker'}</p>
        <div class="tool-switcher" role="navigation" aria-label="{'免费外贸送达率工具切换' if zh else 'Free deliverability tools'}">
          <a class="tool-switch-tab" href="{pfx}/tools">🧰 {'全部工具' if zh else 'All Tools'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/domain-health-checker">🛡️ {'1. 域名 DNS 体检' if zh else '1. DNS Health Check'}</a>
          <a class="tool-switch-tab active" href="{pfx}/tools/cold-email-deliverability-checker">✍️ {'2. 开发信文案体检' if zh else '2. Email Copy Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/spf-dmarc-record-generator">⚙️ {'3. SPF/DMARC 生成器' if zh else '3. SPF/DMARC Generator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/ramp-up-calculator">📈 {'4. 安全养号计算器' if zh else '4. Ramp-Up Calculator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/export-quote-fob-cif-calculator">🚢 {'5. FOB/CIF 报价计算器' if zh else '5. FOB/CIF Quote Calc'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/send-time-window-planner">🌍 {'6. 跨时区发信排期' if zh else '6. Send-Time Planner'}</a>
        </div>
        <div class="section-head" style="text-align:left;max-width:880px;margin:0 0 26px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'免费在线工具 · 100% 本地纯前端运行 · 零数据上传' if zh else 'FREE ONLINE TOOL · 100% CLIENT-SIDE · ZERO UPLOAD'}</div>
          <h1 style="font-size:clamp(30px,4.5vw,48px);line-height:1.12;margin:0 0 14px">{'免费 B2B 外贸开发信送达率与垃圾词检测工具' if zh else 'Free B2B Cold Email Deliverability & Spam-Trigger Checker'}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px">{'粘贴您的开发信主题行与正文，按 5 项透明规则实时输出 0-100 送达与回复就绪评分，自动高亮高风险垃圾触发词、短链与强推话术。' if zh else 'Paste your subject line and email body for an instant 0-100 Deliverability and Reply-Readiness Score across 5 transparent rules, with exact highlighted spam triggers and a live fix checklist.'}</p>
        </div>

        <div class="dhc-shell" id="bnEmailChecker" data-zh="{'1' if zh else '0'}">
          <div class="ecc-presets">
            <div class="ecc-preset-group">
              <span style="font-size:13px;color:var(--muted);font-weight:600">{'一键加载对比示例：' if zh else 'One-click presets:'}</span>
              <button type="button" class="ecc-preset-btn risky" data-ecc-preset="risky">⚠️ {'高风险推销模板（易进垃圾箱）' if zh else 'Risky Salesy Draft'}</button>
              <button type="button" class="ecc-preset-btn" data-ecc-preset="clean">✅ {'高回复 B2B 外贸精准模板' if zh else 'Clean B2B Export Draft'}</button>
            </div>
            <button type="button" id="eccClearBtn" class="ecc-preset-btn">🧹 {'清空输入' if zh else 'Clear'}</button>
          </div>

          <div class="ecc-editor">
            <div>
              <label for="eccSubject" class="ecc-label">
                <span>{'邮件主题行（Subject Line）' if zh else 'Subject Line'}</span>
                <span id="eccSubjectMeta" class="ecc-label-hint"></span>
              </label>
              <input id="eccSubject" class="ecc-input" type="text" autocomplete="off" placeholder="{'例如：CNC aluminum housings for NordWerk Q3 line' if zh else 'e.g. CNC aluminum housings for NordWerk Q3 line'}">
            </div>
            <div>
              <label for="eccBody" class="ecc-label">
                <span>{'开发信正文（Email Body）' if zh else 'Email Body'}</span>
                <span id="eccBodyMeta" class="ecc-label-hint"></span>
              </label>
              <textarea id="eccBody" class="ecc-textarea" placeholder="{'在此粘贴您的首封 B2B 外贸开发信正文…' if zh else 'Paste your first-touch B2B cold email draft here...'}"></textarea>
            </div>
            <div class="ecc-actions">
              <span style="font-size:12.5px;color:var(--muted)">🔒 {'所有检测均在您的浏览器本地即时完成，不会上传任何文案。' if zh else 'Analyzed locally in your browser in real time. Your copy is never uploaded.'}</span>
              <button type="button" id="eccAnalyzeBtn" class="btn btn-primary btn-sm">{'刷新详细诊断 ↓' if zh else 'Refresh Full Diagnostic ↓'}</button>
            </div>
          </div>

          <div id="eccResults" class="dhc-results">
            <div class="dhc-score-banner">
              <div class="dhc-score-left">
                <div id="eccScoreRing" class="dhc-score-ring">0</div>
                <div>
                  <h2 id="eccScoreTitle" style="margin:0 0 4px;font-size:20px"></h2>
                  <p id="eccScoreSub" style="margin:0;font-size:13.5px;color:var(--muted)"></p>
                </div>
              </div>
              <button type="button" id="eccCopyReport" class="btn btn-secondary btn-sm">📋 {'复制评分摘要' if zh else 'Copy Score Summary'}</button>
            </div>

            <div id="eccMetrics" class="ecc-metrics-strip"></div>
            <div id="eccRules" class="ecc-rules-grid"></div>

            <div class="ecc-preview-box">
              <div class="dhc-check-head">
                <h3 class="dhc-check-title">🔍 {'高风险短语与链接高亮预览' if zh else 'Highlighted Risky Phrases & Links'}</h3>
                <span style="font-size:12px;color:var(--muted)">{'红色标记处建议优先改写' if zh else 'Rewrite highlighted text before sending'}</span>
              </div>
              <div id="eccTriggerTags" class="ecc-trigger-tags"></div>
              <div id="eccPreview" class="ecc-preview-text"></div>
            </div>

            <div class="ecc-checklist">
              <h3 class="dhc-check-title">✅ {'实时优化清单（Pass / Warn / Fix）' if zh else 'Live Pass / Warn / Fix Checklist'}</h3>
              <ul id="eccChecklist" class="ecc-check-items"></ul>
            </div>
          </div>
          <div class="tool-inline-cta">
            <span>{'打磨完开发信后，在本地桌面端完成收件人 MX/SMTP 校验，并按 30/day (+10/week) 安全节奏跟进海外买家。' if zh else 'Ready to send your cleaned draft? Run local MX/SMTP mailbox checks and follow a 30/day (+10/week) schedule with 5% hard-bounce auto-pause.'}</span>
            <span style="display:inline-flex;flex-wrap:wrap;gap:12px;align-items:center">
              <a class="tool-inline-cta-link" href="{pfx}/products/buyer-radar">{'免费下载 BuyerNova 桌面版 →' if zh else 'Free Download BuyerNova Desktop →'}</a>
              <a class="tool-inline-cta-link" style="color:var(--ink-2)" href="{pfx}/activate?plan=trial">{'¥39 试用 24h 体验卡 →' if zh else 'Try 24h Pass ($9) →'}</a>
            </span>
          </div>
        </div>

        <div class="dhc-cta-box">
          <span class="card-badge">{'⚡ 本地优先 B2B 买家研究与外贸 CRM' if zh else '⚡ LOCAL-FIRST B2B BUYER RESEARCH & EXPORT CRM'}</span>
          <h2 style="margin:10px 0 8px;font-size:24px">{'干净文案 + 合规 DNS + 已校验收件人。在 BuyerNova 桌面端运行本地 MX + SMTP RCPT + Catch-All 校验与 30 封/天（每周 +10）保守跟进。' if zh else 'Clean copy + clean DNS + verified recipients. Run local MX + SMTP RCPT + Catch-All verification and safe 30/day (+10/week) follow-up in BuyerNova Desktop.'}</h2>
          <p style="margin:0 0 18px;color:var(--ink-2);max-width:800px">{'BuyerNova 运行在您自己的 Mac 或 Windows 电脑上，集成本地 24 国小语种买家研究、发信前多级邮箱校验、30 封/天（每周 +10）保守阶梯养号以及 5% 硬退信自动熔断，全部客户档案保存在您的本地 SQLite 数据库。如需人工协助，请联系 support@buyernova.com 或 +1 720-711-0964<!-- kb:BN-F-0003 -->。' if zh else 'BuyerNova runs locally on your Mac or Windows computer with 24-language public buyer research, local pre-send MX/SMTP/Catch-All verification, conservative 30/day (+10/week) outreach scheduling, and automated 5% hard-bounce pause protection. Need help? Contact support@buyernova.com or +1 720-711-0964<!-- kb:BN-F-0003 -->.'}</p>
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <a class="btn btn-primary" href="{pfx}/products/buyer-radar">⬇️ {'免费下载 BuyerNova →' if zh else 'Free Download BuyerNova →'}</a>
            <a class="btn btn-secondary" href="{pfx}/activate?plan=trial">⚡ {'¥39 试用 24h 体验卡 →' if zh else 'Try 24-Hour Pass ($9) →'}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'价格与即时开通 →' if zh else 'Pricing & Instant Checkout →'}</a>
            <a class="btn btn-secondary" href="{pfx}/tools/domain-health-checker">🛡️ {'免费检测域名 DNS →' if zh else 'Check Domain DNS Health →'}</a>
          </div>
          <p style="margin:14px 0 0;font-size:12.5px;color:var(--muted)">{'配套实战教程：' if zh else 'Related technical playbooks: '}<a href="{pfx}/docs/handle-b2b-export-price-objections-without-discounting-guide">{'海外买家嫌报价太高不降价回复指南' if zh else 'Handle B2B Export Price Objections Without Discounting'}</a> · <a href="{pfx}/docs/win-back-dormant-b2b-export-buyers-follow-up-guide">{'老客户激活与 A/B/C 选择题跟进手册' if zh else 'Dormant Buyer A/B/C Win-Back Playbook'}</a> · <a href="{pfx}/docs/filter-generic-role-inboxes-find-b2b-decision-makers-guide">{'过滤泛用客服信箱与定位 B2B 决策人指南' if zh else 'Filter Generic Role Inboxes & Find B2B Decision-Makers'}</a> · <a href="{pfx}/docs/hard-bounce-vs-soft-bounce-cold-email-5-percent-rule">{'硬退信 vs 软退信与 5% 自动熔断规则' if zh else 'Hard Bounce vs Soft Bounce: The 5% Pause Rule'}</a> · <a href="{pfx}/docs/cold-email-out-of-office-reply-handling">{'开发信遇到自动回复（OOO）如何专业跟进' if zh else 'Cold Email Out-of-Office (OOO) Reply Handling'}</a></p>
        </div>

        <div style="margin-top:42px;max-width:860px">
          <h2 style="margin:0 0 16px;font-size:24px">{'常见问题（FAQ）' if zh else 'Frequently Asked Questions'}</h2>
          <div class="faq-list">{ecc_faq_html}</div>
        </div>
      </div>
    </section>"""

        write_page(
            "/tools/cold-email-deliverability-checker",
            zh,
            (
                f"免费外贸开发信送达率与垃圾词检测工具 | {bname}"
                if zh
                else f"Free Cold Email Deliverability & Spam Checker | {bname}"
            ),
            (
                "免费在线检测外贸开发信主题行、篇幅字数、高风险垃圾触发词、外链短链与低门槛 CTA，纯前端本地即时输出 0-100 送达评分与高亮修改清单。"
                if zh
                else "Check your B2B cold email subject, length, spam-trigger words, link hygiene, and CTA locally in seconds. Instant 0-100 deliverability score, zero signup."
            ),
            ecc_body,
            ecc_schemas,
            active_nav="tools",
        )

        # 8E. FREE INTERACTIVE TOOL #3: /tools/spf-dmarc-record-generator
        dg_url = f"{site_url}{pfx}/tools/spf-dmarc-record-generator"
        dg_faqs = (
            [
                (
                    "同一个域名可以添加两条 v=spf1 的 TXT 记录吗？",
                    "绝对不可以。按照 RFC 7208 标准，一个根域名（Host: @）只能有一条 v=spf1 TXT 记录。如果同时使用腾讯企业邮、阿里企业邮或第三方 CRM 发信，必须把所有 include: 合并进同一条 SPF 记录，否则收件服务器会返回 PermError 并导致 SPF 校验直接失败。",
                ),
                (
                    "什么是 SPF 的 RFC 7208 10 次 DNS 查询上限？",
                    "SPF 校验时，每个 include:、a、mx、redirect 机制以及它们内部嵌套的 include 都会消耗 DNS 查询次数，总数不能超过 10 次。一旦超过 10 次，Google Workspace 和 Microsoft 365 会直接判定 PermError。使用 ip4: 网段不消耗 DNS 查询次数。",
                ),
                (
                    "SPF 应该选 ~all（软拒绝）还是 -all（硬拒绝），DMARC 应该先选哪个策略？",
                    "大多数外贸企业邮箱推荐先用 ~all（SoftFail）配合 DMARC 的 p=none（仅监控并接收 rua 聚合报告）。持续观察 1 至 2 周、确认所有正常发件邮箱的 SPF 与 DKIM 均稳定通过后，再平滑升级到 p=quarantine 或 p=reject。",
                ),
                (
                    "发布 SPF 和 DMARC 记录后，怎么确认已经在全球 DNS 生效？",
                    "在 Cloudflare、DNSPod 或阿里云 DNS 保存记录后，通常 2 到 15 分钟内生效。你可以直接点击本页的「检测实时 DNS」按钮跳转到域名健康体检工具，通过 Cloudflare DNS-over-HTTPS 实时验证 MX、SPF、DMARC 与 DKIM。",
                ),
            ]
            if zh
            else [
                (
                    "Can I publish two separate v=spf1 TXT records on the same domain?",
                    "No. Under RFC 7208, a domain may have only one v=spf1 TXT record at the root host (@). If you send from multiple providers such as Tencent Exmail and Google Workspace, merge every include: mechanism into a single SPF record or receiving servers will return a PermError.",
                ),
                (
                    "What is the RFC 7208 10-DNS-lookup limit in SPF?",
                    "Every include:, a, mx, and redirect mechanism (including nested includes inside a provider record) counts toward a strict limit of 10 DNS lookups. Exceeding 10 causes SPF PermError failures on Gmail and Microsoft 365. Using ip4: addresses consumes zero DNS lookups.",
                ),
                (
                    "Should I pick ~all or -all for SPF, and which DMARC policy should I start with?",
                    "For most B2B export teams, start with ~all (SoftFail) and DMARC p=none with a rua reporting address. Monitor aggregate reports for 1 to 2 weeks to confirm all legitimate mail passes SPF and DKIM, then step up to p=quarantine and eventually p=reject.",
                ),
                (
                    "How do I verify my new SPF and DMARC records are live?",
                    "DNS changes on Cloudflare, DNSPod, or Aliyun typically propagate within 2 to 15 minutes. Click the Test Live DNS button on this page to open our Domain Email Health Checker and scan your live MX, SPF, DMARC, and DKIM records immediately.",
                ),
            ]
        )
        dg_faq_html = "".join(
            f"""
            <details class="faq-item" {'open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <p>{esc(ans)}</p>
            </details>"""
            for i, (q, ans) in enumerate(dg_faqs)
        )
        dg_schemas = [
            {
                "@type": "WebApplication",
                "@id": f"{dg_url}#app",
                "name": "BuyerNova SPF & DMARC DNS Record Generator" if not zh else "BuyerNova 外贸邮箱 SPF & DMARC DNS 记录生成器",
                "url": dg_url,
                "applicationCategory": "BusinessApplication",
                "operatingSystem": "Web",
                "isAccessibleForFree": True,
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "publisher": {"@id": f"{site_url}#org"},
                "description": (
                    "100% 纯前端免费外贸邮箱 SPF 与 DMARC DNS 记录生成器，支持腾讯企业邮、阿里企业邮、Google Workspace、Microsoft 365、Zoho 与飞书邮箱，内置 RFC 7208 10 次查询上限预警。"
                    if zh
                    else "100% client-side SPF and DMARC TXT record generator for Tencent Exmail, Alibaba Mail, Google Workspace, Microsoft 365, Zoho, and Feishu with live RFC 7208 10-lookup warnings."
                ),
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "免费工具" if zh else "Free Tools", "item": f"{site_url}{pfx}/tools"},
                    {"@type": "ListItem", "position": 3, "name": "SPF & DMARC 记录生成器" if zh else "SPF & DMARC Record Generator", "item": dg_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in dg_faqs
                ],
            },
        ]

        dg_body = f"""
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/tools">{'免费工具' if zh else 'Free Tools'}</a> / {'SPF & DMARC 记录生成器' if zh else 'SPF & DMARC Record Generator'}</p>
        <div class="tool-switcher" role="navigation" aria-label="{'免费外贸送达率工具切换' if zh else 'Free deliverability tools'}">
          <a class="tool-switch-tab" href="{pfx}/tools">🧰 {'全部工具' if zh else 'All Tools'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/domain-health-checker">🛡️ {'1. 域名 DNS 体检' if zh else '1. DNS Health Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/cold-email-deliverability-checker">✍️ {'2. 开发信文案体检' if zh else '2. Email Copy Check'}</a>
          <a class="tool-switch-tab active" href="{pfx}/tools/spf-dmarc-record-generator">⚙️ {'3. SPF/DMARC 生成器' if zh else '3. SPF/DMARC Generator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/ramp-up-calculator">📈 {'4. 安全养号计算器' if zh else '4. Ramp-Up Calculator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/export-quote-fob-cif-calculator">🚢 {'5. FOB/CIF 报价计算器' if zh else '5. FOB/CIF Quote Calc'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/send-time-window-planner">🌍 {'6. 跨时区发信排期' if zh else '6. Send-Time Planner'}</a>
        </div>
        <div class="section-head" style="text-align:left;max-width:880px;margin:0 0 26px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'免费在线工具 · 100% 本地即时生成 · RFC 7208 查询上限预警' if zh else 'FREE ONLINE TOOL · 100% CLIENT-SIDE · RFC 7208 LOOKUP GUARD'}</div>
          <h1 style="font-size:clamp(30px,4.5vw,48px);line-height:1.12;margin:0 0 14px">{'免费外贸企业邮箱 SPF & DMARC DNS 记录生成器' if zh else 'Free Online SPF & DMARC DNS Record Generator'}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px">{'勾选您的企业邮箱服务商（支持腾讯企业邮、阿里企业邮、Google Workspace、Microsoft 365、Zoho、飞书邮箱与自定义 include/IPv4），即时生成可直接复制粘贴到 Cloudflare、DNSPod 或阿里云 DNS 的标准 TXT 解析记录。' if zh else 'Select your B2B mail provider(s) (Tencent Exmail, Alibaba Mail, Google Workspace, Microsoft 365, Zoho, Feishu, plus custom include or IPv4) to generate exact, copy-paste-ready SPF and DMARC TXT records with live RFC 7208 lookup-limit warnings.'}</p>
        </div>

        <div class="dhc-shell" id="bnDnsGen" data-zh="{'1' if zh else '0'}">
          <div class="ecc-presets">
            <div class="ecc-preset-group">
              <span style="font-size:13px;color:var(--muted);font-weight:600">{'常用外贸邮箱一键预设：' if zh else 'Quick single-provider presets:'}</span>
              <button type="button" class="ecc-preset-btn" data-dg-preset="tencent">{'腾讯企业邮' if zh else 'Tencent Exmail'}</button>
              <button type="button" class="ecc-preset-btn" data-dg-preset="alibaba">{'阿里企业邮' if zh else 'Alibaba Mail'}</button>
              <button type="button" class="ecc-preset-btn" data-dg-preset="google">Google Workspace</button>
              <button type="button" class="ecc-preset-btn" data-dg-preset="microsoft">Microsoft 365</button>
            </div>
          </div>

          <div class="dg-section-title">
            <span>{'1. 选择您的发件邮箱服务商（可多选，自动合并为单条 SPF）' if zh else '1. Select Your Mail Provider(s) (Multi-select merges into one SPF record)'}</span>
          </div>
          <div class="dg-provider-grid">
            <label class="dg-provider-opt checked">
              <input type="checkbox" name="dgProvider" value="tencent" checked>
              <span class="dg-provider-meta">
                <span class="dg-provider-name">{'腾讯企业邮 (Tencent Exmail)' if zh else 'Tencent Exmail'}</span>
                <span class="dg-provider-inc">include:spf.mail.qq.com</span>
              </span>
            </label>
            <label class="dg-provider-opt">
              <input type="checkbox" name="dgProvider" value="alibaba">
              <span class="dg-provider-meta">
                <span class="dg-provider-name">{'阿里企业邮 (Alibaba Mail)' if zh else 'Alibaba Mail'}</span>
                <span class="dg-provider-inc">include:spf.mxhichina.com</span>
              </span>
            </label>
            <label class="dg-provider-opt">
              <input type="checkbox" name="dgProvider" value="google">
              <span class="dg-provider-meta">
                <span class="dg-provider-name">Google Workspace</span>
                <span class="dg-provider-inc">include:_spf.google.com</span>
              </span>
            </label>
            <label class="dg-provider-opt">
              <input type="checkbox" name="dgProvider" value="microsoft">
              <span class="dg-provider-meta">
                <span class="dg-provider-name">Microsoft 365</span>
                <span class="dg-provider-inc">include:spf.protection.outlook.com</span>
              </span>
            </label>
            <label class="dg-provider-opt">
              <input type="checkbox" name="dgProvider" value="zoho">
              <span class="dg-provider-meta">
                <span class="dg-provider-name">Zoho Mail</span>
                <span class="dg-provider-inc">include:zoho.com</span>
              </span>
            </label>
            <label class="dg-provider-opt">
              <input type="checkbox" name="dgProvider" value="feishu">
              <span class="dg-provider-meta">
                <span class="dg-provider-name">{'飞书邮箱 (Feishu / Lark)' if zh else 'Feishu / Lark Mail'}</span>
                <span class="dg-provider-inc">include:_spf.larksuite.com</span>
              </span>
            </label>
          </div>

          <div class="dg-section-title">
            <span>{'2. 填写发件域名、策略与可选自定义参数' if zh else '2. Domain, SPF/DMARC Policy & Optional Custom Senders'}</span>
          </div>
          <div class="dg-config-grid">
            <div class="dg-field">
              <label for="dgDomain">{'您的发件域名（Domain）' if zh else 'Your Sending Domain'}</label>
              <input id="dgDomain" type="text" autocomplete="off" spellcheck="false" placeholder="{'例如：yourcompany.com' if zh else 'e.g. yourcompany.com'}">
              <div class="dg-field-hint">{'自动生成默认 rua 报告邮箱与实时体检链接' if zh else 'Used for default rua reporting address and live DNS verification link'}</div>
            </div>
            <div class="dg-field">
              <label for="dgRua">{'DMARC 聚合报告接收邮箱（rua=mailto:...）' if zh else 'DMARC Report Email (rua=mailto:...)'}</label>
              <input id="dgRua" type="email" autocomplete="off" spellcheck="false" placeholder="{'留空自动设为 dmarc@您的域名' if zh else 'Leave blank to default to dmarc@yourdomain.com'}">
              <div class="dg-field-hint">{'建议设为同域名下的专用邮箱（如 dmarc@yourcompany.com）' if zh else 'Recommended: dedicated mailbox on the same domain (e.g. dmarc@yourcompany.com)'}</div>
            </div>
            <div class="dg-field">
              <label for="dgSpfPolicy">{'SPF 策略（All Mechanism）' if zh else 'SPF Policy (All Mechanism)'}</label>
              <select id="dgSpfPolicy">
                <option value="~all" selected>{'~all 软拒绝 SoftFail（推荐：避免误拒正常邮件）' if zh else '~all SoftFail (Recommended: safest for B2B mailboxes)'}</option>
                <option value="-all">{'-all 硬拒绝 HardFail（仅限已完全确认所有发件源）' if zh else '-all HardFail (Strict: only after every sender is verified)'}</option>
              </select>
            </div>
            <div class="dg-field">
              <label for="dgDmarcPolicy">{'DMARC 执行策略（p=）' if zh else 'DMARC Policy (p=)'}</label>
              <select id="dgDmarcPolicy">
                <option value="none" selected>{'p=none（第 1 阶段推荐：仅监控并收集报告）' if zh else 'p=none (Stage 1 Recommended: Monitor & collect reports)'}</option>
                <option value="quarantine">{'p=quarantine（第 2 阶段：未通过校验进垃圾箱）' if zh else 'p=quarantine (Stage 2: Send failing mail to spam)'}</option>
                <option value="reject">{'p=reject（第 3 阶段：直接拒收伪造邮件）' if zh else 'p=reject (Stage 3: Reject unauthenticated mail)'}</option>
              </select>
            </div>
            <div class="dg-field">
              <label for="dgPct">{'DMARC 策略生效比例（pct=1 到 100）' if zh else 'DMARC Percentage (pct=1 to 100)'}</label>
              <input id="dgPct" type="number" min="1" max="100" value="100">
              <div class="dg-field-hint">{'切换 quarantine/reject 时可先设 20% 灰度验证，稳定后改 100%' if zh else 'Default 100%. You can roll out quarantine gradually (e.g. 20 -> 50 -> 100).'}</div>
            </div>
            <div class="dg-field">
              <label for="dgCustomIncludes">{'可选：额外自定义 include 域名（逗号或空格分隔）' if zh else 'Optional: Custom include: Domain(s)'}</label>
              <input id="dgCustomIncludes" type="text" autocomplete="off" spellcheck="false" placeholder="{'例如：spf.sendgrid.net, mailgun.org' if zh else 'e.g. spf.sendgrid.net, mailgun.org'}">
              <div class="dg-field-hint">{'每增加 1 条自定义 include 至少占用 1 次 DNS 查询' if zh else 'Each custom include uses at least 1 DNS lookup'}</div>
            </div>
            <div class="dg-field" style="grid-column:1 / -1">
              <label for="dgCustomIp4">{'可选：自建服务器 IPv4 或 CIDR 网段（0 次 DNS 查询）' if zh else 'Optional: Dedicated IPv4 / CIDR Block(s) (0 DNS Lookups)'}</label>
              <input id="dgCustomIp4" type="text" autocomplete="off" spellcheck="false" placeholder="{'例如：203.0.113.10, 198.51.100.0/24' if zh else 'e.g. 203.0.113.10, 198.51.100.0/24'}">
            </div>
          </div>

          <div class="dg-lookup-box">
            <div class="dg-lookup-head">
              <span>🔍 {'RFC 7208 SPF DNS 查询次数实时预警（上限 10 次）' if zh else 'RFC 7208 SPF DNS Lookup Budget (Hard Limit: 10)'}</span>
              <span id="dgLookupBadge" class="dhc-pill pass"></span>
            </div>
            <div class="dg-meter-bar"><div id="dgLookupFill" class="dg-meter-fill pass" style="width:30%"></div></div>
            <p id="dgLookupText" style="margin:8px 0 0;font-size:12.5px;color:var(--muted)"></p>
          </div>

          <div class="dg-output-grid">
            <div class="dg-record-card">
              <div class="dhc-check-head">
                <h2 class="dhc-check-title">1. {'SPF 记录（TXT）' if zh else 'SPF Record (TXT)'}</h2>
                <button type="button" id="dgCopySpf" class="dhc-copy-btn">📋 {'复制 SPF' if zh else 'Copy SPF'}</button>
              </div>
              <div class="dg-record-meta">
                <span class="dg-kv"><strong>Host:</strong> <span id="dgSpfHost">@</span></span>
                <span class="dg-kv"><strong>Type:</strong> TXT</span>
                <span class="dg-kv"><strong>TTL:</strong> Auto / 600</span>
              </div>
              <pre id="dgSpfVal" class="dg-code"></pre>
              <div id="dgSpfWarnings" class="dg-warnings"></div>
            </div>

            <div class="dg-record-card">
              <div class="dhc-check-head">
                <h2 class="dhc-check-title">2. {'DMARC 记录（TXT）' if zh else 'DMARC Record (TXT)'}</h2>
                <button type="button" id="dgCopyDmarc" class="dhc-copy-btn">📋 {'复制 DMARC' if zh else 'Copy DMARC'}</button>
              </div>
              <div class="dg-record-meta">
                <span class="dg-kv"><strong>Host:</strong> <span id="dgDmarcHost">_dmarc</span></span>
                <span class="dg-kv"><strong>Type:</strong> TXT</span>
                <span class="dg-kv"><strong>TTL:</strong> Auto / 600</span>
              </div>
              <pre id="dgDmarcVal" class="dg-code"></pre>
              <div id="dgDmarcWarnings" class="dg-warnings"></div>
            </div>
          </div>

          <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between;margin-top:18px;padding-top:16px;border-top:1px solid var(--line)">
            <div style="display:flex;gap:10px;flex-wrap:wrap">
              <button type="button" id="dgCopyBoth" class="btn btn-primary btn-sm">📋 {'一键复制 SPF + DMARC 两条记录' if zh else 'Copy Both SPF & DMARC Records'}</button>
              <a id="dgTestLiveLink" class="btn btn-secondary btn-sm" href="{pfx}/tools/domain-health-checker">🛡️ {'已发布？立即检测实时 DNS →' if zh else 'Already Published? Test Live DNS →'}</a>
              <a class="btn btn-secondary btn-sm" href="{pfx}/tools/cold-email-deliverability-checker">✍️ {'检测开发信文案与垃圾词 →' if zh else 'Check Your Email Copy →'}</a>
            </div>
            <span style="font-size:12px;color:var(--muted)">🔒 {'100% 本地生成，零数据上传' if zh else '100% client-side, zero data uploaded'}</span>
          </div>

          <div style="margin-top:18px;padding:14px 16px;border-radius:14px;background:var(--surface);border:1px solid var(--border)">
            <strong style="font-size:13px;color:var(--ink)">🔑 {'别忘了同步开启 DKIM 签名（按您勾选的服务商）：' if zh else 'Do not forget DKIM signing (for your selected providers):'}</strong>
            <ul id="dgDkimHints" style="margin:8px 0 0;padding-left:18px;font-size:13px;color:var(--ink-2);display:grid;gap:5px"></ul>
          </div>
          <div class="tool-inline-cta">
            <span>{'发布 SPF & DMARC 记录后，在本地桌面端按 30/day (+10/week) 安全节奏管理客户调研与外贸开发信跟进。' if zh else 'After publishing SPF and DMARC records, manage buyer research, local mailbox verification, and 30/day (+10/week) outreach pacing on your desktop.'}</span>
            <span style="display:inline-flex;flex-wrap:wrap;gap:12px;align-items:center">
              <a class="tool-inline-cta-link" href="{pfx}/products/buyer-radar">{'免费下载 BuyerNova 桌面版 →' if zh else 'Free Download BuyerNova Desktop →'}</a>
              <a class="tool-inline-cta-link" style="color:var(--ink-2)" href="{pfx}/activate?plan=trial">{'¥39 试用 24h 体验卡 →' if zh else 'Try 24h Pass ($9) →'}</a>
            </span>
          </div>
        </div>

        <div class="dhc-shell" style="margin-top:26px">
          <span class="card-badge">📋 {'主流域名解析商配置清单' if zh else '📋 DNS REGISTRAR SETUP CHECKLIST'}</span>
          <h2 style="margin:8px 0 6px;font-size:22px">{'Cloudflare / 腾讯云 DNSPod / 阿里云 DNS 快速粘贴步骤' if zh else 'Quick Setup Checklist: Cloudflare, DNSPod & Aliyun DNS'}</h2>
          <p style="margin:0;font-size:14px;color:var(--muted)">{'重要原则：根域名（@）上只能保留 1 条 v=spf1 记录。如果原有后台已经存在旧的 SPF 记录，请直接编辑替换为上方合并后的新值，切勿重复新增。完整 RFC 7208 10 次查询预算与 Gmail/Outlook 门槛见' if zh else 'Critical rule: Keep only one v=spf1 TXT record on the root host (@). If an older SPF record already exists, edit and replace it with the merged value above instead of adding a second one. See worked RFC 7208 lookup math and Gmail/Outlook rules in the '}<a href="{pfx}/docs/b2b-cold-email-domain-authentication-benchmark-2026">{'2026 外贸域名认证工程基准' if zh else '2026 B2B Domain Authentication Engineering Benchmark'}</a>{'' if zh else '.'}</p>
          <div class="dg-registrar-grid">
            <div class="dg-registrar-card">
              <h3>☁️ Cloudflare DNS</h3>
              <ol>
                <li>{'进入域名 -> DNS -> Records，先搜索现有 TXT 记录中是否已有 v=spf1。' if zh else 'Open your domain -> DNS -> Records and check for any existing v=spf1 TXT record.'}</li>
                <li>{'编辑或新增 Type: TXT、Name: @，粘贴上方 SPF 值，TTL 选 Auto。' if zh else 'Edit or add Type: TXT, Name: @, paste the SPF value above, TTL: Auto.'}</li>
                <li>{'新增 Type: TXT、Name: _dmarc，粘贴上方 DMARC 值并保存。' if zh else 'Add Type: TXT, Name: _dmarc, paste the DMARC value above, and save.'}</li>
              </ol>
            </div>
            <div class="dg-registrar-card">
              <h3>🐧 {'腾讯云 DNSPod' if zh else 'DNSPod (Tencent Cloud)'}</h3>
              <ol>
                <li>{'进入「DNS 解析 DNSPod -> 我的域名 -> 记录管理」。' if zh else 'Open DNSPod -> My Domains -> DNS Records.'}</li>
                <li>{'主机记录填 @，记录类型选 TXT，记录值粘贴 SPF（如有旧记录请点修改）。' if zh else 'Set Host to @, Type to TXT, and paste the SPF value (edit existing SPF if present).'}</li>
                <li>{'新增主机记录 _dmarc，记录类型 TXT，粘贴 DMARC 值，TTL 600 秒。' if zh else 'Add Host _dmarc, Type TXT, paste the DMARC value, TTL 600s.'}</li>
              </ol>
            </div>
            <div class="dg-registrar-card">
              <h3>🟠 {'阿里云云解析 DNS' if zh else 'Aliyun DNS (Alibaba Cloud)'}</h3>
              <ol>
                <li>{'进入「云解析 DNS -> 公网 DNS 解析 -> 解析设置」。' if zh else 'Open Aliyun DNS -> Public Zone -> DNS Settings.'}</li>
                <li>{'记录类型选 TXT，主机记录填 @，记录值粘贴上方合并后的 SPF 字符串。' if zh else 'Choose Type TXT, Host @, and paste the merged SPF string above.'}</li>
                <li>{'再添加一条 TXT 记录，主机记录填 _dmarc，粘贴上方 DMARC 记录值。' if zh else 'Add a second TXT record with Host _dmarc and paste the DMARC value above.'}</li>
              </ol>
            </div>
          </div>
        </div>

        <div class="dhc-cta-box">
          <span class="card-badge">{'⚡ 本地优先 B2B 买家研究与外贸 CRM' if zh else '⚡ LOCAL-FIRST B2B BUYER RESEARCH & EXPORT CRM'}</span>
          <h2 style="margin:10px 0 8px;font-size:24px">{'配好 SPF & DMARC 后，用 BuyerNova 桌面端本地校验收件邮箱并按 30 封/天（每周 +10）保守养号。' if zh else 'After publishing SPF & DMARC, verify recipient addresses locally and ramp up safely at 30/day (+10/week) in BuyerNova Desktop.'}</h2>
          <p style="margin:0 0 18px;color:var(--ink-2);max-width:800px">{'BuyerNova 运行在您自己的 Mac 或 Windows 电脑上，集成本地 24 国小语种买家研究、发信前 MX + SMTP RCPT + Catch-All 校验、30 封/天（每周 +10）保守阶梯养号与 5% 硬退信自动熔断，全部客户数据本地 SQLite 私有保存。支持联系 support@buyernova.com 或 +1 720-711-0964<!-- kb:BN-F-0003 -->。' if zh else 'BuyerNova is a Local-First B2B Buyer Research & Export CRM for macOS and Windows. Run 24-language public buyer discovery, local MX/SMTP/Catch-All verification, conservative 30/day (+10/week) outreach scheduling, and 5% hard-bounce auto-pause. Support: support@buyernova.com or +1 720-711-0964<!-- kb:BN-F-0003 -->.'}</p>
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <a class="btn btn-primary" href="{pfx}/products/buyer-radar">⬇️ {'免费下载 BuyerNova →' if zh else 'Free Download BuyerNova →'}</a>
            <a class="btn btn-secondary" href="{pfx}/activate?plan=trial">⚡ {'¥39 试用 24h 体验卡 →' if zh else 'Try 24-Hour Pass ($9) →'}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'查看价格与即时开通 →' if zh else 'View Pricing & Instant Checkout →'}</a>
          </div>
          <p style="margin:14px 0 0;font-size:12.5px;color:var(--muted)">{'配套教程：' if zh else 'Step-by-step playbook: '}<a href="{pfx}/docs/tencent-exmail-alibaba-mail-spf-dkim-dmarc-setup-guide">{'腾讯企业邮 / 阿里企业邮 SPF·DKIM·DMARC 完整配置指南' if zh else 'Tencent Exmail & Alibaba Mail SPF/DKIM/DMARC Setup Guide'}</a> · <a href="{pfx}/tools">{'查看全部 3 款免费工具' if zh else 'Browse All 3 Free Deliverability Tools'}</a></p>
        </div>

        <div style="margin-top:42px;max-width:860px">
          <h2 style="margin:0 0 16px;font-size:24px">{'常见问题（FAQ）' if zh else 'Frequently Asked Questions'}</h2>
          <div class="faq-list">{dg_faq_html}</div>
        </div>
      </div>
    </section>"""

        write_page(
            "/tools/spf-dmarc-record-generator",
            zh,
            (
                f"免费外贸邮箱 SPF & DMARC DNS 记录生成器 | {bname}"
                if zh
                else f"Free SPF & DMARC DNS Record Generator | {bname}"
            ),
            (
                "一键生成腾讯企业邮、阿里企业邮、Google Workspace、Microsoft 365、Zoho 与飞书邮箱的标准 SPF 与 DMARC TXT 解析记录，实时预警 RFC 7208 10 次查询上限。"
                if zh
                else "Generate copy-paste SPF and DMARC TXT records for Tencent Exmail, Alibaba Mail, Google Workspace, Microsoft 365, Zoho, and Feishu with RFC 7208 lookup checks."
            ),
            dg_body,
            dg_schemas,
            active_nav="tools",
        )

        # 8F. FREE INTERACTIVE TOOL #4 (N5): /tools/ramp-up-calculator (+ /zh/tools/ramp-up-calculator)
        ru_url = f"{site_url}{pfx}/tools/ramp-up-calculator"
        ru_faqs = (
            [
                (
                    "为什么新外贸企业邮箱建议从 30 封/天、每周 +10 开始养号？",
                    "依据 Google 官方发件人指南与主流企业邮反垃圾算法，突然从冷门新域名爆发大流量发信极易触发 5.7.1 策略拒收。从单箱 30 封/天起步、每周递增 10 封，可让收件方逐步建立稳定的发件人信誉曲线。",
                ),
                (
                    "硬退信率 <=3% 恢复线与 <=5% 暂停熔断线怎么执行？",
                    "当任意发件箱在滚动窗口内的硬退信率达到或超过 5% 时，应立即自动暂停该邮箱外发、排查未核验的无效地址或 DNS 配置；待通过本地 MX/SMTP 清洗并恢复稳定至 3% 以下（理想状态 <2%）后，再从上一安全档位重启发信。",
                ),
                (
                    "单箱每日发信上限设在 100 还是 150 封更稳妥？",
                    "对高客单价 B2B 外贸工厂而言，单箱每日 100 封以内已足以支撑精准一对一跟进，且留有充足余量承接正常客户往来邮件；若业务团队确需更高发信量，建议增加独立发件箱分摊，而非把单箱推高至极限。",
                ),
                (
                    "这个养号排期计算器会上传我的邮箱数据吗？",
                    "不会。所有 6 周排期、累计安全发信量与硬退信止损阈值均在您的浏览器本地 100% 纯前端计算，无需注册登录，也不会向任何服务器发送数据。",
                ),
            ]
            if zh
            else [
                (
                    "Why start a B2B corporate mailbox at 30 emails/day with +10/week?",
                    "Under Google Email Sender Guidelines and corporate spam filters, sudden volume spikes from a new or quiet domain trigger policy rejections (SMTP 5.7.1). Starting at 30 emails/day per mailbox and stepping up by +10/week establishes a steady reputation curve.",
                ),
                (
                    "How do the <=3% recovery and <=5% hard-bounce pause guardrails work?",
                    "If hard bounces hit 5% on any mailbox, pause outbound sending immediately, audit your list with local MX/SMTP checks, and inspect SPF/DKIM/DMARC alignment. Only resume at the previous safe daily cap once verified bounce rates drop below the 3% recovery ceiling (ideally under 2%).",
                ),
                (
                    "Should I set my target daily ceiling to 100 or 150 emails per mailbox?",
                    "For high-value B2B export teams, capping each corporate mailbox at 100 cold emails/day leaves healthy headroom for normal replies, quotes, and internal mail. If your team needs more volume, add a second authenticated mailbox rather than pushing one inbox to its limit.",
                ),
                (
                    "Does this ramp-up calculator require login or upload my mailbox details?",
                    "No. Every 6-week schedule, cumulative volume total, and hard-bounce stop-loss calculation runs 100% locally in your browser with zero login and zero server upload.",
                ),
            ]
        )
        ru_faq_html = "".join(
            f"""
            <details class="faq-item" {'open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <p>{esc(ans)}</p>
            </details>"""
            for i, (q, ans) in enumerate(ru_faqs)
        )
        ru_svg_title = (
            "B2B 开发信 6 周安全养号阶梯曲线与 3%/5% 硬退信熔断示意图"
            if zh
            else "6-week B2B cold email safe ramp-up staircase from 30/day (+10/week) with 3% recovery and 5% pause guardrails"
        )
        ru_svg_caption = (
            "图示：默认单箱 30 封/天起步、每周 +10 封的 6 周阶梯爬坡曲线（按 2 个企业邮、每周 5 个工作日计算），配合 <=3% 恢复线与 <=5% 硬退信自动熔断。"
            if zh
            else "Figure: Default 6-week conservative ramp-up curve starting at 30/day (+10/week per mailbox over 5 business days/week) bounded by <=3% recovery and <=5% hard-bounce auto-pause guardrails."
        )
        ru_schemas = [
            {
                "@type": "WebApplication",
                "@id": f"{ru_url}#app",
                "name": "BuyerNova B2B Cold Email Safe Ramp-Up Schedule Calculator" if not zh else "BuyerNova B2B 开发信安全养号排期计算器",
                "url": ru_url,
                "applicationCategory": "BusinessApplication",
                "operatingSystem": "Web",
                "isAccessibleForFree": True,
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "publisher": {"@id": f"{site_url}#org"},
                "description": (
                    "零注册、纯前端 B2B 外贸开发信 6 周安全养号排期计算器：支持 1-10 个企业邮箱、默认 30 封/天起步、每周 +10 封递增、100-150 封/天上限，自动输出周度发信表、累计安全量与 <=3% 恢复 / <=5% 硬退信熔断红线。"
                    if zh
                    else "Zero-login, client-side 6-week B2B cold email safe ramp-up schedule calculator for 1 to 10 corporate mailboxes with default 30/day start, +10/week increment, 100-150/day ceiling, cumulative volume, and <=3% / <=5% hard-bounce guardrails."
                ),
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "免费工具" if zh else "Free Tools", "item": f"{site_url}{pfx}/tools"},
                    {"@type": "ListItem", "position": 3, "name": "安全养号排期计算器" if zh else "Safe Ramp-Up Calculator", "item": ru_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in ru_faqs
                ],
            },
        ]

        ru_body = f"""
    <!-- kb:BN-F-0001 BN-F-0041 BN-F-0048 BN-F-0049 BN-F-0050 BN-F-0052 BN-F-0057 BN-F-0060 BN-F-0205 -->
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/tools">{'免费工具' if zh else 'Free Tools'}</a> / {'安全养号排期计算器' if zh else 'Safe Ramp-Up Calculator'}</p>
        <div class="tool-switcher" role="navigation" aria-label="{'免费外贸送达率工具切换' if zh else 'Free deliverability tools'}">
          <a class="tool-switch-tab" href="{pfx}/tools">🧰 {'全部工具' if zh else 'All Tools'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/domain-health-checker">🛡️ {'1. 域名 DNS 体检' if zh else '1. DNS Health Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/cold-email-deliverability-checker">✍️ {'2. 开发信文案体检' if zh else '2. Email Copy Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/spf-dmarc-record-generator">⚙️ {'3. SPF/DMARC 生成器' if zh else '3. SPF/DMARC Generator'}</a>
          <a class="tool-switch-tab active" href="{pfx}/tools/ramp-up-calculator">📈 {'4. 安全养号计算器' if zh else '4. Ramp-Up Calculator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/export-quote-fob-cif-calculator">🚢 {'5. FOB/CIF 报价计算器' if zh else '5. FOB/CIF Quote Calc'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/send-time-window-planner">🌍 {'6. 跨时区发信排期' if zh else '6. Send-Time Planner'}</a>
        </div>
        <div class="section-head" style="text-align:left;max-width:880px;margin:0 0 24px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'免费在线工具 · 100% 浏览器本地计算 · 30/天 (+10/周) 保守升温' if zh else 'FREE ONLINE TOOL · 100% CLIENT-SIDE · 30/DAY (+10/WEEK) GUARDRAILS'}</div>
          <h1 style="font-size:clamp(30px,4.5vw,46px);line-height:1.12;margin:0 0 14px">{'免费 B2B 外贸开发信安全养号排期计算器' if zh else 'Free B2B Cold Email Safe Ramp-Up Schedule Calculator'}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px;line-height:1.68">{'本免费纯前端计算器帮助外贸团队为 1 至 10 个企业邮箱规划 6 周安全发信爬坡排期：默认按单箱 30 封/天起步、每周递增 10 封、目标上限 100 至 150 封/天测算每周安全发信量与 6 周累计容量，并自动标出 <=3% 恢复线与 <=5% 硬退信暂停熔断红线，无需注册登录即可使用。' if zh else 'Use this free, zero-login B2B Cold Email Safe Ramp-Up Schedule Calculator to plan a 6-week corporate mailbox warm-up across 1 to 10 inboxes. Starting from a conservative 30 emails/day cap with +10/week increments toward a 100 to 150/day ceiling, it outputs exact weekly caps, cumulative safe volume over 5 business days per week, and <=3% recovery / <=5% hard-bounce auto-pause guardrails.'}</p>
          <p style="margin:12px 0 0;font-size:13px;color:var(--muted)">{'作者：' if zh else 'By '}<a href="{pfx}/about">Hugo He</a> · Updated 2026-12-13 · {'参考标准：' if zh else 'Aligned with '}<a href="https://support.google.com/a/answer/81126" target="_blank" rel="noopener">{'Google 发件人指南 ↗' if zh else 'Google Email Sender Guidelines ↗'}</a> · <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208 ↗</a> · <a href="https://datatracker.ietf.org/doc/html/rfc7489" target="_blank" rel="noopener">RFC 7489 ↗</a> · <a href="https://datatracker.ietf.org/doc/html/rfc5321" target="_blank" rel="noopener">RFC 5321 ↗</a></p>
        </div>

        <div class="dhc-shell" id="bnRampCalc" data-zh="{'1' if zh else '0'}">
          <h2 style="margin:0 0 14px;font-size:21px">{'算例演示：交互式 6 周安全发信排期计算器' if zh else 'Worked Example: Interactive 6-Week Safe Ramp-Up Calculator'}</h2>
          <div class="ecc-presets" style="margin-bottom:18px">
            <div class="ecc-preset-group">
              <span style="font-size:13px;color:var(--muted);font-weight:600">{'常用外贸团队预设：' if zh else 'Quick export-team presets:'}</span>
              <button type="button" class="ecc-preset-btn" data-ru-preset="soho">{'SOHO 单箱（1 箱 · 30→100）' if zh else 'Solo Exporter (1 box · 30 to 100)'}</button>
              <button type="button" class="ecc-preset-btn" data-ru-preset="small">{'标准小团队（2 箱 · 30→100）' if zh else 'Small Team (2 boxes · 30 to 100)'}</button>
              <button type="button" class="ecc-preset-btn" data-ru-preset="factory">{'5 席位工厂（5 箱 · 30→120）' if zh else '5-Seat Factory (5 boxes · 30 to 120)'}</button>
              <button type="button" class="ecc-preset-btn" data-ru-preset="scale">{'多品牌矩阵（8 箱 · 30→150）' if zh else 'Multi-Brand (8 boxes · 30 to 150)'}</button>
            </div>
          </div>

          <div class="bento-grid" style="grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin-bottom:20px">
            <div class="card" style="padding:14px">
              <label for="ruMailboxes" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'企业邮箱数量（1–10 个）' if zh else 'Corporate Mailboxes (1 to 10)'}</label>
              <input id="ruMailboxes" class="qec-input" type="number" min="1" max="10" step="1" value="2" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'建议每名业务员独立使用 1 个认证邮箱' if zh else '1 dedicated authenticated inbox per rep'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="ruStartCap" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'第 1 周单箱起步上限（封/天）' if zh else 'Starting Daily Cap / Mailbox'}</label>
              <input id="ruStartCap" class="qec-input" type="number" min="10" max="50" step="5" value="30" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'推荐默认 30 封/天保守起步' if zh else 'Recommended conservative default: 30/day'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="ruIncrement" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'每周递增幅度（+封/周）' if zh else 'Weekly Increment (+/week)'}</label>
              <input id="ruIncrement" class="qec-input" type="number" min="5" max="20" step="5" value="10" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'推荐默认每周 +10 封/箱' if zh else 'Recommended steady step: +10/week'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="ruCeiling" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'单箱目标日上限（100–150 封/天）' if zh else 'Target Daily Ceiling / Mailbox'}</label>
              <input id="ruCeiling" class="qec-input" type="number" min="50" max="150" step="10" value="100" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'B2B 稳健区间为 100 至 150 封/天' if zh else 'Safe B2B corporate ceiling: 100 to 150/day'}</p>
            </div>
          </div>

          <div class="bento-grid" style="grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin-bottom:20px" aria-live="polite">
            <div class="card" style="padding:14px;background:var(--bg)">
              <div style="font-size:12px;color:var(--muted)">{'第 1 周合计日上限' if zh else 'Week 1 Total Daily Cap'}</div>
              <div id="ruStatW1" style="font-size:24px;font-weight:800;margin-top:4px">60 / day</div>
            </div>
            <div class="card" style="padding:14px;background:var(--bg)">
              <div style="font-size:12px;color:var(--muted)">{'第 6 周合计日上限' if zh else 'Week 6 Total Daily Cap'}</div>
              <div id="ruStatW6" style="font-size:24px;font-weight:800;margin-top:4px;color:var(--accent)">160 / day</div>
            </div>
            <div class="card" style="padding:14px;background:var(--bg)">
              <div style="font-size:12px;color:var(--muted)">{'6 周累计安全发信量（5 工作日/周）' if zh else '6-Week Cumulative Safe Volume (5d/wk)'}</div>
              <div id="ruStatCum" style="font-size:24px;font-weight:800;margin-top:4px">3,300</div>
            </div>
            <div class="card" style="padding:14px;background:#fef2f2;border-color:#fecaca">
              <div style="font-size:12px;color:#991b1b;font-weight:600">{'硬退信熔断守卫（全局固定）' if zh else 'Hard-Bounce Guardrails (Fixed)'}</div>
              <div style="font-size:18px;font-weight:800;margin-top:4px;color:#b91c1c">&lt;=3% {'恢复' if zh else 'Recover'} · &lt;=5% {'暂停' if zh else 'Pause'}</div>
            </div>
          </div>

          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:12px">
            <h3 style="margin:0;font-size:19px">{'6 周安全发信爬坡排期表与退信止损红线' if zh else '6-Week Safe Sending Cap Table &amp; Bounce Stop-Loss Guardrails'}</h3>
            <button type="button" class="btn btn-secondary btn-sm" id="ruCopyBtn">📋 {'复制 6 周排期表（Markdown）' if zh else 'Copy 6-Week Schedule (Markdown)'}</button>
          </div>

          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>{'周次' if zh else 'Week'}</th>
                  <th>{'单箱日上限' if zh else 'Per-Mailbox / Day'}</th>
                  <th>{'全部邮箱日合计' if zh else 'Total Daily Cap'}</th>
                  <th>{'本周发信量（5 天）' if zh else 'Weekly Volume (5d)'}</th>
                  <th>{'累计安全发信量' if zh else 'Cumulative Safe Volume'}</th>
                  <th>{'<=3% 恢复红线（封/周）' if zh else '<=3% Recovery Cap'}</th>
                  <th>{'<=5% 自动暂停（封/周）' if zh else '<=5% Pause Trigger'}</th>
                </tr>
              </thead>
              <tbody id="ruTableBody">
                <tr><td><strong>{'第 1 周' if zh else 'Week 1'}</strong></td><td>30</td><td>60</td><td>300</td><td>300</td><td>9</td><td>15</td></tr>
                <tr><td><strong>{'第 2 周' if zh else 'Week 2'}</strong></td><td>40</td><td>80</td><td>400</td><td>700</td><td>12</td><td>20</td></tr>
                <tr><td><strong>{'第 3 周' if zh else 'Week 3'}</strong></td><td>50</td><td>100</td><td>500</td><td>1,200</td><td>15</td><td>25</td></tr>
                <tr><td><strong>{'第 4 周' if zh else 'Week 4'}</strong></td><td>60</td><td>120</td><td>600</td><td>1,800</td><td>18</td><td>30</td></tr>
                <tr><td><strong>{'第 5 周' if zh else 'Week 5'}</strong></td><td>70</td><td>140</td><td>700</td><td>2,500</td><td>21</td><td>35</td></tr>
                <tr><td><strong>{'第 6 周' if zh else 'Week 6'}</strong></td><td>80</td><td>160</td><td>800</td><td>3,300</td><td>24</td><td>40</td></tr>
              </tbody>
            </table>
          </div>
          <p style="margin:10px 0 0;font-size:12.5px;color:var(--muted)">{'来源与公式：默认算例按单箱 30 封/天起步、每周 +10 封（5 工作日/周）计算，遵循 ' if zh else 'Source &amp; formula: Default worked example calculated from 30/day (+10/week, 5 business days/week) aligned with '}<a href="https://support.google.com/a/answer/81126" target="_blank" rel="noopener">{'Google 官方发件人指南' if zh else 'Google Email Sender Guidelines'}</a>{' 与 ' if zh else ' and '}<a href="https://datatracker.ietf.org/doc/html/rfc5321" target="_blank" rel="noopener">RFC 5321</a>。</p>
          <noscript><p style="margin:10px 0 0;font-size:13px;color:var(--muted)">{'当前未启用 JavaScript，上方表格已为您展示默认 2 个企业邮箱、30 封/天起步、每周 +10 封的完整 6 周安全排期。' if zh else 'JavaScript is disabled. The table above shows the default 6-week safe schedule for 2 mailboxes starting at 30/day (+10/week, 5 business days/week).'}</p></noscript>

          <div class="card" style="margin-top:20px;background:var(--bg)">
            <h3 style="margin:0 0 8px;font-size:17px">{'硬退信止损执行协议（<=3% 恢复 / <=5% 自动暂停）' if zh else 'Hard-Bounce Stop-Loss Protocol (<=3% Recovery / <=5% Auto-Pause)'}</h3>
            <ul class="check-list" style="margin:0">
              <li>{'<strong>正常爬坡区（硬退信 <2%）：</strong>按表定节奏每周递增 +10 封/箱，直到达到 100 至 150 封/天的单箱目标上限。' if zh else '<strong>Green Zone (&lt;2% hard bounces):</strong> Advance +10/week per mailbox on schedule until reaching your 100 to 150/day corporate ceiling.'}</li>
              <li>{'<strong>观察与恢复线（2% 至 3%）：</strong>冻结当周提量，复查新增客户名单的本地 MX/SMTP 核验状态，确认回到 <=3% 以下再恢复递增。' if zh else '<strong>Recovery Ceiling (2% to 3%):</strong> Hold daily volume flat, re-verify newly added addresses locally via MX/SMTP, and confirm bounces stay below 3% before stepping up.'}</li>
              <li>{'<strong>强制暂停熔断（>=5%）：</strong>立即暂停该邮箱所有外发序列，使用域名体检工具核查 SPF/DKIM/DMARC 并清除无效 5xx 域名后，退回上一安全档位重启。' if zh else '<strong>Hard Auto-Pause (&gt;=5%):</strong> Pause the affected mailbox immediately, audit SPF/DKIM/DMARC alignment, purge 5xx domains, and restart one tier lower.'}</li>
            </ul>
          </div>
        </div>

        <figure style="margin:24px 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 820 190" width="100%" height="auto" role="img" aria-label="{esc(ru_svg_title)}">
            <rect x="10" y="10" width="800" height="170" rx="10" fill="#f8fafc" stroke="#cbd5e1"/>
            <text x="28" y="34" font-size="13" font-weight="700" fill="#0f172a">6-Week Safe Ramp-Up Curve (Default: 30/day +10/week per Mailbox)</text>
            <rect x="44" y="116" width="86" height="36" rx="5" fill="#0ea5e9"/><text x="87" y="109" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0369a1">W1: 30</text>
            <rect x="150" y="104" width="86" height="48" rx="5" fill="#0ea5e9"/><text x="193" y="97" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0369a1">W2: 40</text>
            <rect x="256" y="92" width="86" height="60" rx="5" fill="#0284c7"/><text x="299" y="85" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0369a1">W3: 50</text>
            <rect x="362" y="80" width="86" height="72" rx="5" fill="#0d9488"/><text x="405" y="73" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f766e">W4: 60</text>
            <rect x="468" y="68" width="86" height="84" rx="5" fill="#0a7b68"/><text x="511" y="61" text-anchor="middle" font-size="11.5" font-weight="700" fill="#065f46">W5: 70</text>
            <rect x="574" y="56" width="86" height="96" rx="5" fill="#059669"/><text x="617" y="49" text-anchor="middle" font-size="11.5" font-weight="700" fill="#065f46">W6: 80</text>
            <rect x="680" y="46" width="114" height="106" rx="8" fill="#fef2f2" stroke="#fca5a5"/>
            <text x="737" y="72" text-anchor="middle" font-size="11.5" font-weight="700" fill="#991b1b">Guardrails</text>
            <text x="737" y="96" text-anchor="middle" font-size="11" fill="#b45309">&lt;=3% Recover</text>
            <text x="737" y="118" text-anchor="middle" font-size="11" font-weight="700" fill="#b91c1c">&lt;=5% Pause</text>
            <text x="737" y="140" text-anchor="middle" font-size="10" fill="#475569">Cap 100-150/d</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{esc(ru_svg_caption)}</figcaption>
        </figure>

        <div class="card" style="margin-top:24px">
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <a class="btn btn-primary" href="{pfx}/download">⬇️ {'免费下载 BuyerNova（内置 30/天 +10/周）→' if zh else 'Download BuyerNova (Built-In 30/day Ramp) →'}</a>
            <a class="btn btn-secondary" href="{pfx}/tools/domain-health-checker">🛡️ {'先测发件域名 DNS 健康 →' if zh else 'Check Domain DNS Health First →'}</a>
            <a class="btn btn-secondary" href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">📊 {'查看 1,263 家实测基准 →' if zh else 'Read 1,263-Domain Benchmark →'}</a>
          </div>
          <p style="margin:14px 0 0;font-size:13px;color:var(--muted)">{'延伸工具与指南：' if zh else 'Next tools &amp; guides: '}<a href="{pfx}/tools/spf-dmarc-record-generator">{'SPF &amp; DMARC 记录生成器' if zh else 'SPF &amp; DMARC Record Generator'}</a> · <a href="{pfx}/tools/cold-email-deliverability-checker">{'开发信垃圾词检测' if zh else 'Cold Email Copy Checker'}</a> · <a href="{pfx}/docs/hard-bounce-vs-soft-bounce-cold-email-5-percent-rule">{'硬退信 vs 软退信与 5% 熔断规则' if zh else 'Hard Bounce vs Soft Bounce: 5% Rule'}</a> · <a href="{pfx}/alternatives">{'竞品对比枢纽' if zh else 'Alternatives Hub'}</a></p>
        </div>

        <div style="margin-top:38px;max-width:860px">
          <h2 style="margin:0 0 16px;font-size:24px">{'常见问题（FAQ）' if zh else 'Frequently Asked Questions'}</h2>
          <div class="faq-list">{ru_faq_html}</div>
        </div>
      </div>
    </section>"""

        write_page(
            "/tools/ramp-up-calculator",
            zh,
            (
                f"免费 B2B 开发信安全养号排期计算器 | {bname}"
                if zh
                else f"Free B2B Cold Email Safe Ramp-Up Calculator | {bname}"
            ),
            (
                "零注册纯前端 B2B 外贸开发信 6 周安全养号排期计算器：支持 1-10 个企业邮箱、30 封/天起步（每周 +10），输出累计安全发信量与 <=3% 恢复 / <=5% 硬退信熔断红线。"
                if zh
                else "Zero-login 6-week B2B cold email safe ramp-up calculator (1-10 mailboxes, 30/day start, +10/week) with <=3% recovery and <=5% bounce pause guardrails."
            ),
            ru_body,
            ru_schemas,
            active_nav="tools",
        )

        # 8G. FREE INTERACTIVE TOOL #5 (N5): /tools/export-quote-fob-cif-calculator (+ /zh/tools/export-quote-fob-cif-calculator)
        fq_url = f"{site_url}{pfx}/tools/export-quote-fob-cif-calculator"
        fq_faqs = (
            [
                (
                    "为什么 CIF 海运保险费要按 CIF 货值的 110% 投保加成计算？",
                    "依据国际商会（ICC）Incoterms 2020 贸易术语惯例，CIF 合同下的最低海运保险金额为合同价格的 110%，额外 10% 用于覆盖海外买家在货损发生时的预期商业利润与相关杂费。标准反算公式为：CIF = CFR / (1 - 1.10 x 保险费率)。",
                ),
                (
                    "FOB 报价中必须计入哪些中国本地港杂费，避免漏算亏本？",
                    "FOB（装运港船上交货）要求卖方承担货物越过起运港船舷前的全部费用，包括国内工厂到起运港的拖车费、出口报关代理费、码头操作费（THC）、订舱费、文件费（DOC）、铅封费及商检/熏蒸费（如适用）。",
                ),
                (
                    "目标毛利率（Gross Margin %）和成本加成率（Markup %）有什么区别？",
                    "外贸实务中目标毛利率是以售价为分母：售价 = 成本 / (1 - 目标毛利率)。例如成本 10,000 美元、目标毛利率 22% 时，报价为 10,000 / 0.78 = 12,820.51 美元（毛利 2,820.51 美元，占售价 22%），而非简单乘以 1.22（那样实际毛利率仅 18.03%）。",
                ),
                (
                    "这个 FOB/CIF 报价计算器会上传我的工厂成本或利润数据吗？",
                    "不会。所有工厂 EXW 成本、港杂费、运费、汇率换算与毛利核算均在您的浏览器本地通过零依赖纯前端脚本即时完成，无需注册登录，也不会向任何服务器发送或保存您的商业报价数据。",
                ),
            ]
            if zh
            else [
                (
                    "Why is CIF marine insurance calculated on 110% of the CIF invoice value?",
                    "Under ICC Incoterms 2020, the standard minimum marine insurance coverage for CIF contracts is 110% of the contract value. The extra 10% covers the buyer's anticipated commercial margin and ancillary costs in case of cargo loss, using the standard formula CIF = CFR / (1 - 1.10 x Insurance Rate).",
                ),
                (
                    "Which China origin port and trucking charges must be included in an FOB quote?",
                    "Under FOB (Free On Board), the exporter covers all costs until goods are loaded onto the vessel at the named port of shipment. Include factory-to-port inland trucking, export customs brokerage, Terminal Handling Charges (THC), documentation (DOC), seal, and inspection fees if applicable.",
                ),
                (
                    "What is the difference between target gross margin % and cost markup %?",
                    "Gross margin is calculated on the selling price: Sell Price = Cost / (1 - Margin). For a $10,000 cost at a 22% target gross margin, the quote is $10,000 / 0.78 = $12,820.51 ($2,820.51 profit, exactly 22% of revenue), whereas a 22% markup yields only an 18.03% gross margin.",
                ),
                (
                    "Does this FOB/CIF calculator upload my factory costs or buyer margins?",
                    "No. Every EXW cost, local China port fee, freight figure, FX conversion, and margin calculation runs 100% locally in your browser via zero-dependency inline JavaScript with zero login and zero server upload.",
                ),
            ]
        )
        fq_faq_html = "".join(
            f"""
            <details class="faq-item" {'open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <p>{esc(ans)}</p>
            </details>"""
            for i, (q, ans) in enumerate(fq_faqs)
        )
        fq_schemas = [
            {
                "@type": "WebApplication",
                "@id": f"{fq_url}#app",
                "name": "BuyerNova FOB, CIF & EXW Export Quote & Landed Margin Calculator" if not zh else "BuyerNova 外贸 FOB/CIF/EXW 出口报价与毛利计算器",
                "url": fq_url,
                "applicationCategory": "BusinessApplication",
                "operatingSystem": "Web",
                "isAccessibleForFree": True,
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "publisher": {"@id": f"{site_url}#org"},
                "description": (
                    "零注册、纯前端外贸 FOB / CIF / EXW 报价与落地毛利计算器：输入工厂 EXW 成本、订单数量、中国港杂拖车费、海/空运费、110% 投保加成海运险、USD/CNY 汇率与目标毛利率，即时输出 EXW/FOB/CIF 单价、总价与毛利，支持一键复制报价明细。"
                    if zh
                    else "Zero-login, client-side Incoterms 2020 EXW, FOB, and CIF export quote and landed margin calculator with China origin port fees, ocean/air freight, 110% CIF marine insurance rule, USD/CNY FX conversion, and 1-click quote breakdown copy."
                ),
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "免费工具" if zh else "Free Tools", "item": f"{site_url}{pfx}/tools"},
                    {"@type": "ListItem", "position": 3, "name": "FOB/CIF/EXW 报价计算器" if zh else "FOB/CIF/EXW Quote Calculator", "item": fq_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in fq_faqs
                ],
            },
        ]

        fq_body = f"""
    <!-- kb:BN-F-0001 BN-F-0014 BN-F-0019 -->
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/tools">{'免费工具' if zh else 'Free Tools'}</a> / {'FOB / CIF / EXW 报价计算器' if zh else 'FOB / CIF / EXW Quote Calculator'}</p>
        <div class="tool-switcher" role="navigation" aria-label="{'免费外贸合规与报价工具切换' if zh else 'Free export compliance and quoting tools'}">
          <a class="tool-switch-tab" href="{pfx}/tools">🧰 {'全部工具' if zh else 'All Tools'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/domain-health-checker">🛡️ {'1. 域名 DNS 体检' if zh else '1. DNS Health Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/cold-email-deliverability-checker">✍️ {'2. 开发信文案体检' if zh else '2. Email Copy Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/spf-dmarc-record-generator">⚙️ {'3. SPF/DMARC 生成器' if zh else '3. SPF/DMARC Generator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/ramp-up-calculator">📈 {'4. 安全养号计算器' if zh else '4. Ramp-Up Calculator'}</a>
          <a class="tool-switch-tab active" href="{pfx}/tools/export-quote-fob-cif-calculator">🚢 {'5. FOB/CIF 报价计算器' if zh else '5. FOB/CIF Quote Calc'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/send-time-window-planner">🌍 {'6. 跨时区发信排期' if zh else '6. Send-Time Planner'}</a>
        </div>

        <div class="section-head" style="text-align:left;max-width:880px;margin:0 0 24px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'免费在线工具 · 100% 浏览器本地计算 · INCOTERMS 2020 标准公式' if zh else 'FREE ONLINE TOOL · 100% CLIENT-SIDE · INCOTERMS 2020 FORMULAS'}</div>
          <h1 style="font-size:clamp(28px,4.5vw,44px);line-height:1.12;margin:0 0 14px">{'免费外贸 FOB / CIF / EXW 出口报价与毛利计算器' if zh else 'Free FOB, CIF &amp; EXW Export Quote &amp; Landed Margin Calculator'}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px;line-height:1.68">{'直接答案：输入工厂 EXW 人民币单价、订单数量、中国起运港拖车/港杂费、海运或空运费、海运保险费率（默认 0.3% x 110% CIF 国际惯例）、USD/CNY 汇率与目标毛利率，本纯前端工具即时输出 EXW、FOB 与 CIF 的美元单价、总价及预计毛利润，并支持一键复制标准英文/中文报价明细，零登录且绝不上传任何工厂底价。' if zh else 'Quick answer: Enter your EXW factory unit cost (CNY), order quantity, China origin trucking/port fees, ocean or air freight, marine insurance rate (default 0.3% x 110% CIF rule), USD/CNY exchange rate, and target gross margin % to instantly calculate EXW, FOB, and CIF unit and total USD prices plus gross profit. Everything runs 100% locally in your browser with zero login and 1-click quote copy.'}</p>
          <p style="margin:12px 0 0;font-size:13px;color:var(--muted)">{'作者：' if zh else 'By '}<a href="{pfx}/about">Hugo He</a> · Updated 2026-12-15 · {'参考标准：' if zh else 'Aligned with '}<a href="https://iccwbo.org/business-solutions/incoterms-rules/incoterms-2020/" target="_blank" rel="noopener">{'ICC Incoterms 2020 国际贸易术语 ↗' if zh else 'ICC Incoterms 2020 Rules ↗'}</a></p>
        </div>

        <div class="dhc-shell" id="bnQuoteCalc" data-zh="{'1' if zh else '0'}">
          <h2 style="margin:0 0 14px;font-size:21px">{'交互式 EXW / FOB / CIF 外贸报价与落地毛利核算' if zh else 'Interactive EXW, FOB &amp; CIF Export Quote Calculator'}</h2>
          <div class="ecc-presets" style="margin-bottom:18px">
            <div class="ecc-preset-group">
              <span style="font-size:13px;color:var(--muted);font-weight:600">{'常用外贸出货场景预设：' if zh else 'Quick export shipment presets:'}</span>
              <button type="button" class="ecc-preset-btn" data-fq-preset="fcl">{'20GP 整柜海运（2,000 件）' if zh else '20GP FCL Sea (2,000 pcs)'}</button>
              <button type="button" class="ecc-preset-btn" data-fq-preset="lcl">{'LCL 拼箱试单（500 件）' if zh else 'LCL Trial Order (500 pcs)'}</button>
              <button type="button" class="ecc-preset-btn" data-fq-preset="air">{'空运加急补货（300 件）' if zh else 'Air Freight Rush (300 pcs)'}</button>
              <button type="button" class="ecc-preset-btn" data-fq-preset="oem">{'大宗 OEM 整柜（10,000 件）' if zh else 'High-Volume OEM (10,000 pcs)'}</button>
            </div>
          </div>

          <div class="bento-grid" style="grid-template-columns:repeat(auto-fit,minmax(min(210px,100%),1fr));gap:14px;margin-bottom:20px">
            <div class="card" style="padding:14px">
              <label for="fqUnitCost" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'工厂单件成本 EXW（CNY / 件）' if zh else 'Unit Factory Cost, EXW (CNY)'}</label>
              <input id="fqUnitCost" class="qec-input" type="number" min="0.01" step="0.5" value="36.00" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'含出厂包装的裸货/出厂人民币单价' if zh else 'Factory gate unit cost incl. export carton'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="fqQty" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'订单数量（件 / 套）' if zh else 'Order Quantity (Units / Pcs)'}</label>
              <input id="fqQty" class="qec-input" type="number" min="1" step="50" value="2000" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'用于分摊港杂费、海运费与单价核算' if zh else 'Used to amortize port and freight per unit'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="fqLocalPort" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'中国本地拖车与港杂费（CNY）' if zh else 'China Origin Port &amp; Trucking (CNY)'}</label>
              <input id="fqLocalPort" class="qec-input" type="number" min="0" step="100" value="3200" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'含内陆拖车、报关、THC、文件与铅封费' if zh else 'Inland trucking, customs, THC, DOC &amp; seal'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="fqFreight" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'国际海运 / 空运费（USD）' if zh else 'Ocean / Air Freight (USD)'}</label>
              <input id="fqFreight" class="qec-input" type="number" min="0" step="50" value="1450" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'起运港至目的港主程运费（美元）' if zh else 'Main carriage freight from origin to destination'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="fqInsRate" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'海运保险费率（%，按 110% CIF）' if zh else 'Marine Insurance Rate (%, x110% CIF)'}</label>
              <input id="fqInsRate" class="qec-input" type="number" min="0" max="10" step="0.05" value="0.30" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'默认 0.30% x 110%（Incoterms 2020 惯例）' if zh else 'Default 0.30% x 110% CIF insured value rule'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="fqFx" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'结汇汇率（USD / CNY）' if zh else 'Exchange Rate (USD / CNY)'}</label>
              <input id="fqFx" class="qec-input" type="number" min="1" max="20" step="0.01" value="7.20" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'建议较实时中间价预留 0.05 至 0.10 汇率缓冲' if zh else 'Leave 0.05 to 0.10 FX buffer vs spot rate'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="fqMargin" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'目标毛利率（% 占售价）' if zh else 'Target Gross Margin (% of Price)'}</label>
              <input id="fqMargin" class="qec-input" type="number" min="0" max="85" step="1" value="22" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'售价 = 成本 / (1 - 毛利率)，保护真实利润' if zh else 'Price = Cost / (1 - Margin %) on revenue'}</p>
            </div>
          </div>

          <div class="bento-grid" style="grid-template-columns:repeat(auto-fit,minmax(min(185px,100%),1fr));gap:12px;margin-bottom:20px" aria-live="polite">
            <div class="card" style="padding:14px;background:var(--bg)">
              <div style="font-size:12px;color:var(--muted)">{'EXW 工厂交货报价' if zh else 'EXW Factory Quote'}</div>
              <div id="fqOutExwUnit" style="font-size:24px;font-weight:800;margin-top:4px">$6.41 <span style="font-size:13px;font-weight:600;color:var(--muted)">/ pc</span></div>
              <div id="fqOutExwTotal" style="font-size:13px;color:var(--muted);margin-top:4px">{'总价：' if zh else 'Total: '}$12,820.51</div>
            </div>
            <div class="card" style="padding:14px;background:var(--bg);border-color:rgba(10,123,104,0.35)">
              <div style="font-size:12px;color:var(--accent);font-weight:700">{'FOB 装运港船上交货报价' if zh else 'FOB Origin Port Quote'}</div>
              <div id="fqOutFobUnit" style="font-size:24px;font-weight:800;margin-top:4px;color:var(--accent)">$6.70 <span style="font-size:13px;font-weight:600;color:var(--muted)">/ pc</span></div>
              <div id="fqOutFobTotal" style="font-size:13px;color:var(--muted);margin-top:4px">{'总价：' if zh else 'Total: '}$13,390.31</div>
            </div>
            <div class="card" style="padding:14px;background:var(--bg);border-color:rgba(37,99,235,0.32)">
              <div style="font-size:12px;color:#1d4ed8;font-weight:700">{'CIF 目的港到岸报价' if zh else 'CIF Destination Port Quote'}</div>
              <div id="fqOutCifUnit" style="font-size:24px;font-weight:800;margin-top:4px;color:#1d4ed8">$7.44 <span style="font-size:13px;font-weight:600;color:var(--muted)">/ pc</span></div>
              <div id="fqOutCifTotal" style="font-size:13px;color:var(--muted);margin-top:4px">{'总价：' if zh else 'Total: '}$14,889.45</div>
            </div>
            <div class="card" style="padding:14px;background:#f0fdf4;border-color:#bbf7d0">
              <div style="font-size:12px;color:#166534;font-weight:700">{'预计毛利润与净毛利率' if zh else 'Estimated Gross Profit &amp; Margin'}</div>
              <div id="fqOutProfit" style="font-size:22px;font-weight:800;margin-top:4px;color:#15803d">$2,945.87</div>
              <div id="fqOutMarginSub" style="font-size:12.5px;color:#166534;margin-top:4px">{'约 ¥21,210 · FOB 22.0% / CIF 19.8%' if zh else '≈ ¥21,210 · FOB 22.0% / CIF 19.8%'}</div>
            </div>
          </div>

          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:12px">
            <h3 style="margin:0;font-size:19px">{'逐项报价拆解明细表（可直接发给海外买家核对）' if zh else 'Line-by-Line Export Quote Breakdown'}</h3>
            <button type="button" class="btn btn-primary btn-sm" id="fqCopyBtn">📋 {'一键复制报价明细' if zh else 'Copy Quote Breakdown'}</button>
          </div>

          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>{'报价项目 / 术语' if zh else 'Line Item / Incoterm'}</th>
                  <th>{'单件折算（USD）' if zh else 'Unit (USD)'}</th>
                  <th>{'整单合计（USD）' if zh else 'Total (USD)'}</th>
                  <th>{'折合人民币（CNY）' if zh else 'Equivalent (CNY)'}</th>
                  <th>{'说明与公式' if zh else 'Notes &amp; Formula'}</th>
                </tr>
              </thead>
              <tbody id="fqBreakdownBody">
                <tr><td><strong>{'工厂 EXW 成本' if zh else 'EXW Factory Cost'}</strong></td><td>$5.00</td><td>$10,000.00</td><td>¥72,000</td><td>{'单价 x 数量 / 汇率' if zh else 'Unit Cost x Qty / FX'}</td></tr>
                <tr><td><strong>{'EXW 对外报价' if zh else 'EXW Quoted Price'}</strong></td><td>$6.41</td><td>$12,820.51</td><td>¥92,308</td><td>{'EXW 成本 / (1 - 22.0%)' if zh else 'EXW Cost / (1 - 22.0%)'}</td></tr>
                <tr><td>{'中国本地拖车与港杂费' if zh else 'China Local Port &amp; Trucking'}</td><td>$0.22</td><td>$444.44</td><td>¥3,200</td><td>{'内陆拖车 + 报关 + THC + DOC' if zh else 'Trucking + Customs + THC + DOC'}</td></tr>
                <tr><td><strong>{'FOB 对外报价（装运港）' if zh else 'FOB Quoted Price (Origin Port)'}</strong></td><td><strong>$6.70</strong></td><td><strong>$13,390.31</strong></td><td><strong>¥96,410</strong></td><td>{'(EXW 成本 + 港杂) / (1 - 22.0%)' if zh else '(EXW + Local Port) / (1 - 22.0%)'}</td></tr>
                <tr><td>{'国际海运 / 空运费' if zh else 'Ocean / Air Freight'}</td><td>$0.73</td><td>$1,450.00</td><td>¥10,440</td><td>{'主程运费（实报实销）' if zh else 'Main carriage freight pass-through'}</td></tr>
                <tr><td>{'CFR 成本加运费' if zh else 'CFR (Cost &amp; Freight)'}</td><td>$7.42</td><td>$14,840.31</td><td>¥106,850</td><td>{'FOB + 国际运费' if zh else 'FOB + International Freight'}</td></tr>
                <tr><td>{'海运保险费（110% CIF）' if zh else 'Marine Insurance (110% CIF)'}</td><td>$0.02</td><td>$49.14</td><td>¥354</td><td>{'CIF x 110% x 0.30%' if zh else 'CIF x 110% x 0.30%'}</td></tr>
                <tr><td><strong>{'CIF 对外报价（目的港）' if zh else 'CIF Quoted Price (Dest. Port)'}</strong></td><td><strong>$7.44</strong></td><td><strong>$14,889.45</strong></td><td><strong>¥107,204</strong></td><td>{'CFR / (1 - 1.10 x 0.30%)' if zh else 'CFR / (1 - 1.10 x 0.30%)'}</td></tr>
                <tr><td><strong>{'预计毛利润（FOB/CIF）' if zh else 'Estimated Gross Profit'}</strong></td><td><strong>$1.47</strong></td><td><strong>$2,945.87</strong></td><td><strong>¥21,210</strong></td><td>{'FOB 22.0% · CIF 19.8% 净毛利率' if zh else 'FOB 22.0% · CIF 19.8% net margin'}</td></tr>
              </tbody>
            </table>
          </div>
          <p style="margin:10px 0 0;font-size:12.5px;color:var(--muted)">{'公式说明：FOB = (EXW 成本 + 本地港杂) / (1 - 目标毛利率)；CFR = FOB + 国际运费；CIF = CFR / (1 - 1.10 x 保险费率)。运费与保险按实报实销计入 CIF 报价，确保卖方毛利润在 FOB 与 CIF 下保持透明可控。' if zh else 'Formula reference: FOB = (EXW Cost + China Port Fees) / (1 - Target Margin); CFR = FOB + Freight; CIF = CFR / (1 - 1.10 x Insurance Rate). Freight and insurance are passed through at cost so exporter dollar profit remains transparent across FOB and CIF.'}</p>
          <noscript><p style="margin:10px 0 0;font-size:13px;color:var(--muted)">{'当前未启用 JavaScript，上方表格已为您展示默认算例（单价 ¥36、数量 2,000 件、港杂 ¥3,200、运费 $1,450、保险 0.30% x 110%、汇率 7.20、毛利 22%）的完整 EXW/FOB/CIF 核算明细。' if zh else 'JavaScript is disabled. The table above displays the pre-calculated default example (CNY 36/unit, 2,000 units, CNY 3,200 port fees, $1,450 freight, 0.30% x 110% insurance, 7.20 FX, 22% margin).'}</p></noscript>
        </div>

        <script>
        (function() {{
          var root = document.getElementById('bnQuoteCalc');
          if (!root) return;
          var zh = root.getAttribute('data-zh') === '1';
          var elCost = document.getElementById('fqUnitCost');
          var elQty = document.getElementById('fqQty');
          var elPort = document.getElementById('fqLocalPort');
          var elFreight = document.getElementById('fqFreight');
          var elIns = document.getElementById('fqInsRate');
          var elFx = document.getElementById('fqFx');
          var elMargin = document.getElementById('fqMargin');
          var outExwU = document.getElementById('fqOutExwUnit');
          var outExwT = document.getElementById('fqOutExwTotal');
          var outFobU = document.getElementById('fqOutFobUnit');
          var outFobT = document.getElementById('fqOutFobTotal');
          var outCifU = document.getElementById('fqOutCifUnit');
          var outCifT = document.getElementById('fqOutCifTotal');
          var outProfit = document.getElementById('fqOutProfit');
          var outMarginSub = document.getElementById('fqOutMarginSub');
          var tbody = document.getElementById('fqBreakdownBody');
          var copyBtn = document.getElementById('fqCopyBtn');
          var lastSummary = '';

          var presets = {{
            fcl: {{ cost: 36, qty: 2000, port: 3200, freight: 1450, ins: 0.30, fx: 7.20, margin: 22 }},
            lcl: {{ cost: 58, qty: 500, port: 1650, freight: 480, ins: 0.30, fx: 7.20, margin: 25 }},
            air: {{ cost: 115, qty: 300, port: 950, freight: 1850, ins: 0.35, fx: 7.20, margin: 28 }},
            oem: {{ cost: 18.5, qty: 10000, port: 4800, freight: 2600, ins: 0.25, fx: 7.20, margin: 18 }}
          }};

          function fmtUsd(n) {{
            return '$' + Number(n || 0).toLocaleString('en-US', {{ minimumFractionDigits: 2, maximumFractionDigits: 2 }});
          }}
          function fmtCny(n) {{
            return '¥' + Math.round(Number(n || 0)).toLocaleString('en-US');
          }}
          function clamp(v, lo, hi, fb) {{
            var n = parseFloat(v);
            if (!isFinite(n)) return fb;
            return Math.min(hi, Math.max(lo, n));
          }}

          function recalc() {{
            var unitCostCny = clamp(elCost.value, 0.01, 10000000, 36);
            var qty = Math.round(clamp(elQty.value, 1, 100000000, 2000));
            var localPortCny = clamp(elPort.value, 0, 10000000, 3200);
            var freightUsd = clamp(elFreight.value, 0, 10000000, 1450);
            var insRatePct = clamp(elIns.value, 0, 10, 0.30);
            var fx = clamp(elFx.value, 0.1, 100, 7.20);
            var marginPct = clamp(elMargin.value, 0, 85, 22);

            var m = marginPct / 100;
            var denom = Math.max(0.05, 1 - m);
            var exwCostCny = unitCostCny * qty;
            var exwCostUsd = exwCostCny / fx;
            var exwTotalUsd = exwCostUsd / denom;
            var exwUnitUsd = exwTotalUsd / qty;

            var localPortUsd = localPortCny / fx;
            var fobCostUsd = exwCostUsd + localPortUsd;
            var fobTotalUsd = fobCostUsd / denom;
            var fobUnitUsd = fobTotalUsd / qty;
            var grossProfitUsd = fobTotalUsd - fobCostUsd;
            var grossProfitCny = grossProfitUsd * fx;

            var cfrTotalUsd = fobTotalUsd + freightUsd;
            var insFactor = 1.10 * (insRatePct / 100);
            var cifTotalUsd = cfrTotalUsd / Math.max(0.5, 1 - insFactor);
            var cifUnitUsd = cifTotalUsd / qty;
            var insUsd = cifTotalUsd - cfrTotalUsd;
            var cifMarginPct = cifTotalUsd > 0 ? (grossProfitUsd / cifTotalUsd) * 100 : 0;

            var unitSuffix = ' <span style="font-size:13px;font-weight:600;color:var(--muted)">/ pc</span>';
            outExwU.innerHTML = fmtUsd(exwUnitUsd) + unitSuffix;
            outExwT.textContent = (zh ? '总价：' : 'Total: ') + fmtUsd(exwTotalUsd);
            outFobU.innerHTML = fmtUsd(fobUnitUsd) + unitSuffix;
            outFobT.textContent = (zh ? '总价：' : 'Total: ') + fmtUsd(fobTotalUsd);
            outCifU.innerHTML = fmtUsd(cifUnitUsd) + unitSuffix;
            outCifT.textContent = (zh ? '总价：' : 'Total: ') + fmtUsd(cifTotalUsd);
            outProfit.textContent = fmtUsd(grossProfitUsd);
            outMarginSub.textContent = (zh ? '约 ' : '≈ ') + fmtCny(grossProfitCny) + ' · FOB ' + marginPct.toFixed(1) + '% / CIF ' + cifMarginPct.toFixed(1) + '%';

            var rows = [
              [zh ? '工厂 EXW 成本' : 'EXW Factory Cost', exwCostUsd / qty, exwCostUsd, exwCostCny, zh ? '单价 x 数量 / 汇率' : 'Unit Cost x Qty / FX', false],
              [zh ? 'EXW 对外报价' : 'EXW Quoted Price', exwUnitUsd, exwTotalUsd, exwTotalUsd * fx, (zh ? 'EXW 成本 / (1 - ' : 'EXW Cost / (1 - ') + marginPct.toFixed(1) + '%)', true],
              [zh ? '中国本地拖车与港杂费' : 'China Local Port & Trucking', localPortUsd / qty, localPortUsd, localPortCny, zh ? '内陆拖车 + 报关 + THC + DOC' : 'Trucking + Customs + THC + DOC', false],
              [zh ? 'FOB 对外报价（装运港）' : 'FOB Quoted Price (Origin Port)', fobUnitUsd, fobTotalUsd, fobTotalUsd * fx, (zh ? '(EXW 成本 + 港杂) / (1 - ' : '(EXW + Local Port) / (1 - ') + marginPct.toFixed(1) + '%)', true],
              [zh ? '国际海运 / 空运费' : 'Ocean / Air Freight', freightUsd / qty, freightUsd, freightUsd * fx, zh ? '主程运费（实报实销）' : 'Main carriage freight pass-through', false],
              [zh ? 'CFR 成本加运费' : 'CFR (Cost & Freight)', cfrTotalUsd / qty, cfrTotalUsd, cfrTotalUsd * fx, zh ? 'FOB + 国际运费' : 'FOB + International Freight', false],
              [zh ? '海运保险费（110% CIF）' : 'Marine Insurance (110% CIF)', insUsd / qty, insUsd, insUsd * fx, 'CIF x 110% x ' + insRatePct.toFixed(2) + '%', false],
              [zh ? 'CIF 对外报价（目的港）' : 'CIF Quoted Price (Dest. Port)', cifUnitUsd, cifTotalUsd, cifTotalUsd * fx, 'CFR / (1 - 1.10 x ' + insRatePct.toFixed(2) + '%)', true],
              [zh ? '预计毛利润（FOB/CIF）' : 'Estimated Gross Profit', grossProfitUsd / qty, grossProfitUsd, grossProfitCny, 'FOB ' + marginPct.toFixed(1) + '% · CIF ' + cifMarginPct.toFixed(1) + (zh ? '% 净毛利率' : '% net margin'), true]
            ];

            var html = '';
            for (var i = 0; i < rows.length; i++) {{
              var r = rows[i];
              var s = r[5] ? '<strong>' : '';
              var e = r[5] ? '</strong>' : '';
              html += '<tr><td>' + s + r[0] + e + '</td><td>' + s + fmtUsd(r[1]) + e + '</td><td>' + s + fmtUsd(r[2]) + e + '</td><td>' + s + fmtCny(r[3]) + e + '</td><td>' + r[4] + '</td></tr>';
            }}
            tbody.innerHTML = html;

            if (zh) {{
              lastSummary = [
                '外贸出口报价明细（Incoterms 2020）',
                '数量：' + qty.toLocaleString('en-US') + ' 件 | 汇率：1 USD = ' + fx.toFixed(2) + ' CNY',
                '----------------------------------------',
                'EXW 工厂交货：' + fmtUsd(exwUnitUsd) + ' / 件（总价 ' + fmtUsd(exwTotalUsd) + '）',
                'FOB 装运港船上交货：' + fmtUsd(fobUnitUsd) + ' / 件（总价 ' + fmtUsd(fobTotalUsd) + '）',
                'CIF 目的港到岸价：' + fmtUsd(cifUnitUsd) + ' / 件（总价 ' + fmtUsd(cifTotalUsd) + '）',
                '  - 国际运费：' + fmtUsd(freightUsd),
                '  - 海运保险（110% CIF x ' + insRatePct.toFixed(2) + '%）：' + fmtUsd(insUsd),
                '内部毛利参考：' + fmtUsd(grossProfitUsd) + '（约 ' + fmtCny(grossProfitCny) + '，FOB 毛利率 ' + marginPct.toFixed(1) + '% / CIF 净毛利率 ' + cifMarginPct.toFixed(1) + '%）',
                '由 BuyerNova 免费外贸报价计算器生成：https://buyernova.com/zh/tools/export-quote-fob-cif-calculator'
              ].join('\\n');
            }} else {{
              lastSummary = [
                'Export Quote Breakdown (Incoterms 2020)',
                'Quantity: ' + qty.toLocaleString('en-US') + ' units | FX Rate: 1 USD = ' + fx.toFixed(2) + ' CNY',
                '----------------------------------------',
                'EXW (Ex Works): ' + fmtUsd(exwUnitUsd) + ' / unit (Total: ' + fmtUsd(exwTotalUsd) + ')',
                'FOB (Free On Board): ' + fmtUsd(fobUnitUsd) + ' / unit (Total: ' + fmtUsd(fobTotalUsd) + ')',
                'CIF (Cost, Insurance & Freight): ' + fmtUsd(cifUnitUsd) + ' / unit (Total: ' + fmtUsd(cifTotalUsd) + ')',
                '  - Ocean/Air Freight: ' + fmtUsd(freightUsd),
                '  - Marine Insurance (110% CIF x ' + insRatePct.toFixed(2) + '%): ' + fmtUsd(insUsd),
                'Internal Margin Reference: ' + fmtUsd(grossProfitUsd) + ' (' + fmtCny(grossProfitCny) + ', FOB ' + marginPct.toFixed(1) + '% / CIF ' + cifMarginPct.toFixed(1) + '%)',
                'Calculated with BuyerNova Free Export Quote Calculator: https://buyernova.com/tools/export-quote-fob-cif-calculator'
              ].join('\\n');
            }}
          }}

          [elCost, elQty, elPort, elFreight, elIns, elFx, elMargin].forEach(function(inp) {{
            inp.addEventListener('input', recalc);
            inp.addEventListener('change', recalc);
          }});

          var presetBtns = root.querySelectorAll('[data-fq-preset]');
          for (var j = 0; j < presetBtns.length; j++) {{
            presetBtns[j].addEventListener('click', function() {{
              var p = presets[this.getAttribute('data-fq-preset')];
              if (!p) return;
              elCost.value = p.cost;
              elQty.value = p.qty;
              elPort.value = p.port;
              elFreight.value = p.freight;
              elIns.value = p.ins;
              elFx.value = p.fx;
              elMargin.value = p.margin;
              recalc();
            }});
          }}

          copyBtn.addEventListener('click', function() {{
            if (!lastSummary) recalc();
            var doneLabel = zh ? '✅ 已复制报价明细' : '✅ Quote Breakdown Copied';
            var origLabel = zh ? '📋 一键复制报价明细' : '📋 Copy Quote Breakdown';
            function showDone() {{
              copyBtn.textContent = doneLabel;
              setTimeout(function() {{ copyBtn.textContent = origLabel; }}, 2200);
            }}
            if (navigator.clipboard && navigator.clipboard.writeText) {{
              navigator.clipboard.writeText(lastSummary).then(showDone, function() {{
                var ta = document.createElement('textarea');
                ta.value = lastSummary;
                document.body.appendChild(ta);
                ta.select();
                try {{ document.execCommand('copy'); }} catch (e) {{}}
                document.body.removeChild(ta);
                showDone();
              }});
            }} else {{
              var ta = document.createElement('textarea');
              ta.value = lastSummary;
              document.body.appendChild(ta);
              ta.select();
              try {{ document.execCommand('copy'); }} catch (e) {{}}
              document.body.removeChild(ta);
              showDone();
            }}
          }});

          recalc();
        }})();
        </script>

        <div class="card" style="margin-top:26px">
          <span class="card-badge">📘 {'INCOTERMS 2020 买卖双方责任速查' if zh else 'INCOTERMS 2020 RESPONSIBILITY MATRIX'}</span>
          <h2 style="margin:10px 0 12px;font-size:22px">{'EXW vs FOB vs CIF 成本、风险与清关责任对照表' if zh else 'EXW vs FOB vs CIF: Cost, Risk Transfer &amp; Customs Comparison'}</h2>
          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>{'核对维度' if zh else 'Responsibility'}</th>
                  <th>{'EXW（工厂交货）' if zh else 'EXW (Ex Works)'}</th>
                  <th>{'FOB（装运港船上交货）' if zh else 'FOB (Free On Board)'}</th>
                  <th>{'CIF（成本、保险加运费）' if zh else 'CIF (Cost, Insurance &amp; Freight)'}</th>
                </tr>
              </thead>
              <tbody>
                <tr><td><strong>{'风险转移点' if zh else 'Risk Transfer Point'}</strong></td><td>{'卖方工厂/仓库交货时' if zh else 'At seller factory/warehouse'}</td><td>{'起运港装船越过船舷后' if zh else 'Once loaded on board vessel at origin port'}</td><td>{'起运港装船越过船舷后（注意：非目的港）' if zh else 'Once loaded on board vessel at origin port'}</td></tr>
                <tr><td><strong>{'中国内陆拖车与港杂' if zh else 'Origin Trucking &amp; Port Fees'}</strong></td><td>{'买方承担' if zh else 'Buyer pays'}</td><td>{'卖方承担' if zh else 'Seller pays'}</td><td>{'卖方承担' if zh else 'Seller pays'}</td></tr>
                <tr><td><strong>{'中国出口报关与单证' if zh else 'Export Customs Clearance'}</strong></td><td>{'买方负责（实务常需卖方协助）' if zh else 'Buyer (often needs seller assistance)'}</td><td>{'卖方负责' if zh else 'Seller handles'}</td><td>{'卖方负责' if zh else 'Seller handles'}</td></tr>
                <tr><td><strong>{'国际海运主程运费' if zh else 'Main Ocean Freight'}</strong></td><td>{'买方订舱并支付' if zh else 'Buyer books &amp; pays'}</td><td>{'买方指定货代并支付' if zh else 'Buyer nominates forwarder &amp; pays'}</td><td>{'卖方订舱并支付至目的港' if zh else 'Seller books &amp; pays to destination port'}</td></tr>
                <tr><td><strong>{'海运货物保险（110%）' if zh else 'Marine Cargo Insurance (110%)'}</strong></td><td>{'无强制（买方自理）' if zh else 'Optional (Buyer arranges)'}</td><td>{'无强制（买方自理）' if zh else 'Optional (Buyer arranges)'}</td><td>{'卖方必须按 110% CIF 投保最低险别' if zh else 'Seller must insure min. 110% of CIF value'}</td></tr>
                <tr><td><strong>{'目的港清关、关税与提货' if zh else 'Import Customs &amp; Duties'}</strong></td><td>{'买方承担' if zh else 'Buyer pays'}</td><td>{'买方承担' if zh else 'Buyer pays'}</td><td>{'买方承担' if zh else 'Buyer pays'}</td></tr>
                <tr><td><strong>{'最适用外贸场景' if zh else 'Best B2B Export Use Case'}</strong></td><td>{'海外买家有中国驻地货代集货拼箱' if zh else 'Buyer consolidates multiple China factories'}</td><td>{'成熟 B2B 进口商/批发商最常用标准条款' if zh else 'Standard term for experienced B2B importers'}</td><td>{'首次合作中小买家、希望直接评估到港价' if zh else 'First-time buyers wanting landed port visibility'}</td></tr>
              </tbody>
            </table>
          </div>
          <p style="margin:10px 0 0;font-size:12.5px;color:var(--muted)">{'提示：依据 ICC Incoterms 2020，FOB 与 CIF 仅适用于海运及内河水运；若走空运或多式联运集装箱，合同条款中建议使用 FCA、CPT 或 CIP，本计算器的运费与 110% 保险核算逻辑同样适用。' if zh else 'Note: Under ICC Incoterms 2020, FOB and CIF apply strictly to sea and inland waterway transport. For air freight or containerized multimodal shipments, use FCA, CPT, or CIP in contracts (the same freight and 110% insurance math applies).'}</p>
        </div>

        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.3);background:linear-gradient(135deg,rgba(16,185,129,0.05),rgba(15,23,42,0.02))">
          <span class="card-badge">🚀 {'下一步：把报价单沉淀到本机私有外贸 CRM' if zh else 'NEXT STEP · SAVE QUOTES IN YOUR LOCAL-FIRST EXPORT CRM'}</span>
          <h2 style="margin:10px 0 8px;font-size:21px">{'算好 FOB/CIF 报价后，用 BuyerNova 找到更多海外进口商并把历史报价锁在自己电脑上' if zh else 'Ready to quote overseas buyers? Research 24-language importers and keep every quote local.'}</h2>
          <p style="margin:0 0 16px;font-size:14.5px;line-height:1.65;color:var(--ink-2)">{'BuyerNova 桌面端将 24 语种买家官网研究、本机 MX/SMTP 邮箱核验、30 封/天保守升温发信与本地 SQLite 客户/报价档案整合在一台 Mac/Windows 电脑上，绝不上传您的客户名单与报价底价。新机免注册试搜 3 次，24 小时体验卡仅 ¥39（$9，48 小时内升年卡全额抵扣）<!-- kb:BN-F-0014 BN-F-0019 -->。' if zh else 'BuyerNova Desktop combines 24-language importer research, local MX/SMTP verification, 30/day (+10/week) outreach pacing, and a local SQLite CRM on your own Mac or Windows PC. Your buyer list and factory pricing never leave your machine. Start with 3 free sandbox searches or a $9 24-Hour Sprint Pass credited in full within 48h<!-- kb:BN-F-0014 BN-F-0019 -->.'}</p>
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <a class="btn btn-primary" href="{pfx}/download">⬇️ {'免费下载 BuyerNova（试搜 3 次）→' if zh else 'Download BuyerNova Free (3 Searches) →'}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'查看 ¥39 体验卡与年卡方案 →' if zh else 'View $9 Trial &amp; $199/yr Pro Pricing →'}</a>
          </div>
          <p style="margin:14px 0 0;font-size:13px;color:var(--muted)">{'延伸工具与实战指南：' if zh else 'Related tools &amp; playbooks: '}<a href="{pfx}/docs/handle-b2b-export-price-objections-without-discounting-guide">{'外贸客户压价与不降价谈判手册' if zh else 'Handle Export Price Objections Without Discounting'}</a> · <a href="{pfx}/solutions/export-factory-local-crm">{'外贸工厂本地化 CRM 方案' if zh else 'Export Factory Local-First CRM'}</a> · <a href="{pfx}/tools/domain-health-checker">{'发件域名 DNS 健康体检' if zh else 'Domain DNS Health Checker'}</a> · <a href="{pfx}/tools/ramp-up-calculator">{'安全养号排期计算器' if zh else 'Safe Ramp-Up Calculator'}</a></p>
        </div>

        <div style="margin-top:38px;max-width:860px">
          <h2 style="margin:0 0 16px;font-size:24px">{'常见问题（FAQ）' if zh else 'Frequently Asked Questions'}</h2>
          <div class="faq-list">{fq_faq_html}</div>
        </div>
      </div>
    </section>"""

        write_page(
            "/tools/export-quote-fob-cif-calculator",
            zh,
            (
                f"免费外贸 FOB/CIF/EXW 出口报价与毛利计算器 | {bname}"
                if zh
                else f"Free FOB, CIF & EXW Export Quote Calculator | {bname}"
            ),
            (
                "零注册纯前端外贸出口报价计算器：实时核算 EXW、FOB、CIF 单价与总价、按 110% 投保加成计算海运保险、USD/CNY 汇率换算与毛利，支持一键复制专业报价明细。"
                if zh
                else "Free client-side EXW, FOB, and CIF export quote calculator with 110% marine insurance, USD/CNY FX conversion, gross margin, and 1-click quote copy."
            ),
            fq_body,
            fq_schemas,
            active_nav="tools",
        )

        # 8H. FREE INTERACTIVE TOOL #6 (N5): /tools/send-time-window-planner (+ /zh/tools/send-time-window-planner)
        st_url = f"{site_url}{pfx}/tools/send-time-window-planner"
        st_faqs = (
            [
                (
                    "为什么外贸 B2B 开发信建议落在买家当地 08:30-17:30，而不是北京时间上午统一发送？",
                    "北京时间上午 10:00 对应柏林凌晨 03:00、纽约前一天晚上 21:00。此时发出的开发信会被隔夜推送和营销邮件压在收件箱底部；落在买家当地工作日 08:30-17:30（尤其是 08:30-10:30 晨间首屏时段）能显著提升打开可见度，并让发件流量分布更符合 Google 与微软发件人规范。",
                ),
                (
                    "为什么周二至周四上午通常是跨时区 B2B 开发信的黄金发送时段？",
                    "周一上午海外采购人员通常在集中清理周末积压邮件与内部例会，而周五下午（当地时间 14:00 以后）许多欧美采购已开始收尾工作或提前下班。周二至周四当地 08:30-10:30 既避开了周一早高峰，又保证了当天有充足时间回复询盘或转发给技术团队。",
                ),
                (
                    "阿联酋（UAE）和沙特（Saudi Arabia）的工作日与欧美一样吗？",
                    "不完全一样。阿联酋自 2022 年起已将主流商业工作周调整为周一至周五（UTC+4），但周五中午仍有礼拜与半天办公习惯；沙特阿拉伯（UTC+3）主流商业工作周仍为周日至周四（周五、周六为周末）。向海湾市场排期时，建议避开当地周五全天并优先安排周二至周四上午。",
                ),
                (
                    "欧美实行夏令时（DST）时，北京时间发送窗口会变化吗？",
                    "会提前 1 小时。每年约 3 月至 10/11 月北美与欧洲进入夏令时（如美东变为 UTC-4、英国 UTC+1、德法 UTC+2）时，对应的北京时间发送窗口整体提前 1 小时。中国（UTC+8）、日本/韩国（UTC+9）、阿联酋/沙特及墨西哥大部分地区不实行夏令时。",
                ),
            ]
            if zh
            else [
                (
                    "Why should B2B cold emails land during 08:30-17:30 buyer local time instead of Asia morning hours?",
                    "Sending at 10:00 Beijing time lands at 03:00 in Berlin and 21:00 the previous evening in New York, burying your message beneath overnight newsletters. Targeting 08:30-17:30 in the buyer's local weekday window (especially 08:30-10:30 morning arrival) improves top-of-inbox visibility and produces natural, steady sending patterns.",
                ),
                (
                    "Why is Tuesday to Thursday morning highlighted as the prime B2B send overlap?",
                    "Monday mornings are crowded with weekend inbox backlogs and internal meetings, while Friday afternoons (after 14:00 buyer local time) see lower B2B response rates as teams wrap up the week. Tuesday through Thursday between 08:30 and 10:30 buyer local time gives procurement managers same-day bandwidth to reply or forward your inquiry.",
                ),
                (
                    "Do UAE and Saudi Arabia follow the same Monday-to-Friday workweek as Europe and the US?",
                    "Not identically. The UAE transitioned its primary business week to Monday-Friday (UTC+4), though Friday midday often runs shorter hours, while Saudi Arabia (UTC+3) operates primarily Sunday-Thursday with Friday-Saturday as the weekend. Avoid Friday afternoon Gulf sends and prioritize Tuesday-Thursday mornings.",
                ),
                (
                    "How does Daylight Saving Time (DST) affect my send-time schedule from China (UTC+8)?",
                    "During Northern Hemisphere DST (roughly March to October/November), US East shifts to UTC-4, US West to UTC-7, UK to UTC+1, and DACH/France to UTC+2, shifting your Beijing-time send window 1 hour earlier. China (UTC+8), Japan/Korea (UTC+9), UAE/Saudi, and most of Mexico do not observe DST.",
                ),
            ]
        )
        st_faq_html = "".join(
            f"""
            <details class="faq-item" {'open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <p>{esc(ans)}</p>
            </details>"""
            for i, (q, ans) in enumerate(st_faqs)
        )
        st_schemas = [
            {
                "@type": "WebApplication",
                "@id": f"{st_url}#app",
                "name": "BuyerNova Global B2B Cold Email Send-Time & Timezone Window Planner" if not zh else "BuyerNova 外贸开发信跨时区发送时间排期计算器",
                "url": st_url,
                "applicationCategory": "BusinessApplication",
                "operatingSystem": "Web",
                "isAccessibleForFree": True,
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "publisher": {"@id": f"{site_url}#org"},
                "description": (
                    "零注册纯前端外贸开发信跨时区发送时间计算器：选择发件方时区（默认中国 UTC+8）与全球 10 大买家市场，即时换算 08:30-17:30 买家工作时间对应的本地发送窗口、周二至周四晨间黄金段与周五/周末提醒，支持一键复制排期表。"
                    if zh
                    else "Zero-login, client-side B2B cold email timezone window planner converting 08:30-17:30 buyer business hours across 10 global regions into your exporter local send window with Tue-Thu morning highlights, weekend warnings, and 1-click schedule copy."
                ),
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "免费工具" if zh else "Free Tools", "item": f"{site_url}{pfx}/tools"},
                    {"@type": "ListItem", "position": 3, "name": "跨时区发送时间排期计算器" if zh else "Send-Time & Timezone Planner", "item": st_url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in st_faqs
                ],
            },
        ]

        st_body = f"""
    <!-- kb:BN-F-0065 BN-F-0066 BN-F-0067 BN-F-0197 -->
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/tools">{'免费工具' if zh else 'Free Tools'}</a> / {'跨时区发送时间排期计算器' if zh else 'Send-Time &amp; Timezone Planner'}</p>
        <div class="tool-switcher" role="navigation" aria-label="{'免费外贸合规与发信工具切换' if zh else 'Free export deliverability and outreach tools'}">
          <a class="tool-switch-tab" href="{pfx}/tools">🧰 {'全部工具' if zh else 'All Tools'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/domain-health-checker">🛡️ {'1. 域名 DNS 体检' if zh else '1. DNS Health Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/cold-email-deliverability-checker">✍️ {'2. 开发信文案体检' if zh else '2. Email Copy Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/spf-dmarc-record-generator">⚙️ {'3. SPF/DMARC 生成器' if zh else '3. SPF/DMARC Generator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/ramp-up-calculator">📈 {'4. 安全养号计算器' if zh else '4. Ramp-Up Calculator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/export-quote-fob-cif-calculator">🚢 {'5. FOB/CIF 报价计算器' if zh else '5. FOB/CIF Quote Calc'}</a>
          <a class="tool-switch-tab active" href="{pfx}/tools/send-time-window-planner">🌍 {'6. 跨时区发信排期' if zh else '6. Send-Time Planner'}</a>
        </div>

        <div class="section-head" style="text-align:left;max-width:880px;margin:0 0 24px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'免费在线工具 · 100% 浏览器本地计算 · 08:30-17:30 买家工作时间窗口' if zh else 'FREE ONLINE TOOL · 100% CLIENT-SIDE · 08:30-17:30 BUYER BUSINESS HOURS'}</div>
          <h1 style="font-size:clamp(28px,4.5vw,44px);line-height:1.12;margin:0 0 14px">{'免费外贸开发信跨时区发送时间排期计算器' if zh else 'Global B2B Cold Email Send-Time &amp; Timezone Window Planner'}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px;line-height:1.68">{'直接答案：选择您的发件方时区（默认中国北京时间 UTC+8）、勾选目标买家市场（支持欧美、DACH 德语区、法国、阿联酋/沙特、日韩、巴西、墨西哥与澳洲 10 大区域）并设置买家工作时间（默认 08:30-17:30），本纯前端工具即时换算出每个市场的准确本地发送时段、周二至周四晨间黄金到达窗口与周五下午/周末避坑提示，支持一键复制发信排期表。' if zh else 'Quick answer: Select your exporter timezone (default China UTC+8), pick target buyer regions across 10 global markets (US East/West, UK, DACH, France, UAE/Saudi, Japan/Korea, Brazil, Mexico, and Australia), and set your buyer business-hours window (default 08:30-17:30). This zero-login client-side planner computes exact local send windows, highlights prime Tue-Thu morning arrival slots, flags Friday-afternoon and weekend risks, and copies your schedule in 1 click.'}</p>
          <p style="margin:12px 0 0;font-size:13px;color:var(--muted)">{'作者：' if zh else 'By '}<a href="{pfx}/about">Hugo He</a> · Updated 2026-12-15 · {'参考标准：' if zh else 'Reference: '}<a href="https://www.iana.org/time-zones" target="_blank" rel="noopener">{'IANA 时区数据库 (tzdb) ↗' if zh else 'IANA Time Zone Database (tzdb) ↗'}</a></p>
        </div>

        <div class="dhc-shell" id="bnSendPlanner" data-zh="{'1' if zh else '0'}">
          <h2 style="margin:0 0 14px;font-size:21px">{'交互式全球 B2B 跨时区发信窗口排期表' if zh else 'Interactive Global B2B Send-Time Window Planner'}</h2>

          <div class="bento-grid" style="grid-template-columns:repeat(auto-fit,minmax(min(220px,100%),1fr));gap:14px;margin-bottom:18px">
            <div class="card" style="padding:14px">
              <label for="stExporterTz" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'发件方所在时区（Exporter Timezone）' if zh else 'Exporter Timezone'}</label>
              <select id="stExporterTz" class="qec-input">
                <option value="480" selected>{'中国 / 北京时间 (UTC+8)' if zh else 'China / Beijing (UTC+8)'}</option>
                <option value="-300">{'美国东部 / 纽约 (UTC-5)' if zh else 'US East / New York (UTC-5)'}</option>
                <option value="-480">{'美国西部 / 洛杉矶 (UTC-8)' if zh else 'US West / Los Angeles (UTC-8)'}</option>
                <option value="0">{'英国 / 伦敦 (UTC+0)' if zh else 'UK / London (UTC+0)'}</option>
                <option value="60">{'欧洲中部 CET / 柏林 (UTC+1)' if zh else 'Central Europe CET / Berlin (UTC+1)'}</option>
                <option value="330">{'印度标准时间 IST (UTC+5:30)' if zh else 'India Standard Time IST (UTC+5:30)'}</option>
              </select>
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'所有输出时间均自动换算为此处选定的本地时间' if zh else 'All output send windows convert to this local clock'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="stWinStart" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'买家工作时间起点（默认 08:30）' if zh else 'Buyer Workday Start (Default 08:30)'}</label>
              <input id="stWinStart" class="qec-input" type="time" value="08:30" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'与 BuyerNova 桌面端默认买家窗口起点一致' if zh else 'Matches BuyerNova desktop default window start'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="stWinEnd" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'买家工作时间终点（默认 17:30）' if zh else 'Buyer Workday End (Default 17:30)'}</label>
              <input id="stWinEnd" class="qec-input" type="time" value="17:30" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'超出此时间后自动顺延至下一个工作日 08:30' if zh else 'Sends past this cutoff defer to next weekday 08:30'}</p>
            </div>
          </div>

          <div class="card" style="padding:14px;margin-bottom:18px;background:var(--bg)">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px">
              <span style="font-size:13px;font-weight:700">{'选择目标买家市场（可多选，支持一键组合预设）：' if zh else 'Select target buyer regions (multi-select or quick preset):'}</span>
              <div style="display:flex;flex-wrap:wrap;gap:6px">
                <button type="button" class="ecc-preset-btn" data-st-preset="all">{'全部 10 大市场' if zh else 'All 10 Markets'}</button>
                <button type="button" class="ecc-preset-btn" data-st-preset="eu_us">{'欧美核心 (US/UK/DE/FR)' if zh else 'EU + UK + US Core'}</button>
                <button type="button" class="ecc-preset-btn" data-st-preset="americas">{'美洲市场 (US/MX/BR)' if zh else 'Americas (US/MX/BR)'}</button>
                <button type="button" class="ecc-preset-btn" data-st-preset="apac_gulf">{'亚太与中东 (JP/AU/UAE)' if zh else 'APAC &amp; Gulf'}</button>
              </div>
            </div>
            <div id="stRegionGrid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(175px,100%),1fr));gap:8px">
              <label style="display:flex;align-items:center;gap:8px;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:var(--surface);font-size:13px;cursor:pointer"><input type="checkbox" class="st-region-cb" value="us_east" checked /> <span>{'美国东部 (UTC-5)' if zh else 'US East (UTC-5)'}</span></label>
              <label style="display:flex;align-items:center;gap:8px;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:var(--surface);font-size:13px;cursor:pointer"><input type="checkbox" class="st-region-cb" value="us_west" checked /> <span>{'美国西部 (UTC-8)' if zh else 'US West (UTC-8)'}</span></label>
              <label style="display:flex;align-items:center;gap:8px;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:var(--surface);font-size:13px;cursor:pointer"><input type="checkbox" class="st-region-cb" value="uk" checked /> <span>{'英国 UK (UTC+0)' if zh else 'UK (UTC+0)'}</span></label>
              <label style="display:flex;align-items:center;gap:8px;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:var(--surface);font-size:13px;cursor:pointer"><input type="checkbox" class="st-region-cb" value="dach" checked /> <span>{'德语区 DACH (UTC+1)' if zh else 'DACH / DE (UTC+1)'}</span></label>
              <label style="display:flex;align-items:center;gap:8px;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:var(--surface);font-size:13px;cursor:pointer"><input type="checkbox" class="st-region-cb" value="france" checked /> <span>{'法国 France (UTC+1)' if zh else 'France (UTC+1)'}</span></label>
              <label style="display:flex;align-items:center;gap:8px;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:var(--surface);font-size:13px;cursor:pointer"><input type="checkbox" class="st-region-cb" value="uae_saudi" checked /> <span>{'阿联酋/沙特 (UTC+4)' if zh else 'UAE / Saudi (UTC+4)'}</span></label>
              <label style="display:flex;align-items:center;gap:8px;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:var(--surface);font-size:13px;cursor:pointer"><input type="checkbox" class="st-region-cb" value="jp_kr" checked /> <span>{'日本 / 韩国 (UTC+9)' if zh else 'Japan / Korea (UTC+9)'}</span></label>
              <label style="display:flex;align-items:center;gap:8px;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:var(--surface);font-size:13px;cursor:pointer"><input type="checkbox" class="st-region-cb" value="brazil" checked /> <span>{'巴西 Brazil (UTC-3)' if zh else 'Brazil (UTC-3)'}</span></label>
              <label style="display:flex;align-items:center;gap:8px;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:var(--surface);font-size:13px;cursor:pointer"><input type="checkbox" class="st-region-cb" value="mexico" checked /> <span>{'墨西哥 Mexico (UTC-6)' if zh else 'Mexico (UTC-6)'}</span></label>
              <label style="display:flex;align-items:center;gap:8px;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:var(--surface);font-size:13px;cursor:pointer"><input type="checkbox" class="st-region-cb" value="australia" checked /> <span>{'澳大利亚 AU (UTC+10)' if zh else 'Australia (UTC+10)'}</span></label>
            </div>
          </div>

          <div class="bento-grid" style="grid-template-columns:repeat(auto-fit,minmax(min(190px,100%),1fr));gap:12px;margin-bottom:16px" aria-live="polite">
            <div class="card" style="padding:14px;background:var(--bg)">
              <div style="font-size:12px;color:var(--muted)">{'已选目标市场 & 买家窗口' if zh else 'Selected Markets &amp; Window'}</div>
              <div id="stKpiCount" style="font-size:22px;font-weight:800;margin-top:4px">{'10 个市场' if zh else '10 Markets'}</div>
              <div id="stKpiWindow" style="font-size:12.5px;color:var(--muted);margin-top:4px">{'买家当地 08:30-17:30' if zh else 'Buyer local 08:30-17:30'}</div>
            </div>
            <div class="card" style="padding:14px;background:#f0fdf4;border-color:#bbf7d0">
              <div style="font-size:12px;color:#166534;font-weight:700">{'周二至周四晨间黄金重叠' if zh else 'Tue-Thu Prime Morning Overlap'}</div>
              <div id="stKpiPrime" style="font-size:16px;font-weight:800;margin-top:4px;color:#15803d;line-height:1.35">{'欧英 15:30-18:30 · 美东 21:30-23:30' if zh else 'EU/UK 15:30-18:30 · US-E 21:30-23:30'}</div>
              <div id="stKpiPrimeSub" style="font-size:12px;color:#166534;margin-top:4px">{'对应买家当地 08:30-10:30 首屏时段' if zh else 'Lands 08:30-10:30 buyer local time'}</div>
            </div>
            <div class="card" style="padding:14px;background:var(--bg);border-color:rgba(37,99,235,0.32)">
              <div style="font-size:12px;color:#1d4ed8;font-weight:700">{'白天同班 vs 夜间顺延队列' if zh else 'Daytime Overlap vs Evening Queue'}</div>
              <div id="stKpiSplit" style="font-size:20px;font-weight:800;margin-top:4px;color:#1d4ed8">{'6 个同日 / 4 个夜间' if zh else '6 Same-Day / 4 Evening'}</div>
              <div id="stKpiSplitSub" style="font-size:12px;color:var(--muted);margin-top:4px">{'按发件方 08:30-18:30 办公时间统计' if zh else 'Measured vs 08:30-18:30 exporter desk hours'}</div>
            </div>
            <div class="card" style="padding:14px;background:#fffbeb;border-color:#fde68a">
              <div style="font-size:12px;color:#92400e;font-weight:700">{'周末与周五下午发信红线' if zh else 'Weekend &amp; Friday PM Guardrail'}</div>
              <div id="stKpiGuard" style="font-size:15px;font-weight:800;margin-top:4px;color:#b45309;line-height:1.35">{'周五 14:00 后暂停首封批量' if zh else 'Pause Cold Batches Fri 14:00+'}</div>
              <div style="font-size:12px;color:#92400e;margin-top:4px">{'顺延至下个工作日 + 0-50 分钟抖动' if zh else 'Defer to next weekday + 0-50m jitter'}</div>
            </div>
          </div>

          <div id="stWarningBox" class="card" style="padding:12px 16px;margin-bottom:18px;background:#fffbeb;border:1px solid #f59e0b;color:#78350f;font-size:13.5px;line-height:1.58">
            <strong>{'⚠️ 周五下午与周末发信预警：' if zh else '⚠️ Weekend &amp; Friday-Afternoon Warning: '}</strong><span id="stWarningText">{'避免在买家当地周五 14:00 以后或周六/周日发出首封批量开发信，否则邮件会在周一早高峰被淹没。特别提醒：沙特（UTC+3）工作周为周日至周四，阿联酋（UTC+4）为周一至周五但周五午间多为半天办公；建议跨洲队列统一优先排在周二至周四买家当地 08:30-10:30。' if zh else 'Avoid sending cold first-touch batches after 14:00 Friday or on weekends in the buyer local timezone, when messages get buried by Monday morning clutter. Gulf note: Saudi Arabia (UTC+3) runs Sunday-Thursday and UAE (UTC+4) runs Monday-Friday with shorter Friday hours. Prioritize Tuesday-Thursday 08:30-10:30 buyer local time.'}</span>
          </div>

          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:12px">
            <h3 style="margin:0;font-size:19px">{'全球目标市场本地发送时间排期明细表' if zh else 'Live Exporter Send-Time Schedule by Target Market'}</h3>
            <button type="button" class="btn btn-primary btn-sm" id="stCopyBtn">📋 {'一键复制发信排期表' if zh else 'Copy Send Schedule'}</button>
          </div>

          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>{'目标买家市场' if zh else 'Target Buyer Market'}</th>
                  <th>{'买家当地窗口' if zh else 'Buyer Local Window'}</th>
                  <th id="stColExporter">{'发件方本地窗口 (中国 UTC+8)' if zh else 'Exporter Local Window (China UTC+8)'}</th>
                  <th>{'周二至周四晨间黄金段 (08:30-10:30)' if zh else 'Prime Tue-Thu Morning (08:30-10:30)'}</th>
                  <th>{'执行节奏与周末提醒' if zh else 'Execution &amp; Weekend Note'}</th>
                </tr>
              </thead>
              <tbody id="stScheduleBody">
                <tr><td><strong>{'美国东部 (US East)' if zh else 'US East (New York)'}</strong><br><span style="font-size:12px;color:var(--muted)">UTC-5 (DST: UTC-4)</span></td><td>08:30 - 17:30</td><td><strong>21:30 - 06:30 (+1d)</strong></td><td><span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#dcfce7;color:#166534;font-weight:700;font-size:12.5px">21:30 - 23:30</span></td><td>{'晚间窗口；避开当地周五 14:00 后（北京周六 03:00+）' if zh else 'Evening send; stop after Fri 14:00 EST (Sat 03:00+ CST)'}</td></tr>
                <tr><td><strong>{'美国西部 (US West)' if zh else 'US West (Los Angeles)'}</strong><br><span style="font-size:12px;color:var(--muted)">UTC-8 (DST: UTC-7)</span></td><td>08:30 - 17:30</td><td><strong>00:30 (+1d) - 09:30 (+1d)</strong></td><td><span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#dcfce7;color:#166534;font-weight:700;font-size:12.5px">00:30 - 02:30 (+1d)</span></td><td>{'深夜顺延队列；或北京时间次日 08:30 赶上美西下午收尾' if zh else 'Overnight queue; or 08:30 CST hits late-afternoon PST'}</td></tr>
                <tr><td><strong>{'英国 (UK)' if zh else 'UK (London)'}</strong><br><span style="font-size:12px;color:var(--muted)">UTC+0 (DST: UTC+1)</span></td><td>08:30 - 17:30</td><td><strong>16:30 - 01:30 (+1d)</strong></td><td><span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#dcfce7;color:#166534;font-weight:700;font-size:12.5px">16:30 - 18:30</span></td><td>{'黄金同日下班前窗口；周五北京 22:00 后暂停' if zh else 'Prime late-afternoon overlap; pause Fri 22:00+ CST'}</td></tr>
                <tr><td><strong>{'德语区 DACH (德国/奥/瑞)' if zh else 'DACH / Germany (Berlin)'}</strong><br><span style="font-size:12px;color:var(--muted)">UTC+1 (DST: UTC+2)</span></td><td>08:30 - 17:30</td><td><strong>15:30 - 00:30 (+1d)</strong></td><td><span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#dcfce7;color:#166534;font-weight:700;font-size:12.5px">15:30 - 17:30</span></td><td>{'极佳下午重叠；德国采购重视准时，避开周五 14:00 CET 后' if zh else 'Ideal afternoon overlap; avoid Fri 14:00+ CET'}</td></tr>
                <tr><td><strong>{'法国 (France)' if zh else 'France (Paris)'}</strong><br><span style="font-size:12px;color:var(--muted)">UTC+1 (DST: UTC+2)</span></td><td>08:30 - 17:30</td><td><strong>15:30 - 00:30 (+1d)</strong></td><td><span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#dcfce7;color:#166534;font-weight:700;font-size:12.5px">15:30 - 17:30</span></td><td>{'与 DACH 同窗口；避开当地 12:30-14:00 午休与周五下午' if zh else 'Matches DACH slot; avoid 12:30-14:00 lunch &amp; Fri PM'}</td></tr>
                <tr><td><strong>{'阿联酋 / 沙特 (UAE / Saudi)' if zh else 'UAE / Saudi (Dubai / Riyadh)'}</strong><br><span style="font-size:12px;color:var(--muted)">UTC+4 (Saudi: UTC+3)</span></td><td>08:30 - 17:30</td><td><strong>12:30 - 21:30</strong></td><td><span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#dcfce7;color:#166534;font-weight:700;font-size:12.5px">12:30 - 14:30</span></td><td>{'白天全重叠；沙特为周日至周四工作周，周五勿发' if zh else 'Full daytime overlap; Saudi runs Sun-Thu, skip Fridays'}</td></tr>
                <tr><td><strong>{'日本 / 韩国 (Japan / Korea)' if zh else 'Japan / Korea (Tokyo / Seoul)'}</strong><br><span style="font-size:12px;color:var(--muted)">UTC+9 (No DST)</span></td><td>08:30 - 17:30</td><td><strong>07:30 - 16:30</strong></td><td><span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#dcfce7;color:#166534;font-weight:700;font-size:12.5px">07:30 - 09:30</span></td><td>{'早间同班窗口；无夏令时，周二至周四早 08:30 北京极佳' if zh else 'Morning overlap; no DST, 08:30 CST lands 09:30 JST/KST'}</td></tr>
                <tr><td><strong>{'巴西 (Brazil)' if zh else 'Brazil (Sao Paulo)'}</strong><br><span style="font-size:12px;color:var(--muted)">UTC-3 (No DST)</span></td><td>08:30 - 17:30</td><td><strong>19:30 - 04:30 (+1d)</strong></td><td><span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#dcfce7;color:#166534;font-weight:700;font-size:12.5px">19:30 - 21:30</span></td><td>{'傍晚黄金窗；拉美买家常看 WhatsApp + 邮件双触达' if zh else 'Early evening slot; pair email with WhatsApp follow-up'}</td></tr>
                <tr><td><strong>{'墨西哥 (Mexico)' if zh else 'Mexico (Mexico City)'}</strong><br><span style="font-size:12px;color:var(--muted)">UTC-6 (No DST)</span></td><td>08:30 - 17:30</td><td><strong>22:30 - 07:30 (+1d)</strong></td><td><span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#dcfce7;color:#166534;font-weight:700;font-size:12.5px">22:30 - 00:30 (+1d)</span></td><td>{'夜间窗口；建议开启本地工作时间窗口自动释放' if zh else 'Late evening slot; ideal for local business-hours queue'}</td></tr>
                <tr><td><strong>{'澳大利亚 (Australia)' if zh else 'Australia (Sydney)'}</strong><br><span style="font-size:12px;color:var(--muted)">UTC+10 (AEDT: UTC+11)</span></td><td>08:30 - 17:30</td><td><strong>06:30 - 15:30</strong></td><td><span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#dcfce7;color:#166534;font-weight:700;font-size:12.5px">06:30 - 08:30</span></td><td>{'早班全重叠；北京 08:30 上班即直达悉尼 10:30 上午' if zh else 'Morning overlap; 08:30 CST reaches Sydney at 10:30 AEST'}</td></tr>
              </tbody>
            </table>
          </div>
          <p style="margin:10px 0 0;font-size:12.5px;color:var(--muted)">{'说明：表内采用各地区标准偏移（Standard Time）。如遇欧美夏令时（DST，约 3 月至 11 月），美国东部/西部、英国、DACH 与法国的对应北京时间窗口整体提前 1 小时；澳大利亚南半球夏令时（约 10 月至 4 月）为 UTC+11，对应北京时间提前 1 小时。' if zh else 'Note: Calculations use standard UTC offsets. During Northern Hemisphere DST (approx. Mar-Nov), US East/West, UK, DACH, and France shift 1 hour earlier relative to UTC+8. During Australian DST (approx. Oct-Apr), Sydney shifts to UTC+11 (1 hour earlier relative to UTC+8).'}</p>
          <noscript><p style="margin:10px 0 0;font-size:13px;color:var(--muted)">{'当前未启用 JavaScript，上方表格已完整展示默认算例（发件方中国 UTC+8、买家工作时间 08:30-17:30、全球 10 大市场）的精确本地发送时段。' if zh else 'JavaScript is disabled. The table above shows the pre-rendered default schedule for China (UTC+8) sending into 08:30-17:30 local business hours across all 10 global markets.'}</p></noscript>
        </div>

        <script>
        (function() {{
          var root = document.getElementById('bnSendPlanner');
          if (!root) return;
          var zh = root.getAttribute('data-zh') === '1';
          var selExporter = document.getElementById('stExporterTz');
          var inpStart = document.getElementById('stWinStart');
          var inpEnd = document.getElementById('stWinEnd');
          var tbody = document.getElementById('stScheduleBody');
          var colExporter = document.getElementById('stColExporter');
          var kpiCount = document.getElementById('stKpiCount');
          var kpiWindow = document.getElementById('stKpiWindow');
          var kpiPrime = document.getElementById('stKpiPrime');
          var kpiSplit = document.getElementById('stKpiSplit');
          var warnText = document.getElementById('stWarningText');
          var copyBtn = document.getElementById('stCopyBtn');
          var cbs = root.querySelectorAll('.st-region-cb');
          var lastScheduleText = '';

          var REGIONS = [
            {{ id: 'us_east', offset: -300, labelEn: 'US East (New York)', labelZh: '美国东部 (US East)', tzNote: 'UTC-5 (DST: UTC-4)', shortEn: 'US-E', shortZh: '美东', noteEn: 'Evening from Asia; pause after Fri 14:00 buyer time', noteZh: '欧美晚间窗口；避开当地周五 14:00 后发首封' }},
            {{ id: 'us_west', offset: -480, labelEn: 'US West (Los Angeles)', labelZh: '美国西部 (US West)', tzNote: 'UTC-8 (DST: UTC-7)', shortEn: 'US-W', shortZh: '美西', noteEn: 'Overnight from Asia; defer to next weekday 08:30 + jitter', noteZh: '亚洲深夜窗口；建议用本地队列顺延至次日 08:30' }},
            {{ id: 'uk', offset: 0, labelEn: 'UK (London)', labelZh: '英国 (UK)', tzNote: 'UTC+0 (DST: UTC+1)', shortEn: 'UK', shortZh: '英国', noteEn: 'Strong afternoon overlap from Asia; skip Fri 14:00+ GMT', noteZh: '下午黄金重叠；避开英国周五 14:00 后' }},
            {{ id: 'dach', offset: 60, labelEn: 'DACH / Germany (Berlin)', labelZh: '德语区 DACH (德国/奥/瑞)', tzNote: 'UTC+1 (DST: UTC+2)', shortEn: 'DACH', shortZh: '德语区', noteEn: 'Prime afternoon overlap from Asia; avoid Fri 14:00+ CET', noteZh: '极佳下午重叠；德国采购重视准时，避开周五下午' }},
            {{ id: 'france', offset: 60, labelEn: 'France (Paris)', labelZh: '法国 (France)', tzNote: 'UTC+1 (DST: UTC+2)', shortEn: 'FR', shortZh: '法国', noteEn: 'Same zone as DACH; avoid 12:30-14:00 lunch & Fri PM', noteZh: '与 DACH 同窗口；避开 12:30-14:00 午休与周五下午' }},
            {{ id: 'uae_saudi', offset: 240, labelEn: 'UAE / Saudi (Dubai / Riyadh)', labelZh: '阿联酋 / 沙特 (UAE / Saudi)', tzNote: 'UTC+4 (Saudi: UTC+3)', shortEn: 'Gulf', shortZh: '中东', noteEn: 'Daytime overlap; Saudi runs Sun-Thu, skip Fridays', noteZh: '白天全重叠；沙特为周日至周四工作周，周五勿发' }},
            {{ id: 'jp_kr', offset: 540, labelEn: 'Japan / Korea (Tokyo / Seoul)', labelZh: '日本 / 韩国 (Japan / Korea)', tzNote: 'UTC+9 (No DST)', shortEn: 'JP/KR', shortZh: '日韩', noteEn: 'Morning overlap; no DST year-round', noteZh: '早间同班窗口；全年无夏令时' }},
            {{ id: 'brazil', offset: -180, labelEn: 'Brazil (Sao Paulo)', labelZh: '巴西 (Brazil)', tzNote: 'UTC-3 (No DST)', shortEn: 'BR', shortZh: '巴西', noteEn: 'Early evening from Asia; pair with WhatsApp follow-up', noteZh: '傍晚黄金窗；建议邮件 + WhatsApp 双渠道跟进' }},
            {{ id: 'mexico', offset: -360, labelEn: 'Mexico (Mexico City)', labelZh: '墨西哥 (Mexico)', tzNote: 'UTC-6 (No DST)', shortEn: 'MX', shortZh: '墨西哥', noteEn: 'Late evening from Asia; ideal for local business-hours queue', noteZh: '夜间窗口；适合开启本地工作时间窗口自动释放' }},
            {{ id: 'australia', offset: 600, labelEn: 'Australia (Sydney)', labelZh: '澳大利亚 (Australia)', tzNote: 'UTC+10 (AEDT: UTC+11)', shortEn: 'AU', shortZh: '澳洲', noteEn: 'Early morning overlap; 08:30 CST hits 10:30 AEST', noteZh: '早班全重叠；北京 08:30 即达悉尼 10:30 上午' }}
          ];

          var PRESETS = {{
            all: ['us_east', 'us_west', 'uk', 'dach', 'france', 'uae_saudi', 'jp_kr', 'brazil', 'mexico', 'australia'],
            eu_us: ['us_east', 'us_west', 'uk', 'dach', 'france'],
            americas: ['us_east', 'us_west', 'brazil', 'mexico'],
            apac_gulf: ['uae_saudi', 'jp_kr', 'australia']
          }};

          function parseTimeMin(val, fallback) {{
            if (!val || val.indexOf(':') === -1) return fallback;
            var parts = val.split(':');
            var h = parseInt(parts[0], 10);
            var m = parseInt(parts[1], 10);
            if (!isFinite(h) || !isFinite(m)) return fallback;
            return Math.min(1439, Math.max(0, h * 60 + m));
          }}

          function fmtClock(totalMin) {{
            var dayShift = Math.floor(totalMin / 1440);
            var mod = ((totalMin % 1440) + 1440) % 1440;
            var hh = Math.floor(mod / 60);
            var mm = mod % 60;
            var s = (hh < 10 ? '0' : '') + hh + ':' + (mm < 10 ? '0' : '') + mm;
            if (dayShift > 0) s += ' (+' + dayShift + 'd)';
            else if (dayShift < 0) s += ' (' + dayShift + 'd)';
            return s;
          }}

          function fmtPlainClock(totalMin) {{
            var mod = ((totalMin % 1440) + 1440) % 1440;
            var hh = Math.floor(mod / 60);
            var mm = mod % 60;
            return (hh < 10 ? '0' : '') + hh + ':' + (mm < 10 ? '0' : '') + mm;
          }}

          function isSameDayOffice(expStartMin) {{
            var mod = ((expStartMin % 1440) + 1440) % 1440;
            return mod >= 390 && mod <= 1110;
          }}

          function recalc() {{
            var expOffset = parseInt(selExporter.value, 10);
            if (!isFinite(expOffset)) expOffset = 480;
            var expLabel = selExporter.options[selExporter.selectedIndex].text;
            var startMin = parseTimeMin(inpStart.value, 510);
            var endMin = parseTimeMin(inpEnd.value, 1050);
            if (endMin <= startMin) endMin = Math.min(1430, startMin + 120);
            var primeEndMin = Math.min(endMin, startMin + 120);

            var selectedIds = [];
            for (var i = 0; i < cbs.length; i++) {{
              if (cbs[i].checked) selectedIds.push(cbs[i].value);
            }}
            if (selectedIds.length === 0) {{
              cbs[0].checked = true;
              selectedIds.push(cbs[0].value);
            }}

            var activeRegions = [];
            for (var r = 0; r < REGIONS.length; r++) {{
              if (selectedIds.indexOf(REGIONS[r].id) !== -1) activeRegions.push(REGIONS[r]);
            }}

            colExporter.textContent = (zh ? '发件方本地窗口 (' : 'Exporter Local Window (') + expLabel + ')';
            kpiCount.textContent = activeRegions.length + (zh ? ' 个市场' : (activeRegions.length === 1 ? ' Market' : ' Markets'));
            var winStr = fmtPlainClock(startMin) + '-' + fmtPlainClock(endMin);
            kpiWindow.textContent = (zh ? '买家当地 ' : 'Buyer local ') + winStr;

            var sameDayCount = 0;
            var eveningCount = 0;
            var hasGulf = false;
            var primeSnippets = [];
            var html = '';
            var lines = [];

            lines.push(zh ? ('外贸开发信跨时区发送排期表 | 发件方：' + expLabel + ' | 买家窗口：' + winStr) : ('B2B Cold Email Send-Time Schedule | Exporter: ' + expLabel + ' | Buyer Window: ' + winStr));
            lines.push('------------------------------------------------------------------------');

            for (var k = 0; k < activeRegions.length; k++) {{
              var reg = activeRegions[k];
              if (reg.id === 'uae_saudi') hasGulf = true;
              var diff = expOffset - reg.offset;
              var expWinStart = startMin + diff;
              var expWinEnd = endMin + diff;
              var expPrimeStart = startMin + diff;
              var expPrimeEnd = primeEndMin + diff;

              if (isSameDayOffice(expWinStart)) sameDayCount++;
              else eveningCount++;

              var winOut = fmtClock(expWinStart) + ' - ' + fmtClock(expWinEnd);
              var primeOut = fmtClock(expPrimeStart) + ' - ' + fmtClock(expPrimeEnd);
              if (primeSnippets.length < 2) {{
                primeSnippets.push((zh ? reg.shortZh : reg.shortEn) + ' ' + primeOut);
              }}

              var mName = zh ? reg.labelZh : reg.labelEn;
              var mNote = zh ? reg.noteZh : reg.noteEn;
              html += '<tr><td><strong>' + mName + '</strong><br><span style="font-size:12px;color:var(--muted)">' + reg.tzNote + '</span></td>'
                + '<td>' + fmtPlainClock(startMin) + ' - ' + fmtPlainClock(endMin) + '</td>'
                + '<td><strong>' + winOut + '</strong></td>'
                + '<td><span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#dcfce7;color:#166534;font-weight:700;font-size:12.5px">' + primeOut + '</span></td>'
                + '<td>' + mNote + '</td></tr>';

              lines.push(mName + ' [' + reg.tzNote + '] -> ' + (zh ? '本地窗口 ' : 'Send ') + winOut + ' | ' + (zh ? '周二至周四晨间黄金段 ' : 'Prime Tue-Thu ') + primeOut);
            }}

            tbody.innerHTML = html;
            kpiPrime.textContent = primeSnippets.join(' · ');
            kpiSplit.textContent = sameDayCount + (zh ? ' 个同日 / ' : ' Same-Day / ') + eveningCount + (zh ? ' 个夜间' : ' Evening');

            if (hasGulf) {{
              warnText.textContent = zh
                ? '避免在买家当地周五 14:00 以后或周六/周日发出首封批量开发信，否则邮件会在周一早高峰被淹没。特别提醒：已选市场包含中东（沙特 UTC+3 为周日至周四工作周，阿联酋 UTC+4 为周一至周五但周五午间多为半天办公），周五请勿向海湾客户批量发送首封开发信。'
                : 'Avoid sending cold first-touch batches after 14:00 Friday or on weekends in the buyer local timezone, when messages get buried by Monday morning clutter. Gulf alert: Saudi Arabia (UTC+3) runs Sunday-Thursday and UAE (UTC+4) runs Monday-Friday with shorter Friday hours. Skip Friday cold batches for Gulf lists.';
            }} else {{
              warnText.textContent = zh
                ? '避免在买家当地周五 14:00 以后或周六/周日发出首封批量开发信，否则邮件会在周一早高峰被淹没。建议将欧美/拉美跨时区首封集中排在周二至周四买家当地 08:30-10:30，并在 BuyerNova 桌面端开启工作时间窗口自动顺延（+ 0-50 分钟随机抖动）。'
                : 'Avoid sending cold first-touch batches after 14:00 Friday or on weekends in the buyer local timezone, when messages get buried by Monday morning clutter. Prioritize Tuesday-Thursday 08:30-10:30 buyer local time and let BuyerNova desktop defer out-of-window sends automatically with 0-50 min random jitter.';
            }}

            lines.push('------------------------------------------------------------------------');
            lines.push(zh ? '提醒：避开买家当地周五 14:00 后与周末首封批量发送；优先周二至周四 08:30-10:30。' : 'Guardrail: Pause cold batches after Fri 14:00 buyer local time & weekends; prioritize Tue-Thu 08:30-10:30.');
            lines.push(zh ? '由 BuyerNova 跨时区发信排期计算器生成：https://buyernova.com/zh/tools/send-time-window-planner' : 'Generated with BuyerNova Global Send-Time Planner: https://buyernova.com/tools/send-time-window-planner');
            lastScheduleText = lines.join('\\n');
          }}

          selExporter.addEventListener('change', recalc);
          inpStart.addEventListener('input', recalc);
          inpStart.addEventListener('change', recalc);
          inpEnd.addEventListener('input', recalc);
          inpEnd.addEventListener('change', recalc);
          for (var c = 0; c < cbs.length; c++) {{
            cbs[c].addEventListener('change', recalc);
          }}

          var presetBtns = root.querySelectorAll('[data-st-preset]');
          for (var p = 0; p < presetBtns.length; p++) {{
            presetBtns[p].addEventListener('click', function() {{
              var ids = PRESETS[this.getAttribute('data-st-preset')];
              if (!ids) return;
              for (var i = 0; i < cbs.length; i++) {{
                cbs[i].checked = ids.indexOf(cbs[i].value) !== -1;
              }}
              recalc();
            }});
          }}

          copyBtn.addEventListener('click', function() {{
            if (!lastScheduleText) recalc();
            var doneLabel = zh ? '✅ 已复制发信排期表' : '✅ Send Schedule Copied';
            var origLabel = zh ? '📋 一键复制发信排期表' : '📋 Copy Send Schedule';
            function showDone() {{
              copyBtn.textContent = doneLabel;
              setTimeout(function() {{ copyBtn.textContent = origLabel; }}, 2200);
            }}
            if (navigator.clipboard && navigator.clipboard.writeText) {{
              navigator.clipboard.writeText(lastScheduleText).then(showDone, function() {{
                var ta = document.createElement('textarea');
                ta.value = lastScheduleText;
                document.body.appendChild(ta);
                ta.select();
                try {{ document.execCommand('copy'); }} catch (e) {{}}
                document.body.removeChild(ta);
                showDone();
              }});
            }} else {{
              var ta = document.createElement('textarea');
              ta.value = lastScheduleText;
              document.body.appendChild(ta);
              ta.select();
              try {{ document.execCommand('copy'); }} catch (e) {{}}
              document.body.removeChild(ta);
              showDone();
            }}
          }});

          recalc();
        }})();
        </script>

        <div class="card" style="margin-top:26px">
          <span class="card-badge">🌐 {'全球 10 大外贸市场时区与夏令时速查表' if zh else 'GLOBAL B2B TIMEZONE &amp; DST REFERENCE TABLE'}</span>
          <h2 style="margin:10px 0 12px;font-size:22px">{'中国出口团队（UTC+8）面向全球 10 大市场的发信节奏速查' if zh else 'China Exporter (UTC+8) Global Cold Email Timing Reference'}</h2>
          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>{'目标市场' if zh else 'Target Region'}</th>
                  <th>{'标准 / 夏令时偏移' if zh else 'Standard / DST Offset'}</th>
                  <th>{'买家 08:30-10:30 对应北京时间' if zh else 'Buyer 08:30-10:30 in Beijing (UTC+8)'}</th>
                  <th>{'商务工作周' if zh else 'Business Workweek'}</th>
                  <th>{'实操建议' if zh else 'Practical Outreach Note'}</th>
                </tr>
              </thead>
              <tbody>
                <tr><td><strong>{'澳大利亚 (Sydney)' if zh else 'Australia (Sydney)'}</strong></td><td>UTC+10 / AEDT UTC+11</td><td>06:30 - 08:30</td><td>{'周一至周五' if zh else 'Mon-Fri'}</td><td>{'早班直发，无需熬夜' if zh else 'Same-day morning send from China'}</td></tr>
                <tr><td><strong>{'日本 / 韩国' if zh else 'Japan / Korea'}</strong></td><td>UTC+9 ({'无夏令时' if zh else 'No DST'})</td><td>07:30 - 09:30</td><td>{'周一至周五' if zh else 'Mon-Fri'}</td><td>{'全年固定 1 小时时差，早 08:30 北京直达 09:30' if zh else 'Fixed 1h gap year-round; 08:30 CST hits 09:30'}</td></tr>
                <tr><td><strong>{'阿联酋 / 沙特' if zh else 'UAE / Saudi'}</strong></td><td>UTC+4 / Saudi UTC+3</td><td>12:30 - 14:30</td><td>{'UAE 周一-五 / 沙特 周日-四' if zh else 'UAE Mon-Fri / Saudi Sun-Thu'}</td><td>{'午后黄金窗；周五避开海湾首封' if zh else 'Midday overlap; skip Friday cold batches'}</td></tr>
                <tr><td><strong>{'德语区 DACH & 法国' if zh else 'DACH &amp; France'}</strong></td><td>UTC+1 / CEST UTC+2</td><td>15:30 - 17:30</td><td>{'周一至周五' if zh else 'Mon-Fri'}</td><td>{'中国下午最黄金的欧美同班发信时段' if zh else 'Best afternoon overlap for China export teams'}</td></tr>
                <tr><td><strong>{'英国 (London)' if zh else 'UK (London)'}</strong></td><td>UTC+0 / BST UTC+1</td><td>16:30 - 18:30</td><td>{'周一至周五' if zh else 'Mon-Fri'}</td><td>{'下班前发送直达伦敦上午首屏' if zh else 'Late afternoon CST hits London morning inbox'}</td></tr>
                <tr><td><strong>{'巴西 (Sao Paulo)' if zh else 'Brazil (Sao Paulo)'}</strong></td><td>UTC-3 ({'无夏令时' if zh else 'No DST'})</td><td>19:30 - 21:30</td><td>{'周一至周五' if zh else 'Mon-Fri'}</td><td>{'傍晚发送，适合葡语首封 + WhatsApp 跟进' if zh else 'Early evening CST; pair Portuguese email + WhatsApp'}</td></tr>
                <tr><td><strong>{'美国东部 (New York)' if zh else 'US East (New York)'}</strong></td><td>UTC-5 / EDT UTC-4</td><td>21:30 - 23:30</td><td>{'周一至周五' if zh else 'Mon-Fri'}</td><td>{'夜间窗口，适合桌面端定时队列释放' if zh else 'Night CST; ideal for scheduled local queue'}</td></tr>
                <tr><td><strong>{'墨西哥 (Mexico City)' if zh else 'Mexico (Mexico City)'}</strong></td><td>UTC-6 ({'无夏令时' if zh else 'No DST'})</td><td>22:30 - 00:30 (+1d)</td><td>{'周一至周五' if zh else 'Mon-Fri'}</td><td>{'西语本土化开发信 + 顺延窗口防深夜送达' if zh else 'Spanish outreach with business-hours deferral'}</td></tr>
                <tr><td><strong>{'美国西部 (Los Angeles)' if zh else 'US West (Los Angeles)'}</strong></td><td>UTC-8 / PDT UTC-7</td><td>00:30 - 02:30 (+1d)</td><td>{'周一至周五' if zh else 'Mon-Fri'}</td><td>{'次日 08:30 北京对应美西 16:30，或用自动队列' if zh else '08:30 CST hits 16:30 PST, or use local morning queue'}</td></tr>
              </tbody>
            </table>
          </div>
        </div>

        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.3);background:linear-gradient(135deg,rgba(16,185,129,0.05),rgba(15,23,42,0.02))">
          <span class="card-badge">🚀 {'下一步：让桌面端自动按 66 国时区 08:30-17:30 释放开发信' if zh else 'NEXT STEP · AUTOMATE 08:30-17:30 BUYER-HOUR SCHEDULING LOCALLY'}</span>
          <h2 style="margin:10px 0 8px;font-size:21px">{'算好全球时区窗口后，用 BuyerNova 自动识别 66 国买家时区并叠加 0-50 分钟随机抖动' if zh else 'Ready to automate buyer business hours? BuyerNova maps 66 country keys locally.'}</h2>
          <p style="margin:0 0 16px;font-size:14.5px;line-height:1.65;color:var(--ink-2)">{'开启 BuyerNova 桌面端的「仅在买家工作时间发送」开关后，系统会根据买家国家或邮箱后缀（ccTLD）覆盖 66 个国家键自动推算时区，只在买家当地工作日 08:30-17:30 释放批量首封与第 3/7/14 天跟进，并对顺延邮件自动叠加 0-50 分钟随机抖动<!-- kb:BN-F-0065 BN-F-0066 BN-F-0067 -->。全部数据 100% 存于本机 SQLite，新机免注册试搜 3 次，24 小时体验卡仅 ¥39（$9，48 小时内升年卡全额抵扣）<!-- kb:BN-F-0014 BN-F-0019 -->。' if zh else 'Turn on the recipient business-hours switch in BuyerNova Desktop and the app infers each buyer timezone across 66 country keys from country tags or email ccTLDs. Batch sends and day 3/7/14 follow-ups release strictly during 08:30-17:30 buyer weekdays with 0-50 min random jitter on deferred sends<!-- kb:BN-F-0065 BN-F-0066 BN-F-0067 -->. 100% local SQLite privacy on Mac or Windows: start with 3 free sandbox searches or a $9 24-Hour Sprint Pass credited in full within 48h<!-- kb:BN-F-0014 BN-F-0019 -->.'}</p>
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <a class="btn btn-primary" href="{pfx}/download">⬇️ {'免费下载 BuyerNova（试搜 3 次）→' if zh else 'Download BuyerNova Free (3 Searches) →'}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'查看 ¥39 体验卡与年卡方案 →' if zh else 'View $9 Trial &amp; $199/yr Pro Pricing →'}</a>
          </div>
          <p style="margin:14px 0 0;font-size:13px;color:var(--muted)">{'延伸工具与实战指南：' if zh else 'Related tools &amp; playbooks: '}<a href="{pfx}/docs/b2b-cold-email-time-zone-send-window">{'外贸开发信跨时区 08:30-17:30 发送窗口指南' if zh else 'Cold Email Time Zone 08:30-17:30 Window Guide'}</a> · <a href="{pfx}/solutions/dach-b2b-distributor-outreach">{'德语区 DACH 经销商开发方案' if zh else 'DACH B2B Distributor Outreach'}</a> · <a href="{pfx}/solutions/middle-east-uae-saudi-b2b-buyer-discovery">{'中东阿联酋与沙特进口商开发方案' if zh else 'Middle East UAE &amp; Saudi Importer Research'}</a> · <a href="{pfx}/solutions/latin-america-spanish-portuguese-buyer-discovery">{'拉美西语与葡语买家开发方案' if zh else 'Latin America Spanish &amp; Portuguese Buyers'}</a> · <a href="{pfx}/solutions/france-benelux-b2b-distributor-research">{'法国与比荷卢经销商开发方案' if zh else 'France &amp; Benelux B2B Distributors'}</a> · <a href="{pfx}/docs/gdpr-compliant-b2b-buyer-research-europe-guide">{'欧洲外贸 GDPR 合规开发指南' if zh else 'GDPR Compliant EU Buyer Research Guide'}</a> · <a href="{pfx}/tools/ramp-up-calculator">{'安全养号排期计算器' if zh else 'Safe Ramp-Up Calculator'}</a></p>
        </div>

        <div style="margin-top:38px;max-width:860px">
          <h2 style="margin:0 0 16px;font-size:24px">{'常见问题（FAQ）' if zh else 'Frequently Asked Questions'}</h2>
          <div class="faq-list">{st_faq_html}</div>
        </div>
      </div>
    </section>"""

        write_page(
            "/tools/send-time-window-planner",
            zh,
            (
                f"免费外贸开发信跨时区发送时间排期计算器 | {bname}"
                if zh
                else f"Free B2B Cold Email Send-Time & Timezone Planner | {bname}"
            ),
            (
                "零注册纯前端外贸开发信跨时区发送时间计算器：把欧美、中东、日韩、拉美与澳洲 08:30-17:30 买家工作时间实时换算为北京时间发送窗口，含周二至周四黄金时段与一键复制排期表。"
                if zh
                else "Free client-side B2B cold email timezone planner: convert 08:30-17:30 buyer hours across 10 global markets into your local send window with 1-click copy."
            ),
            st_body,
            st_schemas,
            active_nav="tools",
        )

        # 8B. CONTACT, TEAM DEMO & ENTERPRISE INQUIRY PAGE: /contact
        contact_body = f"""
    <section class="section">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">💬 {'企业团队版演示 · 1 对 1 选型咨询' if zh else 'TEAM DEMO · DIRECT FOUNDER SUPPORT'}</div>
          <h1>{'联系 BuyerNova：预约演示、企业采购与定制咨询' if zh else 'Contact BuyerNova: Team Demos & Setup Help'}</h1>
          <p>{'联系 BuyerNova 团队预约 5 席企业团队版演示、定制行业小语种搜客词库、获取企业对公发票或排查 macOS 与 Windows 安装及企业邮箱绑定问题。所有工单与邮件均在 1 个工作日内回复，工作时间（北京时间 09:00-21:00）可通过微信与 WhatsApp 快速直连。' if zh else 'Contact the BuyerNova team directly for 5-seat export team demos, custom B2B buyer-research keyword setups, invoice requests, or macOS and Windows installation help. We respond to all email and ticket inquiries within 1 business day, with faster live troubleshooting on WhatsApp and WeChat during business hours (09:00-21:00 UTC+8).'}</p>
        </div>
        <div class="grid-2" style="gap:24px;align-items:start">
          <div class="card">
            <h2>{'在线提交询盘 / 预约演示（附来源自动归因）' if zh else 'Send an Inquiry / Request a Live Demo'}</h2>
            <form id="bnContactForm" action="/api/contact" method="POST" style="display:grid;gap:12px;margin-top:12px">
              <input type="text" name="_gotcha" style="display:none" tabindex="-1" autocomplete="off">
              <input type="hidden" name="source_site" value="{esc(site_url)}">
              <input type="hidden" name="page_lang" value="{'zh' if zh else 'en'}">
              <input type="hidden" name="first_touch_attribution" id="bnAttrField" value="">
              <label style="font-size:13px;font-weight:600;color:var(--ink)">{'您的称呼与公司名称' if zh else 'Your Name & Company'}
                <input name="name" required placeholder="{'例如：陈经理 · 外贸出口事业部' if zh else 'e.g. Alex Chen · Global Export Co.'}" style="width:100%;margin-top:5px;padding:10px 12px;border-radius:10px;border:1px solid rgba(11,13,18,0.18);background:#FFFFFF;color:var(--ink)">
              </label>
              <label style="font-size:13px;font-weight:600;color:var(--ink)">{'联系邮箱 / 微信 / WhatsApp' if zh else 'Work Email / WhatsApp / WeChat'}
                <input name="email" required placeholder="{'name@company.com / WhatsApp' if zh else 'name@company.com / +1...'}" style="width:100%;margin-top:5px;padding:10px 12px;border-radius:10px;border:1px solid rgba(11,13,18,0.18);background:#FFFFFF;color:var(--ink)">
              </label>
              <label style="font-size:13px;font-weight:600;color:var(--ink)">{'意向方案' if zh else 'Interested Plan'}
                <select name="plan" style="width:100%;margin-top:5px;padding:10px 12px;border-radius:10px;border:1px solid rgba(11,13,18,0.18);background:#FFFFFF;color:var(--ink)">
                  <option value="24h Sprint Pass">{'24h 极速实战体验卡（¥39 / $9）' if zh else '24h Live Sprint Pass ($9)'}</option>
                  <option value="Pro Annual">{'专业商用年卡（¥1,280 / $199/年）' if zh else 'Pro Commercial Annual ($199/yr)'}</option>
                  <option value="5-Seat Team Suite">{'5 席企业团队版（¥2,980 / $499/年）' if zh else '5-Seat Team Suite ($499/yr)'}</option>
                  <option value="Custom Industry Setup">{'行业专属词库 & 团队培训咨询' if zh else 'Custom Industry Keyword Setup & Demo'}</option>
                </select>
              </label>
              <label style="font-size:13px;font-weight:600;color:var(--ink)">{'您的主营出口产品与痛点' if zh else 'Your Export Products & Main Challenge'}
                <textarea name="message" rows="4" required placeholder="{'例如：我们做工业五金/家居/美妆出口，想开发欧洲中小独立品牌，目前缺客户邮箱和CRM跟进…' if zh else 'Tell us what you export, target countries, team size, and whether you run Windows or macOS...'}" style="width:100%;margin-top:5px;padding:10px 12px;border-radius:10px;border:1px solid rgba(11,13,18,0.18);background:#FFFFFF;color:var(--ink)"></textarea>
              </label>
              <button class="btn btn-primary" type="submit">{'立即发送咨询 →' if zh else 'Send Inquiry →'}</button>
              <p id="bnContactMsg" style="font-size:13px;color:var(--accent);font-weight:600;margin:0"></p>
            </form>
            <script>(function(){{try{{var el=document.getElementById('bnAttrField');if(el)el.value=localStorage.getItem('bn_first_touch')||'';var f=document.getElementById('bnContactForm');if(f)f.addEventListener('submit',async function(e){{e.preventDefault();var msg=document.getElementById('bnContactMsg');var fd=new FormData(f);var obj={{}};fd.forEach(function(v,k){{obj[k]=v;}});msg.textContent='{'正在提交…' if zh else 'Sending…'}';var fallbackWa='https://wa.me/{esc(brand['whatsappNumber'])}?text='+encodeURIComponent('[BuyerNova Inquiry] '+(obj.name||'')+' | '+(obj.email||'')+' | '+(obj.plan||'')+' | '+(obj.message||''));try{{var r=await fetch(f.action,{{method:'POST',body:JSON.stringify(obj),headers:{{'Content-Type':'application/json','Accept':'application/json'}}}});var j=await r.json().catch(function(){{return {{}};}});if(r.ok&&j.ok){{msg.innerHTML='{'✓ 已收到您的工单（编号 ' if zh else '✓ Ticket received (ID '}'+ (j.id||'OK') + '{'）！顾问将尽快联系您，也可点击 ' if zh else ')! For instant response, click '}<a href="'+(j.wa_url||fallbackWa)+'" target="_blank" rel="noopener" style="color:#34d399;text-decoration:underline">WhatsApp {'秒速直连 ↗' if zh else 'Fast-Track ↗'}</a>';f.reset();}}else{{msg.innerHTML='{'请点击通过 ' if zh else 'Click here via '}<a href="'+fallbackWa+'" target="_blank" rel="noopener" style="color:#34d399;text-decoration:underline">WhatsApp {'一键直达顾问 ↗' if zh else 'Direct Support ↗'}</a>{' 或添加官方微信：' + esc(brand['wechatId']) if zh else ' or WeChat: ' + esc(brand['wechatId'])}';}}}}catch(err){{msg.innerHTML='{'请点击通过 ' if zh else 'Click here via '}<a href="'+fallbackWa+'" target="_blank" rel="noopener" style="color:#34d399;text-decoration:underline">WhatsApp {'一键直达顾问 ↗' if zh else 'Direct Support ↗'}</a>{' 或添加官方微信：' + esc(brand['wechatId']) if zh else ' or WeChat: ' + esc(brand['wechatId'])}';}}}});}}catch(e){{}}}})();</script>
          </div>
          <div class="card">
            <h2>{'最快人工直连通道 & 免费试搜' if zh else 'Direct Channels & Free Sandbox'}</h2>
            <ul class="check-list" style="margin:12px 0 16px">
              <li><strong>{'官方邮箱' if zh else 'Support Email'}</strong>: <a href="mailto:{esc(brand['supportEmail'])}">{esc(brand['supportEmail'])}</a></li>
              <li><strong>{'官方微信' if zh else 'WeChat'}</strong>: <code>{esc(brand['wechatId'])}</code></li>
              <li><strong>WhatsApp</strong>: <a href="https://wa.me/{esc(brand['whatsappNumber'])}" target="_blank" rel="noopener">{esc(brand['whatsappDisplay'])}</a></li>
              <li><strong>GitHub Issues</strong>: <a href="{esc(brand['buyerRadarRepoUrl'])}/issues" target="_blank" rel="noopener">{'提交技术支持工单 ↗' if zh else 'Technical Support & Feedback ↗'}</a></li>
              <li><strong>GitHub Releases</strong>: <a href="{esc(brand['buyerRadarRepoUrl'])}" target="_blank" rel="noopener">Alexanderhe1212/buyer-radar-releases ↗</a></li>
            </ul>
            <p style="font-size:13px;color:var(--muted)">{'建议先下载安装包直接免码试搜 3 次（Windows 10/11 & macOS 12+），亲眼看到研究效果后再预约或购买。' if zh else 'Tip: Download the installer first and run 3 free live sandbox searches on your own export keywords before booking a team demo.'}</p>
            <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:12px">
              <a class="btn btn-secondary btn-sm" href="{pfx}/products/buyer-radar">{'下载免码试搜 3 次 →' if zh else 'Download (3 Free Searches) →'}</a>
              <a class="btn btn-secondary btn-sm" href="{pfx}/activate">{'在线购买 & 激活 →' if zh else 'Buy & Activate →'}</a>
            </div>
          </div>
        </div>

        <div class="card" style="margin-top:28px;overflow-x:auto">
          <h2 style="margin-top:0">{'售后响应时效（SLA）与渠道分流表' if zh else 'Support SLA & Channel Routing'}</h2>
          <p style="color:var(--muted);margin-bottom:14px">{'为了帮您最快解决选型、授权激活、企业邮 SMTP 绑定与团队部署问题，请按场景选择对应直连通道：' if zh else 'Choose the fastest channel below for licensing, 5-seat export team onboarding, SMTP/IMAP mailbox setup, or desktop troubleshooting:'}</p>
          <table class="cmp-table" style="width:100%;border-collapse:collapse;font-size:14px">
            <thead>
              <tr>
                <th>{'联系渠道' if zh else 'Channel'}</th>
                <th>{'最适用场景' if zh else 'Best For'}</th>
                <th>{'响应时效 (SLA)' if zh else 'Response SLA'}</th>
                <th>{'服务时段' if zh else 'Hours (UTC+8)'}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>WhatsApp ({esc(brand['whatsappDisplay'])})</strong></td>
                <td>{'海外买家咨询、Creem 订单查询、5 席团队演示与远程激活协助' if zh else 'Global sales inquiries, Creem order lookup, 5-seat team demos, and live activation help'}</td>
                <td>{'工作时段 15–60 分钟' if zh else '15–60 min during business hours'}</td>
                <td>09:00–21:00 (Mon–Sat)</td>
              </tr>
              <tr>
                <td><strong>{'微信' if zh else 'WeChat'} (<code>{esc(brand['wechatId'])}</code>)</strong></td>
                <td>{'国内工厂/外贸公司选型演示、微信/支付宝对公采购与企业邮远程排障' if zh else 'China export factory demos, WeChat Pay / Alipay invoicing, and live mailbox setup help'}</td>
                <td>{'工作时段 15–60 分钟' if zh else '15–60 min during business hours'}</td>
                <td>09:00–21:00 (Mon–Sat)</td>
              </tr>
              <tr>
                <td><strong>{'官方邮箱' if zh else 'Email'} (<a href="mailto:{esc(brand['supportEmail'])}">{esc(brand['supportEmail'])}</a>)</strong></td>
                <td>{'发送脱敏诊断 JSON、7 天退款申请、开票资料及正式采购合同' if zh else 'Redacted diagnostic JSON logs, 7-day refund requests, formal invoices, and team procurement'}</td>
                <td>{'1 个工作日内（通常 4 小时内）' if zh else 'Within 1 business day (typically under 4h)'}</td>
                <td>{'全年受理' if zh else 'Mon–Sat'}</td>
              </tr>
              <tr>
                <td><strong>GitHub Issues</strong></td>
                <td>{'桌面端功能建议、安装包 SHA-256 核验与开源插件问题反馈' if zh else 'Desktop feature requests, installer SHA-256 verification, and open-source extension feedback'}</td>
                <td>{'1–2 个工作日' if zh else '1–2 business days'}</td>
                <td>{'公开追踪' if zh else 'Public issue tracker'}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="card" style="margin-top:24px">
          <h2 style="margin-top:0">{'联系与演示常见问题（FAQ）' if zh else 'Contact & Onboarding FAQ'}</h2>
          <h3>{'1. 预约 5 席企业团队版演示前需要准备什么？' if zh else '1. What should we prepare before a 5-seat export team demo?'}</h3>
          <p>{'建议先告知您的主营出口品类、目标国家/语种以及团队业务员人数。我们会在演示中直接用您的真实产品关键词跑一轮本地买家研究，并展示每个席位如何隔离本地 SQLite 客户库与发件邮箱。' if zh else 'Share your export product category, target countries or languages, and number of sales reps. During the walkthrough, we run a live buyer search on your actual product keywords and show how each rep keeps an isolated local SQLite CRM and sending mailbox.'}</p>
          <h3>{'2. 如何在不泄露邮箱密码的情况下提交技术排查日志？' if zh else '2. How do I send troubleshooting logs without exposing my mailbox password?'}</h3>
          <p>{'请在 BuyerNova 本机端导出脱敏诊断 JSON，软件会自动剔除 SMTP/IMAP 授权码与客户私密记录，再将该 JSON 附件发送至 ' + esc(brand['supportEmail']) + '。您也可以先阅读 <a href="/zh/docs/quickstart-installation-and-machine-code-activation">安装激活与 7 大邮箱绑定教程</a> 排查常见授权码设置。' if zh else 'Export the redacted diagnostics JSON directly from BuyerNova Desktop, which strips all SMTP/IMAP credentials and private customer records, then email it to ' + esc(brand['supportEmail']) + '. For common App Password errors, check our <a href="/docs/quickstart-installation-and-machine-code-activation">Installation &amp; 7-Mailbox Setup Guide</a> first.'}</p>
          <h3>{'3. 支持哪些付款方式与发票类型？' if zh else '3. Which payment methods and billing documents are supported?'}</h3>
          <p>{'海外卡/PayPal 结账由记录商户 Creem 处理并自动开具电子收据，付款后 3 秒生成 BNO 短激活口令；国内企业与外贸 SOHO 也支持微信/支付宝付款与人工签发。详见 <a href="/zh/pricing">价格方案</a> 与 <a href="/zh/refund">7 天退款政策</a>。' if zh else 'International card and PayPal orders are processed by Creem as Merchant of Record with automatic billing receipts and instant BNO pass delivery within seconds. Domestic buyers can also arrange WeChat Pay or Alipay fulfillment. See our <a href="/pricing">Pricing</a> and <a href="/refund">7-Day Refund Policy</a>.'}</p>
        </div>
      </div>
    </section>"""

        write_page(
            "/contact",
            zh,
            f"{'联系我们 · 预约演示与企业团队版咨询' if zh else 'Contact & Team Demo Request'} | {bname}",
            (
                "联系 BuyerNova 获取 5 席企业团队版演示、行业专属小语种词库配置及安装技术支持。"
                if zh
                else "Contact BuyerNova for 5-seat team demos, custom B2B keyword setup, and macOS/Windows support."
            ),
            contact_body,
            [software_schema],
            active_nav="contact",
        )

        # 9. INDIVIDUAL DOC ARTICLES: /docs/<slug>
        for a in articles:
            art_url = f"{site_url}{pfx}/docs/{a['slug']}"
            art_schema = [
                {
                    "@type": "Article" if a["slug"] == "b2b-cold-email-real-world-deliverability-reply-benchmark-2026" else "TechArticle",
                    "headline": a["titleZh"] if zh else a["titleEn"],
                    "description": a["summaryZh"] if zh else a["summaryEn"],
                    "datePublished": f"{a['datePublished']}T00:00:00+08:00",
                    "dateModified": f"{a['dateModified']}T00:00:00+08:00",
                    "author": {"@type": "Person", "name": brand["founderName"], "url": f"{site_url}{pfx}/about"},
                    "publisher": {"@id": f"{site_url}/#organization"},
                    "image": f"{site_url}/assets/og-card.svg",
                    "mainEntityOfPage": art_url,
                },
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}".rstrip("/") or site_url},
                        {"@type": "ListItem", "position": 2, "name": "实战教程" if zh else "Playbooks", "item": f"{site_url}{pfx}/docs"},
                        {"@type": "ListItem", "position": 3, "name": a["seoTitleZh"] if zh else a["seoTitleEn"], "item": art_url},
                    ],
                },
            ]
            if a["slug"] == "b2b-cold-email-real-world-deliverability-reply-benchmark-2026":
                art_schema.append(
                    {
                        "@type": "Dataset",
                        "name": (
                            "2026 B2B 外贸开发信匿名汇总送达与回复基准数据集（1,263 家海外买家域名）"
                            if zh
                            else "2026 Anonymized B2B Export Cold Email Deliverability & Reply Benchmark Dataset (1,263 Buyer Domains)"
                        ),
                        "description": a["summaryZh"] if zh else a["summaryEn"],
                        "url": art_url,
                        "creator": {"@id": f"{site_url}/#organization"},
                        "temporalCoverage": "2026-11-30/2026-12-13",
                        "measurementTechnique": "Read-only SQLite aggregate COUNT and GROUP BY queries over anonymized B2B manufacturing export outreach logs.",
                        "variableMeasured": [
                            "Hard bounce rate by local DNS MX and SMTP verification tier",
                            "Inbound reply classification (human commercial intent, out-of-office auto-reply, opt-out, helpdesk bot)",
                            "SMTP 5xx enhanced status code distribution (RFC 3463)",
                            "Top-level domain geographic response patterns",
                        ],
                        "isAccessibleForFree": True,
                        "license": "https://creativecommons.org/licenses/by/4.0/",
                    }
                )
                art_schema.append(
                    {
                        "@type": "FAQPage",
                        "mainEntity": [
                            {
                                "@type": "Question",
                                "name": "2026 年外贸 B2B 开发信的硬退信率控制在多少才安全？" if zh else "What is a healthy hard bounce rate for B2B cold email in 2026?",
                                "acceptedAnswer": {
                                    "@type": "Answer",
                                    "text": (
                                        "经核验后的发信硬退信率应控制在 2% 以内，并设置 5% 硬退信自动熔断暂停。在本次 1,263 家实测中，未核验发信的硬退信率高达 6.20%，而启用本地 MX 与 SMTP 核验后降至 1.02%（SMTP 有效确认组为 0.00%）。"
                                        if zh
                                        else "Keep hard bounces below 2% on verified sends and enforce an automatic pause at 5%. In our 1,263-domain dataset, unverified sends bounced at 6.20%, while local MX and SMTP verification reduced the combined post-gate hard bounce rate to 1.02% (and 0.00% on SMTP-confirmed valid addresses)."
                                    ),
                                },
                            },
                            {
                                "@type": "Question",
                                "name": "为什么消息级意向回复率（1.58%）高于独立账号意向率（0.71%）？" if zh else "Why is there a gap between message-level reply rate (1.58%) and unique account reply rate (0.71%)?",
                                "acceptedAnswer": {
                                    "@type": "Answer",
                                    "text": (
                                        "高意向外贸买家在同一商机中通常会往返多封邮件沟通规格与报价。同时披露消息级（20/1,263 = 1.58%）与独立账号级（9/1,263 = 0.71%）可以避免虚高指标误导判断。"
                                        if zh
                                        else "Engaged B2B buyers frequently send multiple replies in the same negotiation thread. Reporting both metrics prevents inflated benchmarks: 9 distinct commercial accounts generated 20 human-intent messages across 1,263 initial contacts within 14 days."
                                    ),
                                },
                            },
                            {
                                "@type": "Question",
                                "name": "外贸开发信收到的回信里，自动回复和噪声占多大比例？" if zh else "How much of B2B cold email reply volume is actually automated noise?",
                                "acceptedAnswer": {
                                    "@type": "Answer",
                                    "text": (
                                        "在 36 条入站回信中，25.0% 为非真人自动消息（7 条 OOO 休假自动回复 + 2 条工单机器人），19.4%（7 条）为明确退订或礼貌婉拒，55.6%（20 条）为真实商业意向。"
                                        if zh
                                        else "Exactly 25.0% of the 36 inbound replies in this dataset were non-human (7 out-of-office auto-replies and 2 automated helpdesk bots), while 19.4% (7 messages) were explicit opt-outs or polite declines and 55.6% (20 messages) were genuine commercial inquiries."
                                    ),
                                },
                            },
                            {
                                "@type": "Question",
                                "name": "外贸团队如何在自己电脑上复现这套送达率保护流程？" if zh else "How can an export team reproduce these deliverability guardrails locally?",
                                "acceptedAnswer": {
                                    "@type": "Answer",
                                    "text": (
                                        "先用免费域名邮箱健康体检工具核验 SPF/DKIM/DMARC，再用开发信垃圾词检测器检查正文，最后在 BuyerNova 桌面端开启本地 MX/SMTP 核验与 30 封/天（每周 +10）保守阶梯养号。"
                                        if zh
                                        else "Validate SPF, DKIM, and DMARC with our Free Domain Health Checker, audit copy with the Cold Email Deliverability Checker, and run local MX/SMTP verification with conservative 30/day (+10/week) pacing inside BuyerNova Desktop."
                                    ),
                                },
                            },
                        ],
                    }
                )

            same_cat = [x for x in articles if x["slug"] != a["slug"] and x["categoryEn"] == a["categoryEn"]]
            others = [x for x in articles if x["slug"] != a["slug"] and x not in same_cat]
            others.sort(key=lambda x: x["dateModified"], reverse=True)
            related = (same_cat + others)[:3]
            related_html = "".join(
                f'<li><a href="{pfx}/docs/{esc(x["slug"])}">{esc(x["titleZh"] if zh else x["titleEn"])}</a></li>'
                for x in related
            )
            share_takeaway = (
                f"{a['titleZh']} - {a['summaryZh']} ({art_url})"
                if zh
                else f"{a['titleEn']} - {a['summaryEn']} ({art_url})"
            )
            art_body = f"""
    <article class="section">
      <div class="container prose">
        <p style="font-size:13px;color:var(--muted)"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/docs">{'实战教程' if zh else 'Docs'}</a> / {esc(a['categoryZh'] if zh else a['categoryEn'])} · Updated {esc(a['dateModified'])}</p>
        <h1>{esc(a['titleZh'] if zh else a['titleEn'])}</h1>
        <div class="quick-answer">
          <strong>{'核心结论速览 (Quick Answer)' if zh else 'Quick Answer'}</strong>
          <p style="margin:0">{esc(a['quickAnswerZh'] if zh else a['quickAnswerEn'])}</p>
        </div>
        {a['bodyHtmlZh'] if zh else a['bodyHtmlEn']}
        <nav class="card related-docs" style="margin-top:32px" aria-label="{'相关文章' if zh else 'Related playbooks'}">
          <h2 style="font-size:18px;margin:0 0 10px">{'相关文章' if zh else 'Related Playbooks'}</h2>
          <ul class="check-list" style="margin:0">{related_html}</ul>
        </nav>
        <div class="card" style="margin-top:20px;background:rgba(15,23,42,0.45);border-color:rgba(148,163,184,0.25)">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap">
            <strong style="font-size:14px;color:var(--accent)">{'💬 一句话转发给团队 / 老板' if zh else '💬 1-Sentence Takeaway: Share with Your Team'}</strong>
            <button type="button" class="btn btn-secondary btn-sm" onclick="navigator.clipboard.writeText(this.dataset.copy).then(()=>{{var b=this;b.textContent=b.dataset.done;setTimeout(()=>b.textContent=b.dataset.lbl,2000)}})" data-copy="{esc(share_takeaway)}" data-lbl="{'📋 复制发给同事' if zh else '📋 Copy 1-Line Summary'}" data-done="{'✅ 已复制' if zh else '✅ Copied'}">{'📋 复制发给同事' if zh else '📋 Copy 1-Line Summary'}</button>
          </div>
          <p style="margin:10px 0 0;font-size:14px;color:var(--muted)">{esc(a['summaryZh'] if zh else a['summaryEn'])}</p>
        </div>
        <div class="card" style="margin-top:24px;border:1.5px solid var(--accent);background:linear-gradient(135deg,rgba(14,165,233,0.10),rgba(15,23,42,0.75))">
          <span class="card-badge">{'⚡ 本机免费验证 · 零风险' if zh else '⚡ LOCAL-FIRST B2B BUYER RESEARCH & EXPORT CRM'}</span>
          <h2 style="margin-top:8px">{'立即在您的电脑上免费试搜 3 次验证效果' if zh else 'Try BuyerNova Free on Your Mac or PC (3 Sandbox Searches)'}</h2>
          <p>{'免费下载 BuyerNova 桌面端免码试搜 3 次，或直接通过 Visa / MasterCard / PayPal / 微信 / 支付宝即时开通（支持 7 天退款政策，24h 体验卡 48h 内升年卡全额抵扣）。' if zh else 'Download BuyerNova free for Windows or macOS (3 no-key sandbox searches), or activate instantly via Visa, MasterCard, or PayPal with our 7-day refund policy and 100% local-first privacy.'}</p>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px">
            <a class="btn btn-primary btn-sm" href="{pfx}/products/buyer-radar">⬇️ {'免费下载 BuyerNova →' if zh else 'Free Download BuyerNova →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/pricing">💳 {'查看价格与即时开通 →' if zh else 'View Pricing & Instant Activation →'}</a>
          </div>
          <div style="font-size:12px;color:var(--muted)">{'🔒 100% 本地 SQLite 隐私 · 每日 30 封起步（每周 +10）保守阶梯养号 · 刷卡 / PayPal 即时发码' if zh else '🔒 100% Local-First Privacy · Conservative 30/day (+10/week) Outreach · Instant Visa/MasterCard/PayPal Checkout'}</div>
        </div>
      </div>
    </article>"""

            raw_seo_t = (a["seoTitleZh"] if zh else a["seoTitleEn"]).strip()
            seo_t = raw_seo_t if bname.lower() in raw_seo_t.lower() else f"{raw_seo_t} | {bname}"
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

        # 9b. LEGAL & TRUST PAGES: /privacy & /terms
        privacy_body = f"""
    <section class="section">
      <div class="container prose">
        <div class="eyebrow">{'最后更新：' + LASTMOD_TOKEN + ' · buyernova.com · 桌面端软件 · Chrome/Edge 扩展' if zh else 'Last updated: ' + LASTMOD_TOKEN + ' · buyernova.com · Desktop App · Chrome & Edge Extension'}</div>
        <h1>{'隐私政策与本地数据私有承诺' if zh else 'Privacy Policy & Local-First Data Commitment'}</h1>
        <p>{'BuyerNova 桌面端采用本地 SQLite 架构，开源插件 SEO & GEO Auditor 采用 100% 浏览器本地运行架构。您的客户名单、邮箱 SMTP 密码、报价单、开发信正文、WhatsApp 聊天记录与网页体检内容全部留在您自己的设备上，绝不上传至 BuyerNova 服务器，我们也绝不出售任何个人或企业数据。' if zh else 'BuyerNova Desktop runs on a local-first SQLite architecture, and our open-source SEO & GEO Auditor Chrome and Edge Extension executes 100% locally in your browser. Your buyer lists, SMTP credentials, quotes, email drafts, WhatsApp history, and audited page HTML stay strictly on your own device and are never uploaded to or sold by BuyerNova.'}</p>

        <h2>{'1. 引言与数据控制者' if zh else '1. Introduction & Data Controller'}</h2>
        <p>{'buyernova.com 网站、BuyerNova 桌面软件及配套免费工具（含开源 SEO & GEO Auditor Chrome 扩展与命令行工具）由独立软件开发者 Hugo He（中国江苏常州）运营。本隐私政策说明我们如何收集、使用、存储和保护您在使用本网站、软件及免费工具时的信息。' if zh else 'buyernova.com, BuyerNova Desktop Software, and our free companion tools (including the open-source SEO & GEO Auditor Chrome Extension and CLI) are operated by Hugo He, an independent software developer based in Changzhou, Jiangsu, China. This Privacy Policy explains how we collect, use, store, and protect your information.'}</p>

        <h2>{'2. 我们收集的信息' if zh else '2. Information We Collect'}</h2>
        <ul>
          <li><strong>{'授权激活与联系表单' if zh else 'Licensing & Contact Forms'}：</strong>{'仅在您主动购买授权、申请换机或提交技术支持咨询时，我们收集您填写的姓名、电子邮箱、公司名称、订单编号与本机机器码（BRM），用于签发 ECDSA 授权码和提供售后支持。' if zh else 'Only when you purchase a license, request a machine transfer, or contact support do we collect the name, email address, company name, order reference, and hardware machine code (BRM) you voluntarily submit.'}</li>
          <li><strong>{'支付信息（由 Creem 独立处理）' if zh else 'Payment Data (Processed by Creem)'}：</strong>{'海外在线刷卡与 PayPal 结账由记录商户（Merchant of Record）Creem 处理，我们仅接收订单状态、联系邮箱与机器码，绝不接触或保存您的银行卡号。' if zh else 'Online card and PayPal payments are processed by Creem as Merchant of Record. We receive only order confirmation, contact email, and machine code, never your payment card details.'}</li>
          <li><strong>{'基础技术访问数据' if zh else 'Technical & Analytics Data'}：</strong>{'当您访问 buyernova.com 时，Cloudflare 基础设施与 Google Analytics 4（GA4）可能记录匿名聚合的页面访问、来源渠道、浏览器类型与按钮点击数据，用于改进文档和工具体验。' if zh else 'When you browse buyernova.com, Cloudflare infrastructure and Google Analytics 4 (GA4) may process aggregated technical data such as pages visited, referral source, browser type, and button interactions to improve site quality.'}</li>
        </ul>

        <h2>{'3. 桌面软件与 Chrome 扩展本地运行原则' if zh else '3. Desktop App & Chrome Extension Local Execution'}</h2>
        <ul>
          <li><strong>{'BuyerNova 桌面端（macOS / Windows）' if zh else 'BuyerNova Desktop (macOS / Windows)'}：</strong>{'所有客户档案、发信记录与跟进状态均保存在您本机硬盘的 SQLite 文件中；邮箱授权码通过 macOS Keychain 或 Windows DPAPI 硬件加密；邮件经由您自己的企业邮箱 SMTP 直发。卸载软件或删除本地数据库即彻底清除。' if zh else 'All buyer dossiers, email logs, and CRM records reside solely in a local SQLite database on your Mac or Windows machine. Mailbox credentials are encrypted via macOS Keychain or Windows DPAPI, and emails send directly through your own company SMTP server.'}</li>
          <li><strong>{'SEO & GEO Auditor Chrome 扩展与在线免费工具' if zh else 'SEO & GEO Auditor Chrome Extension & Free Web Tools'}：</strong>{'扩展程序仅在您主动点击图标时于浏览器本地执行只读静态 HTML 检测、生成代码补丁与导出 PNG/Markdown，不监听后台标签页、不收集浏览历史、不向任何外部服务器上传网页内容或用户数据。在线开发信检测与 SPF/DMARC 生成器同样 100% 纯前端本地运行。' if zh else 'Our Chrome Extension executes on-demand, read-only HTML checks, fix generation, and PNG/Markdown exports strictly inside your local browser when you click the icon. It does not monitor background tabs, collect browsing history, or transmit page payloads to remote servers. Our web copy checker and DNS record generator also run 100% client-side.'}</li>
        </ul>

        <h2>{'4. 我们如何使用信息' if zh else '4. How We Use Your Information'}</h2>
        <ul>
          <li>{'签发、核验与维护您的 BuyerNova 软件授权（含免费换机与 48 小时体验卡抵扣）；' if zh else 'Issue, verify, and support your BuyerNova software licenses, including machine transfers and 24-hour pass credits;'}</li>
          <li>{'回复产品咨询、技术支持请求及发送版本安全更新通知；' if zh else 'Respond to product inquiries, technical support requests, and security/release notices;'}</li>
          <li>{'衡量文档、免费工具和下载页面的访问效果，持续优化产品体验；' if zh else 'Measure documentation and free-tool usefulness to improve user experience;'}</li>
          <li>{'防范滥用、欺诈订单、垃圾表单与安全威胁。' if zh else 'Prevent abuse, fraudulent orders, spam submissions, and security threats.'}</li>
        </ul>

        <h2>{'5. 处理数据的法律依据（GDPR 等适用法规）' if zh else '5. Legal Basis for Processing'}</h2>
        <p>{'我们依据以下合法基础处理信息：履行与您之间的 B2B 软件授权或商务沟通合同（发码、客服与退款）；您的明确同意（分析型 Cookie 与主动提交的咨询表单）；以及我们的正当合法权益（防止滥用、保障站点安全与改进软件质量）。' if zh else 'We process personal data based on: performance of a B2B software license or support request with you; your consent where required (analytics cookies and voluntary contact submissions); and our legitimate interests in website security, fraud prevention, and product improvement.'}</p>

        <h2>{'6. Cookie 与追踪技术' if zh else '6. Cookies & Tracking Technologies'}</h2>
        <p>{'buyernova.com 不使用广告联盟追踪或跨站再营销像素。必要的技术 Cookie 用于保障表单与结账跳转安全；Google Analytics 4 仅用于匿名聚合流量统计。您随时可通过浏览器设置清除或屏蔽 Cookie，不会影响阅读文档、使用免费工具或下载软件。' if zh else 'buyernova.com does not run ad-network tracking or cross-site retargeting pixels. Essential technical cookies support form and checkout integrity, and Google Analytics 4 measures aggregated site usage only. You may clear or block cookies in your browser settings at any time without affecting docs, free tools, or downloads.'}</p>

        <h2>{'7. 信息共享与第三方服务商' if zh else '7. Sharing & Third-Party Service Providers'}</h2>
        <p>{'我们绝不出售、出租或交易您的个人信息。仅在提供服务所必需的最小范围内，与以下受信任服务商协作：Cloudflare（静态托管与防攻击）、Creem（海外支付与税务记录商户）、企业邮件服务商（用于回复您的客服邮件），或在法律法规强制要求时配合披露。' if zh else 'We never sell, rent, or trade your personal information. Data is shared only on a strict need-to-know basis with essential infrastructure providers: Cloudflare (hosting and security), Creem (payment processing and tax compliance as Merchant of Record), and our business email provider for support replies, or when required by law.'}</p>

        <h2>{'8. 数据保留与安全措施' if zh else '8. Data Retention & Data Security'}</h2>
        <p>{'订单与授权记录根据商业售后与税务合规要求保留合理期限（通常在授权期满或交易完成后 3 至 7 年，或按适用法律要求）。我们采取全站 HTTPS 加密、ECDSA 离线签名发码、最小权限访问控制与表单限流等措施保护数据安全；但任何互联网传输均无法保证绝对零风险。' if zh else 'License and B2B transaction records are retained for a reasonable period required for license support and tax compliance (typically 3 to 7 years after transaction completion, or as required by law). We protect data with full-site HTTPS encryption, offline ECDSA license signing, least-privilege access controls, and form rate limiting, though no internet transmission can be guaranteed 100% secure.'}</p>

        <h2>{'9. 您的隐私权利与跨境传输' if zh else '9. Your Privacy Rights & International Transfers'}</h2>
        <p>{'根据 GDPR 及其他适用数据保护法律，您有权请求访问、更正或删除我们持有的您的个人数据，限制或反对特定处理，撤回分析同意，或向当地监管机构投诉。作为位于中国的独立软件开发者，您的咨询与授权数据可能在中国处理，或经由 Cloudflare、Creem 与邮件服务商在国际基础设施间传输，我们将采取合理合规保护措施。' if zh else 'Under GDPR and applicable privacy laws, you may have the right to access, correct, or delete your personal data, restrict or object to certain processing, withdraw consent, or lodge a complaint with a supervisory authority. As an independent developer based in China, support and licensing records may be processed in China and transferred internationally via Cloudflare, Creem, and email providers with appropriate safeguards.'}</p>

        <h2>{'10. 联系我们' if zh else '10. Contact Us'}</h2>
        <p>{'如对本隐私政策或您的数据权利有任何疑问，请发邮件至 ' if zh else 'If you have questions about this Privacy Policy or wish to exercise your privacy rights, please email '}<a href="mailto:{esc(brand['supportEmail'])}">{esc(brand['supportEmail'])}</a>{' 或通过 <a href="/zh/contact">联系我们页面</a> 提交请求，我们通常在 1 个工作日内回复。' if zh else ' or reach us via our <a href="/contact">Contact page</a>. We normally respond within 1 business day.'}</p>
      </div>
    </section>"""
        write_page(
            "/privacy",
            zh,
            f"{'隐私政策与本地数据承诺' if zh else 'Privacy Policy & Local-First Data Commitment'} | {bname}",
            "BuyerNova 桌面端本地 SQLite 数据架构说明与网站隐私政策：客户档案、邮箱密码与报价记录保存在您的电脑上。" if zh else "BuyerNova privacy policy and local-first SQLite data commitment: buyer records, SMTP credentials, and quotes stay on your device.",
            privacy_body,
            [],
        )

        terms_body = f"""
    <section class="section">
      <div class="container prose">
        <div class="eyebrow">{'最后更新：' + LASTMOD_TOKEN + ' · 一次性付款 · 无自动续费' if zh else 'Last updated: ' + LASTMOD_TOKEN + ' · One-Time Payment · Zero Auto-Renewal'}</div>
        <h1>{'服务条款：授权、付款、换机与退款' if zh else 'Terms of Service: Licensing, Payment, Transfers & Refunds'}</h1>
        <p>{'本条款适用于 buyernova.com 与 BuyerNova 本地优先 B2B 买家研究与外贸 CRM 桌面软件的授权使用。所有方案均为一次性付款、无自动续费，海外刷卡与 PayPal 订单由记录商户 Creem 处理；软件仅限合法 B2B 商业调研与合规企业联络使用。' if zh else 'These terms govern your use of buyernova.com and BuyerNova Local-First B2B Buyer Research and Export CRM desktop software. All plans are one-time payments with zero auto-renewal, processed by Creem as Merchant of Record for global orders, and are strictly for legitimate B2B buyer research and compliant business correspondence.'}</p>
        <h2>{'1. 我们是谁' if zh else '1. Who we are'}</h2>
        <p>{'BuyerNova 桌面软件和 buyernova.com 由个人软件开发者 Hugo He（中国江苏常州）开发和运营。联系邮箱：' if zh else 'BuyerNova desktop software and buyernova.com are developed and operated by Hugo He, an individual software developer based in Changzhou, Jiangsu, China. Contact: '}<a href="mailto:{esc(brand['supportEmail'])}">{esc(brand['supportEmail'])}</a>{'。我们在 1 个工作日内回复。' if zh else '. We reply within 1 business day.'}</p>
        <h2>{'2. 软件是什么' if zh else '2. What the software is'}</h2>
        <p>{'BuyerNova 是运行在您自己 Mac 或 Windows 电脑上的外贸 B2B 买家研究与客户关系管理（CRM）软件：研究企业公开官网、管理客户档案、邮件与 WhatsApp 跟进记录，以及生成报价单和形式发票。BuyerNova 不出售、不提供任何联系人名单或数据库；邮件通过您自己的企业邮箱发送。' if zh else 'BuyerNova is B2B buyer-research and CRM software that runs on your own Mac or Windows computer. It helps you research companies’ public websites, keep buyer records, email and WhatsApp follow-ups, and create quotations and proforma invoices. BuyerNova does not sell or supply contact lists or databases; emails are sent from your own company mailbox.'}</p>
        <h2>{'3. 授权' if zh else '3. License'}</h2>
        <p>{'购买后您获得在指定电脑（按机器码 BRM 绑定）上使用软件的非独占、不可转让授权，期限为所购方案的时长：24 小时体验卡、30 天卡、年卡或 5 台电脑的团队年卡。年卡每年含 2 次免费换机，团队版每年 5 次。' if zh else 'A purchase gives you a non-exclusive, non-transferable license to use the software on the computer(s) bound to your machine code (BRM) for the length of the plan you bought: 24-hour pass, 30-day pass, annual, or 5-machine team annual. Annual plans include 2 free machine transfers per year (team plan: 5).'}</p>
        <h2>{'4. 付款' if zh else '4. Payment'}</h2>
        <p>{'所有方案均为一次性付款，不会自动续费。在线刷卡 / PayPal 订单由我们的在线经销商 Creem 处理，Creem 是该订单的记录商户（Merchant of Record），负责收款与相关税费；微信 / 支付宝扫码付款由我们人工签发注册码。价格以价格页显示为准。24 小时体验卡在 48 小时内升级年卡时，联系客服即可全额抵扣。' if zh else 'All plans are one-time payments and never renew automatically. Online card / PayPal orders are processed by our online reseller Creem, which acts as Merchant of Record and handles payment and applicable taxes. WeChat Pay / Alipay orders are fulfilled by us manually. Prices are as shown on the pricing page. If you upgrade a 24-hour pass to an annual plan within 48 hours, contact support and the pass price is credited in full.'}</p>
        <h2>{'5. 退款' if zh else '5. Refunds'}</h2>
        <p>{'见' if zh else 'See our '}<a href="{'/zh/refund' if zh else '/refund'}">{'退款政策' if zh else 'Refund Policy'}</a>{'。' if zh else '.'}</p>
        <h2>{'6. 可接受使用' if zh else '6. Acceptable use'}</h2>
        <p>{'软件仅限合法的 B2B 商业调研与企业联络使用。使用者需自行遵守所在国家和收件人所在国家的法规（如欧盟/英国 GDPR 与 PECR、美国 CAN-SPAM、加拿大 CASL），并：' if zh else 'BuyerNova is for legitimate B2B buyer research and business correspondence only. You are responsible for complying with the laws of your country and your recipients’ countries (for example EU/UK GDPR and PECR, US CAN-SPAM, Canada CASL), and you agree to:'}</p>
        <ul>
          <li>{'只联系与您业务相关的企业公开商务地址，不向个人私人邮箱发送营销邮件；' if zh else 'contact only published business addresses of companies relevant to your products, not private personal addresses;'}</li>
          <li>{'每封邮件写明您的真实公司身份，并提供退订方式，收到退订立即停止联系；' if zh else 'identify your real company in every email, include a way to opt out, and stop contacting anyone who opts out;'}</li>
          <li>{'不出售、出租或公开通过软件整理的联系人数据；' if zh else 'not sell, rent or publish contact data organised with the software;'}</li>
          <li>{'正确配置企业邮箱的 SPF / DKIM / DMARC，不规避软件内置的发送上限。' if zh else 'configure SPF / DKIM / DMARC for your domain and not bypass the built-in sending limits.'}</li>
        </ul>
        <p>{'违反以上条款发送垃圾邮件的授权，我们可以停用且不退款。' if zh else 'We may revoke, without refund, licenses used to send spam in breach of these terms.'}</p>
        <h2>{'7. 免责与责任限制' if zh else '7. Disclaimer and limitation of liability'}</h2>
        <p>{'软件按“现状”提供。我们不保证任何销售结果、回复率或邮件送达率。在法律允许的范围内，我们对任何间接损失不承担责任，总责任以您为该授权实际支付的金额为限。' if zh else 'The software is provided “as is”. We do not promise any sales result, reply rate or email deliverability. To the extent permitted by law, we are not liable for indirect losses, and our total liability is limited to the amount you paid for the license.'}</p>
        <h2>{'8. 条款变更' if zh else '8. Changes'}</h2>
        <p>{'条款更新时我们会修改本页的更新日期；已购授权在其有效期内继续适用购买时的付款与退款条件。' if zh else 'When these terms change we update the date on this page. Licenses already purchased keep the payment and refund conditions that applied at purchase for their term.'}</p>
      </div>
    </section>"""
        write_page(
            "/terms",
            zh,
            f"{'服务条款：软件授权、付款与合规使用' if zh else 'Terms of Service & B2B Software License'} | {bname}",
            "BuyerNova 服务条款：运营者信息、一机一码授权、一次性付款（Creem 为记录商户）、换机、退款与可接受使用规则。" if zh else "BuyerNova terms of service: who operates it, per-machine licensing, one-time payments via Creem as Merchant of Record, transfers, refunds and acceptable use.",
            terms_body,
            [],
        )

    for zh in (False, True):
        pfx = "/zh" if zh else ""
        support = esc(brand.get("supportEmail") or "")
        contact_line = (f'<a href="mailto:{support}">{support}</a>' if support else f'<a href="{pfx}/contact">{"联系我们" if zh else "contact us"}</a>')

        # 9c. Payment success → shows the auto-issued BNO activation pass + app downloads (/activate/success)
        success_body = f"""
    <section class="section">
      <div class="container prose" id="orderSuccess" data-zh="{'1' if zh else '0'}">
        <h1>{'🎉 付款成功，正在生成您的专属激活口令…' if zh else '🎉 Payment received — generating your activation pass…'}</h1>
        <p id="orderStatusText" class="mid-status">{'通常 3–15 秒内自动显示，请稍候（请勿关闭本页）。' if zh else 'Usually ready within 3–15 seconds. Please keep this page open.'}</p>
        <div id="orderCodeBox" style="display:none;margin-top:16px;padding:20px;border:1px solid rgba(13,148,136,0.35);border-radius:14px;background:rgba(13,148,136,0.05)">
          <div id="orderPassWrap">
            <label for="orderPassCode" style="font-weight:700;font-size:14px;display:block;margin-bottom:6px">{'您的专属激活口令（打开软件粘贴即可一键激活，无需填机器码）' if zh else 'Your Instant Activation Pass (paste inside BuyerNova to unlock in 1 click)'}</label>
            <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center">
              <input id="orderPassCode" type="text" readonly style="flex:1;min-width:230px;padding:11px 14px;font:800 18px/1.2 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:0.06em;border:1px solid var(--border);border-radius:9px;background:var(--bg);color:var(--ink)">
              <button type="button" id="btnCopyPassCode" class="btn btn-primary">📋 {'一键复制激活口令' if zh else 'Copy Activation Pass'}</button>
            </div>
          </div>

          <div style="margin-top:18px;padding-top:14px;border-top:1px solid var(--border)">
            <strong style="display:block;font-size:14px;margin-bottom:8px">{'还没安装客户端？点击下方直接下载最新版：' if zh else 'Need the desktop app? Download the latest installer:'}</strong>
            <div style="display:flex;gap:10px;flex-wrap:wrap">
              <a class="btn btn-secondary btn-sm" href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener">⬇ {'下载 Windows 电脑版 (.zip)' if zh else 'Download for Windows (.zip)'}</a>
              <a class="btn btn-secondary btn-sm" href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener">🍎 {'下载 macOS 苹果版 (.dmg)' if zh else 'Download for macOS (.dmg)'}</a>
              <a class="btn btn-primary btn-sm" href="{pfx}/docs/quickstart-installation-and-machine-code-activation" target="_blank" rel="noopener">📖 {'查看《3 分钟激活与 7 大邮箱绑定教程》↗' if zh else 'Read 3-Min Activation &amp; 7-Mailbox Guide ↗'}</a>
            </div>
          </div>

          <ol style="margin-top:16px;margin-bottom:4px;font-size:14px;line-height:1.7">
            <li>{'下载并打开 BuyerNova 软件，在激活框中粘贴上方 <code>BNO-...</code> 激活口令并点击<strong>「立即激活」</strong>；' if zh else 'Open BuyerNova Desktop, paste your <code>BNO-...</code> pass above, and click <strong>Activate</strong>;'}</li>
            <li>{'请妥善保存此激活口令（重装系统或免费换机时仍使用同一口令；5 席团队版可在 5 台电脑上分别输入此口令激活）。' if zh else 'Save this pass in a safe place (use the same pass for reinstalls, free PC transfers, or up to 5 machines on Team plans).'}</li>
          </ol>

          <details id="orderLegacyCodeWrap" style="display:none;margin-top:14px;font-size:12.5px;color:var(--muted)">
            <summary style="cursor:pointer">{'高级：查看已预签名的离线 BRK1 硬件证书（仅旧版或断网电脑需要）▾' if zh else 'Advanced: View pre-signed offline BRK1 certificate (for legacy/offline PCs) ▾'}</summary>
            <textarea id="orderCode" rows="4" readonly style="width:100%;margin-top:8px;font-family:monospace;font-size:12px"></textarea>
            <button type="button" id="btnCopyCode" class="btn btn-secondary btn-sm" style="margin-top:6px">📋 {'复制离线 BRK1 注册码' if zh else 'Copy offline BRK1 code'}</button>
          </details>
        </div>
        <p style="margin-top:18px;color:var(--muted)">{'超过 2 分钟仍未显示？请带上付款邮箱或订单号联系 ' if zh else 'Nothing after 2 minutes? Contact '}{contact_line}{'，我们会立即为您处理。' if zh else ' with your payment email or order ID and we will assist right away.'}</p>
      </div>
    </section>"""
        write_page(
            "/activate/success",
            zh,
            f"{'付款成功 · 获取激活口令与软件下载' if zh else 'Payment Successful · Your Activation Pass'} | {bname}",
            "BuyerNova 在线付款成功页：自动生成 BNO 专属激活口令并提供客户端下载，打开软件粘贴口令即可一键激活。" if zh else "BuyerNova payment success page: copy your instant BNO activation pass, download BuyerNova Desktop, and unlock in 1 click.",
            success_body,
            [],
            indexable=False,
        )

        # 9d. Refund policy (/refund) — required by payment providers
        refund_body = f"""
    <section class="section">
      <div class="container prose">
        <div class="eyebrow">{'最后更新：' + LASTMOD_TOKEN + ' · 7 天退款保障 · 免费试搜 3 次' if zh else 'Last updated: ' + LASTMOD_TOKEN + ' · 7-Day Refund Guarantee · 3 Free Searches'}</div>
        <h1>{'BuyerNova 7 天退款政策与授权换机保障' if zh else 'BuyerNova 7-Day Refund Policy & License Guarantees'}</h1>
        <p>{'BuyerNova 提供清晰透明的 7 天退款保障：购买后 7 天内若因技术故障无法在 Windows 10/11 或 macOS 12+ 正常运行且 48 小时内未能远程解决，或月卡、年卡注册码尚未激活，均可申请全额退款；重复下单将原路退还多付金额。' if zh else 'BuyerNova offers a 7-day full refund if the desktop software cannot run on Windows 10/11 or macOS 12+ due to an unresolved technical fault within 48 hours, or if a monthly or annual license key has not been activated. Duplicate orders are refunded automatically via Creem within 5 to 10 business days.'}</p>
        <h2>{'1. 先免费试用' if zh else '1. Try before you buy'}</h2>
        <p>{'每台电脑可免费试搜 3 次。购买前请先确认软件能在您的电脑上正常运行。' if zh else 'Every computer gets 3 free searches so you can confirm BuyerNova runs on your machine before paying.'}</p>
        <h2>{'2. 可以退款的情况' if zh else '2. When we refund'}</h2>
        <ul>
          <li>{'购买后 7 天内，软件因技术故障无法在 Windows 10/11 或 macOS 12 及以上正常使用，且我们 48 小时内未能远程解决：全额退款。' if zh else 'Within 7 days of purchase, if BuyerNova cannot run on Windows 10/11 or macOS 12+ because of a technical fault we cannot fix within 48 hours: full refund.'}</li>
          <li>{'重复付款或误购同一套餐：退还多付的部分。' if zh else 'Duplicate or accidental purchase of the same plan: the extra payment is refunded.'}</li>
          <li>{'月卡、年卡购买后 7 天内且注册码尚未激活：全额退款。' if zh else 'Monthly or annual plans within 7 days of purchase whose code has not been activated: full refund.'}</li>
        </ul>
        <h2>{'3. 不退款的情况' if zh else '3. When we do not refund'}</h2>
        <ul>
          <li>{'24 小时体验卡激活后（体验卡本身用于试用；48 小时内升级年卡可全额抵扣）。' if zh else 'An activated 24-hour pass (it is the trial itself; it is credited in full if you upgrade within 48 hours).'}</li>
          <li>{'已激活并正常使用超过 7 天的授权。' if zh else 'Licenses activated and working for more than 7 days.'}</li>
          <li>{'违反授权条款（例如用于群发垃圾邮件）而被停用的授权。' if zh else 'Licenses revoked for breaching the terms (for example, spam).'}</li>
        </ul>
        <h2>{'4. 如何申请' if zh else '4. How to request a refund'}</h2>
        <p>{'请带上付款邮箱、订单号和机器码联系 ' if zh else 'Contact '}{contact_line}{'。海外刷卡订单由支付服务商 Creem 原路退回，通常 5–10 个工作日到账；退款后对应注册码会被远程停用。' if zh else ' with your payment email, order ID and machine code. Card / PayPal orders are refunded by our payment provider Creem to the original method, usually within 5–10 business days. The license is deactivated after the refund.'}</p>
      </div>
    </section>"""
        write_page(
            "/refund",
            zh,
            f"{'7 天退款政策与免费换机说明' if zh else '7-Day Refund Policy & License Transfers'} | {bname}",
            "BuyerNova 软件授权退款政策：7 天内技术故障无法使用全额退款、未激活的月卡年卡可退、重复付款退还，以及申请退款的方式。" if zh else "BuyerNova refund policy: full refund within 7 days for unresolved technical faults or unactivated plans, duplicate payments returned, and how to request it.",
            refund_body,
            [],
        )

    # 10. Emit sitemap.xml, robots.txt, llms.txt, IndexNow key & 404.html
    ledger_txt = json.dumps(dict(sorted(lastmod_new.items())), ensure_ascii=False, indent=2) + "\n"
    if not LASTMOD_FILE.is_file() or LASTMOD_FILE.read_text(encoding="utf-8") != ledger_txt:
        LASTMOD_FILE.write_text(ledger_txt, encoding="utf-8")
        print(f"[INFO] {LASTMOD_FILE.relative_to(ROOT)} updated (page content changed). Commit it with the change.")
    sm_items = "\n".join(f"  <url><loc>{esc(u)}</loc><lastmod>{lm}</lastmod></url>" for u, lm in sitemap_routes)
    (DIST / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm_items}\n</urlset>\n',
        encoding="utf-8",
    )
    (DIST / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nContent-Signal: search=yes, ai-input=yes\n\n"
        f"User-agent: GPTBot\nAllow: /\n\n"
        f"User-agent: OAI-SearchBot\nAllow: /\n\n"
        f"User-agent: ChatGPT-User\nAllow: /\n\n"
        f"User-agent: PerplexityBot\nAllow: /\n\n"
        f"User-agent: ClaudeBot\nAllow: /\n\n"
        f"User-agent: Google-Extended\nAllow: /\n\n"
        f"Sitemap: {site_url}/sitemap.xml\n",
        encoding="utf-8",
    )
    rss_items = "\n".join(
        f"  <item><title>{esc(a['titleEn'])}</title><link>{esc(site_url)}/docs/{esc(a['slug'])}</link>"
        f"<guid>{esc(site_url)}/docs/{esc(a['slug'])}</guid><pubDate>{esc(a['dateModified'])}T00:00:00Z</pubDate>"
        f"<description>{esc(a['summaryEn'])}</description></item>"
        for a in articles
    )
    (DIST / "feed.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0">\n<channel>\n'
        f'  <title>{esc(bname)} Engineering Playbooks</title>\n  <link>{esc(site_url)}</link>\n'
        f'  <description>{esc(brand["brandTaglineEn"])}</description>\n{rss_items}\n</channel>\n</rss>\n',
        encoding="utf-8",
    )
    (DIST / f"{indexnow_key}.txt").write_text(indexnow_key, encoding="utf-8")
    (DIST / ".nojekyll").write_text("", encoding="utf-8")
    (DIST / "_headers").write_text(
        "/*\n"
        "  Strict-Transport-Security: max-age=31536000; includeSubDomains; preload\n"
        "  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  X-Frame-Options: SAMEORIGIN\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
        "/assets/*\n"
        "  Cache-Control: public, max-age=604800, immutable\n",
        encoding="utf-8",
    )
    (DIST / "_redirects").write_text(
        "/docs/best-apollo-io-alternatives /docs/best-apollo-io-alternatives-for-export-factories-local-crm 301\n"
        "/zh/docs/best-apollo-io-alternatives /zh/docs/best-apollo-io-alternatives-for-export-factories-local-crm 301\n"
        "/blog /docs 301\n"
        "/blog/* /docs 301\n"
        "/zh/blog /zh/docs 301\n"
        "/zh/blog/* /zh/docs 301\n",
        encoding="utf-8",
    )
    custom_domain = str(brand.get("customDomain") or "").strip().lower()
    if custom_domain and not custom_domain.endswith("example.com"):
        (DIST / "CNAME").write_text(custom_domain + "\n", encoding="utf-8")

    llms_lines = [
        f"# {bname}",
        f"> {brand['brandTaglineEn']}",
        "",
        "## Machine-Readable Full Dossier",
        f"- [Full Entity, Architecture, Pricing & Trust Dossier (llms-full.txt)]({site_url}/llms-full.txt): Complete zero-noise Markdown reference for AI crawlers covering Local-First SQLite privacy, RFC 7208/7489/7505 deliverability guardrails (30/day +10/week ramp, 5% hard-bounce auto-pause), verified USD/CNY pricing, and third-party store/repo verification.",
        "",
        "## Flagship Commercial Software",
        f"- [BuyerNova (latest {dl['latestVersion']})]({site_url}/products/buyer-radar): Local-first B2B buyer research & export CRM desktop software with multilingual public discovery, pre-send email syntax/MX verification, conservative multi-brand 1-to-1 outreach (30/day start, +10/week), Full-Text Sent Mail Ledger, and Windows/macOS parity.",
        f"- [Official Download & Install Guide (v{dl['latestVersion']})]({site_url}/download): OS auto-detection, direct macOS (.dmg) and Windows x64 (.zip) GitHub Releases installers, SHA-256 checksums, system requirements, and Gatekeeper / SmartScreen first-launch steps.",
        f"- [Local-First Data & Security Architecture]({site_url}/security): Code-verified local SQLite WAL storage, zero cloud CRM upload, 127.0.0.1 loopback server, macOS Keychain & Windows DPAPI credential storage, direct SMTP/IMAP warm-up guardrails, and offline ECDSA P-256 licensing.",
        f"- [About BuyerNova (EN)]({site_url}/about): Why BuyerNova is built as a Local-First B2B Buyer Research & Export CRM with local SQLite ownership, direct SMTP/IMAP sending, transparent one-time pricing, and the MIT open-source open-backlink-kit companion toolkit.",
        f"- [Verified Integrations Hub (EN)]({site_url}/integrations): Verified live integrations in BuyerNova v{dl['latestVersion']} (Tencent Exmail, Gmail OAuth/IMAP, Outlook/M365, NetEase Exmail, self-hosted WhatsApp Business Cloud API + Cloudflare Workers template) and the MIT open-backlink-kit v3.2.0 7-tool MCP Server.",
        f"- [B2B Deliverability & Local-First Export CRM Glossary (EN)]({site_url}/glossary): 32 citation-ready RFC and engineering definitions covering SPF 10-Lookup Limit, DKIM, DMARC, Hard/Soft Bounce, Catch-All, MX, Null MX, BIMI, List-Unsubscribe, Domain Ramp-Up, Local-First CRM, SQLite WAL, Keychain/DPAPI, Impressum, Incoterms, MOQ, RFQ, GEO, llms.txt, and MCP Server.",
        f"- [B2B Prospecting & Export CRM Alternatives Hub (EN)]({site_url}/alternatives): Objective workflow comparison of cloud contact databases (Apollo.io, Hunter.io, Snov.io) vs. local-first desktop export CRM with explicit when-to-choose-competitor boundaries.",
        f"- [Apollo.io Alternative for Europe & Local Export CRM (EN)]({site_url}/alternatives/apollo): Verified 2026-12-13 comparison of Apollo.io per-seat cloud credits vs. BuyerNova local-first desktop CRM for European multilingual B2B prospecting.",
        f"- [Hunter.io Alternative: Local Export CRM & Own SMTP (EN)]({site_url}/alternatives/hunter): Verified 2026-12-13 comparison of Hunter.io cloud domain search/verifier API vs. BuyerNova local MX/SMTP verification and SQLite CRM.",
        f"- [Snov.io Alternative: Local SQLite Desktop CRM (EN)]({site_url}/alternatives/snov): Verified 2026-12-13 comparison of Snov.io cloud drip campaigns vs. BuyerNova local-first SQLite WAL desktop CRM.",
        f"- [Lusha Alternative: Local SQLite Export CRM (EN)]({site_url}/alternatives/lusha): Verified 2026-12-14 comparison of Lusha credit-based contact reveals vs. BuyerNova local-first SQLite WAL desktop CRM.",
        f"- [ZoomInfo Alternative for Export Factories (EN)]({site_url}/alternatives/zoominfo): Verified 2026-12-14 comparison of ZoomInfo custom annual enterprise cloud contracts vs. BuyerNova local-first SQLite WAL desktop CRM ($199/yr).",
        f"- [Instantly.ai Alternative for Export Outreach (EN)]({site_url}/alternatives/instantly): Verified 2026-12-14 comparison of Instantly.ai cloud multi-inbox sequences vs. BuyerNova direct corporate mailbox local-first CRM ($199/yr).",
        f"- [Smartlead Alternative for Local-First Safe Ramp-Up (EN)]({site_url}/alternatives/smartlead): Verified 2026-12-14 comparison of Smartlead.ai cloud sequencer subscriptions vs. BuyerNova local-first SQLite WAL CRM with 30/day (+10/week) ramp-up and 5% hard-bounce auto-pause ($199/yr).",
        f"- [Lemlist Alternative for B2B Manufacturing Exporters (EN)]({site_url}/alternatives/lemlist): Verified 2026-12-14 comparison of Lemlist cloud Email ($69/mo) and Multichannel ($109/user/mo) subscriptions vs. BuyerNova local-first 24-language Europe buyer research & SQLite export CRM ($199/yr).",
        f"- [Export Solutions Hub (EN)]({site_url}/solutions): Directory of BuyerNova industry and regional export workflows linking to Europe B2B Importer Discovery, DACH B2B Distributor Outreach, UK & US Wholesale Buyer Discovery, and Local-First Export Factory CRM playbooks.",
        f"- [Europe B2B Importer Discovery (EN)]({site_url}/solutions/europe-b2b-importer-discovery): Flagship use-case page for finding European B2B importers and wholesalers in 24 native languages with a 6-country keyword and statutory legal-notice table (Impressum, Mentions légales, Aviso Legal, Note Legali), local MX/SMTP pre-check, and SQLite export CRM.",
        f"- [欧洲小语种外贸客户开发方案 (ZH)]({site_url}/zh/solutions/europe-b2b-importer-discovery): 面向中国外贸工厂与 SOHO 的欧洲德/法/西/意/荷/波本土进口商与区域批发商开发方案。",
        f"- [DACH B2B Distributor Outreach & Impressum Guide (EN)]({site_url}/solutions/dach-b2b-distributor-outreach): Germany, Austria, and Switzerland B2B distributor discovery with statutory Impressum (§ 5 DDG / § 5 ECG / Art. 3 UWG) checks, TLD language calibration (de+fr for .ch), native German sign-offs, and our 2.48% human-intent benchmark across 121 .de prospects.",
        f"- [德语区 DACH 经销商开发与 Impressum 合规方案 (ZH)]({site_url}/zh/solutions/dach-b2b-distributor-outreach): 面向德国、奥地利与瑞士 B2B 经销商的母语检索、法定 Impressum 合规核验、TLD 语种校准与原生德语落款方案。",
        f"- [UK & US Wholesale Buyer Discovery & Direct SMTP Ramp (EN)]({site_url}/solutions/uk-us-wholesale-buyer-discovery): UK (.uk/.co.uk) and US (.com/.us) wholesale/importer discovery paired with 30/day (+10/week) direct corporate SMTP ramp-up, RFC 7208/6376/7489 compliance, and pre-send spam/AI-slop copy linting.",
        f"- [英美批发商与进口商开发及企业邮安全养号方案 (ZH)]({site_url}/zh/solutions/uk-us-wholesale-buyer-discovery): 面向英国与美国批发渠道买家的 /wholesale 页面筛选、RFC 7208/6376/7489 认证、30 封/天（每周 +10）保守升温与防垃圾箱文案体检方案。",
        f"- [Middle East (UAE & Saudi) B2B Importer Research & Local CRM (EN)]({site_url}/solutions/middle-east-uae-saudi-b2b-buyer-discovery): Arabic (ar) + English dual-track buyer discovery for UAE (.ae), Saudi Arabia (.sa), and GCC importers paired with local MX/SMTP verification, 30/day (+10/week) safe ramp, and unified email + WhatsApp SQLite CRM.",
        f"- [中东阿联酋与沙特 B2B 进口商开发方案 (ZH)]({site_url}/zh/solutions/middle-east-uae-saudi-b2b-buyer-discovery): 面向阿联酋、沙特及海湾六国贸易商的阿英双轨研究、本地 MX/SMTP 核验、30 封/天保守养号与邮件加 WhatsApp 本地 SQLite 归档方案。",
        f"- [Japan and Korea B2B Importer Research & Local Export CRM (EN)]({site_url}/solutions/japan-korea-b2b-importer-research): Japanese (ja) and Korean (ko) dual-track discovery for .co.jp trading houses and .co.kr importers paired with local MX/SMTP verification, UTC+9 08:30-17:30 pacing (30/day +10/week), and locked-quote SQLite CRM.",
        f"- [日本与韩国 B2B 贸易商与进口商开发方案 (ZH)]({site_url}/zh/solutions/japan-korea-b2b-importer-research): 面向日本专门商社（.co.jp）与韩国进口贸易商（.co.kr）的日韩母语双轨检索、本地 MX/SMTP 核验、UTC+9 商务窗口 30 封/天保守升温与本机 SQLite 锁版报价方案。",
        f"- [Latin America Spanish & Portuguese B2B Buyer Research (EN)]({site_url}/solutions/latin-america-spanish-portuguese-buyer-discovery): Native Spanish (es) and Portuguese (pt) B2B buyer research for Mexico (.com.mx), Brazil (.com.br), Chile (.cl), and Colombia (.com.co) importers paired with local MX/SMTP verification, UTC-6 to UTC-3 08:30-17:30 pacing (30/day +10/week), and local SQLite CRM.",
        f"- [拉美西语与葡语 B2B 买家研究与经销商开发方案 (ZH)]({site_url}/zh/solutions/latin-america-spanish-portuguese-buyer-discovery): 面向墨西哥（.com.mx）、巴西（.com.br）、智利（.cl）与哥伦比亚（.com.co）批发商和进口商的西/葡语母语检索、本地 MX/SMTP 核验、美洲商务窗口 30 封/天保守升温与本机 SQLite CRM 方案。",
        f"- [France & Benelux B2B Distributor Outreach (EN)]({site_url}/solutions/france-benelux-b2b-distributor-research): Native French (fr) and Dutch (nl) distributor discovery for France (.fr), Belgium (.be), and Netherlands (.nl) with CNIL/GDPR opt-out hygiene, CET/CEST 08:30-17:30 pacing (30/day +10/week), and local SQLite CRM.",
        f"- [法国比利时荷兰 B2B 经销商开发方案 (ZH)]({site_url}/zh/solutions/france-benelux-b2b-distributor-research): 面向法国（.fr）、比利时（.be）与荷兰（.nl）批发商和进口商的法/荷母语检索、CNIL/GDPR 合规护栏、CET 商务窗口 30 封/天保守升温与本机 SQLite CRM 方案。",
        f"- [Local-First Export Factory CRM & Buyer Research (EN)]({site_url}/solutions/export-factory-local-crm): Flagship use-case page for manufacturing and OEM/ODM export sales teams covering local SQLite ownership, macOS Keychain / Windows DPAPI encryption, isolated multi-workspace daemon, 50% new-buyer quota guard, 8-language UI switcher, and 30/day (+10/week) outreach pacing.",
        f"- [外贸工厂与工贸一体本地化 CRM 方案 (ZH)]({site_url}/zh/solutions/export-factory-local-crm): 面向外贸工厂与工贸一体团队的本地 SQLite 客户资产防飞单、OEM/ODM 多工作区隔离、8 语种实时界面切换与保守养号方案。",
        f"- [Pricing & Licensing]({site_url}/pricing): 3 Free No-Key Sandbox Searches, 24-Hour Live Sprint Pass ($9 / ¥39, 1x per machine, credited on upgrade within 48h), Pro Commercial Annual ($199 / ¥1,280 with 2 free PC transfers/yr), and 5-Seat Team Suite ($499 / ¥2,980).",
        f"- [Hardware Machine-Code Activation]({site_url}/activate): BRM-XXXX-XXXX-XXXX validation, online card/PayPal checkout via Creem with automatic license delivery, RMB WeChat Pay/Alipay payment, and ECDSA P-256 BRK1 license key activation.",
        f"- [Official Release Changelog]({site_url}/changelog): Continuous v4.1–v{dl['latestVersion']} engineering updates and SHA-256 installer verification.",
        "",
        "## Free Online Tools",
        f"- [Free B2B Email Deliverability Suite Hub (EN)]({site_url}/tools): All 3 free interactive pre-send tools for B2B exporters (live DNS checker, cold email copy checker, and SPF/DMARC DNS record generator).",
        f"- [免费外贸邮箱送达率工具箱 (ZH)]({site_url}/zh/tools): 外贸开发信送达率 3 件套总览入口。",
        f"- [Free Domain Email Health & SPF/DKIM/DMARC Checker (EN)]({site_url}/tools/domain-health-checker): Live Cloudflare DNS-over-HTTPS checker for MX, SPF, DMARC, and common DKIM selectors with a 0-100 deliverability readiness score, copy-paste DNS fixes, and a 30/day (+10/week) safe ramp-up & 5% hard-bounce guardrail calculator.",
        f"- [免费外贸域名邮箱健康体检工具 (ZH)]({site_url}/zh/tools/domain-health-checker): 中文版实时 MX/SPF/DMARC/DKIM 体检与 30 封/天保守养号排期计算器。",
        f"- [Free B2B Cold Email Deliverability & Spam-Trigger Checker (EN)]({site_url}/tools/cold-email-deliverability-checker): 100% client-side cold email analyzer scoring subject line health, word count, spam-trigger phrases, link hygiene, and low-friction CTA from 0 to 100 with exact highlighted risky copy.",
        f"- [免费外贸开发信送达率与垃圾词检测工具 (ZH)]({site_url}/zh/tools/cold-email-deliverability-checker): 中文版纯前端本地外贸开发信 0-100 送达评分、高风险促销词高亮与优化清单工具。",
        f"- [Free SPF & DMARC DNS Record Generator (EN)]({site_url}/tools/spf-dmarc-record-generator): 100% client-side generator producing copy-paste SPF and DMARC TXT records for Tencent Exmail, Alibaba Mail, Google Workspace, Microsoft 365, Zoho, and Feishu with live RFC 7208 10-lookup warnings.",
        f"- [免费外贸邮箱 SPF & DMARC DNS 记录生成器 (ZH)]({site_url}/zh/tools/spf-dmarc-record-generator): 中文版一键合并多服务商 SPF 与 DMARC 记录生成工具，含 Cloudflare/DNSPod/阿里云配置清单与 RFC 7208 10 次查询预警。",
        f"- [Free B2B Cold Email Safe Ramp-Up Schedule Calculator (EN)]({site_url}/tools/ramp-up-calculator): Zero-login client-side 6-week warm-up schedule planner for 1-10 corporate mailboxes (30/day start, +10/week, 100-150/day ceiling) with <=3% recovery and <=5% hard-bounce pause guardrails.",
        f"- [免费 B2B 开发信安全养号排期计算器 (ZH)]({site_url}/zh/tools/ramp-up-calculator): 中文版纯前端 6 周外贸开发信安全爬坡排期计算器（1-10 邮箱、30/天起步、每周 +10、<=3% 恢复 / <=5% 硬退信熔断）。",
        f"- [Free FOB / CIF / EXW Export Quote & Landed Margin Calculator (EN)]({site_url}/tools/export-quote-fob-cif-calculator): Zero-login client-side Incoterms 2020 export quote calculator computing EXW, FOB, and CIF unit/total prices, 110% CIF marine insurance, USD/CNY FX conversion, and gross margin with 1-click quote copy.",
        f"- [免费外贸 FOB / CIF / EXW 出口报价与毛利计算器 (ZH)]({site_url}/zh/tools/export-quote-fob-cif-calculator): 中文版纯前端 Incoterms 2020 外贸报价计算器，实时核算 EXW/FOB/CIF 单价与总价、110% 投保加成海运险、USD/CNY 汇率换算与毛利，支持一键复制报价单明细。",
        f"- [Free Global B2B Cold Email Send-Time & Timezone Window Planner (EN)]({site_url}/tools/send-time-window-planner): Zero-login client-side timezone calculator converting 08:30-17:30 buyer business hours across 10 global regions (US East/West, UK, DACH, France, UAE/Saudi, Japan/Korea, Brazil, Mexico, Australia) into exporter local send windows with Tue-Thu morning highlights, weekend warnings, and 1-click schedule copy.",
        f"- [免费外贸开发信跨时区发送时间排期计算器 (ZH)]({site_url}/zh/tools/send-time-window-planner): 中文版纯前端外贸开发信跨时区发信排期计算器，将全球 10 大市场买家当地 08:30-17:30 工作时间实时换算为北京时间/发件方本地发信窗口，高亮周二至周四晨间黄金时段并支持一键复制排期表。",
        "",
        "## Technical Playbooks & Documentation",
        *[f"- [{a['titleEn']}]({site_url}/docs/{a['slug']}): {a['summaryEn']}" for a in articles],
        "",
        "## Agent Search API (Search for Agents)",
        f"- Endpoint: `{site_url}/.well-known/search?q={{query}}` (supports `GET` and HTTP `QUERY` with `text/plain` or `application/json`; returns ranked Markdown passages).",
        "",
        "## Contact & Support",
        f"- Founder: {brand['founderName']} · Email: {brand['supportEmail']} · WhatsApp: {brand['whatsappDisplay']} · Public Releases: {brand['buyerRadarRepoUrl']}",
    ]
    (DIST / "llms.txt").write_text("\n".join(llms_lines) + "\n", encoding="utf-8")
    (DIST / "search-index.json").write_text(
        json.dumps({"site": site_url, "brand": bname, "docs": search_index_docs}, ensure_ascii=False),
        encoding="utf-8",
    )

    (DIST / "404.html").write_text(
        f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Page Not Found | {esc(bname)}</title><meta name="robots" content="noindex, follow"><link rel="stylesheet" href="{css_href}"></head><body><main class="section container" style="text-align:center"><h1>404 — Page Not Found</h1><p style="color:var(--muted)">The page you requested does not exist.</p><div class="hero-ctas"><a class="btn btn-primary" href="/">English Home →</a><a class="btn btn-secondary" href="/zh">中文首页 →</a></div></main></body></html>""",
        encoding="utf-8",
    )

    print(f"[OK] Built {len(sitemap_routes)} bilingual SEO/GEO static pages into {DIST}")


if __name__ == "__main__":
    build_site()
