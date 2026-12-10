"""UI texts in English and Russian. Usage: t(lang, "key", **kwargs)."""
from __future__ import annotations

LANGS = ("en", "ru")

TEXTS: dict[str, dict[str, str]] = {
    "choose_lang": {
        "en": "🌐 Choose your language / Выберите язык",
        "ru": "🌐 Choose your language / Выберите язык",
    },
    "welcome": {
        "en": (
            "👋 <b>Welcome to BudaFlats Alert!</b>\n\n"
            "I watch ingatlan.com and jofogas.hu and send you new Budapest rentals "
            "within minutes of publication.\n\n"
            "🎁 You have a <b>{days}-day free trial</b> with all features.\n\n"
            "Let's create your first filter: districts, price, rooms, size."
        ),
        "ru": (
            "👋 <b>Добро пожаловать в BudaFlats Alert!</b>\n\n"
            "Я слежу за ingatlan.com и jofogas.hu и присылаю новые объявления об аренде "
            "в Будапеште через несколько минут после публикации.\n\n"
            "🎁 У вас <b>бесплатный пробный период {days} дн.</b> со всеми функциями.\n\n"
            "Давайте создадим первый фильтр: районы, цена, комнаты, площадь."
        ),
    },
    "welcome_back": {
        "en": "👋 Welcome back! /links — links to matching flats, /filters — your searches, /help — all commands.",
        "ru": "👋 С возвращением! /links — ссылки на подходящие квартиры, /filters — ваши фильтры, /help — все команды.",
    },
    "btn_create_filter": {"en": "➕ Create filter", "ru": "➕ Создать фильтр"},
    "help": {
        "en": (
            "<b>BudaFlats Alert</b> — instant alerts about new rentals in Budapest.\n\n"
            "/filters — your saved filters\n"
            "/links — links to matching flats on the sites\n"
            "/favorites — saved listings\n"
            "/subscription — plan and payment\n"
            "/settings — language, night mode, pause\n"
            "/paysupport — payment support\n"
            "/help — this message\n\n"
            "Sources: ingatlan.com, jofogas.hu. Sites are checked every {interval} min.\n"
            "Free plan: alerts are delayed by 2 hours and only 1 filter is active.\n"
            "Premium: instant alerts and up to {max_filters} filters."
        ),
        "ru": (
            "<b>BudaFlats Alert</b> — мгновенные уведомления о новых квартирах в аренду в Будапеште.\n\n"
            "/filters — сохранённые фильтры\n"
            "/links — ссылки на подходящие квартиры на сайтах\n"
            "/favorites — избранное\n"
            "/subscription — тариф и оплата\n"
            "/settings — язык, ночной режим, пауза\n"
            "/paysupport — вопросы по оплате\n"
            "/help — эта справка\n\n"
            "Источники: ingatlan.com, jofogas.hu. Проверка каждые {interval} мин.\n"
            "Бесплатно: уведомления с задержкой 2 часа и только 1 активный фильтр.\n"
            "Премиум: мгновенно и до {max_filters} фильтров."
        ),
    },
    # ---- filters
    "filters_title": {"en": "🔎 <b>Your filters</b>", "ru": "🔎 <b>Ваши фильтры</b>"},
    "filters_empty": {
        "en": "You have no filters yet.",
        "ru": "У вас пока нет фильтров.",
    },
    "filters_free_note": {
        "en": "ℹ️ Free plan: only the first filter ({name}) is used. /subscription",
        "ru": "ℹ️ Бесплатный тариф: работает только первый фильтр ({name}). /subscription",
    },
    "filter_limit": {
        "en": "🔒 Your plan allows {n} filter(s). Get Premium for up to {max} filters: /subscription",
        "ru": "🔒 На вашем тарифе доступно фильтров: {n}. С Премиумом — до {max}: /subscription",
    },
    "filter_default_name": {"en": "Filter {n}", "ru": "Фильтр {n}"},
    "filter_edit_title": {
        "en": "⚙️ <b>{name}</b>{state}\n\n{summary}\n\nTap a button to change a parameter.",
        "ru": "⚙️ <b>{name}</b>{state}\n\n{summary}\n\nНажмите кнопку, чтобы изменить параметр.",
    },
    "state_paused": {"en": " (off)", "ru": " (выкл.)"},
    "sum_districts": {"en": "📍 Districts: {v}", "ru": "📍 Районы: {v}"},
    "sum_price": {"en": "💰 Price: {v}", "ru": "💰 Цена: {v}"},
    "sum_rooms": {"en": "🚪 Rooms: {v}", "ru": "🚪 Комнаты: {v}"},
    "sum_area": {"en": "📐 Size: {v}", "ru": "📐 Площадь: {v}"},
    "sum_furnished": {"en": "🛋 Furnished: {v}", "ru": "🛋 С мебелью: {v}"},
    "sum_pets": {"en": "🐾 Pets allowed: {v}", "ru": "🐾 Можно с животными: {v}"},
    "any": {"en": "any", "ru": "любые"},
    "yes": {"en": "yes", "ru": "да"},
    "no": {"en": "no", "ru": "нет"},
    "required": {"en": "required", "ru": "обязательно"},
    "from": {"en": "from", "ru": "от"},
    "to": {"en": "to", "ru": "до"},
    "btn_districts": {"en": "📍 Districts", "ru": "📍 Районы"},
    "btn_price": {"en": "💰 Price", "ru": "💰 Цена"},
    "btn_rooms": {"en": "🚪 Rooms", "ru": "🚪 Комнаты"},
    "btn_area": {"en": "📐 Size", "ru": "📐 Площадь"},
    "btn_furnished": {"en": "🛋 Furnished: {v}", "ru": "🛋 Мебель: {v}"},
    "btn_pets": {"en": "🐾 Pets: {v}", "ru": "🐾 Животные: {v}"},
    "btn_toggle_on": {"en": "▶️ Turn on", "ru": "▶️ Включить"},
    "btn_toggle_off": {"en": "⏸ Turn off", "ru": "⏸ Выключить"},
    "btn_rename": {"en": "✏️ Rename", "ru": "✏️ Переименовать"},
    "btn_delete": {"en": "🗑 Delete", "ru": "🗑 Удалить"},
    "btn_done": {"en": "✅ Done", "ru": "✅ Готово"},
    "btn_back": {"en": "⬅️ Back", "ru": "⬅️ Назад"},
    "btn_all": {"en": "All", "ru": "Все"},
    "btn_clear": {"en": "Clear", "ru": "Сбросить"},
    "btn_no_limit": {"en": "No limit", "ru": "Без ограничения"},
    "pick_districts": {
        "en": "📍 Select districts (tap to toggle). None selected = all Budapest.",
        "ru": "📍 Выберите районы (нажатие включает/выключает). Ничего не выбрано = весь Будапешт.",
    },
    "pick_rooms": {"en": "🚪 Select number of rooms:", "ru": "🚪 Выберите количество комнат:"},
    "pick_currency": {"en": "💰 Price currency:", "ru": "💰 Валюта цены:"},
    "pick_price_min": {"en": "💰 Minimum price ({cur}) per month:", "ru": "💰 Минимальная цена ({cur}) в месяц:"},
    "pick_price_max": {"en": "💰 Maximum price ({cur}) per month:", "ru": "💰 Максимальная цена ({cur}) в месяц:"},
    "pick_area_min": {"en": "📐 Minimum size, m²:", "ru": "📐 Минимальная площадь, м²:"},
    "pick_area_max": {"en": "📐 Maximum size, m²:", "ru": "📐 Максимальная площадь, м²:"},
    "ask_rename": {"en": "✏️ Send a new name for the filter:", "ru": "✏️ Пришлите новое название фильтра:"},
    "renamed": {"en": "✅ Renamed.", "ru": "✅ Переименовано."},
    "deleted": {"en": "🗑 Filter deleted.", "ru": "🗑 Фильтр удалён."},
    "filter_saved": {
        "en": "✅ Filter saved. New matching listings will be sent here.",
        "ru": "✅ Фильтр сохранён. Новые подходящие объявления будут приходить сюда.",
    },
    "showing_now": {
        "en": "🏠 <b>{total}</b> current listing(s) match «{name}». Here are the newest {n}:",
        "ru": "🏠 Сейчас подходит объявлений: <b>{total}</b> (фильтр «{name}»). Вот самые свежие {n}:",
    },
    "showing_more": {
        "en": "Shown {shown} of {total}.",
        "ru": "Показано {shown} из {total}.",
    },
    "showing_all_done": {
        "en": "That's all current listings. 🔔 New ones will be sent as soon as they appear.",
        "ru": "Это все текущие объявления. 🔔 Новые пришлю, как только они появятся.",
    },
    "showing_next_info": {
        "en": "🔔 New listings matching this filter will be sent automatically.",
        "ru": "🔔 Новые объявления по этому фильтру буду присылать автоматически.",
    },
    "no_current": {
        "en": (
            "I have no collected listings for «{name}» yet: the sites often block automatic checks. "
            "The links below show matching flats right now. 🔔 New ones I manage to collect will be sent automatically."
        ),
        "ru": (
            "Собранных объявлений под фильтр «{name}» пока нет: сайты часто блокируют автоматическую проверку. "
            "Ссылки ниже сразу покажут подходящие квартиры. 🔔 Новые, которые удастся собрать, пришлю сам."
        ),
    },
    "free_delay_note": {
        "en": "⏳ Free plan: new listings arrive with a 2-hour delay. Instant alerts: /subscription",
        "ru": "⏳ Бесплатный тариф: новые объявления приходят с задержкой 2 часа. Мгновенно: /subscription",
    },
    "btn_more": {"en": "👀 Show {n} more", "ru": "👀 Показать ещё {n}"},
    "btn_show_now": {"en": "👀 Show matching listings", "ru": "👀 Показать подходящие"},
    "btn_links": {"en": "🔗 Links to the sites", "ru": "🔗 Ссылки на сайты"},
    "links_title": {
        "en": "🔗 <b>Search links for «{name}»</b>\nTap a link: the site opens with your districts and price already set.",
        "ru": "🔗 <b>Ссылки на поиск по фильтру «{name}»</b>\nНажмите на ссылку: сайт откроется с вашими районами и ценой.",
    },
    "links_whole_city": {"en": "all Budapest", "ru": "весь Будапешт"},
    "links_note": {
        "en": "Rooms, size, furniture and pets: set them on the site, or wait for alerts from me.",
        "ru": "Комнаты, площадь, мебель и животных уточните на сайте или ждите уведомлений от меня.",
    },
    "links_no_filters": {
        "en": "You have no filters yet. Create one in /filters, then use /links.",
        "ru": "У вас пока нет фильтров. Создайте фильтр в /filters, потом нажмите /links.",
    },
    # ---- listing card
    "card_price": {"en": "💰 <b>{huf} HUF</b> (~{eur} €) / month", "ru": "💰 <b>{huf} HUF</b> (~{eur} €) / мес."},
    "card_price_unknown": {"en": "💰 Price on request", "ru": "💰 Цена по запросу"},
    "card_district": {"en": "📍 District {d}", "ru": "📍 {d} район"},
    "card_district_unknown": {"en": "📍 District not specified", "ru": "📍 Район не указан"},
    "card_rooms": {"en": "🚪 {r} room(s)", "ru": "🚪 Комнат: {r}"},
    "card_half": {"en": " + {h} half", "ru": " + {h} полукомн."},
    "card_area": {"en": "📐 {a} m²", "ru": "📐 {a} м²"},
    "card_furnished": {"en": "🛋 Furnished", "ru": "🛋 С мебелью"},
    "card_unfurnished": {"en": "🛋 Unfurnished", "ru": "🛋 Без мебели"},
    "card_pets": {"en": "🐾 Pets allowed", "ru": "🐾 Можно с животными"},
    "card_no_pets": {"en": "🐾 No pets", "ru": "🐾 Без животных"},
    "card_published": {"en": "🕒 Published {dt}", "ru": "🕒 Опубликовано {dt}"},
    "card_found": {"en": "🕒 Found {dt}", "ru": "🕒 Найдено {dt}"},
    "card_source": {"en": "🔗 {src} · filter «{f}»", "ru": "🔗 {src} · фильтр «{f}»"},
    "btn_open": {"en": "🔗 Open listing", "ru": "🔗 Открыть объявление"},
    "btn_fav": {"en": "⭐ Save", "ru": "⭐ В избранное"},
    "btn_unfav": {"en": "✖️ Remove from saved", "ru": "✖️ Убрать из избранного"},
    "btn_hide": {"en": "🙈 Hide similar", "ru": "🙈 Скрыть похожие"},
    "fav_added": {"en": "⭐ Saved to favorites", "ru": "⭐ Добавлено в избранное"},
    "fav_removed": {"en": "Removed from favorites", "ru": "Удалено из избранного"},
    "hidden": {
        "en": "🙈 OK, similar listings (same district and rooms, similar price and size) will be hidden.",
        "ru": "🙈 Хорошо, похожие объявления (тот же район и комнаты, близкие цена и площадь) будут скрыты.",
    },
    "favorites_title": {"en": "⭐ <b>Favorites</b> ({n})", "ru": "⭐ <b>Избранное</b> ({n})"},
    "favorites_empty": {
        "en": "No saved listings yet. Tap «⭐ Save» under any alert.",
        "ru": "Избранное пусто. Нажмите «⭐ В избранное» под любым объявлением.",
    },
    # ---- settings
    "settings_title": {
        "en": "⚙️ <b>Settings</b>\n\nLanguage: English\nNight mode (23:00–08:00 Budapest): {night}\nNotifications: {pause}",
        "ru": "⚙️ <b>Настройки</b>\n\nЯзык: русский\nНочной режим (23:00–08:00 по Будапешту): {night}\nУведомления: {pause}",
    },
    "on": {"en": "on", "ru": "вкл."},
    "off": {"en": "off", "ru": "выкл."},
    "active": {"en": "active", "ru": "включены"},
    "paused": {"en": "paused", "ru": "на паузе"},
    "btn_lang": {"en": "🌐 Language: English", "ru": "🌐 Язык: русский"},
    "btn_night": {"en": "🌙 Night mode: {v}", "ru": "🌙 Ночной режим: {v}"},
    "btn_pause": {"en": "⏸ Pause notifications", "ru": "⏸ Пауза уведомлений"},
    "btn_resume": {"en": "▶️ Resume notifications", "ru": "▶️ Возобновить уведомления"},
    "lang_set": {"en": "✅ Language: English", "ru": "✅ Язык: русский"},
    # ---- subscription
    "sub_trial": {
        "en": "🎁 <b>Free trial</b> — all features until {until}.",
        "ru": "🎁 <b>Пробный период</b> — все функции до {until}.",
    },
    "sub_premium": {
        "en": "💎 <b>Premium</b> until {until}.",
        "ru": "💎 <b>Премиум</b> до {until}.",
    },
    "sub_autorenew_on": {
        "en": "🔄 Monthly auto-renewal is on.",
        "ru": "🔄 Ежемесячное автопродление включено.",
    },
    "sub_autorenew_off": {
        "en": "Auto-renewal is off.",
        "ru": "Автопродление выключено.",
    },
    "sub_free": {
        "en": "🆓 <b>Free plan</b>: alerts arrive with a 2-hour delay, 1 filter.",
        "ru": "🆓 <b>Бесплатный тариф</b>: уведомления с задержкой 2 часа, 1 фильтр.",
    },
    "sub_offer": {
        "en": (
            "\n\n<b>Premium</b>: instant alerts (a few minutes after publication), up to {max} filters.\n"
            "• Week — {w} ⭐ (one-time)\n• Month — {m} ⭐ (renews automatically, cancel any time)"
        ),
        "ru": (
            "\n\n<b>Премиум</b>: мгновенные уведомления (через несколько минут после публикации), до {max} фильтров.\n"
            "• Неделя — {w} ⭐ (разово)\n• Месяц — {m} ⭐ (продлевается автоматически, можно отменить)"
        ),
    },
    "btn_buy_week": {"en": "Week — {n} ⭐", "ru": "Неделя — {n} ⭐"},
    "btn_buy_month": {"en": "Month — {n} ⭐ 🔄", "ru": "Месяц — {n} ⭐ 🔄"},
    "btn_cancel_renew": {"en": "Cancel auto-renewal", "ru": "Отменить автопродление"},
    "btn_resume_renew": {"en": "Resume auto-renewal", "ru": "Возобновить автопродление"},
    "invoice_week_title": {"en": "BudaFlats Premium — 1 week", "ru": "BudaFlats Премиум — 1 неделя"},
    "invoice_month_title": {"en": "BudaFlats Premium — 1 month", "ru": "BudaFlats Премиум — 1 месяц"},
    "invoice_desc": {
        "en": "Instant rental alerts in Budapest and up to {max} filters.",
        "ru": "Мгновенные уведомления об аренде в Будапеште и до {max} фильтров.",
    },
    "month_link": {
        "en": "Tap the button to subscribe for a month. It renews automatically every 30 days.",
        "ru": "Нажмите кнопку, чтобы оформить подписку на месяц. Она продлевается автоматически каждые 30 дней.",
    },
    "btn_pay": {"en": "Pay {n} ⭐", "ru": "Оплатить {n} ⭐"},
    "paid": {
        "en": "💎 Thank you! Premium is active until {until}.",
        "ru": "💎 Спасибо! Премиум активен до {until}.",
    },
    "renewed": {
        "en": "🔄 Subscription renewed. Premium until {until}.",
        "ru": "🔄 Подписка продлена. Премиум до {until}.",
    },
    "renew_canceled": {
        "en": "Auto-renewal canceled. Premium stays active until {until}.",
        "ru": "Автопродление отменено. Премиум действует до {until}.",
    },
    "renew_resumed": {"en": "🔄 Auto-renewal resumed.", "ru": "🔄 Автопродление возобновлено."},
    "renew_error": {
        "en": "Could not change auto-renewal, please try again later or use /paysupport.",
        "ru": "Не удалось изменить автопродление, попробуйте позже или напишите в /paysupport.",
    },
    "expired": {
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
        "en": "⏰ Premium ends on {until}. Renew to keep instant alerts: /subscription",
        "ru": "⏰ Премиум закончится {until}. Продлите, чтобы получать уведомления мгновенно: /subscription",
    },
    "paysupport": {
        "en": (
            "💬 Payment questions or refunds: write your question in one message right here, "
            "it will be forwarded to the admin."
        ),
        "ru": (
            "💬 Вопросы по оплате и возвратам: напишите вопрос одним сообщением сюда, "
            "он будет передан администратору."
        ),
    },
    "paysupport_sent": {"en": "✅ Sent to support.", "ru": "✅ Отправлено в поддержку."},
    # ---- admin service messages (only the admin sees these)
    "admin_parser_blocked": {
        "en": (
            "🛠 <b>Service message for the admin</b> (not a listing)\n\n"
            "Source <b>{src}</b> blocks automated visitors (anti-bot protection), so the bot cannot "
            "collect listings from it. Last successful check: {last}.\n\n"
            "Users still get working links: /links and the «🔗 Links to the sites» button open "
            "{src} with their filter applied.\n"
            "To stop checking {src}, in Railway → Variables list only the sources you want in "
            "<code>ENABLED_SOURCES</code> (now also enabled: {others}).\n"
            "I'll write again if {src} starts working."
        ),
        "ru": (
            "🛠 <b>Служебное сообщение для админа</b> (это не объявление)\n\n"
            "Сайт <b>{src}</b> блокирует автоматические запросы (антибот-защита), поэтому бот не может "
            "собирать с него объявления. Последняя успешная проверка: {last}.\n\n"
            "Пользователи всё равно получают рабочие ссылки: /links и кнопка «🔗 Ссылки на сайты» "
            "открывают {src} с их фильтром.\n"
            "Чтобы не проверять {src}, в Railway → Variables оставьте в "
            "<code>ENABLED_SOURCES</code> только нужные источники (сейчас также включены: {others}).\n"
            "Если {src} заработает, я напишу."
        ),
    },
    "admin_parser_layout": {
        "en": (
            "🛠 <b>Service message for the admin</b> (not a listing)\n\n"
            "Source <b>{src}</b> opened, but no listings could be read: the site layout has probably "
            "changed and the parser needs an update. Last successful check: {last}."
        ),
        "ru": (
            "🛠 <b>Служебное сообщение для админа</b> (это не объявление)\n\n"
            "Сайт <b>{src}</b> открылся, но объявления прочитать не удалось: скорее всего, сайт "
            "изменил вёрстку и парсер нужно обновить. Последняя успешная проверка: {last}."
        ),
    },
    "admin_parser_error": {
        "en": (
            "🛠 <b>Service message for the admin</b> (not a listing)\n\n"
            "Source <b>{src}</b> fails several times in a row (site unavailable or an error). "
            "Last successful check: {last}."
        ),
        "ru": (
            "🛠 <b>Служебное сообщение для админа</b> (это не объявление)\n\n"
            "Сайт <b>{src}</b> несколько раз подряд не отвечает или выдаёт ошибку. "
            "Последняя успешная проверка: {last}."
        ),
    },
    "admin_parser_ok": {
        "en": "✅ Source <b>{src}</b> works again ({n} listings found).",
        "ru": "✅ Сайт <b>{src}</b> снова работает (найдено объявлений: {n}).",
    },
    "admin_never": {"en": "never", "ru": "ни разу"},
    "unknown": {"en": "Use /help to see the commands.", "ru": "Список команд: /help"},
}

DISTRICT_NAMES = {
    1: "Várnegyed", 2: "", 3: "Óbuda", 4: "Újpest", 5: "Belváros-Lipótváros", 6: "Terézváros",
    7: "Erzsébetváros", 8: "Józsefváros", 9: "Ferencváros", 10: "Kőbánya", 11: "Újbuda",
    12: "Hegyvidék", 13: "", 14: "Zugló", 15: "", 16: "", 17: "Rákosmente", 18: "",
    19: "Kispest", 20: "Pesterzsébet", 21: "Csepel", 22: "Budafok-Tétény", 23: "Soroksár",
}


def t(lang: str | None, key: str, **kwargs) -> str:
    lang = lang if lang in LANGS else "en"
    entry = TEXTS.get(key)
    if entry is None:
        return key
    text = entry.get(lang) or entry["en"]
    return text.format(**kwargs) if kwargs else text
