import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
import apple
from sync import prepare


class Tests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(
            (Path(__file__).resolve().parents[1] / "example.json").read_text(
                encoding="utf8"
            )
        )
        self.data["mode"] = "new"
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan, self.key = prepare(self.data)

    def test_sort_dedupe_owner(self):
        self.assertEqual(self.plan["ids"], ["1", "2"])
        self.data["region"] = "jp"
        self.data["folder"] = "Other"
        self.assertNotEqual(prepare(self.data)[1], self.key)

    def test_unverified(self):
        self.data["themes"][0]["candidate"]["match_status"] = "B"
        self.assertEqual(prepare(self.data)[0]["ids"], ["1"])

    def test_reject(self):
        with patch.object(apple, "headers", side_effect=AssertionError):
            with self.assertRaises(ValueError):
                apple.sync(self.plan, self.key, "wrong", self.root)
            self.plan["preview_only"] = True
            with self.assertRaises(ValueError):
                apple.sync(self.plan, self.key, self.key, self.root)

    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            apple.select([dict(id="x", attributes=dict(name="A"))] * 2, "A")

    def pages(self, path, h):
        if path.endswith("storefront"):
            return [{"id": "cn"}]
        if "/catalog/" in path:
            song = self.plan["songs"][int(path[-1]) - 1]
            return [
                dict(id=path[-1], attributes=dict(isrc=song["isrc"], playParams=True))
            ]
        if path == apple.FOLDERS:
            return [dict(id="p.f", attributes=dict(name="Anime"))]
        if path.endswith("tracks"):
            return [dict(id=i, type="songs") for i in self.order]
        if path.endswith("children"):
            return [dict(id="p.a", attributes=dict(name=self.plan["name"]))]
        return []

    def run_sync(self, key):
        return apple.sync(self.plan, self.key, key, self.root)

    @patch.object(apple, "headers", return_value={})
    @patch.object(apple.time, "sleep")
    @patch.object(apple.requests, "post")
    def test_recovery(self, post, *_):
        self.order = ["2", "1"]
        with patch.object(apple, "pages", self.pages):
            self.run_sync(None)
            post.assert_not_called()
            post.return_value = Mock(status_code=201)
            post.return_value.json.return_value = {"data": [{"id": "p.a"}]}
            with self.assertRaises(ValueError):
                self.run_sync(self.key)
            self.order.reverse()
            self.assertEqual(self.run_sync(self.key), "p.a")
            post.assert_called_once()

    @patch.object(apple, "headers", return_value={})
    @patch.object(apple.requests, "post", side_effect=TimeoutError)
    def test_unknown(self, post, *_):
        with patch.object(apple, "pages", self.pages):
            self.run_sync(None)
            with self.assertRaises(TimeoutError):
                self.run_sync(self.key)
            with self.assertRaises((KeyError, ValueError)):
                self.run_sync(self.key)
            post.assert_called_once()
