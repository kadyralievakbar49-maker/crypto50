#!/usr/bin/env python3
"""Аналитический отчёт по 50 монетам из data/coins.json.

Никакой выдумки: цифры берём из источника; выводы помечаем как инференс;
неизвестное помечаем явно. Выходы: data/analysis.json + output/REPORT.md.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
COINS = os.path.join(HERE, "data", "coins.json")
OUT_JSON = os.path.join(HERE, "data", "analysis.json")
OUT_MD = os.path.join(HERE, "output", "REPORT.md")

# ---------- форматирование ----------

def num(v):
    try:
        if v is None or v == "":
            return None
        f = float(v)
        return f if f == f else None
    except (TypeError, ValueError):
        return None


def usd(v):
    n = num(v)
    if n is None:
        return "н/д"
    a = abs(n)
    if a >= 1e12:
        return f"${n/1e12:,.2f} трлн"
    if a >= 1e9:
        return f"${n/1e9:,.2f} млрд"
    if a >= 1e6:
        return f"${n/1e6:,.2f} млн"
    return f"${n:,.2f}"


def price(v):
    n = num(v)
    if n is None:
        return "н/д"
    if n >= 1:
        return f"${n:,.2f}"
    if n >= 0.01:
        return f"${n:.4f}"
    return "$" + f"{n:.10f}".rstrip("0").rstrip(".")


def pct(v):
    n = num(v)
    return "н/д" if n is None else f"{n:+.2f}%"


def integer(v):
    n = num(v)
    return "н/д" if n is None else f"{n:,.0f}".replace(",", " ")


# ---------- классификация ----------

FIAT_STABLE = {
    "usdt", "usdc", "dai", "pyusd", "usds", "usd1", "usdg", "rlusd", "usde",
    "usdf", "u", "fdusd", "tusd", "usdp", "gusd", "lusd", "frax",
}
RWA_STABLE = {"usyc", "usdy", "buidl", "eursafo", "usdm", "cusd", "ylds"}
GOLD = {"paxg", "xaut"}
MEME = {"doge", "shib", "pepe", "floki", "bonk", "wif", "meme", "memecore", "m"}
EXCHANGE = {"bnb", "okb", "leo", "cro", "kcs", "ht", "mx", "gate"}
ORACLE = {"link", "pyth", "band", "api3", "trb"}
L1 = {"eth", "sol", "ada", "avax", "dot", "near", "sui", "ton", "gram", "trx", "xrp",
      "bch", "ltc", "xmr", "zec", "hbar", "cc", "tao", "hype", "xlm", "figr_heloc"}

UNIVERSAL_DRIVERS = [
    "Макро и сентимент риска: спрос на Bitcoin/Ethereum, доля BTC, risk-on/risk-off, сила доллара, ставки/инфляция, регулирование.",
    "Рыночная структура: ликвидность бирж, глубина стакана, спот-объём, деривативы/фандинг, плечо и ликвидации, маркетмейкеры, листинги.",
    "Токеномика и предложение: эмиссия/инфляция, разлоки/вестинг, выкупы/сжигание, застейканные монеты, circulating vs total vs max, FDV.",
    "Спрос сети и фундаментал: активность, комиссии, TVL, доходность стейкинга, разработчики, реальные пользователи, партнёрства.",
    "Новости и события: апгрейды, листинги/делистинги, взломы, суды, ETF/институциональные потоки, релизы.",
]

BUCKET_DRIVERS = {
    "bitcoin": [
        "Дефицит и модель эмиссии: лимит 21 млн, halving каждые ~4 года, предложение растёт медленно.",
        "Безопасность сети и майнинг: хешрейт, затраты на энергию, сложность, экономика майнеров, безопасность PoW.",
        "Институциональный спрос: спотовые ETF, казначейства компаний, кастодианы, страхование, стейкинга/DeFi почти нет.",
        "Макро и «цифровое золото»: корреляция с риск-аппетитом, сила доллара, инфляция, доля доминирования BTC, новости регулирования.",
        "Ликвидность и деривативы: спот/фьючерсы/опционы, фандинг, плечо и ликвидации, потоки ETF.",
        "Экосистема поверх Биткоина (Lightning, Ordinals, BRC-20) влияет слабее базовой сети.",
    ],
    "stablecoin_fiat": [
        "Привязка (peg): механика погашения 1:1, арбитраж; отклонение от $1 = риск.",
        "Резервы: структура (кэш, облигации, коммерческая бумага, крипто), доходность резервов, прозрачность аттестаций, кастодиан.",
        "Эмиссия/погашение: приток = выпуск, отток = погашение; кросс-чейн мосты.",
        "Регулирование и доверие; сетевые эффекты (на каких сетях/биржах листинг).",
    ],
    "stablecoin_yield": [
        "Доходность базового актива (казначейские биллы/фонды, ставки ФРС), начисление yield, NAV.",
        "Привязка к $1 / единице фонда, редимпшн-механика, очереди, кастодиан и оракулы.",
        "Регулирование токенизированных фондов (RWA), аудит, юрисдикция эмитента.",
    ],
    "gold": [
        "Цена спотового золота (физическое золото в резерве), базис арбитража, комиссии.",
        "Кастодиан/аудит золота, право выкупа, транспорт/страховка, премия/скидка, сеть эмиссии.",
    ],
    "meme": [
        "Соц-сентимент и виральность, сообщество, мемы, инфлюенсеры; листинги и хайп-циклы.",
        "Предложение/разлоки и «дамп», низкая ликвидность, отсутствие фундаментала, whale-концентрация.",
    ],
    "exchange_token": [
        "Объёмы/комиссии биржи, доходы, выкупы/сжигание токена, полезность (скидки на комиссии), стейкинг.",
        "Конкуренция бирж, регулирование, риски биржи, листинги.",
    ],
    "oracle": [
        "Число интеграций и объём запросов данных, спрос DeFi, комиссии оракула, стейкинг и slashing, безопасность.",
    ],
    "gold_rwa": [],
    "l1": [
        "Активность сети, TVL, реальный спрос на блок-пространство, доходы, стейкинг/рестейкинг.",
        "Инфляция эмиссии vs сжигание комиссий, безопасность валидаторов, доля доминирования, экосистема приложений.",
    ],
    "token": [
        "Полезность токена, управление, распределение доходов, эмиссия/вестинг, спрос продукта.",
    ],
}

BUCKET_LABEL = {
    "bitcoin": "Bitcoin / цифровое золото",
    "stablecoin_fiat": "Стейблкоин (fiat-backed)",
    "stablecoin_yield": "Токенизированный RWA / yield-стейблкоин",
    "gold": "Токенизированное золото",
    "meme": "Meme-коин",
    "exchange_token": "Токен биржи",
    "oracle": "Оракул",
    "l1": "L1/смарт-контракт платформа",
    "token": "Проектный токен",
}


def classify(c: dict) -> str:
    sym = (c.get("symbol") or "").lower()
    name = (c.get("name") or "").lower()
    cats = " ".join(c.get("categories") or []).lower()
    p = num(c.get("current_price"))

    if sym == "btc":
        return "bitcoin"
    if sym in GOLD or "gold" in name:
        return "gold"
    if sym in FIAT_STABLE or "stablecoin" in cats or ("usd" in name and p and 0.95 <= p <= 1.05 and "yield" not in cats):
        # отделяем yield/RWA-стейблы
        if sym in RWA_STABLE or "yield" in cats or "money market" in cats or "tokenized" in cats:
            return "stablecoin_yield"
        return "stablecoin_fiat"
    if sym in RWA_STABLE or "money market" in cats or "tokenized" in name:
        return "stablecoin_yield"
    if sym in MEME or "meme" in cats:
        return "meme"
    if sym in EXCHANGE or "exchange" in cats:
        return "exchange_token"
    if sym in ORACLE or "oracle" in cats:
        return "oracle"
    if sym in L1 or "layer 1" in cats or "smart contract platform" in cats or sym in ("eth", "sol", "btc"):
        return "l1"
    return "token"


# ---------- сигналы ----------

def signals(c: dict) -> dict:
    price_n = num(c.get("current_price"))
    cap = num(c.get("market_cap"))
    vol = num(c.get("total_volume"))
    fdv = num(c.get("fully_diluted_valuation"))
    circ = num(c.get("circulating_supply"))
    maxs = num(c.get("max_supply"))
    total = num(c.get("total_supply"))
    ath = num(c.get("ath_change_percentage"))
    atl = num(c.get("atl_change_percentage"))
    em = c.get("extra_market") or {}

    return {
        "drawdown_from_ath_pct": ath,                     # отрицательное = просадка от ATH
        "rally_from_atl_pct": atl,                        # рост от исторического минимума
        "liquidity_volume_to_cap": (vol / cap) if cap and vol is not None else None,  # оборачиваемость/ликвидность
        "fdv_to_cap": (fdv / cap) if cap and fdv else None,   # >1 = потенциальное разводнение
        "pct_supply_issued": (circ / maxs * 100) if circ and maxs else None,           # % эмиссии уже выпущено
        "has_supply_cap": maxs is not None,                # есть ли лимит эмиссии
        "total_vs_circulating": (total / circ) if total and circ else None,            # запас вне обращения
        "tvl": num(em.get("total_value_locked_usd")),
        "momentum_24h": num(c.get("price_change_percentage_24h_in_currency", c.get("price_change_percentage_24h"))),
        "momentum_7d": num(c.get("price_change_percentage_7d_in_currency")),
        "momentum_30d": num(c.get("price_change_percentage_30d_in_currency")),
        "momentum_1y": num(c.get("price_change_percentage_1y_in_currency")),
    }


def drivers(c: dict, bucket: str, s: dict) -> dict:
    """От чего зависит цена: универсальное + по типу + data-derived сигналы + неизвестное."""
    derived = []
    if s["drawdown_from_ath_pct"] is not None and s["drawdown_from_ath_pct"] < -30:
        derived.append(f"Глубокая просадка от ATH ({s['drawdown_from_ath_pct']:.1f}%) — чувствительность к восстановлению/риску.")
    if s["liquidity_volume_to_cap"] is not None and s["liquidity_volume_to_cap"] < 0.01:
        derived.append(f"Низкая ликвидность: объём/капитализация ~{s['liquidity_volume_to_cap']*100:.2f}% — волатильнее, проскальзывание.")
    if s["fdv_to_cap"] is not None and s["fdv_to_cap"] > 1.2:
        derived.append(f"FDV/капитализация = {s['fdv_to_cap']:.2f} — перед нами значимое будущее разводнение (вестинг).")
    if s["pct_supply_issued"] is not None and s["pct_supply_issued"] < 80:
        derived.append(f"Выпущено {s['pct_supply_issued']:.0f}% от лимита — фоновая эмиссия может давить на цену.")
    if s["total_vs_circulating"] is not None and s["total_vs_circulating"] > 1.1:
        derived.append(f"Всего выпущено в {s['total_vs_circulating']:.2f}× больше, чем в обращении — есть запас вне обращения.")
    if not s["has_supply_cap"]:
        derived.append("Лимит эмиссии не задан (max_supply пуст) — инфляционный потенциал, зависит от политики эмиссии.")
    if s["momentum_30d"] is not None and abs(s["momentum_30d"]) > 15:
        derived.append(f"Сильный моментум 30д ({s['momentum_30d']:+.1f}%) — тренд/сентимент влияют сильнее.")

    unknown = [
        "Потоки на биржи/кошельки, балансы китов и концентрация (нет on-chain данных в этом снимке).",
        "Фандинг/открытый интерес по деривативам, ликвидации (нет данных).",
        "Активные адреса, реальные комиссии, доходы, TVL-динамика (если не в снимке).",
        "Официальные отчёты проекта, аудиты, роадмап, новости после даты снимка.",
    ]
    return {
        "universal": UNIVERSAL_DRIVERS,
        "by_type": BUCKET_DRIVERS.get(bucket, BUCKET_DRIVERS["token"]),
        "data_derived": derived,
        "unknown": unknown,
    }


def risks(c: dict, bucket: str, s: dict) -> list[str]:
    r = [
        "Высокая волатильность и риск полной потери капитала; цена ≠ фундаментал без доп. анализа.",
        "Ликвидность и проскальзывание на крупных объёмах; концентрация на биржах.",
        "Регуляторные риски (листинги/делистинги, суды, санкции, налоги).",
        "Технические риски: взломы, баги, оракулы, мосты, даунтайм.",
    ]
    if bucket in ("stablecoin_fiat", "stablecoin_yield"):
        r = [
            "Риск потери привязки (depeg); риск резервов/кастодиана и ликвидности погашения.",
            "Регуляторный/юридический риск эмитента; риск смарт-контрактов и мостов.",
            "Доходность резервов может снижаться; не гарантирована.",
        ]
    elif bucket == "gold":
        r = ["Цена следует за золотом + премия/базис; риски кастодиана/аудита; риски сети/мостов; ликвидность."]
    elif bucket == "bitcoin":
        r = [
            "Волатильность и циклы рынка; просадки от ATH; макро-шоки.",
            "Риски майнинга/энергии и безопасности; регуляторные/налоговые риски; ликвидность и рынок деривативов.",
        ]
    elif bucket == "meme":
        r = ["Экстремальная волатильность; нет фундаментала; whale-дамп; манипуляции; низкая ликвидность; риск scam."]
    if s["fdv_to_cap"] and s["fdv_to_cap"] > 1.5:
        r.append("Высокий FDV/капитализация — риск разводнения при разлоках.")
    if s["liquidity_volume_to_cap"] is not None and s["liquidity_volume_to_cap"] < 0.005:
        r.append("Очень низкая ликвидность.")
    return r


# ---------- сборка отчёта ----------

def fmt_changes(c):
    return {
        "1h": pct(c.get("price_change_percentage_1h_in_currency")),
        "24h": pct(c.get("price_change_percentage_24h_in_currency", c.get("price_change_percentage_24h"))),
        "7d": pct(c.get("price_change_percentage_7d_in_currency")),
        "30d": pct(c.get("price_change_percentage_30d_in_currency")),
        "1y": pct(c.get("price_change_percentage_1y_in_currency")),
    }


def build_report(c: dict) -> dict:
    bucket = classify(c)
    s = signals(c)
    em = c.get("extra_market") or {}
    cap = num(c.get("market_cap"))
    circ = num(c.get("circulating_supply"))
    maxs = num(c.get("max_supply"))
    total = num(c.get("total_supply"))
    fdv = num(c.get("fully_diluted_valuation"))
    links = {k: v for k, v in (c.get("links") or {}).items() if v}
    links_flat = []
    for k, v in links.items():
        if isinstance(v, list):
            for item in v:
                if item:
                    links_flat.append({"label": k, "url": item})
        elif v:
            links_flat.append({"label": k, "url": v})

    facts = {
        "rank": c.get("market_cap_rank"),
        "name": c.get("name"),
        "symbol": (c.get("symbol") or "").upper(),
        "id": c.get("id"),
        "bucket": BUCKET_LABEL.get(bucket, bucket),
        "price_usd": price(c.get("current_price")),
        "market_cap_usd": usd(cap),
        "market_cap_exact": ("$" + integer(cap)) if cap is not None else "н/д",
        "market_cap_change_24h": pct(c.get("market_cap_change_percentage_24h")),
        "volume_24h_usd": usd(c.get("total_volume")),
        "fdv_usd": usd(fdv),
        "tvl_usd": usd(em.get("total_value_locked_usd")),
        "circulating_supply": integer(circ),
        "total_supply": integer(total),
        "max_supply": integer(maxs) if maxs is not None else "без лимита",
        "pct_issued": (f"{circ/maxs*100:.1f}%" if circ and maxs else "н/д"),
        "high_24h": price(c.get("high_24h")),
        "low_24h": price(c.get("low_24h")),
        "ath": price(c.get("ath")),
        "ath_date": (c.get("ath_date") or "")[:10] or "н/д",
        "ath_change": pct(c.get("ath_change_percentage")),
        "atl": price(c.get("atl")),
        "atl_date": (c.get("atl_date") or "")[:10] or "н/д",
        "atl_change": pct(c.get("atl_change_percentage")),
        "genesis_date": c.get("genesis_date") or "н/д",
        "hashing_algorithm": c.get("hashing_algorithm") or "н/д",
        "proof_type": c.get("proof_type") or "н/д",
        "block_time": (f"{c.get('block_time_in_minutes')} мин" if c.get("block_time_in_minutes") else "н/д"),
        "network": c.get("asset_platform_id") or "собственный блокчейн / н/д",
        "categories": c.get("categories") or [],
        "last_updated": (c.get("last_updated") or "")[:19].replace("T", " ") or "н/д",
    }

    return {
        "facts": facts,
        "what_is_it": (c.get("description_en") or "").strip() or "Описание не предоставлено источником.",
        "description_source": "CoinGecko/CoinPaprika (оригинал на английском)",
        "changes": fmt_changes(c),
        "signals": s,
        "price_drivers": drivers(c, bucket, s),
        "risks": risks(c, bucket, s),
        "links": links,
        "links_flat": links_flat,
        "sources": ["CoinGecko API (/coins/markets, /coins/{id})", "CoinPaprika API (/v1/coins, /v1/coins/{id})"],
        "confidence": {
            "measured": "цена, капитализация, объём, запасы, FDV, ATH/ATL, изменения, даты, алгоритм, сеть, описание, ссылки — из источника на дату снимка.",
            "inferred": "классификация типа, производные сигналы (ликвидность, разводнение, % эмиссии), списки драйверов — аналитический вывод, не факт из источника.",
            "unknown": "on-chain потоки, концентрация китов, деривативы, реальные комиссии/доходы, официальные отчёты, новости после снимка — НЕ доступны в этом анализе.",
        },
    }


# ---------- Markdown ----------

def md_coin(r: dict) -> str:
    f = r["facts"]
    ch = r["changes"]
    pd = r["price_drivers"]
    lines = []
    lines.append(f"## {f['rank']}. {f['name']} ({f['symbol']}) — {f['bucket']}")
    lines.append("")
    lines.append(f"**Цена:** {f['price_usd']} · **Капитализация:** {f['market_cap_usd']} ({f['market_cap_exact']}) · "
                 f"**Δ кап 24ч:** {f['market_cap_change_24h']} · **Объём 24ч:** {f['volume_24h_usd']} · **FDV:** {f['fdv_usd']}")
    lines.append("")
    lines.append("### Что это такое")
    lines.append(r["what_is_it"])
    lines.append(f"_Источник описания: {r['description_source']}._")
    lines.append("")
    lines.append("### Ключевые показатели")
    rows = [
        ("Ранг по капитализации", f['rank']),
        ("Цена", f['price_usd']),
        ("Капитализация", f"{f['market_cap_usd']} ({f['market_cap_exact']})"),
        ("Объём 24ч", f['volume_24h_usd']),
        ("FDV", f['fdv_usd']),
        ("TVL", f['tvl_usd']),
        ("24ч high/low", f"{f['high_24h']} / {f['low_24h']}"),
        ("ATH", f"{f['ath']} ({f['ath_date']}) · {f['ath_change']} от ATH"),
        ("ATL", f"{f['atl']} ({f['atl_date']}) · {f['atl_change']} от ATL"),
        ("В обращении", f['circulating_supply']),
        ("Total supply", f['total_supply']),
        ("Max supply", f['max_supply']),
        ("Выпущено % от лимита", f['pct_issued']),
        ("Дата генезиса", f['genesis_date']),
        ("Алгоритм", f['hashing_algorithm']),
        ("Proof type", f['proof_type']),
        ("Время блока", f['block_time']),
        ("Сеть", f['network']),
        ("Категории (метки источника)", ", ".join(f['categories']) if f['categories'] else "н/д"),
        ("Обновлено", f['last_updated']),
    ]
    lines.append("| Показатель | Значение |")
    lines.append("|---|---|")
    for k, v in rows:
        lines.append(f"| {k} | {v} |")
    lines.append("")
    lines.append("### Динамика и моментум")
    lines.append(f"Δ цены: **1ч {ch['1h']} · 24ч {ch['24h']} · 7д {ch['7d']} · 30д {ch['30d']} · 1г {ch['1y']}**")
    lines.append("")
    sig = r["signals"]
    sig_lines = []
    if sig["drawdown_from_ath_pct"] is not None:
        sig_lines.append(f"- Просадка от ATH: {sig['drawdown_from_ath_pct']:.1f}%")
    if sig["liquidity_volume_to_cap"] is not None:
        sig_lines.append(f"- Объём/капитализация (ликвидность): {sig['liquidity_volume_to_cap']*100:.2f}%")
    if sig["fdv_to_cap"] is not None:
        sig_lines.append(f"- FDV/капитализация: {sig['fdv_to_cap']:.2f}")
    if sig["pct_supply_issued"] is not None:
        sig_lines.append(f"- Выпущено % от лимита: {sig['pct_supply_issued']:.1f}%")
    sig_lines.append(f"- Лимит эмиссии: {'есть' if sig['has_supply_cap'] else 'нет'}")
    if sig["tvl"]:
        sig_lines.append(f"- TVL: {usd(sig['tvl'])}")
    lines.append("**Измеримые сигналы (факты/производные):**")
    lines.extend(sig_lines or ["- н/д"])
    lines.append("")
    lines.append("### От чего зависит цена")
    lines.append("_Универсально для крипто + специфика типа + что видно из данных. Это анализ, не гарантия._")
    lines.append("")
    lines.append("**Универсальные драйверы:**")
    lines += [f"- {x}" for x in pd["universal"]]
    lines.append("")
    lines.append(f"**Специфика типа ({f['bucket']}):**")
    lines += [f"- {x}" for x in pd["by_type"]]
    if pd["data_derived"]:
        lines.append("")
        lines.append("**Сигналы из данных этой монеты:**")
        lines += [f"- {x}" for x in pd["data_derived"]]
    lines.append("")
    lines.append("### Риски")
    lines += [f"- {x}" for x in r["risks"]]
    lines.append("")
    lines.append("### Что мы НЕ видим (нельзя утверждать)")
    lines += [f"- {x}" for x in pd["unknown"]]
    lines.append("")
    if r["links"]:
        lines.append("### Ссылки")
        for k, v in r["links"].items():
            if isinstance(v, list):
                for item in v:
                    lines.append(f"- {k}: {item}")
            else:
                lines.append(f"- {k}: {v}")
        lines.append("")
    lines.append("---")
    lines.append("")
    return "\n".join(lines)


HEADER = """# Аналитические отчёты по топ-50 криптовалютам

- **Снимок данных:** {fetched}
- **Метод:** реальные данные CoinGecko + CoinPaprika; цифры — из источника; выводы помечены как *анализ/инференс*; неизвестное — явно.
- **Выбор:** топ-50 по рыночной капитализации (USD), Bitcoin включён; список меняется во времени.
- **Валюта:** USD. **Не инвестиционная рекомендация.**

## От чего зависит цена криптовалюты (общая картина)

Цена монеты — это равновесие спроса и предложения в данный момент, а не только «фундаментал». Сильнее всего влияют:

{universal}

Дополнительно сильно влияют **макро** (ставки, доллар, риск-аппетит, регулирование), **Биткоин-фактор** (корреляция с BTC и долей доминирования), **ликвидность и структура рынка** (спот/деривативы, плечо, ликвидации, маркетмейкеры), **предложение** (эмиссия, разлоки, сжигание, стейкинг-локи), **новости/события** и **сентимент**. У разных типов монет главные драйверы разные (стейблкоин — peg/резервы; токенизированный фонд — доходность/NAV; золото — цена золота; meme — соц-сентимент; биржа — объёмы/выкупы; L1 — активность/TVL/эмиссия).

**Честность данных.** «Измерено» — цифры из источника на дату снимка. «Анализ» — наши выводы/производные. «Не видно» — то, чего нет в этом снимке (on-chain потоки, концентрация китов, деривативы, официальные отчёты проектов, новости после снимка, реальные комиссии/доходы). Мы **не выдумываем** причины движения цены и не подтверждаем причинность по одним ценам.

---

"""


def main() -> int:
    with open(COINS, encoding="utf-8") as f:
        payload = json.load(f)
    coins = payload["coins"]
    reports = [build_report(c) for c in sorted(coins, key=lambda x: x.get("market_cap_rank") or 999)]

    fetched = payload.get("fetched_at", "")[:19].replace("T", " ")
    total_cap = sum(num(c.get("market_cap")) or 0 for c in coins)
    universal_md = "\n".join(f"{i}. {x}" for i, x in enumerate(UNIVERSAL_DRIVERS, 1))

    md = HEADER.format(fetched=fetched or "н/д", universal=universal_md)
    md += f"**Суммарная капитализация топ-50:** {usd(total_cap)}. **Монет:** {len(coins)}.\n\n---\n\n"
    md += "\n".join(md_coin(r) for r in reports)

    os.makedirs(os.path.dirname(OUT_MD), exist_ok=True)
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write(md)

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "source_snapshot": payload.get("fetched_at"),
            "count": len(reports),
            "total_market_cap_usd": total_cap,
            "universal_price_drivers": UNIVERSAL_DRIVERS,
            "note": "Цифры из источника; выводы — анализ; неизвестное помечено. Не инвестиционная рекомендация.",
            "reports": reports,
        }, f, ensure_ascii=False, indent=2)

    print(f"Отчётов: {len(reports)} -> {OUT_MD} (+ {OUT_JSON})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
