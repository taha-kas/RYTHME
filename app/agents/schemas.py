"""Validated schemas for the demo agent outputs."""

from typing import Literal

from pydantic import BaseModel, Field


class DiagnosticModule(BaseModel):
    module_id: int
    name: str
    origin: str
    semester: int
    priority: int
    category: Literal["late", "useful", "light"]
    reason: str
    sources: list[str]
    hours: dict[Literal["late", "useful", "light"], float]
    recommended_hours: float
    school_required: bool


class DiagnosticOutput(BaseModel):
    modules: list[DiagnosticModule] = Field(default_factory=list)
    current_semester: int = Field(ge=1)
