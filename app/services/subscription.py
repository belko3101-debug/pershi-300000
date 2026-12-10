"""Plan logic: trial, premium, free limits."""
from __future__ import annotations

from datetime import datetime, timedelta

from app.config import settings
from app.db.models import User
from app.utils import utcnow

PLANS = {
    "week": {"days": 7, "stars": lambda: settings.price_week_stars},
    "month": {"days": 30, "stars": lambda: settings.price_month_stars},
}
MONTH_SECONDS = 2592000  # the only period Telegram allows for Stars subscriptions


def in_trial(user: User, now: datetime | None = None) -> bool:
    now = now or utcnow()
    return bool(user.trial_until and user.trial_until > now)


def has_paid_premium(user: User, now: datetime | None = None) -> bool:
    now = now or utcnow()
    return bool(user.premium_until and user.premium_until > now)


def is_premium(user: User, now: datetime | None = None) -> bool:
    """Full features: payments are off (everything is free), active trial or paid premium."""
    if not settings.payments_enabled:
        return True
    return in_trial(user, now) or has_paid_premium(user, now)


def max_filters(user: User) -> int:
    return settings.premium_max_filters if is_premium(user) else settings.free_max_filters


def delivery_delay(user: User) -> timedelta:
    return timedelta(0) if is_premium(user) else timedelta(minutes=settings.free_delay_min)


def extend_premium(user: User, days: int, until: datetime | None = None) -> datetime:
    now = utcnow()
    if until is not None:
        new_until = max(until, user.premium_until or now)
    else:
        base = max(now, user.premium_until or now)
        new_until = base + timedelta(days=days)
    user.premium_until = new_until
    user.expiry_notified = False
    user.expiry_reminded = False
    return new_until
