"""One request per invocation. Never take authorization from collected metadata."""

import argparse, json, re, subprocess, sys, time, unicodedata
from datetime import date
from pathlib import Path

SEASONS = ("winter", "spring", "summer", "fall")


def periods(request, today=None):
    today = today or date.today()
    text = re.sub(r"\s+", "", unicodedata.normalize("NFKC", request).lower())
    offset = {
        "上个季度": -1,
        "上季度": -1,
        "本季度": 0,
        "这个季度": 0,
        "下个季度": 1,
        "上季": -1,
        "本季": 0,
        "下季": 1,
    }
    for word, delta in offset.items():
        if word in text:
            y, q = divmod(today.year * 4 + (today.month - 1) // 3 + delta, 4)
            return [(y, q + 1)]
    years = re.findall(r"(?<!\d)([12]\d{3})(?!\d)", text)
    if len(years) > 1:
        raise ValueError("multiple years")
    year = (
        int(years[0])
        if years
        else today.year
        + next(
            (
                v
                for k, v in {"lastyear": -1, "去年": -1, "前年": -2, "明年": 1}.items()
                if k in text
            ),
            0,
        )
    )
    if "lastyear" in text and any(k in text for k in SEASONS):
        text = text.replace("lastyear", "")
    if re.search("全年|整年|全年度|fullyear|lastyear", text):
        return [(year, q) for q in range(1, 5)]
    months = re.findall(r"(?<!\d)(\d{1,2})月", text)
    if months:
        if len(months) != 1 or not 1 <= int(months[0]) <= 12:
            raise ValueError("month")
        return [(year, (int(months[0]) - 1) // 3 + 1)]
    for i, key in enumerate(SEASONS):
        if key in text or re.search(
            "冬春夏秋"[i] + "(?:季|番)|q" + str(i + 1) + "|第" + "一二三四"[i] + "季度",
            text,
        ):
            return [(year, i + 1)]
    raise ValueError("specify month, season or full year")


def explicit(text):
    if re.search(r"\b(if|unless|suppose|would|could|can|should|demo|test|before|after|only|once|until|when)\b|假如|要是|是否|可否|举例|再决定|先看", text, re.I):
        return False
    text = re.sub(r"\s+", "", unicodedata.normalize("NFKC", text).lower())
    if re.search(
        r"不|别|暂缓|怎么|等我|先问|暂时|无需|请勿|不要|避免|取消|待确认|演示|测试|能不能|是否|怎样|禁止|取消|预览|仅收集|只收集|假设|例如|示例|如果|如何|能否|可以吗|[?？]|preview|don.t|not|never|without|example|howto|cancel|holdoff|before|onlycollect",
        text,
    ):
        return False
    return bool(
        re.search(
            r"(保存|写入|添加|同步|导入|存到|save|addto|sync).{0,100}(applemusic|苹果音乐)",
            text,
        )
    )


def account(login=True):
    import apple, requests

    try:
        h = apple.headers()
        (row,) = apple.pages("/v1/me/storefront", h)
        if not re.fullmatch("[a-z]{2}", row["id"]):
            raise ValueError("storefront")
        return row["id"], h
    except (FileNotFoundError, requests.HTTPError) as e:
        if (
            not login
            or isinstance(e, requests.HTTPError)
            and e.response.status_code not in (401, 403)
        ):
            raise
        cli = Path(sys.executable).with_name(
            "applemusic-mcp.exe" if sys.platform == "win32" else "applemusic-mcp"
        )
        cmd = [str(cli), "login"]
        if subprocess.run(cmd).returncode:
            if sys.platform != "darwin":
                raise ValueError("browser login failed")
            subprocess.run(cmd + ["--chrome"], check=True)
        return account(False)


def discover(year, q, base):
    import season, themes, apple
    from ownership import route

    import charts
    pending = True

    def collect_charts():
        nonlocal pending
        if pending:
            apple.save(Path("data") / (base + "-charts.json"), charts.collect(base))
            pending = False

    scope = season.collect(year, q, collect_charts)
    collect_charts()
    path = Path("data") / (base + "-scope.json")
    themes.run(path)
    out = path.with_name(base + "-scope-themes.json")
    credits = json.loads(out.read_text()) if out.exists() else {}
    rows = []
    for i, show in scope["shows"].items():
        row = credits.get(i, {})
        rows.append(
            dict(
                id=i,
                anime_title_ja=show["title"]["native"],
                source=row.get("source", show["siteUrl"]),
                status=row.get("status", "missing"),
                route=route(show, show, base),
                credits=row.get("themes", []),
            )
        )
    apple.save(Path("data") / (base + "-credits.json"), rows)
    return len(rows)


def search(data, h, checkpoint=None):
    import apple

    results = {}
    if checkpoint and checkpoint.exists():
        cached = json.loads(checkpoint.read_text(encoding="utf8"))
        if cached["region"] == data["region"]:
            results = cached["queries"]
    for row in data["themes"]:
        term = row.get("query") or row["title"] + " " + row["artist"]
        if term not in results:
            response = apple.requests.get(
                apple.BASE + "/v1/catalog/" + data["region"] + "/search",
                params=dict(term=term, types="songs", limit=12),
                headers=h,
                timeout=25,
                allow_redirects=False,
            )
            if response.status_code != 200:
                response.raise_for_status()
                raise ValueError("catalog redirect")
            results[term] = [
                dict(
                    song_id=x["id"],
                    **{
                        k: x["attributes"].get(k)
                        for k in (
                            "name",
                            "artistName",
                            "albumName",
                            "durationInMillis",
                            "releaseDate",
                            "isrc",
                            "url",
                        )
                    },
                )
                for x in response.json()
                .get("results", {})
                .get("songs", {})
                .get("data", [])
            ]
            if checkpoint:
                apple.save(checkpoint, dict(region=data["region"], queries=results))
            time.sleep(0.25)
        row["options"] = results[term]
    return data


def finish(data, save, home):
    import apple
    from sync import prepare

    data = dict(data, mode="new" if save else "preview_only")
    plan, key = prepare(data)
    report = dict(
        quarter=plan["quarter"],
        region=plan["region"],
        name=plan["name"],
        ids=plan["ids"],
        count=len(plan["ids"]),
        issues=data.get("issues", []),
        missing=[
            r["title"]
            for r in data["themes"]
            if r["owner"] == plan["quarter"]
            and (r.get("candidate") or {}).get("match_status") != "A"
        ],
    )
    if not save or not plan["ids"]:
        return dict(report, status="preview" if not save else "empty")
    if data.get("reviewed") is not True:
        raise ValueError("agent review incomplete")
    result = apple.sync(plan, key, None, home)
    if isinstance(result, dict):
        result = apple.sync(plan, key, key, home)
    return dict(
        report,
        status="verified",
        playlist_id=result,
        url="https://music.apple.com/library/playlist/" + result,
    )


CATALOG_FIELDS = ("song_id", "isrc", "name", "artistName", "albumName",
                  "durationInMillis", "releaseDate")


def template(year, q):
    season = SEASONS[q - 1]
    base = f"{year}-{season}"
    row = dict(anime_title_ja="", title="", artist="", role="OP", sequence=1,
               owner=base, sources=[], usage_evidence=None)
    return dict(review=dict(year=year, season=season, issues=[], themes=[row],
                            reviewed=False, scope_verified=False),
                candidate=dict(match_status="A", version="studio",
                               **dict.fromkeys(CATALOG_FIELDS)),
                reference={base + "-REGION-reference.json":
                           [dict.fromkeys(("song_id", "isrc", "durationInMillis"))]})


def verify_review(data, root, save):
    from selfcheck import require_checked
    if data.get("reviewed") is not True:
        raise ValueError("review the entire batch first")
    if save and (data.get("scope_verified") is not True or "mode" in data):
        raise ValueError("save needs a verified seasonal review without mode")
    for row in data["themes"]:
        if "options" in row:
            raise ValueError("remove search options")
        c = row.get("candidate")
        if c and (c.get("match_status") != "A" or not all(k in c for k in CATALOG_FIELDS)):
            raise ValueError("use the candidate template or omit uncertain selections")
        if not c and not data.get("issues"):
            raise ValueError("document missing selections in issues")
    require_checked(data, root)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=["plan", "account", "collect", "search", "selfcheck", "finish"])
    p.add_argument("request")
    p.add_argument("--save", action="store_true")
    p.add_argument("--quarter", type=int, choices=range(1, 5))
    p.add_argument("--folder", default="anime_song")
    p.add_argument("--name")
    args = p.parse_args()
    jobs = periods(args.request)
    save = args.save and explicit(args.request)
    if args.save and not save and args.stage == "finish":
        raise ValueError("save intent unclear; use preview")
    if args.stage == "plan":
        print(json.dumps(dict(periods=jobs, save=save, templates=[template(*job) for job in jobs])))
        return
    if args.quarter:
        jobs = [j for j in jobs if j[1] == args.quarter]
    if not jobs or len(jobs) > 1 and args.name:
        raise ValueError("quarter or playlist name")
    home = Path.home() / ".anime-music-sync"
    root = home / "data"
    root.mkdir(parents=True, exist_ok=True)
    import apple

    if args.stage == "account":
        print(account()[0])
        return
    for year, q in jobs:
        season = SEASONS[q - 1]
        base = f"{year}-{season}"
        review = root / (base + "-review.json")
        if args.stage == "collect":
            print(base, discover(year, q, base), root / (base + "-credits.json"))
            continue
        data = json.loads(review.read_text(encoding="utf8"))
        if data["year"] != year or data["season"] != season:
            raise ValueError("quarter mismatch")
        data.update(
            folder=args.folder,
            name=args.name or f"{year} {'冬春夏秋'[q - 1]}季番 OP&ED",
        )
        if args.stage == "search":
            region, h = account()
            data.update(region=region, reviewed=False)
            out = root / (base + "-options.json")
            checkpoint = root / (base + "-search.partial.json")
            apple.save(out, search(data, h, checkpoint))
            checkpoint.unlink(missing_ok=True)
            print(out)
            continue
        import selfcheck
        if args.stage == "selfcheck":
            region, headers = account()
            if region != data["region"]:
                raise ValueError("account changed")
            print(json.dumps(selfcheck.run(data, root, headers)))
            continue
        if save and data.get("mode") == "preview_only":
            raise ValueError("preview fixture is protected")
        if save and data["region"] != account()[0]:
            raise ValueError("account changed")
        verify_review(data, root, save)
        report = finish(data, save, home)
        apple.save(root / (base + "-report.json"), report)
        print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(
            str(exc) if type(exc) is ValueError else type(exc).__name__
        ) from None
