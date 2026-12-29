"""Exercise the same report with demo, incomplete and personal inputs."""

import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from playstyle.__main__ import main, render
from playstyle.analysis import summarize
from playstyle.inputs import Catalog, Game, InputError, Library, parse_library
from playstyle.report import render_html, write_report
from playstyle.steam import SteamError, parse_owned_games
from playstyle.utilities import SoftwareIndex

ROOT = Path(__file__).resolve().parents[1]


def demo_response():
    return json.loads((ROOT / "examples/steam-owned-games.json").read_text(encoding="utf-8"))


class HistoryTests(unittest.TestCase):
    def test_recent_minutes_overlap_lifetime(self):
        result = summarize(parse_owned_games(demo_response()))
        self.assertEqual(result.total_minutes, 60_000)
        self.assertEqual(result.played_before_and_within_2weeks, 2)
        self.assertEqual(result.recent_conflicts, 0)
        self.assertEqual(result.played[0].game_id, "294100")
        self.assertNotIn("game_id", json.dumps(result.as_dict()))
        self.assertIn("2026-12-26", render(result))

    def test_unavailable_lifetime_does_not_erase_recent_play(self):
        game = Game("1234567", "Unlisted", None, None, 42)
        result = summarize(Library("steam", False, (game,)))
        self.assertIsNone(result.total_minutes)
        self.assertIsNone(result.time_coverage)
        self.assertEqual(result.played_titles, 0)
        self.assertEqual(result.played_before_and_within_2weeks, 0)
        self.assertIn("42 min", render_html(result))
        self.assertIn("Unlisted", render(result))
        self.assertNotIn("1234567", json.dumps(result.as_dict()))

    def test_recent_conflict_is_flagged_without_changing_lifetime_minutes(self):
        game = Game("1", "Discrepancy", 20, None, 70)
        result = summarize(Library("steam", False, (game,)))
        self.assertEqual(result.recent_conflicts, 1)
        self.assertEqual(result.total_minutes, 20)
        self.assertIn("exceed lifetime", render_html(result))
        self.assertEqual(result.played_before_and_within_2weeks, 0)

    def test_timestamp_and_recent_values_are_optional_strict_integers(self):
        for field, value in (("last_played_at", 2**32), ("last_played_at", True),
                             ("minutes_2weeks", -1), ("minutes_2weeks", 2.5)):
            with self.subTest(field=field, value=value), self.assertRaises(InputError):
                parse_library({"schema_version": 1, "source": "steam", "synthetic": True,
                               "games": [{"source_game_id": "1", field: value}]})

    def test_demo_review_cannot_grant_a_personal_library_coverage(self):
        library = Library("steam", False, (Game("294100", "RimWorld", 120),))
        for catalog in (None, Catalog("demo", True, {("steam", "294100"): "reviewed"})):
            result = summarize(library, catalog)
            self.assertIsNone(result.catalog_version)
            self.assertIsNone(result.time_coverage)
            self.assertIsNone(result.played[0].review)
            self.assertIn("RimWorld", render(result))
            self.assertIn("Coverage unavailable", render_html(result))
        self.assertEqual(summarize(library, Catalog("real", False, {})).time_coverage, 0)


class ReportTests(unittest.TestCase):
    def test_concentration_is_local_and_escapes_every_game_label(self):
        games = tuple(Game(str(i), f"<img>{i}", 5 - i) for i in range(4))
        summary = summarize(Library("other", False, games))
        html = render_html(summary)
        self.assertIn("Set aside &lt;img&gt;0", html)
        self.assertNotIn("<img>", html)
        self.assertNotIn("<script", html)
        self.assertIn("85.7%", html)
        self.assertIn("77.8%", render(summary))
        self.assertNotIn("Where your time goes", render_html(summarize(Library("other", False, games[:3]))))

    def test_question_requires_multiple_matching_games_in_top_three(self):
        games = (Game("294100", "Colony", 90), Game("251570", "Fort", 60),
                 Game("1", "Puzzle", 50), Game("2", "Runner", 20))
        question = "Which part would you replay?"
        report = render_html(summarize(Library("steam", False, games)))
        self.assertIn(question, report)
        self.assertIn("Coverage unavailable", report)
        self.assertNotIn(question, render_html(summarize(Library("other", False, games))))
        self.assertNotIn(question, render_html(summarize(
            Library("steam", False, games), exclude_steam_apps=frozenset({"251570"})
        )))
        lower = (Game("251570", "Fort", 5), games[0], *games[2:])
        self.assertNotIn(question, render_html(summarize(Library("steam", False, lower))))

    def test_html_shows_distinct_rankings_and_explicit_zero_before_unknown(self):
        html = render_html(summarize(parse_owned_games(demo_response())))
        lifetime, recent = html.split('class="recent"')
        self.assertLess(lifetime.index("RimWorld"), lifetime.index("7 Days to Die"))
        self.assertLess(recent.index("7 Days to Die"), recent.index("RimWorld"))
        self.assertLess(recent.index("Frostpunk"), recent.index("Factorio"))
        self.assertIn("2 games have recorded time both before and within", recent)

    def test_unsafe_text_is_escaped_and_game_ids_are_private(self):
        games = (Game("555000111", "555000111", 5), Game("2", "<img src=x> & $kind", 12))
        catalog = Catalog('<script>alert(1)</script>', False, {})
        result = summarize(Library("source<bad>", False, games), catalog)
        html = render_html(result)
        self.assertNotIn("555000111", html)
        self.assertIn("&lt;img src=x&gt; &amp; $kind", html)
        self.assertIn("SOURCE&lt;BAD&gt;", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script", html)
        self.assertNotIn("<img", html)
        self.assertIn("default-src 'none'", html)
        self.assertNotIn('href="http', html)

    def test_empty_library_has_no_time_window_switch_or_division(self):
        result = summarize(Library("steam", False, ()))
        self.assertNotIn('type="radio"', render_html(result))
        self.assertIn("Empty library", render(result))
        self.assertEqual(result.total_minutes, 0)

    def test_open_creates_new_files_and_handles_browser_failure(self):
        result = summarize(parse_owned_games(demo_response()))
        with tempfile.TemporaryDirectory() as directory:
            old = os.getcwd()
            try:
                os.chdir(directory)
                first = write_report(result)
                stderr = StringIO()
                with patch.object(sys, "argv", ["playstyle", "--open"]), \
                     patch("playstyle.__main__._load", return_value=result), \
                     patch("webbrowser.open", return_value=False) as browser, \
                     redirect_stdout(StringIO()), redirect_stderr(stderr):
                    main()
                files = set(Path("reports").glob("library-*.html"))
                self.assertEqual(len(files), 2)
                second, = files - {first}
                self.assertEqual(first.read_bytes(), second.read_bytes())
                browser.assert_called_once_with(second.resolve().as_uri())
                self.assertIn("Open the saved file", stderr.getvalue())
            finally:
                os.chdir(old)


class ImportCommandTests(unittest.TestCase):
    def run_command(self, *args):
        out, err = StringIO(), StringIO()
        with patch.object(sys, "argv", ["playstyle", *args]), redirect_stdout(out), redirect_stderr(err):
            main()
        return out.getvalue(), err.getvalue()

    def test_demo_needs_no_steam_or_interactive_input(self):
        with patch("playstyle.__main__.fetch_library") as fetch, patch("getpass.getpass") as prompt, \
             patch("playstyle.__main__.fetch_software_ids") as store:
            out, err = self.run_command("--steam-demo", "--json")
            data = json.loads(out)
            self.assertTrue(data["synthetic"])
            self.assertEqual(data["time_coverage"], 0.85)
            self.assertEqual(data["played_before_and_within_2weeks"], 2)
            self.assertEqual(err, "")
            fetch.assert_not_called()
            store.assert_not_called()
            prompt.assert_not_called()

    def test_additional_utility_ids_only_apply_to_one_run(self):
        out, err = self.run_command(
            "--steam-demo", "--json", "--exclude-steam-app", "427520", "--exclude-steam-app", "323190"
        )
        data = json.loads(out)
        self.assertEqual(err, "")
        self.assertEqual(len(data["excluded_utilities"]), 2)
        self.assertEqual(data["total_minutes"], 51_000)
        self.assertEqual((data["time_coverage"], data["title_coverage"]), (1, 1))
        original, _ = self.run_command("--steam-demo", "--json")
        self.assertEqual(json.loads(original)["total_minutes"], 60_000)

    def test_hidden_profile_and_local_key_stay_out_of_output(self):
        library = Library("steam", False, (Game("1", "Game", 60), Game("999", "Studio", 90)))
        for key_in_env in (True, False):
            env = {"STEAM_WEB_API_KEY": "test-secret"} if key_in_env else {}
            with self.subTest(key_in_env=key_in_env), patch.dict(os.environ, env, clear=True), \
                 patch("sys.stdin.isatty", return_value=True), \
                 patch("getpass.getpass", side_effect=["test-user", "test-secret"]), \
                 patch("playstyle.__main__.fetch_library", return_value=library) as fetch, \
                 patch("playstyle.__main__.fetch_software_ids", return_value=frozenset({"999"})) as store:
                out, err = self.run_command("--steam", "--json")
                fetch.assert_called_once_with("test-user", "test-secret")
                store.assert_called_once_with("test-secret")
                self.assertEqual(json.loads(out)["software_lookup"], "checked")
                self.assertEqual(json.loads(out)["total_minutes"], 60)
                self.assertEqual(json.loads(out)["excluded_utilities"][0]["reason"], "steam")
                self.assertIsNone(json.loads(out)["time_coverage"])
                self.assertNotIn("test-user", out + err)
                self.assertNotIn("test-secret", out + err)

    def test_store_failure_keeps_library_with_visible_fallback(self):
        library = Library("steam", False, (Game("1", "City", 25), Game("388080", "Tool", 65)))
        with patch("sys.stdin.isatty", return_value=True), patch("getpass.getpass", return_value="test"), \
             patch("playstyle.__main__.fetch_library", return_value=library), \
             patch("playstyle.__main__.fetch_software_ids", side_effect=SteamError("secret detail")):
            out, err = self.run_command("--steam", "--json")
            data = json.loads(out)
            self.assertEqual(data["software_lookup"], "unavailable")
            self.assertEqual(data["total_minutes"], 25)
            self.assertEqual(data["excluded_utilities"][0]["reason"], "built_in")
            self.assertNotIn("secret detail", out + err)
        summary = summarize(library, software=SoftwareIndex("unavailable"))
        for report in (render(summary), render_html(summary)):
            self.assertIn("software lookup unavailable", report)

    def test_wrong_arguments_do_not_echo_a_profile(self):
        for args in (("--steam", "test-user"), ("--steam=test-user",), ("--key", "test-user")):
            err = StringIO()
            with patch.object(sys, "argv", ["playstyle", *args]), redirect_stderr(err), \
                 self.assertRaises(SystemExit) as exc:
                main()
            self.assertEqual(exc.exception.code, 2)
            self.assertNotIn("test-user", err.getvalue())
