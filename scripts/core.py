import re, unicodedata


def norm(t):
    return "".join(
        c for c in unicodedata.normalize("NFKC", t).casefold() if c.isalnum()
    )


def manifest(data, resolve):
    ids = []
    codes = {}
    seen = {}
    names = {}
    for t in sorted(
        data["themes"],
        key=lambda t: (
            norm(t["anime_title_ja"]),
            t["role"] == "ED",
            t.get("sequence", 1),
        ),
    ):
        c = t.get("candidate") or {}
        if c.get("match_status") != "A":
            continue
        if resolve(t) not in ("normal", "full"):
            continue
        if (
            c.get("version") != "studio"
            or not t["title"].strip()
            or not t["artist"].strip()
        ):
            raise ValueError("unverified version or metadata")
        if not re.fullmatch("[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", c["isrc"]):
            raise ValueError("ISRC")
        i, code = c["song_id"], c["isrc"]
        if (
            not i.isdecimal()
            or not code
            or t["role"] not in ("OP", "ED")
            or not t["sources"]
        ):
            raise ValueError("invalid A")
        if seen.setdefault(i, code) != code:
            raise ValueError("ID conflict")
        if code in codes:
            continue
        key = (norm(t["title"]), norm(t["artist"]), c.get("version", "studio"))
        if key in names:
            raise ValueError("possible duplicate")
        names[key] = code
        codes[code] = i
        ids.append(i)
    season = dict(winter="冬", spring="春", summer="夏", fall="秋")[data["season"]]
    return dict(name=f"{data['year']} {season}季番 OP&ED", ids=ids)
