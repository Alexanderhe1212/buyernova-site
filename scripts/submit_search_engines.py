#!/usr/bin/env python3
"""One-Click Multi-Engine URL Submission (IndexNow + Bing + Yandex + Seznam + Naver).

Run after binding your custom domain in `config/brand.json` and deploying to GitHub Pages / Cloudflare Pages:
    python3 scripts/submit_search_engines.py
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
ENDPOINTS = [
    "https://api.indexnow.org/indexnow",
    "https://www.bing.com/indexnow",
    "https://yandex.com/indexnow",
    "https://search.seznam.cz/indexnow",
    "https://searchadvisor.naver.com/indexnow",
]


def main() -> int:
    brand = json.loads((ROOT / "config/brand.json").read_text(encoding="utf-8"))
    site_url = brand["siteUrl"].rstrip("/")
    if "example.com" in site_url:
        print(f"[SKIP] siteUrl is still placeholder ({site_url}). Update config/brand.json with your real domain first.")
        return 0

    sm_root = ET.parse(ROOT / "dist/sitemap.xml").getroot()
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = [n.findtext("s:loc", "", ns) for n in sm_root.findall("s:url", ns)]
    host = urlsplit(site_url).netloc
    key = brand["seo"]["indexNowKey"]
    payload = json.dumps({
        "host": host,
        "key": key,
        "keyLocation": f"{site_url}/{key}.txt",
        "urlList": urls,
    }).encode("utf-8")

    for ep in ENDPOINTS:
        req = urllib.request.Request(ep, data=payload, headers={"Content-Type": "application/json; charset=utf-8"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                print(f"[OK] {ep} -> HTTP {resp.status} ({len(urls)} URLs)")
        except Exception as exc:
            print(f"[WARN] {ep} -> {exc}")

    baidu_token = str(os.environ.get("BAIDU_PUSH_TOKEN") or brand.get("seo", {}).get("baiduPushToken") or "").strip()
    if not baidu_token:
        env_file = Path.home() / ".config/buyernova/baidu.env"
        if env_file.is_file():
            for ln in env_file.read_text(encoding="utf-8").splitlines():
                if ln.strip().startswith("BAIDU_PUSH_TOKEN="):
                    baidu_token = ln.split("=", 1)[1].strip()
                    break
    if baidu_token:
        ledger_p = Path.home() / ".config/buyernova/baidu_submitted.json"
        seen = set(json.loads(ledger_p.read_text(encoding="utf-8"))) if ledger_p.is_file() else set()
        # Prioritize Chinese /zh pages first for Baidu, then English core/docs, capped to 10/day quota
        pending = [u for u in urls if u not in seen]
        pending.sort(key=lambda u: (0 if "/zh" in u else 1, len(u)))
        batch = pending[:10] if pending else urls[:10]
        baidu_url = f"http://data.zz.baidu.com/urls?site={site_url}&token={baidu_token}"
        b_req = urllib.request.Request(
            baidu_url,
            data="\n".join(batch).encode("utf-8"),
            headers={"Content-Type": "text/plain; charset=utf-8"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(b_req, timeout=15) as resp:
                body = resp.read().decode("utf-8", "ignore")
                print(f"[OK] Baidu API -> HTTP {resp.status} ({len(batch)} URLs) {body[:200]}")
                seen.update(batch)
                ledger_p.parent.mkdir(parents=True, exist_ok=True)
                ledger_p.write_text(json.dumps(sorted(seen), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", "ignore")
            print(f"[WARN] Baidu API -> HTTP {exc.code} {err_body[:200]}")
        except Exception as exc:
            print(f"[WARN] Baidu API -> {exc}")
    else:
        print("[SKIP] Baidu API: set BAIDU_PUSH_TOKEN or config/brand.json seo.baiduPushToken to enable automatic push.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
