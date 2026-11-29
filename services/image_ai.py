"""
Image AI provider for BMT ULTIMATE AI (Pollinations compatible).

The user prompt is URL-encoded and appended to the configured endpoint, the
resulting image is downloaded with a hard timeout and handed to Telegram as
bytes. The prompt is never interpolated into a shell command or logged raw.
"""

from __future__ import annotations

import asyncio
import logging
import random
from typing import Optional
from urllib.parse import quote, urlsplit

import httpx

from config import Config

log = logging.getLogger("bmt.ai.image")

USER_AGENT = "BMT-Ultimate-AI/1.0 (Telegram bot; +https://core.telegram.org/bots)"


class ImageAIError(RuntimeError):
    """Raised when an image cannot be generated or downloaded."""


class ImageAIService:
    """Async client for the configured image AI endpoint."""

    def __init__(self, cfg: Config, client: Optional[httpx.AsyncClient] = None) -> None:
        self.cfg = cfg
        self._client = client
        self._owns_client = client is None

    def _ensure_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(180.0, connect=20.0),
                follow_redirects=True,
                headers={"User-Agent": USER_AGENT},
            )
            self._owns_client = True
        return self._client

    async def aclose(self) -> None:
        if self._client is not None and self._owns_client:
            await self._client.aclose()
            self._client = None

    def endpoint(self) -> str:
        """Full prompt endpoint, e.g. ``https://host/prompt``."""
        raw = (self.cfg.image_ai_api or "").strip()
        if not raw:
            raise ImageAIError("IMAGE_AI_API is not configured")
        candidate = raw if "://" in raw else f"https://{raw}"
        parts = urlsplit(candidate)
        if not parts.netloc:
            raise ImageAIError("IMAGE_AI_API is not a valid URL")
        base = f"{parts.scheme}://{parts.netloc}"
        path = parts.path.rstrip("/")
        if not path.endswith("/prompt"):
            path = f"{path}/prompt"
        return f"{base}{path}"

    def build_url(
        self,
        prompt: str,
        width: Optional[int] = None,
        height: Optional[int] = None,
        model: Optional[str] = None,
        seed: Optional[int] = None,
    ) -> str:
        """Build the final image URL with a safely encoded prompt."""
        encoded = quote(prompt, safe="")
        url = f"{self.endpoint()}/{encoded}"
        params = {
            "width": str(int(width or self.cfg.image_width)),
            "height": str(int(height or self.cfg.image_height)),
            "nologo": "true",
            "model": model or self.cfg.image_model,
            "seed": str(seed if seed is not None else random.randint(1, 999_999_999)),
            "enhance": "false",
        }
        query = "&".join(f"{key}={quote(value, safe='')}" for key, value in params.items())
        return f"{url}?{query}"

    async def generate(
        self,
        prompt: str,
        *,
        width: Optional[int] = None,
        height: Optional[int] = None,
        model: Optional[str] = None,
        seed: Optional[int] = None,
    ) -> bytes:
        """Generate an image and return its raw bytes."""
        if not prompt or not prompt.strip():
            raise ImageAIError("empty prompt")
        url = self.build_url(prompt, width=width, height=height, model=model, seed=seed)
        client = self._ensure_client()
        try:
            response = await client.get(url, headers={"Accept": "image/*"})
            response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise ImageAIError("image provider timed out") from exc
        except httpx.HTTPStatusError as exc:
            raise ImageAIError(f"image provider returned HTTP {exc.response.status_code}") from exc
        except httpx.HTTPError as exc:
            raise ImageAIError(f"network error ({type(exc).__name__})") from exc

        content_type = (response.headers.get("content-type") or "").lower()
        data = response.content or b""
        if not data:
            raise ImageAIError("empty image payload")
        if content_type and not content_type.startswith("image/"):
            snippet = response.text[:180].replace("\n", " ")
            raise ImageAIError(f"unexpected content type {content_type}: {snippet}")
        if len(data) < 512:
            raise ImageAIError("image payload too small")
        return data

    async def generate_with_retry(self, prompt: str, **kwargs) -> bytes:
        """Generate an image, retrying once on transient failures."""
        try:
            return await self.generate(prompt, **kwargs)
        except ImageAIError:
            await asyncio.sleep(1.2)
            return await self.generate(prompt, **kwargs)
