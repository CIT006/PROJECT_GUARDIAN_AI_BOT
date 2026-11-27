"""
Unit tests for Security Sanitizer module.
Validates multi-layered scrubbing of tokens, passwords, private keys, sensitive URLs, and nested dict structures.
"""
import unittest
from src.security.sanitizer import (
    sanitize_text,
    sanitize_dict_or_list,
    truncate_text,
    REDACTED_STR,
)


class TestSecuritySanitizer(unittest.TestCase):
    def test_sanitize_github_classic_token(self):
        text = "My token is ghp_1234567890abcdefghijklmnopqrstuvwxyzAB in config"
        sanitized = sanitize_text(text)
        self.assertNotIn("ghp_1234567890abcdefghijklmnopqrstuvwxyzAB", sanitized)
        self.assertIn("[REDACTED_GITHUB_TOKEN]", sanitized)

    def test_sanitize_github_fine_grained_pat(self):
        pat = "github_pat_11AEXAMPLE000000000000_1234567890abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ123"
        text = f"Using token {pat} for access"
        sanitized = sanitize_text(text)
        self.assertNotIn(pat, sanitized)
        self.assertIn("[REDACTED_GITHUB_PAT]", sanitized)

    def test_sanitize_bearer_token(self):
        text = "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.dummy_token_payload_value"
        sanitized = sanitize_text(text)
        self.assertNotIn("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.dummy_token_payload_value", sanitized)
        self.assertIn("Bearer [REDACTED_BEARER_TOKEN]", sanitized)

    def test_sanitize_gemini_api_key(self):
        key = "AIzaSyD-1234567890abcdefghijklmnopqrs"
        text = f"GEMINI_API_KEY={key}"
        sanitized = sanitize_text(text)
        self.assertNotIn(key, sanitized)
        self.assertIn("[REDACTED_GEMINI_API_KEY]", sanitized)

    def test_sanitize_groq_api_key(self):
        key = "gsk_1234567890abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOP"
        text = f"GROQ_KEY: {key}"
        sanitized = sanitize_text(text)
        self.assertNotIn(key, sanitized)
        self.assertIn("[REDACTED_GROQ_API_KEY]", sanitized)

    def test_sanitize_pem_private_key(self):
        pem = (
            "-----BEGIN RSA PRIVATE KEY-----\n"
            "MIIEowIBAAKCAQEA0Y1+dummy_private_key_content_here_line1\n"
            "line2dummydatahere987654321==\n"
            "-----END RSA PRIVATE KEY-----"
        )
        text = f"Server certificate private key:\n{pem}\nEnd of cert"
        sanitized = sanitize_text(text)
        self.assertNotIn("MIIEowIBAAKCAQEA0Y1", sanitized)
        self.assertIn("[REDACTED_PRIVATE_KEY]", sanitized)

    def test_sanitize_passwords_and_assignments(self):
        text = 'password="super_secret_password_123", secret = \'db_secret_key_456\''
        sanitized = sanitize_text(text)
        self.assertNotIn("super_secret_password_123", sanitized)
        self.assertNotIn("db_secret_key_456", sanitized)
        self.assertIn("password=[REDACTED_SECRET]", sanitized)
        self.assertIn("secret=[REDACTED_SECRET]", sanitized)

    def test_sanitize_sensitive_url_parameters(self):
        url = "https://example.com/api?token=super_secret_token_123&other=safe&password=my_secret_pass"
        sanitized = sanitize_text(url)
        self.assertNotIn("super_secret_token_123", sanitized)
        self.assertNotIn("my_secret_pass", sanitized)
        self.assertIn("?token=[REDACTED_PARAM]", sanitized)
        self.assertIn("&password=[REDACTED_PARAM]", sanitized)
        self.assertIn("&other=safe", sanitized)

    def test_sanitize_nested_dict_keys(self):
        payload = {
            "repository": "test/repo",
            "authorization": "Bearer secret_header_value_12345",
            "password": "unhashed_password",
            "nested": {
                "api_key": "raw_api_key_value",
                "safe_field": "This is totally safe",
                "commit_message": "Fixed bug with ghp_1234567890abcdefghijklmnopqrstuvwxyzAB in commit",
            },
            "items": [
                {"token": "item_token_123"},
                {"name": "clean_item"}
            ]
        }
        sanitized = sanitize_dict_or_list(payload)
        self.assertEqual(sanitized["authorization"], REDACTED_STR)
        self.assertEqual(sanitized["password"], REDACTED_STR)
        self.assertEqual(sanitized["nested"]["api_key"], REDACTED_STR)
        self.assertEqual(sanitized["nested"]["safe_field"], "This is totally safe")
        self.assertIn("[REDACTED_GITHUB_TOKEN]", sanitized["nested"]["commit_message"])
        self.assertEqual(sanitized["items"][0]["token"], REDACTED_STR)
        self.assertEqual(sanitized["items"][1]["name"], "clean_item")

    def test_truncate_text(self):
        short_text = "Hello, world!"
        self.assertEqual(truncate_text(short_text, 50), short_text)

        long_text = "A" * 200
        truncated = truncate_text(long_text, 50)
        self.assertTrue(truncated.startswith("A" * 50))
        self.assertIn("TRUNCATED (150 characters omitted)", truncated)


if __name__ == "__main__":
    unittest.main()
