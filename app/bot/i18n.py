"""UI texts in Ukrainian, English and Hungarian. Usage: t(lang, "key", **kwargs).

A missing translation falls back to English.
"""
from __future__ import annotations

LANGS = ("uk", "en", "hu")
LANG_NAMES = {"uk": "🇺🇦 Українська", "en": "🇬🇧 English", "hu": "🇭🇺 Magyar"}

_ADMIN = {
    "uk": "🛠 <b>Службове повідомлення для адміна</b> (це не оголошення)\n\n",
    "en": "🛠 <b>Service message for the admin</b> (not a listing)\n\n",
    "hu": "🛠 <b>Szolgálati üzenet az adminnak</b> (ez nem hirdetés)\n\n",
}

TEXTS: dict[str, dict[str, str]] = {
    "choose_lang": {
        "uk": "🌐 Оберіть мову · Choose your language · Válassz nyelvet",
        "en": "🌐 Оберіть мову · Choose your language · Válassz nyelvet",
        "hu": "🌐 Оберіть мову · Choose your language · Válassz nyelvet",
    },
    # ---- onboarding / help
    "welcome": {
        "uk": (
            "🏡 <b>Вітаю в BudaFlats!</b>\n\n"
            "Я допомагаю знайти квартиру в оренду в Будапешті:\n"
            "🔎 кожні кілька хвилин переглядаю нові квартири на alberlet.hu\n"
            "📸 надсилаю кожну, що підходить під ваш фільтр: фото, ціна, район\n"
            "🔗 одне натискання — і ви на сторінці саме цієї квартири\n"
            "{extra}\n"
            "Почнімо з фільтра: райони, ціна, кімнати, площа 👇"
        ),
        "en": (
            "🏡 <b>Welcome to BudaFlats!</b>\n\n"
            "I help you find a rental flat in Budapest:\n"
            "🔎 every few minutes I look through new flats on alberlet.hu\n"
            "📸 I send each one that fits your filter: photo, price, district\n"
            "🔗 one tap takes you to that exact flat's page\n"
            "{extra}\n"
            "Let's start with a filter: districts, price, rooms, size 👇"
        ),
        "hu": (
            "🏡 <b>Üdv a BudaFlatsben!</b>\n\n"
            "Segítek albérletet találni Budapesten:\n"
            "🔎 pár percenként átnézem az új lakásokat az alberlet.hu-n\n"
            "📸 elküldök minden lakást, ami illik a szűrődhöz: fotó, ár, kerület\n"
            "🔗 egy koppintás, és már a lakás oldalán vagy\n"
            "{extra}\n"
            "Kezdjük egy szűrővel: kerületek, ár, szobák, alapterület 👇"
        ),
    },
    "welcome_free": {
        "uk": "\n🎉 Зараз усе <b>безкоштовно</b>.\n",
        "en": "\n🎉 Everything is <b>free</b> right now.\n",
        "hu": "\n🎉 Most minden <b>ingyenes</b>.\n",
    },
    "welcome_trial": {
        "uk": "\n🎁 У вас <b>{days} дн. безкоштовного пробного періоду</b> з усіма функціями.\n",
        "en": "\n🎁 You have a <b>{days}-day free trial</b> with all features.\n",
        "hu": "\n🎁 <b>{days} napos ingyenes próbaidőszakod</b> van, minden funkcióval.\n",
    },
    "welcome_back": {
        "uk": (
            "👋 <b>З поверненням!</b>\n\n"
            "🔗 /links — посилання на підходящі квартири\n"
            "🔎 /filters — ваші фільтри\n"
            "❓ /help — усі команди"
        ),
        "en": (
            "👋 <b>Welcome back!</b>\n\n"
            "🔗 /links — links to matching flats\n"
            "🔎 /filters — your filters\n"
            "❓ /help — all commands"
        ),
        "hu": (
            "👋 <b>Örülök, hogy újra itt vagy!</b>\n\n"
            "🔗 /links — linkek a megfelelő lakásokhoz\n"
            "🔎 /filters — a szűrőid\n"
            "❓ /help — minden parancs"
        ),
    },
    "btn_create_filter": {"uk": "➕ Створити фільтр", "en": "➕ Create filter", "hu": "➕ Szűrő létrehozása"},
    "help": {
        "uk": (
            "🏡 <b>BudaFlats</b> — пошук квартир в оренду в Будапешті\n\n"
            "🔗 /links — пошук на alberlet.hu з вашим фільтром\n"
            "🔎 /filters — ваші фільтри\n"
            "❤️ /saved — збережене\n"
            "📍 /districts — путівник районами\n"
            "🎮 /game — ігри про квартири · 🏆 /week — квартира тижня\n"
            "💸 /budget — калькулятор бюджету · 🏅 /achievements — досягнення\n"
            "🤝 /invite — запросити друга · 📰 /digest — тижневий дайджест\n"
            "⚙️ /settings — мова, нічний режим, пауза\n"
            "{plans}"
            "❓ /help — ця довідка\n\n"
            "Оголошення беру з alberlet.hu, перевіряю кожні {interval} хв."
        ),
        "en": (
            "🏡 <b>BudaFlats</b> — rental flat search in Budapest\n\n"
            "🔗 /links — alberlet.hu search with your filter\n"
            "🔎 /filters — your filters\n"
            "❤️ /saved — My saved\n"
            "📍 /districts — Districts guide\n"
            "🎮 /game — flat games · 🏆 /week — flat of the week\n"
            "💸 /budget — budget calculator · 🏅 /achievements\n"
            "🤝 /invite — invite a friend · 📰 /digest — weekly digest on/off\n"
            "⚙️ /settings — language, night mode, pause\n"
            "{plans}"
            "❓ /help — this message\n\n"
            "Listings come from alberlet.hu, checked every {interval} min."
        ),
        "hu": (
            "🏡 <b>BudaFlats</b> — albérletkereső Budapesten\n\n"
            "🔗 /links — keresés az alberlet.hu-n a szűrőddel\n"
            "🔎 /filters — a szűrőid\n"
            "❤️ /saved — mentett lakások\n"
            "📍 /districts — kerületkalauz\n"
            "🎮 /game — lakásjátékok · 🏆 /week — a hét lakása\n"
            "💸 /budget — költségvetés-kalkulátor · 🏅 /achievements — jelvények\n"
            "🤝 /invite — barát meghívása · 📰 /digest — heti összefoglaló\n"
            "⚙️ /settings — nyelv, éjszakai mód, szünet\n"
            "{plans}"
            "❓ /help — ez a súgó\n\n"
            "A hirdetéseket az alberlet.hu-ról veszem, {interval} percenként nézem át."
        ),
    },
    "help_plans": {
        "uk": (
            "💎 /subscription — тариф і оплата\n"
            "💬 /paysupport — питання щодо оплати\n"
            "<i>Безкоштовно: сповіщення із затримкою 2 год і 1 фільтр. "
            "Преміум: миттєво і до {max_filters} фільтрів.</i>\n"
        ),
        "en": (
            "💎 /subscription — plan and payment\n"
            "💬 /paysupport — payment support\n"
            "<i>Free plan: alerts delayed by 2 hours, 1 filter. "
            "Premium: instant alerts, up to {max_filters} filters.</i>\n"
        ),
        "hu": (
            "💎 /subscription — csomag és fizetés\n"
            "💬 /paysupport — kérdések a fizetésről\n"
            "<i>Ingyenes: értesítés 2 órás késéssel, 1 szűrő. Prémium: azonnal, legfeljebb {max_filters} "
            "szűrő.</i>\n"
        ),
    },
    # ---- filters
    "filters_title": {"uk": "🔎 <b>Ваші фільтри</b>", "en": "🔎 <b>Your filters</b>", "hu": "🔎 <b>A szűrőid</b>"},
    "filters_empty": {
        "uk": "Фільтрів поки немає. Створіть перший: це займе хвилину 👇",
        "en": "You have no filters yet. Create the first one, it takes a minute 👇",
        "hu": "Még nincs szűrőd. Hozd létre az elsőt, csak egy perc 👇",
    },
    "filters_free_note": {
        "uk": "ℹ️ Безкоштовний тариф: працює лише перший фільтр ({name}). /subscription",
        "en": "ℹ️ Free plan: only the first filter ({name}) is used. /subscription",
        "hu": "ℹ️ Ingyenes csomag: csak az első szűrő ({name}) működik. /subscription",
    },
    "filter_limit": {
        "uk": "🔒 Ваш тариф дозволяє фільтрів: {n}. З Преміумом — до {max}: /subscription",
        "en": "🔒 Your plan allows {n} filter(s). Get Premium for up to {max} filters: /subscription",
        "hu": "🔒 A csomagod {n} szűrőt enged. Prémiummal akár {max}: /subscription",
    },
    "filter_limit_free": {
        "uk": "🔒 Можна мати до {n} фільтрів. Видаліть непотрібний, щоб створити новий.",
        "en": "🔒 You can have up to {n} filters. Delete one you don't need to create a new one.",
        "hu": "🔒 Legfeljebb {n} szűrőd lehet. Törölj egy feleslegeset, hogy újat hozz létre.",
    },
    "filter_default_name": {"uk": "Фільтр {n}", "en": "Filter {n}", "hu": "Szűrő {n}"},
    "filter_edit_title": {
        "uk": "⚙️ <b>{name}</b>{state}\n\n{summary}\n\n<i>Натисніть кнопку, щоб змінити параметр.</i>",
        "en": "⚙️ <b>{name}</b>{state}\n\n{summary}\n\n<i>Tap a button to change a parameter.</i>",
        "hu": "⚙️ <b>{name}</b>{state}\n\n{summary}\n\n<i>Koppints egy gombra a beállítás módosításához.</i>",
    },
    "state_paused": {"uk": " (вимкнено)", "en": " (off)", "hu": " (kikapcsolva)"},
    "sum_districts": {"uk": "📍 Райони: <b>{v}</b>", "en": "📍 Districts: <b>{v}</b>", "hu": "📍 Kerületek: <b>{v}</b>"},
    "sum_price": {"uk": "💰 Ціна: <b>{v}</b>", "en": "💰 Price: <b>{v}</b>", "hu": "💰 Ár: <b>{v}</b>"},
    "sum_rooms": {"uk": "🚪 Кімнати: <b>{v}</b>", "en": "🚪 Rooms: <b>{v}</b>", "hu": "🚪 Szobák: <b>{v}</b>"},
    "sum_area": {"uk": "📐 Площа: <b>{v}</b>", "en": "📐 Size: <b>{v}</b>", "hu": "📐 Alapterület: <b>{v}</b>"},
    "sum_furnished": {"uk": "🛋 З меблями: <b>{v}</b>", "en": "🛋 Furnished: <b>{v}</b>", "hu": "🛋 Bútorozott: <b>{v}</b>"},
    "sum_pets": {
        "uk": "🐾 З тваринами: <b>{v}</b>", "en": "🐾 Pets allowed: <b>{v}</b>", "hu": "🐾 Állat hozható: <b>{v}</b>",
    },
    "any": {"uk": "не важливо", "en": "any", "hu": "mindegy"},
    "yes": {"uk": "так", "en": "yes", "hu": "igen"},
    "no": {"uk": "ні", "en": "no", "hu": "nem"},
    "required": {"uk": "обов'язково", "en": "required", "hu": "kötelező"},
    "from": {"uk": "від", "en": "from", "hu": "min."},
    "to": {"uk": "до", "en": "to", "hu": "max."},
    "btn_districts": {"uk": "📍 Райони", "en": "📍 Districts", "hu": "📍 Kerületek"},
    "btn_price": {"uk": "💰 Ціна", "en": "💰 Price", "hu": "💰 Ár"},
    "btn_rooms": {"uk": "🚪 Кімнати", "en": "🚪 Rooms", "hu": "🚪 Szobák"},
    "btn_area": {"uk": "📐 Площа", "en": "📐 Size", "hu": "📐 Alapterület"},
    "btn_furnished": {"uk": "🛋 Меблі: {v}", "en": "🛋 Furnished: {v}", "hu": "🛋 Bútor: {v}"},
    "btn_pets": {"uk": "🐾 Тварини: {v}", "en": "🐾 Pets: {v}", "hu": "🐾 Állatok: {v}"},
    "btn_toggle_on": {"uk": "▶️ Увімкнути", "en": "▶️ Turn on", "hu": "▶️ Bekapcsolás"},
    "btn_toggle_off": {"uk": "⏸ Вимкнути", "en": "⏸ Turn off", "hu": "⏸ Kikapcsolás"},
    "btn_rename": {"uk": "✏️ Назва", "en": "✏️ Rename", "hu": "✏️ Átnevezés"},
    "btn_delete": {"uk": "🗑 Видалити", "en": "🗑 Delete", "hu": "🗑 Törlés"},
    "btn_done": {"uk": "✅ Готово", "en": "✅ Done", "hu": "✅ Kész"},
    "btn_back": {"uk": "⬅️ Назад", "en": "⬅️ Back", "hu": "⬅️ Vissza"},
    "btn_all": {"uk": "🗺 Весь Будапешт", "en": "🗺 All Budapest", "hu": "🗺 Egész Budapest"},
    "btn_clear": {"uk": "Скинути", "en": "Clear", "hu": "Törlés"},
    "btn_no_limit": {"uk": "♾ Без обмеження", "en": "♾ No limit", "hu": "♾ Nincs korlát"},
    "pick_districts": {
        "uk": "📍 <b>Оберіть райони</b>\nНатискання вмикає або вимикає район. Нічого не вибрано = весь Будапешт.",
        "en": "📍 <b>Select districts</b>\nTap to toggle. None selected = all Budapest.",
        "hu": (
            "📍 <b>Válassz kerületeket</b>\n"
            "Koppintással be- vagy kikapcsolod. Ha semmi sincs kiválasztva = egész Budapest."
        ),
    },
    "pick_rooms": {"uk": "🚪 <b>Скільки кімнат?</b>", "en": "🚪 <b>How many rooms?</b>", "hu": "🚪 <b>Hány szoba?</b>"},
    "pick_currency": {"uk": "💰 <b>Валюта ціни:</b>", "en": "💰 <b>Price currency:</b>", "hu": "💰 <b>Az ár pénzneme:</b>"},
    "pick_price_min": {
        "uk": "💰 <b>Мінімальна ціна</b> ({cur}) на місяць:",
        "en": "💰 <b>Minimum price</b> ({cur}) per month:",
        "hu": "💰 <b>Minimális ár</b> ({cur}) havonta:",
    },
    "pick_price_max": {
        "uk": "💰 <b>Максимальна ціна</b> ({cur}) на місяць:",
        "en": "💰 <b>Maximum price</b> ({cur}) per month:",
        "hu": "💰 <b>Maximális ár</b> ({cur}) havonta:",
    },
    "pick_area_min": {"uk": "📐 <b>Мінімальна площа</b>, м²:", "en": "📐 <b>Minimum size</b>, m²:", "hu": "📐 <b>Minimális alapterület</b>, m²:"},
    "pick_area_max": {"uk": "📐 <b>Максимальна площа</b>, м²:", "en": "📐 <b>Maximum size</b>, m²:", "hu": "📐 <b>Maximális alapterület</b>, m²:"},
    "ask_rename": {
        "uk": "✏️ Надішліть нову назву фільтра:", "en": "✏️ Send a new name for the filter:",
        "hu": "✏️ Küldd el a szűrő új nevét:",
    },
    "renamed": {"uk": "✅ Назву змінено.", "en": "✅ Renamed.", "hu": "✅ Átnevezve."},
    "deleted": {"uk": "🗑 Фільтр видалено.", "en": "🗑 Filter deleted.", "hu": "🗑 Szűrő törölve."},
    "filter_saved": {
        "uk": "✅ <b>Фільтр збережено.</b> Нові підходящі оголошення приходитимуть сюди.",
        "en": "✅ <b>Filter saved.</b> New matching listings will be sent here.",
        "hu": "✅ <b>Szűrő elmentve.</b> Az új, megfelelő hirdetéseket ide küldöm.",
    },
    "showing_now": {
        "uk": "🏠 Зараз підходить оголошень: <b>{total}</b> (фільтр «{name}»). Ось найсвіжіші {n}:",
        "en": "🏠 <b>{total}</b> current listing(s) match «{name}». Here are the newest {n}:",
        "hu": "🏠 Most <b>{total}</b> hirdetés felel meg a(z) «{name}» szűrőnek. Íme a legfrissebb {n}:",
    },
    "showing_more": {"uk": "Показано {shown} з {total}.", "en": "Shown {shown} of {total}.", "hu": "{shown} / {total} megjelenítve."},
    "showing_all_done": {
        "uk": "Це всі поточні оголошення. 🔔 Нові надішлю, щойно з'являться.",
        "en": "That's all current listings. 🔔 New ones will be sent as soon as they appear.",
        "hu": "Ez az összes jelenlegi hirdetés. 🔔 Az újakat azonnal küldöm, amint megjelennek.",
    },
    "showing_next_info": {
        "uk": "🔔 Нові оголошення за цим фільтром надсилатиму автоматично.",
        "en": "🔔 New listings matching this filter will be sent automatically.",
        "hu": "🔔 Az új, ennek a szűrőnek megfelelő hirdetéseket automatikusan küldöm.",
    },
    "no_current": {
        "uk": (
            "🔔 Під фільтр «{name}» зараз квартир немає. Щойно на alberlet.hu з'явиться підходяща, "
            "надішлю її сюди з фото й посиланням."
        ),
        "en": (
            "🔔 No flats match «{name}» right now. As soon as a matching one appears on alberlet.hu, "
            "I'll send it here with a photo and a link."
        ),
        "hu": (
            "🔔 Most nincs a(z) «{name}» szűrőnek megfelelő lakás. Amint megjelenik egy az alberlet.hu-n, "
            "ideküldöm fotóval és linkkel."
        ),
    },
    "free_delay_note": {
        "uk": "⏳ Безкоштовний тариф: нові оголошення приходять із затримкою 2 год. Миттєво: /subscription",
        "en": "⏳ Free plan: new listings arrive with a 2-hour delay. Instant alerts: /subscription",
        "hu": "⏳ Ingyenes csomag: az új hirdetések 2 órás késéssel érkeznek. Azonnal: /subscription",
    },
    "btn_more": {"uk": "👀 Показати ще {n}", "en": "👀 Show {n} more", "hu": "👀 Még {n} mutatása"},
    "btn_show_now": {"uk": "👀 Показати підходящі", "en": "👀 Show matching listings", "hu": "👀 Megfelelő hirdetések"},
    "btn_links": {"uk": "🔗 Посилання на сайти", "en": "🔗 Links to the sites", "hu": "🔗 Linkek az oldalakhoz"},
    "links_title": {
        "uk": "🔗 <b>Пошук за фільтром «{name}»</b>\n<i>Сторінка alberlet.hu з вашою ціною, кімнатами й площею.</i>",
        "en": "🔗 <b>Search for «{name}»</b>\n<i>alberlet.hu with your price, rooms and size already set.</i>",
        "hu": "🔗 <b>Keresés: «{name}»</b>\n<i>Az alberlet.hu a te áraddal, szobaszámoddal és alapterületeddel.</i>",
    },
    "btn_open_site": {"uk": "🏠 {site} · {where}", "en": "🏠 {site} · {where}", "hu": "🏠 {site} · {where}"},
    "links_whole_city": {"uk": "весь Будапешт", "en": "all Budapest", "hu": "egész Budapest"},
    "links_note": {
        "uk": "💡 Райони на сайті не задаються: їх враховую я, коли надсилаю квартири сюди.",
        "en": "💡 Districts can't be set in the link: I apply them myself when I send flats here.",
        "hu": "💡 A kerületeket a linkben nem lehet megadni: ezeket én szűröm, amikor ide küldöm a lakásokat.",
    },
    "links_no_filters": {
        "uk": "Фільтрів поки немає. Створіть фільтр у /filters, а потім натисніть /links.",
        "en": "You have no filters yet. Create one in /filters, then use /links.",
        "hu": "Még nincs szűrőd. Hozz létre egyet a /filters-ben, aztán nyomd meg a /links-et.",
    },
    # ---- listing card
    "card_apartment": {"uk": "Квартира", "en": "Apartment", "hu": "Lakás"},
    "card_price": {
        "uk": "💰 <b>{huf} Ft</b> / міс. (~{eur} €)",
        "en": "💰 <b>{huf} Ft</b> / month (~{eur} €)",
        "hu": "💰 <b>{huf} Ft</b> / hó (~{eur} €)",
    },
    "card_price_unknown": {"uk": "💰 Ціна за запитом", "en": "💰 Price on request", "hu": "💰 Ár megegyezés szerint"},
    "card_district": {"uk": "📍 {d} район", "en": "📍 District {d}", "hu": "📍 {d}. kerület"},
    "card_district_unknown": {"uk": "📍 Район не вказано", "en": "📍 District not specified", "hu": "📍 Kerület nincs megadva"},
    "card_rooms": {"uk": "🚪 {r} кімн.", "en": "🚪 {r} room(s)", "hu": "🚪 {r} szoba"},
    "card_half": {"uk": " + {h} пів", "en": " + {h} half", "hu": " + {h} félszoba"},
    "card_area": {"uk": "📐 {a} м²", "en": "📐 {a} m²", "hu": "📐 {a} m²"},
    "card_furnished": {"uk": "🛋 з меблями", "en": "🛋 furnished", "hu": "🛋 bútorozott"},
    "card_unfurnished": {"uk": "🛋 без меблів", "en": "🛋 unfurnished", "hu": "🛋 bútorozatlan"},
    "card_pets": {"uk": "🐾 можна з тваринами", "en": "🐾 pets allowed", "hu": "🐾 állat hozható"},
    "card_no_pets": {"uk": "🐾 без тварин", "en": "🐾 no pets", "hu": "🐾 állat nem hozható"},
    "card_published": {"uk": "🕒 Опубліковано {dt}", "en": "🕒 Published {dt}", "hu": "🕒 Feltöltve: {dt}"},
    "card_found": {"uk": "🕒 Знайдено {dt}", "en": "🕒 Found {dt}", "hu": "🕒 Megtalálva: {dt}"},
    "card_source": {"uk": "🌐 {src} · фільтр «{f}»", "en": "🌐 {src} · filter «{f}»", "hu": "🌐 {src} · szűrő: «{f}»"},
    "btn_open": {"uk": "🔗 Відкрити оголошення", "en": "🔗 Open listing", "hu": "🔗 Hirdetés megnyitása"},
    "btn_fav": {"uk": "⭐ Зберегти", "en": "⭐ Save", "hu": "⭐ Mentés"},
    "btn_unfav": {"uk": "✖️ Прибрати зі збережених", "en": "✖️ Remove from saved", "hu": "✖️ Törlés a mentettek közül"},
    "btn_hide": {"uk": "🙈 Сховати схожі", "en": "🙈 Hide similar", "hu": "🙈 Hasonlók elrejtése"},
    "fav_added": {"uk": "⭐ Збережено", "en": "⭐ Saved to favorites", "hu": "⭐ Elmentve"},
    "fav_removed": {"uk": "Прибрано зі збережених", "en": "Removed from favorites", "hu": "Törölve a mentettek közül"},
    "hidden": {
        "uk": "🙈 Добре, схожі оголошення (той самий район і кімнати, близькі ціна й площа) буде сховано.",
        "en": "🙈 OK, similar listings (same district and rooms, similar price and size) will be hidden.",
        "hu": (
            "🙈 Rendben, a hasonló hirdetéseket (ugyanaz a kerület és szobaszám, hasonló ár és alapterület) "
            "elrejtem."
        ),
    },
    "favorites_title": {"uk": "⭐ <b>Збережене</b> ({n})", "en": "⭐ <b>Favorites</b> ({n})", "hu": "⭐ <b>Mentett hirdetések</b> ({n})"},
    "favorites_empty": {
        "uk": "⭐ Збережених оголошень поки немає. Натисніть «❤️ Save» під будь-яким оголошенням.",
        "en": "⭐ No saved listings yet. Tap «❤️ Save» under any alert.",
        "hu": "⭐ Még nincs mentett hirdetésed. Koppints a «❤️ Save» gombra bármelyik hirdetés alatt.",
    },
    # ---- settings
    "settings_title": {
        "uk": (
            "⚙️ <b>Налаштування</b>\n\n🌐 Мова: {language}\n🌙 Нічний режим (23:00–08:00 за Будапештом): {night}\n"
            "🔔 Сповіщення: {pause}"
        ),
        "en": (
            "⚙️ <b>Settings</b>\n\n🌐 Language: {language}\n🌙 Night mode (23:00–08:00 Budapest): {night}\n"
            "🔔 Notifications: {pause}"
        ),
        "hu": (
            "⚙️ <b>Beállítások</b>\n\n"
            "🌐 Nyelv: {language}\n"
            "🌙 Éjszakai mód (23:00–08:00 budapesti idő): {night}\n"
            "🔔 Értesítések: {pause}"
        ),
    },
    "on": {"uk": "увімк.", "en": "on", "hu": "be"},
    "off": {"uk": "вимк.", "en": "off", "hu": "ki"},
    "active": {"uk": "увімкнені", "en": "active", "hu": "bekapcsolva"},
    "paused": {"uk": "на паузі", "en": "paused", "hu": "szüneteltetve"},
    "btn_lang": {"uk": "🌐 Мова: {language}", "en": "🌐 Language: {language}", "hu": "🌐 Nyelv: {language}"},
    "btn_night": {"uk": "🌙 Нічний режим: {v}", "en": "🌙 Night mode: {v}", "hu": "🌙 Éjszakai mód: {v}"},
    "btn_pause": {"uk": "⏸ Призупинити сповіщення", "en": "⏸ Pause notifications", "hu": "⏸ Értesítések szüneteltetése"},
    "btn_resume": {"uk": "▶️ Відновити сповіщення", "en": "▶️ Resume notifications", "hu": "▶️ Értesítések folytatása"},
    "lang_set": {"uk": "✅ Мова: українська", "en": "✅ Language: English", "hu": "✅ Nyelv: magyar"},
    # ---- subscription
    "sub_disabled": {
        "uk": (
            "🎉 <b>Зараз BudaFlats безкоштовний.</b>\n\n"
            "Усі функції доступні всім: миттєві сповіщення і до {max} фільтрів. Платити нічого не потрібно."
        ),
        "en": (
            "🎉 <b>BudaFlats is free right now.</b>\n\n"
            "All features are available to everyone: instant alerts and up to {max} filters. Nothing to pay."
        ),
        "hu": (
            "🎉 <b>A BudaFlats most ingyenes.</b>\n\n"
            "Minden funkció mindenkinek elérhető: azonnali értesítések és legfeljebb {max} szűrő. Nem kell "
            "fizetni semmit."
        ),
    },
    "sub_disabled_short": {
        "uk": "🎉 Зараз усе безкоштовно, оплата не потрібна.",
        "en": "🎉 Everything is free right now, no payment needed.",
        "hu": "🎉 Most minden ingyenes, nem kell fizetni.",
    },
    "sub_trial": {
        "uk": "🎁 <b>Пробний період</b> — усі функції до {until}.",
        "en": "🎁 <b>Free trial</b> — all features until {until}.",
        "hu": "🎁 <b>Próbaidőszak</b> — minden funkció eddig: {until}.",
    },
    "sub_premium": {"uk": "💎 <b>Преміум</b> до {until}.", "en": "💎 <b>Premium</b> until {until}.", "hu": "💎 <b>Prémium</b> eddig: {until}."},
    "sub_autorenew_on": {
        "uk": "🔄 Щомісячне автопродовження увімкнено.", "en": "🔄 Monthly auto-renewal is on.",
        "hu": "🔄 A havi automatikus megújítás be van kapcsolva.",
    },
    "sub_autorenew_off": {"uk": "Автопродовження вимкнено.", "en": "Auto-renewal is off.", "hu": "Az automatikus megújítás ki van kapcsolva."},
    "sub_free": {
        "uk": "🆓 <b>Безкоштовний тариф</b>: сповіщення із затримкою 2 год, 1 фільтр.",
        "en": "🆓 <b>Free plan</b>: alerts arrive with a 2-hour delay, 1 filter.",
        "hu": "🆓 <b>Ingyenes csomag</b>: értesítés 2 órás késéssel, 1 szűrő.",
    },
    "sub_offer": {
        "uk": (
            "\n\n<b>Преміум</b>: миттєві сповіщення (за кілька хвилин після публікації), до {max} фільтрів.\n"
            "• Тиждень — {w} ⭐ (разово)\n• Місяць — {m} ⭐ (продовжується автоматично, можна скасувати)"
        ),
        "en": (
            "\n\n<b>Premium</b>: instant alerts (a few minutes after publication), up to {max} filters.\n"
            "• Week — {w} ⭐ (one-time)\n• Month — {m} ⭐ (renews automatically, cancel any time)"
        ),
        "hu": (
            "\n\n"
            "<b>Prémium</b>: azonnali értesítések (pár perccel a feltöltés után), legfeljebb {max} szűrő.\n"
            "• Egy hét — {w} ⭐ (egyszeri)\n"
            "• Egy hónap — {m} ⭐ (automatikusan megújul, bármikor lemondható)"
        ),
    },
    "btn_buy_week": {"uk": "Тиждень — {n} ⭐", "en": "Week — {n} ⭐", "hu": "Egy hét — {n} ⭐"},
    "btn_buy_month": {"uk": "Місяць — {n} ⭐ 🔄", "en": "Month — {n} ⭐ 🔄", "hu": "Egy hónap — {n} ⭐ 🔄"},
    "btn_cancel_renew": {"uk": "Скасувати автопродовження", "en": "Cancel auto-renewal", "hu": "Automatikus megújítás lemondása"},
    "btn_resume_renew": {"uk": "Відновити автопродовження", "en": "Resume auto-renewal", "hu": "Automatikus megújítás visszakapcsolása"},
    "invoice_week_title": {
        "uk": "BudaFlats Преміум — 1 тиждень", "en": "BudaFlats Premium — 1 week", "hu": "BudaFlats Prémium — 1 hét",
    },
    "invoice_month_title": {
        "uk": "BudaFlats Преміум — 1 місяць", "en": "BudaFlats Premium — 1 month", "hu": "BudaFlats Prémium — 1 hónap",
    },
    "invoice_desc": {
        "uk": "Миттєві сповіщення про оренду в Будапешті і до {max} фільтрів.",
        "en": "Instant rental alerts in Budapest and up to {max} filters.",
        "hu": "Azonnali albérlet-értesítések Budapesten és legfeljebb {max} szűrő.",
    },
    "month_link": {
        "uk": "Натисніть кнопку, щоб оформити підписку на місяць. Вона продовжується автоматично кожні 30 днів.",
        "en": "Tap the button to subscribe for a month. It renews automatically every 30 days.",
        "hu": "Koppints a gombra a havi előfizetéshez. 30 naponta automatikusan megújul.",
    },
    "btn_pay": {"uk": "Сплатити {n} ⭐", "en": "Pay {n} ⭐", "hu": "Fizetés: {n} ⭐"},
    "paid": {
        "uk": "💎 Дякую! Преміум активний до {until}.",
        "en": "💎 Thank you! Premium is active until {until}.",
        "hu": "💎 Köszönöm! A Prémium aktív eddig: {until}.",
    },
    "renewed": {
        "uk": "🔄 Підписку продовжено. Преміум до {until}.",
        "en": "🔄 Subscription renewed. Premium until {until}.",
        "hu": "🔄 Előfizetés megújítva. Prémium eddig: {until}.",
    },
    "renew_canceled": {
        "uk": "Автопродовження скасовано. Преміум діє до {until}.",
        "en": "Auto-renewal canceled. Premium stays active until {until}.",
        "hu": "Automatikus megújítás lemondva. A Prémium eddig marad aktív: {until}.",
    },
    "renew_resumed": {"uk": "🔄 Автопродовження відновлено.", "en": "🔄 Auto-renewal resumed.", "hu": "🔄 Automatikus megújítás visszakapcsolva."},
    "renew_error": {
        "uk": "Не вдалося змінити автопродовження, спробуйте пізніше або напишіть у /paysupport.",
        "en": "Could not change auto-renewal, please try again later or use /paysupport.",
        "hu": "Nem sikerült módosítani az automatikus megújítást, próbáld később, vagy írj a /paysupport-ba.",
    },
    "expired": {
        "uk": (
            "⌛ Преміум закінчився. Тепер у вас безкоштовний тариф: сповіщення із затримкою 2 год "
            "і лише 1 активний фільтр. Продовжити: /subscription"
        ),
        "en": (
            "⌛ Your premium has ended. You are on the free plan now: alerts come with a 2-hour delay "
            "and only 1 filter is active. Renew: /subscription"
        ),
        "hu": (
            "⌛ Lejárt a Prémiumod. Most az ingyenes csomagot használod: az értesítések 2 órás késéssel "
            "jönnek, és csak 1 szűrő aktív. Megújítás: /subscription"
        ),
    },
    "trial_ended": {
        "uk": (
            "⌛ Пробний період закінчився. Сповіщення тепер приходять із затримкою 2 год, працює 1 фільтр.\n"
            "Миттєві сповіщення — з Преміумом: /subscription"
        ),
        "en": (
            "⌛ Your free trial has ended. Alerts now come with a 2-hour delay and only 1 filter is active.\n"
            "Get instant alerts with Premium: /subscription"
        ),
        "hu": (
            "⌛ Véget ért a próbaidőszak. Az értesítések mostantól 2 órás késéssel jönnek, 1 szűrő működik.\n"
            "Azonnali értesítések Prémiummal: /subscription"
        ),
    },
    "expires_soon": {
        "uk": "⏰ Преміум закінчиться {until}. Продовжте, щоб отримувати сповіщення миттєво: /subscription",
        "en": "⏰ Premium ends on {until}. Renew to keep instant alerts: /subscription",
        "hu": (
            "⏰ A Prémium ekkor jár le: {until}. Újítsd meg, hogy továbbra is azonnal kapd az értesítéseket: "
            "/subscription"
        ),
    },
    "paysupport": {
        "uk": "💬 Питання щодо оплати чи повернення: напишіть одним повідомленням сюди, я передам адміну.",
        "en": (
            "💬 Payment questions or refunds: write your question in one message right here, "
            "it will be forwarded to the admin."
        ),
        "hu": (
            "💬 Kérdésed van a fizetésről vagy visszatérítésről? Írd meg ide egy üzenetben, továbbítom az "
            "adminnak."
        ),
    },
    "paysupport_sent": {"uk": "✅ Надіслано в підтримку.", "en": "✅ Sent to support.", "hu": "✅ Elküldve az ügyfélszolgálatnak."},
    # ---- admin service messages (only the admin sees these)
    "admin_parser_blocked": {
        "uk": _ADMIN["uk"] + (
            "Сайт <b>{src}</b> блокує автоматичні запити (anti-bot захист), тому нових квартир з нього зараз немає. "
            "Остання успішна перевірка: {last}. Якщо {src} запрацює, я напишу."
        ),
        "en": _ADMIN["en"] + (
            "Source <b>{src}</b> blocks automated visitors (anti-bot protection), so no new flats come from it now. "
            "Last successful check: {last}. I'll write again if {src} starts working."
        ),
        "hu": _ADMIN["hu"] + (
            "A(z) <b>{src}</b> oldal blokkolja az automatikus lekéréseket (anti-bot védelem), ezért most "
            "nem jönnek onnan új lakások. Utolsó sikeres ellenőrzés: {last}. Ha a(z) {src} újra működik, "
            "szólok."
        ),
    },
    "admin_parser_layout": {
        "uk": _ADMIN["uk"] + (
            "Сайт <b>{src}</b> відкрився, але оголошення прочитати не вдалося: найімовірніше, сайт "
            "змінив верстку і парсер треба оновити. Остання успішна перевірка: {last}."
        ),
        "en": _ADMIN["en"] + (
            "Source <b>{src}</b> opened, but no listings could be read: the site layout has probably "
            "changed and the parser needs an update. Last successful check: {last}."
        ),
        "hu": _ADMIN["hu"] + (
            "A(z) <b>{src}</b> oldal megnyílt, de a hirdetéseket nem sikerült beolvasni: valószínűleg "
            "megváltozott az oldal felépítése, és frissíteni kell a parsert. Utolsó sikeres ellenőrzés: "
            "{last}."
        ),
    },
    "admin_parser_error": {
        "uk": _ADMIN["uk"] + (
            "Сайт <b>{src}</b> кілька разів поспіль не відповідає або видає помилку. "
            "Остання успішна перевірка: {last}."
        ),
        "en": _ADMIN["en"] + (
            "Source <b>{src}</b> fails several times in a row (site unavailable or an error). "
            "Last successful check: {last}."
        ),
        "hu": _ADMIN["hu"] + (
            "A(z) <b>{src}</b> oldal többször egymás után nem válaszol, vagy hibát ad. Utolsó sikeres "
            "ellenőrzés: {last}."
        ),
    },
    "admin_parser_ok": {
        "uk": "✅ Сайт <b>{src}</b> знову працює (знайдено оголошень: {n}).",
        "en": "✅ Source <b>{src}</b> works again ({n} listings found).",
        "hu": "✅ A(z) <b>{src}</b> oldal újra működik ({n} hirdetés található).",
    },
    "admin_never": {"uk": "жодного разу", "en": "never", "hu": "még soha"},
    # ---- "come back" reminder (sent every 3-4 hours without activity, see app/services/nudge.py)
    "btn_nudge": {"uk": "🏠 Показати квартири", "en": "🏠 Show me flats", "hu": "🏠 Mutasd a lakásokat"},
    "nudge_no_filters": {
        "uk": "Спершу створімо фільтр — і я почну полювати на квартири для вас 🏹",
        "en": "First let's create a filter, and I'll start hunting flats for you 🏹",
        "hu": "Először hozzunk létre egy szűrőt, és már indul is a lakásvadászat 🏹",
    },
    "unknown": {
        "uk": "🤔 Не зрозумів. Список команд: /help",
        "en": "🤔 I didn't get that. Commands: /help",
        "hu": "🤔 Ezt nem értettem. Parancsok: /help",
    },
}

# "Come back" reminders: one is picked at random each time
NUDGES: dict[str, list[str]] = {
    "uk": [
        "👀 Гей, не забувай про мене! Поки ти гортаєш стрічку, хтось уже бронює перегляд квартири мрії. Зазирни 👉",
        "🔥 Будапешт не спить, оренда теж! Нові квартири з'являються щогодини — глянь, може, твоя вже тут 🏡",
        "🏃‍♂️ Найкращі квартири зникають за лічені години. Я тримаю руку на пульсі — заходь, перевіримо разом!",
        "😎 Квартира мрії сама себе не знайде… хоча зі мною — майже! Тисни кнопку й дивись, що новенького 👇",
        "🚀 Твій особистий мисливець за квартирами на зв'язку! Свіжі варіанти вже чекають — не проґав 😉",
        "🍕 Перерва на каву? Ідеальний момент глянути нові квартири в Будапешті ☕️🏠",
        "💌 Я сумую! Заходь, у мене для тебе свіжі квартири, поки їх не розібрали 🏃‍♀️💨",
    ],
    "en": [
        "👀 Hey, don't forget about me! While you scroll, someone is booking a viewing of your dream flat. Take a look 👉",
        "🔥 Budapest never sleeps, and neither do rentals! New flats pop up every hour. Maybe yours is already here 🏡",
        "🏃‍♂️ The best flats are gone in hours. I'm keeping an eye out, so come check with me!",
        "😎 Your dream flat won't find itself… well, with me it almost will! Tap the button and see what's new 👇",
        "🚀 Your personal flat hunter reporting in! Fresh options are waiting. Don't miss out 😉",
        "🍕 Coffee break? Perfect moment to check the new flats in Budapest ☕️🏠",
        "💌 I miss you! Pop in, I've got fresh flats for you before someone else grabs them 🏃‍♀️💨",
    ],
    "hu": [
        "👀 Hé, ne feledkezz meg rólam! Amíg te görgetsz, valaki már megtekintést foglal az álomlakásodra. Nézz be 👉",
        "🔥 Budapest sosem alszik, és az albérletpiac sem! Óránként jönnek az új lakások, lehet, hogy a tiéd már itt van 🏡",
        "🏃‍♂️ A legjobb lakások pár óra alatt elkelnek. Én figyelek, gyere, nézzük meg együtt!",
        "😎 Az álomlakás nem talál meg magától… velem viszont szinte igen! Nyomd meg a gombot, és nézd, mi új 👇",
        "🚀 Itt a személyes lakásvadászod! Friss ajánlatok várnak rád, ne maradj le 😉",
        "🍕 Kávészünet? Tökéletes pillanat, hogy megnézd az új budapesti lakásokat ☕️🏠",
        "💌 Hiányzol! Ugorj be, friss lakásaim vannak neked, mielőtt valaki más lecsapja őket 🏃‍♀️💨",
    ],
}

from app.bot.i18n_extra import EXTRA  # noqa: E402  (texts of the newer features)

TEXTS.update(EXTRA)


def t(lang: str | None, key: str, **kwargs) -> str:
    lang = lang if lang in LANGS else "en"
    entry = TEXTS.get(key)
    if entry is None:
        return key
    text = entry.get(lang) or entry["en"]
    return text.format(**kwargs) if kwargs else text
