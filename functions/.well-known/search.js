// Cloudflare Pages Function: /.well-known/search
// Implements Cloudflare's "Search for Agents" contract (GET + HTTP QUERY RFC 10008)
// Returns ranked, source-cited Markdown passages from BuyerNova's pre-built bilingual index.

const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, QUERY, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Accept",
};

const STOP_WORDS = new Set([
  "the", "a", "an", "and", "or", "for", "to", "of", "in", "on", "at", "by", "with",
  "is", "are", "was", "were", "be", "been", "how", "what", "why", "when", "where",
  "does", "do", "did", "can", "could", "should", "would", "this", "that", "from",
  "into", "about", "your", "our", "my", "it", "its", "as", "not", "no", "yes",
]);

function tokenize(query) {
  const q = String(query || "").toLowerCase().trim();
  const tokens = new Set();
  // English / alphanumeric terms
  const words = q.match(/[a-z0-9][a-z0-9._-]{1,}/g) || [];
  for (const w of words) {
    if (!STOP_WORDS.has(w)) tokens.add(w);
  }
  // CJK characters & bigrams for Chinese queries
  const cjkRuns = q.match(/[\u4e00-\u9fff]+/g) || [];
  for (const run of cjkRuns) {
    if (run.length <= 4) tokens.add(run);
    for (let i = 0; i < run.length - 1; i++) {
      tokens.add(run.slice(i, i + 2));
    }
    if (run.length === 1) tokens.add(run);
  }
  return Array.from(tokens);
}

function scoreDoc(doc, rawQuery, tokens) {
  const title = (doc.title || "").toLowerCase();
  const desc = (doc.description || "").toLowerCase();
  const content = (doc.content || "").toLowerCase();
  const path = (doc.path || "").toLowerCase();
  const qLower = rawQuery.toLowerCase().trim();

  let score = 0;
  if (qLower.length >= 3) {
    if (title.includes(qLower)) score += 18;
    if (desc.includes(qLower)) score += 10;
    if (content.includes(qLower)) score += 6;
  }

  let matchedTokens = 0;
  for (const t of tokens) {
    let hit = false;
    if (title.includes(t)) {
      score += 7;
      hit = true;
    }
    if (path.includes(t)) {
      score += 4;
      hit = true;
    }
    if (desc.includes(t)) {
      score += 4;
      hit = true;
    }
    const idx = content.indexOf(t);
    if (idx !== -1) {
      // Count occurrences up to 5
      let count = 0;
      let pos = idx;
      while (pos !== -1 && count < 5) {
        count++;
        pos = content.indexOf(t, pos + t.length);
      }
      score += 1.5 + Math.min(count, 5) * 0.6;
      hit = true;
    }
    if (hit) matchedTokens++;
  }

  if (tokens.length > 0 && matchedTokens > 0) {
    score *= 0.6 + 0.4 * (matchedTokens / tokens.length);
  }
  return score;
}

function buildExcerpt(content, tokens, maxLen = 700) {
  const text = String(content || "").trim();
  if (!text) return "";
  const lower = text.toLowerCase();
  let bestPos = 0;
  for (const t of tokens) {
    const pos = lower.indexOf(t);
    if (pos !== -1) {
      bestPos = Math.max(0, pos - 140);
      break;
    }
  }
  let slice = text.slice(bestPos, bestPos + maxLen).trim();
  if (bestPos > 0) slice = "..." + slice;
  if (bestPos + maxLen < text.length) slice = slice + "...";
  return slice;
}

async function extractQuery(request) {
  const url = new URL(request.url);
  const method = request.method.toUpperCase();
  const maxParam = Math.min(Math.max(parseInt(url.searchParams.get("limit") || "6", 10) || 6, 1), 10);

  if (method === "GET" || method === "HEAD") {
    return { q: (url.searchParams.get("q") || "").trim(), limit: maxParam };
  }

  // RFC 10008 HTTP QUERY (or POST)
  const contentType = (request.headers.get("content-type") || "").toLowerCase();
  const rawBody = (await request.text()).trim();
  if (!rawBody) {
    return { q: (url.searchParams.get("q") || "").trim(), limit: maxParam };
  }
  if (contentType.includes("application/json") || rawBody.startsWith("{")) {
    try {
      const parsed = JSON.parse(rawBody);
      const q = String(parsed.q || parsed.query || "").trim();
      const lim = Math.min(Math.max(parseInt(parsed.limit || String(maxParam), 10) || maxParam, 1), 10);
      return { q, limit: lim };
    } catch {
      return { q: rawBody, limit: maxParam };
    }
  }
  return { q: rawBody, limit: maxParam };
}

export async function onRequest(context) {
  const { request, env } = context;
  const method = request.method.toUpperCase();

  if (method === "OPTIONS") {
    return new Response(null, { status: 204, headers: CORS_HEADERS });
  }

  if (!["GET", "HEAD", "QUERY", "POST"].includes(method)) {
    return new Response("Method Not Allowed. Use GET or HTTP QUERY.\n", {
      status: 405,
      headers: { ...CORS_HEADERS, "Content-Type": "text/markdown; charset=utf-8", Allow: "GET, QUERY, POST, OPTIONS" },
    });
  }

  const { q, limit } = await extractQuery(request);
  const origin = new URL(request.url).origin;

  if (!q) {
    const helpMd = [
      "---",
      `endpoint: "${origin}/.well-known/search?q={query}"`,
      'methods: ["GET", "QUERY"]',
      'format: "text/markdown"',
      "---",
      "",
      "# BuyerNova Search for Agents",
      "",
      "Query this endpoint with keywords or natural-language questions (English or Chinese) to retrieve relevant Markdown passages from BuyerNova.",
      "",
      "## Examples",
      "",
      "```sh",
      `curl --get "${origin}/.well-known/search" --data-urlencode "q=whatsapp crm email warmup"`,
      `curl -X QUERY "${origin}/.well-known/search" --header "Content-Type: text/plain" --data "How does BuyerNova prevent cold email spam?"`,
      `curl -X QUERY "${origin}/.well-known/search" --header "Content-Type: application/json" --data '{"q":"24 language buyer discovery"}'`,
      "```",
      "",
    ].join("\n");
    return new Response(method === "HEAD" ? null : helpMd, {
      status: 200,
      headers: {
        ...CORS_HEADERS,
        "Content-Type": "text/markdown; charset=utf-8",
        "Cache-Control": "public, max-age=300",
        "X-Agent-Search": "buyernova-edge-v1",
      },
    });
  }

  const assetRes = await env.ASSETS.fetch(new Request(new URL("/search-index.json", request.url)));
  if (!assetRes.ok) {
    return new Response("# Search Index Unavailable\n\nPlease try again shortly.\n", {
      status: 503,
      headers: { ...CORS_HEADERS, "Content-Type": "text/markdown; charset=utf-8" },
    });
  }

  const indexData = await assetRes.json();
  const docs = Array.isArray(indexData.docs) ? indexData.docs : [];
  const tokens = tokenize(q);

  const scored = docs
    .map((doc) => ({ doc, score: scoreDoc(doc, q, tokens) }))
    .filter((item) => item.score > 0)
    .sort((a, b) => b.score - a.score)
    .slice(0, limit);

  const maxScore = scored.length > 0 ? scored[0].score : 1;

  const lines = [
    "---",
    `query: ${JSON.stringify(q)}`,
    `results_count: ${scored.length}`,
    `site: "${indexData.site || origin}"`,
    `endpoint: "${origin}/.well-known/search?q={query}"`,
    "---",
    "",
    `# Search Results for: ${q}`,
    "",
  ];

  if (scored.length === 0) {
    lines.push("No matching pages were found for this query. Try broader keywords or inspect `/llms.txt` for the full site index.");
  } else {
    scored.forEach((item, idx) => {
      const normScore = Math.min(1, item.score / Math.max(maxScore, 10)).toFixed(2);
      const excerpt = buildExcerpt(item.doc.content, tokens);
      lines.push(`## ${idx + 1}. ${item.doc.title}`);
      lines.push(`- **Source**: ${item.doc.url}`);
      lines.push(`- **Language**: ${item.doc.lang} | **Last Modified**: ${item.doc.lastmod} | **Score**: ${normScore}`);
      if (item.doc.description) {
        lines.push(`- **Summary**: ${item.doc.description}`);
      }
      lines.push("");
      lines.push(excerpt);
      lines.push("");
      lines.push("---");
      lines.push("");
    });
  }

  return new Response(method === "HEAD" ? null : lines.join("\n"), {
    status: 200,
    headers: {
      ...CORS_HEADERS,
      "Content-Type": "text/markdown; charset=utf-8",
      "Cache-Control": "public, max-age=300",
      "X-Agent-Search": "buyernova-edge-v1",
    },
  });
}
