import test from "node:test";
import assert from "node:assert/strict";
import worker, { cleanText, validId } from "../src/index.js";

test("cleanText trims, removes control characters, and caps user input", () => {
  assert.equal(cleanText("  hi\u0000 there  ", 8), "hi there");
  assert.equal(cleanText("abcdefgh", 4), "abcd");
  assert.equal(cleanText(null, 10), "");
});

test("validId rejects malformed and oversized identifiers", () => {
  assert.equal(validId("abcdefgh-1234"), true);
  assert.equal(validId("short"), false);
  assert.equal(validId("bad id 123"), false);
  assert.equal(validId("x".repeat(81)), false);
});

test("health endpoint is public and includes CORS headers", async () => {
  const response = await worker.fetch(new Request("https://api.example/api/v1/health", {
    headers: { Origin: "https://app.example" },
  }), { APP_ORIGIN: "*" });
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("access-control-allow-origin"), "*");
  assert.deepEqual(await response.json(), { ok: true, service: "wizsper-api", version: 1 });
});

test("chat rejects unknown channels before accessing storage", async () => {
  const response = await worker.fetch(new Request(
    "https://api.example/api/v1/chat/messages?channel=private",
  ), {
    APP_ORIGIN: "*",
    DB: { prepare() { assert.fail("Invalid channel must not query D1."); } },
  });
  assert.equal(response.status, 400);
});

test("admin endpoints reject requests without the admin token", async () => {
  const response = await worker.fetch(new Request("https://api.example/api/v1/admin/overview"), {
    APP_ORIGIN: "*",
    ADMIN_TOKEN: "a".repeat(32),
    DB: { prepare() { assert.fail("Unauthenticated admin request must not query D1."); } },
  });
  assert.equal(response.status, 401);
});
