"""
Start, help, language and general bot commands for BMT ULTIMATE AI.
"""

from __future__ import annotations

import logging
import time

from telegram import Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler, filters

from keyboards.inline import game_menu_kb, language_kb, main_menu_kb
from keyboards.menus import BTN_AI, BTN_BALANCE, BTN_GAMES, BTN_GROUP, BTN_HELP, BTN_LANG, BTN_LB, BTN_PROFILE, BTN_SHOP, BTN_TOOLS, group_menu, main_menu, remove_keyboard, tools_menu
from utils.helpers import esc, fmt_number, get_db, guard, safe_answer, safe_edit, safe_reply
from utils.language import LANG_NAMES, normalize_lang, t

log = logging.getLogger("bmt.start")

#: action -> (min_parts, max_parts) of the callback data this module serves.
START_ROUTES: dict[str, tuple[int, int]] = {
    "bn": (2, 2),      # lang:bn
    "en": (2, 2),      # lang:en
    "help": (2, 2),    # menu:help
    "games": (2, 2),   # menu:games
}

HELP_SECTIONS: list[tuple[str, list[str]]] = [
    (
        "🤖 AI",
        [
            "/ai &lt;prompt&gt; — one-shot AI text",
            "/chat — start a contextual AI conversation",
            "/clear — clear the AI conversation context",
            "/imagine &lt;prompt&gt; — generate an AI image",
            "/translate &lt;text&gt; — translate (use /translate to bn|en)",
            "/summarize &lt;text&gt; — summarise a text",
            "/code &lt;task&gt; — code assistant",
            "/ask &lt;question&gt; — question answering",
        ],
    ),
    (
        "🛡 Moderation",
        [
            "/ban, /unban — ban or unban a user",
            "/mute, /unmute — mute or unmute a user",
            "/kick — kick a user from the group",
            "/restrict &lt;minutes&gt; — restrict a user",
            "/warn, /warnings, /resetwarn — warning system",
            "/purge — delete recent messages",
            "/pin, /unpin — pin or unpin a message",
            "/promote, /demote — promote or demote an admin",
        ],
    ),
    (
        "👥 Group management",
        [
            "/adminlist — list the admins",
            "/rules — show the group rules",
            "/setrules &lt;text&gt; — set the group rules",
            "/note, /notes — group notes",
            "/setwelcome, /setgoodbye — custom welcome/goodbye text",
            "/antilink, /antispam, /antiflood, /antiforward — protections",
            "/wordfilter &lt;add|del|list&gt; — custom word filter",
            "/captcha — toggle CAPTCHA verification",
            "/slowmode &lt;seconds&gt; — set slow mode",
            "/autodelete &lt;seconds&gt; — auto delete bot messages",
            "/afk [reason] — set AFK",
            "/report — report a user (reply to a message)",
            "/adminpanel — open the group admin panel",
        ],
    ),
    (
        "💰 Economy",
        [
            "/balance — wallet, XP and level",
            "/daily — claim the daily bonus",
            "/transfer @user &lt;amount&gt; — send coins",
            "/shop, /buy &lt;item&gt;, /inventory — items",
            "/leaderboard — top players",
            "/transactions — transaction history",
            "/profile — your statistics",
        ],
    ),
    (
        "🎮 Games",
        [
            "/guess — number guess",
            "/rps — rock paper scissors",
            "/dice — dice roller",
            "/quiz — quiz challenge",
            "/math — math challenge",
            "/scramble — word scramble",
            "/riddle — riddle",
            "/coin — coin flip",
            "/tictactoe — tic tac toe",
            "/multiquiz — multiplayer quiz",
        ],
    ),
    (
        "🖤 Owner",
        [
            "/owner — open the owner control panel",
            "/broadcast — broadcast a message",
            "/maintenance — toggle maintenance mode",
            "/dbbackup — create and send a database backup",
            "/logs, /errors — activity and error logs",
            "/restart — restart instructions",
        ],
    ),
    (
        "ℹ️ General",
        [
            "/start — start the bot",
            "/help — this help menu",
            "/about — about the bot",
            "/language — change the language",
            "/ping — bot latency",
            "/stats — bot statistics",
            "/id, /info — user or chat information",
            "/cancel — cancel the current action",
        ],
    ),
]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start in private and in groups."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    chat = update.effective_chat

    if chat and chat.type in ("group", "supergroup"):
        await db.ensure_group(chat)
        await safe_reply(update, t("start_group", lang))
        return

    await safe_reply(
        update,
        t("start_private", lang),
        reply_markup=main_menu_kb(),
    )
    await safe_reply(update, "👇 <b>Quick menu</b>", reply_markup=main_menu(lang))


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /help."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    lines = ["🖤 <b>BMT ULTIMATE AI</b> — <b>BLACK MATRIX TRIBUNAL</b>", ""]
    for title, commands in HELP_SECTIONS:
        lines.append(f"<b>{title}</b>")
        lines.extend(commands)
        lines.append("")
    lines.append(f"🌐 Language: <b>{LANG_NAMES.get(lang, lang)}</b> — use /language to change.")
    await safe_reply(update, "\n".join(lines), reply_markup=main_menu_kb())


async def about(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /about."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    cfg = context.bot_data.get("cfg")
    support = getattr(cfg, "support_username", "") if cfg else ""
    text = (
        "🖤 <b>BMT ULTIMATE AI</b>\n"
        "<b>BLACK MATRIX TRIBUNAL</b>\n\n"
        "A premium Telegram bot combining group management, moderation, "
        "AI assistants, an economy system and 10 playable games.\n\n"
        "<b>Engine:</b> Python + python-telegram-bot + SQLite\n"
        "<b>AI:</b> text + image generation\n"
        "<b>Games:</b> 10 fully playable\n"
        f"<b>Support:</b> {('@' + support) if support else '—'}"
    )
    if lang == "bn":
        text = (
            "🖤 <b>BMT ULTIMATE AI</b>\n"
            "<b>BLACK MATRIX TRIBUNAL</b>\n\n"
            "গ্রুপ ম্যানেজমেন্ট, মডারেশন, AI সহকারী, ইকোনমি সিস্টেম এবং ১০টি গেমের "
            "প্রিমিয়াম টেলিগ্রাম বট।\n\n"
            "<b>ইঞ্জিন:</b> Python + python-telegram-bot + SQLite\n"
            "<b>AI:</b> টেক্সট ও ইমেজ জেনারেশন\n"
            "<b>গেম:</b> ১০টি সম্পূর্ণ খেলযোগ্য\n"
            f"<b>সাপোর্ট:</b> {('@' + support) if support else '—'}"
        )
    await safe_reply(update, text, reply_markup=main_menu_kb())


async def language_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /language — ask which language to use."""
    row = await guard(update, context)
    if row is None:
        return
    await safe_reply(update, t("language_prompt", row.get("language") or "en"), reply_markup=language_kb())


async def set_language_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /setlang en|bn."""
    row = await guard(update, context)
    if row is None:
        return
    args = context.args or []
    if not args:
        await language_command(update, context)
        return
    lang = normalize_lang(args[0])
    db = get_db(context)
    await db.set_language(int(row["id"]), lang)
    await safe_reply(update, t("language_set", lang))


async def ping(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /ping."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    started = time.perf_counter()
    await context.bot.get_me()
    bot_ms = int((time.perf_counter() - started) * 1000)
    db = get_db(context)
    started = time.perf_counter()
    await db.fetchval("SELECT 1", (), 0)
    db_ms = int((time.perf_counter() - started) * 1000)
    await safe_reply(update, t("ping_text", lang, ms=bot_ms, dbms=db_ms))


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /stats — public bot statistics."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    data = await db.stats()
    await safe_reply(
        update,
        (
            "📊 <b>BMT ULTIMATE AI — Stats</b>\n"
            f"👥 Users: <b>{fmt_number(data['total_users'], lang)}</b>\n"
            f"🟢 Active (24h): <b>{fmt_number(data['active_users'], lang)}</b>\n"
            f"👥 Groups: <b>{fmt_number(data['total_groups'], lang)}</b>\n"
            f"🪙 Coins in circulation: <b>{fmt_number(data['total_coins'], lang)}</b>\n"
            f"⭐ Total XP: <b>{fmt_number(data['total_xp'], lang)}</b>"
        ),
    )


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /cancel — abort any pending interactive input."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    user_id = update.effective_user.id if update.effective_user else 0
    context.bot_data.get("ai_input", {}).pop(user_id, None)
    context.bot_data.get("owner_input", {}).pop(user_id, None)
    await safe_reply(update, t("cancelled", lang), reply_markup=remove_keyboard())


async def language_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the language buttons."""
    query = update.callback_query
    if query is None:
        return
    await safe_answer(update)
    parts = (query.data or "").split(":")
    lang = normalize_lang(parts[1] if len(parts) > 1 else "en")
    if update.effective_user is None:
        return
    db = get_db(context)
    user = await db.ensure_user(update.effective_user)
    await db.set_language(int(user["id"]), lang)
    await safe_edit(update, t("language_set", lang))
    await safe_reply(update, t("start_private", lang), reply_markup=main_menu(lang))


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the generic inline menu buttons."""
    query = update.callback_query
    if query is None:
        return
    await safe_answer(update)
    data = query.data or ""
    parts = data.split(":")
    action = parts[1] if len(parts) > 1 else ""
    if action not in START_ROUTES:
        await safe_answer(update, "⚠️ Unknown action.", show_alert=True)
        return

    if action == "help":
        await help_command(update, context)
        return
    if action == "games":
        await safe_reply(update, "🎮 <b>Games</b>\nPick a game to play:", reply_markup=game_menu_kb())
        return
    await safe_reply(update, "🖤 <b>BMT ULTIMATE AI</b>", reply_markup=main_menu_kb())


MENU_ROUTES: dict[str, str] = {
    BTN_BALANCE: "balance",
    BTN_LB: "leaderboard",
    BTN_SHOP: "shop",
    BTN_PROFILE: "profile",
    BTN_AI: "ai_chat",
    "🧠 AI Chat": "ai_chat",
    BTN_GAMES: "games",
    BTN_TOOLS: "tools",
    BTN_GROUP: "group",
    BTN_HELP: "help",
    BTN_LANG: "language",
    "🖼 AI Image": "ai_image",
    "🌐 Translate": "ai_translate",
    "📝 Summarize": "ai_summarize",
    "💻 Code": "ai_code",
    "❓ Ask AI": "ai_ask",
    "📜 Rules": "group_rules",
    "🗒 Notes": "group_notes",
    "👑 Admins": "group_admins",
    "💬 Chat Info": "group_info",
    "🧹 Protection": "group_protection",
    "⬅️ Back": "back",
}


async def menu_router(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Route reply-keyboard button presses to the matching feature."""
    message = update.effective_message
    if message is None or not message.text:
        return
    action = MENU_ROUTES.get(message.text.strip())
    if action is None:
        return

    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"

    if action == "balance":
        from handlers.economy import show_balance

        await show_balance(update, context)
    elif action == "leaderboard":
        from handlers.economy import show_leaderboard

        await show_leaderboard(update, context)
    elif action == "shop":
        from handlers.economy import show_shop

        await show_shop(update, context)
    elif action == "profile":
        from handlers.economy import show_profile

        await show_profile(update, context)
    elif action == "ai_chat":
        from handlers.ai import start_ai_chat

        await start_ai_chat(update, context)
    elif action == "ai_image":
        await request_ai_input(update, context, "image")
    elif action == "ai_translate":
        await request_ai_input(update, context, "translate")
    elif action == "ai_summarize":
        await request_ai_input(update, context, "summarize")
    elif action == "ai_code":
        await request_ai_input(update, context, "code")
    elif action == "ai_ask":
        await request_ai_input(update, context, "ask")
    elif action == "games":
        await safe_reply(update, "🎮 <b>Games</b>\nPick a game to play:", reply_markup=game_menu_kb())
    elif action == "tools":
        await safe_reply(update, "🛠️ <b>AI Tools</b>", reply_markup=tools_menu(lang))
    elif action == "group":
        await safe_reply(update, "👥 <b>Group tools</b>", reply_markup=group_menu(lang))
    elif action == "group_rules":
        from handlers.group import show_rules

        await show_rules(update, context)
    elif action == "group_notes":
        from handlers.group import show_notes

        await show_notes(update, context)
    elif action == "group_admins":
        from handlers.admin import show_admin_list

        await show_admin_list(update, context)
    elif action == "group_info":
        from handlers.admin import show_chat_info

        await show_chat_info(update, context)
    elif action == "group_protection":
        from handlers.group import show_protection_status

        await show_protection_status(update, context)
    elif action == "language":
        await safe_reply(update, t("language_prompt", lang), reply_markup=language_kb())
    elif action == "back":
        await safe_reply(update, "🖤 <b>BMT ULTIMATE AI</b>", reply_markup=main_menu(lang))
    elif action == "help":
        await help_command(update, context)


async def request_ai_input(update: Update, context: ContextTypes.DEFAULT_TYPE, mode: str) -> None:
    """Ask the user for the text an AI tool should work on."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    user_id = update.effective_user.id if update.effective_user else 0
    context.bot_data.setdefault("ai_input", {})[user_id] = {
        "mode": mode,
        "lang": lang,
        "created": time.time(),
    }
    prompts = {
        "image": "🖼 Send the image prompt you want (English works best).",
        "translate": "🌐 Send the text to translate.",
        "summarize": "📝 Send the text to summarise.",
        "code": "💻 Describe the code you need.",
        "ask": "❓ Ask your question.",
    }
    await safe_reply(update, prompts.get(mode, "Send your text."))


def register(app: Application) -> None:
    """Register the start/general handlers."""
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("about", about))
    app.add_handler(CommandHandler("language", language_command))
    app.add_handler(CommandHandler("setlang", set_language_command))
    app.add_handler(CommandHandler("ping", ping))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("cancel", cancel_command))
    app.add_handler(CallbackQueryHandler(language_callback, pattern=r"^lang:"))
    app.add_handler(CallbackQueryHandler(menu_callback, pattern=r"^menu:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, menu_router), group=1)
