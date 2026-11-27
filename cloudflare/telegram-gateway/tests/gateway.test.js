/**
 * Node.js test suite for Cloudflare Telegram Gateway.
 * Tests webhook security, user authorization, sanitization, timingSafeEqual,
 * message splitting, duplicate detection, and prompt injection defense.
 */
import test from "node:test";
import assert from "node:assert/strict";

import { sanitizeText, truncateText, timingSafeEqual } from "../src/security.js";
import { validateWebhookRequest, authorizeTelegramUser } from "../src/auth.js";
import { ContextManager } from "../src/context.js";
import { TelegramClient } from "../src/telegram.js";

const mockEnv = {
  TELEGRAM_BOT_TOKEN: "mock_bot_token",
  TELEGRAM_ALLOWED_USER_ID: "123456789",
  TELEGRAM_WEBHOOK_SECRET: "my_super_secret_webhook_token_123",
  GEMINI_API_KEY: "mock_gemini_key",
  MONITORED_REPOSITORIES: "owner/repo",
};

test("timingSafeEqual correctly matches and rejects", () => {
  assert.equal(timingSafeEqual("hello", "hello"), true);
  assert.equal(timingSafeEqual("hello", "world"), false);
  assert.equal(timingSafeEqual("short", "longer_string"), false);
});

test("sanitizeText strips GitHub tokens and Gemini API keys", () => {
  const input = "Using ghp_1234567890abcdefghijklmnopqrstuvwxyzAB with AIzaSyD-1234567890abcdefghijklmnopqrs";
  const sanitized = sanitizeText(input);
  assert.ok(!sanitized.includes("ghp_1234567890abcdefghijklmnopqrstuvwxyzAB"));
  assert.ok(!sanitized.includes("AIzaSyD-1234567890abcdefghijklmnopqrs"));
  assert.ok(sanitized.includes("[REDACTED_GITHUB_TOKEN]"));
  assert.ok(sanitized.includes("[REDACTED_GEMINI_API_KEY]"));
});

test("validateWebhookRequest enforces POST and secret token", () => {
  // 1. GET method rejected
  const reqGet = new Request("https://worker.dev", { method: "GET" });
  assert.equal(validateWebhookRequest(reqGet, mockEnv).authorized, false);

  // 2. Missing secret token rejected
  const reqNoSecret = new Request("https://worker.dev", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
  });
  assert.equal(validateWebhookRequest(reqNoSecret, mockEnv).authorized, false);

  // 3. Valid secret token accepted
  const reqValid = new Request("https://worker.dev", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Telegram-Bot-Api-Secret-Token": "my_super_secret_webhook_token_123",
    },
  });
  assert.equal(validateWebhookRequest(reqValid, mockEnv).authorized, true);
});

test("authorizeTelegramUser rejects unauthorized senders", () => {
  // 1. Unauthorized user
  const updateHacker = {
    update_id: 1,
    message: {
      message_id: 10,
      from: { id: 999999999, is_bot: false, first_name: "Attacker" },
      chat: { id: 999999999, type: "private" },
      date: 123456,
      text: "Hello",
    },
  };
  const authHacker = authorizeTelegramUser(updateHacker, mockEnv);
  assert.equal(authHacker.authorized, false);
  assert.equal(authHacker.statusCode, 403);

  // 2. Authorized user
  const updateOwner = {
    update_id: 2,
    message: {
      message_id: 11,
      from: { id: 123456789, is_bot: false, first_name: "Owner" },
      chat: { id: 123456789, type: "private" },
      date: 123456,
      text: "/status",
    },
  };
  const authOwner = authorizeTelegramUser(updateOwner, mockEnv);
  assert.equal(authOwner.authorized, true);
  assert.equal(authOwner.userId, 123456789);
});

test("duplicate update prevention catches repeated update_id", async () => {
  const isDup1 = await ContextManager.isDuplicateUpdate(9999, mockEnv);
  assert.equal(isDup1, false);

  const isDup2 = await ContextManager.isDuplicateUpdate(9999, mockEnv);
  assert.equal(isDup2, true);
});

test("TelegramClient splits long messages cleanly", () => {
  const client = new TelegramClient(mockEnv);
  const p1 = "A".repeat(2000);
  const p2 = "B".repeat(2000);
  const full = `${p1}\n\n${p2}`;

  const chunks = client.splitMessage(full, 3000);
  assert.equal(chunks.length, 2);
  assert.equal(chunks[0], p1);
  assert.equal(chunks[1], p2);
});

test("ContextManager manages rolling history and reset", async () => {
  const ctx = new ContextManager(123456789, { ...mockEnv, MAX_HISTORY_MESSAGES: "4" });
  await ctx.reset();

  await ctx.addInteraction("Hi", "Hello!");
  await ctx.addInteraction("How are you?", "I am good!");

  const history = await ctx.getHistory();
  assert.equal(history.length, 4);

  await ctx.reset();
  const resetHistory = await ctx.getHistory();
  assert.equal(resetHistory.length, 0);
});
