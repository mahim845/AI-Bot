"""
Moderation commands for BMT ULTIMATE AI.

Every command supports reply-based targeting as well as numeric user ids and
validates: the actor must be an admin (or the owner), the target must not be
the owner/another admin, and the bot must hold the required permission.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from telegram import ChatPermissions, Update
from telegram.error import BadRequest, Forbidden, TelegramError
from telegram.ext import Application, CommandHandler, ContextTypes

from utils.helpers import (
    display_name,
    esc,
    fmt_dt,
    fmt_number,
    get_db,
    guard,
    log_action,
    parse_int,
    safe_reply,
    user_mention,
)
from utils.language import t
from utils.permissions import (
    RIGHT_LABELS,
    can_moderate,
    moderation_right_for,
    resolve_target,
)

log = logging.getLogger("bmt.moderation")

MUTE_PERMS = ChatPermissions(
    can_send_messages=False,
    can_send_audios=False,
    can_send_documents=False,
    can_send_photos=False,
    can_send_videos=False,
    can_send_video_notes=False,
    can_send_voice_notes=False,
    can_send_polls=False,
    can_send_other_messages=False,
    can_add_web_page_previews=False,
    can_change_info=False,
    can_invite_users=False,
    can_pin_messages=False,
    can_manage_topics=False,
)

UNMUTE_PERMS = ChatPermissions(
    can_send_messages=True,
    can_send_audios=True,
    can_send_documents=True,
    can_send_photos=True,
    can_send_videos=True,
    can_send_video_notes=True,
    can_send_voice_notes=True,
    can_send_polls=True,
    can_send_other_messages=True,
    can_add_web_page_previews=True,
    can_change_info=True,
    can_invite_users=True,
    can_pin_messages=True,
    can_manage_topics=True,
)

RESTRICT_PERMS = ChatPermissions(
    can_send_messages=True,
    can_send_audios=True,
    can_send_documents=True,
    can_send_photos=True,
    can_send_videos=True,
    can_send_video_notes=True,
    can_send_voice_notes=True,
    can_send_polls=True,
    can_send_other_messages=True,
    can_add_web_page_previews=True,
    can_change_info=False,
    can_invite_users=False,
    can_pin_messages=False,
    can_manage_topics=False,
)

PROMOTE_PERMS = ChatPermissions(
    can_send_messages=True,
    can_change_info=False,
    can_invite_users=True,
    can_pin_messages=True,
    can_manage_topics=False,
)


async def _require_group(update: Update, context: ContextTypes.DEFAULT_TYPE, lang: str) -> bool:
    chat = update.effective_chat
    if chat is None or chat.type not in ("group", "supergroup"):
        await safe_reply(update, t("err_group_only", lang))
        return False
    return True


def _used_first_arg(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """True when args[0] was consumed as the target user."""
    message = update.effective_message
    if message is not None and message.reply_to_message is not None:
        return False
    return bool(context.args)


def _minutes_arg(update: Update, context: ContextTypes.DEFAULT_TYPE, default: int) -> int:
    """Read the minutes/duration argument, honouring the consumed target arg."""
    args = list(context.args or [])
    index = 1 if _used_first_arg(update, context) else 0
    if len(args) > index:
        try:
            value = int(str(args[index]).strip())
            if value > 0:
                return value
        except (TypeError, ValueError):
            pass
    return default


def _until_timestamp(minutes: int) -> int:
    return int((datetime.now(timezone.utc) + timedelta(minutes=minutes)).timestamp())


async def _check_action_right(
    update: Update, context: ContextTypes.DEFAULT_TYPE, row: dict, action: str
) -> bool:
    """Ensure the bot holds the Telegram right needed for ``action``."""
    right = moderation_right_for(action)
    if not right:
        return True
    from utils.permissions import bot_rights

    lang = row.get("language") or "en"
    rights = await bot_rights(context.bot, update.effective_chat.id)
    if rights.get(right):
        return True
    label = RIGHT_LABELS.get(right, (right, right))
    text = label[1] if lang == "bn" else label[0]
    await safe_reply(update, t("err_bot_rights", lang, right=text))
    return False


async def _target_or_error(
    update: Update, context: ContextTypes.DEFAULT_TYPE, row: dict
) -> Optional[Any]:
    """Resolve the moderation target or answer with the proper error."""
    target, error = await resolve_target(update, context, context.args or [])
    if target is None:
        lang = row.get("language") or "en"
        await safe_reply(update, t(error or "err_user_not_found", lang))
        return None
    return target


async def _guard_action(
    update: Update, context: ContextTypes.DEFAULT_TYPE, row: dict, action: str
) -> Optional[Any]:
    """Full permission chain for a moderation action. Returns the target or None."""
    lang = row.get("language") or "en"
    chat_id = update.effective_chat.id
    actor_id = update.effective_user.id

    target = await _target_or_error(update, context, row)
    if target is None:
        return None

    ok, reason = await can_moderate(context.bot, chat_id, actor_id, int(target.id))
    if not ok:
        if reason == "err_bot_rights":
            await safe_reply(update, t("err_bot_rights", lang, right="moderate members"))
        else:
            await safe_reply(update, t(reason, lang))
        return None

    if not await _check_action_right(update, context, row, action):
        return None
    return target


# --------------------------------------------------------------------- ban
async def ban_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    target = await _guard_action(update, context, row, "ban")
    if target is None:
        return
    try:
        await context.bot.ban_chat_member(update.effective_chat.id, int(target.id))
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("err_generic", lang) + f"\n<code>{esc(exc)}</code>")
        await log_action(context, "error", "ban", update.effective_chat.id, update.effective_user.id, str(exc))
        return
    await safe_reply(update, t("mod_ban_done", lang, name=display_name(target)))
    await log_action(
        context, "ban", "ban", update.effective_chat.id, update.effective_user.id,
        f"target={target.id} by={update.effective_user.id}",
    )


async def unban_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    target = await _target_or_error(update, context, row)
    if target is None:
        return
    try:
        await context.bot.unban_chat_member(
            update.effective_chat.id, int(target.id), only_if_banned=False
        )
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("err_generic", lang) + f"\n<code>{esc(exc)}</code>")
        return
    await safe_reply(update, t("mod_unban_done", lang, name=display_name(target)))
    await log_action(
        context, "ban", "unban", update.effective_chat.id, update.effective_user.id, f"target={target.id}"
    )


# -------------------------------------------------------------------- mute
async def mute_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    target = await _guard_action(update, context, row, "mute")
    if target is None:
        return

    minutes = _minutes_arg(update, context, 1440)
    until = _until_timestamp(minutes) if minutes > 0 else None
    suffix = ""
    if minutes > 0:
        suffix = f" for {minutes}m" if lang == "en" else f" {minutes} মিনিটের জন্য"

    try:
        await context.bot.restrict_chat_member(
            update.effective_chat.id, int(target.id), permissions=MUTE_PERMS, until_date=until
        )
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("err_generic", lang) + f"\n<code>{esc(exc)}</code>")
        return
    await safe_reply(update, t("mod_mute_done", lang, name=display_name(target), muted_for=suffix))
    await log_action(
        context, "ban", "mute", update.effective_chat.id, update.effective_user.id,
        f"target={target.id} minutes={minutes}",
    )


async def unmute_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    target = await _guard_action(update, context, row, "unmute")
    if target is None:
        return
    try:
        await context.bot.restrict_chat_member(
            update.effective_chat.id, int(target.id), permissions=UNMUTE_PERMS
        )
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("err_generic", lang) + f"\n<code>{esc(exc)}</code>")
        return
    await safe_reply(update, t("mod_unmute_done", lang, name=display_name(target)))
    await log_action(
        context, "ban", "unmute", update.effective_chat.id, update.effective_user.id, f"target={target.id}"
    )


async def kick_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    target = await _guard_action(update, context, row, "kick")
    if target is None:
        return
    try:
        await context.bot.ban_chat_member(update.effective_chat.id, int(target.id))
        await context.bot.unban_chat_member(
            update.effective_chat.id, int(target.id), only_if_banned=False
        )
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("err_generic", lang) + f"\n<code>{esc(exc)}</code>")
        return
    await safe_reply(update, t("mod_kick_done", lang, name=display_name(target)))
    await log_action(
        context, "ban", "kick", update.effective_chat.id, update.effective_user.id, f"target={target.id}"
    )


async def restrict_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    target = await _guard_action(update, context, row, "restrict")
    if target is None:
        return
    minutes = _minutes_arg(update, context, 60)
    until = _until_timestamp(minutes)
    suffix = f" for {minutes}m" if lang == "en" else f" {minutes} মিনিটের জন্য"
    try:
        await context.bot.restrict_chat_member(
            update.effective_chat.id, int(target.id), permissions=RESTRICT_PERMS, until_date=until
        )
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("err_generic", lang) + f"\n<code>{esc(exc)}</code>")
        return
    await safe_reply(update, t("mod_restrict_done", lang, name=display_name(target), muted_for=suffix))
    await log_action(
        context, "ban", "restrict", update.effective_chat.id, update.effective_user.id,
        f"target={target.id} minutes={minutes}",
    )


# ------------------------------------------------------------------ warning
async def warn_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    target = await _guard_action(update, context, row, "warn")
    if target is None:
        return

    args = list(context.args or [])
    start = 1 if _used_first_arg(update, context) else 0
    reason = " ".join(args[start:]).strip()
    if not reason:
        reason = "No reason given"

    db = get_db(context)
    await db.add_warning(update.effective_chat.id, int(target.id), reason, update.effective_user.id)
    count = await db.warning_count(update.effective_chat.id, int(target.id))
    threshold = int(await db.get_setting("warn_threshold", "3"))
    await safe_reply(
        update,
        t("mod_warn_done", lang, name=display_name(target), count=count, threshold=threshold, reason=esc(reason)),
    )
    await log_action(
        context, "warn", "warn", update.effective_chat.id, update.effective_user.id,
        f"target={target.id} count={count}",
    )

    if count >= threshold:
        minutes = int(await db.get_setting("mute_duration_minutes", "1440"))
        until = _until_timestamp(minutes)
        try:
            await context.bot.restrict_chat_member(
                update.effective_chat.id, int(target.id), permissions=MUTE_PERMS, until_date=until
            )
            duration = f"{minutes}m" if lang == "en" else f"{minutes} মিনিট"
            await safe_reply(update, t("mod_warn_threshold", lang, name=display_name(target), duration=duration))
        except (BadRequest, Forbidden, TelegramError):
            pass
        await db.reset_warnings(update.effective_chat.id, int(target.id))


async def warnings_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    target = await _target_or_error(update, context, row)
    if target is None:
        return
    db = get_db(context)
    items = await db.warnings(update.effective_chat.id, int(target.id))
    if not items:
        await safe_reply(update, t("mod_no_warnings", lang, name=display_name(target)))
        return
    lines = [
        f"• {fmt_dt(item.get('created_at'), lang)} — {esc(item.get('reason') or '—')}" for item in items[:10]
    ]
    await safe_reply(
        update,
        t("mod_warnings_text", lang, name=display_name(target), count=len(items), list="\n".join(lines)),
    )


async def resetwarn_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    target = await _target_or_error(update, context, row)
    if target is None:
        return
    db = get_db(context)
    count = await db.reset_warnings(update.effective_chat.id, int(target.id))
    await safe_reply(update, t("mod_reset_warn", lang, name=display_name(target), count=count))
    await log_action(
        context, "warn", "resetwarn", update.effective_chat.id, update.effective_user.id, f"target={target.id}"
    )


# ------------------------------------------------------------------- purge
async def purge_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    from utils.permissions import is_chat_admin

    if not await is_chat_admin(context.bot, update.effective_chat.id, update.effective_user.id):
        await safe_reply(update, t("err_admin_only", lang))
        return
    if not await _check_action_right(update, context, row, "purge"):
        return

    message = update.effective_message
    amount = parse_int(context.args or [], 0)
    if amount is None and message is not None and message.reply_to_message is not None:
        amount = 0
    if amount is None:
        amount = 10
    amount = max(1, min(amount, 200))

    deleted = 0
    try:
        if message is not None and message.reply_to_message is not None:
            target_id = message.reply_to_message.message_id
            for message_id in range(target_id, target_id + amount + 1):
                try:
                    await context.bot.delete_message(update.effective_chat.id, message_id)
                    deleted += 1
                except (BadRequest, TelegramError):
                    continue
        else:
            for message_id in range(message.message_id - amount, message.message_id):
                if message_id <= 0:
                    continue
                try:
                    await context.bot.delete_message(update.effective_chat.id, message_id)
                    deleted += 1
                except (BadRequest, TelegramError):
                    continue
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("err_generic", lang) + f"\n<code>{esc(exc)}</code>")
        return

    await safe_reply(update, t("mod_purge_done", lang, count=deleted))
    await log_action(
        context, "info", "purge", update.effective_chat.id, update.effective_user.id, f"deleted={deleted}"
    )


# --------------------------------------------------------------------- pin
async def pin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    from utils.permissions import is_chat_admin

    if not await is_chat_admin(context.bot, update.effective_chat.id, update.effective_user.id):
        await safe_reply(update, t("err_admin_only", lang))
        return
    if not await _check_action_right(update, context, row, "pin"):
        return
    message = update.effective_message
    if message is None or message.reply_to_message is None:
        await safe_reply(update, t("err_no_reply", lang))
        return
    try:
        await context.bot.pin_chat_message(
            update.effective_chat.id, message.reply_to_message.message_id, disable_notification=True
        )
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("err_generic", lang) + f"\n<code>{esc(exc)}</code>")
        return
    await safe_reply(update, t("mod_pin_done", lang))
    await log_action(context, "info", "pin", update.effective_chat.id, update.effective_user.id)


async def unpin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    from utils.permissions import is_chat_admin

    if not await is_chat_admin(context.bot, update.effective_chat.id, update.effective_user.id):
        await safe_reply(update, t("err_admin_only", lang))
        return
    if not await _check_action_right(update, context, row, "unpin"):
        return
    message = update.effective_message
    try:
        if message is not None and message.reply_to_message is not None:
            await context.bot.unpin_chat_message(
                update.effective_chat.id, message.reply_to_message.message_id
            )
        else:
            await context.bot.unpin_chat_message(update.effective_chat.id)
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("err_generic", lang) + f"\n<code>{esc(exc)}</code>")
        return
    await safe_reply(update, t("mod_unpin_done", lang))
    await log_action(context, "info", "unpin", update.effective_chat.id, update.effective_user.id)


# ------------------------------------------------------------ promote/demote
async def promote_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    target = await _guard_action(update, context, row, "promote")
    if target is None:
        return
    try:
        await context.bot.promote_chat_member(
            update.effective_chat.id,
            int(target.id),
            can_post_messages=True,
            can_delete_messages=True,
            can_restrict_members=True,
            can_invite_users=True,
            can_pin_messages=True,
            can_manage_chat=False,
            can_change_info=False,
            can_promote_members=False,
            is_anonymous=False,
        )
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("err_generic", lang) + f"\n<code>{esc(exc)}</code>")
        return
    await safe_reply(update, t("mod_promote_done", lang, name=display_name(target)))
    await log_action(
        context, "info", "promote", update.effective_chat.id, update.effective_user.id, f"target={target.id}"
    )


async def demote_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_group(update, context, lang):
        return
    target = await _guard_action(update, context, row, "demote")
    if target is None:
        return
    try:
        await context.bot.promote_chat_member(
            update.effective_chat.id,
            int(target.id),
            can_post_messages=False,
            can_delete_messages=False,
            can_restrict_members=False,
            can_invite_users=False,
            can_pin_messages=False,
            can_manage_chat=False,
            can_change_info=False,
            can_promote_members=False,
            is_anonymous=False,
        )
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("err_generic", lang) + f"\n<code>{esc(exc)}</code>")
        return
    await safe_reply(update, t("mod_demote_done", lang, name=display_name(target)))
    await log_action(
        context, "info", "demote", update.effective_chat.id, update.effective_user.id, f"target={target.id}"
    )


# ------------------------------------------------------------- id and info
async def id_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    chat = update.effective_chat
    user = update.effective_user
    message = update.effective_message
    replied = message.reply_to_message.from_user if (message and message.reply_to_message) else None
    subject = replied or user
    await safe_reply(
        update,
        (
            "🆔 <b>Identifiers</b>\n"
            f"👤 User: <code>{subject.id}</code>\n"
            f"💬 Chat: <code>{chat.id}</code>\n"
            f"📛 Name: {esc(display_name(subject))}\n"
            f"🔗 Username: {('@' + subject.username) if getattr(subject, 'username', None) else '—'}"
        ),
    )


async def info_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /info — detailed information about a user."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    message = update.effective_message
    target = None
    if message is not None and message.reply_to_message is not None:
        target = message.reply_to_message.from_user
    elif context.args:
        try:
            target = await context.bot.get_chat(update.effective_chat.id, context.args[0].lstrip("@"))
        except (BadRequest, TelegramError):
            target = None
    if target is None:
        target = update.effective_user
    if target is None:
        await safe_reply(update, t("err_user_not_found", lang))
        return

    db = get_db(context)
    record = await db.get_user(int(target.id))
    if record is None:
        record = await db.ensure_user(target)
    economy = await db.get_economy(int(record["id"]))
    warnings = 0
    if update.effective_chat and update.effective_chat.type in ("group", "supergroup"):
        warnings = await db.warning_count(update.effective_chat.id, int(target.id))

    await safe_reply(
        update,
        (
            f"🪪 <b>{esc(display_name(target))}</b>\n"
            f"🆔 ID: <code>{target.id}</code>\n"
            f"🔗 Username: {('@' + target.username) if getattr(target, 'username', None) else '—'}\n"
            f"🏅 Level: <b>{economy.get('level', 1)}</b>\n"
            f"⭐ XP: <b>{fmt_number(economy.get('xp', 0), lang)}</b>\n"
            f"🪙 Coins: <b>{fmt_number(economy.get('coins', 0), lang)}</b>\n"
            f"⚠️ Warnings: <b>{warnings}</b>\n"
            f"📅 Joined BMT: <b>{fmt_dt(record.get('created_at'), lang)}</b>\n"
            f"🕒 Last seen: <b>{fmt_dt(record.get('last_seen'), lang)}</b>"
        ),
    )


def register(app: Application) -> None:
    """Register the moderation handlers."""
    app.add_handler(CommandHandler("ban", ban_command))
    app.add_handler(CommandHandler("unban", unban_command))
    app.add_handler(CommandHandler("mute", mute_command))
    app.add_handler(CommandHandler("unmute", unmute_command))
    app.add_handler(CommandHandler("kick", kick_command))
    app.add_handler(CommandHandler("restrict", restrict_command))
    app.add_handler(CommandHandler("warn", warn_command))
    app.add_handler(CommandHandler("warnings", warnings_command))
    app.add_handler(CommandHandler("resetwarn", resetwarn_command))
    app.add_handler(CommandHandler("purge", purge_command))
    app.add_handler(CommandHandler("pin", pin_command))
    app.add_handler(CommandHandler("unpin", unpin_command))
    app.add_handler(CommandHandler("promote", promote_command))
    app.add_handler(CommandHandler("demote", demote_command))
    app.add_handler(CommandHandler("id", id_command))
    app.add_handler(CommandHandler("info", info_command))
