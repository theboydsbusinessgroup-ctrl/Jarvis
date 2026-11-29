import Anthropic from "@anthropic-ai/sdk";
import { isBusiness, systemPrompt, EMAIL } from "../_shared/knowledge.js";

const DEFAULT_MODEL = "claude-haiku-5-5"; // deliberate low-cost choice for support chat
const MAX_MESSAGES = 12;
const MAX_CHARS = 1500;
const SAFE_REPLY = `I can't answer that here. Please email ${EMAIL} and a person will reply.`;

// Rate limiting: a real per-IP limit needs a binding (KV, Durable Object or the
// Rate Limiting binding). Set a Cloudflare rate-limiting rule on /api/* in the
// dashboard (Security > WAF > Rate limiting rules). The in-memory counter below
// only slows a single isolate and is a best-effort extra, not a guarantee.
const WINDOW_MS = 60_000;
const MAX_PER_WINDOW = 20;
const hits = new Map();
function limited(ip) {
  const now = Date.now();
  if (hits.size > 5000) hits.clear();
  const rec = hits.get(ip);
  if (!rec || now - rec.start > WINDOW_MS) {
    hits.set(ip, { start: now, n: 1 });
    return false;
  }
  rec.n += 1;
  return rec.n > MAX_PER_WINDOW;
}

// Overridable in tests.
export const deps = { createClient: (apiKey) => new Anthropic({ apiKey }) };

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

export function validate(body) {
  if (!body || typeof body !== "object") return "bad_request";
  if (!isBusiness(body.business)) return "unknown_business";
  const m = body.messages;
  if (!Array.isArray(m) || m.length < 1 || m.length > MAX_MESSAGES) return "bad_messages";
  for (const x of m) {
    if (!x || typeof x !== "object") return "bad_messages";
    if (x.role !== "user" && x.role !== "assistant") return "bad_role";
    if (typeof x.content !== "string" || x.content.trim() === "" || x.content.length > MAX_CHARS) return "bad_content";
  }
  if (m[0].role !== "user") return "first_must_be_user";
  if (m[m.length - 1].role !== "user") return "last_must_be_user";
  return null;
}

export async function onRequestPost({ request, env }) {
  if (!sameOrigin(request)) return json({ error: "forbidden" }, 403);

  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  if (limited(ip)) return json({ error: "rate_limited", fallback: true }, 429);

  const parsed = await readBody(request);
  if (parsed.response) return parsed.response;
  const body = parsed.body;
  const bad = validate(body);
  if (bad) return json({ error: bad }, 400);

  const apiKey = env && env.ANTHROPIC_API_KEY;
  if (!apiKey) return json({ fallback: true });

  const messages = body.messages.map((x) => ({ role: x.role, content: x.content }));
  try {
    const client = deps.createClient(apiKey);
    const response = await client.messages.create({
      model: (env && env.CHAT_MODEL) || DEFAULT_MODEL,
      max_tokens: 1024,
      output_config: { effort: "low" },
      system: systemPrompt(body.business),
      messages,
    });
    if (response.stop_reason === "refusal" || response.stop_reason === "max_tokens") {
      return json({ reply: SAFE_REPLY });
    }
    const text = (response.content || [])
      .filter((b) => b.type === "text")
      .map((b) => b.text)
      .join("")
      .trim();
    if (!text) return json({ reply: SAFE_REPLY });
    return json({ reply: text });
  } catch (err) {
    if (err instanceof Anthropic.RateLimitError) return json({ error: "rate_limited", fallback: true }, 429);
    if (err instanceof Anthropic.APIError) return json({ error: "upstream_error", fallback: true }, 502);
    return json({ error: "server_error", fallback: true }, 500);
  }
}

export async function onRequest({ request }) {
  return json({ error: "method_not_allowed" }, 405);
}
