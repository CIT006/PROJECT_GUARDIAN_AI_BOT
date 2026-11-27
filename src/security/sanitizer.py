"""
Security Sanitizer Module for Project Guardian AI.
Scrubs tokens, passwords, private keys, authorization headers, sensitive URLs,
and environment-like secrets from metadata before any transmission to AI models.
"""
from __future__ import annotations
import re
from typing import Any, Dict, List, Set, Union

# Replacement placeholder
REDACTED_STR = "[REDACTED_SECRET]"

# Multi-layered regex patterns for high-entropy tokens and secrets
SECRET_PATTERNS = [
    # GitHub Classic Token (ghp_, gho_, ghu_, ghs_, ghr_)
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{30,255}\b"), "[REDACTED_GITHUB_TOKEN]"),
    # GitHub Fine-Grained Personal Access Tokens (github_pat_)
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{60,255}\b"), "[REDACTED_GITHUB_PAT]"),
    # Generic Authorization / Bearer tokens
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9_\-\.=:]{16,}\b"), "Bearer [REDACTED_BEARER_TOKEN]"),
    # Standard PEM Private Keys
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----[\s\S]*?-----END (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"), "[REDACTED_PRIVATE_KEY]"),
    # Google AI / Gemini API keys (AIzaSy followed by ~33-40 chars)
    (re.compile(r"\bAIzaSy[A-Za-z0-9_\-]{30,45}\b"), "[REDACTED_GEMINI_API_KEY]"),
    # Groq API keys (gsk_...)
    (re.compile(r"\bgsk_[A-Za-z0-9]{40,}\b"), "[REDACTED_GROQ_API_KEY]"),
    # Generic API Key / Secret assignments in text or logs (e.g. api_key="...", password=...)
    (re.compile(r"(?i)\b(api[_-]?key|secret|token|password|passwd|auth[_-]?token|access[_-]?token)\s*[:=]\s*['\"]?([A-Za-z0-9_\-\.]{8,})['\"]?"), r"\1=[REDACTED_SECRET]"),
    # Sensitive URL Query Parameters (e.g. ?token=..., &key=..., &secret=..., &password=...)
    (re.compile(r"(?i)([?&](?:token|key|api_key|secret|password|access_token)=)[^&\s]+"), r"\1[REDACTED_PARAM]"),
    # IPv4 basic sanitization in logs if marked private/local
    (re.compile(r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3})\b"), "[REDACTED_PRIVATE_IP]"),
]

# Sensitive keys in dictionaries that should be masked completely
SENSITIVE_KEY_NAMES: Set[str] = {
    "authorization",
    "proxy-authorization",
    "token",
    "access_token",
    "github_token",
    "api_key",
    "apikey",
    "secret",
    "password",
    "passwd",
    "private_key",
    "client_secret",
}


def sanitize_text(text: str) -> str:
    """Sanitizes sensitive patterns from a raw string."""
    if not text or not isinstance(text, str):
        return text

    sanitized = text
    for pattern, replacement in SECRET_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)

    return sanitized


def sanitize_dict_or_list(data: Union[Dict[str, Any], List[Any], str, Any]) -> Any:
    """Recursively walks through dictionaries and lists, sanitizing strings and redacting sensitive keys."""
    if isinstance(data, dict):
        cleaned_dict = {}
        for k, v in data.items():
            if str(k).lower() in SENSITIVE_KEY_NAMES:
                cleaned_dict[k] = REDACTED_STR
            else:
                cleaned_dict[k] = sanitize_dict_or_list(v)
        return cleaned_dict
    elif isinstance(data, list):
        return [sanitize_dict_or_list(item) for item in data]
    elif isinstance(data, str):
        return sanitize_text(data)
    else:
        return data


def truncate_text(text: str, max_chars: int = 1000) -> str:
    """Truncates text safely with an informative truncation marker."""
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + f"\n... [TRUNCATED ({len(text) - max_chars} characters omitted)]"
