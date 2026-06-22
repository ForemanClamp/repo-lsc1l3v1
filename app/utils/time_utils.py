"""Date/time helpers used by the review scheduler and the UI."""

from __future__ import annotations

from datetime import datetime, timedelta


def now() -> datetime:
    return datetime.now()


def add_days(base: datetime, days: int) -> datetime:
    return base + timedelta(days=int(days))


def start_of_today() -> datetime:
    n = datetime.now()
    return n.replace(hour=0, minute=0, second=0, microsecond=0)


def end_of_today() -> datetime:
    n = datetime.now()
    return n.replace(hour=23, minute=59, second=59, microsecond=999999)


def format_date(dt: datetime | None) -> str:
    if dt is None:
        return "-"
    return dt.strftime("%Y-%m-%d")


def format_datetime(dt: datetime | None) -> str:
    if dt is None:
        return "-"
    return dt.strftime("%Y-%m-%d %H:%M")


def humanize_due(dt: datetime | None) -> str:
    """Return a human friendly description of a due date."""
    if dt is None:
        return "未安排"
    today = start_of_today()
    target = dt.replace(hour=0, minute=0, second=0, microsecond=0)
    delta = (target - today).days
    if delta < 0:
        return f"逾期 {abs(delta)} 天"
    if delta == 0:
        return "今天"
    if delta == 1:
        return "明天"
    return f"{delta} 天后"
