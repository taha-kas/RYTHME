"""SQLite engine, sessions, schema setup, and demo seed loading."""

import json
import hashlib
import secrets
from datetime import date, datetime, timezone

from sqlalchemy import inspect, text
from sqlmodel import Session, SQLModel, create_engine, select

from app.config import DATABASE_URL, ROOT_DIR
from app.models import (
    Chapter, Document, Exercise, Incident, Job, MarketSnapshot, Module,
    PlanEvent, PlanVersion, Project, ProjectFile, ProgressEvent, Proposal,
    Quiz, QuizAttempt, Student, UsageLog,
)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)


def get_session():
    with Session(engine) as session:
        yield session


def _dt(value: str) -> datetime:
    parsed = value if isinstance(value, datetime) else datetime.fromisoformat(value)
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed


def seed_database(session: Session) -> None:
    """Load the checked-in demo fixture once into an empty database."""
    if session.exec(select(Student).limit(1)).first():
        return
    data = json.loads((ROOT_DIR / "fixtures" / "seed.json").read_text(encoding="utf-8"))
    student_data = data["student"]
    student_data["password_hash"] = hash_password("rythme-demo")
    student = Student(**student_data)
    session.add(student)
    session.flush()

    module_ids: dict[str, int] = {}
    for item in data.get("modules", []):
        module_data = {key: value for key, value in item.items() if key not in {"key", "chapters"}}
        module = Module(student_id=student.id, **module_data)
        session.add(module)
        session.flush()
        module_ids[item["key"]] = module.id
        for chapter_data in item.get("chapters", []):
            chapter_values = {key: value for key, value in chapter_data.items() if key not in {"exercises", "progress_events"}}
            chapter = Chapter(module_id=module.id, **chapter_values)
            session.add(chapter)
            session.flush()
            for exercise_data in chapter_data.get("exercises", []):
                session.add(Exercise(chapter_id=chapter.id, **exercise_data))
            for event in chapter_data.get("progress_events", []):
                session.add(ProgressEvent(student_id=student.id, module_id=module.id, chapter_id=chapter.id, **event))

    for item in data.get("documents", []):
        session.add(Document(student_id=student.id, **item))
    for item in data.get("quizzes", []):
        quiz_data = {key: value for key, value in item.items() if key != "attempt"}
        quiz = Quiz(module_id=module_ids[item["module_key"]], **quiz_data)
        session.add(quiz)
        session.flush()
        attempt_data = item["attempt"]
        attempt_data["created_at"] = _dt(attempt_data["created_at"])
        session.add(QuizAttempt(quiz_id=quiz.id, **attempt_data))
        if attempt_data.get("passed"):
            session.add(ProgressEvent(
                student_id=student.id, module_id=quiz.module_id,
                source="verified", confidence=1.0,
                note="Quiz réussi : acquis vérifié",
                created_at=_dt(attempt_data["created_at"]),
            ))
    for item in data.get("plan_events", []):
        event_data = dict(item)
        key = event_data.pop("module_key", None)
        session.add(PlanEvent(student_id=student.id, module_id=module_ids.get(key), start=_dt(event_data.pop("start")), end=_dt(event_data.pop("end")), **event_data))
    for item in data.get("offers", []):
        session.add(MarketSnapshot(program=student.program, week="2026-W49", skills=data.get("skills", []), offers=[item]))
    if data.get("plan_version"):
        version_data = dict(data["plan_version"])
        version_data["created_at"] = _dt(version_data["created_at"])
        session.add(PlanVersion(student_id=student.id, **version_data))
    for model, key in ((Proposal, "proposals"), (Project, "projects"), (Incident, "incidents"), (Job, "jobs"), (UsageLog, "usage_logs")):
        for item in data.get(key, []):
            values = dict(item)
            if values.get("created_at"):
                values["created_at"] = _dt(values["created_at"])
            if model is Project and values.get("deadline"):
                values["deadline"] = date.fromisoformat(values["deadline"])
            if model is Incident and values.get("date"):
                values["date"] = date.fromisoformat(values["date"])
            session.add(model(student_id=student.id, **values))
    session.commit()


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 240_000).hex()
    return f"{salt}${digest}"


def init_db() -> None:
    SQLModel.metadata.create_all(engine)
    if DATABASE_URL.startswith("sqlite"):
        existing_columns = {column["name"] for column in inspect(engine).get_columns("student")}
        with engine.begin() as connection:
            if "current_semester" not in existing_columns:
                connection.execute(text("ALTER TABLE student ADD COLUMN current_semester INTEGER NOT NULL DEFAULT 1"))
            if "onboarding_step" not in existing_columns:
                connection.execute(text("ALTER TABLE student ADD COLUMN onboarding_step INTEGER NOT NULL DEFAULT 0"))
    with Session(engine) as session:
        seed_database(session)
        demo_student = session.exec(select(Student).order_by(Student.id)).first()
        if demo_student and not (demo_student.availability or {}).get("fixed_events"):
            fixture = json.loads((ROOT_DIR / "fixtures" / "seed.json").read_text(encoding="utf-8"))
            demo_student.availability = {**(demo_student.availability or {}), "fixed_events": fixture["student"]["availability"]["fixed_events"]}
            session.add(demo_student)
            session.commit()


def reset_demo() -> None:
    SQLModel.metadata.drop_all(engine)
    init_db()
