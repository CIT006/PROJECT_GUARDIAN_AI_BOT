/**
 * Security and Sanitizer module for Cloudflare Workers.
 * Ported directly from Phase 2 Python sanitizer logic.
 */
export const SECRET_PATTERNS: [RegExp, string][] = [
  [/\bgh[pousr]_[A-Za-z0-9_]{30,255}\b/g, "[REDACTED_GITHUB_TOKEN]"],
  [/\bgithub_pat_[A-Za-z0-9_]{60,255}\b/g, "[REDACTED_GITHUB_PAT]"],
  [/Bearer\s+[A-Za-z0-9_\-\.=:]{16,}/gi, "Bearer [REDACTED_BEARER_TOKEN]"],
  [/-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----[\s\S]*?-----END (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----/g, "[REDACTED_PRIVATE_KEY]"],
  [/\bAIzaSy[A-Za-z0-9_\-]{30,45}\b/g, "[REDACTED_GEMINI_API_KEY]"],
  [/\bgsk_[A-Za-z0-9]{40,}\b/g, "[REDACTED_GROQ_API_KEY]"],
  [/(?i)\b(api[_-]?key|secret|token|password|passwd|auth[_-]?token|access[_-]?token)\s*[:=]\s*['"]?([A-Za-z0-9_\-\.]{8,})['"]?/gi, "$1=[REDACTED_SECRET]"],
  [/(?i)([?&](?:token|key|api_key|secret|password|access_token)=)[^&\s]+/gi, "$1[REDACTED_PARAM]"],
  [/\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3})\b/g, "[REDACTED_PRIVATE_IP]"],
];

export function sanitizeText(text: string): string {
  if (!text || typeof text !== "string") return "";
  let sanitized = text;
  for (const [pattern, replacement] of SECRET_PATTERNS) {
    sanitized = sanitized.replace(pattern, replacement);
  }
  return sanitized;
}

export function truncateText(text: string, maxChars: number = 1000): string {
  if (!text) return "";
  if (text.length <= maxChars) return text;
  return text.slice(0, maxChars) + `\n... [TRUNCATED (${text.length - maxChars} characters omitted)]`;
}

/**
 * Constant-time string comparison preventing timing attacks.
 */
export function timingSafeEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let result = 0;
  for (let i = 0; i < a.length; i++) {
    result |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return result === 0;
}
