"""Quarterly recording review and approval-gated sync."""

import argparse
import hashlib
import json
import re
from pathlib import Path
from core import manifest


def prepare(data):
    region = data["region"]
    if not re.fullmatch("[a-z]{2}", region) or not re.fullmatch(
        "[12][0-9]{3}", str(data["year"])
    ):
        raise ValueError("region or year")
    quarter = f"{data['year']}-{data['season']}"

    def route(row):
        return "normal" if row["owner"] == quarter else "deferred"

    plan = manifest(data, route)
    selected = {}
    for row in data["themes"]:
        c = row.get("candidate") or {}
        if c.get("match_status") == "A" and route(row) == "normal":
            selected.setdefault(c["song_id"], c)
    plan.update(
        region=region,
        quarter=quarter,
        folder=data["folder"],
        name=data.get("name", plan["name"]),
        preview_only=data.get("mode") != "new",
        songs=[selected[i] for i in plan["ids"]],
    )
    for field in ("folder", "name"):
        if not isinstance(plan[field], str) or not plan[field].strip():
            raise ValueError(field)
    digest = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    return plan, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["preview", "search", "check", "apply"])
    parser.add_argument("file", type=Path)
    parser.add_argument("--query")
    parser.add_argument("--approved-sha256")
    args = parser.parse_args()
    data = json.loads(args.file.read_text(encoding="utf8"))
    plan, digest = prepare(data)
    if args.action == "preview":
        return plan
    if args.action == "search":
        import apple

        if not args.query:
            parser.error("--query required")
        response = apple.requests.get(
            apple.BASE + "/v1/catalog/" + plan["region"] + "/search",
            params=dict(term=args.query, types="songs", limit=15),
            headers=apple.headers(),
            timeout=25,
            allow_redirects=False,
        )
        response.raise_for_status()
        return [
            dict(
                song_id=x["id"],
                **{
                    k: x["attributes"].get(k)
                    for k in (
                        "name",
                        "artistName",
                        "albumName",
                        "durationInMillis",
                        "isrc",
                        "url",
                    )
                },
            )
            for x in response.json()["results"].get("songs", {}).get("data", [])
        ]
    approval = None
    if args.action == "apply":
        approval = args.approved_sha256
        if approval != digest:
            parser.error("explicit approval for this exact plan required")
    from apple import sync

    return sync(plan, digest, approval, Path.home() / ".anime-music-sync")


if __name__ == "__main__":
    try:
        print(json.dumps(main(), indent=2, ensure_ascii=False))
    except Exception as exc:
        message = str(exc) if type(exc) is ValueError else type(exc).__name__
        raise SystemExit(
            "Stopped. Check local state before retrying. " + message
        ) from None
