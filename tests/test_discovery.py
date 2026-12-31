"""Offline checks for public schema lookup and conservative activity leads."""

import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from playstyle.discovery import suggest
from playstyle.steam import SteamError, fetch_achievement_descriptions
from tests.test_steam import KEY, reply


class SchemaTests(unittest.TestCase):
    @patch("playstyle.steam.HTTPSConnection")
    def test_one_public_lookup_omits_hidden_and_unusable_objectives(self, https):
        rows = [
            {"hidden": 0, "description": "  Craft  10 items. "},
            {"hidden": 1, "description": "A spoiler"},
            {"description": "Unknown visibility"},
            {"hidden": 0, "description": "\n\t "},
            {"hidden": 0, "description": "a" * 241},
            {"hidden": 0, "description": 12},
            {"hidden": 0, "description": "Bad\x1b[2J"},
        ]
        connection = https.return_value
        connection.getresponse.return_value = reply({"game": {"availableGameStats": {"achievements": rows}}})
        self.assertEqual(fetch_achievement_descriptions("4321", KEY), ("Craft 10 items.",))
        connection.request.assert_called_once()
        method, url = connection.request.call_args.args
        self.assertEqual(method, "GET")
        self.assertEqual(urlsplit(url).path, "/ISteamUserStats/GetSchemaForGame/v2/")
        self.assertEqual(parse_qs(urlsplit(url).query), {"appid": ["4321"], "l": ["english"], "format": ["json"]})
        self.assertEqual(connection.request.call_args.kwargs["headers"], {"x-webapi-key": KEY})

    @patch("playstyle.steam._request")
    def test_invalid_inputs_send_nothing(self, request):
        for app_id in ("", 123, "0", "-2", "123&steamid=123", str(2**32), "9" * 17):
            with self.subTest(app_id=app_id), self.assertRaises(SteamError):
                fetch_achievement_descriptions(app_id, KEY)
        with self.assertRaises(SteamError):
            fetch_achievement_descriptions("4321", "")
        request.assert_not_called()

    @patch("playstyle.steam._request")
    def test_missing_objectives_and_invalid_responses(self, request):
        for stats in ({}, {"availableGameStats": {"stats": []}}):
            request.return_value = {"game": stats}
            self.assertEqual(fetch_achievement_descriptions("4321", KEY), ())
        for stats in (None, {"availableGameStats": {"achievements": "bad"}}):
            request.return_value = {"game": stats}
            with self.assertRaises(SteamError):
                fetch_achievement_descriptions("4321", KEY)


class SuggestionTests(unittest.TestCase):
    def test_one_example_per_activity(self):
        examples = {
            "fortify": "Construct 2 barricades.",
            "delegate": "Assign a worker to the mine.",
            "automate": "Automate the production of spare parts.",
            "layout": "Place your first train station.",
            "provision": "Craft 10 items.",
            "recover": "Treat a wounded villager.",
        }
        objectives = (*examples.values(), "Craft 50 items.", "Craft 100 items.")
        self.assertEqual(suggest(objectives), examples)

    def test_abstain_on_ambiguous_negated_and_unrelated_objectives(self):
        self.assertEqual(suggest((
            "Finish without building a road.", "Craft no items.", "Never assign workers to farms.",
            "Build a road without spending gold.", "Destroy 5 turrets.", "Die 20 times.",
            "Discover a factory.", "Repair relations.", "Craft a plan.", "Build a roadmap.",
        )), {})
        self.assertEqual(suggest(()), {})
