"""Shared helper utilities for BMT ULTIMATE AI."""

from __future__ import annotations

import html
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from telegram import Update
from telegram.constants import ParseMode
from telegram.error import BadRequest, Forbidden, RetryAfter, TelegramError
from telegram.ext import ContextTypes

from utils.language import t

log = logging.getLogger("bmt.helpers")

LINK_RE = re.compile(r"(https?://\S+|www\.\S+|\bt\.me/\S+|\b\S+\.(com|net|org|xyz|top|vip|bd|info)\b\S*)", re.IGNORECASE)


# --------------------------------------------------------------- app context
def get_db(context: ContextTypes.DEFAULT_TYPE):
    """Return the shared :class:`Database` instance."""
    return context.bot_data["db"]


def get_cfg(context: ContextTypes.DEFAULT_TYPE):
    """Return the shared :class:`Config` instance."""
    return context.bot_data["cfg"]


def get_ai(context: ContextTypes.DEFAULT_TYPE):
    """Return the shared AI service bundle."""
    return context.bot_data["ai"]


# ---------------------------------------------------------------- formatting
def esc(text: Any) -> str:
    """HTML-escape dynamic text so Telegram markup never breaks."""
    return html.escape(str(text if text is not None else ""), quote=False)


def fmt_number(value: Any, lang: str = "en") -> str:
    """Format an integer; Bangla uses the lakh/crore grouping."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        return str(value)
    sign = "-" if number < 0 else ""
    number = abs(number)
    if lang == "bn":
        text = str(number)
        if len(text) > 3:
            head = text[:-3]
            tail = text[-3:]
            parts = []
            while len(head) > 2:
                parts.insert(0, head[-2:])
                head = head[:-2]
            if head:
                parts.insert(0, head)
            text = ",".join(parts) + "," + tail
        return sign + text
    return sign + f"{number:,}"


def fmt_dt(value: Any, lang: str = "en") -> str:
    """Render a SQLite datetime string as a readable timestamp."""
    if not value:
        return "—"
    text = str(value)
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(text, fmt)
        except ValueError:
            continue
        if lang == "bn":
            return parsed.strftime("%d-%m-%Y %I:%M %p").replace("AM", "AM").replace("PM", "PM")
        return parsed.strftime("%d-%m-%Y %I:%M %p")
    return text


def fmt_duration(seconds: float, lang: str = "en") -> str:
    """Human readable duration."""
    seconds = int(max(0, seconds))
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    if lang == "bn":
        parts = []
        if days:
            parts.append(f"{days} দিন")
        if hours:
            parts.append(f"{hours} ঘণ্টা")
        if minutes and not days:
            parts.append(f"{minutes} মিনিট")
        if secs and not days and not hours:
            parts.append(f"{secs} সেকেন্ড")
        return " ".join(parts) if parts else "0 সেকেন্ড"
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    if secs or not parts:
        parts.append(f"{secs}s")
    return " ".join(parts)


def time_until(target: Optional[datetime]) -> str:
    if target is None:
        return "—"
    now = datetime.now(timezone.utc)
    if target.tzinfo is None:
        target = target.replace(tzinfo=timezone.utc)
    delta = target - now
    if delta.total_seconds() <= 0:
        return "now"
    return fmt_duration(delta.total_seconds())


def progress_bar(current: int, total: int, width: int = 12) -> str:
    """ASCII progress bar, e.g. ``[████░░░░░░] 40%``."""
    total = max(1, int(total))
    current = max(0, min(int(current), total))
    filled = int(width * current / total)
    return "[" + "█" * filled + "░" * (width - filled) + f"] {int(100 * current / total)}%"


def chunk_text(text: str, limit: int = 4000) -> list[str]:
    """Split a long message into Telegram-safe chunks on paragraph bounds."""
    text = text or ""
    if len(text) <= limit:
        return [text]
    chunks: list[str] = []
    buffer = ""
    for paragraph in text.split("\n\n"):
        candidate = paragraph if not buffer else buffer + "\n\n" + paragraph
        if len(candidate) <= limit:
            buffer = candidate
            continue
        if buffer:
            chunks.append(buffer)
            buffer = ""
        while len(paragraph) > limit:
            cut = paragraph.rfind(" ", 0, limit)
            if cut <= 0:
                cut = limit
            chunks.append(paragraph[:cut])
            paragraph = paragraph[cut:].lstrip()
        buffer = paragraph
    if buffer:
        chunks.append(buffer)
    return chunks or [text[:limit]]


def truncate(text: str, limit: int = 120) -> str:
    text = str(text or "")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def display_name(user: Any) -> str:
    """Best-effort human readable name for a Telegram user/chat."""
    if user is None:
        return "Unknown"
    name = " ".join(
        part
        for part in (
            getattr(user, "first_name", "") or "",
            getattr(user, "last_name", "") or "",
        )
        if part
    ).strip()
    if not name:
        name = getattr(user, "title", "") or getattr(user, "full_name", "") or ""
    if not name:
        username = getattr(user, "username", None)
        name = f"@{username}" if username else str(getattr(user, "id", "Unknown"))
    return name


def user_mention(user: Any, lang: str = "en") -> str:
    """HTML mention when possible, otherwise a bold escaped name."""
    name = display_name(user)
    user_id = getattr(user, "id", None)
    if user_id:
        return f'<a href="tg://user?id={user_id}">{esc(name)}</a>'
    return f"<b>{esc(name)}</b>"


def contains_link(text: Optional[str]) -> bool:
    return bool(text) and bool(LINK_RE.search(text))


# ------------------------------------------------------------------ sending
async def safe_reply(update: Update, text: str, **kwargs: Any) -> Any:
    """Reply to an update, converting Telegram errors into log entries."""
    kwargs.setdefault("parse_mode", ParseMode.HTML)
    kwargs.setdefault("disable_web_page_preview", True)
    try:
        if update.effective_message:
            return await update.effective_message.reply_text(text, **kwargs)
        if update.callback_query:
            return await update.callback_query.edit_message_text(text, **kwargs)
    except RetryAfter as exc:
        log.warning("Flood wait: %s", exc.retry_after)
        await asyncio_sleep(exc.retry_after)
        try:
            if update.effective_message:
                return await update.effective_message.reply_text(text, **kwargs)
        except TelegramError:
            return None
    except BadRequest as exc:
        log.warning("BadRequest while replying: %s", exc)
        try:
            if update.effective_message:
                return await update.effective_message.reply_text(
                    str(text)[:1000], parse_mode=None
                )
        except TelegramError:
            return None
    except Forbidden as exc:
        log.warning("Forbidden while replying: %s", exc)
    except TelegramError as exc:
        log.warning("Telegram error while replying: %s", exc)
    return None


async def safe_edit(update: Update, text: str, **kwargs: Any) -> Any:
    """Edit the message behind a callback query, ignoring 'not modified'."""
    kwargs.setdefault("parse_mode", ParseMode.HTML)
    kwargs.setdefault("disable_web_page_preview", True)
    query = update.callback_query
    if query is None:
        return None
    try:
        return await query.edit_message_text(text, **kwargs)
    except BadRequest as exc:
        if "not modified" in str(exc).lower():
            return None
        log.warning("BadRequest while editing: %s", exc)
    except TelegramError as exc:
        log.warning("Telegram error while editing: %s", exc)
    return None


async def safe_answer(update: Update, text: str = "", show_alert: bool = False) -> None:
    """Answer a callback query (never raises)."""
    query = update.callback_query
    if query is None:
        return
    try:
        await query.answer(text if show_alert else None, show_alert=show_alert)
    except TelegramError as exc:
        log.debug("Failed to answer callback: %s", exc)


async def asyncio_sleep(seconds: float) -> None:
    """Small indirection so sleeps are easy to patch in tests."""
    import asyncio

    await asyncio.sleep(seconds)


async def schedule_delete(context: ContextTypes.DEFAULT_TYPE, chat_id: int, message_id: int, delay: int) -> None:
    """Schedule auto-deletion of a message via the job queue."""
    if delay <= 0:
        return
    job_queue = getattr(context, "job_queue", None)
    if job_queue is None:
        return

    async def _delete(job_context: ContextTypes.DEFAULT_TYPE) -> None:
        try:
            await job_context.bot.delete_message(chat_id=chat_id, message_id=message_id)
        except (BadRequest, Forbidden, TelegramError):
            pass

    job_queue.run_once(_delete, delay, name=f"autodelete:{chat_id}:{message_id}")


async def log_action(
    context: ContextTypes.DEFAULT_TYPE,
    level: str,
    action: str,
    chat_id: Optional[int] = None,
    user_id: Optional[int] = None,
    details: str = "",
) -> None:
    """Persist an activity log row."""
    try:
        db = get_db(context)
        await db.add_log(level, action, chat_id, user_id, details)
    except Exception as exc:  # pragma: no cover - logging must never break a handler
        log.debug("Failed to write log row: %s", exc)


def parse_duration(args: list[str]) -> Optional[int]:
    """Parse ``30s`` / ``5m`` / ``2h`` / ``1d`` into seconds."""
    if not args:
        return None
    raw = str(args[0]).strip().lower()
    match = re.fullmatch(r"(\d+)\s*([smhd]?)", raw)
    if not match:
        return None
    value = int(match.group(1))
    unit = match.group(2) or "s"
    factor = {"s": 1, "m": 60, "h": 3600, "d": 86400}[unit]
    return value * factor


def parse_int(args: list[str], index: int = 0) -> Optional[int]:
    """Parse a positive integer argument."""
    if len(args) <= index:
        return None
    try:
        value = int(str(args[index]).strip())
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def plus_minutes(minutes: int) -> datetime:
    return datetime.now(timezone.utc) + timedelta(minutes=minutes)


# ------------------------------------------------------------------ guards
async def ensure_profile(update: Update, context: ContextTypes.DEFAULT_TYPE) -> dict:
    """Register/refresh the calling user in the database."""
    user = update.effective_user
    if user is None:
        return {}
    db = get_db(context)
    return await db.ensure_user(user)


async def guard(
    update: Update, context: ContextTypes.DEFAULT_TYPE, require_owner: bool = False
) -> Optional[dict]:
    """
    Common entry check for every handler.

    Returns the user row when the request may proceed, otherwise ``None``
    (a user-facing message has already been sent).
    """
    user = update.effective_user
    if user is None:
        return None

    db = get_db(context)
    row = await db.ensure_user(user)
    lang = row.get("language") or "en"

    if row.get("is_banned"):
        await safe_reply(
            update,
            t("user_banned_notice", lang, reason=row.get("ban_reason") or "—"),
        )
        return None

    from utils.permissions import is_owner

    if require_owner:
        if not is_owner(user.id):
            await safe_reply(update, t("err_owner_only", lang))
            return None
        return row

    # A group can be disabled by the bot owner from the control panel.
    chat = update.effective_chat
    if chat is not None and chat.type in ("group", "supergroup") and not is_owner(user.id):
        group = await db.get_group(chat.id)
        if group is not None and not int(group.get("is_active") or 0):
            await safe_reply(update, "🔕 This group is currently disabled by the bot owner.")
            return None

    cfg = get_cfg(context)
    maintenance = cfg.maintenance_mode or (await db.get_setting("maintenance", "off")) == "on"
    if maintenance and not is_owner(user.id):
        await safe_reply(update, t("maintenance_notice", lang))
        return None
    return row

