"""Internships routes."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from sqlmodel import Session, select

from app.db import engine
from app.deps import get_current_student, render_page
from app.models import MarketSnapshot

router = APIRouter()


@router.get("/stages", response_class=HTMLResponse)
async def internships_page(request: Request) -> HTMLResponse:
    """Load cached market offers for the student's program."""
    with Session(engine) as session:
        student = get_current_student(request, session)
        program = student.program if student else "Big Data"
        snapshots = session.exec(select(MarketSnapshot).where(MarketSnapshot.program == program).order_by(MarketSnapshot.id)).all()
        offers = [offer for snapshot in snapshots for offer in snapshot.offers]
        skills = snapshots[0].skills if snapshots else []
        return render_page(request, "pages/internships.html", {"offers": offers, "skills": skills}, student_name=student.name if student else "Sara")
