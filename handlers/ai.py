"""
AI features for BMT ULTIMATE AI.

Provides one-shot text generation, a contextual AI conversation, image
generation, translation, summarisation, a code assistant and Q&A. All provider
calls go through :mod:`services.text_ai` / :mod:`services.image_ai`, which
apply timeouts and never expose secrets.
"""

from __future__ import annotations

import io
import logging
from typing import Any, Optional

from telegram import Update
from telegram.constants import ChatAction
from telegram.error import BadRequest, Forbidden, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from keyboards.inline import ai_menu_kb
from services.image_ai import ImageAIError
from services.text_ai import AIServiceError
from utils.helpers import (
    chunk_text,
    esc,
    get_ai,
    get_db,
    guard,
    log_action,
    safe_answer,
    safe_edit,
    safe_reply,
    truncate,
)
from utils.language import t

log = logging.getLogger("bmt.ai")

TARGET_LANGS = {"bn", "en"}

#: action -> (min_parts, max_parts) of the callback data this module serves.
AI_ROUTES: dict[str, tuple[int, int]] = {
    "menu": (2, 2),
    "close": (2, 2),
    "chat": (2, 2),
    "chatstop": (2, 2),
    "clear": (2, 2),
    "image": (2, 2),
}


# ------------------------------------------------------------------ helpers
async def _typing(context: ContextTypes.DEFAULT_TYPE, chat_id: int) -> None:
    try:
        await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
    except (BadRequest, Forbidden, TelegramError):
        pass


async def _send_long(update: Update, text: str, **kwargs: Any) -> None:
    """Send a possibly long answer in Telegram-safe chunks."""
    for chunk in chunk_text(text, 4000):
        await safe_reply(update, chunk, **kwargs)


async def _store_context(db: Any, user_row_id: int, role: str, content: str, keep: int) -> None:
    await db.execute(
        "INSERT INTO ai_context (user_id, role, content) VALUES (?, ?, ?)",
        (int(user_row_id), role, content),
    )
    await db.execute(
        """
        DELETE FROM ai_context
         WHERE user_id = ? AND id NOT IN (
            SELECT id FROM ai_context WHERE user_id = ? ORDER BY id DESC LIMIT ?
         )
        """,
        (int(user_row_id), int(user_row_id), int(keep)),
    )


async def _load_context(db: Any, user_row_id: int, limit: int) -> list[tuple[str, str]]:
    rows = await db.fetchall(
        "SELECT role, content FROM ai_context WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (int(user_row_id), int(limit)),
    )
    history = [(row["role"], row["content"]) for row in reversed(rows)]
    return history


# ---------------------------------------------------------------- commands
async def ai_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /ai <prompt> — one-shot text generation."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    prompt = " ".join(context.args or []).strip()
    if not prompt:
        await safe_reply(update, t("ai_usage", lang, usage="/ai <your question or prompt>"))
        return

    ai = get_ai(context)
    await _typing(context, update.effective_chat.id)
    try:
        answer = await ai.text.generate(prompt)
    except AIServiceError as exc:
        await safe_reply(update, t("ai_error", lang, reason=esc(str(exc))))
        await log_action(context, "error", "ai_text", update.effective_chat.id, update.effective_user.id, str(exc))
        return
    await _send_long(update, answer)


async def start_ai_chat(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /chat — toggle the contextual AI conversation."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    user_id = int(row["id"])
    chat_id = update.effective_chat.id

    existing = await db.fetchone(
        "SELECT id FROM ai_sessions WHERE user_id = ? AND chat_id = ? AND status = 'active' "
        "ORDER BY id DESC LIMIT 1",
        (user_id, chat_id),
    )
    if existing:
        await db.execute(
            "UPDATE ai_sessions SET status = 'ended', updated_at = datetime('now') WHERE id = ?",
            (int(existing["id"]),),
        )
        await safe_reply(update, t("ai_chat_stopped", lang))
        return

    await db.execute(
        "INSERT INTO ai_sessions (user_id, chat_id, status, model) VALUES (?, ?, 'active', ?)",
        (user_id, chat_id, get_ai(context).cfg.ai_model),
    )
    await safe_reply(update, t("ai_chat_started", lang))


async def clear_ai_context(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /clear — wipe the stored conversation context."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    db = get_db(context)
    await db.execute("DELETE FROM ai_context WHERE user_id = ?", (int(row["id"]),))
    await safe_reply(update, t("ai_chat_cleared", lang))


async def imagine_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /imagine <prompt> — generate an image."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    prompt = " ".join(context.args or []).strip()
    if not prompt:
        await safe_reply(update, t("ai_usage", lang, usage="/imagine <description of the image>"))
        return
    await _generate_image(update, context, prompt, lang)


async def translate_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /translate <text> [bn|en]."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    args = list(context.args or [])
    target = lang if lang in TARGET_LANGS else "en"
    if args and args[-1].lower() in TARGET_LANGS:
        target = args[-1].lower()
        args = args[:-1]
    text = " ".join(args).strip()
    if not text:
        await safe_reply(update, t("ai_usage", lang, usage="/translate <text> [bn|en]"))
        return

    ai = get_ai(context)
    await _typing(context, update.effective_chat.id)
    try:
        answer = await ai.text.translate(text, target)
    except AIServiceError as exc:
        await safe_reply(update, t("ai_error", lang, reason=esc(str(exc))))
        return
    await _send_long(update, f"🌐 <b>{target.upper()}</b>\n{esc(answer)}")


async def summarize_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /summarize <text>."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    text = " ".join(context.args or []).strip()
    if not text:
        await safe_reply(update, t("ai_usage", lang, usage="/summarize <text>"))
        return
    ai = get_ai(context)
    await _typing(context, update.effective_chat.id)
    try:
        answer = await ai.text.summarize(text, lang)
    except AIServiceError as exc:
        await safe_reply(update, t("ai_error", lang, reason=esc(str(exc))))
        return
    await _send_long(update, f"📝 {esc(answer)}")


async def code_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /code <task>."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    args = list(context.args or [])
    language = "python"
    if args and args[0].lower() in {"python", "javascript", "java", "go", "rust", "c", "cpp", "html", "css", "bash"}:
        language = args[0].lower()
        args = args[1:]
    task = " ".join(args).strip()
    if not task:
        await safe_reply(update, t("ai_usage", lang, usage="/code <what you need> [language]"))
        return
    ai = get_ai(context)
    await _typing(context, update.effective_chat.id)
    try:
        answer = await ai.text.code(task, language)
    except AIServiceError as exc:
        await safe_reply(update, t("ai_error", lang, reason=esc(str(exc))))
        return
    await _send_long(update, f"💻 {esc(answer)}")


async def ask_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /ask <question>."""
    row = await guard(update, context)
    if row is None:
        return
    lang = row.get("language") or "en"
    question = " ".join(context.args or []).strip()
    if not question:
        await safe_reply(update, t("ai_usage", lang, usage="/ask <question>"))
        return
    ai = get_ai(context)
    await _typing(context, update.effective_chat.id)
    try:
        answer = await ai.text.ask(question)
    except AIServiceError as exc:
        await safe_reply(update, t("ai_error", lang, reason=esc(str(exc))))
        return
    await _send_long(update, f"❓ {esc(answer)}")


# ------------------------------------------------------------------ image
async def _generate_image(
    update: Update, context: ContextTypes.DEFAULT_TYPE, prompt: str, lang: str
) -> None:
    ai = get_ai(context)
    await _typing(context, update.effective_chat.id)
    status = await safe_reply(update, "🖼 <b>Generating image…</b>")
    try:
        data = await ai.image.generate_with_retry(prompt)
    except ImageAIError as exc:
        if status is not None:
            try:
                await status.edit_text(t("ai_image_failed", lang, reason=esc(str(exc))))
            except (BadRequest, TelegramError):
                pass
        else:
            await safe_reply(update, t("ai_image_failed", lang, reason=esc(str(exc))))
        await log_action(context, "error", "ai_image", update.effective_chat.id, update.effective_user.id, str(exc))
        return

    buffer = io.BytesIO(data)
    buffer.name = "bmt_ai.png"
    caption = t("ai_image_caption", lang, prompt=truncate(prompt, 200), model=ai.cfg.image_model)
    try:
        await update.effective_message.reply_photo(
            buffer, caption=caption, reply_markup=ai_menu_kb()
        )
    except (BadRequest, Forbidden, TelegramError) as exc:
        await safe_reply(update, t("ai_image_failed", lang, reason=esc(str(exc))))


# --------------------------------------------------------------- callbacks
async def ai_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the AI inline buttons."""
    query = update.callback_query
    if query is None:
        return
    data = query.data or ""
    parts = data.split(":")
    action = parts[1] if len(parts) > 1 else ""
    if action not in AI_ROUTES:
        await safe_answer(update, "⚠️ Unknown action.", show_alert=True)
        return

    if action == "menu":
        await safe_answer(update)
        await safe_reply(update, "🤖 <b>BMT AI Menu</b>", reply_markup=ai_menu_kb())
        return
    if action == "close":
        await safe_answer(update)
        await safe_edit(update, "✅ Closed.")
        return
    if action == "chat":
        await safe_answer(update)
        await start_ai_chat(update, context)
        return
    if action == "chatstop":
        row = await guard(update, context)
        if row is None:
            return
        await safe_answer(update)
        db = get_db(context)
        await db.execute(
            "UPDATE ai_sessions SET status = 'ended' WHERE user_id = ? AND chat_id = ?",
            (int(row["id"]), update.effective_chat.id),
        )
        await safe_reply(update, t("ai_chat_stopped", row.get("language") or "en"))
        return
    if action == "clear":
        row = await guard(update, context)
        if row is None:
            return
        await safe_answer(update)
        db = get_db(context)
        await db.execute("DELETE FROM ai_context WHERE user_id = ?", (int(row["id"]),))
        await safe_reply(update, t("ai_chat_cleared", row.get("language") or "en"))
        return
    if action == "image":
        row = await guard(update, context)
        if row is None:
            return
        await safe_answer(update)
        user_id = update.effective_user.id if update.effective_user else 0
        context.bot_data.setdefault("ai_input", {})[user_id] = {
            "mode": "image",
            "lang": row.get("language") or "en",
        }
        await safe_reply(update, "🖼 Send the image prompt you want (English works best).")
        return

    await safe_answer(update, "⚠️ Unknown action.", show_alert=True)


# ------------------------------------------------------------ text handler
async def ai_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle AI chat mode and pending AI tool inputs."""
    message = update.effective_message
    user = update.effective_user
    chat = update.effective_chat
    if message is None or user is None or chat is None:
        return
    text = message.text or ""
    if not text.strip():
        return

    # Reply-keyboard buttons are handled by the menu router.
    from handlers.start import MENU_ROUTES

    if text.strip() in MENU_ROUTES:
        return

    user_id = int(user.id)
    pending = context.bot_data.get("ai_input", {}).get(user_id)

    if pending:
        context.bot_data.get("ai_input", {}).pop(user_id, None)
        mode = pending.get("mode")
        lang = pending.get("lang") or "en"
        if mode == "image":
            await _generate_image(update, context, text, lang)
            return
        ai = get_ai(context)
        await _typing(context, chat.id)
        try:
            if mode == "translate":
                target = lang if lang in TARGET_LANGS else "en"
                answer = await ai.text.translate(text, target)
                await _send_long(update, f"🌐 <b>{target.upper()}</b>\n{esc(answer)}")
            elif mode == "summarize":
                answer = await ai.text.summarize(text, lang)
                await _send_long(update, f"📝 {esc(answer)}")
            elif mode == "code":
                answer = await ai.text.code(text)
                await _send_long(update, f"💻 {esc(answer)}")
            elif mode == "ask":
                answer = await ai.text.ask(text)
                await _send_long(update, f"❓ {esc(answer)}")
        except AIServiceError as exc:
            await safe_reply(update, t("ai_error", lang, reason=esc(str(exc))))
        return

    # Contextual AI chat mode.
    db = get_db(context)
    user_row = await db.ensure_user(user)
    session = await db.fetchone(
        "SELECT id FROM ai_sessions WHERE user_id = ? AND chat_id = ? AND status = 'active' "
        "ORDER BY id DESC LIMIT 1",
        (int(user_row["id"]), chat.id),
    )
    if session is None:
        return

    cfg = get_ai(context).cfg
    history = await _load_context(db, int(user_row["id"]), cfg.ai_context_messages)
    await _store_context(db, int(user_row["id"]), "user", text, cfg.ai_context_messages)
    await _typing(context, chat.id)

    ai = get_ai(context)
    try:
        answer = await ai.text.chat(text, history)
    except AIServiceError as exc:
        await safe_reply(update, t("ai_error", user_row.get("language") or "en", reason=esc(str(exc))))
        await log_action(context, "error", "ai_chat", chat.id, user_id, str(exc))
        return

    await _store_context(db, int(user_row["id"]), "assistant", answer, cfg.ai_context_messages)
    await _send_long(update, esc(answer))


def register(app: Application) -> None:
    """Register the AI handlers."""
    app.add_handler(CommandHandler("ai", ai_command))
    app.add_handler(CommandHandler("chat", start_ai_chat))
    app.add_handler(CommandHandler("clear", clear_ai_context))
    app.add_handler(CommandHandler("imagine", imagine_command))
    app.add_handler(CommandHandler("translate", translate_command))
    app.add_handler(CommandHandler("summarize", summarize_command))
    app.add_handler(CommandHandler("code", code_command))
    app.add_handler(CommandHandler("ask", ask_command))
    app.add_handler(CallbackQueryHandler(ai_callback, pattern=r"^ai:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, ai_text_handler), group=3)
