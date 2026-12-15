import json, os, re, time
from urllib.parse import urlsplit
import requests


def headers():
    if os.getenv("APPLEMUSIC_LEVEL") != "api":
        raise ValueError("Set APPLEMUSIC_LEVEL=api for online access")
    from applemusic_mcp.server import get_headers

    return get_headers()


BASE = "https://api.music.apple.com"
PATH = "/v1/me/library/playlists"


def pages(path, headers):
    link = path if path.startswith("/v1/catalog/") else path + "?limit=100"
    seen = set()
    while link:
        url = urlsplit(link)
        if url.path != path or url.netloc or url.scheme or link in seen:
            raise ValueError("pagination")
        seen.add(link)
        response = requests.get(
            BASE + link, headers=headers, timeout=25, allow_redirects=False
        )
        response.raise_for_status()
        body = response.json()
        if response.status_code != 200 or not isinstance(body["data"], list):
            raise ValueError("page")
        yield from body["data"]
        link = body.get("next")


FOLDERS = "/v1/me/library/playlist-folders"


def select(rows, name):
    hits = [p["id"] for p in rows if p["attributes"]["name"] == name]
    if len(hits) > 1:
        raise ValueError("ambiguous name")
    return hits[0] if hits else None


def create(h, path, state, payload):
    with state.open("x", encoding="utf8") as stream:
        json.dump({"pending": payload}, stream)
        stream.flush()
        os.fsync(stream.fileno())
    response = requests.post(
        BASE + path, headers=h, json=payload, timeout=40, allow_redirects=False
    )
    response.raise_for_status()
    (item,) = response.json()["data"]
    pid = item["id"]
    if not re.fullmatch(r"p\.[a-zA-Z0-9]+", pid):
        raise ValueError("response id")
    save(state, dict(created=pid, status=response.status_code, payload=payload))
    return pid


def save(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj), encoding="utf8")
    tmp.replace(path)


def sync(plan, digest, approved, directory):
    name, ids, folder = (plan[k] for k in ("name", "ids", "folder"))
    if not ids or plan["preview_only"] or approved is not None and approved != digest:
        raise ValueError("empty, preview only or approval mismatch")
    h = headers()
    region = plan["region"]
    if [x["id"] for x in pages("/v1/me/storefront", h)] != [region]:
        raise ValueError("region mismatch")
    for song in plan["songs"]:
        (item,) = pages(f"/v1/catalog/{region}/songs/{song['song_id']}", h)
        attrs = item["attributes"]
        if (
            item["id"] != song["song_id"]
            or attrs["isrc"] != song["isrc"]
            or not attrs.get("playParams")
        ):
            raise ValueError("catalog mismatch")
    fid = select(pages(FOLDERS, h), folder)
    pid = select(pages(PATH, h), name)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    state = directory / (digest + ".json")
    before = directory / (digest + ".before.json")
    snapshot = dict(plan=plan, folder=fid, playlist=pid)
    if state.exists():
        saved = json.loads(state.read_text()).get("created")
        if not saved:
            raise ValueError("pending write, reconcile manually")
        if pid and pid != saved:
            raise ValueError("playlist conflict")
        pid = saved
    elif pid:
        raise ValueError("existing playlist, reconcile manually")
    elif approved is None:
        save(before, snapshot)
        return {"approve": digest, "create_folder": not fid}
    else:
        if not before.exists() or json.loads(before.read_text()) != snapshot:
            raise ValueError("run preflight again")
        save(
            directory / (digest + ".approval.json"),
            dict(approved=digest, before=snapshot),
        )
    if not fid:
        if pid:
            raise ValueError("folder missing")
        import hashlib

        key = hashlib.sha256(folder.encode()).hexdigest()
        fid = create(
            h,
            FOLDERS,
            directory / ("folder-" + key + ".json"),
            {"attributes": {"name": folder}},
        )
        if select(pages(FOLDERS, h), folder) != fid:
            raise ValueError("folder readback")
    if not pid:
        pid = create(
            h,
            PATH,
            state,
            {
                "attributes": {"name": name},
                "relationships": {
                    "parent": {
                        "data": [{"type": "library-playlist-folders", "id": fid}]
                    },
                    "tracks": {"data": [{"type": "songs", "id": i} for i in ids]},
                },
            },
        )
    for delay in (0, 3, 8, 15):
        time.sleep(delay)
        children = list(pages(FOLDERS + "/" + fid + "/children", h))
        inside = select(children, name) == pid

        if inside:
            actual = [
                str(
                    t["id"]
                    if t["type"] == "songs"
                    else t["attributes"]["playParams"].get("catalogId")
                )
                for t in pages(PATH + "/" + pid + "/tracks", h)
            ]
            save(
                directory / (digest + ".read.json"),
                dict(folder=fid, playlist=pid, ids=actual),
            )
            if actual == ids:
                return pid
    raise ValueError("readback incomplete")
