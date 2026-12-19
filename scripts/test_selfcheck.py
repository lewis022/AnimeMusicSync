import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import charts
import selfcheck


class ReviewTests(unittest.TestCase):
    def test_priority(self):
        html = ('<tr><th scope="rowgroup">Show</th><td class="season-role">OP</td>'
                '<td class="season-song">Song</td><td class="season-artist">Artist</td></tr>')
        row, = charts.parse(html, "primary")
        second = dict(row, sources=["second"])
        a, b = charts.merge_sources([row], [second, dict(second, role="ED")])
        self.assertEqual(a["sources"], ["primary", "second"])
        self.assertEqual((a["origin"], b["origin"]), ("atlas", "ranking"))
        self.assertIsNone(a["candidate"])

    def test_source_failure(self):
        with patch("charts.requests.get", side_effect=charts.requests.Timeout):
            result = charts.collect("2025-fall")
        self.assertEqual(len(result["issues"]), 2)
        self.assertFalse(result["themes"])

    def test_missing_reference(self):
        self.assertIsNone(selfcheck.score([], [])["isrc_percent"])

    def test_same_isrc_distinct_duration(self):
        song = dict(isrc="XXDEM2500001", song_id="1", durationInMillis=123000)
        score = selfcheck.score([song], [dict(song, durationInMillis=124000)] * 2)
        self.assertEqual((score["recordings"], score["isrc"], score["id_isrc_duration"]), (1, 1, 0))

    def test_recheck(self):
        data = json.loads((Path(__file__).resolve().parents[1] / "example.json").read_text())
        data.pop("mode")
        data["region"] = "jp"
        row = data["themes"][0]
        data["themes"] = [row]
        c = row["candidate"]
        c.update(name="Song", artistName="Singer", albumName="Album", durationInMillis=210000)
        def response(*args, **kwargs):
            self.assertIn("/catalog/jp/songs", args[0])
            a = dict(c, releaseDate="2025-06-01", playParams={"id": c["song_id"]})
            return Mock(status_code=200, json=lambda: dict(data=[dict(id=c["song_id"], attributes=a)]))
        with tempfile.TemporaryDirectory() as folder, patch("apple.requests.get", response):
            root = Path(folder)
            ref = root / "2025-winter-jp-reference.json"
            ref.write_text(json.dumps([dict(c, song_id="9", isrc="XXDEM2500009")]))
            with self.assertRaises(ValueError):
                selfcheck.require_checked(data, root)
            a = selfcheck.run(data, root, {})
            self.assertEqual(a["release_review"], [c["song_id"]])
            self.assertEqual(a["before"]["isrc_percent"], 0)
            c.update(song_id="9", isrc="XXDEM2500009")
            ref.unlink()
            with self.assertRaises(ValueError):
                selfcheck.require_checked(data, root)
            b = selfcheck.run(data, root, {})
            self.assertEqual(b["before"], a["before"])
            self.assertEqual(b["sample_ids"], a["sample_ids"])
            self.assertEqual(b["current"]["isrc_percent"], 100)
            data["reviewed"] = True
            selfcheck.require_checked(data, root)
            with patch("selfcheck.lookup", return_value={}):
                selfcheck.run(data, root, {})
            with self.assertRaises(ValueError):
                selfcheck.require_checked(data, root)
