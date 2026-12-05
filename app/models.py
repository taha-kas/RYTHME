"""Database models for the RYTHME learning prototype."""

from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


class Student(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    email: str = Field(index=True)
    password_hash: str
    program: str = "Big Data"
    school: str = "ENSA Berrechid"
    commute_mode: str = ""
    commute_minutes: int = 0
    extracurricular: dict = Field(default_factory=dict, sa_column=Column(JSON))
    internship_need: dict = Field(default_factory=dict, sa_column=Column(JSON))
    availability: dict = Field(default_factory=dict, sa_column=Column(JSON))
    tree_enabled: bool = True
    current_semester: int = 1
    onboarding_step: int = 0


class Document(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(index=True)
    kind: str
    path: str
    status: str = "ready"
    extracted: dict = Field(default_factory=dict, sa_column=Column(JSON))


class Module(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(index=True)
    name: str
    semester: int = 1
    origin: str = "school"
    priority: int = 1
    progress: int = 0


class Chapter(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    module_id: int = Field(index=True)
    n: int
    title: str
    markdown: str = ""
    status: str = "todo"


class Exercise(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    chapter_id: int = Field(index=True)
    prompt: str
    topic: str = ""
    status: str = "todo"


class Quiz(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    module_id: int = Field(index=True)
    title: str
    topic: str = ""


class QuizAttempt(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    quiz_id: int = Field(index=True)
    score: int
    answers: list = Field(default_factory=list, sa_column=Column(JSON))
    weak_topics: list = Field(default_factory=list, sa_column=Column(JSON))
    passed: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PlanEvent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(index=True)
    type: str
    title: str
    start: datetime = Field(index=True)
    end: datetime
    module_id: Optional[int] = Field(default=None, index=True)
    status: str = "planned"
    plan_version: int = 1


class PlanVersion(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(index=True)
    version: int
    status: str = "draft"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Proposal(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(index=True)
    kind: str
    payload: dict = Field(default_factory=dict, sa_column=Column(JSON))
    status: str = "pending"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ProgressEvent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(index=True)
    module_id: int = Field(index=True)
    chapter_id: Optional[int] = Field(default=None, index=True)
    source: str
    confidence: float = 1.0
    note: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Incident(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(index=True)
    date: date
    type: str
    level: str
    chosen_option: str = ""


class Project(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(index=True)
    title: str
    goal: str = ""
    dependencies: list = Field(default_factory=list, sa_column=Column(JSON))
    milestones: list = Field(default_factory=list, sa_column=Column(JSON))
    deadline: Optional[date] = None
    status: str = "proposed"


class ProjectFile(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True)
    path: str
    content: str = ""


class MarketSnapshot(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    program: str = Field(index=True)
    week: str = Field(index=True)
    skills: list = Field(default_factory=list, sa_column=Column(JSON))
    offers: list = Field(default_factory=list, sa_column=Column(JSON))


class Job(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(index=True)
    kind: str
    status: str = "pending"
    steps: list = Field(default_factory=list, sa_column=Column(JSON))


class UsageLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: Optional[int] = Field(default=None, index=True)
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0
    purpose: str
