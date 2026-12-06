#!/usr/bin/env bash
# Same checks as the GitHub deploy workflow. Run before every push:  bash scripts/check.sh
set -euo pipefail
cd "$(dirname "$0")/.."
python3 build.py
python3 scripts/validate_site.py
node --test tests/license.test.mjs tests/canonical-host.test.mjs tests/payment-flow.test.mjs tests/domain-check.test.mjs tests/email-checker.test.mjs tests/dns-record-generator.test.mjs
find functions lib -name "*.js" -print0 | xargs -0 -n1 node --check
node --check public/assets/app.js
echo "✅ All checks passed. Safe to push."
