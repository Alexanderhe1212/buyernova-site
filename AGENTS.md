# Rules for AI coding agents

- Every failed GitHub run emails the owner. Run `bash scripts/check.sh` before every push and push only when it ends with `✅`.
- Once per clone: `git config core.hooksPath .githooks` (pre-push runs the check automatically).
- Fix failures locally; never push repeatedly to "see if CI passes". Batch edits into one push.
- Never commit secrets (Creem keys, webhook secret, LICENSE_SIGNING_KEY, ADMIN_TOKEN). They live only in Cloudflare secrets.
- Payment/licensing code is in `functions/api/` and `lib/license.js`; keep `tests/license.test.mjs` passing and add tests when changing it.
- Website copy must match the real software (see `buyer-radar` repo) and keep the B2B research + CRM positioning required by payment providers.
