# Crypto50 — прототип на Django

Учебный прототип по блокчейну: **50 криптовалют** (топ-50 по рыночной капитализации,
Bitcoin включён) с капитализацией и полной справкой по каждой монете на одной
простой HTML-странице.

Данные берутся с бесплатного **CoinGecko API** и складываются в `data/coins.json`.
База данных Django не используется.

## Требования

- Python 3.10+
- Django 5.2 (`pip install -r requirements.txt`)

## Быстрый старт

```bash
# 1. собрать данные по 50 монетам (нужен интернет)
python3 fetch_data.py
# 1b. (опц.) добавить описания/ссылки/теги из CoinPaprika, если CoinGecko лимитирует
python3 enrich_paprika.py
# 1c. аналитические отчёты + анализ цены -> data/analysis.json + output/REPORT.md
python3 analyze.py

# 2a. запустить сервер
python3 manage.py runserver
#     открыть http://127.0.0.1:8000/  (сводка) и /report (аналитические отчёты)

# 2b. ИЛИ сразу сгенерировать одиночный HTML без сервера
python3 render_static.py
#     открыть output/index.html
```

## Что на странице

- **Сводная таблица** топ-50: цена, изменения (1ч/24ч/7д/30д/1г), рыночная
  капитализация (точная + короткая), Δ капитализации 24ч, объём 24ч, запас в
  обращении, лимит эмиссии.
- **Подробные карточки** по каждой монете:
  - **капитализация**: market cap, FDV, TVL, отношение объём/капитализация;
  - **цена**: текущая, 24ч high/low, ATH/ATL + даты + % от них, динамика;
  - **эмиссия**: в обращении / total / max, % выпущено;
  - **блокчейн**: дата генезиса, алгоритм, время блока, сеть, контракт;
  - **категории**, официальное **описание** (источник: CoinGecko);
  - **ссылки**: сайт, whitepaper, explorer, GitHub, Twitter/X, Telegram, Reddit, форум;
  - **community/sentiment**: рейтинг, watchlist, голоса.

## Структура

```
crypto50/
  fetch_data.py        # сбор данных CoinGecko -> data/coins.json
  enrich_paprika.py    # обогащение описаниями/ссылками из CoinPaprika
  analyze.py           # аналитические отчёты + анализ цены -> analysis.json + REPORT.md
  render_static.py     # рендер одиночного HTML
  manage.py
  crypto50/
    settings.py urls.py views.py wsgi.py asgi.py
  templates/index.html # простой HTML-шаблон
  data/coins.json      # снимок данных (пример)
  output/index.html    # сводная страница
  output/report.html   # аналитические отчёты
  output/REPORT.md     # аналитические отчёты (Markdown)
```

## Примечания

- Курсы/капитализация меняются в реальном времени; в шапке стоит метка времени выгрузки.
- CoinGecko free API имеет лимиты запросов; скрипт сам делает паузы, ретраи и сохраняет снимок по ходу.
  Если CoinGecko лимитирует per-coin запросы, описания/ссылки можно добрать из CoinPaprika: `python3 enrich_paprika.py`.
  При желании укажите ключ: `COINGECKO_API_KEY=... python3 fetch_data.py`.
- «50 коинов-биткоинов» трактуем как **50 криптовалют по капитализации**.
  Если нужны именно 50 **форков Биткоина**, фильтр меняется одной строкой в `fetch_data.py`.
- Информация справочная, не инвестиционная рекомендация.

---

## Деплой на Vercel (через GitHub)

Репозиторий готов к импорту в Vercel.

**Вариант A — Django (WSGI).** `vercel.json` уже настроен: `@vercel/python` + `crypto50/wsgi.py`, `app = application`, `requirements.txt`, без БД. Данные (`data/*.json`) и шаблоны закоммичены. В Vercel: *Import project* → выбери этот репо → Framework preset оставь `Other`/`Django`. Статика вшита inline, коллектстатика не нужна. В Vercel я здесь не запускал — проверь билд; если засада с путями к `data/`, переключись на Вариант B.

**Вариант B — статика (100% надёжно).** Уже сгенерированы `output/index.html`, `output/report.html`. Скопируй содержимое `vercel.static.example.json` в `vercel.json`, задеплой — Vercel раздаёт папку `output/`. Ссылка «← сводная страница» на странице отчётов ведёт на `/`, в статике `output/` она откроет `index.html`. (В статике `href="/"` может не найти файл; поправь на `index.html`.)

Пересборка перед деплоем:
```bash
python3 fetch_data.py && python3 enrich_paprika.py && python3 analyze.py && python3 render_static.py
```
