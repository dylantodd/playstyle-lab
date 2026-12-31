"""Summarize a snapshot without file, network or terminal access."""

from dataclasses import asdict, dataclass

from .activities import ActivityReport, analyze
from .inputs import Catalog, Library
from .utilities import ExcludedApp, SoftwareIndex, split_utilities


@dataclass(frozen=True)
class Activity:
    game_id: str
    title: str
    minutes: int | None
    last_played_at: int | None
    minutes_2weeks: int | None
    review: str | None


@dataclass(frozen=True)
class Concentration:
    top_three_minutes: int
    top_three_share: float
    remaining_minutes: int
    next_two_minutes: int
    next_two_share: float


def _concentration(played: list[Activity], total: int) -> Concentration | None:
    """Hold ranks two and three fixed when removing the first game's minutes."""
    if len(played) < 4:
        return None  # Without a fourth game both comparisons would be 100%.
    first, second, third = (game.minutes for game in played[:3])
    pair = second + third
    remaining = total - first
    return Concentration(first + pair, (first + pair) / total, remaining, pair, pair / remaining)


@dataclass(frozen=True)
class Summary:
    source: str
    synthetic: bool
    catalog_version: str | None
    catalog_synthetic: bool | None
    total_titles: int
    played_titles: int
    zero_titles: int
    unknown_titles: int
    total_minutes: int | None
    reviewed_minutes: int | None
    reviewed_titles: int | None
    pending_titles: int | None
    unmatched_titles: int | None
    time_coverage: float | None
    title_coverage: float | None
    played: tuple[Activity, ...]
    other_activity: tuple[Activity, ...]
    excluded_utilities: tuple[ExcludedApp, ...]
    software_lookup: str
    concentration: Concentration | None
    activities: ActivityReport | None
    recent_conflicts: int
    played_before_and_within_2weeks: int

    @property
    def history(self) -> tuple[Activity, ...]:
        return self.played + self.other_activity

    def as_dict(self) -> dict:
        """Retain game IDs for internal joins only."""
        data = asdict(self)
        for row in data["played"] + data["other_activity"] + data["excluded_utilities"]:
            del row["game_id"]
        return data


def summarize(
    library: Library, catalog: Catalog | None = None, *, exclude_steam_apps: frozenset[str] = frozenset(),
    software: SoftwareIndex = SoftwareIndex(),
) -> Summary:
    """Use positive lifetime minutes once. Recent minutes overlap that total."""
    if catalog and catalog.synthetic and not library.synthetic:
        catalog = None

    games, utilities = split_utilities(library, exclude_steam_apps, software)
    played, other = [], []
    unknown = zero = 0
    for game in games:
        positive = game.minutes is not None and game.minutes > 0
        if not positive:
            if game.minutes is None:
                unknown += 1
            else:
                zero += 1
            if game.last_played_at is None and not game.minutes_2weeks:
                continue

        key = (library.source, game.game_id)
        review = catalog.reviews.get(key, "unmatched") if catalog and positive else None
        title = game.title if game.title != game.game_id else "Untitled game"
        row = Activity(game.game_id, title, game.minutes, game.last_played_at, game.minutes_2weeks, review)
        (played if positive else other).append(row)

    played.sort(key=lambda g: (-g.minutes, g.title.casefold(), g.title, g.game_id))
    other.sort(key=lambda g: (g.minutes is None, g.title.casefold(), g.game_id))
    reviewed = [g for g in played if g.review == "reviewed"]
    total = sum(g.minutes for g in played)
    covered = sum(g.minutes for g in reviewed)
    return Summary(
        source=library.source,
        synthetic=library.synthetic,
        catalog_version=catalog.version if catalog else None,
        catalog_synthetic=catalog.synthetic if catalog else None,
        total_titles=len(games),
        excluded_utilities=utilities,
        software_lookup=software.status if library.source == "steam" else "offline",
        concentration=_concentration(played, total),
        activities=analyze(library.source, tuple(played)),
        played_titles=len(played),
        zero_titles=zero,
        unknown_titles=unknown,
        total_minutes=None if unknown and not (zero or played) else total,
        reviewed_minutes=covered if catalog else None,
        reviewed_titles=len(reviewed) if catalog else None,
        pending_titles=sum(g.review == "pending" for g in played) if catalog else None,
        unmatched_titles=sum(g.review == "unmatched" for g in played) if catalog else None,
        time_coverage=covered / total if catalog and total else None,
        title_coverage=len(reviewed) / len(played) if catalog and played else None,
        played=tuple(played),
        other_activity=tuple(other),
        played_before_and_within_2weeks=sum(
            g.minutes_2weeks is not None and 0 < g.minutes_2weeks < g.minutes for g in played
        ),
        recent_conflicts=sum(
            g.minutes is not None and g.minutes_2weeks is not None and g.minutes_2weeks > g.minutes
            for g in games
        ),
    )
