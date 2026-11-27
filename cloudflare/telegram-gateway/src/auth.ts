import { Env, TelegramMessage, TelegramUpdate } from "./types";
import { timingSafeEqual } from "./security";

export interface AuthResult {
  authorized: boolean;
  statusCode: number;
  reason?: string;
  userId?: number;
}

export function validateWebhookRequest(request: Request, env: Env): AuthResult {
  if (request.method !== "POST") {
    return { authorized: false, statusCode: 405, reason: "Method Not Allowed" };
  }

  const contentType = request.headers.get("content-type") || "";
  if (!contentType.toLowerCase().includes("application/json")) {
    return { authorized: false, statusCode: 415, reason: "Unsupported Media Type: Expected application/json" };
  }

  // Check Telegram secret_token if configured
  if (env.TELEGRAM_WEBHOOK_SECRET) {
    const headerToken = request.headers.get("X-Telegram-Bot-Api-Secret-Token") || "";
    if (!headerToken || !timingSafeEqual(headerToken, env.TELEGRAM_WEBHOOK_SECRET)) {
      return { authorized: false, statusCode: 403, reason: "Invalid X-Telegram-Bot-Api-Secret-Token" };
    }
  }

  return { authorized: true, statusCode: 200 };
}

export function authorizeTelegramUser(update: TelegramUpdate, env: Env): AuthResult {
  const message: TelegramMessage | undefined = update.message;
  if (!message || !message.from) {
    // Non-message update (e.g. status changes, channel posts) - ignore safely
    return { authorized: false, statusCode: 200, reason: "Unsupported update type ignored" };
  }

  const senderId = message.from.id;
  const configuredAllowedId = parseInt((env.TELEGRAM_ALLOWED_USER_ID || "").trim(), 10);

  if (isNaN(configuredAllowedId) || configuredAllowedId <= 0) {
    return { authorized: false, statusCode: 500, reason: "TELEGRAM_ALLOWED_USER_ID not configured" };
  }

  if (senderId !== configuredAllowedId) {
    return { authorized: false, statusCode: 403, reason: `Unauthorized User ID: ${senderId}` };
  }

  return { authorized: true, statusCode: 200, userId: senderId };
}
