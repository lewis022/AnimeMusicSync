"""Seasonal credits only. No catalog selection or write authority."""
import html
import re

import requests

from core import norm

LABELS = {"挿入歌": "IN", "INS": "IN", "Insert Song": "IN",
          "キャラクターソング": "CHAR", "キャラソン": "CHAR", "Character Song": "CHAR",
          "C/W": "CW", "カップリング曲": "CW"}


def credit(label):
    match = re.fullmatch(r"(.+?)\s*(\d*)", label.strip())
    if match:
        role = LABELS.get(match[1], match[1])
        if role in ("OP", "ED", "IN", "CHAR", "CW"):
            return role, int(match[2] or 1)


def parse(body, url):
    def clean(s):
        return ' '.join(html.unescape(re.sub('<[^>]*>', '', s)).split())
    work = None
    for tr in re.findall(r'<tr\b[^>]*>(.*?)</tr>', body, re.S):
        th = re.search(r'<th scope="rowgroup"[^>]*>(.*?)</th>', tr, re.S)
        if th:
            work = clean(th[1])
        fields = {k:clean(v) for k,v in re.findall(r'<td [^>]*class="season-(role|song|artist)"[^>]*>(.*?)</td>',tr,re.S)}
        tag = re.search(r'<span class="theme-tag [^>]*>([^<]+)</span>',tr)
        if tag:fields['role']=tag[1]
        role = credit(fields.get('role',''))
        if work and role and fields.get('song') and fields.get('artist'):
            yield dict(usage_notes=[clean(x) for x in re.findall(r'<small[^>]*>(.*?)</small>',tr,re.S)],anime_title_ja=work,role=role[0],sequence=role[1],
                       title=fields['song'],artist=fields['artist'],sources=[url],candidate=None)

def chart(body):
    parts=re.split(r'<h2[^>]*><a href="/ja/anime/(\d+)/"[^>]*>([^<]+)',body)
    for i in range(1,len(parts),3):
        aid,name,block=parts[i:i+3]
        for card in block.split('<p class="mt0 dib">')[1:]:
            fields=re.findall(r'^(.*?)</p>(?:</div>)?\s*<p[^>]*>(.*?)</p>(?:</div>)?\s*<p[^>]*>(.*?)</p>',card,re.S)
            if not fields:continue
            label,title,artist=[' '.join(html.unescape(re.sub('<[^>]+>','',v)).split()) for v in fields[0]]
            m=credit(label)
            if m and title and artist:
                yield dict(anime_title_ja=html.unescape(name),role=m[0],sequence=m[1],title=title.strip('「」'),artist=artist,sources=['https://animemusicranking.com/ja/anime/'+aid+'/'],candidate=None)

def merge_sources(primary, supplement):
    if not primary:
        raise ValueError("Oto Atlas missing")
    merged = {}
    for source, rows in (("atlas", primary), ("ranking", supplement)):
        for row in rows:
            key = tuple(norm(row[k]) for k in ("anime_title_ja", "role", "title", "artist")) + (row["sequence"],)
            if key not in merged:
                merged[key] = dict(row, origin=source, candidate=None, sources=list(row["sources"]))
            else:
                target = merged[key]
                target["sources"] = list(dict.fromkeys(target["sources"] + row["sources"]))
    return list(merged.values())



def collect(base):
    slug = base.replace("-fall", "-autumn")
    sources = {
        "atlas": f"https://oto-atlas.com/ja/anime/seasons/{slug}/",
        "ranking": f"https://animemusicranking.com/ja/season/{slug}/",
    }
    results, issues = {}, {}
    for key, url in sources.items():
        try:
            response = requests.get(url, timeout=25)
            response.raise_for_status()
            body = response.content.decode("utf8")
            rows = list(parse(body, url) if key == "atlas" else chart(body))
            if not rows:
                raise ValueError("no songs parsed")
            results[key] = rows
        except (requests.RequestException, ValueError) as exc:
            issues[key] = type(exc).__name__
    atlas = results.get("atlas", [])
    ranking = results.get("ranking", [])
    merged = merge_sources(atlas, ranking) if atlas else [
        dict(row, origin="ranking") for row in ranking
    ]
    return dict(primary="atlas", sources=sources, issues=issues,
                counts=dict(atlas=len(atlas), ranking=len(ranking)), themes=merged)
