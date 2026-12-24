import unittest
from sync import prepare
from charts import parse, chart
from themes import parse as mal


def row(i, role, evidence="credits"):
    return dict(anime_title_ja="作品", owner="2025-summer", role=role,
                title=str(i), artist="Demo", usage_evidence=evidence,
                sources=["fixture"], candidate=dict(match_status="A",
                version="studio", song_id=str(i), isrc=f"XXDEM25{i:05d}"))


def preview(rows):
    return prepare(dict(region="cn", year=2025, season="summer",
                        folder="Anime", themes=rows))[0]["ids"]


class VocalTests(unittest.TestCase):
    def test_roles(self):
        rows = [row(i, role, "user_recognition") for i, role in enumerate(
            ["CW", "IN", "IN", "CW", "CHAR", "IN", "IN"], 1)]
        self.assertEqual(preview(rows + [row(8,"ED"), row(9,"OP"), row(1,"IN")]),
                         ["9","8","2","3","6","7","1","5","4"])
        for role in ["BGM", "UNRELATED", "OST"]:
            with self.assertRaises(ValueError):
                preview([row(1, role)])

    def test_album_alone(self):
        for role in ["IN", "CW", "CHAR"]:
            for evidence in [None, "album"]:
                with self.assertRaises(ValueError):
                    preview([row(1, role, evidence)])
            self.assertEqual(preview([row(1, role, "episode")]), ["1"])

    def test_labels(self):
        for label, role in [("挿入歌2","IN"),("キャラクターソング","CHAR"),
                            ("C/W","CW"),("OP","OP"),("ED3","ED")]:
            body = f'<tr><th scope="rowgroup">A</th><td class="season-role">{label}</td><td class="season-song">S</td><td class="season-artist">B</td></tr>'
            self.assertEqual(next(parse(body, "fixture"))["role"], role)
            card = f'<h2><a href="/ja/anime/1/">A</a></h2><p class="mt0 dib">{label}</p><p>S</p><p>B</p>'
            self.assertEqual(next(chart(card))["role"], role)
        self.assertEqual(mal('js-theme-songs insert"><td><span class="theme-song-artist">S</span></td>')[0]["role"], "IN")
