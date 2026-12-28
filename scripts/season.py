"""Build a review universe, never infer theme usage from a series date."""

import argparse, json
from datetime import date
from anilist_rate import gate, Limited, Paused
import requests
from pathlib import Path

root = Path.cwd()
record = print


def fetch(query):
    r = requests.post("https://graphql.anilist.co", json={"query": query}, timeout=25)
    if r.status_code == 429:
        raise Limited(r.headers)
    r.raise_for_status()
    doc = r.json()
    if doc.get("errors"):
        raise ValueError("AniList 返回错误，未保存本页")
    return doc["data"]["Page"], r.headers


def collect(year, s, other=None):
    (root / "data").mkdir(exist_ok=True)
    season = ["winter", "spring", "summer", "fall"][s - 1]
    lo = year * 10000 + (s * 3 - 2) * 100 + 1
    path = root / f"data/{year}-{season}-scope.json"
    today = date.today()
    current = year == today.year and s == (today.month - 1) // 3 + 1
    final = path
    if current and path.exists() and date.fromtimestamp(path.stat().st_mtime) < today:
        path = path.with_suffix(".pending")
    d = (
        json.loads(path.read_text(encoding="utf8"))
        if path.exists()
        else dict(
            year=year, season=season, coverage_status="partial", shows={}, pages={}
        )
    )
    filters = [
        f"season:{season.upper()},seasonYear:{year}",
        f"startDate_lesser:{lo},endDate_greater:{lo - 1}",
        f"startDate_lesser:{lo},status:RELEASING",
    ]
    for k, f in enumerate(filters):
        key = str(k)
        page = d["pages"].get(key, 1)
        while page:
            q = (
                '{Page(page:%d,perPage:50){pageInfo{hasNextPage} media(type:ANIME,countryOfOrigin:"JP",format_in:[TV,TV_SHORT,ONA],sort:ID,%s){id idMal season seasonYear episodes title{native} format startDate{year month day} endDate{year month day} status siteUrl}}}'
                % (page, f)
            )
            record(f"{year}-{season} AniList {key}/{page} GET data via GraphQL")
            try:
                p = gate.read(path.parent, lambda: fetch(q), record, other)
            except Paused as exc:
                raise SystemExit(str(exc)) from None
            for m in p["media"]:
                row = d["shows"].setdefault(str(m["id"]), dict(m, via=[]))
                row["via"].append(key)
            page = page + 1 if p["pageInfo"]["hasNextPage"] else None
            d["pages"][key] = page
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2))
            tmp.replace(path)
            record(f"{path.name} total={len(d['shows'])} next={page}")
    if path != final:
        path.replace(final)
    return d


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("year", type=int)
    p.add_argument("quarter", choices=range(1, 5), type=int)
    a = p.parse_args()
    collect(a.year, a.quarter)
