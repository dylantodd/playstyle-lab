"""Join the packaged game examples to ranked, filtered lifetime records."""

from dataclasses import dataclass
from importlib.resources import files
import json
from typing import TYPE_CHECKING

from .inputs import unique_fields

if TYPE_CHECKING:
    from .analysis import Activity


# Read the same versioned, public reference for every player. Steam IDs stay internal.
CATALOG = json.loads(files("playstyle").joinpath("activities.json").read_text(encoding="utf-8"),
                     object_pairs_hook=unique_fields)

QUESTIONS = {
    "delegate": ("Assign work", "Did you enjoy deciding who should do what, or did you want to get back to other tasks?"),
    "layout": ("Plan infrastructure", "Did you change the layout after it worked, just to see if it could work better?"),
    "fortify": ("Prepare defenses", "Did you enjoy preparing for the threat, or the fight itself?"),
    "provision": ("Manage supplies", "Did you like balancing today's needs against a reserve for later?"),
    "automate": ("Automate routine work", "Once a task ran by itself, did you watch it, refine it or move on?"),
    "recover": ("Recover from setbacks", "Did rebuilding after a loss hold your interest more than starting fresh?"),
}


@dataclass(frozen=True)
class Example:
    rank: int
    title: str
    scene: str
    alternative: str


@dataclass(frozen=True)
class Pattern:
    code: str
    label: str
    question: str
    examples: tuple[Example, ...]


@dataclass(frozen=True)
class View:
    played: int
    mapped: int
    minutes: int
    mapped_minutes: int
    patterns: tuple[Pattern, ...]


@dataclass(frozen=True)
class Gap:
    rank: int
    title: str
    minutes: int
    status: str = "not_requested"
    suggestions: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class ActivityReport:
    version: str
    full: View
    without_first: View | None
    gaps: tuple[Gap, ...]


def analyze(source: str, played: tuple["Activity", ...]) -> ActivityReport | None:
    """Each played title counts once toward coverage and once per distinct activity."""
    if source != CATALOG["source"] or not played:
        return None
    games = CATALOG["games"]
    examples = {code: [] for code in QUESTIONS}
    gaps = []
    mapped = minutes = covered = 0
    for rank, game in enumerate(played, 1):
        minutes += game.minutes
        entry = games.get(game.game_id)
        if entry is None:
            if len(gaps) < 3:
                gaps.append(Gap(rank, game.title, game.minutes))
            continue
        mapped += 1
        covered += game.minutes
        for code, scene in entry["examples"].items():
            examples[code].append(Example(rank, game.title, scene, entry["alternative"]))

    def view(skip: int) -> View:
        patterns = []
        for code, rows in examples.items():
            matches = tuple(row for row in rows if row.rank > skip)
            if len(matches) >= 2:
                patterns.append(Pattern(code, *QUESTIONS[code], matches))
        patterns.sort(key=lambda item: (-len(item.examples), item.label))
        removed = played[0].minutes if skip else 0
        was_mapped = bool(skip and played[0].game_id in games)
        return View(len(played) - skip, mapped - int(was_mapped), minutes - removed,
                    covered - (removed if was_mapped else 0), tuple(patterns))

    return ActivityReport(CATALOG["version"], view(0), view(1) if len(played) >= 4 else None, tuple(gaps))
