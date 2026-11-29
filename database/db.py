"""
Async SQLite data-access layer for BMT ULTIMATE AI.

Single shared connection (aiosqlite runs statements on a worker thread) with
explicit transactions for every balance mutation, so rewards can never be
claimed twice and transfers cannot interleave.
"""

from __future__ import annotations

import asyncio
import json
import math
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Iterable, Optional

import aiosqlite

from database.models import DEFAULT_SETTINGS, PRAGMAS, SCHEMA

Row = sqlite3.Row

LEVEL_BASE = 100
LEVEL_STEP = 50


def level_info(xp: int) -> tuple[int, int, int]:
    """Return ``(level, xp_into_level, xp_needed_for_next_level)``."""
    level = 1
    needed = LEVEL_BASE
    remaining = max(0, int(xp))
    while remaining >= needed:
        remaining -= needed
        level += 1
        needed = LEVEL_BASE + (level - 1) * LEVEL_STEP
    return level, remaining, needed


class Database:
    """Thin, explicit wrapper around aiosqlite."""

    def __init__(self, path: str, default_coins: int = 0) -> None:
        self.path = path
        self.default_coins = default_coins
        self._conn: Optional[aiosqlite.Connection] = None
        self._lock = asyncio.Lock()
        self._in_tx = False

    # ------------------------------------------------------------ lifecycle
    async def connect(self) -> "Database":
        parent = Path(self.path).expanduser().parent
        if str(parent) not in ("", "."):
            parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self.path, isolation_level=None)
        self._conn.row_factory = aiosqlite.Row
        for pragma in PRAGMAS:
            await self._conn.execute(pragma)
        return self

    async def close(self) -> None:
        if self._conn is not None:
            try:
                await self._conn.close()
            finally:
                self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("Database is not connected")
        return self._conn

    # ---------------------------------------------------------- primitives
    async def execute(self, sql: str, params: Iterable[Any] = ()) -> int:
        cur = await self.conn.execute(sql, tuple(params))
        last_id = cur.lastrowid
        await cur.close()
        return int(last_id or 0)

    async def executemany(self, sql: str, seq: Iterable[Iterable[Any]]) -> None:
        cur = await self.conn.executemany(sql, [tuple(p) for p in seq])
        await cur.close()

    async def fetchone(self, sql: str, params: Iterable[Any] = ()) -> Optional[Row]:
        cur = await self.conn.execute(sql, tuple(params))
        row = await cur.fetchone()
        await cur.close()
        return row

    async def fetchall(self, sql: str, params: Iterable[Any] = ()) -> list[Row]:
        cur = await self.conn.execute(sql, tuple(params))
        rows = await cur.fetchall()
        await cur.close()
        return list(rows)

    async def fetchval(self, sql: str, params: Iterable[Any] = (), default: Any = None) -> Any:
        row = await self.fetchone(sql, params)
        if row is None:
            return default
        value = row[0]
        return default if value is None else value

    @asynccontextmanager
    async def transaction(self):
        """Atomic block. Nested calls join the outer transaction."""
        if self._in_tx:
            yield self
            return
        async with self._lock:
            if self._in_tx:  # pragma: no cover - race guard
                yield self
                return
            await self.conn.execute("BEGIN IMMEDIATE")
            self._in_tx = True
            try:
                yield self
            except Exception:
                self._in_tx = False
                await self.conn.execute("ROLLBACK")
                raise
            else:
                self._in_tx = False
                await self.conn.execute("COMMIT")

    # --------------------------------------------------------------- schema
    async def apply_schema(self) -> None:
        for statement in SCHEMA:
            await self.conn.execute(statement)

    async def seed_settings(self) -> None:
        for key, value in DEFAULT_SETTINGS.items():
            await self.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value)
            )

    # --------------------------------------------------------------- users
    async def ensure_user(self, tg_user: Any, language: Optional[str] = None) -> dict:
        """Insert or refresh a user row and guarantee an economy row exists."""
        tg_id = int(getattr(tg_user, "id", tg_user))
        username = getattr(tg_user, "username", None)
        first_name = getattr(tg_user, "first_name", None)
        last_name = getattr(tg_user, "last_name", None)
        is_bot = 1 if getattr(tg_user, "is_bot", False) else 0

        async with self.transaction():
            row = await self.fetchone("SELECT * FROM users WHERE telegram_id = ?", (tg_id,))
            if row is None:
                user_id = await self.execute(
                    """
                    INSERT INTO users (telegram_id, username, first_name, last_name, language, is_bot)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (tg_id, username, first_name, last_name, language or "en", is_bot),
                )
            else:
                user_id = int(row["id"])
                await self.execute(
                    """
                    UPDATE users
                       SET username = ?, first_name = ?, last_name = ?, is_bot = ?,
                           last_seen = datetime('now')
                     WHERE id = ?
                    """,
                    (username, first_name, last_name, is_bot, user_id),
                )
            await self.execute(
                "INSERT OR IGNORE INTO economy (user_id, coins) VALUES (?, ?)",
                (user_id, self.default_coins),
            )
            row = await self.fetchone("SELECT * FROM users WHERE id = ?", (user_id,))
        return dict(row) if row is not None else {}

    async def get_user(self, telegram_id: int) -> Optional[dict]:
        row = await self.fetchone("SELECT * FROM users WHERE telegram_id = ?", (int(telegram_id),))
        return dict(row) if row is not None else None

    async def get_user_row(self, user_id: int) -> Optional[dict]:
        row = await self.fetchone("SELECT * FROM users WHERE id = ?", (int(user_id),))
        return dict(row) if row is not None else None

    async def touch_user(self, user_id: int) -> None:
        await self.execute(
            "UPDATE users SET last_seen = datetime('now') WHERE id = ?", (int(user_id),)
        )

    async def set_language(self, user_id: int, language: str) -> None:
        await self.execute("UPDATE users SET language = ? WHERE id = ?", (language, int(user_id)))

    async def set_ban(self, user_id: int, banned: bool, reason: str = "") -> None:
        await self.execute(
            "UPDATE users SET is_banned = ?, ban_reason = ? WHERE id = ?",
            (1 if banned else 0, reason, int(user_id)),
        )

    async def bump_warnings(self, user_id: int, delta: int = 1) -> int:
        await self.execute(
            "UPDATE users SET warnings_count = MAX(0, warnings_count + ?) WHERE id = ?",
            (int(delta), int(user_id)),
        )
        value = await self.fetchval(
            "SELECT warnings_count FROM users WHERE id = ?", (int(user_id),), 0
        )
        return int(value or 0)

    # ------------------------------------------------------------- economy
    async def get_economy(self, user_id: int) -> dict:
        row = await self.fetchone("SELECT * FROM economy WHERE user_id = ?", (int(user_id),))
        if row is None:
            await self.execute(
                "INSERT OR IGNORE INTO economy (user_id, coins) VALUES (?, ?)",
                (int(user_id), self.default_coins),
            )
            row = await self.fetchone("SELECT * FROM economy WHERE user_id = ?", (int(user_id),))
        data = dict(row) if row is not None else {}
        level, into, need = level_info(int(data.get("xp") or 0))
        data["level"] = level
        data["xp_into_level"] = into
        data["xp_needed"] = need
        return data

    async def award(
        self,
        user_id: int,
        coins: int = 0,
        xp: int = 0,
        kind: str = "reward",
        meta: Optional[str] = None,
    ) -> dict:
        """Atomically add coins/xp and record a transaction row."""
        async with self.transaction():
            eco = await self.get_economy(int(user_id))
            new_coins = int(eco.get("coins") or 0) + int(coins)
            new_xp = int(eco.get("xp") or 0) + int(xp)
            level, _, _ = level_info(new_xp)
            await self.execute(
                """
                UPDATE economy
                   SET coins = ?, xp = ?, level = ?, updated_at = datetime('now')
                 WHERE user_id = ?
                """,
                (new_coins, new_xp, level, int(user_id)),
            )
            if coins:
                await self.execute(
                    """
                    INSERT INTO transactions (user_id, kind, amount, balance_after, meta)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (int(user_id), kind, int(coins), new_coins, meta),
                )
        return {"coins": new_coins, "xp": new_xp, "level": level}

    async def spend(
        self,
        user_id: int,
        coins: int,
        kind: str = "spend",
        meta: Optional[str] = None,
    ) -> bool:
        """Deduct coins atomically. Returns False when the balance is short."""
        async with self.transaction():
            eco = await self.get_economy(int(user_id))
            balance = int(eco.get("coins") or 0)
            if balance < int(coins):
                return False
            new_balance = balance - int(coins)
            await self.execute(
                """
                UPDATE economy SET coins = ?, updated_at = datetime('now') WHERE user_id = ?
                """,
                (new_balance, int(user_id)),
            )
            await self.execute(
                """
                INSERT INTO transactions (user_id, kind, amount, balance_after, meta)
                VALUES (?, ?, ?, ?, ?)
                """,
                (int(user_id), kind, -int(coins), new_balance, meta),
            )
        return True

    async def claim_daily(self, user_id: int, base: int, streak_bonus: int = 0) -> dict:
        """Claim the daily reward exactly once per 24h window."""
        async with self.transaction():
            eco = await self.get_economy(int(user_id))
            last = eco.get("daily_claimed_at")
            if last:
                ok = await self.fetchval(
                    """
                    SELECT CASE WHEN daily_claimed_at <= datetime('now', '-24 hours')
                                THEN 1 ELSE 0 END FROM economy WHERE user_id = ?
                    """,
                    (int(user_id),),
                    0,
                )
                if not ok:
                    return {"claimed": False, "reason": "already_claimed", "next": last}
            bonus = int(streak_bonus) if last else 0
            reward = int(base) + bonus
            new_coins = int(eco.get("coins") or 0) + reward
            new_xp = int(eco.get("xp") or 0) + 25
            level, _, _ = level_info(new_xp)
            await self.execute(
                """
                UPDATE economy
                   SET coins = ?, xp = ?, level = ?, daily_claimed_at = datetime('now'),
                       updated_at = datetime('now')
                 WHERE user_id = ?
                """,
                (new_coins, new_xp, level, int(user_id)),
            )
            await self.execute(
                """
                INSERT INTO transactions (user_id, kind, amount, balance_after, meta)
                VALUES (?, 'daily', ?, ?, ?)
                """,
                (int(user_id), reward, new_coins, f"bonus={bonus}"),
            )
        return {"claimed": True, "reward": reward, "bonus": bonus, "coins": new_coins}

    async def transfer(
        self,
        from_id: int,
        to_id: int,
        amount: int,
        fee_percent: int = 0,
    ) -> dict:
        """Atomically move coins between two users."""
        amount = int(amount)
        if amount <= 0:
            return {"ok": False, "reason": "invalid_amount"}
        async with self.transaction():
            src = await self.get_economy(int(from_id))
            dst = await self.get_economy(int(to_id))
            balance = int(src.get("coins") or 0)
            if balance < amount:
                return {"ok": False, "reason": "insufficient", "balance": balance}
            fee = (amount * int(fee_percent)) // 100
            received = amount - fee
            new_src = balance - amount
            new_dst = int(dst.get("coins") or 0) + received
            await self.execute(
                "UPDATE economy SET coins = ?, updated_at = datetime('now') WHERE user_id = ?",
                (new_src, int(from_id)),
            )
            await self.execute(
                "UPDATE economy SET coins = ?, updated_at = datetime('now') WHERE user_id = ?",
                (new_dst, int(to_id)),
            )
            await self.execute(
                """
                INSERT INTO transactions (user_id, kind, amount, balance_after, meta)
                VALUES (?, 'transfer_out', ?, ?, ?)
                """,
                (int(from_id), -amount, new_src, f"to={to_id} fee={fee}"),
            )
            await self.execute(
                """
                INSERT INTO transactions (user_id, kind, amount, balance_after, meta)
                VALUES (?, 'transfer_in', ?, ?, ?)
                """,
                (int(to_id), received, new_dst, f"from={from_id} fee={fee}"),
            )
        return {
            "ok": True,
            "sent": amount,
            "received": received,
            "fee": fee,
            "sender_balance": new_src,
            "receiver_balance": new_dst,
        }

    async def transactions(self, user_id: int, limit: int = 15) -> list[dict]:
        rows = await self.fetchall(
            """
            SELECT kind, amount, balance_after, meta, created_at
              FROM transactions WHERE user_id = ? ORDER BY id DESC LIMIT ?
            """,
            (int(user_id), int(limit)),
        )
        return [dict(r) for r in rows]

    # ------------------------------------------------------------ inventory
    async def add_item(self, user_id: int, item_key: str, qty: int = 1) -> None:
        await self.execute(
            """
            INSERT INTO inventory (user_id, item_key, qty)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, item_key)
            DO UPDATE SET qty = qty + excluded.qty, updated_at = datetime('now')
            """,
            (int(user_id), item_key, int(qty)),
        )

    async def remove_item(self, user_id: int, item_key: str, qty: int = 1) -> bool:
        row = await self.fetchone(
            "SELECT qty FROM inventory WHERE user_id = ? AND item_key = ?",
            (int(user_id), item_key),
        )
        if row is None or int(row["qty"]) < int(qty):
            return False
        await self.execute(
            """
            UPDATE inventory SET qty = qty - ?, updated_at = datetime('now')
             WHERE user_id = ? AND item_key = ?
            """,
            (int(qty), int(user_id), item_key),
        )
        await self.execute(
            "DELETE FROM inventory WHERE user_id = ? AND item_key = ? AND qty <= 0",
            (int(user_id), item_key),
        )
        return True

    async def inventory(self, user_id: int) -> list[dict]:
        rows = await self.fetchall(
            "SELECT item_key, qty, updated_at FROM inventory WHERE user_id = ? ORDER BY item_key",
            (int(user_id),),
        )
        return [dict(r) for r in rows]

    # --------------------------------------------------------------- games
    async def record_game(
        self,
        user_id: int,
        game: str,
        result: str,
        xp: int = 0,
        coins: int = 0,
    ) -> dict:
        """result: win | loss | draw"""
        async with self.transaction():
            await self.execute(
                """
                INSERT INTO game_scores (user_id, game, wins, losses, draws, xp_earned, coins_earned)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id, game) DO UPDATE SET
                    wins        = wins + excluded.wins,
                    losses      = losses + excluded.losses,
                    draws       = draws + excluded.draws,
                    xp_earned   = xp_earned + excluded.xp_earned,
                    coins_earned = coins_earned + excluded.coins_earned,
                    updated_at  = datetime('now')
                """,
                (
                    int(user_id),
                    game,
                    1 if result == "win" else 0,
                    1 if result == "loss" else 0,
                    1 if result == "draw" else 0,
                    int(xp),
                    int(coins),
                ),
            )
            row = await self.fetchone(
                "SELECT * FROM game_scores WHERE user_id = ? AND game = ?",
                (int(user_id), game),
            )
        return dict(row) if row is not None else {}

    async def game_scores(self, user_id: int) -> list[dict]:
        rows = await self.fetchall(
            "SELECT * FROM game_scores WHERE user_id = ? ORDER BY wins DESC, xp_earned DESC",
            (int(user_id),),
        )
        return [dict(r) for r in rows]

    async def leaderboard(self, metric: str = "coins", limit: int = 10) -> list[dict]:
        column = {"coins": "e.coins", "xp": "e.xp", "level": "e.level"}.get(metric, "e.coins")
        rows = await self.fetchall(
            f"""
            SELECT u.telegram_id, u.username, u.first_name, u.last_name,
                   e.coins, e.xp, e.level
              FROM economy e JOIN users u ON u.id = e.user_id
             WHERE u.is_banned = 0
             ORDER BY {column} DESC, e.coins DESC
             LIMIT ?
            """,
            (int(limit),),
        )
        return [dict(r) for r in rows]

    async def game_leaderboard(self, game: str, limit: int = 10) -> list[dict]:
        """Per-game leaderboard (wins first, then XP earned)."""
        rows = await self.fetchall(
            """
            SELECT u.telegram_id, u.username, u.first_name, u.last_name,
                   s.wins, s.losses, s.draws, s.xp_earned, s.coins_earned
              FROM game_scores s JOIN users u ON u.id = s.user_id
             WHERE s.game = ? AND u.is_banned = 0
             ORDER BY s.wins DESC, s.xp_earned DESC, s.coins_earned DESC
             LIMIT ?
            """,
            (str(game), int(limit)),
        )
        return [dict(r) for r in rows]

    # ------------------------------------------------------- game sessions
    async def create_session(
        self, chat_id: int, user_id: int, game: str, state: Optional[dict] = None
    ) -> int:
        await self.execute(
            """
            INSERT INTO game_sessions (chat_id, user_id, game, status, state)
            VALUES (?, ?, ?, 'active', ?)
            """,
            (int(chat_id), int(user_id), game, json.dumps(state or {})),
        )
        row = await self.fetchone(
            "SELECT id FROM game_sessions WHERE chat_id = ? AND user_id = ? AND game = ? "
            "ORDER BY id DESC LIMIT 1",
            (int(chat_id), int(user_id), game),
        )
        return int(row["id"]) if row else 0

    async def update_session(self, session_id: int, state: Optional[dict] = None, status: str = "active") -> None:
        await self.execute(
            "UPDATE game_sessions SET state = ?, status = ?, updated_at = datetime('now') WHERE id = ?",
            (json.dumps(state or {}), status, int(session_id)),
        )

    async def get_session(self, session_id: int) -> Optional[dict]:
        row = await self.fetchone("SELECT * FROM game_sessions WHERE id = ?", (int(session_id),))
        if row is None:
            return None
        data = dict(row)
        try:
            data["state"] = json.loads(data.get("state") or "{}")
        except (ValueError, TypeError):
            data["state"] = {}
        return data

    async def active_session(self, chat_id: int, user_id: int, game: str) -> Optional[dict]:
        row = await self.fetchone(
            """
            SELECT * FROM game_sessions
             WHERE chat_id = ? AND user_id = ? AND game = ? AND status = 'active'
             ORDER BY id DESC LIMIT 1
            """,
            (int(chat_id), int(user_id), game),
        )
        if row is None:
            return None
        data = dict(row)
        try:
            data["state"] = json.loads(data.get("state") or "{}")
        except (ValueError, TypeError):
            data["state"] = {}
        return data

    async def chat_session(self, chat_id: int, game: str) -> Optional[dict]:
        row = await self.fetchone(
            """
            SELECT * FROM game_sessions
             WHERE chat_id = ? AND game = ? AND status = 'active'
             ORDER BY id DESC LIMIT 1
            """,
            (int(chat_id), game),
        )
        if row is None:
            return None
        data = dict(row)
        try:
            data["state"] = json.loads(data.get("state") or "{}")
        except (ValueError, TypeError):
            data["state"] = {}
        return data

    async def end_sessions(self, session_id: int) -> None:
        await self.execute(
            "UPDATE game_sessions SET status = 'ended', updated_at = datetime('now') WHERE id = ?",
            (int(session_id),),
        )

    # -------------------------------------------------------------- groups
    async def ensure_group(self, chat: Any) -> dict:
        chat_id = int(getattr(chat, "id", chat))
        title = getattr(chat, "title", None)
        username = getattr(chat, "username", None)
        await self.execute(
            """
            INSERT OR IGNORE INTO groups (chat_id, title, username) VALUES (?, ?, ?)
            """,
            (chat_id, title, username),
        )
        await self.execute(
            "UPDATE groups SET title = COALESCE(?, title), username = COALESCE(?, username) WHERE chat_id = ?",
            (title, username, chat_id),
        )
        row = await self.fetchone("SELECT * FROM groups WHERE chat_id = ?", (chat_id,))
        return dict(row) if row is not None else {}

    async def get_group(self, chat_id: int) -> Optional[dict]:
        row = await self.fetchone("SELECT * FROM groups WHERE chat_id = ?", (int(chat_id),))
        return dict(row) if row is not None else None

    async def update_group(self, chat_id: int, **fields: Any) -> None:
        if not fields:
            return
        allowed = {
            "welcome_text", "goodbye_text", "rules", "notes", "anti_link", "anti_spam",
            "anti_flood", "anti_forward", "word_filter", "captcha", "slow_mode",
            "auto_delete", "afk_enabled", "is_active", "title", "username",
        }
        clean = {k: v for k, v in fields.items() if k in allowed}
        if not clean:
            return
        assignments = ", ".join(f"{k} = ?" for k in clean)
        await self.execute(
            f"UPDATE groups SET {assignments}, updated_at = datetime('now') WHERE chat_id = ?",
            (*clean.values(), int(chat_id)),
        )

    async def all_groups(self, limit: int = 500) -> list[dict]:
        rows = await self.fetchall(
            "SELECT * FROM groups ORDER BY id DESC LIMIT ?", (int(limit),)
        )
        return [dict(r) for r in rows]

    async def group_count(self) -> int:
        return int(await self.fetchval("SELECT COUNT(*) FROM groups", (), 0) or 0)

    # ------------------------------------------------------------- filters
    async def add_filter(
        self, chat_id: int, kind: str, pattern: str, action: str, created_by: int
    ) -> None:
        await self.execute(
            """
            INSERT OR IGNORE INTO filters (chat_id, kind, pattern, action, created_by)
            VALUES (?, ?, ?, ?, ?)
            """,
            (int(chat_id), kind, pattern, action, int(created_by)),
        )

    async def remove_filter(self, chat_id: int, kind: str, pattern: str) -> bool:
        cur = await self.execute(
            "DELETE FROM filters WHERE chat_id = ? AND kind = ? AND pattern = ?",
            (int(chat_id), kind, pattern),
        )
        return bool(cur)

    async def filters(self, chat_id: int, kind: Optional[str] = None) -> list[dict]:
        if kind:
            rows = await self.fetchall(
                "SELECT * FROM filters WHERE chat_id = ? AND kind = ?", (int(chat_id), kind)
            )
        else:
            rows = await self.fetchall("SELECT * FROM filters WHERE chat_id = ?", (int(chat_id),))
        return [dict(r) for r in rows]

    # ------------------------------------------------------------ warnings
    async def add_warning(self, chat_id: int, user_id: int, reason: str, warned_by: int) -> int:
        warning_id = await self.execute(
            """
            INSERT INTO warnings (chat_id, user_id, reason, warned_by) VALUES (?, ?, ?, ?)
            """,
            (int(chat_id), int(user_id), reason, int(warned_by)),
        )
        await self.bump_warnings(int(user_id), 1)
        return warning_id

    async def warnings(self, chat_id: int, user_id: int, active_only: bool = True) -> list[dict]:
        sql = "SELECT * FROM warnings WHERE chat_id = ? AND user_id = ?"
        if active_only:
            sql += " AND active = 1"
        sql += " ORDER BY id DESC"
        rows = await self.fetchall(sql, (int(chat_id), int(user_id)))
        return [dict(r) for r in rows]

    async def reset_warnings(self, chat_id: int, user_id: int) -> int:
        await self.execute(
            "UPDATE warnings SET active = 0 WHERE chat_id = ? AND user_id = ?",
            (int(chat_id), int(user_id)),
        )
        await self.execute(
            "UPDATE users SET warnings_count = 0 WHERE id = ?", (int(user_id),)
        )
        count = int(
            await self.fetchval(
                "SELECT COUNT(*) FROM warnings WHERE chat_id = ? AND user_id = ? AND active = 1",
                (int(chat_id), int(user_id)),
                0,
            )
            or 0
        )
        return count

    async def warning_count(self, chat_id: int, user_id: int) -> int:
        return int(
            await self.fetchval(
                "SELECT COUNT(*) FROM warnings WHERE chat_id = ? AND user_id = ? AND active = 1",
                (int(chat_id), int(user_id)),
                0,
            )
            or 0
        )

    # ----------------------------------------------------------------- afk
    async def set_afk(self, chat_id: int, user_id: int, reason: str) -> None:
        await self.execute(
            """
            INSERT INTO afk (chat_id, user_id, reason) VALUES (?, ?, ?)
            ON CONFLICT(chat_id, user_id) DO UPDATE SET reason = excluded.reason, since = datetime('now')
            """,
            (int(chat_id), int(user_id), reason),
        )

    async def clear_afk(self, chat_id: int, user_id: int) -> None:
        await self.execute(
            "DELETE FROM afk WHERE chat_id = ? AND user_id = ?", (int(chat_id), int(user_id))
        )

    async def get_afk(self, chat_id: int, user_id: int) -> Optional[dict]:
        row = await self.fetchone(
            "SELECT * FROM afk WHERE chat_id = ? AND user_id = ?", (int(chat_id), int(user_id))
        )
        return dict(row) if row is not None else None

    # ------------------------------------------------------------ settings
    async def get_setting(self, key: str, default: str = "") -> str:
        value = await self.fetchval("SELECT value FROM settings WHERE key = ?", (key,), None)
        return default if value is None else str(value)

    async def set_setting(self, key: str, value: str) -> None:
        await self.execute(
            """
            INSERT INTO settings (key, value, updated_at) VALUES (?, ?, datetime('now'))
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = datetime('now')
            """,
            (key, str(value)),
        )

    async def all_settings(self) -> dict:
        rows = await self.fetchall("SELECT key, value FROM settings")
        return {r["key"]: r["value"] for r in rows}

    # ---------------------------------------------------------------- logs
    async def add_log(
        self,
        level: str,
        action: str,
        chat_id: Optional[int] = None,
        user_id: Optional[int] = None,
        details: str = "",
    ) -> None:
        await self.execute(
            """
            INSERT INTO logs (level, action, chat_id, user_id, details)
            VALUES (?, ?, ?, ?, ?)
            """,
            (level, action, chat_id, user_id, details),
        )

    async def logs(self, limit: int = 20, level: Optional[str] = None) -> list[dict]:
        if level:
            rows = await self.fetchall(
                "SELECT * FROM logs WHERE level = ? ORDER BY id DESC LIMIT ?",
                (level, int(limit)),
            )
        else:
            rows = await self.fetchall(
                "SELECT * FROM logs ORDER BY id DESC LIMIT ?", (int(limit),)
            )
        return [dict(r) for r in rows]

    async def stats(self) -> dict:
        total_users = int(await self.fetchval("SELECT COUNT(*) FROM users", (), 0) or 0)
        banned_users = int(
            await self.fetchval("SELECT COUNT(*) FROM users WHERE is_banned = 1", (), 0) or 0
        )
        active_users = int(
            await self.fetchval(
                "SELECT COUNT(*) FROM users WHERE last_seen >= datetime('now', '-24 hours')",
                (),
                0,
            )
            or 0
        )
        total_groups = int(await self.fetchval("SELECT COUNT(*) FROM groups", (), 0) or 0)
        total_coins = int(await self.fetchval("SELECT COALESCE(SUM(coins), 0) FROM economy", (), 0) or 0)
        total_xp = int(await self.fetchval("SELECT COALESCE(SUM(xp), 0) FROM economy", (), 0) or 0)
        total_messages = int(
            await self.fetchval("SELECT COUNT(*) FROM game_scores", (), 0) or 0
        )
        total_broadcasts = int(
            await self.fetchval("SELECT COUNT(*) FROM broadcasts", (), 0) or 0
        )
        return {
            "total_users": total_users,
            "banned_users": banned_users,
            "active_users": active_users,
            "total_groups": total_groups,
            "total_coins": total_coins,
            "total_xp": total_xp,
            "game_records": total_messages,
            "broadcasts": total_broadcasts,
        }
