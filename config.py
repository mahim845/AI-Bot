"""
BMT ULTIMATE AI — Central configuration.

All sensitive values are read from environment variables (Render Dashboard /
.env file). Nothing secret is hardcoded in this repository.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:  # optional, only used for local .env convenience
    from dotenv import load_dotenv

    load_dotenv(override=False)
except Exception:  # pragma: no cover - dotenv is optional
    pass


BASE_DIR = Path(__file__).resolve().parent


def _s(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    if value is None:
        return default
    value = value.strip()
    return value if value else default


def _i(name: str, default: int = 0) -> int:
    raw = _s(name, "")
    if not raw:
        return default
    try:
        return int(raw)
    except (TypeError, ValueError):
        return default


def _b(name: str, default: bool = False) -> bool:
    raw = _s(name, "").lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "y", "on", "enable", "enabled"}


def _int_list(name: str) -> list[int]:
    """Parse a comma/semicolon separated list of integer ids."""
    out: list[int] = []
    for chunk in _s(name, "").replace(";", ",").split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        try:
            out.append(int(chunk))
        except ValueError:
            continue
    return out


@dataclass
class Config:
    """Runtime configuration snapshot."""

    bot_token: str = ""
    owner_id: int = 0
    database_path: str = str(BASE_DIR / "data" / "bmt_ultimate.db")

    # AI providers
    text_ai_api: str = "https://text.pollinations.ai/apni+ekta+honda"
    image_ai_api: str = "https://image.pollinations.ai/prompt/"
    ai_model: str = "openai"
    image_model: str = "flux"
    image_width: int = 1024
    image_height: int = 1024
    ai_timeout: int = 90
    ai_context_messages: int = 8

    # Behaviour
    admin_ids: list[int] = field(default_factory=list)
    support_username: str = ""
    public_group: str = ""
    log_channel: str = ""
    log_level: str = "INFO"
    maintenance_mode: bool = False
    request_timeout: int = 30
    backup_dir: str = str(BASE_DIR / "data" / "backups")
    max_backups: int = 5
    rate_limit_seconds: float = 0.6

    # Gameplay / economy tuning
    daily_reward: int = 250
    daily_streak_bonus: int = 50
    max_transfer: int = 100_000
    start_coins: int = 100
    transfer_fee_percent: int = 2

    def owner_ids(self) -> list[int]:
        """Owner + manually promoted bot admins (global, not group scoped)."""
        ids = [self.owner_id] if self.owner_id else []
        for admin in self.admin_ids:
            if admin not in ids:
                ids.append(admin)
        return ids

    def ensure_dirs(self) -> None:
        for path in (Path(self.database_path).parent, Path(self.backup_dir)):
            try:
                path.mkdir(parents=True, exist_ok=True)
            except OSError:
                pass


def build_config() -> Config:
    db_path = _s("DATABASE_PATH", "") or str(BASE_DIR / "data" / "bmt_ultimate.db")
    return Config(
        bot_token=_s("BOT_TOKEN", ""),
        owner_id=_i("OWNER_ID", 0),
        database_path=db_path,
        text_ai_api=_s("TEXT_AI_API", "https://text.pollinations.ai/apni+ekta+honda"),
        image_ai_api=_s("IMAGE_AI_API", "https://image.pollinations.ai/prompt/"),
        ai_model=_s("AI_MODEL", "openai"),
        image_model=_s("IMAGE_MODEL", "flux"),
        image_width=_i("IMAGE_WIDTH", 1024),
        image_height=_i("IMAGE_HEIGHT", 1024),
        ai_timeout=_i("AI_TIMEOUT", 90),
        ai_context_messages=_i("AI_CONTEXT_MESSAGES", 8),
        admin_ids=_int_list("ADMIN_IDS"),
        support_username=_s("SUPPORT_USERNAME", "").lstrip("@"),
        public_group=_s("PUBLIC_GROUP", "").lstrip("@"),
        log_channel=_s("LOG_CHANNEL", ""),
        log_level=_s("LOG_LEVEL", "INFO").upper(),
        maintenance_mode=_b("MAINTENANCE_MODE", False),
        request_timeout=_i("REQUEST_TIMEOUT", 30),
        backup_dir=_s("BACKUP_DIR", "") or str(BASE_DIR / "data" / "backups"),
        max_backups=_i("MAX_BACKUPS", 5),
        rate_limit_seconds=float(_s("RATE_LIMIT_SECONDS", "0.6")),
        daily_reward=_i("DAILY_REWARD", 250),
        daily_streak_bonus=_i("DAILY_STREAK_BONUS", 50),
        max_transfer=_i("MAX_TRANSFER", 100000),
        start_coins=_i("START_COINS", 100),
        transfer_fee_percent=_i("TRANSFER_FEE_PERCENT", 2),
    )


CFG = build_config()
