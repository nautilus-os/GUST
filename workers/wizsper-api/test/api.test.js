import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import worker from "../src/index.js";

const ADMIN_TOKEN = "test-admin-token-0123456789-abcdefgh";
const migration = readFileSync(new URL("../migrations/0001_init.sql", import.meta.url), "utf8");

function makeDatabase() {
  const sqlite = new DatabaseSync(":memory:");
  sqlite.exec(migration);
  return {
    prepare(sql) {
      const statement = sqlite.prepare(sql);
      let params = [];
      const binding = {
        bind(...values) { params = values; return binding; },
        first() { return statement.get(...params) || null; },
        all() { return { results: statement.all(...params) }; },
        run() {
          const result = statement.run(...params);
          return { meta: { changes: Number(result.changes) } };
        },
      };
      return binding;
    },
  };
}

function makeApi(db) {
  return (path, { method = "GET", body, token } = {}) => worker.fetch(
    new Request(`https://api.example${path}`, {
      method,
      headers: {
        ...(body === undefined ? {} : { "content-type": "application/json" }),
        ...(token ? { authorization: `Bearer ${token}` } : {}),
      },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    }),
    { DB: db, ADMIN_TOKEN, APP_ORIGIN: "*" },
  );
}

test("community messages, reports, bans, and error queue use D1 storage", async () => {
  const api = makeApi(makeDatabase());
  const userId = "guest-identity-123";
  const post = (message) => api("/api/v1/chat/messages", {
    method: "POST",
    body: { channel: "general", userId, username: "Neon Fox", message },
  });

  const created = await post("Hello community");
  assert.equal(created.status, 201);
  const saved = (await created.json()).message;
  assert.equal(saved.body, "Hello community");

  const feed = await api("/api/v1/chat/messages?channel=general");
  assert.deepEqual((await feed.json()).messages.map((message) => message.id), [saved.id]);

  const report = { messageId: saved.id, reporterId: "reporter-identity-1", reason: "Spam message" };
  assert.equal((await api("/api/v1/chat/reports", { method: "POST", body: report })).status, 201);
  assert.equal((await api("/api/v1/chat/reports", { method: "POST", body: report })).status, 409);

  const admin = (path, options = {}) => api(path, { ...options, token: ADMIN_TOKEN });
  assert.equal((await admin("/api/v1/admin/reports")).status, 200);
  assert.equal((await admin(`/api/v1/admin/users/${userId}/ban`, {
    method: "PUT",
    body: { banned: true, reason: "Repeated spam" },
  })).status, 200);
  assert.equal((await post("This should be blocked")).status, 403);
  assert.equal((await admin(`/api/v1/admin/users/${userId}/ban`, {
    method: "PUT",
    body: { banned: false },
  })).status, 200);
  assert.equal((await post("Ban removed")).status, 201);

  assert.equal((await api("/api/v1/errors", {
    method: "POST",
    body: { category: "javascript", message: "Sample error", appVersion: "test" },
  })).status, 201);
  const errors = await admin("/api/v1/admin/errors");
  assert.equal((await errors.json()).errors[0].message, "Sample error");
});
