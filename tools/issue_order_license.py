#!/usr/bin/env python3
"""1-Second Commercial Order Fulfillment & License Generator for Buyer Radar 4.5.

Bridges website orders (Hardware Machine Code `BRM-XXXX-XXXX-XXXX` + Plan Tier) directly to
Buyer Radar's asymmetric ECDSA P-256 master signing key (`~/.config/buyer-radar-master/master_ec_private.pem`),
enforces 1-time lifetime 24h trial anti-abuse per hardware ID, copies the customer-ready receipt to clipboard,
and records the sale in `issued-licenses.json`.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

BUYER_RADAR_DIR = Path.home() / "Desktop/Buyer Radar"
if not BUYER_RADAR_DIR.is_dir():
    BUYER_RADAR_DIR = Path.home() / "Library/Application Support/Buyer Radar/runtime"
sys.path.insert(0, str(BUYER_RADAR_DIR))

import license_guard  # noqa: E402

PLAN_PRESETS = {
    "trial": ("24-Hour Live Sprint Pass / 24小时极速实战体验卡", 24, 1, 25, "trial"),
    "monthly": ("Pro Monthly Edition / 专业版月卡 (30天)", 0, 30, 220, "pro"),
    "pro": ("Pro Annual Edition / 专业出海版年卡 (365天)", 0, 365, 220, "pro"),
    "team": ("Enterprise Team Seat / 企业团队版年卡 (365天)", 0, 365, 500, "team"),
}


def copy_to_clipboard(text: str) -> bool:
    try:
        subprocess.run(["/usr/bin/pbcopy"], input=text.encode("utf-8"), check=True)
        return True
    except Exception:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Sign a Buyer Radar BRK1 license key from a website order.")
    parser.add_argument("--mid", help="Customer Hardware Machine Code (BRM-XXXX-XXXX-XXXX)")
    parser.add_argument("--plan", choices=list(PLAN_PRESETS.keys()), help="Plan tier: trial (24h) | monthly | pro | team")
    parser.add_argument("--customer", default="", help="Customer or company name")
    parser.add_argument("--note", default="Website Direct Order", help="Order / payment reference note")
    args = parser.parse_args()

    mid = (args.mid or input("请输入客户提交的机器码 (BRM-XXXX-XXXX-XXXX): ")).strip().upper()
    plan_key = args.plan or (input("请选择套餐档位 [trial=24小时体验 / monthly=30天 / pro=365天年卡 / team=企业版] (默认 pro): ").strip().lower() or "pro")
    if plan_key not in PLAN_PRESETS:
        print(f"未知套餐档位: {plan_key}")
        return 1
    cust = (args.customer or input("请输入客户企业或称呼 (如 Apex Trading): ").strip() or "商业授权客户")
    label, hours, days, cap, tier = PLAN_PRESETS[plan_key]

    issued = license_guard.issue_license_code({
        "machine_id": mid,
        "customer": cust,
        "hours": hours,
        "days": days,
        "tier": tier,
        "daily_cap": cap,
        "note": f"{label} | {args.note}",
    })

    duration_desc = "24 小时极速体验（单机限领1次 · 48h内升年卡全额抵扣）" if tier == "trial" else f"{days} 天正式商业授权（支持 CSV 全量导出 + 年度换机保护）"
    delivery_receipt = (
        f"🎉 感谢订购 Buyer Radar 4.5（{label}）！\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"• 授权客户：{cust}\n"
        f"• 绑定机器码：{issued['machine_id']}（一机一码硬件加密保护）\n"
        f"• 授权时长：{duration_desc}\n"
        f"• 到期时间：{issued['expires_at']}（每日安全发信上限 {cap} 封）\n"
        f"• 序列号：{issued['sn']}\n\n"
        f"🔑 您的专属一次性激活注册码（请完整复制粘贴至软件激活框）：\n"
        f"{issued['code']}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Thank you for choosing Buyer Radar 4.5! Paste the BRK1 license key above into your app activation screen to unlock immediately."
    )

    copied = copy_to_clipboard(delivery_receipt)
    print("\n" + delivery_receipt)
    if copied:
        print("\n✅ 已自动将完整【客户交付回执 + 注册码】复制到您的剪贴板，直接 Cmd+V 粘贴发给客户即可！")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
