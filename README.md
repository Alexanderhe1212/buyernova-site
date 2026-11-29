# RadarStack · 科技软件矩阵商业化独立站（Buyer Radar 4.4 官方站）

本地优先、零月租成本的中英双语商业软件独立站（22 个预渲染 SEO/GEO 静态路由 + 在线交互试玩台 + `BRM` 硬件机器码自动校验 + 国内/海外双轨收银与 1 秒签发 `BRK1` 注册码闭环）。

---

## 一、3 步更换真实收款码与上线正式域名（只需改 1 个文件）

所有品牌名称、域名、微信/支付宝收款码与海外刷卡链接统一集中在 [`config/brand.json`](config/brand.json)：

### 第 1 步：放入您的真实收款码图片
将截图好的收款码图片放入 `public/assets/` 目录（建议正方形 PNG/JPG）：
- 国内微信收款码：`public/assets/wechat-pay.png`
- 国内支付宝收款码：`public/assets/alipay.png`
- 海外 PayPal.Me 或万里汇/派安盈收款码（可选）：`public/assets/intl-pay.png`

### 第 2 步：更新 `config/brand.json`
打开 [`config/brand.json`](config/brand.json)，按需修改以下字段：
```json
{
  "brandName": "您的最终品牌名（如 RadarStack）",
  "siteUrl": "https://您的正式域名.com",
  "wechatId": "您的客服微信号",
  "checkout": {
    "wechatQrImage": "/assets/wechat-pay.png",
    "alipayQrImage": "/assets/alipay.png",
    "intlPayQrImage": "/assets/intl-pay.png",
    "lemonSqueezyUrls": {
      "trial": "https://...（可选：海外 $9 24h体验卡刷卡链接）",
      "monthly": "https://...（可选：海外 $29 月卡刷卡链接）",
      "pro": "https://...（可选：海外 $199 年卡刷卡链接）",
      "team": "https://...（可选：海外 $499 团队版刷卡链接）"
    }
  }
}
```
> 注：只要填入了 `lemonSqueezyUrls` 或 `paypalUrls` 中的任一链接，`/activate` 结账页就会自动点亮 **「💳 使用国际信用卡 / PayPal 在线支付」** 按钮；未填时默认使用右侧收款码 + 订单凭证闭环。

### 第 3 步：一键重编译并全站校验（< 1 秒完成）
双击桌面的 **`打开软件独立站预览.command`**，或在终端执行：
```bash
cd ~/radarstack-site
/usr/bin/python3 build.py && /usr/bin/python3 scripts/validate_site.py
```

---

## 二、收到客户付款后如何 1 秒发码？

1. 双击桌面的 **`一键签发客户注册码.command`**（或运行 `/usr/bin/python3 tools/issue_order_license.py`）；
2. 粘贴客户发来的机器码（`BRM-XXXX-XXXX-XXXX`），选择套餐档位：
   - `trial`：24 小时极速实战体验卡（精确到秒 24h 锁停 · 单台硬件机器码终身限领 1 次 · 自动锁死批量导出报表）
   - `monthly`：30 天专业版月卡
   - `pro`：365 天专业出海版年卡（主推）
   - `team`：365 天企业团队版席位
3. 回车后自动用您的本机 ECDSA P-256 私钥签发一次性 `BRK1` 注册码，记入发码台账，并将完整交付回执自动复制到剪贴板，直接 `Cmd + V` 发给客户即可。

---

## 三、绑定域名上线后一键提交搜索引擎收录

部署 `dist/` 到 Cloudflare Pages 或 GitHub Pages 并解析好正式域名后，执行：
```bash
cd ~/radarstack-site
/usr/bin/python3 scripts/submit_search_engines.py
```
即可将全站 22 条中英双语 URL 一键推送到 **Bing / IndexNow / Yandex / Seznam / Naver**（遵循全局规则，永久不包含百度），同时将 `https://您的域名.com/sitemap.xml` 提交至 Google Search Console 即可。
