"""Database bootstrap helpers."""

from __future__ import annotations

import logging

from config import Config
from database.db import Database

log = logging.getLogger("bmt.db")


async def init_db(cfg: Config) -> Database:
    """Connect to SQLite, apply the schema and seed default settings."""
    cfg.ensure_dirs()
    db = Database(cfg.database_path, default_coins=cfg.start_coins)
    await db.connect()
    await db.apply_schema()
    await db.seed_settings()
    log.info("Database ready at %s", cfg.database_path)
    return db
