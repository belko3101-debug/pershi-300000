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


def _norm_key(k: str) -> str:
    return "".join(ch for ch in k.upper() if ch.isalnum())


def _env_loose(name: str) -> str:
    """Exact name first, then a forgiving match (case, spaces, dashes, invisible chars)."""
    val = os.getenv(name)
    if val and val.strip():
        return val
    want = _norm_key(name)
    for key, value in os.environ.items():
        if _norm_key(key) == want and value.strip():
            return value
    return ""


def _clean_token(raw: str) -> str:
    v = raw.strip().strip('"').strip("'").strip()
    if v.upper().startswith("BOT_TOKEN="):  # pasted "BOT_TOKEN=..." into the value field
        v = v.split("=", 1)[1].strip()
    return v


def _admin_id() -> int:
    raw = _env_loose("ADMIN_ID").strip().strip('"').strip("'")
    digits = "".join(ch for ch in raw if ch.isdigit())
    return int(digits) if digits else 0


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
    bot_token: str = field(default_factory=lambda: _clean_token(_env_loose("BOT_TOKEN")))
    admin_id: int = field(default_factory=_admin_id)
    database_url: str = field(default_factory=_database_url)

    # Scraping
    scrape_interval_min: int = field(default_factory=lambda: _int("SCRAPE_INTERVAL_MIN", 5))
    request_delay_min: float = 2.0
    request_delay_max: float = 6.0
    enrich_details: bool = field(default_factory=lambda: _bool("ENRICH_DETAILS", True))
    max_details_per_run: int = field(default_factory=lambda: _int("MAX_DETAILS_PER_RUN", 8))
    enabled_sources: list[str] = field(
        default_factory=lambda: _list("ENABLED_SOURCES", ["alberlet"])
    )
    alberlet_urls: list[str] = field(
        default_factory=lambda: _list(
            "ALBERLET_URLS", ["https://www.alberlet.hu/kiado-alberlet?ingatlan-tipus=lakas&megye=budapest"]
        )
    )
    # Pages per regular run (paging stops earlier once regular ads are reached)
    max_pages_per_run: int = field(default_factory=lambda: _int("MAX_PAGES_PER_RUN", 4))
    # Pages fetched on the very first run of a source, to have listings to show right away
    seed_pages: int = field(default_factory=lambda: _int("SEED_PAGES", 8))
    # Consecutive failed runs before the admin is alerted
    alert_after_failures: int = field(default_factory=lambda: _int("ALERT_AFTER_FAILURES", 2))

    # Currency
    eur_huf_fallback: float = field(
        default_factory=lambda: float(os.getenv("EUR_HUF_RATE", "395") or 395)
    )

    # Monetization. Off by default: everyone gets full access for free and the
    # /subscription purchase flow is hidden. PAYMENTS_ENABLED=1 turns Telegram Stars back on.
    payments_enabled: bool = field(default_factory=lambda: _bool("PAYMENTS_ENABLED", False))
    trial_days: int = field(default_factory=lambda: _int("TRIAL_DAYS", 3))
    free_delay_min: int = field(default_factory=lambda: _int("FREE_DELAY_MIN", 120))
    free_max_filters: int = 1
    premium_max_filters: int = field(default_factory=lambda: _int("PREMIUM_MAX_FILTERS", 10))
    price_week_stars: int = field(default_factory=lambda: _int("PRICE_WEEK_STARS", 75))
    price_month_stars: int = field(default_factory=lambda: _int("PRICE_MONTH_STARS", 250))

    # "Come back" reminders: sent to a user after NUDGE_MIN_HOURS..NUDGE_MAX_HOURS without
    # any action of theirs, never at night (Budapest time) and never while alerts are paused
    nudge_enabled: bool = field(default_factory=lambda: _bool("NUDGE_ENABLED", True))
    nudge_min_hours: float = field(default_factory=lambda: float(os.getenv("NUDGE_MIN_HOURS", "3") or 3))
    nudge_max_hours: float = field(default_factory=lambda: float(os.getenv("NUDGE_MAX_HOURS", "4") or 4))

    # Night mode (Budapest local time)
    night_start_hour: int = 23
    night_end_hour: int = 8

    tz: ZoneInfo = ZoneInfo("Europe/Budapest")


settings = Settings()
