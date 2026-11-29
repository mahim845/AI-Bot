"""
Economy system for BMT ULTIMATE AI: wallet, XP/levels, daily bonus, coin
transfer, shop, inventory, leaderboard and transaction history.

Every balance mutation runs inside a SQLite transaction so a reward can never
be granted twice and a transfer can never be applied only partially.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from telegram import Update
from telegram.error import BadRequest, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from keyboards.inline import leaderboard_kb, shop_kb
from services.economy import (
    SHOP_ITEMS,
    boost_active,
    grant_item,
    item_description,
    item_name,
    vip_active,
)
from utils.helpers import (
    display_name,
    esc,
    fmt_dt,
    fmt_number,
    get_db,
    guard,
    log_action,
    parse_int,
    progress_bar,
    safe_answer,
    safe_edit,
    safe_reply,
)
from utils.language import t

log = logging.getLogger("bmt.economy")

METRIC_LABELS = {"coins": "Coins", "xp": "XP", "level": "Level"}

#: action -> (min_parts, max_parts) of the callback data this module serves.
ECON_ROUTES: dict[str, tuple[int, int]] = {
    "shop": (2, 2),
    "inv": (2, 2),
    "buy": (3, 3),
    "lb": (3, 3),
}


# ---------------------------------------------------------------- balance
async def show_balance(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /balance."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    economy = await db.get_economy(int(row["id"]))
    bar = progress_bar(int(economy.get("xp_into_level", 0)), int(economy.get("xp_needed", 100)))
    extras = []
    if vip_active(economy):
        extras.append("⭐ VIP active")
    if boost_active(economy):
        extras.append("💰 2x boost active")
    tag = economy.get("display_tag")
    header = f"{esc(tag)} " if tag else ""
    await safe_reply(
        update,
        t(
            "balance_text",
            lang,
            coins=fmt_number(economy.get("coins", 0), lang),
            xp=fmt_number(economy.get("xp", 0), lang),
            level=economy.get("level", 1),
            bar=bar,
            need=fmt_number(economy.get("xp_needed", 100), lang),
        ),
    )
    if extras:
        await safe_reply(update, f"{header}• " + " | ".join(extras))


async def daily_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /daily — claim the daily bonus once per 24 hours."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    cfg = get_cfg_safe(context)
    result = await db.claim_daily(
        int(row["id"]), cfg["daily_reward"], cfg["daily_streak_bonus"]
    )
    if not result.get("claimed"):
        left = "24h"
        await safe_reply(update, t("daily_claimed", lang, left=left))
        return
    await safe_reply(
        update,
        t(
            "daily_success",
            lang,
            reward=fmt_number(result.get("reward", 0), lang),
            bonus=fmt_number(result.get("bonus", 0), lang),
            coins=fmt_number(result.get("coins", 0), lang),
        ),
    )
    await log_action(context, "info", "daily", update.effective_chat.id, update.effective_user.id)


def get_cfg_safe(context: ContextTypes.DEFAULT_TYPE) -> dict:
    """Economy tuning values (with safe fallbacks)."""
    cfg = context.bot_data.get("cfg")
    return {
        "daily_reward": int(getattr(cfg, "daily_reward", 250) or 250),
        "daily_streak_bonus": int(getattr(cfg, "daily_streak_bonus", 50) or 50),
        "max_transfer": int(getattr(cfg, "max_transfer", 100000) or 100000),
        "fee_percent": int(getattr(cfg, "transfer_fee_percent", 2) or 0),
    }


# --------------------------------------------------------------- transfer
async def transfer_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /transfer <@user|user_id> <amount>."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    args = list(context.args or [])
    if len(args) < 2:
        await safe_reply(update, t("transfer_usage", lang))
        return

    amount = parse_int(args, 1)
    if amount is None:
        await safe_reply(update, t("transfer_usage", lang))
        return

    cfg = get_cfg_safe(context)
    if amount > cfg["max_transfer"]:
        await safe_reply(
            update,
            f"❌ Maximum transfer is <b>{fmt_number(cfg['max_transfer'], lang)}</b> coins.",
        )
        return

    db = get_db(context)
    target = await _resolve_recipient(update, context, args[0])
    if target is None:
        await safe_reply(update, t("err_user_not_found", lang))
        return
    if int(target["id"]) == int(row["id"]):
        await safe_reply(update, "❌ You cannot send coins to yourself.")
        return

    result = await db.transfer(
        int(row["id"]), int(target["id"]), amount, cfg["fee_percent"]
    )
    if not result.get("ok"):
        reason = result.get("reason")
        text = {
            "insufficient": "You do not have enough coins.",
            "invalid_amount": "Invalid amount.",
        }.get(reason, "Transfer failed.")
        await safe_reply(update, t("transfer_fail", lang, reason=text))
        return

    await safe_reply(
        update,
        t(
            "transfer_success",
            lang,
            sent=fmt_number(result["sent"], lang),
            name=esc(display_name(target)),
            fee=fmt_number(result["fee"], lang),
            received=fmt_number(result["received"], lang),
            balance=fmt_number(result["sender_balance"], lang),
        ),
    )
    try:
        await context.bot.send_message(
            int(target["id"]),
            f"🪙 You received <b>{fmt_number(result['received'], lang)}</b> coins from "
            f"{esc(display_name(update.effective_user))}.",
        )
    except (BadRequest, TelegramError):
        pass
    await log_action(
        context, "info", "transfer", update.effective_chat.id, update.effective_user.id,
        f"to={target['id']} amount={amount}",
    )


async def _resolve_recipient(update: Update, context: ContextTypes.DEFAULT_TYPE, raw: str) -> Optional[dict]:
    """Find a user by id or @username (globally or inside the current chat)."""
    db = get_db(context)
    text = str(raw).strip().lstrip("@")
    if text.isdigit():
        record = await db.get_user(int(text))
        if record:
            return record
        try:
            candidate = await context.bot.get_chat(update.effective_chat.id, int(text))
            return await db.ensure_user(candidate)
        except (BadRequest, TelegramError):
            return None
    try:
        candidate = await context.bot.get_chat(update.effective_chat.id, text)
        return await db.ensure_user(candidate)
    except (BadRequest, TelegramError):
        pass
    rows = await db.fetchall("SELECT * FROM users WHERE username = ? COLLATE NOCASE", (text,))
    return dict(rows[0]) if rows else None


# ------------------------------------------------------------------ shop
async def show_shop(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /shop."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    economy = await db.get_economy(int(row["id"]))
    lines = [t("shop_header", lang), f"💰 Balance: <b>{fmt_number(economy.get('coins', 0), lang)}</b>", ""]
    for key, item in SHOP_ITEMS.items():
        lines.append(f"<b>{esc(item_name(key, lang))}</b> — {fmt_number(item['price'], lang)} 🪙")
        lines.append(f"   {esc(item_description(key, lang))}")
    await safe_reply(update, "\n".join(lines), reply_markup=shop_kb(lang))


async def buy_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /buy <item>."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    args = list(context.args or [])
    if not args:
        await show_shop(update, context)
        return
    key = args[0].strip().lower()
    if key not in SHOP_ITEMS:
        await safe_reply(update, t("buy_fail", lang, reason="Unknown item."))
        return
    price = int(SHOP_ITEMS[key]["price"])
    db = get_db(context)
    if not await db.spend(int(row["id"]), price, "shop", key):
        await safe_reply(update, t("buy_fail", lang, reason="Not enough coins."))
        return
    await grant_item(db, int(row["id"]), key)
    economy = await db.get_economy(int(row["id"]))
    await safe_reply(
        update,
        t(
            "buy_success",
            lang,
            item=esc(item_name(key, lang)),
            price=fmt_number(price, lang),
            coins=fmt_number(economy.get("coins", 0), lang),
        ),
    )
    await log_action(
        context, "info", "buy", update.effective_chat.id, update.effective_user.id, key
    )


async def show_inventory(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /inventory."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    items = await db.inventory(int(row["id"]))
    if not items:
        await safe_reply(update, t("inventory_empty", lang), reply_markup=shop_kb(lang))
        return
    lines = [t("inventory_header", lang), ""]
    for item in items:
        lines.append(f"• {esc(item_name(item['item_key'], lang))} ×{item['qty']}")
    economy = await db.get_economy(int(row["id"]))
    lines.append("")
    lines.append(f"🪙 Coins: <b>{fmt_number(economy.get('coins', 0), lang)}</b>")
    lines.append(f"⭐ Spins left: <b>{economy.get('spins', 0)}</b>")
    await safe_reply(update, "\n".join(lines), reply_markup=shop_kb(lang))


# ------------------------------------------------------------ leaderboard
async def show_leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /leaderboard."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    entries = await db.leaderboard("coins", 10)
    if not entries:
        await safe_reply(update, t("leaderboard_empty", lang))
        return
    lines = [t("leaderboard_header", lang, metric=METRIC_LABELS["coins"]), ""]
    for index, entry in enumerate(entries, start=1):
        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(index, "▫️")
        name = entry.get("first_name") or (("@" + entry["username"]) if entry.get("username") else entry["telegram_id"])
        lines.append(
            f"{medal} <b>{index}.</b> {esc(str(name))} — 🪙 {fmt_number(entry['coins'], lang)} "
            f"⭐ {fmt_number(entry['xp'], lang)} 🏅 L{entry['level']}"
        )
    await safe_reply(update, "\n".join(lines), reply_markup=leaderboard_kb("coins"))


# ---------------------------------------------------------- transactions
async def show_transactions(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /transactions."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    rows = await db.transactions(int(row["id"]), 12)
    if not rows:
        await safe_reply(update, t("transactions_empty", lang))
        return
    lines = [t("transactions_header", lang), ""]
    for item in rows:
        amount = int(item.get("amount") or 0)
        sign = "+" if amount >= 0 else ""
        lines.append(
            f"• {fmt_dt(item.get('created_at'), lang)} — <b>{esc(item.get('kind', ''))}</b> "
            f"{sign}{fmt_number(amount, lang)} 🪙 (balance {fmt_number(item.get('balance_after', 0), lang)})"
        )
    await safe_reply(update, "\n".join(lines))


# --------------------------------------------------------------- profile
async def show_profile(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /profile."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    economy = await db.get_economy(int(row["id"]))
    scores = await db.game_scores(int(row["id"]))
    wins = sum(int(s.get("wins", 0)) for s in scores)
    losses = sum(int(s.get("losses", 0)) for s in scores)
    tag = economy.get("display_tag")
    header = f"{esc(tag)}\n" if tag else ""
    await safe_reply(
        update,
        header
        + t(
            "profile_text",
            lang,
            name=esc(display_name(update.effective_user)),
            uid=row["telegram_id"],
            level=economy.get("level", 1),
            xp=fmt_number(economy.get("xp", 0), lang),
            coins=fmt_number(economy.get("coins", 0), lang),
            games=len(scores),
            wins=wins,
            losses=losses,
            warnings=int(row.get("warnings_count") or 0),
            joined=fmt_dt(row.get("created_at"), lang),
        ),
    )


# -------------------------------------------------------------- callbacks
async def economy_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the economy inline buttons."""
    query = update.callback_query
    if query is None:
        return
    data = query.data or ""
    parts = data.split(":")
    action = parts[1] if len(parts) > 1 else ""
    if action not in ECON_ROUTES:
        await safe_answer(update, "⚠️ Unknown action.", show_alert=True)
        return

    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    await safe_answer(update)

    if action == "shop":
        await show_shop(update, context)
        return
    if action == "inv":
        await show_inventory(update, context)
        return
    if action == "buy" and len(parts) > 2:
        key = parts[2].lower()
        if key not in SHOP_ITEMS:
            await safe_reply(update, t("buy_fail", lang, reason="Unknown item."))
            return
        price = int(SHOP_ITEMS[key]["price"])
        db = get_db(context)
        if not await db.spend(int(row["id"]), price, "shop", key):
            await safe_reply(update, t("buy_fail", lang, reason="Not enough coins."))
            return
        await grant_item(db, int(row["id"]), key)
        economy = await db.get_economy(int(row["id"]))
        await safe_reply(
            update,
            t(
                "buy_success",
                lang,
                item=esc(item_name(key, lang)),
                price=fmt_number(price, lang),
                coins=fmt_number(economy.get("coins", 0), lang),
            ),
        )
        await log_action(context, "info", "buy", update.effective_chat.id, update.effective_user.id, key)
        return
    if action == "lb" and len(parts) > 2:
        metric = parts[2].lower()
        if metric not in METRIC_LABELS:
            metric = "coins"
        db = get_db(context)
        entries = await db.leaderboard(metric, 10)
        if not entries:
            await safe_reply(update, t("leaderboard_empty", lang))
            return
        lines = [t("leaderboard_header", lang, metric=METRIC_LABELS[metric]), ""]
        for index, entry in enumerate(entries, start=1):
            medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(index, "▫️")
            name = entry.get("first_name") or (("@" + entry["username"]) if entry.get("username") else entry["telegram_id"])
            lines.append(
                f"{medal} <b>{index}.</b> {esc(str(name))} — 🪙 {fmt_number(entry['coins'], lang)} "
                f"⭐ {fmt_number(entry['xp'], lang)} 🏅 L{entry['level']}"
            )
        await safe_reply(update, "\n".join(lines), reply_markup=leaderboard_kb(metric))
        return

    await safe_reply(update, t("err_generic", lang))


def register(app: Application) -> None:
    """Register the economy handlers."""
    app.add_handler(CommandHandler("balance", show_balance))
    app.add_handler(CommandHandler("wallet", show_balance))
    app.add_handler(CommandHandler("daily", daily_command))
    app.add_handler(CommandHandler("transfer", transfer_command))
    app.add_handler(CommandHandler("shop", show_shop))
    app.add_handler(CommandHandler("buy", buy_command))
    app.add_handler(CommandHandler("inventory", show_inventory))
    app.add_handler(CommandHandler("leaderboard", show_leaderboard))
    app.add_handler(CommandHandler("ranks", show_leaderboard))
    app.add_handler(CommandHandler("transactions", show_transactions))
    app.add_handler(CommandHandler("profile", show_profile))
    app.add_handler(CallbackQueryHandler(economy_callback, pattern=r"^econ:"))
