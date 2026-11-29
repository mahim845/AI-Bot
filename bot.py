#!/usr/bin/env python3
"""
BMT ULTIMATE AI — entrypoint.

Brand: BLACK MATRIX TRIBUNAL
Framework: python-telegram-bot (async) + aiosqlite
Hosting: Render Background Worker (see render.yaml)

Run locally:      python bot.py
Environment:      BOT_TOKEN, OWNER_ID, DATABASE_PATH, TEXT_AI_API, IMAGE_AI_API
"""

from __future__ import annotations

import logging
import sys
import time
from typing import Any

from telegram import Update
from telegram.error import InvalidToken, NetworkError, TelegramError
from telegram.ext import Application, ApplicationBuilder, ContextTypes

from config import CFG
from database.init import init_db
from handlers import register_all
from services import AIServices
from utils.helpers import esc

logging.basicConfig(
    level=getattr(logging, CFG.log_level, logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
log = logging.getLogger("bmt")

BANNER = r"""
  ____  ___  _____   ____        _   _           _     _       _
 | _ )|_ _||_   _| | __ ) _ __ | |_(_)_ __  ___| |_  | |_   _| |___
 | _ \ | |  | |    |  _ \| '_ \| __| | '_ \/ __| __| | | | | | / __|
 |___/ |_|  |_|    | |_) | | | | |_| | | | | (__| |_| | | |_| | \__ \
 |____/ \___|___|   |____/|_| |_|\__|_|_| |_|\___|\__|_| \__, |_|___/
                                                           |___/
        U L T I M A T E   A I   ·   B L A C K   M A T R I X   T R I B U N A L
"""


def configure_logging() -> None:
    """Telegram's HTTP layer is noisy on INFO."""
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("telegram.ext.Application").setLevel(logging.INFO)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)


async def post_init(application: Application) -> None:
    """Prepare the database, the AI clients and the startup log."""
    application.bot_data["cfg"] = CFG
    application.bot_data["start_time"] = time.monotonic()
    application.bot_data["db"] = await init_db(CFG)
    application.bot_data["ai"] = AIServices(CFG)

    me = await application.bot.get_me()
    application.bot_data["bot_username"] = me.username
    log.info("Bot online as @%s (id=%s)", me.username, me.id)
    log.info("Database: %s", CFG.database_path)
    log.info("Owner ID: %s", CFG.owner_id)
    try:
        await application.bot_data["db"].add_log(
            "info", "startup", None, None, f"@{me.username} id={me.id}"
        )
    except Exception as exc:  # pragma: no cover - never block startup
        log.warning("Could not write the startup log: %s", exc)


async def post_shutdown(application: Application) -> None:
    """Close the HTTP client and the database cleanly."""
    ai: AIServices | None = application.bot_data.get("ai")
    if ai is not None:
        await ai.aclose()
    db = application.bot_data.get("db")
    if db is not None:
        await db.close()
    log.info("BMT ULTIMATE AI stopped cleanly.")


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log every unhandled error and notify the owner."""
    error = context.error
    log.exception("Unhandled error while processing update", exc_info=error)

    chat_id = getattr(getattr(update, "effective_chat", None), "id", None)
    user_id = getattr(getattr(update, "effective_user", None), "id", None)

    db = context.bot_data.get("db")
    if db is not None:
        try:
            await db.add_log(
                "error",
                "unhandled_exception",
                chat_id,
                user_id,
                f"{type(error).__name__}: {error}"[:500],
            )
        except Exception:  # pragma: no cover
            pass

    if isinstance(error, TelegramError):
        log.warning("Telegram API error: %s", error)
        return

    if CFG.owner_id:
        try:
            await context.bot.send_message(
                CFG.owner_id,
                "⚠️ <b>BMT ULTIMATE AI error</b>\n"
                f"<code>{esc(type(error).__name__)}</code>\n"
                f"{esc(str(error))[:600]}\n"
                f"chat={chat_id} user={user_id}",
            )
        except TelegramError:
            pass


def build_application() -> Application:
    """Build the Telegram application with every handler registered."""
    application = (
        ApplicationBuilder()
        .token(CFG.bot_token)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .concurrent_updates(True)
        .build()
    )
    register_all(application)
    application.add_error_handler(error_handler)
    return application


def main() -> None:
    """Validate the configuration and start polling."""
    configure_logging()
    print(BANNER)

    if not CFG.bot_token:
        log.error("BOT_TOKEN is not set. Export it before starting the bot.")
        sys.exit(1)
    if not CFG.owner_id:
        log.error("OWNER_ID is not set. Export your Telegram numeric user id.")
        sys.exit(1)

    log.info("Starting BMT ULTIMATE AI…")
    application = build_application()
    try:
        application.run_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=False,
            close_loop=True,
        )
    except InvalidToken:
        log.error("Telegram rejected BOT_TOKEN. Check the token from @BotFather.")
        sys.exit(1)
    except NetworkError as exc:
        log.error("Telegram is unreachable (%s). The bot will be restarted by the host.", exc)
        sys.exit(1)
    except KeyboardInterrupt:
        log.info("Interrupted by the user — shutting down.")


if __name__ == "__main__":
    main()
