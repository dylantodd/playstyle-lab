"""Render a self-contained HTML snapshot. Rendering never contacts Steam."""

from html import escape
from importlib.resources import files
from pathlib import Path
from string import Template
from tempfile import NamedTemporaryFile

from .analysis import Summary
from .display import EXCLUSION_LABEL, SOFTWARE_NOTE, date_utc, duration, percent, plain
from .inputs import InputError


def _text(value: str) -> str:
    return escape(plain(value))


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
        return ('<p>Coverage unavailable. This library has no applicable catalog. '
                'The demo reviews are excluded from personal reports.</p>')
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
