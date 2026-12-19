"""Saved listings: tell the user when a price drops and when a flat is no longer on the site."""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError
from sqlalchemy import select

from app.bot.i18n import t
from app.bot.ui import district_label, listing_kb, money, per_month
from app.db.models import Favorite, Listing, User
from app.db.session import Session
from app.parsers.base import ListingData, ParserError
from app.parsers.http import PoliteClient
from app.parsers.common import ROMAN_BY_NUM
from app.services.market import price_per_m2
from app.utils import utcnow

log = logging.getLogger(__name__)
CHECK_AFTER = timedelta(days=2)  # first "still available?" check this long after saving
RECHECK = timedelta(hours=24)
CHECKS_PER_RUN = 10


def _where(l: Listing, lang: str = "en") -> str:
    return district_label(l.district, lang) if l.district in ROMAN_BY_NUM else (l.address or "alberlet.hu")


async def _tell(bot: Bot | None, user_id: int, text: str, kb=None) -> bool:
    if bot is None:
        return False
    try:
        await bot.send_message(user_id, text, reply_markup=kb, disable_web_page_preview=True)
        return True
    except TelegramForbiddenError:
        return False
    except Exception as e:
        log.info("watch message to %s failed: %r", user_id, e)
        return False
    finally:
        await asyncio.sleep(0.05)


async def check_price_changes(source: str, items: list[ListingData], bot: Bot | None) -> int:
    """Listings seen again on the search pages: store a new price; on a drop, tell whoever saved it."""
    priced = {i.external_id: i.price_huf for i in items if i.price_huf}
    if not priced:
        return 0
    told = 0
    async with Session() as s:
        listings = (await s.scalars(select(Listing).where(
            Listing.source == source, Listing.external_id.in_(list(priced)),
        ))).all()
        for l in listings:
            new = priced[l.external_id]
            old = l.price_huf
            if not old or new == old:
                continue
            l.price_huf, l.price_per_m2 = new, price_per_m2(new, l.area)
            if new >= old:
                continue
            rows = (await s.execute(
                select(Favorite, User).join(User, User.id == Favorite.user_id)
                .where(Favorite.listing_id == l.id, Favorite.gone.is_not(True), User.is_blocked.is_(False))
            )).all()
            for _, u in rows:
                lang = u.lang or "en"
                text = t(lang, "wt_drop", diff=f"{money(old - new, lang)} HUF", where=_where(l, lang),
                         old=money(old, lang), new=per_month(new, lang))
                told += await _tell(bot, u.id, text, listing_kb(l, lang, is_fav=True))
        await s.commit()
    return told


def looks_gone(status: int, final_url: str, external_id: str) -> bool:
    """Removed listings answer 404/410 or redirect to a page that is not the listing any more."""
    return status in (404, 410) or (status < 400 and external_id not in final_url)


async def check_saved_available(bot: Bot | None) -> int:
    """A few saved listings per run: is the page still there? If not, tell everyone who saved it."""
    now = utcnow()
    async with Session() as s:
        favs = (await s.scalars(
            select(Favorite).where(
                Favorite.gone.is_not(True), Favorite.created_at <= now - CHECK_AFTER,
                (Favorite.checked_at.is_(None)) | (Favorite.checked_at <= now - RECHECK),
            ).order_by(Favorite.checked_at.is_not(None), Favorite.checked_at).limit(CHECKS_PER_RUN * 3)
        )).all()
        todo: dict[int, list[Favorite]] = {}
        for f in favs:
            if len(todo) >= CHECKS_PER_RUN and f.listing_id not in todo:
                continue
            todo.setdefault(f.listing_id, []).append(f)
        if not todo:
            return 0
        gone_count = 0
        async with PoliteClient() as client:
            for lid, group in todo.items():
                l = await s.get(Listing, lid)
                for f in group:
                    f.checked_at = now
                if l is None:
                    continue
                try:
                    status, final = await client.page_status(l.url)
                except ParserError as e:  # site trouble: try again next time
                    log.info("availability check failed for %s: %s", l.url, e)
                    continue
                if not looks_gone(status, final, l.external_id):
                    continue
                gone_count += 1
                all_favs = (await s.execute(
                    select(Favorite, User.lang).join(User, User.id == Favorite.user_id)
                    .where(Favorite.listing_id == lid)
                )).all()
                for f, ulang in all_favs:
                    f.gone = True
                    lang = ulang or "en"
                    price = f"· {per_month(l.price_huf, lang)}" if l.price_huf else ""
                    await _tell(bot, f.user_id, t(lang, "wt_gone", where=_where(l, lang), price=price))
        await s.commit()
    return gone_count
