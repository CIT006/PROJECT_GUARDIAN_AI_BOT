# Project Guardian AI — Phase 5: Cloudflare Telegram Gateway Setup Manual

> **Step-by-Step Deployment Guide for Always-On (24/7) Telegram AI Assistant**  
> Operates independently of your laptop on Cloudflare Workers Free Tier.

---

## 1. Prerequisites

Before deploying the Cloudflare Gateway, ensure you have:
1. **Cloudflare Account:** Free sign-up at [dash.cloudflare.com](https://dash.cloudflare.com/sign-up) (no credit card required).
2. **Node.js & npm:** Verified locally (Node v20+ / v24 installed).
3. **Telegram Bot Token:** From `@BotFather` (Phase 1).
4. **Numeric Telegram User ID:** From `@userinfobot` (Phase 1).
5. **Google Gemini API Key:** From [Google AI Studio](https://aistudio.google.com/) (Phase 1).
6. **A random Webhook Secret Token:** A strong random string for Telegram webhook verification (e.g. `secret_guardian_token_987654321`).

---

## 2. Installing Wrangler & Cloudflare Login

From your Windows command line (PowerShell or Terminal):

```powershell
# 1. Navigate to the gateway directory
cd E:\PROJECT_GUARDIAN_AI\cloudflare\telegram-gateway

# 2. Login to Cloudflare via Wrangler
npx wrangler login
```
*A browser window will open asking you to authorize Wrangler with your Cloudflare account. Click **Allow**.*

---

## 3. (Optional) Creating Cloudflare KV Namespace

For persistent conversation memory (rolling context) across worker restarts:

```powershell
npx wrangler kv namespace create GUARDIAN_KV
```
Wrangler will output a binding snippet like:
```toml
[[kv_namespaces]]
binding = "GUARDIAN_KV"
id = "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
```
Copy and uncomment that snippet into `cloudflare/telegram-gateway/wrangler.toml`.  
*(If omitted, the Worker falls back to an in-memory session cache at zero cost).*

---

## 4. Configuring Secrets on Cloudflare Workers

Store your private credentials safely on Cloudflare. **Never hardcode them into `wrangler.toml`!**

Run these commands in `cloudflare/telegram-gateway`:

```powershell
# 1. Set your Telegram Bot Token
npx wrangler secret put TELEGRAM_BOT_TOKEN
# Paste your bot token when prompted

# 2. Set your numeric Telegram User ID
npx wrangler secret put TELEGRAM_ALLOWED_USER_ID
# Paste your numeric user ID (e.g. 123456789)

# 3. Set your Google Gemini API Key
npx wrangler secret put GEMINI_API_KEY
# Paste your Gemini API key

# 4. Set your Webhook Secret Token (for request validation)
npx wrangler secret put TELEGRAM_WEBHOOK_SECRET
# Paste your chosen random secret token

# 5. (Optional) Set your GitHub Token if monitoring private repositories
npx wrangler secret put GITHUB_TOKEN
```

---

## 5. Deploying the Worker to Cloudflare

Deploy the gateway to Cloudflare's edge network:

```powershell
npx wrangler deploy
```

Upon successful deployment, Wrangler will print your live worker URL:
```text
https://guardian-telegram-gateway.<your-subdomain>.workers.dev
```

---

## 6. Setting the Telegram Webhook

Connect your Telegram bot to your deployed Worker using Telegram's `setWebhook` API:

Replace `<YOUR_BOT_TOKEN>`, `<YOUR_WORKER_URL>`, and `<YOUR_WEBHOOK_SECRET>` with your actual values:

```powershell
curl -X POST "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook" `
  -H "Content-Type: application/json" `
  -d '{"url": "https://guardian-telegram-gateway.<your-subdomain>.workers.dev", "secret_token": "<YOUR_WEBHOOK_SECRET>"}'
```

Telegram will reply with:
```json
{"ok": true, "result": true, "description": "Webhook was set"}
```

### Verifying Webhook Health
Check webhook status at any time:
```powershell
curl "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getWebhookInfo"
```

---

## 7. Testing Your Bot on Mobile

1. Open Telegram on your smartphone.
2. Search for your bot and send `/start`.
   - The bot will greet you and confirm you are authenticated.
3. Test Commands:
   - `/status` — Fetches current repository commits, PRs, and CI health.
   - `/next` — Recommends prioritized next steps based on open issues.
   - `/reset` — Clears rolling chat history.
4. Test Conversational Queries:
   - *"What did I commit recently?"*
   - *"Explain the difference between TCP and UDP"*
   - *"Why did the last build fail?"*

---

## 8. Troubleshooting & Maintenance

| Action | Command / Procedure |
| :--- | :--- |
| **Inspect Live Logs** | `npx wrangler tail` (streams real-time execution logs from Cloudflare edge) |
| **Disable Webhook** | `curl "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/deleteWebhook"` |
| **Rotate Secrets** | Re-run `npx wrangler secret put <NAME>` with the updated value |
| **Remove Deployment** | `npx wrangler delete` |
