import unittest
from pathlib import Path

from playstyle.analysis import summarize
from playstyle.inputs import Catalog, Game, Library, parse_catalog, parse_library, read_json

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.library = parse_library(read_json(EXAMPLES / "library.json", "library"))
        self.catalog = parse_catalog(read_json(EXAMPLES / "catalog.json", "catalog"))

    def test_sample_totals_and_order(self):
        result = summarize(self.library, self.catalog)
        self.assertEqual(result.total_titles, 6)
        self.assertEqual(result.played_titles, 4)
        self.assertEqual(result.zero_titles, 1)
        self.assertEqual(result.unknown_titles, 1)
        self.assertEqual(result.total_minutes, 60_000)
        self.assertEqual([g.minutes for g in result.played], [36_000, 15_000, 6_000, 3_000])

    def test_pending_and_unmatched_games_count_in_both_denominators(self):
        result = summarize(self.library, self.catalog)
        self.assertEqual(result.reviewed_minutes, 51_000)
        self.assertEqual(result.reviewed_titles, 2)
        self.assertEqual(result.pending_titles, 1)
        self.assertEqual(result.unmatched_titles, 1)
        self.assertEqual(result.time_coverage, 0.85)
        self.assertEqual(result.title_coverage, 0.5)

    def test_updated_catalog_changes_coverage_without_changing_playtime(self):
        reviews = {**self.catalog.reviews, ("steam", "427520"): "reviewed"}
        updated = Catalog("example-2", True, reviews)
        result = summarize(self.library, updated)
        self.assertEqual(result.total_minutes, 60_000)
        self.assertEqual(result.time_coverage, 0.95)
        self.assertEqual(result.title_coverage, 0.75)
        self.assertEqual(result.catalog_version, "example-2")

    def test_ids_are_scoped_to_the_platform_and_titles_can_repeat(self):
        games = (Game("01", "Same name", 1), Game("1", "Same name", 2))
        catalog = Catalog("v1", True, {("steam", "01"): "reviewed", ("other", "1"): "reviewed"})
        result = summarize(Library("steam", True, games), catalog)
        self.assertEqual(result.time_coverage, 1 / 3)
        self.assertEqual(result.title_coverage, 0.5)
        self.assertEqual(result.unmatched_titles, 1)

    def test_empty_catalog_is_zero_coverage_when_playtime_is_known(self):
        result = summarize(self.library, Catalog("empty", True, {}))
        self.assertEqual(result.time_coverage, 0)
        self.assertEqual(result.title_coverage, 0)
        self.assertEqual(result.unmatched_titles, 4)

    def test_no_positive_minutes_means_coverage_is_undefined(self):
        for games in [(), (Game("a", "A", 0), Game("b", "B", None))]:
            with self.subTest(games=games):
                result = summarize(Library("steam", True, games), self.catalog)
                self.assertIsNone(result.time_coverage)
                self.assertIsNone(result.title_coverage)
                self.assertEqual(result.played, ())

    def test_equal_times_are_ordered_consistently(self):
        games = (Game("a", "Zulu", 60), Game("b", "alpha", 60))
        first = summarize(Library("steam", True, games), self.catalog)
        second = summarize(Library("steam", True, games[::-1]), self.catalog)
        self.assertEqual(first, second)
        self.assertEqual(first.played[0].title, "alpha")


class ConcentrationTests(unittest.TestCase):
    def test_both_views_use_filtered_positive_lifetime_minutes(self):
        games = (Game("388080", "Overlay", 900), Game("1", "A", 60),
                 Game("2", "B", 20), Game("3", "C", 12), Game("4", "D", 8),
                 Game("5", "E", None, minutes_2weeks=90), Game("6", "F", 0))
        summary = summarize(Library("steam", False, games))
        data = summary.as_dict()["concentration"]
        self.assertEqual(data, {
            "top_three_minutes": 92, "top_three_share": 0.92, "remaining_minutes": 40,
            "next_two_minutes": 32, "next_two_share": 0.8,
        })
        self.assertEqual(summary.total_minutes, 100)
        self.assertIsNone(summary.time_coverage)

    def test_sparse_or_tied_libraries(self):
        games = tuple(Game(str(i), f"Game {i}", 1) for i in range(4))
        for size in range(4):
            self.assertIsNone(summarize(Library("steam", True, games[:size])).concentration)
        result = summarize(Library("steam", True, games[::-1]))
        self.assertEqual(result.concentration.next_two_share, 2 / 3)
        self.assertEqual(result.played[0].title, "Game 0")
