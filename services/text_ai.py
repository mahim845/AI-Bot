"""
Text AI provider for BMT ULTIMATE AI (Pollinations compatible).

The provider is contacted with a plain HTTP POST (JSON body) and falls back to
an HTTP GET with the prompt embedded in the URL path, so it works with both
provider styles. Every network call has a timeout and is retried once via the
fallback path. No API secret is ever required or exposed.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Iterable, Optional
from urllib.parse import quote, urlsplit

import httpx

from config import Config

log = logging.getLogger("bmt.ai.text")

USER_AGENT = "BMT-Ultimate-AI/1.0 (Telegram bot; +https://core.telegram.org/bots)"

RESPONSE_KEYS = (
    "response",
    "text",
    "message",
    "output",
    "answer",
    "reply",
    "result",
    "content",
    "completion",
)


class AIServiceError(RuntimeError):
    """Raised when the AI provider cannot be reached or returns nothing usable."""


class TextAIService:
    """Async client for the configured text AI endpoint."""

    def __init__(self, cfg: Config, client: Optional[httpx.AsyncClient] = None) -> None:
        self.cfg = cfg
        self._client = client
        self._owns_client = client is None

    # ------------------------------------------------------------- plumbing
    def _ensure_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self.cfg.ai_timeout, connect=20.0),
                follow_redirects=True,
                headers={"User-Agent": USER_AGENT},
            )
            self._owns_client = True
        return self._client

    async def aclose(self) -> None:
        if self._client is not None and self._owns_client:
            await self._client.aclose()
            self._client = None

    @property
    def base_url(self) -> str:
        """Host of the configured endpoint (the sample prompt path is dropped)."""
        raw = (self.cfg.text_ai_api or "").strip()
        if not raw:
            raise AIServiceError("TEXT_AI_API is not configured")
        candidate = raw if "://" in raw else f"https://{raw}"
        parts = urlsplit(candidate)
        if not parts.netloc:
            raise AIServiceError("TEXT_AI_API is not a valid URL")
        return f"{parts.scheme}://{parts.netloc}"

    # -------------------------------------------------------------- helpers
    @staticmethod
    def _compose(prompt: str, history: Optional[Iterable[tuple[str, str]]] = None) -> str:
        """Flatten a conversation into a single prompt string."""
        if not history:
            return prompt
        lines: list[str] = []
        for role, content in list(history)[-8:]:
            who = "User" if str(role).lower() in {"user", "human"} else "Assistant"
            lines.append(f"{who}: {content}")
        lines.append(f"User: {prompt}")
        return "\n\n".join(lines)

    @staticmethod
    def _extract(response: httpx.Response) -> str:
        """Pull the answer out of a JSON or plain-text provider response."""
        text = (response.text or "").strip()
        try:
            data: Any = response.json()
        except ValueError:
            return text
        if isinstance(data, str):
            return data.strip()
        if isinstance(data, dict):
            for key in RESPONSE_KEYS:
                value = data.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
                if isinstance(value, dict):
                    for inner in RESPONSE_KEYS:
                        nested = value.get(inner)
                        if isinstance(nested, str) and nested.strip():
                            return nested.strip()
            choices = data.get("choices")
            if isinstance(choices, list) and choices:
                first = choices[0]
                if isinstance(first, dict):
                    message = first.get("message")
                    if isinstance(message, dict) and isinstance(message.get("content"), str):
                        return message["content"].strip()
                    if isinstance(first.get("text"), str):
                        return first["text"].strip()
        if isinstance(data, list) and data:
            return str(data[0]).strip()
        return text

    # ------------------------------------------------------------- requests
    async def _post(
        self,
        prompt: str,
        system: Optional[str],
        history: Optional[Iterable[tuple[str, str]]],
        model: Optional[str],
        temperature: Optional[float],
    ) -> str:
        payload: dict[str, Any] = {
            "prompt": self._compose(prompt, history),
            "model": model or self.cfg.ai_model,
            "private": True,
            "no_cache": True,
        }
        if system:
            payload["system"] = system
        if temperature is not None:
            payload["temperature"] = temperature

        client = self._ensure_client()
        response = await client.post(
            f"{self.base_url}/",
            json=payload,
            headers={"Accept": "application/json, text/plain", "Content-Type": "application/json"},
        )
        response.raise_for_status()
        return self._extract(response)

    async def _get(
        self,
        prompt: str,
        system: Optional[str],
        history: Optional[Iterable[tuple[str, str]]],
        model: Optional[str],
        temperature: Optional[float],
    ) -> str:
        client = self._ensure_client()
        params: dict[str, Any] = {"model": model or self.cfg.ai_model}
        if temperature is not None:
            params["temperature"] = temperature
        url = f"{self.base_url}/{quote(self._compose(prompt, history), safe='')}"
        response = await client.get(url, params=params, headers={"Accept": "application/json, text/plain"})
        response.raise_for_status()
        return self._extract(response)

    async def generate(
        self,
        prompt: str,
        *,
        system: Optional[str] = None,
        history: Optional[Iterable[tuple[str, str]]] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """Generate text, trying POST first and GET as a fallback."""
        if not prompt or not prompt.strip():
            raise AIServiceError("empty prompt")
        problems: list[str] = []
        for attempt in (self._post, self._get):
            try:
                answer = await attempt(prompt, system, history, model, temperature)
                if answer and answer.strip():
                    return answer.strip()
                problems.append("empty response")
            except httpx.TimeoutException:
                problems.append("timeout")
            except httpx.HTTPStatusError as exc:
                problems.append(f"HTTP {exc.response.status_code}")
            except httpx.HTTPError as exc:
                problems.append(f"network error ({type(exc).__name__})")
            except Exception as exc:  # pragma: no cover - defensive
                problems.append(f"{type(exc).__name__}: {exc}")
            await asyncio.sleep(0.4)
        raise AIServiceError("; ".join(problems) or "provider unavailable")

    # --------------------------------------------------------- high level
    async def chat(
        self, prompt: str, history: Optional[Iterable[tuple[str, str]]] = None
    ) -> str:
        system = (
            "You are BMT ULTIMATE AI, a helpful assistant for the BLACK MATRIX TRIBUNAL "
            "Telegram community. Answer clearly. If the user writes in Bangla, reply in Bangla."
        )
        return await self.generate(prompt, system=system, history=history)

    async def ask(self, question: str, history: Optional[Iterable[tuple[str, str]]] = None) -> str:
        system = (
            "You are BMT ULTIMATE AI. Answer the question accurately and concisely. "
            "Reply in the language used by the user."
        )
        return await self.generate(question, system=system, history=history)

    async def translate(self, text: str, target_lang: str, source_hint: str = "auto") -> str:
        target_name = "Bangla (Bengali)" if target_lang == "bn" else "English"
        system = (
            "You are a professional translator. Translate the user's text faithfully and "
            "naturally. Output ONLY the translation, without commentary, quotes or notes."
        )
        prompt = (
            f"Detect the source language (it is probably {source_hint}) and translate the "
            f"following text into {target_name}.\n\nText:\n{text}"
        )
        return await self.generate(prompt, system=system, temperature=0.2)

    async def summarize(self, text: str, lang: str = "en") -> str:
        system = (
            "You are a summarisation assistant. Provide a concise summary with short bullet "
            "points. Output only the summary."
        )
        if lang == "bn":
            system += " Write the summary in Bangla."
        prompt = f"Summarise the following text:\n\n{text}"
        return await self.generate(prompt, system=system, temperature=0.3)

    async def code(self, task: str, language: str = "python") -> str:
        system = (
            "You are a senior software engineer. Return clean, runnable code inside a single "
            "```code block, plus a very short explanation. Never invent APIs that do not exist."
        )
        prompt = (
            f"Write {language} code for the following task. Include error handling and "
            f"imports.\n\nTask:\n{task}"
        )
        return await self.generate(prompt, system=system, temperature=0.2)
