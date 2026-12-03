#!/usr/bin/env bash
# One-time Creem setup for buyernova.com. Run:  bash scripts/setup-creem.sh
# Asks for the Creem API key, webhook secret and the 4 product IDs, stores them as Cloudflare Pages
# secrets (never in git, never printed), redeploys, and checks that online payment is enabled.
set -euo pipefail
cd "$(dirname "$0")/.."
P=buyernova

put() { # name value
  printf '%s' "$2" | npx wrangler pages secret put "$1" --project-name "$P" >/dev/null
  echo "  ✓ $1"
}
ask() { # var prompt silent?
  local v
  if [ "${3:-}" = "silent" ]; then read -r -s -p "$2: " v; echo; else read -r -p "$2: " v; fi
  v="$(printf '%s' "$v" | tr -d '[:space:]')"
  [ -n "$v" ] || { echo "不能为空 / cannot be empty"; exit 1; }
  printf -v "$1" '%s' "$v"
}

echo "Creem 正式环境设置。密钥输入时不会显示在屏幕上。"
read -r -p "现在用的是 Creem 的【测试模式】密钥吗？(y/N): " TEST
ask API_KEY   "Creem API Key（creem_...）" silent
ask WH_SECRET "Webhook Secret（whsec_...）" silent
ask P_TRIAL   "24 小时体验卡 \$9 的产品编号（prod_...）"
ask P_MONTHLY "30 天卡 \$29 的产品编号（prod_...）"
ask P_PRO     "年卡 \$199 的产品编号（prod_...）"
ask P_TEAM    "团队版 \$499 的产品编号（prod_...）"

echo "写入 Cloudflare..."
put CREEM_API_KEY "$API_KEY"
put CREEM_WEBHOOK_SECRET "$WH_SECRET"
put CREEM_PRODUCT_TRIAL "$P_TRIAL"
put CREEM_PRODUCT_MONTHLY "$P_MONTHLY"
put CREEM_PRODUCT_PRO "$P_PRO"
put CREEM_PRODUCT_TEAM "$P_TEAM"
case "$TEST" in
  y|Y) put CREEM_TEST_MODE 1 ;;
  *) npx wrangler pages secret delete CREEM_TEST_MODE --project-name "$P" >/dev/null 2>&1 || true ;;
esac

echo "重新部署（密钥在下次部署后生效）..."
bash scripts/check.sh >/dev/null
npx wrangler pages deploy dist --project-name "$P" --branch main \
  --commit-hash "$(git rev-parse --short HEAD)" --commit-message "enable Creem checkout" >/dev/null
sleep 8
echo "检查结果："
curl -s https://buyernova.com/api/checkout; echo
