"""Hard scheduling limits shared by planning and incident proposals."""

from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Iterable

SLEEP_START = time(23, 0)
SLEEP_END = time(7, 0)
MINIMUM_SLEEP_HOURS = 6
TARGET_SLEEP_HOURS = (7, 9)
REST_DAY = 6  # Sunday, where Monday is 0.
BREAK_AFTER_MINUTES = 120
MINIMUM_BREAK_MINUTES = 15
WORK_TYPES = {"school", "self_study", "review", "project"}


class RestRuleViolation(ValueError):
    """Raised when a plan crosses one or more non-negotiable rest limits."""

    def __init__(self, violations: list[str]):
        self.violations = violations
        super().__init__("; ".join(violations))


def _get(event: Any, key: str, default: Any = None) -> Any:
    return event.get(key, default) if isinstance(event, dict) else getattr(event, key, default)


def _as_datetime(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    parsed = datetime.fromisoformat(str(value))
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed


def _intervals_for_day(events: list[Any], day: date) -> list[tuple[datetime, datetime, str]]:
    day_start = datetime.combine(day, time.min, tzinfo=timezone.utc)
    day_end = day_start + timedelta(days=1)
    intervals = []
    for event in events:
        start = _as_datetime(_get(event, "start"))
        end = _as_datetime(_get(event, "end"))
        if end <= day_start or start >= day_end:
            continue
        intervals.append((max(start, day_start), min(end, day_end), str(_get(event, "type", ""))))
    return intervals


def check_rest_rules(events: Iterable[Any], rest_day: int = REST_DAY) -> list[str]:
    """Return readable violations; an empty list means the plan is valid."""
    items = list(events)
    if not items:
        return []
    violations: list[str] = []
    active = []
    for event in items:
        start = _as_datetime(_get(event, "start"))
        end = _as_datetime(_get(event, "end"))
        kind = str(_get(event, "type", ""))
        if end <= start:
            violations.append("Un créneau doit se terminer après son début.")
            continue
        if kind != "rest":
            active.append((start, end, kind))

    first_day = min(start.date() for start, _, _ in active) if active else min(_as_datetime(_get(e, "start")).date() for e in items)
    last_day = max(end.date() for _, end, _ in active) if active else first_day
    day = first_day - timedelta(days=1)
    while day <= last_day:
        intervals = _intervals_for_day(items, day)
        if day.weekday() == rest_day and any(kind != "rest" for _, _, kind in intervals):
            violations.append(f"La journée de repos du {day.isoformat()} doit rester libre.")

        # Check each 23:00–07:00 sleep window, including events crossing midnight.
        sleep_start = datetime.combine(day, SLEEP_START, tzinfo=timezone.utc)
        sleep_end = datetime.combine(day + timedelta(days=1), SLEEP_END, tzinfo=timezone.utc)
        occupied = sum(
            max(0.0, (min(end, sleep_end) - max(start, sleep_start)).total_seconds() / 60)
            for start, end, kind in active
            if start < sleep_end and end > sleep_start
        )
        sleep_minutes = 8 * 60 - occupied
        if sleep_minutes < MINIMUM_SLEEP_HOURS * 60:
            violations.append(f"Le sommeil du {day.isoformat()} tombe sous {MINIMUM_SLEEP_HOURS} heures.")

        work_intervals = sorted(
            (start, end) for start, end, kind in intervals if kind in WORK_TYPES
        )
        block_end: datetime | None = None
        block_minutes = 0.0
        for start, end in work_intervals:
            duration = (end - start).total_seconds() / 60
            if block_end is None or (start - block_end).total_seconds() / 60 >= MINIMUM_BREAK_MINUTES:
                block_end, block_minutes = end, duration
            elif start >= block_end:
                block_end = end
                block_minutes += duration
            else:
                old_end = block_end
                block_end = max(block_end, end)
                block_minutes += max(0.0, (end - max(start, old_end)).total_seconds() / 60)
            if block_minutes > BREAK_AFTER_MINUTES:
                violations.append(f"Une pause d'au moins {MINIMUM_BREAK_MINUTES} minutes manque après 2 heures de travail le {day.isoformat()}.")
                break
        day += timedelta(days=1)
    return list(dict.fromkeys(violations))


def validate_plan(events: Iterable[Any], rest_day: int = REST_DAY) -> None:
    """Reject a plan that would violate sleep, rest-day, or break limits."""
    violations = check_rest_rules(events, rest_day=rest_day)
    if violations:
        raise RestRuleViolation(violations)
