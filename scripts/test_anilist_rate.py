import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
import anilist_rate as rate
import season


class RateTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.gate = rate.Gate()
        clock = patch.object(rate, "time")
        self.clock = clock.start()
        self.addCleanup(clock.stop)
        self.clock.time.return_value = 1000
        self.clock.monotonic.return_value = 100

    def test_exhaust_and_restart(self) -> None:
        send = Mock(side_effect=rate.Limited({}))
        other = Mock()
        with self.assertRaises(rate.Paused):
            self.gate.read(self.root, send, Mock(), other)
        self.assertEqual(send.call_count, 4)
        other.assert_called_once()
        self.assertEqual(
            [c.args[0] for c in self.clock.sleep.call_args_list], [65, 130, 260]
        )
        rate.Gate().read(self.root, lambda: ("ok", {}), Mock())
        self.clock.sleep.assert_called_with(520)
        self.assertFalse((self.root / "anilist.retry").exists())

    def test_quota(self) -> None:
        for headers, wait in [
            ({}, 3),
            ({"X-RateLimit-Limit": "10"}, 6),
            ({"X-RateLimit-Remaining": "1"}, 30),
            ({"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1060"}, 61),
        ]:
            self.gate.read(self.root, Mock(return_value=("ok", headers)), Mock())
            self.gate.read(self.root, Mock(return_value=("ok", {})), Mock())
            self.clock.sleep.assert_called_with(wait)

    def test_headers(self) -> None:
        self.assertEqual(
            rate.delay({"Retry-After": "12", "X-RateLimit-Reset": "1020"}, 0), 21
        )
        self.assertEqual(
            rate.delay({"Retry-After": "nan", "X-RateLimit-Reset": "bad"}, 1), 130
        )

    def test_resume(self):
        limited = Mock(status_code=429, headers={"Retry-After": "7"})
        ok = Mock(status_code=200, headers={})
        ok.json.return_value = {
            "data": {"Page": {"media": [], "pageInfo": {"hasNextPage": False}}}
        }
        other = Mock()
        with (
            patch.object(season, "root", self.root),
            patch.object(season, "gate", self.gate),
            patch.object(season, "record"),
            patch.object(
                season.requests, "post", side_effect=[ok] + [limited] * 4 + [ok, ok]
            ) as post,
        ):
            with self.assertRaises(SystemExit):
                season.collect(2021, 2, other)
            path = self.root / "data/2021-spring-scope.json"
            self.assertEqual(json.loads(path.read_bytes())["pages"], {"0": None})
            self.clock.sleep.assert_called_with(8)
            other.assert_called_once()
            season.collect(2021, 2)
            season.collect(2021, 2)
            self.assertEqual(post.call_count, 7)
            self.assertEqual(post.call_args_list[1], post.call_args_list[5])
