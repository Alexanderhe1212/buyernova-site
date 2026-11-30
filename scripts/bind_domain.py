#!/usr/bin/env python3
"""One-command custom domain binder for RadarStack commercial site.

Usage:
    python3 scripts/bind_domain.py yourdomain.com
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAND_JSON = ROOT / "config" / "brand.json"


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python3 scripts/bind_domain.py <yourdomain.com> [--brand <BrandName>]")
        return 1
    domain = sys.argv[1].strip().lower().removeprefix("https://").removeprefix("http://").strip("/")
    if not domain or "." not in domain or " " in domain:
        print(f"Invalid domain: {domain!r}")
        return 1

    brand = json.loads(BRAND_JSON.read_text(encoding="utf-8"))
    brand["customDomain"] = domain
    brand["siteUrl"] = f"https://{domain}"
    if "--brand" in sys.argv:
        idx = sys.argv.index("--brand")
        if idx + 1 < len(sys.argv):
            brand["brandName"] = sys.argv[idx + 1].strip()

    BRAND_JSON.write_text(json.dumps(brand, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Updated config/brand.json -> siteUrl=https://{domain}, customDomain={domain}")

    subprocess.run([sys.executable, str(ROOT / "build.py")], check=True)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "validate_site.py")], check=True)

    print("\n=== DNS Records to Add at Your Domain Registrar (GitHub Pages) ===")
    for ip in ("185.199.108.153", "185.199.109.153", "185.199.110.153", "185.199.111.153"):
        print(f"  A     @     {ip}")
    print(f"  CNAME www   alexanderhe1212.github.io")
    print("\nNext steps:")
    print("  1. git add config/brand.json && git commit -m 'chore: bind custom domain' && git push origin main")
    print("  2. GitHub Repo -> Settings -> Pages -> Custom domain -> enter", domain, "-> Enforce HTTPS")
    print("  3. After HTTPS is live: python3 scripts/submit_search_engines.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
