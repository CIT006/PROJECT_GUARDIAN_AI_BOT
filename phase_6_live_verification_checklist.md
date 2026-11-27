# Project Guardian AI — Phase 6: Live Verification Checklist

> **Step-by-Step Production Verification & Handover Procedure**  
> Complete these sequential verification steps after deploying Guardian AI to the cloud.

---

## Pre-Flight Status Checklist
- [ ] Private repository `project-guardian-ai` created on your GitHub account.
- [ ] Local repository pushed to GitHub `main` branch.
- [ ] GitHub Actions Secrets configured.
- [ ] Cloudflare Worker deployed.
- [ ] Telegram Webhook registered.

---

## Test Stage 1: GitHub Push & Continuous Integration CI

### Action:
1. Push your local `main` branch to your private GitHub repository:
   ```powershell
   git remote add origin https://github.com/<your-username>/project-guardian-ai.git
   git push -u origin main
   ```
2. In your browser, open your repository on GitHub and click on the **Actions** tab.

### Expected Result:
- The **CI Test Suite** workflow triggers automatically upon push.
- All 52 automated Python unit and integration tests run on Ubuntu Linux runner.
- The workflow finishes in ~35 seconds with a **Green checkmark (Success)**.

### Failure Troubleshooting:
- If the workflow fails to start: Ensure GitHub Actions are enabled in **Settings** > **Actions** > **General**.

---

## Test Stage 2: Daily Scheduled Report (Manual Trigger)

### Action:
1. In your GitHub repository, click on **Actions** > **Daily Project Status Report**.
2. Click **Run workflow** dropdown > Select branch `main` > Click the green **Run workflow** button.
3. Wait ~30–45 seconds for completion.

### Expected Result:
- Workflow completes with status **Success**.
- Your phone receives a formatted Telegram message from your bot containing:
  - Project name and date.
  - Health indicator emoji (e.g. `🟢 HEALTHY`).
  - Executive summary and CI test status.
  - Evidence-backed completed work and prioritized next steps.

### Failure Troubleshooting:
- **Error: "Missing TELEGRAM_BOT_TOKEN"**: Verify secret name spelling in **Settings** > **Secrets and variables** > **Actions**.
- **Error: "Telegram API HTTP 400: chat not found"**: Open your bot in Telegram and click **Start** (or send `/start`) so Telegram allows the bot to message you.

---

## Test Stage 3: Project Event & CI Failure Alert

### Action:
1. Verify that the event monitor workflow (`project_event_monitor.yml`) is active in the Actions tab.
2. (Optional controlled test): Trigger a deliberate CI failure on a separate test branch, or open a test Pull Request.

### Expected Result:
- Routine commits on feature branches produce no alert (filtered as `INFO`).
- PR opened or CI failure triggers an immediate Telegram alert starting with:
  `🚨 [CRITICAL ALERT] CI FAILURE: <repo-name>` or `🔔 [IMPORTANT EVENT] PR #<id> OPENED`.

---

## Test Stage 4: Cloudflare Worker Gateway Deployment

### Action:
1. In PowerShell, navigate to `cloudflare\telegram-gateway`:
   ```powershell
   cd E:\PROJECT_GUARDIAN_AI\cloudflare\telegram-gateway
   npx wrangler login
   npx wrangler secret put TELEGRAM_BOT_TOKEN
   npx wrangler secret put TELEGRAM_ALLOWED_USER_ID
   npx wrangler secret put GEMINI_API_KEY
   npx wrangler secret put TELEGRAM_WEBHOOK_SECRET
   npx wrangler deploy
   ```
2. Note your live worker URL (e.g. `https://guardian-telegram-gateway.<subdomain>.workers.dev`).
3. Set your webhook with Telegram:
   ```powershell
   curl -X POST "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook" `
     -H "Content-Type: application/json" `
     -d '{"url": "https://guardian-telegram-gateway.<subdomain>.workers.dev", "secret_token": "<YOUR_WEBHOOK_SECRET>"}'
   ```

### Expected Result:
- Telegram returns `{"ok": true, "result": true, "description": "Webhook was set"}`.

---

## Test Stage 5: Interactive Mobile Telegram Chatbot

Open your Telegram app on your phone and test the following queries one by one:

| # | Message Sent to Bot | Expected Bot Response | Verified? |
| :-: | :--- | :--- | :-: |
| **1** | `/start` | Welcomes you by name, confirms you are authenticated, lists commands. | [ ] |
| **2** | `/help` | Explains chatbot guide and usage instructions. | [ ] |
| **3** | `/status` | Summarizes latest repository commits, open issues/PRs, and CI health. | [ ] |
| **4** | `/recent` | Provides a bulleted summary of recent achievements from Git commits. | [ ] |
| **5** | `/next` | Recommends prioritized next steps based on open project issues. | [ ] |
| **6** | *"What did I commit recently?"* | Conversational AI answer analyzing your recent commit logs. | [ ] |
| **7** | *"Explain the difference between TCP and UDP"* | Direct general AI technical explanation without GitHub metadata. | [ ] |
| **8** | *"Can you explain that in simpler terms?"* | Demonstrates rolling conversational context, simplifying previous answer. | [ ] |
| **9** | `/reset` | Replies: *"🧹 Conversation context has been reset."* | [ ] |
| **10** | *(From another Telegram account)* `/status` | Bot remains silent; unauthorized user is rejected with HTTP 403. | [ ] |

---

## Test Stage 6: The Laptop-Off Test (Ultimate Autonomy Verification)

### Action:
1. Shut down or turn off your Windows laptop completely.
2. From your mobile phone, open Telegram and send:
   `What is the current project status?`
3. Check your Telegram notifications tomorrow morning at **08:00 AM Bangkok Time**.

### Expected Result:
- The chatbot replies to your mobile message in seconds while your laptop is powered off.
- At 08:00 AM, the daily project status report arrives automatically on your phone.
