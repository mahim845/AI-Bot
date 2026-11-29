"""
Handler package for BMT ULTIMATE AI.

``register_all`` wires every handler module into the application.
"""

from __future__ import annotations

from telegram.ext import Application

from handlers import admin, ai, economy, games, group, moderation, owner, start

__all__ = ["register_all", "admin", "ai", "economy", "games", "group", "moderation", "owner", "start"]


def register_all(app: Application) -> None:
    """Register every handler module on the application."""
    start.register(app)
    moderation.register(app)
    group.register(app)
    admin.register(app)
    ai.register(app)
    economy.register(app)
    games.register(app)
    owner.register(app)
