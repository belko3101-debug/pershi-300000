"""One scraping cycle for one source: fetch -> dedupe -> store -> queue notifications.

Also keeps parser health in parser_status and alerts the admin when a parser breaks.
"""
from __future__ import annotations

import logging
from datetime import timedelta
from html import escape

from aiogram import Bot
from sqlalchemy import func, select

from app.bot.i18n import t
from app.bot.ui import fmt_dt
from app.config import settings
from app.db.models import Delivery, Filter, HiddenRule, Listing, ParserStatus, User
from app.db.session import Session
from app.parsers import BaseParser, BlockedError, LayoutError, ListingData, ParserError
from app.parsers.http import PoliteClient
from app.services.market import price_per_m2
from app.services.matching import matches_filter, matches_hidden
from app.services.subscription import delivery_delay, is_premium
from app.utils import utcnow

log = logging.getLogger(__name__)


def _to_model(d: ListingData) -> Listing:
    return Listing(
        source=d.source, external_id=d.external_id, url=d.url, title=d.title or "",
        price_huf=d.price_huf, district=d.district, rooms=d.rooms, half_rooms=d.half_rooms,
        area=d.area, photo_url=d.photo_url, furnished=d.furnished, pets=d.pets,
        published_at=d.published_at, first_seen_at=utcnow(), fingerprint=d.fingerprint(),
        address=d.address, description=d.description, photo_count=d.photo_count,
        price_per_m2=price_per_m2(d.price_huf, d.area),
    )


def backoff_minutes(failures: int) -> int:
    """After repeated failures check less often: 0,0,10,20,40,60 (max) minutes."""
    if failures < 2:
        return 0
    return min(60, 5 * 2 ** (failures - 1))


async def run_source(parser: BaseParser, bot: Bot | None) -> int:
    """Returns the number of new listings stored."""
    started = utcnow()
    async with Session() as s:
        st = await s.get(ParserStatus, parser.name)
        if st and st.last_run_at and st.consecutive_failures:
            wait = backoff_minutes(st.consecutive_failures)
            if wait and started - st.last_run_at < timedelta(minutes=wait):
                return 0
    try:
        async with PoliteClient() as client:
            async with Session() as s:
                seeded = await s.scalar(
                    select(func.count()).select_from(Listing).where(Listing.source == parser.name)
                )
            seed = not seeded
            items = await parser.fetch_listings(
                client,
                max_pages=(max(settings.seed_pages, getattr(parser, "seed_pages", 0)) if seed
                           else settings.max_pages_per_run),
                seed=seed,
            )
            new_items = await _filter_new(parser.name, items)
            if settings.enrich_details:
                todo = [i for i in new_items if parser.needs_details(i)]
                for it in todo[: settings.max_details_per_run]:
                    try:
                        await parser.enrich(client, it)
                    except BlockedError:
                        log.info("%s: detail pages blocked, skipping enrichment", parser.name)
                        break
                    except ParserError as e:
                        log.info("%s: detail fetch failed for %s: %s", parser.name, it.url, e)
        stored = await _store_and_queue(parser.name, new_items)
        try:  # price drops of known listings (saved ones get a message); never breaks scraping
            from app.services.watch import check_price_changes
            new_ids = {i.external_id for i in new_items}
            await check_price_changes(parser.name, [i for i in items if i.external_id not in new_ids], bot)
        except Exception:
            log.exception("%s: price change check failed", parser.name)
    except (BlockedError, LayoutError, ParserError) as e:
        await _record_failure(parser, e, bot)
        return 0
    except Exception as e:  # unexpected bug: still report it
        log.exception("%s: unexpected error", parser.name)
        await _record_failure(parser, e, bot)
        return 0
    await _record_success(parser, len(items), stored, bot)
    log.info("%s: %d listings, %d new (%.1fs)", parser.name, len(items), stored,
             (utcnow() - started).total_seconds())
    return stored


async def _filter_new(source: str, items: list[ListingData]) -> list[ListingData]:
    if not items:
        return []
    ids = [i.external_id for i in items]
    async with Session() as s:
        existing = set(
            (await s.scalars(
                select(Listing.external_id).where(Listing.source == source, Listing.external_id.in_(ids))
            )).all()
        )
    return [i for i in items if i.external_id not in existing]


async def _store_and_queue(source: str, new_items: list[ListingData]) -> int:
    if not new_items:
        return 0
    now = utcnow()
    async with Session() as s:
        # First run for this source: remember everything, notify nobody (avoid a flood).
        seeded = await s.scalar(select(func.count()).select_from(Listing).where(Listing.source == source))
        first_run = not seeded

        # Sites list the newest first: store them last so they get the latest
        # first_seen_at and come first in "show matching" (newest first).
        listings = [_to_model(d) for d in reversed(new_items)]
        s.add_all(listings)
        await s.flush()
        if first_run:
            await s.commit()
            log.info("%s: first run, stored %d listings without notifications", source, len(listings))
            return len(listings)

        # Reposts of a flat already seen recently (other site / agency) are not re-sent
        fps = [l.fingerprint for l in listings if l.fingerprint]
        recent_fps: set[str] = set()
        if fps:
            recent_fps = set((await s.scalars(
                select(Listing.fingerprint).where(
                    Listing.fingerprint.in_(fps),
                    Listing.first_seen_at < now - timedelta(seconds=1),
                    Listing.first_seen_at > now - timedelta(days=14),
                )
            )).all())
        fresh = [l for l in listings if not (l.fingerprint and l.fingerprint in recent_fps)]

        users = (await s.scalars(
            select(User).where(User.is_blocked.is_(False), User.paused.is_(False), User.lang.is_not(None))
        )).all()
        if users and fresh:
            uids = [u.id for u in users]
            filters = (await s.scalars(
                select(Filter).where(Filter.user_id.in_(uids), Filter.active.is_(True)).order_by(Filter.id)
            )).all()
            rules = (await s.scalars(select(HiddenRule).where(HiddenRule.user_id.in_(uids)))).all()
            by_user: dict[int, list[Filter]] = {}
            for f in filters:
                by_user.setdefault(f.user_id, []).append(f)
            rules_by_user: dict[int, list[HiddenRule]] = {}
            for r in rules:
                rules_by_user.setdefault(r.user_id, []).append(r)

            for u in users:
                ufilters = by_user.get(u.id, [])
                if not ufilters:
                    continue
                if not is_premium(u):
                    ufilters = ufilters[: settings.free_max_filters]
                due = now + delivery_delay(u)
                for l in fresh:
                    f = next((f for f in ufilters if matches_filter(l, f)), None)
                    if f is None:
                        continue
                    if any(matches_hidden(l, r) for r in rules_by_user.get(u.id, [])):
                        continue
                    s.add(Delivery(user_id=u.id, listing_id=l.id, filter_id=f.id, due_at=due))
        await s.commit()
        return len(listings)


async def _get_status(s, source: str) -> ParserStatus:
    st = await s.get(ParserStatus, source)
    if st is None:
        st = ParserStatus(source=source, consecutive_failures=0, alerted=False, last_count=0, last_new=0)
        s.add(st)
    return st


async def _record_success(parser: BaseParser, count: int, new: int, bot: Bot | None) -> None:
    async with Session() as s:
        st = await _get_status(s, parser.name)
        was_alerted = st.alerted
        st.last_run_at = st.last_success_at = utcnow()
        st.last_count, st.last_new = count, new
        st.last_error = None
        st.consecutive_failures = 0
        st.alerted = False
        await s.commit()
    if was_alerted:
        lang = await _admin_lang()
        await notify_admin(bot, t(lang, "admin_parser_ok", src=parser.display_name, n=count))


async def _record_failure(parser: BaseParser, err: Exception, bot: Bot | None) -> None:
    kind = (
        "blocked by anti-bot protection" if isinstance(err, BlockedError)
        else "layout changed? no listings parsed" if isinstance(err, LayoutError)
        else "error"
    )
    log.warning("%s: %s: %s", parser.name, kind, err)
    async with Session() as s:
        st = await _get_status(s, parser.name)
        st.last_run_at = utcnow()
        st.last_error = f"{kind}: {err}"[:1000]
        st.consecutive_failures = (st.consecutive_failures or 0) + 1
        should_alert = st.consecutive_failures >= settings.alert_after_failures and not st.alerted
        if should_alert:
            st.alerted = True
        last_ok = st.last_success_at
        await s.commit()
    if should_alert:
        lang = await _admin_lang()
        key = (
            "admin_parser_blocked" if isinstance(err, BlockedError)
            else "admin_parser_layout" if isinstance(err, LayoutError)
            else "admin_parser_error"
        )
        others = ", ".join(n for n in settings.enabled_sources if n != parser.name) or "-"
        when = fmt_dt(last_ok, lang) if last_ok else t(lang, "admin_never")
        text = t(lang, key, src=parser.display_name, last=when, name=parser.name, others=others)
        if key == "admin_parser_error":
            text += f"\n<code>{escape(str(err)[:300])}</code>"
        await notify_admin(bot, text)


async def _admin_lang() -> str:
    async with Session() as s:
        admin = await s.get(User, settings.admin_id) if settings.admin_id else None
    return (admin.lang if admin and admin.lang else "en")


async def notify_admin(bot: Bot | None, text: str) -> None:
    if not bot or not settings.admin_id:
        return
    try:
        await bot.send_message(settings.admin_id, text)
    except Exception as e:
        log.warning("cannot notify admin: %r", e)
