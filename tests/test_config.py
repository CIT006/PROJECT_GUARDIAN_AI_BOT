"""Unit tests for configuration validation using standard library unittest."""
import os
import unittest
from src.config import GuardianConfig, DEPRECATED_MODELS


class TestGuardianConfig(unittest.TestCase):
    def setUp(self):
        # Clear critical env vars for a clean test
        for var in (
            "TELEGRAM_BOT_TOKEN",
            "TELEGRAM_ALLOWED_USER_ID",
            "GEMINI_API_KEY",
            "GEMINI_MODEL",
            "GROQ_API_KEY",
            "GROQ_MODEL",
            "GROQ_ENABLED",
            "AI_PROVIDER",
        ):
            if var in os.environ:
                del os.environ[var]

    def test_default_config_empty_env(self):
        config = GuardianConfig.from_env()
        self.assertEqual(config.ai_provider, "gemini")
        self.assertEqual(config.gemini_model, "gemini-3.5-flash-lite")
        self.assertFalse(config.groq_enabled)
        errors = config.validate_for_runtime()
        self.assertGreaterEqual(len(errors), 2)  # Token and User ID missing

    def test_valid_runtime_config(self):
        os.environ["TELEGRAM_BOT_TOKEN"] = "123456:ABC-DEF"
        os.environ["TELEGRAM_ALLOWED_USER_ID"] = "987654321"
        os.environ["GEMINI_API_KEY"] = "AIzaSyFakeKeyForTesting"
        os.environ["AI_PROVIDER"] = "gemini"

        config = GuardianConfig.from_env()
        errors = config.validate_for_runtime()
        self.assertEqual(errors, [])
        self.assertEqual(config.telegram_allowed_user_id, 987654321)
        self.assertEqual(config.gemini_model, "gemini-3.5-flash-lite")

    def test_deprecated_gemini_models_rejected(self):
        os.environ["TELEGRAM_BOT_TOKEN"] = "123456:ABC-DEF"
        os.environ["TELEGRAM_ALLOWED_USER_ID"] = "987654321"
        os.environ["GEMINI_API_KEY"] = "AIzaSyFakeKeyForTesting"
        os.environ["AI_PROVIDER"] = "gemini"

        for dep_model in ("gemini-2.0-flash", "gemini-2.5-flash", "gemini-1.5-flash"):
            os.environ["GEMINI_MODEL"] = dep_model
            config = GuardianConfig.from_env()
            errors = config.validate_for_runtime()
            self.assertTrue(any("deprecated/shut down" in e for e in errors), f"Expected error for {dep_model}")

    def test_groq_disabled_by_default_prevents_accidental_usage(self):
        os.environ["TELEGRAM_BOT_TOKEN"] = "123456:ABC-DEF"
        os.environ["TELEGRAM_ALLOWED_USER_ID"] = "987654321"
        os.environ["AI_PROVIDER"] = "groq"
        os.environ["GROQ_API_KEY"] = "gsk_FakeKey"

        # When groq_enabled is False (default)
        config = GuardianConfig.from_env()
        errors = config.validate_for_runtime()
        self.assertTrue(any("GROQ_ENABLED is False" in e for e in errors))

    def test_groq_deprecated_models_rejected(self):
        os.environ["TELEGRAM_BOT_TOKEN"] = "123456:ABC-DEF"
        os.environ["TELEGRAM_ALLOWED_USER_ID"] = "987654321"
        os.environ["AI_PROVIDER"] = "groq"
        os.environ["GROQ_ENABLED"] = "True"
        os.environ["GROQ_API_KEY"] = "gsk_FakeKey"

        for dep_model in ("llama-3.1-8b-instant", "llama-3.3-70b-versatile"):
            os.environ["GROQ_MODEL"] = dep_model
            config = GuardianConfig.from_env()
            errors = config.validate_for_runtime()
            self.assertTrue(any("shut down" in e for e in errors), f"Expected error for {dep_model}")


if __name__ == "__main__":
    unittest.main()
