# Project Guardian AI — Phase 6: System Operations Manual

> **User Manual & Operational Reference Guide for Daily Use**  
> Covers bot interaction, command syntax, monitoring, secret rotation, and troubleshooting.

---

## 1. Daily User Guide (How to Use Your Telegram Assistant)

Project Guardian AI acts as your dedicated personal software development intelligence agent accessible directly through Telegram.

### 1.1 Supported Commands
- `/start` — Verifies authentication, displays the welcome dashboard, and lists quick commands.
- `/help` — Quick cheat-sheet of bot capabilities and prompt examples.
- `/status` — Queries the latest commits, active branches, open pull requests, and CI test status for your monitored repository.
- `/recent` — Summarizes what was built or changed in the most recent commits.
- `/next` — Uses Google Gemini to analyze open issues, bug reports, and roadmap tasks, generating prioritized recommendations.
- `/reset` — Clears active conversational memory (rolling context) to start a fresh discussion.

### 1.2 Natural Language Conversational Modes
You are not restricted to slash commands. You can chat with Guardian AI naturally:
- **General Programming & Brainstorming:**
  - *"Explain how to implement WebSockets in FastAPI."*
  - *"What are good names for a developer analytics tool?"*
  - *(Gemini answers directly without invoking GitHub API).*
- **Project-Specific Questions:**
  - *"Why did the last build fail?"*
  - *"What changed since yesterday?"*
  - *"Do we have any unresolved blocker issues?"*
  - *(Guardian automatically detects project keywords, retrieves sanitized GitHub metadata, and replies with evidence).*
- **Conversational Follow-ups:**
  - *"Can you elaborate on recommendation #2?"*
  - *(Guardian uses rolling context to recall previous replies).*

---

## 2. How Cloud Workflows Operate

### 2.1 Daily Progress Report (08:00 AM Bangkok Time)
- **Schedule:** GitHub Actions cron trigger `0 1 * * *` (01:00 UTC = 08:00 AM Asia/Bangkok time, UTC+7).
- **Execution:** Runs in the cloud on GitHub's Linux runners. Consumes ~30 seconds of compute.
- **Delivery:** Sends formatted Markdown directly to your Telegram chat.
- **Jitter Notice:** Due to shared GitHub Actions queues, scheduled runs may trigger between 08:03 AM and 08:15 AM Bangkok time. This is normal.

### 2.2 Real-Time Event Alerts
- **Triggers:** Main branch CI workflow failures, force-pushes, or Pull Requests opened/merged.
- **Deduplication:** Routine commits on secondary branches are filtered out as `INFO` to prevent notification fatigue.
- **Alert Priority:**
  - `🚨 [CRITICAL ALERT]`: Immediate alert with audible sound (Main branch CI breaks).
  - `🔔 [IMPORTANT EVENT]`: Pull request opened or merged.

---

## 3. Routine Maintenance & Operations

### 3.1 Inspecting Live Cloudflare Gateway Logs
To observe incoming requests, response times, or debug errors in real-time:
```powershell
cd E:\PROJECT_GUARDIAN_AI\cloudflare\telegram-gateway
npx wrangler tail
```
*(Press `Ctrl + C` to stop log streaming).*

### 3.2 Rotating Credentials & API Keys
If you ever regenerate your tokens:
1. **GitHub Secrets:**
   - Go to GitHub repo > **Settings** > **Secrets and variables** > **Actions**.
   - Click the pencil edit icon next to `TELEGRAM_BOT_TOKEN`, `GEMINI_API_KEY`, or `GH_PAT`, paste the new value, and save.
2. **Cloudflare Worker Secrets:**
   - Run `npx wrangler secret put <SECRET_NAME>` in `cloudflare/telegram-gateway` and paste the new value.

### 3.3 Disabling the Telegram Webhook (Pause Bot)
If you wish to pause the interactive chatbot temporarily:
```powershell
curl "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/deleteWebhook"
```
To reactivate, re-run `setWebhook` as documented in [phase_5_cloudflare_telegram_setup.md](phase_5_cloudflare_telegram_setup.md).

### 3.4 Recovering from Gemini Rate Limits (HTTP 429 / 503)
- If Google AI Studio reaches its free tier limit (15 requests/minute), Gemini returns HTTP 429.
- **Daily Report:** The runner automatically activates the **heuristic fallback engine**, deriving status directly from Git commits and workflow runs without failing.
- **Telegram Bot:** The bot replies with an informative notice: *"⚠️ Google Gemini Free Tier rate limit reached. Please wait a moment and try again."*

---

## 4. Cost Protection Guarantee

- **Cloudflare Workers:** Free tier allows 100,000 requests per day. Personal usage consumes <50 requests per day (<0.05%).
- **GitHub Actions:** Free tier allows 2,000 runner minutes per month. Daily reporting consumes <35 minutes per month (<2%).
- **Google AI Studio:** Free tier allows 1,500 requests per day on `gemini-3.5-flash-lite`.
- **Groq Fallback:** Completely disabled by default to prevent billing risk.
- **No credit card or paid subscription is required to operate this system.**
