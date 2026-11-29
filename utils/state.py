"""
In-memory, per-process runtime state.

Used for short-lived protections (flood windows, spam fingerprints, pending
CAPTCHA challenges) that must react instantly and do not need to survive a
restart. Durable state lives in SQLite.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Tuple

FLOOD_WINDOW: Dict[Tuple[int, int], List[float]] = {}
SPAM_FINGERPRINTS: Dict[Tuple[int, int], Dict[str, List[float]]] = {}
CAPTCHA_PENDING: Dict[Tuple[int, int], Dict[str, Any]] = {}
AI_BUSY: set = set()


def _now() -> float:
    return time.monotonic()


def flood_hits(chat_id: int, user_id: int, window: int) -> int:
    """Record a message and return how many landed inside the window."""
    key = (int(chat_id), int(user_id))
    stamp = _now()
    events = FLOOD_WINDOW.setdefault(key, [])
    events.append(stamp)
    cutoff = stamp - max(1, int(window))
    while events and events[0] < cutoff:
        events.pop(0)
    return len(events)


def clear_flood(chat_id: int, user_id: int) -> None:
    FLOOD_WINDOW.pop((int(chat_id), int(user_id)), None)


def spam_hits(chat_id: int, user_id: int, text: str, window: int = 60) -> int:
    """Count how often the same text was posted inside the window."""
    key = (int(chat_id), int(user_id))
    stamp = _now()
    bucket = SPAM_FINGERPRINTS.setdefault(key, {})
    hits = bucket.setdefault(text, [])
    hits.append(stamp)
    cutoff = stamp - max(1, int(window))
    for existing in list(bucket):
        bucket[existing] = [h for h in bucket[existing] if h >= cutoff]
        if not bucket[existing]:
            del bucket[existing]
    return len(hits)


def clear_spam(chat_id: int, user_id: int) -> None:
    SPAM_FINGERPRINTS.pop((int(chat_id), int(user_id)), None)


def set_captcha(chat_id: int, user_id: int, answer: int, question: str, expires_at: float, attempts: int = 0) -> None:
    CAPTCHA_PENDING[(int(chat_id), int(user_id))] = {
        "answer": int(answer),
        "question": question,
        "expires_at": expires_at,
        "attempts": int(attempts),
    }


def get_captcha(chat_id: int, user_id: int) -> Dict[str, Any] | None:
    entry = CAPTCHA_PENDING.get((int(chat_id), int(user_id)))
    if entry is None:
        return None
    if entry["expires_at"] < _now():
        CAPTCHA_PENDING.pop((int(chat_id), int(user_id)), None)
        return None
    return entry


def pop_captcha(chat_id: int, user_id: int) -> Dict[str, Any] | None:
    return CAPTCHA_PENDING.pop((int(chat_id), int(user_id)), None)


def clear_captcha(chat_id: int, user_id: int) -> None:
    CAPTCHA_PENDING.pop((int(chat_id), int(user_id)), None)


def purge_expired_captchas() -> int:
    """Drop expired CAPTCHA entries; returns how many were removed."""
    now = _now()
    expired = [key for key, value in CAPTCHA_PENDING.items() if value["expires_at"] < now]
    for key in expired:
        CAPTCHA_PENDING.pop(key, None)
    return len(expired)
