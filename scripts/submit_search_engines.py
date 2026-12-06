#!/usr/bin/env python3
"""Changed-URL-Only Multi-Engine URL Submission (IndexNow + Baidu).

By default, submits only URLs that are new or whose <lastmod> in dist/sitemap.xml
changed since the last successful submission. State is stored in a local JSON file
(.cache/indexing_state.json by default, gitignored; override with --state-file or
INDEXING_STATE_FILE for CI caching).

Usage:
    python3 scripts/submit_search_engines.py             # changed/new URLs only
    python3 scripts/submit_search_engines.py --all       # force submit all sitemap URLs
    python3 scripts/submit_search_engines.py --dry-run   # preview without network calls
"""
from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_STATE_FILE = ROOT / ".cache/indexing_state.json"
LEGACY_BAIDU_LEDGER = Path.home() / ".config/buyernova/baidu_submitted.json"
BAIDU_DAILY_QUOTA = 10

ENDPOINTS = [
    "https://api.indexnow.org/indexnow",
    "https://www.bing.com/indexnow",
    "https://yandex.com/indexnow",
    "https://search.seznam.cz/indexnow",
    "https://searchadvisor.naver.com/indexnow",
]


def load_sitemap(sitemap_path: Path) -> dict[str, str]:
    sm_root = ET.parse(sitemap_path).getroot()
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    out: dict[str, str] = {}
    for node in sm_root.findall("s:url", ns):
        loc = (node.findtext("s:loc", "", ns) or "").strip()
        lastmod = (node.findtext("s:lastmod", "", ns) or "").strip()
        if loc:
            out[loc] = lastmod
    return out


def load_state(state_path: Path) -> dict[str, dict[str, str]]:
    if state_path.is_file():
        raw = json.loads(state_path.read_text(encoding="utf-8"))
        return {
            "indexnow": dict(raw.get("indexnow") or {}),
            "baidu": dict(raw.get("baidu") or {}),
        }
    state: dict[str, dict[str, str]] = {"indexnow": {}, "baidu": {}}
    if LEGACY_BAIDU_LEDGER.is_file():
        try:
            legacy_urls = json.loads(LEGACY_BAIDU_LEDGER.read_text(encoding="utf-8"))
            if isinstance(legacy_urls, list):
                for u in legacy_urls:
                    norm = u.rstrip("/") if u.count("/") == 3 and u.endswith("/") else u
                    state["baidu"][norm] = "2026-12-05"
                print(f"[INFO] Migrated {len(state['baidu'])} previously submitted Baidu URLs from {LEGACY_BAIDU_LEDGER}")
        except Exception as exc:
            print(f"[WARN] Could not migrate legacy Baidu ledger: {exc}")
    return state


def save_state(state_path: Path, state: dict[str, dict[str, str]]) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    clean = {
        "indexnow": dict(sorted(state["indexnow"].items())),
        "baidu": dict(sorted(state["baidu"].items())),
    }
    state_path.write_text(json.dumps(clean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def resolve_baidu_token(brand: dict) -> str:
    token = str(os.environ.get("BAIDU_PUSH_TOKEN") or brand.get("seo", {}).get("baiduPushToken") or "").strip()
    if not token:
        env_file = Path.home() / ".config/buyernova/baidu.env"
        if env_file.is_file():
            for ln in env_file.read_text(encoding="utf-8").splitlines():
                if ln.strip().startswith("BAIDU_PUSH_TOKEN="):
                    token = ln.split("=", 1)[1].strip()
                    break
    return token


def select_baidu_batch(
    sitemap: dict[str, str],
    submitted: dict[str, str],
    submit_all: bool,
    quota: int = BAIDU_DAILY_QUOTA,
) -> tuple[list[str], int, int]:
    """Return (batch, total_new, total_changed). Prioritizes new URLs first, then changed ones."""
    if submit_all:
        ordered = sorted(sitemap.keys(), key=lambda u: (0 if "/zh" in u else 1, len(u), u))
        return ordered[:quota], len(ordered), 0

    new_urls = [u for u in sitemap if u not in submitted]
    changed_urls = [u for u, lm in sitemap.items() if u in submitted and submitted[u] != lm]

    new_urls.sort(key=lambda u: (0 if "/zh" in u else 1, len(u), u))
    # Within changed_urls: /zh first, then most recently updated first, then shorter URL
    changed_urls.sort(key=lambda u: (0 if "/zh" in u else 1, -int(sitemap[u].replace("-", "") or "0"), len(u), u))

    combined = new_urls + changed_urls
    return combined[:quota], len(new_urls), len(changed_urls)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Submit new/changed sitemap URLs to IndexNow and Baidu.")
    parser.add_argument("--all", action="store_true", help="Force submit all sitemap URLs (Baidu still capped at 10/day).")
    parser.add_argument("--dry-run", action="store_true", help="Show which URLs would be submitted without making HTTP requests.")
    parser.add_argument(
        "--state-file",
        default=os.environ.get("INDEXING_STATE_FILE", str(DEFAULT_STATE_FILE)),
        help="Path to the indexing state JSON file.",
    )
    args = parser.parse_args(argv)

    brand = json.loads((ROOT / "config/brand.json").read_text(encoding="utf-8"))
    site_url = brand["siteUrl"].rstrip("/")
    if "example.com" in site_url:
        print(f"[SKIP] siteUrl is still placeholder ({site_url}). Update config/brand.json with your real domain first.")
        return 0

    sitemap = load_sitemap(ROOT / "dist/sitemap.xml")
    state_path = Path(args.state_file)
    state = load_state(state_path)
    state_dirty = False

    # ── 1. IndexNow (Bing, Yandex, Seznam, Naver, IndexNow hub) ──
    if args.all:
        indexnow_urls = list(sitemap.keys())
    else:
        indexnow_urls = [u for u, lm in sitemap.items() if state["indexnow"].get(u) != lm]

    if not indexnow_urls:
        print(f"[SKIP] IndexNow: 0 new/changed URLs (all {len(sitemap)} sitemap URLs already up to date).")
    elif args.dry_run:
        print(f"[DRY-RUN] IndexNow would submit {len(indexnow_urls)} URL(s):")
        for u in indexnow_urls:
            prev = state["indexnow"].get(u)
            tag = "NEW" if prev is None else f"CHANGED {prev} -> {sitemap[u]}"
            print(f"  - {u} ({tag})")
    else:
        host = urlsplit(site_url).netloc
        key = brand["seo"]["indexNowKey"]
        payload = json.dumps({
            "host": host,
            "key": key,
            "keyLocation": f"{site_url}/{key}.txt",
            "urlList": indexnow_urls,
        }).encode("utf-8")

        succeeded_endpoints = 0
        for ep in ENDPOINTS:
            req = urllib.request.Request(
                ep,
                data=payload,
                headers={"Content-Type": "application/json; charset=utf-8"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    print(f"[OK] {ep} -> HTTP {resp.status} ({len(indexnow_urls)} URLs)")
                    if 200 <= resp.status < 300:
                        succeeded_endpoints += 1
            except Exception as exc:
                print(f"[WARN] {ep} -> {exc}")

        if succeeded_endpoints > 0:
            for u in indexnow_urls:
                state["indexnow"][u] = sitemap[u]
            state_dirty = True
        else:
            print("[WARN] IndexNow: no endpoint accepted the submission; state not updated.")

    # ── 2. Baidu Push API (10 URLs/day quota: new first, then changed) ──
    baidu_token = resolve_baidu_token(brand)
    if not baidu_token:
        print("[SKIP] Baidu API: BAIDU_PUSH_TOKEN not set (soft skip).")
    else:
        batch, n_new, n_changed = select_baidu_batch(sitemap, state["baidu"], submit_all=args.all)
        if not batch:
            print(f"[SKIP] Baidu API: 0 new/changed URLs (all {len(sitemap)} sitemap URLs already submitted).")
        elif args.dry_run:
            print(f"[DRY-RUN] Baidu would submit {len(batch)}/{n_new + n_changed} URL(s) (new={n_new}, changed={n_changed}, cap={BAIDU_DAILY_QUOTA}):")
            for u in batch:
                prev = state["baidu"].get(u)
                tag = "NEW" if prev is None else f"CHANGED {prev} -> {sitemap[u]}"
                print(f"  - {u} ({tag})")
        else:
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
                    try:
                        parsed = json.loads(body)
                    except Exception:
                        parsed = {}
                    success_count = int(parsed.get("success", 0)) if isinstance(parsed, dict) else 0
                    rejected = set(parsed.get("not_same_site") or []) | set(parsed.get("not_valid") or []) if isinstance(parsed, dict) else set()
                    accepted = [u for u in batch if u not in rejected][:success_count]
                    for u in accepted:
                        state["baidu"][u] = sitemap[u]
                    if accepted:
                        state_dirty = True
                    remaining_queue = max(0, (n_new + n_changed) - len(accepted))
                    if remaining_queue > 0:
                        print(f"[INFO] Baidu queue: {len(accepted)} accepted today, {remaining_queue} remaining for next run.")
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", "ignore")
                print(f"[WARN] Baidu API -> HTTP {exc.code} {err_body[:200]}")
            except Exception as exc:
                print(f"[WARN] Baidu API -> {exc}")

    if state_dirty and not args.dry_run:
        save_state(state_path, state)
        print(f"[OK] Saved indexing state to {state_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
