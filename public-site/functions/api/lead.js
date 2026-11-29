import { isBusiness } from "../_shared/knowledge.js";

// LEAD_WEBHOOK_URL is effectively required: without it this endpoint returns 503
// and the page shows the email fallback. Set it to any webhook URL (for example a
// Zapier, Make or Google Apps Script hook) that emails the owner or appends to a
// sheet. It receives JSON: business, name, email, phone, company, message, source, receivedAt.

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const CAPS = { name: 120, email: 254, phone: 40, company: 160, message: 2000 };

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
  });
}

const MAX_BODY_BYTES = 8192;

// Reads and parses the body, enforcing MAX_BODY_BYTES on Content-Length and on the real text.
// Returns { body } or { response }.
async function readBody(request) {
  const len = Number(request.headers.get("Content-Length"));
  if (Number.isFinite(len) && len > MAX_BODY_BYTES) return { response: json({ error: "payload_too_large" }, 413) };
  let text;
  try {
    text = await request.text();
  } catch {
    return { response: json({ error: "invalid_json" }, 400) };
  }
  if (text.length > MAX_BODY_BYTES) return { response: json({ error: "payload_too_large" }, 413) };
  try {
    return { body: JSON.parse(text) };
  } catch {
    return { response: json({ error: "invalid_json" }, 400) };
  }
}

function sameOrigin(request) {
  const origin = request.headers.get("Origin");
  if (!origin) return false;
  try {
    return new URL(origin).host === new URL(request.url).host;
  } catch {
    return false;
  }
}

// Returns { error } or { lead }. Honeypot hits return { drop: true }.
export function validateLead(body) {
  if (!body || typeof body !== "object") return { error: "bad_request" };
  if (typeof body.company_url === "string" && body.company_url.trim() !== "") return { drop: true };
  if (!isBusiness(body.business)) return { error: "unknown_business" };
  const lead = { business: body.business };
  for (const [k, cap] of Object.entries(CAPS)) {
    const v = body[k];
    if (v == null || v === "") { lead[k] = ""; continue; }
    if (typeof v !== "string" || v.length > cap) return { error: "bad_" + k };
    lead[k] = v.trim();
  }
  if (!EMAIL_RE.test(lead.email)) return { error: "bad_email" };
  return { lead };
}

// Rate limiting: set a Cloudflare rate-limiting rule on /api/* (no bindings used here).

export async function onRequestPost({ request, env }) {
  if (!sameOrigin(request)) return json({ error: "forbidden" }, 403);
  const parsed = await readBody(request);
  if (parsed.response) return parsed.response;
  const body = parsed.body;
  const r = validateLead(body);
  if (r.drop) return json({ ok: true });
  if (r.error) return json({ error: r.error }, 400);

  const url = env && env.LEAD_WEBHOOK_URL;
  if (!url) return json({ error: "lead_capture_not_configured" }, 503);

  try {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...r.lead, source: "bbg-public-site", receivedAt: new Date().toISOString() }),
    });
    if (res.status >= 200 && res.status < 300) return json({ ok: true });
    return json({ error: "upstream_error" }, 502);
  } catch {
    return json({ error: "upstream_error" }, 502);
  }
}

export async function onRequest() {
  return json({ error: "method_not_allowed" }, 405);
}
