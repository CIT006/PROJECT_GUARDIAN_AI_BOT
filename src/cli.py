"""
CLI Runner for Project Guardian AI Cloud Workflows.
Executed by GitHub Actions for scheduled daily reports and real-time event alerts.
"""
from __future__ import annotations
import argparse
import json
import logging
import os
import sys

from src.ai.analyzer import AIAnalysisEngine
from src.ai.gemini_provider import GeminiProvider
from src.collectors.github_collector import GitHubCollector
from src.config import GuardianConfig
from src.reports.generator import DailyReportGenerator
from src.telegram.event_classifier import EventClassifier
from src.telegram.sender import TelegramSender

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("GuardianCLI")


def run_daily_report() -> int:
    """Executes the daily report collection, analysis, and Telegram delivery."""
    logger.info("Initializing Project Guardian AI Daily Report Runner...")

    # Load and validate config
    config = GuardianConfig.from_env()

    # Determine Telegram Chat ID from TELEGRAM_ALLOWED_USER_ID or fallback
    telegram_target = config.telegram_allowed_user_id
    if not config.telegram_bot_token or not telegram_target:
        logger.error("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_ALLOWED_USER_ID. Aborting.")
        return 1

    sender = TelegramSender(bot_token=config.telegram_bot_token, chat_id=telegram_target)

    # Monitored repositories
    target_repos = config.monitored_repositories
    if not target_repos:
        # Fallback to current repo if running in GitHub Actions
        gh_repo = os.getenv("GITHUB_REPOSITORY")
        if gh_repo:
            target_repos = [gh_repo]
        else:
            logger.error("No repositories configured in MONITORED_REPOSITORIES and GITHUB_REPOSITORY unset.")
            return 1

    collector = GitHubCollector(github_token=config.github_token)
    provider = GeminiProvider(api_key=config.gemini_api_key, model=config.gemini_model)
    engine = AIAnalysisEngine(ai_provider=provider)

    overall_success = True

    for repo_name in target_repos:
        logger.info("Collecting sanitized metadata for '%s'...", repo_name)
        report_meta = collector.collect_repository(repo_name)

        logger.info("Analyzing repository state with AI engine...")
        analysis_result = engine.analyze(report_meta)

        logger.info("Formatting Markdown daily status report...")
        markdown_report = DailyReportGenerator.generate_markdown(analysis_result, report_meta)

        logger.info("Delivering daily report to Telegram chat %s...", telegram_target)
        results = sender.send_report(markdown_report, disable_notification=config.telegram_default_silent)

        delivery_ok = all(r.get("success", False) for r in results)
        if not delivery_ok:
            logger.error("Failed to deliver complete report to Telegram: %s", results)
            overall_success = False
        else:
            logger.info("Successfully delivered daily report for '%s'.", repo_name)

    return 0 if overall_success else 1


def run_event_monitor(event_name: str, event_path: str) -> int:
    """Executes event classification and dispatches alerts for critical/important events."""
    logger.info("Initializing Event Monitor for event '%s' (path: %s)...", event_name, event_path)

    config = GuardianConfig.from_env()
    telegram_target = config.telegram_allowed_user_id
    if not config.telegram_bot_token or not telegram_target:
        logger.error("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_ALLOWED_USER_ID.")
        return 1

    if not os.path.exists(event_path):
        logger.error("Event payload file not found at %s", event_path)
        return 1

    with open(event_path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    classification = EventClassifier.classify_event(event_name, payload)
    logger.info("Event classified: Severity=%s, ShouldAlert=%s", classification.severity, classification.should_alert)

    if not classification.should_alert:
        logger.info("Event is informational or routine. Notification suppressed to avoid spam.")
        return 0

    alert_message = EventClassifier.format_telegram_alert(classification)
    sender = TelegramSender(bot_token=config.telegram_bot_token, chat_id=telegram_target)

    # Critical alerts always sound notification regardless of default silent
    is_silent = False if classification.severity == "CRITICAL" else config.telegram_default_silent
    res = sender.send_message(alert_message, disable_notification=is_silent)

    if res.get("success"):
        logger.info("Alert delivered successfully to Telegram.")
        return 0
    else:
        logger.error("Failed to deliver alert to Telegram: %s", res.get("error"))
        return 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Project Guardian AI Cloud Runner")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # daily-report command
    subparsers.add_parser("daily-report", help="Run scheduled daily report")

    # event-monitor command
    event_parser = subparsers.add_parser("event-monitor", help="Evaluate and alert on GitHub event")
    event_parser.add_argument("--event-name", required=True, help="GitHub event name (e.g. workflow_run, push, pull_request)")
    event_parser.add_argument("--event-path", required=True, help="Path to GitHub event JSON file")

    args = parser.parse_args()

    if args.command == "daily-report":
        exit_code = run_daily_report()
    elif args.command == "event-monitor":
        exit_code = run_event_monitor(args.event_name, args.event_path)
    else:
        exit_code = 1

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
