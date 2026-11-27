# Project Guardian AI

> **A 100% Free-Tier, Cloud-First AI Project Monitor & Autonomous Telegram Assistant**  
> Operates 24/7 independently of your local laptop.

---

## Overview

**Project Guardian AI** is your personal software development intelligence agent. It monitors your GitHub repositories, tracks commits, test results, pull requests, and issues, generates a structured daily progress report delivered to your Telegram every morning at 08:00 AM Bangkok Time, and provides a conversational AI assistant on your smartphone.

### Key Capabilities:
- 🕒 **Always-On Cloud Operation:** Runs via GitHub Actions & Serverless webhooks. Your computer can be turned off without interrupting daily reports or chat.
- 💬 **Direct Telegram Interface:** Ask general programming questions, inquire about your project status (`/status`), review next recommended tasks (`/next`), or trigger progress summaries (`/report`).
- 🛡️ **Zero-Cost & Secure by Design:** Operates fully within the generous free tiers of GitHub, Google AI Studio (Gemini), and Telegram. Never pushes your private source code to third-party models; analyzes only sanitized metadata.
- 🔒 **Single-User Whitelisting:** Strictly bound to your personal Telegram User ID. Unauthorized users are blocked automatically.

---

## Quick Navigation

- [Architecture & Phase 0 Audit](phase_0_cloud_architecture_audit.md)
- [Phase 1 Foundation Report](phase_1_foundation_report.md)
- [Phase 1.1 Provider & Security Review](phase_1_1_provider_security_review.md)
- [Phase 2 Metadata Collector Report](phase_2_metadata_collector_report.md)
- [Phase 3 AI Synthesis Report](phase_3_ai_synthesis_report.md)
- [Phase 4 Cloud Automation Report](phase_4_cloud_automation_report.md)
- [Phase 4 GitHub Actions Setup Guide](phase_4_github_actions_setup.md)
- [Phase 5 Telegram Gateway Report](phase_5_telegram_gateway_report.md)
- [Phase 5 Cloudflare Telegram Setup Guide](phase_5_cloudflare_telegram_setup.md)
- [Phase 6 Final System Audit Report](phase_6_final_system_audit_report.md)
- [Phase 6 Live Verification Checklist](phase_6_live_verification_checklist.md)
- [Phase 6 System Operations Manual](phase_6_operations_manual.md)
- [Phase 6 Final Handover Summary](phase_6_final_handover.md)
- [Directory Structure](#directory-structure)
- [Step-by-Step Setup Guide](#step-by-step-setup-guide)

---

## Directory Structure

```text
PROJECT_GUARDIAN_AI/
├── .github/
│   └── workflows/             # Cloud automation & scheduled report triggers
├── src/
│   ├── ai/                    # Pluggable AI provider adapters (Gemini)
│   ├── collectors/            # Read-only GitHub API metadata extractor
│   ├── security/              # Security sanitizer & credential scrubber
│   ├── reports/               # Daily progress report generation & formatting
│   └── telegram/              # Telegram command router & message dispatcher
├── tests/                     # Unit & integration tests
├── docs/                      # Architecture, threat models, guides
├── .env.example               # Safe environment configuration template
├── .gitignore                 # Excludes all secrets, caches, and virtual envs
├── phase_0_cloud_architecture_audit.md
├── phase_1_foundation_report.md
├── phase_1_1_provider_security_review.md
├── phase_2_metadata_collector_report.md
└── README.md
```

---

## Step-by-Step Setup Guide for Beginners

Follow these steps to prepare your accounts and credentials. **Never paste these tokens into public chats or commit them to Git.**

### Step 1: Create your Telegram Bot & Get Bot Token
1. Open your Telegram mobile app or desktop client.
2. Search for `@BotFather` (verified badge) and click **Start**.
3. Send the command:
   ```text
   /newbot
   ```
4. Follow the prompt to give your bot a friendly name (e.g., `My Guardian Assistant`).
5. Choose a username ending in `bot` (e.g., `my_guardian_personal_bot`).
6. BotFather will reply with your **HTTP API Token** (format: `1234567890:ABCdefGhIJKlmNoPQRsTUVwxyZ`).
7. Save this token securely in your password manager or personal notes.

### Step 2: Obtain your Numeric Telegram User ID
1. In Telegram, search for `@userinfobot` and click **Start**.
2. The bot will immediately reply with your profile information:
   ```text
   Id: 123456789
   First: YourName
   ...
   ```
3. Copy the numeric **Id**. This ID is used to restrict the bot so only you can access it.

### Step 3: Get your Free Google Gemini API Key
1. Go to [Google AI Studio](https://aistudio.google.com/).
2. Sign in with your Google account.
3. Click on the blue **Get API Key** button on the left sidebar.
4. Click **Create API Key in new project**.
5. Copy the generated API key.
   > **Note:** The Gemini free tier provides up to 15 Requests Per Minute (RPM) and 1,500 Requests Per Day (RPD), completely free with no credit card required.

### Step 4: Create a Private GitHub Repository
1. Log in to [GitHub](https://github.com/).
2. Click the `+` icon at the top right and select **New repository**.
3. Name it `project-guardian-ai`.
4. Choose **Private** (recommended for your assistant configuration).
5. Do **not** initialize with a README, .gitignore, or license (we already created them locally).
6. Click **Create repository**.

### Step 5: (Optional for Phase 1) Generate GitHub Personal Access Token (PAT)
*This is required when monitoring private repositories or running high-frequency checks:*
1. In GitHub, go to **Settings** > **Developer settings** > **Personal access tokens** > **Fine-grained tokens**.
2. Click **Generate new token**.
3. Give it a name like `Guardian-AI-Reader` and select the repositories you want Guardian to monitor.
4. Under **Repository permissions**, grant **Read-only** access to:
   - `Actions`
   - `Contents`
   - `Issues`
5. Click **Generate token** and save it safely.

---

## Local Configuration (For Testing)

1. Make a copy of `.env.example` named `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Open `.env` in your text editor and fill in your copied credentials:
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_ALLOWED_USER_ID`
   - `GEMINI_API_KEY`
   - `GITHUB_TOKEN`
3. Verify that `.env` is ignored by Git:
   ```powershell
   git status
   ```
   *(Ensure `.env` does not appear in untracked files!)*

---

## Security Best Practices

- **Zero Hardcoded Secrets:** Credentials are read from `.env` locally and from **GitHub Secrets** in cloud workflows.
- **Read-Only Access:** The assistant only reads metadata and never executes shell commands or pushes code changes.
- **Data Minimization:** No full source code files are transmitted to external AI endpoints.
