"""
Service layer for BMT ULTIMATE AI (AI providers, economy rules, backups).
"""

from __future__ import annotations

import httpx

from config import Config
from services.backup import create_backup, create_backup_safe, list_backups, prune_backups
from services.economy import (
    SHOP_ITEMS,
    award_reward,
    boost_active,
    grant_item,
    item_description,
    item_name,
    vip_active,
)
from services.image_ai import ImageAIError, ImageAIService
from services.text_ai import AIServiceError, TextAIService


class AIServices:
    """Bundles the text and image providers behind one shared HTTP client."""

    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(cfg.ai_timeout, connect=20.0),
            follow_redirects=True,
            headers={"User-Agent": "BMT-Ultimate-AI/1.0 (Telegram bot)"},
        )
        self.text = TextAIService(cfg, self._client)
        self.image = ImageAIService(cfg, self._client)

    async def aclose(self) -> None:
        await self._client.aclose()


__all__ = [
    "AIServices",
    "AIServiceError",
    "ImageAIError",
    "ImageAIService",
    "TextAIService",
    "SHOP_ITEMS",
    "award_reward",
    "boost_active",
    "vip_active",
    "grant_item",
    "item_name",
    "item_description",
    "create_backup",
    "create_backup_safe",
    "list_backups",
    "prune_backups",
]
