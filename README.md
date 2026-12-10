# BudaFlats Alert

Telegram-бот, который присылает новые объявления об аренде квартир в Будапеште с ingatlan.com и jofogas.hu через несколько минут после публикации. Интерфейс на украинском, английском и русском.

## Возможности

- Источники: jofogas.hu (раздел аренды на ingatlan.jofogas.hu) и ingatlan.com; каждый проверяется раз в 5 минут.
- Сразу после сохранения фильтра бот присылает 5 самых свежих подходящих объявлений из уже собранных (за последние 30 дней) и кнопку «Показать ещё»; дальше приходят только новые. Кнопка «👀 Показать подходящие» есть и в настройках фильтра.
- Фильтры кнопками: районы I–XXIII (мультивыбор), цена от/до в EUR или HUF, комнаты 1/2/3/4+, площадь от/до, мебель, животные. Можно хранить несколько фильтров.
- Карточка объявления: фото, цена в HUF и EUR, район, комнаты, площадь, кнопки «Открыть объявление», «В избранное», «Скрыть похожие».
- Ночной режим (23:00–08:00 по Будапешту), пауза уведомлений, смена языка: /settings.
- Монетизация выключена по умолчанию (`PAYMENTS_ENABLED=0`): всем доступно всё бесплатно, /subscription и /paysupport скрыты из меню. При `PAYMENTS_ENABLED=1`: пробный период 3 дня, затем Telegram Stars: неделя (разовый платёж) или месяц (подписка с автопродлением). Без подписки уведомления приходят с задержкой 2 часа и работает только 1 фильтр.
- Ссылки на поиск: /links и кнопка «🔗 Ссылки на сайты» в фильтре дают готовые ссылки на ingatlan.com и jofogas.hu с районами и ценой из фильтра. Они открываются в браузере пользователя и работают, даже когда сайты блокируют автоматический сбор (Cloudflare на ingatlan.com, AWS WAF на jofogas.hu). Если собранных объявлений нет, бот сразу присылает эти ссылки.
- Админ: /stats, /parsers, /broadcast, /refund; предупреждение админу, если парсер сломался или его заблокировали.

## Структура

```
app/
  main.py              точка входа: БД, бот, планировщик, polling
  config.py            все настройки из переменных окружения
  scheduler.py         APScheduler: парсинг, рассылка, курс, подписки, очистка
  check_parser.py      живая проверка парсера: python -m app.check_parser jofogas
  db/models.py         схема БД (SQLAlchemy 2, SQLite / PostgreSQL)
  db/session.py        подключение к БД
  parsers/
    base.py            общий интерфейс BaseParser + ListingData + ошибки
    http.py            вежливый HTTP-клиент (паузы, User-Agent, распознавание антибота)
    common.py          разбор цены, района, комнат, площади, дат, мебели, животных
    ingatlan.py        ingatlan.com
    jofogas.py         jofogas.hu (JSON __NEXT_DATA__, HTML как запасной вариант)
    facebook.py        заглушка под будущий источник (не подключена)
  services/
    scraper.py         цикл источника: загрузка, дубли, сохранение, очередь, здоровье парсера
    notifier.py        отправка очереди уведомлений, ночной режим, лимиты Telegram
    matching.py        совпадение объявления с фильтром и с «скрыть похожие»
    subscription.py    тарифы: пробный период, премиум, лимиты бесплатного тарифа
    expiry.py          окончание премиума и пробного периода, напоминания
    currency.py        курс EUR/HUF
  bot/
    i18n.py            тексты EN/RU
    ui.py              клавиатуры и карточки
    middlewares.py     сессия БД и пользователь на каждый апдейт
    handlers/          common (start/help/settings), filters, listings, payments, admin
tests/                 тесты парсеров на образцах HTML и сквозные тесты бота
```

### Как добавить новый сайт

1. Создать `app/parsers/<site>.py` с классом-наследником `BaseParser` и методом `parse_list(html, url)`. При необходимости добавить `parse_detail`.
2. Зарегистрировать класс в `app/parsers/__init__.py`.
3. Добавить имя в `ENABLED_SOURCES`.

## Схема базы данных

| Таблица | Назначение | Главные поля |
|---|---|---|
| users | пользователи | id (Telegram id), lang, trial_until, premium_until, star_sub_charge_id, star_sub_active, night_mode, paused, is_blocked |
| filters | фильтры | user_id, name, districts (JSON), currency, price_min/max, rooms (JSON, 4 = 4+), area_min/max, furnished, pets, active |
| listings | объявления | source + external_id (уникально, защита от дублей), url, title, price_huf, district, rooms, half_rooms, area, photo_url, furnished, pets, published_at, first_seen_at, fingerprint |
| deliveries | очередь уведомлений | user_id + listing_id (уникально), filter_id, status (pending/sent/skipped), due_at, sent_at |
| favorites | избранное | user_id, listing_id |
| hidden_rules | «скрыть похожие» | user_id, district, rooms, area, price_huf, fingerprint |
| payments | платежи Stars | user_id, plan, stars, charge_id (уникально), is_recurring, refunded, premium_until |
| parser_status | здоровье парсеров | source, last_success_at, last_run_at, last_count, last_new, last_error, consecutive_failures, alerted |

Как это работает:
- Дубли. Объявление сохраняется один раз по паре (source, external_id). Поле fingerprint (район + площадь + комнаты + округлённая цена) ловит повторную публикацию той же квартиры на другом сайте или другим агентством: такой повтор в течение 14 дней не рассылается.
- Первый запуск источника собирает до SEED_PAGES страниц (по умолчанию 8, у jofogas это около 290 объявлений) и никому их не рассылает, чтобы не было лавины старых объявлений. Эти объявления показываются по кнопке сразу после сохранения фильтра.
- У jofogas первые 1–2 страницы заняты платными поднятыми объявлениями, а обычные новые объявления идут после них. Поэтому каждый цикл бот листает страницы, пока не дойдёт до обычных объявлений (не больше MAX_PAGES_PER_RUN, по умолчанию 4).
- Задержка для бесплатного тарифа хранится в deliveries.due_at, поэтому переживает перезапуск.
- «Скрыть похожие» прячет объявления с тем же районом и числом комнат, ценой в пределах ±15% и площадью в пределах ±10%, а также повторы той же квартиры.
- Если в объявлении не указаны мебель или животные, фильтр его не отбрасывает. Объявление без района или цены не проходит фильтр, в котором заданы районы или цена.

## Переменные окружения

Секреты задаются только через окружение. Пример лежит в `.env.example`.

| Переменная | Обязательна | Описание |
|---|---|---|
| BOT_TOKEN | да | токен от @BotFather |
| ADMIN_ID | да | ваш Telegram id (узнать можно у @userinfobot) |
| DATABASE_URL | нет | по умолчанию SQLite `data/budaflats.db`; для PostgreSQL `postgresql://...` |
| ENABLED_SOURCES | нет | `ingatlan,jofogas` |
| INGATLAN_URLS, JOFOGAS_URLS | нет | страницы поиска через запятую |
| SCRAPE_INTERVAL_MIN | нет | 5 |
| PRICE_WEEK_STARS, PRICE_MONTH_STARS | нет | 75 и 250 |
| PAYMENTS_ENABLED | нет | `0` (всё бесплатно); `1` включает оплату Telegram Stars |
| TRIAL_DAYS, FREE_DELAY_MIN | нет | 3 и 120 |

## Запуск локально

```bash
python3.11 -m venv .venv
```
```bash
source .venv/bin/activate
```
```bash
pip install -r requirements-dev.txt
```
```bash
cp .env.example .env
```
Впишите в `.env` значения BOT_TOKEN и ADMIN_ID, затем:
```bash
python -m app.main
```
Тесты:
```bash
pytest -q
```
Проверка парсера на живом сайте (без бота и без БД):
```bash
python -m app.check_parser jofogas
```
```bash
python -m app.check_parser ingatlan
```

## Деплой на Railway

1. Загрузите проект в GitHub-репозиторий.
2. В Railway: New Project → Deploy from GitHub repo → выберите репозиторий. Railway соберёт образ по `Dockerfile` (настройки в `railway.json`).
3. Добавьте базу: New → Database → PostgreSQL. В сервисе бота в Variables добавьте ссылку на неё: `DATABASE_URL=${{Postgres.DATABASE_URL}}`. Бот сам переведёт адрес на драйвер asyncpg.
   Можно обойтись SQLite, но тогда подключите Volume с путём монтирования `/app/data`, иначе база пропадёт при каждом деплое.
4. В Variables задайте `BOT_TOKEN` и `ADMIN_ID`.
5. Сервису не нужен публичный домен: бот работает через polling. Держите ровно 1 реплику, иначе Telegram вернёт ошибку конфликта getUpdates.
6. После деплоя откройте логи. Через 10–30 секунд в них должны появиться строки вида `jofogas: 36 listings, 36 new`.
7. В Telegram напишите боту /parsers от имени админа: там видно время последней успешной проверки каждого источника.
8. Проверить парсер прямо на Railway можно командой в консоли сервиса:
```bash
python -m app.check_parser ingatlan
```

Telegram Stars не требуют провайдера платежей и отдельного токена: инвойсы в валюте XTR работают сразу. Звёзды накапливаются на балансе бота в @BotFather. Команда /paysupport есть, как того требуют правила Telegram для ботов с оплатой.

## Состояние источников (проверено 10.12.2026)

- jofogas.hu: проверено на живом сайте. Рабочая страница поиска: `https://ingatlan.jofogas.hu/budapest/lakas?st=u` (st=u означает «Kiadó», аренду; сортировка от новых к старым). Данные берутся из JSON страницы: 36 из 36 объявлений с ценой, районом, комнатами, площадью, фото, мебелью, животными и точным временем публикации. robots.txt разрешает обычным ботам страницы объявлений.
- ingatlan.com: на любой запрос сайт отвечает проверкой Cloudflare (HTTP 403, `cf-mitigated: challenge`), а не страницей. Парсер это распознаёт: после 2 неудачных попыток подряд админу приходит предупреждение «blocked by anti-bot protection», дальше проверки идут всё реже (до раза в час), а когда источник оживает, приходит сообщение о восстановлении. Разбор HTML проверен только на образце страницы. Если на Railway сайт ответит нормально, запустите `python -m app.check_parser ingatlan` и проверьте поля; если нет, отключите источник через `ENABLED_SOURCES=jofogas`.
  Бот сознательно не обходит антибот-защиту: ни Playwright, ни подмены браузерных отпечатков. Устойчивый путь — договориться с ingatlan.com о доступе к данным.
- Адрес поиска ingatlan.com по умолчанию не отсортирован по новизне. Откройте на сайте поиск аренды в Будапеште, выберите сортировку «legújabb» (самые новые) и скопируйте получившийся адрес в `INGATLAN_URLS`.

## Что дальше

- Alembic-миграции перед первым изменением схемы (сейчас таблицы создаются при старте).
- Facebook-группы: только через разрешённый канал (например, админы групп пересылают посты боту), без сбора данных из закрытых групп.
