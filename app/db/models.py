"""Database schema. Works on SQLite (default) and PostgreSQL (asyncpg).

All datetimes are stored as naive UTC.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.utils import utcnow


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)  # Telegram user id
    username: Mapped[str | None] = mapped_column(String(64))
    lang: Mapped[str | None] = mapped_column(String(2))  # 'uk' | 'en' | 'hu'; None until chosen
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    trial_until: Mapped[datetime | None] = mapped_column(DateTime)
    premium_until: Mapped[datetime | None] = mapped_column(DateTime)
    # Telegram Stars subscription (monthly auto-renew)
    star_sub_charge_id: Mapped[str | None] = mapped_column(String(128))
    star_sub_active: Mapped[bool] = mapped_column(Boolean, default=False)
    expiry_notified: Mapped[bool] = mapped_column(Boolean, default=False)
    expiry_reminded: Mapped[bool] = mapped_column(Boolean, default=False)
    night_mode: Mapped[bool] = mapped_column(Boolean, default=False)
    paused: Mapped[bool] = mapped_column(Boolean, default=False)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False)  # user blocked the bot
    # When to send the next "come back" reminder; pushed forward on every action of the user
    next_nudge_at: Mapped[datetime | None] = mapped_column(DateTime)
    referred_by: Mapped[int | None] = mapped_column(BigInteger)  # who invited this user
    digest_off: Mapped[bool | None] = mapped_column(Boolean, default=False)  # weekly digest turned off


class Filter(Base):
    __tablename__ = "filters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(64))
    districts: Mapped[list] = mapped_column(JSON, default=list)  # [1..23]; empty = any
    currency: Mapped[str] = mapped_column(String(3), default="EUR")  # EUR | HUF
    price_min: Mapped[int | None] = mapped_column(Integer)
    price_max: Mapped[int | None] = mapped_column(Integer)
    rooms: Mapped[list] = mapped_column(JSON, default=list)  # [1,2,3,4]; 4 = 4+; empty = any
    area_min: Mapped[int | None] = mapped_column(Integer)
    area_max: Mapped[int | None] = mapped_column(Integer)
    furnished: Mapped[bool | None] = mapped_column(Boolean)  # None = any
    pets: Mapped[bool | None] = mapped_column(Boolean)  # True = pets allowed only
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Listing(Base):
    __tablename__ = "listings"
    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_listing_source_ext"),
        Index("ix_listing_first_seen", "first_seen_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(32))
    external_id: Mapped[str] = mapped_column(String(64))
    url: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text, default="")
    price_huf: Mapped[int | None] = mapped_column(Integer)
    district: Mapped[int | None] = mapped_column(Integer)
    rooms: Mapped[int | None] = mapped_column(Integer)
    half_rooms: Mapped[int] = mapped_column(Integer, default=0)
    area: Mapped[float | None] = mapped_column(Float)
    photo_url: Mapped[str | None] = mapped_column(Text)
    furnished: Mapped[bool | None] = mapped_column(Boolean)
    pets: Mapped[bool | None] = mapped_column(Boolean)
    published_at: Mapped[datetime | None] = mapped_column(DateTime)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    # Same flat reposted on several sites / by several agencies
    fingerprint: Mapped[str | None] = mapped_column(String(64), index=True)
    # Added for the price score and the scam check (NULL on listings stored before)
    address: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    photo_count: Mapped[int | None] = mapped_column(Integer)
    price_per_m2: Mapped[float | None] = mapped_column(Float)


class Delivery(Base):
    """Notification queue: one row per (user, listing)."""

    __tablename__ = "deliveries"
    __table_args__ = (
        UniqueConstraint("user_id", "listing_id", name="uq_delivery_user_listing"),
        Index("ix_delivery_status_due", "status", "due_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id", ondelete="CASCADE"))
    filter_id: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(10), default="pending")  # pending|sent|skipped
    due_at: Mapped[datetime] = mapped_column(DateTime)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime)


class Favorite(Base):
    __tablename__ = "favorites"
    __table_args__ = (UniqueConstraint("user_id", "listing_id", name="uq_fav"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    # "Still available?" check of saved listings
    checked_at: Mapped[datetime | None] = mapped_column(DateTime)
    gone: Mapped[bool | None] = mapped_column(Boolean, default=False)


class HiddenRule(Base):
    """'Hide similar': district + rooms + area/price ranges around a listing."""

    __tablename__ = "hidden_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    district: Mapped[int | None] = mapped_column(Integer)
    rooms: Mapped[int | None] = mapped_column(Integer)
    area: Mapped[float | None] = mapped_column(Float)
    price_huf: Mapped[int | None] = mapped_column(Integer)
    fingerprint: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    plan: Mapped[str] = mapped_column(String(16))  # week | month
    stars: Mapped[int] = mapped_column(Integer)
    charge_id: Mapped[str] = mapped_column(String(128), unique=True)
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False)
    refunded: Mapped[bool] = mapped_column(Boolean, default=False)
    premium_until: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ParserStatus(Base):
    __tablename__ = "parser_status"

    source: Mapped[str] = mapped_column(String(32), primary_key=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_count: Mapped[int] = mapped_column(Integer, default=0)
    last_new: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(Text)
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0)
    alerted: Mapped[bool] = mapped_column(Boolean, default=False)


class GameStats(Base):
    """Points and records in the mini games."""

    __tablename__ = "game_stats"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    points: Mapped[int] = mapped_column(Integer, default=0)
    games: Mapped[int] = mapped_column(Integer, default=0)
    correct: Mapped[int] = mapped_column(Integer, default=0)
    day: Mapped[str | None] = mapped_column(String(10))  # Budapest date of day_points
    day_points: Mapped[int] = mapped_column(Integer, default=0)
    hl_streak: Mapped[int] = mapped_column(Integer, default=0)  # "Higher or lower" streak now
    hl_best: Mapped[int] = mapped_column(Integer, default=0)
    scam_solved: Mapped[int] = mapped_column(Integer, default=0)


class GameAnswer(Base):
    """One answer per question message, so a round can't be scored twice."""

    __tablename__ = "game_answers"
    __table_args__ = (UniqueConstraint("user_id", "message_id", name="uq_game_answer"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    message_id: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Achievement(Base):
    __tablename__ = "achievements"
    __table_args__ = (UniqueConstraint("user_id", "code", name="uq_achievement"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    code: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class WeeklyPick(Base):
    """"Flat of the week" candidates for one week (ISO week, e.g. 2026-W51)."""

    __tablename__ = "weekly_picks"

    week: Mapped[str] = mapped_column(String(10), primary_key=True)
    listing_ids: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class WeeklyVote(Base):
    __tablename__ = "weekly_votes"
    __table_args__ = (UniqueConstraint("week", "user_id", name="uq_weekly_vote"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    week: Mapped[str] = mapped_column(String(10), index=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    listing_id: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
