"""Separate Steam software before computing game statistics."""

from dataclasses import dataclass
from typing import Literal

from .inputs import Game, Library

# Verified Steam store entries. Keep unknown apps until we can identify them.
# Use names only for display when a snapshot has no title.
STEAM_UTILITIES = {
    "388080": "Borderless Gaming",
    "431960": "Wallpaper Engine",
    "629520": "Soundpad",
    "993090": "Lossless Scaling",
}


@dataclass(frozen=True)
class SoftwareIndex:
    status: Literal["offline", "checked", "unavailable"] = "offline"
    ids: frozenset[str] = frozenset()


@dataclass(frozen=True, kw_only=True)
class ExcludedApp(Game):
    reason: Literal["steam", "built_in", "manual"]


def split_utilities(
    library: Library, extra_steam_ids: frozenset[str] = frozenset(), software: SoftwareIndex = SoftwareIndex()
) -> tuple[tuple[Game, ...], tuple[ExcludedApp, ...]]:
    """Partition by platform and AppID. Leave the original snapshot intact."""
    if library.source != "steam":
        return library.games, ()

    games, utilities = [], []
    for app in library.games:
        if software.status == "checked" and app.game_id in software.ids:
            reason = "steam"
        elif app.game_id in STEAM_UTILITIES:
            reason = "built_in"
        elif app.game_id in extra_steam_ids:
            reason = "manual"
        else:
            games.append(app)
            continue
        title = app.title if app.title != app.game_id else STEAM_UTILITIES.get(app.game_id, "Untitled utility")
        utilities.append(ExcludedApp(
            app.game_id, title, app.minutes, app.last_played_at, app.minutes_2weeks, reason=reason
        ))
    utilities.sort(key=lambda app: (app.minutes is None, -(app.minutes or 0), app.game_id))
    return tuple(games), tuple(utilities)
