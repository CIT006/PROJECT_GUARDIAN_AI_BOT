"""
Unit tests for Telegram Sender, Event Classifier, and CLI runner.
Validates message delivery, safe chunking, API error handling, event filtering,
Thai localization, and daily report orchestration using mocks without external network calls.
"""
import json
import os
import unittest
from unittest.mock import MagicMock, patch
import urllib.error

from src.cli import run_daily_report, run_event_monitor
from src.telegram.event_classifier import EventClassifier, EventClassification
from src.telegram.sender import TelegramSender, SAFE_CHUNK_SIZE


class TestTelegramSender(unittest.TestCase):
    def setUp(self):
        self.sender = TelegramSender(bot_token="test_bot_token", chat_id=123456789)

    def test_missing_credentials(self):
        sender_no_token = TelegramSender(bot_token="", chat_id=123456789)
        res = sender_no_token.send_message("Test")
        self.assertFalse(res["success"])
        self.assertIn("Missing TELEGRAM_BOT_TOKEN", res["error"])

        sender_no_chat = TelegramSender(bot_token="test", chat_id=0)
        res2 = sender_no_chat.send_message("Test")
        self.assertFalse(res2["success"])
        self.assertIn("Missing or invalid", res2["error"])

    def test_empty_message_rejected(self):
        res = self.sender.send_message("")
        self.assertFalse(res["success"])
        self.assertIn("empty text message", res["error"])

    @patch("urllib.request.urlopen")
    def test_successful_message_send(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.getcode.return_value = 200
        mock_resp.read.return_value = json.dumps({"ok": True, "result": {"message_id": 999}}).encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        res = self.sender.send_message("Hello from Guardian AI")
        self.assertTrue(res["success"])

    @patch("urllib.request.urlopen")
    def test_telegram_api_http_error(self, mock_urlopen):
        http_error = urllib.error.HTTPError(
            url="https://api.telegram.org",
            code=400,
            msg="Bad Request: chat not found",
            hdrs={},
            fp=None,
        )
        mock_urlopen.side_effect = http_error

        res = self.sender.send_message("Hello")
        self.assertFalse(res["success"])
        self.assertIn("HTTP 400", res["error"])

    @patch("urllib.request.urlopen")
    def test_telegram_api_timeout(self, mock_urlopen):
        mock_urlopen.side_effect = TimeoutError("Connection timed out")

        res = self.sender.send_message("Hello")
        self.assertFalse(res["success"])
        self.assertIn("timed out", res["error"])

    def test_split_message_under_limit(self):
        text = "Short message"
        chunks = TelegramSender.split_message(text, max_chars=100)
        self.assertEqual(chunks, ["Short message"])

    def test_split_message_by_paragraphs(self):
        p1 = "Paragraph 1: " + ("A" * 60)
        p2 = "Paragraph 2: " + ("B" * 60)
        full_text = f"{p1}\n\n{p2}"

        chunks = TelegramSender.split_message(full_text, max_chars=100)
        self.assertEqual(len(chunks), 2)
        self.assertEqual(chunks[0], p1)
        self.assertEqual(chunks[1], p2)

    @patch.object(TelegramSender, "send_message")
    def test_send_report_thai_part_headers(self, mock_send):
        mock_send.return_value = {"success": True}
        # p1 is 2500 chars, p2 is 2500 chars. Total 5000 chars -> splits into 2 chunks with SAFE_CHUNK_SIZE=3800
        p1 = "Part 1 content " + ("A" * 2500)
        p2 = "Part 2 content " + ("B" * 2500)
        long_report = f"{p1}\n\n{p2}"
        results = self.sender.send_report(long_report)
        self.assertEqual(len(results), 2)
        # Verify first call includes Thai header
        first_call_text = mock_send.call_args_list[0][1]["text"]
        self.assertIn("*(ตอนที่ 1 จาก 2)*", first_call_text)
        second_call_text = mock_send.call_args_list[1][1]["text"]
        self.assertIn("*(ตอนที่ 2 จาก 2)*", second_call_text)


class TestEventClassifier(unittest.TestCase):
    def test_workflow_run_failure_classification(self):
        payload = {
            "repository": {"full_name": "owner/repo"},
            "workflow_run": {
                "name": "CI Tests",
                "head_branch": "main",
                "head_sha": "abcdef123456",
                "conclusion": "failure",
                "head_commit": {"message": "fix: auth bug"},
            },
        }
        res = EventClassifier.classify_event("workflow_run", payload, monitored_branch="main")
        self.assertEqual(res.severity, "CRITICAL")
        self.assertTrue(res.should_alert)
        self.assertIn("CI ล้มเหลว", res.title)
        self.assertIn("เวิร์กโฟลว์ 'CI Tests' ล้มเหลว", res.summary)

        alert_msg = EventClassifier.format_telegram_alert(res)
        self.assertIn("🚨 [แจ้งเตือนวิกฤต]", alert_msg)
        self.assertIn("**โปรเจกต์:** `owner/repo`", alert_msg)

    def test_workflow_run_success_filtered(self):
        payload = {
            "repository": {"full_name": "owner/repo"},
            "workflow_run": {
                "name": "CI Tests",
                "head_branch": "main",
                "conclusion": "success",
            },
        }
        res = EventClassifier.classify_event("workflow_run", payload)
        self.assertEqual(res.severity, "INFO")
        self.assertFalse(res.should_alert)

    def test_pull_request_opened_classification(self):
        payload = {
            "action": "opened",
            "repository": {"full_name": "owner/repo"},
            "pull_request": {
                "number": 12,
                "title": "Add Telegram bot router",
                "user": {"login": "octocat"},
            },
        }
        res = EventClassifier.classify_event("pull_request", payload)
        self.assertEqual(res.severity, "IMPORTANT")
        self.assertTrue(res.should_alert)
        self.assertIn("PR #12 เปิดใหม่", res.title)

        alert_msg = EventClassifier.format_telegram_alert(res)
        self.assertIn("🔔 [เหตุการณ์สำคัญ]", alert_msg)

    def test_normal_push_filtered_as_info(self):
        payload = {
            "ref": "refs/heads/main",
            "repository": {"full_name": "owner/repo"},
            "commits": [{"id": "123"}],
            "forced": False,
        }
        res = EventClassifier.classify_event("push", payload)
        self.assertEqual(res.severity, "INFO")
        self.assertFalse(res.should_alert)

    def test_force_push_classification(self):
        payload = {
            "ref": "refs/heads/main",
            "repository": {"full_name": "owner/repo"},
            "commits": [],
            "forced": True,
        }
        res = EventClassifier.classify_event("push", payload, monitored_branch="main")
        self.assertEqual(res.severity, "CRITICAL")
        self.assertTrue(res.should_alert)
        self.assertIn("มีการบังคับพุช", res.title)


class TestCLIRunner(unittest.TestCase):
    def setUp(self):
        self.env_patcher = patch.dict(os.environ, {
            "TELEGRAM_BOT_TOKEN": "mock_token",
            "TELEGRAM_ALLOWED_USER_ID": "123456789",
            "GEMINI_API_KEY": "mock_gemini",
            "MONITORED_REPOSITORIES": "owner/repo",
        })
        self.env_patcher.start()

    def tearDown(self):
        self.env_patcher.stop()

    @patch("src.telegram.sender.TelegramSender.send_report")
    @patch("src.ai.analyzer.AIAnalysisEngine.analyze")
    @patch("src.collectors.github_collector.GitHubCollector.collect_repository")
    def test_daily_report_cli_success(self, mock_collect, mock_analyze, mock_send):
        from src.collectors.github_collector import RepositoryMetadataReport
        from src.ai.analyzer import ProjectAnalysisResult

        mock_collect.return_value = RepositoryMetadataReport(
            repository="owner/repo",
            description="",
            default_branch="main",
            collected_at_utc="2026-11-27T12:00:00Z",
            sanitization_applied=True,
        )
        mock_analyze.return_value = ProjectAnalysisResult(
            summary="สถานะเรียบร้อยดี",
            project_health="HEALTHY",
            health_explanation="มีการส่งคอมมิตใหม่อย่างสม่ำเสมอ",
        )
        mock_send.return_value = [{"success": True}]

        code = run_daily_report()
        self.assertEqual(code, 0)
        mock_send.assert_called_once()


if __name__ == "__main__":
    unittest.main()
