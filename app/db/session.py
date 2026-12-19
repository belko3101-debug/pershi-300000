"""Async engine / session factory. SQLite by default, PostgreSQL via DATABASE_URL."""
from __future__ import annotations

import os

from sqlalchemy import event, inspect, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.db.models import Base

_is_sqlite = settings.database_url.startswith("sqlite")
if _is_sqlite:
    path = settings.database_url.split("///", 1)[-1]
    if path and path != ":memory:":
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)

engine = create_async_engine(
    settings.database_url,
    pool_pre_ping=not _is_sqlite,
    connect_args={"timeout": 30} if _is_sqlite else {},
)

if _is_sqlite:

    @event.listens_for(engine.sync_engine, "connect")
    def _sqlite_pragmas(dbapi_conn, _):  # pragma: no cover - trivial
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()


Session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


# Columns added after the first release: (table, column, SQL type). create_all does not add
# columns to existing tables, so they are added here on start.
_ADDED_COLUMNS = [
    ("users", "next_nudge_at", "TIMESTAMP"),
    ("listings", "address", "TEXT"),
    ("listings", "description", "TEXT"),
    ("listings", "photo_count", "INTEGER"),
    ("listings", "price_per_m2", "FLOAT"),
    ("users", "referred_by", "BIGINT"),
    ("users", "digest_off", "BOOLEAN"),
    ("favorites", "checked_at", "TIMESTAMP"),
    ("favorites", "gone", "BOOLEAN"),
]


def _add_missing_columns(conn) -> None:
    insp = inspect(conn)
    for table, column, sql_type in _ADDED_COLUMNS:
        if column not in {c["name"] for c in insp.get_columns(table)}:
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {sql_type}"))


async def init_db() -> None:
    # For MVP we create tables on start. For schema changes later add Alembic.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_add_missing_columns)
        # Russian was removed from the bot: Russian-speaking users get Ukrainian
        await conn.execute(text("UPDATE users SET lang = 'uk' WHERE lang = 'ru'"))
        # price per m² for listings stored before that column existed
        await conn.execute(text(
            "UPDATE listings SET price_per_m2 = price_huf * 1.0 / area "
            "WHERE price_per_m2 IS NULL AND price_huf > 0 AND area > 0"
        ))
