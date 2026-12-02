# buyernova.com 全面审核（2026-12-02）

审核方式：抓取线上 sitemap 全部 58 个 URL（状态码、标题、描述、canonical、hreflang、H 标签、JSON-LD、正文字数、内链、图片 alt），本机 Lighthouse 12 跑首页（移动 + 桌面），curl 检查跳转、响应头和缓存，逐页抽取数字和承诺类句子，对照软件仓库和 Creem 审核文档核对事实。原始数据在 `/tmp/bnaudit/`（不入库）。

## 结论

技术底子是好的：58 页全部 200，canonical、hreflang（含 x-default）、description、OG 都齐全，robots 放行 AI 爬虫，HTTPS + HSTS 已开，JSON-LD 解析无错误，Lighthouse SEO 100、Best Practices 100。

问题集中在三类，按影响排序：

1. **文案里有不真实或无法证明的说法**，这会直接导致 Creem 审核失败（文档明确写了 No false information），也违反我们自己的「零编造」铁律。
2. **文案定位像「挖邮箱 + 群发」工具**，正好落在 Creem 的受限品类「B2B lead generation」上，而且被拒不能重审。
3. **移动端性能差**：Lighthouse 移动端性能 62，Total Blocking Time 7,200 ms。另有静态资源缓存设置会让改版后的老访客看到旧样式。

## A. 真实性问题（必须改）

| 位置 | 原文 | 问题 |
|---|---|---|
| 价格卡徽章 | 「🔥 88% 外贸工厂与 SOHO 首选」 | 没有任何数据来源 |
| 首页 ROI 表、多篇文章 | 「misses 70% of EU/LatAm local brands」「10x Higher Lead Purity at 1/15th the Cost」「Replace 6 Hours…」「cut discovery latency by 60–75%」「3x Fast」「500+ peers」 | 无法证明的数字 |
| FAQ「network」 | 「Windows 与 Mac 安装包均已内置完整独立运行环境…完全不需要装 Python」 | Mac 版目前调用系统 `/usr/bin/python3`（见 buyer-radar `docs/AGENT_HANDOFF.md` 任务 F1），新 Mac 会提示安装命令行工具 |
| FAQ「license」 | 「年卡与团队版支持签合同对公转账及开具正规发票」「Wire Transfer (commercial invoice provided)」「International Cards, PayPal」 | 目前没有经营主体，开不了发票；`/api/checkout` 返回 `enabled:false`，刷卡/PayPal 还没开通 |
| 首页演示表、工作台 | `einkauf@alpenkerze.de`、`Maison Candela Paris`、`@atelier_profumi_milano (42K Followers)`、`Maison Esteban (esteban.fr)` | 看起来像真实公司和真实邮箱，被当成软件抓到的结果展示。若是真实企业，等于公开展示他人联系方式；若是编的，就是假结果。应改成明显虚构的示例并标注 |
| 价格页 | 「100% credited if you upgrade within 48h」 | `functions/api/checkout.js` 和 `lib/license.js` 里没有抵扣逻辑，需要 Hugo 决定人工兑现还是删掉（本次未改，见「待 Hugo 决定」） |
| 信任区 | 「Direct human response within 4 business hours」「ZERO-RISK GUARANTEE」 | 承诺要能做到；Creem 要求 3 个工作日内回复（本次未改，见「待 Hugo 决定」） |

## B. 支付审核风险措辞（建议改）

全站 58 页里有 120 处命中高风险词：`Anti-Ban`、`scraping`、`extract … Managing Director email`、`Penetrate`/`穿透`、`WhatsApp Registration Scanner`/`验号`、`Unlimited CSV/Excel Full Lead Export`、`群发`。Creem 禁止「出售抓取的邮箱/联系人名单」，并把「B2B lead generation and data enrichment software」列为需要经营记录的受限品类。

改写方向：软件定位为「外贸 B2B 买家研究 + 外贸 CRM 桌面软件」。功能描述改为「研究公开的企业官网」「找到公开发布的商务联系方式」「保护自己发件域名信誉的发送上限」，不把 WhatsApp 验号、批量导出线索当卖点。

## C. 版本号与一致性

- 页面上同时出现 `4.0`、`4.3`、`v4.4`、`v4.5`、`4.6`、`4.6.1`、`4.7`（共 146 处），而实际最新发布是 4.6.1，4.7.0 尚未发布，但 Apollo 对比文章已写「BuyerNova 4.7」。
- 团队版写「Up to 500 Emails/Day Warm-Up Ceiling」、文章写「safe 100/day SMTP outreach」，和软件默认的「每天 30 封起步、每周 +10」不一致。
- 首页提到 `OutreachPilot`、`TradeQuote & CBM Precision Kit` 作为产品矩阵，需确认它们是否是可单独购买的产品；Creem 要求「能看懂你卖什么」。

## D. 技术问题

| 问题 | 影响 | 证据 | 处理 |
|---|---|---|---|
| 移动端 Total Blocking Time 7,200 ms，Speed Index 7.4 s，性能分 62 | 高 | Lighthouse 移动端；7.5 s 属于「Unattributable」渲染工作，来源是全屏 `filter: blur(115px)` 的 `mesh-blob` 加无限循环 `bnDrift` 动画，以及 9 处 `backdrop-filter` | 本次修复 |
| `/assets/app.js`、`styles.css` 文件名不带版本，却设置了 `max-age=604800, immutable` | 中 | `_headers`；`<link href="/assets/styles.css">` | 改版后老访客最多 7 天看到旧样式/旧脚本。本次加 `?v=<内容哈希>` |
| HTML 里直接出现 Markdown `**` | 中 | 7 个页面，首页 16 处 | 本次修复 |
| `/activate/success`（付款成功页）可被索引且在 sitemap 里 | 低 | 两种语言都在 sitemap | 本次加 noindex 并移出 sitemap |
| `www.buyernova.com` 返回 200 而不是 301 到主域；`buyernova.pages.dev` 同样可访问 | 低（canonical 已指向主域） | curl | 需要在 Cloudflare 后台加一条 Redirect Rule（Hugo 操作，见下） |
| 文章页只有 2 个站内入链（文章列表页 + 语言切换） | 中 | 抓取统计 | 本次给每篇文章加「相关文章」区块 |
| 标题层级跳级（H2 → H4，页脚用 H4） | 低 | 58 页全部；Lighthouse `heading-order` | 本次修复 |
| `role="tablist"` 下的按钮没有 `role="tab"` | 低 | Lighthouse `aria-required-children` | 本次修复 |
| 截图是 JPG，尺寸偏大 | 低 | Lighthouse 估计可省 175–255 KiB | 后续 |
| sitemap 的 `lastmod` 大多停在 2026-11-29 | 低 | sitemap.xml | 本次改版的页面更新日期 |
| 统计：GA4 / Clarity ID 为空 | 中 | `config/brand.json` | 需 Hugo 建好后提供 ID |
| 3 篇英文文章正文少于 400 词（化妆品、五金、SOHO） | 中 | 抓取统计 | 后续按真实经验扩写，不批量生成 |
| GitHub Actions 还在把同一站点部署到 GitHub Pages，而正式站在 Cloudflare Pages | 低 | `.github/workflows/deploy-pages.yml` | 后续可改成只跑检查 |

## 待 Hugo 决定（本次没有改）

1. 24 小时体验卡「48 小时内升级全额抵扣」：人工兑现，还是删掉这句？
2. 「4 个工作时内人工回复」「Zero-Risk Guarantee」：保留还是改成「1 个工作日内回复」？
3. WhatsApp 号码：+86 172 0711 0964 还是 +1 720-711-0964？
4. OutreachPilot、TradeQuote 是否是可以单独买的产品？不是的话建议从首页「产品矩阵」去掉。
5. Cloudflare 后台：Rules → Redirect Rules，新建 `www.buyernova.com/*` → `https://buyernova.com/${1}`，301。
