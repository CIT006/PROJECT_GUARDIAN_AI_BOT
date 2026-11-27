# Project Guardian AI — Phase 0: Cloud-First Architecture & Feasibility Audit Report

**Author / Investigator:** Antigravity AI Assistant  
**Date:** 2026-11-27  
**Status:** Completed / Awaiting Approval  
**Target Repository:** `Project Guardian AI`  

---

## 1. Executive Summary

The objective of **Project Guardian AI** is to build a reliable, autonomous, 100% free (or free-tier-first) cloud-hosted project monitoring and personal AI assistant system accessible via Telegram from a mobile device, operating completely independently of the user's local Windows laptop.

### Key Audit Findings:
1. **Feasibility of 24/7 Cloud Autonomy without Laptop Dependency:** **Fully Feasible.** Using GitHub Cloud as the core hub, scheduled automation via GitHub Actions cron triggers, and serverless Telegram Webhooks (hosted on a free tier platform such as Cloudflare Workers or Render/Railway/Fly.io free tier or serverless endpoints), the system functions continuously even when the laptop is switched off.
2. **Dual-Pillar Architecture Recommendation:**
   - **Pillar A (Scheduled & Event Automation):** **GitHub Actions** handles scheduled daily progress reports (08:00 AM Bangkok / 01:00 AM UTC), CI failure alerts, and scheduled repository scans. This stays well within the GitHub Actions 2,000 free minutes/month quota for private repos.
   - **Pillar B (Real-time Interactive Telegram Bot):** A lightweight serverless webhook handler (recommended: **Cloudflare Workers** with 100,000 free requests/day, or **Vercel / Render / Hugging Face Spaces / Python serverless**) responds to user queries, project inquiries, and AI chat without needing a long-polling server or local machine runtime.
3. **Primary Free AI Providers:** **Google Gemini API** (via Google AI Studio, offering generous free-tier limits such as 15 RPM / 1,500 RPD on models like Gemini 1.5 Flash / Flash-Lite / 2.5 series) and **Groq Cloud API** (free Llama-3.1 / 3.3 models with ultra-fast latency) provide exceptional zero-cost capabilities with standard OpenAI-compatible interfaces.
4. **Local Workspace Readiness:** Workspace `E:\PROJECT_GUARDIAN_AI` is currently pristine and empty. Local development tools include Git 2.51.2 and Python 3.14.3 (`C:\Users\LOQ\AppData\Local\Python\bin\python.exe`). It is fully ready for project initialization in Phase 1.

---

## 2. Recommended Architecture

To achieve zero cost, 24/7 availability, minimal maintenance, and strong security, we recommend a **Decoupled Serverless & Event-Driven Cloud Architecture**.

### Structural Components:
1. **Project Source & Metadata Repository (`GitHub Cloud`):**
   - Private GitHub repositories host monitored projects and the Guardian AI system itself.
   - GitHub REST / GraphQL API exposes commits, pull requests, workflow runs (test results), releases, and issues.
2. **Cloud Automation Engine (`GitHub Actions`):**
   - **Cron Scheduled Workflows:** Runs daily at 01:00 UTC (08:00 AM Asia/Bangkok time) to extract project telemetry, invoke the AI summarizer, and push structured daily summaries to Telegram.
   - **Repository Dispatch / Webhook Workflows:** Dispatched when critical events occur (e.g., CI workflow failures, repository alerts) to immediately notify the user.
   - **State Cache / Artifact Store:** Stores daily report history and commit markers in GitHub Actions cache or an encrypted private storage repository branch (`telemetry/state.json`) without external database requirements.
3. **Interactive Telegram Gateway (Serverless Webhook):**
   - Telegram sends incoming messages via Webhook to an edge worker (**Cloudflare Worker** in TypeScript/Python or a lightweight Python server on **Render / Vercel**).
   - The Gateway validates incoming requests against the user's authorized Telegram User ID (`TELEGRAM_ALLOWED_USER_ID`).
   - Handles commands (`/start`, `/status`, `/report`, `/next`, `/project`, `/ask`) and conversational messages.
   - For real-time project queries (`/status`, `/next`), queries the GitHub API directly using a scoped personal access token, aggregates context, calls the AI provider, and replies within Telegram's timeout limits (< 5 seconds).
4. **Abstracted Multi-Provider AI Adapter:**
   - Unified interface (`AIProviderInterface`) decoupling business logic from underlying LLM vendors.
   - Default primary: **Google Gemini 1.5/2.0 Flash / Flash-Lite** (generous free tier, 1M token context window).
   - Fallback secondary: **Groq API** (`llama-3.3-70b-versatile` or `llama-3.1-8b-instant`) or **Hugging Face Inference API / Mistral AI Free Tier**.

---

## 3. Architecture Diagram

```mermaid
flowchart TD
    subgraph Client["User Interface"]
        TLG["Telegram Mobile App\n(User's Smartphone)"]
    end

    subgraph GitHubCloud["GitHub Cloud Infrastructure"]
        GH_REPO["Monitored GitHub Repos\n(Private & Public)"]
        GH_ACTIONS["GitHub Actions Cron & Triggers\n- Daily 08:00 BKK Report\n- CI Failure Monitor\n- Risk/Alert Scanner"]
        GH_STATE["Telemetry State\n(GitHub Cache / Repository Branch)"]
    end

    subgraph ServerlessGateway["Interactive Gateway (Always-On Free Cloud)"]
        CF_WORKER["Cloudflare Worker / Vercel\n(Telegram Webhook Endpoint)"]
        AUTH_CHECK{"User ID\nAuthorized?"}
        ROUTER{"Intent Router\n(General / Project / Report / Plan)"}
    end

    subgraph AIProviders["Pluggable AI Providers (Free Tier)"]
        GEMINI["Google Gemini API (Primary)\n(Gemini Flash / Flash-Lite)"]
        GROQ["Groq Cloud API (Fallback)\n(Llama 3.3 / Llama 3.1)"]
    end

    %% User Interaction
    TLG <-->|"HTTPS Webhook / Bot API"| CF_WORKER
    CF_WORKER --> AUTH_CHECK
    AUTH_CHECK -- No --> REJECT["Drop / Alert Unauthorized"]
    AUTH_CHECK -- Yes --> ROUTER

    %% Interactive Paths
    ROUTER -->|"General AI Chat"| GEMINI
    ROUTER -->|"/status, /next, /project"| GH_REPO
    GH_REPO -->|"Sanitized Metadata / Commits / Issues"| ROUTER
    ROUTER -->|"Context-Augmented Prompt"| GEMINI
    GEMINI -.->|"Fallback if Rate-Limited"| GROQ
    GEMINI -->|"Response"| CF_WORKER

    %% Automated Scheduled Paths
    GH_ACTIONS -->|"Scheduled 01:00 UTC (08:00 BKK)"| GH_REPO
    GH_ACTIONS -->|"Query Metadata & CI Runs"| GH_STATE
    GH_ACTIONS -->|"Generate Synthesis Prompt"| GEMINI
    GH_ACTIONS -->|"Direct Push Notification"| TLG

    %% CI / Event Alerts
    GH_REPO -->|"On Workflow Failure / Push"| GH_ACTIONS
    GH_ACTIONS -->|"Critical Event Alert"| TLG
```

---

## 4. Free Services and Limitations

| Service / Platform | Role in Project Guardian AI | Free Tier Quotas & Features | Current Limitations & Constraints | Longevity & Risk Mitigation |
| :--- | :--- | :--- | :--- | :--- |
| **GitHub Actions** | Scheduled daily reporting, repo scans, CI alert triggers | 2,000 free minutes/month for private repositories (unlimited for public repos). Standard Linux runners. | Cron schedules can experience jitter during high traffic (5–15 mins delay). Max execution time per job: 6 hours (our jobs take <1 minute). | Extremely stable. Usage for 2–3 runs per day consumes <90 minutes/month (<5% of free quota). |
| **GitHub REST / GraphQL API** | Fetching commits, CI statuses, branches, issues | 5,000 requests/hour per authenticated Personal Access Token (PAT). | Rate limits strictly enforced per token. Rate limit headers returned. | Mature and permanent standard API. |
| **Telegram Bot API** | Bidirectional messaging & mobile UI | 100% Free. Unlimited messages within Telegram rate limit policies (approx. 30 msgs/sec overall, 1 msg/sec per direct chat). | Max message size is 4,096 characters per message. File upload cap: 50 MB for bots. | Established service; zero hosting cost; webhook mode requires no persistent server. |
| **Cloudflare Workers** *(Recommended for Webhook)* | Always-on Telegram Bot Webhook Gateway | 100,000 requests/day, 10ms CPU time/request, 100 edge locations, zero cold starts. | Subrequests limited to 50 per invocation (ample for single API calls to GitHub and LLM). | Industry-leading generous free tier. Code can be ported to Vercel or local Node/Python container if needed. |
| **Google Gemini API** *(Google AI Studio)* | Primary LLM for project analysis and chat | Free tier: 15 Requests Per Minute (RPM), 1,500 Requests Per Day (RPD), 1 Million tokens context window. Zero credit card required. | Data submitted under free tier may be used to train models according to standard public tier terms; therefore, private source code must be sanitized before transmission. | Abstracted behind `AIProviderInterface`. |
| **Groq Cloud API** | Secondary / Fallback LLM | Free tier: 30 RPM, 14,400 RPD (model dependent), sub-second inference speed with Llama 3.3 70B & Llama 3.1 8B. | Strict daily token caps depending on model. Free tier quotas subject to periodic review. | OpenAI-compatible format; seamless failover. |

---

## 5. Telegram Assistant Design

### Supported Commands
- `/start` — Display welcome greeting, authorization verification, and help overview.
- `/help` — Provide command guide, examples of natural conversation, and usage tips.
- `/status` — Live summary of the latest commit, active branches, open issues, and latest CI workflow status for monitored repositories.
- `/report` — Manually trigger or retrieve the most recent Daily Progress Report on demand.
- `/next` — AI-powered recommendation of prioritized next tasks, open bugs to resolve, or next milestones.
- `/project [repo-name]` — Switch context or view detailed statistics of a specific repository.
- `/ask [query]` — Explicit prompt to ask any general or technical question (or send plain text directly).

### Conversational & Intent Routing Mechanism
The assistant does not force the user into strict slash commands; it parses natural language into 4 distinct routes:

```
[User Message Received]
          │
          ▼
[Is Authorized User ID?] ─── No ───> [Ignore or Send 403 Forbidden]
          │
         Yes
          │
          ▼
[Slash Command Detected?]
    ├── /status, /report, /next ───> Handled via Direct Telemetry & AI Synthesis
    └── None / Conversational Message
          │
          ▼
[Intent Classifier (Heuristic + Lightweight Prompt)]
    ├── Route 1: General Knowledge / Brainstorming / Coding Question
    │       └── Direct AI completion (Zero project context attached)
    ├── Route 2: Monitored Project Inquiry ("Did tests pass?", "What did I commit yesterday?")
    │       └── GitHub API fetch -> Extract clean metadata -> Attach to AI prompt
    ├── Route 3: Planning & Advisory ("What should we build next?")
    │       └── Fetch Project Roadmap / Open Issues -> AI Strategic Planning prompt
    └── Route 4: Error Log Analysis ("Help me debug this stack trace...")
            └── AI Technical Analysis prompt with structured debugging template
```

---

## 6. Daily Report Workflow

- **Target Schedule:** Every day at **08:00 AM Asia/Bangkok** (UTC+7).
- **GitHub Actions Cron Expression:** `0 1 * * *` (01:00 UTC = 08:00 AM Bangkok).
- **Execution Mechanism:**
  1. GitHub Actions runner spins up on Ubuntu.
  2. Action authenticates with GitHub API using a read-only GitHub Token.
  3. Action queries activity across the preceding 24 hours:
     - Commits pushed (author, message, diff statistics).
     - Pull requests opened/closed/merged.
     - Issues updated or opened.
     - GitHub Actions CI workflow runs (pass, fail, duration, failed job logs).
  4. Formulates a structured JSON context payload.
  5. Sends the payload to Google Gemini / Groq with a specialized prompt requesting:
     - **Executive Highlights** (What was achieved).
     - **CI & Quality Health** (Test results, build status).
     - **Blockers & Identified Risks** (Failing checks, unresolved bugs).
     - **Recommended Next Steps** (Actionable tasks for today).
  6. Formats report using clean Markdown (with Telegram HTML/MarkdownV2 escape handling).
  7. Dispatches message directly to the user's Telegram Chat ID via `https://api.telegram.org/bot<TOKEN>/sendMessage`.
  8. Saves current timestamp and commit SHA in repository telemetry cache to avoid duplicate processing next cycle.

---

## 7. Event Alert Workflow

- **Triggers:**
  - `workflow_run` completion with `conclusion == 'failure'` on any monitored project branch.
  - New high-priority / blocker issue created.
  - Critical security advisory or failed deployment.
- **Deduplication & Anti-Spam Logic:**
  - A state ledger records `(event_type, target_id, timestamp)`.
  - Consecutive failures on the same commit SHA or branch without new commits are suppressed or summarized as a reminder rather than spamming.
  - Alerts are categorized into 3 configurable severity tiers:
    - **CRITICAL:** Immediate notification with sound (e.g., Main branch CI break, production failure).
    - **WARNING:** Notification with sound (e.g., Pull request test failure, dependency alert).
    - **INFO:** Silent delivery or bundled into the next Daily Report (e.g., Clean commits, routine issue labels).

---

## 8. General-Purpose AI Chat Workflow

- **Workflow:**
  1. User asks general queries (e.g., *"Explain the difference between TCP and UDP"* or *"Brainstorm naming ideas for an app"*).
  2. Webhook gateway detects no project-specific intent.
  3. Gateway prepares an optimized conversational prompt with system role instructions (helpful, concise, formatted for mobile screen readability).
  4. Invokes AI Provider with the query.
  5. Returns response directly to Telegram via Webhook response or Telegram SendMessage API.
- **Privacy Assurance:** Zero project telemetry, repository names, or private credentials are attached to general queries.

---

## 9. Project-Context Chat Workflow

- **Workflow:**
  1. User asks: *"Why did the last build fail?"* or *"What did we accomplish on Guardian AI this week?"*
  2. Router identifies need for project context.
  3. Gateway performs targeted, sanitized GitHub API calls:
     - Fetches only recent commit titles, PR summaries, or the tail lines (50–100 lines) of failed CI step logs.
     - Strips any environment variables, IP addresses, or token-like regex patterns.
  4. Assembles a focused prompt:
     ```
     Context:
     - Repository: Project Guardian AI
     - Latest Workflow Run: Failed (Job: 'pytest', Step: 'Run unit tests')
     - Failure excerpt: [Sanitized 15 lines of error trace]
     
     User Question: "Why did the last build fail?"
     ```
  5. Sends prompt to LLM and returns actionable diagnosis to Telegram.

---

## 10. Security and Privacy Assessment

| Security Area | Risk Assessment | Mitigation Strategy |
| :--- | :--- | :--- |
| **Unauthorized Bot Access** | High (if public bot receives arbitrary commands) | Strict user whitelist: Incoming requests verify `chat.id == TELEGRAM_ALLOWED_USER_ID`. All other users receive an unauthorized rejection. |
| **Credential & Secret Exposure** | High | All tokens (`TELEGRAM_BOT_TOKEN`, `GEMINI_API_KEY`, `GH_PAT`) stored strictly in **GitHub Secrets** and **Cloudflare Worker Secrets**. Zero secrets committed to Git. Local `.env` added to `.gitignore`. |
| **Source Code Privacy / AI Leaks** | Medium | The system will **never** upload raw repository source code or entire directory trees to AI APIs. Only high-level metadata (commit messages, diff statistics, sanitized issue descriptions, truncated test logs) is transmitted. |
| **Remote Code Execution (RCE)** | Critical (if bot executes arbitrary terminal commands) | **Strictly prohibited by design.** The system is read-only. It has no shell execution endpoint, cannot run `eval()`, and cannot modify or push code to repositories automatically. |
| **GitHub Token Privilege** | Medium | Use fine-grained GitHub Personal Access Tokens (PATs) restricted to read-only access for `Actions`, `Commits`, and `Issues` on specified repositories only. |

---

## 11. Potential Costs and Free-Tier Risks

1. **Free-Tier Discontinuation or Quota Adjustments:**
   - *Risk:* AI vendors (Google, Groq) may alter free-tier limits or token quotas over time.
   - *Mitigation:* The AI engine uses a pluggable adapter. If Gemini alters limits, switching to Groq, Hugging Face, or Mistral requires only changing the configuration variable `AI_PROVIDER=groq` without rewriting application logic.
2. **Scheduled Cron Jitter:**
   - *Fact:* GitHub Actions cron triggers run in a shared global queue. A job scheduled for 08:00 AM Bangkok may trigger between 08:03 AM and 08:15 AM during high GitHub traffic periods. This is completely acceptable for a daily progress report and incurs zero cost.
3. **Bandwidth & Compute Runaway:**
   - By using serverless webhooks instead of a 24/7 paid VPS, compute resources are consumed only during active message handling (approx. 50–200 ms per message). 100 daily messages consume less than 0.1% of Cloudflare's daily free quota.

---

## 12. Technical Limitations (Facts vs. Assumptions)

### Verified Facts:
- **Local Changes Cannot Be Monitored Silently:** The Cloud system has access only to data pushed to GitHub Cloud. Code written locally on the laptop that has not been `git push`ed is physically invisible to GitHub Actions and cloud webhooks.
- **GitHub Actions Scheduled Frequency:** GitHub cron cannot be reliably triggered more frequently than every 5 minutes on free runners, and precision is not guaranteed to the exact second.
- **Telegram Single Message Limit:** Maximum message length is 4,096 characters. Long reports must be automatically chunked or truncated to fit Telegram constraints.

### Identified Assumptions (Pending Phase 1 Validation):
- The user has an active Telegram account and can register a bot via `@BotFather`.
- The user can obtain a free API key from Google AI Studio (`aistudio.google.com`) or Groq Cloud (`console.groq.com`).
- Monitored projects will be hosted under the user's GitHub account or accessible via a Personal Access Token.

---

## 13. Proposed Directory Structure

```
PROJECT_GUARDIAN_AI/
├── .github/
│   └── workflows/
│       ├── daily_report.yml       # Scheduled 08:00 BKK report workflow
│       ├── ci_event_alert.yml     # Failure alert trigger
│       └── test_suite.yml         # CI for Guardian AI itself
├── src/
│   ├── __init__.py
│   ├── config.py                  # Environment and settings validator
│   ├── ai/
│   │   ├── __init__.py
│   │   ├── base.py                # Abstract Base AI Provider
│   │   ├── gemini_provider.py     # Google Gemini API integration
│   │   └── groq_provider.py       # Groq API fallback integration
│   ├── collectors/
│   │   ├── __init__.py
│   │   ├── github_collector.py    # Fetches commits, runs, PRs, issues
│   │   └── sanitizer.py           # Strips secrets/sensitive data from logs
│   ├── telegram/
│   │   ├── __init__.py
│   │   ├── bot_gateway.py         # Telegram webhook router & security filter
│   │   ├── formatter.py           # Telegram MarkdownV2 / HTML formatting
│   │   └── commands.py            # Handlers for /status, /report, /next, etc.
│   └── reports/
│       ├── __init__.py
│       └── generator.py           # Assembles and formats daily summary
├── cloudflare_worker/             # Serverless Webhook router (or Python serverless)
│   ├── wrangler.toml
│   └── index.ts
├── tests/
│   ├── test_sanitizer.py
│   ├── test_github_collector.py
│   └── test_ai_provider.py
├── .gitignore
├── requirements.txt
├── README.md
└── phase_0_cloud_architecture_audit.md
```

---

## 14. Phase-by-Phase Implementation Roadmap

- **Phase 0: Cloud-First Architecture & Feasibility Audit** *(Current Phase — Complete)*
  - Feasibility assessment, cloud platform selection, architecture blueprint, security review.
- **Phase 1: Foundation & Credentials Setup**
  - Initialize local Git repo and standard `.gitignore`.
  - Guide creation of Telegram Bot via `@BotFather` and retrieve User ID via `@userinfobot`.
  - Guide acquisition of free AI API keys (Google AI Studio / Groq).
  - Setup local virtual environment (`python -m venv venv`) and basic configuration schemas.
- **Phase 2: Project Metadata Collector & Sanitizer Engine**
  - Implement read-only GitHub API client fetching commits, CI statuses, and issues.
  - Implement data sanitizer to ensure no confidential code or tokens reach LLMs.
- **Phase 3: AI Synthesis & Daily Report Generator**
  - Implement pluggable AI Provider (Gemini / Groq).
  - Build the Daily Report generator module and test report formatting.
- **Phase 4: Cloud Automation via GitHub Actions (The 08:00 BKK Reporter)**
  - Create `.github/workflows/daily_report.yml`.
  - Test scheduled cloud execution with zero laptop dependency.
  - Connect direct alert dispatch for failed GitHub Actions runs.
- **Phase 5: Interactive 24/7 Telegram Gateway**
  - Deploy serverless webhook (Cloudflare Worker or serverless Python) for interactive conversational queries (`/status`, `/next`, `/ask`, general AI chat).
  - Validate security isolation and authorization checks.
- **Phase 6: Verification, End-to-End Testing & Handover**
  - Full end-to-end audit with laptop turned off.
  - User verification of mobile notifications and commands.

---

## 15. Recommended Next Phase

Proceed to **Phase 1: Foundation & Credentials Setup**.

In Phase 1, we will:
1. Initialize the local Git repository and create `.gitignore` and `README.md`.
2. Provide step-by-step instructions to create the Telegram Bot and acquire the AI API key.
3. Configure the local configuration module and verify that Python 3.14 runs cleanly in the workspace.

---

## 16. Beginner-Friendly Setup Instructions for the Next Phase

When approved to move to Phase 1, the user will only need to follow these simple steps:

1. **Obtain Telegram Bot Token:**
   - Open Telegram on your phone or PC and search for `@BotFather`.
   - Send `/newbot`, name your bot (e.g., `MyGuardianAIBot`), and choose a username ending in `bot`.
   - Copy the HTTP API token provided by BotFather.
2. **Find Your Telegram User ID:**
   - Search for `@userinfobot` on Telegram and click Start.
   - It will reply with your numeric `Id` (e.g., `123456789`). This ensures only you can talk to your bot!
3. **Get Free Google Gemini API Key:**
   - Visit [Google AI Studio](https://aistudio.google.com/).
   - Sign in with your Google account and click **Get API Key** -> **Create API Key in new project**.
   - Copy the generated API key.
4. **Prepare GitHub Account:**
   - Ensure you have a GitHub account where you can create a private repository for `Project Guardian AI`.

*No action is required right now. The above steps will be walked through during Phase 1.*
