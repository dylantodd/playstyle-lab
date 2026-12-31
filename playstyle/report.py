"""Render a self-contained HTML snapshot. Rendering never contacts Steam."""

from html import escape
from importlib.resources import files
from pathlib import Path
from string import Template
from tempfile import NamedTemporaryFile

from .activities import QUESTIONS, Pattern, View
from .analysis import Summary
from .display import EXCLUSION_LABEL, SOFTWARE_NOTE, date_utc, duration, percent, plain
from .inputs import InputError


def _text(value: str) -> str:
    return escape(plain(value))


def _concentration(summary: Summary) -> str:
    c = summary.concentration
    if c is None:
        return ""

    def view(start: int, minutes: int, total: int, share: float) -> str:
        parts = [(i, g.title, g.minutes) for i, g in enumerate(summary.played[:3]) if i >= start]
        parts.append((3, "All other games", total - minutes))
        bar = "".join(
            f'<i class="part-{i}" style="width:{value / total * 100:.6f}%"></i>'
            for i, _, value in parts
        )
        key = "".join(
            f'<li><i class="part-{i}"></i>{_text(title)} <b>{escape(percent(value / total))}</b></li>'
            for i, title, value in parts
        )
        caption = "Games 2 and 3" if start else "Top three games"
        return (
            f'<div class="mix-{start}"><div class="share"><strong>{escape(percent(share))}</strong>'
            f'<span><b>{caption}</b><br>{duration(minutes)} of {duration(total)}</span></div>'
            f'<div class="stack" aria-hidden="true">{bar}</div><ul>{key}</ul></div>'
        )

    return (
        '<input id="omit" type="checkbox" autocomplete="off"><section class="panel mix">'
        '<div class="top"><h2>Where your time goes</h2>'
        f'<label for="omit">Set aside {_text(summary.played[0].title)}</label></div>'
        + view(0, c.top_three_minutes, summary.total_minutes, c.top_three_share)
        + view(1, c.next_two_minutes, c.remaining_minutes, c.next_two_share)
        + '<p>Set aside the leading game to compare the remaining hours and shared activities. Your history stays intact.</p>'
        '</section>'
    )


def _patterns(summary: Summary) -> str:
    report = summary.activities
    if not report:
        return ""

    def row(group: Pattern, mapped: int) -> str:
        cells = "".join(
            f'<i class="part-{min(e.rank - 1, 3)}" style="width:{100 / mapped:.4f}%"></i>'
            for e in group.examples
        )
        examples = "".join(
            f'<li><b>{_text(e.title)}</b> {_text(e.scene)}</li>' for e in group.examples
        )
        first = group.examples[0]
        alternative = first.alternative[0].lower() + first.alternative[1:]
        return (
            f'<details class="activity"><summary><span>{_text(group.label)}</span>'
            f'<span class="blocks" aria-hidden="true">{cells}</span>'
            f'<b>{len(group.examples)} games</b></summary>'
            f'<ul>{examples}</ul><p>{_text(group.question)}</p>'
            f'<p>You might also play {_text(first.title)} to {_text(alternative)}</p></details>'
        )

    def view(data: View, skip: bool) -> str:
        rows = "".join(row(group, data.mapped) for group in data.patterns)
        if not rows:
            rows = '<p>No activity has examples in two played games in this view yet.</p>'
        note = ""
        if skip:
            remaining = {p.code for p in data.patterns}
            lost = [f"“{p.label}”" for p in report.full.patterns if p.code not in remaining]
            if lost:
                names = " and ".join(lost) if len(lost) <= 2 else ", ".join(lost[:-1]) + " and " + lost[-1]
                verb = "has" if len(lost) == 1 else "each have"
                message = f"{names} {verb} only one example left."
            elif remaining:
                message = "every shared activity still has at least two examples."
            else:
                message = "there are no shared examples yet."
            note = f'<p class="sensitivity">With {_text(summary.played[0].title)} set aside, {_text(message)}</p>'
        return (
            f'<div class="patterns-{int(skip)}"><div class="pattern-head"><h2>Shared activities</h2>'
            f'<span>{data.mapped} of {data.played} games mapped · '
            f'{escape(percent(data.mapped_minutes / data.minutes))} of recorded time</span></div>'
            f'{note}<p>Each block is a mapped game that offers the activity. Open a row to compare examples. '
            'Hours alone cannot show which activities you chose.</p>'
            f'{rows}</div>'
        )

    alternate = view(report.without_first, True) if report.without_first else ""
    return f'<section class="panel patterns">{view(report.full, False)}{alternate}</section>'


def _gaps(summary: Summary) -> str:
    report = summary.activities
    if not report:
        return ""
    status = {
        "not_requested": "", "unavailable": "Lookup unavailable",
        "no_objectives": "No usable public objectives", "no_match": "No matching objective", "draft": "Draft",
    }
    rows = []
    for gap in report.gaps:
        leads = "".join(
            f'<p><b>{_text(QUESTIONS[code][0])}</b> · {_text(text)}</p>' for code, text in gap.suggestions
        )
        rows.append(f'<li><strong>{_text(gap.title)}</strong> · {duration(gap.minutes)} '
                    f'{status[gap.status]}{leads}</li>')
    note = "Every played game has at least one example." if not rows else (
        "Next games to check in the full library, ranked by recorded minutes. "
        + ("Draft matches come from public achievement descriptions. They stay outside the analysis."
           if report.gaps[0].status != "not_requested" else
           "To look for draft activities, add <code>--suggest-activities</code> to a live Steam import.")
    )
    return (f'<div class="gaps"><h3>Activity catalog · {_text(report.version)}</h3>'
            f'<p>{note}</p><ul>{"".join(rows)}</ul></div>')


def _question(summary: Summary) -> str:
    if not summary.activities:
        return ""
    matches = [e for group in summary.activities.full.patterns if group.code == "fortify"
               for e in group.examples if e.rank <= 3]
    if len(matches) < 2:
        return ""
    examples = "".join(f'<li><b>{_text(e.title)}</b> · {_text(e.scene)}</li>' for e in matches)
    return (
        '<section class="panel question"><h2>Which part would you replay?</h2>'
        '<p>These games in your full library’s top three let you prepare defenses and see how they hold up. '
        'Did the same part appeal to you in each game?</p>'
        f'<ul>{examples}</ul>'
        '<p>Try a work example. Imagine a venue with three staff, two entrances and 300 people '
        'arriving in 15 minutes. Open any choice below.</p>'
        '<details><summary>Preparing before trouble hits</summary>'
        '<p>Sketch a plan to keep the line moving. Where would you put each person? '
        'Would you enjoy refining the plan after the first rush?</p></details>'
        '<details><summary>Watching the plan work</summary>'
        '<p>Imagine the doors have opened. Pick one signal that tells you the crew can manage '
        'on their own and a threshold for stepping in.</p></details>'
        '<details><summary>Improvising when the plan fails</summary>'
        '<p>One entrance closes and a bus arrives early. You have 60 seconds to reassign three staff. '
        'Would you want another round with a different surprise?</p></details>'
        '<details><summary>It depends, or none of these</summary>'
        '<p>Think of a moment you enjoyed in each game. What did you choose to do once you were safe? '
        'The answers can be completely different.</p></details>'
        '<p>Hours select the examples. Only you know what you did. Playstyle saves no answers.</p></section>'
    )


def _history(summary: Summary, *, recent: bool) -> str:
    """Change the ranking without adding overlapping time windows together."""
    games = summary.history
    if not games:
        return '<p class="empty">No games with positive recorded lifetime minutes.</p>'
    if recent:
        games = sorted(games, key=lambda g: (g.minutes_2weeks is None, -(g.minutes_2weeks or 0)))

    maximum = max((g.minutes_2weeks or 0) if recent else (g.minutes or 0) for g in games)
    rows = []
    for game in games:
        minutes = game.minutes_2weeks if recent else game.minutes
        amount = duration(minutes) if minutes is not None else "Unknown"
        width = 100 * (minutes or 0) / maximum if maximum else 0
        status = badge = ""
        if summary.catalog_version:
            state = game.review or "excluded"
            status = f'<td class="status {state}">{state.title()}</td>'
            badge = f'<small class="{state}">{state.title()}</small>'
        rows.append(
            f'<tr><th scope="row">{_text(game.title)}{badge}</th>'
            f'<td class="bar"><div><i style="width:{width:.4f}%"></i></div></td>'
            f'<td class="amount">{amount}</td>'
            f'<td class="last">{date_utc(game.last_played_at)}</td>{status}</tr>'
        )

    column = '<th class="status">Catalog</th>' if summary.catalog_version else ""
    window = "Last 2 weeks" if recent else "Lifetime"
    return (
        f'<div class="scroll"><table aria-label="{window} playtime">'
        '<thead><tr><th>Game</th><th class="bar" aria-label="Relative time"></th>'
        f'<th class="amount">{window}</th><th class="last">Last played · UTC</th>{column}</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )


def _utilities(summary: Summary) -> str:
    note = SOFTWARE_NOTE[summary.software_lookup]
    status = f"<p>{note}</p>" if note else ""
    if not summary.excluded_utilities:
        return status
    rows = "".join(
        f'<li><span>{_text(app.title)} <em>{EXCLUSION_LABEL[app.reason]}</em></span>'
        f'<strong>{duration(app.minutes)}</strong></li>'
        for app in summary.excluded_utilities
    )
    return (
        '<aside class="utilities"><h3>Excluded software</h3>'
        f'<ul>{rows}</ul>'
        '<p>These lifetime totals may overlap with game time. Games keep their own recorded minutes, '
        f'including any time spent in the background.</p>{status}</aside>'
    )


def _coverage(summary: Summary) -> str:
    if summary.catalog_version is None:
        return ('<p>Coverage unavailable for separate game reviews. '
                'Activity examples do not count as completed reviews.</p>')
    label = "Synthetic catalog" if summary.catalog_synthetic else "Catalog"
    caption = f"{label} · {_text(summary.catalog_version)}"
    if summary.time_coverage is None:
        return f'<p>{caption}. Coverage requires positive recorded playtime.</p>'

    def meter(title, value, detail):
        return (
            f'<div><h3>{title}</h3><strong>{escape(percent(value))}</strong>'
            f'<span>{detail}</span><div class="meter"><i style="width:{value * 100:.4f}%"></i></div></div>'
        )

    hours = meter("Known playtime", summary.time_coverage,
                  f"{duration(summary.reviewed_minutes)} of {duration(summary.total_minutes)}")
    titles = meter("Played games", summary.title_coverage,
                   f"{summary.reviewed_titles} of {summary.played_titles} games")
    return (
        f'<div class="meters">{hours}{titles}</div>'
        f'<p>{caption} · {summary.pending_titles} pending · {summary.unmatched_titles} unmatched</p>'
    )


def render_html(summary: Summary) -> str:
    assets = files("playstyle")
    template = Template(assets.joinpath("report.html").read_text(encoding="utf-8"))
    recent = [g for g in summary.history if g.minutes_2weeks is not None]
    controls = extra = ""
    note = "Bars compare each game with the longest playtime in this view."
    if recent:
        controls = (
            '<input type="radio" name="window" id="all" checked>'
            '<input type="radio" name="window" id="recent">'
        )
        extra = f'<div class="recent">{_history(summary, recent=True)}</div>'
        note = f"Two-week minutes were reported for {len(recent)} of {len(summary.history)} games shown."
        both = summary.played_before_and_within_2weeks
        if both:
            subject = "1 game has" if both == 1 else f"{both} games have"
            note += f" {subject} recorded time both before and within that window."
    if summary.other_activity:
        note += " Games without positive lifetime minutes are excluded from coverage."
    if summary.recent_conflicts:
        note += " Check the source. Some two-week totals exceed lifetime minutes."
    return template.substitute(
        illustration=assets.joinpath("outpost.svg").read_text(encoding="utf-8"),
        source=_text(summary.source.upper()),
        kind="Synthetic data" if summary.synthetic else "Personal library",
        time=duration(summary.total_minutes),
        concentration=_concentration(summary), patterns=_patterns(summary), question=_question(summary),
        gaps=_gaps(summary), show_reviews=" open" if summary.catalog_version else "",
        total=summary.total_titles, played=summary.played_titles,
        zero=summary.zero_titles, unknown=summary.unknown_titles,
        controls=controls, lifetime=_history(summary, recent=False), recent=extra,
        note=note, utilities=_utilities(summary), coverage=_coverage(summary),
    )


def write_report(summary: Summary) -> Path:
    """Create a new private file on explicit request. Never replace prior reports."""
    directory = Path("reports")
    try:
        html = render_html(summary)
        if directory.is_symlink():
            raise InputError("Use a local reports directory instead of a symbolic link.")
        directory.mkdir(exist_ok=True, mode=0o700)
        prefix = "demo-" if summary.synthetic else "library-"
        with NamedTemporaryFile("w", dir=directory, prefix=prefix, suffix=".html",
                                delete=False, encoding="utf-8") as dest:
            dest.write(html)
            return directory / Path(dest.name).name
    except OSError:
        raise InputError("Could not create the report. Check the installation and reports folder.") from None
