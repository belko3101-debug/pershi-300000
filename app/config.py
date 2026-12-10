"""Settings loaded from environment variables (and optional .env file)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()


def _int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    return int(raw) if raw else default


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


def _list(name: str, default: list[str]) -> list[str]:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    return [part.strip() for part in raw.split(",") if part.strip()]


def _database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip() or "sqlite+aiosqlite:///data/budaflats.db"
    # Railway / Heroku style URLs -> async driver
    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://"):]
    return url


@dataclass(frozen=True)
class Settings:
    bot_token: str = field(default_factory=lambda: os.getenv("BOT_TOKEN", "").strip())
    admin_id: int = field(default_factory=lambda: _int("ADMIN_ID", 0))
    database_url: str = field(default_factory=_database_url)

    # Scraping
    scrape_interval_min: int = field(default_factory=lambda: _int("SCRAPE_INTERVAL_MIN", 5))
    request_delay_min: float = 2.0
    request_delay_max: float = 6.0
    enrich_details: bool = field(default_factory=lambda: _bool("ENRICH_DETAILS", True))
    max_details_per_run: int = field(default_factory=lambda: _int("MAX_DETAILS_PER_RUN", 8))
    enabled_sources: list[str] = field(
        default_factory=lambda: _list("ENABLED_SOURCES", ["ingatlan", "jofogas"])
    )
    ingatlan_urls: list[str] = field(
        default_factory=lambda: _list(
            "INGATLAN_URLS", ["https://ingatlan.com/lista/kiado+lakas+budapest"]
        )
    )
    jofogas_urls: list[str] = field(
        default_factory=lambda: _list(
            "JOFOGAS_URLS", ["https://ingatlan.jofogas.hu/budapest/lakas?st=u"]
        )
    )
    # Consecutive failed runs before the admin is alerted
    alert_after_failures: int = field(default_factory=lambda: _int("ALERT_AFTER_FAILURES", 2))

    # Currency
    eur_huf_fallback: float = field(
        default_factory=lambda: float(os.getenv("EUR_HUF_RATE", "395") or 395)
    )

    # Monetization
    trial_days: int = field(default_factory=lambda: _int("TRIAL_DAYS", 3))
    free_delay_min: int = field(default_factory=lambda: _int("FREE_DELAY_MIN", 120))
    free_max_filters: int = 1
    premium_max_filters: int = field(default_factory=lambda: _int("PREMIUM_MAX_FILTERS", 10))
    price_week_stars: int = field(default_factory=lambda: _int("PRICE_WEEK_STARS", 75))
    price_month_stars: int = field(default_factory=lambda: _int("PRICE_MONTH_STARS", 250))

    # Night mode (Budapest local time)
    night_start_hour: int = 23
    night_end_hour: int = 8

    tz: ZoneInfo = ZoneInfo("Europe/Budapest")


settings = Settings()
