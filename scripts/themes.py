import json, re, html, time, sys, requests

record = print
from pathlib import Path


def parse(body):
    items = []
    for typ, section in re.findall(
        r'js-theme-songs (\w+)">(.*?)(?=js-theme-songs |\Z)', body, re.S
    ):
        role = {"opnening": "OP", "opening": "OP", "ending": "ED",
                "insert": "IN", "character": "CHAR", "coupling": "CW"}.get(typ)
        if not role:
            continue
        for cell in re.findall(
            r"<td[^>]*>((?:(?!</td>).)*?theme-song-artist.*?)</td>", section, re.S
        ):
            raw = cell.split("<input")[0]
            label = html.unescape(re.sub("<[^>]*>", "", raw))
            items.append(
                dict(
                    role=role,
                    credit=" ".join(label.split())[:350],
                )
            )
    return items


def run(path):
    shows = json.loads(path.read_text())["shows"]
    out = path.with_name(path.stem + "-themes.json")
    data = json.loads(out.read_text()) if out.exists() else {}
    for i, x in shows.items():
        if i in data and data[i]["status"] != "error":
            continue
        mid = x["idMal"]
        row = dict(title=x["title"]["native"], themes=[], status="no_mapping")
        if mid:
            url = f"https://myanimelist.net/anime/{mid}"
            row["source"] = url
            try:
                r = requests.get(url, timeout=10)
                if r.status_code in (403, 429):
                    record(f"MAL {i} {r.status_code} stop")
                    break
                r.raise_for_status()
                row["themes"] = parse(r.text)
                row["status"] = "review" if row["themes"] else "unverified"
            except requests.RequestException:
                row["status"] = "error"
            time.sleep(1)
        data[i] = row
        tmp = out.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2))
        tmp.replace(out)
    record(
        f"{out.name} rows={len(data)} credits={sum(len(x['themes']) for x in data.values())}"
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
