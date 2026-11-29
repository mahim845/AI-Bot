"""Reply (persistent) keyboards for BMT ULTIMATE AI."""

from __future__ import annotations

from telegram import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove

from utils.language import t

BTN_BALANCE = "💰 Balance"
BTN_GAMES = "🎮 Games"
BTN_AI = "🤖 AI Chat"
BTN_TOOLS = "🛠️ Tools"
BTN_GROUP = "👥 Group"
BTN_LB = "🏆 Leaderboard"
BTN_HELP = "ℹ️ Help"
BTN_LANG = "🌐 Language"
BTN_PROFILE = "🪪 Profile"
BTN_SHOP = "🛒 Shop"


def main_menu(lang: str = "en") -> ReplyKeyboardMarkup:
    """Main persistent menu shown after /start."""
    keyboard = [
        [KeyboardButton(BTN_AI), KeyboardButton(BTN_GAMES)],
        [KeyboardButton(BTN_BALANCE), KeyboardButton(BTN_LB)],
        [KeyboardButton(BTN_SHOP), KeyboardButton(BTN_PROFILE)],
        [KeyboardButton(BTN_GROUP), KeyboardButton(BTN_TOOLS)],
        [KeyboardButton(BTN_LANG), KeyboardButton(BTN_HELP)],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def tools_menu(lang: str = "en") -> ReplyKeyboardMarkup:
    keyboard = [
        [KeyboardButton("🧠 AI Chat"), KeyboardButton("🖼 AI Image")],
        [KeyboardButton("🌐 Translate"), KeyboardButton("📝 Summarize")],
        [KeyboardButton("💻 Code"), KeyboardButton("❓ Ask AI")],
        [KeyboardButton("⬅️ Back"), KeyboardButton(BTN_HELP)],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def group_menu(lang: str = "en") -> ReplyKeyboardMarkup:
    keyboard = [
        [KeyboardButton("📜 Rules"), KeyboardButton("🗒 Notes")],
        [KeyboardButton("👑 Admins"), KeyboardButton("💬 Chat Info")],
        [KeyboardButton("🧹 Protection"), KeyboardButton("⬅️ Back")],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def remove_keyboard() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()
