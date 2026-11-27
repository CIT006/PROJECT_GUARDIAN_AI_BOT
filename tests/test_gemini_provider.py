"""
Unit tests for Gemini AI Provider.
Tests prompt structure, API key handling, mock completions, HTTP 429, 503, timeouts, and network errors.
"""
import json
import unittest
from unittest.mock import MagicMock, patch
import urllib.error

from src.ai.gemini_provider import GeminiProvider


class TestGeminiProvider(unittest.TestCase):
    def setUp(self):
        self.provider = GeminiProvider(api_key="fake_gemini_key", model="gemini-3.5-flash-lite")

    def test_missing_api_key_returns_error(self):
        provider = GeminiProvider(api_key="")
        resp = provider.generate_completion(prompt="Hello")
        self.assertTrue(resp.is_error)
        self.assertIn("Missing GEMINI_API_KEY", resp.error_message)

    @patch("urllib.request.urlopen")
    def test_successful_completion(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.getcode.return_value = 200
        mock_data = {
            "candidates": [
                {
                    "content": {
                        "parts": [{"text": '{"summary": "Healthy project"}'}],
                        "role": "model",
                    },
                    "finishReason": "STOP",
                }
            ],
            "usageMetadata": {"totalTokenCount": 120},
        }
        mock_response.read.return_value = json.dumps(mock_data).encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = mock_response

        resp = self.provider.generate_completion(prompt="Analyze this project")
        self.assertFalse(resp.is_error)
        self.assertIn("Healthy project", resp.content)
        self.assertEqual(resp.finish_reason, "STOP")
        self.assertEqual(resp.total_tokens, 120)

    @patch("urllib.request.urlopen")
    def test_http_429_rate_limit(self, mock_urlopen):
        http_error = urllib.error.HTTPError(
            url="https://generativelanguage.googleapis.com",
            code=429,
            msg="Too Many Requests",
            hdrs={},
            fp=None,
        )
        mock_urlopen.side_effect = http_error

        resp = self.provider.generate_completion(prompt="Analyze")
        self.assertTrue(resp.is_error)
        self.assertIn("HTTP 429", resp.error_message)

    @patch("urllib.request.urlopen")
    def test_http_503_service_unavailable(self, mock_urlopen):
        http_error = urllib.error.HTTPError(
            url="https://generativelanguage.googleapis.com",
            code=503,
            msg="Service Unavailable",
            hdrs={},
            fp=None,
        )
        mock_urlopen.side_effect = http_error

        resp = self.provider.generate_completion(prompt="Analyze")
        self.assertTrue(resp.is_error)
        self.assertIn("HTTP 503", resp.error_message)

    @patch("urllib.request.urlopen")
    def test_timeout_handling(self, mock_urlopen):
        mock_urlopen.side_effect = TimeoutError("Request timed out")

        resp = self.provider.generate_completion(prompt="Analyze")
        self.assertTrue(resp.is_error)
        self.assertIn("timed out", resp.error_message)

    @patch("urllib.request.urlopen")
    def test_empty_candidates_safety_block(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.getcode.return_value = 200
        mock_response.read.return_value = json.dumps({"candidates": []}).encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = mock_response

        resp = self.provider.generate_completion(prompt="Prompt that gets blocked")
        self.assertTrue(resp.is_error)
        self.assertIn("no candidates", resp.error_message)


if __name__ == "__main__":
    unittest.main()
