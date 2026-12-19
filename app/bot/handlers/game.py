"""/game: Guess the price, Higher or lower, Guess the district, Scam trap, daily leaderboard.
All texts follow the user's language; every screen comes with a picture."""
from __future__ import annotations

import logging
import random
from html import escape

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import (
    BufferedInputFile, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Message,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.i18n import t
from app.bot.ui import district_label, flat_kind, per_m2, per_month
from app.db.models import GameAnswer, GameStats, Listing, User
from app.services import achievements, game, images
from app.services.market import price_per_m2, price_score_line

log = logging.getLogger(__name__)
router = Router(name="game")

GAMES = ("price", "hl", "dist", "scam")
TITLE_KEY = {"price": "g_price", "hl": "g_hl", "dist": "g_dist", "scam": "g_scam"}
_file_ids: dict[str, str] = {}  # picture key -> Telegram file_id, so a picture is uploaded once


async def send_png(message: Message, key: str, png: bytes | None, caption: str,
                   kb: InlineKeyboardMarkup | None, cache: bool = True) -> Message:
    """Send a generated picture with a caption (text only if the picture could not be drawn)."""
    if png is not None:
        try:
            photo = _file_ids.get(key) or BufferedInputFile(png, filename=f"{key[:40]}.png")
            sent = await message.answer_photo(photo, caption=caption, reply_markup=kb)
            if cache and sent.photo:
                _file_ids[key] = sent.photo[-1].file_id
            return sent
        except TelegramBadRequest as e:
            _file_ids.pop(key, None)
            log.info("game picture %s failed: %s", key, e)
    return await message.answer(caption, reply_markup=kb)


def menu_kb(lang: str) -> InlineKeyboardMarkup:
    b = lambda kind: InlineKeyboardButton(text=t(lang, TITLE_KEY[kind]), callback_data=f"g:{kind}")  # noqa: E731
    return InlineKeyboardMarkup(inline_keyboard=[[b("price"), b("hl")], [b("dist"), b("scam")]])


def after_kb(kind: str, lang: str, url: str | None = None) -> InlineKeyboardMarkup:
    rows = []
    if url:
        rows.append([InlineKeyboardButton(text=t(lang, "k_btn_open"), url=url)])
    rows.append([InlineKeyboardButton(text=t(lang, "g_next"), callback_data=f"g:{kind}"),
                 InlineKeyboardButton(text=t(lang, "g_all"), callback_data="g:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def menu_text(session: AsyncSession, user: User, lang: str) -> str:
    st = await session.get(GameStats, user.id)
    top = await game.leaderboard(session, user.id, lang=lang)
    rank = await game.my_rank(session, user.id)
    today = st.day_points if st and st.day == game.today() else 0
    points = t(lang, "g_points", p=st.points if st else 0, d=today) + (t(lang, "g_rank", r=rank) if rank else "")
    return "\n".join([t(lang, "g_title"), t(lang, "g_sub"), "", points, "", t(lang, "g_top"),
                      *(top or [t(lang, "g_top_empty")])])


async def show_menu(message: Message, session: AsyncSession, user: User, lang: str) -> None:
    png = images.menu_banner(t(lang, "g_img_menu"), t(lang, "g_img_menu_sub"))
    await send_png(message, f"menu:{lang}", png, await menu_text(session, user, lang), menu_kb(lang))


@router.message(Command("game"))
async def cmd_game(message: Message, user: User, lang: str, session: AsyncSession) -> None:
    await show_menu(message, session, user, lang)


async def _listing_question(message: Message, l: Listing, text: str, kb: InlineKeyboardMarkup) -> None:
    if l.photo_url:
        try:
            await message.answer_photo(l.photo_url, caption=text, reply_markup=kb)
            return
        except TelegramBadRequest as e:
            log.info("game photo failed for listing %s: %s", l.id, e)
    await message.answer(text, reply_markup=kb)


def _two_rows(buttons: list[InlineKeyboardButton]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[buttons[:2], buttons[2:]])


async def start_round(message: Message, session: AsyncSession, kind: str, lang: str) -> None:
    not_enough = lambda: message.answer(t(lang, "g_not_enough"), reply_markup=menu_kb(lang))  # noqa: E731
    if kind == "price":
        ls = await game.random_listings(session, 1)
        if not ls:
            await not_enough()
            return
        l = ls[0]
        kb = _two_rows([InlineKeyboardButton(text=per_month(p, lang), callback_data=f"gp:{l.id}:{p}")
                        for p in game.price_options(l.price_huf)])
        text = (f"{t(lang, 'g_price')}\n<b>{flat_kind(l, lang)} · {district_label(l.district, lang)} · "
                f"{round(l.area)} m²</b>\n\n{t(lang, 'g_q_price')}")
        await _listing_question(message, l, text, kb)
    elif kind == "dist":
        ls = await game.random_listings(session, 1)
        if not ls:
            await not_enough()
            return
        l = ls[0]
        kb = _two_rows([InlineKeyboardButton(text=district_label(d, lang), callback_data=f"gd:{l.id}:{d}")
                        for d in game.district_options(l.district)])
        text = (f"{t(lang, 'g_dist')}\n<b>{flat_kind(l, lang)} · {round(l.area)} m² · "
                f"{per_month(l.price_huf, lang)}</b>\n\n{t(lang, 'g_q_dist')}")
        await _listing_question(message, l, text, kb)
    elif kind == "hl":
        ls = await game.random_listings(session, 12)
        pair = next(((a, b) for i, a in enumerate(ls) for b in ls[i + 1:] if game.hl_pair_ok(a, b)), None)
        if pair is None:
            await not_enough()
            return
        a, b = pair
        la = f"🅰️ {flat_kind(a, lang)} · {district_label(a.district, lang)} · {round(a.area)} m²"
        lb = f"🅱️ {flat_kind(b, lang)} · {district_label(b.district, lang)} · {round(b.area)} m²"
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text=t(lang, "g_hl_a"), callback_data=f"gh:{a.id}:{b.id}:0"),
            InlineKeyboardButton(text=t(lang, "g_hl_b"), callback_data=f"gh:{a.id}:{b.id}:1"),
        ]])
        text = f"{t(lang, 'g_hl')}\n{t(lang, 'g_q_hl')}\n\n{la}\n{lb}"
        if a.photo_url and b.photo_url:
            try:  # the two real flats side by side, then the question with the buttons
                await message.answer_media_group([InputMediaPhoto(media=a.photo_url, caption=la),
                                                  InputMediaPhoto(media=b.photo_url, caption=lb)])
                await message.answer(text, reply_markup=kb)
                return
            except TelegramBadRequest as e:
                log.info("higher-or-lower photos failed: %s", e)
        await send_png(message, f"hl:{lang}", images.hl_banner(t(lang, "g_img_hl")), text, kb)
    elif kind == "scam":
        cases = game.scam_cases(lang)
        i = random.randrange(len(cases))
        case = cases[i]
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=opt, callback_data=f"gs:{i}:{j}")] for j, opt in enumerate(case.options)
        ])
        caption = f"{t(lang, 'g_scam')}\n{t(lang, 'g_scam_note')}\n\n«{escape(case.text)}»\n\n<b>{t(lang, 'g_q_scam')}</b>"
        png = images.scam_card(t(lang, "g_img_scam"), t(lang, "g_img_scam_sub"),
                               case.text.replace(" HUF", "\u00a0HUF").replace(" Ft", "\u00a0Ft"),
                               t(lang, "g_scam_note").replace("<i>", "").replace("</i>", ""))
        await send_png(message, f"scam:{lang}:{i}", png, caption, kb)


@router.callback_query(F.data.startswith("g:"))
async def cb_game_menu(cq: CallbackQuery, user: User, lang: str, session: AsyncSession) -> None:
    kind = cq.data.split(":")[1]
    await cq.answer()
    if kind in GAMES:
        await start_round(cq.message, session, kind, lang)
    else:
        await show_menu(cq.message, session, user, lang)


async def _first_answer(cq: CallbackQuery, session: AsyncSession, user: User, lang: str) -> bool:
    """True the first time this question is answered; then the buttons are removed."""
    mid = cq.message.message_id
    done = await session.scalar(select(GameAnswer.id).where(GameAnswer.user_id == user.id,
                                                            GameAnswer.message_id == mid))
    if done:
        await cq.answer(t(lang, "g_answered"))
        return False
    session.add(GameAnswer(user_id=user.id, message_id=mid))
    await session.flush()
    try:
        await cq.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass
    return True


async def _finish(cq: CallbackQuery, session: AsyncSession, bot: Bot, user: User, lang: str, kind: str,
                  correct: bool, body: str, url: str | None = None) -> None:
    st = await game.get_stats(session, user.id)
    won = game.record(st, kind, correct)
    head = t(lang, "g_correct", n=won) if correct else t(lang, "g_wrong")
    tail = t(lang, "g_tally", d=st.day_points, p=st.points)
    streak = t(lang, "g_streak", s=st.hl_streak, b=st.hl_best) if kind == "hl" else ""
    if streak:
        tail += "\n" + streak
    await cq.answer(t(lang, "g_toast_ok" if correct else "g_toast_bad"))
    png = images.result_card(
        correct, t(lang, "g_img_correct" if correct else "g_img_wrong"),
        t(lang, "g_img_points", n=won) if correct else "", t(lang, "g_img_total", p=st.points),
        streak.replace("🔥 ", "") if streak else "",
    )
    await send_png(cq.message, f"res:{lang}:{correct}:{won}:{st.points}:{streak}", png,
                   f"{head}\n{body}\n\n{tail}", after_kb(kind, lang, url), cache=False)
    await achievements.after_game(session, bot, st, lang)
    await session.commit()


async def _listing(session: AsyncSession, cq: CallbackQuery, lid: str, lang: str) -> Listing | None:
    l = await session.get(Listing, int(lid))
    if l is None:
        await cq.answer(t(lang, "g_expired"), show_alert=True)
    return l


@router.callback_query(F.data.startswith("gp:"))
async def cb_price(cq: CallbackQuery, user: User, lang: str, session: AsyncSession, bot: Bot) -> None:
    _, lid, guess = cq.data.split(":")
    l = await _listing(session, cq, lid, lang)
    if l is None or not await _first_answer(cq, session, user, lang):
        return
    ppm2 = price_per_m2(l.price_huf, l.area)
    body = t(lang, "g_rent_is", rent=per_month(l.price_huf, lang)) + (f" ({per_m2(ppm2, lang)})" if ppm2 else "")
    score = price_score_line(l, lang)
    if score:
        body += f"\n{score}"
    await _finish(cq, session, bot, user, lang, "price", int(guess) == l.price_huf, body, l.url)


@router.callback_query(F.data.startswith("gd:"))
async def cb_district(cq: CallbackQuery, user: User, lang: str, session: AsyncSession, bot: Bot) -> None:
    _, lid, guess = cq.data.split(":")
    l = await _listing(session, cq, lid, lang)
    if l is None or not await _first_answer(cq, session, user, lang):
        return
    body = t(lang, "g_dist_is", d=district_label(l.district, lang))
    await _finish(cq, session, bot, user, lang, "district", int(guess) == l.district, body, l.url)


@router.callback_query(F.data.startswith("gh:"))
async def cb_higher_lower(cq: CallbackQuery, user: User, lang: str, session: AsyncSession, bot: Bot) -> None:
    _, aid, bid, pick = cq.data.split(":")
    a, b = await session.get(Listing, int(aid)), await session.get(Listing, int(bid))
    if a is None or b is None:
        await cq.answer(t(lang, "g_expired"), show_alert=True)
        return
    if not await _first_answer(cq, session, user, lang):
        return
    pa, pb = price_per_m2(a.price_huf, a.area), price_per_m2(b.price_huf, b.area)
    correct = (pa > pb) == (pick == "0")
    body = (f"🅰️ {per_month(a.price_huf, lang)} · <b>{per_m2(pa, lang)}</b>\n"
            f"🅱️ {per_month(b.price_huf, lang)} · <b>{per_m2(pb, lang)}</b>")
    await _finish(cq, session, bot, user, lang, "hl", correct, body)


@router.callback_query(F.data.startswith("gs:"))
async def cb_scam(cq: CallbackQuery, user: User, lang: str, session: AsyncSession, bot: Bot) -> None:
    _, i, j = cq.data.split(":")
    cases = game.scam_cases(lang)
    if not i.isdigit() or int(i) >= len(cases):
        await cq.answer(t(lang, "g_expired"), show_alert=True)
        return
    if not await _first_answer(cq, session, user, lang):
        return
    case = cases[int(i)]
    body = f"{t(lang, 'g_red_flag', f=case.options[case.answer])}\n💡 {case.why}\n{t(lang, 'g_never_pay')}"
    await _finish(cq, session, bot, user, lang, "scam", int(j) == case.answer, body)
