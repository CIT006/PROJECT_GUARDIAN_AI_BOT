# Project Guardian AI — Phase 2: Metadata Collector & Sanitizer Engine Report

**Author / Lead:** Antigravity AI Assistant  
**Date:** 2026-11-27  
**Status:** Completed / Awaiting User Approval  
**Target Repository:** `Project Guardian AI` (`main` branch)

---

## 1. Executive Summary

Phase 2 implements the core data acquisition and security perimeter for **Project Guardian AI**:
- A dedicated, read-only GitHub API client (`src/collectors/github_collector.py`) that collects high-value development metadata (commits, issues, PR flags, workflow CI runs).
- A defensive, multi-layered security scrubber (`src/security/sanitizer.py`) that eliminates secrets, tokens, private keys, passwords, and sensitive URLs before metadata can reach any downstream AI provider.
- Complete data minimization ensuring that raw repository source files are never downloaded or transmitted.
- An automated test suite with 26 unit and mocked integration tests covering all HTTP error scenarios, token patterns, nested dictionary trees, and payload truncation (100% pass rate).

---

## 2. Architecture Implemented

The collection and sanitization pipeline follows a strict unidirectional data flow:

```mermaid
flowchart TD
    subgraph GitHubAPI["GitHub Cloud REST API (Read-Only)"]
        ENDPOINT_REPO["GET /repos/{owner}/{repo}"]
        ENDPOINT_COMMITS["GET /repos/{owner}/{repo}/commits"]
        ENDPOINT_ISSUES["GET /repos/{owner}/{repo}/issues"]
        ENDPOINT_RUNS["GET /repos/{owner}/{repo}/actions/runs"]
    end

    subgraph CollectorEngine["src/collectors/github_collector.py"]
        COLLECTOR["GitHubCollector\n- HTTP GET Only\n- Enforced Timeout\n- Strict Page Caps"]
        RAW_MODEL["RepositoryMetadataReport (Raw Intermediate)"]
    end

    subgraph SanitizerEngine["src/security/sanitizer.py"]
        REGEX_SCRUBBER["Secret Pattern Redactor\n(ghp_, github_pat_, Bearer, AIzaSy, gsk_, PEM, Passwords)"]
        DICT_WALKER["Recursive Key Redactor\n(authorization, token, password, api_key)"]
        TRUNCATOR["Data Minimizer & Text Truncator"]
    end

    subgraph CleanOutput["Sanitized Output (Phase 3 Ready)"]
        SANITIZED_REPORT["Sanitized RepositoryMetadataReport\n(to_json / to_dict)\nsanitization_applied: true"]
    end

    ENDPOINT_REPO --> COLLECTOR
    ENDPOINT_COMMITS --> COLLECTOR
    ENDPOINT_ISSUES --> COLLECTOR
    ENDPOINT_RUNS --> COLLECTOR
    COLLECTOR --> RAW_MODEL
    RAW_MODEL --> DICT_WALKER
    DICT_WALKER --> REGEX_SCRUBBER
    REGEX_SCRUBBER --> TRUNCATOR
    TRUNCATOR --> SANITIZED_REPORT
```

---

## 3. Collector Capabilities

The collector module (`src/collectors/github_collector.py`) implements:
1. **Repository General Metadata:** Default branch, repository description, collection timestamp.
2. **Recent Commits:** Short SHA (7 characters), first line of commit message, commit author name, ISO timestamp.
3. **Open Issues & Pull Requests:** Issue number, sanitized title, issue labels, truncated body excerpt (max 300 characters), PR indicator flag.
4. **GitHub Actions Workflows:** Workflow name, completion status, conclusion (`success`, `failure`), trigger event, branch, and automated failure indicators.
5. **Robust Error & Rate-Limit Handling:**
   - `401 Unauthorized`: Appends clear warning regarding expired or missing GitHub token.
   - `403 Forbidden`: Detects GitHub API rate limit ceiling or token scope restrictions.
   - `404 Not Found`: Flags incorrect repository names or private repos missing read tokens.
   - `429 Too Many Requests`: Flags active rate limit throttling.
   - Network timeouts & connection dropouts handled safely without application crashes.

---

## 4. Sanitization Capabilities

The sanitizer module (`src/security/sanitizer.py`) performs defensive scrubbing:
- **GitHub Classic Tokens:** `ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_` patterns replaced with `[REDACTED_GITHUB_TOKEN]`.
- **GitHub Fine-Grained Personal Access Tokens:** `github_pat_...` replaced with `[REDACTED_GITHUB_PAT]`.
- **Bearer & JWT Tokens:** `Bearer ...` strings replaced with `Bearer [REDACTED_BEARER_TOKEN]`.
- **Google AI / Gemini Keys:** `AIzaSy...` patterns replaced with `[REDACTED_GEMINI_API_KEY]`.
- **Groq API Keys:** `gsk_...` patterns replaced with `[REDACTED_GROQ_API_KEY]`.
- **Private Keys (PEM format):** RSA, EC, OPENSSH, and DSA private key blocks stripped and replaced with `[REDACTED_PRIVATE_KEY]`.
- **Passwords & Inline Assignments:** `password="..."`, `secret="..."`, `api_key="..."` replaced with `[REDACTED_SECRET]`.
- **Sensitive URL Query Parameters:** `?token=...`, `&password=...`, `&key=...` stripped of parameter values.
- **Recursive Dict Key Redaction:** Sensitive key names (`authorization`, `token`, `password`, `api_key`, `secret`, `client_secret`) are automatically redacted regardless of nesting depth.

---

## 5. Security Limitations (Honest Disclosure)

1. **Heuristic & Pattern-Based Boundary:** Regex-based sanitization reliably catches known token formats, PEM blocks, and common assignment conventions. However, it cannot mathematically guarantee the detection of arbitrary, high-entropy secrets concealed within unstructured natural text without context.
2. **Defense-in-Depth Principle:** Sanitization is the second layer of defense. The first layer is **Data Minimization**—by never reading or downloading repository source code files, source code secrets are never placed into the pipeline in the first place.
3. **Prompt Injection Boundary:** Metadata collected from issue titles, commit messages, or PR bodies is treated strictly as **untrusted data**. In Phase 3, prompts will use strict XML delimiters (`<project_context>...</project_context>`) to instruct the LLM never to treat repository text as system instructions.

---

## 6. Data Minimization Design

To respect AI token budgets and eliminate privacy hazards:
- **No File Tree Downloads:** Source code trees, raw blobs, and binary files are never fetched.
- **Configurable Caps:**
  - `max_commits`: Default 10 (configurable 1–50).
  - `max_issues`: Default 10 (configurable 1–50).
  - `max_workflow_runs`: Default 5 (configurable 1–20).
  - `max_log_excerpt_chars`: Default 1,500 characters.
- **String Truncation:** Long issue bodies and descriptions are trimmed with explicit markers (e.g., `... [TRUNCATED (150 characters omitted)]`).

---

## 7. Configuration Requirements

The collector uses existing configuration values:
- `GITHUB_TOKEN`: Read-only Fine-Grained Personal Access Token (PAT) with `Actions: Read`, `Contents: Read`, and `Issues: Read`.
  - *Public Repositories:* Functions cleanly without any token (subject to GitHub's unauthenticated 60 req/hour limit).
  - *Private Repositories:* Requires the PAT to access metadata.
- `MONITORED_REPOSITORIES`: Comma-separated list of target repositories (e.g. `owner/project-guardian-ai`).

---

## 8. Test Suite & Verification Results

All tests were executed against Python 3.14:
```powershell
& "C:\Users\LOQ\AppData\Local\Python\bin\python.exe" -m unittest discover -s tests
```

### Test Suite Summary:
- **`tests/test_config.py` (5 tests):** Validates environment variables, model defaults (`gemini-3.5-flash-lite`), deprecation blocks, and Groq disabled safeguards.
- **`tests/test_sanitizer.py` (10 tests):**
  - Classic GitHub token redaction (`ghp_...`).
  - Fine-grained GitHub PAT redaction (`github_pat_...`).
  - Bearer token redaction.
  - Gemini API key redaction (`AIzaSy...`).
  - Groq API key redaction (`gsk_...`).
  - PEM private key block stripping.
  - Inline password and secret assignment scrubbing.
  - Sensitive URL parameter scrubbing.
  - Deep nested dictionary/list traversal redaction.
  - Safe text truncation.
- **`tests/test_github_collector.py` (10 tests):**
  - Authenticated vs. unauthenticated headers.
  - Invalid repository format detection.
  - Full mocked metadata collection pipeline.
  - HTTP 404 (Not Found).
  - HTTP 401 (Unauthorized token).
  - HTTP 403 (Forbidden / Rate limit).
  - HTTP 429 (Too many requests).
  - Network timeout and connection failure handling.
  - Automated workflow failure indicator formatting.
- **`tests/test_collector_integration.py` (1 test):**
  - End-to-end integration test validating JSON serialization and multi-layer secret sanitization across an entire repository report.

**Total Test Results: 26 tests executed, 26 passed, 0 failures, 0 errors (100% pass rate).**

---

## 9. Remaining Tasks Before System Launch

- **Phase 3:** AI Synthesis & Daily Report Generator (Gemini 3.5 Flash-Lite client, prompt engineering, structured report assembler).
- **Phase 4:** Cloud Automation via GitHub Actions (Scheduled 08:00 AM Bangkok cron workflow, CI failure alert trigger).
- **Phase 5:** 24/7 Interactive Telegram Gateway (Serverless webhook router for mobile commands).
- **Phase 6:** End-to-End Verification & Mobile Handover.

---

## 10. Phase 3 Readiness Assessment

The project collector and security perimeter are fully built, tested, and documented.
- **Codebase Health:** Clean, modular, and typed.
- **Security:** Zero credentials exposed, zero source code transmitted, automated secret redaction active.
- **Test Status:** 100% passing tests.

**Assessment:** The system is completely ready to proceed to **Phase 3: AI Synthesis & Daily Report Generator** upon user confirmation.
