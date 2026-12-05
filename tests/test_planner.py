from datetime import date

from app.services.planner import generate_plan
from app.services.rest_rules import validate_plan


def test_planner_places_priority_blocks_in_daytime_and_keeps_rest_day() -> None:
    week_start = date(2026, 12, 7)
    fixed = [
        {"weekday": 0, "title": "Cours du lundi", "start": "08:30", "end": "10:30", "type": "school"},
        {"weekday": 1, "title": "Cours du mardi 1", "start": "08:30", "end": "10:30", "type": "school"},
        {"weekday": 1, "title": "Cours du mardi 2", "start": "10:45", "end": "12:30", "type": "school"},
    ]
    requests = [
        {"title": "Révision statistiques", "module_id": 2, "hours": 1, "priority": 2, "semester": 1, "type": "review"},
        {"title": "Python pour la data", "module_id": 1, "hours": 3, "priority": 1, "semester": 2, "type": "self_study"},
    ]

    plan = generate_plan(week_start, fixed, requests)

    validate_plan(plan)
    study_blocks = [item for item in plan if item["type"] in {"self_study", "review"}]
    assert sum((item["end"] - item["start"]).total_seconds() / 3600 for item in study_blocks if item["module_id"] == 1) == 3
    assert study_blocks[0]["module_id"] == 1
    assert all(8 <= item["start"].hour and item["end"].hour <= 21 for item in study_blocks)
    assert any(item["type"] == "rest" and item["start"].date().weekday() == 6 for item in plan)


def test_planner_respects_configured_days_and_fixed_events() -> None:
    plan = generate_plan(
        date(2026, 12, 7),
        [
            {"weekday": 0, "title": "Cours 1", "start": "08:00", "end": "10:00", "type": "school"},
            {"weekday": 0, "title": "Cours 2", "start": "10:15", "end": "12:00", "type": "school"},
        ],
        [{"title": "Python", "module_id": 1, "hours": 1, "priority": 1, "type": "self_study"}],
        {"weekdays": ["lundi"], "study_start": "08:00", "study_end": "21:00"},
    )
    python = next(item for item in plan if item["type"] == "self_study")
    assert python["start"].date() == date(2026, 12, 7)
    assert python["start"].hour >= 12
    assert python["start"] >= max(item["end"] for item in plan if item["type"] == "school")
