"""
Unit tests for GitHub Metadata Collector module.
Validates read-only operations, data minimization, error handling, rate limits, and mocked API responses.
"""
import json
import unittest
from unittest.mock import MagicMock, patch
from src.collectors.github_collector import (
    GitHubCollector,
    RepositoryMetadataReport,
)


class TestGitHubCollector(unittest.TestCase):
    def setUp(self):
        self.collector = GitHubCollector(
            github_token="fake_token_for_mocking",
            max_commits=5,
            max_issues=5,
            max_workflow_runs=3,
        )

    def test_collector_headers(self):
        headers = self.collector._get_headers()
        self.assertIn("Authorization", headers)
        self.assertEqual(headers["Authorization"], "token fake_token_for_mocking")
        self.assertEqual(headers["User-Agent"], "ProjectGuardianAI-Collector/1.0")

    def test_collector_unauthenticated_headers(self):
        unauth_collector = GitHubCollector(github_token="")
        headers = unauth_collector._get_headers()
        self.assertNotIn("Authorization", headers)

    def test_invalid_repository_format(self):
        report = self.collector.collect_repository("invalid_format_without_slash")
        self.assertTrue(report.sanitization_applied)
        self.assertTrue(any("Invalid repository format" in w for w in report.warnings))

    @patch.object(GitHubCollector, "_execute_api_get")
    def test_successful_metadata_collection(self, mock_get):
        # 1. Mock repo info
        mock_get.side_effect = [
            # repos/owner/repo
            {
                "status": 200,
                "data": {
                    "name": "my-project",
                    "description": "My awesome project",
                    "default_branch": "main",
                },
                "error": None,
            },
            # repos/owner/repo/commits
            {
                "status": 200,
                "data": [
                    {
                        "sha": "1234567890abcdef",
                        "commit": {
                            "message": "feat: add new authentication flow\nDetailed explanation",
                            "author": {"name": "Alice", "date": "2026-11-27T12:00:00Z"},
                        },
                    }
                ],
                "error": None,
            },
            # repos/owner/repo/issues
            {
                "status": 200,
                "data": [
                    {
                        "number": 42,
                        "title": "Bug in login with token ghp_1234567890abcdefghijklmnopqrstuvwxyzAB",
                        "state": "open",
                        "created_at": "2026-11-26T10:00:00Z",
                        "updated_at": "2026-11-27T10:00:00Z",
                        "labels": [{"name": "bug"}],
                        "body": "User reported issue when connecting token",
                    }
                ],
                "error": None,
            },
            # repos/owner/repo/actions/runs
            {
                "status": 200,
                "data": {
                    "workflow_runs": [
                        {
                            "id": 1001,
                            "name": "Test Suite",
                            "status": "completed",
                            "conclusion": "success",
                            "event": "push",
                            "head_branch": "main",
                            "head_sha": "1234567890abcdef",
                            "created_at": "2026-11-27T12:05:00Z",
                            "updated_at": "2026-11-27T12:08:00Z",
                        }
                    ]
                },
                "error": None,
            },
        ]

        report = self.collector.collect_repository("owner/my-project")

        self.assertEqual(report.repository, "owner/my-project")
        self.assertEqual(report.description, "My awesome project")
        self.assertEqual(report.default_branch, "main")
        self.assertEqual(len(report.recent_commits), 1)
        self.assertEqual(report.recent_commits[0]["sha"], "1234567")
        self.assertEqual(report.recent_commits[0]["author"], "Alice")
        self.assertEqual(len(report.open_issues), 1)
        # Verify sanitization stripped the token from the issue title
        self.assertNotIn("ghp_1234567890abcdefghijklmnopqrstuvwxyzAB", report.open_issues[0]["title"])
        self.assertIn("[REDACTED_GITHUB_TOKEN]", report.open_issues[0]["title"])
        self.assertEqual(len(report.recent_workflows), 1)
        self.assertEqual(report.recent_workflows[0]["conclusion"], "success")
        self.assertTrue(report.sanitization_applied)

    @patch.object(GitHubCollector, "_execute_api_get")
    def test_http_404_repository_not_found(self, mock_get):
        mock_get.return_value = {"status": 404, "data": None, "error": "HTTP 404: Not Found"}
        report = self.collector.collect_repository("owner/nonexistent-repo")
        self.assertTrue(any("not found (404)" in w for w in report.warnings))

    @patch.object(GitHubCollector, "_execute_api_get")
    def test_http_401_unauthorized(self, mock_get):
        mock_get.return_value = {"status": 401, "data": None, "error": "HTTP 401: Unauthorized"}
        report = self.collector.collect_repository("owner/private-repo")
        self.assertTrue(any("401 Unauthorized" in w for w in report.warnings))

    @patch.object(GitHubCollector, "_execute_api_get")
    def test_http_403_forbidden_rate_limit(self, mock_get):
        mock_get.return_value = {"status": 403, "data": None, "error": "HTTP 403: Forbidden"}
        report = self.collector.collect_repository("owner/rate-limited-repo")
        self.assertTrue(any("403 Forbidden" in w for w in report.warnings))

    @patch.object(GitHubCollector, "_execute_api_get")
    def test_http_429_too_many_requests(self, mock_get):
        mock_get.return_value = {"status": 429, "data": None, "error": "HTTP 429: Too Many Requests"}
        report = self.collector.collect_repository("owner/throttled-repo")
        self.assertTrue(any("429 Too Many Requests" in w for w in report.warnings))

    @patch.object(GitHubCollector, "_execute_api_get")
    def test_network_timeout_handling(self, mock_get):
        mock_get.return_value = {"status": 0, "data": None, "error": "Request timed out"}
        report = self.collector.collect_repository("owner/timeout-repo")
        self.assertTrue(any("Request timed out" in w for w in report.warnings))

    @patch.object(GitHubCollector, "_execute_api_get")
    def test_workflow_failure_summary_indicator(self, mock_get):
        mock_get.side_effect = [
            {"status": 200, "data": {"name": "repo", "default_branch": "main"}, "error": None},
            {"status": 200, "data": [], "error": None},  # commits
            {"status": 200, "data": [], "error": None},  # issues
            {
                "status": 200,
                "data": {
                    "workflow_runs": [
                        {
                            "id": 999,
                            "name": "CI",
                            "status": "completed",
                            "conclusion": "failure",
                            "event": "push",
                            "head_branch": "main",
                            "head_sha": "abcdef123456",
                            "created_at": "2026-11-27T10:00:00Z",
                            "updated_at": "2026-11-27T10:05:00Z",
                        }
                    ]
                },
                "error": None,
            },
        ]
        report = self.collector.collect_repository("owner/failing-ci-repo")
        self.assertEqual(len(report.recent_workflows), 1)
        self.assertEqual(report.recent_workflows[0]["conclusion"], "failure")
        self.assertIn("CI' failed on branch 'main'", report.recent_workflows[0]["failure_summary"])


if __name__ == "__main__":
    unittest.main()
