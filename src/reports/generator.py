"""
Daily Report Generator Module for Project Guardian AI.
Formats structured project analysis results into clear, beginner-friendly Markdown
suitable for display on mobile Telegram chats or GitHub Actions summaries.
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Optional

from src.ai.analyzer import ProjectAnalysisResult
from src.collectors.github_collector import RepositoryMetadataReport


class DailyReportGenerator:
    """Generates structured, human-readable Markdown progress reports."""

    HEALTH_EMOJIS = {
        "HEALTHY": "🟢",
        "NEEDS_ATTENTION": "🟡",
        "AT_RISK": "🔴",
        "UNKNOWN": "⚪",
    }

    @classmethod
    def generate_markdown(
        cls,
        analysis: ProjectAnalysisResult,
        repo_report: RepositoryMetadataReport,
        report_date: Optional[str] = None,
    ) -> str:
        """Assembles a clean, concise markdown report."""
        date_str = report_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        emoji = cls.HEALTH_EMOJIS.get(analysis.project_health, "⚪")

        lines = [
            f"# 🛡️ Project Guardian AI — Daily Status Report",
            f"**Project:** `{repo_report.repository}`  ",
            f"**Date:** {date_str} (UTC)  ",
            f"**Health:** {emoji} **{analysis.project_health}** — *{analysis.health_explanation}*",
            "",
            "---",
            "",
            "## 1. Executive Summary",
            analysis.summary,
            "",
            "## 2. Test & CI Status",
            f"- **Status:** {analysis.test_status}",
        ]

        # Recent completed work
        lines.append("")
        lines.append("## 3. Completed Work (Evidence-Backed)")
        if analysis.completed_items:
            for item in analysis.completed_items:
                lines.append(f"- ✅ {item}")
        else:
            lines.append("- *No verified completed tasks detected in recent telemetry.*")

        # Ongoing work
        lines.append("")
        lines.append("## 4. Ongoing Work & Active Issues")
        if analysis.ongoing_items:
            for item in analysis.ongoing_items:
                lines.append(f"- 🔄 {item}")
        else:
            lines.append("- *No open ongoing items identified.*")

        # Problems & Blockers
        if analysis.problems or analysis.blockers:
            lines.append("")
            lines.append("## 5. Issues & Blockers")
            for blocker in analysis.blockers:
                lines.append(f"- 🚨 **BLOCKER:** {blocker}")
            for problem in analysis.problems:
                lines.append(f"- ⚠️ {problem}")

        # Risks
        if analysis.risks:
            lines.append("")
            lines.append("## 6. Identified Risks")
            for risk in analysis.risks:
                lines.append(f"- 🔍 {risk}")

        # Recommended Next Steps
        lines.append("")
        lines.append("## 7. Recommended Next Steps")
        if analysis.recommended_next_steps:
            for step in analysis.recommended_next_steps:
                priority = step.get("priority", "MEDIUM")
                action = step.get("action", "")
                reason = step.get("reason", "")
                lines.append(f"- **[{priority}]** {action} — *Why:* {reason}")
        else:
            lines.append("- *No explicit next steps recommended.*")

        # Uncertainties / Limitations
        if analysis.uncertainties or analysis.is_fallback:
            lines.append("")
            lines.append("## 8. Data Limitations & Uncertainties")
            if analysis.is_fallback:
                lines.append("- ℹ️ *Note: Generated using local deterministic heuristics (AI API was unavailable).*")
            for uncert in analysis.uncertainties:
                lines.append(f"- ❓ {uncert}")

        lines.append("")
        lines.append("---")
        lines.append("*Generated autonomously by Project Guardian AI — Cloud-First Project Monitor*")

        return "\n".join(lines)
