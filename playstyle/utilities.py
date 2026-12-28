"""Separate verified companion apps before computing any game statistics."""

from dataclasses import replace

from .inputs import Game, Library

# Verified Steam store entries. Keep unknown apps until we can identify them.
# Use names only for display when a snapshot has no title.
STEAM_UTILITIES = {
    "388080": "Borderless Gaming",
    "431960": "Wallpaper Engine",
    "629520": "Soundpad",
    "993090": "Lossless Scaling",
}


def split_utilities(
    library: Library, extra_steam_ids: frozenset[str] = frozenset()
) -> tuple[tuple[Game, ...], tuple[Game, ...]]:
    """Partition by platform and AppID. Leave the original snapshot intact."""
    if library.source != "steam":
        return library.games, ()

    games, utilities = [], []
    for app in library.games:
        if app.game_id not in STEAM_UTILITIES and app.game_id not in extra_steam_ids:
            games.append(app)
            continue
        if app.title == app.game_id:
            app = replace(app, title=STEAM_UTILITIES.get(app.game_id, "Untitled utility"))
        utilities.append(app)
    utilities.sort(key=lambda app: (app.minutes is None, -(app.minutes or 0), app.game_id))
    return tuple(games), tuple(utilities)
