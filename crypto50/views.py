"""Представление: рендерим простую HTML-страницу с 50 монетами."""
from __future__ import annotations

import json
from functools import lru_cache

from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render
from django.template.loader import render_to_string


# ---------- форматирование чисел ----------

def _num(v):
    try:
        if v is None or v == "":
            return None
        f = float(v)
        if f != f:  # NaN
            return None
        return f
    except (TypeError, ValueError):
        return None


def fmt_int(v):
    n = _num(v)
    return "—" if n is None else f"{n:,.0f}".replace(",", " ")


def fmt_price(v):
    n = _num(v)
    if n is None:
        return "—"
    if n == 0:
        return "$0"
    if n >= 1:
        return "$" + f"{n:,.2f}"
    if n >= 0.01:
        return "$" + f"{n:.4f}"
    # очень маленькие цены: до 8 значащих знаков
    s = f"{n:.10f}".rstrip("0").rstrip(".")
    return "$" + s


def fmt_pct(v):
    n = _num(v)
    if n is None:
        return "—"
    return f"{n:+.2f}%"


def pct_class(v):
    n = _num(v)
    if n is None:
        return "muted"
    return "pos" if n > 0 else "neg" if n < 0 else "muted"


def fmt_usd_short(v):
    n = _num(v)
    if n is None:
        return "—"
    a = abs(n)
    if a >= 1e12:
        return f"${n/1e12:,.2f} трлн"
    if a >= 1e9:
        return f"${n/1e9:,.2f} млрд"
    if a >= 1e6:
        return f"${n/1e6:,.2f} млн"
    if a >= 1e3:
        return f"${n/1e3:,.2f} тыс."
    return f"${n:,.2f}"


def fmt_supply(v):
    n = _num(v)
    return "—" if n is None else f"{n:,.0f}".replace(",", " ")


# ---------- сборка контекста ----------

@lru_cache(maxsize=1)
def _load_raw() -> dict:
    with open(settings.COINS_JSON, encoding="utf-8") as f:
        return json.load(f)


def build_coin(c: dict) -> dict:
    em = c.get("extra_market") or {}
    links = c.get("links") or {}
    price = _num(c.get("current_price"))
    cap = _num(c.get("market_cap"))
    vol = _num(c.get("total_volume"))
    circ = _num(c.get("circulating_supply"))
    total = _num(c.get("total_supply"))
    maxs = _num(c.get("max_supply"))
    fdv = _num(c.get("fully_diluted_valuation"))
    desc = (c.get("description_en") or "").strip()

    return {
        "rank": c.get("market_cap_rank"),
        "name": c.get("name"),
        "symbol": (c.get("symbol") or "").upper(),
        "id": c.get("id"),
        "image": c.get("image"),
        # цена
        "price": fmt_price(price),
        "price_raw": price,
        "high_24h": fmt_price(c.get("high_24h")),
        "low_24h": fmt_price(c.get("low_24h")),
        "ath": fmt_price(c.get("ath")),
        "ath_date": (c.get("ath_date") or "")[:10] or "—",
        "ath_change": fmt_pct(c.get("ath_change_percentage")),
        "ath_change_class": pct_class(c.get("ath_change_percentage")),
        "atl": fmt_price(c.get("atl")),
        "atl_date": (c.get("atl_date") or "")[:10] or "—",
        "atl_change": fmt_pct(c.get("atl_change_percentage")),
        "atl_change_class": pct_class(c.get("atl_change_percentage")),
        # изменения цены
        "ch_1h": fmt_pct(c.get("price_change_percentage_1h_in_currency")),
        "ch_1h_class": pct_class(c.get("price_change_percentage_1h_in_currency")),
        "ch_24h": fmt_pct(c.get("price_change_percentage_24h_in_currency", c.get("price_change_percentage_24h"))),
        "ch_24h_class": pct_class(c.get("price_change_percentage_24h_in_currency", c.get("price_change_percentage_24h"))),
        "ch_7d": fmt_pct(c.get("price_change_percentage_7d_in_currency")),
        "ch_7d_class": pct_class(c.get("price_change_percentage_7d_in_currency")),
        "ch_30d": fmt_pct(c.get("price_change_percentage_30d_in_currency")),
        "ch_30d_class": pct_class(c.get("price_change_percentage_30d_in_currency")),
        "ch_1y": fmt_pct(c.get("price_change_percentage_1y_in_currency")),
        "ch_1y_class": pct_class(c.get("price_change_percentage_1y_in_currency")),
        # капитализация / объём
        "market_cap": fmt_usd_short(cap),
        "market_cap_exact": "$" + fmt_int(cap) if cap is not None else "—",
        "market_cap_raw": cap or 0,
        "market_cap_change_24h": fmt_pct(c.get("market_cap_change_percentage_24h")),
        "market_cap_change_class": pct_class(c.get("market_cap_change_percentage_24h")),
        "volume_24h": fmt_usd_short(vol),
        "volume_24h_exact": "$" + fmt_int(vol) if vol is not None else "—",
        "fdv": fmt_usd_short(fdv),
        "tvl": fmt_usd_short(em.get("total_value_locked_usd")),
        "vol_mcap_ratio": (f"{(vol/cap*100):.2f}%" if cap and vol else "—"),
        # запасы
        "circulating_supply": fmt_supply(circ),
        "total_supply": fmt_supply(total),
        "max_supply": fmt_supply(maxs) if maxs is not None else "∞ (без лимита)",
        "max_supply_raw": fmt_supply(maxs) if maxs is not None else "—",
        "pct_issued": (f"{(circ/maxs*100):.2f}%" if circ and maxs else "—"),
        # мета
        "categories": c.get("categories") or [],
        "genesis_date": c.get("genesis_date") or "—",
        "hashing_algorithm": c.get("hashing_algorithm") or "—",
        "block_time": (f"{c.get('block_time_in_minutes')} мин" if c.get("block_time_in_minutes") else "—"),
        "asset_platform_id": c.get("asset_platform_id") or "—",
        "platforms": c.get("platforms") or {},
        "contract_address": c.get("contract_address"),
        "description": desc or "Описание не предоставлено источником.",
        "has_description": bool(desc),
        # ссылки
        "links": links,
        # сообщество / разработка
        "community": c.get("community_data") or {},
        "developer": c.get("developer_data") or {},
        "community_disp": _community(c.get("community_data") or {}),
        "developer_disp": _developer(c.get("developer_data") or {}),
        "watchlist_users": fmt_int(c.get("watchlist_users")),
        "coingecko_rank": c.get("coingecko_rank") or c.get("market_cap_rank"),
        "coingecko_score": (f"{_num(c.get('coingecko_score')):.1f}" if _num(c.get("coingecko_score")) is not None else "—"),
        "sentiment_up": (f"{_num(c.get('sentiment_votes_up_percentage')):.1f}%" if _num(c.get("sentiment_votes_up_percentage")) is not None else "—"),
        "sentiment_down": (f"{_num(c.get('sentiment_votes_down_percentage')):.1f}%" if _num(c.get("sentiment_votes_down_percentage")) is not None else "—"),
        "last_updated": (c.get("last_updated") or "")[:19].replace("T", " ") or "—",
    }




def _community(cm: dict) -> dict:
    keys = [
        ("twitter_followers", "Twitter/X подписчики"),
        ("reddit_subscribers", "Reddit подписчики"),
        ("reddit_average_posts_48h", "Reddit постов/48ч"),
        ("reddit_average_comments_48h", "Reddit комментов/48ч"),
        ("reddit_accounts_active_48h", "Reddit активных/48ч"),
        ("telegram_channel_user_count", "Telegram подписчики"),
        ("facebook_likes", "Facebook лайки"),
    ]
    return [(label, fmt_int(cm.get(k)) if _num(cm.get(k)) is not None else "—") for k, label in keys if k in cm]


def _developer(dv: dict) -> dict:
    keys = [
        ("stars", "GitHub stars"),
        ("forks", "GitHub forks"),
        ("subscribers", "GitHub watchers"),
        ("total_issues", "Issues всего"),
        ("closed_issues", "Issues закрыто"),
        ("pull_requests_merged", "PR смёрджено"),
        ("pull_request_contributors", "Контрибьюторы PR"),
        ("commit_count_4_weeks", "Коммиты/4 нед."),
    ]
    return [(label, fmt_int(dv.get(k)) if _num(dv.get(k)) is not None else "—") for k, label in keys if k in dv]

def build_context() -> dict:
    raw = _load_raw()
    coins = [build_coin(c) for c in raw.get("coins", [])]
    coins.sort(key=lambda x: (x["rank"] or 10**9))

    total_cap = sum(c["market_cap_raw"] for c in coins)
    bitcoin_cap = next((c["market_cap_raw"] for c in coins if c["id"] == "bitcoin"), 0)

    return {
        "coins": coins,
        "count": len(coins),
        "source": raw.get("source"),
        "fetched_at": (raw.get("fetched_at") or "")[:19].replace("T", " "),
        "selection": raw.get("selection"),
        "vs_currency": raw.get("vs_currency", "usd"),
        "total_cap": fmt_usd_short(total_cap),
        "bitcoin_dominance_top50": (f"{(bitcoin_cap/total_cap*100):.1f}%" if total_cap else "—"),
    }


def index(request):
    return render(request, "index.html", build_context())


def render_standalone() -> str:
    """Рендер в строку для генерации одиночного index.html."""
    return render_to_string("index.html", build_context())


@lru_cache(maxsize=1)
def _load_analysis() -> dict:
    import json as _json
    from django.conf import settings as _s
    path = str(_s.COINS_JSON).replace("coins.json", "analysis.json")
    try:
        with open(path, encoding="utf-8") as f:
            return _json.load(f)
    except FileNotFoundError:
        return {"reports": []}


def report(request):
    data = _load_analysis()
    return render(request, "report.html", data)


def render_report_standalone() -> str:
    return render_to_string("report.html", _load_analysis())
