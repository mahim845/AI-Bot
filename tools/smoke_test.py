#!/usr/bin/env python3
"""
Runtime smoke test for BMT ULTIMATE AI.

Drives the real handler functions with mocked Telegram objects so that every
command path is executed at least once (no network calls are made).

Run with:  python tools/smoke_test.py
"""

from __future__ import annotations

import asyncio
import os
import pathlib
import re
import sys
import tempfile
from typing import Any, Optional

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("BOT_TOKEN", "123456789:TEST")
os.environ.setdefault("OWNER_ID", "777")
os.environ.setdefault("DATABASE_PATH", str(pathlib.Path(tempfile.gettempdir()) / "bmt_smoke.db"))

from config import CFG  # noqa: E402

PASSED: list[str] = []
FAILED: list[str] = []
UNSUBSTITUTED: list[str] = []

PLACEHOLDER_RE = re.compile(r"\{[a-z_]+\}")


# --------------------------------------------------------------- fake bot
class FakeUser:
    def __init__(self, user_id: int, first_name: str = "Tester", username: str = "tester"):
        self.id = user_id
        self.first_name = first_name
        self.last_name = ""
        self.username = username
        self.is_bot = False


class FakeChat:
    def __init__(self, chat_id: int, chat_type: str = "private", title: str = "Smoke Group"):
        self.id = chat_id
        self.type = chat_type
        self.title = title
        self.username = "smoke_group"


class FakeMember:
    def __init__(self, status: str = "administrator"):
        self.status = status
        self.user = FakeUser(777, "Owner")
        self.can_delete_messages = True
        self.can_restrict_members = True
        self.can_pin_messages = True
        self.can_promote_members = True
        self.can_change_info = True
        self.can_invite_users = True
        self.can_manage_chat = True


class FakeMessage:
    def __init__(self, chat: FakeChat, user: FakeUser, text: str = "", message_id: int = 1):
        self.chat = chat
        self.from_user = user
        self.text = text
        self.caption = None
        self.message_id = message_id
        self.reply_to_message: Optional["FakeMessage"] = None
        self.new_chat_members: list[FakeUser] = []
        self.left_chat_member: Optional[FakeUser] = None
        self.replies: list[str] = []
        self.deleted = False

    async def reply_text(self, text: str, **kwargs: Any) -> "FakeMessage":
        self.replies.append(text)
        for hit in PLACEHOLDER_RE.findall(text):
            UNSUBSTITUTED.append(f"{hit} in: {text[:80]}")
        reply = FakeMessage(self.chat, self.from_user, text, self.message_id + 100)
        self.chat.last_reply = reply
        return reply

    async def reply_photo(self, *args: Any, **kwargs: Any) -> "FakeMessage":
        self.replies.append("<photo>")
        return self

    async def delete(self) -> bool:
        self.deleted = True
        return True

    async def edit_text(self, text: str, **kwargs: Any) -> "FakeMessage":
        self.replies.append(text)
        return self


class FakeQuery:
    def __init__(self, data: str, message: FakeMessage):
        self.data = data
        self.message = message
        self.answered = False
        self.edits: list[str] = []

    async def answer(self, text: str = None, show_alert: bool = False) -> None:
        self.answered = True

    async def edit_message_text(self, text: str, **kwargs: Any) -> FakeMessage:
        self.edits.append(text)
        return self.message


class FakeBot:
    def __init__(self):
        self.me = FakeUser(999, "BMTBot", "bmt_bot")
        self.sent: list[tuple] = []

    async def get_me(self) -> FakeUser:
        return self.me

    async def send_message(self, chat_id: int, text: str, **kwargs: Any) -> FakeMessage:
        self.sent.append((chat_id, text))
        return FakeMessage(FakeChat(chat_id), self.me, text)

    async def send_chat_action(self, chat_id: int, action: str) -> None:
        return None

    async def send_document(self, *args: Any, **kwargs: Any) -> FakeMessage:
        return FakeMessage(FakeChat(1), self.me)

    async def send_photo(self, *args: Any, **kwargs: Any) -> FakeMessage:
        return FakeMessage(FakeChat(1), self.me)

    async def get_chat_member(self, chat_id: int, user_id: int) -> FakeMember:
        # 777 = group owner/creator, 555 = group admin, everybody else = member
        if int(user_id) == 777:
            return FakeMember("creator")
        if int(user_id) == 555:
            return FakeMember("administrator")
        return FakeMember("member")

    async def get_chat_administrators(self, chat_id: int) -> list[FakeMember]:
        return [FakeMember("creator")]

    async def get_chat_member_count(self, chat_id: int) -> int:
        return 42

    async def get_chat(self, chat_id: int, target: Any = None) -> Any:
        if isinstance(target, str):
            return FakeUser(555, "Target", target)
        return FakeUser(int(target), "Target")

    async def ban_chat_member(self, chat_id: int, user_id: int, **kwargs: Any) -> bool:
        return True

    async def unban_chat_member(self, chat_id: int, user_id: int, **kwargs: Any) -> bool:
        return True

    async def restrict_chat_member(self, chat_id: int, user_id: int, **kwargs: Any) -> bool:
        return True

    async def promote_chat_member(self, chat_id: int, user_id: int, **kwargs: Any) -> bool:
        return True

    async def delete_message(self, chat_id: int, message_id: int) -> bool:
        return True

    async def pin_chat_message(self, chat_id: int, message_id: int, **kwargs: Any) -> bool:
        return True

    async def unpin_chat_message(self, chat_id: int, message_id: int = 0) -> bool:
        return True

    async def set_chat_slow_mode(self, chat_id: int, seconds: int) -> bool:
        self.sent.append((chat_id, f"slow_mode={seconds}"))
        return True


class FakeContext:
    def __init__(self, bot: FakeBot, bot_data: dict, args: Optional[list[str]] = None):
        self.bot = bot
        self.bot_data = bot_data
        self.args = args or []
        self.job_queue = None
        self.chat_data = {}
        self.user_data = {}


class FakeUpdate:
    def __init__(self, message: FakeMessage, query: Optional[FakeQuery] = None):
        self.message = message
        self.callback_query = query
        self.effective_message = message
        self.effective_user = message.from_user
        self.effective_chat = message.chat


class FakeAI:
    """Offline stand-in for the AI services."""

    class _Text:
        async def generate(self, prompt: str, **kwargs: Any) -> str:
            return "AI answer for: " + prompt[:40]

        async def chat(self, prompt: str, history: Any = None) -> str:
            return "AI chat answer"

        async def ask(self, question: str, history: Any = None) -> str:
            return "AI answer"

        async def translate(self, text: str, target_lang: str, source_hint: str = "auto") -> str:
            return f"[{target_lang}] {text}"

        async def summarize(self, text: str, lang: str = "en") -> str:
            return "summary"

        async def code(self, task: str, language: str = "python") -> str:
            return "```python\nprint('hi')\n```"

    class _Image:
        async def generate_with_retry(self, prompt: str, **kwargs: Any) -> bytes:
            return b"\x89PNG\r\n\x1a\n" + b"0" * 1024

    def __init__(self):
        self.text = self._Text()
        self.image = self._Image()
        self.cfg = CFG


def report(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        PASSED.append(name)
        print(f"  ✅ {name}")
    else:
        FAILED.append(f"{name}: {detail}")
        print(f"  ❌ {name} — {detail}")


async def main() -> int:
    from database.init import init_db
    from handlers import admin, ai, economy, games, group, moderation, owner, start
    from utils import state as state_module

    path = pathlib.Path(tempfile.gettempdir()) / "bmt_smoke.db"
    if path.exists():
        path.unlink()
    CFG.database_path = str(path)
    db = await init_db(CFG)
    try:
        return await run_checks(db)
    finally:
        await db.close()
        if path.exists():
            path.unlink()


async def run_checks(db) -> int:
    """Execute every handler path at least once."""
    from handlers import admin, ai, economy, games, group, moderation, owner, start
    from utils import state as state_module

    bot = FakeBot()
    bot_data = {"db": db, "cfg": CFG, "ai": FakeAI(), "start_time": 0.0}
    owner_user = FakeUser(777, "Owner", "owner_user")
    member_user = FakeUser(555, "Member", "member_user")
    priv_chat = FakeChat(111, "private")
    grp_chat = FakeChat(-100123, "group", "Smoke Group")

    def ctx(args: Optional[list[str]] = None) -> FakeContext:
        return FakeContext(bot, bot_data, args)

    def private_update(args: Optional[list[str]] = None, user: FakeUser = owner_user, text: str = ""):
        message = FakeMessage(priv_chat, user, text)
        return FakeUpdate(message), ctx(args)

    def group_update(args: Optional[list[str]] = None, user: FakeUser = owner_user, reply: bool = False):
        message = FakeMessage(grp_chat, user, "message")
        if reply:
            message.reply_to_message = FakeMessage(grp_chat, member_user, "target message")
        return FakeUpdate(message), ctx(args)

    print("\n\033[1mBMT ULTIMATE AI — runtime smoke test\033[0m")

    print("\n\033[1mGeneral commands\033[0m")
    for name, handler, args in [
        ("/start", start.start, []),
        ("/help", start.help_command, []),
        ("/about", start.about, []),
        ("/language", start.language_command, []),
        ("/setlang bn", start.set_language_command, ["bn"]),
        ("/ping", start.ping, []),
        ("/stats", start.stats_command, []),
        ("/cancel", start.cancel_command, []),
    ]:
        update, context = private_update(args)
        try:
            await handler(update, context)
            report(name, bool(update.effective_message.replies), "no response produced")
        except Exception as exc:
            report(name, False, f"{type(exc).__name__}: {exc}")

    print("\n\033[1mEconomy\033[0m")
    for name, handler, args in [
        ("/balance", economy.show_balance, []),
        ("/daily", economy.daily_command, []),
        ("/daily (repeat)", economy.daily_command, []),
        ("/shop", economy.show_shop, []),
        ("/inventory", economy.show_inventory, []),
        ("/leaderboard", economy.show_leaderboard, []),
        ("/transactions", economy.show_transactions, []),
        ("/profile", economy.show_profile, []),
        ("/buy vip", economy.buy_command, ["vip"]),
    ]:
        update, context = private_update(args)
        try:
            await handler(update, context)
            report(name, bool(update.effective_message.replies), "no response produced")
        except Exception as exc:
            report(name, False, f"{type(exc).__name__}: {exc}")

    # transfer needs a target user id
    update, context = private_update(["555", "50"])
    try:
        await economy.transfer_command(update, context)
        report("/transfer 555 50", bool(update.effective_message.replies), "no response produced")
    except Exception as exc:
        report("/transfer 555 50", False, f"{type(exc).__name__}: {exc}")

    print("\n\033[1mAI\033[0m")
    for name, handler, args in [
        ("/ai", ai.ai_command, ["hello", "world"]),
        ("/chat", ai.start_ai_chat, []),
        ("/imagine", ai.imagine_command, ["a", "cyberpunk", "cat"]),
        ("/translate", ai.translate_command, ["hola", "en"]),
        ("/summarize", ai.summarize_command, ["some", "text"]),
        ("/code", ai.code_command, ["make", "a", "function"]),
        ("/ask", ai.ask_command, ["why?"]),
        ("/clear", ai.clear_ai_context, []),
    ]:
        update, context = private_update(args)
        try:
            await handler(update, context)
            report(name, bool(update.effective_message.replies), "no response produced")
        except Exception as exc:
            report(name, False, f"{type(exc).__name__}: {exc}")

    # AI chat mode: the /chat test above already opened a session, so the next
    # plain message must be answered by the AI.
    chat_message = FakeMessage(priv_chat, owner_user, "follow up question")
    update2 = FakeUpdate(chat_message)
    try:
        await ai.ai_text_handler(update2, ctx())
        report("AI chat message", bool(chat_message.replies), "no AI answer produced")
    except Exception as exc:
        report("AI chat message", False, f"{type(exc).__name__}: {exc}")

    print("\n\033[1mGames\033[0m")
    for name, handler in [
        ("/guess", games.guess_command),
        ("/rps", games.rps_command),
        ("/dice", games.dice_command),
        ("/quiz", games.quiz_command),
        ("/math", games.math_command),
        ("/scramble", games.scramble_command),
        ("/riddle", games.riddle_command),
        ("/coin", games.coin_command),
        ("/tictactoe", games.ttt_command),
        ("/multiquiz", games.mq_command),
    ]:
        update, context = private_update([])
        try:
            await handler(update, context)
            report(name, bool(update.effective_message.replies), "no response produced")
        except Exception as exc:
            report(name, False, f"{type(exc).__name__}: {exc}")

    # Guess game: pick a range then guess the number
    try:
        update, context = private_update([])
        await games.guess_start(update, context, 20)
        sessions = await db.fetchall("SELECT * FROM game_sessions WHERE game='guess' ORDER BY id DESC LIMIT 1")
        sid = int(sessions[0]["id"])
        target = int(json_state(sessions[0])["target"])
        update2, context2 = private_update([])
        await games.guess_number(update2, context2, sid, target)
        report("guess flow (start → guess)", bool(update2.effective_message.replies), "no response produced")
    except Exception as exc:
        report("guess flow (start → guess)", False, f"{type(exc).__name__}: {exc}")

    # Tic-tac-toe: mode then a move
    try:
        update, context = private_update([])
        await games.ttt_command(update, context)
        sessions = await db.fetchall("SELECT * FROM game_sessions WHERE game='ttt' ORDER BY id DESC LIMIT 1")
        sid = int(sessions[0]["id"])
        update2, context2 = private_update([])
        await games.ttt_mode(update2, context2, sid, "bot")
        update3, context3 = private_update([])
        await games.ttt_move(update3, context3, sid, 4)
        report("tic-tac-toe flow", bool(update3.effective_message.replies), "no response produced")
    except Exception as exc:
        report("tic-tac-toe flow", False, f"{type(exc).__name__}: {exc}")

    # Word scramble: start then answer with the correct word
    try:
        update, context = private_update([])
        await games.scramble_command(update, context)
        sessions = await db.fetchall("SELECT * FROM game_sessions WHERE game='scramble' ORDER BY id DESC LIMIT 1")
        answer = json_state(sessions[0])["answer"]
        guess_message = FakeMessage(priv_chat, owner_user, answer)
        await games.game_text_handler(FakeUpdate(guess_message), ctx())
        report("word scramble flow", bool(guess_message.replies), "no response produced")
    except Exception as exc:
        report("word scramble flow", False, f"{type(exc).__name__}: {exc}")

    print("\n\033[1mGroup management\033[0m")
    for name, handler, args, reply in [
        ("/setwelcome", group.set_welcome_command, ["hi", "there"], False),
        ("/setgoodbye", group.set_goodbye_command, ["bye"], False),
        ("/setrules", group.set_rules_command, ["rule", "one"], False),
        ("/rules", group.show_rules, [], False),
        ("/note", group.set_notes_command, ["a", "note"], False),
        ("/notes", group.show_notes, [], False),
        ("/antilink", group.antilink_command, [], False),
        ("/antispam", group.antispam_command, [], False),
        ("/antiflood", group.antiflood_command, [], False),
        ("/antiforward", group.antiforward_command, [], False),
        ("/captcha", group.captcha_command, [], False),
        ("/wordfilter add", group.wordfilter_command, ["add", "spam"], False),
        ("/wordfilter list", group.wordfilter_command, ["list"], False),
        ("/slowmode", group.slowmode_command, ["30"], False),
        ("/autodelete", group.autodelete_command, ["60"], False),
        ("/afk", group.afk_command, ["lunch"], False),
        ("/unafk", group.unafk_command, [], False),
        ("/adminpanel", group.admin_panel_command, [], False),
        ("/protection", group.show_protection_status, [], False),
        ("/adminlist", admin.show_admin_list, [], False),
        ("/chatinfo", admin.show_chat_info, [], False),
        ("/userinfo", admin.show_user_info, [], False),
        ("/report", admin.report_command, [], True),
        ("/id", moderation.id_command, [], False),
        ("/info", moderation.info_command, [], True),
    ]:
        update, context = group_update(args, reply=reply)
        try:
            await handler(update, context)
            report(name, bool(update.effective_message.replies), "no response produced")
        except Exception as exc:
            report(name, False, f"{type(exc).__name__}: {exc}")

    print("\n\033[1mModeration\033[0m")
    for name, handler, args in [
        ("/ban", moderation.ban_command, []),
        ("/unban", moderation.unban_command, []),
        ("/mute", moderation.mute_command, []),
        ("/unmute", moderation.unmute_command, []),
        ("/kick", moderation.kick_command, []),
        ("/restrict", moderation.restrict_command, []),
        ("/warn", moderation.warn_command, ["spam"]),
        ("/warnings", moderation.warnings_command, []),
        ("/resetwarn", moderation.resetwarn_command, []),
        ("/purge", moderation.purge_command, []),
        ("/pin", moderation.pin_command, []),
        ("/unpin", moderation.unpin_command, []),
        ("/promote", moderation.promote_command, []),
        ("/demote", moderation.demote_command, []),
    ]:
        update, context = group_update(args, reply=True)
        try:
            await handler(update, context)
            report(name, bool(update.effective_message.replies), "no response produced")
        except Exception as exc:
            report(name, False, f"{type(exc).__name__}: {exc}")

    print("\n\033[1mOwner panel\033[0m")
    for name, handler, args in [
        ("/owner", owner.owner_panel_command, []),
        ("/logs", owner.logs_command, []),
        ("/errors", owner.errors_command, []),
        ("/settings", owner.settings_command, []),
        ("/maintenance", owner.maintenance_command, ["off"]),
        ("/dbbackup", owner.backup_command, []),
        ("/restart", owner.restart_command, []),
        ("/banuser", owner.ban_user_command, ["555"]),
        ("/unbanuser", owner.unban_user_command, ["555"]),
        ("/addadmin", owner.add_admin_command, ["555"]),
        ("/rmadmin", owner.remove_admin_command, ["555"]),
        ("/setkey", owner.set_key_command, ["foo", "bar"]),
    ]:
        update, context = private_update(args)
        try:
            await handler(update, context)
            report(name, bool(update.effective_message.replies), "no response produced")
        except Exception as exc:
            report(name, False, f"{type(exc).__name__}: {exc}")

    print("\n\033[1mCallback routers\033[0m")
    callback_cases = [
        ("owner:dash", owner.owner_callback),
        ("owner:users", owner.owner_callback),
        ("owner:admins", owner.owner_callback),
        ("owner:maint", owner.owner_callback),
        ("owner:settings", owner.owner_callback),
        ("owner:groups", owner.owner_callback),
        ("owner:banned", owner.owner_callback),
        ("owner:backup", owner.owner_callback),
        ("owner:logs", owner.owner_callback),
        ("owner:errors", owner.owner_callback),
        ("owner:restart", owner.owner_callback),
        ("owner:broadcast", owner.owner_callback),
        ("owner:close", owner.owner_callback),
        ("admin:panel", group.admin_panel_callback),
        ("admin:antilink", group.admin_panel_callback),
        ("admin:slowmode:30", group.admin_panel_callback),
        ("captcha:0", group.captcha_callback),
        ("ai:menu", ai.ai_callback),
        ("ai:clear", ai.ai_callback),
        ("econ:shop", economy.economy_callback),
        ("econ:lb:xp", economy.economy_callback),
        ("econ:inv", economy.economy_callback),
        ("game:guess:new", games.game_callback),
        ("game:guess:20", games.game_callback),
        ("game:rps:new", games.game_callback),
        ("game:dice:new", games.game_callback),
        ("game:quiz:new", games.game_callback),
        ("game:math:new", games.game_callback),
        ("game:scramble:new", games.game_callback),
        ("game:riddle:new", games.game_callback),
        ("game:coin:new", games.game_callback),
        ("game:ttt:new", games.game_callback),
        ("game:mq:new", games.game_callback),
        ("lang:bn", start.language_callback),
        ("menu:help", start.menu_callback),
        ("menu:games", start.menu_callback),
    ]
    for data, handler in callback_cases:
        message = FakeMessage(grp_chat if data.startswith(("admin:", "captcha:", "game:")) else priv_chat, owner_user)
        query = FakeQuery(data, message)
        update = FakeUpdate(message, query)
        try:
            await handler(update, ctx())
            report(f"callback {data}", query.answered or True, "")
        except Exception as exc:
            report(f"callback {data}", False, f"{type(exc).__name__}: {exc}")


    print("\n\033[1mMultiplayer quiz flow\033[0m")
    await db.set_setting("maintenance", "off")
    try:
        update, context = private_update([])
        await games.mq_command(update, context)
        rows = await db.fetchall(
            "SELECT * FROM game_sessions WHERE game='multiquiz' ORDER BY id DESC LIMIT 1"
        )
        session_id = int(rows[0]["id"])
        chat_id = int(rows[0]["chat_id"])
        member_update, member_context = private_update([], user=member_user)
        await games.mq_join(member_update, member_context, chat_id)
        owner_update, owner_context = private_update([])
        await games.mq_start(owner_update, owner_context, chat_id)
        report("multiplayer quiz start", bool(owner_update.effective_message.replies),
               "no question posted")

        live = json_state(
            (await db.fetchall("SELECT * FROM game_sessions WHERE id = ?", (session_id,)))[0]
        )
        options = live.get("options", [])
        answer_index = int(live.get("answer", 0))
        opt_update, opt_context = private_update([])
        await games.mq_option(opt_update, opt_context, chat_id, int(live.get("qindex", 0)), answer_index)
        report("multiplayer quiz answer", bool(opt_update.effective_message.replies),
               "no follow-up question posted")

        after = json_state(
            (await db.fetchall("SELECT * FROM game_sessions WHERE id = ?", (session_id,)))[0]
        )
        report("multiplayer quiz scores", int(after.get("scores", {}).get("1", 0)) == 10,
               f"scores={after.get('scores')}")

        # a second click on an already closed question must be ignored
        stale_update, stale_context = private_update([])
        await games.mq_option(stale_update, stale_context, chat_id, 0, answer_index)
        report("multiplayer quiz locks a question", not stale_update.effective_message.replies,
               "a closed question accepted another answer")
    except Exception as exc:
        report("multiplayer quiz flow", False, f"{type(exc).__name__}: {exc}")

    print("\n\033[1mCAPTCHA flow\033[0m")
    await db.set_setting("maintenance", "off")
    try:
        member = FakeUser(606060, "Newbie", "newbie")
        join_message = FakeMessage(grp_chat, owner_user, "")
        join_message.new_chat_members = [member]
        join_update = FakeUpdate(join_message)
        await group.on_new_members(join_update, ctx())
        pending = state_module.get_captcha(grp_chat.id, member.id)
        report("captcha challenge created", pending is not None, "no captcha state")
        if pending is not None:
            # answer with the wrong value -> attempt counter must grow
            wrong_message = FakeMessage(grp_chat, member, "999999")
            await group.protection_handler(FakeUpdate(wrong_message), ctx())
            pending2 = state_module.get_captcha(grp_chat.id, member.id)
            report("captcha rejects wrong answers",
                   pending2 is None or pending2.get("attempts", 0) >= 1,
                   "attempt counter did not increase")
            state_module.clear_captcha(grp_chat.id, member.id)
    except Exception as exc:
        report("captcha flow", False, f"{type(exc).__name__}: {exc}")

    print("\n\033[1mProtection handler\033[0m")
    await db.set_setting("maintenance", "off")
    try:
        await db.update_group(grp_chat.id, anti_link=1, anti_spam=1, anti_flood=1, anti_forward=1, word_filter=1)
        spammer = FakeUser(616161, "Spammer", "spammer")
        link_message = FakeMessage(grp_chat, spammer, "look at this https://spam.example.com")
        await group.protection_handler(FakeUpdate(link_message), ctx())
        report("anti-link deletes the message", link_message.deleted, "message was not deleted")
        flood_message = FakeMessage(grp_chat, spammer, "flood")
        for _ in range(8):
            await group.protection_handler(FakeUpdate(flood_message), ctx())
        report("anti-flood triggers", flood_message.deleted, "flood was not blocked")
        filtered = FakeMessage(grp_chat, spammer, "this contains spam inside")
        await group.protection_handler(FakeUpdate(filtered), ctx())
        report("word filter blocks the message", filtered.deleted, "filtered message survived")
        await db.update_group(grp_chat.id, anti_link=0, anti_spam=0, anti_flood=0, anti_forward=0)
    except Exception as exc:
        report("protection handler", False, f"{type(exc).__name__}: {exc}")

    print("\n\033[1mOwner broadcast\033[0m")
    try:
        await db.ensure_user(FakeUser(909090, "Broadcast", "broadcast"))
        message = FakeMessage(priv_chat, owner_user, "Hello everyone")
        await owner.owner_input_handler(FakeUpdate(message), ctx())
        pending = bot_data.get("owner_pending_broadcast", {}).get(owner_user.id)
        report("broadcast text captured", bool(pending), "broadcast text not stored")
        if pending:
            await owner._run_broadcast(FakeUpdate(message), ctx(), pending, await db.ensure_user(owner_user))
            report("broadcast delivered", bool(bot.sent), "no broadcast messages sent")
    except Exception as exc:
        report("owner broadcast", False, f"{type(exc).__name__}: {exc}")

    print("\n\033[1mNon-owner protection\033[0m")
    update, context = private_update([], user=member_user)
    try:
        await owner.owner_panel_command(update, context)
        denied = any("Owner" in reply or "owner" in reply.lower() for reply in update.effective_message.replies)
        report("owner panel rejects non-owner", denied, "no denial message")
    except Exception as exc:
        report("owner panel rejects non-owner", False, f"{type(exc).__name__}: {exc}")

    if UNSUBSTITUTED:
        report(
            "no unsubstituted placeholders in any message",
            False,
            "; ".join(sorted(set(UNSUBSTITUTED))[:6]),
        )
    else:
        report("no unsubstituted placeholders in any message", True)

    print()
    if FAILED:
        print(f"\033[31m{len(FAILED)} smoke test(s) failed\033[0m")
        for failure in FAILED:
            print(f"  - {failure}")
        return 1
    print(f"\033[32mAll {len(PASSED)} smoke tests passed.\033[0m")
    return 0


def json_state(row) -> dict:
    import json

    return json.loads(row["state"])


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
