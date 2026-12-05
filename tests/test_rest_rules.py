from datetime import date, datetime, timezone

from app.services.rest_rules import check_rest_rules, validate_plan


def event(start: str, end: str, kind: str = "self_study") -> dict:
    return {
        "type": kind,
        "title": "Bloc",
        "start": datetime.fromisoformat(start).replace(tzinfo=timezone.utc),
        "end": datetime.fromisoformat(end).replace(tzinfo=timezone.utc),
    }


def test_plan_allows_a_two_hour_block_with_a_fifteen_minute_break() -> None:
    plan = [event("2026-12-07T08:00", "2026-12-07T10:00"), event("2026-12-07T10:15", "2026-12-07T12:15")]
    validate_plan(plan)
    assert check_rest_rules(plan) == []


def test_plan_rejects_work_after_two_hours_without_break() -> None:
    plan = [event("2026-12-07T08:00", "2026-12-07T10:00"), event("2026-12-07T10:00", "2026-12-07T10:30")]
    assert any("pause" in violation.lower() for violation in check_rest_rules(plan))


def test_plan_rejects_less_than_six_hours_of_sleep() -> None:
    plan = [event("2026-12-07T00:00", "2026-12-07T03:00")]
    assert any("sommeil" in violation.lower() for violation in check_rest_rules(plan))


def test_plan_keeps_sunday_free() -> None:
    plan = [event("2026-12-13T10:00", "2026-12-13T11:00")]
    assert any("repos" in violation.lower() for violation in check_rest_rules(plan))


def test_sunday_rest_marker_is_not_a_violation() -> None:
    plan = [event("2026-12-13T00:00", "2026-12-13T23:59", kind="rest")]
    validate_plan(plan)
