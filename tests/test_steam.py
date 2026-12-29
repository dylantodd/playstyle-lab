"""Exercise the Steam adapter without a real profile, key or socket."""

import json
import unittest
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

from playstyle.steam import SteamError, fetch_library, fetch_software_ids, parse_owned_games

PLAYER = "9" * 17
KEY = "fictional-key"


def owned(*games):
    return {"response": {"game_count": len(games), "games": list(games)}}


class SteamParserTests(unittest.TestCase):
    def test_only_game_fields_cross_the_boundary(self):
        data = owned(
            {"appid": 1, "name": "Demo", "playtime_forever": 107,
             "playtime_2weeks": 7, "rtime_last_played": 1767225600, "steamid": PLAYER},
            {"appid": 2, "playtime_forever": 0, "rtime_last_played": 0},
            {"appid": 3, "playtime_2weeks": 0},
        )
        library = parse_owned_games(data)
        self.assertEqual(library.source, "steam")
        self.assertFalse(library.synthetic)
        self.assertNotIn(PLAYER, repr(library))
        first, zero, unknown = library.games
        self.assertEqual((first.game_id, first.title, first.minutes), ("1", "Demo", 107))
        self.assertEqual((first.minutes_2weeks, first.last_played_at), (7, 1767225600))
        self.assertEqual((zero.minutes, zero.last_played_at, zero.minutes_2weeks), (0, None, None))
        self.assertEqual((unknown.title, unknown.minutes, unknown.minutes_2weeks), ("3", None, 0))

    def test_explicit_zero_is_the_only_empty_result(self):
        for data in (owned(), {"response": {"game_count": 0}}):
            self.assertEqual(parse_owned_games(data).games, ())
        for data in ({}, {"response": {}}, {"response": {"games": []}}, {"response": None}):
            with self.subTest(data=data), self.assertRaisesRegex(SteamError, "unavailable"):
                parse_owned_games(data)

    def test_partial_or_conflicting_records_fail_as_a_unit(self):
        for response in ({"game_count": 1}, {"game_count": 0, "games": None},
                         {"game_count": False}, {"game_count": 0, "games": [{"appid": 1}]}):
            with self.subTest(response=response), self.assertRaises(SteamError):
                parse_owned_games({"response": response})
        for row in (None, {}, {"appid": True}, {"appid": 0}, {"appid": "1"}, {"appid": 2**32},
                    {"appid": 1, "playtime_forever": -5}, {"appid": 1, "playtime_2weeks": False},
                    {"appid": 1, "rtime_last_played": -1}, {"appid": 1, "name": []}):
            with self.subTest(row=row), self.assertRaises(SteamError):
                parse_owned_games(owned({"appid": 2}, row))
        with self.assertRaisesRegex(SteamError, "duplicate"):
            parse_owned_games(owned({"appid": 1}, {"appid": 1}))


def reply(payload, status=200):
    response = MagicMock()
    response.__enter__.return_value = response
    response.status = status
    response.read.return_value = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    return response


class SteamRequestTests(unittest.TestCase):
    def setUp(self):
        mock = patch("playstyle.steam.HTTPSConnection")
        self.https = mock.start()
        self.addCleanup(mock.stop)
        self.connection = self.https.return_value

    def test_numeric_profile_and_plain_id_use_only_the_library_request(self):
        for profile in (PLAYER, f"https://steamcommunity.com/profiles/{PLAYER}/?l=english"):
            with self.subTest(profile=profile):
                self.https.reset_mock()
                self.connection.getresponse.return_value = reply(owned())
                self.assertEqual(fetch_library(profile, KEY).games, ())
                self.https.assert_called_once_with("api.steampowered.com", timeout=15)
                self.connection.request.assert_called_once()
                args, kwargs = self.connection.request.call_args
                self.assertEqual(args[0], "GET")
                path = urlsplit(args[1])
                self.assertEqual(path.path, "/IPlayerService/GetOwnedGames/v1/")
                query = parse_qs(path.query)
                self.assertEqual(json.loads(query["input_json"][0]), {
                    "steamid": PLAYER, "include_appinfo": True, "include_played_free_games": True,
                })
                self.assertEqual(kwargs["headers"]["x-webapi-key"], KEY)
                self.assertNotIn(KEY, args[1])
                self.connection.close.assert_called_once()

    def test_custom_profile_resolves_before_fetching_games(self):
        self.connection.getresponse.side_effect = [
            reply({"response": {"success": 1, "steamid": PLAYER}}), reply(owned({"appid": 1})),
        ]
        library = fetch_library("https://steamcommunity.com/id/demo-user/", KEY)
        self.assertEqual(len(library.games), 1)
        lookup, fetch = self.connection.request.call_args_list
        path = urlsplit(lookup.args[1])
        self.assertEqual(path.path, "/ISteamUser/ResolveVanityURL/v1/")
        self.assertEqual(parse_qs(path.query)["vanityurl"], ["demo-user"])
        self.assertNotIn(KEY, path.query)
        self.assertIn(PLAYER, fetch.args[1])

    def test_lookup_failure_stops_the_import(self):
        for result in ({"success": 42, "message": PLAYER}, {"success": 1, "steamid": "x"}):
            self.connection.reset_mock()
            self.connection.getresponse.return_value = reply({"response": result})
            with self.assertRaisesRegex(SteamError, "resolve") as exc:
                fetch_library("https://steamcommunity.com/id/demo-user", KEY)
            self.connection.request.assert_called_once()
            self.assertNotIn(PLAYER, str(exc.exception))

    def test_invalid_inputs_do_not_make_requests(self):
        for profile in ("demo-user", "https://example.com/id/user", "https://steamcommunity.com@bad/id/x",
                        "https://steamcommunity.com/profiles/name", "https://steamcommunity.com/id/x/games"):
            with self.subTest(profile=profile), self.assertRaises(SteamError):
                fetch_library(profile, KEY)
        for key in (None, "", " ", "bad\nkey"):
            with self.assertRaises(SteamError):
                fetch_library(PLAYER, key)
            with self.assertRaises(SteamError):
                fetch_software_ids(key)
        self.https.assert_not_called()

    def test_software_catalog_uses_only_store_filters_and_continuation(self):
        self.connection.getresponse.side_effect = [
            reply({"response": {"apps": [{"appid": 12}, {"appid": 23}],
                                "more_results": True, "last_appid": 23}}),
            reply({"response": {"apps": [{"appid": 45, "name": PLAYER}], "more_results": True}}),
            reply({"response": {"apps": [{"appid": 90}]}}),
        ]
        self.assertEqual(fetch_software_ids(KEY), frozenset({"12", "23", "45", "90"}))
        self.assertEqual(self.connection.request.call_count, 3)
        for request, cursor in zip(self.connection.request.call_args_list, (None, 23, 45)):
            path = urlsplit(request.args[1])
            self.assertEqual(path.path, "/IStoreService/GetAppList/v1/")
            self.assertEqual(request.kwargs["headers"], {"x-webapi-key": KEY})
            self.assertNotIn(KEY, path.query)
            self.assertNotIn(PLAYER, path.query)
            expected = {
                "include_software": True, "include_games": False, "include_dlc": False,
                "include_videos": False, "include_hardware": False, "max_results": 10_000,
            }
            if cursor:
                expected["last_appid"] = cursor
            self.assertEqual(json.loads(parse_qs(path.query)["input_json"][0]), expected)

    def test_invalid_software_feed_rejects_the_whole_list(self):
        invalid = [None, {}, {"apps": []}, {"apps": "bad"}, {"apps": [None]},
                   {"apps": [{"appid": 2}, {"appid": 1}]},
                   {"apps": [{"appid": 2}], "more_results": 1},
                   {"apps": [{"appid": 2}], "more_results": True, "last_appid": 5}]
        invalid.extend({"apps": [{"appid": v}]} for v in (None, True, 0, -1, "1", 2**32, 10, 570))
        for page in invalid:
            self.connection.getresponse.return_value = reply({"response": page})
            with self.subTest(page=page), self.assertRaises(SteamError):
                fetch_software_ids(KEY)

    def test_failed_or_repeated_software_page_discards_prior_ids(self):
        first = {"response": {"apps": [{"appid": 123}], "more_results": True}}
        for second in (reply(first), reply({}, 429), reply({"response": {}})):
            self.connection.getresponse.side_effect = [reply(first), second]
            with self.assertRaises(SteamError):
                fetch_software_ids(KEY)

    def test_full_software_page_without_flag_obeys_request_budget(self):
        self.connection.getresponse.return_value = reply({"response": {"apps": [{"appid": 123}]}})
        with patch("playstyle.steam._MAX_SOFTWARE_PAGES", 1), patch("playstyle.steam._SOFTWARE_PAGE_SIZE", 1):
            with self.assertRaisesRegex(SteamError, "page limit"):
                fetch_software_ids(KEY)
        self.connection.request.assert_called_once()

    def test_http_errors_are_sanitized_and_redirects_are_not_followed(self):
        for status, message in ((401, "authentication"), (403, "denied"), (429, "limiting"),
                                (302, "HTTP 302"), (503, "HTTP 503")):
            self.connection.reset_mock()
            self.connection.getresponse.return_value = reply({"error": PLAYER + KEY}, status)
            with self.subTest(status=status), self.assertRaisesRegex(SteamError, message) as exc:
                fetch_library(PLAYER, KEY)
            self.assertNotIn(PLAYER, str(exc.exception))
            self.assertNotIn(KEY, str(exc.exception))
            self.connection.request.assert_called_once()
            self.connection.close.assert_called_once()

    def test_network_errors_and_unreadable_responses_do_not_echo_details(self):
        self.connection.getresponse.side_effect = TimeoutError(KEY + PLAYER)
        with self.assertRaisesRegex(SteamError, "network") as exc:
            fetch_library(PLAYER, KEY)
        self.assertNotIn(KEY, str(exc.exception))
        self.assertNotIn(PLAYER, str(exc.exception))
        self.connection.getresponse.side_effect = None
        for data in (b'{"response":{"game_count":1,"game_count":0}}', b"<html>", b"[]", b"\xff"):
            self.connection.getresponse.return_value = reply(data)
            with self.subTest(data=data), self.assertRaises(SteamError):
                fetch_library(PLAYER, KEY)

    def test_bounded_response(self):
        self.connection.getresponse.return_value = reply(owned())
        with patch("playstyle.steam._MAX_BYTES", 5), self.assertRaisesRegex(SteamError, "size"):
            fetch_library(PLAYER, KEY)
