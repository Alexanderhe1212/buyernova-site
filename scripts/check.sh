#!/usr/bin/env bash
# Same checks as the GitHub deploy workflow. Run before every push:  bash scripts/check.sh
set -euo pipefail
cd "$(dirname "$0")/.."
python3 build.py
python3 scripts/validate_site.py
node --test tests/license.test.mjs tests/canonical-host.test.mjs
for f in functions/api/*.js functions/api/*/*.js lib/*.js public/assets/app.js; do node --check "$f"; done
echo "✅ All checks passed. Safe to push."
