"""Fixture-backed provider for deterministic, offline diagnostic proposals."""

import json
from pathlib import Path
from typing import Any

from app.agents.provider import AgentProvider
from app.agents.schemas import DiagnosticOutput
from app.config import ROOT_DIR


class MockProvider(AgentProvider):
    def __init__(self, fixture_path: Path | None = None):
        path = fixture_path or ROOT_DIR / "fixtures" / "agent_outputs" / "build_diagnostic.json"
        self.fixture = json.loads(path.read_text(encoding="utf-8"))

    def run_task(self, task: str, student_context: dict[str, Any], tools: Any = None) -> dict[str, Any]:
        if task != "build_diagnostic":
            raise ValueError(f"Unsupported mock task: {task}")
        semester = int(student_context["current_semester"])
        skills = {str(skill).casefold() for skill in student_context.get("market_skills", [])}
        rows = []
        for module in student_context.get("modules", []):
            matches_market = any(skill in module["name"].casefold() for skill in skills)
            late = matches_market and int(module["semester"]) > semester
            if late:
                category = "late"
            elif int(module["priority"]) >= 3:
                category = "light"
            else:
                category = "useful"
            copy = self.fixture["categories"][category]
            reason = copy["reason"].format(name=module["name"], semester=module["semester"], current_semester=semester)
            sources = list(copy["sources"])
            if matches_market and "Offres du marché mises en cache" not in sources:
                sources.append("Offres du marché mises en cache")
            rows.append({
                "module_id": int(module["id"]),
                "name": module["name"],
                "origin": module["origin"],
                "semester": int(module["semester"]),
                "priority": int(module["priority"]),
                "category": category,
                "reason": reason,
                "sources": sources,
                "hours": {key: float(value) for key, value in self.fixture["hours"].items()},
                "recommended_hours": float(self.fixture["hours"][category]),
                "school_required": module["origin"] == "school",
            })
        return DiagnosticOutput(modules=rows, current_semester=semester).model_dump()
