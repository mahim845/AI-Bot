"""Permission and privilege checks for BMT ULTIMATE AI."""

from __future__ import annotations

import logging
from typing import Any, Optional, Tuple

from telegram import Bot
from telegram.error import BadRequest, TelegramError

from config import CFG

log = logging.getLogger("bmt.permissions")

ADMIN_STATUSES = ("administrator", "creator")


def is_owner(user_id: Optional[int]) -> bool:
    """True only for the single configured OWNER_ID."""
    if not user_id or not CFG.owner_id:
        return False
    return int(user_id) == int(CFG.owner_id)


def is_bot_admin(user_id: Optional[int]) -> bool:
    """True for the owner and any extra bot admins from ADMIN_IDS."""
    if not user_id:
        return False
    return int(user_id) in CFG.owner_ids()


async def get_member(bot: Bot, chat_id: int, user_id: int) -> Optional[Any]:
    """Fetch a chat member, returning ``None`` when Telegram refuses."""
    try:
        return await bot.get_chat_member(chat_id, int(user_id))
    except (BadRequest, TelegramError) as exc:
        log.debug("get_chat_member(%s, %s) failed: %s", chat_id, user_id, exc)
        return None


async def is_chat_admin(bot: Bot, chat_id: int, user_id: int) -> bool:
    """True when the user is an administrator/creator of the chat."""
    if is_bot_admin(user_id):
        return True
    member = await get_member(bot, chat_id, user_id)
    return bool(member and member.status in ADMIN_STATUSES)


async def bot_rights(bot: Bot, chat_id: int) -> dict:
    """Return the bot's own admin rights inside a chat."""
    me = await bot.get_me()
    member = await get_member(bot, chat_id, me.id)
    if member is None:
        return {"status": "none"}
    rights = {
        "status": member.status,
        "can_delete_messages": bool(getattr(member, "can_delete_messages", False)),
        "can_restrict_members": bool(getattr(member, "can_restrict_members", False)),
        "can_pin_messages": bool(getattr(member, "can_pin_messages", False)),
        "can_promote_members": bool(getattr(member, "can_promote_members", False)),
        "can_change_info": bool(getattr(member, "can_change_info", False)),
        "can_invite_users": bool(getattr(member, "can_invite_users", False)),
        "can_manage_chat": bool(getattr(member, "can_manage_chat", False)),
    }
    return rights


async def has_right(bot: Bot, chat_id: int, right: str) -> bool:
    """Check one specific bot right inside a chat."""
    rights = await bot_rights(bot, chat_id)
    return bool(rights.get(right))


RIGHT_LABELS = {
    "can_delete_messages": ("delete messages", "মেসেজ মুছে ফেলার"),
    "can_restrict_members": ("restrict members", "সদস্যদের রেস্ট্রিক্ট করার"),
    "can_pin_messages": ("pin messages", "মেসেজ পিন করার"),
    "can_promote_members": ("promote members", "সদস্যদের প্রমোট করার"),
    "can_change_info": ("change group info", "গ্রুপ তথ্য পরিবর্তনের"),
    "can_invite_users": ("invite users", "ইউজার ইনভাইট করার"),
    "can_manage_chat": ("manage chat", "চ্যাট ম্যানেজ করার"),
}


async def can_moderate(
    bot: Bot, chat_id: int, actor_id: int, target_id: int
) -> Tuple[bool, Optional[str]]:
    """
    Validate that ``actor_id`` may moderate ``target_id`` in ``chat_id``.

    Returns ``(True, None)`` when the action is allowed, otherwise
    ``(False, reason_key)`` where ``reason_key`` is a key of
    :mod:`utils.language.STRINGS`.
    """
    me = await bot.get_me()
    target_id = int(target_id)
    actor_id = int(actor_id)

    if target_id == int(me.id):
        return False, "mod_bot"
    if CFG.owner_id and target_id == int(CFG.owner_id):
        return False, "mod_bot"
    if target_id == actor_id:
        return False, "mod_self"

    actor_member = await get_member(bot, chat_id, actor_id)
    if not actor_member or actor_member.status not in ADMIN_STATUSES:
        if not is_bot_admin(actor_id):
            return False, "err_admin_only"

    target_member = await get_member(bot, chat_id, target_id)
    if target_member is None:
        return False, "err_no_target"
    if target_member.status == "creator":
        return False, "mod_protected"
    if target_member.status == "administrator" and not is_owner(actor_id):
        return False, "mod_target_admin"

    bot_member = await get_member(bot, chat_id, me.id)
    if bot_member is None or bot_member.status != "administrator":
        return False, "err_bot_rights"

    return True, None


async def can_change_group_settings(bot: Bot, chat_id: int, actor_id: int) -> Tuple[bool, Optional[str]]:
    """Validate an admin who wants to change group settings."""
    member = await get_member(bot, chat_id, actor_id)
    if not member or member.status not in ADMIN_STATUSES:
        if not is_bot_admin(actor_id):
            return False, "err_admin_only"
    rights = await bot_rights(bot, chat_id)
    if rights.get("status") != "administrator":
        return False, "err_bot_rights"
    return True, None


async def resolve_target(
    update: Any, context: Any, args: Optional[list[str]] = None
) -> Tuple[Optional[Any], Optional[str]]:
    """
    Resolve the moderation target from a reply or from command arguments.

    Returns ``(user_like, error_key)`` where ``user_like`` exposes ``id``,
    ``first_name`` and ``username``.
    """
    args = args or []
    message = update.effective_message
    if message is not None and message.reply_to_message is not None:
        reply_user = message.reply_to_message.from_user
        if reply_user is not None:
            return reply_user, None

    if args:
        raw = str(args[0]).strip()
        chat_id = update.effective_chat.id
        try:
            if raw.lstrip("-").isdigit():
                candidate = await context.bot.get_chat(chat_id, int(raw))
            else:
                candidate = await context.bot.get_chat(chat_id, raw.lstrip("@"))
        except (BadRequest, TelegramError) as exc:
            log.debug("resolve_target failed: %s", exc)
            return None, "err_user_not_found"
        if candidate is None:
            return None, "err_user_not_found"
        return candidate, None

    return None, "err_no_reply"


def moderation_right_for(action: str) -> Optional[str]:
    """Which bot right an action needs."""
    return {
        "ban": "can_restrict_members",
        "unban": "can_restrict_members",
        "mute": "can_restrict_members",
        "unmute": "can_restrict_members",
        "kick": "can_restrict_members",
        "restrict": "can_restrict_members",
        "promote": "can_promote_members",
        "demote": "can_promote_members",
        "purge": "can_delete_messages",
        "delete": "can_delete_messages",
        "pin": "can_pin_messages",
        "unpin": "can_pin_messages",
        "settings": "can_change_info",
        "invite": "can_invite_users",
    }.get(action)
