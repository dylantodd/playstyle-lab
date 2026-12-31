"""Translate a player-requested Steam library into a platform-neutral snapshot."""

import json
import re
from contextlib import closing
from http.client import HTTPException, HTTPSConnection
from urllib.parse import urlencode, urlsplit

from .inputs import InputError, Library, parse_library, unique_fields

_HOST = "api.steampowered.com"
_MAX_BYTES = 16 * 1024 * 1024
_SOFTWARE_PAGE_SIZE = 10_000
_MAX_SOFTWARE_PAGES = 8
_PROFILE_ERROR = "Enter a 17-digit SteamID64 or a Steam Community /profiles/ or /id/ URL."


class SteamError(Exception):
    """A displayable import failure without account details or request data."""


def _request(method: str, key: str, *, version: int = 1, **params: str) -> dict:
    # Build the request from a fixed host and method. Never follow redirects or
    # put credentials in the query string, even for the vanity lookup.
    path = f"/{method}/v{version}/?" + urlencode({"format": "json", **params})
    try:
        with closing(HTTPSConnection(_HOST, timeout=15)) as connection:
            connection.request("GET", path, headers={"x-webapi-key": key})
            with connection.getresponse() as response:
                if response.status == 401:
                    raise SteamError("Steam rejected authentication. Check your Web API key.")
                if response.status == 403:
                    raise SteamError("Steam denied access. Check your Web API key and its permissions.")
                if response.status == 429:
                    raise SteamError("Steam is limiting requests. Try again later.")
                if response.status != 200:
                    raise SteamError(f"Steam request failed (HTTP {response.status}).")
                body = response.read(_MAX_BYTES + 1)
    except (OSError, HTTPException):
        raise SteamError("Steam connection failed. Check your network and try again.") from None

    if len(body) > _MAX_BYTES:
        raise SteamError("Steam response exceeded the import size limit.")
    try:
        data = json.loads(body.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    except (ValueError, RecursionError):
        raise SteamError("Steam returned unreadable data.") from None
    if not isinstance(data, dict):
        raise SteamError("Steam returned an unexpected response.")
    return data


def _valid_id(value: object) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[1-9][0-9]{16}", value))


def _resolve(profile: str, key: str) -> str:
    if not isinstance(profile, str):
        raise SteamError(_PROFILE_ERROR)
    profile = profile.strip()
    if _valid_id(profile):
        return profile
    try:
        url = urlsplit(profile)
    except ValueError:
        raise SteamError(_PROFILE_ERROR) from None
    if (url.scheme not in ("http", "https")
            or url.netloc.lower() not in ("steamcommunity.com", "www.steamcommunity.com")):
        raise SteamError(_PROFILE_ERROR)
    match = re.fullmatch(r"/(profiles|id)/([a-zA-Z0-9_-]+)/?", url.path)
    if not match:
        raise SteamError(_PROFILE_ERROR)
    kind, value = match.groups()
    if kind == "profiles":
        if not _valid_id(value):
            raise SteamError(_PROFILE_ERROR)
        return value

    data = _request("ISteamUser/ResolveVanityURL", key, vanityurl=value)
    result = data.get("response")
    if (not isinstance(result, dict) or type(result.get("success")) is not int
            or result["success"] != 1 or not _valid_id(result.get("steamid"))):
        raise SteamError("Steam could not resolve the custom profile URL. Check it or use SteamID64.")
    return result["steamid"]


def parse_owned_games(payload: dict) -> Library:
    """Require a confirmed count. Hidden libraries can look like an empty object."""
    result = payload.get("response") if isinstance(payload, dict) else None
    if not isinstance(result, dict) or "game_count" not in result:
        raise SteamError("Library unavailable. Check Game details visibility or try again later.")
    count = result["game_count"]
    games = result.get("games", [])
    if type(count) is not int or not isinstance(games, list) or count != len(games):
        raise SteamError("Steam returned an incomplete or inconsistent game list.")

    rows = []
    for game in games:
        app_id = game.get("appid") if isinstance(game, dict) else None
        if type(app_id) is not int or not 0 < app_id < 2**32:
            raise SteamError("Steam returned an invalid game record.")
        rows.append({
            "source_game_id": str(app_id),
            "title": game.get("name"),
            "minutes": game.get("playtime_forever"),
            "minutes_2weeks": game.get("playtime_2weeks"),
            "last_played_at": game.get("rtime_last_played"),
        })

    try:
        return parse_library({
            "schema_version": 1, "source": "steam", "synthetic": False, "games": rows,
        })
    except InputError:
        raise SteamError("Steam returned invalid or duplicate game data.") from None


def _validated_key(key: str) -> str:
    key = key.strip() if isinstance(key, str) else ""
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        raise SteamError("Supply a valid Steam Web API key.")
    return key


def fetch_achievement_descriptions(app_id: str, key: str) -> tuple[str, ...]:
    """Read only explicitly public achievement objectives for one game."""
    if (not isinstance(app_id, str) or not re.fullmatch(r"[1-9][0-9]{0,9}", app_id)
            or int(app_id) >= 2**32):
        raise SteamError("Supply a numeric Steam AppID.")
    data = _request("ISteamUserStats/GetSchemaForGame", _validated_key(key),
                    version=2, appid=app_id, l="english")
    game = data.get("game")
    stats = game.get("availableGameStats", {}) if isinstance(game, dict) else None
    achievements = stats.get("achievements", []) if isinstance(stats, dict) else None
    if not isinstance(achievements, list):
        raise SteamError("Steam returned an invalid achievement schema.")

    descriptions = []
    for row in achievements:
        if not isinstance(row, dict) or row.get("hidden") != 0:
            continue
        text = row.get("description")
        if isinstance(text, str) and 0 < len(text) <= 240:
            text = " ".join(text.split())
            if text and text.isprintable():
                descriptions.append(text)
    return tuple(descriptions)


def fetch_software_ids(key: str) -> frozenset[str]:
    """Request the software-only store index without a SteamID or player library."""
    key = _validated_key(key)
    params = {
        "include_games": False, "include_software": True, "include_dlc": False,
        "include_videos": False, "include_hardware": False, "max_results": _SOFTWARE_PAGE_SIZE,
    }
    ids = set()
    cursor = 0
    for _ in range(_MAX_SOFTWARE_PAGES):
        payload = _request("IStoreService/GetAppList", key, input_json=json.dumps(params))
        page = payload.get("response")
        apps = page.get("apps") if isinstance(page, dict) else None
        if not isinstance(apps, list) or not 0 < len(apps) <= _SOFTWARE_PAGE_SIZE:
            raise SteamError("Steam returned an invalid software list.")
        for app in apps:
            app_id = app.get("appid") if isinstance(app, dict) else None
            if type(app_id) is not int or not cursor < app_id < 2**32:
                raise SteamError("Steam returned an invalid software AppID or page order.")
            # GetAppList defaults to games. Reject a feed containing Counter-Strike
            # or Dota 2 if the endpoint has ignored the software-only filter.
            if app_id in (10, 570):
                raise SteamError("Steam included games in the software list.")
            ids.add(str(app_id))
            cursor = app_id

        more = page.get("more_results", len(apps) == _SOFTWARE_PAGE_SIZE)
        if type(more) is not bool:
            raise SteamError("Steam returned an invalid software continuation flag.")
        if not more:
            return frozenset(ids)
        last = page.get("last_appid", cursor)
        if type(last) is not int or last != cursor:
            raise SteamError("Steam returned an inconsistent software cursor.")
        params["last_appid"] = cursor
    raise SteamError("Steam software list exceeded the page limit.")


def fetch_library(profile: str, key: str) -> Library:
    """Request only the visible games, including free games the player has played."""
    key = _validated_key(key)
    steam_id = _resolve(profile, key)
    params = {
        "steamid": steam_id,
        "include_appinfo": True,
        "include_played_free_games": True,
    }
    payload = _request("IPlayerService/GetOwnedGames", key, input_json=json.dumps(params))
    return parse_owned_games(payload)
