"""
Group administration helpers for BMT ULTIMATE AI: admin list, chat info,
user info and the report pipeline.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from telegram import Update
from telegram.error import BadRequest, Forbidden, TelegramError
from telegram.ext import Application, CommandHandler, ContextTypes

from keyboards.inline import owner_report_kb
from utils.helpers import (
    display_name,
    esc,
    fmt_number,
    get_db,
    guard,
    log_action,
    safe_reply,
    truncate,
    user_mention,
)
from utils.language import t
from utils.permissions import is_bot_admin, is_chat_admin, is_owner

log = logging.getLogger("bmt.admin")


async def show_admin_list(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /adminlist — show every admin of the current chat."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    chat = update.effective_chat
    if chat is None:
        return
    if chat.type not in ("group", "supergroup"):
        await safe_reply(update, t("err_group_only", lang))
        return

    db = get_db(context)
    try:
        admins = await context.bot.get_chat_administrators(chat.id)
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("err_generic", lang) + f"\n<code>{esc(exc)}</code>")
        return

    if not admins:
        await safe_reply(update, t("no_admins", lang))
        return

    admin_lines: list[str] = []
    for admin in admins:
        if admin.user is None:
            continue
        badge = "👑" if admin.status == "creator" else "🛡"
        name = display_name(admin.user)
        extra = []
        if getattr(admin, "can_restrict_members", False):
            extra.append("restrict")
        if getattr(admin, "can_delete_messages", False):
            extra.append("delete")
        if getattr(admin, "can_promote_members", False):
            extra.append("promote")
        suffix = f" <i>({', '.join(extra)})</i>" if extra else ""
        admin_lines.append(f"{badge} {esc(name)}{suffix} — <code>{admin.user.id}</code>")
    await safe_reply(
        update,
        t("adminlist_text", lang, title=esc(chat.title or ""), list="\n".join(admin_lines)),
    )
    await log_action(context, "info", "adminlist", chat.id, update.effective_user.id)


async def show_chat_info(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /chatinfo — details about the current chat."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    chat = update.effective_chat
    if chat is None:
        return

    members = "—"
    protected = "—"
    try:
        count = await context.bot.get_chat_member_count(chat.id)
        members = fmt_number(count, lang)
    except (BadRequest, Forbidden, TelegramError):
        pass

    try:
        member = await context.bot.get_chat_member(chat.id, (await context.bot.get_me()).id)
        protected = "Yes ✅" if member.status == "administrator" else "No ❌"
    except (BadRequest, Forbidden, TelegramError):
        pass

    await safe_reply(
        update,
        t(
            "chatinfo_text",
            lang,
            title=esc(chat.title or "Private chat"),
            chat_id=chat.id,
            members=members,
            protected=protected,
            username=(chat.username or "—") if getattr(chat, "username", None) else "—",
        ),
    )


async def show_user_info(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /userinfo — statistics about a user."""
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
    record = await db.get_user(int(target.id)) or await db.ensure_user(target)
    economy = await db.get_economy(int(record["id"]))
    await safe_reply(
        update,
        (
            f"🪪 <b>{esc(display_name(target))}</b>\n"
            f"🆔 ID: <code>{target.id}</code>\n"
            f"🔗 Username: {('@' + target.username) if getattr(target, 'username', None) else '—'}\n"
            f"🏅 Level: <b>{economy.get('level', 1)}</b>\n"
            f"⭐ XP: <b>{fmt_number(economy.get('xp', 0), lang)}</b>\n"
            f"🪙 Coins: <b>{fmt_number(economy.get('coins', 0), lang)}</b>\n"
            f"📅 Joined: <b>{record.get('created_at', '—')}</b>"
        ),
    )


async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /report — send a report about a message to the admins."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    message = update.effective_message
    chat = update.effective_chat
    reporter = update.effective_user
    if message is None or chat is None or reporter is None:
        return
    if message.reply_to_message is None or message.reply_to_message.from_user is None:
        await safe_reply(update, t("report_none", lang))
        return

    reported = message.reply_to_message.from_user
    snippet = truncate(message.reply_to_message.text or message.reply_to_message.caption or "—", 500)

    # Collect the admins that should receive the report.
    recipients: list[int] = []
    try:
        admins = await context.bot.get_chat_administrators(chat.id)
    except (BadRequest, Forbidden, TelegramError):
        admins = []
    for admin in admins:
        if admin.user is not None:
            recipients.append(int(admin.user.id))
    cfg = context.bot_data.get("cfg")
    if cfg and getattr(cfg, "owner_id", 0):
        recipients.append(int(cfg.owner_id))

    report_text = (
        "🚨 <b>New report</b>\n"
        f"🗣 Reporter: {esc(display_name(reporter))} (<code>{reporter.id}</code>)\n"
        f"🎯 Reported: {esc(display_name(reported))} (<code>{reported.id}</code>)\n"
        f"💬 Chat: {esc(chat.title or chat.id)}\n"
        f"🔗 Link: {esc(message.reply_to_message.text or '')}\n"
        f"📄 Message: {esc(snippet)}"
    )

    delivered = 0
    for recipient in set(recipients):
        if recipient == int(reporter.id):
            continue
        try:
            await context.bot.send_message(
                recipient, report_text, reply_markup=owner_report_kb(int(reported.id), int(chat.id))
            )
            delivered += 1
        except (BadRequest, Forbidden, TelegramError):
            continue

    await safe_reply(
        update,
        t("report_sent", lang) + (f" ({delivered} admin notified)" if delivered else " (no admin could be notified)"),
    )
    await log_action(
        context, "warn", "report", chat.id, reporter.id,
        f"reported={reported.id} delivered={delivered}",
    )


def register(app: Application) -> None:
    """Register the admin handlers."""
    app.add_handler(CommandHandler("adminlist", show_admin_list))
    app.add_handler(CommandHandler("admins", show_admin_list))
    app.add_handler(CommandHandler("chatinfo", show_chat_info))
    app.add_handler(CommandHandler("groupinfo", show_chat_info))
    app.add_handler(CommandHandler("userinfo", show_user_info))
    app.add_handler(CommandHandler("report", report_command))
