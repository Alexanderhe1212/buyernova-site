#!/usr/bin/env bash
# Build, check and deploy buyernova.com to Cloudflare Pages, then notify search engines.
# Cloudflare Pages is NOT connected to GitHub: merging to main does not publish anything.
set -euo pipefail
cd "$(dirname "$0")/.."
git pull --ff-only -q || true
bash scripts/check.sh
npx --yes wrangler pages deploy dist --project-name buyernova --branch main \
  --commit-hash "$(git rev-parse --short HEAD)" --commit-message "$(git log -1 --format=%s | cut -c1-80)"
python3 scripts/submit_search_engines.py "$@" || echo "⚠ search engine submission had warnings"
echo "✅ Live: https://buyernova.com"
