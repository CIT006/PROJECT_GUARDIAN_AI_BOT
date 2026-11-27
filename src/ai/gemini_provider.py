"""
Google Gemini API Provider for Project Guardian AI.
Communicates with the Google AI Studio REST API using verified current model specifications (gemini-3.5-flash-lite).
Strictly read-only, sanitized, and handles timeouts, rate limits (429), and capacity errors (503).
"""
from __future__ import annotations
import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

from src.ai.base import AIResponse, BaseAIProvider

logger = logging.getLogger(__name__)


class GeminiProvider(BaseAIProvider):
    """
    Client for Google Gemini REST API (v1beta / v1).
    Does not log or expose API keys, handles errors gracefully.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.5-flash-lite",
        timeout_seconds: float = 15.0,
    ):
        self.api_key = api_key.strip() if api_key else ""
        self.model = model.strip() if model else "gemini-3.5-flash-lite"
        self.timeout_seconds = timeout_seconds
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"

    def generate_completion(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        max_output_tokens: int = 1024,
        temperature: float = 0.3,
    ) -> AIResponse:
        """Calls the Gemini generateContent REST endpoint."""
        if not self.api_key:
            return AIResponse(
                content="",
                is_error=True,
                error_message="Missing GEMINI_API_KEY. Cannot call Gemini API.",
            )

        # Build request payload
        payload: Dict[str, Any] = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": prompt}],
                }
            ],
            "generationConfig": {
                "maxOutputTokens": max_output_tokens,
                "temperature": temperature,
            },
        }

        if system_instruction:
            payload["systemInstruction"] = {
                "parts": [{"text": system_instruction}]
            }

        endpoint_url = f"{self.base_url}/{self.model}:generateContent?key={self.api_key}"
        req_body = json.dumps(payload).encode("utf-8")

        headers = {
            "Content-Type": "application/json",
            "User-Agent": "ProjectGuardianAI-Synthesis/1.0",
        }

        req = urllib.request.Request(endpoint_url, data=req_body, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as response:
                resp_bytes = response.read()
                data = json.loads(resp_bytes.decode("utf-8"))

                candidates = data.get("candidates", [])
                if not candidates:
                    return AIResponse(
                        content="",
                        raw_response=data,
                        is_error=True,
                        error_message="Gemini returned no candidates (possible safety filter trigger).",
                    )

                first_candidate = candidates[0]
                content_parts = first_candidate.get("content", {}).get("parts", [])
                text_content = "".join(part.get("text", "") for part in content_parts)
                finish_reason = first_candidate.get("finishReason")
                usage = data.get("usageMetadata", {})
                total_tokens = usage.get("totalTokenCount")

                return AIResponse(
                    content=text_content,
                    raw_response=data,
                    finish_reason=finish_reason,
                    total_tokens=total_tokens,
                    is_error=False,
                )

        except urllib.error.HTTPError as e:
            error_body = ""
            try:
                error_body = e.read().decode("utf-8")
            except Exception:
                pass

            if e.code == 429:
                err_msg = "Gemini API rate limit exceeded (HTTP 429). Account quota reached."
            elif e.code == 503:
                err_msg = "Gemini API service temporarily unavailable or out of capacity (HTTP 503)."
            elif e.code == 400:
                err_msg = f"Gemini API Bad Request (HTTP 400): {error_body[:200]}"
            elif e.code == 403:
                err_msg = "Gemini API Forbidden (HTTP 403). Invalid API key or permission denied."
            else:
                err_msg = f"Gemini API HTTP Error {e.code}: {e.reason}"

            logger.error("Gemini API Error: %s", err_msg)
            return AIResponse(content="", is_error=True, error_message=err_msg)

        except urllib.error.URLError as e:
            err_msg = f"Network connection error contacting Gemini API: {str(e.reason)}"
            logger.error(err_msg)
            return AIResponse(content="", is_error=True, error_message=err_msg)

        except TimeoutError:
            err_msg = f"Request to Gemini API timed out after {self.timeout_seconds} seconds."
            logger.error(err_msg)
            return AIResponse(content="", is_error=True, error_message=err_msg)

        except Exception as e:
            err_msg = f"Unexpected error during Gemini API completion: {str(e)}"
            logger.error(err_msg)
            return AIResponse(content="", is_error=True, error_message=err_msg)
