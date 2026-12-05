"""Provider contract used by the mock analysis in this phase."""

from typing import Any, Protocol


class AgentProvider(Protocol):
    def run_task(self, task: str, student_context: dict[str, Any], tools: Any = None) -> dict[str, Any]:
        """Run one structured task and return JSON-compatible output."""
