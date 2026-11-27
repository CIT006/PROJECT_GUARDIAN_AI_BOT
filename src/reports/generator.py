"""
Daily Report Generator Module for Project Guardian AI.
Formats structured project analysis results into clear, beginner-friendly Markdown
suitable for display on mobile Telegram chats or GitHub Actions summaries with Thai localization.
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

    HEALTH_THAI_LABELS = {
        "HEALTHY": "ปกติ (HEALTHY)",
        "NEEDS_ATTENTION": "ต้องให้ความสนใจ (NEEDS_ATTENTION)",
        "AT_RISK": "มีความเสี่ยง (AT_RISK)",
        "UNKNOWN": "ไม่ทราบสถานะ (UNKNOWN)",
    }

    PRIORITY_THAI_LABELS = {
        "HIGH": "สูง",
        "MEDIUM": "ปานกลาง",
        "LOW": "ต่ำ",
    }

    @classmethod
    def generate_markdown(
        cls,
        analysis: ProjectAnalysisResult,
        repo_report: RepositoryMetadataReport,
        report_date: Optional[str] = None,
    ) -> str:
        """Assembles a clean, concise markdown report in Thai."""
        date_str = report_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        emoji = cls.HEALTH_EMOJIS.get(analysis.project_health, "⚪")
        health_label = cls.HEALTH_THAI_LABELS.get(analysis.project_health, analysis.project_health)

        lines = [
            f"# 🛡️ Project Guardian AI — รายงานสถานะโปรเจกต์ประจำวัน",
            f"**โปรเจกต์:** `{repo_report.repository}`  ",
            f"**วันที่:** {date_str} (UTC)  ",
            f"**สุขภาพโปรเจกต์:** {emoji} **{health_label}** — *{analysis.health_explanation}*",
            "",
            "---",
            "",
            "## 1. บทสรุปผู้บริหาร",
            analysis.summary,
            "",
            "## 2. สถานะการทดสอบและ CI",
            f"- **สถานะ:** {analysis.test_status}",
        ]

        # Recent completed work
        lines.append("")
        lines.append("## 3. งานที่เสร็จสมบูรณ์ (มีหลักฐานอ้างอิง)")
        if analysis.completed_items:
            for item in analysis.completed_items:
                lines.append(f"- ✅ {item}")
        else:
            lines.append("- *ไม่พบงานที่เสร็จสมบูรณ์ที่มีหลักฐานยืนยันในข้อมูลล่าสุด*")

        # Ongoing work
        lines.append("")
        lines.append("## 4. งานที่กำลังดำเนินการและประเด็นที่เปิดอยู่")
        if analysis.ongoing_items:
            for item in analysis.ongoing_items:
                lines.append(f"- 🔄 {item}")
        else:
            lines.append("- *ไม่พบรายการที่กำลังดำเนินการ*")

        # Problems & Blockers
        if analysis.problems or analysis.blockers:
            lines.append("")
            lines.append("## 5. ปัญหาและอุปสรรค")
            for blocker in analysis.blockers:
                lines.append(f"- 🚨 **อุปสรรคสำคัญ (BLOCKER):** {blocker}")
            for problem in analysis.problems:
                lines.append(f"- ⚠️ {problem}")

        # Risks
        if analysis.risks:
            lines.append("")
            lines.append("## 6. ความเสี่ยงที่ตรวจพบ")
            for risk in analysis.risks:
                lines.append(f"- 🔍 {risk}")

        # Recommended Next Steps
        lines.append("")
        lines.append("## 7. ขั้นตอนต่อไปที่แนะนำ")
        if analysis.recommended_next_steps:
            for step in analysis.recommended_next_steps:
                priority = step.get("priority", "MEDIUM")
                priority_thai = cls.PRIORITY_THAI_LABELS.get(priority, priority)
                action = step.get("action", "")
                reason = step.get("reason", "")
                lines.append(f"- **[{priority_thai}]** {action} — *เหตุผล:* {reason}")
        else:
            lines.append("- *ไม่มีข้อเสนอแนะขั้นตอนต่อไปเพิ่มเติม*")

        # Uncertainties / Limitations
        if analysis.uncertainties or analysis.is_fallback:
            lines.append("")
            lines.append("## 8. ข้อจำกัดของข้อมูลและความไม่แน่นอน")
            if analysis.is_fallback:
                lines.append("- ℹ️ *หมายเหตุ: สร้างขึ้นโดยระบบสำรองข้อมูลดิบ (บริการ AI ไม่สามารถใช้งานได้ชั่วคราว)*")
            for uncert in analysis.uncertainties:
                lines.append(f"- ❓ {uncert}")

        lines.append("")
        lines.append("---")
        lines.append("*สร้างขึ้นอัตโนมัติโดย Project Guardian AI — ระบบติดตามโปรเจกต์บนคลาวด์*")

        return "\n".join(lines)
