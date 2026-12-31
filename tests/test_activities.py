"""Contract checks and cross-game comparisons using fictional records only."""

from datetime import date
from io import StringIO
import json
import sys
import unittest
from unittest.mock import call, patch

from playstyle.__main__ import main, render
from playstyle.activities import CATALOG, QUESTIONS
from playstyle.analysis import summarize
from playstyle.inputs import Game, Library
from playstyle.report import render_html
from playstyle.steam import SteamError


class ActivityTests(unittest.TestCase):
    def test_every_entry_has_sources_and_recognized_examples(self):
        self.assertEqual(CATALOG["source"], "steam")
        self.assertTrue(CATALOG["version"])
        date.fromisoformat(CATALOG["checked_on"])
        codes = set()
        for app_id, entry in CATALOG["games"].items():
            with self.subTest(app_id=app_id):
                self.assertRegex(app_id, r"^[1-9][0-9]*$")
                self.assertTrue(entry["sources"])
                self.assertTrue(all(url.startswith("https://") for url in entry["sources"]))
                self.assertTrue(entry["alternative"].strip())
                self.assertTrue(entry["title"].strip())
                self.assertTrue(entry["examples"])
                for code, scene in entry["examples"].items():
                    self.assertIn(code, QUESTIONS)
                    self.assertTrue(scene.strip())
                    codes.add(code)
        self.assertEqual(codes, QUESTIONS.keys())

    def test_match_platform_and_app_id_after_filtering_only(self):
        games = (Game("388080", "Overlay", 300), Game("294100", "Renamed", 50),
                 Game("427520", "Renamed", 30), Game("23", "Factorio", 10),
                 Game("289070", "Hidden", None, minutes_2weeks=50), Game("8930", "Zero", 0))
        self.assertIsNone(summarize(Library("other", True, games)).activities)
        result = summarize(Library("steam", True, games))
        view = result.activities.full
        self.assertEqual((view.mapped, view.played, view.mapped_minutes, view.minutes), (2, 3, 80, 90))
        self.assertIsNone(result.activities.without_first)
        self.assertIsNone(result.time_coverage)
        self.assertTrue(view.patterns)
        self.assertTrue(all(len(group.examples) == 2 for group in view.patterns))
        self.assertNotIn("294100", json.dumps(result.as_dict()))
        self.assertNotIn("game_id", json.dumps(result.as_dict()))
        self.assertNotIn("427520", render_html(result))
        self.assertEqual([gap.rank for gap in result.activities.gaps], [3])

    def test_only_repeated_examples_survive_removal(self):
        games = (Game("294100", "A", 40), Game("427520", "B", 30),
                 Game("8930", "C", 20), Game("1", "D", 10))
        report = summarize(Library("steam", True, games)).activities
        self.assertIn("automate", [p.code for p in report.full.patterns])
        other = report.without_first
        self.assertEqual((other.played, other.mapped, other.mapped_minutes, other.minutes), (3, 2, 50, 60))
        self.assertNotIn("automate", [p.code for p in other.patterns])
        self.assertIn("layout", [p.code for p in other.patterns])
        self.assertTrue(all(e.rank > 1 for p in other.patterns for e in p.examples))

    def test_unmapped_leader_and_empty_matches(self):
        games = (Game("7", "Unknown", 105), Game("427520", "Factory", 70),
                 Game("294100", "Colony", 35), Game("8", "Other", 15))
        report = summarize(Library("steam", True, games)).activities
        self.assertEqual(report.full.patterns, report.without_first.patterns)
        self.assertEqual(report.without_first.mapped_minutes, 105)
        self.assertEqual(report.without_first.minutes, 120)
        for subset in ((), (Game("7", "Never", 0),), (Game("8", "Unknown", None),)):
            self.assertIsNone(summarize(Library("steam", True, subset)).activities)
        unknown = summarize(Library("steam", True, games[:1]))
        self.assertEqual(unknown.activities.full.patterns, ())
        self.assertIn("0 of 1", render_html(unknown))

    def test_previews_escape_titles_and_render_without_active_content(self):
        games = (Game("294100", "<img> & test", 50), Game("427520", "Factory", 30))
        report = render_html(summarize(Library("steam", True, games)))
        self.assertIn("&lt;img&gt; &amp; test", report)
        self.assertNotIn("<img>", report)
        self.assertNotIn("<script", report)


class DiscoveryIntegrationTests(unittest.TestCase):
    def run_cli(self, *args):
        with patch.object(sys, "argv", ["playstyle", *args]), patch("sys.stdout", new_callable=StringIO) as out, \
                patch("sys.stderr", new_callable=StringIO) as err:
            main()
            return out.getvalue(), err.getvalue()

    def test_live_discovery_is_opt_in_and_never_promotes_drafts(self):
        games = (Game("388080", "Tool", 900), Game("8", "Skip", 800), Game("427520", "Factory", 400),
                 Game("9", "B", 10), Game("7", "D", 3), Game("6", "C", 5), Game("5", "A", 30))
        library = Library("steam", False, games)
        with patch("playstyle.__main__.fetch_library", return_value=library), \
                patch("playstyle.__main__.fetch_software_ids", return_value=frozenset({"8"})), \
                patch("playstyle.__main__.fetch_achievement_descriptions") as schema, \
                patch("sys.stdin.isatty", return_value=True), patch.dict("os.environ", {}, clear=True), \
                patch("getpass.getpass", side_effect=["my-profile", "test-key"] * 2):
            baseline, _ = self.run_cli("--steam", "--json")
            schema.assert_not_called()
            schema.side_effect = [("Build a road.", "Build 2 roads."), SteamError("private error"), ()]
            out, err = self.run_cli("--steam", "--suggest-activities", "--json")
            self.assertEqual(schema.call_args_list, [call(i, "test-key") for i in ("5", "9", "6")])
            for secret in ("my-profile", "test-key", "private error"):
                self.assertNotIn(secret, out + err)
        activities = json.loads(out)["activities"]
        self.assertEqual(activities["full"], json.loads(baseline)["activities"]["full"])
        self.assertEqual([gap["status"] for gap in activities["gaps"]], ["draft", "unavailable", "no_objectives"])
        self.assertEqual(activities["gaps"][0]["suggestions"], [["layout", "Build a road."]])

    def test_drafts_remain_escaped_and_unmapped(self):
        from playstyle.__main__ import _with_suggestions
        summary = summarize(Library("steam", False, (Game("73", "App", 9),)))
        with patch("playstyle.__main__.fetch_achievement_descriptions", return_value=("Build a road <img>.",)):
            result = _with_suggestions(summary, "key")
        self.assertIn("&lt;img&gt;", render_html(result))
        self.assertIn("Draft", render(result))
        self.assertEqual(result.activities.full.mapped, 0)

    def test_offline_sources_cannot_send_requests(self):
        with patch("playstyle.steam.HTTPSConnection") as https:
            for source in ([], ["--steam-demo"], ["--library", "examples/library.json"]):
                with self.assertRaises(SystemExit) as exc:
                    self.run_cli(*source, "--suggest-activities")
                self.assertEqual(exc.exception.code, 2)
            https.assert_not_called()
