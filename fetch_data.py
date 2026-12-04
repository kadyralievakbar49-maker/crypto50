#!/usr/bin/env python3
"""Сбор данных по топ-50 криптовалютам с CoinGecko API в data/coins.json.

Устойчиво к лимитам (429): сначала сохраняет «базовый» снимок (1 запрос),
затем медленно дотягивает подробности по каждой монете и сохраняет по ходу.
Даже если обогащение не удалось, базовый снимок с 50 монетами остаётся.

Запуск:  python3 fetch_data.py [--no-enrich] [--sleep 5]
Источник: https://www.coingecko.com (free API; опционально COINGECKO_API_KEY).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

BASE = "https://api.coingecko.com/api/v3"
PER_PAGE = 50
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "coins.json")

API_KEY = os.environ.get("COINGECKO_API_KEY") or os.environ.get("COINGECKO_DEMO_KEY")
USER_AGENT = "crypto50-prototype/1.0 (+https://example.local)"

SELECTION = "Топ-50 криптовалют по рыночной капитализации (market cap, USD), Bitcoin включён."


def http_get_json(url: str, retries: int = 3, rate_sleep: float = 8.0):
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if API_KEY:
        headers["x-cg-demo-api-key"] = API_KEY
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code == 429:
                wait = rate_sleep * attempt
                print(f"  429 rate-limit, ждём {wait:.0f}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            print(f"  HTTP {e.code} для {url}", file=sys.stderr)
            time.sleep(2 * attempt)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last_err = e
            print(f"  ошибка {e!r}, попытка {attempt}/{retries}", file=sys.stderr)
            time.sleep(2 * attempt)
    print(f"  ! не удалось получить {url}: {last_err}", file=sys.stderr)
    return None


def clean_links(links: dict) -> dict:
    def first_list(v):
        if isinstance(v, list):
            for item in v:
                if item:
                    return item
        return None

    repos = links.get("repos_url") or {}
    return {
        "homepage": first_list(links.get("homepage")),
        "whitepaper": links.get("whitepaper") or None,
        "blockchain_site": [x for x in (links.get("blockchain_site") or []) if x][:6],
        "official_forum": first_list(links.get("official_forum_url")),
        "announcement": first_list(links.get("announcement_url")),
        "github": [x for x in (repos.get("github") or []) if x],
        "subreddit": links.get("subreddit_url") or None,
        "twitter": ("https://twitter.com/" + links["twitter_screen_name"]) if links.get("twitter_screen_name") else None,
        "telegram": ("https://t.me/" + links["telegram_channel_identifier"]) if links.get("telegram_channel_identifier") else None,
        "chat": first_list(links.get("chat_url")),
        "facebook": links.get("facebook_username") or None,
    }


def fetch_detail(coin_id: str) -> dict:
    url = (
        f"{BASE}/coins/{coin_id}"
        "?localization=false&tickers=false&market_data=true"
        "&community_data=true&developer_data=true&sparkline=false"
    )
    data = http_get_json(url, retries=2) or {}
    if not data:
        return {}
    md = data.get("market_data") or {}
    return {
        "description_en": ((data.get("description") or {}).get("en") or "").strip(),
        "categories": [c for c in (data.get("categories") or []) if c],
        "genesis_date": data.get("genesis_date"),
        "hashing_algorithm": data.get("hashing_algorithm"),
        "block_time_in_minutes": data.get("block_time_in_minutes"),
        "coingecko_rank": data.get("coingecko_rank"),
        "coingecko_score": data.get("coingecko_score"),
        "developer_score": data.get("developer_score"),
        "community_score": data.get("community_score"),
        "liquidity_score": data.get("liquidity_score"),
        "public_interest_score": data.get("public_interest_score"),
        "watchlist_users": data.get("watchlist_users"),
        "sentiment_votes_up_percentage": data.get("sentiment_votes_up_percentage"),
        "sentiment_votes_down_percentage": data.get("sentiment_votes_down_percentage"),
        "links": clean_links(data.get("links") or {}),
        "asset_platform_id": data.get("asset_platform_id"),
        "platforms": {k: v for k, v in (data.get("platforms") or {}).items() if v},
        "contract_address": data.get("contract_address") or None,
        "extra_market": {
            "fully_diluted_valuation_usd": (md.get("fully_diluted_valuation") or {}).get("usd"),
            "total_value_locked_usd": (md.get("total_value_locked") or {}).get("usd"),
            "market_cap_to_tvl_ratio": md.get("mcap_to_tvl_ratio"),
            "price_change_percentage_14d": md.get("price_change_percentage_14d"),
            "price_change_percentage_60d": md.get("price_change_percentage_60d"),
            "price_change_percentage_200d": md.get("price_change_percentage_200d"),
            "max_supply": md.get("max_supply"),
            "total_supply": md.get("total_supply"),
            "circulating_supply": md.get("circulating_supply"),
        },
        "community_data": data.get("community_data") or {},
        "developer_data": data.get("developer_data") or {},
    }


def apply_fallbacks(coin: dict) -> dict:
    em = coin.get("extra_market") or {}
    for key, src in (("circulating_supply", "circulating_supply"),
                     ("total_supply", "total_supply"),
                     ("max_supply", "max_supply")):
        if coin.get(key) in (None, 0) and em.get(src):
            coin[key] = em[src]
    if coin.get("fully_diluted_valuation") in (None, 0) and em.get("fully_diluted_valuation_usd"):
        coin["fully_diluted_valuation"] = em["fully_diluted_valuation_usd"]
    return coin


def save(payload_coins, fetched_at, source="CoinGecko (https://www.coingecko.com)"):
    payload = {
        "source": source,
        "vs_currency": "usd",
        "fetched_at": fetched_at,
        "count": len(payload_coins),
        "selection": SELECTION,
        "coins": payload_coins,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUT)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-enrich", action="store_true", help="только базовый снимок, без покарточных запросов")
    ap.add_argument("--sleep", type=float, default=5.0, help="пауза между запросами карточек, сек")
    args = ap.parse_args()

    fetched_at = datetime.now(timezone.utc).isoformat()

    print("1) Получаю топ-50 по капитализации...", file=sys.stderr)
    markets_url = (
        f"{BASE}/coins/markets?vs_currency=usd&order=market_cap_desc"
        f"&per_page={PER_PAGE}&page=1&sparkline=false"
        "&price_change_percentage=1h,24h,7d,30d,1y"
    )
    markets = http_get_json(markets_url, retries=4)
    if not markets:
        # фолбэк: используем уже сохранённый снимок, если есть
        if os.path.exists(OUT):
            print("Список не получен, оставляю существующий data/coins.json.", file=sys.stderr)
            return 0
        print("Не удалось получить список монет.", file=sys.stderr)
        return 1
    markets = markets[:PER_PAGE]

    # сохраняем базовый снимок сразу
    base = [apply_fallbacks(dict(m)) for m in markets]
    save(base, fetched_at)
    print(f"   базовый снимок сохранён: {len(base)} монет", file=sys.stderr)

    if args.no_enrich:
        return 0

    print(f"2) Дотягиваю подробности ({args.sleep:.0f}s между запросами)...", file=sys.stderr)
    coins = [dict(m) for m in markets]
    for i, m in enumerate(markets, 1):
        cid = m["id"]
        print(f"  [{i:2d}/{len(markets)}] {m['name']} ({cid})", file=sys.stderr)
        detail = fetch_detail(cid)
        if detail:
            coins[i - 1] = apply_fallbacks({**coins[i - 1], **detail})
            save(coins, fetched_at)  # сохраняем по ходу
        time.sleep(args.sleep)

    save(coins, fetched_at)
    print(f"\nГотово: {len(coins)} монет -> {OUT}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
