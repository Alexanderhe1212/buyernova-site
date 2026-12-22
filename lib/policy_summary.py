"""Buyer-facing policy summaries without personal data or checkout links."""
from html import escape


def policy_table(zh, section):
    def t(cn, en):
        return cn if zh else en

    groups = {
        "privacy": (
            t("您的资料存在哪里", "Where copies may exist"),
            [t("操作", "Action"), t("检查位置", "Check here"), t("复核重点", "What to verify")],
            [
                [t("整理客户资料", "Edit a contact"), t("本机数据库与附件目录", "Local database and attachment folder"), t("导出的副本需要单独管理。", "Manage exported copies separately.")],
                [t("备份工作区", "Back up a workspace"), t("本机、云盘目录与自选目录", "Local, synced and custom folders"), t("核对备份设置和同步状态。", "Check both the selected target and its sync status.")],
                [t("提交支持请求", "Ask for help"), t("网站工单与后续通信", "Website ticket and correspondence"), t("记录工单号。客户管理系统另行登记接收结果。", "Keep the ticket ID. CRM receipt is recorded separately.")],
            ]),
        "terms": (
            t("购买前核对清单", "Checklist before checkout"),
            [t("操作", "Decision"), t("先检查", "First check"), t("对授权的影响", "Effect on your licence")],
            [
                [t("暂不绑定设备", "Leave the ID blank"), t("之后在哪台电脑使用", "Choose the intended computer later"), t("首次用口令激活时起算。", "The term begins at first pass activation.")],
                [t("预先绑定", "Provide a device ID"), t("设备号是否来自指定电脑", "Verify the ID on the intended computer"), t("付款确认后绑定首台电脑并开始计时。", "Payment confirmation binds the first computer and starts the term.")],
                [t("席位已满后换机", "Transfer at capacity"), t("有效绑定的顺序与剩余额度", "Active device order and remaining transfers"), t("确认后替换首个有效绑定。客户资料自行迁移。", "Confirmation replaces the first active binding. Move your files separately.")],
            ]),
        "refund": (
            t("如何核对退款进度", "How to check a refund"),
            [t("阶段", "Stage"), t("核对依据", "Evidence"), t("下一步", "Next step")],
            [
                [t("申请已提交", "Request submitted"), t("订单号与申请回执", "Order ID and request receipt"), t("保留凭证，等待处理确认。", "Keep both records and wait for confirmation.")],
                [t("退款已确认", "Refund confirmed"), t("核对退款金额与付款渠道", "Check the amount and payment channel"), t("全额退款对应的授权将停用。部分退款另行核对。", "The licence is revoked on a full refund. Partial refunds are reviewed separately.")],
                [t("核对到账", "Funds returned"), t("原支付方式的实际入账记录", "Credit on the original payment method"), t("金额不符时，凭退款编号询问支持团队。", "If amounts differ, contact support with your refund reference.")],
            ]),
        "order": (
            t("订单核对清单","Order checklist"),
            [t("看到的状态", "What you see"), t("核对项目", "What to check"), t("下一步", "Next step")],
            [
                [t("处理中", "Under review"), t("付款凭证和订单编号", "Receipt and order number"), t("等待核对，暂勿重复付款。", "Wait for confirmation before any further payment.")],
                [t("取得口令", "Pass available"), t("套餐与使用设备", "Plan and intended device"), t("在准备使用的电脑上激活。", "Activate on the intended computer.")],
                [t("有离线证书", "Offline certificate available"), t("绑定的设备号", "Bound computer ID"), t("只在对应的电脑上使用。", "Use it only on the matching computer.")],
            ]),
    }
    name, headings, rows = groups[section]
    cells = ''.join('<th scope="col">'+escape(label)+'</th>' for label in headings)
    body = ''.join('<tr><th scope="row">'+escape(a)+'</th><td>'+escape(b)+'</td><td>'+escape(c)+'</td></tr>' for a,b,c in rows)
    return (f'<div role="region" tabindex="0" aria-label="{escape(name)}" class="guide-scroll">'
            f'<table><caption>{escape(name)}</caption><thead><tr>{cells}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')
