#!/usr/bin/env bash
# Same checks as the GitHub deploy workflow. Run before every push:  bash scripts/check.sh
set -euo pipefail
cd "$(dirname "$0")/.."
python3 build.py
python3 scripts/validate_site.py
python3 tests/test_index_receipts.py
python3 tests/test_public_gallery.py
python3 tests/test_guide_accuracy.py
node tests/replay-tools.mjs
node --test tests/time-window.test.mjs tests/practice.test.mjs tests/consent.test.mjs tests/load-estimate.test.mjs tests/contact-receipts.test.mjs tests/license.test.mjs tests/canonical-host.test.mjs tests/payment-flow.test.mjs tests/domain-check.test.mjs tests/email-checker.test.mjs tests/dns-record-generator.test.mjs
find functions lib -name "*.js" -print0 | xargs -0 -n1 node --check
node --check public/assets/app.js
node --check public/assets/tools-hub.js
node --check public/assets/time-window.mjs
node --check public/assets/guide-copy.js
node --check public/assets/lead-practice.js
node --check public/assets/load-estimate.mjs
echo "✅ All checks passed. Safe to push."
