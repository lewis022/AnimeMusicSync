import json
from datetime import date
from pathlib import Path
import unittest
from unittest.mock import patch, Mock
import agent, apple
from ownership import route


class Workflow(unittest.TestCase):
    def test_dates(self):
        today = date(2026, 1, 1)
        for req, want in [
            ("帮我收集2026年7月动漫的oped保存到applemusic", [(2026, 3)]),
            ("2025年10月新番", [(2025, 4)]),
            ("2020年4月番", [(2020, 2)]),
            ("2018年冬季番", [(2018, 1)]),
            ("今年1月新番", [(2026, 1)]),
            ("上个季度的动漫", [(2025, 4)]),
            ("去年全年的动漫", [(2025, i) for i in range(1, 5)]),
            ("1999年12月", [(1999, 4)]),
            ("2031 spring", [(2031, 2)]),
        ]:
            self.assertEqual(agent.periods(req, today), want)
        for m in range(1, 13):
            self.assertEqual(agent.periods(f"2001年{m}月"), [(2001, (m - 1) // 3 + 1)])
        for bad in ["2026年0月", "2025年13月", "没有日期", "2024年1月和7月"]:
            with self.assertRaises(ValueError):
                agent.periods(bad, today)

    def test_english(self):
        self.assertTrue(agent.explicit("Save summer 2026 anime themes to Apple Music"))
        self.assertFalse(agent.explicit("Never save to Apple Music"))
        self.assertEqual(
            agent.periods("last year", date(2026, 2, 1)),
            [(2025, i) for i in range(1, 5)],
        )

    def test_authorization(self):
        self.assertTrue(agent.explicit("帮我收集2026年7月动漫的oped保存到applemusic"))
        for req in [
            "收集2024冬季番",
            "不要保存到Apple Music",
            "先预览再保存到Apple Music",
            "如果保存到Apple Music",
            "禁止写入苹果音乐",
            "Do not save to Apple Music",
            "暂缓保存到Apple Music",
            "怎么保存到Apple Music",
        ]:
            self.assertFalse(agent.explicit(req), req)

    def test_ownership(self):
        show = dict(
            startDate=dict(year=2025, month=4, day=5),
            endDate=dict(year=2025, month=9, day=27),
            season="SPRING",
            seasonYear=2025,
            episodes=24,
        )
        self.assertEqual(route(show, show, "2025-spring"), "full")
        self.assertEqual(route(show, show, "2025-summer"), "defer:2025-spring")

    @patch("agent.subprocess.run")
    def test_login(self, run):
        run.return_value.returncode = 0
        with (
            patch.object(apple, "headers", side_effect=[FileNotFoundError(), {}]),
            patch.object(apple, "pages", return_value=[{"id": "jp"}]),
        ):
            self.assertEqual(agent.account()[0], "jp")
        run.assert_called_once()

    @patch("agent.subprocess.run")
    def test_expired(self, run):
        run.return_value.returncode = 0
        err = apple.requests.HTTPError(response=Mock(status_code=401))
        with (
            patch.object(apple, "headers", return_value={}),
            patch.object(apple, "pages", side_effect=[err, [{"id": "cn"}]]),
        ):
            self.assertEqual(agent.account()[0], "cn")
        run.assert_called_once()

    @patch.object(apple, "sync")
    def test_automatic(self, sync):
        data = json.loads(
            (Path(__file__).resolve().parents[1] / "example.json").read_text(
                encoding="utf8"
            )
        )
        data["reviewed"] = True
        self.assertEqual(agent.finish(data, False, Path("."))["status"], "preview")
        sync.assert_not_called()
        sync.side_effect = [{"approve": "dummy"}, "p.abc", "p.abc"]
        self.assertEqual(agent.finish(data, True, Path("."))["playlist_id"], "p.abc")
        self.assertEqual(agent.finish(data, True, Path("."))["count"], 2)
        self.assertEqual(sync.call_count, 3)
        self.assertIsNone(sync.call_args_list[0].args[2])
        self.assertEqual(sync.call_args_list[1].args[1], sync.call_args_list[1].args[2])


class ReviewGate(unittest.TestCase):
    def test_consent_limits(self):
        for prefix in ("If I save", "Can you save", "Test save", "假如保存", "先看再保存"):
            self.assertFalse(agent.explicit(prefix + " winter 2024 to Apple Music"))

    def test_plan_templates(self):
        for q, season in enumerate(agent.SEASONS, 1):
            t = agent.template(2024, q)
            self.assertEqual(t["review"]["themes"][0]["owner"], "2024-" + season)
            self.assertFalse(t["review"]["scope_verified"])
            self.assertNotIn("mode", t["review"])
            self.assertEqual(t["candidate"]["version"], "studio")

    def test_preview_and_save(self):
        import tempfile
        import selfcheck
        data = json.loads((Path(__file__).resolve().parents[1] / "example.json").read_text())
        data.pop("mode")
        for row in data["themes"]:
            row["candidate"].update(name=row["title"], artistName="Demo", albumName="EP",
                                    durationInMillis=220000, releaseDate="2025-01-02")
        with tempfile.TemporaryDirectory() as d, patch("apple.sync") as write:
            root = Path(d)
            with self.assertRaisesRegex(ValueError, "entire batch"):
                agent.verify_review(data, root, False)
            data["reviewed"] = True
            with self.assertRaisesRegex(ValueError, "selfcheck"):
                agent.verify_review(data, root, False)
            live = {r["candidate"]["song_id"]: {k: r["candidate"][k] for k in
                    agent.CATALOG_FIELDS if k != "song_id"} for r in data["themes"]}
            with patch("selfcheck.lookup", return_value=live):
                selfcheck.run(data, root, {})
                agent.verify_review(data, root, False)
                self.assertEqual(agent.finish(data, False, root)["count"], 2)
                with self.assertRaisesRegex(ValueError, "seasonal"):
                    agent.verify_review(data, root, True)
                data["scope_verified"] = True
                with self.assertRaisesRegex(ValueError, "rerun"):
                    agent.verify_review(data, root, True)
                selfcheck.run(data, root, {})
                agent.verify_review(data, root, True)
                with self.assertRaises(ValueError):
                    agent.verify_review(dict(data, mode="preview_only"), root, True)
            write.assert_not_called()

    def test_review_fields(self):
        for row in ({"options": []}, {"candidate": {"match_status": "A"}}, {}):
            with self.assertRaises(ValueError):
                agent.verify_review(dict(reviewed=True, themes=[row]), Path("."), False)

    def test_skill_budget(self):
        skill = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf8")
        self.assertLessEqual(len(skill), 2000)
        for stage in ("plan", "account", "collect", "search", "selfcheck", "finish"):
            self.assertIn(stage, skill)
