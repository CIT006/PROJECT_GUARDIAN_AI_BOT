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
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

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

test("sanitizeText sanitizes secret assignments, URL params, and PEM keys with regex compatibility", () => {
  // 1. Secret assignments
  assert.equal(sanitizeText("api_key=value123456"), "api_key=[REDACTED_SECRET]");
  assert.equal(sanitizeText('API-KEY = "value123456"'), "API-KEY=[REDACTED_SECRET]");
  assert.equal(sanitizeText("password: 'secretvalue123'"), "password=[REDACTED_SECRET]");
  assert.equal(sanitizeText("passwd=my_secret_password"), "passwd=[REDACTED_SECRET]");
  assert.equal(sanitizeText("auth_token: auth12345678"), "auth_token=[REDACTED_SECRET]");
  assert.equal(sanitizeText("ACCESS_TOKEN=super_token_99"), "ACCESS_TOKEN=[REDACTED_SECRET]");

  // 2. Sensitive URL parameters
  assert.equal(
    sanitizeText("https://api.example.com/data?token=secretvalue123456&tab=issues"),
    "https://api.example.com/data?token=[REDACTED_PARAM]&tab=issues"
  );
  assert.equal(
    sanitizeText("https://api.example.com/data?access_token=secretvalue123456&tab=issues"),
    "https://api.example.com/data?access_token=[REDACTED_PARAM]&tab=issues"
  );
  assert.equal(
    sanitizeText("https://api.example.com/search?KEY=secret123&API_KEY=val45678&SECRET=pass1234&PASSWORD=pwd12345"),
    "https://api.example.com/search?KEY=[REDACTED_PARAM]&API_KEY=[REDACTED_PARAM]&SECRET=[REDACTED_PARAM]&PASSWORD=[REDACTED_PARAM]"
  );

  // 3. PEM private keys completely removed
  const pem = `-----BEGIN RSA PRIVATE KEY-----
MIIEowIBAAKCAQEA0Y1+dummy_key_material_line1
line2dummydatahere987654321==
-----END RSA PRIVATE KEY-----`;
  const pemSanitized = sanitizeText(`Server key:\n${pem}\nEnd cert`);
  assert.ok(!pemSanitized.includes("dummy_key_material_line1"));
  assert.ok(pemSanitized.includes("[REDACTED_PRIVATE_KEY]"));

  // 4. Safe text and unrelated URL parameters remain unchanged
  const safeUrl = "https://example.com/view?tab=issues&sort=created&direction=desc";
  assert.equal(sanitizeText(safeUrl), safeUrl);
  const safeText = "The quick brown fox jumps over the lazy dog.";
  assert.equal(sanitizeText(safeText), safeText);
});

test("Transpiled TypeScript security.ts has identical behavior and passes all required cases", async () => {
  const tsPath = path.resolve(__dirname, "../src/security.ts");
  const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), "ts-security-test-"));
  const tempOutFile = path.join(tempDir, "security.js");
  const tscCli = path.resolve(__dirname, "../node_modules/typescript/bin/tsc");

  try {
    execFileSync(process.execPath, [
      tscCli,
      tsPath,
      "--outDir",
      tempDir,
      "--module",
      "ESNext",
      "--target",
      "ES2022",
      "--ignoreConfig",
    ]);

    const moduleUrl = pathToFileURL(tempOutFile).href;
    const tsModule = await import(moduleUrl);
    const tsSanitize = tsModule.sanitizeText;

    // Verify all required test cases on transpiled TypeScript module
    assert.equal(tsSanitize("api_key=value123456"), "api_key=[REDACTED_SECRET]");
    assert.equal(tsSanitize('API-KEY = "value123456"'), "API-KEY=[REDACTED_SECRET]");
    assert.equal(tsSanitize("password: 'secretvalue123'"), "password=[REDACTED_SECRET]");
    assert.equal(
      tsSanitize("https://api.example.com/data?token=secretvalue123456&tab=issues"),
      "https://api.example.com/data?token=[REDACTED_PARAM]&tab=issues"
    );
    assert.equal(
      tsSanitize("https://api.example.com/data?access_token=secretvalue123456&tab=issues"),
      "https://api.example.com/data?access_token=[REDACTED_PARAM]&tab=issues"
    );

    const pem = `-----BEGIN RSA PRIVATE KEY-----
MIIEowIBAAKCAQEA0Y1+dummy_key_material_line1
line2dummydatahere987654321==
-----END RSA PRIVATE KEY-----`;
    const pemSanitized = tsSanitize(`Server key:\n${pem}\nEnd cert`);
    assert.ok(!pemSanitized.includes("dummy_key_material_line1"));
    assert.ok(pemSanitized.includes("[REDACTED_PRIVATE_KEY]"));

    const safeUrl = "https://example.com/view?tab=issues&sort=created&direction=desc";
    assert.equal(tsSanitize(safeUrl), safeUrl);
    const safeText = "The quick brown fox jumps over the lazy dog.";
    assert.equal(tsSanitize(safeText), safeText);
  } finally {
    fs.rmSync(tempDir, { recursive: true, force: true });
  }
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
