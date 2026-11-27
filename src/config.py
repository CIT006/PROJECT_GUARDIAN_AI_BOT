"""
Project Guardian AI - Configuration Validator & Manager
Loads configuration safely from environment variables or .env file with strict typing.
"""
from __future__ import annotations
import os
from dataclasses import dataclass, field
from typing import List

# Known deprecated / shut-down models that must not be used as active targets
DEPRECATED_MODELS = {
    "gemini-2.0-flash": "Gemini 2.0 Flash is shut down. Use gemini-3.5-flash-lite.",
    "gemini-2.5-flash": "Gemini 2.5 Flash is deprecated (auto-routes to gemini-3.5-flash-lite). Use gemini-3.5-flash-lite.",
    "gemini-1.5-flash": "Gemini 1.5 Flash is superseded. Use gemini-3.5-flash-lite.",
    "llama-3.1-8b-instant": "Llama 3.1 8B Instant on Groq was shut down. Groq is currently disabled by default.",
    "llama-3.3-70b-versatile": "Llama 3.3 70B Versatile on Groq was shut down. Groq is currently disabled by default.",
}


@dataclass(frozen=True)
class GuardianConfig:
    telegram_bot_token: str
    telegram_allowed_user_id: int
    telegram_default_silent: bool = False
    
    ai_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    
    # Groq fallback: kept disabled by default unless explicitly enabled & confirmed by user
    groq_enabled: bool = False
    groq_api_key: str = ""
    groq_model: str = "disabled"
    
    ai_max_output_tokens: int = 1024
    ai_temperature: float = 0.3
    
    github_token: str = ""
    monitored_repositories: List[str] = field(default_factory=list)
    
    timezone: str = "Asia/Bangkok"
    daily_report_target_hour: int = 8
    alert_severity_threshold: str = "WARNING"
    max_failed_log_lines: int = 80

    @classmethod
    def from_env(cls) -> GuardianConfig:
        """Loads configuration from environment variables."""
        token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        allowed_user_raw = os.getenv("TELEGRAM_ALLOWED_USER_ID", "").strip()
        allowed_user_id = int(allowed_user_raw) if allowed_user_raw.isdigit() else 0

        monitored_repos_raw = os.getenv("MONITORED_REPOSITORIES", "").strip()
        monitored_repos = [r.strip() for r in monitored_repos_raw.split(",") if r.strip()]

        return cls(
            telegram_bot_token=token,
            telegram_allowed_user_id=allowed_user_id,
            telegram_default_silent=os.getenv("TELEGRAM_DEFAULT_SILENT", "False").lower() in ("true", "1", "yes"),
            ai_provider=os.getenv("AI_PROVIDER", "gemini").lower().strip(),
            gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip(),
            groq_enabled=os.getenv("GROQ_ENABLED", "False").lower() in ("true", "1", "yes"),
            groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
            groq_model=os.getenv("GROQ_MODEL", "disabled").strip(),
            ai_max_output_tokens=int(os.getenv("AI_MAX_OUTPUT_TOKENS", "1024")),
            ai_temperature=float(os.getenv("AI_TEMPERATURE", "0.3")),
            github_token=os.getenv("GITHUB_TOKEN", "").strip(),
            monitored_repositories=monitored_repos,
            timezone=os.getenv("TIMEZONE", "Asia/Bangkok").strip(),
            daily_report_target_hour=int(os.getenv("DAILY_REPORT_TARGET_HOUR", "8")),
            alert_severity_threshold=os.getenv("ALERT_SEVERITY_THRESHOLD", "WARNING").strip().upper(),
            max_failed_log_lines=int(os.getenv("MAX_FAILED_LOG_LINES", "80")),
        )

    def validate_for_runtime(self) -> List[str]:
        """
        Validates minimum credentials and model suitability required for operation.
        Returns a list of human-readable error messages if invalid.
        """
        errors = []
        if not self.telegram_bot_token:
            errors.append("TELEGRAM_BOT_TOKEN is missing or empty.")
        if self.telegram_allowed_user_id <= 0:
            errors.append("TELEGRAM_ALLOWED_USER_ID must be a valid positive integer.")
            
        if self.ai_provider == "gemini":
            if not self.gemini_api_key:
                errors.append("GEMINI_API_KEY is required when AI_PROVIDER is 'gemini'.")
            if not self.gemini_model:
                errors.append("GEMINI_MODEL must not be empty.")
            elif self.gemini_model in DEPRECATED_MODELS:
                errors.append(f"GEMINI_MODEL '{self.gemini_model}' is deprecated/shut down: {DEPRECATED_MODELS[self.gemini_model]}")
        elif self.ai_provider == "groq":
            if not self.groq_enabled:
                errors.append("AI_PROVIDER is set to 'groq', but GROQ_ENABLED is False. Groq fallback is disabled by default.")
            if not self.groq_api_key:
                errors.append("GROQ_API_KEY is required when AI_PROVIDER is 'groq'.")
            if self.groq_model in DEPRECATED_MODELS:
                errors.append(f"GROQ_MODEL '{self.groq_model}' is shut down: {DEPRECATED_MODELS[self.groq_model]}")
            if self.groq_model == "disabled":
                errors.append("GROQ_MODEL is 'disabled'. A confirmed free model must be specified before enabling Groq.")
        else:
            errors.append(f"Unsupported AI_PROVIDER '{self.ai_provider}'. Supported: 'gemini', 'groq'.")

        return errors
