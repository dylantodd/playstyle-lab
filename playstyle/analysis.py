"""Summarize a snapshot without file, network or terminal access."""

from dataclasses import dataclass

from .inputs import Catalog, Library


@dataclass(frozen=True)
class PlayedGame:
    title: str
    minutes: int
    review: str


@dataclass(frozen=True)
class Summary:
    source: str
    synthetic: bool
    catalog_version: str
    catalog_synthetic: bool
    total_titles: int
    played_titles: int
    zero_titles: int
    unknown_titles: int
    total_minutes: int
    reviewed_minutes: int
    reviewed_titles: int
    pending_titles: int
    unmatched_titles: int
    time_coverage: float | None
    title_coverage: float | None
    played: tuple[PlayedGame, ...]


def summarize(library: Library, catalog: Catalog) -> Summary:
    """Both coverage denominators include every title with positive known time."""
    played = []
    unknown = zero = 0
    for game in library.games:
        if game.minutes is None:
            unknown += 1
        elif game.minutes == 0:
            zero += 1
        else:
            key = (library.source, game.game_id)
            review = catalog.reviews.get(key, "unmatched")
            played.append(PlayedGame(game.title, game.minutes, review))

    played.sort(key=lambda g: (-g.minutes, g.title.casefold(), g.title, g.review))
    reviewed = [g for g in played if g.review == "reviewed"]
    total_minutes = sum(g.minutes for g in played)
    reviewed_minutes = sum(g.minutes for g in reviewed)
    return Summary(
        source=library.source,
        synthetic=library.synthetic,
        catalog_version=catalog.version,
        catalog_synthetic=catalog.synthetic,
        total_titles=len(library.games),
        played_titles=len(played),
        zero_titles=zero,
        unknown_titles=unknown,
        total_minutes=total_minutes,
        reviewed_minutes=reviewed_minutes,
        reviewed_titles=len(reviewed),
        pending_titles=sum(g.review == "pending" for g in played),
        unmatched_titles=sum(g.review == "unmatched" for g in played),
        time_coverage=reviewed_minutes / total_minutes if total_minutes else None,
        title_coverage=len(reviewed) / len(played) if played else None,
        played=tuple(played),
    )
