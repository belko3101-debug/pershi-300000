"""/districts: a short guide to popular districts with the current median rent from the bot's data."""
from __future__ import annotations

from html import escape

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.ui import fmt_thousands
from app.db.models import Filter, User
from app.parsers.common import ROMAN_BY_NUM
from app.services.market import district_stat

router = Router(name="districts")

# General, neutral descriptions. No numbers here: the only numbers shown come from the bot's data.
GUIDE: dict[int, dict[str, str]] = {
    5: {
        "name": "Belváros-Lipótváros",
        "vibe": "The historic city centre: Parliament, the Danube bank, offices and landmarks.",
        "suits": "People who want to live right in the centre and walk everywhere.",
        "pros": "Very central, excellent transport, cafés and sights on the doorstep.",
        "cons": "Tourist crowds, fewer everyday shops, rents tend to be on the higher side.",
    },
    6: {
        "name": "Terézváros",
        "vibe": "Andrássy Avenue, the Opera and a lively restaurant and bar scene.",
        "suits": "Young professionals and people who like going out.",
        "pros": "Central, good metro and tram links, lots of restaurants and culture.",
        "cons": "Can be noisy at night around the busy streets.",
    },
    7: {
        "name": "Erzsébetváros",
        "vibe": "The old Jewish Quarter and the heart of Budapest's nightlife.",
        "suits": "Students and people who want nightlife close by.",
        "pros": "Very central, full of bars, cafés, food and culture.",
        "cons": "Noise and crowds at night, many older buildings.",
    },
    8: {
        "name": "Józsefváros",
        "vibe": "A varied district: elegant streets near the National Museum, more mixed further out.",
        "suits": "Students and renters looking for value close to the centre.",
        "pros": "Near the centre and several universities, wide choice of flats.",
        "cons": "Quality changes a lot from street to street, so check the exact location.",
    },
    9: {
        "name": "Ferencváros",
        "vibe": "Riverside district with Ráday Street, the Great Market Hall and newer developments.",
        "suits": "Students and young professionals.",
        "pros": "Good transport, many renovated areas, close to the centre.",
        "cons": "Busy main roads; the outer parts feel less central.",
    },
    11: {
        "name": "Újbuda",
        "vibe": "Green, residential Buda side with a big university area.",
        "suits": "Students, young professionals and families.",
        "pros": "Parks, the Danube bank, metro line 4 and many trams.",
        "cons": "Further from the Pest nightlife; some parts are quiet in the evening.",
    },
    13: {
        "name": "Angyalföld / Újlipótváros",
        "vibe": "Modern residential area near Margaret Island and the Váci út business corridor.",
        "suits": "Expats, young professionals and families.",
        "pros": "Close to Margaret Island, many newer buildings, metro line 3.",
        "cons": "Heavy traffic around the main roads; newer blocks can feel uniform.",
    },
    14: {
        "name": "Zugló",
        "vibe": "Leafy district around City Park (Városliget) and Heroes' Square.",
        "suits": "Families and people who want a calmer area.",
        "pros": "Parks, quieter streets, often more spacious flats.",
        "cons": "Further from the centre; some parts rely on buses and trams.",
    },
}


def districts_kb() -> InlineKeyboardMarkup:
    buttons = [InlineKeyboardButton(text=ROMAN_BY_NUM[d], callback_data=f"dg:{d}") for d in GUIDE]
    return InlineKeyboardMarkup(inline_keyboard=[buttons[:4], buttons[4:]])


def median_line(district: int) -> str:
    st = district_stat(district)
    if st is None:
        return "📊 Current median rent: Not enough data yet"
    return (f"📊 Current median rent: {fmt_thousands(st.median_rent)} HUF/month "
            f"({fmt_thousands(st.median_ppm2)} HUF/m², based on {st.count} listings from the last 30 days)")


def district_card(district: int) -> str:
    g = GUIDE[district]
    return "\n".join([
        f"📍 <b>District {ROMAN_BY_NUM[district]} · {g['name']}</b>",
        "",
        f"✨ Vibe: {g['vibe']}",
        f"👥 Suits: {g['suits']}",
        f"👍 Pros: {g['pros']}",
        f"👎 Cons: {g['cons']}",
        "",
        median_line(district),
    ])


def card_kb(district: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔔 Get alerts for this district", callback_data=f"dga:{district}")],
        [InlineKeyboardButton(text="⬅️ All districts", callback_data="dg:list")],
    ])


INTRO = "📍 <b>Districts guide</b>\nPick a district to see what it is like and the current median rent."


@router.message(Command("districts"))
async def cmd_districts(message: Message) -> None:
    await message.answer(INTRO, reply_markup=districts_kb())


@router.callback_query(F.data.startswith("dg:"))
async def cb_district(cq: CallbackQuery) -> None:
    arg = cq.data.split(":")[1]
    await cq.answer()
    if arg == "list" or not arg.isdigit() or int(arg) not in GUIDE:
        await cq.message.edit_text(INTRO, reply_markup=districts_kb())
        return
    await cq.message.edit_text(district_card(int(arg)), reply_markup=card_kb(int(arg)))


@router.callback_query(F.data.startswith("dga:"))
async def cb_district_alerts(cq: CallbackQuery, user: User, session: AsyncSession) -> None:
    """Add the district to the user's filter (the first active one), or create a filter for it."""
    district = int(cq.data.split(":")[1])
    name = f"District {ROMAN_BY_NUM[district]}"
    filters = list((await session.scalars(
        select(Filter).where(Filter.user_id == user.id).order_by(Filter.id)
    )).all())
    f = next((f for f in filters if f.active), None) or (filters[0] if filters else None)
    if f is None:
        f = Filter(user_id=user.id, name=name, districts=[district], rooms=[], currency="EUR", active=True)
        session.add(f)
        text = (f"🔔 Done! I created the filter «{name}». New flats in {name} will be sent here.\n"
                "Set price, rooms and size in /filters.")
    elif not f.districts:
        text = (f"🔔 Your filter «{escape(f.name)}» already covers all of Budapest, including {name}, "
                "so you already get alerts for it. To get only some districts, choose them in /filters.")
    elif district in f.districts:
        text = f"🔔 {name} is already in your filter «{escape(f.name)}»."
    else:
        f.districts = sorted({*f.districts, district})  # new list so the JSON column is saved
        f.active = True
        text = f"🔔 Added {name} to your filter «{escape(f.name)}». New flats there will be sent here."
    await session.commit()
    await cq.answer("🔔 Done")
    await cq.message.answer(text)

