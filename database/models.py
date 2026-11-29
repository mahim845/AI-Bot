"""
Database schema for BMT ULTIMATE AI (SQLite).

Every statement is idempotent (``CREATE TABLE IF NOT EXISTS``) so the schema can
be applied on every boot. Foreign keys are enabled on every connection.
"""

from __future__ import annotations

PRAGMAS = (
    "PRAGMA journal_mode=WAL;",
    "PRAGMA synchronous=NORMAL;",
    "PRAGMA foreign_keys=ON;",
    "PRAGMA busy_timeout=8000;",
)

SCHEMA: tuple[str, ...] = (
    # ------------------------------------------------------------------ users
    """
    CREATE TABLE IF NOT EXISTS users (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        telegram_id    INTEGER NOT NULL UNIQUE,
        username       TEXT,
        first_name     TEXT,
        last_name      TEXT,
        language       TEXT    NOT NULL DEFAULT 'en',
        is_banned      INTEGER NOT NULL DEFAULT 0,
        ban_reason     TEXT,
        is_bot         INTEGER NOT NULL DEFAULT 0,
        warnings_count INTEGER NOT NULL DEFAULT 0,
        created_at     TEXT    NOT NULL DEFAULT (datetime('now')),
        last_seen      TEXT    NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_users_last_seen ON users(last_seen);",
    "CREATE INDEX IF NOT EXISTS idx_users_banned ON users(is_banned);",
    # ----------------------------------------------------------------- groups
    """
    CREATE TABLE IF NOT EXISTS groups (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id       INTEGER NOT NULL UNIQUE,
        title         TEXT,
        username      TEXT,
        created_by    INTEGER,
        welcome_text  TEXT,
        goodbye_text  TEXT,
        rules         TEXT,
        notes         TEXT,
        anti_link     INTEGER NOT NULL DEFAULT 0,
        anti_spam     INTEGER NOT NULL DEFAULT 0,
        anti_flood    INTEGER NOT NULL DEFAULT 0,
        anti_forward  INTEGER NOT NULL DEFAULT 0,
        word_filter   INTEGER NOT NULL DEFAULT 1,
        captcha       INTEGER NOT NULL DEFAULT 0,
        slow_mode     INTEGER NOT NULL DEFAULT 0,
        auto_delete   INTEGER NOT NULL DEFAULT 0,
        afk_enabled   INTEGER NOT NULL DEFAULT 1,
        is_active     INTEGER NOT NULL DEFAULT 1,
        created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
        updated_at    TEXT    NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_groups_active ON groups(is_active);",
    # ----------------------------------------------------------------- admins
    """
    CREATE TABLE IF NOT EXISTS admins (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id    INTEGER NOT NULL,
        user_id    INTEGER NOT NULL,
        level      TEXT    NOT NULL DEFAULT 'admin',
        added_by   INTEGER,
        created_at TEXT    NOT NULL DEFAULT (datetime('now')),
        UNIQUE(chat_id, user_id)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_admins_user ON admins(user_id);",
    # --------------------------------------------------------------- warnings
    """
    CREATE TABLE IF NOT EXISTS warnings (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id    INTEGER NOT NULL,
        user_id    INTEGER NOT NULL,
        reason     TEXT,
        warned_by  INTEGER,
        active     INTEGER NOT NULL DEFAULT 1,
        created_at TEXT    NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_warnings_user ON warnings(chat_id, user_id);",
    # ---------------------------------------------------------------- filters
    """
    CREATE TABLE IF NOT EXISTS filters (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id    INTEGER NOT NULL,
        kind       TEXT    NOT NULL,
        pattern    TEXT    NOT NULL,
        action     TEXT    NOT NULL DEFAULT 'delete',
        created_by INTEGER,
        created_at TEXT    NOT NULL DEFAULT (datetime('now')),
        UNIQUE(chat_id, kind, pattern)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_filters_chat ON filters(chat_id);",
    # --------------------------------------------------------------- economy
    """
    CREATE TABLE IF NOT EXISTS economy (
        user_id           INTEGER PRIMARY KEY,
        coins             INTEGER NOT NULL DEFAULT 0,
        xp                INTEGER NOT NULL DEFAULT 0,
        level             INTEGER NOT NULL DEFAULT 1,
        daily_claimed_at  TEXT,
        vip_until         TEXT,
        boost_until       TEXT,
        spins             INTEGER NOT NULL DEFAULT 3,
        display_tag       TEXT,
        created_at        TEXT    NOT NULL DEFAULT (datetime('now')),
        updated_at        TEXT    NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """,
    # ---------------------------------------------------------- transactions
    """
    CREATE TABLE IF NOT EXISTS transactions (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id       INTEGER NOT NULL,
        kind          TEXT    NOT NULL,
        amount        INTEGER NOT NULL,
        balance_after INTEGER NOT NULL,
        meta          TEXT,
        created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_tx_user ON transactions(user_id, id DESC);",
    "CREATE INDEX IF NOT EXISTS idx_tx_created ON transactions(id DESC);",
    # -------------------------------------------------------------- inventory
    """
    CREATE TABLE IF NOT EXISTS inventory (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER NOT NULL,
        item_key   TEXT    NOT NULL,
        qty        INTEGER NOT NULL DEFAULT 1,
        created_at TEXT    NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT    NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, item_key),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_inventory_user ON inventory(user_id);",
    # ------------------------------------------------------------ game_scores
    """
    CREATE TABLE IF NOT EXISTS game_scores (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id      INTEGER NOT NULL,
        game         TEXT    NOT NULL,
        wins         INTEGER NOT NULL DEFAULT 0,
        losses       INTEGER NOT NULL DEFAULT 0,
        draws        INTEGER NOT NULL DEFAULT 0,
        xp_earned    INTEGER NOT NULL DEFAULT 0,
        coins_earned INTEGER NOT NULL DEFAULT 0,
        updated_at   TEXT    NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, game),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_scores_game ON game_scores(game);",
    # ---------------------------------------------------------- game_sessions
    """
    CREATE TABLE IF NOT EXISTS game_sessions (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id    INTEGER NOT NULL,
        user_id    INTEGER NOT NULL,
        game       TEXT    NOT NULL,
        status     TEXT    NOT NULL DEFAULT 'active',
        state      TEXT    NOT NULL DEFAULT '{}',
        created_at TEXT    NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT    NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_sessions_user ON game_sessions(user_id, status);",
    "CREATE INDEX IF NOT EXISTS idx_sessions_chat ON game_sessions(chat_id, game, status);",
    # ------------------------------------------------------------------ notes
    """
    CREATE TABLE IF NOT EXISTS notes (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id    INTEGER NOT NULL,
        body       TEXT    NOT NULL,
        created_by INTEGER,
        created_at TEXT    NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT    NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_notes_chat ON notes(chat_id);",
    # --------------------------------------------------------------- settings
    """
    CREATE TABLE IF NOT EXISTS settings (
        key        TEXT PRIMARY KEY,
        value      TEXT,
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    # ------------------------------------------------------------------- logs
    """
    CREATE TABLE IF NOT EXISTS logs (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        level      TEXT    NOT NULL DEFAULT 'info',
        action     TEXT,
        chat_id    INTEGER,
        user_id    INTEGER,
        details    TEXT,
        created_at TEXT    NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_logs_created ON logs(id DESC);",
    "CREATE INDEX IF NOT EXISTS idx_logs_level ON logs(level, id DESC);",
    # ------------------------------------------------------------- broadcasts
    """
    CREATE TABLE IF NOT EXISTS broadcasts (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        message     TEXT    NOT NULL,
        sent_by     INTEGER,
        total       INTEGER NOT NULL DEFAULT 0,
        success     INTEGER NOT NULL DEFAULT 0,
        failed      INTEGER NOT NULL DEFAULT 0,
        status      TEXT    NOT NULL DEFAULT 'pending',
        created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
        finished_at TEXT
    )
    """,
    # -------------------------------------------------------------------- afk
    """
    CREATE TABLE IF NOT EXISTS afk (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        reason  TEXT,
        since   TEXT    NOT NULL DEFAULT (datetime('now')),
        UNIQUE(chat_id, user_id)
    )
    """,
    # ------------------------------------------------------------- ai_sessions
    """
    CREATE TABLE IF NOT EXISTS ai_sessions (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER NOT NULL,
        chat_id    INTEGER NOT NULL,
        status     TEXT    NOT NULL DEFAULT 'active',
        model      TEXT,
        created_at TEXT    NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT    NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_ai_sessions_user ON ai_sessions(user_id, status);",
    # -------------------------------------------------------------- ai_context
    """
    CREATE TABLE IF NOT EXISTS ai_context (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER NOT NULL,
        role       TEXT    NOT NULL,
        content    TEXT    NOT NULL,
        created_at TEXT    NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_ai_context_user ON ai_context(user_id, id);",
)

DEFAULT_SETTINGS: dict[str, str] = {
    "maintenance": "off",
    "welcome_text": "",
    "goodbye_text": "",
    "group_rules": "",
    "warn_threshold": "3",
    "mute_duration_minutes": "1440",
    "flood_limit": "5",
    "flood_window": "10",
    "spam_limit": "3",
    "bot_language": "en",
    "broadcast_confirm": "off",
}
