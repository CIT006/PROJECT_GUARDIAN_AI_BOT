"""Unit tests for configuration validation using standard library unittest."""
import os
import unittest
from src.config import GuardianConfig


class TestGuardianConfig(unittest.TestCase):
    def test_default_config_empty_env(self):
        # Clear critical env vars for a clean test
        for var in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_ALLOWED_USER_ID", "GEMINI_API_KEY", "GROQ_API_KEY"):
            if var in os.environ:
                del os.environ[var]

        config = GuardianConfig.from_env()
        self.assertEqual(config.ai_provider, "gemini")
        self.assertEqual(config.gemini_model, "gemini-2.5-flash")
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


if __name__ == "__main__":
    unittest.main()
