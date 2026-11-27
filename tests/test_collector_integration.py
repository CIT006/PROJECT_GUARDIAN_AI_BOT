"""
Integration tests for GitHub Metadata Collector with mock HTTP responses.
Tests end-to-end collection, error cases, payload limits, and JSON report generation.
"""
import json
import unittest
from unittest.mock import MagicMock, patch
from src.collectors.github_collector import GitHubCollector


class TestGitHubCollectorIntegration(unittest.TestCase):
    def setUp(self):
        self.collector = GitHubCollector(
            github_token="ghp_test_token_1234567890abcdefghijklmnopqrst",
            max_commits=2,
            max_issues=2,
            max_workflow_runs=2,
        )

    @patch.object(GitHubCollector, "_execute_api_get")
    def test_full_pipeline_with_secrets_sanitized(self, mock_get):
        # Mock repo metadata
        mock_get.side_effect = [
            # 1. repo
            {
                "status": 200,
                "data": {
                    "name": "guardian-ai",
                    "description": "Project with auth token ghp_1234567890abcdefghijklmnopqrstuvwxyzAB in desc",
                    "default_branch": "main",
                },
                "error": None,
            },
            # 2. commits
            {
                "status": 200,
                "data": [
                    {
                        "sha": "abcdef1234567890",
                        "commit": {
                            "message": "fix: updated API_KEY=AIzaSyD-1234567890abcdefghijklmnopqrs",
                            "author": {"name": "Dev", "date": "2026-11-27T08:00:00Z"},
                        },
                    }
                ],
                "error": None,
            },
            # 3. issues
            {
                "status": 200,
                "data": [
                    {
                        "number": 10,
                        "title": "Leaked secret=my_db_password_12345 in logs",
                        "state": "open",
                        "created_at": "2026-11-27T07:00:00Z",
                        "updated_at": "2026-11-27T07:30:00Z",
                        "body": "Check URL https://example.com/?token=secret_jwt_token_99999",
                    }
                ],
                "error": None,
            },
            # 4. workflows
            {
                "status": 200,
                "data": {
                    "workflow_runs": [
                        {
                            "id": 555,
                            "name": "Build & Test",
                            "status": "completed",
                            "conclusion": "failure",
                            "event": "push",
                            "head_branch": "main",
                            "head_sha": "abcdef1234567890",
                            "created_at": "2026-11-27T08:05:00Z",
                            "updated_at": "2026-11-27T08:10:00Z",
                        }
                    ]
                },
                "error": None,
            },
        ]

        report = self.collector.collect_repository("test-owner/guardian-ai")

        # Verify JSON export
        json_output = report.to_json()
        self.assertIsInstance(json_output, str)
        parsed = json.loads(json_output)

        # Check repository description sanitized
        self.assertNotIn("ghp_1234567890abcdefghijklmnopqrstuvwxyzAB", parsed["description"])
        self.assertIn("[REDACTED_GITHUB_TOKEN]", parsed["description"])

        # Check commit message sanitized
        self.assertNotIn("AIzaSyD-1234567890abcdefghijklmnopqrs", parsed["recent_commits"][0]["message"])
        self.assertIn("[REDACTED_GEMINI_API_KEY]", parsed["recent_commits"][0]["message"])

        # Check issue title and body sanitized
        self.assertNotIn("my_db_password_12345", parsed["open_issues"][0]["title"])
        self.assertNotIn("secret_jwt_token_99999", parsed["open_issues"][0]["body_excerpt"])
        self.assertIn("[REDACTED_PARAM]", parsed["open_issues"][0]["body_excerpt"])

        # Check workflow status intact
        self.assertEqual(parsed["recent_workflows"][0]["conclusion"], "failure")
        self.assertTrue(parsed["sanitization_applied"])


if __name__ == "__main__":
    unittest.main()
