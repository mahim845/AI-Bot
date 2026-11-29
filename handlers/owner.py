"""
Owner control panel for BMT ULTIMATE AI.

Every entry point is guarded by ``OWNER_ID``: the panel, the broadcast, user
ban management, admin management, maintenance mode, bot settings, group
settings, database backups, activity logs, error logs and restart help.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Optional

from telegram import Update
from telegram.constants import ParseMode
from telegram.error import BadRequest, Forbidden, RetryAfter, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from keyboards.inline import (
    owner_admins_kb,
    owner_broadcast_confirm_kb,
    owner_groups_kb,
    owner_maintenance_kb,
    owner_panel_kb,
    owner_users_kb,
)
from services.backup import create_backup_safe
from utils.helpers import (
    display_name,
    esc,
    fmt_dt,
    fmt_number,
    get_db,
    guard,
    log_action,
    safe_answer,
    safe_edit,
    safe_reply,
    truncate,
)
from utils.language import t
from utils.permissions import is_owner

log = logging.getLogger("bmt.owner")

BROADCAST_SLEEP = 0.05
BROADCAST_LIMIT = 5000

#: action -> (min_parts, max_parts) of the callback data this module serves.
OWNER_ROUTES: dict[str, tuple[int, int]] = {
    "panel": (2, 2),
    "close": (2, 2),
    "dash": (2, 2),
    "users": (2, 2),
    "banned": (2, 2),
    "userban": (3, 3),
    "userunban": (3, 3),
    "admins": (2, 2),
    "adminadd": (3, 3),
    "adminrm": (3, 3),
    "maint": (2, 2),
    "settings": (2, 2),
    "groups": (2, 2),
    "group": (3, 3),
    "backup": (2, 2),
    "logs": (2, 2),
    "errors": (2, 2),
    "restart": (2, 2),
    "broadcast": (2, 3),
    "report": (5, 5),
}


# ------------------------------------------------------------------ helpers
async def _owner_or_none(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[dict]:
    """Owner-only gate used by every owner handler."""
    row = await guard(update, context, require_owner=True)
    return row


def _cfg(context: ContextTypes.DEFAULT_TYPE):
    return context.bot_data.get("cfg")


async def _recent_users(db: Any, limit: int = 20) -> list[dict]:
    rows = await db.fetchall(
        "SELECT telegram_id, username, first_name, last_name, is_banned FROM users "
        "ORDER BY last_seen DESC LIMIT ?",
        (int(limit),),
    )
    return [dict(row) for row in rows]


async def _banned_users(db: Any, limit: int = 20) -> list[dict]:
    rows = await db.fetchall(
        "SELECT telegram_id, username, first_name, last_name, ban_reason FROM users "
        "WHERE is_banned = 1 ORDER BY last_seen DESC LIMIT ?",
        (int(limit),),
    )
    return [dict(row) for row in rows]


async def _global_admins(db: Any) -> list[dict]:
    rows = await db.fetchall(
        """
        SELECT u.telegram_id, u.username, u.first_name, u.last_name, a.level
          FROM admins a JOIN users u ON u.id = a.user_id
         WHERE a.chat_id = 0
         ORDER BY a.id DESC
        """
    )
    return [dict(row) for row in rows]


# ---------------------------------------------------------------- commands
async def owner_panel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /owner — open the control panel."""
    row = await _owner_or_none(update, context)
    if row is None:
        return
    name = display_name(update.effective_user)
    await safe_reply(update, t("owner_panel", "en", name=esc(name)), reply_markup=owner_panel_kb())


async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /broadcast — ask the owner for the message text."""
    row = await _owner_or_none(update, context)
    if row is None:
        return
    user_id = update.effective_user.id
    context.bot_data.setdefault("owner_input", {})[user_id] = {"action": "broadcast"}
    await safe_reply(update, t("owner_broadcast_prompt", "en"))


async def ban_user_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /banuser <id>."""
    row = await _owner_or_none(update, context)
    if row is None:
        return
    args = list(context.args or [])
    if not args or not args[0].lstrip("-").isdigit():
        await safe_reply(update, "⚠️ Usage: <code>/banuser 123456789</code>")
        return
    telegram_id = int(args[0])
    db = get_db(context)
    record = await db.get_user(telegram_id)
    if record is None:
        await safe_reply(update, f"❌ User <code>{telegram_id}</code> was never seen by the bot.")
        return
    reason = " ".join(args[1:]).strip() or "Banned by owner"
    await db.set_ban(int(record["id"]), True, reason)
    await safe_reply(update, t("owner_ban_done", "en", uid=telegram_id))
    await log_action(context, "ban", "owner_ban", None, update.effective_user.id, f"uid={telegram_id}")


async def unban_user_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /unbanuser <id>."""
    row = await _owner_or_none(update, context)
    if row is None:
        return
    args = list(context.args or [])
    if not args or not args[0].lstrip("-").isdigit():
        await safe_reply(update, "⚠️ Usage: <code>/unbanuser 123456789</code>")
        return
    telegram_id = int(args[0])
    db = get_db(context)
    record = await db.get_user(telegram_id)
    if record is None:
        await safe_reply(update, f"❌ User <code>{telegram_id}</code> was never seen by the bot.")
        return
    await db.set_ban(int(record["id"]), False, "")
    await safe_reply(update, t("owner_unban_done", "en", uid=telegram_id))
    await log_action(context, "info", "owner_unban", None, update.effective_user.id, f"uid={telegram_id}")


async def add_admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /addadmin <id>."""
    row = await _owner_or_none(update, context)
    if row is None:
        return
    args = list(context.args or [])
    if not args or not args[0].lstrip("-").isdigit():
        await safe_reply(update, "⚠️ Usage: <code>/addadmin 123456789</code>")
        return
    telegram_id = int(args[0])
    db = get_db(context)
    record = await db.get_user(telegram_id)
    if record is None:
        await safe_reply(update, f"❌ User <code>{telegram_id}</code> was never seen by the bot.")
        return
    await db.execute(
        "INSERT OR IGNORE INTO admins (chat_id, user_id, level, added_by) VALUES (0, ?, 'owner', ?)",
        (int(record["id"]), int(row["id"])),
    )
    cfg = _cfg(context)
    if cfg is not None and telegram_id not in cfg.admin_ids:
        cfg.admin_ids.append(telegram_id)
    await safe_reply(update, t("owner_admin_added", "en", uid=telegram_id))
    await log_action(context, "info", "owner_admin_add", None, update.effective_user.id, f"uid={telegram_id}")


async def remove_admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /rmadmin <id>."""
    row = await _owner_or_none(update, context)
    if row is None:
        return
    args = list(context.args or [])
    if not args or not args[0].lstrip("-").isdigit():
        await safe_reply(update, "⚠️ Usage: <code>/rmadmin 123456789</code>")
        return
    telegram_id = int(args[0])
    db = get_db(context)
    record = await db.get_user(telegram_id)
    if record is None:
        await safe_reply(update, f"❌ User <code>{telegram_id}</code> was never seen by the bot.")
        return
    await db.execute("DELETE FROM admins WHERE chat_id = 0 AND user_id = ?", (int(record["id"]),))
    cfg = _cfg(context)
    if cfg is not None and telegram_id in cfg.admin_ids:
        cfg.admin_ids.remove(telegram_id)
    await safe_reply(update, t("owner_admin_removed", "en", uid=telegram_id))
    await log_action(context, "info", "owner_admin_rm", None, update.effective_user.id, f"uid={telegram_id}")


async def maintenance_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /maintenance on|off."""
    row = await _owner_or_none(update, context)
    if row is None:
        return
    args = list(context.args or [])
    db = get_db(context)
    current = await db.get_setting("maintenance", "off")
    if args:
        value = "on" if args[0].lower() in {"on", "true", "1", "yes"} else "off"
    else:
        value = "off" if current == "on" else "on"
    await db.set_setting("maintenance", value)
    if value == "on":
        await safe_reply(update, t("owner_maintenance_on", "en"))
    else:
        await safe_reply(update, t("owner_maintenance_off", "en"))
    await log_action(context, "info", "maintenance", None, update.effective_user.id, value)


async def backup_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /dbbackup — create a backup and send it to the owner."""
    row = await _owner_or_none(update, context)
    if row is None:
        return
    db = get_db(context)
    cfg = _cfg(context)
    path = await create_backup_safe(db, cfg, tag="owner")
    if path is None:
        await safe_reply(update, "❌ Backup failed — check the logs.")
        await log_action(context, "error", "backup", None, update.effective_user.id, "failed")
        return
    size_kb = max(1, path.stat().st_size // 1024)
    await safe_reply(update, t("owner_backup_done", "en", path=esc(str(path)), size=size_kb))
    try:
        with path.open("rb") as handle:
            await context.bot.send_document(
                chat_id=update.effective_chat.id,
                document=handle,
                filename=path.name,
                caption="💾 BMT ULTIMATE AI database backup",
            )
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, f"⚠️ Could not upload the backup: <code>{esc(str(exc))}</code>")
    await log_action(context, "info", "backup", None, update.effective_user.id, str(path))


async def logs_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /logs — recent activity."""
    row = await _owner_or_none(update, context)
    if row is None:
        return
    db = get_db(context)
    entries = await db.logs(15)
    if not entries:
        await safe_reply(update, "📜 No activity logged yet.")
        return
    lines = []
    for entry in entries:
        lines.append(
            f"• <code>{fmt_dt(entry.get('created_at'), 'en')}</code> "
            f"[{esc(str(entry.get('level', 'info')))}] {esc(str(entry.get('action', '')))} "
            f"chat={entry.get('chat_id') or '—'} user={entry.get('user_id') or '—'}"
        )
    await safe_reply(update, t("owner_logs", "en", list="\n".join(lines)))


async def errors_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /errors — recent errors."""
    row = await _owner_or_none(update, context)
    if row is None:
        return
    db = get_db(context)
    entries = await db.logs(15, level="error")
    if not entries:
        await safe_reply(update, "✅ No errors recorded.")
        return
    lines = [
        f"• <code>{fmt_dt(entry.get('created_at'), 'en')}</code> {esc(truncate(str(entry.get('details', '')), 200))}"
        for entry in entries
    ]
    await safe_reply(update, t("owner_errors", "en", list="\n".join(lines)))


async def restart_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /restart — show how to restart the bot."""
    row = await _owner_or_none(update, context)
    if row is None:
        return
    cfg = _cfg(context)
    await safe_reply(
        update,
        t("owner_restart", "en", path=esc(getattr(cfg, "database_path", "data/bmt_ultimate.db"))),
    )


async def settings_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /settings — show the bot settings."""
    row = await _owner_or_none(update, context)
    if row is None:
        return
    db = get_db(context)
    cfg = _cfg(context)
    values = await db.all_settings()
    details = "\n".join(f"• <code>{esc(key)}</code> = {esc(str(value))}" for key, value in sorted(values.items()))
    details += (
        f"\n• <code>support_username</code> = {esc(getattr(cfg, 'support_username', '') or '—')}"
        f"\n• <code>log_channel</code> = {esc(getattr(cfg, 'log_channel', '') or '—')}"
        f"\n• <code>database_path</code> = {esc(getattr(cfg, 'database_path', ''))}"
    )
    await safe_reply(update, t("owner_settings", "en", details=details))


async def set_key_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /setkey <key> <value> — update a bot setting."""
    row = await _owner_or_none(update, context)
    if row is None:
        return
    args = list(context.args or [])
    if len(args) < 2:
        await safe_reply(update, "⚠️ Usage: <code>/setkey key value</code>")
        return
    key, value = args[0], " ".join(args[1:])
    db = get_db(context)
    await db.set_setting(key, value)
    await safe_reply(update, f"✅ <code>{esc(key)}</code> = {esc(value)}")
    await log_action(context, "info", "setkey", None, update.effective_user.id, f"{key}={value}")


# -------------------------------------------------------------- broadcast
async def _run_broadcast(
    update: Update, context: ContextTypes.DEFAULT_TYPE, message: str, row: dict
) -> None:
    """Send a message to every known user."""
    db = get_db(context)
    rows = await db.fetchall("SELECT telegram_id FROM users WHERE is_banned = 0")
    targets = [int(item["telegram_id"]) for item in rows][:BROADCAST_LIMIT]

    broadcast_id = await db.execute(
        "INSERT INTO broadcasts (message, sent_by, total, status) VALUES (?, ?, ?, 'running')",
        (message, int(row["id"]), len(targets)),
    )

    success = 0
    failed = 0
    status = await safe_reply(update, "📣 Broadcasting…")
    for telegram_id in targets:
        try:
            await context.bot.send_message(chat_id=telegram_id, text=message)
            success += 1
        except RetryAfter as exc:
            await asyncio.sleep(min(exc.retry_after, 30))
            try:
                await context.bot.send_message(chat_id=telegram_id, text=message)
                success += 1
            except TelegramError:
                failed += 1
        except (BadRequest, Forbidden, TelegramError):
            failed += 1
        await asyncio.sleep(BROADCAST_SLEEP)

    await db.execute(
        "UPDATE broadcasts SET success = ?, failed = ?, status = 'done', finished_at = datetime('now') WHERE id = ?",
        (success, failed, int(broadcast_id)),
    )
    summary = t(
        "owner_broadcast_done",
        "en",
        success=fmt_number(success, "en"),
        failed=fmt_number(failed, "en"),
        total=fmt_number(len(targets), "en"),
    )
    if status is not None:
        try:
            await status.edit_text(summary)
        except (BadRequest, TelegramError):
            await safe_reply(update, summary)
    else:
        await safe_reply(update, summary)
    await log_action(context, "info", "broadcast", None, update.effective_user.id, f"ok={success} fail={failed}")


# ------------------------------------------------------------ owner input
async def owner_input_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle free text sent by the owner while an owner action is pending."""
    message = update.effective_message
    user = update.effective_user
    if message is None or user is None or not message.text:
        return
    pending = context.bot_data.get("owner_input", {}).get(user.id)
    if pending is None:
        return
    if not is_owner(user.id):
        return

    action = pending.get("action")
    text = message.text.strip()
    db = get_db(context)
    row = await db.ensure_user(user)

    if action == "broadcast":
        context.bot_data.get("owner_input", {}).pop(user.id, None)
        preview = truncate(text, 300)
        users = await db.fetchval("SELECT COUNT(*) FROM users WHERE is_banned = 0", (), 0)
        context.bot_data.setdefault("owner_pending_broadcast", {})[user.id] = text
        await safe_reply(
            update,
            t("owner_broadcast_confirm", "en", preview=esc(preview), count=fmt_number(users, "en")),
            reply_markup=owner_broadcast_confirm_kb(),
        )
        return

    context.bot_data.get("owner_input", {}).pop(user.id, None)
    await safe_reply(update, "✅ Saved.")


# -------------------------------------------------------------- callbacks
async def owner_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Route every ``owner:*`` callback."""
    query = update.callback_query
    if query is None:
        return
    data = query.data or ""
    parts = data.split(":")
    action = parts[1] if len(parts) > 1 else ""
    if action not in OWNER_ROUTES:
        await safe_answer(update, "⚠️ Unknown action.", show_alert=True)
        return
    low, high = OWNER_ROUTES[action]
    if not (low <= len(parts) <= high):
        await safe_answer(update, "⚠️ Malformed action.", show_alert=True)
        return

    if not is_owner(update.effective_user.id if update.effective_user else 0):
        await safe_answer(update, "🔒 Owner only.", show_alert=True)
        return

    await safe_answer(update)
    db = get_db(context)
    cfg = _cfg(context)
    row = await db.ensure_user(update.effective_user)

    if action == "panel":
        await safe_reply(update, t("owner_panel", "en", name=esc(display_name(update.effective_user))), reply_markup=owner_panel_kb())
        return

    if action == "close":
        await safe_edit(update, "✅ Closed.")
        return

    if action == "dash":
        stats = await db.stats()
        await safe_reply(
            update,
            t(
                "owner_dashboard",
                "en",
                total_users=fmt_number(stats["total_users"], "en"),
                active_users=fmt_number(stats["active_users"], "en"),
                banned_users=fmt_number(stats["banned_users"], "en"),
                total_groups=fmt_number(stats["total_groups"], "en"),
                total_coins=fmt_number(stats["total_coins"], "en"),
                total_xp=fmt_number(stats["total_xp"], "en"),
                game_records=fmt_number(stats["game_records"], "en"),
                broadcasts=fmt_number(stats["broadcasts"], "en"),
            ),
            reply_markup=owner_panel_kb(),
        )
        return

    if action == "users":
        users = await _recent_users(db, 20)
        if not users:
            await safe_reply(update, "No users yet.")
            return
        await safe_reply(update, "👥 <b>Recent users</b> — tap to ban:", reply_markup=owner_users_kb(users))
        return

    if action == "banned":
        banned = await _banned_users(db, 20)
        if not banned:
            await safe_reply(update, t("owner_no_banned", "en"))
            return
        await safe_reply(update, t("owner_banned_list", "en", list="\n".join(
            f"• <code>{item['telegram_id']}</code> {esc(item.get('first_name') or '')}"
            for item in banned
        )), reply_markup=owner_users_kb(banned))
        return

    if action == "userban" and len(parts) >= 3:
        telegram_id = int(parts[2])
        record = await db.get_user(telegram_id)
        if record is None:
            await safe_reply(update, f"❌ User <code>{telegram_id}</code> is unknown.")
            return
        await db.set_ban(int(record["id"]), True, "Banned by owner")
        await safe_reply(update, t("owner_ban_done", "en", uid=telegram_id))
        await log_action(context, "ban", "owner_ban", None, update.effective_user.id, f"uid={telegram_id}")
        return

    if action == "userunban" and len(parts) >= 3:
        telegram_id = int(parts[2])
        record = await db.get_user(telegram_id)
        if record is None:
            await safe_reply(update, f"❌ User <code>{telegram_id}</code> is unknown.")
            return
        await db.set_ban(int(record["id"]), False, "")
        await safe_reply(update, t("owner_unban_done", "en", uid=telegram_id))
        await log_action(context, "info", "owner_unban", None, update.effective_user.id, f"uid={telegram_id}")
        return

    if action == "admins":
        admins = await _global_admins(db)
        listing = [
            {
                "telegram_id": item["telegram_id"],
                "first_name": item.get("first_name"),
                "username": item.get("username"),
            }
            for item in admins
        ]
        owner_row = {"telegram_id": cfg.owner_id, "first_name": "Owner", "username": None} if cfg else {}
        if owner_row.get("telegram_id"):
            listing.insert(0, owner_row)
        await safe_reply(
            update,
            t("owner_admins_list", "en", list="\n".join(
                f"• <code>{item['telegram_id']}</code> {esc(item.get('first_name') or '')}" for item in listing
            )),
            reply_markup=owner_admins_kb(listing),
        )
        return

    if action == "adminadd" and len(parts) >= 3:
        telegram_id = int(parts[2])
        record = await db.get_user(telegram_id)
        if record is None:
            await safe_reply(update, f"❌ User <code>{telegram_id}</code> is unknown.")
            return
        await db.execute(
            "INSERT OR IGNORE INTO admins (chat_id, user_id, level, added_by) VALUES (0, ?, 'owner', ?)",
            (int(record["id"]), int(row["id"])),
        )
        if cfg is not None and telegram_id not in cfg.admin_ids:
            cfg.admin_ids.append(telegram_id)
        await safe_reply(update, t("owner_admin_added", "en", uid=telegram_id))
        return

    if action == "adminrm" and len(parts) >= 3:
        telegram_id = int(parts[2])
        record = await db.get_user(telegram_id)
        if record is None:
            await safe_reply(update, f"❌ User <code>{telegram_id}</code> is unknown.")
            return
        await db.execute("DELETE FROM admins WHERE chat_id = 0 AND user_id = ?", (int(record["id"]),))
        if cfg is not None and telegram_id in cfg.admin_ids:
            cfg.admin_ids.remove(telegram_id)
        await safe_reply(update, t("owner_admin_removed", "en", uid=telegram_id))
        return

    if action == "maint":
        current = await db.get_setting("maintenance", "off")
        value = "off" if current == "on" else "on"
        await db.set_setting("maintenance", value)
        text = t("owner_maintenance_on", "en") if value == "on" else t("owner_maintenance_off", "en")
        await safe_reply(update, text, reply_markup=owner_maintenance_kb(value == "on"))
        await log_action(context, "info", "maintenance", None, update.effective_user.id, value)
        return

    if action == "settings":
        await settings_command(update, context)
        return

    if action == "groups":
        groups = await db.all_groups(50)
        if not groups:
            await safe_reply(update, "👥 No groups yet — add the bot to a group.")
            return
        listing = "\n".join(
            f"• {esc(str(group.get('title') or group['chat_id']))} — <code>{group['chat_id']}</code> "
            f"{'🟢' if group.get('is_active') else '🔴'}"
            for group in groups
        )
        await safe_reply(
            update,
            t("owner_groups", "en", count=len(groups), list=listing),
            reply_markup=owner_groups_kb(groups),
        )
        return

    if action == "group" and len(parts) >= 3:
        chat_id = int(parts[2])
        group = await db.get_group(chat_id)
        if group is None:
            await safe_reply(update, "❌ Unknown group.")
            return
        new_value = 0 if int(group.get("is_active") or 0) else 1
        await db.update_group(chat_id, is_active=new_value)
        state_text = "active 🟢" if new_value else "disabled 🔴"
        await safe_reply(
            update,
            f"👥 <b>{esc(str(group.get('title') or chat_id))}</b>\n"
            f"Chat ID: <code>{chat_id}</code>\n"
            f"Status: <b>{state_text}</b>\n"
            f"Anti-link: {'ON' if group.get('anti_link') else 'OFF'} | "
            f"Captcha: {'ON' if group.get('captcha') else 'OFF'} | "
            f"Slow mode: {group.get('slow_mode') or 0}s",
        )
        await log_action(context, "info", "owner_group", None, update.effective_user.id, f"chat={chat_id} active={new_value}")
        return

    if action == "backup":
        await backup_command(update, context)
        return

    if action == "logs":
        await logs_command(update, context)
        return

    if action == "errors":
        await errors_command(update, context)
        return

    if action == "restart":
        await restart_command(update, context)
        return

    if action == "broadcast":
        if len(parts) == 2:
            context.bot_data.setdefault("owner_input", {})[update.effective_user.id] = {"action": "broadcast"}
            await safe_reply(update, t("owner_broadcast_prompt", "en"))
            return
        if parts[2] == "send":
            message = context.bot_data.get("owner_pending_broadcast", {}).pop(update.effective_user.id, None)
            if not message:
                await safe_reply(update, "⚠️ No broadcast text stored. Send the message again.")
                return
            await _run_broadcast(update, context, message, row)
            return
        if parts[2] == "cancel":
            context.bot_data.get("owner_pending_broadcast", {}).pop(update.effective_user.id, None)
            await safe_reply(update, "🚫 Broadcast cancelled.")
            return
        return

    if action == "report" and len(parts) >= 5:
        telegram_id = int(parts[2])
        chat_id = int(parts[3])
        verdict = parts[4]
        record = await db.get_user(telegram_id)
        if record is None:
            await safe_reply(update, f"❌ User <code>{telegram_id}</code> is unknown.")
            return
        if verdict == "ban":
            await db.set_ban(int(record["id"]), True, "Reported in group")
            await safe_reply(update, t("owner_ban_done", "en", uid=telegram_id))
        elif verdict == "mute":
            try:
                from datetime import datetime, timedelta, timezone

                from handlers.moderation import MUTE_PERMS

                until = int((datetime.now(timezone.utc) + timedelta(hours=6)).timestamp())
                await context.bot.restrict_chat_member(
                    chat_id, telegram_id, permissions=MUTE_PERMS, until_date=until
                )
                await safe_reply(update, f"🔇 User <code>{telegram_id}</code> muted for 6h in <code>{chat_id}</code>.")
            except (BadRequest, Forbidden, TelegramError) as exc:
                await safe_reply(update, f"⚠️ Could not mute: <code>{esc(str(exc))}</code>")
        else:
            await safe_reply(update, f"🙂 Report for <code>{telegram_id}</code> ignored.")
        await log_action(context, "info", "owner_report_action", None, update.effective_user.id, f"uid={telegram_id} act={verdict}")
        return

    await safe_reply(update, "⚠️ Unknown action.")


def register(app: Application) -> None:
    """Register the owner handlers."""
    app.add_handler(CommandHandler("owner", owner_panel_command))
    app.add_handler(CommandHandler("broadcast", broadcast_command))
    app.add_handler(CommandHandler("banuser", ban_user_command))
    app.add_handler(CommandHandler("unbanuser", unban_user_command))
    app.add_handler(CommandHandler("addadmin", add_admin_command))
    app.add_handler(CommandHandler("rmadmin", remove_admin_command))
    app.add_handler(CommandHandler("maintenance", maintenance_command))
    app.add_handler(CommandHandler("dbbackup", backup_command))
    app.add_handler(CommandHandler("logs", logs_command))
    app.add_handler(CommandHandler("errors", errors_command))
    app.add_handler(CommandHandler("restart", restart_command))
    app.add_handler(CommandHandler("settings", settings_command))
    app.add_handler(CommandHandler("setkey", set_key_command))
    app.add_handler(CallbackQueryHandler(owner_callback, pattern=r"^owner:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, owner_input_handler), group=0)
