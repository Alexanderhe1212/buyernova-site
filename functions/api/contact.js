/**
 * Cloudflare Pages Function: /api/contact
 * - POST: Captures website inquiries & BRM license orders into BUYERNOVA_LEADS KV
 * - GET:  Authenticated pull bridge for Hugo's local BuyerNova CRM auto-sync daemon
 */

function corsHeaders() {
  return {
    "Access-Control-Allow-Origin": "https://buyernova.com",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Accept, X-BuyerNova-Sync-Token",
  };
}

export async function onRequestOptions() {
  return new Response(null, { status: 204, headers: corsHeaders() });
}

const LEADS_INDEX_KEY = "leads:index";

async function readLeadsIndex(kv) {
  const raw = await kv.get(LEADS_INDEX_KEY, "json");
  if (Array.isArray(raw)) {
    return raw.filter((k) => typeof k === "string" && k.startsWith("lead:"));
  }
  // One-time migration from legacy prefix scan -> indexed reads (cuts KV.list() by ~99.9%)
  const listed = await kv.list({ prefix: "lead:", limit: 100 });
  const keys = (listed.keys || []).map((k) => k.name).filter((k) => k.startsWith("lead:"));
  await kv.put(LEADS_INDEX_KEY, JSON.stringify(keys));
  return keys;
}

export async function onRequestGet(context) {
  const { request, env } = context;
  const expected = (env?.SYNC_TOKEN || "").trim();
  const supplied = (request.headers.get("X-BuyerNova-Sync-Token") || "").trim();
  if (!expected || supplied.length < 16 || supplied !== expected) {
    return new Response(JSON.stringify({ ok: false, error: "Unauthorized" }), {
      status: 401,
      headers: { "Content-Type": "application/json" },
    });
  }
  if (!env?.BUYERNOVA_LEADS) {
    return new Response(JSON.stringify({ ok: true, items: [], kv_bound: false }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  }
  const url = new URL(request.url);
  const ackRaw = url.searchParams.get("ack") || "";
  if (ackRaw) {
    const ackKeys = ackRaw.split(",").map((s) => s.trim()).filter((s) => s.startsWith("lead:"));
    const ackSet = new Set(ackKeys);
    for (const k of ackKeys) {
      await env.BUYERNOVA_LEADS.delete(k);
    }
    if (ackKeys.length > 0) {
      const current = await readLeadsIndex(env.BUYERNOVA_LEADS);
      const next = current.filter((k) => !ackSet.has(k));
      if (next.length !== current.length) {
        await env.BUYERNOVA_LEADS.put(LEADS_INDEX_KEY, JSON.stringify(next));
      }
    }
    return new Response(JSON.stringify({ ok: true, acked: true }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  }
  const keyNames = (await readLeadsIndex(env.BUYERNOVA_LEADS)).slice(0, 50);
  const items = [];
  const stale = [];
  for (const keyName of keyNames) {
    const val = await env.BUYERNOVA_LEADS.get(keyName, "json");
    if (val) {
      items.push({ kv_key: keyName, ...val });
    } else {
      stale.push(keyName);
    }
  }
  if (stale.length > 0) {
    const staleSet = new Set(stale);
    const cleaned = keyNames.filter((k) => !staleSet.has(k));
    await env.BUYERNOVA_LEADS.put(LEADS_INDEX_KEY, JSON.stringify(cleaned));
  }
  return new Response(JSON.stringify({ ok: true, kv_bound: true, items }), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

export async function onRequestPost(context) {
  const { request, env } = context;
  let data = {};
  const ct = (request.headers.get("content-type") || "").toLowerCase();

  try {
    if (ct.includes("application/json")) {
      data = await request.json();
    } else {
      const fd = await request.formData();
      for (const [k, v] of fd.entries()) {
        data[k] = typeof v === "string" ? v : v.name;
      }
    }
  } catch {
    return new Response(JSON.stringify({ ok: false, error: "Invalid request payload" }), {
      status: 400,
      headers: { "Content-Type": "application/json", ...corsHeaders() },
    });
  }

  // Honeypot spam filter
  if (data._gotcha) {
    return new Response(JSON.stringify({ ok: true, id: "BN-FILTERED" }), {
      status: 200,
      headers: { "Content-Type": "application/json", ...corsHeaders() },
    });
  }

  const now = new Date();
  const ymd = now.toISOString().slice(0, 10).replace(/-/g, "");
  const rand = Math.random().toString(36).slice(2, 6).toUpperCase();
  const ticketId = `BN-${ymd}-${rand}`;

  const record = {
    ticket_id: ticketId,
    submitted_at: now.toISOString(),
    name: String(data.name || data.company || "").trim().slice(0, 200),
    email: String(data.email || "").trim().slice(0, 200),
    plan: String(data.plan || "").trim().slice(0, 120),
    machine_code: String(data.machine_code || "").trim().slice(0, 120),
    payment_ref: String(data.payment_ref || "").trim().slice(0, 200),
    message: String(data.message || "").trim().slice(0, 2000),
    page_lang: String(data.page_lang || "en").slice(0, 16),
    first_touch_attribution: String(data.first_touch_attribution || "").slice(0, 500),
    cf_country: request.cf?.country || "",
  };

  console.log("[BUYERNOVA_INQUIRY]", JSON.stringify(record));

  if (env?.BUYERNOVA_LEADS) {
    const kvKey = `lead:${now.toISOString()}:${ticketId}`;
    await env.BUYERNOVA_LEADS.put(kvKey, JSON.stringify(record), { expirationTtl: 60 * 60 * 24 * 90 });
    const current = await readLeadsIndex(env.BUYERNOVA_LEADS);
    if (!current.includes(kvKey)) {
      current.push(kvKey);
      await env.BUYERNOVA_LEADS.put(LEADS_INDEX_KEY, JSON.stringify(current.slice(-200)));
    }
  }

  const relayUrl = env?.INQUIRY_WEBHOOK_URL || env?.FORMSPREE_URL || "";
  if (relayUrl) {
    context.waitUntil(
      fetch(relayUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(record),
      }).catch(() => {})
    );
  }

  const summaryText = [
    `[BuyerNova Ticket ${ticketId}]`,
    record.plan ? `Plan: ${record.plan}` : "",
    record.machine_code ? `Machine: ${record.machine_code}` : "",
    record.name ? `Name/Co: ${record.name}` : "",
    record.email ? `Contact: ${record.email}` : "",
    record.message ? `Note: ${record.message}` : "",
  ]
    .filter(Boolean)
    .join("\n");

  const mailtoUrl = `mailto:support@buyernova.com?subject=${encodeURIComponent(`[BuyerNova Ticket ${ticketId}]`)}&body=${encodeURIComponent(summaryText)}`;

  return new Response(JSON.stringify({ ok: true, id: ticketId, mailto_url: mailtoUrl }), {
    status: 200,
    headers: { "Content-Type": "application/json", ...corsHeaders() },
  });
}
