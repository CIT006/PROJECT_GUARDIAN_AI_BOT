"""
Project Event Classifier and Alert Formatter for Project Guardian AI.
Analyzes GitHub push, pull_request, and workflow_run events deterministically.
Filters routine noise and formats CRITICAL and IMPORTANT alerts for Telegram with Thai localization.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, Optional

from src.security.sanitizer import sanitize_text, truncate_text


@dataclass
class EventClassification:
    severity: str  # CRITICAL, IMPORTANT, INFO
    should_alert: bool
    title: str
    summary: str
    repository: str
    details: Dict[str, Any]


class EventClassifier:
    """
    Classifies GitHub webhook / Actions event payloads deterministically without invoking AI.
    Prevents notification loops, duplicate spam, and unnecessary API costs.
    """

    @classmethod
    def classify_event(
        cls,
        event_name: str,
        payload: Dict[str, Any],
        monitored_branch: str = "main",
    ) -> EventClassification:
        """
        Classifies incoming GitHub Actions event payload.
        Severity hierarchy:
        - CRITICAL: CI failure on monitored branch, repository error.
        - IMPORTANT: PR opened/merged/closed, new milestone.
        - INFO: Routine commits, passing secondary workflows.
        """
        repo_name = payload.get("repository", {}).get("full_name") or payload.get("repository", {}).get("name") or "unknown/repository"

        if event_name == "workflow_run":
            run = payload.get("workflow_run", {})
            conclusion = run.get("conclusion")
            branch = run.get("head_branch")
            name = run.get("name", "CI Workflow")
            commit_sha = (run.get("head_sha") or "")[:7]
            commit_msg = (run.get("head_commit", {}) or {}).get("message", "")
            first_line_msg = sanitize_text(commit_msg.split("\n")[0] if commit_msg else "")

            if conclusion == "failure":
                # High priority if main branch broke
                is_main = branch == monitored_branch
                severity = "CRITICAL" if is_main else "IMPORTANT"
                summary = (
                    f"เวิร์กโฟลว์ '{name}' ล้มเหลว (FAILED) บนบรันช์ '{branch}' (คอมมิต {commit_sha})\n"
                    f"ข้อความคอมมิต: {truncate_text(first_line_msg, 100)}"
                )
                return EventClassification(
                    severity=severity,
                    should_alert=True,
                    title=f"🚨 CI ล้มเหลว: {repo_name}",
                    summary=summary,
                    repository=repo_name,
                    details={"workflow_name": name, "branch": branch, "commit": commit_sha, "conclusion": conclusion},
                )
            elif conclusion == "success":
                return EventClassification(
                    severity="INFO",
                    should_alert=False,
                    title=f"✅ CI สำเร็จ: {repo_name}",
                    summary=f"เวิร์กโฟลว์ '{name}' ทำงานสำเร็จเรียบร้อยบนบรันช์ '{branch}'",
                    repository=repo_name,
                    details={"workflow_name": name, "branch": branch, "conclusion": conclusion},
                )

        elif event_name == "pull_request":
            action = payload.get("action")
            pr = payload.get("pull_request", {})
            pr_num = pr.get("number", 0)
            pr_title = sanitize_text(pr.get("title", ""))
            author = pr.get("user", {}).get("login", "unknown")
            is_merged = pr.get("merged", False)

            if action in ("opened", "reopened"):
                action_thai = "เปิดใหม่" if action == "opened" else "เปิดซ้ำ"
                return EventClassification(
                    severity="IMPORTANT",
                    should_alert=True,
                    title=f"📥 PR #{pr_num} {action_thai}: {repo_name}",
                    summary=f"Pull Request #{pr_num} '{pr_title}' ถูก{action_thai}โดย @{author}",
                    repository=repo_name,
                    details={"pr_number": pr_num, "action": action, "author": author},
                )
            elif action == "closed" and is_merged:
                return EventClassification(
                    severity="IMPORTANT",
                    should_alert=True,
                    title=f"🔀 PR #{pr_num} รวมโค้ดแล้ว (MERGED): {repo_name}",
                    summary=f"Pull Request #{pr_num} '{pr_title}' ถูกรวมเข้ากับบรันช์หลักเรียบร้อยแล้ว",
                    repository=repo_name,
                    details={"pr_number": pr_num, "action": "merged"},
                )

        elif event_name == "push":
            ref = payload.get("ref", "")
            branch = ref.split("/")[-1] if "/" in ref else ref
            commits = payload.get("commits", [])
            forced = payload.get("forced", False)

            if forced and branch == monitored_branch:
                return EventClassification(
                    severity="CRITICAL",
                    should_alert=True,
                    title=f"⚠️ มีการบังคับพุช (FORCE PUSH): {repo_name}",
                    summary=f"ตรวจพบการบังคับพุช (Force-push) บนบรันช์หลักที่ถูกติดตาม '{branch}'",
                    repository=repo_name,
                    details={"branch": branch, "forced": True},
                )

            # Normal push is categorized as INFO to prevent notification spam
            return EventClassification(
                severity="INFO",
                should_alert=False,
                title=f"พุชไปยัง {branch}",
                summary=f"พุชคอมมิตจำนวน {len(commits)} รายการไปยัง '{branch}'",
                repository=repo_name,
                details={"branch": branch, "commit_count": len(commits)},
            )

        # Default fallback for unmonitored or unhandled events
        return EventClassification(
            severity="INFO",
            should_alert=False,
            title=f"เหตุการณ์: {event_name}",
            summary=f"เหตุการณ์ที่ไม่จำเป็นต้องแจ้งเตือน {event_name} บน {repo_name}",
            repository=repo_name,
            details={"event_name": event_name},
        )

    @classmethod
    def format_telegram_alert(cls, classification: EventClassification) -> str:
        """Formats the classified event into a readable Telegram alert message in Thai."""
        severity_tag = {
            "CRITICAL": "🚨 [แจ้งเตือนวิกฤต]",
            "IMPORTANT": "🔔 [เหตุการณ์สำคัญ]",
            "INFO": "ℹ️ [ข้อมูลทั่วไป]",
        }.get(classification.severity, "ℹ️ [เหตุการณ์]")

        lines = [
            f"{severity_tag} **{classification.title}**",
            f"**โปรเจกต์:** `{classification.repository}`",
            "",
            classification.summary,
            "",
            "---",
            "*Project Guardian AI — ระบบติดตามสถานะคลาวด์แบบเรียลไทม์*",
        ]
        return "\n".join(lines)
