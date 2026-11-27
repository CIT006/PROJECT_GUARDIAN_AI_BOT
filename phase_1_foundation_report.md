# Project Guardian AI — Phase 1: Foundation & Credential Setup Report

**Author / Lead:** Antigravity AI Assistant  
**Date:** 2026-11-27  
**Status:** Completed / Awaiting User Approval & Manual Credential Preparation  
**Target Repository:** `Project Guardian AI` (Local initialized, branch `main`)

---

## 1. Executive Summary

Phase 1 establishes the operational, security, and architectural foundation for **Project Guardian AI**. The goal is to provide a clean, production-grade structure that guarantees zero credential exposure, strict environment variable typing, and zero cost while preparing the project to run autonomously in the cloud.

### Key Milestones Completed in Phase 1:
1. **Local Repository Initialization:** Initialized clean local Git repository on branch `main` at `E:\PROJECT_GUARDIAN_AI`.
2. **Defensive `.gitignore` Architecture:** Created a comprehensive security `.gitignore` covering Python bytecode, virtual environments, editor metadata, OS caches, runtime logs, and strictly excluding `.env`, `.pem`, and all secret configuration files.
3. **Environment Template (`.env.example`):** Created a safe, fully annotated configuration template specifying all variables, defaults, and security boundaries.
4. **Configuration Validator Engine (`src/config.py`):** Implemented a strongly typed, immutable dataclass configuration manager that parses environment variables and validates runtime prerequisites.
5. **Standardized Test Suite:** Validated `src/config.py` with unit tests (`tests/test_config.py`) using Python standard library `unittest` (100% pass rate).
6. **Documentation & Beginner Guides:** Created `README.md` and detailed credential preparation manuals for Telegram BotFather, User ID retrieval, Google AI Studio, and GitHub.

---

## 2. Directory Structure Review

The project structure is designed around clean separation of concerns:

```text
PROJECT_GUARDIAN_AI/
├── .github/
│   └── workflows/                # Cloud automation (Daily Report & CI Alert triggers)
├── docs/                         # Extended documentation and threat models
├── src/                          # Application source code
│   ├── __init__.py
│   ├── config.py                 # Typed configuration manager & validator
│   ├── ai/                       # Pluggable AI interfaces (Gemini, Groq)
│   │   └── __init__.py
│   ├── collectors/               # GitHub API client & log data sanitizer
│   │   └── __init__.py
│   ├── reports/                  # Daily report generator & formatting logic
│   │   └── __init__.py
│   └── telegram/                 # Telegram Bot API router & webhook endpoints
│       └── __init__.py
├── tests/                        # Automated unit tests
│   ├── __init__.py
│   └── test_config.py            # Configuration validation tests
├── .env.example                  # Safe credential template
├── .gitignore                    # Exclusion rules preventing secret commits
├── phase_0_cloud_architecture_audit.md
├── phase_1_foundation_report.md
├── README.md                     # Project overview and setup documentation
└── requirements.txt              # Production and test dependencies
```

---

## 3. Free-Tier Verification & AI Model Selection

### 3.1 AI Provider Free-Tier Audit
- **Primary AI Provider:** **Google Gemini API** (via Google AI Studio).
  - *Current Status:* Completely free for development and low-volume production via Google AI Studio. No credit card is required.
  - *Rate Limits:* 15 Requests Per Minute (RPM), 1,500 Requests Per Day (RPD), 1 Million tokens context window.
  - *Selected Model:* `gemini-2.5-flash` (or `gemini-2.0-flash` / `gemini-1.5-flash`). This model offers superior low-latency responses, robust reasoning over structured JSON telemetry, and fits well within daily token allotments.
- **Fallback AI Provider:** **Groq Cloud API**.
  - *Current Status:* Free tier with generous daily token limits and fast inference.
  - *Selected Model:* `llama-3.3-70b-versatile` or `llama-3.1-8b-instant`.
  - Serves as an immediate zero-downtime failover if Google AI Studio experiences outages or quota throttles.

### 3.2 Cloud Infrastructure Free-Tier Audit
- **GitHub Actions:** 2,000 free minutes per month for private repositories. The daily scheduled job runs in ~30–45 seconds, utilizing less than 40 minutes per month (~2% of quota).
- **Telegram Bot API:** 100% free with unlimited standard messaging.

---

## 4. Secure Credentials Management Plan

| Credential / Secret | Purpose | Where It Is Stored | Risk & Protection |
| :--- | :--- | :--- | :--- |
| `TELEGRAM_BOT_TOKEN` | Authorizes bot communication with Telegram API | Local `.env` (development) / GitHub Repository Secrets (cloud) | **High:** Never logged, never printed, excluded via `.gitignore`. |
| `TELEGRAM_ALLOWED_USER_ID` | Numeric User ID allowed to access the bot | Local `.env` / GitHub Repository Secrets | **Medium:** All requests from any other ID are immediately dropped. |
| `GEMINI_API_KEY` | Authenticates requests to Google AI Studio | Local `.env` / GitHub Repository Secrets | **High:** API calls use HTTPS with token header; never shared in prompts. |
| `GITHUB_TOKEN` | Read-only access to monitored repositories | Local `.env` / GitHub Secret `GH_PAT` (or built-in `GITHUB_TOKEN` in Actions) | **High:** Fine-grained PAT with read-only access restricted to Actions, Contents, Issues. |

### Verification of Safe Isolation:
- `.env` is explicitly declared in `.gitignore`.
- Git status confirms no untracked secrets are staged.
- The application will read credentials exclusively via `os.getenv()`, preventing hardcoding in source code.

---

## 5. What the User Needs to Do Manually

To finalize your environment preparation for Phase 2, please perform the following four manual steps on your own accounts. **Do not paste your actual secret keys into this chat.**

```mermaid
flowchart LR
    A["1. Create Bot\n(@BotFather)"] --> B["2. Get User ID\n(@userinfobot)"]
    B --> C["3. Get Gemini API Key\n(Google AI Studio)"]
    C --> D["4. Prepare Private\nGitHub Repo"]
    D --> E["Fill Local .env\n(Never Commit)"]
```

### Step 1: Create Your Telegram Bot
1. Open Telegram on your phone or computer.
2. Search for `@BotFather` and click **Start**.
3. Send `/newbot`.
4. Enter a display name for your bot (e.g. `Guardian Assistant`).
5. Enter a unique username ending in `bot` (e.g. `my_guardian_personal_bot`).
6. BotFather will provide an HTTP API token (e.g., `1234567890:ABCdef...`). Save this token in your password manager or private notepad.

### Step 2: Get Your Numeric Telegram User ID
1. Search for `@userinfobot` on Telegram and click **Start**.
2. Copy the numeric **Id** (e.g., `987654321`). This prevents any other Telegram user from chatting with your bot.

### Step 3: Get Your Free Google Gemini API Key
1. Go to [Google AI Studio](https://aistudio.google.com/) and sign in with your Google account.
2. Click **Get API Key** on the left menu.
3. Click **Create API Key in new project**.
4. Copy your key.

### Step 4: Create a Private GitHub Repository
1. Log in to [GitHub](https://github.com/).
2. Create a new repository named `project-guardian-ai`.
3. Choose **Private**.
4. Leave all initialization options (README, .gitignore, license) unchecked.

### Step 5: (For Phase 5 Gateway) Setup Free Cloudflare Account
*Note: This is completely free and only needed for the 24/7 interactive webhook in Phase 5.*
1. Go to [Cloudflare Dashboard](https://dash.cloudflare.com/sign-up).
2. Sign up with your email (no credit card required on standard free tier).
3. Cloudflare Workers provides 100,000 free requests per day, which will host our serverless Telegram webhook so your assistant responds even when your computer is off.

### Step 6: Setup Your Local `.env` File
In your local command line or file explorer inside `E:\PROJECT_GUARDIAN_AI`:
1. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Open `.env` with Notepad or VS Code.
3. Fill in your values:
   - `TELEGRAM_BOT_TOKEN="<your_token>"`
   - `TELEGRAM_ALLOWED_USER_ID="<your_numeric_id>"`
   - `GEMINI_API_KEY="<your_gemini_key>"`
4. Save and close `.env`.

---

## 6. Verification Status

- [x] Workspace analyzed and clean structure established.
- [x] Local Git repository initialized on branch `main`.
- [x] Initial commit created (`feat(phase-1): initialize project structure, config manager, and gitignore`).
- [x] `.gitignore` deployed and verified.
- [x] `.env.example` created with annotations.
- [x] `src/config.py` implemented and unit tested (2 tests passed).
- [x] Beginner-friendly setup instructions documented in `README.md`.
- [x] No credentials hardcoded; no secrets exposed.

---

## 7. Recommended Next Phase

Once you have prepared your credentials in your local `.env`, we will proceed to:

👉 **Phase 2: Project Metadata Collector & Sanitizer Engine**
- Build the GitHub API client to pull commits, CI workflow runs, and issue changes.
- Build the sanitization engine to scrub tokens, passwords, and sensitive paths before sending summaries to the AI.
