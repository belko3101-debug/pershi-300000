"""Small shared helpers."""
from __future__ import annotations

from datetime import UTC, datetime


def utcnow() -> datetime:
    """Naive UTC 'now' (the DB stores naive UTC everywhere)."""
    return datetime.now(UTC).replace(tzinfo=None)


def to_local(dt: datetime | None, tz) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=UTC).astimezone(tz)


def from_local(dt: datetime, tz) -> datetime:
    """Local (aware or naive-in-tz) datetime -> naive UTC."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=tz)
    return dt.astimezone(UTC).replace(tzinfo=None)
