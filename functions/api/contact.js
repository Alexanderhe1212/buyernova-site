/**
 * Cloudflare Pages Function: POST /api/contact
 * Native zero-cost inquiry & license order capture for https://buyernova.com
 */

function corsHeaders() {
  return {
    "Access-Control-Allow-Origin": "https://buyernova.com",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Accept",
  };
}

export async function onRequestOptions() {
  return new Response(null, { status: 204, headers: corsHeaders() });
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

  // Optional upstream webhook / Formspree relay (non-blocking best effort)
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

  const waUrl = `https://wa.me/8617207110964?text=${encodeURIComponent(summaryText)}`;

  return new Response(JSON.stringify({ ok: true, id: ticketId, wa_url: waUrl }), {
    status: 200,
    headers: { "Content-Type": "application/json", ...corsHeaders() },
  });
}
