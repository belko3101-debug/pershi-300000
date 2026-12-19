# BudaFlats Alert

Telegram-бот, который присылает новые объявления об аренде квартир в Будапеште с alberlet.hu через несколько минут после публикации: фото, цена, район и ссылка на конкретную квартиру. Интерфейс на украинском, английском и венгерском. Если пользователь 3–4 часа ничего не делал, бот присылает весёлое напоминание заглянуть (не ночью и не на паузе; NUDGE_ENABLED, NUDGE_MIN_HOURS, NUDGE_MAX_HOURS).

## Возможности

- Главный источник: alberlet.hu. Он отдаёт страницы ботам (robots.txt разрешает), поэтому квартиры приходят в чат отдельными карточками с фото и ссылкой на конкретное объявление. Первый запуск собирает 40 страниц (около 960 квартир, около 5 минут), дальше каждые 5 минут читаются первые 4 страницы.
- ingatlan.com и jofogas.hu удалены: оба сайта отвечают ботам антибот-проверкой (Cloudflare и AWS WAF).
- Сразу после сохранения фильтра бот присылает 5 самых свежих подходящих объявлений из уже собранных (за последние 30 дней) и кнопку «Показать ещё»; дальше приходят только новые. Кнопка «👀 Показать подходящие» есть и в настройках фильтра.
- Фильтры кнопками: районы I–XXIII (мультивыбор), цена от/до в EUR или HUF, комнаты 1/2/3/4+, площадь от/до, мебель, животные. Можно хранить несколько фильтров.
- Карточка объявления: «🏠 2-room flat · District XIII», «💰 270,000 HUF/month · 38 m²», оценка цены и предупреждение, затем адрес, мебель/животные, дата и источник. Кнопки: «Open listing», «❤️ Save» (повторное нажатие убирает), «✉️ Message template», «🙈 Скрыть похожие». Если новый формат почему-то не собрался или Telegram его не принял, уходит старая карточка.
- Оценка цены (app/services/market.py): раз в час считается медиана HUF/м² по каждому району за 30 дней (репосты считаются один раз). Если в районе не меньше 10 объявлений: 🟢 на 5% и больше дешевле медианы, 🟡 в пределах ±5%, 🔴 на 5% и больше дороже.
- Предупреждение «⚠️ Be careful: this listing looks suspicious / Never pay before you see the flat.»: цена за м² на 40% и больше ниже медианы, нет ни адреса, ни района, нет фото или в описании есть фразы вроде «owner abroad», «western union», «csak whatsapp», «оплата до просмотра» (список SCAM_PHRASES). Такие объявления не скрываются. Описание берётся со страницы объявления (до MAX_DETAILS_PER_RUN страниц за проход).
- /saved: последние 20 сохранённых (цена, район, площадь, ссылка). Старый постраничный /favorites тоже работает.
- «✉️ Message template»: готовое письмо владельцу на английском и венгерском (адрес или район и цена подставляются сами) и кнопка «Open listing».
- /districts: карточки районов V, VI, VII, VIII, IX, XI, XIII, XIV с медианой аренды из данных бота (или «Not enough data yet») и кнопкой «🔔 Get alerts for this district», которая добавляет район в первый активный фильтр (или создаёт фильтр).
- Ночной режим (23:00–08:00 по Будапешту), пауза уведомлений, смена языка: /settings.
- Монетизация выключена по умолчанию (`PAYMENTS_ENABLED=0`): всем доступно всё бесплатно, /subscription и /paysupport скрыты из меню. При `PAYMENTS_ENABLED=1`: пробный период 3 дня, затем Telegram Stars: неделя (разовый платёж) или месяц (подписка с автопродлением). Без подписки уведомления приходят с задержкой 2 часа и работает только 1 фильтр.
- /links и кнопка «🔗» в фильтре дают ссылку на поиск alberlet.hu с ценой, комнатами и площадью из фильтра.
- Админ: /stats, /parsers, /broadcast, /refund; предупреждение админу, если парсер сломался или его заблокировали.

## Структура

```
app/
  main.py              точка входа: БД, бот, планировщик, polling
  config.py            все настройки из переменных окружения
  scheduler.py         APScheduler: парсинг, рассылка, курс, подписки, очистка
  check_parser.py      живая проверка парсера: python -m app.check_parser alberlet
  db/models.py         схема БД (SQLAlchemy 2, SQLite / PostgreSQL)
  db/session.py        подключение к БД
  parsers/
    base.py            общий интерфейс BaseParser + ListingData + ошибки
    http.py            вежливый HTTP-клиент (паузы, User-Agent, распознавание антибота)
    common.py          разбор цены, района, комнат, площади, дат, мебели, животных
    facebook.py        заглушка под будущий источник (не подключена)
  services/
    scraper.py         цикл источника: загрузка, дубли, сохранение, очередь, здоровье парсера
    notifier.py        отправка очереди уведомлений, ночной режим, лимиты Telegram
    matching.py        совпадение объявления с фильтром и с «скрыть похожие»
    subscription.py    тарифы: пробный период, премиум, лимиты бесплатного тарифа
    expiry.py          окончание премиума и пробного периода, напоминания
    currency.py        курс EUR/HUF
  bot/
    i18n.py            тексты UK/EN/HU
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
- Первый запуск собирает 40 страниц alberlet.hu (около 960 квартир) и никому их не рассылает, чтобы не было лавины старых объявлений. Эти квартиры показываются по кнопке сразу после сохранения фильтра.
- alberlet.hu сортирует по последнему обновлению объявления, поэтому каждый цикл бот читает первые MAX_PAGES_PER_RUN страниц (по умолчанию 4).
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
| ENABLED_SOURCES | нет | `alberlet` (единственный источник; старые значения `ingatlan`, `jofogas` игнорируются) |
| ALBERLET_URLS | нет | страница поиска alberlet.hu |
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
python -m app.check_parser alberlet --details 3
```

## Деплой на Railway

1. Загрузите проект в GitHub-репозиторий.
2. В Railway: New Project → Deploy from GitHub repo → выберите репозиторий. Railway соберёт образ по `Dockerfile` (настройки в `railway.json`).
3. Добавьте базу: New → Database → PostgreSQL. В сервисе бота в Variables добавьте ссылку на неё: `DATABASE_URL=${{Postgres.DATABASE_URL}}`. Бот сам переведёт адрес на драйвер asyncpg.
   Можно обойтись SQLite, но тогда подключите Volume с путём монтирования `/app/data`, иначе база пропадёт при каждом деплое.
4. В Variables задайте `BOT_TOKEN` и `ADMIN_ID`.
5. Сервису не нужен публичный домен: бот работает через polling. Держите ровно 1 реплику, иначе Telegram вернёт ошибку конфликта getUpdates.
6. После деплоя откройте логи. Через 10–30 секунд в них должны появиться строки вида `alberlet: 960 listings, 960 new` (первый сбор занимает около 5 минут).
7. В Telegram напишите боту /parsers от имени админа: там видно время последней успешной проверки каждого источника.
8. Проверить парсер прямо на Railway можно командой в консоли сервиса: `python -m app.check_parser alberlet`.

Telegram Stars не требуют провайдера платежей и отдельного токена: инвойсы в валюте XTR работают сразу. Звёзды накапливаются на балансе бота в @BotFather. Команда /paysupport есть, как того требуют правила Telegram для ботов с оплатой.

## Состояние источников (проверено 10.12.2026)

- alberlet.hu: страницы отдаются обычным запросам, robots.txt разрешает `/kiado-alberlet`. Живой прогон: 40 страниц, 960 квартир за 283 с.
- ingatlan.com (Cloudflare, HTTP 403 `cf-mitigated: challenge`) и jofogas.hu (AWS WAF, HTTP 202 `x-amzn-waf-action: challenge`) блокируют автоматические запросы, поэтому их парсеры удалены.
