#!/usr/bin/env python3
"""
Verification harness for BMT ULTIMATE AI.

Checks (in order):
  1. every .py file compiles
  2. every module imports cleanly
  3. every command in the help menu is registered on the Application
  4. every inline button produced by the keyboard builders is routed to a
     real handler (no dead buttons)
  5. the SQLite database initialises and the core economy/game flows work

Run with:  python tools/verify.py
"""

from __future__ import annotations

import asyncio
import os
import pathlib
import py_compile
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("BOT_TOKEN", "123456789:TEST_TOKEN_FOR_VERIFICATION_ONLY")
os.environ.setdefault("OWNER_ID", "1234567890")
os.environ.setdefault("DATABASE_PATH", str(pathlib.Path(tempfile.gettempdir()) / "bmt_verify.db"))

FAILURES: list[str] = []
CHECKS = 0


def check(condition: bool, label: str, detail: str = "") -> bool:
    global CHECKS
    CHECKS += 1
    if condition:
        print(f"  ✅ {label}")
    else:
        print(f"  ❌ {label}" + (f" — {detail}" if detail else ""))
        FAILURES.append(f"{label}: {detail}" if detail else label)
    return condition


def section(title: str) -> None:
    print(f"\n\033[1m{title}\033[0m")


# ---------------------------------------------------------------- 1. syntax
def verify_syntax() -> None:
    section("1. Syntax check")
    bad = []
    for path in sorted(ROOT.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        try:
            py_compile.compile(str(path), doraise=True, cfile=str(path) + "c")
        except py_compile.PyCompileError as exc:
            bad.append(f"{path.relative_to(ROOT)}: {exc}")
        finally:
            target = pathlib.Path(str(path) + "c")
            if target.exists():
                target.unlink()
    check(not bad, f"all {len(list(ROOT.rglob('*.py')))} python files compile", "; ".join(bad))


# --------------------------------------------------------------- 2. imports
def verify_imports() -> None:
    section("2. Import check")
    modules = [
        "config",
        "database.db",
        "database.init",
        "database.models",
        "services",
        "services.text_ai",
        "services.image_ai",
        "services.backup",
        "services.economy",
        "keyboards.inline",
        "keyboards.menus",
        "utils.helpers",
        "utils.language",
        "utils.permissions",
        "utils.state",
        "handlers.start",
        "handlers.moderation",
        "handlers.group",
        "handlers.admin",
        "handlers.ai",
        "handlers.economy",
        "handlers.games",
        "handlers.owner",
        "handlers",
        "bot",
    ]
    failed = []
    for name in modules:
        try:
            __import__(name)
        except Exception as exc:  # pragma: no cover - reporting tool
            failed.append(f"{name}: {type(exc).__name__}: {exc}")
    check(not failed, f"all {len(modules)} modules import cleanly", "; ".join(failed))


# ------------------------------------------------- 3. command registration
def verify_commands() -> None:
    section("3. Command registration")
    from telegram.ext import ApplicationBuilder

    from handlers import register_all
    from handlers.start import HELP_SECTIONS

    app = ApplicationBuilder().token("123456789:TEST").build()
    register_all(app)

    registered: set[str] = set()
    for group in app.handlers.values():
        for handler in group:
            commands = getattr(handler, "commands", None)
            if commands:
                registered.update(commands)

    advertised: set[str] = set()
    for _, entries in HELP_SECTIONS:
        for entry in entries:
            match = re.match(r"^/([a-z0-9_]+)", entry)
            if match:
                advertised.add(match.group(1))

    missing = sorted(advertised - registered)
    check(not missing, f"all {len(advertised)} advertised commands are registered", f"missing: {missing}")

    required = {
        "start", "help", "about", "language", "setlang", "ping", "stats", "cancel",
        "ban", "unban", "mute", "unmute", "kick", "restrict", "warn", "warnings",
        "resetwarn", "purge", "pin", "unpin", "promote", "demote", "id", "info",
        "ai", "chat", "clear", "imagine", "translate", "summarize", "code", "ask",
        "setwelcome", "setgoodbye", "rules", "setrules", "clearrules", "note", "notes",
        "clearnotes", "antilink", "antispam", "antiflood", "antiforward", "wordfilter",
        "captcha", "slowmode", "autodelete", "afk", "unafk", "adminlist", "report",
        "adminpanel", "chatinfo", "userinfo",
        "balance", "daily", "transfer", "shop", "buy", "inventory", "leaderboard",
        "transactions", "profile",
        "guess", "rps", "dice", "quiz", "math", "scramble", "riddle", "coin",
        "tictactoe", "multiquiz", "gamelb",
        "owner", "broadcast", "banuser", "unbanuser", "addadmin", "rmadmin",
        "maintenance", "dbbackup", "logs", "errors", "restart", "settings", "setkey",
    }
    missing_required = sorted(required - registered)
    check(
        not missing_required,
        f"all {len(required)} spec-required commands are registered",
        f"missing: {missing_required}",
    )

    patterns = []
    for group in app.handlers.values():
        for handler in group:
            pattern = getattr(handler, "pattern", None)
            if pattern:
                patterns.append(pattern.pattern)
    expected_prefixes = ["^lang:", "^menu:", "^admin:", "^captcha:", "^ai:", "^econ:", "^game:", "^owner:"]
    missing_prefixes = [p for p in expected_prefixes if p not in patterns]
    check(not missing_prefixes, "all callback routers are registered", f"missing: {missing_prefixes}")


# ----------------------------------------------- 4. inline button coverage
def collect_data(keyboard) -> list[str]:
    data: list[str] = []
    for row in keyboard.inline_keyboard:
        for button in row:
            data.append(button.callback_data)
    return data


def verify_callbacks() -> None:
    section("4. Inline button coverage")
    import keyboards.inline as kb
    from handlers.ai import AI_ROUTES
    from handlers.economy import ECON_ROUTES
    from handlers.games import GAME_ROUTES
    from handlers.group import ADMIN_ROUTES, CAPTCHA_ROUTES
    from handlers.owner import OWNER_ROUTES
    from handlers.start import START_ROUTES

    tables = [
        ("lang", START_ROUTES), ("menu", START_ROUTES),
        ("admin", ADMIN_ROUTES), ("captcha", CAPTCHA_ROUTES),
        ("ai", AI_ROUTES), ("econ", ECON_ROUTES), ("game", GAME_ROUTES), ("owner", OWNER_ROUTES),
    ]

    def resolve(data: str) -> bool:
        parts = data.split(":")
        prefix = parts[0]
        for name, table in tables:
            if name != prefix:
                continue
            action = parts[1] if len(parts) > 1 else ""
            if action not in table:
                return False
            low, high = table[action]
            return low <= len(parts) <= high
        return False

    sample_users = [
        {"telegram_id": 111, "first_name": "Alpha", "username": "alpha"},
        {"telegram_id": 222, "first_name": "Beta", "username": "beta"},
    ]
    sample_groups = [
        {"chat_id": -100111, "title": "Group One", "is_active": 1},
        {"chat_id": -100222, "title": "Group Two", "is_active": 0},
    ]

    keyboards = {
        "language_kb": kb.language_kb(),
        "main_menu_kb": kb.main_menu_kb(),
        "owner_panel_kb": kb.owner_panel_kb(),
        "owner_users_kb": kb.owner_users_kb(sample_users),
        "owner_admins_kb": kb.owner_admins_kb(sample_users),
        "owner_groups_kb": kb.owner_groups_kb(sample_groups),
        "owner_broadcast_confirm_kb": kb.owner_broadcast_confirm_kb(),
        "owner_maintenance_kb": kb.owner_maintenance_kb(True),
        "owner_report_kb": kb.owner_report_kb(111, -100111),
        "admin_panel_kb": kb.admin_panel_kb(),
        "admin_toggle_kb": kb.admin_toggle_kb("antilink", True),
        "admin_value_kb": kb.admin_value_kb("slowmode", 30),
        "ai_menu_kb": kb.ai_menu_kb(),
        "shop_kb": kb.shop_kb("en"),
        "leaderboard_kb": kb.leaderboard_kb("coins"),
        "game_menu_kb": kb.game_menu_kb(),
        "guess_range_kb": kb.guess_range_kb(),
        "guess_narrow_kb": kb.guess_narrow_kb(7, 1, 100),
        "rps_kb": kb.rps_kb(7),
        "dice_kb": kb.dice_kb(7),
        "quiz_option_kb": kb.quiz_option_kb(7, ["a", "b", "c", "d"]),
        "math_option_kb": kb.math_option_kb(7, [1, 2, 3, 4]),
        "scramble_kb": kb.scramble_kb(7),
        "riddle_kb": kb.riddle_kb(7),
        "coin_kb": kb.coin_kb(7),
        "ttt_mode_kb": kb.ttt_mode_kb(7),
        "ttt_board_kb": kb.ttt_board_kb(7, ["X", " ", "O", " ", " ", " ", " ", " ", " "], "X"),
        "mq_join_kb": kb.mq_join_kb(-100111, 2),
        "mq_option_kb": kb.mq_option_kb(-100111, 0, ["a", "b", "c", "d"]),
        "close_kb": kb.close_kb("owner"),
        "back_kb": kb.back_kb("owner", "panel"),
    }

    dead: list[str] = []
    total = 0
    for name, keyboard in keyboards.items():
        for data in collect_data(keyboard):
            total += 1
            if not resolve(data):
                dead.append(f"{name}:{data}")
    check(not dead, f"all {total} inline buttons route to a real handler", f"dead: {dead[:12]}")


# ------------------------------------------------------------ 5. database
async def verify_database() -> None:
    section("5. Database + core flows")
    from config import CFG
    from database.init import init_db
    from database.db import level_info
    from services.economy import award_reward, grant_item

    path = pathlib.Path(tempfile.gettempdir()) / "bmt_verify.db"
    if path.exists():
        path.unlink()
    cfg = CFG
    cfg.database_path = str(path)

    db = await init_db(cfg)
    check(True, "database initialises and the schema applies")

    tables = {
        row["name"]
        for row in await db.fetchall("SELECT name FROM sqlite_master WHERE type='table'")
    }
    required = {
        "users", "groups", "admins", "warnings", "filters", "economy", "transactions",
        "inventory", "game_scores", "game_sessions", "notes", "settings", "logs", "broadcasts",
    }
    check(required <= tables, "all required tables exist", f"missing: {sorted(required - tables)}")

    class FakeUser:
        id = 424242
        username = "verifier"
        first_name = "Veri"
        last_name = "Fier"
        is_bot = False

    user = await db.ensure_user(FakeUser())
    check(bool(user.get("id")), "user registration works")

    economy = await db.get_economy(int(user["id"]))
    check(int(economy["coins"]) == cfg.start_coins, "starter coins are granted", str(economy))

    first = await db.claim_daily(int(user["id"]), cfg.daily_reward, cfg.daily_streak_bonus)
    second = await db.claim_daily(int(user["id"]), cfg.daily_reward, cfg.daily_streak_bonus)
    check(first.get("claimed") is True and second.get("claimed") is False,
          "daily bonus can only be claimed once per window",
          f"first={first} second={second}")

    class FakeUser2(FakeUser):
        id = 434343
        username = "verifier2"

    user2 = await db.ensure_user(FakeUser2())
    await db.award(int(user2["id"]), 500, 10, "test")
    transfer = await db.transfer(int(user["id"]), int(user2["id"]), 100, 2)
    check(transfer.get("ok") is True, "coin transfer succeeds", str(transfer))
    too_much = await db.transfer(int(user2["id"]), int(user["id"]), 10_000_000, 2)
    check(too_much.get("ok") is False, "transfer is rejected when the balance is too low", str(too_much))

    level, into, need = level_info(0)
    level2, _, _ = level_info(100)
    check(level == 1 and level2 == 2, "level maths works", f"{level} {level2}")

    reward = await award_reward(db, int(user["id"]), 100, 20, "test")
    check(reward["coins"] > 0, "rewards are credited", str(reward))

    await grant_item(db, int(user["id"]), "vip")
    items = await db.inventory(int(user["id"]))
    check(any(item["item_key"] == "vip" for item in items), "shop items land in the inventory", str(items))

    session_id = await db.create_session(-100999, int(user["id"]), "guess", {"target": 7})
    session = await db.get_session(session_id)
    check(session is not None and session["state"]["target"] == 7, "game sessions persist state", str(session))

    await db.record_game(int(user["id"]), "guess", "win", xp=25, coins=50)
    scores = await db.game_scores(int(user["id"]))
    check(any(s["game"] == "guess" and s["wins"] == 1 for s in scores), "game scores are recorded", str(scores))

    await db.add_log("info", "verify", -1, 1, "hello")
    logs = await db.logs(5)
    check(len(logs) >= 1, "activity logs are written", str(len(logs)))

    stats = await db.stats()
    check(stats["total_users"] >= 2, "dashboard statistics are computed", str(stats))

    await db.close()
    if path.exists():
        path.unlink()


def main() -> int:
    print("\033[1mBMT ULTIMATE AI — verification\033[0m")
    verify_syntax()
    verify_imports()
    verify_commands()
    verify_callbacks()
    asyncio.run(verify_database())

    print()
    if FAILURES:
        print(f"\033[31m{len(FAILURES)} check(s) failed\033[0m")
        for failure in FAILURES:
            print(f"  - {failure}")
        return 1
    print(f"\033[32mAll {CHECKS} checks passed.\033[0m")
    return 0


if __name__ == "__main__":
    sys.exit(main())
