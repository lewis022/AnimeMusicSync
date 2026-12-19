"""Read-only comparison of the first and current seasonal reviews."""
import hashlib
import json
import random
from datetime import date

import apple
from sync import prepare


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def identity(data):
    return digest({k: v for k, v in data.items() if k != "reviewed"})


def score(tracks, refs):
    by_code = {t["isrc"]: t for t in tracks}
    expected = {t["isrc"] for t in refs}
    matches = expected.intersection(by_code)
    strict = {t["isrc"] for t in refs if t["isrc"] in matches and all(
        t[k] == by_code[t["isrc"]][k] for k in ("song_id", "durationInMillis")
    )}
    return dict(recordings=len(expected), isrc=len(matches), id_isrc_duration=len(strict),
                isrc_percent=round(100 * len(matches) / len(expected), 1) if expected else None,
                missing=sorted(expected - matches), edition_review=sorted(matches - strict))


def lookup(plan, headers):
    actual = {}
    fields = ("name", "artistName", "albumName", "isrc", "durationInMillis", "releaseDate")
    for start in range(0, len(plan["ids"]), 75):
        ids = plan["ids"][start:start + 75]
        response = apple.requests.get(
            apple.BASE + "/v1/catalog/" + plan["region"] + "/songs",
            params={"ids": ",".join(ids)}, headers=headers, timeout=25, allow_redirects=False,
        )
        if response.status_code != 200:
            response.raise_for_status()
            raise ValueError("catalog redirect")
        for item in response.json()["data"]:
            attrs = item["attributes"]
            if (attrs.get("playParams") or {}).get("id") == item["id"]:
                actual[item["id"]] = {k: attrs.get(k) for k in fields}
    return actual


def freeze(path, value):
    if not path.exists():
        with path.open("x", encoding="utf8") as f:
            json.dump(value, f)
    return json.loads(path.read_text(encoding="utf8"))


def prefix(plan):
    return plan["quarter"] + "-" + plan["region"]


def run(data, root, headers):
    plan, _ = prepare(data)
    if not plan["ids"]:
        raise ValueError("empty review")
    base = prefix(plan)
    tracks = plan["songs"]
    for song in tracks:
        if not all(song.get(k) for k in ("durationInMillis", "artistName", "albumName", "name")):
            raise ValueError("retain catalog metadata from search")
    first = freeze(root / (base + "-first.json"), data)
    seed = digest(first)
    original, _ = prepare(first)
    if prefix(original) != base:
        raise ValueError("baseline mismatch")
    lock = root / (base + "-baseline.json")
    reference = root / (base + "-reference.json")
    refs = []
    if not lock.exists() and reference.exists():
        refs = json.loads(reference.read_text(encoding="utf8"))
    baseline = freeze(lock, dict(seed=seed, refs=refs))
    if baseline["seed"] != seed:
        raise ValueError("first draft changed")
    refs = baseline["refs"]
    live = lookup(plan, headers)
    conflicts, late = [], []
    end = 3 * ("winter", "spring", "summer", "fall").index(data["season"]) + 3
    for song in tracks:
        i = song["song_id"]
        entry = live.get(i)
        if not entry or any(song.get(k) != entry[k] for k in entry if k != "releaseDate"):
            conflicts.append(i)
        if entry:
            released = date.fromisoformat(entry["releaseDate"]) if entry["releaseDate"] else None
            if not released or (released.year, released.month) > (int(data["year"]), end):
                late.append(i)
    report = dict(first_sha256=seed, review_sha256=identity(data),
                  before=score(original["songs"], refs), current=score(tracks, refs),
                  sample_ids=random.Random(seed).sample(original["ids"], min(20, len(original["ids"]))),
                  catalog_review=conflicts, release_review=late, total=len(tracks))
    apple.save(root / (base + "-selfcheck.json"), report)
    return report


def require_checked(data, root):
    plan, _ = prepare(data)
    path = root / (prefix(plan) + "-selfcheck.json")
    if not path.exists():
        raise ValueError("run selfcheck first")
    report = json.loads(path.read_text(encoding="utf8"))
    if report["review_sha256"] != identity(data) or report["catalog_review"]:
        raise ValueError("resolve conflicts and rerun selfcheck")
