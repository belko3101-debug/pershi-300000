"""UI texts in Ukrainian, English and Russian. Usage: t(lang, "key", **kwargs).

A missing translation falls back to English.
"""
from __future__ import annotations

LANGS = ("uk", "en", "ru")
LANG_NAMES = {"uk": "🇺🇦 Українська", "en": "🇬🇧 English", "ru": "🇷🇺 Русский"}

_ADMIN = {
    "uk": "🛠 <b>Службове повідомлення для адміна</b> (це не оголошення)\n\n",
    "en": "🛠 <b>Service message for the admin</b> (not a listing)\n\n",
    "ru": "🛠 <b>Служебное сообщение для админа</b> (это не объявление)\n\n",
}

TEXTS: dict[str, dict[str, str]] = {
    "choose_lang": {
        "uk": "🌐 Оберіть мову · Choose your language · Выберите язык",
        "en": "🌐 Оберіть мову · Choose your language · Выберите язык",
        "ru": "🌐 Оберіть мову · Choose your language · Выберите язык",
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
        "ru": (
            "🏡 <b>Добро пожаловать в BudaFlats!</b>\n\n"
            "Я помогаю найти квартиру в аренду в Будапеште:\n"
            "🔎 каждые несколько минут просматриваю новые квартиры на alberlet.hu\n"
            "📸 присылаю каждую, что подходит под ваш фильтр: фото, цена, район\n"
            "🔗 одно нажатие — и вы на странице именно этой квартиры\n"
            "{extra}\n"
            "Начнём с фильтра: районы, цена, комнаты, площадь 👇"
        ),
    },
    "welcome_free": {
        "uk": "\n🎉 Зараз усе <b>безкоштовно</b>.\n",
        "en": "\n🎉 Everything is <b>free</b> right now.\n",
        "ru": "\n🎉 Сейчас всё <b>бесплатно</b>.\n",
    },
    "welcome_trial": {
        "uk": "\n🎁 У вас <b>{days} дн. безкоштовного пробного періоду</b> з усіма функціями.\n",
        "en": "\n🎁 You have a <b>{days}-day free trial</b> with all features.\n",
        "ru": "\n🎁 У вас <b>бесплатный пробный период {days} дн.</b> со всеми функциями.\n",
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
        "ru": (
            "👋 <b>С возвращением!</b>\n\n"
            "🔗 /links — ссылки на подходящие квартиры\n"
            "🔎 /filters — ваши фильтры\n"
            "❓ /help — все команды"
        ),
    },
    "btn_create_filter": {"uk": "➕ Створити фільтр", "en": "➕ Create filter", "ru": "➕ Создать фильтр"},
    "help": {
        "uk": (
            "🏡 <b>BudaFlats</b> — пошук квартир в оренду в Будапешті\n\n"
            "🔗 /links — пошук на alberlet.hu з вашим фільтром\n"
            "🔎 /filters — ваші фільтри\n"
            "⭐ /favorites — збережені оголошення\n"
            "⚙️ /settings — мова, нічний режим, пауза\n"
            "{plans}"
            "❓ /help — ця довідка\n\n"
            "Оголошення беру з alberlet.hu, перевіряю кожні {interval} хв."
        ),
        "en": (
            "🏡 <b>BudaFlats</b> — rental flat search in Budapest\n\n"
            "🔗 /links — alberlet.hu search with your filter\n"
            "🔎 /filters — your filters\n"
            "⭐ /favorites — saved listings\n"
            "⚙️ /settings — language, night mode, pause\n"
            "{plans}"
            "❓ /help — this message\n\n"
            "Listings come from alberlet.hu, checked every {interval} min."
        ),
        "ru": (
            "🏡 <b>BudaFlats</b> — поиск квартир в аренду в Будапеште\n\n"
            "🔗 /links — поиск на alberlet.hu с вашим фильтром\n"
            "🔎 /filters — ваши фильтры\n"
            "⭐ /favorites — избранное\n"
            "⚙️ /settings — язык, ночной режим, пауза\n"
            "{plans}"
            "❓ /help — эта справка\n\n"
            "Объявления беру с alberlet.hu, проверка каждые {interval} мин."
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
        "ru": (
            "💎 /subscription — тариф и оплата\n"
            "💬 /paysupport — вопросы по оплате\n"
            "<i>Бесплатно: уведомления с задержкой 2 часа, 1 фильтр. "
            "Премиум: мгновенно и до {max_filters} фильтров.</i>\n"
        ),
    },
    # ---- filters
    "filters_title": {"uk": "🔎 <b>Ваші фільтри</b>", "en": "🔎 <b>Your filters</b>", "ru": "🔎 <b>Ваши фильтры</b>"},
    "filters_empty": {
        "uk": "Фільтрів поки немає. Створіть перший: це займе хвилину 👇",
        "en": "You have no filters yet. Create the first one, it takes a minute 👇",
        "ru": "Фильтров пока нет. Создайте первый, это займёт минуту 👇",
    },
    "filters_free_note": {
        "uk": "ℹ️ Безкоштовний тариф: працює лише перший фільтр ({name}). /subscription",
        "en": "ℹ️ Free plan: only the first filter ({name}) is used. /subscription",
        "ru": "ℹ️ Бесплатный тариф: работает только первый фильтр ({name}). /subscription",
    },
    "filter_limit": {
        "uk": "🔒 Ваш тариф дозволяє фільтрів: {n}. З Преміумом — до {max}: /subscription",
        "en": "🔒 Your plan allows {n} filter(s). Get Premium for up to {max} filters: /subscription",
        "ru": "🔒 На вашем тарифе доступно фильтров: {n}. С Премиумом — до {max}: /subscription",
    },
    "filter_limit_free": {
        "uk": "🔒 Можна мати до {n} фільтрів. Видаліть непотрібний, щоб створити новий.",
        "en": "🔒 You can have up to {n} filters. Delete one you don't need to create a new one.",
        "ru": "🔒 Можно иметь до {n} фильтров. Удалите ненужный, чтобы создать новый.",
    },
    "filter_default_name": {"uk": "Фільтр {n}", "en": "Filter {n}", "ru": "Фильтр {n}"},
    "filter_edit_title": {
        "uk": "⚙️ <b>{name}</b>{state}\n\n{summary}\n\n<i>Натисніть кнопку, щоб змінити параметр.</i>",
        "en": "⚙️ <b>{name}</b>{state}\n\n{summary}\n\n<i>Tap a button to change a parameter.</i>",
        "ru": "⚙️ <b>{name}</b>{state}\n\n{summary}\n\n<i>Нажмите кнопку, чтобы изменить параметр.</i>",
    },
    "state_paused": {"uk": " (вимкнено)", "en": " (off)", "ru": " (выкл.)"},
    "sum_districts": {"uk": "📍 Райони: <b>{v}</b>", "en": "📍 Districts: <b>{v}</b>", "ru": "📍 Районы: <b>{v}</b>"},
    "sum_price": {"uk": "💰 Ціна: <b>{v}</b>", "en": "💰 Price: <b>{v}</b>", "ru": "💰 Цена: <b>{v}</b>"},
    "sum_rooms": {"uk": "🚪 Кімнати: <b>{v}</b>", "en": "🚪 Rooms: <b>{v}</b>", "ru": "🚪 Комнаты: <b>{v}</b>"},
    "sum_area": {"uk": "📐 Площа: <b>{v}</b>", "en": "📐 Size: <b>{v}</b>", "ru": "📐 Площадь: <b>{v}</b>"},
    "sum_furnished": {"uk": "🛋 З меблями: <b>{v}</b>", "en": "🛋 Furnished: <b>{v}</b>", "ru": "🛋 С мебелью: <b>{v}</b>"},
    "sum_pets": {
        "uk": "🐾 З тваринами: <b>{v}</b>", "en": "🐾 Pets allowed: <b>{v}</b>", "ru": "🐾 Можно с животными: <b>{v}</b>",
    },
    "any": {"uk": "не важливо", "en": "any", "ru": "любые"},
    "yes": {"uk": "так", "en": "yes", "ru": "да"},
    "no": {"uk": "ні", "en": "no", "ru": "нет"},
    "required": {"uk": "обов'язково", "en": "required", "ru": "обязательно"},
    "from": {"uk": "від", "en": "from", "ru": "от"},
    "to": {"uk": "до", "en": "to", "ru": "до"},
    "btn_districts": {"uk": "📍 Райони", "en": "📍 Districts", "ru": "📍 Районы"},
    "btn_price": {"uk": "💰 Ціна", "en": "💰 Price", "ru": "💰 Цена"},
    "btn_rooms": {"uk": "🚪 Кімнати", "en": "🚪 Rooms", "ru": "🚪 Комнаты"},
    "btn_area": {"uk": "📐 Площа", "en": "📐 Size", "ru": "📐 Площадь"},
    "btn_furnished": {"uk": "🛋 Меблі: {v}", "en": "🛋 Furnished: {v}", "ru": "🛋 Мебель: {v}"},
    "btn_pets": {"uk": "🐾 Тварини: {v}", "en": "🐾 Pets: {v}", "ru": "🐾 Животные: {v}"},
    "btn_toggle_on": {"uk": "▶️ Увімкнути", "en": "▶️ Turn on", "ru": "▶️ Включить"},
    "btn_toggle_off": {"uk": "⏸ Вимкнути", "en": "⏸ Turn off", "ru": "⏸ Выключить"},
    "btn_rename": {"uk": "✏️ Назва", "en": "✏️ Rename", "ru": "✏️ Название"},
    "btn_delete": {"uk": "🗑 Видалити", "en": "🗑 Delete", "ru": "🗑 Удалить"},
    "btn_done": {"uk": "✅ Готово", "en": "✅ Done", "ru": "✅ Готово"},
    "btn_back": {"uk": "⬅️ Назад", "en": "⬅️ Back", "ru": "⬅️ Назад"},
    "btn_all": {"uk": "🗺 Весь Будапешт", "en": "🗺 All Budapest", "ru": "🗺 Весь Будапешт"},
    "btn_clear": {"uk": "Скинути", "en": "Clear", "ru": "Сбросить"},
    "btn_no_limit": {"uk": "♾ Без обмеження", "en": "♾ No limit", "ru": "♾ Без ограничения"},
    "pick_districts": {
        "uk": "📍 <b>Оберіть райони</b>\nНатискання вмикає або вимикає район. Нічого не вибрано = весь Будапешт.",
        "en": "📍 <b>Select districts</b>\nTap to toggle. None selected = all Budapest.",
        "ru": "📍 <b>Выберите районы</b>\nНажатие включает или выключает район. Ничего не выбрано = весь Будапешт.",
    },
    "pick_rooms": {"uk": "🚪 <b>Скільки кімнат?</b>", "en": "🚪 <b>How many rooms?</b>", "ru": "🚪 <b>Сколько комнат?</b>"},
    "pick_currency": {"uk": "💰 <b>Валюта ціни:</b>", "en": "💰 <b>Price currency:</b>", "ru": "💰 <b>Валюта цены:</b>"},
    "pick_price_min": {
        "uk": "💰 <b>Мінімальна ціна</b> ({cur}) на місяць:",
        "en": "💰 <b>Minimum price</b> ({cur}) per month:",
        "ru": "💰 <b>Минимальная цена</b> ({cur}) в месяц:",
    },
    "pick_price_max": {
        "uk": "💰 <b>Максимальна ціна</b> ({cur}) на місяць:",
        "en": "💰 <b>Maximum price</b> ({cur}) per month:",
        "ru": "💰 <b>Максимальная цена</b> ({cur}) в месяц:",
    },
    "pick_area_min": {"uk": "📐 <b>Мінімальна площа</b>, м²:", "en": "📐 <b>Minimum size</b>, m²:", "ru": "📐 <b>Минимальная площадь</b>, м²:"},
    "pick_area_max": {"uk": "📐 <b>Максимальна площа</b>, м²:", "en": "📐 <b>Maximum size</b>, m²:", "ru": "📐 <b>Максимальная площадь</b>, м²:"},
    "ask_rename": {
        "uk": "✏️ Надішліть нову назву фільтра:", "en": "✏️ Send a new name for the filter:",
        "ru": "✏️ Пришлите новое название фильтра:",
    },
    "renamed": {"uk": "✅ Назву змінено.", "en": "✅ Renamed.", "ru": "✅ Переименовано."},
    "deleted": {"uk": "🗑 Фільтр видалено.", "en": "🗑 Filter deleted.", "ru": "🗑 Фильтр удалён."},
    "filter_saved": {
        "uk": "✅ <b>Фільтр збережено.</b> Нові підходящі оголошення приходитимуть сюди.",
        "en": "✅ <b>Filter saved.</b> New matching listings will be sent here.",
        "ru": "✅ <b>Фильтр сохранён.</b> Новые подходящие объявления будут приходить сюда.",
    },
    "showing_now": {
        "uk": "🏠 Зараз підходить оголошень: <b>{total}</b> (фільтр «{name}»). Ось найсвіжіші {n}:",
        "en": "🏠 <b>{total}</b> current listing(s) match «{name}». Here are the newest {n}:",
        "ru": "🏠 Сейчас подходит объявлений: <b>{total}</b> (фильтр «{name}»). Вот самые свежие {n}:",
    },
    "showing_more": {"uk": "Показано {shown} з {total}.", "en": "Shown {shown} of {total}.", "ru": "Показано {shown} из {total}."},
    "showing_all_done": {
        "uk": "Це всі поточні оголошення. 🔔 Нові надішлю, щойно з'являться.",
        "en": "That's all current listings. 🔔 New ones will be sent as soon as they appear.",
        "ru": "Это все текущие объявления. 🔔 Новые пришлю, как только они появятся.",
    },
    "showing_next_info": {
        "uk": "🔔 Нові оголошення за цим фільтром надсилатиму автоматично.",
        "en": "🔔 New listings matching this filter will be sent automatically.",
        "ru": "🔔 Новые объявления по этому фильтру буду присылать автоматически.",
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
        "ru": (
            "🔔 Под фильтр «{name}» сейчас квартир нет. Как только на alberlet.hu появится подходящая, "
            "пришлю её сюда с фото и ссылкой."
        ),
    },
    "free_delay_note": {
        "uk": "⏳ Безкоштовний тариф: нові оголошення приходять із затримкою 2 год. Миттєво: /subscription",
        "en": "⏳ Free plan: new listings arrive with a 2-hour delay. Instant alerts: /subscription",
        "ru": "⏳ Бесплатный тариф: новые объявления приходят с задержкой 2 часа. Мгновенно: /subscription",
    },
    "btn_more": {"uk": "👀 Показати ще {n}", "en": "👀 Show {n} more", "ru": "👀 Показать ещё {n}"},
    "btn_show_now": {"uk": "👀 Показати підходящі", "en": "👀 Show matching listings", "ru": "👀 Показать подходящие"},
    "btn_links": {"uk": "🔗 Посилання на сайти", "en": "🔗 Links to the sites", "ru": "🔗 Ссылки на сайты"},
    "links_title": {
        "uk": "🔗 <b>Пошук за фільтром «{name}»</b>\n<i>Сторінка alberlet.hu з вашою ціною, кімнатами й площею.</i>",
        "en": "🔗 <b>Search for «{name}»</b>\n<i>alberlet.hu with your price, rooms and size already set.</i>",
        "ru": "🔗 <b>Поиск по фильтру «{name}»</b>\n<i>Страница alberlet.hu с вашей ценой, комнатами и площадью.</i>",
    },
    "btn_open_site": {"uk": "🏠 {site} · {where}", "en": "🏠 {site} · {where}", "ru": "🏠 {site} · {where}"},
    "links_whole_city": {"uk": "весь Будапешт", "en": "all Budapest", "ru": "весь Будапешт"},
    "links_note": {
        "uk": "💡 Райони на сайті не задаються: їх враховую я, коли надсилаю квартири сюди.",
        "en": "💡 Districts can't be set in the link: I apply them myself when I send flats here.",
        "ru": "💡 Районы на сайте не задаются: их учитываю я, когда присылаю квартиры сюда.",
    },
    "links_no_filters": {
        "uk": "Фільтрів поки немає. Створіть фільтр у /filters, а потім натисніть /links.",
        "en": "You have no filters yet. Create one in /filters, then use /links.",
        "ru": "У вас пока нет фильтров. Создайте фильтр в /filters, потом нажмите /links.",
    },
    # ---- listing card
    "card_apartment": {"uk": "Квартира", "en": "Apartment", "ru": "Квартира"},
    "card_price": {
        "uk": "💰 <b>{huf} Ft</b> / міс. (~{eur} €)",
        "en": "💰 <b>{huf} Ft</b> / month (~{eur} €)",
        "ru": "💰 <b>{huf} Ft</b> / мес. (~{eur} €)",
    },
    "card_price_unknown": {"uk": "💰 Ціна за запитом", "en": "💰 Price on request", "ru": "💰 Цена по запросу"},
    "card_district": {"uk": "📍 {d} район", "en": "📍 District {d}", "ru": "📍 {d} район"},
    "card_district_unknown": {"uk": "📍 Район не вказано", "en": "📍 District not specified", "ru": "📍 Район не указан"},
    "card_rooms": {"uk": "🚪 {r} кімн.", "en": "🚪 {r} room(s)", "ru": "🚪 {r} комн."},
    "card_half": {"uk": " + {h} пів", "en": " + {h} half", "ru": " + {h} полу"},
    "card_area": {"uk": "📐 {a} м²", "en": "📐 {a} m²", "ru": "📐 {a} м²"},
    "card_furnished": {"uk": "🛋 з меблями", "en": "🛋 furnished", "ru": "🛋 с мебелью"},
    "card_unfurnished": {"uk": "🛋 без меблів", "en": "🛋 unfurnished", "ru": "🛋 без мебели"},
    "card_pets": {"uk": "🐾 можна з тваринами", "en": "🐾 pets allowed", "ru": "🐾 можно с животными"},
    "card_no_pets": {"uk": "🐾 без тварин", "en": "🐾 no pets", "ru": "🐾 без животных"},
    "card_published": {"uk": "🕒 Опубліковано {dt}", "en": "🕒 Published {dt}", "ru": "🕒 Опубликовано {dt}"},
    "card_found": {"uk": "🕒 Знайдено {dt}", "en": "🕒 Found {dt}", "ru": "🕒 Найдено {dt}"},
    "card_source": {"uk": "🌐 {src} · фільтр «{f}»", "en": "🌐 {src} · filter «{f}»", "ru": "🌐 {src} · фильтр «{f}»"},
    "btn_open": {"uk": "🔗 Відкрити оголошення", "en": "🔗 Open listing", "ru": "🔗 Открыть объявление"},
    "btn_fav": {"uk": "⭐ Зберегти", "en": "⭐ Save", "ru": "⭐ В избранное"},
    "btn_unfav": {"uk": "✖️ Прибрати зі збережених", "en": "✖️ Remove from saved", "ru": "✖️ Убрать из избранного"},
    "btn_hide": {"uk": "🙈 Сховати схожі", "en": "🙈 Hide similar", "ru": "🙈 Скрыть похожие"},
    "fav_added": {"uk": "⭐ Збережено", "en": "⭐ Saved to favorites", "ru": "⭐ Добавлено в избранное"},
    "fav_removed": {"uk": "Прибрано зі збережених", "en": "Removed from favorites", "ru": "Удалено из избранного"},
    "hidden": {
        "uk": "🙈 Добре, схожі оголошення (той самий район і кімнати, близькі ціна й площа) буде сховано.",
        "en": "🙈 OK, similar listings (same district and rooms, similar price and size) will be hidden.",
        "ru": "🙈 Хорошо, похожие объявления (тот же район и комнаты, близкие цена и площадь) будут скрыты.",
    },
    "favorites_title": {"uk": "⭐ <b>Збережене</b> ({n})", "en": "⭐ <b>Favorites</b> ({n})", "ru": "⭐ <b>Избранное</b> ({n})"},
    "favorites_empty": {
        "uk": "⭐ Збережених оголошень поки немає. Натисніть «⭐ Зберегти» під будь-яким оголошенням.",
        "en": "⭐ No saved listings yet. Tap «⭐ Save» under any alert.",
        "ru": "⭐ Избранное пусто. Нажмите «⭐ В избранное» под любым объявлением.",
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
        "ru": (
            "⚙️ <b>Настройки</b>\n\n🌐 Язык: {language}\n🌙 Ночной режим (23:00–08:00 по Будапешту): {night}\n"
            "🔔 Уведомления: {pause}"
        ),
    },
    "on": {"uk": "увімк.", "en": "on", "ru": "вкл."},
    "off": {"uk": "вимк.", "en": "off", "ru": "выкл."},
    "active": {"uk": "увімкнені", "en": "active", "ru": "включены"},
    "paused": {"uk": "на паузі", "en": "paused", "ru": "на паузе"},
    "btn_lang": {"uk": "🌐 Мова: {language}", "en": "🌐 Language: {language}", "ru": "🌐 Язык: {language}"},
    "btn_night": {"uk": "🌙 Нічний режим: {v}", "en": "🌙 Night mode: {v}", "ru": "🌙 Ночной режим: {v}"},
    "btn_pause": {"uk": "⏸ Призупинити сповіщення", "en": "⏸ Pause notifications", "ru": "⏸ Пауза уведомлений"},
    "btn_resume": {"uk": "▶️ Відновити сповіщення", "en": "▶️ Resume notifications", "ru": "▶️ Возобновить уведомления"},
    "lang_set": {"uk": "✅ Мова: українська", "en": "✅ Language: English", "ru": "✅ Язык: русский"},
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
        "ru": (
            "🎉 <b>Сейчас BudaFlats бесплатный.</b>\n\n"
            "Все функции доступны всем: мгновенные уведомления и до {max} фильтров. Платить ничего не нужно."
        ),
    },
    "sub_disabled_short": {
        "uk": "🎉 Зараз усе безкоштовно, оплата не потрібна.",
        "en": "🎉 Everything is free right now, no payment needed.",
        "ru": "🎉 Сейчас всё бесплатно, оплата не нужна.",
    },
    "sub_trial": {
        "uk": "🎁 <b>Пробний період</b> — усі функції до {until}.",
        "en": "🎁 <b>Free trial</b> — all features until {until}.",
        "ru": "🎁 <b>Пробный период</b> — все функции до {until}.",
    },
    "sub_premium": {"uk": "💎 <b>Преміум</b> до {until}.", "en": "💎 <b>Premium</b> until {until}.", "ru": "💎 <b>Премиум</b> до {until}."},
    "sub_autorenew_on": {
        "uk": "🔄 Щомісячне автопродовження увімкнено.", "en": "🔄 Monthly auto-renewal is on.",
        "ru": "🔄 Ежемесячное автопродление включено.",
    },
    "sub_autorenew_off": {"uk": "Автопродовження вимкнено.", "en": "Auto-renewal is off.", "ru": "Автопродление выключено."},
    "sub_free": {
        "uk": "🆓 <b>Безкоштовний тариф</b>: сповіщення із затримкою 2 год, 1 фільтр.",
        "en": "🆓 <b>Free plan</b>: alerts arrive with a 2-hour delay, 1 filter.",
        "ru": "🆓 <b>Бесплатный тариф</b>: уведомления с задержкой 2 часа, 1 фильтр.",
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
        "ru": (
            "\n\n<b>Премиум</b>: мгновенные уведомления (через несколько минут после публикации), до {max} фильтров.\n"
            "• Неделя — {w} ⭐ (разово)\n• Месяц — {m} ⭐ (продлевается автоматически, можно отменить)"
        ),
    },
    "btn_buy_week": {"uk": "Тиждень — {n} ⭐", "en": "Week — {n} ⭐", "ru": "Неделя — {n} ⭐"},
    "btn_buy_month": {"uk": "Місяць — {n} ⭐ 🔄", "en": "Month — {n} ⭐ 🔄", "ru": "Месяц — {n} ⭐ 🔄"},
    "btn_cancel_renew": {"uk": "Скасувати автопродовження", "en": "Cancel auto-renewal", "ru": "Отменить автопродление"},
    "btn_resume_renew": {"uk": "Відновити автопродовження", "en": "Resume auto-renewal", "ru": "Возобновить автопродление"},
    "invoice_week_title": {
        "uk": "BudaFlats Преміум — 1 тиждень", "en": "BudaFlats Premium — 1 week", "ru": "BudaFlats Премиум — 1 неделя",
    },
    "invoice_month_title": {
        "uk": "BudaFlats Преміум — 1 місяць", "en": "BudaFlats Premium — 1 month", "ru": "BudaFlats Премиум — 1 месяц",
    },
    "invoice_desc": {
        "uk": "Миттєві сповіщення про оренду в Будапешті і до {max} фільтрів.",
        "en": "Instant rental alerts in Budapest and up to {max} filters.",
        "ru": "Мгновенные уведомления об аренде в Будапеште и до {max} фильтров.",
    },
    "month_link": {
        "uk": "Натисніть кнопку, щоб оформити підписку на місяць. Вона продовжується автоматично кожні 30 днів.",
        "en": "Tap the button to subscribe for a month. It renews automatically every 30 days.",
        "ru": "Нажмите кнопку, чтобы оформить подписку на месяц. Она продлевается автоматически каждые 30 дней.",
    },
    "btn_pay": {"uk": "Сплатити {n} ⭐", "en": "Pay {n} ⭐", "ru": "Оплатить {n} ⭐"},
    "paid": {
        "uk": "💎 Дякую! Преміум активний до {until}.",
        "en": "💎 Thank you! Premium is active until {until}.",
        "ru": "💎 Спасибо! Премиум активен до {until}.",
    },
    "renewed": {
        "uk": "🔄 Підписку продовжено. Преміум до {until}.",
        "en": "🔄 Subscription renewed. Premium until {until}.",
        "ru": "🔄 Подписка продлена. Премиум до {until}.",
    },
    "renew_canceled": {
        "uk": "Автопродовження скасовано. Преміум діє до {until}.",
        "en": "Auto-renewal canceled. Premium stays active until {until}.",
        "ru": "Автопродление отменено. Премиум действует до {until}.",
    },
    "renew_resumed": {"uk": "🔄 Автопродовження відновлено.", "en": "🔄 Auto-renewal resumed.", "ru": "🔄 Автопродление возобновлено."},
    "renew_error": {
        "uk": "Не вдалося змінити автопродовження, спробуйте пізніше або напишіть у /paysupport.",
        "en": "Could not change auto-renewal, please try again later or use /paysupport.",
        "ru": "Не удалось изменить автопродление, попробуйте позже или напишите в /paysupport.",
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
        "ru": (
            "⌛ Премиум закончился. Теперь у вас бесплатный тариф: уведомления с задержкой 2 часа "
            "и только 1 активный фильтр. Продлить: /subscription"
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
        "ru": (
            "⌛ Пробный период закончился. Уведомления теперь приходят с задержкой 2 часа, работает 1 фильтр.\n"
            "Мгновенные уведомления — с Премиумом: /subscription"
        ),
    },
    "expires_soon": {
        "uk": "⏰ Преміум закінчиться {until}. Продовжте, щоб отримувати сповіщення миттєво: /subscription",
        "en": "⏰ Premium ends on {until}. Renew to keep instant alerts: /subscription",
        "ru": "⏰ Премиум закончится {until}. Продлите, чтобы получать уведомления мгновенно: /subscription",
    },
    "paysupport": {
        "uk": "💬 Питання щодо оплати чи повернення: напишіть одним повідомленням сюди, я передам адміну.",
        "en": (
            "💬 Payment questions or refunds: write your question in one message right here, "
            "it will be forwarded to the admin."
        ),
        "ru": (
            "💬 Вопросы по оплате и возвратам: напишите вопрос одним сообщением сюда, "
            "он будет передан администратору."
        ),
    },
    "paysupport_sent": {"uk": "✅ Надіслано в підтримку.", "en": "✅ Sent to support.", "ru": "✅ Отправлено в поддержку."},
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
        "ru": _ADMIN["ru"] + (
            "Сайт <b>{src}</b> блокирует автоматические запросы (anti-bot защита), поэтому новых квартир с него сейчас нет. "
            "Последняя успешная проверка: {last}. Если {src} заработает, я напишу."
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
        "ru": _ADMIN["ru"] + (
            "Сайт <b>{src}</b> открылся, но объявления прочитать не удалось: скорее всего, сайт "
            "изменил вёрстку и парсер нужно обновить. Последняя успешная проверка: {last}."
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
        "ru": _ADMIN["ru"] + (
            "Сайт <b>{src}</b> несколько раз подряд не отвечает или выдаёт ошибку. "
            "Последняя успешная проверка: {last}."
        ),
    },
    "admin_parser_ok": {
        "uk": "✅ Сайт <b>{src}</b> знову працює (знайдено оголошень: {n}).",
        "en": "✅ Source <b>{src}</b> works again ({n} listings found).",
        "ru": "✅ Сайт <b>{src}</b> снова работает (найдено объявлений: {n}).",
    },
    # ---- private access
    "access_requested": {
        "uk": "🔒 <b>Це приватний бот.</b>\nЯ надіслав запит адміну. Щойно він дозволить доступ, я напишу вам тут.",
        "en": "🔒 <b>This is a private bot.</b>\nI've sent a request to the admin. I'll message you here once access is granted.",
        "ru": "🔒 <b>Это приватный бот.</b>\nЯ отправил запрос админу. Как только он откроет доступ, я напишу вам здесь.",
    },
    "access_pending": {
        "uk": "⏳ Запит уже в адміна. Щойно він дозволить доступ, я напишу.",
        "en": "⏳ Your request is with the admin. I'll message you once access is granted.",
        "ru": "⏳ Запрос уже у админа. Как только он откроет доступ, я напишу.",
    },
    "access_denied": {
        "uk": "🔒 На жаль, доступу до бота немає.",
        "en": "🔒 Sorry, you don't have access to this bot.",
        "ru": "🔒 К сожалению, доступа к боту нет.",
    },
    "access_granted": {
        "uk": "✅ <b>Доступ відкрито!</b> Натисніть /start, щоб почати.",
        "en": "✅ <b>Access granted!</b> Press /start to begin.",
        "ru": "✅ <b>Доступ открыт!</b> Нажмите /start, чтобы начать.",
    },
    "access_revoked": {
        "uk": "🔒 Доступ до бота закрито. Сповіщення більше не надходитимуть.",
        "en": "🔒 Your access to the bot was removed. You won't get alerts any more.",
        "ru": "🔒 Доступ к боту закрыт. Уведомления больше не будут приходить.",
    },
    "admin_access_request": {
        "uk": "🙋 <b>Запит на доступ</b>\n{name}\nID: <code>{id}</code>",
        "en": "🙋 <b>Access request</b>\n{name}\nID: <code>{id}</code>",
        "ru": "🙋 <b>Запрос на доступ</b>\n{name}\nID: <code>{id}</code>",
    },
    "admin_access_done_ok": {
        "uk": "✅ Доступ відкрито: {name} (<code>{id}</code>)",
        "en": "✅ Access granted: {name} (<code>{id}</code>)",
        "ru": "✅ Доступ открыт: {name} (<code>{id}</code>)",
    },
    "admin_access_done_no": {
        "uk": "❌ Без доступу: {name} (<code>{id}</code>)",
        "en": "❌ No access: {name} (<code>{id}</code>)",
        "ru": "❌ Без доступа: {name} (<code>{id}</code>)",
    },
    "admin_access_usage": {
        "uk": "Використання: /allow 123456789 або /revoke 123456789 (ID людини з /users)",
        "en": "Usage: /allow 123456789 or /revoke 123456789 (the person's ID from /users)",
        "ru": "Использование: /allow 123456789 или /revoke 123456789 (ID человека из /users)",
    },
    "admin_users_title": {"uk": "👥 <b>Доступ до бота</b> (приватний режим)", "en": "👥 <b>Bot access</b> (private mode)", "ru": "👥 <b>Доступ к боту</b> (приватный режим)"},
    "admin_users_open": {
        "uk": "👥 <b>Доступ до бота</b>: відкритий режим (ACCESS_MODE=open), бот доступний усім",
        "en": "👥 <b>Bot access</b>: open mode (ACCESS_MODE=open), anyone can use the bot",
        "ru": "👥 <b>Доступ к боту</b>: открытый режим (ACCESS_MODE=open), бот доступен всем",
    },
    "admin_users_approved": {"uk": "✅ Мають доступ ({n}):", "en": "✅ Have access ({n}):", "ru": "✅ Есть доступ ({n}):"},
    "admin_users_pending": {"uk": "⏳ Чекають ({n}):", "en": "⏳ Waiting ({n}):", "ru": "⏳ Ждут ({n}):"},
    "admin_users_denied": {"uk": "❌ Без доступу ({n}):", "en": "❌ No access ({n}):", "ru": "❌ Без доступа ({n}):"},
    "admin_users_help": {
        "uk": "Дати доступ: /allow ID · Забрати: /revoke ID",
        "en": "Give access: /allow ID · Take away: /revoke ID",
        "ru": "Дать доступ: /allow ID · Забрать: /revoke ID",
    },
    "admin_never": {"uk": "жодного разу", "en": "never", "ru": "ни разу"},
    "unknown": {
        "uk": "🤔 Не зрозумів. Список команд: /help",
        "en": "🤔 I didn't get that. Commands: /help",
        "ru": "🤔 Не понял. Список команд: /help",
    },
}


def t(lang: str | None, key: str, **kwargs) -> str:
    lang = lang if lang in LANGS else "en"
    entry = TEXTS.get(key)
    if entry is None:
        return key
    text = entry.get(lang) or entry["en"]
    return text.format(**kwargs) if kwargs else text
