#!/usr/bin/env python3
"""Обогащение data/coins.json описаниями/ссылками/тегами из CoinPaprika (бесплатно, без ключа).

Метрики (цена/капитализация/объём) остаются от CoinGecko. Заполняем только пустые поля.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request

API = "https://api.coinpaprika.com/v1"
HERE = os.path.dirname(os.path.abspath(__file__))
COINS = os.path.join(HERE, "data", "coins.json")
UA = {"User-Agent": "crypto50-prototype/1.0", "Accept": "application/json"}


def get(url: str, retries: int = 3):
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"  ! {e!r} (попытка {attempt})", file=sys.stderr)
            time.sleep(2 * attempt)
    return None


def first(v):
    if isinstance(v, list):
        for x in v:
            if x:
                return x
    return v or None


def match_id(coin, plist):
    name_l = (coin.get("name") or "").lower().strip()
    sym = (coin.get("symbol") or "").upper().strip()
    for p in plist:
        if p.get("name", "").lower().strip() == name_l:
            return p["id"]
    cands = [p for p in plist if p.get("symbol", "").upper() == sym and p.get("is_active", True)]
    cands.sort(key=lambda p: p.get("rank") or 10**9)
    return cands[0]["id"] if cands else None


def merge_links(cur: dict, d: dict) -> dict:
    cur = dict(cur or {})
    links = d.get("links") or {}
    ext = d.get("links_extended") or []

    def set_if(k, v):
        if v and not cur.get(k):
            cur[k] = v

    set_if("homepage", first(links.get("website")))
    set_if("github", links.get("source_code") or [x["url"] for x in ext if x.get("type") == "source_code"])
    set_if("subreddit", first(links.get("reddit")))
    set_if("facebook", first(links.get("facebook")))
    set_if("blockchain_site", links.get("explorer") or [x["url"] for x in ext if x.get("type") == "explorer"])
    wp = (d.get("whitepaper") or {}).get("link")
    set_if("whitepaper", wp)
    # twitter/telegram из links_extended
    for x in ext:
        t = (x.get("type") or "").lower()
        if t in ("twitter", "x") and not cur.get("twitter"):
            cur["twitter"] = x.get("url")
        if t == "telegram" and not cur.get("telegram"):
            cur["telegram"] = x.get("url")
    return cur


def main() -> int:
    with open(COINS, encoding="utf-8") as f:
        payload = json.load(f)
    coins = payload["coins"]

    print("Получаю список CoinPaprika...", file=sys.stderr)
    plist = get(f"{API}/coins") or []
    print(f"  {len(plist)} монет в списке", file=sys.stderr)

    enriched = 0
    for i, c in enumerate(coins, 1):
        pid = match_id(c, plist)
        print(f"[{i:2d}/{len(coins)}] {c['name']} -> {pid}", file=sys.stderr)
        if not pid:
            continue
        d = get(f"{API}/coins/{pid}") or {}
        if not d:
            continue

        if not (c.get("description_en") or "").strip() and d.get("description"):
            c["description_en"] = d["description"].strip()
        if not c.get("categories"):
            c["categories"] = [t["name"] for t in (d.get("tags") or []) if t.get("name")]
        else:
            # добавляем теги, которых ещё нет
            have = {x.lower() for x in c["categories"]}
            c["categories"] += [t["name"] for t in (d.get("tags") or []) if t.get("name") and t["name"].lower() not in have]
        if not c.get("genesis_date") and d.get("started_at"):
            c["genesis_date"] = d["started_at"][:10]
        if not c.get("hashing_algorithm") and d.get("hash_algorithm"):
            c["hashing_algorithm"] = d["hash_algorithm"]
        if not c.get("proof_type"):
            c["proof_type"] = d.get("proof_type")
        if d.get("open_source") is not None:
            c.setdefault("open_source", d.get("open_source"))
        if not c.get("development_status"):
            c["development_status"] = d.get("development_status")
        c["links"] = merge_links(c.get("links"), d)
        c["paprika_id"] = pid
        enriched += 1
        time.sleep(0.4)

    tmp = COINS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, COINS)
    print(f"\nОбогащено {enriched}/{len(coins)} монет.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
