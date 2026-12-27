#!/usr/bin/env python3
"""Automated SEO, GEO, Schema.org, Hreflang & Link Gate for RadarStack Software Studio Site."""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"


class PageInspector(HTMLParser):
    def __init__(self, html_text: str):
        super().__init__()
        self.h1 = 0
        self.in_title = False
        self.title = ""
        self.desc = ""
        self.robots = []
        self.canonical = []
        self.hreflangs: dict[str, str] = {}
        self.links: list[str] = []
        self.ld_blocks: list[str] = []
        self.in_ld = False
        self.cur_ld = ""
        self.img_missing_alt: list[str] = []
        self.img_missing_perf: list[str] = []
        self.feed(html_text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: (v or "") for k, v in attrs}
        if tag == "h1":
            self.h1 += 1
        elif tag == "title":
            self.in_title = True
        elif tag == "meta":
            name = a.get("name", "").lower()
            if name == "description":
                self.desc = a.get("content", "")
            elif name == "robots":
                self.robots.append(a.get("content", ""))
        elif tag == "link":
            rel = a.get("rel", "").lower()
            if rel == "canonical":
                self.canonical.append(a.get("href", ""))
            elif rel == "alternate" and a.get("hreflang"):
                self.hreflangs[a["hreflang"]] = a.get("href", "")
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag == "img":
            if not a.get("alt", "").strip():
                self.img_missing_alt.append(a.get("src", ""))
            if not a.get("width", "").strip() or not a.get("height", "").strip() or a.get("decoding", "").strip() != "async":
                self.img_missing_perf.append(a.get("src", ""))
        elif tag == "script" and a.get("type") == "application/ld+json":
            self.in_ld = True
            self.cur_ld = ""

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title += data
        if self.in_ld:
            self.cur_ld += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        elif tag == "script" and self.in_ld:
            self.ld_blocks.append(self.cur_ld)
            self.in_ld = False


def main() -> int:
    brand = json.loads((ROOT / "config/brand.json").read_text(encoding="utf-8"))
    site_url = brand["siteUrl"].rstrip("/")
    sm_root = ET.parse(DIST / "sitemap.xml").getroot()
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = [n.findtext("s:loc", "", ns) for n in sm_root.findall("s:url", ns)]
    lastmods = [n.findtext("s:lastmod", "", ns) for n in sm_root.findall("s:url", ns)]
    url_lastmod = dict(zip(urls, lastmods))
    articles = json.loads((ROOT / "data/articles.json").read_text(encoding="utf-8"))
    # 54 bilingual static route pairs (payment success page is noindex and excluded) + articles
    markets = json.loads((ROOT / "data/markets.json").read_text(encoding="utf-8"))
    expected_urls = 86 + 2 * (len(markets.get("routes") or []) + len(articles))
    assert len(urls) == expected_urls and all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", lm) for lm in lastmods), (
        f"Expected {expected_urls} YYYY-MM-DD sitemap URLs, got {len(urls)}"
    )
    for success_path in ("activate/success", "zh/activate/success"):
        sp = PageInspector((DIST / success_path / "index.html").read_text(encoding="utf-8"))
        assert sp.robots == ["noindex, follow"], f"/{success_path} must be noindex"
        assert f"{site_url}/{success_path}" not in urls, f"/{success_path} must not be in sitemap"

    seen_titles = set()
    seen_descs = set()
    brand_leak_re = re.compile(r"\b(?:mttpackaging\.com|mtt\s+packaging|gukapackaging|guka\s+packaging)\b", re.I)
    visible_kb_re = re.compile(r"\b(?:BN|MTT)-F-\d{3,5}\b")
    banned_copy_re = re.compile(r"(?:zero-risk guarantee|零风险保障|100% inbox guaranteed|unlimited mass blast)", re.I)
    secret_leak_re = re.compile(r"\b(?:creem_live_|creem_test_|whsec_)[A-Za-z0-9_-]{8,}")

    for u in urls:
        rel_p = urlsplit(u).path.strip("/")
        html_file = (DIST / rel_p / "index.html") if rel_p else (DIST / "index.html")
        assert html_file.is_file(), f"Missing built file for {u}"
        html_text = html_file.read_text(encoding="utf-8")
        no_comments = re.sub(r"<!--.*?-->", "", html_text, flags=re.S)
        assert not brand_leak_re.search(no_comments), f"{u}: brand leakage detected (MTT/GUKA reference)"
        assert not visible_kb_re.search(no_comments), f"{u}: visible KB fact ID leaked outside HTML comments"
        assert not banned_copy_re.search(no_comments), f"{u}: banned promotional/AI-tell phrase detected"
        assert not secret_leak_re.search(html_text), f"{u}: secret key prefix leaked into built HTML"
        p = PageInspector(html_text)
        if "/docs/" in rel_p or rel_p.startswith("docs/"):
            expected_lm = url_lastmod[u]
            assert f"Updated {expected_lm}" in html_text, f"{u}: visible Updated date does not match sitemap lastmod {expected_lm}"
        assert p.h1 == 1, f"{u}: expected 1 H1, got {p.h1}"
        t_clean = p.title.strip()
        assert 10 <= len(t_clean) < 70, f"{u}: title length {len(t_clean)} outside 10..69 ({t_clean!r})"
        assert 45 <= len(p.desc.strip()) <= 165, f"{u}: meta description length {len(p.desc.strip())} outside 45..165"
        assert t_clean not in seen_titles, f"Duplicate title: {t_clean}"
        assert p.desc not in seen_descs, f"Duplicate description on {u}"
        seen_titles.add(t_clean)
        seen_descs.add(p.desc)
        assert p.canonical == [u], f"{u}: canonical mismatch {p.canonical}"
        assert not any("noindex" in r for r in p.robots), f"{u}: unexpected noindex"
        assert {"en", "zh-Hans", "x-default"} <= set(p.hreflangs.keys()), f"{u}: missing hreflang {p.hreflangs}"
        assert not p.img_missing_alt, f"{u}: images missing alt {p.img_missing_alt}"
        assert not p.img_missing_perf, f"{u}: images missing width/height/decoding=async {p.img_missing_perf}"
        assert p.ld_blocks, f"{u}: missing Schema.org JSON-LD"
        for blk in p.ld_blocks:
            parsed_ld = json.loads(blk)
            assert "@graph" in parsed_ld, f"{u}: invalid @graph in JSON-LD"
        for href in p.links:
            if href.startswith("/") and not href.startswith("//"):
                clean_target = urlsplit(href).path.strip("/")
                if clean_target:
                    assert (DIST / clean_target).exists() or (DIST / f"{clean_target}.html").exists(), f"{u}: broken internal link {href}"

    err_p = PageInspector((DIST / "404.html").read_text(encoding="utf-8"))
    assert not err_p.canonical and err_p.robots == ["noindex, follow"], "404.html must be noindex without canonical"
    assert (DIST / "llms.txt").is_file() and (DIST / "llms-full.txt").is_file() and (DIST / "robots.txt").is_file(), "Missing llms.txt, llms-full.txt or robots.txt"
    assert (DIST / "_redirects").is_file(), "Missing _redirects file"
    redir_txt = (DIST / "_redirects").read_text(encoding="utf-8")
    for req_rule in (
        "/docs/best-apollo-io-alternatives /docs/best-apollo-io-alternatives-for-export-factories-local-crm 301",
        "/blog /docs 301",
        "/zh/blog /zh/docs 301",
    ):
        assert req_rule in redir_txt, f"Missing redirect rule in _redirects: {req_rule}"
    assert re.search(r"^Sitemap:\s*" + re.escape(site_url) + r"/sitemap\.xml$", (DIST / "robots.txt").read_text(), re.M)
    print(f"[OK] Validated all {len(urls)} bilingual pages, Schema.org JSON-LD, hreflang, internal links, llms.txt & 404 gate!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
