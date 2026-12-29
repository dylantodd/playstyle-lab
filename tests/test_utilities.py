"""Keep accessory runtimes out of play history while explaining exclusions."""

import json
import unittest

from playstyle.__main__ import render
from playstyle.analysis import summarize
from playstyle.inputs import Catalog, Game, Library
from playstyle.report import render_html
from playstyle.utilities import SoftwareIndex


class UtilityTests(unittest.TestCase):
    def test_store_matches_are_scoped_to_steam_and_explained(self):
        apps = (Game("7820101", "Studio", 100), Game("1", "Puzzle", 50),
                Game("2", "Other tool", 30), Game("388080", "Overlay", 25))
        index = SoftwareIndex("checked", frozenset({"7820101", "388080", "7777777"}))
        summary = summarize(Library("steam", False, apps), software=index, exclude_steam_apps=frozenset({"2"}))
        self.assertEqual(summary.total_minutes, 50)
        self.assertEqual([app.reason for app in summary.excluded_utilities], ["steam", "manual", "steam"])
        for report in (render(summary), render_html(summary)):
            self.assertIn("Steam software", report)
            self.assertIn("Manual exclusion", report)
        for private_id in ("7820101", "7777777"):
            self.assertNotIn(private_id, json.dumps(summary.as_dict()))
        other = summarize(Library("other", True, apps), software=index)
        self.assertEqual(other.total_minutes, 205)
        self.assertEqual(other.software_lookup, "offline")

    def test_only_game_minutes_and_titles_enter_coverage(self):
        games = (
            Game("388080", "Renamed tool", 720, minutes_2weeks=33),
            Game("1", "Signal Valley", 90),
            Game("2", "Puzzle Camp", 30),
        )
        catalog = Catalog("trial", True, {
            ("steam", "388080"): "reviewed", ("steam", "1"): "reviewed",
        })
        result = summarize(Library("steam", True, games), catalog)
        self.assertEqual((result.total_titles, result.played_titles), (2, 2))
        self.assertEqual((result.total_minutes, result.reviewed_minutes), (120, 90))
        self.assertEqual((result.time_coverage, result.title_coverage), (0.75, 0.5))
        self.assertEqual(result.unmatched_titles, 1)
        self.assertEqual(result.played_before_and_within_2weeks, 0)
        self.assertEqual([row.game_id for row in result.history], ["1", "2"])
        self.assertEqual(result.excluded_utilities[0].game_id, "388080")
        self.assertEqual(result.excluded_utilities[0].minutes, 720)

    def test_match_platform_and_app_id_even_when_titles_overlap(self):
        for source, app_id in (("other", "388080"), ("steam", "123")):
            game = Game(app_id, "Borderless Gaming", 35)
            with self.subTest(source=source, app_id=app_id):
                result = summarize(Library(source, True, (game,)))
                self.assertEqual(result.excluded_utilities, ())
                self.assertEqual(result.total_minutes, 35)

    def test_zero_and_unknown_utilities_stay_out_of_all_activity(self):
        apps = (
            Game("388080", "Overlay", 0, minutes_2weeks=22),
            Game("431960", "Background", None, last_played_at=123),
        )
        result = summarize(Library("steam", True, apps), Catalog("trial", True, {}))
        self.assertEqual((result.zero_titles, result.unknown_titles, result.total_titles), (0, 0, 0))
        self.assertEqual(result.history, ())
        self.assertEqual(result.recent_conflicts, 0)
        self.assertEqual(len(result.excluded_utilities), 2)
        self.assertIsNone(result.time_coverage)
        self.assertIsNone(result.title_coverage)
        self.assertNotIn('type="radio"', render_html(result))

    def test_missing_names_use_display_labels_without_changing_the_snapshot(self):
        apps = (Game("629520", "629520", 30), Game("123", "123", None))
        result = summarize(Library("steam", True, apps), exclude_steam_apps=frozenset({"123"}))
        self.assertEqual([app.title for app in result.excluded_utilities], ["Soundpad", "Untitled utility"])
        self.assertEqual(apps[0].title, "629520")
        self.assertNotIn("629520", json.dumps(result.as_dict()))

    def test_outputs_preserve_a_separate_safe_record(self):
        games = (Game("431960", "Tool <b> & Co", 240), Game("1", "Orbit Town", 30))
        result = summarize(Library("steam", True, games))
        data = result.as_dict()
        self.assertEqual(data["excluded_utilities"][0]["minutes"], 240)
        self.assertNotIn("game_id", json.dumps(data))
        self.assertNotIn("431960", json.dumps(data))
        html = render_html(result)
        self.assertIn("Tool &lt;b&gt; &amp; Co", html)
        self.assertNotIn("Tool <b>", html)
        output = render(result)
        self.assertIn("Tool <b> & Co", output)
        self.assertRegex(output, r"Orbit Town\s+30 min\s+100%")
        self.assertNotRegex(output, r"Tool <b> & Co.*%")
