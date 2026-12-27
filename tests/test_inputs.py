import unittest

from playstyle.inputs import InputError, parse_catalog, parse_library


def snapshot(*games):
    return {"schema_version": 1, "source": "steam", "synthetic": True, "games": list(games)}


def catalog(*entries):
    return {"catalog_version": "demo", "synthetic": True, "entries": list(entries)}


class ValidationTests(unittest.TestCase):
    def test_missing_time_and_title(self):
        data = snapshot({"source_game_id": "123"}, {"source_game_id": "124", "minutes": 0})
        first, second = parse_library(data).games
        self.assertIsNone(first.minutes)
        self.assertEqual(first.title, "123")
        self.assertEqual(second.minutes, 0)

    def test_minutes_must_be_whole_nonnegative_numbers_or_null(self):
        for value in (-1, 1.0, 1.5, True, False, "15", [], {}):
            with self.subTest(value=value), self.assertRaisesRegex(InputError, "minutes"):
                parse_library(snapshot({"source_game_id": "1", "minutes": value}))

    def test_invalid_game_fields(self):
        for game in [None, {}, {"source_game_id": 1}, {"source_game_id": " "},
                     {"source_game_id": "1", "title": []}]:
            with self.subTest(game=game), self.assertRaises(InputError):
                parse_library(snapshot(game))

    def test_snapshot_metadata_and_structure(self):
        for field, value in (("schema_version", 2), ("schema_version", True),
                             ("source", ""), ("synthetic", 1), ("games", {})):
            with self.subTest(field=field, value=value), self.assertRaises(InputError):
                parse_library({**snapshot(), field: value})

    def test_duplicate_library_id_is_rejected_even_with_a_new_name(self):
        game = {"source_game_id": "1", "title": "Old title", "minutes": 20}
        with self.assertRaisesRegex(InputError, "duplicate"):
            parse_library(snapshot(game, {**game, "title": "New title"}))

    def test_catalog_allows_same_id_on_another_platform_only(self):
        row = {"source": "steam", "source_game_id": "1", "review": "pending"}
        result = parse_catalog(catalog(row, {**row, "source": "other"}))
        self.assertEqual(len(result.reviews), 2)
        with self.assertRaisesRegex(InputError, "duplicate"):
            parse_catalog(catalog(row, {**row, "review": "reviewed"}))

    def test_incorrect_catalog_structure_or_status_is_rejected(self):
        bad = {"source": "steam", "source_game_id": "1", "review": "reveiwed"}
        for data in [catalog(bad), catalog({}), catalog(None), {**catalog(), "catalog_version": ""}]:
            with self.subTest(data=data), self.assertRaises(InputError):
                parse_catalog(data)
