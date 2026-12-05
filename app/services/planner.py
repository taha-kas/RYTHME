"""Deterministic weekly placement of study and review blocks."""

from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Iterable

from app.services.rest_rules import REST_DAY, RestRuleViolation, validate_plan

SLOT_MINUTES = 30
MAX_STUDY_BLOCK_MINUTES = 120


class PlanCapacityError(ValueError):
    """Raised when requested study time cannot fit into available slots."""


def _get(value: Any, key: str, default: Any = None) -> Any:
    return value.get(key, default) if isinstance(value, dict) else getattr(value, key, default)


def _datetime(value: Any, day: date | None = None) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str) and "T" in value:
        parsed = datetime.fromisoformat(value)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    if day is None:
        raise ValueError("A date is required for a time-only value.")
    parsed_time = value if isinstance(value, time) else time.fromisoformat(str(value))
    return datetime.combine(day, parsed_time, tzinfo=timezone.utc)


def _expand_fixed_events(week_start: date, fixed_events: Iterable[Any]) -> list[dict[str, Any]]:
    expanded = []
    for event in fixed_events:
        weekday = _get(event, "weekday")
        if weekday is not None:
            day = week_start + timedelta(days=int(weekday))
            start = _datetime(_get(event, "start"), day)
            end = _datetime(_get(event, "end"), day)
        else:
            start = _datetime(_get(event, "start"))
            end = _datetime(_get(event, "end"))
        expanded.append({
            "type": _get(event, "type", "school"),
            "title": _get(event, "title", "Cours"),
            "start": start,
            "end": end,
            "module_id": _get(event, "module_id"),
            "status": "fixed",
        })
    return expanded


def _overlaps(start: datetime, end: datetime, event: dict[str, Any]) -> bool:
    return start < event["end"] and end > event["start"]


def generate_plan(
    week_start: date,
    fixed_events: Iterable[Any],
    study_requests: Iterable[Any],
    availability: dict[str, Any] | None = None,
    rest_day: int = REST_DAY,
) -> list[dict[str, Any]]:
    """Return fixed events, placed study blocks, breaks, and a weekly rest marker.

    Requests are sorted by priority (lower first) and then semester. Work only
    lands in configured daytime windows; the complete result passes rest rules.
    """
    if week_start.weekday() != 0:
        raise ValueError("week_start must be a Monday.")
    settings = availability or {}
    day_names = {"lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3, "vendredi": 4, "samedi": 5, "dimanche": 6}
    configured_days = settings.get("weekdays", ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"])
    active_days = {day_names.get(day.lower(), int(day) if str(day).isdigit() else -1) for day in configured_days}
    active_days.discard(rest_day)
    daily_start = time.fromisoformat(settings.get("study_start", "08:00"))
    daily_end = time.fromisoformat(settings.get("study_end", "21:00"))

    fixed = _expand_fixed_events(week_start, fixed_events)
    commute_minutes = max(0, int(settings.get("commute_minutes", 0)))
    if commute_minutes:
        school_days = sorted({event["start"].date() for event in fixed if event["type"] == "school"})
        for day in school_days:
            school_events = [event for event in fixed if event["type"] == "school" and event["start"].date() == day]
            first_start = min(event["start"] for event in school_events)
            last_end = max(event["end"] for event in school_events)
            fixed.extend([
                {"type": "commute", "title": "Trajet vers l’école", "start": first_start - timedelta(minutes=commute_minutes), "end": first_start, "module_id": None, "status": "fixed"},
                {"type": "commute", "title": "Trajet retour", "start": last_end, "end": last_end + timedelta(minutes=commute_minutes), "module_id": None, "status": "fixed"},
            ])
    events = list(fixed)
    requests = sorted(
        list(study_requests),
        key=lambda item: (
            0 if _get(item, "deadline") else 1,
            date.fromisoformat(str(_get(item, "deadline"))) if _get(item, "deadline") else date.max,
            int(_get(item, "priority", 99)),
            int(_get(item, "semester", 99)),
        ),
    )
    work_types = {"school", "self_study", "review", "project"}

    for request in requests:
        remaining = round(float(_get(request, "hours", 0)) * 60 / SLOT_MINUTES) * SLOT_MINUTES
        kind = str(_get(request, "type", "self_study"))
        title = str(_get(request, "title", "Travail personnel"))
        module_id = _get(request, "module_id")
        while remaining > 0:
            placed = False
            duration = min(remaining, MAX_STUDY_BLOCK_MINUTES)
            for offset in range(7):
                weekday = (week_start.weekday() + offset) % 7
                if weekday not in active_days:
                    continue
                day = week_start + timedelta(days=offset)
                day_start = _datetime(daily_start, day)
                day_end = _datetime(daily_end, day)
                candidate = day_start
                while candidate + timedelta(minutes=duration) <= day_end:
                    end = candidate + timedelta(minutes=duration)
                    if any(_overlaps(candidate, end, item) for item in events):
                        blockers = [item["end"] for item in events if _overlaps(candidate, end, item)]
                        candidate = max(blockers) + timedelta(minutes=0)
                        continue
                    previous_work = [item for item in events if item["type"] in work_types and item["end"] <= candidate and item["end"].date() == day]
                    next_work = [item for item in events if item["type"] in work_types and item["start"] >= end and item["start"].date() == day]
                    if previous_work and (candidate - max(item["end"] for item in previous_work)).total_seconds() < 15 * 60:
                        candidate += timedelta(minutes=15)
                        continue
                    if next_work and (min(item["start"] for item in next_work) - end).total_seconds() < 15 * 60:
                        candidate += timedelta(minutes=15)
                        continue
                    block = {"type": kind, "title": title, "start": candidate, "end": end, "module_id": module_id, "status": "proposed"}
                    events.append(block)
                    remaining -= duration
                    pause_end = end + timedelta(minutes=15)
                    if duration == MAX_STUDY_BLOCK_MINUTES and pause_end <= day_end and not any(_overlaps(end, pause_end, item) for item in events if item is not block):
                        events.append({"type": "rest", "title": "Pause · 15 min", "start": end, "end": pause_end, "module_id": None, "status": "proposed"})
                    placed = True
                    break
                if placed:
                    break
            if not placed:
                raise PlanCapacityError(f"Impossible de placer les {remaining / 60:g} h prévues pour « {title} ».")

    # The rest marker is informational; rest events do not count as work.
    sunday = week_start + timedelta(days=rest_day)
    events.append({
        "type": "rest", "title": "Repos · journée libre",
        "start": _datetime(time(0, 0), sunday),
        "end": _datetime(time(23, 59), sunday),
        "module_id": None, "status": "proposed",
    })
    events.sort(key=lambda event: event["start"])
    try:
        validate_plan(events, rest_day=rest_day)
    except RestRuleViolation:
        raise
    return events
