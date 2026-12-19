"""Message texts and inline keyboards built from DB objects."""
from __future__ import annotations

import logging
from html import escape

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.bot.i18n import LANG_NAMES, LANGS, t
from app.config import settings
from app.db.models import Filter, Listing
from app.parsers.common import ROMAN_BY_NUM
from app.services.currency import huf_to_eur
from app.utils import to_local

log = logging.getLogger(__name__)
SOURCE_NAMES = {"alberlet": "alberlet.hu"}

PRICE_PRESETS = {
    "EUR": [300, 400, 500, 600, 700, 800, 1000, 1200, 1500, 2000, 2500],
    "HUF": [100_000, 150_000, 200_000, 250_000, 300_000, 350_000, 400_000, 500_000,
            600_000, 800_000, 1_000_000],
}
AREA_PRESETS = [20, 30, 40, 50, 60, 70, 80, 100, 120, 150]


def fmt_int(n: int | float | None) -> str:
    return "?" if n is None else f"{int(round(n)):,}".replace(",", " ")


def fmt_dt(dt, lang: str) -> str:
    local = to_local(dt, settings.tz)
    if local is None:
        return "—"
    return local.strftime("%d.%m.%Y %H:%M")


def lang_kb(onboarding: bool) -> InlineKeyboardMarkup:
    suffix = ":onb" if onboarding else ""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=LANG_NAMES[code], callback_data=f"lang:{code}{suffix}")] for code in LANGS
    ])


# ------------------------------------------------------------------ filters

def _range(lo, hi, unit: str, lang: str) -> str:
    if lo is None and hi is None:
        return t(lang, "any")
    parts = []
    if lo is not None:
        parts.append(f"{t(lang, 'from')} {fmt_int(lo)}")
    if hi is not None:
        parts.append(f"{t(lang, 'to')} {fmt_int(hi)}")
    return " ".join(parts) + f" {unit}"


def filter_summary(f: Filter, lang: str) -> str:
    districts = (
        ", ".join(ROMAN_BY_NUM[d] for d in sorted(f.districts)) if f.districts else t(lang, "any")
    )
    rooms = ", ".join("4+" if r == 4 else str(r) for r in sorted(f.rooms)) if f.rooms else t(lang, "any")
    furn = {None: t(lang, "any"), True: t(lang, "yes"), False: t(lang, "no")}[f.furnished]
    pets = t(lang, "required") if f.pets else t(lang, "any")
    return "\n".join([
        t(lang, "sum_districts", v=districts),
        t(lang, "sum_price", v=_range(f.price_min, f.price_max, f.currency, lang)),
        t(lang, "sum_rooms", v=rooms),
        t(lang, "sum_area", v=_range(f.area_min, f.area_max, "m²", lang)),
        t(lang, "sum_furnished", v=furn),
        t(lang, "sum_pets", v=pets),
    ])


def filter_text(f: Filter, lang: str) -> str:
    state = "" if f.active else t(lang, "state_paused")
    return t(lang, "filter_edit_title", name=escape(f.name), state=state, summary=filter_summary(f, lang))


def filters_list_kb(filters: list[Filter], lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for f in filters:
        kb.row(InlineKeyboardButton(text=("✅ " if f.active else "⏸ ") + f.name, callback_data=f"f:open:{f.id}"))
    kb.row(InlineKeyboardButton(text=t(lang, "btn_create_filter"), callback_data="f:new"))
    return kb.as_markup()


def filter_edit_kb(f: Filter, lang: str) -> InlineKeyboardMarkup:
    furn = {None: t(lang, "any"), True: t(lang, "yes"), False: t(lang, "no")}[f.furnished]
    pets = t(lang, "required") if f.pets else t(lang, "any")
    i = f.id
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text=t(lang, "btn_districts"), callback_data=f"f:d:{i}"),
        InlineKeyboardButton(text=t(lang, "btn_price"), callback_data=f"f:p:{i}"),
    )
    kb.row(
        InlineKeyboardButton(text=t(lang, "btn_rooms"), callback_data=f"f:r:{i}"),
        InlineKeyboardButton(text=t(lang, "btn_area"), callback_data=f"f:a:{i}"),
    )
    kb.row(
        InlineKeyboardButton(text=t(lang, "btn_furnished", v=furn), callback_data=f"f:fu:{i}"),
        InlineKeyboardButton(text=t(lang, "btn_pets", v=pets), callback_data=f"f:pe:{i}"),
    )
    kb.row(
        InlineKeyboardButton(
            text=t(lang, "btn_toggle_off" if f.active else "btn_toggle_on"), callback_data=f"f:on:{i}"
        ),
        InlineKeyboardButton(text=t(lang, "btn_rename"), callback_data=f"f:ren:{i}"),
        InlineKeyboardButton(text=t(lang, "btn_delete"), callback_data=f"f:del:{i}"),
    )
    kb.row(InlineKeyboardButton(text=t(lang, "btn_show_now"), callback_data=f"f:show:{i}"))
    kb.row(InlineKeyboardButton(text=t(lang, "btn_links"), callback_data=f"f:links:{i}"))
    kb.row(InlineKeyboardButton(text=t(lang, "btn_done"), callback_data=f"f:done:{i}"))
    return kb.as_markup()


def districts_kb(f: Filter, lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for d in range(1, 24):
        mark = "✅" if d in f.districts else ""
        kb.button(text=f"{mark}{ROMAN_BY_NUM[d]}", callback_data=f"f:dt:{f.id}:{d}")
    kb.adjust(5)
    kb.row(
        InlineKeyboardButton(text=t(lang, "btn_all"), callback_data=f"f:dclr:{f.id}"),
        InlineKeyboardButton(text=t(lang, "btn_done"), callback_data=f"f:open:{f.id}"),
    )
    return kb.as_markup()


def rooms_kb(f: Filter, lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for r in (1, 2, 3, 4):
        label = "4+" if r == 4 else str(r)
        kb.button(text=("✅ " if r in f.rooms else "") + label, callback_data=f"f:rt:{f.id}:{r}")
    kb.adjust(4)
    kb.row(InlineKeyboardButton(text=t(lang, "btn_done"), callback_data=f"f:open:{f.id}"))
    return kb.as_markup()


def currency_kb(f: Filter, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="€ EUR", callback_data=f"f:pc:{f.id}:EUR"),
            InlineKeyboardButton(text="Ft HUF", callback_data=f"f:pc:{f.id}:HUF"),
        ],
        [InlineKeyboardButton(text=t(lang, "btn_back"), callback_data=f"f:open:{f.id}")],
    ])


def _preset_label(v: int, cur: str) -> str:
    if cur == "HUF" and v >= 1000:
        return f"{v // 1000}k"
    return str(v)


def price_kb(f: Filter, lang: str, stage: str) -> InlineKeyboardMarkup:
    """stage = 'min' | 'max'."""
    presets = PRICE_PRESETS[f.currency]
    if stage == "max" and f.price_min is not None:
        presets = [p for p in presets if p > f.price_min]
    kb = InlineKeyboardBuilder()
    for p in presets:
        kb.button(text=_preset_label(p, f.currency), callback_data=f"f:p{stage}:{f.id}:{p}")
    kb.adjust(4)
    kb.row(InlineKeyboardButton(text=t(lang, "btn_no_limit"), callback_data=f"f:p{stage}:{f.id}:x"))
    kb.row(InlineKeyboardButton(text=t(lang, "btn_back"), callback_data=f"f:open:{f.id}"))
    return kb.as_markup()


def area_kb(f: Filter, lang: str, stage: str) -> InlineKeyboardMarkup:
    presets = AREA_PRESETS
    if stage == "max" and f.area_min is not None:
        presets = [p for p in presets if p > f.area_min]
    kb = InlineKeyboardBuilder()
    for p in presets:
        kb.button(text=str(p), callback_data=f"f:a{stage}:{f.id}:{p}")
    kb.adjust(5)
    kb.row(InlineKeyboardButton(text=t(lang, "btn_no_limit"), callback_data=f"f:a{stage}:{f.id}:x"))
    kb.row(InlineKeyboardButton(text=t(lang, "btn_back"), callback_data=f"f:open:{f.id}"))
    return kb.as_markup()


def confirm_delete_kb(f: Filter, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=t(lang, "btn_delete"), callback_data=f"f:delok:{f.id}"),
        InlineKeyboardButton(text=t(lang, "btn_back"), callback_data=f"f:open:{f.id}"),
    ]])


# ------------------------------------------------------------------ listing card

def fmt_thousands(n: int | float) -> str:
    return f"{int(round(n)):,}"  # 270,000


def money(n: int | float, lang: str = "en") -> str:
    """270,000 in English, 270 000 in Ukrainian and Hungarian."""
    return fmt_thousands(n) if lang == "en" else fmt_int(n)


def per_month(n: int | float, lang: str = "en") -> str:
    return t(lang, "k_per_month", p=money(n, lang))


def per_m2(n: int | float, lang: str = "en") -> str:
    return t(lang, "k_per_m2", p=money(n, lang))


def district_label(d: int | None, lang: str = "en") -> str:
    return t(lang, "k_district", d=ROMAN_BY_NUM[d]) if d in ROMAN_BY_NUM else t(lang, "k_no_district")


def flat_kind(listing: Listing, lang: str = "en") -> str:
    if listing.rooms is None:
        return t(lang, "k_flat_any")
    if listing.half_rooms:
        return t(lang, "k_flat_half", n=listing.rooms, h=listing.half_rooms)
    return t(lang, "k_flat", n=listing.rooms)


def _alert_caption(listing: Listing, lang: str, filter_name: str | None) -> str:
    """The alert: kind and district, price and size, price score, scam warning, then the details."""
    from app.services.market import price_score_line, scam_reasons

    where = (district_label(listing.district, lang) if listing.district in ROMAN_BY_NUM
             else escape(listing.address or t(lang, "k_no_district")))
    lines = [f"🏠 <b>{flat_kind(listing, lang)} · {where}</b>"]
    price = per_month(listing.price_huf, lang) if listing.price_huf else t(lang, "k_price_request")
    lines.append(f"💰 {price}" + (f" · {fmt_int(listing.area)} m²" if listing.area else ""))
    score = price_score_line(listing, lang)
    if score:
        lines.append(score)
    if scam_reasons(listing):
        lines.append(t(lang, "k_scam"))
    # the rest of the old card, so nothing that was shown before is lost
    lines.append("")
    if listing.title:
        lines.append(f"📍 {escape(listing.title[:150])}")
    extras = []
    if listing.furnished is not None:
        extras.append(t(lang, "card_furnished" if listing.furnished else "card_unfurnished"))
    if listing.pets is not None:
        extras.append(t(lang, "card_pets" if listing.pets else "card_no_pets"))
    if extras:
        lines.append(" · ".join(extras))
    when = listing.published_at or listing.first_seen_at
    src = SOURCE_NAMES.get(listing.source, listing.source)
    lines.append(f"🕒 {fmt_dt(when, lang)} · 🌐 {src}" + (f" · «{escape(filter_name)}»" if filter_name else ""))
    return "\n".join(lines)


def listing_caption(listing: Listing, lang: str, filter_name: str | None = None) -> str:
    """The alert text. If the new format fails for any reason, the old card is sent instead."""
    try:
        return _alert_caption(listing, lang, filter_name)
    except Exception:
        log.exception("new alert format failed for listing %s, using the old one", listing.id)
        return legacy_listing_caption(listing, lang, filter_name)


def legacy_listing_caption(listing: Listing, lang: str, filter_name: str | None = None) -> str:
    """Card: title, price, then the key facts on two short lines, then date and source."""
    title = escape(listing.title[:150]) if listing.title else t(lang, "card_apartment")
    lines = [f"🏠 <b>{title}</b>", ""]
    if listing.price_huf:
        lines.append(t(lang, "card_price", huf=fmt_int(listing.price_huf), eur=fmt_int(huf_to_eur(listing.price_huf))))
    else:
        lines.append(t(lang, "card_price_unknown"))

    facts = [
        t(lang, "card_district", d=ROMAN_BY_NUM[listing.district]) if listing.district
        else t(lang, "card_district_unknown")
    ]
    if listing.rooms is not None:
        r = str(listing.rooms) + (t(lang, "card_half", h=listing.half_rooms) if listing.half_rooms else "")
        facts.append(t(lang, "card_rooms", r=r))
    if listing.area:
        facts.append(t(lang, "card_area", a=fmt_int(listing.area)))
    lines.append(" · ".join(facts))

    extras = []
    if listing.furnished is not None:
        extras.append(t(lang, "card_furnished" if listing.furnished else "card_unfurnished"))
    if listing.pets is not None:
        extras.append(t(lang, "card_pets" if listing.pets else "card_no_pets"))
    if extras:
        lines.append(" · ".join(extras))

    lines.append("")
    if listing.published_at:
        lines.append(t(lang, "card_published", dt=fmt_dt(listing.published_at, lang)))
    else:
        lines.append(t(lang, "card_found", dt=fmt_dt(listing.first_seen_at, lang)))
    src = SOURCE_NAMES.get(listing.source, listing.source)
    if filter_name:
        lines.append(t(lang, "card_source", src=src, f=escape(filter_name)))
    else:
        lines.append(f"🌐 {src}")
    return "\n".join(lines)


def listing_kb(listing: Listing, lang: str, is_fav: bool = False) -> InlineKeyboardMarkup:
    """[Open listing] [❤️ Save] [✉️ Message template], then 🙈 Hide similar. Old buttons on error."""
    try:
        save = (InlineKeyboardButton(text=t(lang, "k_btn_saved"), callback_data=f"unfav:{listing.id}") if is_fav
                else InlineKeyboardButton(text=t(lang, "k_btn_save"), callback_data=f"fav:{listing.id}"))
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "k_btn_open"), url=listing.url), save,
             InlineKeyboardButton(text=t(lang, "k_btn_template"), callback_data=f"tpl:{listing.id}")],
            [InlineKeyboardButton(text=t(lang, "btn_hide"), callback_data=f"hide:{listing.id}")],
        ])
    except Exception:
        log.exception("new alert buttons failed for listing %s, using the old ones", listing.id)
        return legacy_listing_kb(listing, lang, is_fav)


def legacy_listing_kb(listing: Listing, lang: str, is_fav: bool = False) -> InlineKeyboardMarkup:
    fav_btn = (
        InlineKeyboardButton(text=t(lang, "btn_unfav"), callback_data=f"unfav:{listing.id}")
        if is_fav
        else InlineKeyboardButton(text=t(lang, "btn_fav"), callback_data=f"fav:{listing.id}")
    )
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(lang, "btn_open"), url=listing.url)],
        [fav_btn, InlineKeyboardButton(text=t(lang, "btn_hide"), callback_data=f"hide:{listing.id}")],
    ])


# ------------------------------------------------------------------ settings

def settings_text(user, lang: str) -> str:
    return t(
        lang, "settings_title", language=LANG_NAMES.get(lang, lang),
        night=t(lang, "on" if user.night_mode else "off"),
        pause=t(lang, "paused" if user.paused else "active"),
    )


def settings_kb(user, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(lang, "btn_lang", language=LANG_NAMES.get(lang, lang)), callback_data="s:lang")],
        [InlineKeyboardButton(
            text=t(lang, "btn_night", v=t(lang, "on" if user.night_mode else "off")), callback_data="s:night"
        )],
        [InlineKeyboardButton(
            text=t(lang, "btn_resume" if user.paused else "btn_pause"), callback_data="s:pause"
        )],
    ])


def links_text(f: Filter, lang: str) -> str:
    """Message with ready search links for a filter (plain URLs: clickable and easy to copy)."""
    from app.services.search_links import search_links

    lines = [t(lang, "links_title", name=escape(f.name)), ""]
    for link in search_links(f):
        where = _link_place(link, f, lang)
        lines.append(f"<b>{link.site}</b> · {where}")
        lines.append(escape(link.url))
        lines.append("")
    lines.append(t(lang, "links_note"))
    return "\n".join(lines)


def _link_place(link, f: Filter, lang: str) -> str:
    return link.label or t(lang, "links_whole_city")


def links_kb(f: Filter, lang: str) -> InlineKeyboardMarkup:
    """One big button per search link: a tap opens the site in the browser."""
    from app.services.search_links import search_links

    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=t(lang, "btn_open_site", site=link.site, where=_link_place(link, f, lang)), url=link.url
        )]
        for link in search_links(f)
    ])
