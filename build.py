#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static Bilingual SEO/GEO Website Compiler for BuyerNova Software Studio & BuyerNova.

Reads `config/brand.json`, `data/products.json`, `data/pricing.json`, and `data/articles.json`
and emits static bilingual HTML, feeds, a sitemap and machine-readable summaries.
External billing, licence issuance and private data stay outside the build.
"""
from __future__ import annotations

import datetime
from email.utils import format_datetime
import hashlib
import html as h
import json
import os
import re
import shutil
from pathlib import Path

from lib.tools_hub import build_tools
from lib.time_window import planner, planner_intro
from lib.guide_index import guide_index, reviewed_guide_links, guide_outline, copy_summary
from lib.policy_summary import policy_table
from lib.decision_tools import activation_guide, cbm_content, dns_content, faq_block, faq_schema as tool_faq_schema, request_form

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
    from lib.crm_cost import annual_options, crm_cost
    from lib import export_quote
    from lib.quote_compare import quote_compare, SLUG as QUOTE_COMPARE_SLUG
    guide_paths = {"/docs/" + a["slug"] for a in articles}
    from lib import research_routes
    markets = load_json("data/markets.json")

    site_url = brand["siteUrl"].rstrip("/")
    bname = brand["brandName"]
    dl = brand["downloads"]
    version = dl["latestVersion"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Expected stable release version")
    for key in ("macosDmgUrl", "windowsZipUrl", "checksumsUrl"):
        release, sep, filename = dl[key].partition("/releases/latest/download/")
        if not sep or not filename or "/" in filename:
            raise ValueError("Unexpected GitHub asset URL for " + key)
        dl[key] = f"{release}/releases/download/v{version}/{filename}"
    film_cues = load_json("data/preview-transcript.json")
    ck = brand["checkout"]
    indexnow_key = brand.get("seo", {}).get("indexNowKey", "a8f4c291d7e04b6392c150e87a3b6d41")

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    shutil.copytree(ROOT / "public/assets", DIST / "assets")
    # Shared Result-Aware Dynamic CTA helper used by ES module browser tools.
    result_cta_src = (ROOT / "lib/result-cta.js").read_text(encoding="utf-8")
    (DIST / "assets/result-cta.js").write_text(result_cta_src, encoding="utf-8")
    result_cta_v = hashlib.sha256(result_cta_src.encode("utf-8")).hexdigest()[:10]
    # Both mail editors import one version of the scorer exercised by Node tests.
    core = (ROOT / "lib/email-checker.js").read_bytes()
    core_version = hashlib.sha256(core).hexdigest()[:10]
    (DIST / "assets/email-checker.js").write_bytes(core)
    form = (ROOT / "lib/email-review.js").read_text(encoding="utf-8")
    form = form.replace("from './email-checker.js'", f"from './email-checker.js?v={core_version}'")
    form = form.replace("from './result-cta.js'", f"from './result-cta.js?v={result_cta_v}'")
    (DIST / "assets/email-review.mjs").write_text(form, encoding="utf-8")
    mail_version = hashlib.sha256(form.encode()).hexdigest()[:10]
    quick = (ROOT / "lib/email-quick.js").read_text(encoding="utf-8")
    quick = quick.replace("from './email-checker.js'", f"from './email-checker.js?v={core_version}'")
    quick = quick.replace("from './result-cta.js'", f"from './result-cta.js?v={result_cta_v}'")
    (DIST / "assets/email-quick.mjs").write_text(quick, encoding="utf-8")
    quick_version = hashlib.sha256(quick.encode()).hexdigest()[:10]
    if (ROOT / "public/llms-full.txt").is_file():
        shutil.copy2(ROOT / "public/llms-full.txt", DIST / "llms-full.txt")
    # Use the same DNS rules as the Node test suite. No domain lookup on this page.
    dns_js = "\n".join((ROOT / "lib" / name).read_text(encoding="utf-8")
                       for name in ("dns-record-generator.js", "dns-form.js"))
    dns_src = "/assets/dns-draft-" + hashlib.sha256(dns_js.encode()).hexdigest()[:12] + ".mjs"
    (DIST / dns_src[1:]).write_text(dns_js, encoding="utf-8")
    asset_v = {
        name: hashlib.sha256((ROOT / "public/assets" / name).read_bytes()).hexdigest()[:10]
        for name in ("styles.css", "app.js", "lead-practice.js", "lead-practice.css", "tools-hub.js", "tools-hub.css",
                     "review-plan.mjs", "time-window.mjs", "time-window.css", "guide-index.css", "guide-pages.css", "guide-copy.js", "field-report.css",
                     "crm-cost.mjs", "crm-cost.css", "quote-compare.mjs", "quote-compare.css", "export-quote.mjs", "export-quote.css", "integrations.css", "research-routes.mjs", "spf-review.mjs", "header-review.mjs", "research-routes.css",
                     "favicon.svg", "og-cover.png", "buyernova-demo.mp4", "buyernova-demo-poster.jpg")
    }
    mx_core_src = (ROOT / "lib/mx-verifier.js").read_text(encoding="utf-8").replace(
        "from '../public/assets/spf-review.mjs'",
        f"from './spf-review.mjs?v={asset_v['spf-review.mjs']}'",
    )
    (DIST / "assets/mx-verifier.js").write_text(mx_core_src, encoding="utf-8")
    mx_core_v = hashlib.sha256(mx_core_src.encode("utf-8")).hexdigest()[:10]
    mx_ui_src = (ROOT / "lib/mx-verifier-ui.js").read_text(encoding="utf-8").replace(
        "from './mx-verifier.js'",
        f"from './mx-verifier.js?v={mx_core_v}'",
    ).replace(
        "from './result-cta.js'",
        f"from './result-cta.js?v={result_cta_v}'",
    )
    (DIST / "assets/mx-verifier.mjs").write_text(mx_ui_src, encoding="utf-8")
    mx_ui_v = hashlib.sha256(mx_ui_src.encode("utf-8")).hexdigest()[:10]
    mx_bundle_href = f"/assets/mx-verifier.mjs?v={mx_ui_v}"
    w5_core_src = (ROOT / "lib/wave5-tools-core.js").read_text(encoding="utf-8")
    (DIST / "assets/wave5-tools-core.js").write_text(w5_core_src, encoding="utf-8")
    w5_core_v = hashlib.sha256(w5_core_src.encode("utf-8")).hexdigest()[:10]
    w5_ui_src = (ROOT / "lib/wave5-tools-ui.js").read_text(encoding="utf-8").replace(
        "from './wave5-tools-core.js'",
        f"from './wave5-tools-core.js?v={w5_core_v}'",
    ).replace(
        "from './result-cta.js'",
        f"from './result-cta.js?v={result_cta_v}'",
    )
    (DIST / "assets/wave5-tools.mjs").write_text(w5_ui_src, encoding="utf-8")
    w5_ui_v = hashlib.sha256(w5_ui_src.encode("utf-8")).hexdigest()[:10]
    w5_bundle_href = f"/assets/wave5-tools.mjs?v={w5_ui_v}"
    css_href = f"/assets/styles.css?v={asset_v['styles.css']}"
    def versioned_public_asset(url):
        # Only rewrite the site's own asset files. A change to the bytes
        # must invalidate previously immutable browser responses.
        if not re.fullmatch(r"/assets/(?:[a-zA-Z0-9_.-]+|guides/[a-z0-9-]+\.jpg)", url):
            return url
        name = url[len("/assets/"):]
        if name not in asset_v:
            asset_v[name] = hashlib.sha256((ROOT / "public/assets" / name).read_bytes()).hexdigest()[:10]
        return f"{url}?v={asset_v[name]}"

    icon = versioned_public_asset("/assets/favicon.svg")
    share_image = versioned_public_asset("/assets/og-cover.png")
    film_url = versioned_public_asset("/assets/buyernova-demo.mp4")
    film_still = versioned_public_asset("/assets/buyernova-demo-poster.jpg")
    js_src = f"/assets/app.js?v={asset_v['app.js']}"

    guide_examples = load_json("data/guide_examples.json")

    def guide_visual(en_path, zh):
        """Use one versioned image for the visible example, social cards and article data."""
        if not en_path.startswith("/docs/") or en_path[6:] not in guide_examples:
            return share_image, bname, ""
        slug = en_path[6:]
        item = guide_examples[slug]
        lang = "zh" if zh else "en"
        panel = item[lang]
        src = versioned_public_asset(f"/assets/guides/{slug}-{lang}.jpg")
        subject = panel["headline"].replace("\n", "")
        rows = " · ".join(" ".join(pair) for pair in panel["rows"])
        label = {
            "example": ("保存这份算例", "Save the worked example"),
            "study": ("保存观察结果", "Save the observed results"),
            "check": ("保存核对要点", "Keep this reference"),
        }[item["context"]][0 if zh else 1]
        alt = subject + " · " + rows
        evidence = ""
        if item["context"] == "study":
            evidence = '<a class="bn-cite" href="#study-1">[1] ' + ("查看域名分组" if zh else "Check the groups") + "</a>"
        figure = f"""
          <section class="guide-visual" aria-labelledby="guide-image-title">
            <div class="guide-visual-head">
              <h2 id="guide-image-title">{label}</h2>
              <a href="{src}" download>{"下载原图" if zh else "Download image"} (JPG)</a>
            </div>
            <figure>
              <a href="{src}" aria-label="{'打开大图' if zh else 'Open full image'} · {esc(alt)}">
                <img src="{src}" alt="{esc(alt)}" loading="lazy" decoding="async" width="1200" height="630">
              </a>
              <figcaption>{esc(panel["note"])} {evidence}</figcaption>
            </figure>
          </section>"""
        return src, alt, figure

    # Old gallery responses may be immutable in returning browsers.
    # Tie both initial images and every tab swap to the reviewed JPEG.
    def screenshot_url(name):
        image = "screenshots/app-" + name + ".jpg"
        digest = hashlib.sha256((ROOT / "public/assets" / image).read_bytes()).hexdigest()[:10]
        return f"/assets/{image}?v={digest}"

    contact_pt = {
        "@type": "ContactPoint",
        "contactType": "customer support",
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
            "url": site_url + icon,
            "width": 512,
            "height": 512,
        },
        "contactPoint": contact_pt,
        "sameAs": [
            "https://github.com/Alexanderhe1212/buyer-radar-releases",
            "https://github.com/Alexanderhe1212/open-backlink-kit",
            "https://www.npmjs.com/package/open-backlink-kit",
            "https://chromewebstore.google.com/detail/cjihiidjikglbemcjnkmfgnmgihmkcfo",
            "https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn",
            "https://doi.org/10.5281/zenodo.25276021",
        ],
    }
    if brand.get("supportEmail"):
        org_schema["email"] = brand["supportEmail"]

    website_schema = {
        "@type": "WebSite",
        "@id": f"{site_url}/#website",
        "name": bname,
        "url": site_url,
        "inLanguage": ["en", "zh-CN"],
        "publisher": {"@id": f"{site_url}/#organization"},
        "dateModified": LASTMOD_TOKEN,
    }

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
        public_image, image_alt, _ = guide_visual(en_path, zh)
        if lastmod is None:
            fp = page_fingerprint(body_html)
            prev = lastmod_db.get(cur_path) or {}
            lastmod = prev["lastmod"] if prev.get("fp") == fp and prev.get("lastmod") else today
            lastmod_new[cur_path] = {"fp": fp, "lastmod": lastmod}
        body_html = body_html.replace(LASTMOD_TOKEN, lastmod)
        extra_css = ""
        if "data-resource=" in body_html or en_path in ("/tools/container-cbm-load-calculator","/tools/domain-health-checker","/contact","/activate","/download"):
            css_digest = hashlib.sha256((ROOT / 'public/assets/decision-tools.css').read_bytes()).hexdigest()[:10]
            extra_css = f'<link rel="stylesheet" href="/assets/decision-tools.css?v={css_digest}">'
        if en_path == "/solutions" or en_path.startswith("/solutions/"):
            extra_css += f'<link rel="stylesheet" href="/assets/research-routes.css?v={asset_v["research-routes.css"]}">'
        if en_path == export_quote.PATH:
            extra_css += f'<link rel="stylesheet" href="/assets/export-quote.css?v={asset_v["export-quote.css"]}">'
        if en_path in guide_paths or en_path in ("/privacy","/terms","/refund","/activate/success"):
            extra_css = f'<link rel="stylesheet" href="/assets/guide-pages.css?v={asset_v["guide-pages.css"]}">'
        if en_path == "/docs/" + QUOTE_COMPARE_SLUG:
            extra_css += f'<link rel="stylesheet" href="/assets/quote-compare.css?v={asset_v["quote-compare.css"]}">'
        if en_path == "/docs/export-crm-3-year-tco-local-vs-cloud":
            extra_css += f'<link rel="stylesheet" href="/assets/crm-cost.css?v={asset_v["crm-cost.css"]}">'
        if en_path == "/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026":
            extra_css += f'<link rel="stylesheet" href="/assets/field-report.css?v={asset_v["field-report.css"]}">'
        if en_path == "/integrations":
            extra_css = f'<link rel="stylesheet" href="/assets/integrations.css?v={asset_v["integrations.css"]}">'
        if en_path == "/docs":
            extra_css = f'<link rel="stylesheet" href="/assets/guide-index.css?v={asset_v["guide-index.css"]}">'
        if en_path == "/tools/send-time-window-planner":
            extra_css = f'<link rel="stylesheet" href="/assets/time-window.css?v={asset_v["time-window.css"]}">'
        if en_path == "/tools":
            extra_css += "".join(f'<link rel="stylesheet" href="/assets/{name}?v={asset_v[name]}">'
                                 for name in ("lead-practice.css", "tools-hub.css"))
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
            "@graph": [org_schema, website_schema, *extra_graph],
        }
        schema_json = json.dumps(schema_doc, ensure_ascii=False).replace(LASTMOD_TOKEN, lastmod)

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
          <p>{support_contact_html}{f' · 💬 微信 <code>{esc(brand["wechatId"])}</code>' if zh and brand.get('wechatId') else ''}</p>
        </div>
        <div class="footer-col">
          <p class="footer-h">{'软件' if zh else 'Software'}</p>
          <ul>
            <li><a href="{'/zh/download' if zh else '/download'}">{'下载与安装指南 (macOS / Win)' if zh else 'Download &amp; Install Guide'}</a></li>
            <li><a href="{'/zh/products/buyer-radar' if zh else '/products/buyer-radar'}">{'BuyerNova 核心功能页' if zh else 'BuyerNova Desktop Features'}</a></li>
            <li><a href="{'/zh/products/seo-geo-auditor' if zh else '/products/seo-geo-auditor'}">{'SEO & GEO 网站审计插件与 MCP' if zh else 'SEO &amp; GEO Website Auditor &amp; MCP'}</a></li>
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
            <li><a href="{'/zh/activate' if zh else '/activate'}">{'购买与激活' if zh else 'Purchase &amp; activation'}</a></li>
            <li><a href="{'/zh/docs/quickstart-installation-and-machine-code-activation' if zh else '/docs/quickstart-installation-and-machine-code-activation'}">{'📖 激活与邮箱绑定教程' if zh else '📖 Activation and mailbox guide'}</a></li>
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
            <li><a href="{'/zh/solutions/industrial-machinery-oem-buyer-discovery' if zh else '/solutions/industrial-machinery-oem-buyer-discovery'}">{'工业机械与 OEM 买家开发方案' if zh else 'Industrial Machinery OEM Buyers'}</a></li>
            <li><a href="{'/zh/solutions/medical-device-distributor-research' if zh else '/solutions/medical-device-distributor-research'}">{'医疗器械与实验室经销商开发方案' if zh else 'Medical Device Distributor Research'}</a></li>
            <li><a href="{'/zh/solutions/factory-direct-seo-geo-workflow' if zh else '/solutions/factory-direct-seo-geo-workflow'}">{'外贸独立站 SEO 与 GEO 审计工作流' if zh else 'Export Website SEO &amp; GEO Workflow'}</a></li>
            <li><a href="{'/zh/solutions/export-factory-local-crm' if zh else '/solutions/export-factory-local-crm'}">{'外贸工厂本地化 CRM 方案' if zh else 'Export Factory Local-First CRM'}</a></li>
            <li><a href="{'/zh/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026' if zh else '/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026'}">{'2026 开发信送达与回复实测基准' if zh else '2026 Cold Email Deliverability Benchmark'}</a></li>
            <li><a href="{'/zh/docs/minor-language-b2b-buyer-discovery' if zh else '/docs/minor-language-b2b-buyer-discovery'}">{'24国小语种蓝海搜客法' if zh else '24-Language Native Search'}</a></li>
            <li><a href="{'/zh/docs/safe-cold-email-warmup-5-gate-verification' if zh else '/docs/safe-cold-email-warmup-5-gate-verification'}">{'5 道门禁：保护发件域名信誉' if zh else '5-Gate Sender Reputation Guide'}</a></li>
            <li><a href="{'/zh/tools' if zh else '/tools'}">{'免费工具箱与 Chrome/Edge 插件（13 款）' if zh else 'Free Tools &amp; Chrome/Edge Extension (13)'}</a></li>
            <li><a href="{'/zh/glossary' if zh else '/glossary'}">{'外贸开发信送达率与本地 CRM 术语表（32 项）' if zh else 'B2B Deliverability &amp; Local CRM Glossary (32)'}</a></li>
            <li><a href="{'/zh/tools/domain-health-checker' if zh else '/tools/domain-health-checker'}">{'免费域名邮箱 SPF/DKIM/DMARC 体检' if zh else 'Free Domain Email Health Checker'}</a></li>
            <li><a href="{'/zh/tools/mx-smtp-mailbox-verifier' if zh else '/tools/mx-smtp-mailbox-verifier'}">{'免费买家域名 MX 与 Null-MX 核验' if zh else 'Free MX &amp; Null-MX Mailbox Verifier'}</a></li>
            <li><a href="{'/zh/tools/spf-lookup-flattening-inspector' if zh else '/tools/spf-lookup-flattening-inspector'}">{'免费企业邮箱 SPF 十次查询树检测' if zh else 'Free SPF 10-Lookup Tree Inspector'}</a></li>
            <li><a href="{'/zh/tools/dmarc-rua-aggregate-xml-reader' if zh else '/tools/dmarc-rua-aggregate-xml-reader'}">{'免费本地浏览器 DMARC XML 解析器' if zh else 'Free Local DMARC RUA XML Viewer'}</a></li>
            <li><a href="{'/zh/tools/b2b-email-subject-line-deliverability-checker' if zh else '/tools/b2b-email-subject-line-deliverability-checker'}">{'免费开发信主题行与长度检测' if zh else 'Free B2B Subject Line Checker'}</a></li>
            <li><a href="{'/zh/tools/cold-email-deliverability-checker' if zh else '/tools/cold-email-deliverability-checker'}">{'免费开发信送达率与垃圾词检测' if zh else 'Free Cold Email Spam-Trigger Checker'}</a></li>
            <li><a href="{'/zh/tools/spf-dmarc-record-generator' if zh else '/tools/spf-dmarc-record-generator'}">{'免费 SPF & DMARC DNS 记录生成器' if zh else 'Free SPF & DMARC Record Generator'}</a></li>
            <li><a href="{'/zh/tools/ramp-up-calculator' if zh else '/tools/ramp-up-calculator'}">{'免费 B2B 开发信安全养号排期计算器' if zh else 'Free Cold Email Safe Ramp-Up Calculator'}</a></li>
            <li><a href="{'/zh/tools/export-crm-tco-calculator' if zh else '/tools/export-crm-tco-calculator'}">{'免费外贸 CRM 三年总成本计算器' if zh else 'Free Export CRM 3-Year TCO Calculator'}</a></li>
            <li><a href="{'/zh/tools/icp-incoterms-landed-margin-calculator' if zh else '/tools/icp-incoterms-landed-margin-calculator'}">{'免费出口 EXW/FOB/CIF/DDP 毛利计算器' if zh else 'Free EXW/FOB/CIF/DDP Margin Calculator'}</a></li>
            <li><a href="{'/zh/tools/export-quote-fob-cif-calculator' if zh else '/tools/export-quote-fob-cif-calculator'}">{'免费外贸 FOB/CIF/EXW 报价与毛利计算器' if zh else 'Free FOB/CIF/EXW Export Quote Calculator'}</a></li>
            <li><a href="{'/zh/tools/send-time-window-planner' if zh else '/tools/send-time-window-planner'}">{'免费外贸开发信跨时区发送时间计算器' if zh else 'Free B2B Cold Email Send-Time Planner'}</a></li>
            <li><a href="{'/zh/tools/container-cbm-load-calculator' if zh else '/tools/container-cbm-load-calculator'}">{'免费外贸集装箱 CBM 与拼箱整柜测算器' if zh else 'Free Container CBM &amp; LCL vs FCL Calculator'}</a></li>
            <li><a href="{esc(brand['buyerRadarRepoUrl'])}" target="_blank" rel="noopener">GitHub Releases ↗</a></li>
          </ul>
        </div>
      </div>
      <div style="border-top:1px solid rgba(148,163,184,0.14);padding-top:20px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px">
        <span>© 2026 {esc(bname)} · {'运营者：Hugo He（中国常州）' if zh else 'Operated by Hugo He, Changzhou, China'}. {'本地 SQLite 私有架构 · 一机一码 ECDSA 数字签名 · 年卡免费换机保障。' if zh else 'Local-First Privacy Architecture · ECDSA Hardware Licensing.'}</span>
        <span><a href="{switch_href}">{switch_label}</a> · <a href="{'/zh/about' if zh else '/about'}">{'关于我们' if zh else 'About'}</a> · <a href="{'/zh/integrations' if zh else '/integrations'}">{'集成中心' if zh else 'Integrations'}</a> · <a href="{'/zh/glossary' if zh else '/glossary'}">{'术语表' if zh else 'Glossary'}</a> · <a href="{'/zh/security' if zh else '/security'}">{'数据安全' if zh else 'Security'}</a> · <a href="{'/zh/privacy' if zh else '/privacy'}">{'隐私政策' if zh else 'Privacy'}</a> · <a href="{'/zh/privacy' if zh else '/privacy'}#analytics-preferences">{'统计设置' if zh else 'Analytics settings'}</a> · <a href="{'/zh/terms' if zh else '/terms'}">{'服务条款' if zh else 'Terms'}</a> · <a href="{'/zh/refund' if zh else '/refund'}">{'退款政策' if zh else 'Refunds'}</a> · <a href="/llms.txt">llms.txt</a> · <a href="/sitemap.xml">Sitemap</a></span>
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
        # Consent covers Google Analytics only. Other tracking tags are out of scope.
        analytics_tags = ""
        if ga4_id:
            consent = (ROOT / "lib/consent.js").read_text(encoding="utf-8")
            settings = ", ".join(json.dumps(value).replace("<", r"\u003c")
                                 for value in (ga4_id, cur_path))
            analytics_tags = '\n  <script>' + consent.replace("__PUBLIC_ANALYTICS_CONFIG__", settings) + '</script>'
        choice_ui = (ROOT / "lib/choice-ui.js").read_text(encoding="utf-8")
        robots_meta = "index, follow, max-image-preview:large, max-snippet:-1" if indexable else "noindex, follow"
        sensitive_meta = '<meta name="referrer" content="no-referrer">' if cur_path in ("/pricing", "/zh/pricing", "/activate", "/zh/activate", "/activate/success", "/zh/activate/success") else ""
        doc = f"""<!DOCTYPE html>
<html lang="{lang_attr}">
<head>
  <meta charset="utf-8">{sensitive_meta}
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
  <meta property="og:image" content="{esc(site_url)}{public_image}">
  <meta property="og:image:alt" content="{esc(image_alt)}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(description)}">
  <meta name="twitter:image" content="{esc(site_url)}{public_image}">
  <meta name="twitter:image:alt" content="{esc(image_alt)}">
  <link rel="alternate" type="application/rss+xml" title="{esc(bname)} {'中文教程' if zh else 'Guides'} RSS" href="{esc(site_url)}{'/zh' if zh else ''}/feed.xml">
  <link rel="icon" type="image/svg+xml" href="{icon}">
  {('<link rel="preload" as="image" type="image/webp" href="/assets/screenshots-webp/app-crm.webp" imagesrcset="/assets/screenshots-webp/app-crm-640.webp 640w, /assets/screenshots-webp/app-crm.webp 1280w" imagesizes="(max-width: 760px) 92vw, 620px" fetchpriority="high">' if en_path == "/" else "")}
  <link rel="stylesheet" href="{css_href}">{extra_css}
  <script type="application/ld+json">{schema_json}</script>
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
    <a class="dock-btn" href="{'/zh/contact' if zh else '/contact'}">{'联系支持' if zh else 'Support'}</a>
    <a class="dock-btn primary" href="{'/zh/products/buyer-radar' if zh else '/products/buyer-radar'}">{'免费下载 →' if zh else 'Free Download →'}</a>
  </div>
  <div id="bnCookieBanner" role="dialog" aria-label="{'Cookie 同意设置' if zh else 'Cookie consent'}" style="display:none;position:fixed;left:12px;right:12px;bottom:12px;z-index:9998;max-width:390px;background:#0f172a;color:#f8fafc;border:1px solid #334155;border-radius:14px;padding:14px 16px;box-shadow:0 16px 40px rgba(0,0,0,0.35);font-size:13px;line-height:1.5">
    <div style="margin-bottom:10px;color:#cbd5e1">{'必要功能始终可用。允许后，我们会使用 Google Analytics 4 统计访问与操作，并在联系表单中附上首次来源类别和入口路径。可随时在页脚修改。详见' if zh else 'You can use this site without analytics. If you accept, Google Analytics 4 measures visits and actions. Our contact form can include the first source category and entry path. Change this choice in the footer. See the '}<a href="{'/zh/privacy' if zh else '/privacy'}" style="color:#38bdf8;text-decoration:underline">{'隐私政策' if zh else 'Privacy Policy'}</a>{'。' if zh else '.'}</div>
    <div style="display:flex;gap:8px;justify-content:flex-end">
      <button type="button" id="bnCookieReject" style="min-height:40px;background:#1e293b;color:#f8fafc;border:1px solid #94a3b8;border-radius:8px;padding:7px 14px;font-size:14px;font-weight:700;cursor:pointer">{'仅必要' if zh else 'Reject'}</button>
      <button type="button" id="bnCookieAccept" style="min-height:40px;background:#1e293b;color:#f8fafc;border:1px solid #94a3b8;border-radius:8px;padding:7px 14px;font-size:14px;font-weight:700;cursor:pointer">{'允许统计' if zh else 'Accept'}</button>
    </div>
  </div>
  <script>{choice_ui}</script>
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
          <button type="button" class="wb-tab active" data-wb-tab="fission">{'🌐 支持 24 种语言检索' if zh else '🌐 Search in 24 languages'}</button>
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
          <div role="region" tabindex="0" aria-label="{'示例品牌和市场' if zh else 'Sample brands and markets'}" data-scroll-view class="table-scroll">
            <table class="demo-table">
              <thead><tr><th>{'目标市场' if zh else 'Market'}</th><th>{'品牌（虚构示例）' if zh else 'Brand (fictional)'}</th><th>{'独立站域名' if zh else 'Official Domain'}</th><th>{'官网公开的商务邮箱' if zh else 'Published business inbox'}</th><th>{'核验来源' if zh else 'Verification'}</th></tr></thead>
              <tbody id="simTableBody"></tbody>
            </table>
          </div>
        </div>
        <div class="wb-panel" data-wb-panel="social">
          <p style="margin:0 0 12px;font-size:13.5px;color:var(--ink-2)">{'把社媒帖子链接归一到品牌主页，再找到对应的官网（示例数据均为虚构）：' if zh else 'Turns social post links into the brand profile and its official website (sample data is fictional):'}</p>
          <div role="region" tabindex="0" aria-label="{'社媒示例' if zh else 'Sample social profiles'}" data-scroll-view class="table-scroll">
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
          <p style="margin:0 0 12px;font-size:13.5px;color:var(--ink-2)">{'先核对官网和联系渠道，筛除名单中介和无关客服信箱。根据公司资料起草，再由您逐封审核。以下为虚构示例。' if zh else 'Check the website and contact channel. Set aside brokers and unrelated support inboxes, then review each draft against your company profile. The examples below are fictional.'}</p>
          <div class="bento-grid" style="grid-template-columns:repeat(auto-fit,minmax(260px,1fr))">
            <div class="card" style="padding:16px">
              <span class="card-badge">🇫🇷 French draft · achats@ (example)</span>
              <p style="margin:0 0 6px;color:var(--ink);font-weight:700;font-size:15px">Maison Lavande (lavande.example)</p>
              <p style="font-size:12.5px;margin:0">"Bonjour l'équipe Lavande, En découvrant vos collections, nous vérifions systématiquement les tolérances et prototypes physiques avant série..."</p>
            </div>
            <div class="card" style="padding:16px;border-color:rgba(217,119,6,0.35)">
              <span class="card-badge" style="color:#B45309;background:rgba(245,158,11,0.14)">🛡️ 已跳过客服信箱与名单中介</span>
              <p style="margin:0 0 6px;color:var(--ink);font-weight:700;font-size:15px">kundenservice@shop.example / list-broker.example</p>
              <p style="font-size:12.5px;margin:0">{'本例将客服与名单中介排除。用官网公示页核对公司主体，再查供应商申请入口与实际负责品类。' if zh else 'This example sets aside the support desk and list broker. Match the business name, then look for an intake route that accepts the product category.'}</p>
            </div>
          </div>
        </div>
      </div>
    </div>"""

    def daily_workflow_html(zh: bool) -> str:
        steps = (
            [
                ("STEP 01 · 选市场", "用当地语言找经销商", "选择产品和地区，用当地语言查进口商、品牌商或批发商。检查生成的词是否符合当地叫法，优先阅读企业自己的产品页。"),
                ("STEP 02 · 看官网", "单独核实采购入口", "过滤常见客服和工单地址。用企业公示页核对公司身份，再查供应商申请页面，确认对方接受哪些品类。"),
                ("STEP 03 · 发信前核验", "确认联系方式和使用范围", "核对官网产品、联系依据、停联状态和邮箱路由。有效的 MX 记录只能说明投递路径，具体邮箱仍可能不可用。"),
                ("STEP 04 · 审核与发送", "逐封核对内容和发件节奏", "在人工审核流程中，先核对草稿、联系依据和退订状态，再通过公司邮箱发送。发件间隔会受限额与暂停影响。"),
            ]
            if zh
            else [
                ("STEP 01 · Pick markets", "Search in the local language", "Choose a product and region. Search for importers, brands or wholesalers and compare local terms with the words on their product pages."),
                ("STEP 02 · Read the website", "Check the supplier route", "Filter common support and help desk addresses. Check the operating company, then look for a supplier application that accepts your category."),
                ("STEP 03 · Check before sending", "Check the address and its purpose", "Review product fit, the basis for contact, suppression records and the mail route. A usable MX record cannot establish that a particular address accepts messages."),
                ("STEP 04 · Review and send", "Review each draft and check mailbox limits", "In manual review, check each draft, the basis for contact and any opt-outs. Mailbox limits and holds affect timing."),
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
          <div class="eyebrow">🎯 {'我们能帮您做什么' if zh else 'WHAT BuyerNova HELPS YOU DO'}</div>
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
          <div class="eyebrow">💰 {'选择研究方式' if zh else 'Comparing research methods'}</div>
          <h2>{'怎样分配买家研究和核验工作？' if zh else 'Which research work belongs with your team?'}</h2>
          <p>{'用同一个产品和目标市场试查，比较资料能否追溯、谁来复核，以及一年的总投入。' if zh else 'Try the same product and market with each method. Compare source quality, manual review and the cost of a year of use.'}</p>
        </div>
        <div data-scroll-view class="table-scroll" role="region" tabindex="0" aria-label="{'买家研究方法对照' if zh else 'Buyer research comparison'}">
          <table>
            <caption>{'同一目标市场下的研究分工' if zh else 'Research tasks for the same target market'}</caption>
            <thead>
              <tr>
                <th>{'核查项目' if zh else 'Decision'}</th>
                <th><strong>{esc(bname)}</strong></th>
                <th>{'人工查找' if zh else 'Manual research'}</th>
                <th>{'订阅数据服务' if zh else 'Data subscription'}</th>
              </tr>
            </thead>
            <tbody>
              <tr><th scope="row">{'查企业' if zh else 'Find companies'}</th><td>{'支持 24 种语言检索。逐家保留网址和原文名称。' if zh else 'Search in 24 languages. Save the original name and website.'}</td><td>{'查看企业目录、展商和公司官网，记录查询日期。' if zh else 'Read registries, exhibitor lists and company pages. Keep a dated source.'}</td><td>{'查看地区与品类覆盖范围，抽查资料更新日期。' if zh else 'Check market coverage and sample the update dates.'}</td></tr>
              <tr><th scope="row">{'找采购入口' if zh else 'Identify buying roles'}</th><td>{'过滤常见客服地址，再核实接受供应商申请的团队。' if zh else 'Filter common support addresses. Verify who accepts supplier requests.'}</td><td>{'查供应商说明及可受理的产品范围。' if zh else 'Check supplier instructions and eligible categories.'}</td><td>{'检查职位、在职状态、来源和允许用途。' if zh else 'Verify role, current employer, source and permitted use.'}</td></tr>
              <tr><th scope="row">{'联系前核查' if zh else 'Review contact'}</th><td>{'核对停联状态和实际发件账号。邮箱验证仍可能得出未知结果。' if zh else 'Check suppression and sender identity. Address verification can remain inconclusive.'}</td><td>{'查历史记录和退订名单，在发件前复核。' if zh else 'Review prior contact and opt-outs before writing.'}</td><td>{'确认能否导入停联名单并在所有席位生效。' if zh else 'Test whether suppression applies across seats and exports.'}</td></tr>
              <tr><th scope="row">{'档案交接' if zh else 'Plan a handover'}</th><td>{'本机 SQLite 保存记录。另查原件、备份及云盘设置。' if zh else 'Check local SQLite records, attachments, backups and cloud sync.'}</td><td>{'约定文件归属、版本和交接目录。' if zh else 'Agree on ownership, revisions and storage.'}</td><td>{'核对导出权限、保留期限及停用后的访问方式。' if zh else 'Check exports, retention and access after cancellation.'}</td></tr>
              <tr><th scope="row">{'投入核算' if zh else 'Compare cost'}</th><td>{'合计授权、检索服务、邮箱和复核工时。' if zh else 'Include the licence, search services, mail and reviewer time.'}</td><td>{'统计查找、核验和整理资料的工时。' if zh else 'Track time for discovery, verification and record keeping.'}</td><td>{'核对席位、积分、超额费用和合同周期。' if zh else 'Review seats, credits, overages and the contract term.'}</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>"""

    def full_faq_data(zh: bool) -> list[tuple[str, str, str]]:
        if zh:
            return [
                ("trial", "体验卡包含什么？如何申请升级抵扣？", "新电脑可以先试搜 3 次。24 小时体验卡每台电脑限一次，试用期暂不开放批量导出。48 小时内升级年卡可凭订单联系支持，全额抵扣 ¥39。"),
                ("trial", "下载后可以先试用吗？", "新设备可先免码试搜三次。选一个熟悉的产品词，核对结果里的公司身份、经营范围和联系方式，再判断是否适合现有业务。"),
                ("precision", "会不会找出一堆没用的售后客服邮箱？", "系统会过滤常见的售后、工单和退货地址，仍可能漏掉别名。优先查企业官网的供应商入口和采购部门。客服、批发销售和法律声明中的联系人各有用途，不能据此认定有人负责采购。找不到证据时保留未知。"),
                ("precision", "我是做冷门工业品 / 机械配件 / 定制包材的，也能搜到精准买家吗？", "可以按行业模板或自定义品类开始研究。例如输入精密五金件，分开检索进口商、经销商和品牌商，再逐家核对在售产品、采购入口和近期需求。产品匹配只说明值得继续研究。"),
                ("network", "在国内办公室网络环境下能正常使用吗？需要安装 Python 或买昂贵 API 吗？", "Windows 与 Mac 安装包内置运行环境。先用内置搜索试一次，结果取决于所在网络能访问的来源。自带搜索接口密钥（BYOK）和远程写作模型均为可选项，调用会向对应服务商发送检索词，费用与限额按您的服务商账号核算。"),
                ("safety", "绑定我们公司自己的腾讯企业邮 / 阿里企业邮 / Gmail 发信，会不会伤害发件域名？", "有风险。用自有企业邮发信同样受服务商限制。先核实联系依据、地址来源、域名认证和停发记录，检查当前审核模式及单箱限额。出现未知结果、投诉或异常退信时暂停排查。到达收件箱需要另行验证。"),
                ("safety", "买家资料保存在哪里？遇到系统安装警告怎么办？", "桌面端用本机 SQLite 保存买家资料。检索、邮件验证、收发邮件和远程 AI 会与相应服务通信。请查阅安全页了解凭据存储条件。遇到 Windows SmartScreen 或 Mac Gatekeeper 提示，先暂停并核对来源、版本与 SHA-256。校验值相符不能代替签名或公证。"),
                ("license", "重装或更换电脑后，怎样保留授权？", "先核对原订单、绑定设备和剩余换机次数。专业年卡每年含两次免费换机。团队年卡每年共用五次。更换前先备份并确认要替换的设备。更换授权不会自动迁移客户资料。"),
                ("license", "怎么付款和领取授权？更新包含多久？", "在线订单通过 Creem 结账，支付选项以当次收银台为准。网站列出的微信与支付宝人工渠道另行确认。专业年卡含 12 个月更新。付款后先核对订单状态，处理中请勿重复付款。"),
            ]
        return [
            ("trial", "What does the pass include and how do I claim credit?", "Try three searches on a new computer. The 24-hour pass is limited to one per machine and excludes bulk export. Upgrade to an annual plan within 48 hours and contact support with the receipts for full $9 credit."),
            ("trial", "Can I test BuyerNova with my own product keywords before paying?", "Yes. Install the Windows or macOS app on a new computer and try three searches without an activation code. Start with a familiar product and check the companies, websites and contact routes in the results."),
            ("precision", "How do you avoid useless support@ customer-service emails?", "The filters check common support, ticket and returns addresses. Aliases can slip through. Look for supplier instructions and procurement roles on the company site. A wholesale sales page or legal notice alone cannot verify a buyer. Leave the role unconfirmed when evidence is missing."),
            ("precision", "Does it work for industrial hardware, machinery, lighting, textiles, or custom OEM niches?", "Start with an industry template or a custom product. For precision hardware, for instance, search importers, distributors and brands separately. Check current products, supplier routes and purchase requests independently. Fit alone does not establish demand."),
            ("network", "Do I need Python, technical skills, or expensive third-party API subscriptions?", "The Windows and Mac downloads bundle their runtime. Try a built-in search first. Sources depend on network access. Optional BYOK search API keys and remote writing tools receive the content needed for a request and may consume paid credits on your account."),
            ("safety", "Will sending B2B outreach through BuyerNova hurt my Google Workspace, Microsoft 365, or corporate SMTP domain?", "Yes. Your provider still applies its rules to your domain and account. Verify the reason to contact, address source, domain authentication and suppression history. Check the active review mode and per-mailbox limits. Pause on unknown results, complaints or unusual bounces. Confirm inbox placement separately."),
            ("safety", "Where are buyer records stored, and what should I do if my system warns me?", "BuyerNova stores CRM records in local SQLite. Research, address checks, mail and remote AI can contact other services. See Security for credential storage details. If SmartScreen or Gatekeeper warns you, stop and check the source, version and SHA-256. A checksum cannot replace signing or notarization."),
            ("license", "How do I keep my licence after a reinstall or device change?", "Check the original order, existing device binding and transfers available. Annual Pro includes two free transfers a year and Team includes five across the account. Back up records and verify which device will be replaced. A licence transfer does not move CRM data."),
            ("license", "How do checkout, activation and updates work?", "Online orders use Creem. Check the methods shown at checkout. Manual WeChat Pay and Alipay options are handled separately. Pro includes 12 months of updates. Check the order status after payment. If still processing, do not pay again."),
        ]

    def faq_section_html(zh: bool, faqs: list[tuple[str, str, str]], *, billing: bool = False) -> str:
        tabs = (
            [("all", "全部问题"), ("trial", "免码试搜与24h体验卡"), ("network", "安装与联网"), ("precision", "找准商务联系人"), ("safety", "域名保护与本地安全"), ("license", "换机保障·付款")]
            if zh
            else [("all", "All Questions"), ("trial", "Sandbox & 24h Pass"), ("network", "Setup & connections"), ("precision", "Finding the Right Contact"), ("safety", "Deliverability & Privacy"), ("license", "PC Transfer & Billing")]
        )
        if billing:
            tabs = (
                [("all","全部问题"),("trial","先试用"),("order","付款与查单"),("license","换机与续期"),("refund","退款条件")]
                if zh else
                [("all","All questions"),("trial","Try first"),("order","Orders"),("license","Transfers & renewal"),("refund","Refunds")]
            )
        title = (
            ("付款后怎样查单、换机和申请退款？" if zh else "Orders, transfers and refunds")
            if billing else
            ("试用、联系核查与本机管理" if zh else "Trial searches, contact checks and local records")
        )
        tab_btns = "".join(
            f'<button type="button" class="faq-tab-btn {"active" if k == "all" else ""}" data-faq-cat="{k}" aria-pressed="{"true" if k == "all" else "false"}">{esc(lbl)}</button>'
            for k, lbl in tabs
        )
        items_html = "".join(
            f'<details class="faq-item" data-faq-item="{cat}"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>'
            for cat, q, a in faqs
        )
        return f"""
    <section class="section" style="padding-top:16px" id="faq">
      <div class="container prose" style="max-width:900px">
        <div class="section-head" style="margin-bottom:24px">
          <div class="eyebrow">❓ {'购买与激活前必读 · 透明答疑' if zh else 'FREQUENTLY ASKED QUESTIONS'}</div>
          <h2 id="faq-heading">{title}</h2>
        </div>
        <div class="faq-tabs" hidden role="group" aria-labelledby="faq-heading">{tab_btns}</div>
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
                    "从官方发布记录核对版本、来源与 SHA-256。哈希匹配只说明文件字节与对应校验值一致。若 Windows SmartScreen 或 macOS Gatekeeper 发出警告，请暂停安装，确认签名、公证状态和组织政策后再决定。",
                ),
                (
                    "客户档案和邮箱授权码具体保存在哪里？采用什么技术标准？",
                    '买家线索、跟进记录、报价单与 PI 台账保存在您本机硬盘的 <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener noreferrer">SQLite（WAL 模式）</a> 数据库中。附件另存，备份可能同步。下载版 5.1.0 的邮箱凭据在 Mac 优先使用 <a href="https://developer.apple.com/documentation/security/keychain_services" target="_blank" rel="noopener noreferrer">macOS Keychain</a>，在 Windows 上使用 <a href="https://learn.microsoft.com/en-us/windows/win32/api/dpapi/" target="_blank" rel="noopener noreferrer">Windows DPAPI</a>。Mac 钥匙串不可用时，旧组件可写入缺少同等保护的备用文件。',
                ),
                (
                    "怎样用企业公示页核对商务联系方式？",
                    '先核对网站运营主体。德国企业信息可以对照 <a href="https://www.gesetze-im-internet.de/ddg/__5.html">DDG 第 5 条</a> 所列范围。另查供应商申请说明，不能从公开邮箱推定采购权限或营销许可。',
                ),
                (
                    "发信前检查如何保护企业邮域名信誉？",
                    '核对收件域名的 DNS MX 记录和发件域名的 <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener noreferrer">IETF RFC 7208（SPF）</a> 配置。人工审核后按邮箱安排发送，默认计划从每天 30 封起，每周增加 10 封。出现硬退信时会按样本量和比例限速或暂停。<!-- kb:BN-F-0213 -->',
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
                    "Check the source, version and SHA-256 against the release record. A matching hash checks file integrity only. If SmartScreen or Gatekeeper displays a warning, stop and review signing, notarization and your IT policy.",
                ),
                (
                    "Where are buyer records and mailbox credentials stored on my computer?",
                    'Buyer profiles, quotes, PIs, and outreach logs live in a local <a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener noreferrer">SQLite (WAL mode)</a> database on your disk. Attachments are separate and backups may sync. The 5.1.0 download prefers <a href="https://developer.apple.com/documentation/security/keychain_services" target="_blank" rel="noopener noreferrer">Apple Keychain</a> on macOS and uses <a href="https://learn.microsoft.com/en-us/windows/win32/api/dpapi/" target="_blank" rel="noopener noreferrer">Microsoft DPAPI</a> on Windows. If Keychain fails, the Mac component can use a less protected file.',
                ),
                (
                    "Can a business notice identify a purchasing contact?",
                    'Use the notice to check the website operator. For Germany, see <a href="https://www.gesetze-im-internet.de/ddg/__5.html">DDG section 5</a>. Check supplier instructions separately. A published address alone establishes neither purchasing authority nor permission for marketing.',
                ),
                (
                    "How does pre-send verification protect my corporate email domain?",
                    'Review recipient MX records and check <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener noreferrer">IETF RFC 7208 (SPF)</a> on your sending domain. The default schedule starts at 30 per day and adds 10 each week. Hard bounces can slow or pause a mailbox depending on the sample size and rate.<!-- kb:BN-F-0213 -->',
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
                "查看在线结账与人工开通方式",
                "退款条件与年卡抵扣流程",
                "🔒 客户档案存本机 SQLite，联网功能按设置使用",
            ]
            if zh
            else [
                "⬇️ Free Download (3 No-Key Sandbox Searches)",
                "Review online and manual checkout",
                "Refund eligibility and annual upgrade credit",
                "🔒 Local SQLite records · Connected services use the network",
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
    <section class="bn-trust-bar-wrap container" aria-label="{'数据、软件和订单复核入口' if zh else 'Check storage, software and orders'}">
      <div class="bn-trust-bar">
        <div class="bn-trust-bar-head">
          <span class="bn-trust-bar-kicker">{'STORAGE, ACCESS &amp; LICENSING' if not zh else '数据存储、访问与授权'}</span>
        </div>
        <div class="bn-trust-bar-grid">
          <a class="bn-trust-item" href="{pfx_local}/privacy">
            <span class="bn-trust-ico" aria-hidden="true">🔒</span>
            <span class="bn-trust-copy">
              <strong>{'本机 SQLite 客户库' if zh else 'Local SQLite CRM'}</strong>
              <span>{'查看哪些操作需要联网' if zh else 'See which actions use the network'}</span>
            </span>
          </a>
          <a class="bn-trust-item" href="https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">
            <span class="bn-trust-ico" aria-hidden="true">🧩</span>
            <span class="bn-trust-copy">
              <strong>{'Chrome 扩展商店' if zh else 'Chrome Web Store'}</strong>
              <span>{'查看扩展版本与权限 ↗' if zh else 'Check the version and permissions ↗'}</span>
            </span>
          </a>
          <a class="bn-trust-item" href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn" target="_blank" rel="noopener noreferrer">
            <span class="bn-trust-ico" aria-hidden="true">🧩</span>
            <span class="bn-trust-copy">
              <strong>{'Edge 扩展商店' if zh else 'Edge Add-ons'}</strong>
              <span>{'查看 Edge 商店条目 ↗' if zh else 'View the Edge listing ↗'}</span>
            </span>
          </a>
          <a class="bn-trust-item" href="{pfx_local}/activate">
            <span class="bn-trust-ico" aria-hidden="true">💳</span>
            <span class="bn-trust-copy">
              <strong>{'Creem 在线结账' if zh else 'Creem checkout'}</strong>
              <span>{'在线结账 · 核对订单' if zh else 'Online checkout · Check your order'}</span>
            </span>
          </a>
          <a class="bn-trust-item" href="{pfx_local}/tools/domain-health-checker">
            <span class="bn-trust-ico" aria-hidden="true">🛡️</span>
            <span class="bn-trust-copy">
              <strong>{'核对 SPF / DMARC' if zh else 'Review SPF / DMARC'}</strong>
              <span>{'查找域名身份验证记录' if zh else 'Look up authentication records'}</span>
            </span>
          </a>
        </div>
      </div>
    </section>"""

    def list_price(p, currency):
        term = {"trial": "Pass", "monthly": "Monthly"}.get(p["id"], "Annual")
        return p["price" + currency + term]

    usd_offers = [list_price(p, "Usd") for p in pricing]

    def pricing_cards_html(zh: bool) -> str:
        """The four cards have the same identity in HTML, native links and checkout."""
        lang = "Zh" if zh else "En"
        pfx = "/zh" if zh else ""
        labels = ("试用", "短期", "单人全年", "团队全年") if zh else ("Trial", "Short term", "One desk", "Team")
        ids = ("trial", "monthly", "pro", "team")
        if tuple(p["id"] for p in pricing) != ids:
            raise ValueError("Check the four licence terms before publishing")
        basis = (
            "切换币种只调整标价的显示顺序。在线商品按美元配置。付款前请核对收银台显示的套餐、币种、税费和总额。如有出入，请先查证。"
            if zh else
            "Switching currency changes which list price appears first. Online products are set up in USD. Check the plan, currency, tax and total at checkout. Resolve any discrepancy before paying."
        )
        cards = []
        for p, tag in zip(pricing, labels):
            plan = p["id"]
            usd = f"${list_price(p, 'Usd'):,}"
            cny = f"¥{list_price(p, 'Cny'):,}"
            first, second = (cny, usd) if zh else (usd, cny)
            features = "".join(f"<li>{esc(line)}</li>" for line in p["features" + lang])
            cards.append(f"""
        <div class="card price-card{' featured' if p['popular'] else ''}" id="{plan}" data-offer="{plan}">
          <div>
            <span class="card-badge">{tag}</span>
            <h3 id="name-{plan}">{esc(p['name' + lang])}</h3>
            <div class="price-num" id="rates-{plan}" data-price-el data-usd="{usd}" data-cny="{cny}">
              <span>{first}</span> <small>{second}</small>
            </div>
            <div class="price-note">{esc(p['billingNote' + lang])}</div>
            <p>{esc(p['desc' + lang])}</p>
            <ul class="check-list">{features}</ul>
          </div>
          <a class="btn {'btn-primary' if p['popular'] else 'btn-secondary'}" href="{pfx}/activate?plan={plan}" data-direct-checkout="{plan}" aria-describedby="priceBasis name-{plan} rates-{plan}">{esc(p['cta' + lang])}</a>
        </div>""")
        return f"""
        <!-- kb:BN-F-0017 BN-F-0018 BN-F-0019 BN-F-0020 BN-F-0021 BN-F-0022 BN-F-0026 BN-F-0229 BN-F-0235 BN-F-0262 -->
        <div class="offer-comparison">
          <div data-price-controls class="billing-toggle-bar" hidden>
            <span id="displayCurrency">{'优先显示' if zh else 'Show first'}</span>
            <div class="seg-group" role="group" aria-labelledby="displayCurrency">
              <button type="button" class="seg-btn" aria-pressed="{'true' if zh else 'false'}" data-currency="CNY">CNY ¥</button>
              <button type="button" class="seg-btn" aria-pressed="{'false' if zh else 'true'}" data-currency="USD">USD $</button>
            </div>
          </div>
          <p id="priceBasis">{basis} <a href="{pfx}/contact">{'联系支持' if zh else 'Contact support'}</a></p>
          <div class="pricing-grid">{''.join(cards)}</div>
          <p class="offer-limits">{'所有方案均为一次性付款。检索、邮箱和模型服务可能另计费用。设备授权与客户档案分开迁移。' if zh else 'Each purchase covers one term. Search, email and model providers may charge separately. Move your records separately from the licence.'}</p>
        </div>"""

    # ── Build All 11 Bilingual Route Pairs (22 Static Pages) ──
    for zh in (False, True):
        pfx = "/zh" if zh else ""
        faqs = full_faq_data(zh)
        billing_faqs = [
            ("trial","试搜、体验卡和专业版怎么选？","先用新电脑的三次免费检索核实结果。短时评估可选 24 小时体验卡，它不开放批量导出。需要导出名单或跨日跟进时，请比较专业 30 天卡与年卡。"),
            ("trial","怎样申请将体验卡费用抵扣年卡？","在 48 小时内升级年卡后，请保留两笔订单的凭证并联系支持核对抵扣。不确定是否已经扣款时，请先查订单再付款。"),
            ("order","切换币种后按什么金额付款？","页面切换币种用于比较标价。付款前在实际结账页核对方案、币种和应付总额。如使用人工渠道，请先让支持确认订单与收款信息。"),
            ("order","已经扣款，页面还在处理中，怎么办？","先保留订单号和付款时间，回到原订单核对状态。若暂时没有激活凭据，联系支持查单。避免重复下单，也不要公开完整设备码或激活口令。"),
            ("license","团队版的换机额度按人分配吗？","团队年卡最多绑定 5 台电脑，整份订单每年共享 5 次换机。更换前核对要退出的设备。本机保存的客户资料与附件需另行迁移。"),
            ("license","项目结束后会自动续费吗？","官网列出的授权为一次性购买，到期后按需重新购买。另行订阅的邮箱、搜索或模型服务由各自的服务商管理。"),
            ("refund","误购或技术故障如何处理？","重复购买同一套餐时，请保留两份付款凭证。购买后 7 天内，未激活的月卡或年卡、符合条件且 48 小时内未解决的技术问题可按政策申请退款。已激活的体验卡不在退款范围内。"),
        ] if zh else [
            ("trial","Should I try a search, buy a pass or choose Pro?","Start with three free searches on a new computer. The 24-hour pass lets you evaluate the workflow without bulk export. Compare Pro for 30 days with annual access if you need exports or ongoing follow-up."),
            ("trial","How do I apply the pass price to an annual purchase?","If you upgrade within 48 hours, keep both order receipts and contact support to check the credit. Verify the original payment status before making another purchase."),
            ("order","Which currency will I pay in?","Use the currency switch to compare listed prices. Check the actual plan, currency and total at checkout. For manual payments, confirm the order and payment instructions with support first."),
            ("order","My payment went through. Why is the page still processing?","Payment and credential issuance can finish at different times. Check the original order and retain the order reference and time. Contact support before trying again. Keep device IDs and activation codes private."),
            ("license","How does a team share transfers?","An annual Team order covers up to five computers with five transfers shared across the order each year. Confirm the device to be retired before proceeding. Move local customer files and attachments separately."),
            ("license","Will my licence renew when the project ends?","The licences shown here are one-time purchases. Buy again when access expires if you need another term. Review separate mailbox, search and model subscriptions with their providers."),
            ("refund","What if I paid twice or cannot run the application?","Keep both receipts for a duplicate order. The seven-day policy covers unactivated monthly or annual codes and qualifying technical faults unresolved within 48 hours. Activated trial passes are excluded."),
        ]
        faq_schema = {
            "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for _, q, a in faqs],
        }
        software_schema = {
            "@type": "SoftwareApplication",
            "name": "BuyerNova",
            "sameAs": [brand["buyerRadarRepoUrl"]],
            "softwareVersion": dl["latestVersion"],
            "applicationCategory": "BusinessApplication",
            "operatingSystem": "Windows 10, Windows 11, macOS 12+",
            "offers": {
                "@type": "AggregateOffer",
                "lowPrice": str(min(usd_offers)),
                "highPrice": str(max(usd_offers)),
                "priceCurrency": "USD",
                "offerCount": str(len(usd_offers)),
            },
            "publisher": {"@id": f"{site_url}/#organization"},
            "dateModified": LASTMOD_TOKEN,
        }

        prod_cards = "".join(
            f"""
        <div class="card">
          <span class="card-badge">{esc(p['badgeZh'] if zh else p['badgeEn'])}</span>
          <h2>{esc(p['nameZh'] if zh else p['nameEn'])}</h2>
          <p>{esc(p['pitchZh'] if zh else p['pitchEn'])}</p>
          <ul class="check-list">{''.join(f'<li>{esc(x)}</li>' for x in (p['highlightsZh'] if zh else p['highlightsEn']))}</ul>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
            <a style="font-weight:600;font-size:14px" href="{pfx}/pricing">{esc(p['priceFromZh'] if zh else p['priceFromEn'])}</a>
            <a class="btn btn-secondary btn-sm" href="{esc(p['urlZh'] if zh else p['urlEn'])}">{esc(p['ctaPrimaryZh'] if zh else p['ctaPrimaryEn'])}</a>
          </div>
          <p style="margin:.9rem 0 0;font-size:14px"><a href="{esc(p.get('repoUrl', brand['buyerRadarRepoUrl'] + '/releases'))}">{esc(p.get('repoLabelZh' if zh else 'repoLabelEn', '核对桌面版本与安装包' if zh else 'Check desktop releases and installers'))} ↗</a></p>
        </div>"""
            for p in products
        )

        # A correction advances dateModified in the guide, sitemap and directory.
        # Keep recommendations stable unless an editor explicitly features the guide again.
        def feature_date(guide):
            return guide.get("featureDate", guide.get("dateModified", ""))

        latest_guides = [
            a
            for _, a in sorted(
                enumerate(articles),
                key=lambda t: (feature_date(t[1]), t[1].get("datePublished", ""), t[0]),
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

        sol_routes = list(markets.get("routes") or [])
        sol_idx = 0 if zh else 1
        featured_sols = list(reversed(sol_routes[-6:])) if len(sol_routes) >= 6 else sol_routes
        sol_group_labels = {
            "market": ("区域主体核验", "REGIONAL REGISTER CHECK"),
            "sector": ("行业采购核验", "SECTOR SOURCING PLAYBOOK"),
            "work": ("域名与交接核查", "DOMAIN & CRM HANDOVER"),
        }
        featured_solution_cards = "".join(
            f"""
        <article class="card" style="display:flex;flex-direction:column;justify-content:space-between;gap:12px">
          <div>
            <span class="card-badge">{esc(sol_group_labels.get(c.get('group', 'sector'), ('行业采购核验', 'VERIFICATION PLAYBOOK'))[sol_idx])}</span>
            <h3 style="font-size:18px;line-height:1.35"><a href="{pfx}/solutions/{esc(c['slug'])}">{esc((c.get('heading') or c['title'])[sol_idx])}</a></h3>
            <p style="margin:0;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden">{esc((c.get('short') or c.get('meta') or ['',''])[sol_idx])}</p>
          </div>
          <div><a class="btn btn-secondary btn-sm" href="{pfx}/solutions/{esc(c['slug'])}">{'查看核验表 →' if zh else 'Open Playbook →'}</a></div>
        </article>"""
            for c in featured_sols
        )
        all_solution_chips = " · ".join(
            f'<a href="{pfx}/solutions/{esc(c["slug"])}">{esc((c.get("heading") or c["title"])[sol_idx])}</a>'
            for c in sol_routes
        )

        # The transcript stays readable with no script and no MP4 request.
        film_transcript = "".join(
            f'<li><a href="{film_url}#t={cue["start"]}" data-film-cue="{cue["start"]}" aria-controls="bnProductFilm">'
            f'<span>00:{cue["start"]:04.1f}</span> <span>{esc(cue["zh" if zh else "en"])}</span></a></li>'
            for cue in film_cues)
        study_summary = f"""
    <section class="section" style="padding:14px 0 6px" id="verified-field-benchmark">
      <!-- kb:BN-F-0028 BN-F-0032 BN-F-0048 BN-F-0070 BN-F-0071 BN-F-0072 BN-F-0076 BN-F-0205 BN-F-0206 -->
      <div class="container">
        <div class="card" style="border:1.5px solid rgba(10,123,104,0.32);background:rgba(16,185,129,0.04);padding:20px">
          <div class="eyebrow" style="margin-bottom:6px">{'2026 年 11 月 30 日至 12 月 13 日 · 覆盖 1,263 个域名' if zh else '30 Nov to 13 Dec 2026 · 1,263 domains'} <a class="bn-cite" href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026#study-1" aria-label="{'查原始分组表 ' if zh else 'See source table '}1">[1]</a></div><!-- kb:BN-F-0205 BN-F-0206 BN-F-0207 BN-F-0208 BN-F-0213 -->
          <h2 style="margin:0 0 12px;font-size:21px">{'看懂硬退信记录，先分清两组样本' if zh else 'How many domains recorded a hard bounce?'}</h2>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:12px">
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">01 · {'按核验标签分组' if zh else 'BY VERIFICATION TAG'}</div>
              <div style="font-size:26px;font-weight:800;line-height:1.15;color:var(--text);margin-bottom:6px">6.20% <span style="font-size:13px;font-weight:600;color:var(--muted)">vs 1.02%</span> <a class="bn-cite" href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026#study-1" aria-label="{'查原始分组表 ' if zh else 'See source table '}1">[1]</a></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'未标记组 48/774，有核验标签组 5/489' if zh else 'A hard bounce affected 48/774 untagged domains and 5/489 tagged domains'} <a class="bn-cite" href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026#study-1">[1] {'查看分组' if zh else 'See counts'}</a></p>
              <p style="margin:6px 0 0;font-size:13px;color:var(--muted)">{'两组名单和时段不同，无法判定因果。' if zh else 'Different lists and time periods make it impossible to infer cause.'}</p>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">02 · {'按核验结果细分' if zh else 'INSIDE THE TAGGED GROUP'}</div>
              <div style="font-size:26px;font-weight:800;line-height:1.15;color:var(--text);margin-bottom:6px">0 / 248 <span style="font-size:13px;font-weight:600;color:var(--muted)">{'SMTP 已确认组' if zh else 'SMTP-confirmed'}</span> <a class="bn-cite" href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026#study-1" aria-label="{'查原始分组表 ' if zh else 'See source table '}1">[1]</a></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'只查 MX 的一组为 5/229，接收所有地址的一组为 0/12' if zh else 'The MX-only group recorded 5/229 and the catch-all group 0/12'} <a class="bn-cite" href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026#study-1">[1] {'查看分组' if zh else 'See counts'}</a></p>
              <p style="margin:6px 0 0;font-size:13px;color:var(--muted)">{'服务器应答无法证明进入收件箱。' if zh else 'Server responses cannot establish inbox placement.'}</p>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">03 · {'独立回信账号' if zh else 'REPLY ACCOUNTS'}</div>
              <div style="font-size:26px;font-weight:800;line-height:1.15;color:var(--text);margin-bottom:6px">9 <span style="font-size:13px;font-weight:600;color:var(--muted)">{'个账号 · 20 条标记消息' if zh else 'accounts · 20 tagged messages'}</span> <a class="bn-cite" href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026#study-2" aria-label="{'查原始分组表 ' if zh else 'See source table '}2">[2]</a></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'分类的 36 条入站消息中有 20 条带意向标签，来自 9 个账号' if zh else 'Of 36 inbound messages, 20 from nine accounts carried an intent label'} <a class="bn-cite" href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026#study-2">[2] {'查看分组' if zh else 'See counts'}</a></p>
              <p style="margin:6px 0 0;font-size:13px;color:var(--muted)">{'是否属于有效询盘，仍须逐条复核。' if zh else 'Each needs individual review before it counts as a qualified inquiry.'}</p>
            </div>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:14px">
            <a class="btn btn-secondary btn-sm" href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">📑 {'查看两组明细、分母与统计限制 →' if zh else 'See cohort counts, denominators and limits →'}</a>
            <a class="btn btn-primary btn-sm" href="{pfx}/download">⬇️ {'免费下载桌面端（免码试搜 3 次）→' if zh else 'Free Download Desktop App (3 Sandbox Searches) →'}</a>
          </div>
        </div>
      </div>
    </section>"""
        open_ecosystem_section = f"""
    <section class="section" style="padding:10px 0 8px" id="open-ecosystem-benchmarks">
      <!-- kb:BN-F-0205 BN-F-0220 BN-F-0234 -->
      <div class="container">
        <div class="card" style="padding:20px;border:1px solid var(--border);background:var(--surface)">
          <div class="eyebrow" style="margin-bottom:6px">{'开源生态与可复核工程基准 · 零虚构客户证言' if zh else 'OPEN ECOSYSTEM &amp; REPRODUCIBLE ENGINEERING BENCHMARKS'}</div>
          <h2 style="margin:0 0 8px;font-size:21px">{'公开上架的浏览器扩展、MIT 开源包与 CERN Zenodo 可引用数据集' if zh else 'Inspect Our Live Extensions, MIT npm/MCP Package, and CERN Zenodo Dataset'}</h2>
          <p style="margin:0 0 14px;font-size:14px;color:var(--muted)">{'我们不放无法查证的匿名好评，只提供可直接核对版本号、权限、源码提交与原始 CSV 分母的公开资产。' if zh else 'Instead of unverifiable testimonials, every core engineering claim links to a public store listing, MIT repository, or peer-citable research dataset.'}</p>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(220px,95%),1fr));gap:12px">
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--bg)">
              <strong style="display:block;font-size:14.5px;margin-bottom:4px">{'Chrome 与 Edge 官方扩展' if zh else 'Chrome &amp; Edge Extensions'}</strong>
              <p style="margin:0 0 8px;font-size:13px;color:var(--muted)">{'SEO &amp; GEO Auditor 上架双浏览器商店，本地核对 13 项原始 HTML 与 DOM 页面证据。' if zh else 'SEO &amp; GEO Auditor runs 13 raw HTML vs DOM and AI crawler readiness checks in your browser.'}</p>
              <p style="margin:0;font-size:13px"><a href="https://chromewebstore.google.com/detail/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">Chrome ↗</a> · <a href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn" target="_blank" rel="noopener">Edge ↗</a> · <a href="{pfx}/products/seo-geo-auditor">{'产品说明 →' if zh else 'Overview →'}</a></p>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--bg)">
              <strong style="display:block;font-size:14.5px;margin-bottom:4px">{'MIT 开源 npm CLI 与 MCP' if zh else 'MIT npm CLI &amp; Local MCP'}</strong>
              <p style="margin:0 0 8px;font-size:13px;color:var(--muted)">{'open-backlink-kit 在 npm 与 GitHub 公开维护，3.4.0 源码内置 8 项本地 stdio MCP 工具。' if zh else 'open-backlink-kit ships under MIT on npm and GitHub with eight local stdio MCP tools in 3.4.0.'}</p>
              <p style="margin:0;font-size:13px"><a href="https://www.npmjs.com/package/open-backlink-kit" target="_blank" rel="noopener">npm ↗</a> · <a href="https://github.com/Alexanderhe1212/open-backlink-kit" target="_blank" rel="noopener">GitHub ↗</a> · <a href="{pfx}/integrations#mcp-server">MCP →</a></p>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--bg)">
              <strong style="display:block;font-size:14.5px;margin-bottom:4px">{'CERN Zenodo 1,263 域名样本' if zh else 'CERN Zenodo 1,263-Domain DOI'}</strong>
              <p style="margin:0 0 8px;font-size:13px;color:var(--muted)">{'公开归档 1,263 个外联域名的硬退信与回复分类汇总 CSV，保留完整分母与观测边界。' if zh else 'Peer-citable aggregate CSV dataset covering 1,263 contacted domains with explicit cohort limits.'}</p>
              <p style="margin:0;font-size:13px"><a href="https://doi.org/10.5281/zenodo.25276021" target="_blank" rel="noopener">DOI: 10.5281/zenodo.25276021 ↗</a></p>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--bg)">
              <strong style="display:block;font-size:14.5px;margin-bottom:4px">{'公开桌面端构建与 SHA-256' if zh else 'Public Releases &amp; SHA-256'}</strong>
              <p style="margin:0 0 8px;font-size:13px;color:var(--muted)">{'macOS 与 Windows 安装包托管于公开 GitHub Releases，附版本日志与 SHA256SUMS 校验单。' if zh else 'Official macOS and Windows installers are hosted on GitHub Releases with SHA256SUMS manifests.'}</p>
              <p style="margin:0;font-size:13px"><a href="https://github.com/Alexanderhe1212/buyer-radar-releases" target="_blank" rel="noopener">Releases ↗</a> · <a href="{pfx}/tools/mx-smtp-mailbox-verifier">{'在线 MX 核验 →' if zh else 'MX Verifier →'}</a></p>
            </div>
          </div>
        </div>
      </div>
    </section>"""
        hero_preview_widget = f"""
    <section class="bn-pw-section container" id="product-preview" aria-label="{'BuyerNova 免登录三步交互预览（示例数据）' if zh else 'BuyerNova No-Login 3-Step Interactive Product Preview (Sample Data)'}">
      <div class="bn-pw-shell">
        <div class="bn-pw-header">
          <div class="bn-pw-title-group">
            <span class="bn-pw-kicker">{'交互预览 · 虚构企业与示例数据' if zh else 'Interactive preview · Fictional companies and sample data'}</span>
            <h2 class="bn-pw-heading">{'从研究企业到复核报价，试走一遍外贸工作流' if zh else 'Walk through a buyer review, a sending plan and a sample quote'}</h2>
          </div>
          <div class="bn-pw-tabs" role="tablist" aria-label="{'产品核心工作流步骤切换' if zh else 'Product workflow preview tabs'}">
            <button type="button" role="tab" aria-selected="true" tabindex="0" aria-controls="bn-pw-panel-discover" id="bn-pw-tab-discover" class="bn-pw-tab active" data-pw-tab="discover">{'1. 买家线索' if zh else '1. Prospects'}</button>
            <button type="button" role="tab" aria-selected="false" tabindex="-1" aria-controls="bn-pw-panel-outreach" id="bn-pw-tab-outreach" class="bn-pw-tab" data-pw-tab="outreach">{'2. 发信计划' if zh else '2. Sending plan'}</button>
            <button type="button" role="tab" aria-selected="false" tabindex="-1" aria-controls="bn-pw-panel-crm" id="bn-pw-tab-crm" class="bn-pw-tab" data-pw-tab="crm">{'3. 跟进与报价' if zh else '3. Follow-up & quotes'}</button>
          </div>
        </div>

        <div class="bn-pw-window">
          <div class="bn-pw-chrome">
            <div class="bn-pw-dots" aria-hidden="true"><i style="background:#FF5F56"></i><i style="background:#FFBD2E"></i><i style="background:#27C93F"></i></div>
            <div class="bn-pw-win-title">BuyerNova Desktop v{esc(dl['latestVersion'])} · {'本地优先 B2B 买家研究与外贸 CRM' if zh else 'Local-First B2B Buyer Research &amp; Export CRM'}</div>
            <div class="bn-pw-sample-badge">{'示例外贸工作流（虚构样本）' if zh else 'Sample Export Workflow'}</div>
          </div>

          <div class="bn-pw-panels">
            <div class="bn-pw-panel active" id="bn-pw-panel-discover" role="tabpanel" aria-labelledby="bn-pw-tab-discover" data-pw-panel="discover">
              <div class="bn-pw-toolbar">
                <span class="bn-pw-query">{'选择一家示例企业' if zh else 'Choose a sample company'}</span>
                <div class="bn-pw-subtabs" role="group" aria-label="{'示例买家切换' if zh else 'Sample buyer selector'}">
                  <button type="button" class="bn-pw-subtab active" data-pw-buyer="de" aria-pressed="true">🇩🇪 Nordlicht Kerzen</button>
                  <button type="button" class="bn-pw-subtab" data-pw-buyer="fr" aria-pressed="false">🇫🇷 Maison Solene</button>
                  <button type="button" class="bn-pw-subtab" data-pw-buyer="nl" aria-pressed="false">🇳🇱 Kustlijn Cosmetics</button>
                </div>
              </div>
              <div class="bn-pw-split">
                <div class="bn-pw-card" aria-live="polite">
                  <div class="bn-pw-card-top">
                    <div>
                      <span class="bn-pw-card-label">{'示例买家企业卡片' if zh else 'Sample Buyer Company Card'}</span>
                      <h3 class="bn-pw-card-name" data-pw-field="company">Nordlicht Kerzen GmbH</h3>
                    </div>
                    <span class="bn-pw-tag warn" data-pw-field="fit">{'德语线索' if zh else 'German source'}</span>
                  </div>
                  <dl class="bn-pw-kv">
                    <div>
                      <dt>{'示例域名' if zh else 'Sample domain'}</dt>
                      <dd><code data-pw-field="domain">nordlicht-kerzen.example</code></dd>
                    </div>
                    <div>
                      <dt>{'候选地址' if zh else 'Candidate address'}</dt>
                      <dd><code data-pw-field="email">einkauf@nordlicht-kerzen.example</code> <span class="bn-pw-inline-review" data-pw-field="mx">{'角色待核' if zh else 'Unconfirmed role'}</span></dd>
                    </div>
                    <div>
                      <dt>{'市场与页面线索' if zh else 'Market and source'}</dt>
                      <dd data-pw-field="market">{'🇩🇪 德国 · Impressum 可核公司信息，采购职责待查' if zh else '🇩🇪 Germany · Impressum identifies the business. Check purchasing roles separately.'}</dd>
                    </div>
                  </dl>
                  <div class="bn-pw-privacy-badge">
                    <span>🔒</span>
                    <span>{'客户档案 · 本机 SQLite' if zh else 'CRM records · Local SQLite'}</span>
                  </div>
                </div>

                <section class="bn-pw-sources" aria-labelledby="bn-pw-sources-title">
                    <h3 id="bn-pw-sources-title">{'邮箱用途初筛 · 示例' if zh else 'Sample inbox review'}</h3>
                      <ul role="list">







                      <li>
                        <code>einkauf@nordlicht-kerzen.example</code>
                        <span>{'德语采购词 · 角色待核' if zh else 'German buying term · Verify role'}</span>
                        <span class="bn-pw-tag warn">{'已保存' if zh else 'Saved'}</span>
                      </li>
                      <li>
                        <code>achats@maison-solene.example</code>
                        <span>{'法语采购词 · 角色待核' if zh else 'French buying term · Verify role'}</span>
                        <span class="bn-pw-tag warn">{'已保存' if zh else 'Saved'}</span>
                      </li>
                      <li>
                        <code>kundenservice@shop-demo.example</code>
                        <span>{'客服用途 · 单独分类' if zh else 'Customer support · Separate channel'}</span>
                        <span class="bn-pw-tag warn">{'跳过' if zh else 'Skipped'}</span>
                      </li>
                      <li>
                        <code>datenschutz@firma-demo.example</code>
                        <span>{'隐私用途 · 不作采购联系人' if zh else 'Privacy · Excluded from buying contacts'}</span>
                        <span class="bn-pw-tag block">{'排除' if zh else 'Excluded'}</span>
                      </li>
                    </ul>
                  </section>

              </div>
              <div class="bn-pw-status">
                <span>🔒 {'本机 SQLite 存档，搜索和邮箱服务需要联网' if zh else 'Local SQLite records. Search and email use network services.'}</span>
                <span>🛡️ {'邮箱前缀和服务器响应都无法确认采购职责或需求' if zh else 'Confirm the role and need separately from the address and mail server response.'}</span>
              </div>
            </div>

            <div class="bn-pw-panel" id="bn-pw-panel-outreach" role="tabpanel" aria-labelledby="bn-pw-tab-outreach" data-pw-panel="outreach">
              <div class="bn-pw-toolbar">
                <h3 class="bn-pw-query" style="margin:0">{'计算示例 · 切换周次查看额度' if zh else 'Worked example · Compare weekly caps'}</h3>
                <div class="bn-pw-subtabs" role="group" aria-label="{'每周阶梯配额预览' if zh else 'Weekly ramp-up selector'}">
                  <button type="button" class="bn-pw-subtab active" data-pw-week="1" aria-pressed="true">{'第 1 周 · 30/天' if zh else 'Week 1 · 30/day'}</button>
                  <button type="button" class="bn-pw-subtab" data-pw-week="2" aria-pressed="false">{'第 2 周 · 40/天' if zh else 'Week 2 · 40/day'}</button>
                  <button type="button" class="bn-pw-subtab" data-pw-week="3" aria-pressed="false">{'第 3 周 · 50/天' if zh else 'Week 3 · 50/day'}</button>
                  <button type="button" class="bn-pw-subtab" data-pw-week="4" aria-pressed="false">{'第 4 周 · 60/天' if zh else 'Week 4 · 60/day'}</button>
                </div>
              </div>
              <div class="bn-pw-metrics bn-pw-metrics-4">
                <div class="bn-pw-metric">
                  <span>{'域名认证示意' if zh else 'Example authentication'}</span>
                  <strong class="bn-pw-text-ok">SPF / DKIM / DMARC: PASS</strong>
                </div>
                <div class="bn-pw-metric">
                  <span>{'示例上限' if zh else 'Example limit'}</span>
                  <strong data-pw-ramp="cap">{'30 封/天' if zh else '30 per day'}</strong>
                </div>
                <div class="bn-pw-metric">
                  <span>{'单邮箱硬退信示例' if zh else 'One mailbox · example'}</span>
                  <strong class="bn-pw-text-ok">{'1 / 125 封 · 0.8%' if zh else '1 / 125 · 0.8%'}</strong>
                </div>
                <div class="bn-pw-metric">
                  <span>{'示例时段 · 冬季' if zh else 'Example window · winter'}</span>
                  <strong>09:00-11:30 CET</strong>
                </div>
              </div>
              <div class="bn-pw-meter-card" aria-live="polite">
                <div class="bn-pw-meter-row">
                  <div class="bn-pw-meter-head">
                    <span>{'当日额度使用示例' if zh else 'Daily use · example'}</span>
                    <strong data-pw-ramp="progress-label">{'18 / 30 封 · 60%' if zh else '18 / 30 sent · 60%'}</strong>
                  </div>
                  <div class="bn-pw-meter-bar" role="progressbar" aria-label="{'当日阶梯配额进度' if zh else 'Daily ramp quota progress'}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="60" data-pw-ramp="bar-wrap">
                    <div class="bn-pw-meter-fill ok" style="width:60%" data-pw-ramp="bar-fill"></div>
                  </div>
                </div>
                <div class="bn-pw-meter-row">
                  <div class="bn-pw-meter-head">
                    <span>{'近 7 天首封示例' if zh else 'Seven-day example'}</span>
                    <strong class="bn-pw-text-ok">{'125 封首封中有 1 封硬退信' if zh else '1 hard bounce in 125 first contacts'}</strong>
                  </div>
                  <div class="bn-pw-meter-bar" role="meter" aria-label="{'首封硬退信率示例' if zh else 'Example first-contact hard-bounce rate'}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0.8" aria-valuetext="0.8%">
                    <div class="bn-pw-meter-fill safe" style="width:0.8%"></div>
                  </div>
                </div>
              </div>
              <div class="bn-pw-status">
                <span>🔐 {'绑定邮箱前，先核对本机的凭据保存方式' if zh else 'Check local credential storage before connecting a mailbox'}</span>
                <span>✉️ {'通过自有企业邮发送，投递结果需另核实' if zh else 'Send via your own mailbox. Check delivery separately.'}</span>
              </div>
            </div>

            <div class="bn-pw-panel" id="bn-pw-panel-crm" role="tabpanel" aria-labelledby="bn-pw-tab-crm" data-pw-panel="crm">
              <div class="bn-pw-split">
                <div class="bn-pw-card">
                  <div class="bn-pw-card-top">
                    <div>
                      <h3 class="bn-pw-card-label" style="margin:0">{'计算示例 · 统一收件箱' if zh else 'Worked example · Unified inbox'}</h3>
                      <div class="bn-pw-card-name">{'IMAP 回信命中后复核跟进状态' if zh else 'Review follow-up status after a reply matches by IMAP'}</div>
                    </div>
                  </div>
                  <div class="bn-pw-inbox-list">
                    <div class="bn-pw-inbox-item">
                      <div>
                        <strong>🇩🇪 Nordlicht Kerzen GmbH</strong>
                        <p>{'收到 1,000 套礼盒的询价后，暂停该示例的后续邮件' if zh else 'A reply asks for 1,000 gift boxes. The sample sequence is paused.'}</p>
                      </div>
                      <span class="bn-pw-tag info">{'已回信 · 已停发' if zh else 'Replied · Stopped'}</span>
                    </div>
                    <div class="bn-pw-inbox-item">
                      <div>
                        <strong>🇫🇷 Maison Solene Parfums</strong>
                        <p>{'法语报价邮件与手动记录的 WhatsApp 沟通已归档' if zh else 'Saved a French quote and manual WhatsApp notes'}</p>
                      </div>
                      <span class="bn-pw-tag ok">{'报价跟进中' if zh else 'Quote Active'}</span>
                    </div>
                    <div class="bn-pw-inbox-item">
                      <div>
                        <strong>🇳🇱 Kustlijn Cosmetics BV</strong>
                        <p>{'待人工复核打样规格后发送下一步跟进' if zh else 'Awaiting human review of sample specs before next step'}</p>
                      </div>
                      <span class="bn-pw-tag warn">{'待人工确认' if zh else 'Review Draft'}</span>
                    </div>
                  </div>
                </div>

                <div class="bn-pw-card bn-pw-quote-card" aria-live="polite">
                  <div class="bn-pw-card-top">
                    <div>
                      <h3 class="bn-pw-card-label" style="margin:0">{'报价算例 · 价格和交期待核' if zh else 'Worked example · Check price and timing'}</h3>
                      <div class="bn-pw-card-name" data-pw-quote="title">{'FOB 宁波 · 样单报价草稿' if zh else 'FOB Ningbo · Sample Quote Draft'}</div>
                    </div>
                    <div class="bn-pw-incoterm-row" role="group" aria-label="{'贸易术语切换' if zh else 'Incoterms selector'}">
                      <button type="button" class="bn-pw-incoterm-btn active" data-pw-incoterm="FOB" aria-pressed="true">FOB</button>
                      <button type="button" class="bn-pw-incoterm-btn" data-pw-incoterm="CIF" aria-pressed="false">CIF</button>
                      <button type="button" class="bn-pw-incoterm-btn" data-pw-incoterm="DDP" aria-pressed="false">DDP</button>
                    </div>
                  </div>
                  <dl class="bn-pw-kv">
                    <div>
                      <dt>{'示例买家与条款' if zh else 'Buyer &amp; Incoterm'}</dt>
                      <dd data-pw-quote="route">{'Nordlicht Kerzen GmbH · FOB Ningbo Port' if zh else 'Nordlicht Kerzen GmbH · FOB Ningbo Port'}</dd>
                    </div>
                    <div>
                      <dt>{'示例单价与起订量' if zh else 'Sample Unit Price &amp; MOQ'}</dt>
                      <dd><strong data-pw-quote="price">$4.80 / unit · MOQ 1,000</strong></dd>
                    </div>
                    <div>
                      <dt>{'预计交期与包含项' if zh else 'Lead Time &amp; Included Scope'}</dt>
                      <dd data-pw-quote="scope">{'示例 18–22 天 · 含出口包装和报关，未含海运' if zh else 'Example 18–22 days · Export packing and clearance, excluding ocean freight'}</dd>
                    </div>
                  </dl>
                  <div class="bn-pw-privacy-badge">
                    <span>💾</span>
                    <span>{'本机 SQLite · 备份位置可在设置中核对' if zh else 'Local SQLite · Review backup locations in Settings'}</span>
                  </div>
                </div>
              </div>
              <div class="bn-pw-status">
                <span>📁 {'档案保存在本机。iCloud 或 OneDrive 同步目录可能另有副本。' if zh else 'Records live on this device. iCloud or OneDrive folders may hold additional copies.'}</span>
                <span>⚡ {'可离线查已保存的档案，联网服务与备份需单独核对。' if zh else 'Open saved records offline. Check connected services and backups separately.'}</span>
              </div>
            </div>
          </div>
        </div>

        <div class="bn-pw-footer">
          <span class="bn-pw-foot-note">{'想在本机真实跑一遍？下载官方 macOS / Windows 桌面端，新机免激活码免费试搜 3 次。' if zh else 'Ready to test on your own product keywords? Download the desktop app for 3 free sandbox searches, no code required.'}</span>
          <div class="bn-pw-foot-actions">
            <a class="btn btn-primary btn-sm" href="{pfx}/download">{'⬇️ 免费下载桌面端（免码试搜 3 次）→' if zh else '⬇️ Download Free Desktop App (3 Sandbox Searches) →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/tools">{'🧰 免费发信诊断工具 →' if zh else '🧰 Free Deliverability Tools →'}</a>
          </div>
        </div>
      </div>
    </section>"""

        home_body = f"""
    <section class="hero">
      <div class="container">
        <div class="k-badge"><span class="pulse-ring"></span>BuyerNova {esc(dl['latestVersion'])} · {'本地优先 B2B 买家研究与外贸 CRM · macOS & Windows' if zh else 'Local-First B2B Buyer Research & Export CRM · macOS & Windows'}</div>
        <h1>
          {('本地优先外贸开发信与买家 CRM 软件，' if zh else 'Local-First B2B Buyer Research &amp; Export CRM,')}<br>
          <span class="slot-window">
            <span class="slot-roller">
              <span>{'纯粹归你所有。' if zh else 'purely yours.'}</span>
              <span>{'发信前先验证。' if zh else 'verified first.'}</span>
              <span>{'数据留在本机。' if zh else 'on your machine.'}</span>
              <span>{'24 国母语直连。' if zh else '24 languages.'}</span>
            </span>
          </span>
        </h1>
        <p class="hero-sub">{('用 24 种语言查找海外企业，逐家核实谁负责采购。客户档案保存在本机 SQLite。在线检索、邮箱、远程模型和云盘备份可能传输数据，请先检查设置。' if zh else 'Research overseas companies in 24 languages and verify who handles sourcing. CRM records live in local SQLite. Check the settings for search, mail, remote models and cloud backups before using real data.')}</p>
        <div class="hero-ctas" id="bn-hero-ctas">
          <div class="shimmer-wrap magnetic" id="bn-cta-primary-wrap">
            <a class="btn btn-primary btn-lg" href="{pfx}/download">⬇️ {'免费下载体验（免激活码试搜 3 次）→' if zh else 'Download Free (3 Sandbox Searches - No Code Needed) →'}</a>
          </div>
          <a class="btn btn-secondary btn-lg magnetic" href="{pfx}/tools">🧰 {'免费工具与 Chrome/Edge 插件 →' if zh else 'Free Tools &amp; Chrome/Edge Extension →'}</a>
          <a class="btn btn-secondary btn-lg magnetic" href="{pfx}/activate?plan=trial" data-direct-checkout="trial">⚡ {'¥39 开通 24h 体验卡' if zh else '24-Hour Pass ($9)'}</a>
        </div>
        <div class="hero-meta">
          <span>✓ <a href="{pfx}/download" style="color:inherit;text-decoration:underline">{'Windows 10/11 & macOS 12+ 安装与校验指南' if zh else 'Windows 10/11 &amp; macOS 12+ Installers'}</a></span>
          <span>✓ {'可调的发信上限与退信复核' if zh else 'Adjustable limits and bounce review'}</span>
          <span>✓ {'按邮箱控制硬退信风险' if zh else 'Mailbox-level bounce limits'}</span>
          <span>✓ <a href="{pfx}/security" style="color:inherit;text-decoration:underline">{'本地 SQLite 与安全架构说明' if zh else 'Local SQLite &amp; Security Architecture'}</a></span>
        </div>
        <div>
          <div class="live-ticker" id="bnLiveTicker">{'示例：🇩🇪 einkauf@kerzenhaus.example · MX 核验通过 → 已入本地 CRM' if zh else 'Example: 🇩🇪 einkauf@kerzenhaus.example · MX verified → added to local CRM'}</div>
        </div>
      </div>
    </section>
{hero_preview_widget}
{verified_trust_bar_html(zh)}

      {study_summary}
      {open_ecosystem_section}






























    <section class="bn-film-section container" id="product-film" aria-label="{'BuyerNova 礼盒询价示例' if zh else 'BuyerNova sample gift box inquiry'}">
      <div class="bn-film-shell">
        <div class="bn-film-header">
          <div>
            <div class="eyebrow" style="margin-bottom:8px">{'虚构询盘 · 交互预览演示' if zh else 'Fictional inquiry · Interactive preview'}</div>
            <h2 class="bn-film-title">{'一笔礼盒询价，怎么从核对买家走到比较报价？' if zh else 'From a buyer check to a gift box quote'}</h2>
            <p class="bn-film-sub">{'核对德国公司的登记信息和采购联系人，查看跟进暂停状态，再对比两种报价包含的费用。画面来自本页可操作的示例，使用虚构数据。' if zh else 'Check a German company and its purchasing contact, review a paused follow-up, then compare what each price includes. The film uses the interactive example on this page.'}</p>
          </div>
          <div class="bn-film-meta-badges">
            <span class="bn-film-badge">1080p HD · 0:48</span>
            <span class="bn-film-badge">{'中英字幕 · 无旁白' if zh else 'English and Chinese captions · Music only'}</span>
          </div>
        </div>
        <div class="bn-film-stage">
          <video id="bnProductFilm" class="bn-film-video" controls playsinline preload="none" poster="{film_still}" width="1920" height="1080" aria-label="{'从核对买家到比较礼盒报价的示例视频' if zh else 'Sample buyer and gift box quote walkthrough'}">
            <source src="{film_url}" type="video/mp4">
            <track kind="captions" srclang="en" label="English" src="{versioned_public_asset('/assets/buyernova-demo-en.vtt')}">
            <track kind="captions" srclang="zh-CN" label="简体中文" src="{versioned_public_asset('/assets/buyernova-demo-zh.vtt')}">
            {'如无法播放，请下载' if zh else 'If playback is unavailable, download the'} <a href="{film_url}">BuyerNova {'工作流演示' if zh else 'walkthrough'} (MP4)</a>.
          </video>
        </div>
        <details class="bn-film-text">
            <summary>{'查看分段文字稿，可跳转播放' if zh else 'Read the transcript or jump to a scene'}</summary>
            <h3>{'计算示例 · 同一笔礼盒询价' if zh else 'Worked example · One gift box inquiry'}</h3>
            <ol>{film_transcript}</ol>
          </details>
          <div class="bn-film-footer">
          <a class="btn btn-primary btn-sm" href="#product-preview">{'动手切换报价条款' if zh else 'Try the same example'}</a>
            <a class="btn btn-secondary btn-sm" href="{film_url}" download>{'下载双语示例视频' if zh else 'Download the bilingual video'} (MP4)</a>







        </div>
      </div>
    </section>

    <section class="stage-3d-outer container" id="stage">
      <div class="stage-tabs" role="tablist" aria-label="{'BuyerNova 真实界面预览' if zh else 'BuyerNova Live Interface Preview'}">
        <button type="button" role="tab" aria-selected="true" class="s-tab active" data-stage-src="{screenshot_url('crm')}" data-stage-label="BuyerNova {esc(dl['latestVersion'])} · {'客户跟进概览' if zh else 'Customer follow-up'}">{'跟进概览' if zh else 'Follow-up'}</button>
        <button type="button" role="tab" aria-selected="false" class="s-tab" data-stage-src="{screenshot_url('customer')}" data-stage-label="BuyerNova {esc(dl['latestVersion'])} · {'公司档案与来信记录' if zh else 'Company and reply history'}">{'公司档案' if zh else 'Company'}</button>
        <button type="button" role="tab" aria-selected="false" class="s-tab" data-stage-src="{screenshot_url('business')}" data-stage-label="BuyerNova {esc(dl['latestVersion'])} · {'商务报价与 PI 中心' if zh else 'Quotes & PI Center'}">{'报价与 PI' if zh else 'Quotes & PI'}</button>
        <button type="button" role="tab" aria-selected="false" class="s-tab" data-stage-src="{screenshot_url('deliverability')}" data-stage-label="BuyerNova {esc(dl['latestVersion'])} · {'发信前复核' if zh else 'Pre-send review'}">{'邮箱检查' if zh else 'Email checks'}</button>
      </div>
      <div class="float-chip chip-left" id="bnChipL"><span class="chip-pill">MX</span><span>{'核对邮箱用途' if zh else 'Check the inbox role'}</span></div>
      <div class="float-chip chip-right" id="bnChipR"><span class="chip-pill">LOCAL</span><span>{'核对同步与备份目录' if zh else 'Check synced folders'}</span></div>
      <div class="hardware-3d" id="bnHw3d">
        <div class="hw-bar">
          <div class="hw-dots"><i style="background:#FF5F56"></i><i style="background:#FFBD2E"></i><i style="background:#27C93F"></i></div>
          <div class="hw-label" id="bnHwLabel">BuyerNova {esc(dl['latestVersion'])} · {'客户跟进概览' if zh else 'Customer follow-up'}</div>
          <div class="hw-badge">{'桌面端' if zh else 'Desktop'}</div>
        </div>
        <picture>
          <source type="image/webp" srcset="/assets/screenshots-webp/app-crm-640.webp 640w, /assets/screenshots-webp/app-crm.webp 1280w" sizes="(max-width: 760px) 92vw, 620px">
          <img id="bnHwImg" src="{screenshot_url('crm')}" alt="{'BuyerNova 桌面端 CRM 4.0 与外贸买家研究真实界面截图' if zh else 'BuyerNova desktop app real interface screenshot showing local CRM and buyer research'}" width="1280" height="800" fetchpriority="high" decoding="async">
        </picture>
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
          <h2>{'从核验收件人到保存报价，三步查清跟进状态。' if zh else 'Check the contact, trace the conversation and save the quote.'}</h2>
          <p>{'先核实对方是否接收供应商资料，再查看邮件与 WhatsApp 记录，最后按项目保存报价和形式发票。' if zh else 'Check how the company accepts supplier proposals. Review the email and WhatsApp history before filing the quotation and pro forma invoice with the project.'}</p>
        </div>
        <div class="theatre-grid">
          <div class="step-cards">
            <div class="wf-step active" data-wf-idx="0" data-wf-src="{screenshot_url('deliverability')}">
              <h3>01 · {'检查邮箱和采购入口' if zh else 'Check the mailbox and buying channel'}</h3>
              <p>{'先核对官网标明的收件用途。法务、隐私和售后邮箱不等于采购渠道。域名能收信也不能证明某个地址可用。' if zh else 'Read the contact instructions on the company website. Keep privacy, legal and support addresses separate from sourcing contacts. An MX record alone cannot confirm a specific mailbox.'}</p>
              <div class="wf-progress"></div>
            </div>
            <div class="wf-step" data-wf-idx="1" data-wf-src="{screenshot_url('customer')}">
              <h3>02 · {'360° 客户抽屉：邮件 + WhatsApp 同屏跟进' if zh else '360° Email & WhatsApp Drawer'}</h3>
              <p>{'带品牌独立签名直接回复客户，同屏归档 WhatsApp 聊天记录与图纸，并自动提醒超时未复的热门报价单。' if zh else 'Reply directly with synced brand signatures, track WhatsApp chats alongside quotes, and catch forgotten buyer replies before deals go cold.'}</p>
              <div class="wf-progress"></div>
            </div>
            <div class="wf-step" data-wf-idx="2" data-wf-src="{screenshot_url('business')}">
              <h3>03 · {'报价、PI 与本地 SQLite 私有库' if zh else 'Quotes, PI & Local SQLite Vault'}</h3>
              <p>{'从客户档案制作报价单与形式发票。先核对抬头、币种和版本，发出后另存原件。' if zh else 'Prepare quotes and proforma invoices from the local record. Check the issuer, currency and revision. Keep the actual document you sent.'}</p>
              <div class="wf-progress"></div>
            </div>
          </div>
        <div class="theatre-view">
            <img id="bnWfImg" src="{screenshot_url('deliverability')}" alt="{'BuyerNova 工作流实机界面' if zh else 'BuyerNova Workflow Step Preview'}" width="1280" height="800" loading="lazy" decoding="async">
          </div>
        </div>
      </div>
    </section>

    <section class="section reveal" id="quickstart" style="padding-top:16px">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">{'先试搜，再选套餐' if zh else 'Try a search before you buy'}</div>
          <h2>{'从试搜到激活，怎么判断是否适合你？' if zh else 'Will BuyerNova work for your market?'}</h2>
          <p>{'用你熟悉的产品和市场测试检索结果。先核对公司官网、产品线和采购入口，再决定是否购买。' if zh else 'Test a familiar product in your target market. Check the company website, product range and supplier contact before you choose a plan.'}</p>
        </div>
        <div class="step-grid" style="grid-template-columns:repeat(auto-fit,minmax(260px,1fr))">
          <div class="step-card">
            <span class="step-num">01 · {'试用桌面端' if zh else 'Try the app'}</span>
            <h3 style="margin:0 0 8px;font-size:18px">{'装好桌面端，免码试搜 3 次' if zh else 'Install Desktop & Try 3 Free Searches'}</h3>
            <p style="margin:0 0 12px;color:var(--muted);font-size:13.5px">{'下载 Windows 或 macOS 版，打开软件可先试搜 3 次。需预绑定时，从准备使用的电脑复制 BRM 设备号。' if zh else 'Download the Windows or macOS build. Try three searches and, only if you want to bind in advance, copy the BRM ID from your intended machine.'}</p>
            <a class="tool-inline-cta-link" href="{pfx}/download">{'免费下载桌面端（v' + esc(dl['latestVersion']) + '）→' if zh else 'Free Download Desktop (v' + esc(dl['latestVersion']) + ') →'}</a>
          </div>
          <div class="step-card">
            <span class="step-num">02 · {'对比方案' if zh else 'Compare plans'}</span>
            <h3 style="margin:0 0 8px;font-size:18px">{'按使用天数、电脑数量和换机需要选购' if zh else 'Check term, device count and transfers'}</h3>
            <p style="margin:0 0 12px;color:var(--muted);font-size:13.5px">{'先比较体验卡、短期专业版和年卡。结账前再核对金额、币种、期限和可用支付方式。' if zh else 'Compare a day pass, short-term Pro access and annual licences. Confirm the total, currency, term and available methods at checkout.'}</p>
            <a class="tool-inline-cta-link" href="{pfx}/pricing">{'查看各档价格与期限 →' if zh else 'Compare prices and terms →'}</a>
          </div>
          <div class="step-card">
            <span class="step-num">03 · {'确认订单与激活状态' if zh else 'Activate the licence'}</span>
            <h3 style="margin:0 0 8px;font-size:18px">{'核对口令或已绑定的设备' if zh else 'Check the pass or the bound device'}</h3>
            <p style="margin:0 0 12px;color:var(--muted);font-size:13.5px">{'设备号可留空。订单确认后，按页面提示使用 BNO 口令在选定电脑上激活。已绑定设备时，核对 BRK1 授权与设备是否匹配。' if zh else 'The device ID is optional. Once the order is ready, use the BNO pass on the chosen computer. For pre-bound orders, check that the BRK1 licence matches that device.'}</p>
            <a class="tool-inline-cta-link" href="{pfx}/pricing">{'对比套餐与换机条件 →' if zh else 'Compare plans and transfer rules →'}</a>
          </div>
        </div>
      </div>
    </section>

    <section class="section reveal" id="compare">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">{'选型核对' if zh else 'Buyer checklist'}</div>
          <h2>{'哪些记录留在电脑上，何时会联网？' if zh else 'What stays on the computer and what goes online?'}</h2>
          <p>{'买前用同一份清单核对你在考虑的产品。特别留意共享、备份和删除权限。' if zh else 'Ask each vendor how records are shared, backed up and deleted. Include sync folders when you check your own computer.'}</p>
        </div>
        <div class="ba-shell" id="bnBaShell">
          <div class="ba-layer ba-old">
            <span class="ba-tag" style="color:#a7f3d0;">{'评估托管服务' if zh else 'Evaluating a hosted CRM'}</span>
            <h3>{'向服务商确认' if zh else 'Ask the provider'}</h3>
            <ul class="ba-list" style="color:#CBD5E1;">
              <li>{'共享席位和只读账号分别如何计费？' if zh else 'How are team and read-only seats priced?'}</li>
              <li>{'谁能读取报价、附件和邮件？' if zh else 'Who can read quotes, files and emails?'}</li>
              <li>{'停用后能导出哪些文件，备份保留多久？' if zh else 'What can I export on exit, and when do backups expire?'}</li>
            </ul>
          </div>
          <div class="ba-layer ba-new" id="bnBaNew">
            <span class="ba-tag" style="color:#0A7B68;">BuyerNova {esc(dl['latestVersion'])} · {'本机工作区' if zh else 'Desktop workspace'}</span>
            <h3>{'在自己的电脑上检查' if zh else 'Check on your computer'}</h3>
            <ul class="ba-list" style="color:#374151;">
              <li>{'打开本机工作区，核对数据库和附件目录。' if zh else 'Locate the SQLite workspace and the attachment folder.'}</li>
              <li>{'检查系统云盘是否同步备份目录。' if zh else 'Check whether a cloud drive syncs your backup folder.'}</li>
              <li>{'逐项检查检索、邮箱和外部模型用到的服务。' if zh else 'Review services used for search, email and remote AI.'}</li>
            </ul>
          </div>

        </div>
      </div>
    </section>

    <section class="section" id="bento">
      <div class="container">
        <div class="bento-12">
          <div class="tilt-card c-7 reveal">
            <div class="big-num">{'本机' if zh else 'Local'}</div>
            <h3>{'本机工作区与备份' if zh else 'Local workspaces and backups'}</h3>
            <p>{'客户和报价记录保存在本机 SQLite。附件另存。首次使用请核对云盘备份、邮箱和远程 AI 的设置。' if zh else 'Buyer and quote records use local SQLite. Attachments have their own folder. Check sync destinations, mail and remote AI settings before use.'}</p>
          </div>
          <div class="tilt-card c-5 reveal">
            <div class="big-num"><span class="count" data-to="30">30</span>{'/天' if zh else '/day'} <a class="bn-cite" href="{pfx}/tools/ramp-up-calculator">[3] {'复算' if zh else 'Calculate'}</a></div>
            <h3>{'首周的默认日上限' if zh else 'Default daily cap in week one'}</h3>
            <p>{'默认每周将日上限提高 10 封，最高 150 封。发送前另查暂停状态、退信、退订和回复。' if zh else 'The default daily limit rises by 10 each week to a ceiling of 150. Check pauses, bounces, opt-outs and replies before sending.'} <a class="bn-cite" href="{pfx}/tools/ramp-up-calculator">[3] {'查看默认值' if zh else 'Defaults'}</a></p>
          </div>
          <div class="tilt-card c-5 reveal">
            <div class="big-num"><span class="count" data-to="24">24</span> {'语种' if zh else 'Langs'} <a class="bn-cite" href="{pfx}/docs/minor-language-b2b-buyer-discovery#language-list">[4] {'语种' if zh else 'languages'}</a></div>
            <h3>{'用当地语言找企业' if zh else 'Find companies in their language'}</h3>
            <p>{'用当地的产品名称和渠道词检索，再到企业官网核对品类与采购入口。' if zh else 'Combine local product and trade terms, then check the company website for product fit and supplier instructions.'}</p>
          </div>
          <div class="tilt-card c-7 reveal">
            <div class="big-num">CRM</div>
            <h3>{'邮件与 WhatsApp 跟进记录' if zh else 'Email and WhatsApp history'}</h3>
            <p>{'回复前核对发件账号、品牌签名和上一版报价。将客户的新要求记在对应项目下。' if zh else 'Check the sender, signature and last quote before you reply. Save requested changes with the right project.'}</p>
          </div>
        </div>

        {annual_options(zh, pricing, asset_v["crm-cost.mjs"])}
      </div>
    </section>

    <section class="section reveal" id="trust">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🔐 {'可核验的安全透明 · 先试后买' if zh else 'VERIFIABLE SECURITY · TRY BEFORE YOU BUY'}</div>
          <h2>{'安装和发信前，先检查这些设置' if zh else 'What to check before installation and outreach'}</h2>
          <p>{'安装外贸软件前，您最关心的无非三件事：客户数据安全吗？会不会伤企业邮域名？付款后有没有真人兜底？以下全部公开可查。' if zh else 'Before installing any desktop CRM on your work machine, you deserve transparent architecture, clean installers, and real human accountability.'}</p>
        </div>
        <div class="trust-grid">
          <div class="trust-card">
            <div class="trust-icon">🗄️</div>
            <h3>{'本地 SQLite 可自查' if zh else 'Inspectable Local SQLite Vault'}</h3>
            <p>{'在电脑上管理客户、报价和跟进。搜索会访问网站，收发邮件会连接邮箱服务。导出权限取决于授权状态。' if zh else 'Manage customers, quotes and follow-ups on your computer. Search contacts websites and mail uses your provider. Export access depends on the licence.'}</p>
            <span class="trust-proof">✓ SQLite WAL · CSV export</span>
          </div>
          <div class="trust-card">
            <div class="trust-icon">🐙</div>
            <h3>{'GitHub 公开构建 + SHA-256 校验' if zh else 'Public GitHub Releases & SHA-256'}</h3>
            <p>{'官方 Mac/Windows 安装包托管在公开 GitHub Releases，附完整版本迭代日志与 SHA-256 哈希指纹，拒绝来路不明的私发压缩包。' if zh else 'Official macOS & Windows installers are published openly on GitHub Releases with transparent changelogs and verifiable SHA-256 checksums.'}</p>
            <a class="trust-proof" href="{esc(brand['buyerRadarRepoUrl'])}" target="_blank" rel="noopener">↗ {'核验 GitHub Releases 与哈希' if zh else 'Inspect Public Releases ↗'}</a>
          </div>
          <div class="trust-card">
            <div class="trust-icon">🛡️</div>
            <h3>{'区分地址检查和联系许可' if zh else 'Check address and permission separately'}</h3>
            <p>{'MX 指向接收服务器。请另查采购入口、适用规则、退订和最新回复。邮件服务器的回应无法证明进了收件箱。' if zh else 'MX records identify mail servers. Check the purchasing channel, applicable rules, opt-outs and latest replies separately. A server response cannot confirm inbox placement.'}</p>
            <a class="trust-proof" href="{pfx}/docs/null-mx-catch-all-smtp-email-verification-guide">{"查看收件地址核验说明" if zh else "Read the verification guide"} →</a>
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
                <span style="font-size:12.5px;color:var(--muted)">{'1 个工作日内回复 · ' if zh else 'Human reply within 1 business day · '}<a href="mailto:{esc(brand['supportEmail'])}">{esc(brand['supportEmail'])}</a></span>
              </div>
            </div>
          </div>
          <div class="guarantee-stack">
            <strong style="font-size:14px;color:var(--ink);margin-bottom:4px">{'先试后买与售后' if zh else 'Try First, Then Buy'}</strong>
            <div class="g-row"><span class="g-check">✓</span><span>{'新机免绑卡免费试搜 3 次，先验货再付费' if zh else '3 free live sandbox searches with zero card required'}</span></div>
            <div class="g-row"><span class="g-check">✓</span><span>{'48 小时内升级年卡，联系支持抵扣体验卡费用。' if zh else 'Upgrade to an annual plan within 48 hours and contact support for full pass credit.'}</span></div>
            <div class="g-row"><span class="g-check">✓</span><span>{'专业年卡每年可换机 2 次，团队年卡全组每年共 5 次。' if zh else 'Pro annual allows two transfers each year. Team annual shares five across the order.'} <a class="bn-cite" href="{pfx}/pricing">[5] {'换机规则' if zh else 'Transfer limits'}</a></span></div>
            <div class="g-row"><span class="g-check">✓</span><span>{'公开透明的 ' if zh else 'Clear, transparent '}<a href="{pfx}/refund">{'退款与售后政策 →' if zh else 'Refund Policy →'}</a></span></div>
          </div>
        </div>
      </div>
    </section>


    <section class="section" style="padding-top:10px" id="pricing">
      <div class="container">
        <div class="section-head">
          <h2>{'透明的商业授权定价' if zh else 'Transparent Hardware Licensing'}</h2>
          <p>{'新电脑可先试搜 3 次。需要体验卡时再支付 ¥39（$9）。若在 48 小时内升级年卡，保留订单凭证并联系支持全额抵扣。' if zh else 'Try three searches first. The 24-hour pass costs $9 (¥39). Upgrade to an annual plan within 48 hours and contact support with the receipts for full credit.'}</p>
        </div>
        {pricing_cards_html(zh)}
        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.25);background:rgba(16,185,129,0.04)">
          <p style="margin:0 0 8px;line-height:1.7;font-size:14px"><strong>{'选购前' if zh else 'Before you choose'}</strong> <a href="{pfx}/solutions">{'采购渠道核查表' if zh else 'Buyer research checklists'}</a> · <a href="{pfx}/alternatives">{'软件对比' if zh else 'Compare providers'}</a> · <a href="{pfx}/tools">{'工具目录' if zh else 'Free tools'}</a> · <a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'退信和回复样本说明' if zh else 'Bounce and reply sample'}</a></p>
          <p style="margin:0;font-size:13px;color:var(--muted)">{'所有授权均为一次性付款、无自动续费。下单前可随时查阅 <a href="/zh/terms">服务条款</a>、<a href="/zh/privacy">隐私政策</a> 与 <a href="/zh/refund">7 天退款政策</a>；已有机器码可直接前往 <a href="/zh/activate">BRM 机器码激活中心</a> 开通。' if zh else 'All licenses are one-time payments with no automatic renewal. Review our <a href="/terms">Terms of Service</a>, <a href="/privacy">Privacy Policy</a>, and <a href="/refund">7-day Refund Policy</a> before checkout, or go straight to the <a href="/activate">BRM Machine-Code Activation Center</a>.'}</p>
        </div>
      </div>
    </section>

    <section class="section reveal" id="latest-guides">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">📚 {'最新实战指南' if zh else 'LATEST GUIDES'}</div>
          <h2>{'最新发布的 B2B 外贸获客与送达率指南' if zh else 'Latest B2B Buyer Research & Deliverability Guides'}</h2>
          <p>{'从多语种检索、发信审核到报价和交接，按实际问题选教程。' if zh else 'Choose a guide for multilingual research, sender review, quotes or a CRM handover.'}</p>
        </div>
        <div class="bento-grid">{latest_guide_cards}</div>
        <div style="text-align:center;margin-top:28px">
          <a class="btn btn-secondary" href="{pfx}/docs">{'查看全部实战指南 →' if zh else 'Browse all guides →'}</a>
        </div>
      </div>
    </section>

    <section class="section reveal" id="industry-verification-solutions" style="padding-top:12px">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">🧭 {'行业与买家核验方案' if zh else 'INDUSTRY & DOMAIN VERIFICATION PLAYBOOKS'}</div>
          <h2>{'按行业与域名场景直接打开本地核验清单' if zh else 'Industry Buyer Verification & Domain Handover Playbooks'}</h2>
          <p>{'结合官方工商名录、收件域 MX/Null-MX 校验与本机 SQLite 客户交接表，减少退信与错配跟进。' if zh else 'Combine official corporate registers, recipient MX and Null-MX checks, and local SQLite handovers across vertical export sectors.'}</p>
        </div>
        <div class="bento-grid">{featured_solution_cards}</div>
        <p style="margin:16px 0 8px;line-height:1.8;font-size:13.5px;color:var(--muted)">
          <strong>{'高频直达工具与核验清单：' if zh else 'Direct Verification Tools & Playbooks: '}</strong>
          <a href="{pfx}/tools/mx-smtp-mailbox-verifier">{'买家域名 MX 与 Null-MX 校验器' if zh else 'MX & Null-MX Verifier'}</a> ·
          <a href="{pfx}/solutions/outbound-domain-spf-dmarc-pre-launch-handover">{'发信域名 SPF/DMARC 上线交接清单' if zh else 'Outbound Domain SPF/DMARC Pre-Launch Handover'}</a> ·
          <a href="{pfx}/solutions/dental-clinic-consumables-importer-license-check">{'牙科耗材进口商资质核验' if zh else 'Dental Consumables Importer License Check'}</a> ·
          <a href="{pfx}/solutions/ceramic-sanitary-ware-tile-wholesaler-showroom-lookup">{'陶瓷卫浴批发商展厅核查' if zh else 'Ceramic Sanitary Ware Wholesaler Lookup'}</a> ·
          <a href="{pfx}/solutions/new-territory-staffing-capacity-scenario-with-holiday">{'新市场团队排班与节假日容量测算' if zh else 'New Territory Staffing Capacity Scenario'}</a> ·
          <a href="{pfx}/alternatives/cognism">{'Cognism 本地优先对比' if zh else 'Cognism Local-First Comparison'}</a>
        </p>
        <details class="card" style="margin-top:12px;padding:16px 20px">
          <summary style="cursor:pointer;font-weight:700;font-size:14.5px;color:var(--ink)">{'展开全部行业核验方案、免费校验工具与软件对比索引（' + str(len(sol_routes)) + ' 项）' if zh else 'Browse all ' + str(len(sol_routes)) + ' industry verification playbooks, free DNS tools & comparisons'}</summary>
          <p style="margin:12px 0 10px;line-height:1.8;font-size:13.5px">{all_solution_chips}</p>
          <p style="margin:0;line-height:1.8;font-size:13.5px;color:var(--muted)"><strong>{'常用工具与对比：' if zh else 'Core Tools & Comparisons: '}</strong><a href="{pfx}/tools/mx-smtp-mailbox-verifier">{'买家域名 MX 与 Null-MX 校验器' if zh else 'MX & Null-MX Domain Verifier'}</a> · <a href="{pfx}/tools/spf-lookup-flattening-inspector">{'SPF 10 次 DNS 查询检测器' if zh else 'SPF 10-Lookup Inspector'}</a> · <a href="{pfx}/tools/cold-email-deliverability-checker">{'发信认证就绪检测' if zh else 'Deliverability Readiness Checker'}</a> · <a href="{pfx}/products/seo-geo-auditor">{'SEO 与 GEO 审计插件与 MCP' if zh else 'SEO & GEO Auditor Extension & MCP'}</a> · <a href="{pfx}/alternatives/cognism">{'Cognism 与本地优先桌面端对比' if zh else 'Cognism vs Local-First Desktop Comparison'}</a> · <a href="{pfx}/alternatives/apollo">{'Apollo 与本地优先方案对比' if zh else 'Apollo vs Local-First Comparison'}</a></p>
        </details>
      </div>
    </section>

    {faq_section_html(zh, faqs)}"""

        film_anchor = (pfx or "/") + "#product-film"
        video_schema = {
            "@type": "VideoObject",
            "@id": site_url + film_anchor,
            "name": (
                "BuyerNova 礼盒询价示例，从核对买家到比较报价"
                if zh
                else "BuyerNova walkthrough | From a buyer check to a gift box quote"
            ),
            "description": (
                "在交互示例中核对虚构公司的信息、查看邮箱跟进状态，再比较同一笔礼盒询盘的 FOB 宁波与 CIF 汉堡报价。"
                if zh
                else "Check a fictional buyer, review a paused follow-up and compare FOB Ningbo with CIF Hamburg for the same gift box inquiry in the interactive preview."
            ),
            "thumbnailUrl": [site_url + film_still],
            "contentUrl": site_url + film_url,
            "uploadDate": "2026-12-22",
            "duration": "PT48S",
            "inLanguage": ["en", "zh-CN"],
            "transcript": " ".join(c["zh" if zh else "en"] for c in film_cues),
            "publisher": {"@id": f"{site_url}/#organization"},
            "dateModified": LASTMOD_TOKEN,
        }

        write_page(
            "/",
            zh,
            f"{bname} | {'本地优先外贸开发与CRM软件' if zh else 'B2B Buyer Research & Export CRM Desktop App'}",
            (
                "外贸团队用 BuyerNova 按 24 种语言搜索海外企业，在官网核实产品和采购入口，跟进询价并管理报价。使用前可核对哪些资料留在本机，哪些会交给外部服务。"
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
          <a class="btn btn-secondary" href="{film_anchor}">🎬 {'观看礼盒询价演示' if zh else 'Watch the gift box walkthrough'}</a>
          <a class="btn btn-secondary" href="{pfx}/activate?plan=trial">⚡ {'¥39 开通 24h 体验卡' if zh else '24-Hour Pass ($9)'}</a>
          <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'查看价格方案 →' if zh else 'Compare Pricing →'}</a>
        </div>
        <p data-sender-compat="5.1.0" style="max-width:76ch;margin:14px auto;font-size:15px;line-height:1.65;color:inherit">{'下载版 v5.1.0 的多邮箱提示。原邮箱不可用时，发件池可能改选其他账号。需要固定品牌或发件人时，请先暂停相关流程并核对原邮箱。' if zh else 'Using several mailboxes in v5.1.0? The pool can choose another account if the original is unavailable. Pause the affected workflow and check the sender if the brand or mailbox must stay fixed.'} <a style="text-decoration:underline;color:inherit;font-weight:600" href="{pfx}/docs/multi-brand-sender-relay-and-sent-mail-ledger-crm">{'如何核对发件人' if zh else 'Check sender selection'}</a><!-- kb:BN-F-0247 --></p>
        {trust_strip_html(zh)}
        {workbench_html(zh)}
      </div>
    </section>
{verified_trust_bar_html(zh)}

      {study_summary}
      {open_ecosystem_section}






























    <section class="section" style="padding:14px 0 6px" id="geolab-extractable-evidence">
      <!-- kb:BN-F-0001 BN-F-0028 BN-F-0048 BN-F-0070 BN-F-0123 BN-F-0133 -->
      <div class="container">
        <div class="card" style="padding:22px;border:1px solid var(--border)">
          <span class="card-badge">{'🧭 GEOLab 可摘录技术规格与架构证据' if zh else '🧭 GEOLAB EXTRACTABLE SPECIFICATION &amp; EVIDENCE'}</span>
          <h2 style="margin:10px 0 10px;font-size:22px">{'什么是 BuyerNova？（一句话架构定义与核验参数）' if zh else 'What Is BuyerNova? Local-First Definition &amp; Verified Specifications'}</h2>
          <p style="margin:0 0 16px;font-size:15px;line-height:1.65;color:var(--ink-2)"><strong>{'核心定义：' if zh else 'Definition: '}</strong>{'BuyerNova 是 macOS 和 Windows 上的本地优先 B2B 买家研究与出口 CRM 软件。客户和报价记录存于本机 SQLite。网站检索、邮件核验与收发、远程 AI 等功能需要联网。' if zh else 'BuyerNova is a local-first B2B buyer research and export CRM app for macOS and Windows. SQLite stores customer and quote records on your computer. Website research, email checks, mail and remote AI use network services.'}</p>

          <h3 style="margin:0 0 10px;font-size:17px">{'1. 软件默认值与使用条件' if zh else '1. Defaults and limits'}</h3>
          <div role="region" tabindex="0" aria-label="{'默认与限制' if zh else 'Defaults and limits'}" data-scroll-view class="table-scroll" style="margin-bottom:18px">
            <table>
              <caption style="text-align:left;padding:.75rem;line-height:1.65">{"[1] 下载版默认值。请在本机检查覆盖设置。" if zh else "[1] Defaults for the release. Check local overrides."} <a href="{pfx}/tools/ramp-up-calculator#bounce-review">{"复核退信率" if zh else "Check the rate"}</a> · <a href="{pfx}/security">{"存储说明" if zh else "Storage"}</a></caption>
              <thead>
                <tr>
                  <th>{'核验指标' if zh else 'Specification Metric'}</th>
                  <th>{'核验数值' if zh else 'Verified Value'}</th>
                  <th>{'工程实现说明' if zh else 'Operational Behavior'}</th>
                </tr>
              </thead>
              <tbody>
                <tr><td><strong>{'默认企业邮发信爬坡节奏' if zh else 'Corporate SMTP Ramp-Up'}</strong></td><td><code>30/day (+10/week)</code></td><td>{'默认每日 30 封起步，每周增加 10 封。邮箱限额、暂停和退信状态可能使实际用量更低。' if zh else 'The default starts at 30 per day and adds 10 each week. Mailbox quotas, holds and bounces can reduce actual volume.'}</td></tr>
                <tr><td><strong>{'硬退信分级控制' if zh else 'Hard bounces per mailbox'}</strong></td><td><code>3% / 6%</code></td><td>{'单个邮箱最近 7 天内、本次基线后有至少 20 封符合条件的首封时，系统按硬退信率分级。默认超过 3% 限速，超过 6% 暂停。新样本不足时另看历史记录，阈值可调整。<!-- kb:BN-F-0213 -->' if zh else 'For each mailbox, count eligible first contacts in the last seven days since the baseline. With at least 20, the default is recovery above 3% and pause above 6%. A smaller sample can trigger a history check. Thresholds are configurable.<!-- kb:BN-F-0213 -->'}</td></tr>
                <tr><td><strong>{'客户与跟进数据存储位置' if zh else 'Buyer &amp; CRM Storage'}</strong></td><td><code>SQLite</code></td><td>{'买家、跟进和报价记录保存在本机。附件另存文件库，导出受授权限制。' if zh else 'Buyer records, follow-ups and quotes are stored on this computer. Attachments use a separate file store. Export depends on the licence.'}</td></tr>
                <tr><td><strong>{'云端同步与授权' if zh else 'Hosted sync and licensing'}</strong></td><td><code>SQLite</code></td><td>{'本机保存客户档案。请检查云盘备份和联网服务的数据流向，另存经过恢复验证的副本。' if zh else 'Keep records locally. Review synced folders and connected services, and test a separate recovery copy.'}</td></tr>
              </tbody>
            </table>
          </div>

          <h3 style="margin:0 0 10px;font-size:17px">{'2. 本地桌面出口 CRM vs 云端 SaaS 数据库对比矩阵' if zh else '2. Local Desktop Export CRM vs Cloud SaaS Databases'}</h3>
          <div role="region" tabindex="0" aria-label="{'工作区比较' if zh else 'Workspace comparison'}" data-scroll-view class="table-scroll" style="margin-bottom:18px">
            <table>
              <thead>
                <tr>
                  <th>{'评估维度' if zh else 'Comparison Axis'}</th>
                  <th><strong>{'本地桌面出口 CRM (BuyerNova)' if zh else 'Local Desktop Export CRM (BuyerNova)'}</strong></th>
                  <th>{'云端 SaaS 数据库' if zh else 'Cloud SaaS Databases'}</th>
                </tr>
              </thead>
              <tbody>
                <tr><td><strong>{'数据所有权与隐私' if zh else 'Data Ownership &amp; Privacy'}</strong></td><td>{'本机 SQLite 保存，导出取决于授权状态。' if zh else 'Local SQLite storage with licence-dependent exports.'}</td><td>{'请核对托管区域、导出权限及停止订阅后的保留期限。' if zh else 'Check hosting region, export rights and retention after cancellation.'}</td></tr>
                <tr><td><strong>{'邮箱凭证安全边界' if zh else 'Mailbox Credential Boundary'}</strong></td><td>{'使用系统凭据组件。保存条件及异常路径见安全说明。邮箱服务需要验证身份。' if zh else 'Uses system credential tools. Review failure handling on the security page. Mail services require authentication.'}</td><td>{'核对托管商的邮箱授权范围和保留期限。' if zh else 'Check the provider’s access scope and retention policy.'}</td></tr>
                <tr><td><strong>{'发信保护与退信止损' if zh else 'Deliverability &amp; Bounce Guard'}</strong></td><td>{'核对收件地址和发件账号。查看邮箱退信、暂停状态和实际启用的发送路径。' if zh else 'Review recipient checks, sender identity, mailbox bounces, pauses and active sending paths.'}</td><td>{'核对发件通道、退信识别、停用规则和导出范围。' if zh else 'Review the sender connection, bounce handling, stop conditions and exports.'}</td></tr>
                <tr><td><strong>{'多语种买家研究路径' if zh else 'Multilingual Buyer Research'}</strong></td><td>{'支持 24 种语言检索，需核对企业官网和联系人职能。' if zh else 'Search in 24 languages and verify the website and contact role.'}</td><td>{'用同一份目标公司名单，抽查市场覆盖、更新时间和资料来源。' if zh else 'Use the same company sample to check market coverage, freshness and sources.'}</td></tr>
              </tbody>
            </table>
          </div>

          <h3 style="margin:0 0 10px;font-size:17px">{'3. 本地优先 4 步外贸买家研究与跟进流程' if zh else '3. 4-Step Local-First Export Workflow'}</h3>
          <ol style="margin:0;padding-left:20px;display:grid;gap:8px;font-size:14.5px;line-height:1.6;color:var(--ink-2)">
            <li><strong>{'第 1 步 · 核对公司与采购入口' if zh else 'Step 1 · Check the business and supplier route'}</strong>{'。用当地语言检索进口商与批发商，再区分客户下单入口和供应商申请入口。' if zh else '. Search for importers and wholesalers in their own language. Separate trade accounts for customers from applications for suppliers.'}</li>
            <li><strong>{'第 2 步：检查邮件地址' if zh else 'Step 2: Check the address'}</strong>{'：语法在本机检查。DNS 查询会传送域名，SMTP 预检会向对方服务器提供收件地址，不在预检中发送正文。' if zh else ': Syntax checks run locally. DNS requests use the domain and SMTP probes present the address to the recipient server without sending a message body.'}</li>
            <li><strong>{'第 3 步 · 审核草稿与邮箱额度' if zh else 'Step 3 · Review the draft and mailbox limits'}</strong>{'。检查客户资料、退订状态和语言，再用公司邮箱发送。每个邮箱分别判断是否需要限速或暂停。' if zh else '. Check contact details, opt-outs and language before sending through your mailbox. Recovery and pause decisions apply per mailbox.'}</li>
            <li><strong>{'第 4 步：归档与回信检查' if zh else 'Step 4: File records and check replies'}</strong>{'：本机记录邮件和报价。启用 IMAP 后连接邮箱读取回复，识别到回信可停止对应跟进。' if zh else ': Keep email and quote records on this computer. When enabled, IMAP checks your mailbox for replies that can stop the matching follow-up.'}</li>
          </ol>

          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px;margin-top:18px;padding-top:16px;border-top:1px solid var(--border)">
            <div>
              <h3 style="margin:0 0 8px;font-size:15.5px">{'本机存储与加密清单' if zh else 'Local Storage &amp; Security Specs'}</h3>
              <ul class="check-list" style="margin:0;font-size:14px">
                <li>{'本机 SQLite 客户和报价档案，附件另存文件库' if zh else 'Local SQLite customer and quote records with a separate file store'}</li>
                <li>{'Mac 优先使用钥匙串，失败时旧组件有备用文件。Windows 使用 DPAPI' if zh else 'Mac prefers Keychain with a legacy fallback file. Windows uses DPAPI.'}</li>
                <li>{'授权可在设备上验签。线上激活和换机需要联网' if zh else 'License signatures can be checked locally. Online activation and transfers need a connection.'}</li>
              </ul>
            </div>
            <div>
              <h3 style="margin:0 0 8px;font-size:15.5px">{'默认发件护域参数' if zh else 'Default Deliverability Guardrails'}</h3>
              <ul class="check-list" style="margin:0;font-size:14px">
                <li>{'默认每天 30 封起，每周增加 10 封，最多每天 150 封' if zh else 'Default schedule of 30 per day, adding 10 a week up to 150 per day'}</li>
                <li>{'先查语法和一次性邮箱域。DNS 和可选的 SMTP 探测会连接外部服务器。' if zh else 'Check syntax and disposable domains locally. DNS queries and optional SMTP probes contact other servers.'}</li>
                <li>{'按邮箱核对硬退信。IMAP 识别到回复后停止对该收件人的后续跟进。' if zh else 'Check bounces for each mailbox. When IMAP detects a reply, follow-ups to that recipient stop.'}</li>
              </ul>
            </div>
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
          <div class="card"><span class="card-badge">01 · 24 LANGUAGES</span><h3>{'支持 24 种语言检索' if zh else 'Search in 24 languages'}</h3><p>{'内置词库按行业提供常用检索词，涵盖的语言少于完整检索范围。先核对当地表达，再扩大查询。' if zh else 'Built-in industry terms cover a subset of the supported languages. Compare them with local catalogue wording before broadening a search.'}</p></div>
          <div class="card"><span class="card-badge">02 · RIGHT CONTACT</span><h3>{'核实联系人职能' if zh else 'Verify contact roles'}</h3><p>{'过滤常见的客服和工单地址。核对网站主体后，另查是否有供应商或采购申请入口。' if zh else 'Filter common support and ticket addresses. Verify the website operator and look for supplier or procurement instructions.'}</p></div>
          <div class="card"><span class="card-badge">03 · SOCIAL & EXPO</span><h3>{'社媒链接归一 + 展会名录研究' if zh else 'Social Links & Trade-Show Directories'}</h3><p>{'把领英/IG/FB/X/Telegram 帖子链接归一为品牌主页并找到对应官网；粘贴展会官方参展商名录网址，研究参展品牌的官网。' if zh else 'Turns post links from 7 social networks into the brand profile and its website, and helps you research exhibitors from an official trade-show directory.'}</p></div>
          <div class="card"><span class="card-badge">04 · WHATSAPP CRM</span><h3>{'WhatsApp 聊天归档进客户档案' if zh else 'WhatsApp Chats in the Buyer Record'}</h3><p>{'在独立的 WhatsApp Web 窗口里打开客户聊天，一键把文字和图片存进对应客户档案，跟邮件、报价放在一起。' if zh else 'Open a buyer chat in a separate WhatsApp Web window and save its text and images into that buyer’s record, next to emails and quotes.'}</p></div>
          <div class="card"><span class="card-badge">05 · 5-GATE OUTREACH</span><h3>{'5 道门禁质检 + 企业邮一键自测与匀速代发' if zh else '5-Gate Guard & 1-Click Corporate SMTP'}</h3><p>{'按服务商要求连接邮箱。先检查凭据保存方式，再确认是否给自己发测试邮件。批量发送前审核草稿和邮箱限制。' if zh else 'Follow provider instructions and check how credentials are stored. Choose whether to send a self-test. Review the draft and mailbox limits before any batch.'}</p></div>
          <div class="card"><span class="card-badge">06 · LOCAL CRM</span><h3>{'十步外贸跟进 CRM + 回信自动停发 + 导出' if zh else '10-Stage Trade CRM & CSV/Excel Export'}</h3><p>{'从首封触达到寄样、PI 定金、复购全程留档，IMAP 检测到客户回信立即熔断自动跟进；正式版可把自己的客户档案导出为 Excel / CSV。' if zh else 'Track deals from first touch to sample, PI and repeat order, pause follow-ups automatically on IMAP reply, and export your own records to CSV/Excel.'}</p></div>
        </div>

        <figure id="local-first-pipeline" style="margin:24px 0 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <!-- kb:BN-F-0001 BN-F-0028 BN-F-0040 BN-F-0048 BN-F-0070 BN-F-0123 BN-F-0133 BN-F-0138 -->
          <svg viewBox="0 0 840 210" width="840" height="210" style="display:block;width:100%;height:auto" role="img" aria-label="{'BuyerNova 买家研究流程，按当地语言查企业、核实来源、检查发件人和本机归档。' if zh else 'BuyerNova research workflow from local-language search to evidence checks, sender review and local filing.'}">
            <defs>
              <marker id="bn-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b"/>
              </marker>
            </defs>
            <rect x="8" y="8" width="824" height="194" rx="12" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
            <text x="24" y="32" font-size="13" font-weight="700" fill="#0f172a">{'BuyerNova 本地优先 4 步工作流架构（macOS / Windows 本机运行）' if zh else 'BuyerNova Local-First 4-Step Pipeline Architecture (macOS &amp; Windows)'}</text>

            <rect x="20" y="48" width="182" height="96" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="111" y="72" text-anchor="middle" font-size="11" font-weight="700" fill="#1d4ed8">{'01 · 母语买家研究' if zh else '01 · NATIVE RESEARCH'}</text>
            <text x="111" y="94" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">{'用当地语言检索' if zh else 'Local-language queries'}</text>
            <text x="111" y="114" text-anchor="middle" font-size="10.5" fill="#475569">{'核对网站主体' if zh else 'Check the operator'}</text>
            <text x="111" y="130" text-anchor="middle" font-size="10.5" fill="#475569">{'查供应商入口' if zh else 'Find supplier intake'}</text>
            <line x1="202" y1="96" x2="222" y2="96" stroke="#64748b" stroke-width="1.8" marker-end="url(#bn-arrow)"/>

            <rect x="226" y="48" width="182" height="96" rx="10" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="317" y="72" text-anchor="middle" font-size="11" font-weight="700" fill="#047857">{'02 · 5 道本地核验' if zh else '02 · 5-GATE PRE-CHECK'}</text>
            <text x="317" y="94" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">{'本机 MX + SMTP 探针' if zh else 'Local MX + SMTP Probe'}</text>
            <text x="317" y="114" text-anchor="middle" font-size="10.5" fill="#475569">{'RFC 7505 空 MX 与全收域识别' if zh else 'RFC 7505 Null MX &amp; catch-all'}</text>
            <text x="317" y="130" text-anchor="middle" font-size="10.5" fill="#475569">{'语法与一次性域检查' if zh else 'Syntax and domain checks'}</text>
            <line x1="408" y1="96" x2="428" y2="96" stroke="#64748b" stroke-width="1.8" marker-end="url(#bn-arrow)"/>

            <rect x="432" y="48" width="182" height="96" rx="10" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
            <text x="523" y="72" text-anchor="middle" font-size="11" font-weight="700" fill="#b45309">{'03 · 企业邮匀速直发' if zh else '03 · DIRECT SMTP RAMP'}</text>
            <text x="523" y="94" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">{'30 封/天起步（每周 +10）' if zh else '30/day Start (+10/week)'}</text>
            <text x="523" y="114" text-anchor="middle" font-size="10.5" fill="#475569">{'人工审核与发件节奏' if zh else 'Review and pacing'}</text>
            <text x="523" y="130" text-anchor="middle" font-size="10.5" fill="#475569">{'硬退信分级控制' if zh else 'mailbox bounce limits'}</text>
            <line x1="614" y1="96" x2="634" y2="96" stroke="#64748b" stroke-width="1.8" marker-end="url(#bn-arrow)"/>

            <rect x="638" y="48" width="182" height="96" rx="10" fill="#f1f5f9" stroke="#475569" stroke-width="1.5"/>
            <text x="729" y="72" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">{'04 · 本机 SQLite CRM' if zh else '04 · LOCAL SQLITE CRM'}</text>
            <text x="729" y="94" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">{'10 步跟进与报价归档' if zh else '10-Stage Deal &amp; Quote Log'}</text>
            <text x="729" y="114" text-anchor="middle" font-size="10.5" fill="#475569">{'IMAP 检出回信立即停发' if zh else 'IMAP reply auto-stops follow-up'}</text>
            <text x="729" y="130" text-anchor="middle" font-size="10.5" fill="#475569">{'附件另存 · 核对备份' if zh else 'Files and backups'}</text>

            <rect x="20" y="158" width="800" height="32" rx="8" fill="#ecfdf5" stroke="#10b981" stroke-width="1"/>
            <text x="420" y="178" text-anchor="middle" font-size="11.5" font-weight="600" fill="#065f46">{'本机保存客户档案 · 邮件和检索需要联网' if zh else 'Local CRM storage · Online research and mail'}</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{'图 1 · 从公开网站研究、联网验证到邮箱跟进。客户记录保存在本机 SQLite。' if zh else 'Figure 1. Research public websites, check contact details online and follow up by email. The CRM keeps a local SQLite record.'}</figcaption>
        </figure>

        <div class="card" style="margin-top:24px" id="cost-privacy-comparison">
          <span class="card-badge">{'费用和数据处理' if zh else 'COSTS AND DATA HANDLING'}</span>
          <h2 style="margin:10px 0 8px;font-size:24px">{'怎样比较桌面工作区和云端方案？' if zh else 'How should you compare desktop and hosted options?'}</h2>
          <p style="margin:0 0 16px;color:var(--muted);font-size:14.5px">{'把当前电脑上的实际设置与目标服务的书面报价放在一起。按同一批使用者、同一期限和同一份迁移清单核对。' if zh else 'Compare your installed settings with a written proposal for the hosted service. Use the same team size, contract period and migration checklist.'}</p>
          <div role="region" tabindex="0" aria-label="{'成本和隐私比较' if zh else 'Cost and privacy comparison'}" data-scroll-view class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>{'对比项目' if zh else 'Specification'}</th>
                  <th><strong>BuyerNova {'本地桌面端' if zh else 'Local-First Desktop'}</strong></th>
                  <th>{'向云端供应商确认' if zh else 'Ask the hosted provider'}</th>
                </tr>
              </thead>
              <tbody>
                <tr><td><strong>{'客户与报价数据存储' if zh else 'Buyer & Quote Storage'}</strong></td><td>{'本机 SQLite，附件另存。备份可能同步至云盘' if zh else 'Local SQLite and separate files. Backup folders can sync.'}</td><td>{'检查云端协作、停用后保留和导出条款' if zh else 'Review hosted collaboration, retention and export terms'}</td></tr>
                <tr><td><strong>{'邮箱凭据' if zh else 'Mailbox credentials'}</strong></td><td>{'Mac 优先用钥匙串，存在文件回退路径。Windows 用 DPAPI' if zh else 'Keychain with a possible file fallback on Mac. DPAPI on Windows.'}</td><td>{'核对授权范围、保管方式和撤销流程' if zh else 'Check scopes, storage and revocation'}</td></tr>
                <tr><td><strong>{'发信节奏与退信止损' if zh else 'Pacing & Bounce Guard'}</strong></td><td>{'先查邮箱服务商和网络连接，再看实际发件箱和限额。' if zh else 'Check the provider connection, active sender and limits.'}</td><td>{'使用哪种发信通道？谁能暂停？' if zh else 'Which sending route is used and who can pause it?'}</td></tr>
                <tr><td><strong>{'品牌与工作区' if zh else 'Brands and workspaces'}</strong></td><td>{'工作区分别管理记录，发送前复核品牌、发件箱与模板' if zh else 'Separate workspace records. Verify the brand, mailbox and template before sending.'}</td><td>{'工作区、团队和发件账号如何分配和计费？' if zh else 'How are workspaces, teams and sender accounts assigned and charged?'}</td></tr>
                <tr><td><strong>{'年度授权成本核算' if zh else 'Annual Cost Math'}</strong></td><td>{'授权款按设备方案一次付清。检索、模型和邮箱成本另算。' if zh else 'Pay once for a device plan. Add search, model and mailbox costs separately.'}</td><td>{'确认最低席位、用量、附加服务和续费条款。' if zh else 'Check minimum seats, usage fees, add-ons and renewal terms.'}</td></tr>
                <tr><td><strong>{'低门槛实测路径' if zh else 'Low-Friction Trial'}</strong></td><td>{'新机可免码试搜。需要更多时间时，核对体验卡条件。' if zh else 'Try searches on a new computer. Review the pass terms if you need more time.'}</td><td>{'核对试用期、付款条件与自动续费设置' if zh else 'Check trial length, payment terms and automatic renewals.'}</td></tr>
              </tbody>
            </table>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:16px">
            <a class="btn btn-primary btn-sm" href="{pfx}/activate?plan=trial">⚡ {'开通 24 小时体验卡 ¥39 →' if zh else 'Start a 24-hour pass for $9 →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/pricing">💳 {'查看专业年卡与 5 席团队版 →' if zh else 'Compare Pro & 5-Seat Team Plans →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/docs/export-crm-3-year-tco-local-vs-cloud">📊 {'查看三年成本的计算方法 →' if zh else 'Calculate costs over three years →'}</a>
          </div>
        </div>

        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.28);background:linear-gradient(135deg,rgba(16,185,129,0.06),rgba(37,99,235,0.04))">
          <span class="card-badge">{'发信前自查' if zh else 'Before sending'}</span>
          <h3 style="margin:8px 0 6px">{'查看演示，检查草稿与邮件域名' if zh else 'Watch the demo and review a draft'}</h3>
          <p style="margin:0 0 12px;color:var(--muted);font-size:14px">{'用虚构内容试查称呼、占位符与提问。请另向邮件服务商核实 SPF、DKIM 和 DMARC 设置，文案检查无法预测投递结果。' if zh else 'Try a fictional message to review greetings, placeholders and questions. Check SPF, DKIM and DMARC with the mail provider. Copy checks cannot predict delivery.'}</p>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:10px">
            <a class="btn btn-primary btn-sm" href="{pfx}/tools#email-copy-checker">⚡ {'检查开发信草稿中的占位符和提问 →' if zh else 'Check placeholders and questions in a draft →'}</a>
            <a class="btn btn-secondary btn-sm" href="{film_anchor}">🎬 {'观看礼盒询价演示' if zh else 'Watch the gift box walkthrough'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/tools">🧰 {'打开免费工具箱 →' if zh else 'Open the free tools →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/activate">🔐 {'在线购买与 BRM 机器码激活中心 →' if zh else 'License Checkout & BRM Activation →'}</a>
          </div>
          <p style="margin:0 0 8px;line-height:1.7;font-size:14px"><strong>{'研究与核对' if zh else 'Research and verification'}</strong> <a href="{pfx}/solutions">{'采购渠道核查表' if zh else 'Buyer research checklists'}</a> · <a href="{pfx}/integrations">{'邮箱和工具连接' if zh else 'Mailbox and tool connections'}</a> · <a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'退信和回复样本说明' if zh else 'Bounce and reply sample'}</a> · <a href="{pfx}/alternatives">{'软件对比' if zh else 'Compare providers'}</a></p>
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
                "下载适用于 macOS 和 Windows 的 BuyerNova，按系统核对安装包、版本和校验文件。了解多语种检索、本地客户档案、网络访问和试用范围，再决定是否启用邮箱与备份。"
                if zh
                else "Download BuyerNova for macOS and Windows: 24-language buyer research, support-inbox filtering, pre-send MX checks, WhatsApp archiving and an export CRM."
            ),
            radar_body,
            [software_schema, radar_breadcrumb],
            active_nav="radar",
        )

        # 2B. OPEN-SOURCE PRODUCT PAGE: /products/seo-geo-auditor
        from lib.seo_geo_auditor_page import build_seo_geo_auditor_page
        sga_title, sga_desc, sga_body, sga_schemas = build_seo_geo_auditor_page(
            zh, site_url, dl["latestVersion"], LASTMOD_TOKEN
        )
        write_page(
            "/products/seo-geo-auditor",
            zh,
            sga_title,
            sga_desc,
            sga_body,
            sga_schemas,
            active_nav="oss",
        )

        # 3. SOFTWARE MATRIX HUB: /products
        matrix_body = f"""
    <section class="section">
      <div class="container">
        <nav aria-label="{'面包屑导航' if zh else 'Breadcrumb'}"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <span aria-current="page">{'产品' if zh else 'Products'}</span></nav>
        <div class="section-head">
          <div class="eyebrow">🧩 {'产品' if zh else 'PRODUCT'}</div>
          <h1>{'BuyerNova：外贸买家研究与 CRM 桌面软件' if zh else 'BuyerNova: B2B Buyer Research & Export CRM'}</h1>
          <p>{'用你的产品试搜三次，核对返回的公司官网。若只想试算装柜或报价，可以直接打开相应网页工具。桌面版需核对操作系统，检索、邮件、在线授权与远程模型需要网络连接。' if zh else 'Research companies that sell products like yours with three trial searches, or use a browser tool to plan a shipment. Check system requirements for the desktop app. Search, mail, activation and remote models use network services.'}</p>
          <div style="margin-top:16px;display:flex;gap:10px;flex-wrap:wrap;justify-content:center">
            <a class="btn btn-primary btn-sm" href="{pfx}/download">⬇️ {'下载安装包与安装指南 (macOS / Win) →' if zh else 'Download &amp; Install Guide (macOS / Win) →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/security">🔒 {'查看本地优先数据与安全架构 →' if zh else 'Read Local-First Data &amp; Security →'}</a>
          </div>
        </div>
        <div class="bento-grid">{prod_cards}</div>
        <p class="bn-product-note">{'使用多个邮箱时，请在每次跟进前' if zh else 'When using multiple accounts, '}<a href="{pfx}/docs/multi-brand-sender-relay-and-sent-mail-ledger-crm">{'核对原发件人和接替账号' if zh else 'verify the original sender and any fallback account before following up'}</a>{'。' if zh else '.'} <!-- kb:BN-F-0247 --></p>
      </div>
    </section>
    <section class="section" id="task-directory" aria-labelledby="task-choice">
      <div class="container">
        <div class="section-head">
          <h2 id="task-choice">{'从手头的工作选择工具' if zh else 'Which tool fits the work on your desk?'}</h2>
          <p>{'先把一项工作做完整，再决定是否需要桌面授权。下表列出每个入口能留下的记录，以及仍需由人作出的判断。' if zh else 'Choose a task you can finish today. This comparison shows the record each route can produce and the decision that still belongs with your team.'}</p>
        </div>
        <div class="bn-decision-wrap" role="region" aria-labelledby="task-evidence" tabindex="0">
          <table class="bn-decision-table">
            <caption id="task-evidence">{'免费工具与桌面版的使用范围' if zh else 'Free web tools and the desktop workspace'}</caption>
            <thead><tr><th scope="col">{'工作入口' if zh else 'Starting point'}</th><th scope="col">{'能带走什么' if zh else 'What you get'}</th><th scope="col">{'下一步核对' if zh else 'What to verify'}</th></tr></thead>
            <tbody>
            <tr><th scope="row"><a href="{pfx}/solutions">{'寻找进口商' if zh else 'Research an importer'}</a></th><td><span class="bn-column" aria-hidden="true">{'能带走什么' if zh else 'What you get'}</span>{'按地区选择检索词，带走一张空白核查表。用它记录企业登记、品牌归属和来源日期。' if zh else 'Pick a market and download a blank research sheet. Use it to document legal names, brand ownership and the date of each source.'}</td><td><span class="bn-column" aria-hidden="true">{'下一步核对' if zh else 'What to verify'}</span>{'分清开设批发账户和申请成为供应商。经销商品牌目录只能说明销售范围。' if zh else 'Distinguish a wholesale customer login from an application for new vendors. A line card establishes only what a distributor sells.'}</td></tr>
            <tr><th scope="row"><a href="{pfx}/tools/container-cbm-load-calculator">{'预估装柜数量' if zh else 'Estimate container loading'}</a></th><td><span class="bn-column" aria-hidden="true">{'能带走什么' if zh else 'What you get'}</span>{'输入外箱尺寸和重量，比较不同摆向的整箱数量、体积和载重。' if zh else 'Enter the outer carton dimensions and weight. Compare full-carton counts, volume and weight across orientations.'}</td><td><span class="bn-column" aria-hidden="true">{'下一步核对' if zh else 'What to verify'}</span>{'向货代确认实柜尺寸、门高、装卸间隙和叠放限制，再承诺交货数量。' if zh else 'Ask the forwarder to confirm the actual door opening, clearances and stacking limits before committing to a shipping quantity.'}</td></tr>
            <tr><th scope="row"><a href="{pfx}/tools/export-quote-fob-cif-calculator">{'准备报价' if zh else 'Prepare a quotation'}</a></th><td><span class="bn-column" aria-hidden="true">{'能带走什么' if zh else 'What you get'}</span>{'按批量和运输范围试算单价与总额，分开查看内部核算依据和客户可读的摘要。' if zh else 'Model a batch and check the invoice total against the unit price. Review the customer summary separately from the internal calculation.'}</td><td><span class="bn-column" aria-hidden="true">{'下一步核对' if zh else 'What to verify'}</span>{'确认采用的贸易条件、指定港口、保险口径与费用有效期。发出前请复核原件。' if zh else 'Confirm the agreed terms, named port, insurance basis and rate validity. Review the final document before release.'}</td></tr>
            <tr><th scope="row"><a href="{pfx}/products/buyer-radar">{'持续跟进项目' if zh else 'Manage an ongoing project'}</a></th><td><span class="bn-column" aria-hidden="true">{'能带走什么' if zh else 'What you get'}</span>{'在桌面版按企业查看沟通记录、样品事项和报价，便于接手人核对上下文。' if zh else 'Review correspondence, sample requests and quotations by company in the desktop app so that a colleague can follow the decision history.'}</td><td><span class="bn-column" aria-hidden="true">{'下一步核对' if zh else 'What to verify'}</span>{'先试用虚构项目核实附件、所属品牌和下一步负责人。确认本机备份和交接安排后再导入正式资料。' if zh else 'Use a fictional job to check attachments, account ownership and the next reviewer. Confirm backup and handover arrangements before importing operational records.'}</td></tr>
            </tbody>
          </table>
        </div>
        <h3>{'第一次试用可以怎样验收？' if zh else 'How to evaluate the desktop app'}</h3>
        <ol>
          <li>{'用熟悉的产品建立一份参照名单。比较实际搜索结果里的公司主体和产品证据。' if zh else 'Make a short reference list for a familiar product. Compare the companies you find with the evidence on their own websites.'}</li>
          <li>{'建一份虚构报价。重新打开后，核对币种、数量、单价和附件版本能否逐项还原。' if zh else 'Open a sample quotation twice. Verify that you can trace its currency, quantity, unit price and attachment version.'}</li>
          <li>{'按需要使用的电脑数、工作周期和换机频率，查看' if zh else ''}<a href="{pfx}/pricing">{'授权对照' if zh else 'Compare licences'}</a>{'。检查哪些服务需要单独付费。' if zh else ' by device count, project duration and likely replacements. Identify any separate service costs.'}</li>
        </ol>
      </div>
    </section>"""

        write_page(
            "/products",
            zh,
            f"{'软件产品：BuyerNova 与配套工具' if zh else 'Products: BuyerNova & Related Tools'} | {bname}",
            (
                f"{bname} 支持 macOS 与 Windows，可查找海外买家、核实官网证据并跟进报价。按电脑数量和换绑需求，比较 24 小时体验卡、专业年卡与团队版。"
                if zh
                else f"{bname} is B2B buyer research and export CRM desktop software for macOS and Windows, with a 24-hour pass, Pro annual and 5-seat team plans."
            ),
            matrix_body,
            [software_schema, {"@type":"BreadcrumbList","itemListElement":[
                {"@type":"ListItem","position":1,"name":"首页" if zh else "Home","item":f"{site_url}{pfx or '/'}"},
                {"@type":"ListItem","position":2,"name":"产品" if zh else "Products","item":f"{site_url}{pfx}/products"}
            ]}],
            active_nav="products",
        )

        # 3A-1. OFFICIAL DOWNLOAD & INSTALL HUB: /download (+ /zh/download)
        dl_mac_sha = dl.get("macosSha256", "")
        dl_win_sha = dl.get("windowsSha256", "")
        dl_ver = dl["latestVersion"]
        dl_date = dl.get("releaseDate", "2026-12-11")
        # A new checksum invalidates the measured size. Never reuse a previous build's size.
        measured_sizes = {'e0d986c233b00d61f4a475a50b8f70818d1c8522443d17060c0c04b56ec9cac1': 52347061, 'e6f273e3c90319aeab04821228b04bc5765dce11353f27a496264ebdc77d57c2': 25591525}
        def byte_label(sha):
            return f", {measured_sizes[sha] / 1_000_000:.1f} MB" if sha in measured_sizes else ""
        mac_size, win_size = byte_label(dl_mac_sha), byte_label(dl_win_sha)
        dl_release_tag_url = f"https://github.com/Alexanderhe1212/buyer-radar-releases/releases/tag/v{dl_ver}"
        dl_mac_cmd = "shasum -a 256 ~/Downloads/Buyer-Radar-macOS.dmg"
        dl_win_cmd = "Get-FileHash -Algorithm SHA256 \"$env:USERPROFILE\\Downloads\\Buyer-Radar-Windows-x64.zip\""
        dl_svg_caption = (
            f"BuyerNova v{dl_ver} 本地安装与 SHA-256 校验路径：从 GitHub Releases 下载官方包 → 核对 SHA256SUMS.txt → 检查系统提示并免码试搜 3 次。"
            if zh
            else f"BuyerNova v{dl_ver} verified desktop installation flow: download from GitHub Releases, verify SHA256SUMS.txt, check system prompts, and run 3 free sandbox searches."
        )
        dl_faqs = (
            [
                ("首次启动遇到系统警告怎么办？", "请先暂停安装，核对下载来源、文件名和 SHA-256。校验值吻合只说明文件与发布版本一致。若提示损坏、恶意软件或无法核实来源，请先联系管理员或支持团队。"),
                ("下载安装后必须先付费才能测试吗？", "不需要。每台新电脑安装后均可直接免费试搜 3 次，无需注册账号或输入激活码。如需用自己的产品词跑满 24 小时并测试发信，再按需选择 24 小时体验卡或年卡。"),
                ("买家资料保存在哪里？", "桌面端把买家库与 CRM 记录保存在本机 SQLite。实时搜索需要联网，连接邮箱、使用其他服务或分享导出文件前，请核对要传输的信息。"),
            ]
            if zh
            else [
                ("What if I see a security warning at first launch?", "Pause installation. Check the source, filename and SHA-256 digest. A match confirms that the file matches the published build. If the system reports damage or malware, or you cannot verify the source, contact your administrator or support."),
                ("Can I test BuyerNova after downloading without buying a license?", "Yes. Every new machine includes 3 free live sandbox searches with no account signup or license key required. You can upgrade to a 24-Hour Pass ($9) or annual license only after verifying buyer results on your own keywords."),
                ("Where are my buyer records kept?", "BuyerNova keeps buyer records and CRM notes in local SQLite storage. Live searches use the network. Review what you share before connecting a mailbox, using external services or sharing an export."),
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
        <p class="hero-sub">{'获取 BuyerNova（本地优先 B2B 外贸买家研究与出口 CRM 桌面软件）最新官方安装包。本页自动识别您的操作系统，提供 GitHub Releases 直连下载、SHA-256 完整性校验值，以及 macOS 与 Windows 首次启动检查步骤，新机安装后可免激活码直接免费试搜 3 次。' if zh else 'Get the latest official desktop installer for BuyerNova, a Local-First B2B Buyer Research &amp; Export CRM for macOS and Windows. This page detects your desktop OS automatically, links directly to GitHub Releases with published SHA-256 checksums, and walks through macOS Gatekeeper and Windows SmartScreen first-launch steps before your 3 free sandbox searches.'}</p>
        <p id="bnDetectedOs" style="font-size:14px;font-weight:600;color:var(--accent);margin:0 0 14px">{'支持 macOS 12+（Apple Silicon / Intel）与 Windows 10/11 (x64)' if zh else 'Available for macOS 12+ (Apple Silicon &amp; Intel) and Windows 10/11 (x64)'}</p>
        <div class="hero-ctas">
          <a id="bnDlMacBtn" class="btn btn-primary btn-lg" href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener">🍎 {'下载 macOS 安装包' if zh else 'Download for macOS'} (.dmg{mac_size})</a>
          <a id="bnDlWinBtn" class="btn btn-secondary btn-lg" href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener">🪟 {'下载 Windows x64 便携包' if zh else 'Download for Windows x64'} (.zip{win_size})</a>
          <a class="btn btn-secondary btn-lg" href="{esc(dl['checksumsUrl'])}" target="_blank" rel="noopener">🔐 {'SHA256SUMS.txt ↗' if zh else 'SHA256SUMS.txt ↗'}</a>
        </div>
        <div class="hero-meta">
          <span>✓ {'新机免激活码试搜 3 次' if zh else '3 Free Sandbox Searches (No Key)'}</span>
          <span>{'✓ 买家与 CRM 记录存本机 SQLite' if zh else '✓ Local SQLite for buyer and CRM records'}</span>
          <span>✓ <a href="{pfx}/changelog" style="color:inherit;text-decoration:underline">{'查看 v' + esc(dl_ver) + ' 更新日志' if zh else 'Read v' + esc(dl_ver) + ' Changelog'}</a></span>
          <span>✓ <a href="{pfx}/security" style="color:inherit;text-decoration:underline">{'本地优先安全架构' if zh else 'Local-First Security Architecture'}</a></span>
        </div>
        <p data-sender-compat="5.1.0" style="max-width:76ch;margin:14px auto;font-size:15px;line-height:1.65;color:inherit">{'下载版 v5.1.0 的多邮箱提示。原邮箱不可用时，发件池可能改选其他账号。需要固定品牌或发件人时，请先暂停相关流程并核对原邮箱。' if zh else 'Using several mailboxes in v5.1.0? The pool can choose another account if the original is unavailable. Pause the affected workflow and check the sender if the brand or mailbox must stay fixed.'} <a style="text-decoration:underline;color:inherit;font-weight:600" href="{pfx}/docs/multi-brand-sender-relay-and-sent-mail-ledger-crm">{'如何核对发件人' if zh else 'Check sender selection'}</a><!-- kb:BN-F-0247 --></p>
      </div>
    </section>

    <section class="section" style="padding:18px 0 10px">
      <div class="container">
        <div class="card" style="border:1.5px solid rgba(10,123,104,0.28);background:rgba(16,185,129,0.04);padding:20px">
          <span class="card-badge">{'试用指南' if zh else 'FIRST SEARCH'}</span>
          <h2 style="margin:8px 0 12px;font-size:21px;line-height:1.3">{'装好以后，怎样核对第一家公司？' if zh else 'How do I check my first potential buyer?'}</h2>
          <ol style="list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));gap:14px">
            <li style="padding:14px;border-radius:10px;background:var(--surface);border:1px solid var(--border)">
              <strong style="display:block;font-size:14.5px;margin-bottom:6px">{'1. 按产品和市场搜索' if zh else '1. Search one product and market'}</strong>
              <p style="margin:0;font-size:13.5px;color:var(--muted);line-height:1.6">{'新电脑可先免费试搜 3 次。实时搜索需要联网，使用公开产品词即可。无需提供客户名单或连接发信邮箱。' if zh else 'Use one of the 3 free searches on a new computer. A live search needs internet access. Start with a public product term and a market. You can leave your customer list and mailbox out of the trial.'}</p>
            </li>
            <li style="padding:14px;border-radius:10px;background:var(--surface);border:1px solid var(--border)">
              <strong style="display:block;font-size:14.5px;margin-bottom:6px">{'2. 打开企业官网取证' if zh else '2. Open the company website'}</strong>
              <p style="margin:0;font-size:13.5px;color:var(--muted);line-height:1.6">{'查看目标产品是否仍在售。记录具体网址和日期。若只找到客服渠道，采购联系人和采购意向都先留空。' if zh else 'Check whether the company still lists the relevant product. Save the source and date. A support address leaves the purchasing contact and any current demand unverified.'}</p>
            </li>
            <li style="padding:14px;border-radius:10px;background:var(--surface);border:1px solid var(--border)">
              <strong style="display:block;font-size:14.5px;margin-bottom:6px">{'3. 保留判断与待查项' if zh else '3. Keep a decision and a next step'}</strong>
              <p style="margin:0;font-size:13.5px;color:var(--muted);line-height:1.6">{'例如，官网展示香水礼盒，下一步要查谁负责包装。把依据和待查项写入本机笔记。需要导出时，先确认套餐权限。' if zh else 'For example, a fragrance brand lists gift sets. Note the evidence and identify who handles packaging as your next question. Check your plan before exporting.'}</p>
            </li>
          </ol>
          <p style="margin:14px 0 0;font-size:13.5px;color:var(--muted);line-height:1.6">{'想在安装前核验本地加密细节或对比透明年费？查看 ' if zh else 'Want to inspect local encryption details or transparent annual licensing first? Read '}<a href="{pfx}/security">{'安全与备份说明' if zh else 'Security and backup notes'}</a> {'与 ' if zh else 'and '}<a href="{pfx}/pricing">{'透明定价与 24h 体验卡方案（$9 / ¥39 起）' if zh else 'Transparent Pricing &amp; 24h Sprint Pass ($9 / ¥39)'}</a>。</p>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <h2>{'平台规格、系统要求与 SHA-256 校验表' if zh else 'System Requirements &amp; Package Verification Matrix'}</h2>
          <p>{'安装前可先核对文件体积与官方 ' if zh else 'Verify file size, OS requirements, and the published '}<a href="{esc(dl_release_tag_url)}" target="_blank" rel="noopener">GitHub Releases v{esc(dl_ver)}</a>{' 公布的 SHA-256 校验值。匹配仅表示文件与该校验值一致，请另核对来源与系统提示。' if zh else ' SHA-256 digest. A match confirms consistency with that digest. Check the source and any operating system warnings separately.'}</p>
        </div>
        <div role="region" tabindex="0" aria-label="{'安装包比较' if zh else 'Package details'}" data-scroll-view class="table-scroll">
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
              <tr><td><strong>{'官方文件名与体积' if zh else 'Package &amp; Size'}</strong></td><td><a href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener"><code>Buyer-Radar-macOS.dmg</code></a>{mac_size} (<a href="{esc(dl_release_tag_url)}" target="_blank" rel="noopener">GitHub Release</a>)</td><td><a href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener"><code>Buyer-Radar-Windows-x64.zip</code></a>{win_size} (<a href="{esc(dl_release_tag_url)}" target="_blank" rel="noopener">GitHub Release</a>)</td></tr>
              <tr><td><strong>{'最低系统要求' if zh else 'OS Requirement'}</strong></td><td>{'macOS 12 Monterey 或更高版本（Apple Silicon 与 Intel）' if zh else 'macOS 12 Monterey or newer (Apple Silicon &amp; Intel)'}</td><td>{'Windows 10 / Windows 11 (x64)' if zh else 'Windows 10 or Windows 11 (x64)'}</td></tr>
              <tr><td><strong>{'运行环境' if zh else 'Runtime'}</strong></td><td>{'安装包内含 Python 运行环境，在独立窗口打开本机工作台。' if zh else 'The app bundles Python and opens the local workbench in a separate window.'}</td><td>{'解压后的文件夹含运行环境和启动程序。' if zh else 'The extracted folder contains the runtime and launcher.'}</td></tr>
              <tr><td><strong>{'本机数据目录' if zh else 'Local Data Path'}</strong></td><td><code>~/Library/Application Support/Buyer Radar</code></td><td><code>%LOCALAPPDATA%\\Buyer Radar</code></td></tr>
              <tr><td><strong>{'首次打开提示' if zh else 'First launch'}</strong></td><td>{'此版本尚未通过 Apple 公证。请查阅 ' if zh else 'This build has not been notarized by Apple. Review '}<a href="https://support.apple.com/en-us/102445" target="_blank" rel="noopener">{'Apple 的安全说明' if zh else 'Apple’s guidance'}</a>.</td><td>{'首次启动可能有系统提示。请查阅 ' if zh else 'You may see a prompt. Review '}<a href="https://learn.microsoft.com/en-us/windows/security/operating-system-security/virus-and-threat-protection/microsoft-defender-smartscreen/" target="_blank" rel="noopener">{'Microsoft SmartScreen 文档' if zh else 'Microsoft SmartScreen guidance'}</a>.</td></tr>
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

        <div class="card" style="margin-top:22px;border:1px solid rgba(10,123,104,0.35);background:linear-gradient(135deg,rgba(16,185,129,0.06),rgba(15,23,42,0.02))">
          <span class="card-badge">🛡️ {'安装前核对' if zh else 'BEFORE YOU INSTALL'}</span>
          <h3 style="margin:10px 0 8px;font-size:19px">{'核对安装来源和联网范围' if zh else 'Check the installer and network activity'}</h3>
          <p style="margin:0 0 12px;font-size:14px;color:var(--ink-2)">{'当前 Mac 安装包未获 Apple 公证。安装前先核对来源和 SHA-256。网络观察仅能说明测试时执行的步骤。商店与开源记录对应各自的工具。' if zh else 'The current Mac installer is not notarized by Apple. Check the source and SHA-256 before installation. A network observation covers only the actions tested. Store and open-source listings relate to their own tools.'}</p>
          <div style="display:flex;flex-wrap:wrap;gap:10px;font-size:13.5px">
            <a class="btn btn-primary btn-sm" href="{pfx}/docs/verify-buyernova-local-first-privacy-network-audit">🔍 {'阅读 60 秒本地隐私与抓包自验指南 →' if zh else 'Read 60-Second Privacy &amp; Network Audit →'}</a>
            <a class="btn btn-secondary btn-sm" href="https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">🌐 Chrome Web Store ↗</a>
            <a class="btn btn-secondary btn-sm" href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn" target="_blank" rel="noopener">🌐 Edge Add-ons ↗</a>
            <a class="btn btn-secondary btn-sm" href="https://www.npmjs.com/package/open-backlink-kit" target="_blank" rel="noopener">📦 npm Registry ↗</a>
            <a class="btn btn-secondary btn-sm" href="https://glama.ai/mcp/servers/Alexanderhe1212/open-backlink-kit" target="_blank" rel="noopener">🔌 Glama MCP ↗</a>
            <a class="btn btn-secondary btn-sm" href="https://zenodo.org/records/25276021" target="_blank" rel="noopener">📄 CERN Zenodo DOI ↗</a>
          </div>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:0">
      <div class="container">
        <div class="section-head">
          <h2>{'分步安装与首次启动检查' if zh else 'Installation and first launch'}</h2>
          <p>{'先核对版本、文件名和摘要。若校验不一致或系统提示文件损坏或有害，请停止安装。请遵循单位的设备管理要求。' if zh else 'Check the version, filename and digest first. Stop if the digest differs or the system flags a damaged or harmful file. Follow your organization’s device policy.'}</p>
        </div>
        <div class="bento-grid download-checks" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr))">
          <div class="card" id="bnOsCardMac">
            <span class="card-badge">🍎 MACOS 12+ · GATEKEEPER</span>
            <h3>{'macOS 安装前检查' if zh else 'Before opening the macOS app'}</h3>
            <ol style="padding-left:20px;line-height:1.75;font-size:14.5px">
              <li>{'从上面的版本页下载 DMG 和 SHA256SUMS.txt。' if zh else 'Download the DMG and SHA256SUMS.txt from the linked release page.'}</li>
              <li>{'在终端运行下方命令，逐位比较该文件的校验值。' if zh else 'Run the command below in Terminal. Compare the entire digest with the DMG entry.'}</li>
              <li>{'确认来源且设备政策允许后，将镜像中的 Buyer Radar 拖入“应用程序”。' if zh else 'Once you trust the source and your policy permits installation, open the disk image and drag Buyer Radar to Applications.'}</li>
              <li>{'首次打开如出现警告，请查阅上方 Apple 说明，无法确认时请暂停并联系支持。' if zh else 'If you see a warning, read the Apple guidance above. Pause and contact support if unsure.'}</li>
            </ol>
            <p style="font-size:13px;color:var(--muted);margin:12px 0 6px">{'可选：在终端核对 SHA-256 摘要：' if zh else 'Optional: verify the SHA-256 digest in Terminal:'}</p>
            <pre tabindex="0" aria-label="macOS {'校验命令' if zh else 'checksum command'}" style="margin:0 0 10px;padding:10px;border-radius:8px;background:rgba(15,23,42,0.06);overflow-x:auto;font-size:12px"><code>{esc(dl_mac_cmd)}</code></pre>
            <button type="button" class="btn btn-secondary btn-sm" data-copy-cmd="{esc(dl_mac_cmd)}">{'复制 macOS 校验命令' if zh else 'Copy macOS Checksum Command'}</button>
          </div>
          <div class="card" id="bnOsCardWin">
            <span class="card-badge">🪟 WINDOWS 10/11 X64 · SMARTSCREEN</span>
            <h3>{'Windows 安装前检查' if zh else 'Before opening the Windows app'}</h3>
            <ol style="padding-left:20px;line-height:1.75;font-size:14.5px">
              <li>{'下载 Windows x64 压缩包和同版 SHA256SUMS.txt。' if zh else 'Download the Windows x64 ZIP and SHA256SUMS.txt for the same release.'}</li>
              <li>{'在 PowerShell 中执行下方命令，核对 ZIP 对应的完整哈希。' if zh else 'Run the command below in PowerShell. Compare the full hash with the ZIP entry.'}</li>
              <li>{'确认来源且设备政策允许后，完整解压到可写目录。' if zh else 'After verifying the source and checking your device policy, extract the entire archive to a writable folder.'}</li>
              <li>{'从解压目录打开 Buyer Radar.exe。出现系统警告时，先暂停，再按上方 Microsoft 说明复核。' if zh else 'Launch Buyer Radar.exe from the extracted folder. If Windows displays a warning, pause and consult the Microsoft guidance above.'}</li>
            </ol>
            <p style="font-size:13px;color:var(--muted);margin:12px 0 6px">{'可选：在 PowerShell 核对 SHA-256 摘要：' if zh else 'Optional: verify the SHA-256 digest in PowerShell:'}</p>
            <pre tabindex="0" aria-label="Windows {'校验命令' if zh else 'checksum command'}" style="margin:0 0 10px;padding:10px;border-radius:8px;background:rgba(15,23,42,0.06);overflow-x:auto;font-size:12px"><code>{esc(dl_win_cmd)}</code></pre>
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
            <a class="btn btn-primary btn-sm" href="{pfx}/docs/quickstart-installation-and-machine-code-activation">{'📖 安装、激活与邮箱设置指南 →' if zh else '📖 Installation, activation and mailbox guide →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/activate">{'🔑 核对设备和激活方式 →' if zh else '🔑 Check the device and activation steps →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/security">{'🔒 本地优先数据与安全架构 →' if zh else '🔒 Local-First Data &amp; Security →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/changelog">{'📋 v' + esc(dl_ver) + ' 发行记录 →' if zh else '📋 v' + esc(dl_ver) + ' Release Changelog →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/pricing">{'对比价格和使用期限 →' if zh else 'Compare pricing and terms →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/products/buyer-radar">{'🧩 查看完整功能介绍 →' if zh else '🧩 Explore Full Feature Overview →'}</a>
          </div>
          <p style="margin:14px 0 0;font-size:12.5px;color:var(--muted)">{'作者与维护：Hugo He · 更新日期：' + LASTMOD_TOKEN if zh else 'Author: Hugo He · Updated ' + LASTMOD_TOKEN}</p>
        </div>
      </div>
    </section>"""

        # Only use the four-plan offer on pages that show all four choices.
        licensing_schema = {
            **software_schema,
            "@id": f"{site_url}{pfx}/products/buyer-radar#software",
            "offers": {**software_schema["offers"], "url": f"{site_url}{pfx}/activate"},
        }
        download_software_schema = {
            **licensing_schema,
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
            "架构示例。SQLite 和文件库在本机，邮件与更新会联网。AI、检索、验证和消息通知的请求另见下文。"
            if zh
            else "Examples of local SQLite records, attachments and connections to mail and release services. AI, research, checks and notifications are described separately."
        )
        sec_faqs = (
            [
                ("本地优先是否意味着所有操作都能断网完成？", "桌面端在工作区内保存 buyers.sqlite、crm.sqlite 和附件。搜索会访问网站。邮件核验会查询 DNS，SMTP 探测可能向接收服务器提供地址。收发邮件需要邮箱服务。"),
                ("授权码和邮箱凭据怎样保存？", "当前下载版使用 macOS Keychain 或 Windows DPAPI。旧版 Mac 组件在钥匙串不可用时有备用文件路径，不能假定每次保存都受到钥匙串保护。遇到组件异常请暂停录入并咨询管理员。"),
                ("启用 AI 或回信提醒会发生什么？", "远程模型会收到任务所需的提示和相关材料。下载版在部分异常时可能使用其他已配置的服务商重试。启用 Webhook 回信提醒时，选定的服务会收到地址、主题和摘要。先用虚构样本核对设置。"),
            ]
            if zh
            else [
                ("Does local-first mean every action works offline?", "The workspace stores buyers.sqlite, crm.sqlite and attachments locally. Search visits websites. Address checks use DNS and may present the recipient address to a mail server during an SMTP probe. Sending and receiving mail requires a mailbox provider."),
                ("How are mailbox and API credentials stored?", "The desktop release uses macOS Keychain or Windows DPAPI. Its Mac component has a local file fallback if Keychain is unavailable. Do not assume every save is protected by Keychain. Stop entering credentials if the component fails and consult your administrator."),
                ("What changes when I connect AI or reply alerts?", "A remote model receives prompts and task material. On some failures this release can retry with another configured provider. Reply alerts can send addresses, subjects and excerpts to the selected Webhook. Check the setup with fictional examples first."),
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
        <h1>{'本地优先数据与安全架构：存在哪里，何时联网' if zh else 'Local-First Data &amp; Security Architecture'}</h1>
        <p class="hero-sub">{'BuyerNova 桌面端 5.1.0 使用本机 SQLite 客户库。联网检索、邮件核验、收发邮件和远程模型分别处理不同数据。下面按操作说明发送内容和接收方。' if zh else 'BuyerNova desktop 5.1.0 keeps its CRM in local SQLite databases. Research, verification, mail and remote models use network services. Check what each action sends and who receives it.'}</p><!-- kb:BN-F-0040, BN-F-0209, BN-F-0210, BN-F-0211, BN-F-0212 -->
        <div class="hero-ctas">
          <a class="btn btn-primary" href="{pfx}/download">⬇️ {'下载官方安装包（含 SHA-256 校验）→' if zh else 'Download Official Installer (SHA-256) →'}</a>
          <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'查看一次性授权方案 →' if zh else 'View One-Time License Plans →'}</a>
          <a class="btn btn-secondary" href="{pfx}/privacy">📄 {'阅读隐私政策 →' if zh else 'Read Privacy Policy →'}</a>
        </div>
        <p data-sender-compat="5.1.0" style="max-width:76ch;margin:14px auto;font-size:15px;line-height:1.65;color:inherit">{'下载版 v5.1.0 的多邮箱提示。原邮箱不可用时，发件池可能改选其他账号。需要固定品牌或发件人时，请先暂停相关流程并核对原邮箱。' if zh else 'Using several mailboxes in v5.1.0? The pool can choose another account if the original is unavailable. Pause the affected workflow and check the sender if the brand or mailbox must stay fixed.'} <a style="text-decoration:underline;color:inherit;font-weight:600" href="{pfx}/docs/multi-brand-sender-relay-and-sent-mail-ledger-crm">{'如何核对发件人' if zh else 'Check sender selection'}</a><!-- kb:BN-F-0247 --></p>
      </div>
    </section>

    <section class="section" style="padding-bottom:12px">
      <div class="container">
        <div class="card" style="border:1px solid rgba(10,123,104,0.28);background:linear-gradient(135deg,rgba(16,185,129,0.06),rgba(37,99,235,0.03))">
          <span class="card-badge">⚡ {'按操作检查数据流向' if zh else 'DATA BY TASK'}</span>
          <h2 style="margin:10px 0 8px;font-size:clamp(20px,2.6vw,26px)">{'哪些资料保存在电脑上，哪些操作需要联网？' if zh else 'What stays on this computer and what uses the network?'}</h2>
          <p style="margin:0 0 16px;color:var(--muted);font-size:14.5px">{'例如，保存一份本地报价与通过邮箱把它发给买家是两项独立操作。前者写入工作区，后者还会把正文和所选附件交给邮箱服务。' if zh else 'Saving a quote writes a record in the workspace. Sending it by email also hands the message and the selected files to your mail provider.'}<!-- kb:BN-F-0012 BN-F-0028 BN-F-0040 BN-F-0048 BN-F-0138 BN-F-0140 --></p>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:14px">
            <div style="padding:16px;border-radius:12px;background:var(--surface);border:1.5px solid rgba(10,123,104,0.4)">
              <div style="font-size:12px;font-weight:700;letter-spacing:.04em;color:#0a7b68;margin-bottom:8px">✅ {'BuyerNova 桌面端（本机优先）' if zh else 'BuyerNova DESKTOP (LOCAL-FIRST)'}</div>
              <ul style="margin:0;padding-left:18px;font-size:13.5px;line-height:1.68">
                <li><strong>{'客户与报价数据：' if zh else 'Buyer &amp; Quote Data:'}</strong> {'客户与报价记录保存在工作区 SQLite 数据库，附件在本机文件库。' if zh else 'SQLite stores workspace records. A local file store holds the attachments.'}</li>
                <li><strong>{'企业邮授权凭证：' if zh else 'Mailbox Credentials:'}</strong> {'查看下方 Keychain 和 DPAPI 的适用条件。' if zh else 'Review the Keychain and DPAPI storage conditions below.'}</li>
                <li><strong>{'发信与网络边界：' if zh else 'Network &amp; Sending:'}</strong> {'本机工作台通过回环地址访问。网络功能仍可从电脑向外发起请求。' if zh else 'The workbench listens on loopback. Network features can still initiate outbound connections.'}</li>
                <li><strong>{'授权核验 ·' if zh else 'Licence checks.'}</strong> {'签名在本机验证，授权领取、撤销检查和版本更新可能需要联网。' if zh else 'Signatures are checked locally. Licence claims, revocation checks and updates can use the network.'}</li>
              </ul>
            </div>
            <div style="padding:16px;border-radius:12px;background:var(--surface);border:1px solid var(--border)">
              <div style="font-size:12px;font-weight:700;letter-spacing:.04em;color:var(--muted);margin-bottom:8px">☁️ {'评估云端 CRM 时要问的问题' if zh else 'QUESTIONS FOR A HOSTED CRM'}</div>
              <ul style="margin:0;padding-left:18px;font-size:13.5px;line-height:1.68;color:var(--muted)">
                <li><strong>{'客户与报价数据：' if zh else 'Buyer &amp; Quote Data:'}</strong> {'核对服务区域、保留期限和停止付费后的导出条件。' if zh else 'Check hosting region, retention and export rights at the end of a subscription.'}</li>
                <li><strong>{'企业邮授权凭证：' if zh else 'Mailbox Credentials:'}</strong> {'核对托管商如何保存授权令牌和撤销授权。' if zh else 'Ask where tokens are stored and how to revoke access.'}</li>
                <li><strong>{'发信与网络边界：' if zh else 'Network &amp; Sending:'}</strong> {'查看实际发件路径以及哪些服务能读取邮件内容。' if zh else 'Check the sending route and which services can read message content.'}</li>
                <li><strong>{'离线使用 ·' if zh else 'Offline use.'}</strong> {'确认哪些操作需要登录，以及如何备份和恢复本地副本。' if zh else 'Confirm which actions require sign-in and how to back up or restore a local copy.'}</li>
              </ul>
            </div>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:16px;align-items:center">
            <a class="btn btn-primary btn-sm" href="{pfx}/download">⬇️ {'下载与验证安装包 →' if zh else 'Check the installer and download →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/pricing">💳 {'查看各方案费用与期限 →' if zh else 'Compare licence fees and terms →'}</a>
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
        <div role="region" tabindex="0" aria-label="{'产品组件' if zh else 'Product components'}" data-scroll-view class="table-scroll">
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
                <td>{'工作区本机存档。联网功能可处理选定记录。' if zh else 'Local workspace. Online features can process selected records.'}</td>
                <td>{'不同工作区使用独立数据库。请核实备份范围和恢复流程。' if zh else 'Workspaces have separate databases. Check your backup scope and recovery procedure.'}</td>
              </tr>
              <tr>
                <td><strong>{'客户附件保险库' if zh else 'Attachment File Vault'}</strong></td>
                <td><code>crm_vault/objects/&lt;sha[:2]&gt;/&lt;sha256&gt;</code></td>
                <td>{'原件存本机。邮件附件和远程识别另有传输。' if zh else 'Stored locally. Sending attachments or using remote recognition transfers selected files.'}</td>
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
                <td>{'macOS Keychain 或旧版备用路径 / Windows DPAPI' if zh else 'macOS Keychain or legacy fallback / Windows DPAPI'}</td>
                <td>{'验证和同步需要连接邮箱或身份服务。' if zh else 'Authentication and sync contact the mailbox or identity provider.'}</td>
                <td>{'macOS 调用原生 ' if zh else 'macOS '}<a href="https://developer.apple.com/documentation/security/keychain_services" target="_blank" rel="noopener">Keychain Services</a>{' (SecItemAdd)；Windows 调用 ' if zh else ' (SecItemAdd/SecItemCopyMatching); Windows '}<a href="https://learn.microsoft.com/en-us/windows/win32/api/dpapi/" target="_blank" rel="noopener">DPAPI</a>{' (CryptProtectData) 绑定当前 Windows 用户加密' if zh else ' (CryptProtectData) bound to the local OS user'}</td>
              </tr>
              <tr>
                <td><strong>{'外发节流与退信熔断' if zh else 'Send Pacing &amp; Bounce Guard'}</strong></td>
                <td>{'本机 SQLite 策略表与退信日志（bounce_log）' if zh else 'Local SQLite pacing and bounce_log tables'}</td>
                <td>{'直连用户自有企业邮，不使用共享云端发信池' if zh else 'Direct to your own mailbox provider; no shared SaaS sending pool'}</td>
                <td>{'检查工作区的发件上限、退信、回复及退订。名单过滤无法保证进入收件箱。' if zh else 'Review workspace limits, bounces, replies and opt-outs. Checks cannot guarantee inbox placement.'}</td>
              </tr>
              <tr>
                <td><strong>{'机器码与离线授权' if zh else 'Offline License Check'}</strong></td>
                <td>{'本机授权文件 + 硬件哈希机器码 (BRM)' if zh else 'Local license file + SHA-256 hardware ID (BRM)'}</td>
                <td>{'授权签名在本机核验。在线领取和撤销检查可产生网络请求。' if zh else 'Local signature checks. Claims and revocation checks may use the network.'}</td>
                <td>{'纯 Python NIST P-256 ECDSA-SHA256 公钥验签（BRK1 签名格式），客户端不含私钥' if zh else 'Pure-Python NIST P-256 ECDSA-SHA256 verification of BRK1 keys; private signing key never ships in client builds'}</td>
              </tr>
              <tr>
                <td><strong>{'版本检查与安装包更新' if zh else 'Update Checks'}</strong></td>
                <td><a href="{esc(brand['buyerRadarRepoUrl'])}" target="_blank" rel="noopener">Alexanderhe1212/buyer-radar-releases</a></td>
                <td>{'联系发布服务查询版本，下载更新时还会请求安装文件。' if zh else 'Checks release metadata and requests files when installing updates.'}</td>
                <td>{'每次发布附带 ' if zh else 'Every release publishes '}<a href="{esc(dl['checksumsUrl'])}" target="_blank" rel="noopener">SHA256SUMS.txt</a>{'；Windows 分阶段更新器在解压前强制核验下载包 SHA-256 摘要' if zh else '; Windows staged updater verifies the archive SHA-256 digest before extraction'}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <figure style="margin:24px 0 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 840 150" width="100%" height="auto" role="img" aria-label="{esc(sec_svg_caption)}">
            <rect x="12" y="14" width="520" height="122" rx="12" fill="#f0fdf4" stroke="#0a7b68" stroke-width="1.5"/>
            <text x="28" y="38" font-size="12.5" font-weight="700" fill="#0a7b68">YOUR COMPUTER · LOCAL STORAGE AND WORKBENCH</text>
            <rect x="28" y="52" width="150" height="68" rx="8" fill="#ffffff" stroke="#cbd5e1"/>
            <text x="103" y="80" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">SQLite WAL + Vault</text>
            <text x="103" y="100" text-anchor="middle" font-size="11" fill="#475569">crm.sqlite &amp; SHA-256</text>
            <rect x="194" y="52" width="156" height="68" rx="8" fill="#ffffff" stroke="#cbd5e1"/>
            <text x="272" y="80" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">Credential Storage</text>
            <text x="272" y="100" text-anchor="middle" font-size="11" fill="#475569">See platform notes</text>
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
            <h3>{'本机 SQLite、附件与备份目标' if zh else 'Local SQLite, attachments and backup destinations'}</h3>
            <p>{'工作区的记录和附件分别保存。备份时请同时核对数据库和附件，检查导出文件及同步盘上是否另有副本。卸载程序不会自动删除所有副本。' if zh else 'Records and files are stored separately. Back up both. Check exports and synced folders for additional copies. Removing the app does not clear every copy.'}</p>
            <p>{'下载版 5.1.0 在云备份选项未设置时，可能默认向可用的 iCloud Drive（Mac）或 OneDrive（Windows）目录写入快照和附件副本。自选目录也可能同步。请在录入数据前查看每个工作区的目标。目录写入成功无法确认远端已同步。' if zh else 'If no cloud preference is saved, the 5.1.0 download can write snapshots and attachment copies to an available iCloud Drive folder on Mac or OneDrive folder on Windows by default. Custom folders may also sync. Check each workspace before entering data. A successful folder write cannot confirm remote sync.'}</p><!-- kb:BN-F-0217 -->
          </div>
          <div class="card">
            <span class="card-badge">02 · OS VAULT</span>
            <h3>{'邮箱凭据与旧版备用路径' if zh else 'Mailbox credentials and legacy fallback'}</h3>
            <p>{'下载版 5.1.0 在 Mac 上优先使用 Keychain。旧版组件失败时可写入不具备钥匙串保护的本机备用文件。Windows 使用 DPAPI。请在受信设备上配置凭据，组件不可用时暂停录入。' if zh else 'The 5.1.0 download prefers Keychain on Mac. If the helper fails, a local file fallback may lack Keychain protection. Windows uses DPAPI. Use a trusted device and stop entering credentials if the system component is unavailable.'}</p>
          </div>
          <div class="card">
            <span class="card-badge">03 · DOMAIN SAFETY</span>
            <h3>{'收发邮件与回信提醒' if zh else 'Mail and reply alerts'}</h3>
            <p>{'收发邮件使用已连接的邮箱。启用邮件同步时，IMAP 可读取信件。启用回复提醒时，Webhook 服务可能接收邮箱地址、主题与内容摘要。' if zh else 'Mail uses your connected provider. IMAP can retrieve messages. A configured Webhook can receive addresses, subjects and excerpts when reply alerts are enabled.'}</p>
          </div>
        </div>

        <div class="card" style="margin-top:24px" id="security-verification-workflow">
          <span class="card-badge">{'🛡️ 4 步本地安全核验流程' if zh else '🛡️ 4-STEP LOCAL SECURITY VERIFICATION'}</span>
          <h2 style="margin:10px 0 8px;font-size:22px">{'在自己的设备上核对存储和连接' if zh else 'Check storage and connections on your device'}</h2>
          <p style="margin:0 0 14px;color:var(--muted);font-size:14.5px">{'请使用空白工作区、虚构名片和测试文字。不要在公共报告里附带密钥、客户名单或通信内容。' if zh else 'Use a blank workspace and fictional examples. Keep keys, customer details and private messages out of public reports.'}</p>
          <ol style="margin:0;padding-left:20px;display:grid;gap:10px;font-size:14.5px;line-height:1.65;color:var(--ink-2)">
            <li><strong>{'第 1 步：核对安装包 SHA-256 校验值' if zh else 'Step 1: Verify Installer SHA-256 Checksum Before Launch'}</strong>{'：从 GitHub Releases 下载 macOS (.dmg) 或 Windows (.zip) 安装包后，对照官方 <code>SHA256SUMS.txt</code> 在终端核验摘要，确认二进制文件未被篡改。' if zh else ': Download the macOS (.dmg) or Windows (.zip) package from GitHub Releases and match its SHA-256 digest against <code>SHA256SUMS.txt</code> locally.'}</li>
            <li><strong>{'第 2 步：确认 127.0.0.1 回环监听与本地 SQLite 落盘' if zh else 'Step 2: Confirm 127.0.0.1 Loopback Binding and Local SQLite Storage'}</strong>{'。分别核对工作台的回环地址、工作区数据库 <code>crm.sqlite</code> 和本机附件目录。请勿分享带有会话令牌的地址。' if zh else '. Check the workbench loopback address, the workspace database <code>crm.sqlite</code> and the separate local attachment folder. Do not share a URL containing a session token.'}</li>
            <li><strong>{'第 3 步 · 核对凭据存储条件' if zh else 'Step 3. Check credential storage'}</strong>{'。请管理员确认系统组件可用。不要把组件存在或一次成功操作当作所有历史凭据均加密的证据。' if zh else '. Ask IT to verify the system component. Its presence or one successful operation cannot establish how earlier credentials were stored.'}</li>
            <li><strong>{'第 4 步 · 分开记录每种操作' if zh else 'Step 4. Observe one action at a time'}</strong>{'。先观察空闲状态，再分别查看搜索、邮箱和更新设置。短时观察不能证明所有功能都不会传输数据。' if zh else '. Compare idle behaviour with search, mail and update settings. A short observation cannot establish what every feature transmits.'}</li>
          </ol>
        </div>

        <div class="card" style="margin-top:24px" id="cloud-crm-vs-local-first-2027">
          <span class="card-badge">{'部署前检查' if zh else 'BEFORE DEPLOYMENT'}</span>
          <h2 style="margin:10px 0 8px;font-size:22px">{'如何选择适合团队的存储方案？' if zh else 'Which storage model fits your team?'}</h2>
          <p style="margin:0 0 14px;color:var(--muted);font-size:14.5px">{'本地存储需要管理设备访问、备份和交接。托管方案需要检查服务商条款、账户权限和迁移流程。建议用同一份测试资料演练恢复。' if zh else 'Local storage requires device access controls, backups and handover procedures. Hosted services require a review of terms, account permissions and portability. Test recovery with the same sample in each system.'}</p>
          <div role="region" tabindex="0" aria-label="{'安全风险比较' if zh else 'Security considerations'}" data-scroll-view style="overflow-x:auto">
            <table class="comparison-table" style="width:100%;border-collapse:collapse;font-size:14px">
              <thead>
                <tr>
                  <th>{'风险维度' if zh else 'Risk Surface'}</th>
                  <th>{'传统云端 SaaS CRM' if zh else 'Multi-Tenant Cloud CRM'}</th>
                  <th>{'BuyerNova 本地优先架构' if zh else 'BuyerNova Local-First Architecture'}</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td><strong>{'买家名单与报价存储' if zh else 'Buyer Lists &amp; Quotes'}</strong></td>
                  <td>{'核对托管位置、访问权与迁移流程' if zh else 'Verify hosting, access and portability'}</td>
                  <td>{'本机 SQLite，导出受授权条件限制' if zh else 'Local SQLite. Check licence conditions for exports.'}</td>
                </tr>
                <tr>
                  <td><strong>{'企业邮箱授权凭证' if zh else 'Mailbox Credentials'}</strong></td>
                  <td>{'核对授权范围与令牌保留期限' if zh else 'Check granted scopes and token retention'}</td>
                  <td>{'查看本页的 Keychain 与 DPAPI 条件' if zh else 'See the Keychain and DPAPI notes above'}</td>
                </tr>
                <tr>
                  <td><strong>{'发信池与域名声誉' if zh else 'Sending Pool &amp; Domain Reputation'}</strong></td>
                  <td>{'核实发送路径、邮箱和 IP 策略' if zh else 'Review the sending route, mailbox and IP policy'}</td>
                  <td>{'使用已配置的企业邮箱。另查实际发件账号、发信上限和退信情况。' if zh else 'Uses a configured mailbox. Check the actual sender, daily limit and bounce status.'}</td>
                </tr>
                <tr>
                  <td><strong>{'隐私合规独立核验' if zh else 'Independent Privacy Audit'}</strong></td>
                  <td>{'查阅数据处理条款与访问日志' if zh else 'Review processing terms and access logs'}</td>
                  <td>{'分别检查安装包、存储与各项联网功能' if zh else 'Check the installer, storage and connected features separately'}</td>
                </tr>
              </tbody>
            </table>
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
            <a class="btn btn-secondary btn-sm" href="{pfx}/docs/verify-buyernova-local-first-privacy-network-audit">{'🔍 网络观察示例与局限 →' if zh else '🔍 Network observations and limits →'}</a>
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
            "dateModified": LASTMOD_TOKEN,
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
                "了解 BuyerNova 怎样在本机保存客户档案和附件，何时能使用 Keychain 或 DPAPI，并核查邮件、远程模型和云盘备份分别会传输哪些数据。"
                if zh
                else "Review local SQLite storage, Keychain and DPAPI conditions and how BuyerNova uses mail, remote models and other network services."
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
    <!-- kb:BN-F-0001 BN-F-0002 BN-F-0003 BN-F-0007 BN-F-0010 BN-F-0012 BN-F-0013 BN-F-0014 BN-F-0017 BN-F-0019 BN-F-0021 BN-F-0040 BN-F-0041 BN-F-0048 BN-F-0138 -->
    <section class="hero" style="padding-bottom:24px">
      <div class="container">
        <div class="eyebrow">🧭 {'关于 BuyerNova · 更新于 ' + LASTMOD_TOKEN + ' · 维护者：Hugo He' if zh else 'About BuyerNova · Updated ' + LASTMOD_TOKEN + ' · Maintained by Hugo He'}</div>
        <h1>{'关于 BuyerNova：为什么我们坚持做本地优先外贸 CRM' if zh else 'About BuyerNova: Why We Built a Local-First Export CRM'}</h1>
        <p class="hero-sub">{'BuyerNova 面向外贸工厂、贸易团队和独立出口商，由中国江苏常州的独立开发者 Hugo He 维护。电脑上的 SQLite 工作区保存客户、报价和跟进记录，附件单独存放。检索、收发邮件和远程 AI 会连接对应服务。备份目录也可能同步，请先检查自己的设置。' if zh else 'BuyerNova is a desktop CRM for export factories, trading teams and independent exporters. Hugo He develops it in Changzhou, China. Buyer records, quotations and follow-ups use a local SQLite workspace, with separate storage for attachments. Search, email and remote AI services use the network. Review backup locations for cloud synchronization.'}</p>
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
              <div style="font-size:12px;font-weight:700;color:var(--accent);margin-bottom:4px">02 · {'本机客户库与备份' if zh else 'LOCAL RECORDS AND BACKUPS'}</div>
              <h3 style="margin:0 0 6px;font-size:16px">{'先核对本地记录和凭据保护方式' if zh else 'Check local records and credential protection'}</h3>
              <p style="margin:0 0 10px;font-size:13.5px;color:var(--muted)">{'工作区保存客户档案，联网操作另行核查。使用下载版 5.1.0 时，请先阅读 Keychain、备用路径和 DPAPI 的说明。' if zh else 'The workspace holds buyer records. Review network activity separately. For the 5.1.0 download, check the Keychain, fallback and DPAPI notes first.'}</p>
              <a class="btn btn-secondary btn-sm" href="{pfx}/security">{'查看安全架构 →' if zh else 'Verify Security Architecture →'}</a>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:12px;font-weight:700;color:var(--accent);margin-bottom:4px">03 · {'零自动续费与席位税' if zh else 'FLAT ANNUAL LICENSING'}</div>
              <h3 style="margin:0 0 6px;font-size:16px">{'按电脑数量和使用期限选择授权' if zh else 'Choose a term and device count'}</h3>
              <p style="margin:0 0 10px;font-size:13.5px;color:var(--muted)">{'可以先免码试搜。短期项目可选体验卡或专业月卡，长期使用可比较专业年卡和团队年卡。购买前请核对设备数量、换机条件和实际币种。' if zh else 'Start with the free searches. Consider a pass or a 30-day Pro licence for a short project. For longer use, compare the Pro and Team annual plans. Check devices, transfer terms and the checkout currency.'}</p>
              <a class="btn btn-primary btn-sm" href="{pfx}/download">{'免费下载试搜 3 次 →' if zh else 'Download Free (3 Searches) →'}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <h2>{'我们的四条产品原则' if zh else 'Four product principles'}</h2>
          <p>{'外贸 B2B 团队最昂贵的资产不是软件订阅，而是经过多年积累的海外买家档案、报价历史与企业域名信誉。下表对比了我们的设计取舍与底层公开标准。' if zh else "An export team's most valuable assets are its verified buyer relationships, quote history, and corporate domain reputation. Here is how our desktop architecture protects all three."}</p>
        </div>
        <div role="region" tabindex="0" aria-label="{'设计原则' if zh else 'Design principles'}" data-scroll-view class="table-scroll">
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
                <td>{'各工作区使用本机 SQLite 记录买家与跟进，附件另存。下载版 5.1.0 在未设置云备份偏好时可能写入 iCloud Drive 或 OneDrive。请先核对目的地。' if zh else 'Each workspace stores records in local SQLite and files separately. If no backup preference is saved, the 5.1.0 download may write to iCloud Drive or OneDrive. Check destinations first.'}</td>
                <td><a href="https://www.sqlite.org/wal.html" target="_blank" rel="noopener">SQLite WAL</a> · <a href="{pfx}/security">{'安全架构页' if zh else 'Security Architecture'}</a></td>
              </tr>
              <tr>
                <td><strong>{'2. 自有企业邮直发与护域' if zh else '2. Direct SMTP/IMAP Without Cloud Lock-In'}</strong></td>
                <td>{'接入自有邮箱后，先复核邮箱限额、审核模式和退信暂停设置。邮件服务商处理实际收发。' if zh else 'With a connected mailbox, check limits, approval mode and bounce settings. Your mail provider handles transport.'}</td>
                <td><a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208</a> · <a href="https://www.rfc-editor.org/rfc/rfc9989.html" target="_blank" rel="noopener">RFC 9989</a></td>
              </tr>
              <tr>
                <td><strong>{'3. 透明一次性 / 年卡授权' if zh else '3. Transparent One-Time &amp; Annual Pricing'}</strong></td>
                <td>{'新机可先试搜 3 次。24 小时体验卡 $9 或 ¥39，48 小时内升级年卡可联系支持全额抵扣。专业年卡 $199 或 ¥1,280，团队年卡 $499 或 ¥2,980。一次付款。' if zh else 'Try three searches on a new computer. The 24-hour pass is $9 or ¥39. Upgrade to an annual plan within 48 hours and contact support for full credit. Annual Pro is $199 or ¥1,280 and Team is $499 or ¥2,980. One-time payment.'}</td>
                <td><a href="{pfx}/pricing">{'完整价格表' if zh else 'Pricing &amp; Licensing'}</a> · <a href="{pfx}/refund">{'7 天退款政策' if zh else '7-Day Refund Policy'}</a></td>
              </tr>
              <tr>
                <td><strong>{'4. MIT 开源 SEO/GEO 伴随工具' if zh else '4. MIT Open-Source SEO &amp; GEO Companion Toolkit'}</strong></td>
                <td>{'我们也维护 MIT 许可的 open-backlink-kit 以及 SEO &amp; GEO Auditor 浏览器扩展。源码、命令行发布与扩展商店各有版本记录。' if zh else 'We also maintain the MIT-licensed open-backlink-kit and the SEO &amp; GEO Auditor browser extension. Source, command-line releases and browser listings have separate version histories.'}</td>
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
            <text x="104" y="90" text-anchor="middle" font-size="11" fill="#0a7b68">Review backups</text>

            <rect x="216" y="16" width="184" height="106" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
            <text x="308" y="48" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">Direct SMTP / IMAP</text>
            <text x="308" y="70" text-anchor="middle" font-size="11" fill="#475569">30/day (+10/wk) ramp</text>
            <text x="308" y="90" text-anchor="middle" font-size="11" fill="#1d4ed8">mailbox bounce limits</text>

            <rect x="420" y="16" width="184" height="106" rx="10" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
            <text x="512" y="48" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">Flat License Pricing</text>
            <text x="512" y="70" text-anchor="middle" font-size="11" fill="#475569">$9 Pass / $199 Pro</text>
            <text x="512" y="90" text-anchor="middle" font-size="11" fill="#b45309">Offline ECDSA BRK1</text>

            <rect x="624" y="16" width="184" height="106" rx="10" fill="#f8fafc" stroke="#64748b" stroke-width="1.5"/>
            <text x="716" y="48" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">MIT Open-Source Kit</text>
            <text x="716" y="70" text-anchor="middle" font-size="11" fill="#475569">Chrome &amp; Edge</text>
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
            <p>{'BuyerNova 由 Hugo He 维护。公开发行页提供桌面端安装包与 SHA-256 校验清单。需要帮助时，可通过本页列出的邮箱或 WhatsApp 联系支持。' if zh else 'Hugo He maintains BuyerNova. Each listed desktop release includes installers and a SHA-256 checksum file. Contact support by email or WhatsApp through the links on this page.'}</p>
          </div>
          <div class="card">
            <span class="card-badge">02 · HONEST BOUNDARIES</span>
            <h3>{'哪些团队不适合 BuyerNova' if zh else 'When BuyerNova Is Not the Right Fit'}</h3>
            <p>{'如果您需要覆盖全球上亿条北美个人手机号码的云端托管数据库、或需要几十名远程销售在浏览器里实时多人编辑同一条线索，云端 SaaS 工具会更契合您的需求。欢迎查看我们的 ' if zh else 'If your team needs a hosted multi-million North American direct-dial database or real-time browser collaboration across dozens of remote reps, a cloud SaaS platform is a better match. Compare workflow trade-offs honestly on our '}<a href="{pfx}/alternatives">{'客观竞品替代对比枢纽' if zh else 'objective Alternatives Hub'}</a>。</p>
          </div>
          <div class="card">
            <span class="card-badge">03 · EMPIRICAL DATA</span>
            <h3>{'用可复现数据代替营销口号' if zh else 'Reproducible Benchmarks Over Marketing Claims'}</h3>
            <p>{'阅读匿名汇总的 ' if zh else 'Review the anonymized '}<a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'外贸邮件退信和回复分类报告' if zh else 'export email report'}</a>{'。其中按已联系域名统计硬退信，按消息与账号分别统计回复。不能据此判断进箱率、实际采购意向或未来表现。' if zh else '. It separates hard bounces by contacted domain from inbound messages and account labels. Inbox placement, purchase intent and future results remain unknown.'}</p>
          </div>
        </div>

        <div class="card" style="margin-top:24px">
          <span class="card-badge">{'📬 联系与透明验证' if zh else '📬 DIRECT CONTACT &amp; VERIFICATION'}</span>
          <h2 style="margin:8px 0 10px;font-size:22px">{'直接联系维护者或核验公开仓库' if zh else 'Reach the Maintainer or Inspect Public Releases'}</h2>
          <p style="margin:0 0 14px;color:var(--muted);font-size:14.5px">{'电子邮箱：' if zh else 'Support Email: '}<a href="mailto:{esc(brand['supportEmail'])}">{esc(brand['supportEmail'])}</a>{f' · 微信：<code>{esc(brand["wechatId"])}</code>' if zh and brand.get('wechatId') else ''} · GitHub: <a href="{esc(brand['buyerRadarRepoUrl'])}" target="_blank" rel="noopener">Alexanderhe1212/buyer-radar-releases</a></p>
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
        from lib.comparisons import comparison_pages, comparison_rows, summary_rows
        alt_pages_spec = comparison_pages(load_json("data/comparisons.json"), bname, pricing, articles, zh)
        alt_faqs = (
            [
                (
                    "如何判断本地优先 CRM 是否符合团队的数据处理要求？",
                    "先看资料保存的位置，再看每项操作会把哪些内容交给谁。BuyerNova 的本机 SQLite 保存客户记录，文件库存附件。检索、SMTP 探测、收发邮件、模型与提醒涉及外部服务。逐项核对处理依据、服务商和访问权。",
                ),
                (
                    "使用自己的检索、AI 和邮箱凭据时，要核查什么？",
                    "检索词、交给远程模型的内容和邮件由相应服务商处理。Windows 使用 DPAPI 保护邮箱凭据，下载版 5.1.0 的 Mac 组件在钥匙串失败时可能改用本机备用文件。先核对权限、备份目录和服务商费用，再连接真实账号。",
                ),
                (
                    "外贸团队何时应直接选择 Apollo.io、Hunter.io 或 Snov.io 而不是 BuyerNova？",
                    "按本周要完成的任务试用。已有公司名录就用 Apollo 核对岗位，有域名就用 Hunter 评估查邮与验证成本，需要多人管理邮件活动就先查 Snov.io 的收件人规则。若要按当地语言研究经销商并在自己的电脑上留档，可以试 BuyerNova。每种方式都要确认联系依据。",
                ),
                (
                    "核验标签与硬退信记录有什么关系？",
                    "两组的名单、时间和核验标签都不同。带标签组的记录比例较低，但无法归因于核验。比较工具时，请用同一批目标公司，先固定去重规则。",
                ),
            ]
            if zh
            else [
                (
                    "What should a team check before choosing a local-first CRM?",
                    "Start with storage locations and check where each action sends data. BuyerNova uses local SQLite records and a separate file store. Research, SMTP probes, mail, models and alerts can use external services. Review the purpose, providers and access controls for each.",
                ),
                (
                    "What should I check before connecting a search, AI or email account?",
                    "The provider processes search terms, content sent to remote models or mail. Windows uses DPAPI for mailbox credentials. The Mac component in the 5.1.0 download may use a fallback file if Keychain fails. Review access, backup destinations and provider costs before connecting a live account.",
                ),
                (
                    "When should an export team choose Apollo.io, Hunter.io, or Snov.io instead of BuyerNova?",
                    "Test Apollo for roles at named accounts, Hunter for domain and verification work, or Snov.io for campaigns where recipient counts matter. Try BuyerNova for local-language distributor research and keeping records on individual computers. Review the basis for contact in each case.",
                ),
                (
                    "What do the verification tags tell us about hard bounces?",
                    "The tagged group recorded a lower rate, but the contact lists and dates differed. This comparison cannot isolate the effect of verification. For a tool comparison, fix the sample and deduplication rules first.",
                ),
            ]
        )
        alt_faq_html = "".join(
            f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>'
            for q, a in alt_faqs
        )
        alternatives_body = f"""
    <!-- kb:BN-F-0001 BN-F-0209 BN-F-0217 BN-F-0229 BN-F-0237 BN-F-0238 BN-F-0239 BN-F-0240 BN-F-0241 BN-F-0242 BN-F-0243 BN-F-0244 BN-F-0245 -->
    <section class="hero" style="padding-bottom:24px">
      <div class="container">
        <div class="eyebrow">{"方案查阅于 2026-12-22 · Hugo He" if zh else "Plan terms checked 2026-12-22 · Hugo He"}</div>
        <h1>{'B2B 外贸获客与 CRM 竞品替代方案对比枢纽' if zh else 'B2B Prospecting &amp; Export CRM Alternatives Hub'}</h1>
        <p class="hero-sub">{'先决定团队如何分工。需要共享浏览器工作区时，先测试权限与移交。偏好在各自电脑上保存档案时，可试用 BuyerNova。备份目录可能同步，检索、邮件与远程 AI 会连接相应服务。两种方案均需单独核实联系依据。' if zh else 'Start with a handover test. For a shared browser workspace, check permissions and exports. For separate desktop records, try BuyerNova. Backup folders may sync. Search, email and remote AI contact their providers. Check permission to contact each prospect in either workflow.'}</p>
        <div class="hero-ctas">
          <a class="btn btn-primary" href="{pfx}/docs/buyernova-vs-apollo-hunter-snov-comparison">{'比较四种研究流程' if zh else 'Compare four research workflows'}</a>
          <a class="btn btn-secondary" href="{pfx}/docs/export-crm-3-year-tco-local-vs-cloud">{'估算三年总成本' if zh else 'Estimate three-year cost'}</a>
          <a class="btn btn-secondary" href="{pfx}/download">{'试用 BuyerNova' if zh else 'Try BuyerNova'}</a>
        </div>
      </div>
    </section>

    <section class="section bn-compare">
      <div class="container">
        <div class="section-head">
          <h2>{'9 种工具分别按什么收费？' if zh else 'How do nine prospecting tools charge?'}</h2>
          <p>{"确定任务后再选计费单位。点产品名看完整对比，点演算看假设场景。美元和人民币按原价列出，先统一币种再比较。" if zh else "Choose the task first. Open a product for the full comparison or an example for the math. Convert listed currencies before comparing plans."}</p>
        </div>
        <div class="table-scroll" role="region" aria-label="{'九种工具价格和限制' if zh else 'Pricing and limits for nine tools'}">
          <table role="table">
            <thead role="rowgroup">
              <tr role="row">
                <th role="columnheader" scope="col">{'工具' if zh else 'Product'}</th>
                <th role="columnheader" scope="col">{'计费单位' if zh else 'Billing unit'}</th>
                <th role="columnheader" scope="col">{'方案示例' if zh else 'Plan examples'}</th>
                <th role="columnheader" scope="col">{'还要核对' if zh else 'What to check'}</th>
              </tr>
            </thead>
            <tbody role="rowgroup">
              {summary_rows(alt_pages_spec, zh)}
            </tbody>
          </table>
        </div>
        <p style="margin:10px 0 0;font-size:12.5px;color:var(--muted)">{'按产品名排序。BuyerNova 团队根据各厂商公开方案整理。价格、功能与额度以相应地区及合同为准。' if zh else 'Listed alphabetically by the BuyerNova team using public vendor terms. Confirm local pricing, features and quotas in your contract.'}</p>

      </div>
    </section>

    <section class="section bn-compare" style="padding-top:0" id="decision-matrix-30s">
      <div class="container">
        <div class="card" style="border:1.5px solid rgba(10,123,104,0.34);background:rgba(16,185,129,0.04);padding:20px;margin-bottom:28px">
          <span class="card-badge">{"BuyerNova 费用" if zh else "BuyerNova costs"}</span>
          <h2 style="margin:0 0 8px;font-size:21px">{'一台电脑和五台电脑分别要多少预算？' if zh else 'What should you budget for one device or five?'}</h2>
          <p style="margin:0 0 14px;font-size:13.5px;color:var(--muted)">{'先估每月检索、模型和邮箱费用，再加设备授权。向云端服务商询价时，列出人数、用量、导出次数和账期。' if zh else 'Add monthly search, model and mailbox costs to the annual device license. Give cloud vendors user counts, usage, exports and billing terms for a quote.'}</p>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:12px">
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">01 · {'单台电脑' if zh else 'One computer'}</div>
              <div style="font-size:22px;font-weight:800;line-height:1.2;margin-bottom:6px"><a style="color:inherit;text-decoration:underline;text-underline-offset:4px" href="{pfx}/pricing">{'专业年卡 Pro 每年 ¥1,280' if zh else 'Pro annual · $199'}</a></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'专业版一台设备，每年含两次免费换绑。邮箱、搜索与模型服务成本另算。' if zh else 'Pro covers one computer and two transfers each year. Add the cost of email, search and models.'}</p>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">02 · {'最多五台电脑' if zh else 'Up to five computers'}</div>
              <div style="font-size:22px;font-weight:800;line-height:1.2;margin-bottom:6px"><a style="color:inherit;text-decoration:underline;text-underline-offset:4px" href="{pfx}/pricing">{'Team 年卡' if zh else 'Team annual'} · {'¥2,980' if zh else '$499'}</a></div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'一份 Team 年费覆盖最多五台电脑，五次免费换绑由同一订单共用。按实际启用的电脑数计算平均成本。' if zh else 'Team covers up to five computers. Five transfers per year are shared across the order. Divide by the number of computers in use for your effective rate.'}</p>
            </div>
            <div style="padding:14px;border:1px solid var(--border);border-radius:12px;background:var(--surface);min-width:0">
              <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px">03 · {'数据位置' if zh else 'Data locations'}</div>
              <div style="font-size:22px;font-weight:800;line-height:1.2;margin-bottom:6px">{'本机档案与备份' if zh else 'Records and backups'}</div>
              <p style="margin:0;font-size:13px;color:var(--muted)">{'5.1.0 的 SQLite 档案在本机，Mac 备份可能进入 iCloud Drive。钥匙串异常时，邮箱凭据可能写入备用文件。' if zh else 'In 5.1.0 SQLite records stay local. Mac backups may go to iCloud Drive. Mailbox credentials can end up in a fallback file after a Keychain failure.'}</p>
            </div>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:14px">
            <a class="btn btn-primary btn-sm" href="{pfx}/download">{'下载与安装' if zh else 'Download and install'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/pricing">{'查看 Pro 和 Team' if zh else 'Review Pro and Team'}</a>
          </div>
        </div>

        <div class="section-head">
          <h2>{'按现有资料选择试用流程' if zh else 'Choose a pilot based on the data you already have'}</h2>
          <p>{'各选一批已核查的公司，把验证、找到对口岗位和真实询价分开计数。' if zh else 'Use a set of verified companies. Count address checks, relevant roles and actual inquiries separately.'}</p>
        </div>
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">Apollo.io</span>
            <h3>{'已有目标公司，需要按职位筛选' if zh else 'You have named accounts and need roles'}</h3>
            <p>{'用当地分公司和总部各试一次。看联系人是否仍在任、购买决策在哪一边，以及每个动作消耗多少团队积分。' if zh else 'Compare a branch with its head office. Confirm who works there, where decisions sit and which actions use team credits.'}</p>
            <p style="margin:12px 0 0"><a href="{pfx}/alternatives/apollo" style="font-weight:600">{'查看 Apollo.io vs BuyerNova 详细对比 →' if zh else 'Read Apollo.io vs BuyerNova Comparison →'}</a></p>
          </div>
          <div class="card">
            <span class="card-badge">Hunter.io</span>
            <h3>{'手里已有展会或协会域名清单' if zh else 'You have domains from a trade fair or association'}</h3>
            <p>{'分别统计找到邮箱、通过核验和确认采购身份的公司数。将通用地址与采购岗位分开。' if zh else 'Count companies with a found address, a verified address and a confirmed buying role separately. Mark general inboxes as such.'}</p>
            <p style="margin:12px 0 0"><a href="{pfx}/alternatives/hunter" style="font-weight:600">{'查看 Hunter.io vs BuyerNova 详细对比 →' if zh else 'Read Hunter.io vs BuyerNova Comparison →'}</a></p>
          </div>
          <div class="card">
            <span class="card-badge">Snov.io</span>
            <h3>{'需要按收件人估算邮件活动额度' if zh else 'You need a recipient budget for campaigns'}</h3>
            <p>{'用测试数据计算新收件人和既有收件人的差异。跨账期时重新核对规则，同时检查团队成员能否看到停发原因。' if zh else 'Use sample data to compare new and existing recipients. Check resets at renewal and make sure team members can see suppression reasons.'}</p>
            <p style="margin:12px 0 0"><a href="{pfx}/alternatives/snov" style="font-weight:600">{'查看 Snov.io vs BuyerNova 详细对比 →' if zh else 'Read Snov.io vs BuyerNova Comparison →'}</a></p>
          </div>
          <div class="card">
            <span class="card-badge">Cognism</span>
            <h3>{'评估欧美企业级 SDR 年约与外贸工厂本地 CRM' if zh else 'Evaluating enterprise UK/EU SDR contracts vs export CRM'}</h3>
            <p>{'对比大中型 SDR 电销团队使用的企业级情报合同，与 1-15 人外贸工厂所需的 24 语种官网研究及本机 SQLite 档案架构。' if zh else 'Compare enterprise UK/EU SDR calling contracts against 24-language importer website discovery and local SQLite custody for export factories.'}</p>
            <p style="margin:12px 0 0"><a href="{pfx}/alternatives/cognism" style="font-weight:600">{'查看 Cognism vs BuyerNova 详细对比 →' if zh else 'Read Cognism vs BuyerNova Comparison →'}</a></p>
          </div>
        </div>

        <section id="faq" style="margin-top:32px">
          <div class="section-head" style="margin-bottom:20px">
            <div class="eyebrow">❓ {'常见问题' if zh else 'FAQ'}</div>
            <h2>{'工具、数据与联络权限' if zh else 'Tools, data and permission to contact'}</h2>
          </div>
          {alt_faq_html}
          <p style="margin:1rem 0"><a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026#study-1">{"复核硬退信分母与原始分组" if zh else "Review hard-bounce counts and group definitions"} →</a></p>
        </section>

        <div class="card" style="margin-top:28px">
          <span class="card-badge">{'📚 深度对比文档索引' if zh else '📚 IN-DEPTH COMPARISON PLAYBOOKS'}</span>
          <h2 style="margin:8px 0 12px;font-size:22px">{'全部已发布的竞品替代与成本测算指南' if zh else 'All Published Alternative &amp; TCO Comparison Guides'}</h2>
          <ul class="check-list" style="margin:0 0 16px">
            <li><a href="{pfx}/docs/buyernova-vs-apollo-hunter-snov-comparison">{'BuyerNova vs Apollo、Hunter 与 Snov.io：外贸工厂如何选型' if zh else 'BuyerNova vs Apollo, Hunter and Snov.io: Which One Fits an Export Factory?'}</a></li>
            <li><a href="{pfx}/docs/best-apollo-io-alternatives-for-export-factories-local-crm">{'2026 外贸工厂 Apollo.io 替代方案（本地 CRM 与多语种开发）' if zh else 'Best Apollo.io Alternatives for Export Factories &amp; Local CRM'}</a></li>
            <li><a href="{pfx}/docs/hunter-io-vs-snov-io-vs-buyernova-b2b-buyer-research-comparison">{'Hunter.io vs Snov.io vs BuyerNova：B2B 买家研究与核验对比' if zh else 'Hunter.io vs Snov.io vs BuyerNova: B2B Buyer Research Comparison'}</a></li>
            <li><a href="{pfx}/docs/best-lusha-alternatives-for-small-export-sales-teams-2026">{'2026 小型外贸团队 Lusha 替代方案对比' if zh else 'Best Lusha Alternatives for Small Export Sales Teams (2026)'}</a></li>
            <li><a href="{pfx}/docs/apollo-vs-zoominfo-vs-buyernova-for-small-export-teams-2026">{'Apollo vs ZoomInfo vs BuyerNova：小团队外贸获客预算对比' if zh else 'Apollo vs ZoomInfo vs BuyerNova for Small Export Teams (2026)'}</a></li>
            <li><a href="{pfx}/docs/best-7-local-first-b2b-crm-tools-for-export-sales-teams-2026">{'外贸团队使用本机 CRM 的选型清单' if zh else 'A local CRM checklist for export teams'}</a></li>
            <li><a href="{pfx}/docs/export-crm-3-year-tco-local-vs-cloud">{'如何比较本机和云端 CRM 的三年总支出' if zh else 'Compare desktop and cloud CRM costs over three years'}</a></li>
            <li><a href="{pfx}/docs/migrate-cloud-crm-csv-to-local-first-sqlite-export-crm-guide">{'云端 CRM 客户 CSV 导出与迁移至本地 SQLite 实操指南' if zh else 'Export and migrate cloud CRM CSV tables to local SQLite'}</a></li>
            <li><a href="{pfx}/docs/local-desktop-outreach-vs-cloud-email-blasters">{'自有企业邮与云端外联的记录与核验方法' if zh else 'Checking results for corporate email and cloud outreach'}</a></li>
          </ul>
          <p style="margin:0 0 8px;line-height:1.7;font-size:14px"><strong>{'相关资料' if zh else 'Further reading'}</strong> <a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'退信和回复样本说明' if zh else 'Bounce and reply sample'}</a> · <a href="{pfx}/security">{'本机数据和备份' if zh else 'Records and backups'}</a> · <a href="{pfx}/solutions">{'采购渠道核查表' if zh else 'Buyer research checklists'}</a></p>
          <p style="margin:12px 0 0;font-size:12.5px;color:var(--muted)">{'作者与维护：Hugo He · 更新日期：' + LASTMOD_TOKEN if zh else 'Author: Hugo He · Updated ' + LASTMOD_TOKEN}</p>
        </div>
      </div>
    </section>"""

        alternatives_url = f"{site_url}{pfx}/alternatives"
        alternatives_article_schema = {
            "@type": "Article",
            "headline": "B2B 外贸获客与 CRM 竞品替代方案对比枢纽" if zh else "B2B Prospecting & Export CRM Alternatives Hub",
            "description": (
                "按计费单位、联系人额度和设备授权比较 BuyerNova 与 Apollo、Hunter、Snov.io 等八款工具。结合实际外贸任务试算预算，核对厂商价格和迁移风险。"
                if zh
                else "Compare BuyerNova with eight tools including Apollo, Hunter and Snov.io. Review billing units, quotas, device costs, examples and migration checks."
            ),
            "author": {"@type": "Person", "name": "Hugo He", "url": f"{site_url}{pfx}/about"},
            "publisher": {"@id": f"{site_url}/#organization"},
            "datePublished": "2026-12-13T00:00:00Z",
            "dateModified": f"{LASTMOD_TOKEN}T00:00:00Z",
            "image": f"{site_url}{share_image}",
            "mainEntityOfPage": alternatives_url,
        }
        alternatives_schema = {
            "@type": "CollectionPage",
            "name": "B2B 外贸获客与 CRM 竞品替代方案对比枢纽" if zh else "B2B Prospecting & Export CRM Alternatives Hub",
            "url": alternatives_url,
            "about": {"@id": f"{site_url}/#organization"},
        }
        alternatives_breadcrumb = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                {"@type": "ListItem", "position": 2, "name": "竞品对比枢纽" if zh else "Alternatives", "item": alternatives_url},
            ],
        }
        alternatives_faq_schema = {
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": a},
                }
                for q, a in alt_faqs
            ],
        }
        write_page(
            "/alternatives",
            zh,
            f"{'B2B 外贸获客与 CRM 竞品替代方案对比枢纽' if zh else 'B2B Prospecting & Export CRM Alternatives'} | {bname}",
            (
                "按计费单位、联系人额度和设备授权比较 BuyerNova 与 Apollo、Hunter、Snov.io 等八款工具。结合实际外贸任务试算预算，核对厂商价格和迁移风险。"
                if zh
                else "Compare BuyerNova with eight tools including Apollo, Hunter and Snov.io. Review billing units, quotas, device costs, examples and migration checks."
            ),
            alternatives_body,
            [alternatives_article_schema, alternatives_schema, alternatives_breadcrumb, alternatives_faq_schema],
            active_nav="alternatives",
        )

        # Separate each vendor’s observed terms from the hypothetical worked example.

        for ap in alt_pages_spec:
            ap_vdate = "2026-12-22"
            ap_url = f"{site_url}{pfx}{ap['slug']}"
            ap_faqs = ap["faqs"]
            ap_faq_html = "".join(
                f"""
            <details class="faq-item" {'open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <p>{ans}</p>
            </details>"""
                for i, (q, ans) in enumerate(ap_faqs)
            )
            ap_pricing_rows = comparison_rows(ap, "pricing_rows")
            ap_decision_rows = comparison_rows(ap, "decision_rows")
            ap_related_links = " · ".join(
                f'<a href="{href}">{label}</a>'
                for href, label in ap["related"]
            )
            ap_body = f"""
    <!-- kb:BN-F-0001 BN-F-0209 BN-F-0211 BN-F-0217 BN-F-0229 BN-F-0237 {ap["fact"]} -->
    <section class="section bn-compare">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/alternatives">{'产品对比' if zh else 'Alternatives'}</a> / {ap['crumb_zh'] if zh else ap['crumb_en']}</p>
        <div class="section-head" style="text-align:left;max-width:880px;margin:0 0 24px">
          <div class="eyebrow">{"BuyerNova 编辑 · 方案查阅于 " + ap_vdate if zh else "BuyerNova editorial team · Plans reviewed " + ap_vdate}</div>
          <h1 style="font-size:clamp(30px,4.4vw,46px);line-height:1.14;margin:0 0 14px">{ap['h1_zh'] if zh else ap['h1_en']}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px;line-height:1.68">{ap['quick']}</p>
          <p style="margin:12px 0 0;font-size:13px;color:var(--muted)"><a href="{pfx}/about">Hugo He</a> · <a href="#how-we-compared">{"比较方法与来源" if zh else "Method and sources"}</a> · <a href="#migration-workflow">{"切换清单" if zh else "Migration checklist"}</a></p>
        </div>

        <div class="hero-ctas" style="justify-content:flex-start;margin-bottom:28px">
          <a class="btn btn-primary" href="{pfx}/download">{'试用 BuyerNova' if zh else 'Try BuyerNova'}</a>
          <a class="btn btn-secondary" href="{pfx}/pricing">{'查看设备年费' if zh else 'Check license fees'}</a>
          <a class="btn btn-secondary" href="{pfx}/alternatives">{'比较其他产品' if zh else 'Compare more products'}</a>
        </div>

        <div class="card" style="margin-bottom:28px">
          <span class="card-badge">{"费用与限额" if zh else "Costs and limits"}</span>
          <h2 style="margin:10px 0;font-size:24px">{ap["comp_name"]} {"和 BuyerNova 分别怎么计费？" if zh else "vs BuyerNova pricing"}</h2>
          <p style="margin:0 0 14px;color:var(--muted);font-size:14.5px">{ap['pricing_intro']}</p>
            <p id="cost-sources" style="text-align:left;font-size:14px;line-height:1.65;margin:0 0 1rem;overflow-wrap:anywhere">{"核对计费依据" if zh else "Check the terms"}　{ap["sources_html"]} · <a href="{pfx}/pricing">{"BuyerNova 授权" if zh else "BuyerNova licences"}</a></p>
          <div class="table-scroll" role="region" aria-label="{'方案费用和限制' if zh else 'Pricing and limits'}">
            <table role="table" aria-describedby="cost-sources" aria-label="{'费用与限额' if zh else 'Costs and limits'}">
              <thead role="rowgroup">
                <tr role="row">
                  <th role="columnheader" scope="col">{'对比维度' if zh else 'Dimension'}</th>
                  <th role="columnheader" scope="col">{ap['comp_name']}</th>
                  <th role="columnheader" scope="col">BuyerNova</th>
                </tr>
              </thead>
              <tbody role="rowgroup">{ap_pricing_rows}</tbody>
            </table>
          </div>
          <figure id="worked-example" class="compare-example" style="margin:20px 0 0;padding:18px;border:1px solid var(--border);border-radius:12px">
            <figcaption><h3 style="margin:0;font-size:1.05rem">{"算例" if zh else "Worked example"} · {ap["sample"]}</h3></figcaption>
            <p style="font-size:14px;color:var(--muted)">{'这里的账户数、用量和结果是假设值。计费规则请核对上方厂商链接。' if zh else 'The sample size, usage and outcomes are hypothetical. Check billing rules in the vendor links above.'}</p>
            <p>{ap["example"]}</p>
            <p><strong>{ap["figure"]}</strong></p>
          </figure>
        </div>

        <div class="card" style="margin-bottom:28px">
          <span class="card-badge">{'试用时要看什么' if zh else 'Pilot checks'}</span>
          <h2 style="margin:10px 0 12px;font-size:24px">{"用同一个采购任务做对照" if zh else "Test both tools on the same buying task"}</h2>
          <div class="table-scroll" role="region" aria-label="{'选型试用' if zh else 'Pilot comparison'}">
            <table role="table" aria-label="{'试用记录' if zh else 'Pilot log'}">
              <thead role="rowgroup">
                <tr role="row">
                  <th role="columnheader" scope="col">{'业务场景' if zh else 'Decision Factor'}</th>
                  <th role="columnheader" scope="col">{ap["comp_name"]}</th>
                  <th role="columnheader" scope="col">BuyerNova</th>
                </tr>
              </thead>
              <tbody role="rowgroup">{ap_decision_rows}</tbody>
            </table>
          </div>
          <p style="margin:16px 0 0;font-size:14.5px;color:var(--muted);line-height:1.68">{ap['eu_note']}</p>
        </div>

        {(
            f'''<div id="migration-workflow" class="card" style="margin-bottom:28px">
          <span class="card-badge">{'小范围试用' if zh else 'Small pilot'}</span>
          <h2 style="margin:10px 0 10px;font-size:23px">{ap['migration_title']}</h2>
          <ol style="margin:0;padding-left:20px;display:grid;gap:10px;font-size:14.5px;line-height:1.65;color:var(--ink-2)">'''
            + "".join(
                f"<li><strong>{title}</strong> · {desc}</li>"
                for title, desc in ap["migration_steps"]
            )
            + f'''</ol>
          <h3 style="margin:18px 0 8px;font-size:16.5px">{'切换前核对清单' if zh else 'Pre-Migration Verification Checklist'}</h3>
          <ul class="check-list" style="margin:0;font-size:14.5px;line-height:1.65">'''
            + "".join(
                f"<li>{item}</li>"
                for item in ap["migration_checks"]
            )
            + "</ul></div>"
        ) if ap.get("migration_steps") else ""}

        <div id="how-we-compared" class="card" style="margin-bottom:28px;border-left:4px solid var(--accent)">
          <span class="card-badge">{'方法与来源' if zh else 'Method and sources'}</span>
          <h2 style="margin:10px 0 10px;font-size:21px">{'我们如何核验 ' + ap['comp_name'] + ' 与 BuyerNova 的差异' if zh else 'How We Compared ' + ap['comp_name'] + ' and BuyerNova'}</h2>
          <ul style="margin:0;padding-left:20px;color:var(--muted);font-size:14.5px;line-height:1.72">
            <li>{'本页由 BuyerNova 团队撰写。链接直达厂商，不含营销返佣参数。我们比较公开方案，未对两款产品进行独立性能测试。' if zh else 'The BuyerNova team prepared this comparison from published plan terms. Links go directly to the vendors without affiliate codes. We did not run an independent benchmark.'}</li>
            <li>{ap["sources_html"]} · <a href="{pfx}/pricing">{"BuyerNova 价格" if zh else "BuyerNova pricing"}</a> · <a href="{pfx}/security">{"数据去向" if zh else "Data handling"}</a></li>
            <li>{"金额和配额会随地区、版本、账期及附加服务改变。签约前按团队人数重新取得书面报价。" if zh else "Prices and quotas can vary by region, edition, term and add-ons. Ask for a written quote with the actual team size before signing."}</li>
          </ul>
        </div>

        <div style="margin-top:34px;max-width:880px">
          <h2 style="margin:0 0 16px;font-size:24px">{'常见问题（FAQ）' if zh else 'Frequently Asked Questions'}</h2>
          <div class="faq-list">{ap_faq_html}</div>
        </div>

        <div class="card" style="margin-top:28px">
          <p style="margin:0;font-size:14px;color:var(--muted)">{'相关阅读 · ' if zh else 'Related reading · '}{ap_related_links}</p>
        </div>
      </div>
    </section>"""

            ap_schemas = [
                {
                    "@type": "Article",
                    "headline": h.unescape(ap["h1_zh"] if zh else ap["h1_en"]),
                    "description": ap["desc"],
                    "author": {"@type": "Person", "name": "Hugo He", "url": f"{site_url}{pfx}/about"},
                    "publisher": {"@id": f"{site_url}/#organization"},
                    "datePublished": f"{ap['published']}T00:00:00Z",
                    "dateModified": f"{LASTMOD_TOKEN}T00:00:00Z",
                    "image": f"{site_url}{share_image}",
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
                ap["desc"],
                ap_body,
                ap_schemas,
                active_nav="alternatives",
            )

        from lib.cognism_alternative_page import build_cognism_alternative_page
        cog_title, cog_desc, cog_body, cog_schemas = build_cognism_alternative_page(
            zh, site_url, share_image, LASTMOD_TOKEN, bname
        )
        write_page(
            "/alternatives/cognism",
            zh,
            cog_title,
            cog_desc,
            cog_body,
            cog_schemas,
            active_nav="alternatives",
        )

        # 3A-5. Research cases, source directories and blank handoff files
        for route, title, desc, body, graph in research_routes.pages(
            markets, articles, zh, site_url, DIST, asset_v, LASTMOD_TOKEN
        ):
            write_page(route, zh, title, desc, body, graph, active_nav="solutions")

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
                        "SPF 的 DNS 查询项限制" if zh else "SPF and terms that require DNS",
                        (
                            "SPF 通过 DNS TXT 记录说明哪些主机获准为邮件信封域发信。<a href=\"https://www.rfc-editor.org/rfc/rfc7208#section-4.6.4\">RFC 7208 §4.6.4</a> 将一次评估路径上会触发 DNS 查询的机制与修饰符限制为 10 项。嵌套项也计入，超过限制返回 PermError。"
                            if zh
                            else "SPF publishes sender authorization in a DNS TXT record. <a href=\"https://www.rfc-editor.org/rfc/rfc7208#section-4.6.4\">RFC 7208 §4.6.4</a> limits evaluation to 10 DNS-causing terms along the path, including terms reached through nested records. Exceeding the limit yields PermError. A term can trigger multiple queries."
                        ),
                        "SPF authorizes hosts for an envelope domain. Count DNS-causing terms reached during evaluation, including nested terms.",
                    ),
                    (
                        "dkim",
                        "D",
                        "DKIM 域名密钥识别邮件 (RFC 6376)" if zh else "DKIM (DomainKeys Identified Mail, RFC 6376)",
                        (
                            "<a href=\"https://www.rfc-editor.org/rfc/rfc6376\">RFC 6376</a> 定义了 DKIM。发件系统对选定的邮件头和正文内容签名。收件系统用签名域与选择器查找公钥并验签。仅查到公钥无法确定某封邮件是否通过。<!-- kb:BN-F-0047 -->"
                            if zh
                            else "A DKIM signature covers selected headers and body content. The receiver looks up the public key using the signing domain and selector. Finding a key alone cannot verify a message. See <a href=\"https://www.rfc-editor.org/rfc/rfc6376\">RFC 6376</a>.<!-- kb:BN-F-0047 -->"
                        ),
                        "A signature that lets a receiver check signed content using a domain and a selector.",
                    ),
                    (
                        "dmarc",
                        "D",
                        "DMARC 策略与对齐报告 (RFC 9989)" if zh else "DMARC (RFC 9989)",
                        (
                            "DMARC（<a href=\"https://www.rfc-editor.org/rfc/rfc9989.html\" target=\"_blank\" rel=\"noopener\">RFC 9989</a>）核对可见发件域和通过认证的域是否对齐。SPF 或 DKIM 中至少一项通过并对齐即可。可用 <code>p=none</code> 观察，核对真实邮件后再考虑请求隔离或拒收。配置 <code>rua</code> 可请求汇总报告，收件方是否提供需另核实。"
                            if zh
                            else "DMARC (<a href=\"https://www.rfc-editor.org/rfc/rfc9989.html\" target=\"_blank\" rel=\"noopener\">RFC 9989</a>) checks alignment with the visible From domain. One aligned pass from SPF or DKIM suffices. Monitor with <code>p=none</code> and review legitimate mail before requesting quarantine or rejection. A <code>rua</code> address requests aggregate reports from participating receivers."
                        ),
                        "DMARC checks for a passing SPF or DKIM identifier aligned with the visible From domain.",
                    ),
                    (
                        "mx-record",
                        "M",
                        "MX 邮件交换记录 (RFC 5321)" if zh else "MX Record (Mail Exchanger, RFC 5321)",
                        (
                            "MX 记录指定一个域接收邮件的服务器及优先级。没有 MX 时，<a href=\"https://www.rfc-editor.org/rfc/rfc5321#section-5.1\">RFC 5321 §5.1</a> 还规定了隐式 MX 的处理方式。服务器是否存在与某个收件地址能否使用需要分别核对。<!-- kb:BN-F-0070 -->"
                            if zh
                            else "MX records name mail exchangers and their priorities. <a href=\"https://www.rfc-editor.org/rfc/rfc5321#section-5.1\">RFC 5321 §5.1</a> also describes an implicit exchange when MX records are absent. Check an individual recipient separately.<!-- kb:BN-F-0070 -->"
                        ),
                        "Mail exchange records describe receiving servers and priorities for a domain.",
                    ),
                    (
                        "null-mx",
                        "N",
                        "Null MX 空邮件交换记录 (RFC 7505)" if zh else "Null MX Record (0 ., RFC 7505)",
                        (
                            "按 <a href=\"https://www.rfc-editor.org/rfc/rfc7505\">RFC 7505</a>，域名用唯一一条 <code>0 .</code> 的 MX 记录声明不收信。看到这种记录应停止尝试，另查企业公开的采购入口。"
                            if zh
                            else "A single MX entry of <code>0 .</code> declares that the domain does not accept email under <a href=\"https://www.rfc-editor.org/rfc/rfc7505\">RFC 7505</a>. Stop and look for an official supplier route."
                        ),
                        "An explicit declaration that the domain accepts no email.",
                    ),
                    (
                        "bimi",
                        "B",
                        "BIMI 品牌徽标邮件认证" if zh else "BIMI (Brand Indicators for Message Identification)",
                        (
                            "BIMI 让发件域通过 DNS 发布品牌标志。显示与否取决于收件服务、邮件客户端和认证要求。<a href=\"https://bimigroup.org/faqs-for-senders-esps/\">BIMI 工作组</a> 说明该标志不改变投递结果。"
                            if zh
                            else "BIMI lets a domain publish a logo in DNS. <a href=\"https://bimigroup.org/where-is-my-bimi-logo-displayed/\">Logo display</a> depends on provider and client support. The <a href=\"https://bimigroup.org/faqs-for-senders-esps/\">BIMI Group</a> distinguishes display from email delivery."
                        ),
                        "A logo publication mechanism for eligible authenticated mail. Display depends on the receiving service.",
                    ),
                    (
                        "ptr-rdns",
                        "P",
                        "PTR / 反向 DNS 解析 (rDNS)" if zh else "PTR Record / Reverse DNS (rDNS)",
                        (
                            "PTR 用于根据 IP 地址反查主机名。按 <a href=\"https://support.google.com/a/answer/81126?hl=en\">Gmail 发件人指南</a>，核对发件 IP 的反向记录，并确认主机名正向解析回同一地址。使用托管邮箱时向服务商核实。"
                            if zh
                            else "A PTR record maps an IP address back to a hostname. The <a href=\"https://support.google.com/a/answer/81126?hl=en\">Gmail sender guidelines</a> call for matching forward and reverse DNS. Ask your provider to confirm the settings on a managed service."
                        ),
                        "Reverse DNS lookup from a sending IP address to a hostname.",
                    ),
                    (
                        "dns-over-https",
                        "D",
                        "DNS-over-HTTPS (DoH, RFC 8484)" if zh else "DNS-over-HTTPS (DoH, RFC 8484)",
                        (
                            "<a href=\"https://www.rfc-editor.org/rfc/rfc8484\">RFC 8484</a> 定义通过 HTTPS 传送 DNS 查询。加密保护传输过程，解析服务仍能处理查询名。在线体检会发出网络请求。请使用获准查询的公开域名。"
                            if zh
                            else "<a href=\"https://www.rfc-editor.org/rfc/rfc8484\">RFC 8484</a> defines DNS queries over HTTPS. Encryption protects the connection. The resolver still processes the queried name. The live checker makes network requests, so enter only authorized public domains."
                        ),
                        "DNS queries carried over HTTPS. A resolver still receives the query name.",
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
                            "先看退信里的收件地址、动作和增强状态码。<a href=\"https://www.iana.org/assignments/smtp-enhanced-status-codes/smtp-enhanced-status-codes.xhtml\">IANA 状态码表</a> 区分地址、路由和策略错误。永久失败应停止原样重试，不能仅凭一个策略错误判定整个公司已失效。<!-- kb:BN-F-0049 -->"
                            if zh
                            else "Check the recipient, action and enhanced status code. The <a href=\"https://www.iana.org/assignments/smtp-enhanced-status-codes/smtp-enhanced-status-codes.xhtml\">IANA registry</a> distinguishes addressing, routing and policy errors. Stop repeating a permanent failure unchanged. A policy rejection alone does not invalidate an entire company.<!-- kb:BN-F-0049 -->"
                        ),
                        "A permanent delivery failure for the attempted message. Read the diagnostic before deciding whether the recipient address is invalid.",
                    ),
                    (
                        "soft-bounce",
                        "S",
                        "软退信 (Soft Bounce / 4.x.x DSN)" if zh else "Soft Bounce (4.x.x DSN)",
                        (
                            "软退信表示临时投递问题。先核对 <a href=\"https://www.rfc-editor.org/rfc/rfc3464\">RFC 3464</a> 中的动作和状态字段。下载版按同一地址的累计软退信记录计数，达到三条时将其列入抑制名单。先核实原始回执，避免重复发送。<!-- kb:BN-F-0050 -->"
                            if zh
                            else "A soft bounce indicates a temporary issue. Check action and status under <a href=\"https://www.rfc-editor.org/rfc/rfc3464\">RFC 3464</a>. The desktop release counts soft-bounce entries for the address and suppresses it after three records. Verify the original notice before considering further action.<!-- kb:BN-F-0050 -->"
                        ),
                        "A temporary delivery problem. The local log counts recorded notices for each address.",
                    ),
                    (
                        "catch-all-domain",
                        "C",
                        "全收域 / Catch-All 邮箱服务器" if zh else "Catch-All Domain (Accept-All Server)",
                        (
                            "全收域可能对多个不同的收件地址都返回接受。即使 <a href=\"https://www.rfc-editor.org/rfc/rfc5321\">RFC 5321</a> 的 RCPT 阶段收到肯定答复，也无法证实具体邮箱存在、联系人任职或最终投递。把此类地址列为待核。<!-- kb:BN-F-0070 -->"
                            if zh
                            else "A catch-all domain may accept many recipient names. A positive response at the RCPT stage of <a href=\"https://www.rfc-editor.org/rfc/rfc5321\">RFC 5321</a> does not establish mailbox ownership, employment or final delivery. Keep the address unconfirmed.<!-- kb:BN-F-0070 -->"
                        ),
                        "A receiving configuration that can accept many names without confirming individual mailbox access.",
                    ),
                    (
                        "smtp-rcpt-verification",
                        "S",
                        "SMTP RCPT TO 本地发前校验" if zh else "SMTP RCPT TO Pre-Send Verification",
                        (
                            "SMTP 的 RCPT 命令向远端邮件服务器提供收件地址。即使不发送正文，服务器仍能看到地址。访问限制、全收策略和临时拒收都可能影响结果。见 <a href=\"https://www.rfc-editor.org/rfc/rfc5321\">RFC 5321</a>。<!-- kb:BN-F-0072 -->"
                            if zh
                            else "The SMTP RCPT command gives a remote mail server the recipient address, even if no body follows. Access policies, catch-all settings and temporary failures can affect the response. See <a href=\"https://www.rfc-editor.org/rfc/rfc5321\">RFC 5321</a>.<!-- kb:BN-F-0072 -->"
                        ),
                        "A remote SMTP recipient check. The server sees the submitted address and the result can be inconclusive.",
                    ),
                    (
                        "domain-ramp-up",
                        "D",
                        "发件域名阶梯升温 (Domain Ramp-Up)" if zh else "Domain Ramp-Up (Conservative Warm-Up Pacing)",
                        (
                            "每日上限按周调整。以下载版默认值为例，每天从 30 封开始，每周将日上限增加 10 封，最高 150 封。<a href=\"/assets/desktop-defaults-5.1.0.txt\">[1] 下载版起始配置</a><a href=\"/zh/tools/ramp-up-calculator\">复核排期</a>时还要核对实际暂停和更低限额。<!-- kb:BN-F-0030 -->"
                            if zh
                            else "The default daily cap starts at 30, rises by 10 each week and stops at 150. <a href=\"/assets/desktop-defaults-5.1.0.txt\">[1] See profile A</a> <a href=\"/tools/ramp-up-calculator\">Check a schedule</a> against actual pauses and any lower limits. This setting cannot predict inbox placement.<!-- kb:BN-F-0030 -->"
                        ),
                        "A configurable weekly change to a daily sending cap. Check for lower limits and pauses before use.",
                    ),
                    (
                        "hard-bounce-auto-pause",
                        "H",
                        "按邮箱控制硬退信" if zh else "Mailbox hard-bounce limits",
                        (
                            "每个邮箱单独计算。最近 7 天内、本次基线后的有效首封满 20 封时，按保留一位小数的硬退信率判断。<a href=\"/assets/desktop-defaults-5.1.0.txt\">[1] 查看 B 节边界算例</a>。默认超过 3% 进入恢复模式，超过 6% 暂停。新样本不足时，近 7 天历史样本满 20 封且超过 3% 也可触发恢复 [1]。实际阈值可配置。<!-- kb:BN-F-0048 BN-F-0213 -->"
                            if zh
                            else "Check each mailbox separately. With at least 20 eligible first contacts in seven days since the baseline, the rate is rounded to one decimal. <a href=\"/assets/desktop-defaults-5.1.0.txt\">[1] See boundary cases in section B</a>. Defaults are recovery above 3% and pause above 6%. With fewer new contacts, a seven-day history of at least 20 above 3% can still trigger recovery [1]. Thresholds can change.<!-- kb:BN-F-0048 BN-F-0213 -->"
                        ),
                        "Mailbox-specific sending limits based on the sample of first contacts and the proportion that hard-bounced.",
                    ),
                    (
                        "suppression-list",
                        "S",
                        "本地抑制列表 (Suppression List)" if zh else "Suppression List",
                        (
                            "抑制名单记录不再联系的地址或域名，包括退订、退信处理和人工排除。迁移或切换工作区时，先用测试数据确认这些记录仍然生效。<!-- kb:BN-F-0051 -->"
                            if zh
                            else "A suppression list stores addresses or domains to exclude because of opt-outs, bounce handling or manual decisions. When changing workspaces, verify exclusions with a test record before proceeding.<!-- kb:BN-F-0051 -->"
                        ),
                        "Addresses and domains excluded from further outreach. Verify exclusions after migration.",
                    ),
                    (
                        "list-unsubscribe",
                        "L",
                        "List-Unsubscribe 退订邮件头 (RFC 2369 / 8058)" if zh else "List-Unsubscribe Header (RFC 2369 / 8058)",
                        (
                            "<a href=\"https://www.rfc-editor.org/rfc/rfc2369\">RFC 2369</a> 定义邮件列表的退订地址。<a href=\"https://www.rfc-editor.org/rfc/rfc8058\">RFC 8058</a> 的一键退订还需要 HTTPS 地址、指定的 POST 头和有效的 DKIM 签名覆盖相关头字段。仅提供 mailto 链接不满足一键退订。请核对实际收到的原始邮件。<!-- kb:BN-F-0052 --><!-- kb:BN-F-0064 -->"
                            if zh
                            else "<a href=\"https://www.rfc-editor.org/rfc/rfc2369\">RFC 2369</a> describes list unsubscribe addresses. <a href=\"https://www.rfc-editor.org/rfc/rfc8058\">RFC 8058</a> one-click unsubscribe requires an HTTPS URI, a List-Unsubscribe-Post header and valid DKIM coverage of the relevant headers. A mailto link alone is insufficient. Check a received message.<!-- kb:BN-F-0052 --><!-- kb:BN-F-0064 -->"
                        ),
                        "List headers that identify unsubscribe actions. RFC 8058 adds a specific signed one-click mechanism.",
                    ),
                    (
                        "sender-reputation",
                        "S",
                        "发件人信誉与垃圾投诉率" if zh else "Sender Reputation & Spam Complaint Rate",
                        (
                            "不同服务商分别评估发件人。<a href=\"https://support.google.com/mail/answer/14229414?hl=en\">Gmail 指南</a> 建议将用户举报的垃圾邮件比例保持在 0.1% 以下，避免达到 0.3%。请在对应服务查看指标，另算硬退信率。"
                            if zh
                            else "Providers assess senders separately. <a href=\"https://support.google.com/mail/answer/14229414?hl=en\">Gmail guidance</a> recommends keeping user-reported spam below 0.1% and avoiding 0.3% or higher. Check the provider dashboard and measure hard bounces separately."
                        ),
                        "Provider-specific signals about a sender. User spam reports and hard bounces use different denominators.",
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
                            "CRM 在本机保留工作记录。BuyerNova 将客户与报价记录写入 SQLite，附件另存。检索、邮件和远程 AI 需要联网，备份也可能同步到云盘。详见<a href=\"/zh/security\">安全与备份说明</a>。"
                            if zh
                            else "A local-first CRM keeps working records on your computer. BuyerNova uses SQLite for records and a separate file store. Search, mail and remote AI use the network. Backup folders may sync. See the <a href=\"/security\">security and backup notes</a>."
                        ),
                        "A CRM with a local working database. Backup destinations and connected services can hold separate copies.",
                    ),
                    (
                        "sqlite-wal",
                        "S",
                        "SQLite WAL 预写日志模式" if zh else "SQLite WAL (Write-Ahead Logging)",
                        (
                            "在 <a href=\"https://sqlite.org/wal.html\">SQLite WAL 模式</a> 下，最新提交可能仍在预写日志里。直接复制运行中的主文件可能漏掉记录。请使用受支持的备份方式，并核对另存的附件。"
                            if zh
                            else "With <a href=\"https://sqlite.org/wal.html\">SQLite WAL</a>, recent commits can remain in the write-ahead log. Copying the main file alone while it is live can omit changes. Use a supported backup method and verify attachment files separately."
                        ),
                        "A write-ahead log can contain committed changes outside the main SQLite file. Use a consistent backup.",
                    ),
                    (
                        "os-keychain-dpapi",
                        "O",
                        "OS Keychain 与 Windows DPAPI 密钥加密" if zh else "OS Keychain (macOS) & Windows DPAPI",
                        (
                            "在 macOS 上可使用 <a href=\"https://developer.apple.com/documentation/security/keychain_services\" target=\"_blank\" rel=\"noopener\">Keychain Services</a>，Windows 使用 <a href=\"https://learn.microsoft.com/en-us/windows/win32/api/dpapi/\" target=\"_blank\" rel=\"noopener\">DPAPI</a>。下载版 5.1.0 在 Mac 上优先调用钥匙串，失败时旧组件可能写入保护较弱的本机备用文件。<!-- kb:BN-F-0209 -->"
                            if zh
                            else "Systems can protect credentials using <a href=\"https://developer.apple.com/documentation/security/keychain_services\" target=\"_blank\" rel=\"noopener\">Apple Keychain Services</a> on macOS and <a href=\"https://learn.microsoft.com/en-us/windows/win32/api/dpapi/\" target=\"_blank\" rel=\"noopener\">Windows DPAPI</a> on Windows. The 5.1.0 Mac download prefers Keychain. A legacy component may write a less protected file if Keychain fails.<!-- kb:BN-F-0209 -->"
                        ),
                        "OS services for protecting credentials. Review the fallback behavior of each app and release.",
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
                            "每个本机工作区管理各自的业务记录。切换品牌时先核对发件账号、模板、原始会话和跨团队排除记录。原发件箱不可用时，下载版可能选择其他账号。"
                            if zh
                            else "Local workspaces keep separate business records. Check the mailbox, template, original conversation and exclusions across teams when switching brands. The released client may select another account when the original mailbox is unavailable."
                        ),
                        "Workspace data and sender selection are separate checks. Verify the active account after switching brands.",
                    ),
                    (
                        "imap-smtp-direct-sync",
                        "I",
                        "IMAP / SMTP 企业邮直连同步" if zh else "IMAP / SMTP Direct Mailbox Sync",
                        (
                            "IMAP 提供服务器上的邮件访问，SMTP 处理传输。两者都需要连接相应服务。另查授权范围、同步时间和回信匹配结果。请勿只凭一条 SMTP 接受记录判断最终送达。<!-- kb:BN-F-0054 --><!-- kb:BN-F-0055 -->"
                            if zh
                            else "IMAP accesses mail on a server. SMTP handles message transfer. Check permissions, sync time and which recipient matched a reply. An SMTP acceptance alone cannot confirm delivery. See <a href=\"https://www.rfc-editor.org/rfc/rfc9051\">RFC 9051</a> and <a href=\"https://www.rfc-editor.org/rfc/rfc5321\">RFC 5321</a>.<!-- kb:BN-F-0054 --><!-- kb:BN-F-0055 -->"
                        ),
                        "Mailbox access and message submission are separate operations. Check permissions and outcomes for each.",
                    ),
                    (
                        "sent-mail-ledger",
                        "F",
                        "全文已发送邮件台账 (Full-Text Sent Mail Ledger)" if zh else "Full-Text Sent Mail Ledger",
                        (
                            "本机台账用于核对发送时间、账号、收件人和系统已记录的结果。若结果未知，先对照发件箱和服务器回执，避免直接补发。收件方是否阅读、是否询价还需另行确认。"
                            if zh
                            else "A local mail ledger can help reconcile the recorded sender, timestamp, recipient and status. Resolve unknown results against the sent folder and server receipts before taking action. Reading and purchasing intent require separate evidence."
                        ),
                        "A local record of mail actions and known outcomes. Reconcile unresolved entries before retrying.",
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
                        "Impressum 企业公示信息" if zh else "Impressum and website operator details",
                        (
                            '德语网站常用 Impressum 标明运营主体。德国适用范围与所列信息见 <a href="https://www.gesetze-im-internet.de/ddg/__5.html" rel="noopener">DDG 第 5 条</a>。核对登记名称和所在地，并单独查找供应商受理说明。其他地区另查当地要求。'
                            if zh
                            else 'An Impressum helps identify the operator of a German-language website. For German rules see <a href="https://www.gesetze-im-internet.de/ddg/__5.html" rel="noopener">DDG section 5</a>. Verify the registered name and location, then look for supplier instructions. Check other jurisdictions separately.'
                        ),
                        "A website notice identifying the operator. Required information depends on jurisdiction. It does not establish supplier intake.",
                    ),
                    (
                        "incoterms",
                        "I",
                        "Incoterms 国际贸易术语 (EXW / FOB / CIF / DDP)" if zh else "Incoterms (EXW, FOB, CIF, DDP)",
                        (
                            "报价写明 <a href=\"https://iccwbo.org/business-solutions/incoterms-rules/incoterms-2020/\" rel=\"noopener\" target=\"_blank\">Incoterms® 2020</a> 规则、版本和具体地点或港口。EXW 核实提货点，FOB 核实装运港，CIF 核实目的港。DDP 下卖方承担运至指定目的地的责任以及进口清关和关税。仅有邮编无法核定全部费用。<!-- kb:BN-F-0254 -->"
                            if zh
                            else "Specify the <a href=\"https://iccwbo.org/business-solutions/incoterms-rules/incoterms-2020/\" rel=\"noopener\" target=\"_blank\">Incoterms® 2020</a> rule and named place or port. Check the collection point for EXW, port of shipment for FOB and destination port for CIF. Under DDP the seller handles carriage to the named destination, import clearance and duties. A postal code alone cannot establish all costs.<!-- kb:BN-F-0254 -->"
                        ),
                        "ICC 2020 trade terms defining freight, insurance, customs duty, and risk transfer between exporter and importer.",
                    ),
                    (
                        "moq",
                        "M",
                        "MOQ 最小起订量 (Minimum Order Quantity)" if zh else "MOQ (Minimum Order Quantity)",
                        (
                            "MOQ 表示最低订购数量。最低订单金额是另一项条件。订购多款包装时，应向工厂分别确认每款数量、合计金额、是否可以拼单，以及运费和打样费是否计入。"
                            if zh
                            else "MOQ is the minimum order quantity. A minimum order value is a separate condition. For mixed packaging orders, ask whether quantities apply per design, whether items can be combined and which fees count toward the minimum spend."
                        ),
                        "A minimum quantity per design or order. Confirm any minimum purchase value separately.",
                    ),
                    (
                        "rfq-proforma-invoice",
                        "R",
                        "RFQ 询价单与 PI 形式发票" if zh else "RFQ (Request for Quotation) & Proforma Invoice (PI)",
                        (
                            "RFQ 是询价请求，可列规格、数量和交付要求。<a href=\"https://www.trade.gov/pro-forma-invoice\" rel=\"noopener\" target=\"_blank\">形式发票（PI）</a> 列出单价、合计、交货点和付款等拟议条件。买家确认、到账和订单生效应独立核实。<!-- kb:BN-F-0255 -->"
                            if zh
                            else "An RFQ asks for terms against a specification, volume and delivery need. A <a href=\"https://www.trade.gov/pro-forma-invoice\" rel=\"noopener\" target=\"_blank\">pro forma invoice (PI)</a> sets out proposed prices, totals, delivery point and payment terms. Verify buyer approval, actual payment and order status separately.<!-- kb:BN-F-0255 -->"
                        ),
                        "An RFQ requests a quotation. A pro forma invoice records proposed terms. Approval and payment require separate evidence.",
                    ),
                    (
                        "geo",
                        "G",
                        "GEO 生成式引擎优化 (Generative Engine Optimization)" if zh else "GEO (Generative Engine Optimization)",
                        (
                            "为 AI 搜索准备内容时，请把结论、条件、日期和原始证据放在一起，让读者能复算。<a href=\"https://developers.google.com/search/docs/fundamentals/ai-optimization-guide\">Google 搜索指南</a> 说明了搜索内容的基本要求。分别记录抓取、收录、被引用和实际询盘。"
                            if zh
                            else "Put the decision, assumptions, date and original evidence together so readers can check the answer. See <a href=\"https://developers.google.com/search/docs/fundamentals/ai-optimization-guide\">Google guidance for AI search</a>. Track crawling, indexing, observed citations and inquiries separately."
                        ),
                        "The practice of making information discoverable and verifiable in search experiences that use generated answers.",
                    ),
                    (
                        "llms-txt",
                        "L",
                        "llms.txt 与 llms-full.txt 站点索引规范" if zh else "llms.txt & llms-full.txt",
                        (
                            "<a href=\"https://llmstxt.org/\">llms.txt</a> 是一种可选的 Markdown 导航文件。本网站的<a href=\"/llms.txt\">索引</a> 指向产品、价格和说明文档。发布后应核对页面是否仍然有效，另查实际引用情况。"
                            if zh
                            else "<a href=\"https://llmstxt.org/\">llms.txt</a> is an optional Markdown directory. Our <a href=\"/llms.txt\">index</a> lists products, prices and guides. Keep entries consistent with visible pages and measure actual citations separately."
                        ),
                        "An optional Markdown index of selected public resources.",
                    ),
                    (
                        "mcp-server",
                        "M",
                        "MCP Server 模型上下文协议服务端" if zh else "MCP Server (Model Context Protocol)",
                        (
                            "让兼容客户端调用已配置的工具。本地 <a href=\"/zh/integrations#mcp-server\">open-backlink-kit</a> 3.4.0 源码通过 stdio 提供八项工具。检查公开网页时会访问目标站。<!-- kb:BN-F-0234 -->"
                            if zh
                            else "A client can call configured tools through this protocol. The <a href=\"/integrations#mcp-server\">open-backlink-kit</a> 3.4.0 source exposes eight tools over stdio. A public page audit contacts the target site.<!-- kb:BN-F-0234 -->"
                        ),
                        "Open-standard tool server exposing structured capabilities to AI agents such as Claude Code, Cursor, and Antigravity.",
                    ),
                    (
                        "schema-json-ld",
                        "S",
                        "Schema.org JSON-LD 结构化数据" if zh else "Schema.org JSON-LD Structured Data",
                        (
                            "JSON-LD 可表达页面中企业、产品、文章和面包屑之间的关系。<a href=\"https://schema.org/\">Schema.org</a> 提供词汇。发布前将价格、有效条件和下载地址逐项与可见内容核对。"
                            if zh
                            else "JSON-LD can represent relationships between a business, software, guides and breadcrumbs using <a href=\"https://schema.org/\">Schema.org</a> vocabulary. Check price, eligibility and download links against the visible page."
                        ),
                        "Machine-readable data about the entities and relationships shown on a page.",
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
        <div class="eyebrow"><span class="pulse-ring"></span> {'邮件认证、客户档案与出口业务' if zh else 'MAIL, CUSTOMER RECORDS AND EXPORTS'}</div>
        <h1>{'B2B 外贸开发信送达率与本地优先 CRM 术语表' if zh else 'B2B Cold Email Deliverability & Local-First Export CRM Glossary'}</h1>
        <p class="lead" style="max-width:860px">{'查看邮件为什么被拒收、如何核对发信域名，以及迁移 CRM 前应该备份哪些文件。每个词条会区分协议要求、服务商建议和软件默认设置。遇到退信时，先看原始诊断里的地址与状态码，再决定是否停止联系。' if zh else 'Use this glossary to read a delivery notice, check a sending domain or plan a CRM backup. Distinguish mail standards from provider guidance and product defaults. When a message fails, start with the recipient and diagnostic code before deciding what to do next.'}</p>
        <p style="font-size:13px;color:var(--muted);margin:10px 0 18px">{'作者：Hugo He · 更新日期：Updated ' + LASTMOD_TOKEN + ' · 四大核心分类' if zh else 'By Hugo He · Updated ' + LASTMOD_TOKEN + ' · Four core categories'}</p>

        <nav class="glossary-jump" aria-label="{'按分类跳转' if zh else 'Jump by category'}">{glossary_cat_links}</nav>
        <nav class="glossary-az" aria-label="{'按字母索引跳转' if zh else 'Jump by letter A to Z'}">{glossary_az_links}</nav>

        <div class="card" style="margin-bottom:24px">
          <h2 style="margin:0 0 12px;font-size:20px">{'四大术语域速查对照表' if zh else 'Quick Reference Matrix: Four Pillars & Key Thresholds'}</h2>
          <div role="region" tabindex="0" aria-label="{'术语对照' if zh else 'Glossary reference'}" data-scroll-view class="table-scroll">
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
                  <td>{'SPF 查询项限制、DKIM 签名、DMARC 对齐和 Null MX' if zh else 'SPF evaluation limits, DKIM signatures, DMARC alignment and Null MX'}</td>
                  <td><a href="{pfx}/tools/domain-health-checker">{'实时域名健康体检' if zh else 'Live Domain Health Checker'}</a> · <a href="{pfx}/tools/spf-dmarc-record-generator">{'SPF/DMARC 生成器' if zh else 'SPF/DMARC Generator'}</a></td>
                </tr>
                <tr>
                  <td><strong><a href="#cat-deliverability">{'2. 送达率与退信门禁' if zh else '2. Deliverability & Guardrails'}</a></strong></td>
                  <td>{'分开复核发信上限、硬退信、抑制名单和投诉' if zh else 'Review caps, hard bounces, suppression and complaints separately'}<!-- kb:BN-F-0048 --><!-- kb:BN-F-0050 --></td>
                  <td><a href="{pfx}/tools/cold-email-deliverability-checker">{'开发信垃圾词检测' if zh else 'Cold Email Copy Checker'}</a> · <a href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">{'2026 实测基准' if zh else '2026 Benchmark'}</a></td>
                </tr>
                <tr>
                  <td><strong><a href="#cat-crm">{'3. 本地优先 CRM 与安全' if zh else '3. Local-First CRM & Security'}</a></strong></td>
                  <td>{'SQLite 预写日志、凭据存放、备份位置和工作区切换' if zh else 'SQLite logs, credential storage, backups and workspace changes'}<!-- kb:BN-F-0040 --></td>
                  <td><a href="{pfx}/security">{'本地安全架构' if zh else 'Security Architecture'}</a> · <a href="{pfx}/integrations">{'集成中心' if zh else 'Integrations Hub'}</a></td>
                </tr>
                <tr>
                  <td><strong><a href="#cat-trade-geo">{'4. 外贸合规与 GEO AI 搜索' if zh else '4. Export Trade & GEO AI Search'}</a></strong></td>
                  <td>{'Impressum、Incoterms 2020、MOQ、RFQ、PI、llms.txt 与 MCP' if zh else 'Impressum, Incoterms 2020, MOQ, RFQ, PI, llms.txt and MCP'}</td>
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
              <text x="307" y="88" text-anchor="middle" font-size="11" fill="#1d4ed8">Per-mailbox limits</text>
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
              <summary>{'SPF 查询超限会怎样？' if zh else 'What happens if SPF exceeds the term limit?'}</summary>
              <p>{'按 <a href="https://www.rfc-editor.org/rfc/rfc7208#section-4.6.4">RFC 7208 §4.6.4</a>，一次评估路径最多经过 10 个会触发 DNS 查询的项，超限返回 PermError。请检查嵌套记录。DMARC 仍可能通过已对齐的 DKIM 签名验证。' if zh else 'Under <a href="https://www.rfc-editor.org/rfc/rfc7208#section-4.6.4">RFC 7208 §4.6.4</a>, crossing the limit of 10 DNS-causing terms during SPF evaluation yields PermError. Check nested records. DMARC can still pass through an aligned DKIM signature.'}</p>
            </details>
            <details>
              <summary>{'本地优先 SQLite CRM 与传统云端 SaaS 外贸 CRM 的核心区别是什么？' if zh else 'How does a local-first SQLite CRM differ from a cloud SaaS B2B CRM?'}</summary>
              <p>{'客户与报价记录保存在本机 SQLite，附件另存。检查云盘备份、邮件权限、远程 AI 和 Mac 钥匙串失效时的备用文件。参考<a href="/zh/security">安全与备份说明</a>。<!-- kb:BN-F-0217 -->' if zh else 'Buyer and quote records use local SQLite with a separate file store. Review backup folders, mail access, remote AI and the Mac Keychain fallback. Read the <a href="/security">security and backup notes</a>.<!-- kb:BN-F-0217 -->'}</p>
            </details>
            <details>
              <summary>{'发信前如何判断目标域名是否为 Catch-All 或 Null MX？' if zh else 'How can exporters check for Null MX or Catch-All domains before sending?'}</summary>
              <p>{'先用 <a href="/zh/tools/domain-health-checker">域名检查</a> 核实是否明确配置了 Null MX。全收域涉及服务器接收策略，DNS 无法单独判断。对方服务器接受一个地址也无法证明它属于采购人员。' if zh else 'Use the <a href="/tools/domain-health-checker">domain checker</a> for an explicit Null MX. Catch-all handling depends on recipient policy and cannot be confirmed from DNS alone. Server acceptance cannot identify a purchasing contact.'}</p>
            </details>
          </div>
        </section>

        <div class="card" style="margin-top:32px;display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap">
          <div>
            <strong>{'延伸阅读与免费工具' if zh else 'Apply These Standards Right Now'}</strong>
            <p style="margin:6px 0 0;font-size:14px;color:var(--muted)">{'分别查看邮箱权限、集成说明和免费检查工具。' if zh else 'Review mailbox permissions, integration notes and the free checks.'}</p>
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
                else "Definitions of email authentication, delivery diagnostics, desktop CRM storage, export terms and search visibility."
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
                "查阅 32 个外贸开发与技术术语，了解 SPF、DKIM、DMARC 与退信的关系，分清邮件送达、本机数据保护和贸易术语的适用范围。附原始资料链接。"
                if zh
                else "32 crisp definitions for B2B cold email deliverability, SPF/DKIM/DMARC, bounces, local-first SQLite CRM, Keychain/DPAPI, Incoterms, and MCP."
            ),
            glossary_body,
            [glossary_schema, glossary_breadcrumb],
            active_nav="docs",
        )

        # 3A-7. INTEGRATIONS HUB (G-B5): /integrations (+ /zh/integrations)
        integrations_url = f"{site_url}{pfx}/integrations"
        from lib.integrations import integrations
        hub_title, hub_summary, integrations_body = integrations(zh, pfx, LASTMOD_TOKEN)


























































































































































































































































        integrations_schema = {
            "@type": "CollectionPage",
            "@id": f"{integrations_url}#collection",
            "name": hub_title,
            "url": integrations_url,
            "description": hub_summary,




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
            hub_summary,




            integrations_body,
            [integrations_schema, integrations_breadcrumb],
            active_nav="products",
        )

        # 4. GITHUB & OPEN-SOURCE HUB: /open-source
        oss_body = f"""
    <section class="section">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">⭐ GitHub Official Binary Feed & Open-Source Tools</div>
          <h1>{'GitHub 官方安全安装包分发 & 开源工具中心' if zh else 'GitHub Official Installer Feed & Open-Source Hub'}</h1>
          <p>{'在这里分别确认 BuyerNova 的安装包、校验文件、浏览器商店与开源项目。下载前核对版本和权限。要检查某条外链，请保留来源页、目标地址、链接属性和最后核对日期。' if zh else 'Find the BuyerNova desktop installers, checksum files, extension listings and source repository. Check the version and requested permissions before installing. To inspect a backlink, save its referring page, the target address, link attributes and the date you checked it. Each distribution channel has its own release history.'}</p>
        </div>
        <div class="card" style="margin-bottom:24px;border:1.5px solid var(--accent);background:linear-gradient(135deg,#f0faf8,#ffffff)">
          <span class="card-badge">{'开源审计与外链证据' if zh else 'Page audits and backlink evidence'}</span>
          <h2 style="margin-top:8px">{'SEO &amp; GEO Auditor 与 open-backlink-kit' if zh else 'SEO &amp; GEO Auditor and open-backlink-kit'}</h2>
          <p>{'MIT 许可的 open-backlink-kit 3.4.0 源码提供命令行和八项 MCP 工具。浏览器商店和 npm 的版本请分别查看发布页。命令行与 MCP 可以访问公开网址，并在指定位置保留结果。<!-- kb:BN-F-0220 BN-F-0234 -->' if zh else 'The MIT-licensed open-backlink-kit 3.4.0 source includes the CLI and eight MCP tools. Check the version on each store and npm separately. The CLI and MCP can access public URLs and store results locally.<!-- kb:BN-F-0220 BN-F-0234 -->'}</p>
          <ul class="check-list">
            <li>{'安装扩展前核对发布者、版本、申请权限和访问范围。只检查允许访问的公开页面。' if zh else 'Before installing an extension, verify publisher, version, permissions and scope. Inspect approved public pages only.'}</li>
            <li>{'新增 read_backlink_evidence，可离线查看引用页、目标页、链接属性与核对时间。' if zh else 'The new read_backlink_evidence tool can inspect referring pages, targets, link attributes and check dates from local records.'}</li>
            <li>{'工具自定义的 13 项检查用于定位问题。收录、搜索展示、AI 引用和有效询价单独验证。' if zh else 'Use the 13 project checks to investigate issues. Verify indexing, search impressions, AI citations and qualified enquiries separately.'} <a class="bn-cite" href="https://github.com/Alexanderhe1212/open-backlink-kit/blob/a7146c7ef9d7ad22986c49ebc410857e92efc111/test/review-language.test.mjs#L14">[1] {'检查项目测试' if zh else 'Check suite test'}</a></li>
          </ul>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:14px">
            <a class="btn btn-primary btn-sm" href="{pfx}/products/seo-geo-auditor">{'SEO & GEO 审计工具详情 →' if zh else 'SEO &amp; GEO Auditor Overview →'}</a>
            <a class="btn btn-secondary btn-sm" href="https://chromewebstore.google.com/detail/seo-geo-auditor/cjihiidjikglbemcjnkmfgnmgihmkcfo" target="_blank" rel="noopener">{'核对 Chrome 商店版本 ↗' if zh else 'Check Chrome listing ↗'}</a>
            <a class="btn btn-secondary btn-sm" href="https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn" target="_blank" rel="noopener">{'核对 Edge 商店版本 ↗' if zh else 'Check Edge listing ↗'}</a>
            <a class="btn btn-secondary btn-sm" href="https://github.com/Alexanderhe1212/open-backlink-kit/tree/a7146c7ef9d7ad22986c49ebc410857e92efc111" target="_blank" rel="noopener">{'核对 3.4.0 源码 ↗' if zh else 'Review 3.4.0 source ↗'}</a>
          </div>
          <div class="bn-decision-wrap" role="region" aria-labelledby="source-compare" tabindex="0">
            <table class="bn-decision-table">
              <caption id="source-compare">{'选哪个工具查，查完还差什么？' if zh else 'What to check next in each release channel'}</caption>
              <thead><tr><th scope="col">{'入口' if zh else 'Channel'}</th><th scope="col">{'先查' if zh else 'Check first'}</th><th scope="col">{'仍需核实' if zh else 'Verify separately'}</th></tr></thead>
              <tbody><tr><th scope="row"><a href="{pfx}/download">{'桌面安装包' if zh else 'Desktop build'}</a></th><td><span class="bn-column" aria-hidden="true">{'先查' if zh else 'Check first'}</span>{'系统与版本号、原包的 SHA-256。' if zh else 'Operating system, release tag and checksum of the original file.'}</td><td><span class="bn-column" aria-hidden="true">{'仍需核实' if zh else 'Verify separately'}</span>{'工作区文件、备份路径及账号配置。' if zh else 'Workspace files, backup folders and account settings.'}</td></tr>
<tr><th scope="row">{'浏览器扩展' if zh else 'Browser extension'}</th><td><span class="bn-column" aria-hidden="true">{'先查' if zh else 'Check first'}</span>{'商店内的发布者、当前版本和所需页面权限。' if zh else 'Publisher, listed version and page permissions.'}</td><td><span class="bn-column" aria-hidden="true">{'仍需核实' if zh else 'Verify separately'}</span>{'安装后的实际版本和允许访问的网站。' if zh else 'The installed version and allowed sites.'}</td></tr>
<tr><th scope="row"><a href="https://github.com/Alexanderhe1212/open-backlink-kit/tree/a7146c7ef9d7ad22986c49ebc410857e92efc111">{'命令行与 MCP' if zh else 'CLI and MCP'}</a></th><td><span class="bn-column" aria-hidden="true">{'先查' if zh else 'Check first'}</span>{'固定源码版本、输出目录和允许检查的网址。' if zh else 'Source revision, output folder and authorized URLs.'}</td><td><span class="bn-column" aria-hidden="true">{'仍需核实' if zh else 'Verify separately'}</span>{'实际可用的命令与工具清单，外链仍需核对来源页。' if zh else 'Available commands and tools. Recheck links on the referring page.'}</td></tr></tbody>
            </table>
          </div>
        </div>
        <div class="bento-grid">
          <div class="card">
            <span class="card-badge">PUBLIC RELEASE FEED · v{esc(dl['latestVersion'])}</span>
            <h2>{'BuyerNova 桌面安装包' if zh else 'BuyerNova desktop installers'}</h2>
            <p>{'在同一版本的发布记录中确认系统、文件名和 SHA-256。请在安装前完成核对。' if zh else 'Confirm the operating system, filename and SHA-256 against one release record before installation.'}</p>
            <div style="display:flex;gap:10px;flex-wrap:wrap">
              <a class="btn btn-primary btn-sm" href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener">Windows x64 (.zip) ↗</a>
              <a class="btn btn-secondary btn-sm" href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener">macOS (.dmg) ↗</a>
              <a class="btn btn-secondary btn-sm" href="{esc(dl['checksumsUrl'])}" target="_blank" rel="noopener">SHA256SUMS.txt ↗</a>
            </div>
          </div>
          <div class="card">
            <span class="card-badge">OPEN-SOURCE ECOSYSTEM</span>
            <h2>{'查源码、扩展和配套工具' if zh else 'Source, extensions and supporting tools'}</h2>
            <ul class="check-list">
              <li>{'open-backlink-kit（MIT） · CLI、MCP 与浏览器工具' if zh else 'open-backlink-kit (MIT) · CLI, MCP and browser tools'}</li>
              <li><a href="https://github.com/Alexanderhe1212/open-backlink-kit" rel="noopener noreferrer">{'核对开源项目的发布记录和安装说明' if zh else 'Review the project history and installation instructions'}</a></li>
              <li><a href="{pfx}/solutions/factory-direct-seo-geo-workflow">{'练习核实外链和询盘来源' if zh else 'Practice tracing links and inquiries'}</a></li>
              <li><a href="{pfx}/tools/container-cbm-load-calculator">{'打开网页装柜与体积工具' if zh else 'Use the browser container and volume tool'}</a></li>
            </ul>
            <a class="btn btn-secondary btn-sm" href="{esc(brand['buyerRadarRepoUrl'])}" target="_blank" rel="noopener">{'查看公开 GitHub 发行库 →' if zh else 'View Public GitHub Releases →'}</a>
          </div>
        </div>
        <div class="card" style="margin-top:24px">
          <span class="card-badge">{'SECURITY & VERIFICATION' if not zh else '安全与完整性校验'}</span>
          <h2>{'如何在安装前核验 SHA-256 哈希值' if zh else 'How to Verify Installer SHA-256 Checksums Before Installing'}</h2>
          <p>{'在下载目录中找到安装包。以下命令使用发布记录中的文件名，若浏览器改了名称，先核对并替换为本机实际文件名。' if zh else 'In your download folder, check the release filename. If your browser renamed the file, verify it and substitute the actual filename below.'}</p>
          <ul class="check-list">
            <li><strong>macOS (Terminal):</strong> <code>shasum -a 256 "Buyer-Radar-macOS.dmg"</code></li>
            <li><strong>Windows (PowerShell):</strong> <code>Get-FileHash -LiteralPath "Buyer-Radar-Windows-x64.zip" -Algorithm SHA256</code></li>
            <li>{'核对同一版本 SHA256SUMS.txt 里对应文件的完整摘要。不一致或来源不明时停止安装。校验一致只能确认与所用清单一致。' if zh else 'Compare the entire digest with that file in SHA256SUMS.txt for the same release. Stop on a mismatch or uncertain origin. A match only checks agreement with that manifest.'}</li>
          </ul>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:12px">
            <a class="btn btn-secondary btn-sm" href="{pfx}/changelog">{'查看发行记录 →' if zh else 'Read the release notes →'}</a>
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
                f"从 GitHub 下载 {bname} 的 macOS 或 Windows 官方安装包，按版本和文件名比对 SHA-256 校验值。另可查看现有开源外贸工具和后续计划。"
                if zh
                else f"Download verified macOS and Windows releases with SHA-256 checksums and explore open-source B2B utilities by {bname} on GitHub."
            ),
            oss_body,
            [],
            active_nav="oss",
        )

        # 5. PRICING PAGE: /pricing
        offer_rows = "".join(
            f"<tr><th scope=\"row\">{esc(plan['nameZh' if zh else 'nameEn'])}</th>"
            f"<td>{plan['seats']}</td><td>{plan['transfers']}</td>"
            f"<td>{('否' if zh else 'No') if plan['id']=='trial' else ('是' if zh else 'Yes')}</td></tr>"
            for plan in pricing
        )
        pricing_body = f"""
    <section class="section">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">💎 {'试搜 · 体验卡 · 专业 30 天卡 · 年卡' if zh else 'Free searches · Pass · 30 days · Annual'}</div>
          <h1>{'BuyerNova 价格方案：透明一次性商业授权' if zh else 'BuyerNova Pricing: Transparent One-Time Plans'}</h1>
          <p>{'先核对设备数量和使用期限。只想跟进一场展会，可选专业 30 天卡。需要多人各自管理客户时，再核算团队年卡。所有方案均为一次性付款，届满不自动续费。<!-- kb:BN-F-0229 BN-F-0235 BN-F-0262 -->' if zh else 'Choose how many computers you need and how long you plan to work. A 30-day Pro licence may cover a single trade show. If colleagues maintain separate records, compare one annual Team order with individual Pro licences. Each purchase covers one term without automatic renewal.<!-- kb:BN-F-0229 BN-F-0235 BN-F-0262 -->'}</p>
          <p style="max-width:74ch;margin:12px auto 0;font-size:14.5px;line-height:1.65;color:var(--ink-2)"><strong>{'快速结论：' if zh else 'Quick Answer: '}</strong>{'每台新电脑可免费试搜 3 次；24 小时体验卡 ¥39（$9，最多试发 25 封），30 天专业卡 ¥199（$29），单机专业年卡 ¥1,280（$199），五席团队年卡 ¥2,980（$499，满 5 席折合每席 $99.80/年），均为无自动续费的一次性设备授权。<!-- kb:BN-F-0014 BN-F-0017 BN-F-0018 BN-F-0019 BN-F-0021 -->' if zh else 'Every new computer starts with 3 free sandbox searches; one-time device licenses cost $9 (¥39) for the 24-hour Sprint Pass (up to 25 test emails), $29 (¥199) for 30-day Pro, $199 (¥1,280) for Pro Annual on 1 PC, and $499 (¥2,980) for 5-seat Team Annual ($99.80 per active seat), with zero recurring auto-renewal.<!-- kb:BN-F-0014 BN-F-0017 BN-F-0018 BN-F-0019 BN-F-0021 -->'}</p>
          <div style="margin-top:16px;display:flex;gap:10px;flex-wrap:wrap;justify-content:center">
            <a class="btn btn-primary btn-sm" href="{pfx}/download">⬇️ {'先免费下载（含 3 次免码试搜）→' if zh else 'Free Download (3 Sandbox Searches) →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/activate?plan=trial">⚡ {'开通 24 小时体验卡 ¥39 →' if zh else 'Start a 24-hour pass for $9 →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/security">🔒 {'查看本地优先数据安全架构 →' if zh else 'Local-First Security Architecture →'}</a>
          </div>
        </div>
        <p data-sender-compat="5.1.0" style="max-width:76ch;margin:14px auto;font-size:15px;line-height:1.65;color:inherit">{'下载版 v5.1.0 的多邮箱提示。原邮箱不可用时，发件池可能改选其他账号。需要固定品牌或发件人时，请先暂停相关流程并核对原邮箱。' if zh else 'Using several mailboxes in v5.1.0? The pool can choose another account if the original is unavailable. Pause the affected workflow and check the sender if the brand or mailbox must stay fixed.'} <a style="text-decoration:underline;color:inherit;font-weight:600" href="{pfx}/docs/multi-brand-sender-relay-and-sent-mail-ledger-crm">{'如何核对发件人' if zh else 'Check sender selection'}</a><!-- kb:BN-F-0247 --></p>
        {trust_strip_html(zh)}
        <div class="plan-matcher" id="planMatcher" data-lang="{'zh' if zh else 'en'}">
          <div class="plan-matcher-head">
            <div>
              <span class="plan-matcher-eyebrow">⚡ {'按用途选择方案' if zh else 'Choose a plan by use'}</span>
              <h2 class="plan-matcher-title">{'按当前外贸节奏快速选型' if zh else 'Pick Your Export Workflow'}</h2>
            </div>
            <p class="plan-matcher-sub">{'点击最贴近你的场景，下方卡片即时高亮对应授权与一次性价格。' if zh else 'Choose the workflow closest to your desk to highlight the right one-time license below.'}</p>
          </div>
          <div class="plan-matcher-grid" role="group" aria-label="{'外贸场景选型' if zh else 'Export workflow scenarios'}">
            <button type="button" class="plan-matcher-btn active" data-scenario="test" aria-pressed="true">
              <span class="plan-matcher-scent" data-scent-usd="$9 · 24h Pass" data-scent-cny="¥39 · 24h 体验卡">{'¥39 · 24h 体验卡' if zh else '$9 · 24h Pass'}</span>
              <span class="plan-matcher-btn-title">{'先用真实产品词实测一个市场' if zh else 'Verify one market first'}</span>
              <span class="plan-matcher-btn-desc">{'用 24 小时体验卡核对自己的产品词、买家官网和联系渠道。' if zh else 'Use the 24-hour pass to check your own terms, company websites and contact routes.'}</span>
            </button>
            <button type="button" class="plan-matcher-btn" data-scenario="solo" aria-pressed="false">
              <span class="plan-matcher-scent" data-scent-usd="$29 · 30-Day Pass" data-scent-cny="¥199 · 30 天月卡">{'¥199 · 30 天月卡' if zh else '$29 · 30-Day Pass'}</span>
              <span class="plan-matcher-btn-title">{'外贸 SOHO / 个人每周持续开发' if zh else 'Solo weekly buyer outreach'}</span>
              <span class="plan-matcher-btn-desc">{'按月灵活推进每周找客、本机 CRM 跟进与 CSV/Excel 导出。' if zh else 'Run steady weekly research, local CRM follow-ups, and CSV/Excel exports.'}</span>
            </button>
            <button type="button" class="plan-matcher-btn" data-scenario="team" aria-pressed="false">
              <span class="plan-matcher-scent" data-scent-usd="$199 Pro · $499 Team" data-scent-cny="¥1,280 年卡 · ¥2,980 团队版">{'¥1,280 年卡 · ¥2,980 团队版' if zh else '$199 Pro · $499 Team'}</span>
              <span class="plan-matcher-btn-title">{'全年外贸开发或多人业务团队' if zh else 'Year-round desk or 5-seat team'}</span>
              <span class="plan-matcher-btn-desc">{'核对每个席位的邮箱、客户档案和换机需求。' if zh else 'Compare devices, local customer records and licence transfers across the team.'}</span>
            </button>
          </div>
          <div class="plan-matcher-result" id="planMatcherResult" aria-live="polite">
            <div class="plan-matcher-result-copy">
              <span class="plan-matcher-badge" id="planMatcherBadge">{'推荐方案 · 24 小时体验卡 ¥39' if zh else '24-hour pass · $9'}</span>
              <p class="plan-matcher-reason" id="planMatcherReason">{'用自己的产品词试搜。体验卡最多可试发 25 封，受账户额度、邮箱限制与暂停状态约束。48 小时内升级年卡可联系支持抵扣 ¥39。' if zh else 'Try your own product keywords. The pass allows up to 25 test sends, subject to account and mailbox limits and pauses. Upgrade to an annual plan within 48 hours and contact support for $9 credit.'}</p>
            </div>
            <div class="plan-matcher-actions">
              <a class="btn btn-primary btn-sm" id="planMatcherPrimaryCta" href="{pfx}/activate?plan=trial" data-direct-checkout="trial">{'⚡ 开通 24h 体验卡（¥39）→' if zh else '⚡ Start 24-Hour Pass ($9) →'}</a>
              <a class="btn btn-secondary btn-sm" id="planMatcherTeamCta" href="{pfx}/activate?plan=team" data-direct-checkout="team" hidden>{'🏢 开通 5 席团队版（¥2,980/年）→' if zh else '🏢 Activate 5-Seat Team ($499/yr) →'}</a>
              <a class="btn btn-secondary btn-sm" id="planMatcherJumpLink" href="#trial">{'查看下方方案详情 ↓' if zh else 'Inspect plan below ↓'}</a>
            </div>
          </div>
        </div>
        <h2 style="text-align:center;font-size:22px;margin:28px 0 14px">{'对比授权方案与价格' if zh else 'Compare License Plans and Pricing'}</h2>
        {pricing_cards_html(zh)}

        <div class="card" id="why-local-first-pays" style="margin-top:24px;border:1px solid rgba(37,99,235,0.22);background:linear-gradient(180deg,rgba(37,99,235,0.03),rgba(16,185,129,0.03))">
          <!-- kb:BN-F-0007 BN-F-0014 BN-F-0017 BN-F-0018 BN-F-0019 BN-F-0021 BN-F-0041 BN-F-0048 BN-F-0049 BN-F-0050 -->
          <span class="card-badge">{'💡 价值核算 · 本地优先 vs 按席位云端 SaaS' if zh else '💡 VALUE EQUATION · LOCAL-FIRST VS CLOUD PER-SEAT SAAS'}</span>
          <h2 style="margin:8px 0 8px;font-size:22px">{'核算年费、使用成本和交接工作' if zh else 'Compare license costs, usage and handovers'}</h2>
          <p style="margin:0 0 16px;color:var(--muted);font-size:14.5px">{'先按实际使用人数核算，再考虑外部服务费用、备份管理和客户交接。' if zh else 'Use the actual headcount and include provider charges, backup management and customer handovers.'}</p>
          <div class="bento-grid" style="margin-top:0">
            <div class="card" style="margin:0;background:var(--surface)">
              <span class="card-badge">01 · {'按使用人数算年费' if zh else 'Annual cost per active user'}</span>
              <h3 style="margin:8px 0 6px;font-size:16.5px">{'专业年卡和团队年卡' if zh else 'Pro annual and Team annual'}</h3>
              <p style="margin:0;color:var(--muted);font-size:14px">{'5 席全部使用时，团队年卡每席合 ¥596 或 $99.80。只用部分席位时按实际人数重算，检索、邮箱和模型服务另计。<!-- kb:BN-F-0229 -->' if zh else 'With all five seats in use, Team costs $99.80 or ¥596 per seat per year. Divide by actual users for a smaller team. Include search, mail and model costs separately.<!-- kb:BN-F-0229 -->'} <a href="{pfx}/docs/export-crm-3-year-tco-local-vs-cloud">{'团队年卡 ¥2,980 或 $499。五席全部使用时，每席合 ¥596 或 $99.80。只用部分席位时按实际人数重算，检索、邮箱和模型服务另计。<!-- kb:BN-F-0021 BN-F-0229 -->' if zh else 'Team annual costs $499 or ¥2,980. Using all five seats brings the cost to $99.80 or ¥596 per seat. Divide the total by actual users and add search, mailbox and model costs.<!-- kb:BN-F-0021 BN-F-0229 -->'}</a></p>
            </div>
            <div class="card" style="margin:0;background:var(--surface)">
              <span class="card-badge">02 · {'档案与备份' if zh else 'Records and backups'}</span>
              <h3 style="margin:8px 0 6px;font-size:16.5px">{'本机记录与云端备份设置' if zh else 'Local records and cloud backup settings'}</h3>
              <p style="margin:0;color:var(--muted);font-size:14px">{'客户记录在本机，附件另存。下载版 5.1.0 在未设置云备份偏好时可能使用 iCloud Drive 或 OneDrive。Mac 用户还需核查钥匙串的备用路径。<!-- kb:BN-F-0217 -->' if zh else 'Records are local and files are separate. When no backup preference is saved, the 5.1.0 download may use iCloud Drive or OneDrive. On Mac, check the Keychain fallback.<!-- kb:BN-F-0217 -->'} <a href="{pfx}/security">{'查看安全架构 →' if zh else 'Inspect Security →'}</a></p>
            </div>
            <div class="card" style="margin:0;background:var(--surface)">
              <span class="card-badge">03 · {'邮箱与发送' if zh else 'Mailboxes and sending'}</span>
              <h3 style="margin:8px 0 6px;font-size:16.5px">{'按邮箱检查上限与硬退信' if zh else 'Review limits and hard bounces per mailbox'}</h3>
              <p style="margin:0;color:var(--muted);font-size:14px">{'收发邮件依赖自有邮箱。单箱上限、工作区节奏和服务商规则分别核对。若结果不明，请先暂停并检查邮件原件。' if zh else 'Check per-mailbox caps, workspace pacing and provider rules separately. Pause and check original messages when results are unknown.'} <a href="{pfx}/tools">{'免费检测域名 →' if zh else 'Check Your Domain →'}</a></p>
            </div>
          </div>
          <div style="margin-top:16px;padding:14px 16px;border-radius:12px;border:1px solid rgba(14,165,233,0.3);background:rgba(14,165,233,0.06);display:flex;gap:14px;align-items:center;justify-content:space-between;flex-wrap:wrap">
            <div style="flex:1 1 280px;min-width:0">
              <strong style="display:block;font-size:14.5px;margin-bottom:4px">{'先用自己的产品词试搜' if zh else 'Try your own product terms first'}</strong>
              <span style="font-size:13.5px;color:var(--muted)">{'每台新电脑可免费试搜 3 次。体验卡 ¥39 或 $9，有效期 24 小时。48 小时内升级年卡可凭订单联系支持，抵扣体验卡价款。' if zh else 'Start with 3 free searches on a new machine. The 24-hour pass costs $9 or ¥39. If you upgrade to an annual plan within 48 hours, keep your receipts and ask support to credit the pass fee.'}</span>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              <a class="btn btn-primary btn-sm" href="{pfx}/activate?plan=trial" data-direct-checkout="trial">{'⚡ ¥39 开通 24h 体验卡 →' if zh else '⚡ Start $9 24h Sprint Pass →'}</a>
              <a class="btn btn-secondary btn-sm" href="{pfx}/download">{'⬇️ 先免费试搜 3 次' if zh else '⬇️ 3 Free Sandbox Searches'}</a>
            </div>
          </div>
        </div>

        <figure id="tier-cost-comparison" class="offer-table">
          <!-- kb:BN-F-0014 BN-F-0017 BN-F-0018 BN-F-0019 BN-F-0020 BN-F-0021 BN-F-0022 BN-F-0229 BN-F-0262 -->
          <h2>{'购买前先核对设备和换绑次数' if zh else 'Check devices and transfers before you buy'}</h2>
          <p>{'先数同时使用的电脑，再确认授权期间可能换几次电脑。团队的换绑次数由整份订单共享。' if zh else 'Count the computers that need access at the same time. Then allow for device changes during the term. The Team transfer allowance is shared across the order.'}</p>
          <table>
            <caption>{'每份授权可用的设备、换绑和表格导出' if zh else 'Devices, transfers and spreadsheet export per licence term'}</caption>
            <thead><tr><th scope="col">{'方案' if zh else 'Plan'}</th><th scope="col">{'电脑' if zh else 'PCs'}</th><th scope="col">{'换绑' if zh else 'Transfers'}</th><th scope="col">{'导出' if zh else 'Export'}</th></tr></thead>
            <tbody>{offer_rows}</tbody>
          </table>
          <figcaption>{'来源为上方授权方案。换绑只更新授权设备，请单独备份客户档案和附件。先核对' if zh else 'Source: the licence terms above. A transfer changes the licensed computer. Back up customer records and attachments separately. Read the '}<a href="{pfx}/terms">{'服务条款' if zh else 'terms'}</a>{'和' if zh else ' and '}<a href="{pfx}/refund">{'退款条件' if zh else 'refund conditions'}</a>{'。' if zh else '.'}</figcaption>
        </figure>
        <p>{'Creem 订单可查阅' if zh else 'For Creem orders, see the '}<a href="https://www.creem.io/buyer-terms/v2" rel="noreferrer">{'买家条款' if zh else 'buyer terms'}</a>{'和' if zh else ' and '}<a href="https://docs.creem.io/features/customer-portal" rel="noreferrer">{'订单帮助' if zh else 'customer portal guide'}</a>{'。' if zh else '.'}</p>

        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.25);background:rgba(16,185,129,0.04)">
          <p style="margin:0 0 8px;line-height:1.7;font-size:14px"><strong>{'先检查实际工作量' if zh else 'Plan your workload'}</strong> <a href="{pfx}/tools/ramp-up-calculator">{'预估邮箱工作量' if zh else 'Estimate mailbox workload'}</a> · <a href="{pfx}/solutions">{'采购渠道核查表' if zh else 'Buyer research checklists'}</a> · <a href="{pfx}/alternatives">{'软件对比' if zh else 'Compare providers'}</a> · <a href="{pfx}/contact">{'咨询团队授权' if zh else 'Ask about team licences'}</a></p>
          <p style="margin:0 0 8px;font-size:13px;color:var(--muted)">{'<strong>在线付款。</strong>订单确认后领取授权。若仍在处理中，保留收据，通过原订单核对。请勿重复付款。下单前请查看 <a href="/zh/terms">条款</a>、<a href="/zh/privacy">隐私</a> 和 <a href="/zh/refund">退款政策</a>。' if zh else '<strong>Online payment.</strong> Collect your licence once the order is confirmed. While an order is processing, keep the receipt and check its status. Do not pay again. Read the <a href="/terms">terms</a>, <a href="/privacy">privacy notice</a> and <a href="/refund">refund policy</a>.'}</p>
          <p style="margin:0;font-size:12.5px;color:var(--muted)">{'<strong>激活说明。</strong>付款、设备授权和邮箱连接分别核对。参阅 <a href="/zh/docs/buyernova-payment-methods-and-activation">付款流程</a>、<a href="/zh/activate">激活中心</a> 与 <a href="/zh/security">资料存放和凭据说明</a>。' if zh else '<strong>Activation.</strong> Check payment, device licensing and mailbox access separately. See the <a href="/docs/buyernova-payment-methods-and-activation">checkout guide</a>, <a href="/activate">activation center</a> and <a href="/security">storage and credential notes</a>.'}</p>
        </div>
      </div>
    </section>
    {why_choose_roi_html(zh)}
    <!-- kb:BN-F-0022 BN-F-0026 BN-F-0235 BN-F-0260 BN-F-0262 -->
    {faq_section_html(zh, billing_faqs, billing=True)}"""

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
                "对比 BuyerNova 的 24 小时体验卡、30 天专业版、单机专业年卡和五席团队年卡。购买前核对每档的设备数量、换机规则、试用限制、升级抵扣申请流程和额外服务费用。"
                if zh
                else "Compare the BuyerNova 24-hour pass, 30-day Pro, annual Pro and five-seat Team. Check transfer allowances, upgrade credit and service costs before checkout."
            ),
            pricing_body,
            [software_schema, {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for _, q, a in billing_faqs]}, pricing_breadcrumb],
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
                <img src="{esc(intl_img)}" alt="{'境外付款二维码' if zh else 'International payment QR code'}" width="145" height="145" decoding="async">
                <strong>{'核对境外支付选项' if zh else 'Check payment options'}</strong>
              </div>'''
            if intl_img and "placeholder" not in intl_img
            else ""
        )
        purchase_guide, purchase_faqs = activation_guide(zh,pfx,LASTMOD_TOKEN)
        purchase_title = '购买与激活 BuyerNova 桌面版' if zh else 'Buy BuyerNova Desktop & Activate Your License'
        activate_body = f"""
    <!-- kb:BN-F-0001 BN-F-0013 BN-F-0014 BN-F-0019 -->
    <section class="section">
      <div class="container">
        <div class="dt-head">
          <h1>{esc(purchase_title)}</h1>
          <p>{'购买与激活 BuyerNova 桌面版时，先为使用者选择套餐并核对收银台金额。设备号可留空。订单确认后，在准备使用的电脑上输入 BNO 激活口令，再查看软件内的授权状态。若已付款但仍显示处理中，请保留收据并联系团队核对。' if zh else 'To buy and activate BuyerNova Desktop, choose a plan and review the total at checkout. You can leave the machine code blank. Once the order is confirmed, enter the BNO pass on the intended computer and check the license status inside the app.'}</p>
          <p class="dt-by">{'由' if zh else 'By'} <a href="{pfx}/about">BuyerNova</a> · {'更新于' if zh else 'Updated'} <time datetime="{LASTMOD_TOKEN}">{LASTMOD_TOKEN}</time></p>
        </div>
        <div class="checkout-grid">
          <div class="card">
            <h2>{'选择套餐' if zh else 'Choose your plan'}</h2>
            <form id="licenseOrderForm" method="post">
              <div class="form-field">
                <label for="orderPlan">{'选择授权套餐档位 *' if zh else 'Select License Plan *'}</label>
                <select id="orderPlan" name="plan" required aria-describedby="orderPlanDetail">
                  <option value="trial" data-detail="{'24 小时体验 ¥39 / $9，每台设备一次。48 小时内升级年卡可联系支持全额抵扣。' if zh else '24 hours, $9 / ¥39, once per computer. For full credit, upgrade to an annual plan within 48 hours and contact support.'}">{'24 小时体验 · ¥39 / $9' if zh else '24 hours · $9 / ¥39'}</option>
                  <option value="pro" selected data-detail="{'🔥 专业出海商用版（年卡）— ¥1,280 / $199（含导出 + 每年 2 次免费换机）' if zh else '🔥 Pro Commercial Annual: $199 / ¥1,280 (CSV export + 2 free PC transfers/yr)'}">{'专业年卡 · ¥1,280 / $199' if zh else 'Pro annual · $199 / ¥1,280'}</option>
                  <option value="monthly" data-detail="{'专业出海版（月卡 30天）— ¥199 / $29（含导出 + 1 次免费换机）' if zh else 'Pro Monthly (30 Days): $29 / ¥199 (CSV export + 1 free transfer)'}">{'专业 30 天 · ¥199 / $29' if zh else 'Pro 30 days · $29 / ¥199'}</option>
                  <option value="team" data-detail="{'🏢 企业外贸团队版（5台电脑年卡）— ¥2,980 / $499（同一口令可激活 5 台电脑）' if zh else '🏢 Enterprise Team Suite (5 Machines Annual): $499 / ¥2,980 (1 pass unlocks 5 PCs)'}">{'5 席年卡 · ¥2,980 / $499' if zh else '5 seats/year · $499 / ¥2,980'}</option>
                </select>
                <p id="orderPlanDetail" class="dt-small" aria-live="polite"></p>
              </div>
              <div class="form-field">
                <label for="orderEmail">{'收据邮箱（选填，请在收银台确认）' if zh else 'Receipt email (optional, confirm at checkout)'}</label>
                <input id="orderEmail" name="email" type="email" placeholder="{'例如：sales@company.com（可留空直接在收银台填写）' if zh else 'you@company.com (optional — can also be entered at checkout)'}">
              </div>

              <details id="advMidDetails" style="margin:14px 0 6px;padding:10px 14px;border:1px dashed var(--border);border-radius:10px;background:rgba(15,23,42,0.02)">
                <summary style="cursor:pointer;font-size:12.5px;color:var(--muted);font-weight:600">
                  ⚙️ {'选填设备号或公司名称' if zh else 'Optional device ID or company name'}
                </summary>
                <div class="form-field" style="margin-top:10px">
                  <label for="machineCodeInput">{'BRM 设备号（选填，含连字符共 18 位）' if zh else 'BRM machine ID (optional, 18 characters with hyphens)'}</label>
                  <input id="machineCodeInput" aria-describedby="midStatusText" name="machine_code" type="text" placeholder="{'选填：BRM-XXXX-XXXX-XXXX（可留空）' if zh else 'Optional: BRM-XXXX-XXXX-XXXX'}" autocomplete="off" spellcheck="false" style="font-family:monospace;font-size:15px;letter-spacing:0.04em">
                  <div id="midStatusText" class="mid-status" role="status"></div>
                </div>
                <div class="form-field" style="margin-bottom:4px">
                  <label for="orderCompany">{'企业名称或备注（选填）' if zh else 'Company Name (Optional)'}</label>
                  <input id="orderCompany" name="company" type="text" placeholder="{'例如：宁波锐达五金' if zh else 'e.g. Apex Hardware Co., Ltd.'}">
                </div>
              </details><!-- kb:BN-F-0256 BN-F-0235 -->
              <p id="bindingTiming" class="dt-small">{'设备号留空，首次用口令激活时开始计时。填写设备号后，付款确认时会预先绑定首台电脑并开始计时。' if zh else 'Leave the ID blank to start the term when you first activate with the pass. Supply an ID to bind the first computer and start the term at payment confirmation.'}</p>
              <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:6px">
                <button type="submit" aria-describedby="bindingTiming" id="btnOnlineCheckout" disabled class="btn btn-primary" style="width:100%;justify-content:center;padding:15px 20px;font-size:16px">
                  {'前往收银台核对金额' if zh else 'Review total at checkout'}
                </button>
                <div id="onlineCheckoutMsg" role="status" aria-live="polite" class="mid-status" style="width:100%"></div>
                <a id="btnDirectIntlCheckout" class="btn btn-secondary" style="display:none;width:100%" href="#" target="_blank" rel="noopener"
                   data-pay-trial="{esc(pay_trial)}" data-pay-monthly="{esc(pay_monthly)}" data-pay-pro="{esc(pay_pro)}" data-pay-team="{esc(pay_team)}">
                  💳 {'在外部收银台核对付款方式 ↗' if zh else 'Check payment options at external checkout ↗'}
                </a>
              </div>

              <p style="margin:12px 0 0;font-size:12.5px;color:var(--muted)">{'一次性付款，无自动续费。下单即表示同意 <a href="/zh/terms">服务条款</a>、<a href="/zh/privacy">隐私政策</a> 与 <a href="/zh/refund">退款政策</a>。' if zh else 'One-time payment with no auto-renewal. By ordering you agree to our <a href="/terms">Terms</a>, <a href="/privacy">Privacy Policy</a>, and <a href="/refund">Refund Policy</a>.'}</p>
            </form>
          </div>

          <div class="card">
            <h2>{'已购买的用户怎样激活？' if zh else 'Already purchased?'}</h2>
            <p>{'请在实际使用的电脑上打开现有安装，或先' if zh else 'Open your existing installation on the intended computer or'} <a href="{pfx}/download">{'下载并校验桌面端' if zh else 'download and verify the desktop app'}</a>{'。订单已确认时，把付款结果页提供的口令粘贴到软件中。' if zh else '. For a confirmed order, paste the pass from the payment result page into the app.'}</p>
            <p>{'若只有收据，或此前已绑定另一台设备，请先' if zh else 'If you have only a receipt or the license was bound to a different machine,'} <a href="{pfx}/contact">{'联系授权支持' if zh else 'contact license support'}</a>{'核对。' if zh else ' before paying again.'}</p>
            <details style="margin:14px 0 16px;padding:14px 16px;border:1px solid var(--border);border-radius:12px;background:rgba(15,23,42,0.02)">
              <summary style="cursor:pointer;font-weight:700;font-size:13.5px;color:var(--ink)">
                💬 {'仅方便使用微信扫码转账？点此展开微信人工开通通道 ▾' if zh else 'Prefer manual WeChat Pay / RMB QR transfer? Click to expand ▾'}
              </summary>
              <p style="font-size:13px;color:var(--muted);margin:10px 0 12px">
                {'如采用微信人工付款，先核对金额（体验卡 ¥39、专业版 30 天 ¥199、专业年卡 ¥1,280、团队年卡 ¥2,980）。付款后向支持团队提供凭证，遮盖无关信息，等待人工核对。' if zh else 'For manual WeChat payment, confirm the amount (¥39 trial, ¥199 for Pro 30 days, ¥1,280 annual Pro, ¥2,980 Team). Share proof with support, hide unrelated details and wait for review.'}
              </p>
              <div class="qr-box-3" style="margin-bottom:12px">
                <div class="qr-card">
                  <img src="{esc(versioned_public_asset(ck['wechatQrImage']))}" alt="WeChat Pay QR Code" width="136" height="136" decoding="async">
                  <strong>微信支付 (RMB)</strong>
                </div>
                <div class="qr-card">
                  <img src="{esc(versioned_public_asset(ck['alipayQrImage']))}" alt="Alipay QR Code" width="136" height="136" decoding="async">
                  <strong>支付宝备用码 (RMB)</strong>
                </div>
{intl_qr_html}
              </div>
              <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;font-size:12.5px">
                <span>{'官方客服微信：' if zh else 'Support WeChat: '}<code>{esc(brand['wechatId'])}</code></span>
                <button type="button" class="btn btn-secondary btn-sm" style="padding:4px 10px;font-size:12px" onclick="navigator.clipboard&&navigator.clipboard.writeText('{esc(brand['wechatId'])}').then(()=>{{this.textContent='{'已复制微信号 ✓' if zh else 'Copied ✓'}'}})">{'复制微信号' if zh else 'Copy WeChat ID'}</button>
              </div>
            </details>

            <p><a href="{pfx}/pricing">{'比较套餐和适用范围' if zh else 'Compare plans and limits'}</a></p>
          </div>
        </div>
        {purchase_guide}
        {faq_block(purchase_faqs,zh)}
      </div>
    </section>"""
        write_page(
            "/activate", zh,
            purchase_title + ("与授权核对" if zh else ""),
            ("购买与激活 BuyerNova 桌面版，按使用设备和团队需求选择授权方案，核对付款状态与口令，再在本机查看授权是否生效。了解设备号选填、订单处理中和换机前的核对步骤。"
             if zh else "Buy and activate BuyerNova Desktop. Choose a plan, check the order receipt, enter your activation pass and confirm the license on the intended computer."),
            activate_body,
            [licensing_schema, {"@type":"WebPage","name":purchase_title,"url":site_url+pfx+"/activate",
              "mainEntity":{"@id":licensing_schema["@id"]},
              "author":{"@id":site_url+"/#organization"}},
             {"@type":"BreadcrumbList","itemListElement":[
                {"@type":"ListItem","position":1,"name":"首页" if zh else "Home","item":site_url+(pfx or '/')},
                {"@type":"ListItem","position":2,"name":purchase_title,"item":site_url+pfx+"/activate"}]},
             tool_faq_schema(purchase_faqs)],
            active_nav="activate",
        )

        # Public release pages supply dates and files. Notes are short editorial summaries.
        releases = load_json("data/releases.json")
        if releases[0]["tag"] != f"v{dl['latestVersion']}" or releases[0]["date"] != dl["releaseDate"]:
            raise ValueError("Refresh release notes and download metadata together")
        release_url = dl["checksumsUrl"].split("/download/v", 1)[0]
        release_rows = "".join(
            f'<tr><th scope="row"><a href="{esc(release_url)}/tag/{esc(r["tag"])}">{esc(r["tag"])}</a></th>'
            f'<td><time datetime="{esc(r["date"])}">{esc(r["date"])}</time></td>'
            f'<td>{esc(r["zh" if zh else "en"])}</td></tr>'
            for r in releases
        )
        changelog_body = f"""
    <section class="section">
      <div class="container">
        <div class="section-head">
          <div class="eyebrow">{'桌面端 · 公开发行记录' if zh else 'Desktop releases'}</div>
          <h1>{'BuyerNova 官方版本演进日志 & 安装安全核验' if zh else 'Official Release Changelog & Installer Verification'}</h1>
          <p>{'在下载页选择适合电脑的安装包，用同一版的 SHA-256 清单逐字核对摘要。下表按 GitHub 公开发行时间排列，点击版本号可查当时的文件与日期。每条只摘录一项改动。旧版说明不能代表当前功能。' if zh else 'Choose the installer for your computer on the download page. Compare its SHA-256 digest with the checksum file for that same release. Select any version below to see its public files and publication date. Each row highlights one change. Older notes describe that release only.'}</p>
        </div>

        <section class="card" aria-labelledby="release-check">
          <h2 id="release-check">{'怎样核对安装包？' if zh else 'How do I check the installer?'}</h2>
          <ol>
            <li>{'选择准备安装的版本和系统。下载后先保留原文件名。' if zh else 'Choose the release and operating system. Keep the original filename.'}</li>
            <li>{'按下载页说明对原文件计算 SHA-256，Windows 用户要先核对 ZIP 文件。' if zh else 'Follow the download page to calculate SHA-256 for the original file. On Windows, check the ZIP before extraction.'}</li>
            <li>{'选择清单中对应文件的摘要逐字比对。若有差异，停止安装并核对版本和文件名。' if zh else 'Compare every character with the entry for that filename. If they differ, stop and check the release and file before installing.'}</li>
          </ol>
          <div class="bn-release-links">
            <a class="btn btn-primary btn-sm" href="{pfx}/download">{'下载和核对安装包' if zh else 'Download and verify'}</a>
            <a class="btn btn-secondary btn-sm" href="{esc(dl['checksumsUrl'])}">v{esc(dl["latestVersion"])} · SHA256SUMS.txt</a>
            <a href="{pfx}/docs/quickstart-installation-and-machine-code-activation">{'安装与激活指南' if zh else 'Installation guide'}</a>
            <a href="{pfx}/security">{'数据与安全说明' if zh else 'Data and security'}</a>
          </div>
        </section>
        <section class="card" style="margin-top:22px" aria-labelledby="release-history">
          <h2 id="release-history">{'可核对的桌面发行版' if zh else 'Published desktop builds'}</h2>
          <p>{'表中日期对应 GitHub 公开发布时间，按 UTC 显示。部分内部版本没有公开安装包。' if zh else 'Dates are the UTC publication dates on GitHub. The list includes builds with publicly available installers.'} <a href="{esc(release_url)}">{'查看原始发行页' if zh else 'Browse GitHub releases'}</a></p>
          <div class="bn-release-scroll" role="region" tabindex="0" aria-labelledby="release-history">
            <table class="bn-release-table">
              <caption>{'版本号链接至当时的安装包和校验清单，改动摘自版本记录。' if zh else 'Version links lead to the original packages and checksums. Highlights summarize the change history.'}</caption>
              <thead><tr>
                <th scope="col">{'版本' if zh else 'Release'}</th>
                <th scope="col">{'发布日期' if zh else 'Published'}</th>
                <th scope="col">{'改动摘要' if zh else 'Change'}</th>
              </tr></thead>
              <tbody>{release_rows}</tbody>
            </table>
          </div>
        </section>
      </div>








































































































































































































































    </section>"""

        write_page(
            "/changelog",
            zh,
            f"{'官方更新日志与安装包 SHA-256 安全校验' if zh else 'Release Changelog & SHA-256 Verification'} | {bname}",
            (
                "按日期查看 BuyerNova 桌面端公开版本和功能变化。更新前选定 macOS 或 Windows 安装包，按版本、文件名与对应的 SHA-256 校验值逐项核对。"
                if zh
                else "View BuyerNova desktop releases by date and check the SHA-256 digest of a macOS or Windows installer against the matching release."
            ),
            changelog_body,
            [software_schema],
            active_nav="changelog",
        )

        # 8. DOCS & PLAYBOOKS INDEX: /docs
        write_page(
            "/docs",
            zh,
            f"{'外贸小语种获客实战教程与官方安装文档' if zh else 'B2B Buyer Discovery Playbooks & Setup Docs'} | {bname}",
            (
                "按任务查找 BuyerNova 外贸指南。学习用本地语言核实海外公司、判断联系人、检查发件域名和买家工作时间，管理报价档案，并核对桌面版安装和备份。"
                if zh
                else "Find BuyerNova guides on company research, buyer roles, email checks, cross-border scheduling, CRM handoffs, quote records and local backups."
            ),
            guide_index(articles, zh, pfx, LASTMOD_TOKEN),
            [{"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                {"@type": "ListItem", "position": 2, "name": "实战教程" if zh else "Docs", "item": f"{site_url}{pfx}/docs"}
            ]}],
            active_nav="docs",
        )

        # 8B-TOOLS. One inventory drives the page and its structured data.
        copy_checker = f"""
        <section class="qec-section" id="email-copy-checker" data-zh="{'1' if zh else '0'}" aria-labelledby="qecTitle">
          <script type="module" src="/assets/email-quick.mjs?v={quick_version}"></script>
          <div class="qec-head">
            <div>
              <span class="card-badge">{'浏览器内文案检查' if zh else 'In-browser text review'}</span>
              <h2 id="qecTitle">{'检查邮件措辞和篇幅' if zh else 'Review an email draft'}</h2>
              <p>{'请使用脱敏的英文文案。浏览器在本页核对主题、篇幅、措辞、链接和问题，和详细页采用相同规则。分数仅供编辑参考。只有同意统计后，手动检查或导出才可能记录分数等汇总指标。' if zh else 'Use a redacted English draft. The browser applies the same five checks as the detailed editor. Scores guide editing. With analytics consent, a manual check or export can report summary metrics such as the score.'}</p>
            </div>
          </div>

          <div class="qec-grid">
            <div class="qec-panel">
              <div>
                <label class="qec-label" for="qecSubject">{'邮件主题行（Subject）' if zh else 'Email Subject Line'}</label>
                <input id="qecSubject" class="qec-input" type="text" autocomplete="off" maxlength="512" spellcheck="false" placeholder="{'例如 Travel set insert' if zh else 'Travel set insert'}" />
              </div>
              <div>
                <label class="qec-label" for="qecBody">{'开发信正文（Body）' if zh else 'Email Body'}</label>
                <textarea id="qecBody" class="qec-textarea" autocomplete="off" spellcheck="false" placeholder="{'请粘贴脱敏内容' if zh else 'Paste a redacted example'}"></textarea>
              </div>
              <div class="qec-btn-row">
                <button type="button" class="btn btn-primary btn-sm" id="qecAnalyzeBtn">🔍 {'检查文案' if zh else 'Analyze Copy'}</button>
                <button type="button" class="btn btn-secondary btn-sm" id="qecSampleBtn">🧪 {'试用问题示例' if zh else 'Try a flagged example'}</button>
                <button type="button" class="btn btn-secondary btn-sm" id="qecCleanBtn">✨ {'试用简短示例' if zh else 'Try a shorter example'}</button>
                <button type="button" class="btn btn-secondary btn-sm" id="qecRestore" hidden>{'恢复草稿' if zh else 'Restore draft'}</button>
                <button type="button" class="btn btn-secondary btn-sm" id="qecClear">{'清空' if zh else 'Clear draft'}</button>
              </div>
              <noscript><p>{'此检查需要 JavaScript。' if zh else 'This check needs JavaScript.'}</p></noscript>
            </div>

            <div class="qec-score-card" aria-live="polite">
              <div class="qec-score-top">
                <div class="qec-score-ring">
                  <span class="qec-score-num" id="qecScoreNum">--</span>
                  <span class="qec-score-max" id="qecScoreScale"></span>
                </div>
                <span class="qec-grade-pill" id="qecGradePill">{'等待输入开发信' if zh else 'Waiting for copy'}</span>
              </div>

              <div class="qec-metrics">
                <div class="qec-metric" id="qecMetricSpam">
                  <div class="qec-metric-label">{'促销措辞和全大写词' if zh else 'Promotion and capitals'}</div>
                  <div class="qec-metric-val">0</div>
                  <div class="qec-metric-sub">{'粘贴文案后立即扫描' if zh else 'Paste copy to scan'}</div>
                </div>
                <div class="qec-metric" id="qecMetricAi">
                  <div class="qec-metric-label">{'常见套话' if zh else 'Stock phrases'}</div>
                  <div class="qec-metric-val">0</div>
                  <div class="qec-metric-sub">{'仅供精简措辞，无法判断作者。' if zh else 'Editing cue only.'}</div>
                </div>
                <div class="qec-metric" id="qecMetricWords">
                  <div class="qec-metric-label">{'正文词数' if zh else 'Body word count'}</div>
                  <div class="qec-metric-val">0</div>
                  <div class="qec-metric-sub">{'篇幅以信息量为准。' if zh else 'Check the length against the purpose.'}</div>
                </div>
                <div class="qec-metric" id="qecMetricLinks">
                  <div class="qec-metric-label">{'链接和提问' if zh else 'Links and questions'}</div>
                  <div class="qec-metric-val">0</div>
                  <div class="qec-metric-sub">{'检查链接和正文问题。' if zh else 'Check links and questions.'}</div>
                </div>
              </div>

              <div class="qec-flags" id="qecFlags">
                <span class="qec-flag-chip ok">{'请先填入主题和正文。' if zh else 'Enter a subject and draft first.'}</span>
              </div>

              <div class="qec-btn-row">
                <button type="button" class="btn btn-primary btn-sm" id="qecExportPngBtn" disabled aria-describedby="qecExportHelp">🖼️ {'导出 PNG 摘要' if zh else 'Export summary PNG'}</button>
                <a class="btn btn-secondary btn-sm" href="{pfx}/tools/cold-email-deliverability-checker">{'打开独立工具 →' if zh else 'Open detailed copy checks →'}</a>
              </div>
              <p id="qecExportHelp">{'图片只含分数和复核标签，不含原文或网址。检查结果无法预测送达。' if zh else 'The image contains scores and review labels only. It omits the text and URLs. These checks cannot predict delivery.'}</p>
              <p class="qec-status" id="qecStatus" role="status"></p>

            </div>
          </div>
        </section>"""
        hub_title, hub_description, hub_body, hub_graph = build_tools(
            zh, site_url, asset_v, LASTMOD_TOKEN, copy_checker)
        write_page("/tools", zh, f"{hub_title} | {bname}", hub_description,
                   hub_body, hub_graph, active_nav="tools")

        # 8C. FREE INTERACTIVE TOOL: /tools/domain-health-checker
        tool_url = f"{site_url}{pfx}/tools/domain-health-checker"
        tool_title, tool_desc, tool_faqs, tool_intro, tool_guide = dns_content(zh, pfx, LASTMOD_TOKEN)
        tool_schemas = [
            {"@type": "WebApplication", "@id": tool_url+"#app", "name":tool_title,
             "url":tool_url, "applicationCategory":"BusinessApplication", "operatingSystem":"Web",
             "offers":{"@type":"Offer", "price":"0", "priceCurrency":"USD"},
             "isAccessibleForFree":True, "publisher":{"@id":site_url+"/#organization"},
             "author":{"@id":site_url+"/#organization"}, "description":tool_desc, "inLanguage":"zh-CN" if zh else "en"},
            {"@type":"BreadcrumbList","itemListElement":[
                {"@type":"ListItem","position":1,"name":"首页" if zh else "Home","item":site_url+(pfx or '/')},
                {"@type":"ListItem","position":2,"name":"免费工具" if zh else "Free Tools","item":site_url+pfx+"/tools"},
                {"@type":"ListItem","position":3,"name":tool_title,"item":tool_url}]},
            tool_faq_schema(tool_faqs),
        ]
        tool_body = f"""
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/tools">{'免费工具' if zh else 'Free Tools'}</a> / {'域名邮箱健康体检' if zh else 'Domain Email Health Checker'}</p>
        <div class="tool-switcher" role="navigation" aria-label="{'免费外贸送达率工具切换' if zh else 'Free deliverability tools'}">
          <a class="tool-switch-tab" href="{pfx}/tools">🧰 {'全部工具' if zh else 'All Tools'}</a>
          <a class="tool-switch-tab active" href="{pfx}/tools/domain-health-checker">🛡️ {'1. 域名 DNS 体检' if zh else '1. DNS Health Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/mx-smtp-mailbox-verifier">📬 {'2. 买家 MX/Null-MX' if zh else '2. MX & Null-MX Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/cold-email-deliverability-checker">✍️ {'3. 开发信文案体检' if zh else '3. Email Copy Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/spf-dmarc-record-generator">⚙️ {'4. SPF/DMARC 生成器' if zh else '4. SPF/DMARC Generator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/ramp-up-calculator">📈 {'5. 安全养号计算器' if zh else '5. Ramp-Up Calculator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/export-quote-fob-cif-calculator">🚢 {'6. FOB/CIF 报价计算器' if zh else '6. FOB/CIF Quote Calc'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/send-time-window-planner">🌍 {'7. 跨时区发信排期' if zh else '7. Send-Time Planner'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/container-cbm-load-calculator">📦 {'8. 集装箱 CBM 测算' if zh else '8. Container CBM Calc'}</a>
        </div>
        {tool_intro}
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
            <div class="tool-inline-cta" style="margin-top:16px">
              <span>{'需要在本机批量核验 500 至 5,000 个候选买家域名、无需将客户名单导入第三方托管 SaaS 数据库？可在 BuyerNova 桌面端本地运行 MX/SPF/DMARC 批量检查，并按 60 秒网络审计自查指南核实外发请求。' if zh else 'Need to audit 500 to 5,000 prospect domains locally without uploading your buyer CSV to a hosted SaaS database? Run batch MX, SPF, and DMARC checks in BuyerNova Desktop and inspect outbound network traffic in 60 seconds.'}</span>
              <span style="display:inline-flex;flex-wrap:wrap;gap:12px;align-items:center">
                <a class="tool-inline-cta-link" href="{pfx}/download">{'下载 BuyerNova 桌面版 →' if zh else 'Download BuyerNova Desktop →'}</a>
                <a class="tool-inline-cta-link" style="color:var(--ink-2)" href="{pfx}/docs/verify-buyernova-local-first-privacy-network-audit">{'60 秒本地网络请求审计 →' if zh else '60-Second Network Audit Guide →'}</a>
              </span>
            </div>
          </div>
          <p class="dt-small">{'只输入您管理的公开域名。本站通过 Cloudflare 查询域名，不需要邮箱密码或邮件原文。' if zh else 'Enter a public domain you manage. The site queries Cloudflare for the domain. No password or message content is required.'}</p>
        </div>
        {tool_guide}
        {request_form(zh, "dhc")}
        <script type="module" src="/assets/review-plan.mjs?v={asset_v['review-plan.mjs']}"></script>
        <div class="dhc-shell" id="bnReviewPreview" data-zh="{'1' if zh else '0'}" style="margin-top:26px">
          <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:14px;flex-wrap:wrap;margin-bottom:18px">
            <div>
              <h2>{'工作量算例与排期预览' if zh else 'Worked example and review schedule'}</h2>
              <p>{'每周按五个工作日估算安排复核所需的时间。单箱最高按每天 120 条计算，实际额度还取决于邮箱服务商、暂停状态和团队规则。' if zh else 'Estimate review time with five working days per week. This preview caps the calculation at 120 records per mailbox per day. Provider limits, holds and team policies still apply.'}</p>
            </div>
          </div>
          <div class="dhc-calc-controls">
            <div class="dhc-field">
              <label for="rampStart">{'首周单箱每日复核上限' if zh else 'First-week daily review cap per mailbox'}</label>
              <input disabled id="rampStart" type="number" min="5" max="100" value="30">
            </div>
            <div class="dhc-field">
              <label for="rampStep">{'每周计划增量（封/天）' if zh else 'Weekly Step (+emails/day)'}</label>
              <input disabled id="rampStep" type="number" min="0" max="30" value="10">
            </div>
            <div class="dhc-field">
              <label for="rampBoxes">{'企业发件邮箱数量' if zh else 'Sender Mailboxes'}</label>
              <input disabled id="rampBoxes" type="number" min="1" max="20" value="1">
            </div>
            <div class="dhc-field">
              <label for="rampWeeks">{'测算周期（周）' if zh else 'Planning window (weeks)'}</label>
              <select disabled id="rampWeeks">
                <option value="4" selected>{'4 周' if zh else '4 weeks'}</option>
                <option value="6">{'6 周' if zh else '6 weeks'}</option>
                <option value="8">{'8 周（全新域名）' if zh else '8 weeks (Brand-new domain)'}</option>
              </select>
            </div>
          </div>
          <div class="dhc-table-wrap" tabindex="0" role="region" aria-label="{'每周工作量' if zh else 'Weekly workload'}">
            <table class="dhc-table">
              <thead>
                <tr>
                  <th>{'周期' if zh else 'Week'}</th>
                  <th>{'单箱每天' if zh else 'Per mailbox/day'}</th>
                  <th>{'团队每天' if zh else 'Team/day'}</th>
                  <th>{'团队每周' if zh else 'Team/week'}</th>
                  <th>{'单箱每周复核量' if zh else 'Reviews per mailbox per week'}</th>
                </tr>
              </thead>
              <tbody id="rampTableBody"></tbody>
            </table>
          </div>
          <p role="status" id="rampSummary" style="margin:14px 0 0;font-size:13.5px;color:var(--ink-2)">{'启用 JavaScript 即可计算。' if zh else 'Enable JavaScript to calculate.'}</p>
        </div>

        <div class="dhc-card" style="margin-top:20px;border-left:4px solid var(--accent,#2563eb)">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:18px;flex-wrap:wrap">
            <img src="/assets/screenshots-webp/app-deliverability-640.webp" alt="{'BuyerNova 桌面端批量送达率体检界面' if zh else 'BuyerNova Desktop batch deliverability and local CRM interface'}" width="320" height="200" loading="lazy" decoding="async" style="border-radius:10px;border:1px solid rgba(148,163,184,0.22);max-width:260px;height:auto;flex:0 0 auto">
            <div style="flex:1 1 320px">
              <h2 style="margin:0 0 6px;font-size:19px">{'需要批量体检发件域名并把客户资料留在本地？' if zh else 'Need Bulk Domain Checks and Local-First Credential Privacy?'}</h2>
              <p style="margin:0 0 12px;font-size:14px;color:var(--ink-2)">{'网页工具适合单次快速排查；BuyerNova 桌面端在您的 macOS / Windows 本机运行批量 MX、SPF、DMARC 体检、买家发现与邮件跟进，无需把客户名单或发件凭据上传至第三方云端。' if zh else 'This web checker handles single-domain spot checks. BuyerNova Desktop runs batch MX, SPF, and DMARC checks, buyer discovery, and local CRM outreach directly on your macOS or Windows machine so prospect lists and mail credentials stay on your own disk.'}</p>
              <div style="display:flex;gap:10px;flex-wrap:wrap">
                <a class="btn btn-primary" href="{pfx}/download">{'免费下载 BuyerNova 桌面端' if zh else 'Download BuyerNova Desktop'}</a>
                <a class="btn btn-secondary" href="{pfx}/activate?plan=trial">{'¥39 体验 24h 试用卡' if zh else 'Try 24-Hour Pass ($9)'}</a>
                <a class="btn btn-secondary" href="{pfx}/pricing">{'查看一次性买断方案' if zh else 'See One-Time License Pricing'}</a>
              </div>
            </div>
          </div>
        </div>

        {faq_block(tool_faqs, zh)}
      </div>
    </section>"""
        write_page("/tools/domain-health-checker",zh,
                   (f"{tool_title} | {bname}" if zh else f"Domain Email Health Checker for MX, SPF, DKIM and DMARC | {bname}"),tool_desc,tool_body,tool_schemas,active_nav="tools")

        # 8C-2. FREE INTERACTIVE TOOL: /tools/mx-smtp-mailbox-verifier
        from lib.mx_verifier_page import build_mx_verifier_page
        mxv_title, mxv_desc, mxv_body, mxv_schemas = build_mx_verifier_page(
            zh, site_url, mx_bundle_href, request_form(zh, "mxv"), LASTMOD_TOKEN
        )
        write_page(
            "/tools/mx-smtp-mailbox-verifier",
            zh,
            mxv_title,
            mxv_desc,
            mxv_body,
            mxv_schemas,
            active_nav="tools",
        )

        # 8D. FREE INTERACTIVE TOOL #2: /tools/cold-email-deliverability-checker
        ecc_url = f"{site_url}{pfx}/tools/cold-email-deliverability-checker"
        ecc_faqs = (
            [
                (
                    "文案分数能预测送达率吗？",
                    "不能。分数反映文字和格式规则。发件域名认证、收件方过滤、历史投诉和对方的订阅状态要分别核对。",
                ),
                (
                    "字数提示适合哪些场景？",
                    "这里的字数和短语提示主要针对英文首次联系邮件。中日韩文本按字符粗估，不代表当地阅读习惯。应根据项目语境判断是否值得补充细节。",
                ),
                (
                    "检查文案时哪些数据会离开页面？",
                    "本页在浏览器中检查主题、正文和 SPF 文本。请先去掉真实姓名、地址、报价和签名。同意统计并主动运行文案检查时，可记录评分、触发项数与词数。资料申请表单另行提交。",
                ),
                (
                    "可以根据称呼确认买家身份吗？",
                    "不能。核对联系人和实际负责品类。无法确认姓名时用公司团队称呼，不要从邮箱前缀猜姓名。公开邮箱也不能代替联系依据。",
                ),
                (
                    "SPF 文本能证明已设置一键退订吗？",
                    "SPF 和退订使用不同证据。文本计数没有展开嵌套策略。按适用规则查已收到的邮件原文、退订头、DKIM 签名与实际停联处理。",
                ),
            ]
            if zh
            else [
                (
                    "Does the score predict delivery?",
                    "No. The score reflects wording and formatting. Check authentication, recipient filtering, prior complaints and subscription status separately.",
                ),
                (
                    "How should I use the length guidance?",
                    "The checks focus on English first-contact drafts. Counts for Chinese, Japanese and Korean text are approximate. Keep details that help the reader evaluate the proposal.",
                ),
                (
                    "What data leaves the page during a review?",
                    "The browser checks the subject, body and SPF text. Remove names, addresses, prices and signatures first. With consent, a manual draft check can report the score, trigger count and word count. The resource form submits separately.",
                ),
                (
                    "Does a greeting establish buyer identity?",
                    "No. Verify the contact and category. Use a company team greeting if a name is unknown. A mailbox prefix cannot identify a person or establish a basis for contact.",
                ),
                (
                    "Can SPF verify one-click unsubscribe?",
                    "SPF and unsubscribe handling need different evidence. This counter leaves nested records unevaluated. Review the received headers, DKIM signature and suppression handling under the applicable rules.",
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
                "name": "BuyerNova 外贸开发信文案检查" if zh else "BuyerNova Cold Email Copy Review",
                "url": ecc_url,
                "applicationCategory": "BusinessApplication",
                "operatingSystem": "Web",
                "isAccessibleForFree": True,
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "publisher": {"@id": f"{site_url}#org"},
                "description": (
                    "在浏览器中检查外贸开发信的主题、长度、措辞、链接和下一步问题。用去掉联系人和报价的例文观察修改前后的评分差异，发送前再人工复核。分数不能预判收件箱位置。"
                    if zh
                    else "Review a redacted B2B email draft in your browser. Inspect subject, length, phrases, links and next steps. A content score cannot predict inbox placement."
                ),
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": f"{site_url}{pfx or '/'}"},
                    {"@type": "ListItem", "position": 2, "name": "免费工具" if zh else "Free Tools", "item": f"{site_url}{pfx}/tools"},
                    {"@type": "ListItem", "position": 3, "name": "开发信文案检查" if zh else "Cold Email Deliverability Checker", "item": ecc_url},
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
          <a class="tool-switch-tab" href="{pfx}/tools/mx-smtp-mailbox-verifier">📬 {'2. 买家 MX/Null-MX' if zh else '2. MX & Null-MX Check'}</a>
          <a class="tool-switch-tab active" href="{pfx}/tools/cold-email-deliverability-checker">✍️ {'3. 开发信文案体检' if zh else '3. Email Copy Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/spf-dmarc-record-generator">⚙️ {'4. SPF/DMARC 生成器' if zh else '4. SPF/DMARC Generator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/ramp-up-calculator">📈 {'5. 安全养号计算器' if zh else '5. Ramp-Up Calculator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/export-quote-fob-cif-calculator">🚢 {'6. FOB/CIF 报价计算器' if zh else '6. FOB/CIF Quote Calc'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/send-time-window-planner">🌍 {'7. 跨时区发信排期' if zh else '7. Send-Time Planner'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/container-cbm-load-calculator">📦 {'8. 集装箱 CBM 测算' if zh else '8. Container CBM Calc'}</a>
        </div>
        <div class="section-head" style="text-align:left;max-width:880px;margin:0 0 26px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'浏览器工具 · 检查英文初次联系邮件' if zh else 'Browser tool · First-contact drafts'}</div>
          <h1 style="font-size:clamp(30px,4.5vw,48px);line-height:1.12;margin:0 0 14px">{'外贸开发信文案与垃圾词检查' if zh else 'B2B Cold Email Copy and Spam Phrase Checker'}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px">{'检查英文初次联系邮件的主题、篇幅、措辞、链接与问题。先删除真实姓名、地址、报价和签名。分数用于比较修改前后的文案，无法预测邮件送达、进入收件箱或获得回复的概率。' if zh else 'Review an English first-contact draft for its subject, length, wording, links and question. Remove real names, addresses, prices and signatures first. The score helps compare revisions. It cannot predict delivery, inbox placement or replies.'}</p>
        </div>

        <div class="dhc-shell" id="bnEmailChecker" data-zh="{'1' if zh else '0'}">
          <script type="module" src="/assets/email-review.mjs?v={mail_version}"></script>
          <noscript><p>{'请启用脚本使用实时文案检查。也可参照常见问题人工核对。' if zh else 'Enable scripts for live copy checks or use the questions below for a manual review.'}</p></noscript>
          <div class="ecc-presets">
            <div class="ecc-preset-group">
              <span style="font-size:13px;color:var(--muted);font-weight:600">{'虚构场景 · 蜡烛与旅行罐套装' if zh else 'Fictional example · Candle and travel tin set'}</span>
              <button type="button" class="ecc-preset-btn risky" data-ecc-preset="risky">⚠️ {'促销词过多的示例' if zh else 'Promotional example'}</button>
              <button type="button" class="ecc-preset-btn" data-ecc-preset="clean">✅ {'讨论礼盒内托的示例' if zh else 'Gift insert example'}</button>
            </div>
            <button type="button" id="eccRestore" hidden>{'恢复我的文案' if zh else 'Restore draft'}</button>
            <button type="button" id="eccClearBtn" class="ecc-preset-btn">🧹 {'清空输入' if zh else 'Clear'}</button>
          </div>

          <div class="ecc-editor">
            <div>
              <label for="eccSubject" class="ecc-label">
                <span>{'邮件主题行（Subject Line）' if zh else 'Subject Line'}</span>
                <span id="eccSubjectMeta" class="ecc-label-hint"></span>
              </label>
              <input id="eccSubject" class="ecc-input" type="text" spellcheck="false" autocomplete="off" placeholder="{'例如 Insert for the travel set' if zh else 'Example — Insert for the travel set'}">
            </div>
            <div>
              <label for="eccBody" class="ecc-label">
                <span>{'开发信正文（Email Body）' if zh else 'Email Body'}</span>
                <span id="eccBodyMeta" class="ecc-label-hint"></span>
              </label>
              <textarea id="eccBody" class="ecc-textarea" spellcheck="false" autocomplete="off" placeholder="{'在此粘贴您的首封 B2B 外贸开发信正文…' if zh else 'Paste your first-touch B2B cold email draft here...'}"></textarea>
            </div>
            <div class="ecc-actions">
              <span style="font-size:12.5px;color:var(--muted)">🔒 {'正文和 SPF 文本在本页分析。同意统计后，点击诊断可记录评分等汇总信息。' if zh else 'Copy and SPF text are checked on this page. With analytics consent, a diagnostic click can report summary metrics such as the score.'}</span>
              <button type="button" id="eccAnalyzeBtn" class="btn btn-primary btn-sm">{'检查文案' if zh else 'Review draft'}</button>
            </div>
          </div>

          <div id="eccResults" class="dhc-results">
            <div class="dhc-score-banner">
              <div class="dhc-score-left">
                <div id="eccScoreRing" class="dhc-score-ring">0</div>
                <div>
                  <h2 id="eccScoreTitle" aria-live="polite" style="margin:0 0 4px;font-size:20px"></h2>
                  <p id="eccScoreSub" style="margin:0;font-size:13.5px;color:var(--muted)"></p>
                </div>
              </div>
              <button type="button" id="eccCopyReport" class="btn btn-secondary btn-sm">📋 {'复制评分摘要' if zh else 'Copy Score Summary'}</button>
            </div>

            <div id="eccMetrics" class="ecc-metrics-strip"></div>
            <div id="eccRules" class="ecc-rules-grid"></div>

            <div class="ecc-preview-box">
              <div class="dhc-check-head">
                <h2 class="dhc-check-title">🔍 {'高风险短语与链接高亮预览' if zh else 'Highlighted Risky Phrases & Links'}</h2>
                <span style="font-size:12px;color:var(--muted)">{'红色标记处建议优先改写' if zh else 'Rewrite highlighted text before sending'}</span>
              </div>
              <div id="eccTriggerTags" class="ecc-trigger-tags"></div>
              <div id="eccPreview" class="ecc-preview-text"></div>
            </div>

            <div class="ecc-checklist">
              <h3 class="dhc-check-title">✅ {'实时优化清单（Pass / Warn / Fix）' if zh else 'Live Pass / Warn / Fix Checklist'}</h3>
              <ul id="eccChecklist" class="ecc-check-items"></ul>
              <div class="tool-inline-cta" style="margin-top:14px">
                <span>{'需要在本机批量核验 500 至 5,000 个候选买家域名、无需将客户名单导入第三方托管 SaaS 数据库？在 BuyerNova 桌面端本地运行 MX/SPF/DMARC 批量检查，并按 60 秒本地网络请求审计指南自查。' if zh else 'Need to audit 500 to 5,000 prospect domains locally without uploading your buyer CSV to a hosted SaaS database? Run batch MX, SPF, and DMARC checks in BuyerNova Desktop and inspect outbound traffic in 60 seconds.'}</span>
                <span style="display:inline-flex;flex-wrap:wrap;gap:12px;align-items:center">
                  <a class="tool-inline-cta-link" id="eccResultDownload" href="{pfx}/download" style="display:inline-block;max-width:100%;white-space:normal;overflow-wrap:anywhere;text-decoration:underline;text-underline-offset:3px">{'下载 BuyerNova 桌面版 →' if zh else 'Download BuyerNova Desktop →'}</a>
                  <a class="tool-inline-cta-link" style="color:var(--ink-2)" href="{pfx}/docs/verify-buyernova-local-first-privacy-network-audit">{'60 秒网络审计自查 →' if zh else '60-Second Network Audit →'}</a>
                </span>
              </div>
            </div>

          </div>
          <div class="ecc-checklist" id="eccSpfReview" style="margin-top:14px">
              <h2 class="dhc-check-title">🛡️ {'检查一条 SPF 记录的直接项' if zh else 'Review one SPF record'}</h2>
              <p id="eccSpfHelp" style="margin:6px 0 10px;font-size:14px;color:var(--ink-2)">{'粘贴一条已合并分段的公开 TXT 值。页面只解析输入的文本，不查询 DNS。' if zh else 'Paste one public TXT value with its segments joined. This review reads the text on this page without querying DNS.'}
                <a href="https://www.rfc-editor.org/rfc/rfc7208.html#section-4.6.4" style="color:#076550;text-decoration:underline">RFC 7208</a>
                {'限制一次 SPF 求值路径中需要查询 DNS 的项，最多十项，包括经过的嵌套记录。较小的直接项数也可能超限。' if zh else 'limits DNS-query terms to ten on the evaluated path, including nested policies. A short record can still exceed that budget.'}<!-- kb:BN-F-0224 --></p>
              <label for="eccSpfInput" style="display:block;font-size:14px;font-weight:600;margin-bottom:6px">{'SPF 记录文本' if zh else 'SPF TXT value'}</label>
              <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
                <textarea id="eccSpfInput" class="ecc-input" spellcheck="false" aria-describedby="eccSpfHelp" autocomplete="off" autocapitalize="none" rows="2" dir="ltr" style="flex:1 1 360px;min-width:0;width:100%;height:auto;line-height:1.5;resize:vertical;overflow-wrap:anywhere;font-family:monospace;font-size:16px" placeholder="v=spf1 include:_spf.example.org ~all" disabled></textarea>
                <button type="button" id="eccSpfCheckBtn" class="btn btn-secondary btn-sm" disabled>{'检查直接项' if zh else 'Review terms'}</button>
              </div>
              <p id="eccSpfResult" style="margin:8px 0 0;font-size:13px;color:var(--ink-2)" aria-live="polite"></p>
              <noscript><p>{'请启用 JavaScript 进行本地文本检查，或参照上方标准核对。' if zh else 'Enable JavaScript for the local check or consult the standard above.'}</p></noscript>
              <script type="module" src="/assets/spf-review.mjs?v={asset_v['spf-review.mjs']}"></script>
              <details id="eccHeaders" class="ecc-headers" style="overflow-wrap:anywhere;font-size:15px;margin-top:16px">
                <summary style="cursor:pointer;padding:10px 0;font-weight:650">{'用脱敏样例检查一键退订邮件头' if zh else 'Check one-click headers on a redacted sample'}</summary>
                <p>{'SPF 不包含退订设置。对于要支持一键退订的邮件，请在本机打开已收到的测试邮件原文，核对以下内容。不要粘贴收件人专属链接。' if zh else 'SPF contains no unsubscribe settings. When one-click unsubscribe applies, open a received test message locally and inspect the original headers. Keep recipient-specific URLs private.'}</p>
                <ul style="padding-inline-start:1.25em;margin-block:12px;display:grid;gap:8px">
                  <li><code>List-Unsubscribe</code>{' 含一个 HTTPS 退订地址。' if zh else ' contains one HTTPS unsubscribe URL.'}</li>
                  <li><code>List-Unsubscribe-Post</code>{' 的值为 ' if zh else ' has the value '}<code>List-Unsubscribe=One-Click</code>{'。' if zh else '.'}</li>
                  <li>{'一份有效的 DKIM 签名同时覆盖这两个邮件头。还需分别核对退订处理、停联记录和邮箱服务商要求。' if zh else 'A valid DKIM signature covers both headers. Review the handling of requests, suppression list and mailbox provider requirements separately.'}</li>
                </ul>
                <section aria-labelledby="eccHeaderLabel" style="margin:14px 0;padding:16px;background:var(--bg);border:1px solid var(--line);border-radius:12px">
                  <label id="eccHeaderLabel" for="eccHeaderText" style="font-weight:650">{'脱敏测试邮件头' if zh else 'Redacted test headers'}</label>
                  <p id="eccHeaderHelp" style="font-size:14px;line-height:1.55;margin:6px 0 12px">{'只留上面两个退订字段。可附 DKIM-Signature 行，仅保留 h= 清单。用 example.org 和 REDACTED 替换真实地址与参数。请勿粘贴整封邮件。本页不保存输入，也不会访问链接或执行退订。' if zh else 'Keep only the two list fields above. An optional DKIM-Signature line can contain just the h= list. Replace real addresses and tokens with example.org and REDACTED. Leave out the message body. This page does not save the input, follow the link or unsubscribe anyone.'}</p>
                  <textarea id="eccHeaderText" aria-describedby="eccHeaderHelp" class="ecc-input" spellcheck="false" autocomplete="off" autocorrect="off" autocapitalize="none" dir="ltr" rows="5" disabled style="width:100%;box-sizing:border-box;height:auto;line-height:1.55;font-family:monospace;font-size:16px;resize:vertical;overflow-wrap:anywhere"></textarea>
                  <div style="display:flex;flex-wrap:wrap;gap:8px;max-width:460px;margin:10px 0">
                    <button class="btn btn-primary btn-sm" type="button" id="eccHeaderCheck" disabled style="flex:1 1 180px;padding-inline:10px;white-space:normal;min-height:44px;justify-content:center">{'检查邮件头' if zh else 'Check'}</button>
                    <button class="btn btn-secondary btn-sm" type="button" id="eccHeaderDemo" disabled style="flex:1 1 95px;padding-inline:10px;white-space:normal;min-height:44px;justify-content:center">{'查看示例' if zh else 'Example'}</button>
                    <button class="btn btn-secondary btn-sm" type="button" id="eccHeaderClear" disabled style="flex:1 1 74px;padding-inline:10px;white-space:normal;min-height:44px;justify-content:center">{'清空' if zh else 'Clear'}</button>
                  </div>
                  <div id="eccHeaderReport" hidden style="padding:12px 0 2px;border-top:1px solid var(--line)">
                    <ul id="eccHeaderOutput" aria-live="polite" aria-atomic="true" style="padding-inline-start:1.3em;line-height:1.55;margin:14px 0"></ul>
                  </div>
                </section>
                <script type="module" src="/assets/header-review.mjs?v={asset_v['header-review.mjs']}"></script>
                <a href="https://www.rfc-editor.org/rfc/rfc8058" style="color:#076550;text-decoration:underline">RFC 8058</a>
                · <a href="https://support.google.com/a/answer/81126" style="color:#076550;text-decoration:underline">{'Google 发件人指南' if zh else 'Google sender guidelines'}</a>
                · <a href="{pfx}/docs/spf-10-dns-lookup-limit-rfc-8058-one-click-unsubscribe-guide" style="color:#076550;text-decoration:underline">{'SPF 10 次上限与一键退订配置手册' if zh else 'SPF 10-lookup & RFC 8058 setup guide'}</a>
              </details>
            </div>
          <div class="tool-inline-cta">
            <span>{'核对公司、实际发件账号和停联记录。地址验证和文案检查都无法预测邮件是否进箱。' if zh else 'Check the company, sender and suppression list. Address and copy reviews cannot predict inbox placement.'}</span>
            <span style="display:inline-flex;flex-wrap:wrap;gap:12px;align-items:center">
              <a class="tool-inline-cta-link" id="eccHeaderDownload" href="{pfx}/download">{'下载 BuyerNova 桌面版 →' if zh else 'Download BuyerNova →'}</a>
              <a class="tool-inline-cta-link" style="color:var(--ink-2)" href="{pfx}/activate?plan=trial">{'¥39 试用 24h 体验卡 →' if zh else 'Try 24h Pass ($9) →'}</a>
            </span>
          </div>
          {request_form(zh, "ecc")}







        </div>

        <div class="dhc-cta-box">
          <div style="display:flex;gap:20px;align-items:center;flex-wrap:wrap">
            <img src="/assets/screenshots-webp/app-deliverability-640.webp" alt="{'BuyerNova 桌面端送达率与本地 CRM 实拍' if zh else 'BuyerNova Desktop deliverability and local CRM screenshot'}" width="320" height="200" loading="lazy" decoding="async" style="border-radius:10px;border:1px solid rgba(148,163,184,0.22);max-width:250px;height:auto;flex:0 0 auto">
            <div style="flex:1 1 420px">
              <span class="card-badge">{'⚡ 本地优先 B2B 买家研究与外贸 CRM' if zh else '⚡ LOCAL-FIRST B2B BUYER RESEARCH & EXPORT CRM'}</span>
              <h2 style="margin:10px 0 8px;font-size:24px">{'单封文案排查完，如何在不泄露客户名单的前提下批量稳态外发？' if zh else 'Copy Cleared. Now Run Batch Domain Verification and Private Local Outreach.'}</h2>
              <p style="margin:0 0 18px;color:var(--ink-2);max-width:800px">{'大多数外贸团队把发件凭据和买家清单上传到云端群发 SaaS，结果账号关联、退信率失控。BuyerNova 把买家搜索、MX/SPF/DMARC 体检、30 封/天阶梯养号与本地 CRM 全部装在你的 Mac 或 Windows 电脑硬盘里，一次性买断无月费。如需协助，请联系 support@buyernova.com。<!-- kb:BN-F-0003 BN-F-0209 -->' if zh else 'Most export teams upload buyer lists and mailbox credentials to cloud sequencers, then lose sender reputation to unverified domains. BuyerNova runs buyer discovery, batch MX/SPF/DMARC checks, conservative daily ramp-up caps, and your full CRM locally on your Mac or Windows disk with a one-time license. Contact support@buyernova.com for help.<!-- kb:BN-F-0003 BN-F-0209 -->'}</p>
            </div>
          </div>
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <a class="btn btn-primary" href="{pfx}/download">⬇️ {'免费下载 BuyerNova 桌面版' if zh else 'Download BuyerNova Desktop'}</a>
            <a class="btn btn-secondary" href="{pfx}/activate?plan=trial">⚡ {'¥39 试用 24h 体验卡 →' if zh else 'Try 24-Hour Pass ($9) →'}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'一次性买断价格 →' if zh else 'One-Time License Pricing →'}</a>
            <a class="btn btn-secondary" href="{pfx}/tools/domain-health-checker">🛡️ {'免费检测域名 DNS →' if zh else 'Check Domain DNS Health →'}</a>
          </div>
          <p style="margin:14px 0 0;font-size:12.5px;color:var(--muted)">{'配套实战教程：' if zh else 'Related technical playbooks: '}<a href="{pfx}/docs/spf-10-dns-lookup-limit-rfc-8058-one-click-unsubscribe-guide">{'SPF 十次查询上限与 RFC 8058 一键退订配置指南' if zh else 'SPF 10 DNS Lookup Limit & RFC 8058 Setup Guide'}</a> · <a href="{pfx}/tools/mx-smtp-mailbox-verifier">{'买家域名 MX 与 Null-MX 在线检测' if zh else 'MX & Null-MX Domain Verifier'}</a> · <a href="{pfx}/docs/handle-b2b-export-price-objections-without-discounting-guide">{'海外买家嫌报价太高不降价回复指南' if zh else 'Handle B2B Export Price Objections Without Discounting'}</a> · <a href="{pfx}/docs/win-back-dormant-b2b-export-buyers-follow-up-guide">{'老客户激活与 A/B/C 选择题跟进手册' if zh else 'Dormant Buyer A/B/C Win-Back Playbook'}</a> · <a href="{pfx}/docs/filter-generic-role-inboxes-find-b2b-decision-makers-guide">{'过滤泛用客服信箱与定位 B2B 决策人指南' if zh else 'Filter Generic Role Inboxes & Find B2B Decision-Makers'}</a> · <a href="{pfx}/docs/hard-bounce-vs-soft-bounce-cold-email-5-percent-rule">{'硬退信、软退信与暂停条件' if zh else 'Hard and soft bounces and when to pause'}</a> · <a href="{pfx}/docs/cold-email-out-of-office-reply-handling">{'开发信遇到自动回复（OOO）如何专业跟进' if zh else 'Cold Email Out-of-Office (OOO) Reply Handling'}</a></p>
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
                f"免费外贸开发信文案与垃圾词检查工具 | {bname}"
                if zh
                else f"Cold Email Copy and Spam Phrase Checker | {bname}"
            ),
            (
                "在浏览器内检查外贸开发信的主题、篇幅、促销词、链接和问题。核对遗漏的模板占位符，查看虚构的礼盒包装示例，对照 SPF 直接项与邮件头分开检查发送设置。"
                if zh
                else "Review a cold email draft for unfinished placeholders, wording, length, links and questions. Check SPF text and one-click headers separately."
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
                    "同一个域名能放两条 SPF 记录吗？",
                    "一个主机名只能有一条 SPF 记录。请先导出现有记录，核对仍在使用的发件服务、IP、验证机制和策略。需要修改时合并到同一条 TXT，保留无关的验证记录。",
                ),
                (
                    "为什么只看 SPF 草稿的 include 数量还不够？",
                    "一次 SPF 评估需要计入实际经过的嵌套查询项。生成器只统计直接 include。请按下方 RFC 说明复核所有授权来源及查找路径。",
                ),
                (
                    "SPF 应该选 ~all（软拒绝）还是 -all（硬拒绝），DMARC 应该先选哪个策略？",
                    "~all 表示软失败，-all 表示失败。DMARC 的 p=none 不请求处置失败邮件。保留已验证的现行策略，先核对发件来源及域名对齐。RFC 9989 已移除 pct，旧比例不能直接沿用。",
                ),
                (
                    "发布后怎样核对 SPF 和 DMARC？",
                    "核对权威 DNS 的返回值、记录主机名和缓存时间。域名体检页需要手动启动查询，只能反映当次解析结果。再从各合法发件系统发送自有测试邮件，在邮件头核对 SPF、DKIM 和 DMARC 对齐。",
                ),
            ]
            if zh
            else [
                (
                    "Can I publish two separate v=spf1 TXT records on the same domain?",
                    "Keep one SPF record per host name. Export the current record, check active services and IPs, and review any existing mechanisms and policy. Merge into a single TXT record and preserve unrelated verification records.",
                ),
                (
                    "Why is the direct include count insufficient?",
                    "SPF evaluation can reach nested records and other DNS-causing terms. This generator only counts direct includes. Check the full paths and all authorized senders using the linked standard.",
                ),
                (
                    "Should I pick ~all or -all for SPF, and which DMARC policy should I start with?",
                    "~all signals a soft failure and -all a failure. DMARC p=none requests no enforcement. Keep established policies until you review sources and alignment. RFC 9989 removed pct. Do not translate a partial policy into full enforcement automatically.",
                ),
                (
                    "How do I verify my new SPF and DMARC records are live?",
                    "Compare authoritative answers, host names and TTL. Start a lookup manually on the domain checker to see a resolver snapshot. Then check SPF, DKIM and DMARC alignment in the headers of test messages from each legitimate system to a mailbox you control.",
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
                    "在浏览器里生成 SPF 和 DMARC 草稿，区分飞书和 Lark、微软全球商业版和世纪互联。检查直接 include 项与格式，复核域名和现行策略后再发布。"
                    if zh
                    else "Draft SPF and DMARC records locally, compare provider and region settings, and count direct includes. Review existing policies before publishing."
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
          <a class="tool-switch-tab" href="{pfx}/tools/ramp-up-calculator">📈 {'4. 发件节奏复核' if zh else '4. Sending plan'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/export-quote-fob-cif-calculator">🚢 {'5. FOB/CIF 报价计算器' if zh else '5. FOB/CIF Quote Calc'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/send-time-window-planner">🌍 {'6. 跨时区发信排期' if zh else '6. Send-Time Planner'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/container-cbm-load-calculator">📦 {'7. 集装箱 CBM 测算' if zh else '7. Container CBM Calc'}</a>
        </div>
        <div class="section-head" style="text-align:left;max-width:880px;margin:0 0 26px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'在浏览器生成草稿 · DNS 校验另行启动' if zh else 'Draft in your browser · Start DNS checks separately'}</div>
          <h1 style="font-size:clamp(30px,4.5vw,48px);line-height:1.12;margin:0 0 14px">{'免费外贸企业邮箱 SPF & DMARC DNS 记录生成器' if zh else 'Free Online SPF & DMARC DNS Record Generator'}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px">{'选择实际使用的发件服务和地区，再填公开域名。草稿不会读取或改动现有 DNS。发布前按服务商控制台逐项检查，保留已验证的合法来源和策略。' if zh else 'Select the sending services and regions you use, then enter a public domain. This draft does not read or edit your DNS. Compare it with your admin console and preserve existing sources and policies.'}</p>
        </div>

        <div class="dhc-shell" id="bnDnsGen" data-zh="{'1' if zh else '0'}">
          <noscript>{'生成草稿需要启用 JavaScript。下方有人工检查说明。' if zh else 'Enable JavaScript to draft records. A manual checklist follows.'}</noscript>
          <div class="ecc-presets">
            <div class="ecc-preset-group">
              <span style="font-size:13px;color:var(--muted);font-weight:600">{'切换到单一服务商' if zh else 'Select just one provider'}</span>
              <button type="button" class="ecc-preset-btn" data-dg-preset="tencent">{'腾讯企业邮' if zh else 'Tencent Exmail'}</button>
              <button type="button" class="ecc-preset-btn" data-dg-preset="alibaba">{'阿里企业邮' if zh else 'Alibaba Mail'}</button>
              <button type="button" class="ecc-preset-btn" data-dg-preset="google">Google Workspace</button>
              <button type="button" class="ecc-preset-btn" data-dg-preset="microsoft">Microsoft 365</button>
            </div>
          </div>

          <div class="dg-section-title">
            <span>{'1. 选择您的发件邮箱服务商（可多选，自动合并为单条 SPF）' if zh else '1. Select Your Mail Provider(s) (Multi-select merges into one SPF record)'}</span>
          </div>
          <div class="dg-provider-grid" id="dgProviders">










































          </div>

          <div class="dg-section-title">
            <span>{'2. 填写发件域名、策略与可选自定义参数' if zh else '2. Domain, SPF/DMARC Policy & Optional Custom Senders'}</span>
          </div>
          <div class="dg-config-grid">
            <div class="dg-field">
              <label for="dgDomain">{'您的发件域名（Domain）' if zh else 'Your Sending Domain'}</label>
              <input id="dgDomain" type="text" autocomplete="off" spellcheck="false" placeholder="{'例如 mail.example.org' if zh else 'e.g. mail.example.org'}">
              <div class="dg-field-hint">{'只填域名。请勿输入完整邮箱、网址或客户信息。' if zh else 'Use a domain only. Leave out email addresses, links and customer data.'}</div>
            </div>
            <div class="dg-field">
              <label for="dgRua">{'DMARC 聚合报告接收邮箱（rua=mailto:...）' if zh else 'DMARC Report Email (rua=mailto:...)'}</label>
              <input id="dgRua" type="email" autocomplete="off" spellcheck="false" placeholder="{'可选，留空不设置 rua' if zh else 'Optional. Leave blank to omit rua'}">
              <div class="dg-field-hint">{'仅填写已获授权且能接收聚合报告的邮箱。' if zh else 'Use an authorized mailbox that can receive aggregate reports.'}</div>
            </div>
            <div class="dg-field">
              <label for="dgSpfPolicy">{'SPF 策略（All Mechanism）' if zh else 'SPF Policy (All Mechanism)'}</label>
              <select id="dgSpfPolicy">
                <option value="~all" selected>{'~all 软失败' if zh else '~all · Softfail'}</option>
                <option value="-all">{'-all 失败，请先核对全部来源' if zh else '-all · Fail. Review all senders first'}</option>
              </select>
            </div>
            <div class="dg-field">
              <label for="dgDmarcPolicy">{'DMARC 执行策略（p=）' if zh else 'DMARC Policy (p=)'}</label>
              <select id="dgDmarcPolicy">
                <option value="none" selected>{'p=none 不请求处置' if zh else 'p=none · No requested enforcement'}</option>
                <option value="quarantine">{'p=quarantine 请求隔离' if zh else 'p=quarantine · Request quarantine'}</option>
                <option value="reject">{'p=reject 请求拒收' if zh else 'p=reject · Request rejection'}</option>
              </select>
            </div>
            <div class="dg-field">
              <strong>DMARC · RFC 9989</strong>

              <div class="dg-field-hint">{'旧百分比字段 pct 已移除。原来只执行部分流量的策略请先复核。' if zh else 'The old pct tag was removed. Review any prior partial rollout.'} <a href="https://www.rfc-editor.org/rfc/rfc9989.html#appendix-A.6" rel="noreferrer" style="text-decoration:underline">RFC 9989 A.6</a></div>
            </div>
            <div class="dg-field">
              <label for="dgCustomIncludes">{'可选：额外自定义 include 域名（逗号或空格分隔）' if zh else 'Optional: Custom include: Domain(s)'}</label>
              <input id="dgCustomIncludes" type="text" autocomplete="off" spellcheck="false" placeholder="{'例如：spf.sendgrid.net, mailgun.org' if zh else 'e.g. spf.sendgrid.net, mailgun.org'}">
              <div class="dg-field-hint">{'请填服务商明确给出的域名，保留必要的下划线。' if zh else 'Use provider-supplied include hosts. Keep required underscores.'}</div>
            </div>
            <div class="dg-field" style="grid-column:1 / -1">
              <label for="dgCustomIp4">{'可选，已确认的发件 IPv4 或 CIDR 网段' if zh else 'Optional authorized IPv4 or CIDR ranges'}</label>
              <input id="dgCustomIp4" type="text" autocomplete="off" spellcheck="false" placeholder="{'例如：203.0.113.10, 198.51.100.0/24' if zh else 'e.g. 203.0.113.10, 198.51.100.0/24'}">
            </div>
          </div>

          <div class="dg-lookup-box">
            <div class="dg-lookup-head">
              <span>🔍 {'直接 include 项与 RFC 7208 上限' if zh else 'Direct includes and RFC 7208 limit'}</span>
              <span id="dgLookupBadge" class="dhc-pill pending"></span>
            </div>
            <div class="dg-meter-bar"><div id="dgLookupFill" class="dg-meter-fill pending" style="width:0%"></div></div>
            <p id="dgLookupText" style="margin:8px 0 0;font-size:12.5px;color:var(--muted)"></p>
          </div>

          <div class="dg-output-grid">
            <div class="dg-record-card">
              <div class="dhc-check-head">
                <h2 class="dhc-check-title">1. {'SPF 记录（TXT）' if zh else 'SPF Record (TXT)'}</h2>
                <button disabled type="button" id="dgCopySpf" class="dhc-copy-btn">📋 {'复制 SPF' if zh else 'Copy SPF'}</button>
              </div>
              <div class="dg-record-meta">
                <span class="dg-kv"><strong>Host:</strong> <span id="dgSpfHost">{'待填写' if zh else 'Pending'}</span></span>
                <span class="dg-kv"><strong>Type:</strong> TXT</span>
                <span class="dg-kv">{'按所在 DNS 区调整主机名' if zh else 'Adjust the name for your DNS zone'}</span>
              </div>
              <pre id="dgSpfVal" class="dg-code"></pre>
              <div id="dgSpfWarnings" class="dg-warnings"></div>
            </div>

            <div class="dg-record-card">
              <div class="dhc-check-head">
                <h2 class="dhc-check-title">2. {'DMARC 记录（TXT）' if zh else 'DMARC Record (TXT)'}</h2>
                <button disabled type="button" id="dgCopyDmarc" class="dhc-copy-btn">📋 {'复制 DMARC' if zh else 'Copy DMARC'}</button>
              </div>
              <div class="dg-record-meta">
                <span class="dg-kv"><strong>Host:</strong> <span id="dgDmarcHost">{'待填写' if zh else 'Pending'}</span></span>
                <span class="dg-kv"><strong>Type:</strong> TXT</span>
                <span class="dg-kv">{'按所在 DNS 区调整主机名' if zh else 'Adjust the name for your DNS zone'}</span>
              </div>
              <pre id="dgDmarcVal" class="dg-code"></pre>
              <div id="dgDmarcWarnings" class="dg-warnings"></div>
            </div>
          </div>

          <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between;margin-top:18px;padding-top:16px;border-top:1px solid var(--line)">
            <div style="display:flex;gap:10px;flex-wrap:wrap">
              <button disabled type="button" id="dgCopyBoth" class="btn btn-primary btn-sm">📋 {'复制两条草稿' if zh else 'Copy both drafts'}</button>
              <button type="button" class="btn btn-secondary btn-sm" id="dgDownload" disabled>{'下载 TXT 草稿' if zh else 'Download TXT drafts'}</button>
              <a id="dgTestLiveLink" class="btn btn-secondary btn-sm" href="{pfx}/tools/domain-health-checker">🛡️ {'打开域名体检，手动查询 →' if zh else 'Open checker for a manual lookup →'}</a>
              <a class="btn btn-secondary btn-sm" href="{pfx}/tools/cold-email-deliverability-checker">✍️ {'检测开发信文案与垃圾词 →' if zh else 'Check Your Email Copy →'}</a>
            </div>
            <div id="dgCopyStatus" role="status" aria-live="polite"></div>
            <span class="dg-field-hint">{'生成和下载在浏览器中完成。前往体检页并点击查询后，域名会发送给本站接口和公开解析服务。' if zh else 'Drafts and downloads stay in this browser. Running a check on the next page sends the domain to this site and a public resolver.'}</span>
          </div>

          <div style="margin-top:18px;padding:14px 16px;border-radius:14px;background:var(--surface);border:1px solid var(--border)">
            <strong style="font-size:13px;color:var(--ink)">🔑 {'DKIM 与服务商说明' if zh else 'DKIM and provider notes'}</strong>
            <ul id="dgDkimHints" style="margin:8px 0 0;padding-left:18px;font-size:13px;color:var(--ink-2);display:grid;gap:5px"></ul>
          </div>
          <div class="tool-inline-cta">
            <span>{'DNS 记录配好后，把发件域名体检、买家挖掘与退信止损留在自己的电脑本地运行，不上传客户名单。' if zh else 'Once your DNS records are live, run batch mailbox verification, buyer discovery, and bounce guardrails locally on your own disk without uploading prospect lists.'}</span>
            <span style="display:inline-flex;flex-wrap:wrap;gap:12px;align-items:center">
              <a class="tool-inline-cta-link" href="{pfx}/download">{'免费下载 BuyerNova 桌面版 →' if zh else 'Download BuyerNova Desktop →'}</a>
              <a class="tool-inline-cta-link" style="color:var(--ink-2)" href="{pfx}/activate?plan=trial">{'¥39 试用 24h 体验卡 →' if zh else 'Try 24h Pass ($9) →'}</a>
            </span>
          </div>
          {request_form(zh, "dg")}







        </div>

        <div class="dhc-shell" style="margin-top:26px">
          <span class="card-badge">📋 {'主流域名解析商配置清单' if zh else '📋 DNS REGISTRAR SETUP CHECKLIST'}</span>
          <h2 style="margin:8px 0 6px;font-size:22px">{'发布前核对 DNS 区域和已有记录' if zh else 'Review your DNS zone and current records'}</h2>
          <p style="margin:0;font-size:14px;color:var(--ink-2)">{'每个发件主机名只保留一条 SPF。草稿显示完整记录名。若控制台自动补域名，请只填相对部分。先导出现有记录，核对授权后再合并。' if zh else 'Keep one SPF record per sending host. Drafts show full names. Use relative labels if the console appends your zone. Export current records and check authorizations before merging.'} <a style="text-decoration:underline" href="https://www.rfc-editor.org/rfc/rfc7208.html#section-4.6.4">RFC 7208 §4.6.4</a></p>
          <div class="dg-registrar-grid">
            <div class="dg-registrar-card">
              <h3>{'1. 当前记录' if zh else '1. Existing records'}</h3>
              <ol>
                <li>{'选中正确的 DNS 区，先导出该主机已有的 TXT。' if zh else 'Choose the right zone and export existing TXT records for this host.'}</li>
                <li>{'确认 DNS 后台是否会自动补全区域名。' if zh else 'Check whether the DNS host automatically appends the zone.'}</li>
                <li>{'记录现行 TTL、发件系统和需要保留的策略，保存回退副本。' if zh else 'Save the current TTL, sending systems and policies for rollback.'}</li>
              </ol>
            </div>
            <div class="dg-registrar-card">
              <h3>{'2. 新草稿' if zh else '2. New draft'}</h3>
              <ol>
                <li>{'对照 SPF 的所有来源与现有策略。只有区域根才使用 @。' if zh else 'Check all SPF sources and the existing policy. Only the zone apex uses the root label.'}</li>
                <li>{'核对 SPF 实际经过的嵌套查询，检查 DKIM 公钥来源。' if zh else 'Evaluate nested SPF lookups and check the source of each DKIM key.'}</li>
                <li>{'检查对应的 _dmarc 主机名，避免出现多条记录。保留原有合法参数。' if zh else 'Check the matching _dmarc name. Avoid duplicates and preserve valid existing tags.'}</li>
              </ol>
            </div>
            <div class="dg-registrar-card">
              <h3>{'3. 发布后验证' if zh else '3. After publication'}</h3>
              <ol>
                <li>{'对照权威解析、公共解析及缓存时间。' if zh else 'Compare authoritative answers, public responses and cache lifetimes.'}</li>
                <li>{'给自有邮箱发测试邮件，逐条查看认证结果与对齐。' if zh else 'Test each sender to your own mailbox and review authentication results and alignment.'}</li>
                <li>{'如有合法来源失败，定位原因并按回退副本恢复。' if zh else 'If legitimate mail fails, identify the cause and use the rollback copy as needed.'}</li>
              </ol>
            </div>
          </div>
          <div class="bn-decision-wrap" role="region" aria-labelledby="dns-before-saving" tabindex="0">
            <table class="bn-decision-table">
              <caption id="dns-before-saving">{'出现什么情况应当先停下来？' if zh else 'When should you stop and check the draft?'}</caption>
              <thead><tr><th scope="col">{'观察到的情况' if zh else 'Observation'}</th><th scope="col">{'风险' if zh else 'Risk'}</th><th scope="col">{'下一步' if zh else 'Next step'}</th></tr></thead>
              <tbody><tr><th scope="row"><a href="https://www.rfc-editor.org/rfc/rfc7208.html#section-4.5">{'已有 SPF' if zh else 'SPF already exists'}</a></th><td><span class="bn-column" aria-hidden="true">{'风险' if zh else 'Risk'}</span>{'同一主机名的多条 SPF 策略可能被判为永久错误。' if zh else 'Multiple SPF policies for one name can cause a permanent error.'}</td><td><span class="bn-column" aria-hidden="true">{'下一步' if zh else 'Next step'}</span>{'整理合法发件来源。核对已有机制和查询次数，复核后再合并。' if zh else 'List legitimate senders. Check mechanisms and lookup limits before merging.'}</td></tr>
<tr><th scope="row">{'只找到部分 DKIM 记录' if zh else 'Partial DKIM results'}</th><td><span class="bn-column" aria-hidden="true">{'风险' if zh else 'Risk'}</span>{'检测工具可能没有查询实际使用的选择器。' if zh else 'A sample lookup can miss the active selector.'}</td><td><span class="bn-column" aria-hidden="true">{'下一步' if zh else 'Next step'}</span>{'在自有测试信的原始签名中核对 d= 和 s=，再查完整记录名。' if zh else 'Check d= and s= in a signed test message and look up that exact record.'}</td></tr>
<tr><th scope="row"><a href="https://www.rfc-editor.org/rfc/rfc9989.html">{'DMARC 对齐未核实' if zh else 'DMARC alignment unclear'}</a></th><td><span class="bn-column" aria-hidden="true">{'风险' if zh else 'Risk'}</span>{'直接收紧策略可能影响合法业务邮件。' if zh else 'Stricter handling may disrupt legitimate mail.'}</td><td><span class="bn-column" aria-hidden="true">{'下一步' if zh else 'Next step'}</span>{'分别测试每个发信服务，核对 From 与通过验证的域名。保留回退副本。' if zh else 'Test each service, compare From with the authenticated domains and retain a rollback copy.'}</td></tr></tbody>
            </table>
          </div>
        </div>

        <div class="dhc-cta-box">
          <span class="card-badge">{'⚡ 本地优先 B2B 买家研究与外贸 CRM' if zh else '⚡ LOCAL-FIRST B2B BUYER RESEARCH & EXPORT CRM'}</span>
          <h2 style="margin:10px 0 8px;font-size:24px">{'域名验证后，继续复核目标客户与联系权限' if zh else 'After authentication, review each buyer and contact permission'}</h2>
          <p style="margin:0 0 18px;color:var(--ink-2);max-width:800px">{'发件认证与客户是否适合联系是两项检查。使用 BuyerNova 桌面版核对客户来源、公开联系方式、退订记录与人工回复。' if zh else 'Authentication and contact permission are separate checks. Review account sources, public contact paths, opt-outs and human replies in BuyerNova.'}</p>
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <a class="btn btn-primary" href="{pfx}/products/buyer-radar">⬇️ {'免费下载 BuyerNova →' if zh else 'Free Download BuyerNova →'}</a>
            <a class="btn btn-secondary" href="{pfx}/activate?plan=trial">⚡ {'¥39 试用 24h 体验卡 →' if zh else 'Try 24-Hour Pass ($9) →'}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'价格与开通方式 →' if zh else 'Pricing &amp; activation →'}</a>
          </div>
          <p style="margin:14px 0 0;font-size:12.5px;color:var(--muted)">{'配套教程：' if zh else 'Step-by-step playbook: '}<a href="{pfx}/docs/tencent-exmail-alibaba-mail-spf-dkim-dmarc-setup-guide">{'腾讯企业邮 / 阿里企业邮 SPF·DKIM·DMARC 完整配置指南' if zh else 'Tencent Exmail & Alibaba Mail SPF/DKIM/DMARC Setup Guide'}</a> · <a href="{pfx}/docs/spf-10-dns-lookup-limit-rfc-8058-one-click-unsubscribe-guide">{'SPF 十次查询上限与 RFC 8058 一键退订指南' if zh else 'SPF 10-Lookup Limit & RFC 8058 Guide'}</a> · <a href="{pfx}/tools/mx-smtp-mailbox-verifier">{'检测买家域名 MX 与 Null-MX' if zh else 'Verify Buyer MX & Null-MX'}</a> · <a href="{pfx}/tools">{'查看全部免费工具' if zh else 'Browse all free tools'}</a></p>
        </div>

        <div style="margin-top:42px;max-width:860px">
          <h2 style="margin:0 0 16px;font-size:24px">{'常见问题（FAQ）' if zh else 'Frequently Asked Questions'}</h2>
          <div class="faq-list">{dg_faq_html}</div>
        </div>
      </div>
    <script type="module" src="{dns_src}"></script>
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
                "在浏览器里生成 SPF 和 DMARC 草稿，区分飞书和 Lark、微软全球商业版和世纪互联。检查直接 include 项与格式，复核域名和现行策略后再发布。"
                if zh
                else "Draft SPF and DMARC records locally, compare provider and region settings, and count direct includes. Review existing policies before publishing."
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
                    "初始工作量和每周增量是服务商要求吗？",
                    "这两个数值只是一组可调的工作量示例。先查看域名认证、实际需求和邮箱服务商规则。遇到退订、退信或发件限制时，先处理这些信号。",
                ),
                (
                    "表格末两列怎样算？",
                    "假设单箱近 7 天内基线后的首封样本至少有 20 封 [1]。按 5.1.0 默认规则，将硬退信率保留一位小数，超过 3% 限量，超过 6% 暂停。末两列是首次超过对应比例的单箱数量。",
                ),
                (
                    "为什么增加邮箱数量不改变末两列？",
                    "团队工作量会随邮箱数量增加。退信示例只看单个邮箱的首封数。例如一个邮箱每天复核 30 条，假设五个工作日内实际发出 150 封首封邮件 [1]，第 5 次硬退信会进入限量，第 10 次会进入暂停。",
                ),
                (
                    "输入是否会更改发信设置？",
                    "排期在浏览器内计算，不能读取或修改邮箱，也不会发信。下方资料申请单独提交，只包含邮箱、申请项目和来源页等表单信息。",
                ),
            ]
            if zh
            else [
                (
                    "Does my provider set these starting volumes and weekly increments?",
                    "These are adjustable workload inputs. Check domain authentication, actual demand and provider rules. Address opt-outs, bounces and account restrictions first.",
                ),
                (
                    "What do the last two columns mean?",
                    "Assume at least 20 first contacts per mailbox in the last seven days after the measurement baseline [1]. Under 5.1.0 defaults the hard-bounce rate is rounded to one decimal. Above 3% means recovery and above 6% means pause. Each column gives the first count over its threshold.",
                ),
                (
                    "Why do more mailboxes leave the last two columns unchanged?",
                    "More mailboxes increase team workload. Bounce examples use one mailbox. At 30 first contacts per day over five working days, the sample is 150 [1]. Five hard bounces would trigger recovery and ten would trigger a pause.",
                ),
                (
                    "Can my inputs change a sending account?",
                    "The plan runs in the browser and cannot read or change your mailbox or send email. The optional resource form submits the work address and request details separately.",
                ),
            ]
        )
        ru_evidence = f'<p><a href="/assets/desktop-defaults-5.1.0.txt">[1] {"查看下载版设置与单邮箱算例 A–B" if zh else "Review defaults and single-mailbox examples A–B"}</a></p>'
        ru_faq_html = "".join(
            f"""
            <details class="faq-item" {'open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <p>{esc(ans)}</p>
              {ru_evidence if i in (1, 2) else ''}
            </details>"""
            for i, (q, ans) in enumerate(ru_faqs)
        )
        ru_svg_title = (
            "默认算例，单箱每日复核量从第一周 30 条到第六周 80 条"
            if zh
            else "Default example of 30 daily reviews per mailbox in week one and 80 in week six"
        )
        ru_svg_caption = (
            "图示仅展示默认算例。每周每箱每天增加 10 条，第六周为每天 80 条。修改上方输入后，请以表格为准。"
            if zh
            else "The chart illustrates the default inputs only. Adding ten daily reviews per mailbox each week gives 80 in week six. See the table for your own inputs."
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
                    "比较 1 至 10 个邮箱在六周内的团队复核量。查看单箱退信率示例，复制排期表，无需连接邮箱。"
                    if zh
                    else "Compare six weeks of review workload across one to ten mailboxes. See per-mailbox bounce examples and copy a schedule without connecting an account."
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
    <!-- kb:BN-F-0001 BN-F-0041 BN-F-0048 BN-F-0049 BN-F-0050 BN-F-0052 BN-F-0057 BN-F-0060 -->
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
          <a class="tool-switch-tab" href="{pfx}/tools/container-cbm-load-calculator">📦 {'7. 集装箱 CBM 测算' if zh else '7. Container CBM Calc'}</a>
        </div>
        <div class="section-head" style="text-align:left;max-width:880px;margin:0 0 24px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'免费工具 · 浏览器内计算 · 无需连接邮箱' if zh else 'FREE TOOL · IN-BROWSER CALCULATION · NO MAILBOX CONNECTION'}</div>
          <h1 style="font-size:clamp(30px,4.5vw,46px);line-height:1.12;margin:0 0 14px">{'免费 B2B 外贸开发信安全养号排期计算器' if zh else 'Free B2B Cold Email Safe Ramp-Up Schedule Calculator'}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px;line-height:1.68">{'设置单箱起始量和周增量，查看团队每周需要复核多少条记录。示例按每周五个工作日计算。退信规则按单箱举例。工具不会发信，也无法解除暂停。' if zh else 'Set a starting volume and weekly step to see how many records your team would need to review. The table assumes five working days per week and shows bounce examples for one mailbox. This calculator sends nothing and cannot lift a hold.'}</p><!-- kb:BN-F-0213 BN-F-0214 -->
          <p style="margin:12px 0 0;font-size:13px;color:var(--muted)">{'作者：' if zh else 'By '}<a href="{pfx}/about">Hugo He</a> · {'更新于' if zh else 'Updated'} 2026-12-22 · {'参考标准：' if zh else 'Aligned with '}<a href="https://support.google.com/a/answer/81126" target="_blank" rel="noopener">{'延伸阅读 · ' if zh else 'Further reading · '}</a> · <a href="https://datatracker.ietf.org/doc/html/rfc7208" target="_blank" rel="noopener">RFC 7208 ↗</a> · <a href="https://www.rfc-editor.org/rfc/rfc9989.html" target="_blank" rel="noopener">RFC 9989 ↗</a> · <a href="https://datatracker.ietf.org/doc/html/rfc5321" target="_blank" rel="noopener">RFC 5321 ↗</a></p>
        </div>

        <script type="module" src="/assets/review-plan.mjs?v={asset_v['review-plan.mjs']}"></script>
        <div class="dhc-shell" id="bnRampCalc" data-zh="{'1' if zh else '0'}">
          <h2 style="margin:0 0 14px;font-size:21px">{'计算示例 · 六周复核计划' if zh else 'Worked example · Six weeks of reviews'}</h2>
          <div class="ecc-presets" style="margin-bottom:18px">
            <div class="ecc-preset-group">
              <span style="font-size:13px;color:var(--muted);font-weight:600">{'常用外贸团队预设：' if zh else 'Quick export-team presets:'}</span>
              <button disabled type="button" class="ecc-preset-btn" data-ru-preset="soho">{'1 个邮箱 · 上限 100' if zh else '1 mailbox · ceiling 100'}</button>
              <button disabled type="button" class="ecc-preset-btn" data-ru-preset="small">{'2 个邮箱 · 上限 100' if zh else '2 mailboxes · ceiling 100'}</button>
              <button disabled type="button" class="ecc-preset-btn" data-ru-preset="factory">{'5 个邮箱 · 上限 120' if zh else '5 mailboxes · ceiling 120'}</button>
              <button disabled type="button" class="ecc-preset-btn" data-ru-preset="scale">{'8 个邮箱 · 上限 150' if zh else '8 mailboxes · ceiling 150'}</button>
            </div>
          </div>

          <div class="bento-grid" style="grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin-bottom:20px">
            <div class="card" style="padding:14px">
              <label for="ruMailboxes" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'企业邮箱数量（1–10 个）' if zh else 'Corporate Mailboxes (1 to 10)'}</label>
              <input disabled id="ruMailboxes" class="qec-input" type="number" min="1" max="10" step="1" value="2" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'按参与复核的邮箱数估算。' if zh else 'Include the mailboxes in this review.'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="ruStartCap" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'第一周每箱每天（10–50 条）' if zh else 'Daily start per mailbox (10–50)'}</label>
              <input disabled id="ruStartCap" class="qec-input" type="number" min="10" max="50" step="1" value="30" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'默认示例为每天 30 条。' if zh else 'The example starts at 30 per day.'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="ruIncrement" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'每周增加的单箱日量（0–20）' if zh else 'Step in daily volume each week (0–20)'}</label>
              <input disabled id="ruIncrement" class="qec-input" type="number" min="0" max="20" step="1" value="10" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'填 0 即可比较固定工作量。' if zh else 'Use zero to compare a flat plan.'}</p>
            </div>
            <div class="card" style="padding:14px">
              <label for="ruCeiling" style="display:block;font-size:13px;font-weight:600;margin-bottom:6px">{'每箱每日测算上限（50–150 条）' if zh else 'Daily ceiling per mailbox (50–150)'}</label>
              <input disabled id="ruCeiling" class="qec-input" type="number" min="50" max="150" step="1" value="100" />
              <p style="margin:6px 0 0;font-size:12px;color:var(--muted)">{'表格会在此数值停止递增。' if zh else 'The table stops increasing at this value.'}</p>
            </div>
          </div>

          <div class="bento-grid" style="grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin-bottom:20px" aria-live="polite">
            <div class="card" style="padding:14px;background:var(--bg)">
              <div style="font-size:12px;color:var(--muted)">{'第一周团队日复核量' if zh else 'Daily team reviews in week 1'}</div>
              <div id="ruStatW1" style="font-size:24px;font-weight:800;margin-top:4px">60</div>
            </div>
            <div class="card" style="padding:14px;background:var(--bg)">
              <div style="font-size:12px;color:var(--muted)">{'第六周团队日复核量' if zh else 'Daily team reviews in week 6'}</div>
              <div id="ruStatW6" style="font-size:24px;font-weight:800;margin-top:4px;color:var(--accent)">160</div>
            </div>
            <div class="card" style="padding:14px;background:var(--bg)">
              <div style="font-size:12px;color:var(--muted)">{'团队六周复核总量' if zh else 'Team reviews over six weeks'}</div>
              <div id="ruStatCum" style="font-size:24px;font-weight:800;margin-top:4px">3,300</div>
            </div>
            <div class="card" style="padding:14px;background:#f0f5f8;border-color:#c6d9e8">
              <div style="font-size:12px;color:#164677;font-weight:600">{'末两列的计算单位' if zh else 'Last two columns'}</div>
              <div style="font-size:18px;font-weight:800;margin-top:4px">{'单个邮箱 · 首封' if zh else 'One mailbox · first contacts'}</div>
            </div>
          </div>

          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:12px">
            <h3 style="margin:0;font-size:19px">{'计算示例 · 团队工作量和单邮箱触发数量' if zh else 'Worked example · Team reviews and triggers per mailbox'}</h3>
            <button disabled type="button" class="btn btn-secondary btn-sm" id="ruCopyBtn" aria-describedby="ruStatus">📋 {'复制 6 周排期表（Markdown）' if zh else 'Copy 6-Week Schedule (Markdown)'}</button>
          </div>
          <p role="status" id="ruStatus">{'当前显示默认算例。需要启用 JavaScript 才能编辑。' if zh else 'Default example shown. Enable JavaScript to edit.'}</p>
          <textarea hidden readonly rows="7" id="ruTextCopy" style="width:100%" aria-label="{'排期表文本' if zh else 'Schedule text'}"></textarea>

          <div class="table-scroll" role="region" tabindex="0" aria-label="{'六周示例表' if zh else 'Six-week example table'}">
            <table>
              <caption>{'每周按五个工作日计算，后两列的分母只计单个邮箱，详见下方算例。' if zh else 'Five working days per week. The last two columns use the first contacts of a single mailbox. See the example below.'}</caption>
              <thead>
                <tr>
                  <th>{'周次' if zh else 'Week'}</th>
                  <th>{'每箱每天' if zh else 'Mailbox/day'}</th>
                  <th>{'团队每天' if zh else 'Team/day'}</th>
                  <th>{'团队每周' if zh else 'Team/week'}</th>
                  <th>{'累计' if zh else 'Cumulative'}</th>
                  <th>{'单箱限量示例' if zh else 'Recovery/box'}</th>
                  <th>{'单箱暂停示例' if zh else 'Pause/box'}</th>
                </tr>
              </thead>
              <tbody id="ruTableBody">
                <tr><th scope="row"><strong>{'第 1 周' if zh else 'Week 1'}</strong></th><td data-label="{'每箱每天' if zh else 'Mailbox/day'}">30</td><td data-label="{'团队每天' if zh else 'Team/day'}">60</td><td data-label="{'团队每周' if zh else 'Team/week'}">300</td><td data-label="{'累计' if zh else 'Cumulative'}">300</td><td data-label="{'单箱限量示例' if zh else 'Recovery/box'}">5</td><td data-label="{'单箱暂停示例' if zh else 'Pause/box'}">10</td></tr>
                <tr><th scope="row"><strong>{'第 2 周' if zh else 'Week 2'}</strong></th><td data-label="{'每箱每天' if zh else 'Mailbox/day'}">40</td><td data-label="{'团队每天' if zh else 'Team/day'}">80</td><td data-label="{'团队每周' if zh else 'Team/week'}">400</td><td data-label="{'累计' if zh else 'Cumulative'}">700</td><td data-label="{'单箱限量示例' if zh else 'Recovery/box'}">7</td><td data-label="{'单箱暂停示例' if zh else 'Pause/box'}">13</td></tr>
                <tr><th scope="row"><strong>{'第 3 周' if zh else 'Week 3'}</strong></th><td data-label="{'每箱每天' if zh else 'Mailbox/day'}">50</td><td data-label="{'团队每天' if zh else 'Team/day'}">100</td><td data-label="{'团队每周' if zh else 'Team/week'}">500</td><td data-label="{'累计' if zh else 'Cumulative'}">1,200</td><td data-label="{'单箱限量示例' if zh else 'Recovery/box'}">8</td><td data-label="{'单箱暂停示例' if zh else 'Pause/box'}">16</td></tr>
                <tr><th scope="row"><strong>{'第 4 周' if zh else 'Week 4'}</strong></th><td data-label="{'每箱每天' if zh else 'Mailbox/day'}">60</td><td data-label="{'团队每天' if zh else 'Team/day'}">120</td><td data-label="{'团队每周' if zh else 'Team/week'}">600</td><td data-label="{'累计' if zh else 'Cumulative'}">1,800</td><td data-label="{'单箱限量示例' if zh else 'Recovery/box'}">10</td><td data-label="{'单箱暂停示例' if zh else 'Pause/box'}">19</td></tr>
                <tr><th scope="row"><strong>{'第 5 周' if zh else 'Week 5'}</strong></th><td data-label="{'每箱每天' if zh else 'Mailbox/day'}">70</td><td data-label="{'团队每天' if zh else 'Team/day'}">140</td><td data-label="{'团队每周' if zh else 'Team/week'}">700</td><td data-label="{'累计' if zh else 'Cumulative'}">2,500</td><td data-label="{'单箱限量示例' if zh else 'Recovery/box'}">11</td><td data-label="{'单箱暂停示例' if zh else 'Pause/box'}">22</td></tr>
                <tr><th scope="row"><strong>{'第 6 周' if zh else 'Week 6'}</strong></th><td data-label="{'每箱每天' if zh else 'Mailbox/day'}">80</td><td data-label="{'团队每天' if zh else 'Team/day'}">160</td><td data-label="{'团队每周' if zh else 'Team/week'}">800</td><td data-label="{'累计' if zh else 'Cumulative'}">3,300</td><td data-label="{'单箱限量示例' if zh else 'Recovery/box'}">13</td><td data-label="{'单箱暂停示例' if zh else 'Pause/box'}">25</td></tr>
              </tbody>
            </table>
          </div>
          <p style="margin:12px 0;font-size:14px;color:var(--ink-2)">{'每箱日量取起始量加累计增量与上限中的较小值。团队周量为每箱日量 × 邮箱数 × 5。末两列假设每条记录都是新首封，不能用于判断实际账户是否可以发送。' if zh else 'Daily volume per mailbox is the smaller of the stepped amount and the ceiling. Team weekly reviews equal daily volume × mailboxes × 5. The last two columns assume every review led to a first contact. They cannot determine account eligibility.'}</p>
          <noscript><p style="margin:10px 0 0;font-size:13px;color:var(--muted)">{'未启用 JavaScript。表格展示默认 2 个邮箱、每天 30 条起步的示例。' if zh else 'JavaScript is off. The default table starts at 30 daily reviews per mailbox for two mailboxes.'}</p></noscript>

          <div class="card" style="margin-top:20px;background:var(--bg)">
            <h3 id="bounce-review" style="scroll-margin-top:96px;margin:0 0 8px;font-size:17px">{'单邮箱算例与硬退信复核' if zh else 'Worked example for one mailbox'}</h3>
            <ul class="check-list" style="margin:0">
              <li>{'按下载版 5.1.0 默认规则举例。单箱统计基线后近 7 天的首封，至少要有 20 封，硬退信率保留一位小数。' if zh else 'The example uses the 5.1.0 default per-mailbox rule. It assumes at least 20 first contacts after the baseline within seven days. Rates are rounded to one decimal place.'}</li>
              <li>{'超过 3% 时限量，超过 6% 时暂停。单箱 150 封首封中，5 次硬退信为 3.3%，10 次为 6.7%。' if zh else 'Above 3% triggers recovery and above 6% triggers a pause. For 150 first contacts, five hard bounces are 3.3% and ten are 6.7%.'}</li>
              <li>{'样本不足会另查历史记录。团队上限、历史退信、退订和已有暂停仍需单独核实。请以实际工作区状态为准。' if zh else 'With fewer new observations, the software checks recent history separately. Team limits, bounce history, opt-outs and existing holds still apply. Check the actual workspace status.'}</li>
            </ul>
          </div>
        </div>

        <figure style="margin:24px 0;padding:18px;border:1px solid var(--border);border-radius:14px;background:var(--surface)">
          <svg viewBox="0 0 820 190" width="100%" height="auto" role="img" aria-label="{esc(ru_svg_title)}">
            <rect x="10" y="10" width="800" height="170" rx="10" fill="#f8fafc" stroke="#cbd5e1"/>
            <text x="28" y="34" font-size="13" font-weight="700" fill="#0f172a">Default workload by week</text>
            <rect x="44" y="116" width="86" height="36" rx="5" fill="#0ea5e9"/><text x="87" y="109" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0369a1">W1: 30</text>
            <rect x="150" y="104" width="86" height="48" rx="5" fill="#0ea5e9"/><text x="193" y="97" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0369a1">W2: 40</text>
            <rect x="256" y="92" width="86" height="60" rx="5" fill="#0284c7"/><text x="299" y="85" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0369a1">W3: 50</text>
            <rect x="362" y="80" width="86" height="72" rx="5" fill="#0d9488"/><text x="405" y="73" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f766e">W4: 60</text>
            <rect x="468" y="68" width="86" height="84" rx="5" fill="#0a7b68"/><text x="511" y="61" text-anchor="middle" font-size="11.5" font-weight="700" fill="#065f46">W5: 70</text>
            <rect x="574" y="56" width="86" height="96" rx="5" fill="#059669"/><text x="617" y="49" text-anchor="middle" font-size="11.5" font-weight="700" fill="#065f46">W6: 80</text>
            <rect x="680" y="46" width="114" height="106" rx="8" fill="#fef2f2" stroke="#fca5a5"/>
            <text x="737" y="72" text-anchor="middle" font-size="11.5" font-weight="700" fill="#991b1b">Per mailbox</text>
            <text x="737" y="96" text-anchor="middle" font-size="11" fill="#b45309">30/day start</text>
            <text x="737" y="118" text-anchor="middle" font-size="11" font-weight="700" fill="#b91c1c">+10/week</text>
            <text x="737" y="140" text-anchor="middle" font-size="10" fill="#475569">5 days/week</text>
          </svg>
          <figcaption style="margin-top:10px;font-size:13px;color:var(--muted);text-align:center">{esc(ru_svg_caption)}</figcaption>
        </figure>

        <div class="card" style="margin-top:24px">
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <a class="btn btn-primary" href="{pfx}/download">⬇️ {'免费下载 BuyerNova（内置 30/天 +10/周）→' if zh else 'Download BuyerNova (Built-In 30/day Ramp) →'}</a>
            <a class="btn btn-secondary" href="{pfx}/tools/domain-health-checker">🛡️ {'先测发件域名 DNS 健康 →' if zh else 'Check Domain DNS Health First →'}</a>
            <a class="btn btn-secondary" href="{pfx}/docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026">📊 {'了解退信与回复样本 →' if zh else 'Review the bounce and reply sample →'}</a>
          </div>
          {request_form(zh, "ru")}







          <p style="margin:14px 0 0;font-size:13px;color:var(--muted)">{'延伸工具与指南：' if zh else 'Next tools &amp; guides: '}<a href="{pfx}/tools/spf-dmarc-record-generator">{'SPF &amp; DMARC 记录生成器' if zh else 'SPF &amp; DMARC Record Generator'}</a> · <a href="{pfx}/tools/cold-email-deliverability-checker">{'开发信垃圾词检测' if zh else 'Cold Email Copy Checker'}</a> · <a href="{pfx}/docs/hard-bounce-vs-soft-bounce-cold-email-5-percent-rule">{'硬退信与软退信的区别' if zh else 'Hard and soft bounces'}</a> · <a href="{pfx}/alternatives">{'竞品对比枢纽' if zh else 'Alternatives Hub'}</a></p>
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
                "用六周排期计算器估算外贸团队的邮件工作量。设置邮箱数量、起始量、每周增量和上限，查看单个邮箱的退信示例，再把逐周计划复制给同事。"
                if zh
                else "Set mailbox count, starting volume, weekly step and ceiling. Estimate six weeks of team workload, review per-mailbox bounce examples and copy the table."
            ),
            ru_body,
            ru_schemas,
            active_nav="tools",
        )

        # 8G. FREE INTERACTIVE TOOL #5 (N5): /tools/export-quote-fob-cif-calculator (+ /zh/tools/export-quote-fob-cif-calculator)
        fq_url = f"{site_url}{pfx}/tools/export-quote-fob-cif-calculator"
        fq_faqs = export_quote.questions(zh)
        insurance_link = f'<a href="#fqInsurance">{"查看保额和保费计算示例" if zh else "Check the insurance calculation"}</a>'
        fq_faq_html = "".join(
            f"""
            <details class="faq-item" {'open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <p>{esc(ans)}</p>
              {insurance_link if i == 2 else ''}
            </details>"""
            for i, (q, ans) in enumerate(fq_faqs)
        )
        fq_schemas = [
            {
                "@type": "WebApplication",
                "@id": f"{fq_url}#app",
                "name": "BuyerNova FOB, CIF & EXW Export Quote and Gross Margin Calculator" if not zh else "BuyerNova 外贸 FOB/CIF/EXW 出口报价与毛利计算器",
                "url": fq_url,
                "applicationCategory": "BusinessApplication",
                "operatingSystem": "Web",
                "isAccessibleForFree": True,
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "publisher": {"@id": f"{site_url}#org"},
                "description": (
                    "用人民币成本、汇率和目标毛利率核对 EXW、FOB 与 CIF 试算，空运预算单列。按四位美元单价计算总额。可复制或打印所选方案的客户预览。"
                    if zh
                    else "Compare EXW, FOB and CIF prices from CNY costs and USD freight. Check the gross margin, estimate air costs separately and copy a buyer preview."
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
          <a class="tool-switch-tab" href="{pfx}/tools/container-cbm-load-calculator">📦 {'7. 集装箱 CBM 测算' if zh else '7. Container CBM Calc'}</a>
        </div>

        <div class="section-head" style="text-align:left;max-width:880px;margin:0 0 24px">
          <div class="eyebrow"><span class="pulse-ring"></span> {'出口报价 · 浏览器本地试算' if zh else 'EXPORT PRICING · IN-BROWSER ESTIMATE'}</div>
          <h1 style="font-size:clamp(28px,4.5vw,44px);line-height:1.12;margin:0 0 14px">{'免费外贸 FOB / CIF / EXW 出口报价与毛利计算器' if zh else 'Free FOB, CIF &amp; EXW Export Quote &amp; Gross Margin Calculator'}</h1>
          <p style="margin:0;color:var(--muted);font-size:16px;line-height:1.68">{'用人民币成本、汇率和目标毛利率核对 EXW、FOB 与 CIF 试算，空运预算单列。按四位美元单价计算总额。可复制或打印所选方案的客户预览。' if zh else 'Compare EXW, FOB and CIF prices from CNY costs and USD freight. Check the gross margin, estimate air costs separately and copy a buyer preview.'}</p>
          <p style="margin:10px 0 0;font-size:14.5px;line-height:1.65;color:var(--ink-2)"><strong>{'快速结论：' if zh else 'Quick Answer: '}</strong>{'计算外贸出口报价时，先将人民币出厂成本按结算汇率与目标毛利率换算为 EXW 美元单价，FOB 加上国内拖车报关港杂摊销，CIF 再叠加目的港海运费与按 110% 发票金额核算的海运保费，全程在浏览器本地完成试算。' if zh else 'To calculate export quotes accurately, convert CNY unit factory cost by your settlement FX rate and target gross margin to get EXW USD, add origin trucking and port clearance per unit for FOB, and add destination ocean freight plus 110% CIF cargo insurance in-browser.'}</p>
          <p style="margin:12px 0 0;font-size:13px;color:var(--muted)">{'作者：' if zh else 'By '}<a href="{pfx}/about">Hugo He</a> · Updated 2026-12-22 · {'参考标准：' if zh else 'Aligned with '}<a href="https://iccwbo.org/business-solutions/incoterms-rules/incoterms-2020/" target="_blank" rel="noopener">{'贸易术语参考 · ' if zh else 'Terms reference · '}</a></p>
        </div>

        {export_quote.render(zh, asset_v["export-quote.mjs"])}

        <div class="card" style="margin-top:24px;border:1px solid rgba(10,123,104,0.3);background:linear-gradient(135deg,rgba(16,185,129,0.05),rgba(15,23,42,0.02))">
          <span class="card-badge">🚀 {'下一步：把报价单沉淀到本机私有外贸 CRM' if zh else 'NEXT STEP · SAVE QUOTES IN YOUR LOCAL-FIRST EXPORT CRM'}</span>
          <h2 style="margin:10px 0 8px;font-size:21px">{'算好 FOB/CIF 报价后，用 BuyerNova 找到更多海外进口商并把历史报价锁在自己电脑上' if zh else 'Ready to quote overseas buyers? Research 24-language importers and keep every quote local.'}</h2>
          <p style="margin:0 0 16px;font-size:14.5px;line-height:1.65;color:var(--ink-2)">{'BuyerNova 桌面端支持多语种官网研究、地址预检和本机报价记录。检索、邮件验证与远程 AI 需要联网，备份目录可能同步。新设备可先试搜 3 次，再决定是否购买 24 小时体验卡（¥39 或 $9）。' if zh else 'Research companies, check addresses and manage quotes on your desktop. Search, address checks and remote AI can contact other services. Backups may sync. Try three searches on a new device before deciding on the $9 or ¥39 pass for 24 hours.'}</p>
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <a class="btn btn-primary" href="{pfx}/download">⬇️ {'免费下载 BuyerNova（试搜 3 次）→' if zh else 'Download BuyerNova Free (3 Searches) →'}</a>
            <a class="btn btn-secondary" href="{pfx}/pricing">💳 {'查看 ¥39 体验卡与年卡方案 →' if zh else 'View $9 Trial &amp; $199/yr Pro Pricing →'}</a>
          </div>
          {request_form(zh, "fq")}







          <p style="margin:14px 0 0;font-size:13px;color:var(--muted)">{'延伸工具与实战指南：' if zh else 'Related tools &amp; playbooks: '}<a href="{pfx}/tools/container-cbm-load-calculator">{'集装箱 CBM 与拼箱整柜测算器' if zh else 'Container CBM &amp; LCL vs FCL Calculator'}</a> · <a href="{pfx}/docs/handle-b2b-export-price-objections-without-discounting-guide">{'外贸客户压价与不降价谈判手册' if zh else 'Handle Export Price Objections Without Discounting'}</a> · <a href="{pfx}/solutions/export-factory-local-crm">{'外贸工厂本地化 CRM 方案' if zh else 'Export Factory Local-First CRM'}</a> · <a href="{pfx}/tools/domain-health-checker">{'发件域名 DNS 健康体检' if zh else 'Domain DNS Health Checker'}</a> · <a href="{pfx}/tools/ramp-up-calculator">{'安全养号排期计算器' if zh else 'Safe Ramp-Up Calculator'}</a></p>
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
                "用人民币成本、汇率和目标毛利率核对 EXW、FOB 与 CIF 试算，空运预算单列。按四位美元单价计算总额。可复制或打印所选方案的客户预览。"
                if zh
                else "Compare EXW, FOB and CIF prices from CNY costs and USD freight. Check the gross margin, estimate air costs separately and copy a buyer preview."
            ),
            fq_body,
            fq_schemas,
            active_nav="tools",
        )

        # 8H. FREE INTERACTIVE TOOL #6 (N5): /tools/send-time-window-planner (+ /zh/tools/send-time-window-planner)
        st_url = f"{site_url}{pfx}/tools/send-time-window-planner"
        st_desc, st_faqs = planner_intro(zh)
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
                "description": st_desc,
                "dateModified": LASTMOD_TOKEN,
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
        {planner(zh, pfx, LASTMOD_TOKEN, asset_v['time-window.mjs'])}

        <h2 style="margin-top:30px">{'相关工具' if zh else 'Related tools'}</h2>
        <div class="tool-switcher" role="navigation" aria-label="{'免费外贸合规与发信工具切换' if zh else 'Free export deliverability and outreach tools'}">
          <a class="tool-switch-tab" href="{pfx}/tools">🧰 {'全部工具' if zh else 'All Tools'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/domain-health-checker">🛡️ {'1. 域名 DNS 体检' if zh else '1. DNS Health Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/cold-email-deliverability-checker">✍️ {'2. 开发信文案体检' if zh else '2. Email Copy Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/spf-dmarc-record-generator">⚙️ {'3. SPF/DMARC 生成器' if zh else '3. SPF/DMARC Generator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/ramp-up-calculator">📈 {'4. 安全养号计算器' if zh else '4. Ramp-Up Calculator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/export-quote-fob-cif-calculator">🚢 {'5. FOB/CIF 报价计算器' if zh else '5. FOB/CIF Quote Calc'}</a>
          <a class="tool-switch-tab active" href="{pfx}/tools/send-time-window-planner">🌍 {'6. 跨时区发信排期' if zh else '6. Send-Time Planner'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/container-cbm-load-calculator">📦 {'7. 集装箱 CBM 测算' if zh else '7. Container CBM Calc'}</a>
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
            st_desc,
            st_body,
            st_schemas,
            active_nav="tools",
        )

        # 8I. FREE INTERACTIVE TOOL #7 (N5): /tools/container-cbm-load-calculator (+ /zh/tools/container-cbm-load-calculator)
        cbm_url = f"{site_url}{pfx}/tools/container-cbm-load-calculator"
        cbm_title, cbm_desc, cbm_faqs, cbm_controls = cbm_content(zh, pfx, LASTMOD_TOKEN)
        cbm_schemas = [
            {"@type": "WebApplication", "@id": cbm_url+"#app", "name": cbm_title,
             "url": cbm_url, "applicationCategory": "BusinessApplication", "operatingSystem": "Web",
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
             "isAccessibleForFree": True, "publisher": {"@id": site_url+"/#organization"}, "author": {"@id": site_url+"/#organization"},
             "description": cbm_desc, "inLanguage": "zh-CN" if zh else "en"},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": site_url+(pfx or '/')},
                {"@type": "ListItem", "position": 2, "name": "免费工具" if zh else "Free Tools", "item": site_url+pfx+"/tools"},
                {"@type": "ListItem", "position": 3, "name": cbm_title, "item": cbm_url}]},
            tool_faq_schema(cbm_faqs),
        ]
        cbm_body = f"""
    <!-- kb:BN-F-0001 -->
    <section class="section">
      <div class="container">
        <p style="font-size:13px;color:var(--muted);margin-bottom:14px"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/tools">{'免费工具' if zh else 'Free Tools'}</a> / {'集装箱 CBM 与拼箱整柜测算器' if zh else 'Container CBM &amp; LCL vs FCL Calculator'}</p>
        <div class="tool-switcher" role="navigation" aria-label="{'免费外贸合规与装柜工具切换' if zh else 'Free export compliance and logistics tools'}">
          <a class="tool-switch-tab" href="{pfx}/tools">🧰 {'全部工具' if zh else 'All Tools'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/domain-health-checker">🛡️ {'1. 域名 DNS 体检' if zh else '1. DNS Health Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/cold-email-deliverability-checker">✍️ {'2. 开发信文案体检' if zh else '2. Email Copy Check'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/spf-dmarc-record-generator">⚙️ {'3. SPF/DMARC 生成器' if zh else '3. SPF/DMARC Generator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/ramp-up-calculator">📈 {'4. 安全养号计算器' if zh else '4. Ramp-Up Calculator'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/export-quote-fob-cif-calculator">🚢 {'5. FOB/CIF 报价计算器' if zh else '5. FOB/CIF Quote Calc'}</a>
          <a class="tool-switch-tab" href="{pfx}/tools/send-time-window-planner">🌍 {'6. 跨时区发信排期' if zh else '6. Send-Time Planner'}</a>
          <a class="tool-switch-tab active" href="{pfx}/tools/container-cbm-load-calculator">📦 {'7. 集装箱 CBM 测算' if zh else '7. Container CBM Calc'}</a>
        </div>

        {cbm_controls}

        <div class="dhc-card" style="margin:20px 0;border-left:4px solid var(--accent,#2563eb)">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap">
            <div style="flex:1 1 380px">
              <h2 style="margin:0 0 6px;font-size:19px">{'装柜体积算清后，如何在本机管理海外买家、邮箱与 WhatsApp 跟进？' if zh else 'Container Volume Calculated. Now Manage Importers, Email, and WhatsApp Locally.'}</h2>
              <p style="margin:0;font-size:14px;color:var(--ink-2)">{'装柜测算只是报价前的一步。BuyerNova 桌面端把外贸买家发现、邮箱 MX/SPF/DMARC 核验、邮箱 + WhatsApp 本地 CRM 与跟进提醒全部留在你的 Mac / Windows 本机硬盘里，不上传客户名单。' if zh else 'CBM planning is one step before quoting. BuyerNova Desktop keeps importer discovery, MX/SPF/DMARC verification, and your Email + WhatsApp CRM directly on your Mac or Windows disk without uploading prospect lists.'}</p>
              <p style="margin:8px 0 0;font-size:13px;color:var(--muted)">{'相关方案与实战文档：' if zh else 'Related solutions &amp; docs: '}<a href="{pfx}/solutions/export-factory-local-crm">{'外贸工厂本地化 CRM 方案' if zh else 'Export Factory Local-First CRM'}</a> · <a href="{pfx}/docs/handle-b2b-export-price-objections-without-discounting-guide">{'外贸不降价报价谈判手册' if zh else 'Handle Export Price Objections'}</a> · <a href="{pfx}/tools/export-quote-fob-cif-calculator">{'FOB/CIF 报价计算器' if zh else 'FOB/CIF Quote Calculator'}</a></p>
            </div>
            <div style="display:flex;gap:10px;flex-wrap:wrap">
              <a class="btn btn-primary" href="{pfx}/download">{'免费下载 BuyerNova 桌面端' if zh else 'Download BuyerNova Desktop'}</a>
              <a class="btn btn-secondary" href="{pfx}/pricing">{'查看一次性买断方案' if zh else 'One-Time License Pricing'}</a>
            </div>
          </div>
        </div>

        {request_form(zh, "cbm")}
        {faq_block(cbm_faqs, zh)}
      </div>
    </section>"""
        write_page("/tools/container-cbm-load-calculator", zh,
                   f"{cbm_title} | {bname}", cbm_desc, cbm_body, cbm_schemas, active_nav="tools")

        # 8J. WAVE-5 FREE INTERACTIVE LOCAL-BROWSER TOOLS (5 EN + 5 ZH URLs)
        from lib.wave5_tools_pages import (
            build_tco_calculator_page,
            build_subject_checker_page,
            build_spf_inspector_page,
            build_dmarc_rua_reader_page,
            build_incoterms_ddp_page,
        )
        for w5_slug, w5_code, w5_builder in (
            ("export-crm-tco-calculator", "tco", build_tco_calculator_page),
            ("b2b-email-subject-line-deliverability-checker", "slc", build_subject_checker_page),
            ("spf-lookup-flattening-inspector", "spfi", build_spf_inspector_page),
            ("dmarc-rua-aggregate-xml-reader", "rua", build_dmarc_rua_reader_page),
            ("icp-incoterms-landed-margin-calculator", "ddp", build_incoterms_ddp_page),
        ):
            w5_title, w5_desc, w5_body, w5_schemas = w5_builder(
                zh, site_url, w5_bundle_href, request_form(zh, w5_code), LASTMOD_TOKEN, bname
            )
            write_page(f"/tools/{w5_slug}", zh, w5_title, w5_desc, w5_body, w5_schemas, active_nav="tools")

        # 8B. CONTACT, TEAM DEMO & ENTERPRISE INQUIRY PAGE: /contact
        contact_body = f"""
    <section class="section">
      <div class="container">
        <!-- kb:BN-F-0001 -->
        <div class="dt-head">
          <h1>{'联系 BuyerNova 团队预约演示或获取安装支持' if zh else 'Contact BuyerNova for Team Demos and Setup Help'}</h1>
          <p>{'联系 BuyerNova 团队，预约面向外贸企业的客户研究与 CRM 演示，或提交安装和激活问题。演示申请请注明产品与目标市场，安装问题请提供系统版本和已脱敏的报错信息。请勿附上客户名单、密码或完整授权码。' if zh else 'Contact BuyerNova to arrange a buyer research and CRM demo or get help with installation and activation. For a demo, share your product category and target market. For support, provide your operating system and a redacted error message. Keep passwords and license keys private.'}</p>
          <p class="dt-by">{'由' if zh else 'By'} <a href="{pfx}/about">BuyerNova</a> · {'更新于' if zh else 'Updated'} <time datetime="{LASTMOD_TOKEN}">{LASTMOD_TOKEN}</time></p>
        </div>
        <div class="grid-2" style="gap:24px;align-items:start">
          <div class="card">
            <h2>{'提交咨询或预约演示' if zh else 'Send an Inquiry / Request a Live Demo'}</h2>
            <form id="bnContactForm" action="/api/contact" method="POST" style="display:grid;gap:12px;margin-top:12px">
              <input type="text" name="_gotcha" style="display:none" tabindex="-1" autocomplete="off">
              <input type="hidden" name="source_site" value="{esc(site_url)}">
              <input type="hidden" name="page_lang" value="{'zh' if zh else 'en'}">
              <input type="hidden" name="first_touch_attribution" id="bnAttrField" value="">
              <label style="font-size:13px;font-weight:600;color:var(--ink)">{'您的称呼与公司名称' if zh else 'Your Name & Company'}
                <input name="name" required placeholder="{'例如：陈经理 · 外贸出口事业部' if zh else 'e.g. Alex Chen · Global Export Co.'}" style="width:100%;margin-top:5px;padding:10px 12px;border-radius:10px;border:1px solid rgba(11,13,18,0.18);background:#FFFFFF;color:var(--ink)">
              </label>
              <label style="font-size:13px;font-weight:600;color:var(--ink)">{'联系邮箱（如需微信或 WhatsApp 回复，可在下方留言中注明）' if zh else 'Work email (include an alternative contact in your message if needed)'}
                <input type="email" name="email" required maxlength="200" autocomplete="email" placeholder="name@company.com" style="width:100%;margin-top:5px;padding:10px 12px;border-radius:10px;border:1px solid rgba(11,13,18,0.18);background:#FFFFFF;color:var(--ink)">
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
                <textarea name="message" rows="4" maxlength="2000" required placeholder="{'例如：我们做工业五金/家居/美妆出口，想开发欧洲中小独立品牌，目前缺客户邮箱和CRM跟进…' if zh else 'Tell us what you export, target countries, team size, and whether you run Windows or macOS...'}" style="width:100%;margin-top:5px;padding:10px 12px;border-radius:10px;border:1px solid rgba(11,13,18,0.18);background:#FFFFFF;color:var(--ink)"></textarea>
              </label>
              <button class="btn btn-primary" type="submit">{'提交咨询 →' if zh else 'Send Inquiry →'}</button>
              <p id="bnContactMsg" role="status" aria-live="polite" style="font-size:13px;color:var(--accent);font-weight:600;margin:0"></p>
            </form>
          </div>
          <div class="card">
            <h2>{'需要先核对哪些信息？' if zh else 'What details help us reproduce a problem?'}</h2>
            <p>{'在' if zh else 'On a Mac, open'} <a href="https://support.apple.com/en-us/109033">{'苹果菜单中选择“关于本机”' if zh else 'About This Mac'}</a>{'查看 macOS 版本。在 Windows 中打开' if zh else '. On Windows, go to'} <a href="https://support.microsoft.com/en-us/windows/experience/find-information-about-your-windows-device?ad=us&amp;rs=en-us&amp;ui=en-us">{'设置、系统、关于' if zh else 'Settings › System › About'}</a>{'查看版本。只需写下系统版本，请隐去序列号与设备标识。' if zh else '. Send the OS version only. Exclude serial numbers and device identifiers.'}</p>
            <p>{'如果表单无法确认保存，请保留输入并联系' if zh else 'If the form cannot confirm receipt, keep your text and contact'} <a href="mailto:{esc(brand['supportEmail'])}">{esc(brand['supportEmail'])}</a>.</p>
            {f'<p>官方微信 <code>{esc(brand["wechatId"])}</code></p>' if zh and brand.get('wechatId') else ''}
            <p>{'提交时会附带来源分类和入口页。请先阅读' if zh else 'Requests include a source category and entry page when available. Read our'} <a href="{pfx}/privacy">{'隐私说明' if zh else 'privacy notice'}</a>.</p>
            <div class="dt-actions">
              <a class="btn btn-secondary btn-sm" href="{pfx}/download">{'安装和校验' if zh else 'Installation and checksums'}</a>
              <a class="btn btn-secondary btn-sm" href="{pfx}/pricing">{'对比套餐' if zh else 'Compare plans'}</a>
            </div>
          </div>
        </div>
        <section class="dt-guide">
          <h2>{'如何选择合适的支持渠道？' if zh else 'Which channel should I use?'}</h2>
          <div class="dt-scroll" tabindex="0" role="region" aria-label="{'支持渠道' if zh else 'Support channels'}">
            <table>
             <thead><tr><th>{'问题' if zh else 'Request'}</th><th>{'渠道' if zh else 'Channel'}</th><th>{'适合提供的资料' if zh else 'What to include'}</th></tr></thead>
             <tbody>
              <tr><th scope="row">{'客户研究演示' if zh else 'Buyer research demo'}</th><td>{'上方表单' if zh else 'Form above'}</td><td>{'品类、目标市场和想验证的工作流程' if zh else 'Product, market and the workflow to demonstrate'}</td></tr>
              <tr><th scope="row">{'安装与激活' if zh else 'Setup or activation'}</th><td>{'支持邮箱' if zh else 'Support email'}</td><td>{'系统与软件版本、发生问题的步骤和脱敏错误提示' if zh else 'OS, app version, step and redacted error text'}</td></tr>
              <tr><th scope="row">{'可公开的功能建议' if zh else 'Public feature request'}</th><td><a href="{esc(brand['buyerRadarRepoUrl'])}/issues">GitHub Issues</a></td><td>{'先查看' if zh else 'Start with the'} <a href="https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-an-issue">{'问题提交指南' if zh else 'GitHub issue guide'}</a>{'，仅用虚构示例复现。' if zh else '. Use fictional examples only.'}</td></tr>
             </tbody>
            </table>
          </div>
        </section>
        <section class="dt-guide dt-split">
          <div>
          <h2>{'工单编号代表什么？' if zh else 'What does a ticket ID confirm?'}</h2>
          <p>{'编号表示咨询已保存在网站。支持人员需要另行核对付款和授权。若已有编号，请在后续邮件中引用它，避免重复登记。' if zh else 'An ID confirms that the website saved your request. Payment and license status require separate checks. Quote the ticket in follow-up emails so the team can locate the original request.'}</p>
          <h3>{'重现问题时该写什么？' if zh else 'What would a useful report look like?'}</h3>
          <ol>
            <li>{'记录操作系统版本、下载页及最后成功的一步。' if zh else 'Note your OS version, the download page and the last step that worked.'}</li>
            <li>{'写下提示原文，如“打开安装包后出现系统提示”。不要附付款资料或激活口令。' if zh else 'Describe when the warning appeared and quote its exact wording. Leave out payment details and activation passes.'}</li>
            <li>{'需要提供截图时，只截报错区域，遮盖客户名称、邮箱和账号。工单保存后记下编号。' if zh else 'If support needs a screenshot, crop to the error and cover customer names, addresses and account details. Keep your ticket ID.'}</li>
          </ol>
          </div>
          <figure><img src="/assets/support-redaction.svg" alt="{'示例支持记录中的邮箱和口令被遮盖' if zh else 'Sample report showing the system and last action, with email and pass masked'}" width="640" height="336" loading="lazy" decoding="async">
          <figcaption>{'脱敏示例。系统版本和操作步骤保留，账号信息遮盖。' if zh else 'Example redaction. Keep the system version and last action visible. Cover the account details.'}</figcaption></figure>
        </section>
      </div>
    </section>"""
        write_page(
            "/contact", zh,
            f"{'联系 BuyerNova 团队与桌面安装支持' if zh else 'Contact BuyerNova for Demos and Support'}",
            ("联系 BuyerNova 团队预约本机外贸客户研究与 CRM 演示，咨询企业采购、macOS 和 Windows 安装、激活或版本校验。查看支持渠道、提交前的脱敏清单和工单保存说明。"
             if zh else "Contact BuyerNova for a buyer research demo, CRM setup or desktop installation help. See what to include, how to redact details and how to keep a receipt."),
            contact_body,
            [{"@type":"ContactPage","name":"联系 BuyerNova 团队" if zh else "Contact BuyerNova",
              "about":{key:licensing_schema[key] for key in ("@type","@id","name","operatingSystem","applicationCategory","softwareVersion")},
              "url":site_url+pfx+"/contact", "author":{"@id":site_url+"/#organization"},
              "mainEntity":{"@id":site_url+"/#organization"}},
             {"@type":"BreadcrumbList","itemListElement":[
                {"@type":"ListItem","position":1,"name":"首页" if zh else "Home","item":site_url+(pfx or '/')},
                {"@type":"ListItem","position":2,"name":"联系 BuyerNova 团队" if zh else "Contact BuyerNova","item":site_url+pfx+"/contact"}]}],
            active_nav="contact",
        )

        # 9. INDIVIDUAL DOC ARTICLES: /docs/<slug>
        for a in articles:
            art_url = f"{site_url}{pfx}/docs/{a['slug']}"
            article_image, _, article_visual = guide_visual("/docs/" + a["slug"], zh)
            art_schema = [
                {
                    "@type": "Article" if a["slug"] == "b2b-cold-email-real-world-deliverability-reply-benchmark-2026" else "TechArticle",
                    "headline": a["titleZh"] if zh else a["titleEn"],
                    "description": a["summaryZh"] if zh else a["summaryEn"],
                    "datePublished": f"{a['datePublished']}T00:00:00+08:00",
                    "dateModified": f"{a['dateModified']}T00:00:00+08:00",
                    "author": {"@type": "Person", "name": brand["founderName"], "url": f"{site_url}{pfx}/about"},
                    "publisher": {"@id": f"{site_url}/#organization"},
                    "image": f"{site_url}{article_image}",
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
                            "2026 年 1,263 个域名的硬退信、入站分类与诊断记录（匿名汇总）"
                            if zh
                            else "2026 aggregate hard bounces, inbound categories and diagnostics for a 1,263-domain study"
                        ),
                        "description": a["summaryZh"] if zh else a["summaryEn"],
                        "url": art_url,
                        "creator": {"@id": f"{site_url}/#organization"},
                        "temporalCoverage": "2026-11-30/2026-12-13",
                        "measurementTechnique": "Aggregate counts of first-contact domains, verification tags, classified inbound messages and diagnostic records. No inbox placement measurement.",
                        "variableMeasured": [
                            "Hard bounces by verification tag",
                            "Inbound labels by message and account",
                            "SMTP diagnostic entries by recorded code",
                            "First contact domain suffix counts",
                        ],
                        "distribution": [
                            {"@type": "DataDownload", "encodingFormat": "text/csv",
                             "name": name_zh if zh else name_en, "contentUrl": site_url + path}
                            for path, name_zh, name_en in [
                                ("/assets/buyernova-2026-12-13-bounces.csv", "核验标签与硬退信", "Verification tags and hard bounces"),
                                ("/assets/buyernova-2026-12-13-inbound.csv", "入站消息分类", "Inbound labels"),
                                ("/assets/buyernova-2026-12-13-diagnostics.csv", "退信日志代码", "Diagnostic codes"),
                                ("/assets/buyernova-2026-12-13-suffixes.csv", "按域名后缀分组", "Domain suffixes"),
                            ]
                        ],
                        "isAccessibleForFree": True,
                        "license": "https://creativecommons.org/licenses/by/4.0/",
                    }
                )























































            faq_items = a.get("faqZh" if zh else "faqEn") or []
            if faq_items:
                art_schema.append(
                    {
                        "@type": "FAQPage",
                        "mainEntity": [
                            {
                                "@type": "Question",
                                "name": item["q"],
                                "acceptedAnswer": {"@type": "Answer", "text": item["a"]},
                            }
                            for item in faq_items
                        ],
                    }
                )

            same_cat = [x for x in articles if x["slug"] != a["slug"] and x["categoryEn"] == a["categoryEn"]]
            others = [x for x in articles if x["slug"] != a["slug"] and x not in same_cat]
            others.sort(key=feature_date, reverse=True)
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
            reading_body = a['bodyHtmlZh'] if zh else a['bodyHtmlEn']
            if a["slug"] != "b2b-cold-email-real-world-deliverability-reply-benchmark-2026":
                reading_body = guide_outline(reading_body, zh)
            guide_share = copy_summary(zh, share_takeaway, a["summaryZh"] if zh else a["summaryEn"], asset_v["guide-copy.js"], a["slug"])
            if a["slug"] == "export-crm-3-year-tco-local-vs-cloud":
                assert reading_body.count("<!-- crm-cost -->") == 1
                reading_body = reading_body.replace("<!-- crm-cost -->", crm_cost(zh, pricing, asset_v["crm-cost.mjs"]))
            if a["slug"] == QUOTE_COMPARE_SLUG:
                assert reading_body.count("<!-- quote-compare -->") == 1
                reading_body = reading_body.replace("<!-- quote-compare -->", quote_compare(zh, asset_v["quote-compare.mjs"]))
            if a.get("verifiedRelease"):
                guide_action = reviewed_guide_links(zh, pfx)
            else:







                guide_action = f"""        <div class="card" style="margin-top:24px;border:1.5px solid var(--accent);background:linear-gradient(135deg,rgba(14,165,233,0.10),rgba(15,23,42,0.75))">
          <span class="card-badge">{'本机试用与购买说明' if zh else 'DESKTOP TRIAL AND PURCHASE'}</span>
          <h2 style="margin-top:8px">{'在自己的电脑上核对安装与试用条件' if zh else 'Check installation and trial options'}</h2>
          <p>{'Mac 和 Windows 可先试搜 3 次。在下载页核对安装包与校验值，阅读安全说明后再决定是否安装。付费方式和抵扣条件以结账页面为准。' if zh else 'Try three searches on Mac or Windows. Review the download, checksum and security notes first. Check the terms for your selected plan and payment method at checkout.'}</p>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px">
            <a class="btn btn-primary btn-sm" href="{pfx}/products/buyer-radar">⬇️ {'免费下载 BuyerNova →' if zh else 'Free Download BuyerNova →'}</a>
            <a class="btn btn-secondary btn-sm" href="{pfx}/pricing">💳 {'价格与开通方式 →' if zh else 'Pricing &amp; activation →'}</a>
          </div>
          <div style="font-size:12px;color:var(--muted)">{'客户记录存本机 SQLite · 邮件、远程模型与检索需要联网' if zh else 'Local SQLite records · Mail, remote models and research use network services'}</div>
        </div>"""
            answer_refs = {"safe-cold-email-warmup-5-gate-verification":["/assets/desktop-defaults-5.1.0.txt","下载版设置 A–B","Release defaults A–B"],"hard-bounce-vs-soft-bounce-cold-email-5-percent-rule":["/assets/desktop-defaults-5.1.0.txt","邮箱设置 B、D","Mailbox defaults B and D"],"b2b-cold-email-domain-authentication-benchmark-2026":["https://www.rfc-editor.org/rfc/rfc7208.html#section-4.6.4","查 SPF 规范","SPF lookup limit"],"spf-10-dns-lookup-limit-rfc-8058-one-click-unsubscribe-guide":["https://www.rfc-editor.org/rfc/rfc7208.html#section-4.6.4","查 RFC 7208 §4.6.4","RFC 7208 §4.6.4"],"migrate-cloud-crm-csv-to-local-first-sqlite-export-crm-guide":["https://www.sqlite.org/backup.html","查 SQLite 备份规范","SQLite Backup API"],"verify-buyernova-local-first-privacy-network-audit":["/assets/desktop-defaults-5.1.0.txt","查备份规则 E","Backup settings E"]}
            answer_source = ""
            if a["slug"] in answer_refs:
                ref_url, ref_cn, ref_en = answer_refs[a["slug"]]
                answer_source = f' <a class="bn-cite" href="{esc(ref_url)}">[1] {ref_cn if zh else ref_en}</a>'
            if a["slug"] == "b2b-cold-email-real-world-deliverability-reply-benchmark-2026":
                answer_source = '<span class="obs-source-inline"> <a href="#study-1">[1] {}</a> · <a href="#study-2">[2] {}</a></span>'.format("硬退信分母" if zh else "Hard-bounce denominators", "消息与账号" if zh else "Messages and accounts")
            art_body = f"""
    <article class="section">
      <div class="container prose">
        <p style="font-size:13px;color:var(--muted)"><a href="{pfx or '/'}">{'首页' if zh else 'Home'}</a> / <a href="{pfx}/docs">{'实战教程' if zh else 'Docs'}</a> / {esc(a['categoryZh'] if zh else a['categoryEn'])} · Updated {esc(a['dateModified'])}</p>
        <h1>{esc(a['titleZh'] if zh else a['titleEn'])}</h1>
        <div class="quick-answer">
          <strong>{'核心结论速览 (Quick Answer)' if zh else 'Quick Answer'}</strong>
          <p style="margin:0">{esc(a['quickAnswerZh'] if zh else a['quickAnswerEn'])}{answer_source}</p>
        </div>
        {reading_body}
        {article_visual}
        <nav class="card related-docs" style="margin-top:32px" aria-label="{'相关文章' if zh else 'Related playbooks'}">
          <h2 style="font-size:18px;margin:0 0 10px">{'相关文章' if zh else 'Related Playbooks'}</h2>
          <ul class="check-list" style="margin:0">{related_html}</ul>
        </nav>
{guide_share}
{guide_action}
      </div>
    </article>"""

            if zh:
                art_body = art_body.replace(' · Updated ', ' · 更新于 / Updated ').replace('核心结论速览 (Quick Answer)', '先看结论')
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
        <p>{'BuyerNova 桌面端把客户记录存入工作区的本机 SQLite 数据库。网站表单、授权和支付需要在线处理。桌面端的检索、邮箱、远程模型与通知会连接相应的服务。我们不出售个人或企业数据。' if zh else 'BuyerNova Desktop keeps CRM records in a local SQLite workspace. Forms, licensing and payments use online services. Research, email, remote models and alerts can also transfer data. We do not sell personal or business data.'}</p><!-- kb:BN-F-0040, BN-F-0209, BN-F-0210, BN-F-0211, BN-F-0212 -->

        <h2>{'1. 引言与数据控制者' if zh else '1. Introduction & Data Controller'}</h2>
        <p>{'buyernova.com 网站、BuyerNova 桌面软件及配套免费工具（含开源 SEO & GEO Auditor Chrome 扩展与命令行工具）由独立软件开发者 Hugo He（中国江苏常州）运营。本隐私政策说明我们如何收集、使用、存储和保护您在使用本网站、软件及免费工具时的信息。' if zh else 'buyernova.com, BuyerNova Desktop Software, and our free companion tools (including the open-source SEO & GEO Auditor Chrome Extension and CLI) are operated by Hugo He, an independent software developer based in Changzhou, Jiangsu, China. This Privacy Policy explains how we collect, use, store, and protect your information.'}</p>

        <h2>{'2. 我们收集的信息' if zh else '2. Information We Collect'}</h2>
        <ul>
          <li><strong>{'授权激活与联系表单' if zh else 'Licensing & Contact Forms'}：</strong>{'在线领取授权会向授权服务提供激活口令、机器码和换机选项。提交支持或资料申请时，表单会发送您填写的内容（如姓名或公司、邮箱、问题和可选的订单信息），以及申请项目和页面语言。网站同时记录提交时间与可用的国家或地区代码。请勿提交密码、API 密钥或私人通信。' if zh else 'Online activation submits a pass code, machine ID and transfer option. Support and resource forms send the fields you enter, such as a name or company, email, question and optional order reference, plus the requested resource and page language. We record the submission time and country code when available. Keep passwords, API keys and private correspondence out of forms.'}</li>
          <li><strong>{'支付信息（由 Creem 独立处理）' if zh else 'Payment Data (Processed by Creem)'}：</strong>{'Creem 负责在线结账。我们可收到订单和结账编号、购买方案、客户姓名与邮箱、国家或地区、实付金额、币种、付款状态，以及提供的机器码。我们不接收或保存您的完整支付卡号。' if zh else 'Creem handles online checkout. We can receive order and checkout references, plan, name, email address, country, amount, currency, payment status and the machine ID if provided. We do not receive or store your full card number.'}</li>
          <li><strong>{'基础技术访问数据' if zh else 'Technical & Analytics Data'}：</strong>{'Cloudflare 处理请求和安全相关技术信息。您允许统计后，Google Analytics 4（GA4）可处理页面访问、来源站点、设备信息和按钮事件，以帮助我们改进文档与工具。' if zh else 'Cloudflare processes technical requests and security information. If you allow analytics, Google Analytics 4 (GA4) can process visits, referring sites, device information and button events to help us improve our docs and tools.'}</li>
        </ul>

        <h2>{'3. 桌面端、扩展与在线工具的存储及连接' if zh else '3. Storage and connections in the app, extension and web tools'}</h2>
        <ul>
          <li><strong>{'BuyerNova 桌面端（macOS / Windows）' if zh else 'BuyerNova Desktop (macOS / Windows)'}：</strong>{'下载版 5.1.0 将客户与报价记录保存在本机 SQLite，附件另存。Mac 优先使用 Keychain。旧版组件在钥匙串失效时可回退到缺少钥匙串保护的文件。Windows 使用 DPAPI。系统凭据组件不可用时请暂停录入并联系管理员。卸载软件不会自动移除工作区、导出文件或备份。' if zh else 'The 5.1.0 download stores buyer and quote records in local SQLite databases and keeps attachments separately. On Mac it prefers Keychain. If that component fails, a local file fallback may lack Keychain protection. Windows uses DPAPI. Stop entering credentials if the system component is unavailable and consult IT. Uninstalling the app does not remove every workspace, export or backup.'}</li>
          <li><strong>{'备份目标' if zh else 'Backup destinations'}</strong> {'下载版 5.1.0 在云备份选项未设置时，可能默认向可用的 iCloud Drive（Mac）或 OneDrive（Windows）目录写入快照和附件副本。自选目录也可能同步。请在录入数据前查看每个工作区的目标。目录写入成功无法确认远端已同步。' if zh else 'If no cloud preference is saved, the 5.1.0 download can write snapshots and attachment copies to an available iCloud Drive folder on Mac or OneDrive folder on Windows by default. Custom folders may also sync. Check each workspace before entering data. A successful folder write cannot confirm remote sync.'}</li><!-- kb:BN-F-0217 -->
          <li><strong>{'桌面端的联网功能' if zh else 'Desktop connections'}</strong> {'检索会访问目标网站。地址核验会查询 DNS，SMTP 探测可能向邮件服务器提供待验邮箱。SMTP 发信会交付正文和所选附件，IMAP 同步会读取邮件。启用 Webhook 提醒可发送地址、主题与摘要。授权撤销检查和版本更新也可能联网。' if zh else 'Research visits websites. Address checks use DNS and may submit an address to a mail server during an SMTP probe. SMTP sends messages and selected files. IMAP sync retrieves mail. A configured Webhook can receive addresses, subjects and excerpts. Licence revocation checks and version updates can also go online.'}</li>
          <li><strong>{'AI 与名片' if zh else 'AI and business cards'}</strong> {'远程模型会收到任务提示和相关材料。下载版启用 AI 写作并配置可用视觉模型后，识别名片可能先发送图片。部分写作请求失败时可使用其他已配置的服务商重试。请先确认哪些服务可以接收这些材料。' if zh else 'Remote models receive task prompts and supporting material. In this download, when AI writing and a compatible vision model are configured, card recognition may send images to the provider first. Some failed writing requests can retry with another configured provider. Review which services may receive these materials first.'}</li>
          <li><strong>{'SEO & GEO Auditor Chrome 扩展与在线免费工具' if zh else 'SEO & GEO Auditor Chrome Extension & Free Web Tools'}：</strong>{'SEO &amp; GEO Auditor 扩展按需在浏览器中检查当前页并生成报告。邮件内容检查与 DNS 记录生成在浏览器内运行。在线域名诊断会把您输入的域名交给网站接口查询公开记录。' if zh else 'The SEO &amp; GEO Auditor extension checks the active page on demand and builds a report in the browser. The email content checker and DNS record generators run in the browser. Online domain diagnosis sends the domain you enter to our service to look up public records.'}</li>
        </ul>
        {policy_table(zh,"privacy")}
        <p>{'检查云盘设置时，参阅 ' if zh else 'Check your sync settings in '}<a href="https://support.apple.com/guide/icloud/set-up-icloud-drive-mm203b05aec8/icloud" rel="noreferrer">iCloud Drive</a> {'和' if zh else 'or'} <a href="https://support.microsoft.com/en-us/office/what-do-the-onedrive-icons-mean-11143026-8000-44f8-aaa9-67c985aa49b3" rel="noreferrer">OneDrive</a>{'。另见' if zh else '. See the '}<a href="{pfx}/security">{'安全说明' if zh else 'security overview'}</a>{'和' if zh else ' and '}<a href="{pfx}/docs/local-sqlite-crm-backup-migration-team-sync-guide">{'备份复核' if zh else 'backup checks'}</a>{'。' if zh else '.'}</p>

        <h2>{'4. 我们如何使用信息' if zh else '4. How We Use Your Information'}</h2>
        <ul>
          <li>{'发放和维护授权，办理换机并根据订单处理体验卡抵扣。' if zh else 'Issue and maintain licences, process device transfers and apply eligible pass credits.'}</li>
          <li>{'回复产品咨询、技术支持请求及发送版本安全更新通知；' if zh else 'Respond to product inquiries, technical support requests, and security/release notices;'}</li>
          <li>{'衡量文档、免费工具和下载页面的访问效果，持续优化产品体验；' if zh else 'Measure documentation and free-tool usefulness to improve user experience;'}</li>
          <li>{'防范滥用、欺诈订单、垃圾表单与安全威胁。' if zh else 'Prevent abuse, fraudulent orders, spam submissions, and security threats.'}</li>
        </ul>

        <h2>{'5. 处理数据的法律依据（GDPR 等适用法规）' if zh else '5. Legal Basis for Processing'}</h2>
        <p>{'我们依据以下合法基础处理信息：履行与您之间的 B2B 软件授权或商务沟通合同（发码、客服与退款）；您的明确同意（分析型 Cookie 与主动提交的咨询表单）；以及我们的正当合法权益（防止滥用、保障站点安全与改进软件质量）。' if zh else 'We process personal data based on: performance of a B2B software license or support request with you; your consent where required (analytics cookies and voluntary contact submissions); and our legitimate interests in website security, fraud prevention, and product improvement.'}</p>

        <h2>{'6. Cookie 与追踪技术' if zh else '6. Cookies & Tracking Technologies'}</h2>
        <p>{'本站不使用广告联盟或跨站再营销像素。统计默认关闭。您在本浏览器的选择保存在本地存储中。允许后，网站会在符合条件的页面加载 GA4，并在本机保存首次来源类别与入口路径。联系表单可以附上这两项。关闭后，本站会停止统计并清除该来源记录。您仍可阅读、使用工具或下载。' if zh else 'We do not use ad-network or cross-site retargeting pixels. Analytics is off by default. Your preference is saved in local storage in this browser. With permission, eligible pages load GA4 and store a source category and first entry path locally. Our contact form can include both. Turning analytics off stops measurement here and clears that attribution. Docs, tools and downloads remain available.'}</p>
        <div id="analytics-preferences" style="scroll-margin-top:110px;border:1px solid currentColor;border-radius:12px;padding:1.1rem" role="group" aria-labelledby="bnChoiceTitle">
          <strong id="bnChoiceTitle">{'本浏览器的访问统计' if zh else 'Analytics in this browser'}</strong>
          <p id="bnAnalyticsStatus" role="status" tabindex="-1">{'需要使用 JavaScript 管理此选项。' if zh else 'Enable JavaScript to manage this choice.'}</p>
          <div style="display:flex;gap:10px;flex-wrap:wrap">
            <button class="btn btn-secondary" type="button" id="bnStopStatistics" disabled>{'关闭统计' if zh else 'Turn analytics off'}</button>
            <button class="btn btn-secondary" type="button" id="bnAllowStatistics" disabled>{'允许统计' if zh else 'Allow analytics'}</button>
          </div>
          <p>{'识别到浏览器的全局隐私控制信号（GPC）时，本站会保持统计关闭。您可在浏览器设置中清除已有 Cookie 和本站数据。关闭统计不会删除此前已提交的咨询。' if zh else 'When your browser signals Global Privacy Control (GPC), analytics stays off. You can clear existing cookies and site data in browser settings. Turning analytics off does not erase earlier support requests.'}</p>
        </div>

        <h2>{'7. 信息共享与第三方服务商' if zh else '7. Sharing & Third-Party Service Providers'}</h2>
        <p>{'我们不出售、出租或交易个人信息。处理服务所需的数据可能交给 Cloudflare（网站托管、安全和工单存储）、Creem（支付与税务）、邮件服务商（支持回复），以及您允许的 Google 统计服务。配置咨询转发后，工单也可交给指定的 Webhook 或表单服务（如 Formspree）。法律要求时，我们会按规定披露。' if zh else 'We do not sell, rent or trade personal information. As needed for these services we use Cloudflare for hosting, security and ticket storage, Creem for checkout and tax, our email provider for support, and Google for analytics with your permission. If forwarding is configured, a ticket can also go to the selected Webhook or a form provider such as Formspree. We disclose information as required by law.'}</p>

        <h2>{'8. 数据保留与安全措施' if zh else '8. Data Retention & Data Security'}</h2>
        <p>{'成功提交的支持与资料申请在网站工单库中保留 90 天，可转入客户管理系统（CRM）供后续处理。收到工单号表示网站已保存，CRM 接收另行记录。90 天仅指网站工单副本，后续通信、CRM 和订单记录另行管理。' if zh else 'Support and resource requests are stored for 90 days in the website ticket store and can be transferred to our CRM for follow-up. A ticket ID confirms website storage. CRM receipt is recorded separately. The 90 days apply to the website copy only. CRM, correspondence and order records are managed separately.'}</p>
        <p>{'订单与授权记录根据商业售后与税务合规要求保留合理期限（通常在授权期满或交易完成后 3 至 7 年，或按适用法律要求）。我们采取HTTPS 传输加密、授权数字签名、访问控制与表单限流等措施。互联网传输仍有风险。' if zh else 'License and B2B transaction records are retained for a reasonable period required for license support and tax compliance (typically 3 to 7 years after transaction completion, or as required by law). We protect data with HTTPS in transit, signed licences, access controls and form rate limits. Online transfers still carry risk.'}</p>
        <p>{'核对处理记录时，请区分' if zh else 'Distinguish the '}<a href="{pfx}/contact">{'网站工单' if zh else 'support ticket'}</a>{'与' if zh else ' from the '}<a href="{pfx}/terms">{'授权与订单记录' if zh else 'licence and order record'}</a>{'。工单使用' if zh else '. Tickets use a '}<a href="https://developers.cloudflare.com/kv/api/write-key-value-pairs/" rel="noreferrer">{'存储过期时间' if zh else 'storage expiry'}</a>{'。' if zh else '.'}</p><!-- kb:BN-F-0212 -->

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
            "了解 BuyerNova 本机 CRM、云盘备份、桌面检索和 AI 功能、邮件、网站工单、支付与授权分别如何处理资料。核对保存位置、保留期限、访问统计选择和支持渠道。" if zh else "Review how BuyerNova handles local records, cloud folders, email, AI requests, website tickets, analytics choices, payments and licences.",
            privacy_body,
            [],
        )

        terms_body = f"""
    <section class="section">
      <div class="container prose">
        <div class="eyebrow">{'最后更新：' + LASTMOD_TOKEN + ' · 一次性付款 · 无自动续费' if zh else 'Last updated: ' + LASTMOD_TOKEN + ' · One-Time Payment · Zero Auto-Renewal'}</div>
        <h1>{'服务条款：授权、付款、换机与退款' if zh else 'Terms of Service: Licensing, Payment, Transfers & Refunds'}</h1>
        <p>{'本条款适用于 buyernova.com 与 BuyerNova 本地优先 B2B 买家研究与外贸 CRM 桌面软件的授权使用。所有方案均为一次性付款、无自动续费，海外线上订单由记录商户 Creem 处理；软件仅限合法 B2B 商业调研与合规企业联络使用。' if zh else 'These terms govern your use of buyernova.com and BuyerNova Local-First B2B Buyer Research and Export CRM desktop software. All plans are one-time payments with zero auto-renewal, processed by Creem as Merchant of Record for global orders, and are strictly for legitimate B2B buyer research and compliant business correspondence.'}</p>
        <h2>{'1. 我们是谁' if zh else '1. Who we are'}</h2>
        <p>{'BuyerNova 桌面软件和 buyernova.com 由个人软件开发者 Hugo He（中国江苏常州）开发和运营。联系邮箱：' if zh else 'BuyerNova desktop software and buyernova.com are developed and operated by Hugo He, an individual software developer based in Changzhou, Jiangsu, China. Contact: '}<a href="mailto:{esc(brand['supportEmail'])}">{esc(brand['supportEmail'])}</a>{'。我们在 1 个工作日内回复。' if zh else '. We reply within 1 business day.'}</p>
        <h2>{'2. 软件是什么' if zh else '2. What the software is'}</h2>
        <p>{'BuyerNova 是运行在您自己 Mac 或 Windows 电脑上的外贸 B2B 买家研究与客户关系管理（CRM）软件：研究企业公开官网、管理客户档案、邮件与 WhatsApp 跟进记录，以及生成报价单和形式发票。BuyerNova 不出售、不提供任何联系人名单或数据库；邮件通过您自己的企业邮箱发送。' if zh else 'BuyerNova is B2B buyer-research and CRM software that runs on your own Mac or Windows computer. It helps you research companies’ public websites, keep buyer records, email and WhatsApp follow-ups, and create quotations and proforma invoices. BuyerNova does not sell or supply contact lists or databases; emails are sent from your own company mailbox.'}</p>
        <h2>{'3. 授权' if zh else '3. License'}</h2>
        <p>{'购买后您获得在指定电脑（按机器码 BRM 绑定）上使用软件的非独占、不可转让授权，期限以所购套餐为准。可选 24 小时体验卡、专业 30 天卡、专业年卡或最多 5 台电脑的团队年卡。专业年卡每年含 2 次免费换绑。团队年卡每年共 5 次免费换绑。' if zh else 'A purchase gives you a non-exclusive, non-transferable license to use the software on the computer(s) bound to your machine code (BRM) for the term purchased. Choose a 24-hour pass, 30-day Pro licence, Pro annual or Team annual for up to 5 computers. Pro annual includes 2 free transfers per year. Team annual includes 5 transfers shared across the order.'}</p>
        {policy_table(zh,"terms")}
        <p>{'选择' if zh else 'Compare '}<a href="{pfx}/pricing">{'套餐和席位' if zh else 'plans and seats'}</a>{'后，按' if zh else ', then check the '}<a href="{pfx}/activate">{'激活说明' if zh else 'activation instructions'}</a>{'核对使用设备。' if zh else ' before binding a computer.'}</p><!-- kb:BN-F-0218 BN-F-0235 -->
        <h2>{'4. 付款' if zh else '4. Payment'}</h2>
        <p>{'所有方案均为一次性付款，不会自动续费。在线结账订单由我们的在线经销商 Creem 处理，Creem 是该订单的记录商户（Merchant of Record），负责收款与相关税费；微信 / 支付宝扫码付款由我们人工签发注册码。价格以价格页显示为准。24 小时体验卡在 48 小时内升级年卡时，联系客服即可全额抵扣。' if zh else 'All plans are one-time payments and never renew automatically. Online checkout orders are processed by our online reseller Creem, which acts as Merchant of Record and handles payment and applicable taxes. WeChat Pay / Alipay orders are fulfilled by us manually. Prices are as shown on the pricing page. If you upgrade a 24-hour pass to an annual plan within 48 hours, contact support and the pass price is credited in full.'}</p>
        <p>{'使用 Creem 时，先核对' if zh else 'For Creem checkout, review the '}<a href="https://www.creem.io/buyer-terms/v2" rel="noreferrer">{'买家条款' if zh else 'buyer terms'}</a>{'和' if zh else ' and '}<a href="https://docs.creem.io/features/one-time-payment" rel="noreferrer">{'单次付款说明' if zh else 'one-time payment information'}</a>{'。账户与工单另见' if zh else '. For account and ticket data, see our '}<a href="{pfx}/privacy">{'隐私说明' if zh else 'privacy notice'}</a>{'。' if zh else '.'}</p>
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
            "阅读 BuyerNova 软件授权和使用条件。了解设备绑定、换机安排、一次性结账、体验卡升级抵扣和退款条件。联络企业前请核对所在地区和收件人地区的相关规定。" if zh else "Review BuyerNova licensing, seat transfers, one-time checkout, pass credit, refund conditions and responsible use of business contact information.",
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
        <h1>{'核对订单与激活状态' if zh else 'Check order and activation status'}</h1>
        <p id="orderStatusText" role="status" class="mid-status">{'正在核对订单。请保留付款凭证，暂勿重复付款。' if zh else 'Checking the order. Keep your receipt and avoid duplicate payment.'}</p>
        <div id="orderCodeBox" style="display:none;margin-top:16px;padding:20px;border:1px solid rgba(13,148,136,0.35);border-radius:14px;background:rgba(13,148,136,0.05)">
          <div id="orderPassWrap">
            <label for="orderPassCode" style="font-weight:700;font-size:14px;display:block;margin-bottom:6px">{'您的 BNO 激活口令，在要使用的电脑上输入' if zh else 'Your BNO pass for the computer you intend to use'}</label>
            <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center">
              <input id="orderPassCode" type="text" readonly style="flex:1;min-width:0;width:100%;flex-basis:230px;padding:11px 14px;font:800 18px/1.2 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:0.06em;border:1px solid var(--border);border-radius:9px;background:var(--bg);color:var(--ink)">
              <button type="button" id="btnCopyPassCode" class="btn btn-primary">📋 {'一键复制激活口令' if zh else 'Copy Activation Pass'}</button>
            </div>
          </div>

          <div style="margin-top:18px;padding-top:14px;border-top:1px solid var(--border)">
            <strong style="display:block;font-size:14px;margin-bottom:8px">{'还没安装客户端？点击下方直接下载最新版：' if zh else 'Need the desktop app? Download the latest installer:'}</strong>
            <div style="display:flex;gap:10px;flex-wrap:wrap">
              <a class="btn btn-secondary btn-sm" href="{esc(dl['windowsZipUrl'])}" target="_blank" rel="noopener">⬇ {'下载 Windows 电脑版 (.zip)' if zh else 'Download for Windows (.zip)'}</a>
              <a class="btn btn-secondary btn-sm" href="{esc(dl['macosDmgUrl'])}" target="_blank" rel="noopener">🍎 {'下载 macOS 苹果版 (.dmg)' if zh else 'Download for macOS (.dmg)'}</a>
              <a class="btn btn-primary btn-sm" href="{pfx}/docs/quickstart-installation-and-machine-code-activation" target="_blank" rel="noopener">📖 {'安装与激活指南 ↗' if zh else 'Installation and activation guide ↗'}</a>
            </div>
          </div>

          <ol id="orderPassSteps" style="margin-top:16px;margin-bottom:4px;font-size:14px;line-height:1.7">
            <li>{'打开 BuyerNova，在激活框中输入上方 <code>BNO-...</code> 口令，核对设备后点<strong>激活</strong>。' if zh else 'Open BuyerNova and enter your <code>BNO-...</code> pass. Check the device before selecting <strong>Activate</strong>.'}</li>
            <li>{'请私下保管口令，勿转发。换机前先核对已绑定设备和剩余额度。团队年卡最多绑定 5 台电脑，换机额度共用。' if zh else 'Store your pass privately. Check existing devices and the remaining allowance before a transfer. Annual Team supports up to five computers with a shared transfer allowance.'}</li>
          </ol>

          <details id="orderLegacyCodeWrap" style="display:none;margin-top:14px;font-size:12.5px;color:var(--muted)">
            <summary style="cursor:pointer">{'查看离线 BRK1 证书，仅适用于绑定的电脑' if zh else 'Offline BRK1 certificate for the bound computer'}</summary>
            <textarea id="orderCode" aria-label="{'离线 BRK1 证书' if zh else 'Offline BRK1 certificate'}" rows="4" readonly style="width:100%;margin-top:8px;font-family:monospace;font-size:12px"></textarea>
            <button type="button" id="btnCopyCode" class="btn btn-secondary btn-sm" style="margin-top:6px">📋 {'复制离线 BRK1 注册码' if zh else 'Copy offline BRK1 code'}</button>
          </details>
          <p id="orderCopyStatus" role="status"></p>
        </div>
        <p style="margin-top:18px;color:var(--muted)">{'如需核对订单，请联系 ' if zh else 'To review the order, contact '}{contact_line}{'，提供订单号即可。请勿发送激活口令或证书。' if zh else ' with your order ID. Keep the pass and certificate private.'}</p>
        {policy_table(zh,"order")}
        <p><a href="{pfx}/contact">{'联系支持' if zh else 'Contact support'}</a> · <a href="{pfx}/terms">{'授权条款' if zh else 'Licence terms'}</a> · <a href="{pfx}/refund">{'退款核对' if zh else 'Refund checks'}</a> · <a href="https://docs.creem.io/features/customer-portal" rel="noreferrer">{'Creem 订单帮助' if zh else 'Creem order help'}</a></p>
      </div>
    </section>"""
        write_page(
            "/activate/success",
            zh,
            f"{'订单与激活状态' if zh else 'Order and activation status'} | {bname}",
            "在 BuyerNova 付款返回页核对订单处理状态与激活方式。请保留付款凭证，分清正在处理中、需要核对、可用授权与已退款状态，并在指定电脑核对授权。" if zh else "Check your BuyerNova order and available activation details. Review the receipt, installation steps and help options before paying again.",
            success_body,
            [],
            indexable=False,
        )

        # 9d. Refund policy (/refund) — required by payment providers
        refund_body = f"""
    <section class="section">
      <div class="container prose">
        <div class="eyebrow">{'最后更新：' + LASTMOD_TOKEN + ' · 7 天退款条件 · 免费试搜 3 次' if zh else 'Last updated: ' + LASTMOD_TOKEN + ' · 7-Day Refund Conditions · 3 Free Searches'}</div>
        <h1>{'BuyerNova 7 天退款政策与授权换机保障' if zh else 'BuyerNova 7-Day Refund Policy & License Guarantees'}</h1>
        <p>{'购买后 7 天内，如遇下列技术问题且 48 小时内未解决，或月卡、年卡尚未激活，可申请全额退款。重复购买同一套餐会退还多付部分，请保留两笔订单的凭证。' if zh else 'Within 7 days of purchase, request a full refund for a qualifying technical fault unresolved after 48 hours or an unactivated monthly or annual licence. We refund the extra charge for a duplicate purchase of the same plan. Keep both receipts.'}</p>
        <h2>{'1. 先免费试用' if zh else '1. Try before you buy'}</h2>
        <p>{'每台电脑可免费试搜 3 次。购买前请先确认软件能在您的电脑上正常运行。' if zh else 'Every computer gets 3 free searches so you can confirm BuyerNova runs on your machine before paying.'}</p>
        <h2>{'2. 可以退款的情况' if zh else '2. When we refund'}</h2>
        <ul>
          <li>{'购买后 7 天内，如因技术故障无法在 Windows 10/11 或 macOS 12 及以上使用软件，且我们 48 小时内未能远程解决，可全额退款。' if zh else 'Within 7 days of purchase, a full refund is available if a technical fault prevents use on Windows 10/11 or macOS 12+ and we cannot resolve it remotely within 48 hours.'}</li>
          <li>{'重复付款或误购同一套餐：退还多付的部分。' if zh else 'Duplicate or accidental purchase of the same plan: the extra payment is refunded.'}</li>
          <li>{'月卡、年卡购买后 7 天内且注册码尚未激活：全额退款。' if zh else 'Monthly or annual plans within 7 days of purchase whose code has not been activated: full refund.'}</li>
        </ul>
        <h2>{'3. 不退款的情况' if zh else '3. When we do not refund'}</h2>
        <ul>
          <li>{'已激活的 24 小时体验卡。48 小时内升级年卡可联系支持全额抵扣体验卡价款。' if zh else 'An activated 24-hour pass. Upgrade to an annual plan within 48 hours and contact support for full credit.'}</li>
          <li>{'已激活且正常使用超过 7 天的授权不在上述技术故障退款范围内。' if zh else 'An activated licence that has worked normally for more than 7 days falls outside the technical fault refund described above.'}</li>
          <li>{'因违反授权条款（例如发送垃圾邮件）而停用的授权。' if zh else 'Licences revoked for a breach of the terms, such as sending spam.'}</li>
        </ul>
        <h2>{'4. 如何申请' if zh else '4. How to request a refund'}</h2>
        <p>{'请凭付款邮箱、订单号和设备号联系 ' if zh else 'Contact '}{contact_line}{'。通过 Creem 付款的订单在退款确认后原路退回，通常需要 5 至 10 个工作日，实际到账以原支付方式记录为准。请勿发送银行卡号、证书或激活口令。' if zh else ' with your payment email, order ID and machine ID. Confirmed Creem refunds go back to the original payment method. We estimate 5 to 10 business days for a confirmed refund. Check your payment statement for the actual credit. Keep card numbers, certificates and activation passes private.'}</p>
        {policy_table(zh,"refund")}
        <p>{'Creem 订单可查阅' if zh else 'For Creem orders, see the '}<a href="https://www.creem.io/buyer-terms/v2" rel="noreferrer">{'买家条款' if zh else 'buyer terms'}</a>{'和' if zh else ' and '}<a href="https://docs.creem.io/features/customer-portal" rel="noreferrer">{'订单帮助' if zh else 'customer portal guide'}</a>{'。' if zh else '.'}</p>
        <p><a href="{pfx}/contact">{'联系支持' if zh else 'Contact support'}</a> · <a href="{pfx}/terms">{'购买条款' if zh else 'Purchase terms'}</a> · <a href="{pfx}/activate">{'核对激活状态' if zh else 'Activation guide'}</a> · <a href="{pfx}/pricing">{'确认方案' if zh else 'Confirm your plan'}</a></p>
      </div>
    </section>"""
        write_page(
            "/refund",
            zh,
            f"{'7 天退款政策与免费换机说明' if zh else '7-Day Refund Policy & License Transfers'} | {bname}",
            "核对 BuyerNova 退款资格与处理步骤。了解购买后 7 天内未解决的技术故障、未激活的月卡或年卡、重复下单、退款申请和入账记录，用订单凭证与支持团队核对。" if zh else "Check BuyerNova refund conditions, unresolved faults, unactivated monthly or annual licences, duplicate charges, request details and payment records.",
            refund_body,
            [],
        )

    # 10. Emit sitemap.xml, robots.txt, llms.txt, IndexNow key & 404.html
    ledger_txt = json.dumps(dict(sorted(lastmod_new.items())), ensure_ascii=False, indent=2) + "\n"
    if not LASTMOD_FILE.is_file() or LASTMOD_FILE.read_text(encoding="utf-8") != ledger_txt:
        LASTMOD_FILE.write_text(ledger_txt, encoding="utf-8")
        print(f"[INFO] {LASTMOD_FILE.relative_to(ROOT)} updated (page content changed). Commit it with the change.")
    # Cloudflare Pages also serves every nested index. Redirect only
    # known, indexable document paths to their existing canonical URLs.
    paths = sorted(u.removeprefix(site_url) for u, _ in sitemap_routes)
    if len(paths) != len(set(paths)) or not all(re.fullmatch(r"/[a-z0-9/-]*", p) for p in paths):
        raise ValueError("Expected unique sitemap paths on the configured host")
    source = ("// Generated by build.py from the public sitemap.\n"
              "export const publicPaths = new Set(" + json.dumps(paths, indent=2) + ");\n")
    target = ROOT / "lib/public-paths.js"
    if not target.exists() or target.read_text(encoding="utf-8") != source:
        target.write_text(source, encoding="utf-8")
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
    # A revision changes article metadata, not the date of first publication.
    def rss_date(article):
        value = datetime.datetime.strptime(article['datePublished'], "%Y-%m-%d")
        return format_datetime(value.replace(tzinfo=datetime.timezone.utc), usegmt=True)

    for code, prefix, suffix, label in (("en", "", "En", "Export guides"), ("zh-CN", "/zh", "Zh", "外贸实战教程")):
        entries = []
        for a in sorted(articles, key=lambda row: row["datePublished"], reverse=True):
            url = esc(f"{site_url}{prefix}/docs/{a['slug']}")
            entries.append(f'  <item><title>{esc(a["title"+suffix])}</title><link>{url}</link>'
                           f'<guid>{url}</guid><pubDate>{rss_date(a)}</pubDate>'
                           f'<description>{esc(a["summary"+suffix])}</description></item>')
        (DIST / prefix.lstrip("/") / "feed.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0">\n<channel>\n'
            f'  <title>{esc(bname)} {label}</title>\n  <link>{esc(site_url)}{prefix}/docs</link>\n'
            f'  <language>{code}</language>\n  <description>{esc(brand["brandTagline"+suffix])}</description>\n'
            + "\n".join(entries) + "\n</channel>\n</rss>\n", encoding="utf-8")
    (DIST / f"{indexnow_key}.txt").write_text(indexnow_key, encoding="utf-8")
    (DIST / ".nojekyll").write_text("", encoding="utf-8")
    (DIST / "_headers").write_text(
        "/*\n"
        "  Strict-Transport-Security: max-age=31536000; includeSubDomains; preload\n"
        "  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: strict-origin\n"
        "  X-Frame-Options: SAMEORIGIN\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
        "  Cache-Control: public, max-age=300, s-maxage=3600, stale-while-revalidate=86400\n"
        "/api/*\n"
        "  ! Cache-Control\n  Cache-Control: no-store\n"
        "/assets/*\n"
        "  ! Cache-Control\n  Cache-Control: public, max-age=31536000, immutable\n"
        "/assets/screenshots/*\n"
        "  ! Cache-Control\n"
        "  Cache-Control: no-store\n"
        "/assets/pay-*\n  ! Cache-Control\n  Cache-Control: no-store\n"
        "/assets/buyernova-demo*\n  ! Cache-Control\n  Cache-Control: public, max-age=0, must-revalidate\n"
        "/assets/favicon.svg\n  ! Cache-Control\n  Cache-Control: public, max-age=0, must-revalidate\n"
        + "".join(f"{prefix}/{page}{variant}\n  ! Cache-Control\n  Cache-Control: {control}\n"
                  for prefix in ("", "/zh")
                  for page, control in (("pricing", "public, max-age=0, must-revalidate"),
                                        ("activate", "no-store"), ("activate/success", "no-store"),
                                        ("refund", "public, max-age=0, must-revalidate"),
                                        ("terms", "public, max-age=0, must-revalidate"))
                  for variant in ("", "/", ".html", "/index.html")),
        encoding="utf-8",
    )
    (DIST / "_redirects").write_text(
        "/tools/container-loading-calculator /tools/container-cbm-load-calculator 301\n"
        "/tools/container-loading-calculator/ /tools/container-cbm-load-calculator 301\n"
        "/zh/tools/container-loading-calculator /zh/tools/container-cbm-load-calculator 301\n"
        "/zh/tools/container-loading-calculator/ /zh/tools/container-cbm-load-calculator 301\n"
        "/docs/best-apollo-io-alternatives /docs/best-apollo-io-alternatives-for-export-factories-local-crm 301\n"
        "/zh/docs/best-apollo-io-alternatives /zh/docs/best-apollo-io-alternatives-for-export-factories-local-crm 301\n"
        "/docs/spf-dkim-dmarc-b2b-email-deliverability-guide /docs/b2b-cold-email-domain-authentication-benchmark-2026 301\n"
        "/zh/docs/spf-dkim-dmarc-b2b-email-deliverability-guide /zh/docs/b2b-cold-email-domain-authentication-benchmark-2026 301\n"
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
        f"- [Full Entity, Architecture, Pricing & Trust Dossier (llms-full.txt)]({site_url}/llms-full.txt): Product notes on local storage, optional network services, mailbox pacing, price references and distribution channels.",
        "",
        "## Flagship Commercial Software",
        f"- [BuyerNova {dl['latestVersion']}]({site_url}/products/buyer-radar): Desktop buyer research and export CRM. Verify sender identity, public contact roles and mailbox status separately.",
        f"- [SEO and GEO Website Auditor Chrome Extension & MCP (EN)]({site_url}/products/seo-geo-auditor): MIT open-source 13-check HTML vs DOM auditor, AI crawler readiness check, and eight-tool local stdio MCP server.",
        f"- [SEO 与 GEO 网站审计 Chrome 插件与本地 MCP 工具 (ZH)]({site_url}/zh/products/seo-geo-auditor): MIT 开源 13 项原始 HTML 与 DOM 双轨对比、AI 爬虫策略核查与 8 项本地 stdio MCP 工具。",
        f"- [Official Download & Install Guide (v{dl['latestVersion']})]({site_url}/download): OS auto-detection, direct macOS (.dmg) and Windows x64 (.zip) GitHub Releases installers, SHA-256 checksums, system requirements, and Gatekeeper / SmartScreen first-launch steps.",
        f"- [Local-First Data & Security Architecture]({site_url}/security): Local SQLite, separate attachments, iCloud Drive or OneDrive backup paths, remote services, the Mac Keychain fallback and Windows DPAPI.",
        f"- [About BuyerNova (EN)]({site_url}/about): Why BuyerNova is built as a Local-First B2B Buyer Research & Export CRM with local SQLite ownership, direct SMTP/IMAP sending, transparent one-time pricing, and the MIT open-source open-backlink-kit companion toolkit.",
        f"- [Integration checks (EN)]({site_url}/integrations): Gmail draft access, separate IMAP and SMTP checks, self-hosted WhatsApp Cloud API, and the eight MCP tools listed by open-backlink-kit 3.4.0 source.",
        f"- [BuyerNova glossary]({site_url}/glossary): Plain-language mail diagnostics, research terms and limits.",
        f"- [Compare B2B research and sales tools]({site_url}/alternatives): Review current vendor terms, estimate charges on the same sample and test a small migration.",
        *[f"- [{r['comp_name']} and BuyerNova]({site_url}{r['slug']}): {r['copy']['desc'][1]}"
          for r in load_json("data/comparisons.json")],
        f"- [Cognism and BuyerNova]({site_url}/alternatives/cognism): Objective engineering comparison between Cognism enterprise UK/EU SDR contracts and BuyerNova 24-language importer research with local SQLite CRM.",
        f"- [Export field guides]({site_url}/solutions): Practice cases, official sources and blank checklists.",
        f"- [外贸核查手册]({site_url}/zh/solutions): 按市场、行业和工厂流程查找核验案例与空白交接表。",
        *[f"- [{c['short'][lang]}]({site_url}{prefix}/solutions/{c['slug']}): {c['meta'][lang]}"
          for c in markets["routes"] for lang, prefix in ((1, ""), (0, "/zh"))],
        f"- [Pricing and licences]({site_url}/pricing): One-device plans cost $9 per 24-hour pass, $29 for 30 days or $199 per year. Team costs $499 per year for up to five devices. Listed CNY prices are shown separately. Confirm the currency and total before paying.",
        f"- [Purchase and activation]({site_url}/activate): Verify checkout options in Creem. Activation uses a BNO pass, device identifier (BRM) and device licence (BRK1). WeChat Pay and Alipay manual orders follow a separate confirmation process.",
        f"- [Official Release Changelog]({site_url}/changelog): Dated public releases, selected changes and SHA-256 installer verification.",
        "",
        "## Free Online Tools",
        f"- [Free export and email tools]({site_url}/tools): Check drafts, inspect DNS, plan a time window or compare cost and shipping scenarios.",
        f"- [外贸与邮箱工具]({site_url}/zh/tools): 检查开发信草稿、查询域名记录、核对买家当地时间、比较出口成本和装柜方案。",
        f"- [Free Domain Email Health & SPF/DKIM/DMARC Checker (EN)]({site_url}/tools/domain-health-checker): A user-initiated DNS check for MX, SPF, DMARC and common DKIM selectors. Review results with your provider before changing records.",
        f"- [免费外贸域名邮箱健康体检工具 (ZH)]({site_url}/zh/tools/domain-health-checker): 点击后查询 MX、SPF、DMARC 和常见 DKIM 选择器。修改记录前请向邮件服务商核对。",
        f"- [MX DNS and Null-MX Domain Email Verification Checker (EN)]({site_url}/tools/mx-smtp-mailbox-verifier): Live public DNS-over-HTTPS checker for MX hosts, RFC 7505 0 . Null-MX dead-mail records, SPF lookup budgets, DMARC, and support-ticket prefix traps.",
        f"- [外贸买家域名 MX 记录与 Null-MX 邮箱有效性在线检测工具 (ZH)]({site_url}/zh/tools/mx-smtp-mailbox-verifier): 通过公开 DoH 实时检查买家域名 MX、RFC 7505 空 MX、SPF 查询上限与售后工单前缀。",
        f"- [Cold email copy review]({site_url}/tools/cold-email-deliverability-checker): Draft feedback, placeholder checks and a separate SPF text review. Scores cannot predict delivery.",
        f"- [开发信文案检查]({site_url}/zh/tools/cold-email-deliverability-checker): 复核称呼、占位符和问题。SPF 文本检查不展开嵌套记录。",
        f"- [SPF and DMARC drafts]({site_url}/tools/spf-dmarc-record-generator): Draft TXT records and review visible SPF terms. Check nested lookups and existing DNS records with the provider before applying changes.",
        f"- [SPF 与 DMARC 记录草稿]({site_url}/zh/tools/spf-dmarc-record-generator): 生成 TXT 草稿并检查可见的 SPF 项。修改前先核实嵌套查询和域名上已有的记录。",
        f"- [Mailbox volume planning]({site_url}/tools/ramp-up-calculator): Model a six-week example and check first-contact bounces for one mailbox. The tool sends no email.",
        f"- [邮箱排期试算]({site_url}/zh/tools/ramp-up-calculator): 试算六周排期，按单个邮箱复核新客首封的退信情况。工具不会发信。",
        f"- [Free FOB / CIF / EXW Export Quote Calculator (EN)]({site_url}/tools/export-quote-fob-cif-calculator): Compare EXW, FOB and CIF prices from CNY costs and USD freight. Check the gross margin, estimate air costs separately and copy a buyer preview.",
        f"- [免费外贸 FOB / CIF / EXW 出口报价与毛利计算器 (ZH)]({site_url}/zh/tools/export-quote-fob-cif-calculator): 用人民币成本、汇率和目标毛利率核对 EXW、FOB 与 CIF 试算，空运预算单列。按四位美元单价计算总额。可复制或打印所选方案的客户预览。",
        f"- [Free Global B2B Cold Email Send-Time & Timezone Window Planner (EN)]({site_url}/tools/send-time-window-planner): Compare office hours by city and buyer date, check daylight saving and weekend flags, then download a local schedule.",
        f"- [免费外贸开发信跨时区发送时间排期计算器 (ZH)]({site_url}/zh/tools/send-time-window-planner): 按买家日期和城市换算双方工作时间，核对夏令时、周末和跨日提示，可直接下载排期表。",
        f"- [Carton volume and load planning]({site_url}/tools/container-cbm-load-calculator): Enter outside carton dimensions in cm, gross kg per carton and quantity. Check door clearance, permitted orientations and payload before comparing freight estimates.",
        f"- [外箱材积与装柜试算]({site_url}/zh/tools/container-cbm-load-calculator): 输入外箱长宽高（厘米）、单箱毛重（千克）和箱数。先核对箱门净空、允许的摆放方向和载重，再比较拼箱与整柜费用。",
        f"- [Export CRM 3-Year TCO Calculator (EN)]({site_url}/tools/export-crm-tco-calculator): Compare 1-year and 3-year per-seat cloud CRM subscriptions, credit add-ons, and rep turnover against BuyerNova one-time passes.",
        f"- [外贸 CRM 三年总成本计算器 (ZH)]({site_url}/zh/tools/export-crm-tco-calculator): 按团队人数、云端席位年费、积分附加包与离职率对比三年总支出与本机 SQLite 留存。",
        f"- [B2B Outreach Subject Line Deliverability Checker (EN)]({site_url}/tools/b2b-email-subject-line-deliverability-checker): Check 32-52 char mobile width, deceptive Re:/Fwd: prefixes, ALL-CAPS words, and live mobile inbox truncation.",
        f"- [外贸开发信主题行垃圾词与长度检测工具 (ZH)]({site_url}/zh/tools/b2b-email-subject-line-deliverability-checker): 浏览器本地检测 32-52 字符移动端像素宽度、伪造回复前缀与促销垃圾词。",
        f"- [SPF 10 DNS Lookup Tree Inspector (EN)]({site_url}/tools/spf-lookup-flattening-inspector): Audit RFC 7208 Section 4.6.4 lookup-generating mechanisms via live DoH or offline TXT paste to avoid PermError.",
        f"- [企业邮箱 SPF 十次 DNS 查询树检测工具 (ZH)]({site_url}/zh/tools/spf-lookup-flattening-inspector): 支持公开 DoH 递归展开与离线粘贴 TXT，排查超过 10 次查询 PermError 与双记录冲突。",
        f"- [Local Browser DMARC XML Aggregate Report Viewer (EN)]({site_url}/tools/dmarc-rua-aggregate-xml-reader): Parse DMARC RUA .xml reports in local browser memory using DOMParser with zero server upload.",
        f"- [本地浏览器 DMARC RUA 聚合 XML 报告解析器 (ZH)]({site_url}/zh/tools/dmarc-rua-aggregate-xml-reader): 在浏览器本地内存中解析源 IP、发信量、SPF/DKIM 对齐状态与隔离策略，无需上传服务器。",
        f"- [B2B Export EXW FOB CIF DDP Margin Calculator (EN)]({site_url}/tools/icp-incoterms-landed-margin-calculator): Model EXW, FOB, CIF, and DDP unit quotes, destination customs duty, sales rep commission, and net factory profit.",
        f"- [外贸出口 EXW FOB CIF DDP 毛利与业务提成计算器 (ZH)]({site_url}/zh/tools/icp-incoterms-landed-margin-calculator): 在浏览器本地核算 EXW 至 DDP 四档单价、目的国关税、业务提成与工厂净利。",
        "",
        "## Technical Playbooks & Documentation",
        *[f"- [{a['titleEn']}]({site_url}/docs/{a['slug']}): {a['summaryEn']}" for a in articles],
        *[f"- [{a['titleZh']}]({site_url}/zh/docs/{a['slug']}): {a['summaryZh']}" for a in articles[-2:]],
        "",
        "## Agent Search API (Search for Agents)",
        f"- Endpoint: `{site_url}/.well-known/search?q={{query}}` (supports `GET` and HTTP `QUERY` with `text/plain` or `application/json`; returns ranked Markdown passages).",
        "",
        "## Contact & Support",
        f"- Founder: {brand['founderName']} · Email: {brand['supportEmail']} · Public Releases: {brand['buyerRadarRepoUrl']}",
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
