"""Inline keyboards for BMT ULTIMATE AI.

Every ``callback_data`` string produced here is routed by a real handler in the
matching handler module (see ``handlers/*``). The verification script in
``tools/verify.py`` asserts that mapping.
"""

from __future__ import annotations

from typing import Iterable, Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from services.economy import SHOP_ITEMS

# --------------------------------------------------------------------------
# Start / general
# --------------------------------------------------------------------------
def language_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🇧🇩 বাংলা", callback_data="lang:bn"),
                InlineKeyboardButton("🇬🇧 English", callback_data="lang:en"),
            ]
        ]
    )


def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🧠 AI", callback_data="ai:menu"),
                InlineKeyboardButton("🎮 Games", callback_data="menu:games"),
            ],
            [
                InlineKeyboardButton("💰 Wallet", callback_data="econ:inv"),
                InlineKeyboardButton("🏆 Leaderboard", callback_data="econ:lb:coins"),
            ],
            [
                InlineKeyboardButton("📜 Help", callback_data="menu:help"),
                InlineKeyboardButton("🌐 Language", callback_data="lang:en"),
            ],
        ]
    )


def close_kb(prefix: str = "owner") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("❌ Close", callback_data=f"{prefix}:close")]]
    )


def back_kb(prefix: str = "owner", target: str = "panel") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("⬅️ Back", callback_data=f"{prefix}:{target}"),
                InlineKeyboardButton("❌ Close", callback_data=f"{prefix}:close"),
            ]
        ]
    )


# --------------------------------------------------------------------------
# Owner control panel
# --------------------------------------------------------------------------
def owner_panel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("📊 Dashboard", callback_data="owner:dash"),
                InlineKeyboardButton("👥 Users", callback_data="owner:users"),
            ],
            [
                InlineKeyboardButton("📣 Broadcast", callback_data="owner:broadcast"),
                InlineKeyboardButton("👑 Admins", callback_data="owner:admins"),
            ],
            [
                InlineKeyboardButton("🔧 Maintenance", callback_data="owner:maint"),
                InlineKeyboardButton("⚙️ Settings", callback_data="owner:settings"),
            ],
            [
                InlineKeyboardButton("👥 Groups", callback_data="owner:groups"),
                InlineKeyboardButton("🚫 Banned", callback_data="owner:banned"),
            ],
            [
                InlineKeyboardButton("💾 Backup", callback_data="owner:backup"),
                InlineKeyboardButton("📜 Logs", callback_data="owner:logs"),
            ],
            [
                InlineKeyboardButton("❌ Errors", callback_data="owner:errors"),
                InlineKeyboardButton("♻️ Restart", callback_data="owner:restart"),
            ],
            [InlineKeyboardButton("❌ Close", callback_data="owner:close")],
        ]
    )


def owner_users_kb(banned: Iterable[dict]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for row in banned:
        uid = row.get("telegram_id")
        label = f"🚫 {row.get('first_name') or row.get('username') or uid}"
        rows.append(
            [
                InlineKeyboardButton(label, callback_data=f"owner:userban:{uid}"),
                InlineKeyboardButton("♻️ Unban", callback_data=f"owner:userunban:{uid}"),
            ]
        )
    rows.append([InlineKeyboardButton("⬅️ Back", callback_data="owner:panel")])
    return InlineKeyboardMarkup(rows)


def owner_admins_kb(admins: Iterable[dict]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for admin in admins:
        uid = admin.get("telegram_id") or admin.get("user_id")
        label = f"👑 {admin.get('first_name') or admin.get('username') or uid}"
        rows.append(
            [
                InlineKeyboardButton(label, callback_data=f"owner:adminrm:{uid}"),
                InlineKeyboardButton("➕ Add", callback_data=f"owner:adminadd:{uid}"),
            ]
        )
    rows.append([InlineKeyboardButton("⬅️ Back", callback_data="owner:panel")])
    return InlineKeyboardMarkup(rows)


def owner_groups_kb(groups: Iterable[dict]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for group in groups:
        chat_id = group.get("chat_id")
        title = (group.get("title") or str(chat_id))[:24]
        state = "🟢" if group.get("is_active") else "🔴"
        rows.append(
            [
                InlineKeyboardButton(f"{state} {title}", callback_data=f"owner:group:{chat_id}"),
            ]
        )
    rows.append([InlineKeyboardButton("⬅️ Back", callback_data="owner:panel")])
    return InlineKeyboardMarkup(rows)


def owner_broadcast_confirm_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("✅ Send", callback_data="owner:broadcast:send"),
                InlineKeyboardButton("❌ Cancel", callback_data="owner:broadcast:cancel"),
            ]
        ]
    )


def owner_maintenance_kb(active: bool) -> InlineKeyboardMarkup:
    label = "🔴 Turn OFF" if active else "🟢 Turn ON"
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(label, callback_data="owner:maint")],
            [InlineKeyboardButton("⬅️ Back", callback_data="owner:panel")],
        ]
    )


def owner_report_kb(user_id: int, chat_id: int = 0) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🚫 Ban", callback_data=f"owner:report:{user_id}:{chat_id}:ban"),
                InlineKeyboardButton("🔇 Mute", callback_data=f"owner:report:{user_id}:{chat_id}:mute"),
            ],
            [
                InlineKeyboardButton("🙂 Ignore", callback_data=f"owner:report:{user_id}:{chat_id}:ignore"),
                InlineKeyboardButton("❌ Close", callback_data="owner:close"),
            ],
        ]
    )


# --------------------------------------------------------------------------
# Group admin panel
# --------------------------------------------------------------------------
def admin_panel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🔗 Anti-Link", callback_data="admin:antilink"),
                InlineKeyboardButton("🚫 Anti-Spam", callback_data="admin:antispam"),
            ],
            [
                InlineKeyboardButton("🌊 Anti-Flood", callback_data="admin:antiflood"),
                InlineKeyboardButton("↩️ Anti-Forward", callback_data="admin:antiforward"),
            ],
            [
                InlineKeyboardButton("🔐 Captcha", callback_data="admin:captcha"),
                InlineKeyboardButton("🧹 Word Filter", callback_data="admin:wordfilter"),
            ],
            [
                InlineKeyboardButton("🐢 Slow Mode", callback_data="admin:slowmode"),
                InlineKeyboardButton("🗑 Auto Delete", callback_data="admin:autodelete"),
            ],
            [
                InlineKeyboardButton("📜 Rules", callback_data="admin:rules"),
                InlineKeyboardButton("🗒 Notes", callback_data="admin:notes"),
            ],
            [
                InlineKeyboardButton("👋 Welcome", callback_data="admin:welcome"),
                InlineKeyboardButton("👋 Goodbye", callback_data="admin:goodbye"),
            ],
            [InlineKeyboardButton("❌ Close", callback_data="admin:close")],
        ]
    )


def admin_toggle_kb(prefix: str, active: bool) -> InlineKeyboardMarkup:
    label = "🔴 Turn OFF" if active else "🟢 Turn ON"
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(label, callback_data=f"admin:{prefix}")],
            [InlineKeyboardButton("⬅️ Back", callback_data="admin:panel")],
        ]
    )


def admin_value_kb(prefix: str, current: int, unit: str = "s") -> InlineKeyboardMarkup:
    options = [0, 10, 30, 60, 120] if unit == "s" else [0, 5, 10, 30, 60]
    rows = [
        [
            InlineKeyboardButton(f"{value}{unit}", callback_data=f"admin:{prefix}:{value}")
            for value in options
        ]
    ]
    rows.append([InlineKeyboardButton("⬅️ Back", callback_data="admin:panel")])
    return InlineKeyboardMarkup(rows)


# --------------------------------------------------------------------------
# AI
# --------------------------------------------------------------------------
def ai_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🧠 Start chat", callback_data="ai:chat"),
                InlineKeyboardButton("🧹 Clear context", callback_data="ai:clear"),
            ],
            [
                InlineKeyboardButton("🖼 Generate image", callback_data="ai:image"),
                InlineKeyboardButton("❌ Stop", callback_data="ai:chatstop"),
            ],
            [InlineKeyboardButton("❌ Close", callback_data="ai:close")],
        ]
    )


# --------------------------------------------------------------------------
# Economy
# --------------------------------------------------------------------------
def shop_kb(lang: str = "en") -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for key, item in SHOP_ITEMS.items():
        name = item["name_bn"] if lang == "bn" else item["name_en"]
        rows.append(
            [
                InlineKeyboardButton(
                    f"{name} — {item['price']} 🪙",
                    callback_data=f"econ:buy:{key}",
                )
            ]
        )
    rows.append([InlineKeyboardButton("⬅️ Back", callback_data="econ:inv")])
    return InlineKeyboardMarkup(rows)


def leaderboard_kb(current: str = "coins") -> InlineKeyboardMarkup:
    def mark(key: str, label: str) -> InlineKeyboardButton:
        text = f"✅ {label}" if current == key else label
        return InlineKeyboardButton(text, callback_data=f"econ:lb:{key}")

    return InlineKeyboardMarkup(
        [
            [
                mark("coins", "🪙 Coins"),
                mark("xp", "⭐ XP"),
                mark("level", "🏅 Level"),
            ],
            [InlineKeyboardButton("⬅️ Back", callback_data="econ:inv")],
        ]
    )


# --------------------------------------------------------------------------
# Games
# --------------------------------------------------------------------------
def game_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🎯 Guess", callback_data="game:guess:new"),
                InlineKeyboardButton("✊ RPS", callback_data="game:rps:new"),
            ],
            [
                InlineKeyboardButton("🎲 Dice", callback_data="game:dice:new"),
                InlineKeyboardButton("🪙 Coin", callback_data="game:coin:new"),
            ],
            [
                InlineKeyboardButton("🧠 Quiz", callback_data="game:quiz:new"),
                InlineKeyboardButton("🧮 Math", callback_data="game:math:new"),
            ],
            [
                InlineKeyboardButton("🔤 Scramble", callback_data="game:scramble:new"),
                InlineKeyboardButton("🧩 Riddle", callback_data="game:riddle:new"),
            ],
            [
                InlineKeyboardButton("❎ Tic Tac Toe", callback_data="game:ttt:new"),
                InlineKeyboardButton("🏆 Multi Quiz", callback_data="game:mq:new"),
            ],
            [InlineKeyboardButton("❌ Close", callback_data="game:close")],
        ]
    )


def guess_range_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🟢 Easy (1-20)", callback_data="game:guess:20"),
                InlineKeyboardButton("🟡 Medium (1-50)", callback_data="game:guess:50"),
            ],
            [
                InlineKeyboardButton("🔴 Hard (1-100)", callback_data="game:guess:100"),
                InlineKeyboardButton("❌ Close", callback_data="game:close"),
            ],
        ]
    )


def guess_narrow_kb(session_id: int, lo: int, hi: int) -> InlineKeyboardMarkup:
    """Buttons that split the remaining range, or the exact numbers when tiny."""
    span = hi - lo + 1
    rows: list[list[InlineKeyboardButton]] = []
    if span <= 5:
        rows.append(
            [
                InlineKeyboardButton(str(number), callback_data=f"game:guessnum:{session_id}:{number}")
                for number in range(lo, hi + 1)
            ]
        )
    else:
        chunk = max(1, span // 4)
        start = lo
        while start <= hi:
            end = min(hi, start + chunk - 1)
            rows.append(
                [
                    InlineKeyboardButton(
                        f"{start}-{end}",
                        callback_data=f"game:guess:{session_id}:{start}:{end}",
                    )
                ]
            )
            start = end + 1
    rows.append([InlineKeyboardButton("❌ Close", callback_data="game:close")])
    return InlineKeyboardMarkup(rows)


def rps_kb(session_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("✊ Rock", callback_data=f"game:rps:{session_id}:rock"),
                InlineKeyboardButton("✋ Paper", callback_data=f"game:rps:{session_id}:paper"),
                InlineKeyboardButton("✌️ Scissors", callback_data=f"game:rps:{session_id}:scissors"),
            ],
            [InlineKeyboardButton("❌ Close", callback_data="game:close")],
        ]
    )


def dice_kb(session_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(f"🎲 {count}", callback_data=f"game:dice:{session_id}:{count}")
                for count in (1, 2, 3)
            ],
            [
                InlineKeyboardButton(f"🎲 {count}", callback_data=f"game:dice:{session_id}:{count}")
                for count in (4, 5, 6)
            ],
            [InlineKeyboardButton("❌ Close", callback_data="game:close")],
        ]
    )


def quiz_option_kb(
    session_id: int,
    options: list[str],
    prefix: str = "game:quiz",
    extra_rows: Optional[list[list[InlineKeyboardButton]]] = None,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for index, option in enumerate(options):
        rows.append(
            [
                InlineKeyboardButton(
                    f"{chr(65 + index)}. {option}",
                    callback_data=f"{prefix}:{session_id}:{index}",
                )
            ]
        )
    if extra_rows:
        rows.extend(extra_rows)
    return InlineKeyboardMarkup(rows)


def math_option_kb(session_id: int, options: list[int]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for index, value in enumerate(options):
        rows.append(
            [
                InlineKeyboardButton(
                    str(value),
                    callback_data=f"game:math:{session_id}:{index}",
                )
            ]
        )
    return InlineKeyboardMarkup(rows)


def scramble_kb(session_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("💡 Hint", callback_data=f"game:scramblehint:{session_id}")],
            [InlineKeyboardButton("❌ Close", callback_data="game:close")],
        ]
    )


def riddle_kb(session_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("💡 Hint", callback_data=f"game:riddlehint:{session_id}")],
            [InlineKeyboardButton("❌ Close", callback_data="game:close")],
        ]
    )


def coin_kb(session_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🪙 Flip", callback_data=f"game:coin:{session_id}:flip")],
            [InlineKeyboardButton("❌ Close", callback_data="game:close")],
        ]
    )


def ttt_mode_kb(session_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🤖 vs Bot", callback_data=f"game:ttt:mode:{session_id}:bot"),
                InlineKeyboardButton("👥 vs Friend", callback_data=f"game:ttt:mode:{session_id}:friend"),
            ],
            [InlineKeyboardButton("❌ Close", callback_data="game:close")],
        ]
    )


def ttt_board_kb(session_id: int, board: list[str], turn: str) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for row in range(3):
        line = []
        for col in range(3):
            index = row * 3 + col
            mark = board[index] if index < len(board) else " "
            label = mark if mark in ("X", "O") else "▫️"
            line.append(
                InlineKeyboardButton(label, callback_data=f"game:ttt:{session_id}:{index}")
            )
        rows.append(line)
    rows.append([InlineKeyboardButton("❌ Close", callback_data="game:close")])
    return InlineKeyboardMarkup(rows)


def mq_join_kb(chat_id: int, players: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(f"➕ Join ({players})", callback_data=f"game:mq:join:{chat_id}"),
                InlineKeyboardButton("▶️ Start", callback_data=f"game:mq:start:{chat_id}"),
            ],
            [InlineKeyboardButton("❌ Close", callback_data="game:close")],
        ]
    )


def mq_option_kb(chat_id: int, question_index: int, options: list[str]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for index, option in enumerate(options):
        rows.append(
            [
                InlineKeyboardButton(
                    f"{chr(65 + index)}. {option}",
                    callback_data=f"game:mq:opt:{chat_id}:{question_index}:{index}",
                )
            ]
        )
    return InlineKeyboardMarkup(rows)
