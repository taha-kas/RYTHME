"""Quiz routes."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from sqlmodel import Session, select

from app.db import engine
from app.deps import get_current_student, render_page
from app.models import Module, Quiz, QuizAttempt

router = APIRouter()


@router.get("/quiz", response_class=HTMLResponse)
async def quiz_index(request: Request) -> HTMLResponse:
    """Show the latest quiz results from the seeded learning data."""
    return await quiz_results_page(request, 1)


@router.get("/quiz/{quiz_id}/resultats", response_class=HTMLResponse)
async def quiz_results_page(request: Request, quiz_id: int) -> HTMLResponse:
    with Session(engine) as session:
        student = get_current_student(request, session)
        quiz = session.get(Quiz, quiz_id)
        attempt = session.exec(select(QuizAttempt).where(QuizAttempt.quiz_id == quiz_id).order_by(QuizAttempt.created_at.desc())).first() if quiz else None
        module = session.get(Module, quiz.module_id) if quiz else None
        context = {"quiz_id": quiz_id, "quiz": quiz, "attempt": attempt, "module": module}
        return render_page(request, "pages/quiz_results.html", context, student_name=student.name if student else "Sara")
