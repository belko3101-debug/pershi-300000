"""/game: Guess the price, Higher or lower, Guess the district, Scam trap, daily leaderboard."""
from __future__ import annotations

import logging
import random
from html import escape

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.ui import BTN_OPEN, _flat_kind, fmt_thousands
from app.db.models import GameAnswer, GameStats, Listing, User
from app.services import achievements, game
from app.services.market import price_per_m2, price_score_line

log = logging.getLogger(__name__)
router = Router(name="game")

GAMES = {
    "price": "💰 Guess the price",
    "hl": "⚖️ Higher or lower",
    "dist": "📍 Guess the district",
    "scam": "🕵️ Scam trap",
}
NOT_ENOUGH = "😅 I haven't collected enough flats for this game yet. Try again a bit later, or play the 🕵️ Scam trap."


def menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=GAMES["price"], callback_data="g:price"),
         InlineKeyboardButton(text=GAMES["hl"], callback_data="g:hl")],
        [InlineKeyboardButton(text=GAMES["dist"], callback_data="g:dist"),
         InlineKeyboardButton(text=GAMES["scam"], callback_data="g:scam")],
    ])


def after_kb(kind: str, url: str | None = None) -> InlineKeyboardMarkup:
    rows = []
    if url:
        rows.append([InlineKeyboardButton(text=BTN_OPEN, url=url)])
    rows.append([InlineKeyboardButton(text="▶️ Next round", callback_data=f"g:{kind}"),
                 InlineKeyboardButton(text="🎮 All games", callback_data="g:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def menu_text(session: AsyncSession, user: User) -> str:
    st = await session.get(GameStats, user.id)
    top = await game.leaderboard(session, user.id)
    rank = await game.my_rank(session, user.id)
    lines = [
        "🎮 <b>Flat games</b>",
        "Real flats from alberlet.hu. Learn the Budapest rental market while you play!",
        "",
        f"⭐ Your points: {st.points if st else 0} · today: {st.day_points if st and st.day == game.today() else 0}"
        + (f" · rank today: #{rank}" if rank else ""),
        "",
        "🏆 <b>Today's leaderboard</b>",
        *(top or ["Nobody has played today yet. Be the first!"]),
    ]
    return "\n".join(lines)


@router.message(Command("game"))
async def cmd_game(message: Message, user: User, session: AsyncSession) -> None:
    await message.answer(await menu_text(session, user), reply_markup=menu_kb())


async def _send_question(message: Message, listing: Listing | None, text: str, kb: InlineKeyboardMarkup) -> None:
    if listing is not None and listing.photo_url:
        try:
            await message.answer_photo(listing.photo_url, caption=text, reply_markup=kb)
            return
        except TelegramBadRequest as e:
            log.info("game photo failed for listing %s: %s", listing.id, e)
    await message.answer(text, reply_markup=kb)


async def start_round(message: Message, session: AsyncSession, kind: str) -> None:
    if kind == "price":
        ls = await game.random_listings(session, 1)
        if not ls:
            await message.answer(NOT_ENOUGH, reply_markup=menu_kb())
            return
        l = ls[0]
        opts = game.price_options(l.price_huf)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{fmt_thousands(p)} HUF", callback_data=f"gp:{l.id}:{p}") for p in opts[:2]],
            [InlineKeyboardButton(text=f"{fmt_thousands(p)} HUF", callback_data=f"gp:{l.id}:{p}") for p in opts[2:]],
        ])
        text = (f"💰 <b>Guess the price</b>\n{_flat_kind(l)} · District {game.roman(l.district)} · "
                f"{round(l.area)} m²\n\nHow much is the rent per month?")
        await _send_question(message, l, text, kb)
    elif kind == "dist":
        ls = await game.random_listings(session, 1)
        if not ls:
            await message.answer(NOT_ENOUGH, reply_markup=menu_kb())
            return
        l = ls[0]
        opts = game.district_options(l.district)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"District {game.roman(d)}", callback_data=f"gd:{l.id}:{d}") for d in opts[:2]],
            [InlineKeyboardButton(text=f"District {game.roman(d)}", callback_data=f"gd:{l.id}:{d}") for d in opts[2:]],
        ])
        text = (f"📍 <b>Guess the district</b>\n{_flat_kind(l)} · {round(l.area)} m² · "
                f"{fmt_thousands(l.price_huf)} HUF/month\n\nWhich district is it in?")
        await _send_question(message, l, text, kb)
    elif kind == "hl":
        ls = await game.random_listings(session, 12)
        pair = next(((a, b) for i, a in enumerate(ls) for b in ls[i + 1:] if game.hl_pair_ok(a, b)), None)
        if pair is None:
            await message.answer(NOT_ENOUGH, reply_markup=menu_kb())
            return
        a, b = pair
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="🅰️ A costs more", callback_data=f"gh:{a.id}:{b.id}:0"),
            InlineKeyboardButton(text="🅱️ B costs more", callback_data=f"gh:{a.id}:{b.id}:1"),
        ]])
        text = ("⚖️ <b>Higher or lower</b>\nWhich flat costs more <b>per m²</b>?\n\n"
                f"🅰️ {_flat_kind(a)} · District {game.roman(a.district)} · {round(a.area)} m²\n"
                f"🅱️ {_flat_kind(b)} · District {game.roman(b.district)} · {round(b.area)} m²")
        await message.answer(text, reply_markup=kb)
    elif kind == "scam":
        i = random.randrange(len(game.SCAM_CASES))
        case = game.SCAM_CASES[i]
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=opt, callback_data=f"gs:{i}:{j}")] for j, opt in enumerate(case.options)
        ])
        text = ("🕵️ <b>Scam trap</b>\n<i>A made-up training example, not a real listing.</i>\n\n"
                f"«{escape(case.text)}»\n\nWhat is the red flag?")
        await message.answer(text, reply_markup=kb)


@router.callback_query(F.data.startswith("g:"))
async def cb_game_menu(cq: CallbackQuery, user: User, session: AsyncSession) -> None:
    kind = cq.data.split(":")[1]
    await cq.answer()
    if kind in GAMES:
        await start_round(cq.message, session, kind)
    else:
        await cq.message.answer(await menu_text(session, user), reply_markup=menu_kb())


async def _first_answer(cq: CallbackQuery, session: AsyncSession, user: User) -> bool:
    """True the first time this question is answered; then the buttons are removed."""
    mid = cq.message.message_id
    done = await session.scalar(select(GameAnswer.id).where(GameAnswer.user_id == user.id,
                                                            GameAnswer.message_id == mid))
    if done:
        await cq.answer("You already answered this one 🙂")
        return False
    session.add(GameAnswer(user_id=user.id, message_id=mid))
    await session.flush()
    try:
        await cq.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass
    return True


async def _finish(cq: CallbackQuery, session: AsyncSession, bot: Bot, user: User, kind: str, correct: bool,
                  body: str, url: str | None = None) -> None:
    st = await game.get_stats(session, user.id)
    won = game.record(st, kind, correct)
    head = f"✅ <b>Correct! +{won} points</b>" if correct else "❌ <b>Not quite.</b>"
    tail = f"⭐ Today: {st.day_points} · Total: {st.points}"
    if kind == "hl":
        tail += f"\n🔥 Streak: {st.hl_streak} (best {st.hl_best})"
    await cq.answer("✅ Correct!" if correct else "❌ Not quite")
    await cq.message.answer(f"{head}\n{body}\n\n{tail}", reply_markup=after_kb(kind, url))
    await achievements.after_game(session, bot, st)
    await session.commit()


async def _listing(session: AsyncSession, cq: CallbackQuery, lid: str) -> Listing | None:
    l = await session.get(Listing, int(lid))
    if l is None:
        await cq.answer("This round has expired. Start a new one: /game", show_alert=True)
    return l


@router.callback_query(F.data.startswith("gp:"))
async def cb_price(cq: CallbackQuery, user: User, session: AsyncSession, bot: Bot) -> None:
    _, lid, guess = cq.data.split(":")
    l = await _listing(session, cq, lid)
    if l is None or not await _first_answer(cq, session, user):
        return
    ppm2 = price_per_m2(l.price_huf, l.area)
    body = f"The rent is <b>{fmt_thousands(l.price_huf)} HUF/month</b>" + (
        f" ({fmt_thousands(ppm2)} HUF/m²)." if ppm2 else ".")
    score = price_score_line(l)
    if score:
        body += f"\n{score}"
    await _finish(cq, session, bot, user, "price", int(guess) == l.price_huf, body, l.url)


@router.callback_query(F.data.startswith("gd:"))
async def cb_district(cq: CallbackQuery, user: User, session: AsyncSession, bot: Bot) -> None:
    _, lid, guess = cq.data.split(":")
    l = await _listing(session, cq, lid)
    if l is None or not await _first_answer(cq, session, user):
        return
    body = f"This flat is in <b>District {game.roman(l.district)}</b>. Learn more: /districts"
    await _finish(cq, session, bot, user, "district", int(guess) == l.district, body, l.url)


@router.callback_query(F.data.startswith("gh:"))
async def cb_higher_lower(cq: CallbackQuery, user: User, session: AsyncSession, bot: Bot) -> None:
    _, aid, bid, pick = cq.data.split(":")
    a, b = await session.get(Listing, int(aid)), await session.get(Listing, int(bid))
    if a is None or b is None:
        await cq.answer("This round has expired. Start a new one: /game", show_alert=True)
        return
    if not await _first_answer(cq, session, user):
        return
    pa, pb = price_per_m2(a.price_huf, a.area), price_per_m2(b.price_huf, b.area)
    correct = (pa > pb) == (pick == "0")
    body = (f"🅰️ {fmt_thousands(a.price_huf)} HUF/month · <b>{fmt_thousands(pa)} HUF/m²</b>\n"
            f"🅱️ {fmt_thousands(b.price_huf)} HUF/month · <b>{fmt_thousands(pb)} HUF/m²</b>")
    await _finish(cq, session, bot, user, "hl", correct, body)


@router.callback_query(F.data.startswith("gs:"))
async def cb_scam(cq: CallbackQuery, user: User, session: AsyncSession, bot: Bot) -> None:
    _, i, j = cq.data.split(":")
    if not i.isdigit() or int(i) >= len(game.SCAM_CASES):
        await cq.answer("This round has expired. Start a new one: /game", show_alert=True)
        return
    if not await _first_answer(cq, session, user):
        return
    case = game.SCAM_CASES[int(i)]
    body = f"🚩 Red flag: {case.options[case.answer]}\n💡 {case.why}\nNever pay before you see the flat."
    await _finish(cq, session, bot, user, "scam", int(j) == case.answer, body)
