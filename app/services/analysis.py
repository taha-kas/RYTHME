"""Mock, event-driven onboarding analysis used by the demo."""

import time

from sqlmodel import Session, select

from app.agents.mock_provider import MockProvider
from app.db import engine
from app.models import Job, MarketSnapshot, Module, Proposal, Student

ANALYSIS_STEPS = [
    "Lecture des documents et des cours",
    "Analyse de l’emploi du temps et des trajets",
    "Comparaison avec les compétences recherchées",
    "Préparation du diagnostic à vérifier",
]


def build_diagnostic(session: Session, student: Student) -> dict:
    modules = session.exec(select(Module).where(Module.student_id == student.id).order_by(Module.id)).all()
    snapshots = session.exec(select(MarketSnapshot).where(MarketSnapshot.program == student.program)).all()
    context = {
        "current_semester": student.current_semester,
        "market_skills": [skill for snapshot in snapshots for skill in snapshot.skills],
        "modules": [{"id": module.id, "name": module.name, "origin": module.origin, "semester": module.semester, "priority": module.priority} for module in modules],
    }
    return MockProvider().run_task("build_diagnostic", context)


def run_analysis_job(job_id: int, student_id: int) -> None:
    """Update durable job steps, then save a diagnostic proposal for review."""
    try:
        for index, label in enumerate(ANALYSIS_STEPS):
            with Session(engine) as session:
                job = session.get(Job, job_id)
                if not job:
                    return
                job.status = "running"
                job.steps = [{"label": item, "status": "done" if pos < index else "running" if pos == index else "pending"} for pos, item in enumerate(ANALYSIS_STEPS)]
                session.add(job)
                session.commit()
            time.sleep(0.25)

        with Session(engine) as session:
            job = session.get(Job, job_id)
            student = session.get(Student, student_id)
            if not job or not student:
                return
            proposal = Proposal(
                student_id=student_id,
                kind="diagnostic",
                payload=build_diagnostic(session, student),
                status="pending",
            )
            session.add(proposal)
            session.flush()
            job.status = "complete"
            job.steps = [{"label": label, "status": "done"} for label in ANALYSIS_STEPS]
            job.steps.append({"label": "Diagnostic prêt à vérifier", "status": "done", "proposal_id": proposal.id})
            session.add(job)
            session.commit()
    except Exception as error:
        with Session(engine) as session:
            job = session.get(Job, job_id)
            if job:
                job.status = "failed"
                job.steps = list(job.steps or []) + [{"label": "Analyse interrompue", "status": "failed", "message": str(error)}]
                session.add(job)
                session.commit()
