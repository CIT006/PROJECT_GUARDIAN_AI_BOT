# Project Guardian AI — Phase 4: GitHub Actions Setup & Cloud Configuration Guide

> **Beginner-Friendly Step-by-Step Manual for Cloud Automation**  
> Enables 24/7 autonomous daily reporting at 08:00 AM Bangkok Time and real-time CI alerts with your laptop turned off.

---

## 1. Prerequisites Checklist

Before configuring GitHub Actions, make sure you have prepared your credentials from Phase 1:
- [x] **Telegram Bot Token** (from `@BotFather`)
- [x] **Telegram User ID** (numeric ID from `@userinfobot`)
- [x] **Google Gemini API Key** (from [Google AI Studio](https://aistudio.google.com/))
- [x] **GitHub Account** with access to your repository `project-guardian-ai`

---

## 2. Step-by-Step GitHub Actions Secrets Setup

GitHub Actions Secrets securely store your credentials in the cloud. They are encrypted and never exposed in execution logs.

```mermaid
flowchart LR
    A["GitHub Repository\n(Browser)"] --> B["Settings > Secrets\nand variables"]
    B --> C["Actions Secrets"]
    C --> D["Add 3 Required\nRepository Secrets"]
```

### Step 2.1: Open Repository Settings
1. Open your browser and go to your repository on GitHub:  
   `https://github.com/<your-username>/project-guardian-ai`
2. Click on the **Settings** tab at the top right of your repository.

### Step 2.2: Navigate to Actions Secrets
1. In the left sidebar, scroll down to the **Security** section.
2. Click on **Secrets and variables** > **Actions**.
3. Under the **Repository secrets** section, click the green **New repository secret** button.

### Step 2.3: Add Required Secrets

Create the following secrets one by one:

#### Secret 1: `TELEGRAM_BOT_TOKEN`
- **Name:** `TELEGRAM_BOT_TOKEN`
- **Secret:** *(Paste your HTTP API token from BotFather, e.g. `1234567890:ABCdef...`)*
- Click **Add secret**.

#### Secret 2: `TELEGRAM_ALLOWED_USER_ID`
- **Name:** `TELEGRAM_ALLOWED_USER_ID`
- **Secret:** *(Paste your numeric Telegram ID from userinfobot, e.g. `987654321`)*
- Click **Add secret**.
*(Note: You may also name this `TELEGRAM_CHAT_ID`; the workflow supports both interchangeably).*

#### Secret 3: `GEMINI_API_KEY`
- **Name:** `GEMINI_API_KEY`
- **Secret:** *(Paste your Google Gemini API key from Google AI Studio, e.g. `AIzaSy...`)*
- Click **Add secret**.

#### Secret 4 (Optional): `GH_PAT` (For Private Repositories)
- If Guardian AI monitors other **private** repositories, add your fine-grained Personal Access Token:
  - **Name:** `GH_PAT`
  - **Secret:** *(Paste your GitHub PAT)*
  - Click **Add secret**.
*(If monitoring only public repositories or this repository itself, this is not needed).*

---

## 3. Verify Workflow Permissions

1. In repository **Settings**, go to **Actions** > **General** in the left sidebar.
2. Under **Actions permissions**, select **Allow all actions and reusable workflows**.
3. Scroll down to **Workflow permissions**:
   - Select **Read repository contents and packages permissions** (Guardian AI strictly uses read-only permissions).
4. Click **Save**.

---

## 4. How to Test the Daily Report Manually

You do not need to wait until 08:00 AM to verify that the system works. You can trigger it manually anytime:

1. Click on the **Actions** tab at the top of your repository.
2. In the left sidebar, click on **Daily Project Status Report**.
3. On the right side, click the **Run workflow** dropdown button.
4. Select the `main` branch and click **Run workflow**.
5. Refresh the page after 5 seconds: you will see a yellow in-progress circle, turning green upon completion (~30 seconds).
6. Check your Telegram app on your phone: the daily report should arrive immediately!

---

## 5. Understanding the 08:00 AM Bangkok Schedule

- **Cron Schedule:** `0 1 * * *` (01:00 UTC = 08:00 AM Asia/Bangkok time, UTC+7).
- **GitHub Actions Scheduled Delay (Jitter):**  
  GitHub runs scheduled jobs in a shared global cloud queue. During peak global traffic hours, GitHub Actions may delay scheduled runs by 3 to 15 minutes. This is standard behavior across GitHub and does not affect report accuracy.
- **Laptop Independence:**  
  Because the workflow runs entirely on GitHub's Linux cloud runners, **your laptop can be completely powered off or disconnected from the internet**. The report will arrive on your phone seamlessly.

---

## 6. Troubleshooting Common Issues

| Issue / Symptom | Possible Cause | Solution |
| :--- | :--- | :--- |
| **Workflow fails with "Missing TELEGRAM_BOT_TOKEN"** | Secret name misspelled or empty | Verify secret name is exactly `TELEGRAM_BOT_TOKEN` in Repository Secrets. |
| **Telegram API error: "Bad Request: chat not found"** | Bot not initiated in Telegram | Open your bot in Telegram and click **Start** or send `/start` once so the bot has permission to message you. |
| **Workflow passes but no message in Telegram** | User ID mismatch | Verify `TELEGRAM_ALLOWED_USER_ID` matches the numeric ID from `@userinfobot`. |
| **Gemini API Error: HTTP 429** | Free tier quota reached | The runner will automatically use deterministic heuristic fallback. It recovers automatically next cycle. |
