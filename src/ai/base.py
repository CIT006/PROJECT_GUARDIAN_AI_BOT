"""
Abstract Base AI Provider for Project Guardian AI.
Defines the standard interface for LLM vendors (Gemini, Groq, etc.).
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class AIResponse:
    content: str
    raw_response: Optional[Dict[str, Any]] = None
    finish_reason: Optional[str] = None
    total_tokens: Optional[int] = None
    is_error: bool = False
    error_message: Optional[str] = None


class BaseAIProvider(ABC):
    """Abstract interface for all pluggable AI providers."""

    @abstractmethod
    def generate_completion(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        max_output_tokens: int = 1024,
        temperature: float = 0.3,
    ) -> AIResponse:
        """Generates a text completion for a given prompt."""
        pass
