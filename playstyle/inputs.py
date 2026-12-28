"""Read a versioned library snapshot and an independently versioned catalog."""

import json
from dataclasses import dataclass
from pathlib import Path


class InputError(ValueError):
    """A problem with the input that the player can correct."""


@dataclass(frozen=True)
class Game:
    game_id: str
    title: str
    minutes: int | None
    last_played_at: int | None = None
    minutes_2weeks: int | None = None


@dataclass(frozen=True)
class Library:
    source: str
    synthetic: bool
    games: tuple[Game, ...]


@dataclass(frozen=True)
class Catalog:
    version: str
    synthetic: bool
    reviews: dict[tuple[str, str], str]


def unique_fields(pairs: list[tuple[str, object]]) -> dict:
    # json.load otherwise quietly keeps the last value of a repeated field.
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise InputError("A JSON object contains a duplicate field.")
    return obj


def read_json(path: Path, label: str) -> dict:
    """Keep local paths, credentials and raw input out of diagnostics."""
    try:
        with path.open(encoding="utf-8-sig") as stream:
            data = json.load(stream, object_pairs_hook=unique_fields)
    except OSError as exc:
        raise InputError(f"Cannot read {label}. Check the file path and permissions.") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"Invalid {label} JSON at line {exc.lineno}, column {exc.colno}.") from exc
    except InputError as exc:
        raise InputError(f"Invalid {label}. {exc}") from exc
    except (ValueError, RecursionError) as exc:
        raise InputError(f"Invalid {label}. Supply a UTF-8 JSON file.") from exc
    if not isinstance(data, dict):
        raise InputError(f"Expected a JSON object for {label}.")
    return data


def _text(obj: dict, key: str, where: str) -> str:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"{where}.{key} must be a nonempty string.")
    return value.strip()


def _rows(data: dict, key: str, label: str) -> list[dict]:
    if not isinstance(data.get("synthetic"), bool):
        raise InputError(f"{label}.synthetic must be true or false.")
    rows = data.get(key)
    if not isinstance(rows, list):
        raise InputError(f"{label}.{key} must be an array.")
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            raise InputError(f"{label}.{key}[{i}] must be an object.")
    return rows


def _optional_count(row: dict, field: str, where: str) -> int | None:
    value = row.get(field)
    # In Python, booleans are a subtype of int.
    if value is not None and (type(value) is not int or value < 0):
        raise InputError(f"{where}.{field} must be a nonnegative integer or null.")
    return value


def parse_library(data: dict) -> Library:
    version = data.get("schema_version")
    if type(version) is not int or version != 1:
        raise InputError("library.schema_version must be the integer 1.")
    source = _text(data, "source", "library")
    games = {}
    for i, row in enumerate(_rows(data, "games", "library")):
        where = f"library.games[{i}]"
        game_id = _text(row, "source_game_id", where)
        if game_id in games:
            raise InputError(f"{where} has a duplicate game ID.")
        minutes = _optional_count(row, "minutes", where)
        recent = _optional_count(row, "minutes_2weeks", where)
        last = _optional_count(row, "last_played_at", where)
        if last is not None and last > 0xFFFFFFFF:
            raise InputError(f"{where}.last_played_at exceeds the supported timestamp range.")
        title = row.get("title")
        if title is not None and not isinstance(title, str):
            raise InputError(f"{where}.title must be text or null.")
        games[game_id] = Game(game_id, (title or "").strip() or game_id, minutes, last or None, recent)
    return Library(source, data["synthetic"], tuple(games.values()))


def parse_catalog(data: dict) -> Catalog:
    version = _text(data, "catalog_version", "catalog")
    reviews = {}
    for i, row in enumerate(_rows(data, "entries", "catalog")):
        where = f"catalog.entries[{i}]"
        key = (_text(row, "source", where), _text(row, "source_game_id", where))
        if key in reviews:
            raise InputError(f"{where} has a duplicate source and game ID.")
        review = row.get("review")
        if review not in ("pending", "reviewed"):
            raise InputError(f"{where}.review must be 'pending' or 'reviewed'.")
        reviews[key] = review
    return Catalog(version, data["synthetic"], reviews)
