"""Run with python -m playstyle from the repository root."""

import argparse
import getpass
import json
import os
import sys
import warnings
import webbrowser
from dataclasses import replace
from pathlib import Path

from .activities import QUESTIONS
from .analysis import Summary, summarize
from .discovery import suggest
from .display import EXCLUSION_LABEL, SOFTWARE_NOTE, date_utc, duration, percent, plain
from .inputs import InputError, Library, parse_catalog, parse_library, read_json
from .report import write_report
from .steam import SteamError, fetch_achievement_descriptions, fetch_library, fetch_software_ids, parse_owned_games
from .utilities import SoftwareIndex


def _label(text: str, limit: int = 28) -> str:
    clean = plain(text)
    return clean if len(clean) <= limit else clean[:limit - 3] + "..."


def render(summary: Summary) -> str:
    library = "Synthetic library" if summary.synthetic else "Library"
    catalog = "Synthetic catalog" if summary.catalog_synthetic else "Catalog"
    version = _label(summary.catalog_version) if summary.catalog_version else "unavailable"
    lines = [
        "PLAYSTYLE LAB   /   Library snapshot",
        f"{library} ({_label(summary.source)})   |   {catalog} {version}",
        "",
        f"Recorded time   {duration(summary.total_minutes)}",
        f"Titles          {summary.total_titles} total   {summary.played_titles} played   "
        f"{summary.zero_titles} zero   {summary.unknown_titles} unknown",
    ]
    if summary.played:
        lines.extend(["", f"{'Most played':28} {'Time':>13} {'Share':>8}   Catalog"])
        for game in summary.played[:5]:
            lines.append(
                f"{_label(game.title):28} {duration(game.minutes):>13} "
                f"{percent(game.minutes / summary.total_minutes):>8}   {game.review or 'unavailable'}"
            )
    if any(g.last_played_at or g.minutes_2weeks is not None for g in summary.history):
        lines.extend(["", f"{'Activity':28} {'Last UTC':>13} {'Last 2 weeks':>16}"])
        activity = sorted(summary.history, key=lambda g: -(g.last_played_at or 0))
        for game in activity[:5]:
            recent = duration(game.minutes_2weeks) if game.minutes_2weeks is not None else "Unknown"
            lines.append(f"{_label(game.title):28} {date_utc(game.last_played_at):>13} {recent:>16}")
    if summary.recent_conflicts:
        lines.append("Check the source. Some two-week totals exceed lifetime minutes.")

    if summary.excluded_utilities:
        lines.extend(["", "EXCLUDED SOFTWARE   /   Runtime may overlap playtime"])
        for app in summary.excluded_utilities:
            lines.append(f"{_label(app.title):28} {duration(app.minutes):>13}   {EXCLUSION_LABEL[app.reason]}")
    if SOFTWARE_NOTE[summary.software_lookup]:
        lines.append(SOFTWARE_NOTE[summary.software_lookup])

    if c := summary.concentration:
        lines.extend([
            "",
            f"Top three       {percent(c.top_three_share)} of recorded time ({duration(c.top_three_minutes)})",
            f"Without {_label(summary.played[0].title)}, games 2 and 3 account for "
            f"{percent(c.next_two_share)} of the remaining {duration(c.remaining_minutes)}.",
        ])

    if report := summary.activities:
        view = report.full
        lines.extend([
            "", f"GAME ACTIVITIES   /   {report.version}",
            f"Mapped {view.mapped} of {view.played} games "
            f"({percent(view.mapped_minutes / view.minutes)} of recorded time).",
        ])
        for group in view.patterns:
            lines.append(f"{group.label:24} {len(group.examples)} games")
        if not view.patterns:
            lines.append("No activity has examples in two played games yet.")
        for gap in report.gaps:
            lines.append(f"Unmapped   {_label(gap.title)} ({duration(gap.minutes)})" +
                         (f"   {gap.status.replace('_', ' ')}" if gap.status != "not_requested" else ""))
            for code, evidence in gap.suggestions:
                lines.append(f"  Draft   {QUESTIONS[code][0]}   {_label(evidence, 240)}")
        if not summary.catalog_version:
            return "\n".join(lines)

    if summary.time_coverage is None or summary.title_coverage is None:
        if not summary.total_titles and summary.excluded_utilities:
            reason = "Only excluded software in this library"
        elif not summary.total_titles:
            reason = "Empty library"
        elif not summary.played:
            reason = "No positive playtime recorded"
        else:
            reason = "No applicable catalog"
        lines.extend(["", f"Catalog coverage: Unavailable. {reason}."])
        return "\n".join(lines)

    lines.extend([
        "",
        "CATALOG COVERAGE",
        f"Known playtime  {percent(summary.time_coverage):>6}   "
        f"({duration(summary.reviewed_minutes)} of {duration(summary.total_minutes)})",
        f"Played titles   {percent(summary.title_coverage):>6}   "
        f"({summary.reviewed_titles} of {summary.played_titles})",
        f"Review gaps     {summary.pending_titles} pending   {summary.unmatched_titles} unmatched",
    ])
    gap = next((g for g in summary.played if g.review != "reviewed"), None)
    if gap:
        projected = (summary.reviewed_minutes + gap.minutes) / summary.total_minutes
        lines.extend([
            "",
            f"Largest gap     {_label(gap.title)} ({duration(gap.minutes)})",
            f"If reviewed     {percent(projected)} of known playtime covered",
        ])
    return "\n".join(lines)


def _with_suggestions(summary: Summary, key: str) -> Summary:
    """Only request public game definitions for the three largest gaps."""
    report = summary.activities
    if not report:
        return summary
    results = []
    for gap in report.gaps:
        try:
            objectives = fetch_achievement_descriptions(summary.played[gap.rank - 1].game_id, key)
        except SteamError:
            results.append(replace(gap, status="unavailable"))
            continue
        leads = suggest(objectives)
        status = "draft" if leads else ("no_match" if objectives else "no_objectives")
        results.append(replace(gap, status=status, suggestions=tuple(leads.items())))
    return replace(summary, activities=replace(report, gaps=tuple(results)))


def _personal_summary(args: argparse.Namespace) -> Summary:
    print(
        "Request your own library only. Steam receives your profile lookup and Web API key.\n"
        "Playstyle also requests Steam's software list and matches apps in memory.\n"
        "See docs/steam-import.md for privacy and limitations. Cancel with Ctrl+C.",
        file=sys.stderr,
    )
    if not sys.stdin.isatty():
        raise InputError("Use an interactive terminal for Steam import.")
    if args.suggest_activities:
        print("Activity suggestions request public objectives for up to three unmapped AppIDs from Steam.",
              file=sys.stderr)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            profile = getpass.getpass("Your SteamID64 or profile URL (hidden): ")
            key = os.environ.get("STEAM_WEB_API_KEY") or getpass.getpass("Steam Web API key (hidden): ")
    except (getpass.GetPassWarning, EOFError, OSError):
        raise InputError("Use an interactive terminal with hidden input for Steam import.") from None
    library = fetch_library(profile, key)
    software = SoftwareIndex()
    if library.games:
        try:
            software = SoftwareIndex("checked", fetch_software_ids(key))
        except SteamError:
            software = SoftwareIndex("unavailable")
    summary = _analyze(library, args, software)
    return _with_suggestions(summary, key) if args.suggest_activities else summary


def _analyze(library: Library, args: argparse.Namespace, software: SoftwareIndex) -> Summary:
    path = args.catalog or (Path("examples/catalog.json") if library.synthetic else None)
    catalog = parse_catalog(read_json(path, "catalog")) if path else None
    return summarize(library, catalog, exclude_steam_apps=frozenset(args.exclude_steam_app), software=software)


def _load(args: argparse.Namespace) -> Summary:
    if args.steam:
        return _personal_summary(args)
    if args.suggest_activities:
        raise InputError("--suggest-activities requires --steam. Offline reports never request game data.")
    if args.steam_demo:
        data = read_json(Path("examples/steam-owned-games.json"), "demo")
        library = replace(parse_owned_games(data), synthetic=True)
    else:
        library = parse_library(read_json(args.library or Path("examples/library.json"), "library"))
    return _analyze(library, args, SoftwareIndex())


def _steam_app_id(value: str) -> str:
    if not (value.isascii() and value.isdecimal() and len(value) <= 10 and 0 < int(value) < 2**32):
        raise argparse.ArgumentTypeError("Use the numeric AppID from the Steam store page.")
    return str(int(value))


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python -m playstyle", allow_abbrev=False,
        description="Analyze a library locally. No arguments runs the offline example.",
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--library", type=Path, help="Local library JSON")
    source.add_argument("--steam-demo", action="store_true", help="Parse an invented Steam response offline")
    source.add_argument("--steam", action="store_true", help="Request your own Steam library via hidden prompts")
    parser.add_argument("--suggest-activities", action="store_true",
                        help="With --steam, check public achievement objectives for up to three unmapped games")
    parser.add_argument("--catalog", type=Path, help="Local catalog JSON (example used only for synthetic data)")
    parser.add_argument(
        "--exclude-steam-app", type=_steam_app_id, action="append", default=[], metavar="APPID",
        help="Treat an additional Steam AppID as a utility for this run. Repeat for more apps.",
    )
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="Print JSON for every played game")
    output.add_argument("--html", action="store_true", help="Save a local HTML file in reports/")
    output.add_argument("--open", action="store_true", help="Save HTML and open it in the default browser")
    if any(arg.startswith("--steam=") for arg in sys.argv[1:]):
        parser.error("Use --steam alone. Enter your profile only at the hidden prompt.")
    args, extras = parser.parse_known_args()
    if extras:
        parser.error("Unknown arguments. Use --help. Enter Steam details only at the hidden prompts.")
    try:
        summary = _load(args)
        if args.html or args.open:
            path = write_report(summary)
            print(f"Saved {path}")
            if args.open:
                try:
                    opened = webbrowser.open(path.resolve().as_uri())
                except (webbrowser.Error, OSError):
                    opened = False
                if not opened:
                    print("Open the saved file in your browser.", file=sys.stderr)
        elif args.json:
            print(json.dumps(summary.as_dict(), indent=2))
        else:
            print(render(summary))
    except (InputError, SteamError) as exc:
        parser.error(str(exc))
    except KeyboardInterrupt:
        parser.exit(130, "Cancelled.\n")


if __name__ == "__main__":
    main()
