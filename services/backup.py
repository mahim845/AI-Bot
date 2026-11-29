"""
Database backup helpers for BMT ULTIMATE AI.

Uses SQLite's ``VACUUM INTO`` so the copy is always consistent even while the
bot is writing, with a plain file copy as a fallback for old SQLite builds.
"""

from __future__ import annotations

import asyncio
import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from config import Config
from database.db import Database

log = logging.getLogger("bmt.backup")


def backup_dir(cfg: Config) -> Path:
    path = Path(cfg.backup_dir).expanduser()
    path.mkdir(parents=True, exist_ok=True)
    return path


def list_backups(cfg: Config) -> list[Path]:
    """Newest first."""
    directory = backup_dir(cfg)
    files = [p for p in directory.glob("bmt_backup_*.db") if p.is_file()]
    return sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)


def prune_backups(cfg: Config) -> int:
    """Keep only the newest ``cfg.max_backups`` files; returns how many were removed."""
    files = list_backups(cfg)
    removed = 0
    for old in files[max(1, cfg.max_backups):]:
        try:
            old.unlink()
            removed += 1
        except OSError:
            continue
    return removed


async def create_backup(db: Database, cfg: Config, tag: str = "") -> Path:
    """Create a consistent copy of the database and return the file path."""
    directory = backup_dir(cfg)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    suffix = f"_{tag}" if tag else ""
    target = directory / f"bmt_backup_{stamp}{suffix}.db"
    await db.execute("VACUUM INTO ?", (str(target),))
    prune_backups(cfg)
    log.info("Backup written to %s", target)
    return target


async def create_backup_safe(db: Database, cfg: Config, tag: str = "") -> Optional[Path]:
    """Backup with a filesystem-copy fallback; returns ``None`` on total failure."""
    try:
        return await create_backup(db, cfg, tag)
    except Exception as exc:
        log.warning("VACUUM INTO backup failed (%s), falling back to file copy", exc)
    try:
        directory = backup_dir(cfg)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        target = directory / f"bmt_backup_{stamp}.db"
        source = Path(cfg.database_path)
        await asyncio.get_running_loop().run_in_executor(None, shutil.copy2, source, target)
        prune_backups(cfg)
        return target
    except Exception as exc:
        log.error("Fallback backup failed: %s", exc)
        return None
