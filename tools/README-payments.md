# 在线收款 + 自动发码 设置指南（Creem + Cloudflare）

付款流程：客户在 `/activate` 填机器码 → 点「在线刷卡 / PayPal 支付」→ Creem 收款 → Creem 通知 `/api/creem/webhook` → 网站用你的私钥签发 BRK1 注册码 → 客户在 `/activate/success` 页面直接看到并复制注册码。人民币收款码流程保持不变。

没配置完之前，在线支付按钮不会显示，网站照常用收款码 + 手动发码，不会出错。

## 1. 注册 Creem（需要你本人操作，需实名）

1. 到 https://www.creem.io 注册，选择个人（Individual），国家选 China，提现方式选支付宝。
2. **先确认官网已上线这三页再提交审核**：`/terms`、`/privacy`、`/refund`，页脚能点到；并在 `config/brand.json` 填好 `supportEmail`。Creem 审核被拒是永久的。
3. 在 Creem 后台创建 4 个产品（一次性付款 One-time），记下各自的 `prod_...`：
   - 24 小时体验卡 $9、月卡 $29、年卡 $199、团队版 $499
4. Developers → API Keys：复制 API Key。
5. Developers → Webhooks：添加 `https://buyernova.com/api/creem/webhook`，事件勾选 `checkout.completed`，复制 Webhook Secret。

## 2. 把签发私钥转换成 PKCS#8（在你的主控 Mac 终端执行）

```bash
openssl pkcs8 -topk8 -nocrypt -in ~/.config/buyer-radar-master/master_ec_private.pem -out ~/Desktop/license_signing_key_pkcs8.pem
```

把 `license_signing_key_pkcs8.pem` 的全部内容粘贴到下一步的 `LICENSE_SIGNING_KEY`，然后**删除桌面上的这个文件**。

## 3. 在 Cloudflare 填写变量（Workers & Pages → buyernova → Settings → Variables and Secrets）

| 名称 | 类型 | 内容 |
|---|---|---|
| `CREEM_API_KEY` | Secret | Creem API Key |
| `CREEM_WEBHOOK_SECRET` | Secret | Creem Webhook Secret |
| `LICENSE_SIGNING_KEY` | Secret | 第 2 步的 PKCS#8 私钥全文 |
| `ADMIN_TOKEN` | Secret | 自己生成的 32 位以上随机串（用于更新吊销列表） |
| `CREEM_PRODUCT_TRIAL` / `_MONTHLY` / `_PRO` / `_TEAM` | Text | 对应的 `prod_...`（不想在线卖的档位留空即可） |
| `CREEM_TEST_MODE` | Text | 先填 `1` 用测试模式跑通，正式上线前删除 |

KV 绑定 `BUYERNOVA_LEADS` 已存在，无需改动。保存后重新部署一次（Deployments → Retry deployment）。

## 4. 测试

1. `CREEM_TEST_MODE=1` 时用 Creem 测试卡下单，确认 success 页显示注册码，并能在软件里激活。
2. 删除 `CREEM_TEST_MODE`、换成正式 API Key 和正式产品 ID。

## 5. 吊销注册码（退款或违规）

```bash
curl -X POST https://buyernova.com/api/license/revoked \
  -H "X-Admin-Token: <ADMIN_TOKEN>" -H "Content-Type: application/json" \
  -d '{"serials":["SN261202-ABCD1234"]}'
```

注意这是**整份替换**，要保留以前吊销的序列号请一起提交。软件每 30 分钟读取一次 `GET /api/license/revoked`。

## 说明

- 团队版（5 台）在线付款后只会自动签发付款时填写的那 1 台电脑，其余 4 台用 `tools/issue_order_license.py` 手动签发。
- 每笔自动签发也会写入 `lead:*`，主控机的 CRM 自动同步照常能看到订单。
- 运行测试：`node --test tests/license.test.mjs`
