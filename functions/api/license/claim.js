/**
 * Cloudflare Pages Function: /api/license/claim
 * POST { pass_code, mid, transfer? } → exchanges a short activation pass (`BNO-XXXX-XXXX-XXXX`)
 * for an ECDSA-signed hardware certificate (`BRK1.<payload>.<sig>`) bound to the caller's `mid`.
 *
 * Enforces:
 *   - 60-bit unguessable pass lookup (`pass:<pass_code>`)
 *   - Refund check (`status === 'refunded'` rejected immediately)
 *   - 24-hour trial 1x-per-machine lifetime limit (`trial:<mid>`)
 *   - Concurrent seat cap (1 seat for Trial/Monthly/Pro, 5 seats for Team)
 *   - Idempotent same-machine re-activation (re-issues fresh serial with identical `exp` without burning a seat)
 *   - Self-service PC transfer (`transfer: true`) up to `rec.transfers` times, automatically revoking the
 *     replaced machine's serial in `revoked:list` so the old PC deactivates cleanly.
 */
import { PLANS, MID_RE, PASS_RE, normalizePassCode, importSigningKey, issueLicense, json } from '../../../lib/license.js';

const REVOKED_KEY = 'revoked:list';

export async function onRequestPost({ request, env }) {
  let data = {};
  try {
    data = await request.json();
  } catch {
    return json({ ok: false, error: 'Invalid JSON' }, 400);
  }
  const passCode = normalizePassCode(data.pass_code || data.code || '');
  const mid = String(data.mid || '').trim().toUpperCase();
  // A transfer retires an active device. Only the desktop confirmation boolean authorizes it.
  const wantTransfer = data.transfer === true;

  if (!PASS_RE.test(passCode)) {
    return json({ ok: false, error_code: 'INVALID_PASS', error: '激活口令格式无效（应为 BNO-XXXX-XXXX-XXXX）' }, 400);
  }
  if (!MID_RE.test(mid)) {
    return json({ ok: false, error_code: 'INVALID_MID', error: '设备识别号无效（BRM-XXXX-XXXX-XXXX）' }, 400);
  }

  const kv = env.BUYERNOVA_LEADS;
  if (!kv || !env.LICENSE_SIGNING_KEY) {
    return json({ ok: false, error: 'Licensing service not configured' }, 503);
  }

  const rec = await kv.get(`pass:${passCode}`, 'json');
  if (!rec) {
    return json({ ok: false, error_code: 'NOT_FOUND', error: '未找到该激活口令，请核对付款成功页或邮件中的 BNO 口令是否完整' }, 404);
  }
  if (rec.status === 'refunded') {
    return json({ ok: false, error_code: 'REFUNDED', error: '该订单已退款，激活口令已失效' }, 403);
  }

  const planSpec = PLANS[rec.plan];
  if (!planSpec) {
    return json({ ok: false, error: 'Invalid plan on order' }, 500);
  }

  const now = new Date();
  if (rec.exp && now >= new Date(rec.exp)) {
    return json({ ok: false, error_code: 'EXPIRED', error: `该授权已于 ${rec.exp.slice(0, 10)} 到期，请前往官网续期` }, 403);
  }

  const bindings = Array.isArray(rec.bindings) ? [...rec.bindings] : [];
  const activeBindings = bindings.filter((b) => b && !b.replaced);
  const existingIdx = bindings.findIndex((b) => b && !b.replaced && b.mid === mid);

  // 1. Idempotent re-activation on the exact same machine (e.g. reinstall / DB reset):
  //    Sign a fresh serial with the exact same `exp` so local `used_serials` never collides, without using a seat.
  if (existingIdx >= 0) {
    const prev = bindings[existingIdx];
    const key = await importSigningKey(env.LICENSE_SIGNING_KEY);
    const issued = await issueLicense(key, {
      mid,
      plan: rec.plan,
      customer: rec.name || rec.email,
      now,
      fixedExpIso: rec.exp || '',
    });
    bindings[existingIdx] = {
      ...prev,
      sn: issued.payload.sn,
      code: issued.code,
      reclaimed_at: now.toISOString(),
    };
    const updated = {
      ...rec,
      status: 'issued',
      exp: rec.exp || issued.payload.exp,
      sn: issued.payload.sn,
      code: issued.code,
      mid,
      bindings,
    };
    await persistPass(kv, updated, issued);
    return json({
      ok: true,
      code: issued.code,
      sn: issued.payload.sn,
      exp: updated.exp,
      plan: rec.plan,
      tier: issued.payload.tier,
      seats_used: activeBindings.length,
      seats_total: rec.seats || planSpec.seats,
    });
  }

  // 2. Trial anti-abuse: 1x per machine lifetime
  if (rec.plan === 'trial') {
    const priorTrialSn = await kv.get(`trial:${mid}`);
    if (priorTrialSn) {
      return json({
        ok: false,
        error_code: 'TRIAL_USED',
        error: '当前设备已使用过 24 小时极速体验卡（每台电脑限体验 1 次），请升级月卡或年卡继续使用',
      }, 409);
    }
  }

  const seatsMax = Number(rec.seats || planSpec.seats || 1);
  const transfersMax = Number(rec.transfers ?? planSpec.transfers ?? 0);
  let transfersUsed = Number(rec.transfers_used || 0);

  // 3. Check seat capacity vs self-service PC transfer
  if (activeBindings.length >= seatsMax) {
    const transfersLeft = Math.max(0, transfersMax - transfersUsed);
    if (!wantTransfer) {
      const devices = activeBindings.map((b) => `${b.mid.slice(0, 8)}****${b.mid.slice(-4)}`);
      const masked = devices.join(', ');
      return json({
        ok: false,
        error_code: 'SEAT_FULL',
        seats_used: activeBindings.length,
        seats_total: seatsMax,
        transfers_left: transfersLeft,
        bound_machines: masked,
        error: transfersLeft > 0
          ? `席位已满（${seatsMax} 台）。确认换机会解绑首个仍在使用的席位 ${devices[0]}，并消耗 1 次额度（当前剩余 ${transfersLeft} 次）。客户档案需另行迁移。设备不符或无法辨认时，请停止操作并联系支持。`
          : `该激活口令已达到最大设备席位数（${seatsMax} 台：${masked}），且年度免费换机次数已用完。如需扩容或协助请联系客服。`,
      }, 409);
    }
    if (transfersLeft <= 0) {
      return json({
        ok: false,
        error_code: 'NO_TRANSFERS_LEFT',
        error: '该授权本年度免费换机次数已用完，请联系官方客服协助处理',
      }, 409);
    }
    // Revoke the oldest active binding so the previous machine deactivates automatically
    const oldestActiveIdx = bindings.findIndex((b) => b && !b.replaced);
    if (oldestActiveIdx >= 0) {
      const oldBinding = bindings[oldestActiveIdx];
      bindings[oldestActiveIdx] = { ...oldBinding, replaced: true, replaced_by: mid, replaced_at: now.toISOString() };
      if (oldBinding.sn) {
        const revList = (await kv.get(REVOKED_KEY, 'json')) || [];
        if (!revList.includes(oldBinding.sn)) {
          revList.push(oldBinding.sn);
          await kv.put(REVOKED_KEY, JSON.stringify(revList));
        }
      }
      transfersUsed += 1;
    }
  }

  // 4. Sign hardware-bound BRK1 license for `mid`
  const key = await importSigningKey(env.LICENSE_SIGNING_KEY);
  const issued = await issueLicense(key, {
    mid,
    plan: rec.plan,
    customer: rec.name || rec.email,
    now,
    fixedExpIso: rec.exp || '',
  });
  const finalExp = rec.exp || issued.payload.exp;
  bindings.push({
    mid,
    sn: issued.payload.sn,
    code: issued.code,
    activated_at: now.toISOString(),
  });

  const activeCountNow = bindings.filter((b) => b && !b.replaced).length;
  const updated = {
    ...rec,
    status: 'issued',
    exp: finalExp,
    sn: issued.payload.sn,
    code: issued.code,
    mid: seatsMax === 1 ? mid : (rec.mid || mid),
    transfers_used: transfersUsed,
    bindings,
  };
  await persistPass(kv, updated, issued);
  if (rec.plan === 'trial') {
    await kv.put(`trial:${mid}`, issued.payload.sn);
  }

  return json({
    ok: true,
    code: issued.code,
    sn: issued.payload.sn,
    exp: finalExp,
    plan: rec.plan,
    tier: issued.payload.tier,
    seats_used: activeCountNow,
    seats_total: seatsMax,
    transfers_left: Math.max(0, transfersMax - transfersUsed),
  });
}

async function persistPass(kv, updated, issued) {
  await kv.put(`pass:${updated.pass_code}`, JSON.stringify(updated));
  if (updated.checkout_id) {
    await kv.put(`license:${updated.checkout_id}`, JSON.stringify(updated));
  }
  await kv.put(`issued:${issued.payload.sn}`, JSON.stringify(updated));
}
