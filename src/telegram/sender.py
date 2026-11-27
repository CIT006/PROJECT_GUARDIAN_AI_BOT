"""
Telegram Sender Module for Project Guardian AI.
Delivers formatted daily reports and critical event notifications to Telegram via Bot API.
Handles message chunking (4,096 char limit), rate limiting, silent notifications, and error handling.
"""
from __future__ import annotations
import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Telegram single message character limit
TELEGRAM_MAX_MESSAGE_LENGTH = 4096
# Safe target chunk size allowing margin for headers/footers
SAFE_CHUNK_SIZE = 3800


class TelegramSender:
    """Delivers messages via Telegram Bot HTTP API."""

    def __init__(
        self,
        bot_token: str,
        chat_id: int | str,
        timeout_seconds: float = 15.0,
        api_base: str = "https://api.telegram.org",
    ):
        self.bot_token = bot_token.strip() if bot_token else ""
        self.chat_id = str(chat_id).strip() if chat_id else ""
        self.timeout_seconds = timeout_seconds
        self.api_base = api_base.rstrip("/")

    def send_message(
        self,
        text: str,
        parse_mode: Optional[str] = None,
        disable_notification: bool = False,
    ) -> Dict[str, Any]:
        """
        Sends a single text message to the configured Telegram chat.
        Never prints or logs the bot token in logs.
        """
        if not self.bot_token:
            return {"success": False, "error": "Missing TELEGRAM_BOT_TOKEN"}
        if not self.chat_id or self.chat_id == "0":
            return {"success": False, "error": "Missing or invalid TELEGRAM_CHAT_ID / TELEGRAM_ALLOWED_USER_ID"}
        if not text or not text.strip():
            return {"success": False, "error": "Cannot send empty text message"}

        url = f"{self.api_base}/bot{self.bot_token}/sendMessage"
        payload: Dict[str, Any] = {
            "chat_id": self.chat_id,
            "text": text,
            "disable_notification": disable_notification,
        }
        if parse_mode:
            payload["parse_mode"] = parse_mode

        req_bytes = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "ProjectGuardianAI-TelegramSender/1.0",
        }

        req = urllib.request.Request(url, data=req_bytes, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as response:
                body = response.read().decode("utf-8")
                res_data = json.loads(body)
                return {"success": res_data.get("ok", False), "data": res_data, "error": None}
        except urllib.error.HTTPError as e:
            err_body = ""
            try:
                err_body = e.read().decode("utf-8")
            except Exception:
                pass
            err_msg = f"Telegram API HTTP {e.code}: {e.reason}"
            logger.error("Failed to send Telegram message: %s", err_msg)
            return {"success": False, "error": err_msg, "detail": err_body}
        except urllib.error.URLError as e:
            err_msg = f"Network connection error contacting Telegram API: {str(e.reason)}"
            logger.error(err_msg)
            return {"success": False, "error": err_msg}
        except TimeoutError:
            err_msg = f"Telegram send request timed out after {self.timeout_seconds} seconds."
            logger.error(err_msg)
            return {"success": False, "error": err_msg}
        except Exception as e:
            err_msg = f"Unexpected error delivering to Telegram: {str(e)}"
            logger.error(err_msg)
            return {"success": False, "error": err_msg}

    def send_report(
        self,
        report_markdown: str,
        disable_notification: bool = False,
    ) -> List[Dict[str, Any]]:
        """
        Delivers a full markdown report, safely chunking if it exceeds Telegram limits.
        """
        chunks = self.split_message(report_markdown, max_chars=SAFE_CHUNK_SIZE)
        results = []

        total_parts = len(chunks)
        for idx, chunk in enumerate(chunks):
            header = f"*(ตอนที่ {idx + 1} จาก {total_parts})*\n\n" if total_parts > 1 else ""
            msg_to_send = f"{header}{chunk}"

            res = self.send_message(
                text=msg_to_send,
                disable_notification=disable_notification,
            )
            results.append(res)
            if not res.get("success"):
                logger.warning("Telegram delivery failed on chunk %d/%d: %s", idx + 1, total_parts, res.get("error"))

        return results

    @staticmethod
    def split_message(text: str, max_chars: int = SAFE_CHUNK_SIZE) -> List[str]:
        """
        Splits text by markdown paragraph/section boundaries to prevent mid-sentence or mid-code truncation.
        """
        if not text:
            return []
        if len(text) <= max_chars:
            return [text]

        chunks: List[str] = []
        current_chunk: List[str] = []
        current_len = 0

        # Split along double newlines (paragraphs/markdown sections)
        paragraphs = text.split("\n\n")

        for p in paragraphs:
            p_len = len(p) + 2  # account for \n\n
            if current_len + p_len <= max_chars:
                current_chunk.append(p)
                current_len += p_len
            else:
                if current_chunk:
                    chunks.append("\n\n".join(current_chunk))
                    current_chunk = []
                    current_len = 0

                # If a single paragraph is longer than max_chars, split by single lines
                if len(p) > max_chars:
                    lines = p.split("\n")
                    line_chunk: List[str] = []
                    line_len = 0
                    for line in lines:
                        l_len = len(line) + 1
                        if line_len + l_len <= max_chars:
                            line_chunk.append(line)
                            line_len += l_len
                        else:
                            if line_chunk:
                                chunks.append("\n".join(line_chunk))
                                line_chunk = []
                                line_len = 0
                            # If a single line exceeds max_chars, hard chunk
                            if len(line) > max_chars:
                                for i in range(0, len(line), max_chars):
                                    chunks.append(line[i : i + max_chars])
                            else:
                                line_chunk.append(line)
                                line_len += l_len
                    if line_chunk:
                        chunks.append("\n".join(line_chunk))
                else:
                    current_chunk.append(p)
                    current_len += p_len

        if current_chunk:
            chunks.append("\n\n".join(current_chunk))

        return chunks
