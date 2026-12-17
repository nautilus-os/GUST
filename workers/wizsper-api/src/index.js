const CHANNELS = new Set(["general", "help", "ideas"]);
const MAX_BODY_BYTES = 16 * 1024;
const MAX_MESSAGES_PER_WINDOW = 5;
const RATE_WINDOW_MS = 30_000;

const json = (body, status = 200, headers = {}) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", ...headers },
  });

const id = () => crypto.randomUUID();
const validId = (value) => typeof value === "string" && /^[a-zA-Z0-9_-]{8,80}$/.test(value);
const cleanText = (value, limit) =>
  typeof value === "string" ? value.trim().replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, "").slice(0, limit) : "";

function corsHeaders(request, env) {
  const origin = request.headers.get("Origin");
  const allowed = env.APP_ORIGIN || "*";
  const headers = {
    "access-control-allow-methods": "GET, POST, PUT, DELETE, OPTIONS",
    "access-control-allow-headers": "Authorization, Content-Type",
    "access-control-max-age": "86400",
    vary: "Origin",
  };
  if (allowed === "*") headers["access-control-allow-origin"] = "*";
  else if (origin === allowed) headers["access-control-allow-origin"] = allowed;
  return headers;
}

function withCors(response, request, env) {
  const headers = new Headers(response.headers);
  for (const [name, value] of Object.entries(corsHeaders(request, env))) headers.set(name, value);
  return new Response(response.body, { status: response.status, headers });
}

async function readJson(request) {
  const length = Number(request.headers.get("content-length") || 0);
  if (length > MAX_BODY_BYTES) return null;
  try {
    const text = await request.text();
    if (text.length > MAX_BODY_BYTES) return null;
    return JSON.parse(text);
  } catch {
    return null;
  }
}

function isAdmin(request, env) {
  const expected = env.ADMIN_TOKEN;
  const authorization = request.headers.get("Authorization") || "";
  return typeof expected === "string" && expected.length >= 32 &&
    authorization === `Bearer ${expected}`;
}

async function applyRateLimit(db, userId, now) {
  const result = await db.prepare(`
    INSERT INTO chat_rate_limits (user_id, window_started_at, message_count)
    VALUES (?, ?, 1)
    ON CONFLICT(user_id) DO UPDATE SET
      message_count = CASE
        WHEN chat_rate_limits.window_started_at <= ? THEN 1
        ELSE chat_rate_limits.message_count + 1
      END,
      window_started_at = CASE
        WHEN chat_rate_limits.window_started_at <= ? THEN ?
        ELSE chat_rate_limits.window_started_at
      END
    WHERE chat_rate_limits.window_started_at <= ? OR chat_rate_limits.message_count < ?
  `).bind(
    userId, now, now - RATE_WINDOW_MS, now - RATE_WINDOW_MS, now,
    now - RATE_WINDOW_MS, MAX_MESSAGES_PER_WINDOW,
  ).run();
  return result.meta.changes > 0;
}

async function route(request, env) {
  const url = new URL(request.url);
  const path = url.pathname.replace(/\/+$/, "") || "/";
  const method = request.method.toUpperCase();

  if (method === "OPTIONS") return new Response(null, { status: 204 });
  if (path === "/api/v1/health" && method === "GET") {
    return json({ ok: true, service: "wizsper-api", version: 1 });
  }

  if (!env.DB) return json({ error: "Backend storage is not configured." }, 503);

  if (path === "/api/v1/chat/channels" && method === "GET") {
    return json({ channels: [
      { id: "general", name: "General" },
      { id: "help", name: "Help" },
      { id: "ideas", name: "Ideas" },
    ] });
  }

  if (path === "/api/v1/chat/messages" && method === "GET") {
    const channel = url.searchParams.get("channel") || "general";
    if (!CHANNELS.has(channel)) return json({ error: "Unknown chat channel." }, 400);
    const after = Number(url.searchParams.get("after") || 0);
    if (!Number.isSafeInteger(after) || after < 0) return json({ error: "Invalid message cursor." }, 400);
    const messages = await env.DB.prepare(`
      SELECT id, channel, user_id AS userId, username, body, created_at AS createdAt
      FROM chat_messages
      WHERE channel = ? AND deleted_at IS NULL AND created_at >= ?
      ORDER BY created_at DESC, id DESC
      LIMIT 100
    `).bind(channel, after).all();
    return json({ messages: messages.results.reverse() });
  }

  if (path === "/api/v1/chat/messages" && method === "POST") {
    const body = await readJson(request);
    if (!body) return json({ error: "Request body must be valid JSON under 16 KB." }, 400);
    const channel = cleanText(body.channel, 20);
    const userId = cleanText(body.userId, 80);
    const username = cleanText(body.username, 22);
    const message = cleanText(body.message, 1000);
    if (!CHANNELS.has(channel) || !validId(userId) || username.length < 2 || !message) {
      return json({ error: "Provide a valid channel, nickname, user ID, and message." }, 400);
    }

    const now = Date.now();
    const ban = await env.DB.prepare(
      "SELECT expires_at AS expiresAt FROM chat_bans WHERE user_id = ?",
    ).bind(userId).first();
    if (ban && (ban.expiresAt === null || ban.expiresAt > now)) {
      return json({ error: "This account is currently muted from community chat." }, 403);
    }
    if (!await applyRateLimit(env.DB, userId, now)) {
      return json({ error: "Slow down before sending another message." }, 429);
    }

    const messageId = id();
    await env.DB.prepare(`
      INSERT INTO chat_messages (id, channel, user_id, username, body, created_at)
      VALUES (?, ?, ?, ?, ?, ?)
    `).bind(messageId, channel, userId, username, message, now).run();
    return json({
      message: { id: messageId, channel, userId, username, body: message, createdAt: now },
    }, 201);
  }

  if (path === "/api/v1/chat/reports" && method === "POST") {
    const body = await readJson(request);
    if (!body) return json({ error: "Request body must be valid JSON under 16 KB." }, 400);
    const messageId = cleanText(body.messageId, 80);
    const reporterId = cleanText(body.reporterId, 80);
    const reason = cleanText(body.reason, 300);
    if (!validId(messageId) || !validId(reporterId) || reason.length < 3) {
      return json({ error: "Provide a message, valid reporter ID, and reason." }, 400);
    }
    const exists = await env.DB.prepare(
      "SELECT id FROM chat_messages WHERE id = ? AND deleted_at IS NULL",
    ).bind(messageId).first();
    if (!exists) return json({ error: "Message was not found." }, 404);
    try {
      await env.DB.prepare(`
        INSERT INTO chat_reports (id, message_id, reporter_id, reason, created_at)
        VALUES (?, ?, ?, ?, ?)
      `).bind(id(), messageId, reporterId, reason, Date.now()).run();
    } catch (error) {
      if (String(error).includes("UNIQUE")) return json({ error: "You already reported this message." }, 409);
      throw error;
    }
    return json({ ok: true }, 201);
  }

  if (path === "/api/v1/errors" && method === "POST") {
    const body = await readJson(request);
    if (!body) return json({ error: "Request body must be valid JSON under 16 KB." }, 400);
    const category = cleanText(body.category, 40);
    const message = cleanText(body.message, 1000);
    const stack = cleanText(body.stack, 4000);
    const appVersion = cleanText(body.appVersion, 40);
    if (!category || !message) return json({ error: "An error category and message are required." }, 400);
    const reportId = id();
    await env.DB.prepare(`
      INSERT INTO error_reports (id, category, message, stack, app_version, created_at)
      VALUES (?, ?, ?, ?, ?, ?)
    `).bind(reportId, category, message, stack, appVersion, Date.now()).run();
    return json({ ok: true, id: reportId }, 201);
  }

  if (path.startsWith("/api/v1/admin/")) {
    if (!isAdmin(request, env)) return json({ error: "Admin authentication required." }, 401);

    if (path === "/api/v1/admin/overview" && method === "GET") {
      const [errors, reports, messages] = await Promise.all([
        env.DB.prepare("SELECT COUNT(*) AS count FROM error_reports WHERE resolved_at IS NULL").first(),
        env.DB.prepare("SELECT COUNT(*) AS count FROM chat_reports WHERE resolved_at IS NULL").first(),
        env.DB.prepare("SELECT COUNT(*) AS count FROM chat_messages WHERE deleted_at IS NULL").first(),
      ]);
      return json({ openErrors: errors.count, openReports: reports.count, messages: messages.count });
    }

    if (path === "/api/v1/admin/errors" && method === "GET") {
      const rows = await env.DB.prepare(`
        SELECT id, category, message, stack, app_version AS appVersion,
          created_at AS createdAt, resolved_at AS resolvedAt
        FROM error_reports ORDER BY created_at DESC LIMIT 100
      `).all();
      return json({ errors: rows.results });
    }

    if (path === "/api/v1/admin/reports" && method === "GET") {
      const rows = await env.DB.prepare(`
        SELECT r.id, r.message_id AS messageId, r.reporter_id AS reporterId,
          r.reason, r.created_at AS createdAt, r.resolved_at AS resolvedAt,
          m.username, m.body, m.user_id AS userId
        FROM chat_reports r LEFT JOIN chat_messages m ON m.id = r.message_id
        ORDER BY r.created_at DESC LIMIT 100
      `).all();
      return json({ reports: rows.results });
    }

    if (path === "/api/v1/admin/bans" && method === "GET") {
      const rows = await env.DB.prepare(`
        SELECT user_id AS userId, reason, created_at AS createdAt, expires_at AS expiresAt
        FROM chat_bans WHERE expires_at IS NULL OR expires_at > ?
        ORDER BY created_at DESC LIMIT 100
      `).bind(Date.now()).all();
      return json({ bans: rows.results });
    }

    const errorMatch = path.match(/^\/api\/v1\/admin\/errors\/([a-zA-Z0-9_-]{8,80})\/resolve$/);
    if (errorMatch && method === "POST") {
      await env.DB.prepare(
        "UPDATE error_reports SET resolved_at = ? WHERE id = ?",
      ).bind(Date.now(), errorMatch[1]).run();
      return json({ ok: true });
    }

    const reportMatch = path.match(/^\/api\/v1\/admin\/reports\/([a-zA-Z0-9_-]{8,80})\/resolve$/);
    if (reportMatch && method === "POST") {
      await env.DB.prepare(
        "UPDATE chat_reports SET resolved_at = ? WHERE id = ?",
      ).bind(Date.now(), reportMatch[1]).run();
      return json({ ok: true });
    }

    const messageMatch = path.match(/^\/api\/v1\/admin\/messages\/([a-zA-Z0-9_-]{8,80})$/);
    if (messageMatch && method === "DELETE") {
      await env.DB.prepare(
        "UPDATE chat_messages SET deleted_at = ? WHERE id = ? AND deleted_at IS NULL",
      ).bind(Date.now(), messageMatch[1]).run();
      return json({ ok: true });
    }

    const banMatch = path.match(/^\/api\/v1\/admin\/users\/([a-zA-Z0-9_-]{8,80})\/ban$/);
    if (banMatch && method === "PUT") {
      const body = await readJson(request);
      if (!body || typeof body.banned !== "boolean") {
        return json({ error: "Provide a boolean banned value." }, 400);
      }
      if (!body.banned) {
        await env.DB.prepare("DELETE FROM chat_bans WHERE user_id = ?").bind(banMatch[1]).run();
      } else {
        const reason = cleanText(body.reason, 300);
        const expiresAt = Number.isSafeInteger(body.expiresAt) ? body.expiresAt : null;
        await env.DB.prepare(`
          INSERT INTO chat_bans (user_id, reason, created_at, expires_at) VALUES (?, ?, ?, ?)
          ON CONFLICT(user_id) DO UPDATE SET reason = excluded.reason,
            created_at = excluded.created_at, expires_at = excluded.expires_at
        `).bind(banMatch[1], reason, Date.now(), expiresAt).run();
      }
      return json({ ok: true });
    }

    return json({ error: "Admin endpoint not found." }, 404);
  }

  return json({ error: "Not found." }, 404);
}

export default {
  async fetch(request, env) {
    try {
      return withCors(await route(request, env), request, env);
    } catch (error) {
      console.error("Wizsper API request failed:", error);
      return withCors(json({ error: "The request could not be completed." }, 500), request, env);
    }
  },
};

export { cleanText, validId };
