"""
Group management for BMT ULTIMATE AI.

Covers welcome/goodbye messages, rules, notes, the protection suite
(anti-link / anti-spam / anti-flood / anti-forward / word filter), CAPTCHA
verification, slow mode, auto delete, AFK and the group admin panel.
"""

from __future__ import annotations

import logging
import random
import time
from typing import Any, Optional

from telegram import Update
from telegram.constants import ParseMode
from telegram.error import BadRequest, Forbidden, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from keyboards.inline import admin_panel_kb, admin_toggle_kb, admin_value_kb
from utils import state
from utils.helpers import (
    display_name,
    esc,
    fmt_dt,
    get_db,
    guard,
    log_action,
    parse_duration,
    safe_answer,
    safe_edit,
    safe_reply,
    schedule_delete,
    truncate,
    user_mention,
)
from utils.language import t
from utils.permissions import is_chat_admin

log = logging.getLogger("bmt.group")

#: action -> (min_parts, max_parts) of the callback data this module serves.
ADMIN_ROUTES: dict[str, tuple[int, int]] = {
    "panel": (2, 2),
    "close": (2, 2),
    "antilink": (2, 2),
    "antispam": (2, 2),
    "antiflood": (2, 2),
    "antiforward": (2, 2),
    "captcha": (2, 2),
    "wordfilter": (2, 2),
    "slowmode": (2, 3),
    "autodelete": (2, 3),
    "rules": (2, 2),
    "notes": (2, 2),
    "welcome": (2, 2),
    "goodbye": (2, 2),
}

#: action -> (min_parts, max_parts) of the CAPTCHA callback data.
CAPTCHA_ROUTES: dict[str, tuple[int, int]] = {"captcha": (2, 2)}

TOGGLE_FIELDS = {
    "antilink": "anti_link",
    "antispam": "anti_spam",
    "antiflood": "anti_flood",
    "antiforward": "anti_forward",
    "captcha": "captcha",
    "wordfilter": "word_filter",
}

TOGGLE_LABELS = {
    "antilink": ("Anti-Link", "Anti-Link"),
    "antispam": ("Anti-Spam", "Anti-Spam"),
    "antiflood": ("Anti-Flood", "Anti-Flood"),
    "antiforward": ("Anti-Forward", "Anti-Forward"),
    "captcha": ("CAPTCHA", "CAPTCHA"),
    "wordfilter": ("Word Filter", "Word Filter"),
}


def render_template(template: str, mapping: dict) -> str:
    """Replace ``{placeholder}`` tokens inside a custom message."""
    result = template
    for key, value in mapping.items():
        result = result.replace("{" + key + "}", str(value))
    return result


def is_forwarded(message: Any) -> bool:
    """Detect forwarded messages across python-telegram-bot versions."""
    if getattr(message, "forward_origin", None) is not None:
        return True
    if getattr(message, "forward_from", None) is not None:
        return True
    if getattr(message, "forward_from_chat", None) is not None:
        return True
    return False


async def set_slow_mode(bot: Any, chat_id: int, seconds: int) -> None:
    """Set the group slow mode across python-telegram-bot versions.

    PTB >= 21.7 ships ``set_chat_slow_mode``; older releases only expose the raw
    Bot API method ``setChatSlowMode``.
    """
    for name in ("set_chat_slow_mode", "set_chat_slow_mode_delay"):
        setter = getattr(bot, name, None)
        if callable(setter):
            await setter(chat_id, seconds)
            return
    await bot.request.post(
        "setChatSlowMode",
        {"chat_id": chat_id, "slow_mode_delay": seconds},
    )


async def _require_admin(
    update: Update, context: ContextTypes.DEFAULT_TYPE, row: dict
) -> bool:
    """Check the actor is a group admin (or the bot owner)."""
    lang = row.get("language") or "en"
    chat = update.effective_chat
    user = update.effective_user
    if chat is None or chat.type not in ("group", "supergroup"):
        await safe_reply(update, t("err_group_only", lang))
        return False
    if user is None:
        return False
    if not await is_chat_admin(context.bot, chat.id, user.id):
        await safe_reply(update, t("err_admin_only", lang))
        return False
    return True


# ------------------------------------------------------------------ welcome
async def on_new_members(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Greet new members and start the CAPTCHA challenge when enabled."""
    message = update.effective_message
    chat = update.effective_chat
    if message is None or chat is None:
        return
    db = get_db(context)
    group = await db.ensure_group(chat)
    bot_me = await context.bot.get_me()
    lang = await _group_lang(db, chat.id)

    for member in message.new_chat_members:
        if member.id == bot_me.id:
            continue
        mapping = {
            "name": display_name(member),
            "title": chat.title or "this group",
            "username": member.username or "—",
            "id": member.id,
            "count": message.new_chat_members.index(member) + 1,
            "total": len(message.new_chat_members),
        }
        template = group.get("welcome_text") or ""
        text = render_template(template, mapping) if template else t(
            "welcome_text",
            lang,
            name=mapping["name"],
            title=mapping["title"],
        )
        sent = await send_group_text(message, text)
        if sent is not None and group.get("auto_delete"):
            await schedule_delete(context, chat.id, sent.message_id, int(group["auto_delete"]))

        if group.get("captcha"):
            await _send_captcha(update, context, member, lang)


async def _group_lang(db: Any, chat_id: int) -> str:
    """Language used for a group's system messages."""
    row = await db.get_group(chat_id)
    if row and row.get("language"):
        return str(row["language"])
    return await db.get_setting("bot_language", "en")


async def send_group_text(message: Any, text: str) -> Any:
    """Send a group message with HTML, falling back to escaped plain text."""
    try:
        return await message.reply_text(text, parse_mode=ParseMode.HTML)
    except (BadRequest, Forbidden, TelegramError):
        try:
            return await message.reply_text(esc(text))
        except (BadRequest, Forbidden, TelegramError):
            return None


async def on_left_member(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Say goodbye when a member leaves."""
    message = update.effective_message
    chat = update.effective_chat
    if message is None or chat is None or message.left_chat_member is None:
        return
    db = get_db(context)
    group = await db.ensure_group(chat)
    lang = await _group_lang(db, chat.id)
    member = message.left_chat_member
    mapping = {
        "name": display_name(member),
        "title": chat.title or "this group",
        "username": member.username or "—",
        "id": member.id,
    }
    template = group.get("goodbye_text") or ""
    text = render_template(template, mapping) if template else t(
        "goodbye_text", lang, name=mapping["name"], title=mapping["title"]
    )
    sent = await send_group_text(message, text)
    if sent is not None and group.get("auto_delete"):
        await schedule_delete(context, chat.id, sent.message_id, int(group["auto_delete"]))


# ------------------------------------------------------------------ captcha
async def _send_captcha(update: Update, context: ContextTypes.DEFAULT_TYPE, member: Any, lang: str) -> None:
    """Send a small arithmetic CAPTCHA with four inline options."""
    a = random.randint(2, 19)
    b = random.randint(2, 19)
    answer = a + b
    options = {answer}
    while len(options) < 4:
        options.add(max(0, answer + random.randint(-9, 9)))
    choices = list(options)
    random.shuffle(choices)

    state.set_captcha(
        update.effective_chat.id,
        member.id,
        answer,
        f"{a} + {b}",
        time.time() + 120,
    )

    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(str(choice), callback_data=f"captcha:{index}")
                for index, choice in enumerate(choices)
            ]
        ]
    )
    try:
        await update.effective_message.reply_text(
            t(
                "captcha_verify",
                lang,
                name=display_name(member),
                question=f"{a} + {b}",
                seconds=120,
            ),
            reply_markup=keyboard,
        )
    except (BadRequest, Forbidden, TelegramError):
        pass


async def captcha_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the CAPTCHA answer buttons."""
    query = update.callback_query
    if query is None or update.effective_user is None:
        return
    parts = (query.data or "").split(":")
    if len(parts) < 2 or parts[1] not in CAPTCHA_ROUTES:
        return
    try:
        choice = int(parts[1])
    except ValueError:
        return

    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    pending = state.get_captcha(chat_id, user_id)
    if pending is None:
        await safe_answer(update, "⌛ Captcha expired.", show_alert=True)
        return

    db = get_db(context)
    lang = await _group_lang(db, chat_id)
    # Rebuild the option list from the stored question to know the picked value.
    question = pending.get("question", "")
    try:
        left, right = question.split("+")
        answer = int(left.strip()) + int(right.strip())
    except (ValueError, AttributeError):
        answer = pending.get("answer", 0)

    # The four options are deterministic per challenge: recompute them.
    options = {answer}
    seed = int(pending.get("expires_at", 0) * 1000) % 9973
    rng = random.Random(seed)
    while len(options) < 4:
        options.add(max(0, answer + rng.randint(-9, 9)))
    choices = list(options)
    random.Random(seed).shuffle(choices)
    if choice < 0 or choice >= len(choices):
        await safe_answer(update, "Invalid option.", show_alert=True)
        return

    picked = choices[choice]
    if picked == answer:
        state.clear_captcha(chat_id, user_id)
        await safe_answer(update, "✅ Verified", show_alert=True)
        await safe_edit(update, t("captcha_success", lang, name=display_name(update.effective_user)))
        await log_action(context, "info", "captcha_pass", chat_id, user_id)
        return

    pending["attempts"] = int(pending.get("attempts", 0)) + 1
    if pending["attempts"] >= 3:
        state.clear_captcha(chat_id, user_id)
        await safe_answer(update, "❌ Failed", show_alert=True)
        await safe_edit(update, t("captcha_muted", lang, name=display_name(update.effective_user)))
        try:
            from datetime import datetime, timedelta, timezone

            until = int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp())
            from handlers.moderation import MUTE_PERMS

            await context.bot.restrict_chat_member(
                chat_id, user_id, permissions=MUTE_PERMS, until_date=until
            )
        except (BadRequest, Forbidden, TelegramError):
            pass
        await log_action(context, "warn", "captcha_fail", chat_id, user_id)
        return

    state.set_captcha(
        chat_id,
        user_id,
        answer,
        question,
        pending["expires_at"],
        pending["attempts"],
    )
    await safe_answer(update, t("captcha_failed", lang, left=3 - pending["attempts"]), show_alert=True)


# --------------------------------------------------------------- protection
async def protection_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Apply every enabled protection to incoming group messages."""
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user
    if message is None or chat is None or user is None:
        return
    if message.text is None and message.caption is None:
        return

    db = get_db(context)
    group = await db.get_group(chat.id)
    if group is None:
        group = await db.ensure_group(chat)

    text = message.text or message.caption or ""

    # 1) CAPTCHA: only the answer is allowed until the challenge is solved.
    pending = state.get_captcha(chat.id, user.id)
    if pending is not None:
        await _handle_captcha_text(update, context, pending, text)
        return

    # 2) AFK announcement.
    afk = await db.get_afk(chat.id, user.id)
    if afk is not None:
        await db.clear_afk(chat.id, user.id)
        state.clear_captcha(chat.id, user.id)
        lang = await _group_lang(db, chat.id)
        since = fmt_dt(afk.get("since"), lang)
        reason = afk.get("reason") or "No reason"
        try:
            sent = await message.reply_text(
                t("afk_notice", lang, name=display_name(user), since=since, reason=esc(reason))
            )
            if sent is not None and group.get("auto_delete"):
                await schedule_delete(context, chat.id, sent.message_id, int(group["auto_delete"]))
        except (BadRequest, Forbidden, TelegramError):
            pass

    is_admin = await is_chat_admin(context.bot, chat.id, user.id)

    # 3) Anti-forward.
    if group.get("anti_forward") and is_forwarded(message) and not is_admin:
        await _delete_message(update, context)
        await _notify_moderation(update, context, "↩️ <b>Forward blocked</b>\n👤 {user}\n💬 {chat}")
        await log_action(context, "info", "anti_forward", chat.id, user.id)
        return

    # 4) Anti-link.
    if group.get("anti_link") and not is_admin:
        from utils.helpers import contains_link

        if contains_link(text):
            await _delete_message(update, context)
            await _notify_moderation(update, context, "🔗 <b>Link blocked</b>\n👤 {user}\n💬 {chat}")
            await log_action(context, "info", "anti_link", chat.id, user.id)
            return

    # 5) Word filter.
    if group.get("word_filter") and not is_admin:
        filters_rows = await db.filters(chat.id, "word")
        for item in filters_rows:
            pattern = str(item.get("pattern") or "").lower()
            if pattern and pattern in text.lower():
                action = item.get("action") or "delete"
                await _delete_message(update, context)
                if action == "warn":
                    await _apply_word_warn(update, context, item)
                else:
                    await _notify_moderation(
                        update,
                        context,
                        "🧹 <b>Filtered word</b>\n👤 {user}\n💬 {chat}",
                    )
                await log_action(context, "info", "word_filter", chat.id, user.id, pattern)
                return

    # 6) Anti-spam (same text repeated).
    if group.get("anti_spam") and not is_admin:
        limit = int(await db.get_setting("spam_limit", "3"))
        hits = state.spam_hits(chat.id, user.id, text, 60)
        if hits > limit:
            state.clear_spam(chat.id, user.id)
            await _delete_message(update, context)
            await _notify_moderation(update, context, "🚫 <b>Spam blocked</b>\n👤 {user}\n💬 {chat}")
            await log_action(context, "info", "anti_spam", chat.id, user.id)
            return

    # 7) Anti-flood.
    if group.get("anti_flood") and not is_admin:
        limit = int(await db.get_setting("flood_limit", "5"))
        window = int(await db.get_setting("flood_window", "10"))
        hits = state.flood_hits(chat.id, user.id, window)
        if hits > limit:
            state.clear_flood(chat.id, user.id)
            await _delete_message(update, context)
            await _notify_moderation(update, context, "🌊 <b>Flood detected</b>\n👤 {user}\n💬 {chat}")
            await _mute_for(context, chat.id, user.id, 10)
            await log_action(context, "warn", "anti_flood", chat.id, user.id)
            return


async def _handle_captcha_text(
    update: Update, context: ContextTypes.DEFAULT_TYPE, pending: dict, text: str
) -> None:
    """Validate a typed CAPTCHA answer; delete anything else."""
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user
    db = get_db(context)
    lang = await _group_lang(db, chat.id)

    try:
        given = int(str(text).strip())
    except (TypeError, ValueError):
        given = None

    if given is not None and given == pending.get("answer"):
        state.clear_captcha(chat.id, user.id)
        await _delete_message(update, context)
        try:
            await message.reply_text(t("captcha_success", lang, name=display_name(user)))
        except (BadRequest, Forbidden, TelegramError):
            pass
        await log_action(context, "info", "captcha_pass", chat.id, user.id)
        return

    pending["attempts"] = int(pending.get("attempts", 0)) + 1
    if pending["attempts"] >= 3:
        state.clear_captcha(chat.id, user.id)
        await _delete_message(update, context)
        try:
            await message.reply_text(t("captcha_muted", lang, name=display_name(user)))
        except (BadRequest, Forbidden, TelegramError):
            pass
        await _mute_for(context, chat.id, user.id, 60)
        return

    state.set_captcha(
        chat.id,
        user.id,
        int(pending.get("answer", 0)),
        pending.get("question", ""),
        pending.get("expires_at", time.time() + 60),
        pending["attempts"],
    )
    await _delete_message(update, context)
    try:
        await message.reply_text(t("captcha_failed", lang, left=3 - pending["attempts"]))
    except (BadRequest, Forbidden, TelegramError):
        pass


async def _delete_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return
    try:
        await message.delete()
    except (BadRequest, Forbidden, TelegramError):
        pass


async def _notify_moderation(update: Update, context: ContextTypes.DEFAULT_TYPE, template: str) -> None:
    """Send a short notice to the group's admins (and the bot owner)."""
    chat = update.effective_chat
    user = update.effective_user
    if chat is None:
        return
    text = template.format(
        user=esc(display_name(user)),
        chat=esc(chat.title or chat.id),
    )
    recipients: list[int] = []
    try:
        admins = await context.bot.get_chat_administrators(chat.id)
    except (BadRequest, Forbidden, TelegramError):
        admins = []
    for admin in admins:
        if admin.user is None:
            continue
        if admin.status == "creator" or getattr(admin, "can_restrict_members", False):
            recipients.append(int(admin.user.id))
    cfg = getattr(context.bot_data.get("cfg"), "owner_id", 0)
    if cfg:
        recipients.append(int(cfg))

    sent = 0
    for recipient in set(recipients):
        if recipient == int(user.id if user else 0):
            continue
        try:
            await context.bot.send_message(recipient, text)
            sent += 1
        except (BadRequest, Forbidden, TelegramError):
            continue
    if sent:
        await log_action(
            context, "info", "notify_admins", chat.id, user.id if user else None, f"sent={sent}"
        )


async def _apply_word_warn(
    update: Update, context: ContextTypes.DEFAULT_TYPE, item: dict
) -> None:
    """Warn a user who triggered a word filter."""
    chat = update.effective_chat
    user = update.effective_user
    if chat is None or user is None:
        return
    db = get_db(context)
    await db.add_warning(chat.id, user.id, f"Word filter: {item.get('pattern')}", update.effective_user.id)
    count = await db.warning_count(chat.id, user.id)
    threshold = int(await db.get_setting("warn_threshold", "3"))
    try:
        await update.effective_message.reply_text(
            f"⚠️ <b>{esc(display_name(user))}</b> warned ({count}/{threshold}) for a filtered word."
        )
    except (BadRequest, Forbidden, TelegramError):
        pass


async def _mute_for(context: ContextTypes.DEFAULT_TYPE, chat_id: int, user_id: int, minutes: int) -> None:
    try:
        from datetime import datetime, timedelta, timezone

        from handlers.moderation import MUTE_PERMS

        until = int((datetime.now(timezone.utc) + timedelta(minutes=minutes)).timestamp())
        await context.bot.restrict_chat_member(chat_id, user_id, permissions=MUTE_PERMS, until_date=until)
    except (BadRequest, Forbidden, TelegramError):
        pass


# ------------------------------------------------------------- set/get text
async def set_welcome_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_admin(update, context, row):
        return
    text = " ".join(context.args or []).strip()
    if not text:
        await safe_reply(update, "⚠️ Usage: <code>/setwelcome Your welcome text</code>")
        return
    db = get_db(context)
    await db.update_group(update.effective_chat.id, welcome_text=text)
    await safe_reply(update, "✅ Welcome message updated.")
    await log_action(context, "info", "set_welcome", update.effective_chat.id, update.effective_user.id)


async def set_goodbye_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_admin(update, context, row):
        return
    text = " ".join(context.args or []).strip()
    if not text:
        await safe_reply(update, "⚠️ Usage: <code>/setgoodbye Your goodbye text</code>")
        return
    db = get_db(context)
    await db.update_group(update.effective_chat.id, goodbye_text=text)
    await safe_reply(update, "✅ Goodbye message updated.")
    await log_action(context, "info", "set_goodbye", update.effective_chat.id, update.effective_user.id)


async def show_rules(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    group = await db.get_group(update.effective_chat.id) or {}
    rules = group.get("rules") or await db.get_setting("group_rules", "")
    if not rules:
        await safe_reply(update, t("no_rules", lang))
        return
    await safe_reply(update, t("rules_text", lang, rules=esc(rules)))


async def set_rules_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_admin(update, context, row):
        return
    text = " ".join(context.args or []).strip()
    db = get_db(context)
    if not text:
        await safe_reply(update, "⚠️ Usage: <code>/setrules Rule one, rule two...</code>")
        return
    await db.update_group(update.effective_chat.id, rules=text)
    await safe_reply(update, "✅ Group rules updated.")
    await log_action(context, "info", "set_rules", update.effective_chat.id, update.effective_user.id)


async def clear_rules_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    if not await _require_admin(update, context, row):
        return
    db = get_db(context)
    await db.update_group(update.effective_chat.id, rules="")
    await safe_reply(update, "✅ Group rules cleared.")


async def show_notes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    group = await db.get_group(update.effective_chat.id) or {}
    notes = group.get("notes")
    if not notes:
        rows = await db.fetchall(
            "SELECT body FROM notes WHERE chat_id = ? ORDER BY id DESC LIMIT 10",
            (update.effective_chat.id,),
        )
        notes = "\n".join(f"• {row['body']}" for row in rows) if rows else ""
    if not notes:
        await safe_reply(update, t("no_notes", lang))
        return
    await safe_reply(update, t("notes_text", lang, notes=esc(notes)))


async def set_notes_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    if not await _require_admin(update, context, row):
        return
    text = " ".join(context.args or []).strip()
    db = get_db(context)
    if not text:
        await safe_reply(update, "⚠️ Usage: <code>/note Your note</code>")
        return
    await db.update_group(update.effective_chat.id, notes=text)
    await safe_reply(update, "✅ Group notes updated.")


async def clear_notes_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    if not await _require_admin(update, context, row):
        return
    db = get_db(context)
    await db.update_group(update.effective_chat.id, notes="")
    await db.execute("DELETE FROM notes WHERE chat_id = ?", (update.effective_chat.id,))
    await safe_reply(update, "✅ Group notes cleared.")


# ---------------------------------------------------------------- toggles
async def _toggle(update: Update, context: ContextTypes.DEFAULT_TYPE, key: str) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_admin(update, context, row):
        return
    db = get_db(context)
    group = await db.ensure_group(update.effective_chat)
    field = TOGGLE_FIELDS[key]
    new_value = 0 if int(group.get(field) or 0) else 1
    await db.update_group(update.effective_chat.id, **{field: new_value})
    label = TOGGLE_LABELS[key][1] if lang == "bn" else TOGGLE_LABELS[key][0]
    state_text = "ON ✅" if new_value else "OFF ❌"
    await safe_reply(
        update,
        t("setting_updated", lang, name=label, state=state_text),
        reply_markup=admin_toggle_kb(key, bool(new_value)),
    )
    await log_action(context, "info", f"toggle_{key}", update.effective_chat.id, update.effective_user.id, str(new_value))


async def antilink_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _toggle(update, context, "antilink")


async def antispam_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _toggle(update, context, "antispam")


async def antiflood_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _toggle(update, context, "antiflood")


async def antiforward_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _toggle(update, context, "antiforward")


async def captcha_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _toggle(update, context, "captcha")


async def wordfilter_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_admin(update, context, row):
        return
    args = list(context.args or [])
    if not args:
        await show_word_filters(update, context)
        return
    action = args[0].lower()
    db = get_db(context)

    if action == "list":
        await show_word_filters(update, context)
        return
    if action in {"add", "del", "delete", "remove"}:
        word = " ".join(args[1:]).strip().lower()
        if not word:
            await safe_reply(update, "⚠️ Usage: <code>/wordfilter add word</code>")
            return
        if action == "add":
            await db.add_filter(update.effective_chat.id, "word", word, "delete", update.effective_user.id)
            await safe_reply(update, t("filter_added", lang, word=esc(word)))
        else:
            removed = await db.remove_filter(update.effective_chat.id, "word", word)
            if removed:
                await safe_reply(update, t("filter_removed", lang, word=esc(word)))
            else:
                await safe_reply(update, f"⚠️ Filter <b>{esc(word)}</b> was not found.")
        await log_action(context, "info", "wordfilter", update.effective_chat.id, update.effective_user.id, word)
        return

    await safe_reply(update, "⚠️ Usage: <code>/wordfilter add|del|list [word]</code>")


async def show_word_filters(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    items = await db.filters(update.effective_chat.id, "word")
    if not items:
        await safe_reply(update, t("filter_none", lang))
        return
    lines = [f"• <code>{esc(item['pattern'])}</code> — {esc(item.get('action') or 'delete')}" for item in items]
    await safe_reply(update, t("filter_list", lang, list="\n".join(lines)))


# ------------------------------------------------------------- slow mode
async def slowmode_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_admin(update, context, row):
        return
    seconds = parse_duration(context.args or []) if context.args else None
    if seconds is None:
        seconds = 0
    seconds = max(0, min(int(seconds), 100000))
    try:
        await set_slow_mode(context.bot, update.effective_chat.id, seconds)
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("err_generic", lang) + f"\n<code>{esc(exc)}</code>")
        return
    db = get_db(context)
    await db.update_group(update.effective_chat.id, slow_mode=seconds)
    await safe_reply(update, t("slowmode_set", lang, seconds=seconds))
    await log_action(context, "info", "slowmode", update.effective_chat.id, update.effective_user.id, str(seconds))


# ------------------------------------------------------------ auto delete
async def autodelete_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_admin(update, context, row):
        return
    seconds = parse_duration(context.args or []) if context.args else None
    if seconds is None:
        seconds = 0
    seconds = max(0, min(int(seconds), 86400))
    db = get_db(context)
    await db.update_group(update.effective_chat.id, auto_delete=seconds)
    await safe_reply(update, t("autodelete_set", lang, seconds=seconds))
    await log_action(context, "info", "autodelete", update.effective_chat.id, update.effective_user.id, str(seconds))


# ------------------------------------------------------------------- afk
async def afk_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    chat = update.effective_chat
    user = update.effective_user
    if chat is None or user is None:
        return
    reason = " ".join(context.args or []).strip() or "No reason"
    db = get_db(context)
    await db.set_afk(chat.id, user.id, reason)
    await safe_reply(update, t("afk_set", lang, name=display_name(user), reason=esc(reason)))


async def unafk_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    chat = update.effective_chat
    user = update.effective_user
    if chat is None or user is None:
        return
    db = get_db(context)
    await db.clear_afk(chat.id, user.id)
    state.clear_captcha(chat.id, user.id)
    await safe_reply(update, t("afk_cleared", lang))


# ------------------------------------------------------------ admin panel
async def admin_panel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    if not await _require_admin(update, context, row):
        return
    await safe_reply(update, "🛠 <b>Group Admin Panel</b>", reply_markup=admin_panel_kb())


async def show_protection_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    group = await db.get_group(update.effective_chat.id) or {}
    lines = ["🛡 <b>Protection status</b>"]
    for key, field in TOGGLE_FIELDS.items():
        label = TOGGLE_LABELS[key][1] if lang == "bn" else TOGGLE_LABELS[key][0]
        value = "ON ✅" if int(group.get(field) or 0) else "OFF ❌"
        lines.append(f"• {label}: <b>{value}</b>")
    lines.append(f"• Slow mode: <b>{group.get('slow_mode') or 0}s</b>")
    lines.append(f"• Auto delete: <b>{group.get('auto_delete') or 0}s</b>")
    lines.append(f"• CAPTCHA: <b>{'ON ✅' if group.get('captcha') else 'OFF ❌'}</b>")
    await safe_reply(update, "\n".join(lines), reply_markup=admin_panel_kb())


async def admin_panel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the group admin panel buttons."""
    query = update.callback_query
    if query is None:
        return
    data = query.data or ""
    parts = data.split(":")
    action = parts[1] if len(parts) > 1 else ""
    if action not in ADMIN_ROUTES:
        await safe_answer(update, "⚠️ Unknown action.", show_alert=True)
        return
    chat = update.effective_chat
    user = update.effective_user
    if chat is None or user is None:
        return
    if chat.type not in ("group", "supergroup"):
        await safe_answer(update, "⚠️ Group only.", show_alert=True)
        return
    if not await is_chat_admin(context.bot, chat.id, user.id):
        await safe_answer(update, t("err_admin_only", "en"), show_alert=True)
        return

    await safe_answer(update)
    db = get_db(context)
    group = await db.get_group(chat.id) or {}
    lang = await _group_lang(db, chat.id)

    if action == "panel":
        await safe_reply(update, "🛠 <b>Group Admin Panel</b>", reply_markup=admin_panel_kb())
        return
    if action == "close":
        await safe_edit(update, "✅ Closed.")
        return
    if action in TOGGLE_FIELDS:
        field = TOGGLE_FIELDS[action]
        new_value = 0 if int(group.get(field) or 0) else 1
        await db.update_group(chat.id, **{field: new_value})
        label = TOGGLE_LABELS[action][1] if lang == "bn" else TOGGLE_LABELS[action][0]
        state_text = "ON ✅" if new_value else "OFF ❌"
        await safe_reply(
            update,
            t("setting_updated", lang, name=label, state=state_text),
            reply_markup=admin_toggle_kb(action, bool(new_value)),
        )
        await log_action(context, "info", f"toggle_{action}", chat.id, user.id, str(new_value))
        return
    if action in {"slowmode", "autodelete"}:
        if len(parts) < 3:
            current = int(group.get("slow_mode" if action == "slowmode" else "auto_delete") or 0)
            await safe_reply(update, f"⏱ <b>{action}</b>", reply_markup=admin_value_kb(action, current))
            return
        try:
            value = int(parts[2])
        except ValueError:
            return
        if action == "slowmode":
            try:
                await set_slow_mode(context.bot, chat.id, max(0, value))
            except (BadRequest, Forbidden, TelegramError):
                pass
            await db.update_group(chat.id, slow_mode=value)
            await safe_reply(update, t("slowmode_set", lang, seconds=value))
        else:
            await db.update_group(chat.id, auto_delete=value)
            await safe_reply(update, t("autodelete_set", lang, seconds=value))
        await log_action(context, "info", action, chat.id, user.id, str(value))
        return
    if action == "rules":
        await show_rules(update, context)
        return
    if action == "notes":
        await show_notes(update, context)
        return
    if action == "wordfilter":
        await show_word_filters(update, context)
        return
    if action == "welcome":
        current = group.get("welcome_text") or t("welcome_text", lang, name="{name}", title=update.effective_chat.title or "")
        await safe_reply(
            update,
            "👋 <b>Current welcome message</b>\n"
            f"{esc(current)}\n\nSet a new one with <code>/setwelcome your text</code>.",
        )
        return
    if action == "goodbye":
        current = group.get("goodbye_text") or t("goodbye_text", lang, name="{name}", title=update.effective_chat.title or "")
        await safe_reply(
            update,
            "👋 <b>Current goodbye message</b>\n"
            f"{esc(current)}\n\nSet a new one with <code>/setgoodbye your text</code>.",
        )
        return

    await safe_edit(update, "⚠️ Unknown action.")


def register(app: Application) -> None:
    """Register the group management handlers."""
    app.add_handler(CommandHandler("setwelcome", set_welcome_command))
    app.add_handler(CommandHandler("setgoodbye", set_goodbye_command))
    app.add_handler(CommandHandler("rules", show_rules))
    app.add_handler(CommandHandler("setrules", set_rules_command))
    app.add_handler(CommandHandler("clearrules", clear_rules_command))
    app.add_handler(CommandHandler("note", set_notes_command))
    app.add_handler(CommandHandler("notes", show_notes))
    app.add_handler(CommandHandler("clearnotes", clear_notes_command))
    app.add_handler(CommandHandler("antilink", antilink_command))
    app.add_handler(CommandHandler("antispam", antispam_command))
    app.add_handler(CommandHandler("antiflood", antiflood_command))
    app.add_handler(CommandHandler("antiforward", antiforward_command))
    app.add_handler(CommandHandler("captcha", captcha_command))
    app.add_handler(CommandHandler("wordfilter", wordfilter_command))
    app.add_handler(CommandHandler("slowmode", slowmode_command))
    app.add_handler(CommandHandler("autodelete", autodelete_command))
    app.add_handler(CommandHandler("afk", afk_command))
    app.add_handler(CommandHandler("unafk", unafk_command))
    app.add_handler(CommandHandler("adminpanel", admin_panel_command))
    app.add_handler(CommandHandler("protection", show_protection_status))
    app.add_handler(CallbackQueryHandler(admin_panel_callback, pattern=r"^admin:"))
    app.add_handler(CallbackQueryHandler(captcha_callback, pattern=r"^captcha:"))
    app.add_handler(
        MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, on_new_members), group=0
    )
    app.add_handler(
        MessageHandler(filters.StatusUpdate.LEFT_CHAT_MEMBER, on_left_member), group=0
    )
    app.add_handler(
        MessageHandler(filters.ChatType.GROUPS & ~filters.COMMAND, protection_handler), group=2
    )
