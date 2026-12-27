"""Run with python -m playstyle from the repository root."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .analysis import Summary, summarize
from .inputs import InputError, parse_catalog, parse_library, read_json


def _duration(minutes: int) -> str:
    hours, rest = divmod(minutes, 60)
    if not hours:
        return f"{rest} min"
    return f"{hours:,} h {rest} min" if rest else f"{hours:,} h"


def _percent(ratio: float) -> str:
    # Avoid rounding an incomplete catalog up to 100% or a partial match to 0%.
    if 0 < ratio < 0.001:
        return "<0.1%"
    if 0.999 < ratio < 1:
        return ">99.9%"
    return f"{ratio * 100:.1f}".removesuffix(".0") + "%"


def _label(text: str, limit: int = 28) -> str:
    clean = "".join(char if char.isprintable() else " " for char in text)
    return clean if len(clean) <= limit else clean[:limit - 3] + "..."


def render(summary: Summary) -> str:
    library = "Synthetic library" if summary.synthetic else "Library"
    catalog = "Synthetic catalog" if summary.catalog_synthetic else "Catalog"
    known_time = _duration(summary.total_minutes)
    if summary.unknown_titles and not (summary.zero_titles or summary.played_titles):
        known_time = "Unavailable"
    lines = [
        "PLAYSTYLE LAB   /   Library snapshot",
        f"{library} ({_label(summary.source)})   |   {catalog} {_label(summary.catalog_version)}",
        "",
        f"Recorded time   {known_time}",
        f"Titles          {summary.total_titles} total   {summary.played_titles} played   "
        f"{summary.zero_titles} zero   {summary.unknown_titles} unknown",
    ]
    if summary.time_coverage is None or summary.title_coverage is None:
        reason = "Empty library" if not summary.total_titles else "No positive playtime recorded"
        lines.extend(["", f"Catalog coverage: Unavailable. {reason}."])
        return "\n".join(lines)

    lines.extend([
        "",
        f"{'Most played':28} {'Time':>13} {'Share':>8}   Catalog",
    ])
    for game in summary.played[:5]:
        lines.append(
            f"{_label(game.title):28} {_duration(game.minutes):>13} "
            f"{_percent(game.minutes / summary.total_minutes):>8}   {game.review}"
        )
    lines.extend([
        "",
        "CATALOG COVERAGE",
        f"Known playtime  {_percent(summary.time_coverage):>6}   "
        f"({_duration(summary.reviewed_minutes)} of {_duration(summary.total_minutes)})",
        f"Played titles   {_percent(summary.title_coverage):>6}   "
        f"({summary.reviewed_titles} of {summary.played_titles})",
        f"Review gaps     {summary.pending_titles} pending   {summary.unmatched_titles} unmatched",
    ])
    gap = next((g for g in summary.played if g.review != "reviewed"), None)
    if gap:
        projected = (summary.reviewed_minutes + gap.minutes) / summary.total_minutes
        lines.extend([
            "",
            f"Largest gap     {_label(gap.title)} ({_duration(gap.minutes)})",
            f"If reviewed     {_percent(projected)} of known playtime covered",
        ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python -m playstyle",
        description="Summarize playtime and catalog coverage offline. Defaults use the examples directory.",
    )
    parser.add_argument(
        "--library", type=Path, default=Path("examples/library.json"),
        help="Library snapshot (default: %(default)s)",
    )
    parser.add_argument(
        "--catalog", type=Path, default=Path("examples/catalog.json"),
        help="Game catalog (default: %(default)s)",
    )
    parser.add_argument("--json", action="store_true", help="Print JSON including all played titles")
    args = parser.parse_args()
    try:
        library = parse_library(read_json(args.library, "library"))
        catalog = parse_catalog(read_json(args.catalog, "catalog"))
    except InputError as exc:
        parser.error(str(exc))

    result = summarize(library, catalog)
    print(json.dumps(asdict(result), indent=2) if args.json else render(result))


if __name__ == "__main__":
    main()
