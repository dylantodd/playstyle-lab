"""Shared display conventions for reports and terminal output."""

from datetime import datetime, timezone


def duration(minutes: int | None) -> str:
    if minutes is None:
        return "Unavailable"
    hours, rest = divmod(minutes, 60)
    if not hours:
        return f"{rest} min"
    return f"{hours:,} h {rest} min" if rest else f"{hours:,} h"


def percent(ratio: float) -> str:
    # Keep incomplete coverage distinguishable from zero and 100%.
    if 0 < ratio < 0.001:
        return "<0.1%"
    if 0.999 < ratio < 1:
        return ">99.9%"
    return f"{ratio * 100:.1f}".removesuffix(".0") + "%"


def date_utc(timestamp: int | None) -> str:
    if timestamp is None:
        return "Unknown"
    return datetime.fromtimestamp(timestamp, timezone.utc).date().isoformat()


def plain(text: str) -> str:
    return "".join(char if char.isprintable() else " " for char in text)
